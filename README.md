<p align="center">
  <img src="assets/logo.png" alt="Epistemic Curiosity NLP Logo" width="420" />
</p>

<h1 align="center">Epistemic Curiosity NLP (v0.4.0)</h1>

<p align="center">
  <strong>Curiosity-Driven Multi-Hop RAG, Fisher-Rao + Cellular-Sheaf H¹ Contradiction Auditing, and a 5-Regime Adversarial NLP Curiosity Testbed — with CLI &amp; MCP Server</strong>
</p>

<p align="center">
  <a href="https://github.com/danindiana/epistemic-curiosity-nlp/releases/tag/v0.4.0"><img src="https://img.shields.io/badge/Release-v0.4.0-10B981?style=for-the-badge" alt="Release v0.4.0" /></a>
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11+" />
  <img src="https://img.shields.io/badge/SymPy-5%2F5%20Proofs%20Passing-06B6D4?style=for-the-badge" alt="5/5 SymPy Proofs" />
  <img src="https://img.shields.io/badge/PyTest-44%2F44%20Passing-8B5CF6?style=for-the-badge" alt="44/44 PyTests" />
  <img src="https://img.shields.io/badge/Benchmark-43%2C200%20RAG%20%2B%201%2C080%20Audit%20Trials-EC4899?style=for-the-badge" alt="43,200 RAG + 1,080 Audit Trials" />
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
ECNLP_VERSION=v0.4.0 curl -fsSL https://raw.githubusercontent.com/danindiana/epistemic-curiosity-nlp/main/install.sh | bash
```

Or install from source with optional PDF (`[pdf]`) and diagram plotting (`[plot]`) extras:

```bash
git clone https://github.com/danindiana/epistemic-curiosity-nlp.git
cd epistemic-curiosity-nlp
uv venv .venv --python 3.12
uv pip install --python .venv/bin/python -e ".[dev,pdf,plot]"
```

---

## What Changed in `v0.4.0` (External Round-3 Adversarial Audit Remediation)

An external Round-3 adversarial audit ([recommendations3.md](recommendations3.md), logged in [ADVERSARIAL_AUDIT.md](ADVERSARIAL_AUDIT.md)) verified exact two-stage reproducibility, verifiable pre-registration timestamps, and length/filler hygiene (`N4–N6`), while catching a recurring structural leak in `v0.3.0`: **8 extractor patterns and 6 cue-regex alternatives had been written to match held-out templates (`T1`, `T2`)**, and false-chain decoys were separable by `"legacy"`/`"retired"` keywords (`T3`).

In **`v0.4.0`**, every Round-3 action item (**S1–S7**) was resolved structurally — **breaking the regex/word-list cycle permanently**:

1. **Sealed 3rd family committed BEFORE any code changes (`S1b`, `S7`):** Added a third, strictly disjoint **Sealed** template family (`seeds 2000–2029`) in its own benchmark commit (`746bde3`) *before* modifying `auditor.py` or `rag_agent.py`.
2. **Syntax-agnostic claim extraction with zero held-out patterns (`S1a`):** Deleted all 8 held-out-only regexes from `_STRUCTURED_PATTERNS` (`0/18` patterns match held-out/sealed only; `test_extractor_not_fitted_to_heldout`). Unseen value and link phrasings are extracted by a general entity + metric/numeric-unit clause extractor and English active/passive/locative voice grammar — generalizing directly to **Held-Out (`93.7%`)**, **Sealed (`93.0%`)**, and unseen **Appendix-A `link_c` (`93.3%`) / `val_c` (`92.7%`)** without adding a single per-template regex.
3. **Structural back-reference contradiction resolution (`S2a`, `S2b`):** Deleted all 6 held-out-only cue alternatives and all `"legacy"`/`"retired"`/`"preliminary"` document-level keyword vetoes. Resolution documents structurally back-reference the rival conflicting values in their text (`referenced_values`), combined with a soft date prior for `"latest"` queries and sentence-level copy detection (`test_resolution_survives_cue_rewording_and_res_prelim_and_true_legacy`).
4. **Content-only false-chain decoys (`S3`):** False-chain decoys in `lexical_decoy_trap` are sampled from the **exact same `hop1`/`hop2` template pools and `2024` date distribution** as true evidence (raw-text bag-of-words logistic regression AUROC **`0.553`** on held-out and **`0.543`** on sealed, `<= 0.65`; `test_false_chain_not_keyword_separable`), distinguishable purely by per-query relative link recency.
5. **Exact EU-vs-$H$ disagreement breakdown & reproducible artifacts (`S4–S6`):** Added exact disagreement counts (`eu_right_h_over_abstains`, `eu_right_h_answers_wrong`, `h_right_eu_wrong`) + seed-cluster bootstrap 95% CIs (`test_eu_vs_h_breakdown_reported`), deterministic `mtime=0` gzip archives (`test_manifest_hash_reproducible`), 4 genuinely distinct budgets (`B ∈ {180, 260, 350, 1200}`), and removed verbatim doubled phrases in boilerplate.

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

## Pre-Registered `v0.4.0` Benchmark Results (`4b57f46`, Dev + Held-Out + Sealed)

All results below were generated from clean pre-registered commit `4b57f46` (`git_dirty = False`, sealed family committed prior at `746bde3`, [`preregistration.json`](preregistration.json) SHA-256 `4a8bb3e7…`, timestamped stdout in [`results/heldout_run.log`](results/heldout_run.log)) spanning **21,600 primary RAG episodes** (`7,200` Dev + `7,200` Held-Out + `7,200` Sealed) plus **21,600 matched-budget sweep episodes** (`B ∈ {180, 260, 350}`) and **1,080 Active Corpus Explorer trials** across all three splits.

### Table 1 (Primary): Matched-Budget Pareto Sweep ($B \in \{180, 260, 350, 1200\}$ Tokens, Held-Out Seeds 1000–1029)

| Policy | $B = 180$ tok | $B = 260$ tok | $B = 350$ tok | $B = 1200$ (Held-Out) | **Sealed (3rd Family)** | Dev ($B=1200$) | Wrong Ans (Held / Sealed) | AURC (Held / Sealed) ↓ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`fisher_rao_retrieval_rag`** | 56.7% / 159 | **85.0%** / 241 | **91.0%** / 325 | **93.7%** / 362 | **93.0%** / 353 | **91.0%** | **17 / 13** | **0.051 / 0.046** |
| **`committee_plus_sheaf`** *(Abl.)* | 58.3% / 160 | 81.8% / 241 | 87.5% / 331 | 89.8% / 376 | 88.8% / 370 | 88.3% | 34 / 34 | 0.073 / 0.107 |
| **`committee_disagreement_rag`** | 58.3% / 160 | 81.2% / 240 | 86.8% / 328 | 89.2% / 373 | 88.5% / 371 | 88.3% | 38 / 36 | 0.112 / 0.125 |
| **`logtoku_dirichlet_rag`** | 56.5% / 159 | 80.0% / 235 | 86.0% / 320 | 88.7% / 360 | 83.0% / 349 | 89.3% | 47 / 73 | 0.248 / 0.372 |
| **`entropy_only_rag`** | 38.3% / 159 | 70.3% / 237 | 78.5% / 326 | 81.3% / 368 | 77.5% / 351 | 82.8% | 52 / 73 | 0.248 / 0.372 |
| **`mind_uncertainty_rag`** | 54.0% / 159 | 70.0% / 233 | 69.8% / 318 | 73.5% / 357 | 69.2% / 346 | 76.5% | 53 / 83 | 0.244 / 0.373 |
| **`c_q_no_cost`** *(Abl.)* | **61.5%** / **146** | 65.2% / **169** | 66.7% / **179** | 67.2% / **183** | 66.8% / **180** | 67.5% | 106 / 105 | 0.317 / 0.397 |
| **`c_q_hybrid_curiosity`** | 60.7% / **147** | 64.0% / **169** | 65.7% / **179** | 66.3% / **184** | 66.2% / **181** | 65.8% | 96 / 98 | 0.317 / 0.397 |
| **`gehc_nlp_belief_shift`** | 55.8% / **141** | 61.8% / **158** | 63.8% / **162** | 64.7% / **163** | 63.8% / **160** | 63.0% | 92 / 102 | 0.308 / 0.421 |
| **`iterative_bm25_naive`** | 27.0% / 139 | 36.2% / 189 | 43.7% / 230 | 44.7% / 245 | 42.3% / 241 | 46.2% | 150 / 159 | 0.282 / 0.356 |
| **`shortest_first_rag`** *(Ctrl)* | 20.0% / 170 | 20.0% / 248 | 20.2% / 331 | 20.7% / 358 | 20.8% / 351 | 23.7% | 0 / 18 | 0.722 / 0.835 |
| **`fixed_topk_cosine`** | 13.2% / 114 | 13.2% / 114 | 13.2% / 114 | 13.2% / 114 | 17.2% / 112 | 21.0% | 165 / 132 | 0.802 / 0.802 |

![Matched-Budget Pareto Curves and Trajectory-Matched EU vs H Ablation](diagrams/budget_pareto_and_ablation.png)

### Table 2: Trajectory-Matched EU vs. Total Entropy ($H$) Ablation & Exact Disagreement Breakdown (Held-Out, $N = 30$)

*(Identical trajectories; both $H$ and EU gates tuned identically on DEV seeds `0–29` and evaluated on Held-Out seeds `1000–1029`. Disagreement counts show exactly WHY EU beats $H$: catching errors $H$ answers wrongly vs. avoiding $H$ over-abstention.)*

| Policy | Dev-Tuned $H$ | Dev-Tuned EU | **$\Delta$ (EU − $H$) [95% Boot CI]** | EU right, $H$ answers **wrong** | EU right, $H$ **over-abstains** | $H$ right, EU wrong |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`fisher_rao_retrieval_rag`** | 86.3% | **93.7%** | **+7.33 pp** `[+6.50, +8.17]` | **60** | 0 | 16 |
| **`committee_plus_sheaf`** | 81.0% | **89.8%** | **+8.83 pp** `[+7.50, +10.17]` | **64** | 0 | 11 |
| **`committee_disagreement_rag`** | 80.3% | **89.2%** | **+8.83 pp** `[+7.67, +10.17]` | **64** | 0 | 11 |
| **`logtoku_dirichlet_rag`** | 81.3% | **88.7%** | **+7.33 pp** `[+6.50, +8.17]` | **60** | 0 | 16 |
| **`entropy_only_rag`** | 81.3% | **88.7%** | **+7.33 pp** `[+6.50, +8.17]` | **60** | 0 | 16 |
| **`mind_uncertainty_rag`** | 73.5% | **88.3%** | **+14.83 pp** `[+13.00, +16.67]` | 0 | **89** | 0 |
| **`gehc_nlp_belief_shift`** | 62.0% | **64.7%** | **+2.67 pp** `[+1.00, +4.50]` | 0 | 25 | 9 |
| **`c_q_no_cost`** | 65.0% | **67.2%** | **+2.17 pp** `[+0.50, +3.83]` | 0 | 25 | 12 |
| **`c_q_hybrid_curiosity`** | 65.2% | 66.3% | +1.17 pp `[-0.67, +3.00]` *(n.s.)* | 0 | 25 | 18 |

*(Sealed 3rd family mirrors this identically: `fisher_rao` / `committee_*` / `logtoku` / `entropy_only` show `H_overabst = 0` and `H_wrong = 62–69`, proving EU genuinely prevents wrong answers on the top 2-doc/step policies, whereas for `mind` and the 1-doc/step policies EU avoids `H` over-abstention.)*

### Table 3: Round-3 Adversarial Perturbation Stress Tests (`S2c`, Held-Out Seeds 1000–1029, Frozen Thresholds)

| Perturbation Probe | `fisher_rao` | `committee` | `logtoku` | `entropy_only` | `mind` | `c_q_hybrid` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`base` (Held-Out macro)** | **93.7%** | 89.2% | 88.7% | 81.3% | 73.5% | 66.3% |
| **`link_c` (unseen Family-C links, macro)** | **93.3%** | 88.0% | 88.3% | 81.7% | 72.2% | 64.7% |
| **`val_c` (unseen Family-C values, macro)** | **92.7%** | 89.8% | 87.7% | 80.8% | 72.2% | 61.8% |
| **`cues_c` (fresh cues, `contradiction_audit`)** | **100.0%** | 98.3% | 75.0% | **100.0%** | 29.2% | 35.0% |
| **`res_prelim` ("This supersedes the preliminary figures.")** | **100.0%** | 97.5% | 75.0% | 75.0% | 25.8% | 38.3% |
| **`true_legacy` ("Crews also retired legacy cabling...")** | **100.0%** | **100.0%** | **100.0%** | **100.0%** | **100.0%** | 86.7% |

![Held-Out Adversarial NLP Curiosity Heatmap](diagrams/calibrated_accuracy_heatmap.png)

![Dev vs Held-Out vs Sealed Generalization and Contradiction vs Abstention](diagrams/regime_bars_and_abstention.png)

---

### Table 4: Active Corpus Explorer & Sheaf Contradiction Auditor (Held-Out & Sealed, $N = 30$, 45% Budget)

With **neutral shared titles**, **native non-doubled lengths**, **zero shared padding pool**, and **structural back-reference resolution**:

| Strategy | `contradiction_audit` Resolved $H^1$ (Held-Out / Sealed) ↑ | `boilerplate_noisy_tv` Unique Claims (Held-Out / Sealed) ↑ | `boilerplate_noisy_tv` Boilerplate Read (Held-Out / Sealed) ↓ | Noise $p_{\text{holm}}$ vs `c_q_active` (Held / Sealed) |
| :--- | :---: | :---: | :---: | :---: |
| **`c_q_active` (Ours)** | **2.93** / 2.33 *(Dev: 2.53)* | **17.80 / 17.37** *(Dev: 17.47)* | **18.4% / 18.9%** *(Dev: 18.8%)* | — |
| **`tfidf_novelty`** | 2.17 / 2.13 *(p=4.78e-4 / 0.315)* | 11.87 / 11.53 | 45.7% / 47.2% *(Noisy TV trap!)* | `7.13e-6` / `6.44e-6` |
| **`longest_first`** | 1.27 / **2.60** *(p=1.59e-5 / 0.315)* | 11.60 / 11.73 | 44.3% / 44.1% | `7.13e-6` / `6.44e-6` |
| **`sequential`** | 1.23 / 1.30 | 12.40 / 13.13 | 43.2% / 40.0% | `7.13e-6` / `6.44e-6` |
| **`random`** | 1.03 / 1.20 | 13.00 / 12.97 | 40.2% / 40.7% | `7.13e-6` / `6.44e-6` |
| **`shortest_first`** | 0.97 / 0.33 | 14.03 / 13.23 | 39.0% / 42.5% | `7.13e-6` / `6.44e-6` |

*(Honest scope note: on `boilerplate_noisy_tv`, `c_q_active` cuts noise by more than half across ALL 3 splits (`18.4–18.9%` vs `45.7–49.8%` `tfidf_novelty` and `37.0–44.3%` others, all $p_{\text{holm}} \le 8.02 \times 10^{-6}$). On `contradiction_audit`, `c_q_active` beats all 5 baselines on Held-Out (`2.93` vs `0.97–2.17`, $p_{\text{holm}} \le 4.78 \times 10^{-4}$), and beats `sequential`/`random`/`shortest_first` on Sealed while tying `tfidf_novelty` (`2.13`) and `longest_first` (`2.60`, $p_{\text{holm}} = 0.315$).)*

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
ecnlp query "What latency did Helios Protocol achieve?" --corpus ./docs --method fisher_rao_retrieval_rag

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

- **Adversarial Audit Log ([ADVERSARIAL_AUDIT.md](ADVERSARIAL_AUDIT.md)):** Full four-round audit history (`Pre-release` → `Round 1` [recommendations.md](recommendations.md) → `Round 2` [recommendations2.md](recommendations2.md) → `Round 3` [recommendations3.md](recommendations3.md)) with verbatim citations and 44/44 permanent regression tests.
- **Lessons Learned ([LESSONS_LEARNED.md](LESSONS_LEARNED.md)):** Cross-testbed synthesis across **46,445 benchmark trials** (2,165 RL + 43,200 NLP RAG + 1,080 active-auditor) and **12 adversarial audit rounds**.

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

*Research scope note: All 43,200 RAG episodes and 1,080 active-auditor trials come from procedurally generated, deterministic multi-hop technical corpora with a deterministic syntax-agnostic clause extractor (no LLM API calls required). While hardened across three external adversarial audit rounds and evaluated on a sealed 3rd template family committed prior to code changes, transferring these findings to messy open-world prose with generative LLMs remains an open next step.*
