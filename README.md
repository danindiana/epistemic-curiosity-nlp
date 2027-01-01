<p align="center">
  <img src="assets/logo.png" alt="Epistemic Curiosity NLP Logo" width="420" />
</p>

<h1 align="center">Epistemic Curiosity NLP (v0.5.0)</h1>

<p align="center">
  <strong>Curiosity-Driven Multi-Hop RAG, Fisher-Rao + Cellular-Sheaf H¹ Contradiction Auditing, and a 5-Regime Adversarial NLP Curiosity Testbed — with CLI &amp; MCP Server</strong>
</p>

<p align="center">
  <a href="https://github.com/danindiana/epistemic-curiosity-nlp/releases/tag/v0.5.0"><img src="https://img.shields.io/badge/Release-v0.5.0-10B981?style=for-the-badge" alt="Release v0.5.0" /></a>
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11+" />
  <img src="https://img.shields.io/badge/SymPy-5%2F5%20Proofs%20Passing-06B6D4?style=for-the-badge" alt="5/5 SymPy Proofs" />
  <img src="https://img.shields.io/badge/PyTest-51%2F51%20Passing-8B5CF6?style=for-the-badge" alt="51/51 PyTests" />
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
ECNLP_VERSION=v0.5.0 curl -fsSL https://raw.githubusercontent.com/danindiana/epistemic-curiosity-nlp/main/install.sh | bash
```

Or install from source with optional PDF (`[pdf]`) and diagram plotting (`[plot]`) extras:

```bash
git clone https://github.com/danindiana/epistemic-curiosity-nlp.git
cd epistemic-curiosity-nlp
uv venv .venv --python 3.12
uv pip install --python .venv/bin/python -e ".[dev,pdf,plot]"
```

---

## What Changed in `v0.5.0` (External Round-4 Adversarial Audit Remediation)

An external Round-4 adversarial audit ([recommendations4.md](recommendations4.md), logged in [ADVERSARIAL_AUDIT.md](ADVERSARIAL_AUDIT.md)) verified byte-identical gzip archive reproduction (`mtime=0`), clean three-commit separation (`git_dirty=False`), and correct EU-vs-$H$ disagreement counts, while catching three deeper shortcuts in `v0.4.0`:

- **U1 (CRITICAL):** Link direction relied on `_ACTIVE_PROVIDER_VERB_RE` (containing held-out/sealed/Round-3-probe verbs) and `_LOCATIVE_PREFIX_RE`; multi-quantity value clauses (`"At 50% load, ..."`) failed extraction; and the in-repo `"sealed"` split was visible to the implementer.
- **U2 (CRITICAL):** Structural back-references (`{val_c1} and {val_c2}`) were planted in 12/12 resolver templates and 0/24 contradiction/echo templates, acting as a perfect label; README Table 3's `cues_c = 100%` did not match the unchanged Round-3 probe (`50.8%`).
- **U3 (HIGH):** False-chain links in `lexical_decoy_trap` were dated strictly before true links in 270/270 cases, and `_compute_belief_state` kept the newest competing link even when the question did not ask for the latest.
- **U4–U6 (MEDIUM/LOW):** Contradiction template, date variant, and echo presence were confounded on `(seed+q)%4`; `fisher_rao` vs `logtoku` (+5.0/+10.0 pp in `v0.4.0`) came from stopping depth on 1–2 slots with unrecognized copy-echoes; and regex introspection missed helper regexes.

In **`v0.5.0`**, every Round-4 action item (**V1–V7**) was implemented across three strictly separated commits (`eba1baf` generator → `e035ba1` code + frozen `preregistration.json` → results/diagrams/docs):

1. **Undirected link graph + DEV-learned multi-quantity extraction (`V1`):** Deleted `_ACTIVE_PROVIDER_VERB_RE`, `_LOCATIVE_PREFIX_RE`, and `_PASSIVE_BY_RE` completely. Two-entity link clauses emit undirected `linked_to` edges traversed from the question root entity with zero verb lists (`test_link_direction_not_list_based`). Multi-quantity value clauses select the target measurement using a metric-to-unit mapping learned strictly from DEV value sentences plus comma sub-clause locality (`test_multi_quantity_value_clause`). Renamed the in-repo `"sealed"` split to `heldout2` (`V1c`) and recorded the external auditor-held sealed family hash (`SHA-256: a4617ed68d82d9cc3ef0cd9ac8f1300145fd728d260bd8704e5db6116d90c4f4`) in [`preregistration.json`](preregistration.json) (`V1d`).
2. **Decorrelated back-references + pairwise Condorcet weighted resolution (`V2`):** In the generator (`eba1baf`), ~50% of resolvers omit rival numbers while ~50% of conflicting reports and copy-echoes mention a rival value (`P(ref|res) ∈ [0.475, 0.558]`, `P(ref|nonres) ∈ [0.500, 0.547]`; `test_backref_not_label`). `SheafConsistencyAuditor._superseding_claims` now uses pairwise Condorcet evidence dominance combining non-copy status, explicit DEV `"supersed..."` cues, targeted rival back-references (citing a 3rd value grants zero credit against another rival), and recency only when `prefer_latest=True` and both docs are dated. Unseparated conflicts remain unresolved and trigger abstention (`test_contra_ref_does_not_flip_answer`).
3. **Decorrelated false-chain dates + independent corroboration (`V3`):** False-link and true-link dates are sampled independently (`false_older` = `47/90`, `46/90`, `49/90`; pairwise feature classifier AUROC `0.476` held-out / `0.515` held-out 2, `<= 0.65`; `test_false_chain_pairwise_features`). Deleted date-based link supersession; true contested links carry a second independent corroborating document from the same template pool, making `fc_flip` (date swap) invariant (`test_fc_flip_invariance`, **0.0 pp** shift on `fisher_rao`).
4. **Orthogonally crossed factors, full regex introspection & committed probe script (`V4–V6`):** Contradiction `(res_tmpl, date_variant, has_echo)` factors are orthogonally crossed across 32 cells (`test_generator_factors_crossed`); `analysis.py` reports contradiction `answer / abstain / wrong` counts, per-factor breakdowns, per-regime EU-vs-$H$ attribution, and two-way (seed × slot) bootstrap CIs; `test_extractor_not_fitted_to_heldout` introspects every compiled `re.Pattern` in `auditor.py` and `rag_agent.py` (deleting the 4 non-DEV words from `_SPECULATIVE_CLAUSE_RE` and `"refuted"` from `_NEGATION_RE`); and all Table 3 stress-test numbers come verbatim from committed [`experiments/run_perturbation_probes.py`](experiments/run_perturbation_probes.py).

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

## Pre-Registered `v0.5.0` Benchmark Results (`e035ba1`, Dev + Held-Out + Held-Out 2)

All results below were generated from clean pre-registered commit `e035ba1` (`git_dirty = False`, generator committed prior at `eba1baf`, [`preregistration.json`](preregistration.json) SHA-256 `23c5841d…`, timestamped stdout in [`results/heldout_run.log`](results/heldout_run.log)) spanning **21,600 primary RAG episodes** (`7,200` Dev + `7,200` Held-Out + `7,200` Held-Out 2) plus **21,600 matched-budget sweep episodes** (`B ∈ {180, 260, 350}`) and **1,080 Active Corpus Explorer trials**.

### Table 1 (Primary): Matched-Budget Pareto Sweep ($B \in \{180, 260, 350, 1200\}$ Tokens, Held-Out Seeds 1000–1029)

| Policy | $B = 180$ tok | $B = 260$ tok | $B = 350$ tok | $B = 1200$ (Held-Out) | **Held-Out 2 (Family C)** | Dev ($B=1200$) | Wrong Ans (Held / HO2) | AURC (Held / HO2) ↓ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`fisher_rao_retrieval_rag`** | 57.7% / 160 | 74.7% / 240 | 83.2% / 325 | **86.7%** / 365 | **88.8%** / 357 | **90.3%** | **36 / 26** | **0.201 / 0.146** |
| **`logtoku_dirichlet_rag`** | 57.7% / 160 | 73.8% / 237 | 82.5% / 325 | 86.0% / 369 | 88.2% / 365 | 88.7% | 48 / 38 | 0.259 / 0.217 |
| **`committee_plus_sheaf`** *(Abl.)* | 58.0% / 160 | **76.0%** / 241 | **83.7%** / 329 | 86.0% / 381 | 86.0% / 375 | 88.8% | **36** / 40 | 0.205 / 0.166 |
| **`committee_disagreement_rag`** | 58.0% / 160 | **76.0%** / 241 | **83.7%** / 329 | 86.0% / 380 | 86.0% / 375 | 89.2% | 38 / 40 | 0.215 / 0.166 |
| **`entropy_only_rag`** | 41.5% / 160 | 65.0% / 238 | 74.5% / 329 | 78.8% / 373 | 80.5% / 367 | 81.8% | 50 / 43 | 0.240 / 0.218 |
| **`mind_uncertainty_rag`** | 52.8% / 160 | 64.3% / 234 | 73.5% / 321 | 74.0% / 363 | 81.0% / 358 | 81.0% | 53 / 37 | 0.289 / 0.227 |
| **`c_q_no_cost`** *(Abl.)* | **64.0%** / **148** | 70.2% / **174** | 72.0% / **184** | 72.5% / **188** | 75.0% / **181** | 75.0% | 104 / 95 | 0.354 / 0.326 |
| **`c_q_hybrid_curiosity`** | 63.0% / **148** | 69.2% / **174** | 71.2% / **184** | 71.7% / **188** | 72.3% / **181** | 75.0% | 105 / 99 | 0.351 / 0.346 |
| **`gehc_nlp_belief_shift`** | 59.7% / **138** | 67.7% / **158** | 69.8% / **161** | 70.2% / **162** | 74.8% / **160** | 72.8% | 123 / 95 | 0.386 / 0.313 |
| **`iterative_bm25_naive`** | 27.0% / 139 | 33.8% / 187 | 42.3% / 232 | 44.8% / 248 | 43.2% / 245 | 52.2% | 157 / 155 | 0.340 / 0.313 |
| **`shortest_first_rag`** *(Ctrl)* | 20.2% / 170 | 20.7% / 248 | 20.7% / 330 | 20.8% / 358 | 21.8% / 352 | 25.7% | 3 / 16 | 0.767 / 0.756 |
| **`fixed_topk_cosine`** | 17.3% / 115 | 17.3% / 115 | 17.3% / 115 | 17.3% / 115 | 20.5% / 112 | 23.3% | 132 / 112 | 0.701 / 0.695 |

*Honest ranking & ablation notes (V4, V5):*
- Removing the planted back-reference label and confounding slot structure narrowed the `fisher_rao` vs. `logtoku` macro gap from `+5.0 / +10.0 pp` (`v0.4.0`) to **`+0.7 pp`** held-out (`86.7%` vs `86.0%`) and **`+0.6 pp`** held-out 2 (`88.8%` vs `88.2%`), while reducing wrong answers (`36 vs 48` held-out; `26 vs 38` held-out 2) because `fisher_rao` reads deeper when an unrecognized copy-echo goes unflagged by DEV-only `_PROVISIONAL_RE`.
- At tight token budget **$B = 180$**, 1-doc/step `c_q_no_cost` (**`64.0%`** @ `148` tok) and `c_q_hybrid_curiosity` (**`63.0%`** @ `148` tok) lead all 12 methods; from $B \ge 260$ upward, 2-doc/step `committee_*` and `fisher_rao` lead.
- **Honest nulls:** `c_q_hybrid_curiosity` vs. `c_q_no_cost` (`-0.83 pp` held-out, $p_{\text{holm}}=0.67$; `-2.67 pp` held-out 2, $p_{\text{holm}}=0.0035$) and `committee_plus_sheaf` vs. `committee_disagreement_rag` (`0.00 pp`, $p_{\text{holm}}=1.0$).

![Matched-Budget Pareto Curves and Trajectory-Matched EU vs H Ablation](diagrams/budget_pareto_and_ablation.png)

### Table 1b: Contradiction Audit `Answer / Abstain / Wrong` Breakdown & Per-Factor Accuracy (`V2c`, `V4`, Held-Out, $N = 120$)

On `contradiction_audit`, `fisher_rao` reaches **`65.0%`** (`78 ok / 23 abst / 19 wrong`) on Held-Out and **`70.0%`** (`84 ok / 23 abst / 13 wrong`) on Held-Out 2 (vs `logtoku` `60.8%`, `73 ok / 16 abst / 31 wrong` held-out; `65.8%`, `79 ok / 16 abst / 25 wrong` held-out 2). Breaking Held-Out down by orthogonal generator factors exposes the exact remaining failure mode — unrecognized copy-echoes dated newer than the resolver:

| Factor | Level | `fisher_rao` (ok / abst / wrong) | `logtoku` (ok / abst / wrong) |
| :--- | :--- | :---: | :---: |
| **`has_nonresolving_newest`** | `False` (no newer echo) | **90.3%** (`56 / 6 / 0`) | **90.3%** (`56 / 6 / 0`) |
| **`has_nonresolving_newest`** | `True` (newer echo present) | **37.9%** (`22 / 17 / 19`) | **29.3%** (`17 / 10 / 31`) |
| **`res_has_backref`** | `True` (resolver cites rivals) | **84.2%** (`48 / 9 / 0`) | **75.4%** (`43 / 3 / 11`) |
| **`res_has_backref`** | `False` (no rival numbers) | **47.6%** (`30 / 14 / 19`) | **47.6%** (`30 / 13 / 20`) |
| **`date_variant`** | `0` (exact close) / `1` (exact wide) / `2` (coarse) / `3` (undated) | `70.0%` / `56.7%` / `75.9%` / `58.1%` (`0` wrong when undated) | `70.0%` / `56.7%` / `75.9%` / `41.9%` (`5` wrong when undated) |

*(Because `_PROVISIONAL_RE` is strictly DEV-present, it flags 4/4 dev, 2/4 held-out, and 1/4 held-out 2 echo templates. Without an unrecognized newer echo, `fisher_rao` makes **0 wrong answers** (`56/62` correct, `6` calibrated abstentions on undated+no-backref cases).)*

### Table 2: Trajectory-Matched EU vs. Total Entropy ($H$) Ablation, Per-Regime Attribution & Two-Way CIs (Held-Out, $N = 30$)

*(Identical trajectories; both $H$ and EU gates tuned identically on DEV seeds `0–29`. We report both seed-cluster bootstrap 95% CIs and conservative two-way seed × template-slot bootstrap 95% CIs alongside exact per-regime attribution.)*

| Policy | Dev-Tuned $H$ | Dev-Tuned EU | $\Delta$ (EU − $H$) [Seed CI] / [2-Way CI] | $H$ wrong / $H$ over-abst / $H$ right | Exact Regime Attribution |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **`fisher_rao_retrieval_rag`** | 79.0% | **86.7%** | **+7.67 pp** `[+6.50, +8.67]` / `[-1.49, +17.08]` | `60 / 0 / 14` | All 60 EU wins on `unanswerable_boundary`; all 14 $H$ wins are EU over-abstentions on `lexical_decoy_trap` |
| **`logtoku_dirichlet_rag`** | 74.7% | **86.0%** | **+11.33 pp** `[+9.16, +13.67]` / `[+4.50, +19.24]` | `0 / 68 / 0` | All 68 EU wins avoid $H$ over-abstention (`contradiction_audit`: 36, `lexical_decoy`: 30, `boilerplate`: 2) |
| **`committee_plus_sheaf`** | 75.3% | **86.0%** | **+10.67 pp** `[+8.50, +13.00]` / `[+4.42, +18.32]` | `0 / 68 / 4` | 68 EU wins avoid $H$ over-abstention (`contradiction_audit`: 40, `lexical_decoy`: 25, `boilerplate`: 3) |
| **`entropy_only_rag`** | 78.8% | **86.5%** | **+7.67 pp** `[+6.50, +8.67]` / `[-1.53, +19.17]` | `60 / 0 / 14` | All 60 EU wins on `unanswerable_boundary`; all 14 $H$ wins on `lexical_decoy_trap` |
| **`c_q_hybrid_curiosity`** | 67.7% | **71.7%** | **+4.00 pp** `[+1.33, +6.50]` / `[-2.35, +11.04]` | `4 / 36 / 16` | Mixed across regimes (`heldout2`: `+1.17 pp [-1.17, +3.33]` n.s.) |

### Table 3: Reproducible Structural & Wording Perturbation Stress Tests (`V5`, Frozen Thresholds, 30 Seeds)

Generated verbatim by committed [`experiments/run_perturbation_probes.py`](experiments/run_perturbation_probes.py) → [`results/perturbation_probes.json`](results/perturbation_probes.json). Every cell shows `Calibrated Acc % (ok / abst / wrong)` on Held-Out (`HO`) and Held-Out 2 (`HO2`):

| Perturbation Probe (Regime) | `fisher_rao` (HO / HO2) | `committee_plus_sheaf` (HO / HO2) | `logtoku` (HO / HO2) | `entropy_only` (HO / HO2) |
| :--- | :---: | :---: | :---: | :---: |
| **`fc_flip`** (swap false/true link dates, `lexical_decoy`) | **70.0%** `(84/23/13)` / **70.0%** `(84/25/11)` | 69.2% `(83/18/19)` / 61.7% `(74/20/26)` | **70.0%** `(84/23/13)` / **70.0%** `(84/24/12)` | 83.3% `(100/0/20)` / 85.8% `(103/0/17)` |
| **`val_multiquant`** (`"At 50% load, ..."`, 5-regime macro) | **87.0%** `(522/164/34)` / **86.0%** `(516/157/47)` | 84.3% `(506/162/52)` / 82.3% `(494/166/59)` | 86.2% `(517/157/46)` / 85.5% `(513/150/57)` | 78.8% `(473/77/110)` / 77.7% `(466/70/123)` |
| **`contra_ref`** (conflicting doc cites rival, `contradiction`) | **65.0%** `(78/24/18)` / **70.0%** `(84/27/9)` | 64.2% `(77/23/20)` / 70.0% `(84/25/11)` | 60.8% `(73/18/29)` / 65.8% `(79/21/20)` | 64.2% `(77/19/24)` / 69.2% `(83/18/19)` |
| **`echo_ref`** (copy-echo cites rival, `contradiction`) | **65.0%** `(78/22/20)` / **70.0%** `(84/22/14)` | 65.0% `(78/22/20)` / 70.0% `(84/21/15)` | 60.0% `(72/17/31)` / 66.7% `(80/17/23)` | 62.5% `(75/18/27)` / 70.8% `(85/12/23)` |
| **`res_noref`** (0% resolver back-refs, `contradiction`) | **50.0%** `(60/34/26)` / **54.2%** `(65/33/22)` | 50.0% `(60/34/26)` / 55.0% `(66/32/22)` | 50.0% `(60/27/33)` / 54.2% `(65/30/25)` | 50.0% `(60/31/29)` / 59.2% `(71/24/25)` |
| **`r3_cues_c`** (published R3 probe **unchanged**, `contradiction`) | **50.8%** `(61/33/26)` / **58.3%** `(70/31/19)` | 50.0% `(60/32/28)` / 58.3% `(70/30/20)` | 47.5% `(57/29/34)` / 51.7% `(62/25/33)` | 50.0% `(60/30/30)` / 57.5% `(69/28/23)` |
| **`res_prelim`** (`"This supersedes the preliminary..."`) | **85.8%** `(103/17/0)` / **85.0%** `(102/18/0)` | 85.0% `(102/15/3)` / 84.2% `(101/16/3)` | 75.0% `(90/4/26)` / 74.2% `(89/5/26)` | 81.7% `(98/0/22)` / 78.3% `(94/0/26)` |
| **`true_legacy`** (`"Crews also retired legacy cabling..."`) | **100.0%** `(120/0/0)` / **100.0%** `(120/0/0)` | **100.0%** `(120/0/0)` / **100.0%** `(120/0/0)` | **100.0%** `(120/0/0)` / **100.0%** `(120/0/0)` | **100.0%** `(120/0/0)` / **100.0%** `(120/0/0)` |

*(Key contrast vs. `v0.4.0`: `fc_flip` shifted from `33.3% / 27.5%` with `73 / 75` wrong → **`70.0% / 70.0%`** with `13 / 11` wrong (**0.0 pp** shift from base on Held-Out!); `contra_ref` shifted from `50.8% / 50.0%` (`59 / 60` wrong) → **`65.0% / 70.0%`** (`18 / 9` wrong, identical to base); `val_multiquant` holds **`87.0% / 86.0%`** macro; and `r3_cues_c` unchanged cuts wrong answers from `59 → 26` on Held-Out by abstaining honestly when both date and back-reference are stripped.)*

![Held-Out Adversarial NLP Curiosity Heatmap](diagrams/calibrated_accuracy_heatmap.png)

![Dev vs Held-Out vs Held-Out 2 Generalization and Contradiction vs Abstention](diagrams/regime_bars_and_abstention.png)

---

### Table 4: Active Corpus Explorer & Sheaf Contradiction Auditor (Held-Out & Held-Out 2, $N = 30$, 45% Budget)

| Strategy | `contradiction_audit` Resolved $H^1$ (HO / HO2) ↑ | `boilerplate_noisy_tv` Unique Claims (HO / HO2) ↑ | `boilerplate_noisy_tv` Boilerplate Read (HO / HO2) ↓ | Noise $p_{\text{holm}}$ vs `c_q_active` (HO / HO2) |
| :--- | :---: | :---: | :---: | :---: |
| **`c_q_active` (Ours)** | 1.47 / **2.13** *(Dev: 2.07)* | **17.80 / 17.50** *(Dev: 17.70)* | **18.4% / 18.6%** *(Dev: 18.4%)* | — |
| **`tfidf_novelty`** | **1.53** / 1.73 *(p=1.0 / 0.021)* | 12.13 / 11.97 | 43.9% / 45.5% *(Noisy TV trap!)* | `7.41e-6` / `6.36e-6` |
| **`longest_first`** | 1.40 / 1.70 *(p=1.0 / 0.021)* | 12.13 / 12.00 | 38.9% / 39.3% | `7.41e-6` / `6.36e-6` |
| **`sequential`** | 1.07 / 1.40 | 12.83 / 12.73 | 40.0% / 42.1% | `7.41e-6` / `6.36e-6` |
| **`random`** | 0.90 / 0.93 | 12.60 / 12.80 | 37.1% / 42.6% | `7.41e-6` / `6.36e-6` |
| **`shortest_first`** | 0.50 / 0.57 | 13.47 / 13.07 | 40.2% / 41.3% | `7.41e-6` / `6.36e-6` |

*(Honest scope note: on `boilerplate_noisy_tv`, `c_q_active` cuts noise by more than half across all 3 splits (`18.4–18.6%` vs `37.1–50.3%` baselines, all $p_{\text{holm}} \le 7.66 \times 10^{-6}$). On `contradiction_audit`, `c_q_active` beats all 5 baselines on Held-Out 2 (`2.13` vs `0.57–1.73`, $p_{\text{holm}} \le 0.021$), and ties `tfidf_novelty` (`1.53`) and `longest_first` (`1.40`) on Held-Out while beating `random`/`shortest_first`.)*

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

- **Adversarial Audit Log ([ADVERSARIAL_AUDIT.md](ADVERSARIAL_AUDIT.md)):** Full five-round audit history (`Pre-release` → `Round 1` [recommendations.md](recommendations.md) → `Round 2` [recommendations2.md](recommendations2.md) → `Round 3` [recommendations3.md](recommendations3.md) → `Round 4` [recommendations4.md](recommendations4.md)) with verbatim citations and 51/51 permanent regression tests.
- **Lessons Learned ([LESSONS_LEARNED.md](LESSONS_LEARNED.md)):** Cross-testbed synthesis across **46,445 benchmark trials** (2,165 RL + 43,200 NLP RAG + 1,080 active-auditor) and **13 adversarial audit rounds**.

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

*Research scope & limitations note: All 43,200 RAG episodes and 1,080 active-auditor trials come from procedurally generated, deterministic multi-hop technical corpora with a deterministic clause extractor (no LLM API calls required). While `v0.5.0` removed direction verb lists, planted back-reference labels, and planted false-chain date orders, two clear limitations remain: (1) copy-echo detection (`_PROVISIONAL_RE`) is strictly DEV-present and therefore misses unseen copy-echo phrasings (`37.9%` on `has_nonresolving_newest=True` vs `90.3%` on `False`); and (2) truly sealed transfer can only be verified against an auditor-held wording family kept outside this repository (`external_sealed_family_sha256` in `preregistration.json`). Transfer to messy open-world prose with generative LLMs remains an open next step.*
