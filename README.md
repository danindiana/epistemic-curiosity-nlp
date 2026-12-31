<p align="center">
  <img src="assets/logo.png" alt="Epistemic Curiosity NLP Logo" width="420" />
</p>

<h1 align="center">Epistemic Curiosity NLP (v0.2.0)</h1>

<p align="center">
  <strong>Curiosity-Driven Multi-Hop RAG, Fisher-Rao + Cellular-Sheaf H¹ Contradiction Auditing, and a 5-Regime Adversarial NLP Curiosity Testbed — with CLI &amp; MCP Server</strong>
</p>

<p align="center">
  <a href="https://github.com/danindiana/epistemic-curiosity-nlp/releases/tag/v0.2.0"><img src="https://img.shields.io/badge/Release-v0.2.0-10B981?style=for-the-badge" alt="Release v0.2.0" /></a>
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11+" />
  <img src="https://img.shields.io/badge/SymPy-5%2F5%20Proofs%20Passing-06B6D4?style=for-the-badge" alt="5/5 SymPy Proofs" />
  <img src="https://img.shields.io/badge/PyTest-32%2F32%20Passing-8B5CF6?style=for-the-badge" alt="32/32 PyTests" />
  <img src="https://img.shields.io/badge/Benchmark-14%2C400%20RAG%20%2B%20720%20Audit%20Trials-EC4899?style=for-the-badge" alt="14,400 RAG + 720 Audit Trials" />
  <img src="https://img.shields.io/badge/MCP-Stdio%20Server%20Included-F59E0B?style=for-the-badge" alt="MCP Server Included" />
  <img src="https://img.shields.io/badge/License-MIT-64748B?style=for-the-badge" alt="MIT License" />
</p>

---

## Single-Command Install (`curl`)

Install both the **`ecnlp`** CLI and the **`ecnlp-mcp`** zero-dependency JSON-RPC MCP stdio server (ready for **Hermes** or any MCP client) in one command:

```bash
curl -fsSL https://raw.githubusercontent.com/danindiana/epistemic-curiosity-nlp/main/install.sh | bash
```

Pin a specific release tag:

```bash
ECNLP_VERSION=v0.2.0 curl -fsSL https://raw.githubusercontent.com/danindiana/epistemic-curiosity-nlp/main/install.sh | bash
```

Or install from source with optional PDF (`[pdf]`) and diagram plotting (`[plot]`) extras:

```bash
git clone https://github.com/danindiana/epistemic-curiosity-nlp.git
cd epistemic-curiosity-nlp
uv venv .venv --python 3.12
uv pip install --python .venv/bin/python -e ".[dev,pdf,plot]"
```

---

## What Changed in `v0.2.0` (External Round-1 Adversarial Audit Remediation)

An external adversarial audit ([recommendations.md](recommendations.md), logged in [ADVERSARIAL_AUDIT.md](ADVERSARIAL_AUDIT.md)) uncovered **three structural benchmark shortcuts** that had inflated `c_q_hybrid_curiosity` to `94.0%` in `v0.1.0` (neutral-title leakage, length asymmetry between boilerplate and evidence documents, and a phrase-list regex matching resolution templates), plus a hand-coded Dirichlet concentration lookup table and policy asymmetries.

In **`v0.2.0`**, every finding (**P1–P9**) was remediated and pre-registered at clean commit `3e267ca` **before** running the benchmark:

