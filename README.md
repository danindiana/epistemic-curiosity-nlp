<p align="center">
  <img src="assets/logo.png" alt="Epistemic Curiosity NLP Logo" width="420" />
</p>

<h1 align="center">Epistemic Curiosity NLP (v0.8.0)</h1>

<p align="center">
  <strong>Deterministic Multi-Hop Technical-Document RAG, Pairwise-Fiber / Cellular-Sheaf Contradiction Auditing, and a 5-Regime Adversarial NLP Curiosity Testbed — with CLI &amp; MCP Server</strong>
</p>

<p align="center">
  <a href="https://github.com/danindiana/epistemic-curiosity-nlp/releases/tag/v0.8.0"><img src="https://img.shields.io/badge/Release-v0.8.0-10B981?style=for-the-badge" alt="Release v0.8.0" /></a>
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11+" />
  <img src="https://img.shields.io/badge/SymPy-5%2F5%20Proofs%20Passing-06B6D4?style=for-the-badge" alt="5/5 SymPy Proofs" />
  <img src="https://img.shields.io/badge/PyTest-85%2F85%20Passing-8B5CF6?style=for-the-badge" alt="85/85 PyTests" />
  <img src="https://img.shields.io/badge/Benchmark-43%2C200%20RAG%20%2B%201%2C080%20Audit%20Trials-EC4899?style=for-the-badge" alt="43,200 RAG + 1,080 Audit Trials" />
  <img src="https://img.shields.io/badge/MCP-Stdio%20Server%20Included-F59E0B?style=for-the-badge" alt="MCP Server Included" />
  <img src="https://img.shields.io/badge/License-MIT-64748B?style=for-the-badge" alt="MIT License" />
</p>

> **Explicit Scope:** This package is a **deterministic, zero-LLM-API** multi-hop RAG, contradiction-auditing, and active-reading testbed for English technical corpora covering 7 primary scalar metrics (`latency`, `throughput`, `accuracy`, `power`, `memory`, `bandwidth`, `year`), CamelCase or Title-Case system identifiers, single-reading declarative sentences (abstaining on unknown/compound/sub-mode metrics, ranges, local bounds, expectations, and delta-only statements), Markdown headings/lists/tables, and explicit publication dates. All benchmark results below come from procedurally generated technical corpora with strictly disjoint Dev / Held-Out / Held-Out 2 templates (including strictly disjoint question wording families); transfer to arbitrary open-domain prose or LLM extractors is out of scope.

---

## Single-Command Install (`curl`)

Install both the **`ecnlp`** CLI and the **`ecnlp-mcp`** zero-dependency JSON-RPC MCP stdio server (ready for **Hermes** or any MCP client) in one command:

```bash
curl -fsSL https://raw.githubusercontent.com/danindiana/epistemic-curiosity-nlp/main/install.sh | bash
```

Pin a specific release tag (pass `ECNLP_VERSION` to `bash` after the pipe):

```bash
curl -fsSL https://raw.githubusercontent.com/danindiana/epistemic-curiosity-nlp/main/install.sh | ECNLP_VERSION=v0.8.0 bash
```

Or install from source with optional PDF (`[pdf]`) and diagram plotting (`[plot]`) extras:

```bash
git clone https://github.com/danindiana/epistemic-curiosity-nlp.git
cd epistemic-curiosity-nlp
uv venv .venv --python 3.12
uv pip install --python .venv/bin/python -e ".[dev,pdf,plot]"
```

---

## What Changed in `v0.8.0` (External Round-7 Adversarial Audit Remediation)

An external Round-7 adversarial audit ([recommendations7.md](recommendations7.md), logged in [ADVERSARIAL_AUDIT.md](ADVERSARIAL_AUDIT.md)) verified `v0.7.0`'s clean provenance, byte-identical rerun, zero held-out data in tests, and MCP sandbox security (no path bypass found), while exposing **13 concrete findings (`F1–F13`)**:

- **F1 (CRITICAL):** `_SELF_DEPRECATED_RE` and document-wide flags (`doc_is_deprecated`, `doc_has_supersession`, `doc_is_copy_echo`, `text_has_auth_header`) broke ordinary sentences on a new report (`"This rack was previously withdrawn..."`, `"This value has not been retracted."`) to `0.0%` and bled across unrelated claims on the same page.
- **F2 (HIGH):** All three splits shared the same 5 question templates; non-wh questions (`"Tell me the purchase cost..."`), compound/qualified metrics (`"memory bandwidth"`, `"power efficiency"`, `"idle power"`), lowercase missing entities, and `"underlying"` hop shortcuts failed (`0%–4%`).
- **F3–F4 (HIGH):** Undirected links walked backwards from shared components to other users (`3.3% / 6.7%` with 2+ sharers, `50/90` wrong on missing component values); co-mentions/successors/standard codes entered the graph; and one unseen `S7` link form scored `0.0%` on all splits.
- **F5–F6 (HIGH):** 5-step tie abstention was `46.7% / 18.8%` while more steps lowered corroborated accuracy (`55.0% -> 41.7%`) because defeated decoys inflated EU above the gate; ablation showed explicit abstention rules matched the EU gate, Fisher–Rao `record_access` variance updates were inert in RAG, and the old `verify_readme_tables.py` missed `289/884` falsified cells plus Table 1b.
- **F7–F13 (MEDIUM/LOW):** Malformed UTF-8/deep JSON/huge ints crashed the MCP server, blank `ECNLP_ALLOWED_ROOTS` failed open, `docs_read == 0` returned no error, union-find clustering chained across drifted docs and let undated copies merge dated reports, comparisons ignored link ties, `iterative_bm25_naive` ignored `forced_tie_abstain`, global `_BOUND_OR_DELTA_RE` dropped valid readings while storing `"less than"`/`"up to"`/`"should reach"`, Markdown headings/wrapped bullets/tables/UTF-16/chunk dates broke, 2-value sheaf contradictions had $\lambda_{\min}=0$ and flagged `"not 12 ms" + "90 ms"`, and dense $\delta^0$ used $O(N^3)$ memory.

