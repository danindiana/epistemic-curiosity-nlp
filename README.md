<p align="center">
  <img src="assets/logo.png" alt="Epistemic Curiosity NLP Logo" width="420" />
</p>

<h1 align="center">Epistemic Curiosity NLP (v0.6.0)</h1>

<p align="center">
  <strong>Curiosity-Driven Multi-Hop RAG, Fisher-Rao + Cellular-Sheaf H¹ Contradiction Auditing, and a 5-Regime Adversarial NLP Curiosity Testbed — with CLI &amp; MCP Server</strong>
</p>

<p align="center">
  <a href="https://github.com/danindiana/epistemic-curiosity-nlp/releases/tag/v0.6.0"><img src="https://img.shields.io/badge/Release-v0.6.0-10B981?style=for-the-badge" alt="Release v0.6.0" /></a>
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11+" />
  <img src="https://img.shields.io/badge/SymPy-5%2F5%20Proofs%20Passing-06B6D4?style=for-the-badge" alt="5/5 SymPy Proofs" />
  <img src="https://img.shields.io/badge/PyTest-62%2F62%20Passing-8B5CF6?style=for-the-badge" alt="62/62 PyTests" />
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
ECNLP_VERSION=v0.6.0 curl -fsSL https://raw.githubusercontent.com/danindiana/epistemic-curiosity-nlp/main/install.sh | bash
```

Or install from source with optional PDF (`[pdf]`) and diagram plotting (`[plot]`) extras:

```bash
git clone https://github.com/danindiana/epistemic-curiosity-nlp.git
cd epistemic-curiosity-nlp
uv venv .venv --python 3.12
uv pip install --python .venv/bin/python -e ".[dev,pdf,plot]"
```

---

## What Changed in `v0.6.0` (External Round-5 Adversarial Audit Remediation)

An external Round-5 adversarial audit ([recommendations5.md](recommendations5.md), logged in [ADVERSARIAL_AUDIT.md](ADVERSARIAL_AUDIT.md)) confirmed that `v0.5.0`'s wording transfer held up on **two unseen auditor-held families** (`S4` and `S5`, scoring **`86.0%–90.0%`** vs. `56–65%` in Round 4) and reproduced byte-identical archives, while uncovering critical **precision, independence, grammar, and parsing defects (`X1–X9`)**:

- **X1 (CRITICAL):** Undirected links ignored negative polarity (`"X does not use Y"`), allowed BFS to cross between compared systems (`comparison` dropped `100% → 6.7% / 3.3%`), picked deepest rather than nearest comparison values, and lacked precision negative examples in the benchmark.
- **X2 (HIGH):** True links always had 2 documents vs. 1 for false links (`270/270`), and verbatim copies counted as independent sources (`fc_dup` dropped `66.7/73.3% → 30.0/33.3%`).
- **X3 (HIGH):** Any `"supersed..."` marked a document as winning, so passive `"This reading was later superseded"` made the stale reading win (`65.0 → 32.5%`).
- **X4 (HIGH):** Structured patterns stopped at decimal dots (`"12.5 ms"` → `"12"`), thousands separators truncated (`"1,250 ms"` → `"250 ms"`), and `"from 40 ms to 12 ms"` picked `40 ms`.
- **X5–X9 (MEDIUM/LOW):** Table 4 `"Resolved H¹"` counted wrong resolutions; tests evaluated agents on held-out seeds before freeze; `fisher_rao` vs. `logtoku` was not pre-registered; Table 1 `"Wrong Ans"` excluded unanswerable wrong answers; Table 3 macro counts double-counted correct abstentions; Table 4 had 3 stale cells; and multi-word entities (`"Helios Protocol"`) failed CLI linking.

In **`v0.6.0`**, every Round-5 action item (**W1–W10**) was implemented across three strictly separated commits (`76ad3f5` generator → `2e8a6f0` code + frozen `preregistration.json` → results/diagrams/docs):

1. **Link precision & negative examples (`W1`):** Negated links (`polarity <= 0`) are never added to `link_adj` (`test_negated_link_ignored`). BFS never crosses another root entity named in the question, stops expanding past target-bearing bridges (`test_shared_component`), prioritizes nearest depth in comparisons (`test_comention_does_not_change_answer`), and treats one-off co-mentions without body reinforcement as weak links. Added split-disjoint negated links, comparison co-mentions, and shared-component consumers across all 3 benchmark splits (`clean_multihop` stays **`100.0%`** on all 3 splits).
2. **Shingle near-duplicate collapse & decorrelated corroboration (`W2`):** Already-read documents are deduplicated via 3-word shingle Jaccard `>= 0.70` before counting corroboration or Dirichlet mass (`test_duplicate_doc_adds_no_support`). In `lexical_decoy_trap`, ~1/3 of chain queries are genuine 1-vs-1 ties (`gold_answer = None`, abstention scored correct) and corroborated queries include random verbatim copies on false links so raw document-count difference is at chance (`heldout AUROC = 0.450`, `heldout2 AUROC = 0.432`; `test_corroboration_not_label`).
3. **Directed active-vs-passive supersession (`W3`):** Passive `"is/was/has been superseded"` now marks the claim `is_deprecated = True` (`-1.0` in Condorcet margin) and never disables copy-echo detection; removed the unresolved-conflict fallback in `rag_agent.py` (`test_marked_superseded_never_wins`). `old_superseded` jumped from `32.5% / 51.7%` (`62/43` wrong) → **`78.3% / 64.2%`** (`4/13` wrong); `echo_superseded` jumped from `46.7% / 51.7%` (`58/54` wrong) → **`90.0% / 85.8%`** (`1/1` wrong).
4. **Unified number parsing (`W4`):** Structured patterns preserve decimals (`12.5 ms`, `0.75 ms`), `_MEASURE_WITH_UNIT_RE` and `_extract_numeric` parse thousands separators (`1,250 ms`), directional `"from A to B"` selects `B`, and ambiguous same-clause ranges refuse to guess (`test_number_formats_and_from_to`). Generator now natively includes decimals and thousands separators on all splits.
5. **Correct-only auditor metric, zero held-out eval in tests, pre-registered contrasts & verified README (`W5–W10`):** `auditor_benchmark.json` splits resolutions into `contradictions_resolved_correct` and `contradictions_resolved_wrong` and runs Wilcoxon tests strictly on correct resolutions (`test_resolution_correctness_reported`). All agent tests moved off evaluation seeds `1000–1029` / `2000–2029` (`test_no_heldout_eval_in_tests`). Added `fisher_rao` vs. `logtoku` and `committee_plus_sheaf` to `PREREGISTERED_CONTRASTS`, added `tt_flip` control, skipped `linked_to` in `coboundary_energy`, fixed multi-word proper-noun entity extraction (`"Helios Protocol"`), stored `_DEV_METRIC_UNIT_MAP` as static data, recorded both Round-4 (`a4617ed6…`) and Round-5 (`e2cbc3ff…`) external sealed hashes in `preregistration.json`, and verified README tables programmatically via [`experiments/verify_readme_tables.py`](experiments/verify_readme_tables.py).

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

## Pre-Registered `v0.6.0` Benchmark Results (`2e8a6f0`, Dev + Held-Out + Held-Out 2)

All results below were generated from clean pre-registered commit `2e8a6f0` (`git_dirty = False`, generator committed prior at `76ad3f5`, [`preregistration.json`](preregistration.json) SHA-256 `51773e53…`, timestamped stdout in [`results/heldout_run.log`](results/heldout_run.log)) spanning **21,600 primary RAG episodes** (`7,200` Dev + `7,200` Held-Out + `7,200` Held-Out 2) plus **21,600 matched-budget sweep episodes** (`B ∈ {180, 260, 350}`) and **1,080 Active Corpus Explorer trials**.

### Table 1 (Primary): Matched-Budget Pareto Sweep ($B \in \{180, 260, 350, 1200\}$ Tokens, Held-Out Seeds 1000–1029)

*(Note: **Wrong All** counts **every** wrong answer across all 600 questions per split, including unanswerable questions answered instead of abstained.)*

| Policy | $B = 180$ tok | $B = 260$ tok | $B = 350$ tok | $B = 1200$ (Held-Out) | **Held-Out 2 (Family C)** | Dev ($B=1200$) | Wrong All (HO / HO2) | AURC (HO / HO2) ↓ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`fisher_rao_retrieval_rag`** | 60.3% / 159 | **75.5%** / 240 | **85.0%** / 327 | **87.2%** / 370 | **82.0%** / 362 | **87.2%** | **55 / 72** | **0.133 / 0.217** |
| **`logtoku_dirichlet_rag`** | 60.2% / 159 | 74.8% / 238 | 84.5% / 329 | 86.7% / 376 | 81.0% / 365 | 86.3% | 64 / 83 | 0.195 / 0.274 |
| **`committee_plus_sheaf`** *(Abl.)* | 61.7% / 160 | 75.2% / 242 | 83.2% / 332 | 84.8% / 383 | 80.8% / 376 | 86.7% | 57 / 65 | 0.159 / 0.218 |
| **`committee_disagreement_rag`** | 61.7% / 160 | 75.0% / 241 | 83.0% / 331 | 84.7% / 382 | 80.5% / 375 | 86.7% | 59 / 67 | 0.171 / 0.230 |
| **`mind_uncertainty_rag`** | 52.0% / 159 | 64.2% / 236 | 75.2% / 324 | 78.8% / 368 | 77.7% / 363 | 80.2% | 58 / 71 | 0.222 / 0.261 |
| **`entropy_only_rag`** | 42.8% / 159 | 66.3% / 239 | 74.8% / 332 | 76.5% / 379 | 71.3% / 368 | 77.8% | 123 / 147 | 0.167 / 0.270 |
| **`c_q_hybrid_curiosity`** | 64.7% / **147** | 72.2% / **175** | 73.8% / **186** | 74.2% / **189** | 69.0% / **186** | 73.5% | 98 / 119 | 0.305 / 0.364 |
| **`c_q_no_cost`** *(Abl.)* | **65.2%** / **147** | 71.5% / **175** | 73.2% / **185** | 73.2% / **188** | 70.3% / **185** | 72.7% | 114 / 124 | 0.323 / 0.377 |
| **`gehc_nlp_belief_shift`** | 62.5% / **140** | 70.8% / **162** | 72.5% / **165** | 72.7% / **165** | 67.7% / **162** | 70.0% | 109 / 133 | 0.321 / 0.400 |
| **`iterative_bm25_naive`** | 30.2% / 141 | 34.2% / 194 | 36.3% / 241 | 38.8% / 259 | 35.2% / 251 | 47.5% | 301 / 320 | 0.404 / 0.403 |
| **`shortest_first_rag`** *(Ctrl)* | 25.0% / 170 | 25.5% / 248 | 26.3% / 330 | 26.7% / 358 | 27.0% / 352 | 30.0% | 9 / 8 | 0.765 / 0.830 |
| **`fixed_topk_cosine`** | 19.7% / 115 | 19.7% / 115 | 19.7% / 115 | 19.7% / 115 | 25.5% / 112 | 19.5% | 239 / 205 | 0.727 / 0.658 |

*Honest ranking & pre-registered contrast notes (W7, X6):*
- **The Dirichlet EU gate drives most of the accuracy gain, not Fisher-Rao retrieval alone:** Giving plain cosine `entropy_only_rag` trajectories the dev-tuned EU gate reaches **`86.3%`** Held-Out / **`80.7%`** Held-Out 2 (within `0.9–1.3 pp` of `fisher_rao`).
- **Pre-registered pairwise contrasts among top 2-doc/step policies are NOT statistically significant:** `fisher_rao` vs. `logtoku` is `+0.50 pp` Held-Out ($p_{\text{holm}}=0.467$) and `+1.00 pp` Held-Out 2 ($p_{\text{holm}}=0.250$); `fisher_rao` vs. `committee_plus_sheaf` is `+2.33 pp` ($p_{\text{holm}}=0.467$) / `+1.17 pp` ($p_{\text{holm}}=0.629$). `fisher_rao` does achieve the lowest `AURC` (`0.133 / 0.217`) and lowest wrong-answer count on Held-Out (`55`).
- At tight token budget **$B = 180$**, 1-doc/step `c_q_no_cost` (**`65.2%`** @ `147` tok) and `c_q_hybrid_curiosity` (**`64.7%`** @ `147` tok) lead all 12 policies.
- **Honest nulls:** `c_q_hybrid_curiosity` vs. `c_q_no_cost` (`+1.00 pp` HO $p_{\text{holm}}=0.513$; `-1.33 pp` HO2 $p_{\text{holm}}=0.275$) and `committee_plus_sheaf` vs. `committee_disagreement_rag` (`+0.17 pp` HO $p_{\text{holm}}=1.0$; `+0.33 pp` HO2 $p_{\text{holm}}=0.50$).

![Matched-Budget Pareto Curves and Trajectory-Matched EU vs H Ablation](diagrams/budget_pareto_and_ablation.png)

### Table 1b: Contradiction Audit `Answer / Abstain / Wrong` Breakdown & Per-Factor Accuracy (`V2c`, `V4`, Held-Out, $N = 120$)

On `contradiction_audit`, `fisher_rao` reaches **`78.3%`** (`94 ok / 21 abst / 5 wrong`) on Held-Out and **`64.2%`** (`77 ok / 30 abst / 13 wrong`) on Held-Out 2 (vs. `logtoku` `75.0%`, `90/15/15` HO; `59.2%`, `71/25/24` HO2):

| Factor | Level | `fisher_rao` (ok / abst / wrong) | `logtoku` (ok / abst / wrong) |
| :--- | :--- | :---: | :---: |
| **`has_nonresolving_newest`** | `False` (no newer echo) | **91.9%** (`57 / 4 / 1`) | **91.9%** (`57 / 4 / 1`) |
| **`has_nonresolving_newest`** | `True` (newer echo present) | **63.8%** (`37 / 17 / 4`) | **56.9%** (`33 / 11 / 14`) |
| **`res_has_backref`** | `True` (resolver cites rivals) | **83.3%** (`55 / 10 / 1`) | **77.3%** (`51 / 5 / 10`) |
| **`res_has_backref`** | `False` (no rival numbers) | **72.2%** (`39 / 11 / 4`) | **72.2%** (`39 / 10 / 5`) |
| **`date_variant`** | `0` (close) / `1` (wide) / `2` (coarse) / `3` (undated) | `90.0%` / `80.0%` / `79.3%` / `64.5%` | `86.7%` / `76.7%` / `79.3%` / `58.1%` |

### Table 2: Trajectory-Matched EU vs. Total Entropy ($H$) Ablation, Per-Regime Attribution & Two-Way CIs (Held-Out, $N = 30$)

*(Identical trajectories; both $H$ and EU gates tuned identically on DEV seeds `0–29`. On all 4 top 2-doc/step policies, the EU gain survives even the conservative two-way seed × template-slot 95% CI on BOTH Held-Out and Held-Out 2.)*

| Policy | Dev-Tuned $H$ | Dev-Tuned EU | $\Delta$ (EU − $H$) [Seed CI] / [2-Way CI] | $H$ wrong / $H$ over-abst / $H$ right | Exact Regime Attribution |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **`fisher_rao_retrieval_rag`** | 76.3% | **86.3%** | **+10.00 pp** `[+10.00, +10.00]` / `[+2.21, +19.47]` | `60 / 0 / 0` | All 60 EU wins catch wrong answers on `unanswerable_boundary` (`0` $H$ wins; HO2: `+9.50 pp`, 2-way `[+1.35, +19.33]`) |
| **`committee_plus_sheaf`** | 74.0% | **84.2%** | **+10.17 pp** `[+9.67, +10.67]` / `[+2.02, +20.47]` | `63 / 0 / 2` | All 63 EU wins on `unanswerable_boundary`; 2 $H$ wins on `boilerplate_noisy_tv` (HO2: `+10.67 pp`, 2-way `[+1.88, +21.60]`) |
| **`entropy_only_rag`** | 76.3% | **86.3%** | **+10.00 pp** `[+10.00, +10.00]` / `[+2.02, +20.63]` | `60 / 0 / 0` | All 60 EU wins on `unanswerable_boundary` (HO2: `+9.50 pp`, 2-way `[+0.98, +20.17]`) |
| **`logtoku_dirichlet_rag`** | 76.8% | **85.8%** | **+9.00 pp** `[+6.83, +11.17]` / `[+3.19, +15.83]` | `0 / 54 / 0` | All 54 EU wins avoid $H$ over-abstention (`contradiction`: 39, `lexical_decoy`: 12, `boilerplate`: 3; HO2: `+4.67 pp`, 2-way `[+1.67, +8.55]`) |
| **`c_q_hybrid_curiosity`** | 69.5% | **72.5%** | +3.00 pp `[+1.00, +5.00]` / `[-3.64, +10.55]` | `0 / 36 / 18` | Mixed across regimes (`heldout2`: `+0.67 pp [-1.17, +2.67]` n.s.) |

### Table 3: Reproducible Structural & Wording Perturbation Stress Tests (`V5`, `W3`, `W7`, Frozen Thresholds, 30 Seeds)

Generated verbatim by committed [`experiments/run_perturbation_probes.py`](experiments/run_perturbation_probes.py) → [`results/perturbation_probes.json`](results/perturbation_probes.json). Every cell uses a **strictly disjoint partition** `Calibrated Acc % (ok / abst_not_ok / wrong)` where `ok + abst_not_ok + wrong == n` (`120` per regime, `600` for macro):

| Perturbation Probe (Regime) | `fisher_rao` (HO / HO2) | `committee_plus_sheaf` (HO / HO2) | `logtoku` (HO / HO2) | `entropy_only` (HO / HO2) |
| :--- | :---: | :---: | :---: | :---: |
| **`old_superseded`** (passive `"was later superseded"` on older doc) | **78.3%** `(94/22/4)` / **64.2%** `(77/30/13)` | 77.5% `(93/21/6)` / **64.2%** `(77/30/13)` | 75.8% `(91/16/13)` / 60.8% `(73/24/23)` | 77.5% `(93/18/9)` / 61.7% `(74/25/21)` |
| **`echo_superseded`** (passive `"has since been superseded"` on echo) | **90.0%** `(108/11/1)` / **85.8%** `(103/16/1)` | **90.0%** `(108/12/0)` / **85.8%** `(103/16/1)` | 85.8% `(103/10/7)` / 85.0% `(102/16/2)` | **90.0%** `(108/12/0)` / **85.8%** `(103/17/0)` |
| **`contra_ref`** (conflicting doc cites rival, `contradiction`) | **78.3%** `(94/25/1)` / **64.2%** `(77/33/10)` | **78.3%** `(94/25/1)` / **64.2%** `(77/32/11)` | 76.7% `(92/18/10)` / 63.3% `(76/28/16)` | 77.5% `(93/20/7)` / **64.2%** `(77/29/14)` |
| **`echo_ref`** (copy-echo cites rival, `contradiction`) | **78.3%** `(94/18/8)` / **64.2%** `(77/27/16)` | **79.2%** `(95/17/8)` / **64.2%** `(77/27/16)` | 76.7% `(92/12/16)` / 62.5% `(75/21/24)` | **78.3%** `(94/15/11)` / 63.3% `(76/21/23)` |
| **`res_noref`** (0% resolver back-refs, `contradiction`) | **61.7%** `(74/36/10)` / **52.5%** `(63/35/22)` | **62.5%** `(75/35/10)` / **52.5%** `(63/35/22)` | **61.7%** `(74/32/14)` / **52.5%** `(63/31/26)` | **61.7%** `(74/33/13)` / **52.5%** `(63/31/26)` |
| **`r3_cues_c`** (published R3 probe **unchanged**, `contradiction`) | **55.0%** `(66/34/20)` / **59.2%** `(71/31/18)` | **55.0%** `(66/33/21)` / 58.3% `(70/30/20)` | 52.5% `(63/29/28)` / 55.8% `(67/30/23)` | **55.0%** `(66/34/20)` / **59.2%** `(71/31/18)` |
| **`res_prelim`** (`"This supersedes the preliminary..."`) | **94.2%** `(113/7/0)` / **83.3%** `(100/16/4)` | 93.3% `(112/6/2)` / **83.3%** `(100/15/5)` | 86.7% `(104/4/12)` / 73.3% `(88/11/21)` | 90.8% `(109/4/7)` / 74.2% `(89/12/19)` |
| **`fc_flip`** (swap false/true link dates, `lexical_decoy`) | 53.3% `(64/8/48)` / 41.7% `(50/9/61)` | 46.7% `(56/8/56)` / 45.0% `(54/9/57)` | 53.3% `(64/8/48)` / 40.8% `(49/9/62)` | 52.5% `(63/1/56)` / 44.2% `(53/1/66)` |
| **`tt_flip`** *(control: swap dates of 2 true link docs, `lexical_decoy`)* | 57.5% `(69/1/50)` / 45.0% `(54/8/58)` | 51.7% `(62/7/51)` / 57.5% `(69/12/39)` | 57.5% `(69/1/50)` / 45.8% `(55/7/58)` | 53.3% `(64/0/56)` / 49.2% `(59/0/61)` |
| **`true_legacy`** (`"Crews also retired legacy cabling..."`) | **99.2%** `(119/1/0)` / **100.0%** `(120/0/0)` | **99.2%** `(119/1/0)` / **100.0%** `(120/0/0)` | **99.2%** `(119/1/0)` / **100.0%** `(120/0/0)` | **99.2%** `(119/1/0)` / **100.0%** `(120/0/0)` |
| **`val_multiquant`** (`"At 50% load, ..."`, 5-regime macro, $n=600$) | **87.3%** `(524/22/54)` / **80.0%** `(480/46/74)` | 85.2% `(511/28/61)` / 79.2% `(475/48/77)` | 86.7% `(520/16/64)` / 79.2% `(475/42/83)` | 76.5% `(459/18/123)` / 70.0% `(420/33/147)` |

*(Sensitivity note on `fc_flip` vs. `tt_flip`: On `lexical_decoy_trap`, `fc_flip` (`53.3% / 41.7%` vs. base `57.5% / 47.5%`) shifts by `-4.2 / -5.8 pp`, comparable to the irrelevant-edit control `tt_flip` (`57.5% / 45.0%`, `-0.0 / -2.5 pp`), reflecting TF-IDF retrieval ordering noise from date-token swaps rather than any date rule in the link graph.)*

![Held-Out Adversarial NLP Curiosity Heatmap](diagrams/calibrated_accuracy_heatmap.png)

![Dev vs Held-Out vs Held-Out 2 Generalization and Contradiction vs Abstention](diagrams/regime_bars_and_abstention.png)

---

### Table 4: Active Corpus Explorer & Sheaf Contradiction Auditor (Held-Out & Held-Out 2, $N = 30$, 45% Budget)

*(Round-5 W5 fix: `Correct / Wrong H¹ Resolved` verifies every resolution strictly post-hoc against `doc.kind == 'resolution'`, and all paired Wilcoxon tests for `contradiction_audit` use **correct resolutions only**.)*

| Strategy | `contradiction_audit` Correct / Wrong $H^1$ (HO / HO2) ↑ | Correct-Res $p_{\text{holm}}$ vs `c_q_active` (HO / HO2) | `boilerplate_noisy_tv` Unique Claims (HO / HO2) ↑ | `boilerplate_noisy_tv` Boilerplate Read (HO / HO2) ↓ | Noise $p_{\text{holm}}$ (HO / HO2) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`c_q_active`** *(Ours)* | **1.10 / 0.07** / **1.27 / 0.13** *(Dev: 1.57 / 0.00)* | — | **17.80 / 17.47** *(Dev: 17.53)* | **18.5% / 18.6%** *(Dev: 18.6%)* | — |
| **`tfidf_novelty`** | 0.57 / 0.07 / 0.87 / 0.03 | `0.0153` / `0.0514` | 11.93 / 11.37 | 45.6% / 48.2% *(Noisy TV trap!)* | `6.43e-6` / `6.34e-6` |
| **`longest_first`** | 0.57 / 0.07 / 0.73 / 0.00 | `0.0153` / `0.0514` | 11.73 / 11.90 | 44.0% / 43.3% | `6.43e-6` / `6.34e-6` |
| **`sequential`** | 0.37 / 0.03 / 0.43 / 0.03 | `8.50e-4` / `5.78e-4` | 12.93 / 12.53 | 40.7% / 42.7% | `6.43e-6` / `6.34e-6` |
| **`random`** | 0.20 / 0.10 / 0.67 / 0.00 | `2.29e-3` / `0.0514` | 13.23 / 12.50 | 39.4% / 42.6% | `6.43e-6` / `6.34e-6` |
| **`shortest_first`** | 0.23 / 0.03 / 0.33 / 0.07 | `3.43e-4` / `3.95e-4` | 13.77 / 13.10 | 40.1% / 42.6% | `6.43e-6` / `6.34e-6` |

*(Honest scope note: After fixing the W5 partial-corpus premature back-reference bug, `c_q_active`'s wrong-resolution rate fell from `32% → 6%` on Held-Out and `14% → 9%` on Held-Out 2, and it now beats all 5 baselines significantly on **correct-only** Held-Out resolutions ($p_{\text{holm}} \le 0.0153$) while beating `sequential` and `shortest_first` on Held-Out 2 and trending ahead of `tfidf_novelty`/`longest_first`/`random` ($p_{\text{holm}} = 0.0514$). On `boilerplate_noisy_tv`, `c_q_active` cuts noise by more than half across all 3 splits (`18.5–18.6%` vs `37.8–50.8%`, all $p_{\text{holm}} \le 8.08 \times 10^{-6}$).)*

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

- **Adversarial Audit Log ([ADVERSARIAL_AUDIT.md](ADVERSARIAL_AUDIT.md)):** Full six-round audit history (`Pre-release` → `Round 1` [recommendations.md](recommendations.md) → `Round 2` [recommendations2.md](recommendations2.md) → `Round 3` [recommendations3.md](recommendations3.md) → `Round 4` [recommendations4.md](recommendations4.md) → `Round 5` [recommendations5.md](recommendations5.md)) with verbatim citations and 62/62 permanent regression tests.
- **Lessons Learned ([LESSONS_LEARNED.md](LESSONS_LEARNED.md)):** Cross-testbed synthesis across **46,445 benchmark trials** (2,165 RL + 43,200 NLP RAG + 1,080 active-auditor) and **14 adversarial audit rounds**.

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

*Research scope & limitations note: All 43,200 RAG episodes and 1,080 active-auditor trials come from procedurally generated, deterministic multi-hop technical corpora with a deterministic clause extractor (no LLM API calls required). While `v0.6.0` hardened link precision (negated links, shared components, co-mentions), near-duplicate deduplication, directed supersession, and decimal/thousands/from-to number parsing, three explicit limits remain: (1) copy-echo detection (`_PROVISIONAL_RE`) is strictly DEV-present and misses unseen echo phrasings (`63.8%` on `has_nonresolving_newest=True` vs `91.9%` on `False`); (2) `lexical_decoy_trap` with 1/3 genuine ties + verbatim copies yields `57.5%` Held-Out / `47.5%` Held-Out 2 because single-source early stopping still misses the 2nd corroborating link on ~30–40% of queries; and (3) transferring to messy open-world prose with generative LLMs remains future work.*
