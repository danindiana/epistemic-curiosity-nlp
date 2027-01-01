<p align="center">
  <img src="assets/logo.png" alt="Epistemic Curiosity NLP Logo" width="420" />
</p>

<h1 align="center">Epistemic Curiosity NLP (v0.11.0)</h1>

<p align="center">
  <strong>Deterministic Multi-Hop Technical-Document RAG, Pairwise-Fiber / Cellular-Sheaf Contradiction Auditing, and a 5-Regime Adversarial NLP Curiosity Testbed — with CLI &amp; MCP Server</strong>
</p>

<p align="center">
  <a href="https://github.com/danindiana/epistemic-curiosity-nlp/releases/tag/v0.11.0"><img src="https://img.shields.io/badge/Release-v0.11.0-10B981?style=for-the-badge" alt="Release v0.11.0" /></a>
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11+" />
  <img src="https://img.shields.io/badge/SymPy-5%2F5%20Proofs%20Passing-06B6D4?style=for-the-badge" alt="5/5 SymPy Proofs" />
  <img src="https://img.shields.io/badge/PyTest-96%2F96%20Passing-8B5CF6?style=for-the-badge" alt="96/96 PyTests" />
  <img src="https://img.shields.io/badge/Benchmark-43%2C200%20RAG%20%2B%201%2C080%20Audit%20Trials-EC4899?style=for-the-badge" alt="43,200 RAG + 1,080 Audit Trials" />
  <img src="https://img.shields.io/badge/MCP-Stdio%20Server%20Included-F59E0B?style=for-the-badge" alt="MCP Server Included" />
  <img src="https://img.shields.io/badge/License-MIT-64748B?style=for-the-badge" alt="MIT License" />
</p>

> **Explicit Scope:** This package is a **deterministic, zero-LLM-API** multi-hop RAG, contradiction-auditing, and active-reading testbed for English technical corpora covering 7 primary scalar metrics (`latency`, `throughput`, `accuracy`, `power`, `memory`, `bandwidth`, `year`, plus exact-match pre-nominal or post-measurement state qualifiers such as `idle_power`, `sleep_power`, `maximum_latency`, `p999_latency`, `worst_case_latency`, `heavy_load_latency`), CamelCase / Title-Case / hardware-SKU (`H100`, `RTX4090`) system identifiers (filtering reference/ticket/change/order/fiscal-year codes like `INC4021`, `CHG4021`, `PO4512`, `FY25`), single-reading declarative sentences, Markdown heading stacks/lists/tables (handling setext headings and unclosed fences), and explicit publication dates. All in-repo benchmark tables come from procedurally generated corpora whose Dev / Held-Out / Held-Out 2 templates are disjoint **but visible to the implementer**; external unseen-wording transfer audited independently by Claude on auditor-held families `S7–S10` (`S10` SHA-256 `978ee94f…`) is quoted verbatim alongside Table 1 below. **Deduplication policy (`D7`):** Substantive wrapped forwards (`>= 10` date-stripped 3-shingles, `>= 0.85` containment) collapse against their anchor whether same-date, undated, or re-dated (requiring wrapper-length asymmetry `>= +3` shingles or `>= 0.98` containment across different explicit dates), whereas two equal-length reports on a shared boilerplate form with different dates and distinct filled-in lines remain separate unless near-verbatim (`>= 0.97` date-stripped Jaccard); distinguishing two character-identical differently-dated forms without external provenance metadata is out of scope for text-only deduplication. Transfer to arbitrary open-domain prose or LLM extractors is out of scope.

---

## Single-Command Install (`curl`)

Install both the **`ecnlp`** CLI and the **`ecnlp-mcp`** zero-dependency JSON-RPC MCP stdio server (ready for **Hermes** or any MCP client) in one command:

```bash
curl -fsSL https://raw.githubusercontent.com/danindiana/epistemic-curiosity-nlp/main/install.sh | bash
```

Pin a specific release tag (pass `ECNLP_VERSION` to `bash` after the pipe):

```bash
curl -fsSL https://raw.githubusercontent.com/danindiana/epistemic-curiosity-nlp/main/install.sh | ECNLP_VERSION=v0.11.0 bash
```

Or install from source with optional PDF (`[pdf]`) and diagram plotting (`[plot]`) extras:

```bash
git clone https://github.com/danindiana/epistemic-curiosity-nlp.git
cd epistemic-curiosity-nlp
uv venv .venv --python 3.12
uv pip install --python .venv/bin/python -e ".[dev,pdf,plot]"
```

---

## What Changed in `v0.11.0` (External Round-10 Adversarial Audit Remediation)

An external Round-10 adversarial audit ([recommendations10.md](recommendations10.md), logged in [ADVERSARIAL_AUDIT.md](ADVERSARIAL_AUDIT.md)) confirmed `v0.10.0`'s clean 3-commit provenance (`e6369f3 → 98ddfb9 → 9002693`, zero amends), byte-identical archive & probe reproduction, `C2` auto-hashed `heldout_run.log`, zero `S9` 4-gram leakage, and real question-transfer gains (`+27/+29 pp` on `S9`, `+8.8/+7.7 pp` on `S10`), while exposing **9 findings (`K1–K9`)** and **10 actions (`D1–D10`)** — including a critical re-dated wrapped-forward regression (`K1`), systematic wrong answers from `C5`'s broad uncertain-depth fallback (`K2`), and over-broad whole-clause qualifier stealing (`K4`).

In **`v0.11.0`**, actions **`D1–D8` and `D10`** were implemented cleanly in pre-registered Commit 2 (`2f0a6da`, **zero amends**, `96/96` PyTest including 30-trial randomized property tests and 10+ self-written neighbor variations per mechanism, `5/5` SymPy; `D9`/`C4` — independent held-out templates written without `src/` access — remains an external-author process item paired with explicit `S7–S10` transfer reporting below):

1. **Asymmetric re-dated/undated forward deduplication & shared-form preservation (`D1`, `D7`, `K1`, `K7`):** Dropped `_forward_of`'s same-date-only requirement while preserving short-note protection (`>= 10` date-stripped 3-shingles) and requiring genuine wrapping asymmetry (`len(cand) >= len(anchor) + 3` or containment `>= 0.98`, and `>= 0.97` date-stripped Jaccard for symmetric different-date peers). Re-dated and undated wrapped forwards of a false page now collapse to `1` source without breaking `C1` short-note monotonicity, DEV corroborated chains (`90.3%` Dev / `88.8%` HO / `85.5%` HO2), or two independent reports filling out a shared boilerplate form on different dates with distinct filled-in lines (`test_r10_d1_redated_wrapped_forwards_property`).
2. **Safe two-system comparisons & opt-in uncertain-depth fallback (`D2`, `K2`):** Two-system questions (`len(entities) >= 2`) with unrecognized comparison wording now **always abstain** (zero numeric guesses!); `"more <adjective>"` (`more responsive`) no longer triggers `max`; direct 0-hop questions (including possessive pre-modifiers like `"R's measured latency"` and appearance verbs like `"what latency appeared in the telemetry sheet?"`) never leak a linked component's reading; `"what R is built from"` parses directly as 1-hop; and `parse_depth_uncertain` is now strictly opt-in and abstains whenever both root and component carry readings (`test_r10_d2_two_system_and_direct_question_safety`).
3. **Strict pre-nominal / post-state qualifiers & generalized status/correction scope (`D4`, `D5`, `K4`, `K5`):** Document-side qualifier detection (`_qualify_metric_predicate`) now inspects ONLY the modifier directly before the metric (guarding active verbs `"The team read latency..."`) or bare state predicates strictly after the metric (`when idle`, `in sleep mode`, `under heavy load`), restoring `100%` of context-rich plain readings (`hot aisle`, `cold room`, `active service`, `Random Access Lab`, `write-ahead logging`, `static bench`, `mean improvement`). Question-side parsing preserves ANY unknown pre-/post-metric qualifier (`p999`, `worst-case`, `95th percentile`, `under heavy load`, `steady-state`) for exact matching and preserves `minimum`/`maximum` qualifiers in `"lower minimum latency"` comparisons. Status retraction now handles descriptive adjectives (`bench reading`, `first reading`), adverbs (`has now been retracted`), `"The measurement above"`, `"is no longer valid"`, `"disregard/ignore this reading"`, and `"Correction: the latency is actually 15 ms."` while keeping unrelated-hardware/year/metric status notes isolated (`test_r10_d4_d5_qualifiers_and_status_neighbors`).
4. **Structural clause negation, non-reporting passive-`in` & copular links, hardened verifier, upgraded AURC diagram & Markdown polish (`D3`, `D6`, `D8`, `D10`, `K6`, `K8`, `K9`):** Upgraded `_value_clause_is_negated` with outer truth-falsifying matrix detection (`"It is false that..."`), non-measurement parenthetical & relative-clause stripping, semicolon/dash/subordinate splitting, and `"and not 15 ms"` handling; unblocked `"placed inside"` (`(?:be|along|out)side`), replaced the passive-`in` verb allowlist with discourse-verb/document-noun rejection (`contained/included/bundled/packaged/placed in`), expanded copular architectural exemptions (`built on top of`, `front end to`, `client of`) & `"inspired by"` rejection, and stripped `(see INC4021)` / `(change CHG4021)` / `per JIRA OPS4021` metadata references. Upgraded `verify_readme_tables.py` to validate 64-char `preregistration_sha256` against `preregistration.json`, recompute all 10 method lines in `results/heldout_run.log` from `aggregated_summary.json`, and reject raw HTML `<table>` and lowercase `<!-- auto:... -->` markers; populated the external `S7–S10` transfer table (`D3`, explicitly marked as quoted from `recommendations10.md` §2); updated `diagrams/budget_pareto_and_ablation.png` right panel to show within-policy `AURC(EU)` vs. `AURC(H)`; and handled unclosed Markdown fences, setext headings, H2 prose notes, and `"Version V2 of X"` / `"Lot L77 of X"` prefixes (`test_r10_d6_d8_d10_clause_negation_links_verifier_markdown`).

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

