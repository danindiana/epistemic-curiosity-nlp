<p align="center">
  <img src="assets/logo.png" alt="Epistemic Curiosity NLP Logo" width="420" />
</p>

<h1 align="center">Epistemic Curiosity NLP (v0.14.0)</h1>

<p align="center">
  <strong>Deterministic Multi-Hop Technical-Document RAG, Pairwise-Fiber / Cellular-Sheaf Contradiction Auditing, and a 5-Regime Adversarial NLP Curiosity Testbed — with CLI &amp; MCP Server</strong>
</p>

<p align="center">
  <a href="https://github.com/danindiana/epistemic-curiosity-nlp/releases/tag/v0.14.0"><img src="https://img.shields.io/badge/Release-v0.14.0-10B981?style=for-the-badge" alt="Release v0.14.0" /></a>
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11+" />
  <img src="https://img.shields.io/badge/SymPy-5%2F5%20Proofs%20Passing-06B6D4?style=for-the-badge" alt="5/5 SymPy Proofs" />
  <img src="https://img.shields.io/badge/PyTest-101%2F101%20Passing-8B5CF6?style=for-the-badge" alt="101/101 PyTests" />
  <img src="https://img.shields.io/badge/Benchmark-43%2C200%20RAG%20%2B%201%2C080%20Audit%20Trials-EC4899?style=for-the-badge" alt="43,200 RAG + 1,080 Audit Trials" />
  <img src="https://img.shields.io/badge/MCP-Stdio%20Server%20Included-F59E0B?style=for-the-badge" alt="MCP Server Included" />
  <img src="https://img.shields.io/badge/License-MIT-64748B?style=for-the-badge" alt="MIT License" />
</p>

> **Explicit Scope:** This package is a **deterministic, zero-LLM-API** multi-hop RAG, contradiction-auditing, and active-reading testbed for English technical corpora covering 7 primary scalar metrics (`latency`, `throughput`, `accuracy`, `power`, `memory`, `bandwidth`, `year`, plus exact-match shape/sub-mode qualifiers such as `idle_power`, `standby_power`, `sleep_power`, `maximum_latency`, `p99_9_latency`, `99th_percentile_latency`, `cold_start_latency`, `tail_latency`, `worst_case_latency`, `full_load_latency`, `heavy_load_latency`), CamelCase / Title-Case / hardware-SKU (`H100`, `RTX4090`) system identifiers (filtering reference/ticket/change/asset/order/fiscal-year codes like `INC4021`, `CHG4021`, `AST5521`, `PO4512`, `FY25`), single-reading declarative sentences, Markdown heading stacks/lists/tables (CommonMark fence-type pairing, `.md`-only non-reading setext headings), and explicit publication dates. All in-repo benchmark tables come from procedurally generated corpora whose Dev / Held-Out / Held-Out 2 templates are disjoint **but visible to the implementer**; external unseen-wording transfer audited independently by Claude on auditor-held families `S7–S10` (`S10` SHA-256 `978ee94f…`) is quoted verbatim alongside Table 1 and verified against the committed `recommendations*.md` reports by `verify_readme_tables.py`. **Deduplication policy (`E1`/`E2`):** Short notes (`< 18` date-stripped 3-shingles) never act as forwarding anchors; every forward cluster join must match all existing cluster members (`>= 0.55` mutual overlap, `E2a`); and competing link branches are evaluated under BOTH strict and loose copy clustering (`E2b`), abstaining whenever strict vs. loose source counting picks opposing winners. Transfer to arbitrary open-domain prose or LLM extractors is out of scope.

---

## Single-Command Install (`curl`)

Install both the **`ecnlp`** CLI and the **`ecnlp-mcp`** zero-dependency JSON-RPC MCP stdio server (ready for **Hermes** or any MCP client) in one command:

```bash
curl -fsSL https://raw.githubusercontent.com/danindiana/epistemic-curiosity-nlp/main/install.sh | bash
```

Pin a specific release tag (pass `ECNLP_VERSION` to `bash` after the pipe):

```bash
curl -fsSL https://raw.githubusercontent.com/danindiana/epistemic-curiosity-nlp/main/install.sh | ECNLP_VERSION=v0.14.0 bash
```

Or install from source with optional PDF (`[pdf]`) and diagram plotting (`[plot]`) extras:

```bash
git clone https://github.com/danindiana/epistemic-curiosity-nlp.git
cd epistemic-curiosity-nlp
uv venv .venv --python 3.12
uv pip install --python .venv/bin/python -e ".[dev,pdf,plot]"
```

---

## What Changed in `v0.14.0` (Internal 5-Surface Adversarial Sweep on `v0.13.0`)

