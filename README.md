<p align="center">
  <img src="assets/logo.png" alt="Epistemic Curiosity NLP Logo" width="420" />
</p>

<h1 align="center">Epistemic Curiosity NLP (v0.9.0)</h1>

<p align="center">
  <strong>Deterministic Multi-Hop Technical-Document RAG, Pairwise-Fiber / Cellular-Sheaf Contradiction Auditing, and a 5-Regime Adversarial NLP Curiosity Testbed — with CLI &amp; MCP Server</strong>
</p>

<p align="center">
  <a href="https://github.com/danindiana/epistemic-curiosity-nlp/releases/tag/v0.9.0"><img src="https://img.shields.io/badge/Release-v0.9.0-10B981?style=for-the-badge" alt="Release v0.9.0" /></a>
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11+" />
  <img src="https://img.shields.io/badge/SymPy-5%2F5%20Proofs%20Passing-06B6D4?style=for-the-badge" alt="5/5 SymPy Proofs" />
  <img src="https://img.shields.io/badge/PyTest-89%2F89%20Passing-8B5CF6?style=for-the-badge" alt="89/89 PyTests" />
  <img src="https://img.shields.io/badge/Benchmark-43%2C200%20RAG%20%2B%201%2C080%20Audit%20Trials-EC4899?style=for-the-badge" alt="43,200 RAG + 1,080 Audit Trials" />
  <img src="https://img.shields.io/badge/MCP-Stdio%20Server%20Included-F59E0B?style=for-the-badge" alt="MCP Server Included" />
  <img src="https://img.shields.io/badge/License-MIT-64748B?style=for-the-badge" alt="MIT License" />
</p>

> **Explicit Scope:** This package is a **deterministic, zero-LLM-API** multi-hop RAG, contradiction-auditing, and active-reading testbed for English technical corpora covering 7 primary scalar metrics (`latency`, `throughput`, `accuracy`, `power`, `memory`, `bandwidth`, `year`, plus distinct physical sub-mode metrics like `idle_power`, `peak_power`, `p95_latency`, `p99_latency`), CamelCase / Title-Case / hardware-SKU (`H100`, `RTX4090`) system identifiers, single-reading declarative sentences (abstaining on unknown/compound metrics, ranges, local bounds, expectations, targets, and delta-only statements), Markdown headings/lists/tables, and explicit publication dates. All benchmark results below come from procedurally generated technical corpora with strictly disjoint Dev / Held-Out / Held-Out 2 templates; in-repo Held-Out and Held-Out 2 templates are visible to the implementer (while verified free of template phrases in `auditor.py` and `rag_agent.py`), whereas external unseen-wording transfer is independently audited on auditor-held families `S4–S8` (`S8` SHA-256 `0b55d8c1…`). Transfer to arbitrary open-domain prose or LLM extractors is out of scope.

---

## Single-Command Install (`curl`)

Install both the **`ecnlp`** CLI and the **`ecnlp-mcp`** zero-dependency JSON-RPC MCP stdio server (ready for **Hermes** or any MCP client) in one command:

```bash
curl -fsSL https://raw.githubusercontent.com/danindiana/epistemic-curiosity-nlp/main/install.sh | bash
```

Pin a specific release tag (pass `ECNLP_VERSION` to `bash` after the pipe):

```bash
curl -fsSL https://raw.githubusercontent.com/danindiana/epistemic-curiosity-nlp/main/install.sh | ECNLP_VERSION=v0.9.0 bash
```

Or install from source with optional PDF (`[pdf]`) and diagram plotting (`[plot]`) extras:

```bash
git clone https://github.com/danindiana/epistemic-curiosity-nlp.git
cd epistemic-curiosity-nlp
uv venv .venv --python 3.12
uv pip install --python .venv/bin/python -e ".[dev,pdf,plot]"
```

---

## What Changed in `v0.9.0` (External Round-8 Adversarial Audit Remediation)

