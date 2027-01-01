<p align="center">
  <img src="assets/logo.png" alt="Epistemic Curiosity NLP Logo" width="420" />
</p>

<h1 align="center">Epistemic Curiosity NLP (v0.7.0)</h1>

<p align="center">
  <strong>Curiosity-Driven Multi-Hop RAG, Fisher-Rao + Cellular-Sheaf H¹ Contradiction Auditing, and a 5-Regime Adversarial NLP Curiosity Testbed — with CLI &amp; MCP Server</strong>
</p>

<p align="center">
  <a href="https://github.com/danindiana/epistemic-curiosity-nlp/releases/tag/v0.7.0"><img src="https://img.shields.io/badge/Release-v0.7.0-10B981?style=for-the-badge" alt="Release v0.7.0" /></a>
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11+" />
  <img src="https://img.shields.io/badge/SymPy-5%2F5%20Proofs%20Passing-06B6D4?style=for-the-badge" alt="5/5 SymPy Proofs" />
  <img src="https://img.shields.io/badge/PyTest-74%2F74%20Passing-8B5CF6?style=for-the-badge" alt="74/74 PyTests" />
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

Pin a specific release tag (pass `ECNLP_VERSION` to `bash` after the pipe):

```bash
curl -fsSL https://raw.githubusercontent.com/danindiana/epistemic-curiosity-nlp/main/install.sh | ECNLP_VERSION=v0.7.0 bash
```

Or install from source with optional PDF (`[pdf]`) and diagram plotting (`[plot]`) extras:

```bash
git clone https://github.com/danindiana/epistemic-curiosity-nlp.git
cd epistemic-curiosity-nlp
uv venv .venv --python 3.12
uv pip install --python .venv/bin/python -e ".[dev,pdf,plot]"
```

---

## What Changed in `v0.7.0` (External Round-6 Adversarial Audit Remediation)

An external Round-6 adversarial audit ([recommendations6.md](recommendations6.md), logged in [ADVERSARIAL_AUDIT.md](ADVERSARIAL_AUDIT.md)) verified `v0.6.0`'s clean provenance, byte-identical archive reproduction, zero held-out data in tests, and genuine link/value wording transfer on a **third unseen auditor-held family (`S6`: `86.3% / 82.0%` links, `87.0% / 81.8%` values)**, while exposing **14 concrete defects (`Y1–Y14`)** where document-wide or sentence-wide heuristics broke on ordinary prose, ties were mis-scored by the threshold tuner, and the MCP sandbox had two bypasses:

- **Y1 (CRITICAL):** Passive `"superseded"` anywhere in a document deprecated the whole document (breaking a new resolver saying `"The earlier figures have been superseded."` to **`0.0% / 0.0%`**), and `"retracted"` / `"No erratum"` made old claims *authoritative* (`119 / 120` wrong).
- **Y2 (CRITICAL):** Whole-document shingle collapse deleted real contradictions on shared-template reports and made answers depend on document-ID order, while missing wrapped/lightly edited copies.
- **Y3–Y4 (HIGH):** Observed 1-vs-1 link ties peaked at `EU = 0.315` (below the `0.327` gate), leaving `75/85` ties answered wrongly, AND `thresholds.py` / `analysis.py` defined unanswerable as `regime == "unanswerable_boundary"`, mis-scoring all 85 `lexical_decoy_trap` ties in tuning and Table 2.
- **Y5–Y10 (HIGH):** Negation had no clause scope (`0.0%` when a trailing clause was negated) and single-doc veto overrode majority support; MCP `ecnlp_benchmark_summary` bypassed `ECNLP_ALLOWED_ROOTS`, symlinks escaped allowed roots, and non-object JSON-RPC crashed the server; unknown metrics returned another metric's value (`0/60`); comparisons ignored SI units; root/middle own-values overrode component answers; and `is_body_reinforced` was a planted `1,630/1,630 vs 0/270` label.
- **Y11–Y14 (MEDIUM/LOW):** Ranges, bounds, tolerances, deltas, and 4-digit unformatted `from..to` spans were misparsed; ingestion dropped wrapped lines, long Markdown lists, tables, and within-file contradictions, crashed on malformed JSON, trusted negative `"tokens"`, and treated future scheduled review dates as publication dates; README explanations had 3 inaccuracies and `verify_readme_tables.py` skipped most cells.