## Pre-Registered `v0.11.0` Benchmark Results (Dev + Held-Out + Held-Out 2)

All results below were generated from a clean pre-registered Commit 2 (`2f0a6da`, `git_dirty = False`, zero amends, [`preregistration.json`](preregistration.json) SHA-256 `24dc712a…`, `S10` SHA-256 `978ee94f…`, auto-generated & SHA-256-hashed stdout in [`results/heldout_run.log`](results/heldout_run.log) SHA-256 `f4002951…`) spanning **21,600 primary RAG episodes** (`7,200` Dev + `7,200` Held-Out + `7,200` Held-Out 2) plus **21,600 matched-budget sweep episodes** (`B ∈ {180, 260, 350}`) and **1,080 Active Corpus Explorer trials**. All five tables and the prose summary block below are generated from `results/*.json` and verified against recomputed `.jsonl.gz` archives, `manifest.json`, `preregistration.json`, `results/heldout_run.log` (all 10 method lines recomputed), and `symbolic_verification.json` by [`experiments/verify_readme_tables.py`](experiments/verify_readme_tables.py).

<!-- AUTO:PROSE_SUMMARY:START -->
*(Auto-verified from `results/*.json`: `fisher_rao_retrieval_rag` reaches `90.3%` Dev / `88.8%` HO / `85.5%` HO2, Wrong All `21 / 24`, Net $C-W$ `+512 / +489` vs `entropy_only_rag` `+510 / +478`, within-policy AURC(EU vs $H$) `0.156 vs 0.178` HO (`+0.022` `[+0.006, +0.038]`) and `0.199 vs 0.217` HO2 (`+0.018` `[+0.005, +0.035]`). Per-regime `fisher_rao_retrieval_rag` [DEV/HO/HO2]: `clean_multihop` `100.0% / 100.0% / 97.5%`, `boilerplate_noisy_tv` `95.0% / 90.8% / 87.5%`, `lexical_decoy_trap` `68.3% / 79.2% / 75.8%`, `contradiction_audit` `88.3% / 74.2% / 66.7%`, `unanswerable_boundary` `100.0% / 100.0% / 100.0%`.)*
<!-- AUTO:PROSE_SUMMARY:END -->

### Table 1 (Primary): Matched-Budget Pareto Sweep ($B \in \{180, 260, 350, 1200\}$ Tokens, Held-Out Seeds 1000–1029)