A targeted 5-surface self-red-team sweep on `v0.13.0` (`de23397`) verified `100%` pass on `E1/E2` dual-clustering copy robustness (long distinct headers, `Repost:` with distinct bodies), `E3` relational vs. self-referential head nouns, `E5` plain-context traps, `E9` nested 4-backtick fences & bare qualified Markdown KVs, and `E10` prose/quoted-table verifier checks — while surfacing **4 concrete edge-case bugs (`SW7–SW10`)** across qualifier canonicalization, withdrawal scoping, fresh withdrawal paraphrases, and bare determiner negation. Fixed cleanly in pre-registered Commit 2 (`6d5bbaf`, **zero amends**, `101/101` PyTest, `5/5` SymPy):

1. **Symmetric qualifier alias canonicalization (`SW7`):** Canonicalized compound qualifier aliases (`tail_end → tail`, `idle_state → idle`, `sleep_state → sleep`, `standby_state → standby`, `avg/mean → average`, `max → maximum`, `min → minimum`) inside both `auditor._normalize_predicate` and `rag_agent._norm_pred` so structured prose (`"tail-end latency"`, `"idle-state power"`), Markdown bare KVs/tables, and questions always match symmetrically (`test_r13_v0130_sweep…`).
2. **Strict withdrawal target scoping without fallback (`SW8`):** Hardened `_matching_claim_idxs` and passive/demonstrative self-deprecation in `auditor.py` so withdrawals naming an explicit measurement value (`"The 90 ms figure above was withdrawn"`), different entity (`"The TernaryChip9 figure above…"`), different known metric (`"The throughput/power/bandwidth figure above is void/should not be used"`), or unrelated hardware noun (`"The temperature reading above was retracted"`) NEVER fall back to an unrelated preceding claim, while multi-metric pages retract only the named metric and passive `"superseded by <replacement>"` strips the trailing replacement agent before scoping.
3. **Fresh withdrawal predicates & back-referential metric-noun anaphors (`SW9`):** Added `"no longer trustworthy/credible/dependable/sound"`, `"in error / by mistake / erroneously / miscalculated / misreported"`, and explicit back-referential metric-noun anaphors (`"Retraction: the MarlinCore42 latency above is void"`, `"This latency is void"`) while keeping bare `"the reported/current/stated <metric>"` assertions immune from self-deprecation.
4. **Bare determiner metric negation (`SW10`):** Handled `"No latency of 14 ms was reported by MarlinCore42"` / `"No reading of 14 ms was recorded…"` in `_value_clause_is_negated` while preserving benign modifiers (`"with no retries needed"`, `"with no power overhead"`).

---

## What Changed in `v0.13.0` (External Round-11 Adversarial Audit Remediation, `E1–E10`)

An external Round-11 adversarial audit ([recommendations11.md](recommendations11.md), logged in [ADVERSARIAL_AUDIT.md](ADVERSARIAL_AUDIT.md)) verified `v0.11.0`'s clean provenance, `0` new `S9`/`S10` 4-grams, **`+19 pp` unseen `S10` negation-scope generalization** (`69.2 → 88.3%` HO / `67.2 → 86.5%` HO2), `+5.7 / +5.2 pp` on `S10` all-reworded combined (`52.5 / 50.5%`, Net `+281 / +276`), halved wrong answers on `S10`/`S9` questions, and `0/0/0` wrong on `K1` re-dated forwards — while uncovering a **critical `K1` regression in `v0.12.0` (`a2bcd1e`, `32/27/27` wrong at 15 steps on `fw10.py`)** and **10 findings (`L1–L10`)**.

In **`v0.13.0`**, actions **`E1–E10`** were implemented cleanly in pre-registered Commit 2 (`358e1d8`, **zero amends**, `100/100` PyTest, `5/5` SymPy):