In **`v0.7.0`**, every Round-6 action item (**Z1–Z12**) was implemented across three strictly separated commits (`d298e1d` generator → pre-registered code + frozen `preregistration.json` → unmodified Stage 2 results/diagrams/docs):

1. **Claim-scoped supersession, retraction & erratum (`Z1`):** Passive deprecation applies ONLY when its own clause subject self-refers to this document's reading (`"This/That/It was later superseded/retracted"`), never deprecating a resolver saying `"The earlier figures have been superseded"` (`res_passive_prior` recovered `0.0% → 69.2% / 64.2%`, `old_retracted` recovered `0.0% → 69.2% / 64.2%`). `"retracted"` deprecates rather than grants authority; `_AUTHORITATIVE_RE` matches explicit erratum headers only (`test_z1_claim_scoped_supersession_retraction_erratum`).
2. **Order-invariant per-claim copy clustering (`Z2`):** Removed global document deletion completely; duplicate/wrapped/edited copy clustering now runs via symmetric connected components strictly within identical normalized claims/edges, preserving all contradictions and guaranteeing doc-ID-order invariance (`test_z2_claim_scoped_copy_clustering_order_invariant`).
3. **Rule-based tie abstention & link verification (`Z3`):** Observed 1-vs-1 link ties abstain by rule regardless of retrieval score and carry retrieval-score-invariant high EU (`>= 0.40`), while non-latest single-link chains spend an unused step verifying the root entity (`test_z3_ties_abstain_by_rule_all_scores`).
4. **One canonical unanswerable definition (`Z4`):** Stored `is_unanswerable = (gold_answer is None)` and `forced_tie_abstain` on every `EpisodeResult`, shared across scorer, threshold tuner, Table 2, AURC, and abstention AUROC, then re-tuned and re-registered cleanly (`test_z4_canonical_unanswerable_gate_matches_episode_scorer`). Table 1 and Table 2 now match identically (`83.7%` vs `83.7%`).
5. **Hardened MCP sandbox & JSON-RPC (`Z5`):** Validated `results_path` on `ecnlp_benchmark_summary`, enforced `allowed_roots` on every resolved file after directory expansion (blocking symlink escapes), handled array/scalar JSON-RPC messages cleanly with `-32600`, warned on `stderr` when `ECNLP_ALLOWED_ROOTS` is unset, and synced all 6 CLI strategies (`test_z5_mcp_sandbox_results_path_symlink_and_malformed_jsonrpc`).
6. **Unknown-metric abstention, unit-aware comparisons, depth resolution & link precision (`Z6–Z10`):** Unknown metrics abstain instead of wildcard-matching (`test_z6_unknown_metric_abstains_and_comparison_edge_cases`); comparisons convert SI units (`Mb/s ≠ MB/s`), support 3+ systems, superlatives, throughput-faster, and exact ties, while rejecting ranges/bounds/deltas (`test_z7_unit_aware_comparisons_and_non_reading_guards`); indirect component queries exclude root depth-0 values and resolve 3-hop middle own-values (`test_z8_root_own_value_and_middle_component_depth_resolution`); removed the `is_body_reinforced` planted label, parsed component entities cleanly, scoped link negation before the target entity (`neg_scope` recovered `0.0% → 98.3% / 99.2%`), replaced single-doc veto with independent-source voting, and skipped all link predicates in sheaf contradiction detection (`test_z9_entity_parsed_links_negation_scope_and_no_link_contradictions`). Hardened the benchmark generator (`d298e1d`) to break the repeated-names cue (`rep_names_auc = 0.45–0.51`) and natively inject root/middle own-values, mixed SI units, and passive prior-supersession notes (`clean_multihop` still holds **`100.0%`** across all 3 splits!).
7. **Robust ingestion & strict full-table verifier (`Z11–Z12`):** Joined hard-wrapped prose lines, preserved Markdown list newlines when chunking, added Markdown table parsing, detected within-file contradictions, ignored future scheduled review dates, skipped malformed JSON/JSONL with warnings, computed positive token counts directly from text, added CLI warnings when 0 chunks are read (`test_z11_robust_ingestion_wrapped_lists_tables_bad_json_dates_within_file`), recorded `S6` SHA-256 (`9d2855a3…`) in `preregistration.json` & `manifest.json`, and upgraded [`experiments/verify_readme_tables.py`](experiments/verify_readme_tables.py) to check every numeric cell across Tables 1–4 and fail on any missing JSON (`test_z12_readme_verifier_catches_falsified_cells_and_missing_json`).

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