In **`v0.8.0`**, every Round-7 action item (**A1–A13**) was implemented across three strictly separated commits (`dd82016` generator → `38da0fa` pre-registered code/tests/frozen `preregistration.json` → Stage 2 results/diagrams/docs, **zero amends**):

1. **Claim-scoped epistemic status relations (`A1`):** Deleted all four document-wide flags (`doc_is_deprecated`, `doc_has_supersession`, `doc_is_copy_echo`, `text_has_auth_header`). Two-pass extraction attaches deprecation, active supersession, erratum authority, and copy-echo status strictly to matching entity/value/prior-segment claims, guarded against negation and conditionals (`test_r7_a1_claim_scoped_status_relations`).
2. **Disjoint question families & structural parser (`A2`):** Added 6 strictly disjoint question families × 4 templates per split across `dev`, `heldout`, and `heldout2` (`dd82016`); replaced wildcard `None` predicates and `"underlying"` shortcuts with grammatical hop-depth counting (`0 / 1 / 2` hops), compound/sub-mode metric guards, and missing lowercase/ALLCAPS entity detection (`test_r7_a2_disjoint_questions_and_structural_parser`). `clean_multihop` generalizes at **`100.0%` DEV / `100.0%` HO / `99.2%` HO2** (`0` wrong across all 3 splits).
3. **Directed dependency links & typed non-dependency rejection (`A3`, `F4`):** Added `ClaimTriple.is_directed_link`, grammatical preposition/voice link directionality (`user -> component`), entity-to-entity structured links (`"A's backend is B"`, `"The substrate of A is B"`, `"A backend: B"`), curly-apostrophe normalization, interrogative rejection, standard/room/quarter/percentile code filtering, and directed BFS so components never traverse back to sibling users (`test_r7_a3_directed_links_and_non_dependency_rejection`).
4. **Explicit abstention states, corroborated monotonicity & root link verification (`A4–A5`, `A13`):** Removed unlinked-entity guessing (`pos_unlinked`), abstained explicitly across **all 12 policies** on missing candidate, open unresolved $H^1$ conflict (`has_unresolved_conflict`), or contested link tie (`forced_tie_abstain`, including one-sided ties and comparison ties), prevented defeated under-corroborated rivals from inflating Dirichlet EU, prioritized `link_verify:{root}` before `corrob:{bridge}`, and switched the CLI/MCP default policy to `fisher_rao_retrieval_rag` (`test_r7_a4_a5_corroboration_monotonicity_and_ties`, `test_r7_a13_all_12_policies_posthoc_parity`). At 5 steps on `lexical_decoy_trap`, `fisher_rao` tie abstention jumped from `46.7% / 18.8%` to **`92.0%` HO / `86.1%` HO2** (`83.3%` DEV), while corroborated chains rose from `55.0% / 46.6%` to **`73.8%` HO / `64.8%` HO2**!
5. **Exact-block table generator/verifier & honest causal claims (`A6–A7`):** Replaced substring table checking with deterministic exact-block regeneration and byte-for-byte verification across all 5 tables (`TABLE_1`, `TABLE_1B`, `TABLE_2`, `TABLE_3`, `TABLE_4`) and all 6 required JSON files (`test_r7_a6_table_verifier_catches_digit_swap_and_missing_json`), recorded `S7` SHA-256 (`bcc01e30…`) in `preregistration.json` & `manifest.json`, and updated all scientific explanations to match ablation evidence.
6. **MCP resilience, complete-link clustering, local bounds, Markdown/UTF-16 & $O(K^2)$ sheaf (`A8–A12`):** Hardened stdio byte decoding, JSON recursion/integer/NaN handling, `-32602` validation, fail-closed `ECNLP_ALLOWED_ROOTS`, and `docs_read == 0` error reporting (`test_r7_a8_mcp_resilience_and_zero_doc_error`); replaced union-find with content-ordered complete-link clustering + re-dated copy detection (`test_r7_a9_complete_link_clustering_no_chain_no_bridge`); localized bound/expectation checks to the measurement prefix (`test_r7_a10_local_bounds_and_true_readings`); supported Markdown headings, nested generic subheadings, wrapped bullets, numbered lists, 3 table layouts, UTF-16 BOM, chunk date propagation, wrapped JSON/PDF readers, and $O(K^3)$ class-reduced Sheaf Laplacian auditing `5,000` readings in `< 0.1 s` (`test_r7_a11_markdown_utf16_chunk_dates_and_scale`); and fixed negated-claim contradiction semantics so `"not 18 ms"` contradicts only `"18 ms"` (`test_r7_a12_negated_claims_consistency`).