1. **Patched `v0.12.0`'s `K1` regression & dual-clustering copy robustness (`E1`, `E2`, `L1`):** Restored substantive anchor floor (`>= 18` shingles, killing `L1`'s 11-word note absorption), required every cluster member to agree (`>= 0.55` mutual overlap, `E2a`), handled explicit `Repost:`/`Fwd:` tags, and added a **dual-clustering sensitivity check (`E2b`)** comparing strict vs. loose copy clustering on competing link branches and abstaining whenever they disagree (cutting `fc_flip` wrong answers from `22 / 28` → **`16 / 17`**, achieving **`0` wrong** on benchmark-scale 15-step `fw_redate`, `fw_tag`, and `fw_trim`, and eliminating wrong answers on lightly edited/trimmed/reworded re-dated copies — `test_r12_e1_e2…`).
2. **Head-noun safety, shape-based question qualifiers & kind-separated page qualifiers (`E3`, `E4`, `E5`, `L2–L4`):** Stopped bare head nouns (`"the R system/server/device/platform/machine"`, `"R service's latency"`, `"R as a whole unit"`, `"on its own node"`) from triggering `parse_depth_uncertain` (`8/8` own-reading answers + `8/8` component-only abstentions). Switched question qualifiers from a 111-word exclusion list to **positive shape & sub-mode matching** (recency adjectives route to `asks_latest`, while `52/52` ordinary pre-metric adjectives keep plain `latency`). Separated page-side **operating-state phrases** (`at idle`, `in standby mode`, `at peak traffic`, `at full load`, `when fully loaded` — active anywhere in clause, `14/14` abstain on plain queries) from location/descriptive words (`hot`, `cold`, `read`, `write`, `random`, `active`, `static` — active only directly before metric; `test_r12_e3_e4_e5…`).
3. **Source-scoped authority, mechanism-based withdrawals, negation/link/Markdown fixes & prose+quoted-table verifier (`E6–E10`, `L5–L9`):** Stopped standalone `"Correction:"`/`"Erratum:"` prefixes on unrelated pages from automatically setting `is_superseding=True` or overruling two agreeing pages (`E6`); added mechanism-based anaphoric withdrawal (`40/40` fresh paraphrases abstain, `E7`); handled negation contractions (`"It's false that"`), post-posed falsification (`"The claim that … is false"`), dash contrast (`"14 ms - not 20 ms as first rumoured"`), inverted `"is what R runs on"`, `"embedded into"`, `"assembled around"`, shape-based parenthetical codes `(asset AST5521)`, and temporal-order non-links `"shipped months before"` (`E8`); restricted setext conversion to `.md` non-reading lines, paired fences strictly by CommonMark marker type (`~~~` vs `` ``` ``), supported bare `Latency: 14 ms` under Markdown headings, and bound H2 distinct numbered systems (`## Appendix: MarlinCore42`, `E9`); upgraded `verify_readme_tables.py` to verify prose AURC / `Wrong All` citations against JSON AND verify quoted `EXTERNAL_TRANSFER` percentages & wrong counts directly against `recommendations*.md` (`E10`, `test_r12_e6_e7_e8_e9_e10…`).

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

## Pre-Registered `v0.14.0` Benchmark Results (Dev + Held-Out + Held-Out 2)

All results below were generated from a clean pre-registered Commit 2 (`6d5bbaf`, `git_dirty = False`, zero amends, [`preregistration.json`](preregistration.json) SHA-256 `c73a42ee…`, `S10` SHA-256 `978ee94f…`, auto-generated & SHA-256-hashed stdout in [`results/heldout_run.log`](results/heldout_run.log) SHA-256 `acb33cdc…`) spanning **21,600 primary RAG episodes** (`7,200` Dev + `7,200` Held-Out + `7,200` Held-Out 2) plus **21,600 matched-budget sweep episodes** (`B ∈ {180, 260, 350}`) and **1,080 Active Corpus Explorer trials**. All five tables, the prose summary block, Results prose AURC/`Wrong All` citations, and the quoted `EXTERNAL_TRANSFER` table below are verified against `results/*.json`, recomputed `.jsonl.gz` archives, `manifest.json`, `preregistration.json`, `results/heldout_run.log` (all 10 method lines recomputed), `symbolic_verification.json`, and `recommendations*.md` by [`experiments/verify_readme_tables.py`](experiments/verify_readme_tables.py).

<!-- AUTO:PROSE_SUMMARY:START -->
*(Auto-verified from `results/*.json`: `fisher_rao_retrieval_rag` reaches `89.8%` Dev / `88.5%` HO / `84.2%` HO2, Wrong All `21 / 23`, Net $C-W$ `+510 / +482` vs `entropy_only_rag` `+508 / +472`, within-policy AURC(EU vs $H$) `0.159 vs 0.177` HO (`+0.018` `[+0.004, +0.035]`) and `0.206 vs 0.219` HO2 (`+0.013` `[+0.002, +0.026]`). Per-regime `fisher_rao_retrieval_rag` [DEV/HO/HO2]: `clean_multihop` `100.0% / 100.0% / 97.5%`, `boilerplate_noisy_tv` `95.0% / 90.8% / 87.5%`, `lexical_decoy_trap` `65.8% / 77.5% / 73.3%`, `contradiction_audit` `88.3% / 74.2% / 62.5%`, `unanswerable_boundary` `100.0% / 100.0% / 100.0%`.)*
<!-- AUTO:PROSE_SUMMARY:END -->

### Table 1 (Primary): Matched-Budget Pareto Sweep ($B \in \{180, 260, 350, 1200\}$ Tokens, Held-Out Seeds 1000–1029)

*(Note: **Wrong All** counts every wrong answer across all 600 questions per split, including unanswerable questions answered instead of abstained; **Net $C-W$** reports `Correct - Wrong All`. On HO2 `clean_multihop`, `fisher_rao` scores `97.5%` vs. `99.2%` in `v0.8.0` because two incomplete comparisons now abstain instead of guessing.)*

<!-- AUTO:TABLE_1:START -->
| Policy | $B = 180$ tok | $B = 260$ tok | $B = 350$ tok | $B = 1200$ (Held-Out) | **Held-Out 2 (Family C)** | Dev ($B=1200$) | Wrong All (HO / HO2) | Net $C-W$ (HO / HO2) | AURC (HO / HO2) ↓ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`fisher_rao_retrieval_rag`** | 47.2% / 160 | 72.0% / 241 | 81.8% / 328 | 88.5% / 369 | 84.2% / 365 | 89.8% | 21 / 23 | +510 / +482 | 0.159 / 0.206 |
| **`entropy_only_rag`** | 47.0% / 160 | 72.0% / 240 | 82.0% / 332 | 88.5% / 379 | 84.0% / 370 | 89.8% | 23 / 32 | +508 / +472 | 0.169 / 0.251 |
| **`logtoku_dirichlet_rag`** | 46.8% / 160 | 71.3% / 239 | 81.3% / 328 | 87.8% / 374 | 83.8% / 366 | 89.2% | 29 / 36 | +498 / +467 | 0.202 / 0.269 |
| **`mind_uncertainty_rag`** | 47.0% / 160 | 68.2% / 235 | 79.2% / 318 | 84.8% / 360 | 83.7% / 358 | 87.5% | 45 / 46 | +464 / +456 | 0.269 / 0.297 |
| **`committee_disagreement_rag`** | 47.5% / 160 | 69.7% / 241 | 78.2% / 332 | 82.5% / 383 | 80.3% / 379 | 85.3% | 22 / 25 | +473 / +457 | 0.189 / 0.225 |
| **`committee_plus_sheaf`** *(Abl.)* | 47.5% / 160 | 69.8% / 241 | 77.5% / 332 | 81.2% / 383 | 78.3% / 378 | 83.8% | 32 / 42 | +455 / +428 | 0.203 / 0.243 |
| **`c_q_hybrid_curiosity`** | 51.3% / 148 | 60.0% / 178 | 63.5% / 190 | 64.7% / 193 | 60.0% / 189 | 65.8% | 74 / 98 | +314 / +262 | 0.385 / 0.495 |
| **`c_q_no_cost`** *(Abl.)* | 51.8% / 147 | 60.0% / 177 | 63.5% / 189 | 64.3% / 193 | 60.0% / 189 | 65.3% | 81 / 100 | +305 / +260 | 0.402 / 0.495 |
| **`gehc_nlp_belief_shift`** | 54.5% / 145 | 59.5% / 171 | 62.7% / 176 | 62.8% / 177 | 57.8% / 173 | 61.8% | 72 / 94 | +305 / +253 | 0.404 / 0.509 |
| **`iterative_bm25_naive`** | 39.7% / 146 | 48.8% / 208 | 53.8% / 260 | 56.2% / 281 | 59.0% / 270 | 59.2% | 87 / 90 | +250 / +264 | 0.410 / 0.405 |
| **`fixed_topk_cosine`** | 32.7% / 114 | 32.7% / 114 | 32.7% / 114 | 32.7% / 114 | 33.5% / 113 | 37.2% | 54 / 63 | +142 / +138 | 0.785 / 0.828 |
| **`shortest_first_rag`** *(Ctrl)* | 24.5% / 171 | 24.8% / 248 | 25.3% / 329 | 25.3% / 358 | 27.5% / 353 | 28.2% | 12 / 18 | +140 / +147 | 0.949 / 0.939 |
<!-- AUTO:TABLE_1:END -->

*External Unseen-Wording Transfer (`D3`/`E10`, **quoted verbatim from [`recommendations9.md`](recommendations9.md), [`recommendations10.md`](recommendations10.md) §2 & [`recommendations11.md`](recommendations11.md) §2** — audited independently by Claude on auditor-held families `S7–S10`, `fisher_rao_retrieval_rag`, 5-regime macro HO / HO2; verified against the committed `recommendations*.md` files by `verify_readme_tables.py`):*

<!-- EXTERNAL_TRANSFER:START -->
| Evaluation Family (HO / HO2, `fisher_rao`) | `v0.14.0` (Current) | `v0.11.0` (Quoted from `recommendations11.md` §2) | `v0.10.0` (Quoted from `recommendations10.md` §2) | `v0.9.0` (Quoted from R9/R10) |
| :--- | :---: | :---: | :---: | :---: |
| **In-repo templates (familiar to author)** | **88.5% / 84.2%** *(21 / 23 wrong)* | 88.8% / 85.5% *(21 / 24 wrong)* | 88.8% / 85.5% *(21 / 24 wrong)* | 88.5% / 85.2% *(21 / 24 wrong)* |
| **External `S10` values** (unseen) | *(pending external audit)* | **88.2% / 86.0%** | 88.2% / 86.0% | 88.0% / 85.7% |
| **External `S10` links** (unseen) | *(pending external audit)* | **65.2% / 58.5%** | 65.2% / 58.5% | 65.0% / 58.5% |
| **External `S10` negation-scope wrappers** | *(pending external audit)* | **88.3% / 86.5%** *(20 / 24 wrong)* | 69.2% / 67.2% *(20 / 20 wrong)* | — |
| **External `S10` questions** (unseen) | *(pending external audit)* | **72.8% / 72.0%** *(22 / 20 wrong; Net +415 / +412)* | 75.8% / 76.7% *(50 / 46 wrong; Net +405 / +414)* | 67.0% / 69.0% *(21 / 16 wrong; Net +381 / +398)* |
| **External `S10` all-reworded combined** | *(pending external audit)* | **52.5% / 50.5%** *(34 / 27 wrong; Net +281 / +276)* | 46.8% / 45.3% *(50 / 44 wrong; Net +231 / +228)* | 43.2% / 43.2% *(21 / 22 wrong; Net +238 / +237)* |
| **External `S9` values / links** | *(pending external audit)* | 88.2% / 86.0% (val) · 68.3% / 58.3% (link) | 88.2% / 86.0% (val) · 68.3% / 58.3% (link) | 87.8% / 85.7% (val) · 67.8% / 58.3% (link) |
| **External `S9` questions** | *(pending external audit)* | **69.2% / 68.7%** *(24 / 20 wrong; Net +391 / +392)* | 73.2% / 73.3% *(68 / 70 wrong; Net +371 / +370)* | 46.3% / 44.0% *(18 / 18 wrong; Net +260 / +246)* |
| **External `S9` all-reworded combined** | *(pending external audit)* | **52.0% / 48.2%** *(29 / 23 wrong; Net +283 / +266)* | 54.0% / 49.8% *(71 / 65 wrong; Net +253 / +234)* | 37.8% / 36.0% *(19 / 18 wrong; Net +208 / +198)* |
<!-- EXTERNAL_TRANSFER:END -->

*Honest ranking, ablation, and pre-registered contrast notes (`E1–E10`, `SW7–SW10`):*
- **In-repo accuracy vs. unseen-wording transfer (and `v0.12.0` regression disclosure):** On in-repo templates, `v0.14.0` (`fisher_rao_retrieval_rag`) scores **`88.5%` HO / `84.2%` HO2**, `Wrong All 21 / 23`, **`Net C-W +510 / +482`** (#1 on both splits vs. `entropy_only_rag` `+508 / +472`), with strict non-fallback withdrawal scoping abstaining conservatively on 5 additional HO2 `contradiction_audit` episodes (`0` extra wrong answers) while holding `0` wrong on benchmark-scale 15-step `fw_redate`/`fw_tag`/`fw_trim` and cutting `fc_flip` wrong answers to `16 / 17`. **Disclosure (`E1`):** `v0.12.0` (`a2bcd1e`) inadvertently reintroduced `K1` on wrapped re-dated forwards (`32 / 27 / 27` wrong at 15 steps on `fw10.py` per `recommendations11.md` §5); `v0.13.0` fixed this regression permanently (`E1–E10`), and `v0.14.0` patches 4 additional internal sweep bugs (`SW7–SW10`). On unseen wording (`recommendations11.md` §2), `v0.11.0` lifted `S10` negation-scope wrappers by `+19 pp` (`88.3 / 86.5%`), halved question wrong answers (`22 / 20` on `S10`), and lifted `S10` all-reworded combined to `52.5 / 50.5%` (`Net +281 / +276`), while `v0.13.0–v0.14.0` remove the `L2–L9` and `SW7–SW10` blind spots pending external Round-12 verification.
- **Fisher–Rao retrieval vs. plain cosine is NOT statistically significant here:** `fisher_rao_retrieval_rag` (`88.5%` HO / `84.2%` HO2) essentially ties `entropy_only_rag` (`88.5%` HO / `84.0%` HO2) and edges `logtoku_dirichlet_rag` non-significantly while significantly beating `committee_plus_sheaf`. As Round-7 F6 proved by ablation, `record_access` variance updates are inert in single-episode RAG because already-read documents are excluded from subsequent searches.
- **Tight-budget regime ($B = 180$):** 1-doc/step `gehc_nlp_belief_shift` (**`54.5%`** @ `145` tok), `c_q_no_cost` (`51.8%` @ `147` tok), and `c_q_hybrid_curiosity` (`51.3%` @ `148` tok) outperform all 2-doc/step policies (`46.8%–47.5%` @ `160` tok), while 2-doc/step policies dominate from $B \ge 260$ upward.
- **Honest nulls:** `c_q_hybrid_curiosity` vs. `c_q_no_cost` (`+0.33 pp` HO $p_{\text{holm}}=0.6564$; `+0.17 pp` HO2 $p_{\text{holm}}=0.8473$), and `committee_plus_sheaf` trails `committee_disagreement_rag` (`-1.50 pp` HO $p_{\text{holm}}=0.0137$; `-2.00 pp` HO2 $p_{\text{holm}}=0.0137$) once explicit conflict/tie abstention is shared by both.

![Matched-Budget Pareto Curves and Trajectory-Matched EU vs H Ablation](diagrams/budget_pareto_and_ablation.png)

### Table 1b: Contradiction Audit `Answer / Abstain / Wrong` Breakdown & Per-Factor Accuracy (Held-Out, $N = 120$)

On `contradiction_audit`, `fisher_rao` reaches **`74.2%`** (`89 ok / 20 abst / 11 wrong`) on Held-Out and **`62.5%`** (`75 ok / 30 abst / 15 wrong`) on Held-Out 2 (with **`93.5%`** and `0` wrong on `has_nonresolving_newest=False`!):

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

*(Identical trajectories; once incomplete-comparison guessing is removed (`B4`) and explicit abstention on missing candidates, open $H^1$ conflicts, and link ties is enforced across all policies, Dev-tuned EU, Dev-tuned $H$, and threshold-free **Rule-Only** agree **100% (`+0.00 pp`, exact `[+0.00, +0.00]` on both Seed CI and 2-Way CI)** across all 5 policies in Table 2 on both splits. The statistically verified contribution of Dirichlet EU is **within-policy selective-prediction risk-coverage ranking** on chain questions across all 5 Table-2 policies — e.g. `fisher_rao` `0.159 vs 0.177` ($\Delta=+0.018$, 95% CI `[+0.004, +0.035]`, tie-order-invariant) on Held-Out and `0.206 vs 0.219` ($\Delta=+0.013$, 95% CI `[+0.002, +0.026]`) on Held-Out 2; note this does not hold for all 12 policies, as `fixed_topk_cosine` on HO2 slightly favors $H$ at `0.828 vs 0.825`.)*

<!-- AUTO:TABLE_2:START -->
| Policy | Dev-Tuned $H$ (HO) | Dev-Tuned EU (HO) | Rule-Only (HO / HO2) | $\Delta$ (EU - $H$) [Seed CI] / [2-Way CI] | Within-Policy AURC EU vs $H$ (HO / HO2) ↓ | $H$ wrong / $H$ over-abst / $H$ right | Exact Regime Attribution (HO / HO2 $\Delta$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **`fisher_rao_retrieval_rag`** | 88.5% | 88.5% | 88.5% / 84.2% | +0.00 pp `[+0.00, +0.00]` / `[+0.00, +0.00]` | 0.159 vs 0.177 / 0.206 vs 0.219 | `0 / 0 / 0` | EU wins: none; $H$ wins: none (HO2: `+0.00 pp`, seed `[+0.00, +0.00]`, 2-way `[+0.00, +0.00]`) |
| **`committee_plus_sheaf`** | 81.2% | 81.2% | 81.2% / 78.3% | +0.00 pp `[+0.00, +0.00]` / `[+0.00, +0.00]` | 0.203 vs 0.210 / 0.243 vs 0.254 | `0 / 0 / 0` | EU wins: none; $H$ wins: none (HO2: `+0.00 pp`, seed `[+0.00, +0.00]`, 2-way `[+0.00, +0.00]`) |
| **`entropy_only_rag`** | 88.5% | 88.5% | 88.5% / 84.0% | +0.00 pp `[+0.00, +0.00]` / `[+0.00, +0.00]` | 0.169 vs 0.190 / 0.251 vs 0.263 | `0 / 0 / 0` | EU wins: none; $H$ wins: none (HO2: `+0.00 pp`, seed `[+0.00, +0.00]`, 2-way `[+0.00, +0.00]`) |
| **`logtoku_dirichlet_rag`** | 87.8% | 87.8% | 87.8% / 83.8% | +0.00 pp `[+0.00, +0.00]` / `[+0.00, +0.00]` | 0.202 vs 0.221 / 0.269 vs 0.280 | `0 / 0 / 0` | EU wins: none; $H$ wins: none (HO2: `+0.00 pp`, seed `[+0.00, +0.00]`, 2-way `[+0.00, +0.00]`) |
| **`c_q_hybrid_curiosity`** | 64.7% | 64.7% | 64.7% / 60.0% | +0.00 pp `[+0.00, +0.00]` / `[+0.00, +0.00]` | 0.385 vs 0.402 / 0.495 vs 0.510 | `0 / 0 / 0` | EU wins: none; $H$ wins: none (HO2: `+0.00 pp`, seed `[+0.00, +0.00]`, 2-way `[+0.00, +0.00]`) |
<!-- AUTO:TABLE_2:END -->

### Table 3: Reproducible Structural & Wording Perturbation Stress Tests (Frozen Thresholds, 30 Seeds)

Generated verbatim by committed [`experiments/run_perturbation_probes.py`](experiments/run_perturbation_probes.py) → [`results/perturbation_probes.json`](results/perturbation_probes.json). Every cell uses a **strictly disjoint partition** `Calibrated Acc % (ok / abst_not_ok / wrong)` where `ok + abst_not_ok + wrong == n` (`120` per regime, `600` for `val_multiquant`):

<!-- AUTO:TABLE_3:START -->
| Perturbation Probe (Regime) | `fisher_rao` (HO / HO2) | `committee_plus_sheaf` (HO / HO2) | `logtoku` (HO / HO2) | `entropy_only` (HO / HO2) |
| :--- | :---: | :---: | :---: | :---: |
| **`r3_cues_c`** (published R3 probe **unchanged**, `contradiction`) | 55.8% `(67/35/18)` / 58.3% `(70/30/20)` | 55.8% `(67/35/18)` / 58.3% `(70/30/20)` | 51.7% `(62/31/27)` / 56.7% `(68/28/24)` | 55.8% `(67/34/19)` / 58.3% `(70/29/21)` |
| **`res_noref`** (0% resolver back-refs, `contradiction`) | 58.3% `(70/32/18)` / 54.2% `(65/29/26)` | 58.3% `(70/32/18)` / 54.2% `(65/29/26)` | 56.7% `(68/30/22)` / 55.8% `(67/23/30)` | 58.3% `(70/32/18)` / 54.2% `(65/27/28)` |
| **`contra_ref`** (conflicting doc cites rival, `contradiction`) | 74.2% `(89/23/8)` / 62.5% `(75/34/11)` | 74.2% `(89/23/8)` / 62.5% `(75/34/11)` | 70.0% `(84/18/18)` / 63.3% `(76/27/17)` | 74.2% `(89/21/10)` / 62.5% `(75/31/14)` |
| **`echo_ref`** (copy-echo cites rival, `contradiction`) | 74.2% `(89/20/11)` / 62.5% `(75/28/17)` | 75.0% `(90/20/10)` / 62.5% `(75/28/17)` | 72.5% `(87/16/17)` / 60.8% `(73/24/23)` | 74.2% `(89/18/13)` / 61.7% `(74/26/20)` |
| **`old_superseded`** (passive `"This reading was later superseded"`, `contradiction`) | 74.2% `(89/20/11)` / 62.5% `(75/30/15)` | 75.0% `(90/20/10)` / 62.5% `(75/30/15)` | 70.8% `(85/15/20)` / 60.0% `(72/22/26)` | 74.2% `(89/18/13)` / 61.7% `(74/23/23)` |
| **`old_retracted`** (passive `"This reading was later retracted"`, `contradiction`) | 74.2% `(89/20/11)` / 62.5% `(75/30/15)` | 73.3% `(88/20/12)` / 62.5% `(75/30/15)` | 70.8% `(85/15/20)` / 59.2% `(71/21/28)` | 74.2% `(89/18/13)` / 60.8% `(73/22/25)` |
| **`res_passive_prior`** (`"The earlier figures have been superseded"` on resolver) | 74.2% `(89/20/11)` / 62.5% `(75/30/15)` | 75.0% `(90/20/10)` / 62.5% `(75/29/16)` | 70.8% `(85/15/20)` / 60.0% `(72/17/31)` | 74.2% `(89/17/14)` / 60.8% `(73/20/27)` |
| **`echo_superseded`** (`"That figure has since been superseded"` on echo) | 89.2% `(107/13/0)` / 84.2% `(101/19/0)` | 89.2% `(107/13/0)` / 84.2% `(101/19/0)` | 84.2% `(101/13/6)` / 80.8% `(97/17/6)` | 89.2% `(107/13/0)` / 84.2% `(101/19/0)` |
| **`shared_template`** (all docs share identical sheet prose (strips echo/ref cues)) | 38.3% `(46/31/43)` / 40.8% `(49/29/42)` | 38.3% `(46/30/44)` / 40.8% `(49/29/42)` | 39.2% `(47/30/43)` / 42.5% `(51/28/41)` | 38.3% `(46/30/44)` / 40.8% `(49/28/43)` |
| **`res_prelim`** (`"This supersedes the preliminary..."`) | 90.8% `(109/10/1)` / 83.3% `(100/15/5)` | 90.8% `(109/10/1)` / 82.5% `(99/15/6)` | 83.3% `(100/5/15)` / 74.2% `(89/7/24)` | 88.3% `(106/6/8)` / 75.8% `(91/9/20)` |
| **`neg_scope`** (unrelated negated clause on true links, `clean`) | 100.0% `(120/0/0)` / 97.5% `(117/3/0)` | 99.2% `(119/1/0)` / 97.5% `(117/3/0)` | 100.0% `(120/0/0)` / 97.5% `(117/3/0)` | 100.0% `(120/0/0)` / 97.5% `(117/3/0)` |
| **`fc_flip`** (swap false/true link dates, `lexical_decoy`) | 67.5% `(81/23/16)` / 60.0% `(72/31/17)` | 45.0% `(54/44/22)` / 46.7% `(56/41/23)` | 66.7% `(80/28/12)` / 62.5% `(75/33/12)` | 66.7% `(80/28/12)` / 62.5% `(75/33/12)` |
| **`tt_flip`** (*control: swap dates of 2 true link docs, `lexical_decoy`*) | 78.3% `(94/16/10)` / 72.5% `(87/26/7)` | 54.2% `(65/36/19)` / 44.2% `(53/47/20)` | 78.3% `(94/16/10)` / 72.5% `(87/26/7)` | 78.3% `(94/16/10)` / 72.5% `(87/26/7)` |
| **`true_legacy`** (`"Crews also retired legacy cabling..."`, `clean`) | 99.2% `(119/1/0)` / 97.5% `(117/3/0)` | 98.3% `(118/2/0)` / 99.2% `(119/1/0)` | 99.2% `(119/1/0)` / 97.5% `(117/3/0)` | 99.2% `(119/1/0)` / 97.5% `(117/3/0)` |
| **`val_multiquant`** (`"At 50% load, ..."`, 5-regime macro, $n=600$) | 88.3% `(530/49/21)` / 82.2% `(493/79/28)` | 83.3% `(500/75/25)` / 76.8% `(461/92/47)` | 87.7% `(526/45/29)` / 81.8% `(491/69/40)` | 88.3% `(530/47/23)` / 82.0% `(492/72/36)` |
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
| **`c_q_active`** *(Ours)* | 0.97 / 0.10 / 1.17 / 0.07 *(Dev: 1.50 / 0.10)* | — | 17.90 / 17.70 *(Dev: 20.73)* | 18.3% / 18.4% *(Dev: 18.5%)* | — |
| **`tfidf_novelty`** | 0.43 / 0.03 / 0.53 / 0.00 *(Dev: 1.33 / 0.30)* | `0.0013` / `0.0043` | 11.33 / 10.87 *(Dev: 13.10)* | 48.4% / 50.5% *(Dev: 50.2%)* | `5.94e-6` / `6.41e-6` |
| **`longest_first`** | 0.67 / 0.10 / 0.87 / 0.00 *(Dev: 0.97 / 0.13)* | `0.0606` / `0.1861` | 11.67 / 11.77 *(Dev: 14.60)* | 44.4% / 44.0% *(Dev: 37.8%)* | `5.94e-6` / `6.41e-6` |
| **`sequential`** | 0.20 / 0.03 / 0.27 / 0.00 *(Dev: 0.60 / 0.07)* | `1.92e-4` / `2.13e-4` | 12.93 / 12.67 *(Dev: 14.33)* | 40.9% / 42.2% *(Dev: 41.3%)* | `5.94e-6` / `6.41e-6` |
| **`random`** | 0.23 / 0.03 / 0.40 / 0.00 *(Dev: 0.53 / 0.13)* | `3.68e-4` / `4.68e-4` | 13.47 / 12.80 *(Dev: 14.13)* | 38.3% / 41.4% *(Dev: 41.7%)* | `5.94e-6` / `6.41e-6` |
| **`shortest_first`** | 0.00 / 0.00 / 0.20 / 0.10 *(Dev: 0.13 / 0.07)* | `2.51e-5` / `2.53e-4` | 14.30 / 13.27 *(Dev: 14.00)* | 37.7% / 42.1% *(Dev: 43.2%)* | `5.94e-6` / `6.41e-6` |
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

- **Adversarial Audit Log ([ADVERSARIAL_AUDIT.md](ADVERSARIAL_AUDIT.md)):** Full fourteen-round audit history (`Pre-release` → `Round 1` [recommendations.md](recommendations.md) → `Round 2` [recommendations2.md](recommendations2.md) → `Round 3` [recommendations3.md](recommendations3.md) → `Round 4` [recommendations4.md](recommendations4.md) → `Round 5` [recommendations5.md](recommendations5.md) → `Round 6` [recommendations6.md](recommendations6.md) → `Round 7` [recommendations7.md](recommendations7.md) → `Round 8` [recommendations8.md](recommendations8.md) → `Round 9` [recommendations9.md](recommendations9.md) → `Round 10` [recommendations10.md](recommendations10.md) → `Internal Sweep 1` → `Round 11` [recommendations11.md](recommendations11.md) → `Internal Sweep 2`) with verbatim citations and 101/101 permanent regression tests.
- **Lessons Learned ([LESSONS_LEARNED.md](LESSONS_LEARNED.md)):** Cross-testbed synthesis across **46,445 benchmark trials** (2,165 RL + 43,200 NLP RAG + 1,080 active-auditor) and **22 adversarial audit rounds**.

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