## Pre-Registered `v0.7.0` Benchmark Results (Dev + Held-Out + Held-Out 2)

All results below were generated from a clean pre-registered Commit 2 (`git_dirty = False`, generator committed prior at `d298e1d`, [`preregistration.json`](preregistration.json) SHA-256 `addd8b91…`, timestamped stdout in [`results/heldout_run.log`](results/heldout_run.log)) spanning **21,600 primary RAG episodes** (`7,200` Dev + `7,200` Held-Out + `7,200` Held-Out 2) plus **21,600 matched-budget sweep episodes** (`B ∈ {180, 260, 350}`) and **1,080 Active Corpus Explorer trials**.

### Table 1 (Primary): Matched-Budget Pareto Sweep ($B \in \{180, 260, 350, 1200\}$ Tokens, Held-Out Seeds 1000–1029)

*(Note: **Wrong All** counts **every** wrong answer across all 600 questions per split, including unanswerable questions answered instead of abstained. On the hardened `v0.7.0` generator with decorrelated repeated-names, root/middle own-values, mixed SI units, and passive prior-supersession notes, overall accuracy drops ~3–4 pp as expected while `clean_multihop` and `unanswerable_boundary` remain **100.0%** across all 3 splits.)*

| Policy | $B = 180$ tok | $B = 260$ tok | $B = 350$ tok | $B = 1200$ (Held-Out) | **Held-Out 2 (Family C)** | Dev ($B=1200$) | Wrong All (HO / HO2) | AURC (HO / HO2) ↓ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`fisher_rao_retrieval_rag`** | 52.8% / 160 | **67.5%** / 241 | **78.5%** / 328 | **83.7%** / 373 | **79.7%** / 366 | **85.8%** | **53 / 61** | **0.221 / 0.244** |
| **`logtoku_dirichlet_rag`** | 52.8% / 160 | 66.7% / 238 | 77.5% / 326 | 82.7% / 373 | 78.5% / 362 | 85.3% | 62 / 75 | 0.264 / 0.310 |
| **`committee_plus_sheaf`** *(Abl.)* | 53.3% / 160 | 66.5% / 241 | 78.0% / 331 | 80.7% / 381 | 76.3% / 377 | 83.3% | 60 / 63 | 0.244 / 0.257 |
| **`committee_disagreement_rag`** | 53.3% / 160 | 66.2% / 241 | 77.7% / 331 | 80.3% / 381 | 76.3% / 377 | 83.2% | 64 / 63 | 0.262 / 0.257 |
| **`entropy_only_rag`** | 40.8% / 160 | 62.7% / 240 | 70.5% / 330 | 74.8% / 378 | 71.0% / 367 | 79.2% | 123 / 140 | 0.244 / 0.284 |
| **`mind_uncertainty_rag`** | 40.7% / 160 | 60.7% / 236 | 68.7% / 323 | 72.7% / 366 | 70.7% / 360 | 77.5% | 137 / 150 | 0.300 / 0.311 |
| **`c_q_no_cost`** *(Abl.)* | **54.2%** / **149** | 62.3% / **179** | 65.5% / **191** | 66.0% / **195** | 63.3% / **194** | 61.0% | 125 / 120 | 0.418 / 0.438 |
| **`c_q_hybrid_curiosity`** | 53.2% / **149** | 62.0% / **179** | 64.8% / **191** | 65.0% / **196** | 63.2% / **193** | 62.2% | 123 / 117 | 0.427 / 0.436 |
| **`gehc_nlp_belief_shift`** | 52.8% / **147** | 59.7% / **176** | 61.3% / **180** | 61.3% / **180** | 60.2% / **179** | 60.5% | 125 / 121 | 0.454 / 0.460 |
| **`iterative_bm25_naive`** | 25.5% / 143 | 30.0% / 202 | 31.7% / 252 | 34.5% / 271 | 34.3% / 265 | 47.8% | 323 / 309 | 0.471 / 0.457 |
| **`shortest_first_rag`** *(Ctrl)* | 25.2% / 170 | 25.3% / 248 | 25.7% / 331 | 26.7% / 359 | 27.8% / 352 | 30.7% | 11 / 24 | 0.792 / 0.811 |
| **`fixed_topk_cosine`** | 16.8% / 114 | 16.8% / 114 | 16.8% / 114 | 16.8% / 114 | 20.3% / 112 | 17.5% | 246 / 226 | 0.797 / 0.733 |

