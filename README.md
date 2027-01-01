<p align="center">
  <img src="assets/logo.png" alt="Epistemic Curiosity NLP Logo" width="420" />
</p>

<h1 align="center">Epistemic Curiosity NLP (v0.3.0)</h1>

<p align="center">
  <strong>Curiosity-Driven Multi-Hop RAG, Fisher-Rao + Cellular-Sheaf H¹ Contradiction Auditing, and a 5-Regime Adversarial NLP Curiosity Testbed — with CLI &amp; MCP Server</strong>
</p>

<p align="center">
  <a href="https://github.com/danindiana/epistemic-curiosity-nlp/releases/tag/v0.3.0"><img src="https://img.shields.io/badge/Release-v0.3.0-10B981?style=for-the-badge" alt="Release v0.3.0" /></a>
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11+" />
  <img src="https://img.shields.io/badge/SymPy-5%2F5%20Proofs%20Passing-06B6D4?style=for-the-badge" alt="5/5 SymPy Proofs" />
  <img src="https://img.shields.io/badge/PyTest-39%2F39%20Passing-8B5CF6?style=for-the-badge" alt="39/39 PyTests" />
  <img src="https://img.shields.io/badge/Benchmark-36%2C000%20RAG%20%2B%20720%20Audit%20Trials-EC4899?style=for-the-badge" alt="36,000 RAG + 720 Audit Trials" />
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
ECNLP_VERSION=v0.3.0 curl -fsSL https://raw.githubusercontent.com/danindiana/epistemic-curiosity-nlp/main/install.sh | bash
```

Or install from source with optional PDF (`[pdf]`) and diagram plotting (`[plot]`) extras:

```bash
git clone https://github.com/danindiana/epistemic-curiosity-nlp.git
cd epistemic-curiosity-nlp
uv venv .venv --python 3.12
uv pip install --python .venv/bin/python -e ".[dev,pdf,plot]"
```

---

## What Changed in `v0.3.0` (External Round-2 Adversarial Audit Remediation)

An external Round-2 adversarial audit ([recommendations2.md](recommendations2.md), summarized in [ADVERSARIAL_AUDIT.md](ADVERSARIAL_AUDIT.md)) verified exact byte-for-byte reproduction of `v0.2.0` and confirmed 10 of 13 Round-1 fixes, while exposing **6 remaining structural defects (`N1–N6`)**: a generator-matched 90-day date-gap rule (`N1`), hand-set abstention thresholds with zero wrong answers (`N2`), filler-only Dev/Held-Out template variation (`N3`), a filler-fraction leak (`AUROC = 1.000`, `N4`), misquoted Round-1 numbers in docs (`N5`), and unverifiable pre-registration timing (`N6`).

In **`v0.3.0`**, every Round-2 action item (**Q1–Q7**) was implemented, regression-tested (**39/39 pytest**), and **verifiably pre-registered in [`preregistration.json`](preregistration.json)** at clean commit `d0bd7b1` **before** running the held-out split (`results/heldout_run.log` timestamps start 11 seconds after `d0bd7b1`):

1. **Non-trivial contradiction resolution without any fixed day margin (`Q1` / `N1`):** Overlapping conflict-pair gaps (`2–75` days) and resolution gaps (including `15–80` day close gaps, coarse `"Month YYYY"` / `"Q# YYYY"` dates, undated textual-only supersession, and newest-but-non-resolving archival echoes dated `15–60` days *after* the resolution). `SheafConsistencyAuditor` parses exact & coarse dates, discounts provisional/echoed claims, detects general supersession cues, and resolves `"latest"` queries without any day-margin constant (`test_recency_rule_not_generator_matched`, `test_newest_nonresolving_doc_not_trusted`).
2. **One unified dev-tuned threshold protocol & non-degenerate selective prediction (`Q2` / `N2`):** Removed all literal per-method abstention thresholds from `rag_agent.py` (`test_thresholds_loaded_from_prereg`); tuned every gated policy identically on DEV (`seeds 0–29`) and froze all thresholds in `preregistration.json`. Added false-chain decoys in `lexical_decoy_trap` so policies produce genuine confident errors (`11–206` wrong answers on held-out; `test_some_method_answers_wrong`). Added exact Risk-Coverage **AURC**, **answered-only** `selective_error_auroc` (`test_selective_auroc_answered_only`), a **trajectory-matched EU-vs-$H$ ablation**, and a **matched-budget sweep (`B ∈ {200, 300, 450, 1200}`)**.
3. **Strictly disjoint Dev vs. Held-Out claim syntax (`Q3` / `N3`):** Both link sentences (4 active forms in Dev vs. 4 reversed/passive/prepositional forms in Held-Out) and value sentences (4 forms in Dev vs. 4 strictly disjoint forms in Held-Out) use non-overlapping syntactic shapes (`test_claim_sentence_forms_disjoint`), handled by a broadened rule-based clause extractor in `auditor.py`. *(Honest scope note: extraction remains deterministic and regex-based rather than an open-world neural IE parser.)*
4. **Native-length grammatical prose with zero shared padding pool (`Q4` / `N4`):** Deleted `_NEUTRAL_PAD_CLAUSES` and mid-sentence truncation completely. Every document across all 6 kinds is generated natively as complete grammatical prose (`32–44` words; boilerplate-vs-rest length AUROC `0.445–0.524`; `test_filler_fraction_does_not_reveal_kind`).

---

## System Architecture

![Epistemic Curiosity NLP Architecture](diagrams/architecture_nlp_curiosity.png)

---

## Mathematical Foundations (5/5 SymPy Proofs Verified)

Run `ecnlp verify` (or `python -m epistemic_curiosity_nlp.symbolic_verify`) to verify all five symbolic identities directly against the implemented math:

1. **Diagonal Gaussian Fisher-Rao Metric (`pgis:fisher_rao_diagonal_gaussian`):** Exact $\Theta(d)$ Poincaré upper-half-plane closed form $d_{\text{FR}}^2 = \sum_i 2\,\mathrm{arccosh}^2\left(1 + \frac{(\mu_{1,i}-\mu_{2,i})^2 + 2(\sigma_{1,i}-\sigma_{2,i})^2}{4\sigma_{1,i}\sigma_{2,i}}\right)$ — proved symmetric, zero on identical distributions, strictly decreasing in $\sigma_1$ via exact chain-rule differentiation on $d_{\text{FR}}^2|_{\sigma_2=\sigma_1}$, and matching $2 D_{\text{KL}}$ to second order (`ratio == 1`).
2. **Dirichlet Epistemic vs. Aleatoric Decomposition (`pgis:dirichlet_epistemic_aleatoric_decomposition`):** Exact mutual information $I(Y; P \mid \alpha) = H(\mathbb{E}[p]) - \mathbb{E}[H(p)]$ using digamma $\psi(\cdot)$ — proved strictly positive at finite concentration ($\ln 2 - \tfrac{1}{2}$ at $\alpha=(1,1)$) and vanishing to $0$ as $\alpha \to \infty$ even while aleatoric entropy persists at $\ln 2 > 0$.
3. **PGIS Cost-Normalized Curiosity Policy $C(q)$ (`pgis:epistemic_research_selection_policy_cq`):** For unit-bounded signals $I, G, P, F \in [0, 1]$ and cost $K \ge 0$, $\varepsilon > 0$, proved $0 \le C(q) = \tfrac{\alpha I + \beta G + \gamma P + \delta F}{\varepsilon + K} \le \tfrac{\alpha+\beta+\gamma+\delta}{\varepsilon}$ with $\partial C/\partial I > 0$, $\partial C/\partial F > 0$, and $\partial C/\partial K < 0$.
4. **Cellular-Sheaf $H^1$ Contradiction Obstruction (`pgis:cellular_sheaf_h1_consistency`):** Explicit 3-cycle coboundary operator $\delta^0$ and Sheaf Laplacian $L = (\delta^0)^T\delta^0$ — proved $\dim H^0 = 1$ and $\lambda_{\min} = 0$ on consistent $(+1,+1,+1)$ restrictions vs. trivial $\ker(\delta^0)$ and strictly positive $\lambda_{\min} > 0$ on twisted $(+1,+1,-1)$ contradictions, verified directly against `SheafConsistencyAuditor().coboundary_energy(...)`.
5. **Simplex Fisher-Rao Belief-Shift Identity (`pgis:simplex_fisher_rao_geodesic`):** Proved $4\arcsin(\tfrac{1}{2}\sqrt{2 - 2\,\text{BC}}) \equiv 2\arccos(\text{BC})$ for arbitrary dimension $K$ on $S_+^{K-1}$, plus a 3-category witness where KL divergence violates the triangle inequality while $d_{\text{FR}}$ obeys it.

![Symbolically Verified Mathematical Foundations](diagrams/symbolic_geometry_and_uncertainty.png)

---

## Pre-Registered `v0.3.0` Benchmark Results (`d0bd7b1`, Verifiable Pre-Registration)

All results below were generated from clean pre-registered commit `d0bd7b1` (`git_dirty = false`, [`preregistration.json`](preregistration.json) SHA-256 `dbe225bc…`, [`results/manifest.json`](results/manifest.json), timestamped stdout in [`results/heldout_run.log`](results/heldout_run.log)) spanning **14,400 primary RAG episodes** (`7,200` Dev + `7,200` Held-Out) plus **21,600 additional matched-budget held-out sweep episodes** (`B ∈ {200, 300, 450}`) and **720 Active Corpus Explorer trials**.

### Table 1 (Primary): Held-Out Matched-Budget Pareto Sweep ($B \in \{200, 300, 450, 1200\}$ Tokens, $N = 30$ Seeds)

*(Held-Out 5-regime macro calibrated accuracy % / mean tokens read per query, using frozen dev-tuned thresholds from `preregistration.json`.)*

| Policy | $B = 200$ tok | $B = 300$ tok | $B = 450$ tok | $B = 1200$ tok | Wrong Ans ($B=1200$) | AURC (EU) ↓ | Answered-Only Sel. AUROC |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`committee_disagreement_rag`** | 72.2% / 185 | 80.3% / 277 | **88.2%** / 373 | **88.2%** / 373 | 15 | **0.056** | 0.974 |
| **`committee_plus_sheaf`** *(Abl.)* | 72.0% / 186 | 80.2% / 279 | 88.0% / 375 | 88.0% / 375 | 16 | 0.060 | 0.926 |
| **`logtoku_dirichlet_rag`** | 73.0% / 188 | **81.7%** / 279 | 87.3% / 373 | 87.3% / 373 | **11** | 0.061 | 0.981 |
| **`fisher_rao_retrieval_rag`** | **73.2%** / 189 | **81.7%** / 277 | 87.3% / 358 | 87.3% / 358 | **11** | 0.061 | 0.981 |
| **`entropy_only_rag`** | 69.7% / 189 | 78.0% / 281 | 83.8% / 379 | 83.8% / 379 | 12 | 0.061 | **0.997** |
| **`mind_uncertainty_rag`** | 68.5% / 185 | 78.3% / 271 | 83.5% / 359 | 83.5% / 359 | 21 | 0.107 | 0.308 |
| **`c_q_no_cost`** *(Abl.)* | **73.2%** / **159** | 76.3% / **170** | 77.2% / **178** | 77.2% / **178** | 75 | 0.158 | 0.747 |
| **`c_q_hybrid_curiosity`** | 70.8% / **159** | 73.5% / **170** | 74.8% / **179** | 74.8% / **179** | 84 | 0.171 | 0.758 |
| **`gehc_nlp_belief_shift`** | 66.7% / **154** | 68.5% / **160** | 70.7% / **162** | 70.7% / **162** | 89 | 0.225 | 0.645 |
| **`iterative_bm25_naive`** | 29.0% / 152 | 31.0% / 204 | 35.2% / 238 | 35.2% / 238 | 206 | 0.311 | 0.926 |
| **`shortest_first_rag`** *(Ctrl)* | 20.0% / 176 | 20.3% / 286 | 21.0% / 359 | 21.0% / 359 | 11 | 0.742 | 1.000 |
| **`fixed_topk_cosine`** | 16.8% / 115 | 16.8% / 115 | 16.8% / 115 | 16.8% / 115 | 136 | 0.577 | 0.834 |

![Matched-Budget Pareto Curves and Trajectory-Matched EU vs H Ablation](diagrams/budget_pareto_and_ablation.png)

### Table 2: Held-Out Per-Regime Calibrated Accuracy ($B = 1200$, Family B Seeds 1000–1029) & Trajectory-Matched EU vs. $H$ Ablation

| Policy | Held-Out Macro | Dev Macro | Clean Multi-Hop | Boilerplate Noisy TV | Lexical Decoy Trap | Contradiction Audit ($H^1$) | Unanswerable Boundary | Same-Traj Dev-Tuned $H$ | Same-Traj Dev-Tuned EU | **$\Delta$ (EU − $H$)** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`committee_disagreement_rag`** | **88.2%** | 86.8% | **100.0%** | 94.2% | **48.3%** | **100.0%** | 98.3% | 82.7% | **88.2%** | **+5.50 pp** |
| **`committee_plus_sheaf`** *(Abl.)* | 88.0% | 87.0% | **100.0%** | 94.2% | **48.3%** | 99.2% | 98.3% | 82.3% | **88.0%** | **+5.67 pp** |
| **`logtoku_dirichlet_rag`** | 87.3% | **88.5%** | **100.0%** | 98.3% | 38.3% | **100.0%** | **100.0%** | 83.8% | **87.3%** | **+3.50 pp** |
| **`fisher_rao_retrieval_rag`** | 87.3% | **88.5%** | **100.0%** | 98.3% | 38.3% | **100.0%** | **100.0%** | 83.8% | **87.3%** | **+3.50 pp** |
| **`entropy_only_rag`** | 83.8% | 87.2% | **100.0%** | 95.8% | 25.8% | 98.3% | 99.2% | 83.8% | **87.3%** | **+3.50 pp** |
| **`mind_uncertainty_rag`** | 83.5% | 84.0% | **100.0%** | **100.0%** | 30.8% | 86.7% | **100.0%** | 83.5% | **85.7%** | **+2.17 pp** |
| **`c_q_no_cost`** *(Abl.)* | 77.2% | 74.8% | 99.2% | 84.2% | 28.3% | 74.2% | **100.0%** | 69.2% | **77.2%** | **+8.00 pp** |
| **`c_q_hybrid_curiosity`** | 74.8% | 73.8% | 99.2% | 77.5% | 22.5% | 75.0% | **100.0%** | 69.3% | **74.8%** | **+5.50 pp** |
| **`gehc_nlp_belief_shift`** | 70.7% | 73.5% | **100.0%** | 83.3% | 18.3% | 52.5% | 99.2% | 63.8% | **70.7%** | **+6.83 pp** |
| **`iterative_bm25_naive`** | 35.2% | 37.8% | 99.2% | 45.0% | 21.7% | 10.0% | 0.0% | 48.8% | 50.8% | +2.00 pp |
| **`shortest_first_rag`** *(Ctrl)* | 21.0% | 20.3% | 1.7% | 1.7% | 0.0% | 1.7% | **100.0%** | 23.0% | 21.0% | −2.00 pp |
| **`fixed_topk_cosine`** | 16.8% | 20.7% | 71.7% | 0.0% | 0.0% | 12.5% | 0.0% | 33.7% | 32.8% | −0.83 pp |

### Honest Empirical Findings After Three Audit Rounds

1. **Trajectory-matched Dirichlet EU beats Total Entropy $H$ across all 9 iterative uncertainty policies (even under identical dev tuning):** Once false-chain decoys create real wrong answers (`11–89` per gated policy), swapping the abstention gate from dev-tuned total entropy $H$ to dev-tuned Dirichlet epistemic MI (`EU`) on the **exact same trajectories** improves held-out calibrated accuracy by **`+2.17 pp` to `+8.00 pp`** for every single iterative uncertainty method (`entropy_only`, `logtoku`, `fisher_rao`: `+3.50 pp`; `committee_*`: `+5.50–5.67 pp`; `c_q_*`: `+5.50–8.00 pp`).
2. **Genuine matched-budget Pareto trade-off:** At a tight `B = 200` token budget, 1-doc/step **`c_q_no_cost` ties for #1 (`73.2%` at `159` tokens)** with `fisher_rao_retrieval_rag` (`73.2%` at `189` tokens) while spending 16% fewer tokens. At generous budgets (`B = 450–1200`), 2-doc/step **`committee_disagreement_rag` (`88.2%`, `AURC = 0.056`)**, **`logtoku_dirichlet_rag` (`87.3%`)**, and **`fisher_rao_retrieval_rag` (`87.3%`)** clearly lead raw accuracy at `~2×` the tokens (`358–373` vs `178–179`).
3. **Honest nulls preserved:** Under native length-matched documents, `c_q_hybrid_curiosity` vs `c_q_no_cost` remains non-significant (`-2.33 pp`, `p_holm = 0.094`), and `committee_plus_sheaf` vs `committee_disagreement_rag` is null (`-0.17 pp`, `p_holm = 1.0`).
4. **Dev → Held-Out transfer across disjoint claim syntax:** All 12 policies transfer within `0.5–3.9 pp` from Dev (active link/value forms) to Held-Out (passive/reversed/prepositional forms) under the broadened rule-based extractor (`mind`: `84.0% → 83.5%`; `logtoku`/`fisher_rao`: `88.5% → 87.3%`; `committee`: `86.8% → 88.2%`; `c_q`: `73.8% → 74.8%`).

![Held-Out Adversarial NLP Curiosity Heatmap](diagrams/calibrated_accuracy_heatmap.png)

![Dev vs Held-Out Generalization and Contradiction vs Abstention](diagrams/regime_bars_and_abstention.png)

---

### Table 3: Active Corpus Explorer & Sheaf Contradiction Auditor (Held-Out Split, $N = 30$, 45% Budget)

With **neutral shared titles**, **native grammatical lengths (`32–44`w)**, **zero shared padding pool**, and **non-trivial contradiction_audit (close/coarse/undated + non-resolving echoes)**:

| Strategy | `contradiction_audit` (620 tok) Resolved $H^1$ ↑ | $p_{\text{holm}}$ vs `c_q_active` | `boilerplate_noisy_tv` (844 tok) Unique Claims ↑ | `boilerplate_noisy_tv` Boilerplate Read ↓ | Noise $p_{\text{holm}}$ vs `c_q_active` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`c_q_active` (Ours)** | **3.73 / 4.0** *(Dev: 3.53)* | — | **17.73** *(Dev: 17.67)* | **18.4%** *(Dev: 18.5%)* | — |
| **`tfidf_novelty`** | 3.20 *(Dev: 3.00)* | `6.47e-4` | 14.60 *(Dev: 12.87)* | 32.9% *(Dev: 41.5%)* | `6.05e-6` |
| **`longest_first`** | 1.47 | `6.07e-6` | 12.60 | 38.4% | `6.05e-6` |
| **`sequential`** | 1.23 | `6.07e-6` | 12.73 | 41.4% | `6.05e-6` |
| **`shortest_first`** | 1.13 | `6.07e-6` | 12.97 | 43.6% | `2.90e-6` |
| **`random`** | 1.03 | `6.07e-6` | 13.03 | 40.4% | `6.05e-6` |

*(Once the artificial v0.2.0 filler-padding pool was removed, `tfidf_novelty` fell back into the Noisy TV boilerplate trap at `32.9%` held-out / `41.5%` dev noise, whereas `c_q_active`'s strictly online embedding repulsion held boilerplate exposure to `18.4%` and outperformed ALL 5 baselines — including `tfidf_novelty` — on both contradiction resolution and claim yield at $p_{\text{holm}} \le 6.47 \times 10^{-4}$.)*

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
ecnlp query "What latency did Helios Protocol achieve?" --corpus ./docs --method committee_disagreement_rag

# 4. Run the 5-regime adversarial benchmark
ecnlp benchmark --seeds 10 --out results/custom_summary.json
```