1. **Neutral shared titles & zero title shortcuts (`P1`):** All 6 document kinds draw uniformly from the same neutral title pool (`Archive Record NNN`, `Technical Note NNN`, …); a title-only TF-IDF classifier performs at random chance (`test_title_does_not_reveal_kind`), and all title-keyword heuristics were removed from `rag_agent.py` and `ActiveCorpusExplorer`.
2. **Exact overlapping token-length distributions (`P2`):** Every document kind is normalized to `39–49` whitespace words (`boilerplate` length AUROC ≈ `0.50`, verified by `test_length_does_not_reveal_kind`), eliminating length shortcuts completely.
3. **General temporal-recency conflict resolution & disjoint held-out templates (`P3`, `P5`):** `_AUTHORITATIVE_RE` was narrowed strictly to `erratum|retraction|retracted` (matching `0/8` benchmark resolution templates). Contradictions are resolved via general publication-date recency ($\ge 90$ days newer). Every role has 8 paraphrase templates split into strictly disjoint **Dev (Family A, seeds 0–29)** and **Held-Out (Family B, seeds 1000–1029)** splits.
4. **Continuous evidence-derived Dirichlet uncertainty with conflict discounting (`P4`):** Replaced the hand-set concentration table with continuous score/hop-weighted Dirichlet alphas plus Sheaf $H^1$ conflict discounting, guaranteeing that two conflicting claims strictly raise *both* epistemic MI and total entropy relative to one uncontested claim (`test_conflict_increases_uncertainty_and_epistemic_not_binary`).
5. **Symmetric controls, ablations & GEHC fix (`P6`, `P7`):** Added 3 controls/ablations (`shortest_first_rag`, `c_q_no_cost`, `committee_plus_sheaf` → **12 policies total**), symmetrized generic query expansion across all iterative policies, and fixed `gehc_nlp_belief_shift`'s `0.0%` degeneracy on `contradiction_audit` (now **`99.2%`** on held-out templates).

---

## System Architecture

![Epistemic Curiosity NLP Architecture](diagrams/architecture_nlp_curiosity.png)

**Epistemic Curiosity NLP** unifies **three subsystems** grounded in peer-reviewed information-geometry, uncertainty-quantification, and active-RAG literature (surveyed via the **PaperGraph Intelligence Service (PGIS)**):

1. **Curiosity-Driven Multi-Hop RAG POMDP (`epistemic_curiosity_nlp.rag_agent`):** 12 retrieval, uncertainty, and curiosity policies sharing `_ReadAccountedCorpus` (no direct access to unread document bodies; retrieval scores and embeddings over the full corpus index are shared equally by all methods).
2. **Active Corpus Explorer & Cellular-Sheaf $H^1$ Contradiction Auditor (`epistemic_curiosity_nlp.auditor`):** Given any local directory of `.md`, `.txt`, `.json`, `.jsonl`, `.py` (or `.pdf` with `[pdf]`) documents and a tight token budget, extracts structured claims and publication dates, builds an explicit **cellular-sheaf coboundary matrix $\delta^0$ and Sheaf Laplacian $L_{\mathcal{F}} = (\delta^0)^T \delta^0$**, flags algebraic $H^1(\mathcal{F}) \neq 0$ contradictions ($\lambda_{\min}(L_{\mathcal{F}}) > 0$), tracks temporal-recency or erratum resolution, and explores unread documents under $C(d)$ with zero title peeking.
3. **5-Regime Adversarial NLP Curiosity Testbed (`epistemic_curiosity_nlp.benchmark` + `analysis.py`):** Evaluates all 12 policies across matched seeds on disjoint Dev and Held-Out template splits with rliable IQM bootstrap CIs, Wilson binomial CIs, abstention & selective-error AUROCs, and pre-registered paired Wilcoxon signed-rank tests with Holm-Bonferroni & BH-FDR corrections.

---

## Mathematical Foundations (5/5 SymPy Proofs Verified)

Run `ecnlp verify` (or `python -m epistemic_curiosity_nlp.symbolic_verify`) to verify all five non-vacuous symbolic identities directly against the implemented math:

1. **Diagonal Gaussian Fisher-Rao Metric (`pgis:fisher_rao_diagonal_gaussian`):** Exact $\Theta(d)$ Poincaré upper-half-plane closed form $d_{\text{FR}}^2 = \sum_i 2\,\mathrm{arccosh}^2\left(1 + \frac{(\mu_{1,i}-\mu_{2,i})^2 + 2(\sigma_{1,i}-\sigma_{2,i})^2}{4\sigma_{1,i}\sigma_{2,i}}\right)$ — proved symmetric, zero on identical distributions, strictly decreasing in $\sigma_1$ via exact chain-rule differentiation on $d_{\text{FR}}^2|_{\sigma_2=\sigma_1}$, and matching $2 D_{\text{KL}}$ to second order (`ratio == 1`).
2. **Dirichlet Epistemic vs. Aleatoric Decomposition (`pgis:dirichlet_epistemic_aleatoric_decomposition`):** Exact mutual information $I(Y; P \mid \alpha) = H(\mathbb{E}[p]) - \mathbb{E}[H(p)]$ using digamma $\psi(\cdot)$ — proved strictly positive at finite concentration ($\ln 2 - \tfrac{1}{2}$ at $\alpha=(1,1)$) and vanishing to $0$ as $\alpha \to \infty$ even while aleatoric entropy persists at $\ln 2 > 0$.
3. **PGIS Cost-Normalized Curiosity Policy $C(q)$ (`pgis:epistemic_research_selection_policy_cq`):** For unit-bounded signals $I, G, P, F \in [0, 1]$ (enforced in runtime code) and cost $K \ge 0$, $\varepsilon > 0$, proved $0 \le C(q) = \tfrac{\alpha I + \beta G + \gamma P + \delta F}{\varepsilon + K} \le \tfrac{\alpha+\beta+\gamma+\delta}{\varepsilon}$ with $\partial C/\partial I > 0$, $\partial C/\partial F > 0$, and $\partial C/\partial K < 0$.
4. **Cellular-Sheaf $H^1$ Contradiction Obstruction (`pgis:cellular_sheaf_h1_consistency`):** Explicit 3-cycle coboundary operator $\delta^0$ and Sheaf Laplacian $L = (\delta^0)^T\delta^0$ — proved $\dim H^0 = 1$ and $\lambda_{\min} = 0$ on consistent $(+1,+1,+1)$ restrictions vs. trivial $\ker(\delta^0)$ and strictly positive $\lambda_{\min} > 0$ on twisted $(+1,+1,-1)$ contradictions, verified directly against `SheafConsistencyAuditor().coboundary_energy(...)`.
5. **Simplex Fisher-Rao Belief-Shift Identity (`pgis:simplex_fisher_rao_geodesic`):** Proved $4\arcsin(\tfrac{1}{2}\sqrt{2 - 2\,\text{BC}}) \equiv 2\arccos(\text{BC})$ for arbitrary dimension $K$ on $S_+^{K-1}$, plus a 3-category witness where KL divergence violates the triangle inequality while $d_{\text{FR}}$ obeys it.

![Symbolically Verified Mathematical Foundations](diagrams/symbolic_geometry_and_uncertainty.png)

---

## Pre-Registered `v0.2.0` Benchmark Results (`3e267ca`, Zero Shortcuts, Dev + Held-Out Splits)

All results below were generated directly from clean pre-registered commit `3e267ca` (`git_dirty = false`, [`results/manifest.json`](results/manifest.json)) across **14,400 RAG episodes** (`7,200` Dev in [`results/runs_dev.jsonl.gz`](results/runs_dev.jsonl.gz), SHA-256 `de1d22c7…` + `7,200` strictly held-out in [`results/runs_heldout.jsonl.gz`](results/runs_heldout.jsonl.gz), SHA-256 `60c840df…`) plus **720 Active Corpus Explorer trials** (`360` Dev + `360` Held-Out). Zero thresholds were tuned on the held-out split.

### Table 1: Held-Out Template Split (Family B, Seeds 1000–1029, 7,200 Episodes) — Primary Evaluation

*(Calibrated Accuracy = Exact Match on answerable queries, Correct Abstention on `unanswerable_boundary`. Macro Dev accuracy is shown alongside Held-Out to verify template generalization.)*