*Honest ranking & pre-registered contrast notes (Z4, Z12):*
- **The Dirichlet EU gate drives most of the accuracy gain, while Fisher-Rao retrieval adds `+0.5 pp` over plain cosine with the same gate:** Using the exact same canonical scorer (`is_record_unanswerable`), plain cosine `entropy_only_rag` trajectories gated by EU reach **`83.2%`** Held-Out / **`79.2%`** Held-Out 2 vs. `fisher_rao_retrieval_rag` **`83.7%`** / **`79.7%`** (`+0.5 pp` on both splits).
- **Pre-registered pairwise contrasts:** On Held-Out 2, `fisher_rao_retrieval_rag` significantly beats `logtoku_dirichlet_rag` (`+1.17 pp`, W/T/L `7/23/0`, $p_{\text{holm}}=0.0400$) and `committee_plus_sheaf` (`+3.33 pp`, W/T/L `19/4/7`, $p_{\text{holm}}=0.0400$); on Held-Out, both trend in the same direction (`+1.00 pp` $p_{\text{holm}}=0.0656$; `+3.00 pp` $p_{\text{holm}}=0.0656$). Among the accurate (`> 70%`) policies, `fisher_rao` achieves the fewest wrong answers (`53 / 61`) and lowest `AURC` (`0.221 / 0.244`) on both splits (`shortest_first_rag` has fewer wrong answers `11 / 24` only because it abstains on most questions and scores `26.7% / 27.8%`).
- **Tight-budget regime ($B = 180$):** 1-doc/step `c_q_no_cost` (**`54.2%`** @ `149` tok) edges out all 2-doc/step policies (`52.8%–53.3%` @ `160` tok).
- **Honest nulls:** `c_q_hybrid_curiosity` vs. `c_q_no_cost` (`-1.00 pp` HO $p_{\text{holm}}=0.792$; `-0.17 pp` HO2 $p_{\text{holm}}=1.0$) and `committee_plus_sheaf` vs. `committee_disagreement_rag` (`+0.33 pp` HO $p_{\text{holm}}=0.792$; `+0.00 pp` HO2 $p_{\text{holm}}=1.0$).

![Matched-Budget Pareto Curves and Trajectory-Matched EU vs H Ablation](diagrams/budget_pareto_and_ablation.png)

### Table 1b: Contradiction Audit `Answer / Abstain / Wrong` Breakdown & Per-Factor Accuracy (Held-Out, $N = 120$)

On `contradiction_audit`, `fisher_rao` reaches **`69.2%`** (`83 ok / 23 abst / 14 wrong`) on Held-Out and **`64.2%`** (`77 ok / 26 abst / 17 wrong`) on Held-Out 2 (vs. `logtoku` `65.8%`, `79/19/22` HO; `58.3%`, `70/19/31` HO2):