---

## System Architecture

![Epistemic Curiosity NLP Architecture](diagrams/architecture_nlp_curiosity.png)

---

## Mathematical Foundations (5/5 SymPy Proofs Verified)

Run `ecnlp verify` (or `python -m epistemic_curiosity_nlp.symbolic_verify`) to verify all five symbolic identities directly against the implemented math:

1. **Diagonal Gaussian Fisher-Rao Metric (`pgis:fisher_rao_diagonal_gaussian`):** Exact $\Theta(d)$ Poincaré upper-half-plane closed form $d_{\text{FR}}^2 = \sum_i 2\,\mathrm{arccosh}^2\left(1 + \frac{(\mu_{1,i}-\mu_{2,i})^2 + 2(\sigma_{1,i}-\sigma_{2,i})^2}{4\sigma_{1,i}\sigma_{2,i}}\right)$ — proved symmetric, zero on identical distributions, strictly decreasing in $\sigma_1$ via exact chain-rule differentiation on $d_{\text{FR}}^2|_{\sigma_2=\sigma_1}$, and matching $2 D_{\text{KL}}$ to second order (`ratio == 1`). *(Empirical caveat: in single-episode RAG, `record_access` updates only already-read documents that are excluded from subsequent searches, so online variance updates are inert in RAG; see ablation notes below.)*
2. **Dirichlet Epistemic vs. Aleatoric Decomposition (`pgis:dirichlet_epistemic_aleatoric_decomposition`):** Exact mutual information $I(Y; P \mid \alpha) = H(\mathbb{E}[p]) - \mathbb{E}[H(p)]$ using digamma $\psi(\cdot)$ — proved strictly positive at finite concentration ($\ln 2 - \tfrac{1}{2}$ at $\alpha=(1,1)$) and vanishing to $0$ as $\alpha \to \infty$ even while aleatoric entropy persists at $\ln 2 > 0$.
3. **PGIS Cost-Normalized Curiosity Policy $C(q)$ (`pgis:epistemic_research_selection_policy_cq`):** For unit-bounded signals $I, G, P, F \in [0, 1]$ and cost $K \ge 0$, $\varepsilon > 0$, proved $0 \le C(q) = \tfrac{\alpha I + \beta G + \gamma P + \delta F}{\varepsilon + K} \le \tfrac{\alpha+\beta+\gamma+\delta}{\varepsilon}$ with $\partial C/\partial I > 0$, $\partial C/\partial F > 0$, and $\partial C/\partial K < 0$.
4. **Cellular-Sheaf $H^1$ & Pairwise-Fiber Contradiction Energy (`pgis:cellular_sheaf_h1_consistency`):** Explicit coboundary operator $\delta^0$ and Sheaf Laplacian $L = (\delta^0)^T\delta^0$ — SymPy check 4 proves $\dim H^0 = 1, \lambda_{\min} = 0$ on a consistent 3-cycle vs. $\lambda_{\min} > 0$ on a twisted odd cycle (3+ distinct conflicting values). *(Exact algebraic note: on a 2-value contradiction, the signed complete graph is bipartite/balanced so $\lambda_{\min} = 0$ and $\dim H^1 = 0$; 2-value contradictions are detected by the pairwise fiber-difference energy `norm_fiber_energy`, computed in $O(K^2)$ memory over $K$ distinct `(value, polarity)` classes.)*
5. **Simplex Fisher-Rao Belief-Shift Identity (`pgis:simplex_fisher_rao_geodesic`):** Proved $4\arcsin(\tfrac{1}{2}\sqrt{2 - 2\,\text{BC}}) \equiv 2\arccos(\text{BC})$ for arbitrary dimension $K$ on $S_+^{K-1}$, plus a 3-category witness where KL divergence violates the triangle inequality while $d_{\text{FR}}$ obeys it.

![Symbolically Verified Mathematical Foundations](diagrams/symbolic_geometry_and_uncertainty.png)

---

## Pre-Registered `v0.8.0` Benchmark Results (Dev + Held-Out + Held-Out 2)

All results below were generated from a clean pre-registered Commit 2 (`38da0fa`, `git_dirty = False`, generator committed prior at `dd82016`, [`preregistration.json`](preregistration.json) SHA-256 `c9947f3e…`, `S7` SHA-256 `bcc01e30…`, timestamped stdout in [`results/heldout_run.log`](results/heldout_run.log)) spanning **21,600 primary RAG episodes** (`7,200` Dev + `7,200` Held-Out + `7,200` Held-Out 2) plus **21,600 matched-budget sweep episodes** (`B ∈ {180, 260, 350}`) and **1,080 Active Corpus Explorer trials**. All five tables below are generated directly from `results/*.json` and verified byte-for-byte by [`experiments/verify_readme_tables.py`](experiments/verify_readme_tables.py).

### Table 1 (Primary): Matched-Budget Pareto Sweep ($B \in \{180, 260, 350, 1200\}$ Tokens, Held-Out Seeds 1000–1029)