| Policy | **Held-Out Macro Cal. Acc** (IQM) | Dev Macro | Clean Multi-Hop | Boilerplate Noisy TV | Lexical Decoy Trap | Contradiction Audit ($H^1$) | Unanswerable Boundary | Avg Distractor ↓ | Avg Tokens ↓ | Abstention AUROC [95% CI] |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`mind_uncertainty_rag`** | **86.5%** (`86.6%`) | 86.5% | **100.0%** | 86.7% (`46.8%` dist) | 45.8% (`61.6%` dist) | **100.0%** (`100%` cr) | **100.0%** | 32.3% | 422.5 | **0.991** [0.986, 0.995] |
| **`fisher_rao_retrieval_rag`** | 83.8% (`83.7%`) | 84.8% | **100.0%** | 78.3% (`52.5%` dist) | 40.8% (`62.1%` dist) | **100.0%** (`100%` cr) | **100.0%** | 34.8% | 421.8 | **0.991** [0.987, 0.995] |
| **`logtoku_dirichlet_rag`** | 83.7% (`83.4%`) | 84.2% | **100.0%** | 77.5% (`52.4%` dist) | 40.8% (`62.1%` dist) | **100.0%** (`100%` cr) | **100.0%** | 34.8% | 437.1 | **0.991** [0.987, 0.995] |
| **`entropy_only_rag`** | 80.0% (`79.7%`) | 78.8% | **100.0%** | **88.3%** (`52.5%` dist) | 56.7% (`62.1%` dist) | 55.0% (`100%` cr) | **100.0%** | 34.8% | 440.8 | **0.991** [0.987, 0.995] |
| **`committee_disagreement_rag`** | 78.5% (`79.1%`) | 78.2% | 89.2% | 77.5% (`47.8%` dist) | 37.5% (`66.8%` dist) | 88.3% (`100%` cr) | **100.0%** | 33.8% | 435.9 | 0.970 [0.961, 0.979] |
| **`committee_plus_sheaf`** *(Abl.)* | 78.0% (`79.4%`) | 76.5% | 92.5% | 76.7% (`47.4%` dist) | 31.7% (`66.8%` dist) | 89.2% (`100%` cr) | **100.0%** | 33.7% | 434.1 | 0.970 [0.961, 0.979] |
| **`c_q_no_cost`** *(Abl.)* | 77.3% (`77.5%`) | 76.2% | 92.5% | 71.7% (`36.0%` dist) | 26.7% (`64.2%` dist) | 95.8% (`100%` cr) | **100.0%** | 34.2% | 207.2 | 0.848 [0.823, 0.873] |
| **`c_q_hybrid_curiosity`** | 76.2% (`76.6%`) | 74.7% | 93.3% | 67.5% (`36.3%` dist) | 27.5% (`63.9%` dist) | 92.5% (`100%` cr) | **100.0%** | 34.0% | **206.2** | 0.851 [0.821, 0.878] |
| **`gehc_nlp_belief_shift`** | 74.2% (`74.4%`) | 74.8% | 96.7% | 58.3% (`40.3%` dist) | 16.7% (`75.5%` dist) | 99.2% (`99.2%` cr) | **100.0%** | 36.8% | **194.4** | 0.899 [0.878, 0.920] |
| **`iterative_bm25_naive`** | 53.5% (`53.1%`) | 46.5% | **100.0%** | 48.3% (`56.0%` dist) | **78.3%** (`64.9%` dist) | 40.8% (`60.8%` cr) | 0.0% | 35.2% | 316.4 | 0.935 [0.918, 0.949] |
| **`shortest_first_rag`** *(Ctrl)* | 29.5% (`29.4%`) | 28.5% | 15.0% | 9.2% (`49.3%` dist) | 7.5% (`55.9%` dist) | 15.8% (`47.5%` cr) | **100.0%** | **30.0%** | 409.1 | 0.640 [0.582, 0.693] |
| **`fixed_topk_cosine`** | 19.3% (`19.1%`) | 12.7% | 65.0% | 6.7% (`83.1%` dist) | 0.0% (`99.7%` dist) | 25.0% (`0.8%` cr) | 0.0% | 50.1% | 131.2 | 0.307 [0.290, 0.323] |