| Factor | Level | `fisher_rao` (ok / abst / wrong) | `logtoku` (ok / abst / wrong) |
| :--- | :--- | :---: | :---: |
| **`has_nonresolving_newest`** | `False` (no newer echo) | **90.3%** (`56 / 6 / 0`) | 87.1% (`54 / 6 / 2`) |
| **`has_nonresolving_newest`** | `True` (newer echo present) | **46.6%** (`27 / 17 / 14`) | 43.1% (`25 / 13 / 20`) |
| **`res_has_backref`** | `True` (resolver cites rivals) | **78.3%** (`47 / 8 / 5`) | 73.3% (`44 / 5 / 11`) |
| **`res_has_backref`** | `False` (no rival numbers) | **60.0%** (`36 / 15 / 9`) | 58.3% (`35 / 14 / 11`) |
| **`date_variant`** | `0` (close) / `1` (wide) / `2` (coarse) / `3` (undated) | `73.3%` / `76.7%` / `72.4%` / `54.8%` | `73.3%` / `70.0%` / `72.4%` / `48.4%` |

### Table 2: Trajectory-Matched EU vs. Total Entropy ($H$) Ablation, Per-Regime Attribution & CIs (Held-Out, $N = 30$)

*(Identical trajectories; both $H$ and EU gates tuned identically on DEV seeds `0–29` using the single canonical `is_record_unanswerable` key including `lexical_decoy_trap` ties, so EU accuracies match Table 1 identically. Seed-cluster 95% CIs are strictly positive across all 4 top 2-doc/step policies on both splits; conservative two-way seed × template-slot 95% CIs straddle zero slightly because EU wins concentrate on `unanswerable_boundary` while `H` wins 10–12 episodes on `boilerplate_noisy_tv` + `lexical_decoy_trap`.)*

| Policy | Dev-Tuned $H$ | Dev-Tuned EU | $\Delta$ (EU − $H$) [Seed CI] / [2-Way CI] | $H$ wrong / $H$ over-abst / $H$ right | Exact Regime Attribution |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **`fisher_rao_retrieval_rag`** | 75.2% | **83.7%** | **+8.50 pp** `[+7.17, +9.67]` / `[-0.00, +18.50]` | `61 / 0 / 10` | EU catches `60` unanswerable + `1` lexical-decoy wrong answers; $H$ wins `6` boilerplate + `4` decoy (HO2: `+8.17 pp [+7.00, +9.17]`, 2-way `[-1.31, +18.50]`) |
| **`committee_plus_sheaf`** | 72.2% | **80.7%** | **+8.50 pp** `[+7.33, +9.67]` / `[-0.17, +18.84]` | `63 / 0 / 12` | EU catches `63` unanswerable wrong answers; $H$ wins `6` boilerplate + `5` decoy + `1` clean (HO2: `+8.50 pp [+6.67, +10.17]`, 2-way `[-2.01, +20.26]`) |
| **`entropy_only_rag`** | 74.8% | **83.2%** | **+8.33 pp** `[+7.17, +9.50]` / `[-0.66, +19.30]` | `61 / 0 / 11` | EU catches `60` unanswerable + `1` decoy; $H$ wins `7` boilerplate + `4` decoy (HO2: `+8.17 pp [+7.00, +9.17]`, 2-way `[-0.84, +19.80]`) |
| **`logtoku_dirichlet_rag`** | 74.3% | **82.7%** | **+8.33 pp** `[+7.17, +9.50]` / `[+0.00, +18.68]` | `61 / 0 / 11` | EU catches `60` unanswerable + `1` decoy; $H$ wins `7` boilerplate + `4` decoy (HO2: `+8.17 pp [+7.00, +9.33]`, 2-way `[-0.82, +18.99]`) |
| **`c_q_hybrid_curiosity`** | 62.7% | **65.0%** | +2.33 pp `[+0.33, +4.33]` / `[-4.49, +9.17]` | `7 / 31 / 24` | Mixed across regimes (`heldout2`: `-0.17 pp [-2.67, +2.50]` n.s.) |

### Table 3: Reproducible Structural & Wording Perturbation Stress Tests (Frozen Thresholds, 30 Seeds)

Generated verbatim by committed [`experiments/run_perturbation_probes.py`](experiments/run_perturbation_probes.py) → [`results/perturbation_probes.json`](results/perturbation_probes.json). Every cell uses a **strictly disjoint partition** `Calibrated Acc % (ok / abst_not_ok / wrong)` where `ok + abst_not_ok + wrong == n` (`120` per regime, `600` for macro):