*(Note: **Wrong All** counts every wrong answer across all 600 questions per split, including unanswerable questions answered instead of abstained. Per-regime `fisher_rao_retrieval_rag` at $B=1200$: `clean_multihop` `100.0% / 100.0% / 99.2%` [DEV/HO/HO2], `boilerplate_noisy_tv` `97.5% / 95.8% / 91.7%`, `lexical_decoy_trap` `73.3% / 80.8% / 78.3%`, `contradiction_audit` `88.3% / 74.2% / 66.7%`, `unanswerable_boundary` `100.0% / 100.0% / 100.0%`.)*

<!-- AUTO:TABLE_1:START -->
| Policy | $B = 180$ tok | $B = 260$ tok | $B = 350$ tok | $B = 1200$ (Held-Out) | **Held-Out 2 (Family C)** | Dev ($B=1200$) | Wrong All (HO / HO2) | AURC (HO / HO2) ↓ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`fisher_rao_retrieval_rag`** | 50.7% / 160 | 77.0% / 241 | 85.7% / 328 | 90.2% / 369 | 87.2% / 365 | 91.8% | 30 / 33 | 0.151 / 0.192 |
| **`entropy_only_rag`** | 50.5% / 160 | 76.8% / 240 | 85.7% / 332 | 90.2% / 379 | 86.8% / 370 | 91.8% | 32 / 42 | 0.162 / 0.238 |
| **`logtoku_dirichlet_rag`** | 50.3% / 160 | 76.2% / 239 | 85.0% / 328 | 89.5% / 374 | 86.7% / 365 | 91.2% | 38 / 46 | 0.195 / 0.255 |
| **`mind_uncertainty_rag`** | 50.5% / 160 | 72.7% / 235 | 82.3% / 318 | 85.8% / 360 | 86.2% / 357 | 88.3% | 55 / 51 | 0.261 / 0.283 |
| **`committee_disagreement_rag`** | 51.2% / 160 | 74.7% / 241 | 82.5% / 332 | 85.5% / 383 | 83.3% / 379 | 87.0% | 40 / 46 | 0.176 / 0.207 |
| **`committee_plus_sheaf`** *(Abl.)* | 51.2% / 160 | 74.8% / 241 | 81.7% / 332 | 84.0% / 383 | 81.3% / 378 | 85.5% | 49 / 63 | 0.191 / 0.230 |
| **`c_q_no_cost`** *(Abl.)* | 56.3% / 147 | 65.7% / 177 | 68.3% / 189 | 68.8% / 193 | 63.7% / 188 | 69.0% | 92 / 120 | 0.378 / 0.463 |
| **`gehc_nlp_belief_shift`** | 58.3% / 145 | 66.2% / 171 | 68.0% / 176 | 68.3% / 177 | 63.3% / 172 | 68.3% | 105 / 122 | 0.373 / 0.465 |
| **`c_q_hybrid_curiosity`** | 55.5% / 148 | 64.7% / 178 | 67.2% / 190 | 68.2% / 193 | 64.2% / 188 | 69.7% | 88 / 122 | 0.365 / 0.461 |
| **`iterative_bm25_naive`** | 43.2% / 146 | 51.7% / 208 | 57.7% / 260 | 59.3% / 281 | 61.5% / 270 | 62.8% | 106 / 108 | 0.385 / 0.381 |
| **`fixed_topk_cosine`** | 32.7% / 114 | 32.7% / 114 | 32.7% / 114 | 32.7% / 114 | 33.5% / 113 | 37.2% | 54 / 63 | 0.785 / 0.828 |
| **`shortest_first_rag`** *(Ctrl)* | 24.5% / 171 | 24.8% / 248 | 25.3% / 329 | 25.7% / 358 | 27.8% / 353 | 29.0% | 16 / 20 | 0.938 / 0.929 |
<!-- AUTO:TABLE_1:END -->

*Honest ranking, ablation, and pre-registered contrast notes (`A4`, `A7`):*
- **Explicit abstention states + root link verification drive the `v0.8.0` jump (`+6.5 pp` HO / `+7.5 pp` HO2):** Removing unlinked guessing, abstaining explicitly on open conflicts and link ties, and verifying single-support root links lifted `fisher_rao_retrieval_rag` from `83.7% / 79.7%` to **`90.2% / 87.2%`** and `entropy_only_rag` from `74.8% / 71.0%` to **`90.2% / 86.8%`** — even with strictly disjoint question wording families across all 3 splits.
- **Fisher–Rao retrieval vs. plain cosine is NOT statistically significant here:** `fisher_rao_retrieval_rag` (`90.2%` HO / `87.2%` HO2) ties `entropy_only_rag` (`90.2%` HO) and edges it by `+0.4 pp` on HO2, and beats `logtoku_dirichlet_rag` non-significantly (`+0.67 pp`, W/T/L `5/24/1`, $p_{\text{holm}}=0.3125$ HO; `+0.50 pp`, W/T/L `3/27/0`, $p_{\text{holm}}=0.75$ HO2). As Round-7 F6 proved by ablation, `record_access` variance updates are inert in single-episode RAG because already-read documents are excluded from subsequent searches. `fisher_rao_retrieval_rag` still achieves the lowest selective-prediction `AURC` (`0.151 / 0.192`) and fewest wrong answers (`30 / 33`) among accurate policies, and significantly beats `committee_plus_sheaf` (`+6.17 pp`, $p_{\text{holm}}=9.48 \times 10^{-4}$ HO; `+5.83 pp`, $p_{\text{holm}}=4.69 \times 10^{-4}$ HO2).
- **Tight-budget regime ($B = 180$):** 1-doc/step `gehc_nlp_belief_shift` (**`58.3%`** @ `145` tok), `c_q_no_cost` (`56.3%` @ `147` tok), and `c_q_hybrid_curiosity` (`55.5%` @ `148` tok) outperform all 2-doc/step policies (`50.3%–51.2%` @ `160` tok), while 2-doc/step policies dominate from $B \ge 260$ upward.
- **Honest nulls:** `c_q_hybrid_curiosity` vs. `c_q_no_cost` (`-0.67 pp` HO $p_{\text{holm}}=0.6594$; `+0.50 pp` HO2 $p_{\text{holm}}=0.7954$), and `committee_plus_sheaf` actually trails `committee_disagreement_rag` (`-1.50 pp` HO $p_{\text{holm}}=0.0430$; `-2.00 pp` HO2 $p_{\text{holm}}=0.0225$) once explicit conflict/tie abstention is shared by both.