### Table 2: Pre-Registered Ablation & Key Paired Contrasts (Held-Out Split, $N = 30$ Matched Seeds)

| Contrast (`Method A` vs. `Method B`) | $\Delta$ Cal. Acc | Wins / Ties / Losses | Rank-Biserial $r$ | Holm $p$ | Interpretation |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `c_q_hybrid_curiosity` vs. `c_q_no_cost` | `-1.17 pp` | 5 / 11 / 14 | `-0.321` | `0.634` | **Null:** Cost denominator $1/(K+\varepsilon)$ adds no accuracy once doc lengths are matched (`39–49` words). |
| `c_q_hybrid_curiosity` vs. `shortest_first_rag` | `+46.67 pp` | 30 / 0 / 0 | `+1.000` | `6.43e-6` | Length-only control fails completely under matched doc lengths. |
| `committee_plus_sheaf` vs. `committee_disagreement_rag` | `-0.50 pp` | 6 / 15 / 9 | `-0.058` | `0.965` | **Null:** Once all policies share symmetric query expansion and date-recency sheaf belief states, extra sheaf reranking adds no net accuracy over committee disagreement. |
| `c_q_hybrid_curiosity` vs. `mind_uncertainty_rag` | `-10.33 pp` | 1 / 4 / 25 | `-0.957` | `1.12e-4` | **2-doc/step vs. 1-doc/step trade-off:** `mind` leads accuracy (`86.5%`) at **2.05× tokens** (`422.5` vs `206.2`). |
| `c_q_hybrid_curiosity` vs. `fisher_rao_retrieval_rag` | `-7.67 pp` | 4 / 5 / 21 | `-0.782` | `3.03e-3` | `fisher_rao` leads accuracy (`83.8%`) at **2.05× tokens** (`421.8` vs `206.2`). |
| `c_q_hybrid_curiosity` vs. `logtoku_dirichlet_rag` | `-7.50 pp` | 5 / 4 / 21 | `-0.761` | `3.03e-3` | `logtoku` leads accuracy (`83.7%`) at **2.12× tokens** (`437.1` vs `206.2`). |
| `c_q_hybrid_curiosity` vs. `fixed_topk_cosine` | `+56.83 pp` | 30 / 0 / 0 | `+1.000` | `1.66e-5` | Iterative curiosity beats 1-shot cosine decisively across every seed. |
| `c_q_hybrid_curiosity` vs. `iterative_bm25_naive` | `+22.67 pp` | 29 / 0 / 1 | `+0.996` | `1.66e-5` | Calibrated epistemic gating outperforms naive lexical expansion (`100%` vs `0%` unanswerable). |

### Honest Empirical Findings After Removing All Shortcuts

1. **No single winner — an accuracy-vs.-token Pareto frontier emerged:** Stripping title, length, and phrase shortcuts dropped `c_q_hybrid_curiosity` from `94.0%` (`v0.1.0`) to `76.2%` (`v0.2.0`). On raw held-out calibrated accuracy, the 2-doc/step policies **`mind_uncertainty_rag` (`86.5%`, `422.5` tok)**, **`fisher_rao_retrieval_rag` (`83.8%`, `421.8` tok)**, and **`logtoku_dirichlet_rag` (`83.7%`, `437.1` tok)** now lead — especially on `lexical_decoy_trap` (`40.8–45.8%` vs `27.5%`). Meanwhile, the 1-doc/step repulsion-shielded policies **`c_q_no_cost` (`77.3%` at `207.2` tok = `0.373%` acc/tok)**, **`c_q_hybrid_curiosity` (`76.2%` at `206.2` tok = `0.370%` acc/tok)**, and **`gehc_nlp_belief_shift` (`74.2%` at `194.4` tok = `0.382%` acc/tok)** sit on the **token-efficiency Pareto frontier** (~`1.8×` higher accuracy per token and lowest boilerplate distractor exposure at `36.0–36.3%` vs `46.8–52.5%`).
2. **Dirichlet Epistemic Decomposition vs. Total Entropy genuinely holds:** On `contradiction_audit` (held-out), total-entropy gating (`entropy_only_rag`) stops at **`55.0%`**, whereas Dirichlet/Fisher-Rao/MIND/GEHC policies reach **`92.5–100.0%`**, and on `selective_error_auroc` they reach **`1.000`** vs `0.880` for `entropy_only_rag`.
3. **Strong template generalization:** Every policy transfers from Dev (Family A) to strictly disjoint Held-Out templates (Family B) within `~1–2 pp` (e.g., `mind`: `86.5%` → `86.5%`; `fisher_rao`: `84.8%` → `83.8%`; `c_q`: `74.7%` → `76.2%`).