| Perturbation Probe (Regime) | `fisher_rao` (HO / HO2) | `committee_plus_sheaf` (HO / HO2) | `logtoku` (HO / HO2) | `entropy_only` (HO / HO2) |
| :--- | :---: | :---: | :---: | :---: |
| **`r3_cues_c`** (published R3 probe **unchanged**, `contradiction`) | 53.3% `(64/35/21)` / 60.0% `(72/30/18)` | 53.3% `(64/35/21)` / 59.2% `(71/29/20)` | 47.5% `(57/34/29)` / 57.5% `(69/24/27)` | 53.3% `(64/34/22)` / 59.2% `(71/27/22)` |
| **`res_noref`** (0% resolver back-refs, `contradiction`) | 55.0% `(66/35/19)` / 55.0% `(66/29/25)` | 55.0% `(66/34/20)` / 53.3% `(64/29/27)` | 53.3% `(64/33/23)` / 52.5% `(63/23/34)` | 55.0% `(66/33/21)` / 54.2% `(65/25/30)` |
| **`contra_ref`** (conflicting doc cites rival, `contradiction`) | 69.2% `(83/29/8)` / 64.2% `(77/31/12)` | 69.2% `(83/27/10)` / 63.3% `(76/31/13)` | 65.0% `(78/20/22)` / 61.7% `(74/27/19)` | 68.3% `(82/24/14)` / 63.3% `(76/28/16)` |
| **`echo_ref`** (copy-echo cites rival, `contradiction`) | 69.2% `(83/19/18)` / 64.2% `(77/24/19)` | 69.2% `(83/19/18)` / 63.3% `(76/24/20)` | 67.5% `(81/15/24)` / 60.8% `(73/21/26)` | 69.2% `(83/16/21)` / 62.5% `(75/21/24)` |
| **`old_superseded`** (passive `"This reading was later superseded"`, `contradiction`) | 69.2% `(83/23/14)` / 64.2% `(77/26/17)` | 69.2% `(83/22/15)` / 64.2% `(77/25/18)` | 67.5% `(81/19/20)` / 58.3% `(70/20/30)` | 68.3% `(82/20/18)` / 61.7% `(74/21/25)` |
| **`old_retracted`** (passive `"This reading was later retracted"`, `contradiction`, Z1) | 69.2% `(83/23/14)` / 64.2% `(77/26/17)` | 69.2% `(83/23/14)` / 64.2% `(77/26/17)` | 66.7% `(80/19/21)` / 58.3% `(70/20/30)` | 68.3% `(82/20/18)` / 61.7% `(74/21/25)` |
| **`res_passive_prior`** (`"The earlier figures have been superseded"` on resolver, Z1) | 69.2% `(83/23/14)` / 64.2% `(77/26/17)` | 69.2% `(83/23/14)` / 64.2% `(77/25/18)` | 65.8% `(79/19/22)` / 57.5% `(69/17/34)` | 68.3% `(82/20/18)` / 60.8% `(73/19/28)` |
| **`echo_superseded`** (`"That figure has since been superseded"` on echo) | 86.7% `(104/16/0)` / 81.7% `(98/22/0)` | 85.0% `(102/16/2)` / 81.7% `(98/22/0)` | 82.5% `(99/15/6)` / 79.2% `(95/21/4)` | 86.7% `(104/16/0)` / 81.7% `(98/22/0)` |
| **`shared_template`** (all docs share identical sheet prose, stripping echo/ref cues, Z2) | 38.3% `(46/31/43)` / 42.5% `(51/29/40)` | 38.3% `(46/30/44)` / 42.5% `(51/29/40)` | 35.8% `(43/31/46)` / 41.7% `(50/29/41)` | 38.3% `(46/31/43)` / 42.5% `(51/29/40)` |
| **`res_prelim`** (`"This supersedes the preliminary..."`) | 85.0% `(102/18/0)` / 80.0% `(96/18/6)` | 85.0% `(102/15/3)` / 78.3% `(94/16/10)` | 78.3% `(94/10/16)` / 68.3% `(82/11/27)` | 81.7% `(98/13/9)` / 72.5% `(87/11/22)` |
| **`neg_scope`** (unrelated negated clause on true links, `clean`, Z9) | 98.3% `(118/1/1)` / 99.2% `(119/0/1)` | 97.5% `(117/3/0)` / 98.3% `(118/1/1)` | 99.2% `(119/1/0)` / 100.0% `(120/0/0)` | 99.2% `(119/0/1)` / 100.0% `(120/0/0)` |
| **`fc_flip`** (swap false/true link dates, `lexical_decoy`) | 49.2% `(59/14/47)` / 46.7% `(56/15/49)` | 40.8% `(49/18/53)` / 41.7% `(50/30/40)` | 49.2% `(59/14/47)` / 45.8% `(55/16/49)` | 50.8% `(61/3/56)` / 48.3% `(58/10/52)` |
| **`tt_flip`** *(control: swap dates of 2 true link docs, `lexical_decoy`)* | 58.3% `(70/8/42)` / 47.5% `(57/19/44)` | 50.0% `(60/20/40)` / 45.0% `(54/31/35)` | 58.3% `(70/8/42)` / 47.5% `(57/20/43)` | 60.0% `(72/4/44)` / 50.0% `(60/13/47)` |
| **`true_legacy`** (`"Crews also retired legacy cabling..."`, `clean`) | 98.3% `(118/1/1)` / 97.5% `(117/0/3)` | 100.0% `(120/0/0)` / 97.5% `(117/1/2)` | 99.2% `(119/1/0)` / 97.5% `(117/0/3)` | 99.2% `(119/0/1)` / 97.5% `(117/0/3)` |
| **`val_multiquant`** (`"At 50% load, ..."`, 5-regime macro, $n=600$) | 83.2% `(499/45/56)` / 77.2% `(463/74/63)` | 78.7% `(472/71/57)` / 75.2% `(451/87/62)` | 82.5% `(495/41/64)` / 76.2% `(457/67/76)` | 74.3% `(446/28/126)` / 69.5% `(417/39/144)` |