An external Round-8 adversarial audit ([recommendations8.md](recommendations8.md), logged in [ADVERSARIAL_AUDIT.md](ADVERSARIAL_AUDIT.md)) verified `v0.8.0`'s clean 3-commit provenance (`dd82016` → `38da0fa` → `76bdb0c`, zero amends), byte-identical rerun, exact table verifier catching `912/912` falsified numbers, clean MCP security, and genuine `+11.0 / +14.9 pp` like-for-like gain over `v0.7.0` on the disjoint-question generator, while uncovering **11 findings (`G1–G11`)** and **12 action items (`B1–B12`)** — including two critical regressions (`G1`, `G2`), the `neg_scope` link regression (`G3`), guessed incomplete comparisons inflating Table 1 (`G4`), and a two-way bootstrap bug in `analysis.py` (`G5`).

In **`v0.9.0`**, every Round-8 action item (**B1–B12**) was fixed cleanly in pre-registered Commit 2 (`3c8cc46`, **zero amends**, `89/89` PyTest, `5/5` SymPy):

1. **Scoped deprecation, month `"May"` guard, passive replacement & lone-retraction abstention (`B1`):** Guarded `"May"` month mentions from being treated as the modal `"may"`; scoped explicit passive deprecation so `"Earlier X readings have been superseded"`, `"The X brochure was withdrawn"`, and `"The team withdrew the travel claims"` never self-deprecate the new reading; resolved `"The 90 ms reading was superseded by the 12 ms reading"` cleanly; and abstained when every observed value for an entity was retracted (`test_r8_b1_b6_b7_status_links_and_value_negation`).
2. **General English question & hop parser + zero held-out phrases in `src/` (`B2–B3`):** Stripped leading adverbial adjuncts (`"During the..."`, `"Under the current setup..."`), added subject/object relative clauses (`"that carries R"`, `"cabinet R is mounted in"`, `"whatever R runs on"`), compositional genitives (`"chip that drives the subsystem of R"`), unlimited hop depth (3+ hops), earliest-position metric selection ignoring `"last year"` and component modifiers (`"power unit"`), `len(entities) >= 2` guard on comparisons (`"Which latency reading ... is the most recent?"`), `"now"`/`"currently"` recency triggers, and removed all held-out template phrases from `auditor.py` and `rag_agent.py` comments/docstrings (`test_r8_b2_b3_question_parser_and_no_heldout_phrases_in_src`).
3. **Zero coin-flip comparison guesses (`B4`):** Incomplete comparisons (when only one side is found) now set `best_candidate = None` instead of guessing the lone found entity — cutting `Wrong All` on `fisher_rao_retrieval_rag` from `30 / 33` down to **`21 / 24`** (`-9 / -9` wrong answers) and adding `Net C-W` to Table 1 (`+510 / +487` for `fisher_rao`, #1 on both Held-Out and Held-Out 2).
4. **Exact two-way bootstrap & within-policy `AURC(EU)` vs. `AURC(H)` (`B5`, `B8`):** Factored `record_abstains` in `thresholds.py` and used it identically in `evaluate_posthoc_gate` and `analysis.py` so matching gates yield exact `[+0.00, +0.00]` on both Seed CI and 2-Way CI; added within-policy `AURC(EU)` vs. `AURC(H)` with seed-bootstrap 95% CIs to Table 2 (`0.156 vs 0.174`, $\Delta=+0.018$ `[+0.004, +0.035]` HO; `0.199 vs 0.217`, $\Delta=+0.018$ `[+0.005, +0.035]` HO2 on `fisher_rao` — strictly significant across all 5 policies!), recorded `S8` SHA-256 (`0b55d8c1…`), and aligned every prose claim with exact ablations (`test_r8_b4_b5_b8_no_comparison_guesses_and_exact_two_way_ci`).
5. **Fixed `neg_scope` regression, clause-scoped value negation & typed non-links (`B6–B7`):** Fixed component-first link negation polarity (`neg_scope` restored from `68.3% / 72.5%` → **`100.0%` HO / `97.5%` HO2, `0` wrong!**), allowed `"May"` date links, comma asides (`"R, benchmarked in March, runs on B"`), `"in"`/`"mounted in"` links, and explicit `with`-coupling verbs while rejecting copular comparatives/alternatives/successors (`"is an alternative to"`, `"is the successor to"`, `"lost to"`, `"was preferred to"`, `"is similar to"`); scoped value negation to the measurement's own main clause (`"while the spare fan was not running"` no longer flips latency!).
6. **Hardened verifier, hardware SKUs/sub-modes, anchor copy clustering, Markdown & MCP fixes (`B9–B12`):** Validated `manifest.json` & `symbolic_verification.json` schemas and rejected duplicate markers / stray table rows in `verify_readme_tables.py`; accepted `H100`/`A100`/`RTX4090`, preserved physical sub-modes (`idle_power`, `peak_power`, `p95_latency`, `p99_latency`) as distinct exact-match metrics, fixed `"Measured by the night shift on 2025-03-04"`, rejected `"should reach latency of 5 ms"` / `"Latency target for X: 5 ms"`; switched copy clustering to shortest-anchor containment (`>= 0.85` date-stripped) so two differently-wrapped or re-dated forwards count as 1 source without chaining or merging distinct dates; carried nearest Markdown headings across chunks, supported `| Chip | Latency (ms) |` and `- latency: 12 ms (was 90 ms)`, returned `isError: True` from `ecnlp_detect_contradictions` on empty directories, and enforced `token_budget` strictly even on the first document (`test_r8_b9_b10_b11_b12_verifier_metrics_copies_markdown_mcp`).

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

## Pre-Registered `v0.9.0` Benchmark Results (Dev + Held-Out + Held-Out 2)

All results below were generated from a clean pre-registered Commit 2 (`3c8cc46`, `git_dirty = False`, zero amends, [`preregistration.json`](preregistration.json) SHA-256 `3493faf2…`, `S8` SHA-256 `0b55d8c1…`, timestamped stdout in [`results/heldout_run.log`](results/heldout_run.log)) spanning **21,600 primary RAG episodes** (`7,200` Dev + `7,200` Held-Out + `7,200` Held-Out 2) plus **21,600 matched-budget sweep episodes** (`B ∈ {180, 260, 350}`) and **1,080 Active Corpus Explorer trials**. All five tables below are generated directly from `results/*.json` and verified byte-for-byte (including `manifest.json` and `symbolic_verification.json` schema validation and stray-row checks) by [`experiments/verify_readme_tables.py`](experiments/verify_readme_tables.py).

### Table 1 (Primary): Matched-Budget Pareto Sweep ($B \in \{180, 260, 350, 1200\}$ Tokens, Held-Out Seeds 1000–1029)

*(Note: **Wrong All** counts every wrong answer across all 600 questions per split, including unanswerable questions answered instead of abstained; **Net $C-W$** reports `Correct - Wrong All`. Per-regime `fisher_rao_retrieval_rag` at $B=1200$: `clean_multihop` `100.0% / 100.0% / 97.5%` [DEV/HO/HO2], `boilerplate_noisy_tv` `95.0% / 90.8% / 87.5%`, `lexical_decoy_trap` `64.2% / 77.5% / 74.2%`, `contradiction_audit` `88.3% / 74.2% / 66.7%`, `unanswerable_boundary` `100.0% / 100.0% / 100.0%`.)*

<!-- AUTO:TABLE_1:START -->
| Policy | $B = 180$ tok | $B = 260$ tok | $B = 350$ tok | $B = 1200$ (Held-Out) | **Held-Out 2 (Family C)** | Dev ($B=1200$) | Wrong All (HO / HO2) | Net $C-W$ (HO / HO2) | AURC (HO / HO2) ↓ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`entropy_only_rag`** | 47.0% / 160 | 72.0% / 240 | 81.8% / 332 | 88.7% / 379 | 84.8% / 370 | 89.5% | 23 / 33 | +509 / +476 | 0.166 / 0.245 |
| **`fisher_rao_retrieval_rag`** | 47.2% / 160 | 72.0% / 241 | 81.7% / 328 | 88.5% / 369 | 85.2% / 365 | 89.5% | 21 / 24 | +510 / +487 | 0.156 / 0.199 |
| **`logtoku_dirichlet_rag`** | 46.8% / 160 | 71.3% / 239 | 81.2% / 328 | 88.0% / 374 | 84.7% / 365 | 88.8% | 29 / 37 | +499 / +471 | 0.199 / 0.262 |
| **`mind_uncertainty_rag`** | 47.0% / 160 | 68.2% / 235 | 79.0% / 318 | 84.8% / 360 | 84.5% / 357 | 87.0% | 45 / 48 | +464 / +459 | 0.263 / 0.289 |
| **`committee_disagreement_rag`** | 47.5% / 160 | 69.7% / 241 | 78.2% / 332 | 82.7% / 383 | 81.5% / 379 | 84.8% | 22 / 26 | +474 / +463 | 0.186 / 0.214 |
| **`committee_plus_sheaf`** *(Abl.)* | 47.5% / 160 | 69.8% / 241 | 77.5% / 332 | 81.3% / 383 | 79.5% / 378 | 83.8% | 32 / 43 | +456 / +434 | 0.201 / 0.237 |
| **`c_q_hybrid_curiosity`** | 51.3% / 148 | 60.0% / 178 | 63.5% / 190 | 64.7% / 193 | 60.2% / 188 | 65.8% | 74 / 98 | +314 / +263 | 0.384 / 0.483 |
| **`c_q_no_cost`** *(Abl.)* | 51.8% / 147 | 60.0% / 177 | 63.5% / 189 | 64.3% / 193 | 60.0% / 188 | 65.3% | 81 / 100 | +305 / +260 | 0.401 / 0.483 |
| **`gehc_nlp_belief_shift`** | 54.5% / 145 | 59.5% / 171 | 62.7% / 176 | 62.8% / 177 | 57.8% / 172 | 61.8% | 72 / 94 | +305 / +253 | 0.399 / 0.493 |
| **`iterative_bm25_naive`** | 39.7% / 146 | 48.8% / 208 | 54.3% / 260 | 56.7% / 281 | 59.5% / 270 | 59.2% | 87 / 90 | +253 / +267 | 0.402 / 0.393 |
| **`fixed_topk_cosine`** | 32.7% / 114 | 32.7% / 114 | 32.7% / 114 | 32.7% / 114 | 33.5% / 113 | 37.2% | 54 / 63 | +142 / +138 | 0.785 / 0.828 |
| **`shortest_first_rag`** *(Ctrl)* | 24.5% / 171 | 24.8% / 248 | 25.3% / 329 | 25.3% / 358 | 27.5% / 353 | 28.2% | 12 / 18 | +140 / +147 | 0.949 / 0.939 |
<!-- AUTO:TABLE_1:END -->

*Honest ranking, ablation, and pre-registered contrast notes (`B4`, `B8`):*
- **Zero coin-flip guesses cut wrong answers by 27–30% while holding `+9.3 / +12.9 pp` like-for-like gain over `v0.7.0`:** On the same disjoint-question generator, `v0.7.0` scored `79.2%` HO / `72.3%` HO2 (Round-8 audit); `v0.8.0` reached `90.2% / 87.2%` (`+11.0 / +14.9 pp`) partly by guessing the lone found side of incomplete comparisons (`8 right / 8 wrong` HO, `10 right / 9 wrong` HO2). Removing incomplete-comparison guesses in `v0.9.0` drops `fisher_rao_retrieval_rag` `Wrong All` from `30 / 33` down to **`21 / 24`** while achieving **`88.5%` HO / `85.2%` HO2** (`Net C-W` = **`+510 / +487`**, #1 on both splits!).
- **Fisher–Rao retrieval vs. plain cosine is NOT statistically significant here:** `fisher_rao_retrieval_rag` (`88.5%` HO / `85.2%` HO2, `Net +510 / +487`) essentially ties `entropy_only_rag` (`88.7%` HO / `84.8%` HO2, `Net +509 / +476`) and beats `logtoku_dirichlet_rag` non-significantly (`+0.50 pp`, W/T/L `5/23/2`, $p_{\text{holm}}=0.766$ HO; `+0.50 pp`, W/T/L `3/27/0`, $p_{\text{holm}}=0.75$ HO2). As Round-7 F6 proved by ablation, `record_access` variance updates are inert in single-episode RAG because already-read documents are excluded from subsequent searches. `fisher_rao_retrieval_rag` still achieves the lowest selective-prediction `AURC` (`0.156 / 0.199`), fewest wrong answers (`21 / 24`), and highest `Net C-W` (`+510 / +487`) among accurate policies, and significantly beats `committee_plus_sheaf` (`+7.17 pp`, $p_{\text{holm}}=2.91 \times 10^{-4}$ HO; `+5.67 pp`, $p_{\text{holm}}=3.54 \times 10^{-4}$ HO2).
- **Tight-budget regime ($B = 180$):** 1-doc/step `gehc_nlp_belief_shift` (**`54.5%`** @ `145` tok), `c_q_no_cost` (`51.8%` @ `147` tok), and `c_q_hybrid_curiosity` (`51.3%` @ `148` tok) outperform all 2-doc/step policies (`46.8%–47.5%` @ `160` tok), while 2-doc/step policies dominate from $B \ge 260$ upward.
- **Honest nulls:** `c_q_hybrid_curiosity` vs. `c_q_no_cost` (`+0.33 pp` HO $p_{\text{holm}}=0.6564$; `+0.17 pp` HO2 $p_{\text{holm}}=0.8473$), and `committee_plus_sheaf` trails `committee_disagreement_rag` (`-1.33 pp` HO $p_{\text{holm}}=0.0820$; `-2.00 pp` HO2 $p_{\text{holm}}=0.0137$) once explicit conflict/tie abstention is shared by both.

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

*(Identical trajectories; once incomplete-comparison guessing is removed (`B4`) and explicit abstention on missing candidates, open $H^1$ conflicts, and link ties is enforced across all policies, Dev-tuned EU, Dev-tuned $H$, and threshold-free **Rule-Only** agree **100% (`+0.00 pp`, exact `[+0.00, +0.00]` on both Seed CI and 2-Way CI)** across all 5 policies on both splits. The statistically verified contribution of Dirichlet EU is **within-policy selective-prediction risk-coverage ranking** on identical trajectories: `AURC(EU)` strictly beats `AURC(H)` on every policy and split — e.g. `fisher_rao` `0.156 vs 0.174` ($\Delta=+0.018$, 95% CI `[+0.004, +0.035]`) on Held-Out and `0.199 vs 0.217` ($\Delta=+0.018$, 95% CI `[+0.005, +0.035]`) on Held-Out 2.)*

<!-- AUTO:TABLE_2:START -->
| Policy | Dev-Tuned $H$ (HO) | Dev-Tuned EU (HO) | Rule-Only (HO / HO2) | $\Delta$ (EU - $H$) [Seed CI] / [2-Way CI] | Within-Policy AURC EU vs $H$ (HO / HO2) ↓ | $H$ wrong / $H$ over-abst / $H$ right | Exact Regime Attribution (HO / HO2 $\Delta$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **`fisher_rao_retrieval_rag`** | 88.5% | 88.5% | 88.5% / 85.2% | +0.00 pp `[+0.00, +0.00]` / `[+0.00, +0.00]` | 0.156 vs 0.174 / 0.199 vs 0.217 | `0 / 0 / 0` | EU wins: none; $H$ wins: none (HO2: `+0.00 pp`, seed `[+0.00, +0.00]`, 2-way `[+0.00, +0.00]`) |
| **`committee_plus_sheaf`** | 81.3% | 81.3% | 81.3% / 79.5% | +0.00 pp `[+0.00, +0.00]` / `[+0.00, +0.00]` | 0.201 vs 0.208 / 0.237 vs 0.253 | `0 / 0 / 0` | EU wins: none; $H$ wins: none (HO2: `+0.00 pp`, seed `[+0.00, +0.00]`, 2-way `[+0.00, +0.00]`) |
| **`entropy_only_rag`** | 88.7% | 88.7% | 88.7% / 84.8% | +0.00 pp `[+0.00, +0.00]` / `[+0.00, +0.00]` | 0.166 vs 0.187 / 0.245 vs 0.261 | `0 / 0 / 0` | EU wins: none; $H$ wins: none (HO2: `+0.00 pp`, seed `[+0.00, +0.00]`, 2-way `[+0.00, +0.00]`) |
| **`logtoku_dirichlet_rag`** | 88.0% | 88.0% | 88.0% / 84.7% | +0.00 pp `[+0.00, +0.00]` / `[+0.00, +0.00]` | 0.199 vs 0.218 / 0.262 vs 0.277 | `0 / 0 / 0` | EU wins: none; $H$ wins: none (HO2: `+0.00 pp`, seed `[+0.00, +0.00]`, 2-way `[+0.00, +0.00]`) |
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
| **`shared_template`** (all docs share identical sheet prose (strips echo/ref cues)) | 38.3% `(46/31/43)` / 40.8% `(49/29/42)` | 38.3% `(46/30/44)` / 40.8% `(49/29/42)` | 39.2% `(47/30/43)` / 42.5% `(51/29/40)` | 38.3% `(46/31/43)` / 40.8% `(49/29/42)` |
| **`res_prelim`** (`"This supersedes the preliminary..."`) | 90.8% `(109/10/1)` / 83.3% `(100/15/5)` | 90.8% `(109/10/1)` / 82.5% `(99/15/6)` | 83.3% `(100/5/15)` / 74.2% `(89/7/24)` | 88.3% `(106/6/8)` / 75.8% `(91/9/20)` |
| **`neg_scope`** (unrelated negated clause on true links, `clean`) | 100.0% `(120/0/0)` / 97.5% `(117/3/0)` | 99.2% `(119/1/0)` / 97.5% `(117/3/0)` | 100.0% `(120/0/0)` / 97.5% `(117/3/0)` | 100.0% `(120/0/0)` / 97.5% `(117/3/0)` |
| **`fc_flip`** (swap false/true link dates, `lexical_decoy`) | 75.8% `(91/18/11)` / 68.3% `(82/28/10)` | 53.3% `(64/38/18)` / 48.3% `(58/39/23)` | 75.8% `(91/18/11)` / 68.3% `(82/28/10)` | 75.8% `(91/18/11)` / 68.3% `(82/28/10)` |
| **`tt_flip`** (*control: swap dates of 2 true link docs, `lexical_decoy`*) | 78.3% `(94/16/10)` / 73.3% `(88/24/8)` | 55.0% `(66/35/19)` / 48.3% `(58/41/21)` | 78.3% `(94/16/10)` / 73.3% `(88/24/8)` | 78.3% `(94/16/10)` / 73.3% `(88/24/8)` |
| **`true_legacy`** (`"Crews also retired legacy cabling..."`, `clean`) | 99.2% `(119/1/0)` / 97.5% `(117/3/0)` | 98.3% `(118/2/0)` / 99.2% `(119/1/0)` | 99.2% `(119/1/0)` / 97.5% `(117/3/0)` | 99.2% `(119/1/0)` / 97.5% `(117/3/0)` |
| **`val_multiquant`** (`"At 50% load, ..."`, 5-regime macro, $n=600$) | 88.3% `(530/49/21)` / 83.2% `(499/72/29)` | 83.7% `(502/73/25)` / 77.8% `(467/85/48)` | 87.7% `(526/45/29)` / 82.7% `(496/63/41)` | 88.3% `(530/47/23)` / 82.8% `(497/66/37)` |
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

- **Adversarial Audit Log ([ADVERSARIAL_AUDIT.md](ADVERSARIAL_AUDIT.md)):** Full nine-round audit history (`Pre-release` → `Round 1` [recommendations.md](recommendations.md) → `Round 2` [recommendations2.md](recommendations2.md) → `Round 3` [recommendations3.md](recommendations3.md) → `Round 4` [recommendations4.md](recommendations4.md) → `Round 5` [recommendations5.md](recommendations5.md) → `Round 6` [recommendations6.md](recommendations6.md) → `Round 7` [recommendations7.md](recommendations7.md) → `Round 8` [recommendations8.md](recommendations8.md)) with verbatim citations and 89/89 permanent regression tests.
- **Lessons Learned ([LESSONS_LEARNED.md](LESSONS_LEARNED.md)):** Cross-testbed synthesis across **46,445 benchmark trials** (2,165 RL + 43,200 NLP RAG + 1,080 active-auditor) and **17 adversarial audit rounds**.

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