*(Note: **Wrong All** counts every wrong answer across all 600 questions per split, including unanswerable questions answered instead of abstained; **Net $C-W$** reports `Correct - Wrong All`. On HO2 `clean_multihop`, `fisher_rao` scores `97.5%` vs. `99.2%` in `v0.8.0` because two incomplete comparisons now abstain instead of guessing.)*

<!-- AUTO:TABLE_1:START -->
| Policy | $B = 180$ tok | $B = 260$ tok | $B = 350$ tok | $B = 1200$ (Held-Out) | **Held-Out 2 (Family C)** | Dev ($B=1200$) | Wrong All (HO / HO2) | Net $C-W$ (HO / HO2) | AURC (HO / HO2) ↓ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`entropy_only_rag`** | 47.0% / 160 | 72.0% / 240 | 82.2% / 332 | 89.0% / 379 | 85.2% / 370 | 90.3% | 24 / 33 | +510 / +478 | 0.166 / 0.245 |
| **`fisher_rao_retrieval_rag`** | 47.2% / 160 | 72.0% / 241 | 82.0% / 328 | 88.8% / 369 | 85.5% / 365 | 90.3% | 21 / 24 | +512 / +489 | 0.156 / 0.199 |
| **`logtoku_dirichlet_rag`** | 46.8% / 160 | 71.3% / 239 | 81.5% / 328 | 88.3% / 374 | 85.0% / 365 | 89.7% | 29 / 37 | +501 / +473 | 0.199 / 0.262 |
| **`mind_uncertainty_rag`** | 47.0% / 160 | 68.2% / 235 | 79.3% / 318 | 85.2% / 360 | 84.7% / 357 | 87.8% | 46 / 48 | +465 / +460 | 0.263 / 0.289 |
| **`committee_disagreement_rag`** | 47.5% / 160 | 69.7% / 241 | 78.3% / 332 | 82.8% / 383 | 81.5% / 379 | 85.7% | 23 / 26 | +474 / +463 | 0.186 / 0.214 |
| **`committee_plus_sheaf`** *(Abl.)* | 47.5% / 160 | 69.8% / 241 | 77.5% / 332 | 81.3% / 383 | 79.5% / 378 | 84.2% | 32 / 43 | +456 / +434 | 0.201 / 0.237 |
| **`c_q_hybrid_curiosity`** | 51.3% / 148 | 60.0% / 178 | 63.5% / 190 | 64.7% / 193 | 60.2% / 188 | 65.8% | 74 / 98 | +314 / +263 | 0.384 / 0.483 |
| **`c_q_no_cost`** *(Abl.)* | 51.8% / 147 | 60.0% / 177 | 63.5% / 189 | 64.3% / 193 | 60.0% / 188 | 65.3% | 81 / 100 | +305 / +260 | 0.401 / 0.483 |
| **`gehc_nlp_belief_shift`** | 54.5% / 145 | 59.5% / 171 | 62.7% / 176 | 62.8% / 177 | 57.8% / 172 | 61.8% | 72 / 94 | +305 / +253 | 0.399 / 0.493 |
| **`iterative_bm25_naive`** | 39.7% / 146 | 48.8% / 208 | 54.7% / 260 | 57.0% / 281 | 59.5% / 270 | 59.8% | 87 / 90 | +255 / +267 | 0.401 / 0.393 |
| **`fixed_topk_cosine`** | 32.7% / 114 | 32.7% / 114 | 32.7% / 114 | 32.7% / 114 | 33.5% / 113 | 37.2% | 54 / 63 | +142 / +138 | 0.785 / 0.828 |
| **`shortest_first_rag`** *(Ctrl)* | 24.5% / 171 | 24.8% / 248 | 25.3% / 329 | 25.3% / 358 | 27.5% / 353 | 28.2% | 12 / 18 | +140 / +147 | 0.949 / 0.939 |
<!-- AUTO:TABLE_1:END -->

*External Unseen-Wording Transfer (`D3`/`D8`, **quoted verbatim from [`recommendations9.md`](recommendations9.md) & [`recommendations10.md`](recommendations10.md) §2** — audited independently by Claude on auditor-held families `S7–S10`, `fisher_rao_retrieval_rag`, 5-regime macro HO / HO2; not recomputed from in-repo JSON by `verify_readme_tables.py`):*