*(Note on `shared_template`: Replacing all contradiction, echo, and resolution bodies with identical boilerplate strips both echo cues and resolver back-references across all 120 questions — leaving dated non-echo instances intact (`100%` in `test_z2_claim_scoped_copy_clustering_order_invariant`) while causing expected abstentions/errors when an unmarked newer copy-echo or undated resolver shares identical text.)*

![Held-Out Adversarial NLP Curiosity Heatmap](diagrams/calibrated_accuracy_heatmap.png)

![Dev vs Held-Out vs Held-Out 2 Generalization and Contradiction vs Abstention](diagrams/regime_bars_and_abstention.png)

---

### Table 4: Active Corpus Explorer & Sheaf Contradiction Auditor (Held-Out & Held-Out 2, $N = 30$, 45% Budget)

*(Every resolution is verified strictly post-hoc against `doc.kind == 'resolution'`, and all paired Wilcoxon tests for `contradiction_audit` use **correct resolutions only**.)*

| Strategy | `contradiction_audit` Correct / Wrong $H^1$ (HO / HO2) ↑ | Correct-Res $p_{\text{holm}}$ vs `c_q_active` (HO / HO2) | `boilerplate_noisy_tv` Unique Claims (HO / HO2) ↑ | `boilerplate_noisy_tv` Boilerplate Read (HO / HO2) ↓ | Noise $p_{\text{holm}}$ (HO / HO2) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`c_q_active`** *(Ours)* | **0.93 / 0.17** / **1.03 / 0.03** *(Dev: 1.60 / 0.10)* | — | **17.90 / 17.60** *(Dev: 17.77)* | **18.3% / 18.5%** *(Dev: 18.4%)* | — |
| **`tfidf_novelty`** | 0.57 / 0.07 / 0.83 / 0.00 *(Dev: 1.23 / 0.10)* | `0.04722` / `0.2784` | 11.43 / 11.17 *(Dev: 10.83)* | 48.0% / 49.2% *(Noisy TV trap!)* | `6.81e-6` / `5.93e-6` |
| **`longest_first`** | 0.37 / 0.17 / 0.70 / 0.00 *(Dev: 1.23 / 0.10)* | `0.01875` / `0.2103` | 11.70 / 12.03 *(Dev: 12.90)* | 44.3% / 42.7% | `6.81e-6` / `5.93e-6` |
| **`sequential`** | 0.23 / 0.13 / 0.43 / 0.00 *(Dev: 0.63 / 0.10)* | `0.001373` / `0.00856` | 12.90 / 12.53 *(Dev: 12.70)* | 40.8% / 42.8% | `6.81e-6` / `5.93e-6` |
| **`random`** | 0.20 / 0.00 / 0.37 / 0.00 *(Dev: 0.37 / 0.13)* | `0.0008497` / `0.00856` | 13.07 / 12.53 *(Dev: 13.27)* | 39.8% / 42.5% | `6.81e-6` / `5.93e-6` |
| **`shortest_first`** | 0.00 / 0.10 / 0.23 / 0.03 *(Dev: 0.27 / 0.13)* | `7.974e-5` / `0.0004199` | 14.03 / 13.13 *(Dev: 13.00)* | 38.9% / 42.6% | `6.81e-6` / `5.93e-6` |