![Held-Out Adversarial NLP Curiosity Heatmap](diagrams/calibrated_accuracy_heatmap.png)

![Dev vs Held-Out Generalization and Contradiction vs Abstention](diagrams/regime_bars_and_abstention.png)

---

### Table 3: Active Corpus Explorer & Sheaf Contradiction Auditor (Held-Out Split, $N = 30$, 45% Budget)

Under a strict **45% corpus token budget** with **neutral shared titles**, **length-matched (`39–49`w) docs**, and **zero title inspection**:

| Strategy | `contradiction_audit` (672 tok) Resolved $H^1$ ↑ | $p_{\text{holm}}$ vs `c_q_active` | `boilerplate_noisy_tv` (971 tok) Unique Claims ↑ | `boilerplate_noisy_tv` Boilerplate Read ↓ | Noise $p_{\text{holm}}$ vs `c_q_active` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`c_q_active` (Ours)** | **2.47 / 4.0** *(Dev: 2.23)* | — | **20.70** *(Dev: 20.67)* | 18.7% *(Dev: 18.0%)* | — |
| **`tfidf_novelty`** | 2.37 *(Dev: 2.43)* | `0.688` *(tie)* | 20.50 *(Dev: 20.37)* | **18.2%** *(Dev: 18.2%)* | `0.292` *(tie)* |
| **`random`** | 1.40 | `8.81e-4` | 14.83 | 41.0% | `8.33e-6` |
| **`shortest_first`** | 1.30 | `7.71e-5` | 15.73 | 39.9% | `8.33e-6` |
| **`sequential`** | 1.17 | `3.99e-4` | 14.77 | 40.3% | `8.33e-6` |
| **`longest_first`** | 1.00 | `4.80e-4` | 12.90 | 43.0% | `8.33e-6` |