<!-- EXTERNAL_TRANSFER:START -->
| Evaluation Family (HO / HO2, `fisher_rao`) | `v0.11.0` (Current) | `v0.10.0` (Quoted from `recommendations10.md` §2) | `v0.9.0` (Quoted from R9/R10) | `v0.7.0` (Quoted from R8/R9) |
| :--- | :---: | :---: | :---: | :---: |
| **In-repo templates (familiar to author)** | **88.8% / 85.5%** *(21 / 24 wrong)* | 88.8% / 85.5% *(21 / 24 wrong)* | 88.5% / 85.2% *(21 / 24 wrong)* | 79.2% / 72.3% |
| **External `S10` values** (unseen in R10) | *(pending external audit)* | **88.2% / 86.0%** | 88.0% / 85.7% | — |
| **External `S10` links** (unseen in R10) | *(pending external audit)* | **65.2% / 58.5%** | 65.0% / 58.5% | — |
| **External `S10` questions** (unseen in R10) | *(pending external audit)* | **75.8% / 76.7%** *(50 / 46 wrong; Net +405 / +414)* | 67.0% / 69.0% *(21 / 16 wrong; Net +381 / +398)* | — |
| **External `S10` all-reworded combined** | *(pending external audit)* | **46.8% / 45.3%** *(50 / 44 wrong; Net +231 / +228)* | 43.2% / 43.2% *(21 / 22 wrong; Net +238 / +237)* | — |
| **External `S9` values / links** | *(pending external audit)* | 88.2% / 86.0% (val) · 68.3% / 58.3% (link) | 87.8% / 85.7% (val) · 67.8% / 58.3% (link) | — · 71.8% / 67.5% (link) |
| **External `S9` questions** | *(pending external audit)* | **73.2% / 73.3%** *(68 / 70 wrong; Net +371 / +370)* | 46.3% / 44.0% *(18 / 18 wrong; Net +260 / +246)* | 71.7% / 69.8% *(108 / 105 wrong; Net +322 / +314)* |
| **External `S9` all-reworded combined** | *(pending external audit)* | **54.0% / 49.8%** *(71 / 65 wrong; Net +253 / +234)* | 37.8% / 36.0% *(19 / 18 wrong; Net +208 / +198)* | 61.8% / 59.5% *(101 / 104 wrong; Net +270 / +253)* |
| **External `S7` / `S8` questions** | *(pending external audit)* | — | 67.5% / 68.3% (`S7`) · 76.0% / 73.8% (`S8`) | 70.0% / 71.7% (`S7`) · 74.5% / 71.7% (`S8`) |
<!-- EXTERNAL_TRANSFER:END -->

*Honest ranking, ablation, and pre-registered contrast notes (`D1–D3`, `D7`):*
- **In-repo accuracy vs. unseen-wording transfer:** On in-repo templates, `v0.11.0` matches `v0.10.0` exactly (`fisher_rao_retrieval_rag`: **`88.8%` HO / `85.5%` HO2**, `Wrong All 21 / 24`, `Net C-W +512 / +489` — essentially tied with `entropy_only_rag` on HO at `+512 vs +510`, while clearly leading on HO2 at `+489 vs +478`). However, as the quoted external transfer table above shows, in-repo scores reflect templates visible to the author and do **not** transfer 1-for-1 to unseen phrasing (`v0.10.0` reached `75.8% / 76.7%` on `S10` questions with `50 / 46` wrong, `Net +405 / +414`, and `46.8% / 45.3%` when all wording changed together, `Net +231 / +228` vs. `v0.9.0`'s `+238 / +237` because `C5`'s broad fallback increased wrong answers on unrecognized two-system comparisons and direct questions). `v0.11.0` closes those `K1`/`K2`/`K4`/`K5`/`K6` wrong-answer pathways via property-tested fixes, pending external Round-11 verification.
- **Fisher–Rao retrieval vs. plain cosine is NOT statistically significant here:** `fisher_rao_retrieval_rag` (`88.8%` HO / `85.5%` HO2) essentially ties `entropy_only_rag` (`89.0%` HO / `85.2%` HO2) and edges `logtoku_dirichlet_rag` non-significantly (`+0.50 pp`, W/T/L `5/23/2`, $p_{\text{holm}}=0.766$ HO; `+0.50 pp`, W/T/L `3/27/0`, $p_{\text{holm}}=0.75$ HO2), while significantly beating `committee_plus_sheaf` (`+7.50 pp`, $p_{\text{holm}}=1.72 \times 10^{-4}$ HO; `+6.00 pp`, $p_{\text{holm}}=3.78 \times 10^{-4}$ HO2). As Round-7 F6 proved by ablation, `record_access` variance updates are inert in single-episode RAG because already-read documents are excluded from subsequent searches.
- **Tight-budget regime ($B = 180$):** 1-doc/step `gehc_nlp_belief_shift` (**`54.5%`** @ `145` tok), `c_q_no_cost` (`51.8%` @ `147` tok), and `c_q_hybrid_curiosity` (`51.3%` @ `148` tok) outperform all 2-doc/step policies (`46.8%–47.5%` @ `160` tok), while 2-doc/step policies dominate from $B \ge 260$ upward.
- **Honest nulls:** `c_q_hybrid_curiosity` vs. `c_q_no_cost` (`+0.33 pp` HO $p_{\text{holm}}=0.6564$; `+0.17 pp` HO2 $p_{\text{holm}}=0.8473$), and `committee_plus_sheaf` trails `committee_disagreement_rag` (`-1.50 pp` HO $p_{\text{holm}}=0.0137$; `-2.00 pp` HO2 $p_{\text{holm}}=0.0137$) once explicit conflict/tie abstention is shared by both.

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