*(Honest scope note: At 45% budget on `contradiction_audit`, `c_q_active` beats all 5 baselines significantly on Held-Out correct resolutions ($p_{\text{holm}} \le 0.0472$), while on Held-Out 2 it beats `sequential`, `random`, and `shortest_first` ($p_{\text{holm}} \le 0.0086$) and is not statistically different from `tfidf_novelty` or `longest_first` ($p_{\text{holm}} = 0.28 / 0.21$). Note that the active corpus explorer is date-agnostic (`prefer_latest=False`) by design. On `boilerplate_noisy_tv`, `c_q_active` cuts noise by more than half across all 3 splits (`18.3–18.5%` vs `38.6–50.8%`, all $p_{\text{holm}} \le 6.81 \times 10^{-6}$).)*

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
      # Strongly recommended: restrict ALL file tools (including benchmark_summary & symlinks)
      # to approved directories (colon-separated). If unset, file tools can read any path accessible to this user!
      ECNLP_ALLOWED_ROOTS: /path/to/your/documents
    enabled: true
```

---

## Adversarial Red-Team Audits & Lessons Learned

- **Adversarial Audit Log ([ADVERSARIAL_AUDIT.md](ADVERSARIAL_AUDIT.md)):** Full seven-round audit history (`Pre-release` → `Round 1` [recommendations.md](recommendations.md) → `Round 2` [recommendations2.md](recommendations2.md) → `Round 3` [recommendations3.md](recommendations3.md) → `Round 4` [recommendations4.md](recommendations4.md) → `Round 5` [recommendations5.md](recommendations5.md) → `Round 6` [recommendations6.md](recommendations6.md)) with verbatim citations and 74/74 permanent regression tests.
- **Lessons Learned ([LESSONS_LEARNED.md](LESSONS_LEARNED.md)):** Cross-testbed synthesis across **46,445 benchmark trials** (2,165 RL + 43,200 NLP RAG + 1,080 active-auditor) and **15 adversarial audit rounds**.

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

*Research scope & limitations note: All 43,200 RAG episodes and 1,080 active-auditor trials come from procedurally generated, deterministic multi-hop technical corpora with a deterministic clause extractor (zero LLM API calls). The deterministic extractor is designed for English technical prose covering 7 primary quantitative metrics (`latency`, `throughput`, `accuracy`, `power`, `memory`, `bandwidth`, `year`), CamelCase/Title-Case system names, single-reading sentences (abstaining on unknown metrics, ranges, bounds, and delta-only statements), and explicit publication dates. Three explicit limits remain: (1) copy-echo detection (`_PROVISIONAL_RE`) is strictly DEV-present and misses unseen echo phrasings (`46.6%` on `has_nonresolving_newest=True` vs `90.3%` on `False`); (2) on `lexical_decoy_trap` (`58.3%` HO / `48.3%` HO2), 5-step retrieval still misses one side of a tie or the 2nd corroborating link on ~50% of chain queries (ties: `46.7%` HO / `18.8%` HO2; corroborated: `55.0%` / `46.6%`; comparisons: `76.7%` / `83.3%`) even though observed ties now abstain cleanly by rule; and (3) transferring to arbitrary open-domain prose with generative LLMs remains future work.*