![Matched-Budget Pareto Curves and Trajectory-Matched EU vs H Ablation](diagrams/budget_pareto_and_ablation.png)

### Table 1b: Contradiction Audit `Answer / Abstain / Wrong` Breakdown & Per-Factor Accuracy (Held-Out, $N = 120$)

On `contradiction_audit`, `fisher_rao` reaches **`74.2%`** (`89 ok / 20 abst / 11 wrong`) on Held-Out and **`66.7%`** (`80 ok / 25 abst / 15 wrong`) on Held-Out 2 (with **`93.5%`** and `0` wrong on `has_nonresolving_newest=False`!):

<!-- AUTO:TABLE_1B:START -->
| Factor | Level | `fisher_rao` (ok / abst / wrong) | `logtoku` (ok / abst / wrong) |
| :--- | :--- | :---: | :---: |
| **`has_nonresolving_newest`** | `False` (no newer echo) | 93.5% (`58 / 4 / 0`) | 91.9% (`57 / 4 / 1`) |
| **`has_nonresolving_newest`** | `True` (newer echo present) | 53.4% (`31 / 16 / 11`) | 48.3% (`28 / 12 / 18`) |
| **`res_has_backref`** | `True` (resolver cites rivals) | 82.5% (`47 / 8 / 2`) | 78.9% (`45 / 4 / 8`) |
| **`res_has_backref`** | `False` (no rival numbers) | 66.7% (`42 / 12 / 9`) | 63.5% (`40 / 12 / 11`) |
| **`date_variant`** | `0` (close) / `1` (wide) / `2` (coarse) / `3` (undated) | `80.0% / 76.7% / 79.3% / 61.3%` | `80.0% / 70.0% / 79.3% / 54.8%` |
<!-- AUTO:TABLE_1B:END -->

### Table 2: Trajectory-Matched EU vs. Total Entropy ($H$) vs. Threshold-Free Rule-Only Ablation (Held-Out & Held-Out 2, $N = 30$)

*(Identical trajectories; once explicit abstention on missing candidates, open $H^1$ conflicts, and link ties is enforced across all policies, Dev-tuned EU and Dev-tuned $H$ agree **100% (`0.00 pp`)** across all 5 policies on both splits, while the threshold-free **Rule-Only** baseline reaches `88.8% / 85.5%` on `fisher_rao` — within `1.4–1.7 pp` of the tuned gate at 5 steps. The primary remaining value of Dirichlet EU is continuous selective-prediction ranking (`AURC 0.151 / 0.192` vs. `0.162 / 0.238` for `entropy_only_rag`).)*