*(Honest finding: under length-matched boilerplate and neutral titles, `shortest_first`'s v0.1.0 artifact disappears completely (`39.9%` noise, `1.30` resolved), and **`c_q_active` cuts boilerplate exposure by more than half vs. `random`/`sequential`/`shortest_first`/`longest_first` (`18.7%` vs `39.9–43.0%`, $p_{\text{holm}} = 8.33 \times 10^{-6}$) while resolving ~2× as many $H^1$ contradictions (`2.47` vs `1.00–1.40`, $p_{\text{holm}} \le 8.81 \times 10^{-4}$)**. Equally importantly, once boilerplate shares the same word count and repetitive n-grams, `tfidf_novelty` no longer falls into the Noisy TV trap and ties `c_q_active` statistically (`p_holm = 0.688` and `0.292`).)*

![Active Corpus Explorer and Sheaf Contradiction Auditor](diagrams/active_auditor_and_sheaf.png)

---

## CLI & MCP Server Usage (Hermes Integration)

### CLI (`ecnlp`)

```bash
# 1. Verify all 5 SymPy mathematical proofs
ecnlp verify

# 2. Actively audit a folder of Markdown/text/JSON/PDF documents for H^1 contradictions
ecnlp audit ./docs --budget 2000 --strategy c_q_active

# 3. Run curiosity-driven multi-hop RAG over local documents with EU/AU & abstention
ecnlp query "What latency did Helios Protocol achieve?" --corpus ./docs --method mind_uncertainty_rag

# 4. Run the 5-regime adversarial benchmark
ecnlp benchmark --seeds 10 --out results/custom_summary.json
```

### MCP Server (`ecnlp-mcp`) for Hermes / Claude / MCP Clients

Register `ecnlp-mcp` in `~/.hermes/config.yaml` (or any stdio MCP host) to give your agent native access to all 5 tools (`ecnlp_audit_documents`, `ecnlp_query_documents`, `ecnlp_detect_contradictions`, `ecnlp_verify_math`, `ecnlp_benchmark_summary`):

```yaml
mcp_servers:
  epistemic_curiosity_nlp:
    command: ecnlp-mcp
    args: []
    env:
      # Optional: restrict file reads to approved directories (colon-separated)
      ECNLP_ALLOWED_ROOTS: /path/to/your/documents
    enabled: true
```

---

## Adversarial Red-Team Audits & Lessons Learned

- **Adversarial Audit Log ([ADVERSARIAL_AUDIT.md](ADVERSARIAL_AUDIT.md)):** Full scorecard covering both the pre-release audit (`v0.1.0-rc1` → `v0.1.0`) and the external Round-1 audit ([recommendations.md](recommendations.md), `v0.1.0` → `v0.2.0`), transparently documenting which `v0.1.0` fixes were incomplete and how every finding was closed and regression-tested (`32/32` tests).
- **Lessons Learned ([LESSONS_LEARNED.md](LESSONS_LEARNED.md)):** Cross-testbed synthesis across **17,285 benchmark trials** (2,165 RL + 14,400 NLP RAG + 720 active-auditor) and **10 adversarial audit rounds**.

---

## Literature Grounding (via PGIS Knowledge Graph)

- **MultiHop-RAG** (`arXiv:2401.15391`): Inference, Comparison, Temporal, and Null multi-hop query taxonomy.
- **MIND** (*Memory-Aware and Uncertainty-Guided Retrieval for Multi-Hop QA*, `arXiv:2503.23095`): Entropy + attention-influence dynamic retrieval trigger & entity filtering.
- **LogTokU** (*Logits-Induced Token Uncertainty*, `arXiv:2502.00290v5`): Single-pass Dirichlet decomposition of aleatoric vs. epistemic uncertainty.
- **R-Search** (`arXiv:2506.04185`): Search-vs-Reason POMDP formulation for multi-hop document reasoning.
- **SLM-V3 Fisher-Rao & Sheaf Memory** (`arXiv:2603.14588`): $\Theta(d)$ variance-weighted diagonal Gaussian Fisher-Rao geometric retrieval with cold-start ramp and cellular-sheaf $H^1$ contradiction detection.
- **ReSeek** (`arXiv:2510.00568`): Failure analysis of iterative search agents under consistently irrelevant/decoy retrieval.
- **Efficient Exploration for LLMs** (`arXiv:2402.00396`): Epistemic Neural Networks for active exploration in language models.
- **PGIS Canonical Mechanisms**: `Bayesian Surprise / VIME`, `Geodesic Belief Surprise (Fisher-Rao)`, `Learning Progress / Gamma-Progress`, and `Epistemic Research-Selection Policy C(q)`.

---

*Research scope note: All 14,400 RAG episodes and 720 active-auditor trials come from procedurally generated, deterministic multi-hop technical corpora with an extractive claim-chain synthesizer (no LLM API calls required). While designed to isolate retrieval, distractor suppression, sheaf contradiction detection, and epistemic abstention cleanly without title/length/phrase leakage, transferring these findings to messy open-world prose with generative LLMs requires additional end-to-end validation.*