### MCP Server (`ecnlp-mcp`) for Hermes / Claude / MCP Clients

Register `ecnlp-mcp` in `~/.hermes/config.yaml` (or any stdio MCP host) to expose all 5 tools (`ecnlp_audit_documents`, `ecnlp_query_documents`, `ecnlp_detect_contradictions`, `ecnlp_verify_math`, `ecnlp_benchmark_summary`):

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

- **Adversarial Audit Log ([ADVERSARIAL_AUDIT.md](ADVERSARIAL_AUDIT.md)):** Full three-round audit history (`Pre-release` → `Round 1` [recommendations.md](recommendations.md) → `Round 2` [recommendations2.md](recommendations2.md)) with verbatim citations and 39/39 permanent regression tests.
- **Lessons Learned ([LESSONS_LEARNED.md](LESSONS_LEARNED.md)):** Cross-testbed synthesis across **38,885 benchmark trials** (2,165 RL + 36,000 NLP RAG + 720 active-auditor) and **11 adversarial audit rounds**.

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

*Research scope note: All 36,000 RAG episodes and 720 active-auditor trials come from procedurally generated, deterministic multi-hop technical corpora with a rule-based claim extractor and extractive claim-chain synthesizer (no LLM API calls required). While designed to isolate retrieval, distractor suppression, sheaf contradiction detection, and epistemic abstention cleanly without title/length/filler/date-gap/threshold leakage, transferring these findings to messy open-world prose with generative LLMs requires additional end-to-end validation.*