<!-- AUTO:TABLE_2:START -->
| Policy | Dev-Tuned $H$ (HO) | Dev-Tuned EU (HO) | Rule-Only (HO / HO2) | $\Delta$ (EU - $H$) [Seed CI] / [2-Way CI] | $H$ wrong / $H$ over-abst / $H$ right | Exact Regime Attribution (HO / HO2 $\Delta$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **`fisher_rao_retrieval_rag`** | 90.2% | 90.2% | 88.8% / 85.5% | +0.00 pp `[+0.00, +0.00]` / `[+0.00, +0.99]` | `0 / 0 / 0` | EU wins: none; $H$ wins: none (HO2: `+0.00 pp`, seed `[+0.00, +0.00]`, 2-way `[+0.00, +0.00]`) |
| **`committee_plus_sheaf`** | 84.0% | 84.0% | 81.3% / 79.5% | +0.00 pp `[+0.00, +0.00]` / `[-1.31, +0.83]` | `0 / 0 / 0` | EU wins: none; $H$ wins: none (HO2: `+0.00 pp`, seed `[+0.00, +0.00]`, 2-way `[-1.40, +0.00]`) |
| **`entropy_only_rag`** | 90.2% | 90.2% | 89.0% / 85.2% | +0.00 pp `[+0.00, +0.00]` / `[+0.00, +1.01]` | `0 / 0 / 0` | EU wins: none; $H$ wins: none (HO2: `+0.00 pp`, seed `[+0.00, +0.00]`, 2-way `[+0.00, +0.00]`) |
| **`logtoku_dirichlet_rag`** | 89.5% | 89.5% | 88.3% / 85.0% | +0.00 pp `[+0.00, +0.00]` / `[+0.00, +1.00]` | `0 / 0 / 0` | EU wins: none; $H$ wins: none (HO2: `+0.00 pp`, seed `[+0.00, +0.00]`, 2-way `[+0.00, +0.00]`) |
| **`c_q_hybrid_curiosity`** | 68.2% | 68.2% | 64.7% / 60.2% | +0.00 pp `[+0.00, +0.00]` / `[-0.82, +0.00]` | `0 / 0 / 0` | EU wins: none; $H$ wins: none (HO2: `+0.00 pp`, seed `[+0.00, +0.00]`, 2-way `[+0.00, +0.99]`) |
<!-- AUTO:TABLE_2:END -->

### Table 3: Reproducible Structural & Wording Perturbation Stress Tests (Frozen Thresholds, 30 Seeds)

Generated verbatim by committed [`experiments/run_perturbation_probes.py`](experiments/run_perturbation_probes.py) → [`results/perturbation_probes.json`](results/perturbation_probes.json). Every cell uses a **strictly disjoint partition** `Calibrated Acc % (ok / abst_not_ok / wrong)` where `ok + abst_not_ok + wrong == n` (`120` per regime, `600` for `val_multiquant`):

<!-- AUTO:TABLE_3:START -->
| Perturbation Probe (Regime) | `fisher_rao` (HO / HO2) | `committee_plus_sheaf` (HO / HO2) | `logtoku` (HO / HO2) | `entropy_only` (HO / HO2) |
| :--- | :---: | :---: | :---: | :---: |
| **`r3_cues_c`** (published R3 probe **unchanged**, `contradiction`) | 55.8% `(67/35/18)` / 58.3% `(70/30/20)` | 55.8% `(67/35/18)` / 58.3% `(70/30/20)` | 51.7% `(62/31/27)` / 56.7% `(68/28/24)` | 55.8% `(67/34/19)` / 58.3% `(70/29/21)` |
| **`res_noref`** (0% resolver back-refs, `contradiction`) | 58.3% `(70/32/18)` / 54.2% `(65/29/26)` | 58.3% `(70/32/18)` / 54.2% `(65/29/26)` | 56.7% `(68/30/22)` / 55.8% `(67/23/30)` | 58.3% `(70/32/18)` / 54.2% `(65/27/28)` |
| **`contra_ref`** (conflicting doc cites rival, `contradiction`) | 74.2% `(89/23/8)` / 66.7% `(80/29/11)` | 74.2% `(89/23/8)` / 66.7% `(80/29/11)` | 70.0% `(84/18/18)` / 67.5% `(81/22/17)` | 74.2% `(89/21/10)` / 66.7% `(80/26/14)` |
| **`echo_ref`** (copy-echo cites rival, `contradiction`) | 74.2% `(89/20/11)` / 66.7% `(80/23/17)` | 75.0% `(90/20/10)` / 66.7% `(80/23/17)` | 72.5% `(87/16/17)` / 64.2% `(77/20/23)` | 74.2% `(89/18/13)` / 65.0% `(78/22/20)` |
| **`old_superseded`** (passive `"This reading was later superseded"`, `contradiction`) | 74.2% `(89/20/11)` / 66.7% `(80/25/15)` | 75.0% `(90/19/11)` / 66.7% `(80/24/16)` | 70.8% `(85/15/20)` / 63.3% `(76/18/26)` | 74.2% `(89/18/13)` / 65.0% `(78/19/23)` |
| **`old_retracted`** (passive `"This reading was later retracted"`, `contradiction`) | 74.2% `(89/20/11)` / 66.7% `(80/25/15)` | 74.2% `(89/19/12)` / 66.7% `(80/24/16)` | 70.8% `(85/15/20)` / 62.5% `(75/17/28)` | 74.2% `(89/18/13)` / 64.2% `(77/18/25)` |
| **`res_passive_prior`** (`"The earlier figures have been superseded"` on resolver) | 74.2% `(89/20/11)` / 66.7% `(80/25/15)` | 75.0% `(90/20/10)` / 66.7% `(80/24/16)` | 70.8% `(85/15/20)` / 62.5% `(75/14/31)` | 74.2% `(89/17/14)` / 63.3% `(76/17/27)` |
| **`echo_superseded`** (`"That figure has since been superseded"` on echo) | 89.2% `(107/13/0)` / 84.2% `(101/19/0)` | 89.2% `(107/13/0)` / 84.2% `(101/19/0)` | 84.2% `(101/13/6)` / 80.8% `(97/17/6)` | 89.2% `(107/13/0)` / 84.2% `(101/19/0)` |
| **`shared_template`** (all docs share identical sheet prose (strips echo/ref cues)) | 38.3% `(46/31/43)` / 40.8% `(49/29/42)` | 38.3% `(46/30/44)` / 40.8% `(49/29/42)` | 39.2% `(47/30/43)` / 42.5% `(51/28/41)` | 38.3% `(46/30/44)` / 40.8% `(49/28/43)` |
| **`res_prelim`** (`"This supersedes the preliminary..."`) | 90.8% `(109/10/1)` / 83.3% `(100/15/5)` | 90.8% `(109/10/1)` / 82.5% `(99/15/6)` | 83.3% `(100/5/15)` / 74.2% `(89/7/24)` | 88.3% `(106/6/8)` / 75.8% `(91/9/20)` |
| **`neg_scope`** (unrelated negated clause on true links, `clean`) | 68.3% `(82/34/4)` / 72.5% `(87/25/8)` | 67.5% `(81/34/5)` / 73.3% `(88/24/8)` | 68.3% `(82/34/4)` / 72.5% `(87/25/8)` | 68.3% `(82/34/4)` / 72.5% `(87/25/8)` |
| **`fc_flip`** (swap false/true link dates, `lexical_decoy`) | 67.5% `(81/14/25)` / 56.7% `(68/20/32)` | 52.5% `(63/24/33)` / 50.8% `(61/22/37)` | 67.5% `(81/14/25)` / 56.7% `(68/21/31)` | 67.5% `(81/14/25)` / 56.7% `(68/21/31)` |
| **`tt_flip`** (*control: swap dates of 2 true link docs, `lexical_decoy`*) | 80.8% `(97/9/14)` / 77.5% `(93/17/10)` | 58.3% `(70/22/28)` / 55.0% `(66/22/32)` | 80.8% `(97/9/14)` / 77.5% `(93/17/10)` | 80.8% `(97/9/14)` / 77.5% `(93/17/10)` |
| **`true_legacy`** (`"Crews also retired legacy cabling..."`, `clean`) | 99.2% `(119/0/1)` / 99.2% `(119/1/0)` | 98.3% `(118/0/2)` / 100.0% `(120/0/0)` | 99.2% `(119/0/1)` / 99.2% `(119/1/0)` | 99.2% `(119/0/1)` / 99.2% `(119/1/0)` |
| **`val_multiquant`** (`"At 50% load, ..."`, 5-regime macro, $n=600$) | 90.0% `(540/30/30)` / 85.2% `(511/49/40)` | 85.3% `(512/45/43)` / 80.3% `(482/53/65)` | 89.2% `(535/26/39)` / 84.7% `(508/40/52)` | 89.8% `(539/28/33)` / 84.8% `(509/43/48)` |
<!-- AUTO:TABLE_3:END -->

*(Honest notes on Table 3: (1) On **`shared_template`**, stripping all prose cues leaves dated non-echo instances intact, while on dated newer copy-echoes the unmarked newer echo wins (`43/43` HO, `42/43` HO2 wrong) because date alone cannot distinguish a fresh test from an unlabeled copy. (2) **`neg_scope`** regressed from `98.3% / 99.2%` in `v0.7.0` to **`68.3% / 72.5%`** in `v0.8.0` because appending `", and the setup does not need manual tuning."` to link sentences interacts with the new trailing-preposition/length guards on one of the HO/HO2 link forms; we leave Commit 2 unmodified per pre-registration and flag this explicitly as an open fix for `v0.9.0`.)*

![Held-Out Adversarial NLP Curiosity Heatmap](diagrams/calibrated_accuracy_heatmap.png)

![Dev vs Held-Out vs Held-Out 2 Generalization and Contradiction vs Abstention](diagrams/regime_bars_and_abstention.png)

---

### Table 4: Active Corpus Explorer & Sheaf Contradiction Auditor (Held-Out & Held-Out 2, $N = 30$, 45% Budget)

*(Every resolution is verified strictly post-hoc against `doc.kind == 'resolution'`, and all paired Wilcoxon tests for `contradiction_audit` use **correct resolutions only**.)*

<!-- AUTO:TABLE_4:START -->
| Strategy | `contradiction_audit` Correct / Wrong $H^1$ (HO / HO2) ↑ | Correct-Res $p_{\text{holm}}$ vs `c_q_active` (HO / HO2) | `boilerplate_noisy_tv` Unique Claims (HO / HO2) ↑ | `boilerplate_noisy_tv` Boilerplate Read (HO / HO2) ↓ | Noise $p_{\text{holm}}$ (HO / HO2) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`c_q_active`** *(Ours)* | 0.97 / 0.10 / 1.20 / 0.07 *(Dev: 1.50 / 0.10)* | — | 17.90 / 17.70 *(Dev: 20.73)* | 18.3% / 18.4% *(Dev: 18.5%)* | — |
| **`tfidf_novelty`** | 0.43 / 0.03 / 0.80 / 0.00 *(Dev: 1.40 / 0.30)* | `0.0013` / `0.0534` | 11.33 / 10.87 *(Dev: 13.10)* | 48.4% / 50.5% *(Dev: 50.2%)* | `5.94e-6` / `6.41e-6` |
| **`longest_first`** | 0.67 / 0.10 / 0.93 / 0.00 *(Dev: 1.03 / 0.13)* | `0.0606` / `0.2513` | 11.67 / 11.77 *(Dev: 14.60)* | 44.4% / 44.0% *(Dev: 37.8%)* | `5.94e-6` / `6.41e-6` |
| **`sequential`** | 0.20 / 0.03 / 0.47 / 0.00 *(Dev: 0.67 / 0.07)* | `1.92e-4` / `0.0012` | 12.93 / 12.67 *(Dev: 14.33)* | 40.9% / 42.2% *(Dev: 41.3%)* | `5.94e-6` / `6.41e-6` |
| **`random`** | 0.23 / 0.03 / 0.43 / 0.00 *(Dev: 0.67 / 0.13)* | `3.68e-4` / `0.0012` | 13.47 / 12.80 *(Dev: 14.13)* | 38.3% / 41.4% *(Dev: 41.7%)* | `5.94e-6` / `6.41e-6` |
| **`shortest_first`** | 0.00 / 0.00 / 0.33 / 0.10 *(Dev: 0.17 / 0.07)* | `2.51e-5` / `0.0012` | 14.30 / 13.27 *(Dev: 14.00)* | 37.7% / 42.1% *(Dev: 43.2%)* | `5.94e-6` / `6.41e-6` |
<!-- AUTO:TABLE_4:END -->

*(Honest ablation & scope note (`A7`): Round-7 ablations on `c_q_active` showed that **online repulsion** from already-read noisy embeddings does the boilerplate-avoidance work (`26.8% -> 18.3%` boilerplate read), and the **contradiction-seeking term** drives Held-Out resolutions (`0.50 -> 0.97` correct/instance), while **online variance inflation** has negligible effect (`18.2%` vs. `18.3%`). At 45% budget on `contradiction_audit`, `c_q_active` significantly beats `tfidf_novelty`, `sequential`, `random`, and `shortest_first` on Held-Out ($p_{\text{holm}} \le 0.0013$; vs. `longest_first` $p_{\text{holm}} = 0.0606$) and significantly beats `sequential`, `random`, and `shortest_first` on Held-Out 2 ($p_{\text{holm}} = 0.0012$; vs. `tfidf_novelty` $p_{\text{holm}} = 0.0534$, `longest_first` $p_{\text{holm}} = 0.2513$). On `boilerplate_noisy_tv`, `c_q_active` cuts noise by more than half across all 3 splits (`18.3%–18.5%` vs. `37.7%–50.5%`, all $p_{\text{holm}} \le 6.41 \times 10^{-6}$).)*

![Active Corpus Explorer and Sheaf Contradiction Auditor](diagrams/active_auditor_and_sheaf.png)

---

## CLI & MCP Server Usage (Hermes Integration)

### CLI (`ecnlp`)

```bash
# 1. Verify all 5 SymPy mathematical proofs
ecnlp verify

# 2. Actively audit a folder of Markdown/text/JSON/PDF documents for H^1 contradictions
ecnlp audit ./docs --budget 2000 --strategy c_q_active

# 3. Run curiosity-driven multi-hop RAG over local documents (default: fisher_rao_retrieval_rag)
ecnlp query "What is the latency of the subsystem used by HeliosNet12?" --corpus ./docs --method fisher_rao_retrieval_rag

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
      # to approved directories (colon-separated). Setting this to blank/':' fails closed!
      ECNLP_ALLOWED_ROOTS: /path/to/your/documents
    enabled: true
```

---

## Adversarial Red-Team Audits & Lessons Learned

- **Adversarial Audit Log ([ADVERSARIAL_AUDIT.md](ADVERSARIAL_AUDIT.md)):** Full eight-round audit history (`Pre-release` → `Round 1` [recommendations.md](recommendations.md) → `Round 2` [recommendations2.md](recommendations2.md) → `Round 3` [recommendations3.md](recommendations3.md) → `Round 4` [recommendations4.md](recommendations4.md) → `Round 5` [recommendations5.md](recommendations5.md) → `Round 6` [recommendations6.md](recommendations6.md) → `Round 7` [recommendations7.md](recommendations7.md)) with verbatim citations and 85/85 permanent regression tests.
- **Lessons Learned ([LESSONS_LEARNED.md](LESSONS_LEARNED.md)):** Cross-testbed synthesis across **46,445 benchmark trials** (2,165 RL + 43,200 NLP RAG + 1,080 active-auditor) and **16 adversarial audit rounds**.

---

## Literature Grounding (via PGIS Knowledge Graph)

- **MultiHop-RAG** (`arXiv:2401.15391`): Inference, Comparison, Temporal, and Null multi-hop query taxonomy.
- **MIND** (*Memory-Aware and Uncertainty-Guided Retrieval for Multi-Hop QA*, `arXiv:2503.23095`): Entropy + attention-influence dynamic retrieval trigger & entity filtering.
- **LogTokU** (*Logits-Induced Token Uncertainty*, `arXiv:2502.00290v5`): Single-pass Dirichlet decomposition of aleatoric vs. epistemic uncertainty.
- **R-Search** (`arXiv:2506.04185`): Search-vs-Reason POMDP formulation for multi-hop document reasoning.
- **SLM-V3 Fisher-Rao & Sheaf Memory** (`arXiv:2603.14588`): $\Theta(d)$ diagonal Gaussian Fisher-Rao geometric retrieval and cellular-sheaf consistency checking.
- **ReSeek** (`arXiv:2510.00568`): Failure analysis of iterative search agents under consistently irrelevant/decoy retrieval.
- **Efficient Exploration for LLMs** (`arXiv:2402.00396`): Epistemic Neural Networks for active exploration in language models.
- **PGIS Canonical Mechanisms**: `Bayesian Surprise / VIME`, `Geodesic Belief Surprise (Fisher-Rao)`, `Learning Progress / Gamma-Progress`, and `Epistemic Research-Selection Policy C(q)`.