*(Identical trajectories; once incomplete-comparison guessing is removed (`B4`) and explicit abstention on missing candidates, open $H^1$ conflicts, and link ties is enforced across all policies, Dev-tuned EU, Dev-tuned $H$, and threshold-free **Rule-Only** agree **100% (`+0.00 pp`, exact `[+0.00, +0.00]` on both Seed CI and 2-Way CI)** across all 5 policies in Table 2 on both splits. The statistically verified contribution of Dirichlet EU is **within-policy selective-prediction risk-coverage ranking** on chain questions across all 5 Table-2 policies — e.g. `fisher_rao` `0.156 vs 0.178` ($\Delta=+0.022$, 95% CI `[+0.006, +0.038]`, tie-order-invariant) on Held-Out and `0.199 vs 0.217` ($\Delta=+0.018$, 95% CI `[+0.005, +0.035]`) on Held-Out 2; note this does not hold for all 12 policies, as `fixed_topk_cosine` on HO2 slightly favors $H$ at `0.825 vs 0.828`.)*

<!-- AUTO:TABLE_2:START -->
| Policy | Dev-Tuned $H$ (HO) | Dev-Tuned EU (HO) | Rule-Only (HO / HO2) | $\Delta$ (EU - $H$) [Seed CI] / [2-Way CI] | Within-Policy AURC EU vs $H$ (HO / HO2) ↓ | $H$ wrong / $H$ over-abst / $H$ right | Exact Regime Attribution (HO / HO2 $\Delta$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **`fisher_rao_retrieval_rag`** | 88.8% | 88.8% | 88.8% / 85.5% | +0.00 pp `[+0.00, +0.00]` / `[+0.00, +0.00]` | 0.156 vs 0.178 / 0.199 vs 0.217 | `0 / 0 / 0` | EU wins: none; $H$ wins: none (HO2: `+0.00 pp`, seed `[+0.00, +0.00]`, 2-way `[+0.00, +0.00]`) |
| **`committee_plus_sheaf`** | 81.3% | 81.3% | 81.3% / 79.5% | +0.00 pp `[+0.00, +0.00]` / `[+0.00, +0.00]` | 0.201 vs 0.208 / 0.237 vs 0.253 | `0 / 0 / 0` | EU wins: none; $H$ wins: none (HO2: `+0.00 pp`, seed `[+0.00, +0.00]`, 2-way `[+0.00, +0.00]`) |
| **`entropy_only_rag`** | 89.0% | 89.0% | 89.0% / 85.2% | +0.00 pp `[+0.00, +0.00]` / `[+0.00, +0.00]` | 0.166 vs 0.190 / 0.245 vs 0.261 | `0 / 0 / 0` | EU wins: none; $H$ wins: none (HO2: `+0.00 pp`, seed `[+0.00, +0.00]`, 2-way `[+0.00, +0.00]`) |
| **`logtoku_dirichlet_rag`** | 88.3% | 88.3% | 88.3% / 85.0% | +0.00 pp `[+0.00, +0.00]` / `[+0.00, +0.00]` | 0.199 vs 0.221 / 0.262 vs 0.277 | `0 / 0 / 0` | EU wins: none; $H$ wins: none (HO2: `+0.00 pp`, seed `[+0.00, +0.00]`, 2-way `[+0.00, +0.00]`) |
| **`c_q_hybrid_curiosity`** | 64.7% | 64.7% | 64.7% / 60.2% | +0.00 pp `[+0.00, +0.00]` / `[+0.00, +0.00]` | 0.384 vs 0.401 / 0.483 vs 0.497 | `0 / 0 / 0` | EU wins: none; $H$ wins: none (HO2: `+0.00 pp`, seed `[+0.00, +0.00]`, 2-way `[+0.00, +0.00]`) |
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
| **`old_superseded`** (passive `"This reading was later superseded"`, `contradiction`) | 74.2% `(89/20/11)` / 66.7% `(80/25/15)` | 75.0% `(90/20/10)` / 66.7% `(80/25/15)` | 70.8% `(85/15/20)` / 63.3% `(76/18/26)` | 74.2% `(89/18/13)` / 65.0% `(78/19/23)` |
| **`old_retracted`** (passive `"This reading was later retracted"`, `contradiction`) | 74.2% `(89/20/11)` / 66.7% `(80/25/15)` | 73.3% `(88/20/12)` / 66.7% `(80/25/15)` | 70.8% `(85/15/20)` / 62.5% `(75/17/28)` | 74.2% `(89/18/13)` / 64.2% `(77/18/25)` |
| **`res_passive_prior`** (`"The earlier figures have been superseded"` on resolver) | 74.2% `(89/20/11)` / 66.7% `(80/25/15)` | 75.0% `(90/20/10)` / 66.7% `(80/24/16)` | 70.8% `(85/15/20)` / 62.5% `(75/14/31)` | 74.2% `(89/17/14)` / 63.3% `(76/17/27)` |
| **`echo_superseded`** (`"That figure has since been superseded"` on echo) | 89.2% `(107/13/0)` / 84.2% `(101/19/0)` | 89.2% `(107/13/0)` / 84.2% `(101/19/0)` | 84.2% `(101/13/6)` / 80.8% `(97/17/6)` | 89.2% `(107/13/0)` / 84.2% `(101/19/0)` |
| **`shared_template`** (all docs share identical sheet prose (strips echo/ref cues)) | 38.3% `(46/31/43)` / 40.8% `(49/29/42)` | 38.3% `(46/30/44)` / 40.8% `(49/29/42)` | 39.2% `(47/30/43)` / 42.5% `(51/28/41)` | 38.3% `(46/30/44)` / 40.8% `(49/28/43)` |
| **`res_prelim`** (`"This supersedes the preliminary..."`) | 90.8% `(109/10/1)` / 83.3% `(100/15/5)` | 90.8% `(109/10/1)` / 82.5% `(99/15/6)` | 83.3% `(100/5/15)` / 74.2% `(89/7/24)` | 88.3% `(106/6/8)` / 75.8% `(91/9/20)` |
| **`neg_scope`** (unrelated negated clause on true links, `clean`) | 100.0% `(120/0/0)` / 97.5% `(117/3/0)` | 99.2% `(119/1/0)` / 97.5% `(117/3/0)` | 100.0% `(120/0/0)` / 97.5% `(117/3/0)` | 100.0% `(120/0/0)` / 97.5% `(117/3/0)` |
| **`fc_flip`** (swap false/true link dates, `lexical_decoy`) | 66.7% `(80/18/22)` / 53.3% `(64/28/28)` | 45.0% `(54/38/28)` / 45.0% `(54/37/29)` | 66.7% `(80/18/22)` / 53.3% `(64/29/27)` | 66.7% `(80/18/22)` / 52.5% `(63/29/28)` |
| **`tt_flip`** (*control: swap dates of 2 true link docs, `lexical_decoy`*) | 80.0% `(96/14/10)` / 75.0% `(90/22/8)` | 55.0% `(66/35/19)` / 48.3% `(58/41/21)` | 80.0% `(96/14/10)` / 75.0% `(90/22/8)` | 80.0% `(96/13/11)` / 75.0% `(90/22/8)` |
| **`true_legacy`** (`"Crews also retired legacy cabling..."`, `clean`) | 99.2% `(119/1/0)` / 97.5% `(117/3/0)` | 98.3% `(118/2/0)` / 99.2% `(119/1/0)` | 99.2% `(119/1/0)` / 97.5% `(117/3/0)` | 99.2% `(119/1/0)` / 97.5% `(117/3/0)` |
| **`val_multiquant`** (`"At 50% load, ..."`, 5-regime macro, $n=600$) | 88.7% `(532/47/21)` / 83.5% `(501/70/29)` | 83.7% `(502/73/25)` / 77.8% `(467/85/48)` | 88.0% `(528/43/29)` / 83.0% `(498/61/41)` | 88.7% `(532/44/24)` / 83.2% `(499/64/37)` |
<!-- AUTO:TABLE_3:END -->

*(Honest notes on Table 3: (1) On **`shared_template`**, stripping all prose cues leaves dated non-echo instances intact, while on dated newer copy-echoes the unmarked newer echo wins (`43/43` HO, `42/42` HO2 wrong) because date alone cannot distinguish a fresh test from an unlabeled copy. (2) **`neg_scope`** is fully restored from `68.3% / 72.5%` in `v0.8.0` to **`100.0%` (`120/0/0`) HO / `97.5%` (`117/3/0`) HO2 (`0` wrong)** via B6 clause-scoped link polarity, and **`true_legacy`** reaches **`99.2% / 97.5%` (`0` wrong)**.)*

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

*(Honest ablation & scope note (`B8`): Component ablations on `c_q_active` (`v0.8.0` / Round 8) showed that **online repulsion** from already-read noisy embeddings does the boilerplate-avoidance work (`27.0% -> 18.3%` boilerplate read on Held-Out), and the **contradiction-seeking term** drives Held-Out resolutions (`0.40 -> 0.97` correct/instance), while **online variance inflation** has negligible effect (`18.3%` vs. `18.3%`). At 45% budget on `contradiction_audit`, `c_q_active` significantly beats `tfidf_novelty`, `sequential`, `random`, and `shortest_first` on Held-Out ($p_{\text{holm}} \le 0.0013$; vs. `longest_first` $p_{\text{holm}} = 0.0606$) and significantly beats `sequential`, `random`, and `shortest_first` on Held-Out 2 ($p_{\text{holm}} = 0.0012$; vs. `tfidf_novelty` $p_{\text{holm}} = 0.0534$, `longest_first` $p_{\text{holm}} = 0.2513$). On `boilerplate_noisy_tv`, `c_q_active` cuts noise by more than half across all 3 splits (`18.3%–18.5%` vs. `37.7%–50.5%`, all $p_{\text{holm}} \le 6.41 \times 10^{-6}$).)*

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

- **Adversarial Audit Log ([ADVERSARIAL_AUDIT.md](ADVERSARIAL_AUDIT.md)):** Full eleven-round audit history (`Pre-release` → `Round 1` [recommendations.md](recommendations.md) → `Round 2` [recommendations2.md](recommendations2.md) → `Round 3` [recommendations3.md](recommendations3.md) → `Round 4` [recommendations4.md](recommendations4.md) → `Round 5` [recommendations5.md](recommendations5.md) → `Round 6` [recommendations6.md](recommendations6.md) → `Round 7` [recommendations7.md](recommendations7.md) → `Round 8` [recommendations8.md](recommendations8.md) → `Round 9` [recommendations9.md](recommendations9.md) → `Round 10` [recommendations10.md](recommendations10.md)) with verbatim citations and 96/96 permanent regression tests.
- **Lessons Learned ([LESSONS_LEARNED.md](LESSONS_LEARNED.md)):** Cross-testbed synthesis across **46,445 benchmark trials** (2,165 RL + 43,200 NLP RAG + 1,080 active-auditor) and **19 adversarial audit rounds**.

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
