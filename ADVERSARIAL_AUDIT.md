# Adversarial Red-Team Audit Log (`epistemic-curiosity-nlp`)

This document tracks every internal and external adversarial scientific audit conducted against `epistemic-curiosity-nlp`, preserving all historical findings verbatim alongside their verified fixes and permanent regression tests.

---

## Audit Round 4 — External Audit of `v0.4.0` ([`recommendations4.md`](recommendations4.md)) → Fixed in `v0.5.0`

**Audited commits:** `746bde3` (sealed family) + `4b57f46` (pre-registered code) + `4ea7c0b` (`v0.4.0` results/docs).

**Verified OK by Round-4 Auditor:** Exact byte-identical archive reproduction (`mtime=0`, same SHA-256 on `runs_dev`, `runs_heldout`, `runs_sealed`), clean three-commit separation (`git_dirty=False`), `44/44` tests passing, exact EU-vs-$H$ disagreement breakdown, and generalization on plain unseen value sentences and `res_prelim` / `true_legacy`.

**Findings (`U1–U6`) & Action Plan (`V1–V7`) Remediated in `v0.5.0` (`eba1baf` → `e035ba1`):**

| ID | Severity | Round-4 Finding (Verbatim Evidence) | `v0.5.0` Fix & Verification |
| :--- | :---: | :--- | :--- |
| **U1 / V1** | CRITICAL | `_ACTIVE_PROVIDER_VERB_RE` contained held-out (`serves`, `provides`), sealed (`supplies`), and Round-3 probe (`underpins`) verbs; `_LOCATIVE_PREFIX_RE` matched only held-out; dev-verbs-only ablation dropped `fisher_rao` `93.7 → 72.7%` / `93.0 → 74.5%`; auditor-held R4-7 links (`56.3% / 57.7%`) and multi-quantity values (`62.2% / 64.7%`) failed; in-repo `"sealed"` split was visible to the implementer. | **Fixed (`e035ba1`):** Deleted `_ACTIVE_PROVIDER_VERB_RE`, `_LOCATIVE_PREFIX_RE`, and `_PASSIVE_BY_RE`. Two-entity link clauses emit undirected `linked_to` edges traversed from the root entity (`test_link_direction_not_list_based`). Multi-quantity value clauses select the metric value via DEV-learned metric-to-unit mapping + comma sub-clause locality (`test_multi_quantity_value_clause`; `val_multiquant` holds **`87.0% / 86.0%`** macro). Renamed `"sealed"` → `heldout2` (`V1c`) and recorded `external_sealed_family_sha256` (`a4617ed6…`) in `preregistration.json` (`V1d`). |
| **U2 / V2** | CRITICAL | 12/12 resolver templates vs 0/24 contradiction/echo templates carried `{val_c1} and {val_c2}`, turning `referenced_values` into a planted label (`res_noref` `50.8% / 50.0%`, `contra_ref` `50.8% / 50.0%`, `echo_ref` `75.8% / 75.0%`); README Table 3 `cues_c = 100%` did not match unchanged Round-3 probe (`50.8%`). | **Fixed (`eba1baf` + `e035ba1`):** Back-references randomized ~50/50 independently across resolvers, contradictions, and echoes (`P(ref|res) ∈ [0.475, 0.558]`, `P(ref|nonres) ∈ [0.500, 0.547]`; `test_backref_not_label`). Replaced rule-2 trump card with pairwise Condorcet weighted evidence in `_superseding_claims` (`test_contra_ref_does_not_flip_answer`). `contra_ref` (`65.0% / 70.0%`, `18/9` wrong) and `echo_ref` (`65.0% / 70.0%`, `20/14` wrong) now match base; unchanged `r3_cues_c` (`50.8% / 58.3%`) cuts wrong answers from `59 → 26` via calibrated abstention; committed `experiments/run_perturbation_probes.py` reproduces every Table 3 number verbatim. |
| **U3 / V3** | HIGH | False-chain links were dated before true links in `270/270` cases; `_compute_belief_state` kept the newest competing link even when the question did not ask for the latest (`fc_flip` dropped `fisher_rao` to `33.3% / 27.5%`, `73 / 75` wrong). | **Fixed (`eba1baf` + `e035ba1`):** False-link and true-link dates sampled independently (`false_older` = `47/90`, `46/90`, `49/90`; pairwise feature AUROC `0.476 / 0.515 <= 0.65`; `test_false_chain_pairwise_features`). Deleted date-based link supersession; true contested links carry a 2nd independent corroborating doc from the same template pool. `fc_flip` is invariant (**`70.0% / 70.0%`**, `0.0 pp` shift on Held-Out; `test_fc_flip_invariance`). |
| **U4 / V4** | MEDIUM | `fisher_rao` vs `logtoku` (`+5.0 / +10.0 pp`) came from stopping depth on 1–2 contradiction slots where DEV-only `_PROVISIONAL_RE` missed the echo; `(seed+q)%4` confounded template, date variant, and echo presence. | **Fixed (`eba1baf` + `e035ba1`):** Orthogonally crossed `(res_tmpl, date_variant, has_echo)` across all 32 cells (`test_generator_factors_crossed`). Added `contradiction_by_factor` (`answer/abstain/wrong`) and two-way seed × slot bootstrap CIs in `analysis.py`. Documented the exact `+0.7 / +0.6 pp` gap and the `has_nonresolving_newest=True` (`37.9%`) vs `False` (`90.3%`) echo limitation honestly. |
| **U5 / V5** | LOW | Docs overstated generalization ("permanently", "100% vocabulary-free", Table 3 `cues_c = 100%`, missing `unanswerable_boundary` qualifier on EU-vs-$H$). | **Fixed:** Rewrote `README.md`, `ADVERSARIAL_AUDIT.md`, `LESSONS_LEARNED.md`, and `v0.5.0` release notes with exact per-regime EU-vs-$H$ attribution, committed probe script numbers, and explicit scope limits. |
| **U6 / V6** | LOW | `test_extractor_not_fitted_to_heldout` skipped helper regexes and hard-coded Round-3 probe sentences; `_SPECULATIVE_CLAUSE_RE` had 4 non-DEV words (`neither`, `comparative`, `discussing`, `allude`). | **Fixed (`e035ba1`):** Deleted non-DEV words from `_SPECULATIVE_CLAUSE_RE`, `_SUPERSESSION_RE`, and `_NEGATION_RE`; updated `test_extractor_not_fitted_to_heldout` to introspect every `re.Pattern` in `auditor.py` and `rag_agent.py`; removed Round-3 probe sentences; added all 7 V1–V4 regression tests (`51/51` pytest passing). |
| **V7** | Process | Keep 3-commit separation + external family SHA-256 in pre-registration. | **Verified:** `eba1baf` (generator) → `e035ba1` (code + `preregistration.json` with `external_sealed_family_sha256`, `git_dirty=False`) → results/diagrams/docs commit. |

---

## Audit Round 3 — External Audit of `v0.3.0` ([`recommendations3.md`](recommendations3.md)) → Fixed in `v0.4.0`

**Audited commits:** `d0bd7b1` (pre-registered code) and `8501657` (`v0.3.0`).

**Verified OK by Round-3 Auditor:** Exact two-stage reproducibility, verifiable pre-registration timing, single dev-tuned threshold rule, `N4–N6` fixed, and statistically real EU > $H$ gain.

**Findings (`T1–T6`) & Disposition:**
- **T1 / T2 / T3 (CRITICAL/HIGH):** `v0.4.0` deleted all 8 held-out `_STRUCTURED_PATTERNS`, 6 held-out cue alternatives, and `"legacy"`/`"retired"`/`"preliminary"` vetoes (`res_prelim` and `true_legacy` fixed), but moved shortcuts to direction verbs (`U1`), resolver-only back-references (`U2`), and planted false-chain date order (`U3`), all subsequently fixed in `v0.5.0`.
- **T4 (MEDIUM):** Exact EU-vs-$H$ disagreement breakdown (`eu_right_h_over_abstains`, `eu_right_h_answers_wrong`, `h_right_eu_wrong`) added in `v0.4.0` and extended with per-regime attribution + two-way CIs in `v0.5.0`.
- **T6 (LOW):** Deterministic `mtime=0` gzip archive hashing, 4 distinct budgets `{180, 260, 350, 1200}`, and non-doubled boilerplate fixed in `v0.4.0` and verified byte-identical in Round 4.

---

## Audit Round 2 — External Audit of `v0.2.0` ([`recommendations2.md`](recommendations2.md)) → Fixed in `v0.3.0`

**Audited commits:** `3e267ca` + `9b39b3a` (`v0.2.0`).

**Findings (`N1–N6`, `Q1–Q7`) Fixed in `v0.3.0` (`d0bd7b1` → `8501657`):**
- **N1 / Q1:** Removed fixed `_RECENCY_SUPERSEDE_DAYS = 90` constant and added close-gap (`15–80d`), coarse Month/Quarter, undated, and newer non-resolving echo variants.
- **N2 / Q2:** Unified dev-split threshold tuning across ALL gated methods in `preregistration.json` (`Stage 1` → commit → `Stage 2`), added matched-budget Pareto sweep, corrected selective error AUROC to exclude abstentions, and added AURC + trajectory-matched EU-vs-$H$ ablation.
- **N3 / Q3:** Made first-sentence claim syntax disjoint between DEV and HELDOUT.
- **N4 / Q4:** Eliminated shared filler pool; native 35–44 word grammatical templates across all roles.
- **N5 / Q5:** Fixed `retrieval.py` consonant-run bug (`{4,}` → `{5,}`) and expanded function-word list.
- **N6 / Q6:** Rewrote `symbolic_verify.py` check #1 (direct chain-rule differentiation on $d_{\text{FR}}^2|_{\sigma_2=\sigma_1}$) and check #5 (arbitrary-dimension simplex identity $4\arcsin(\tfrac{1}{2}\sqrt{2-2\,\text{BC}}) = 2\arccos(\text{BC})$).

---

## Audit Round 1 — External Audit of `v0.1.0` ([`recommendations.md`](recommendations.md)) → Fixed in `v0.2.0`

**Audited commit:** `f7e3602` (`v0.1.0`).

**Findings (`P1–P9`) Fixed in `v0.2.0` (`3e267ca` → `9b39b3a`):**
- **C1 / P1:** Removed title keyword leakage; shared neutral title pool sampled uniformly across all roles.
- **C2 / P2:** Matched native document lengths (`boilerplate` vs rest length AUROC in `[0.40, 0.60]`).
- **C3 / P3:** Replaced oracle retrieval / circular stopping with evidence-derived continuous Dirichlet beliefs and strict `_ReadAccountedCorpus` anti-leakage boundary.
- **H1–H3, M1–M5, L1–L2 (`P4–P9`):** Added held-out split (`seeds 1000–1029`), `shortest_first_rag` / `c_q_no_cost` / `committee_plus_sheaf` ablations, seed-level paired Wilcoxon + Holm/BH-FDR, fixed `gehc_nlp_belief_shift` degeneracy, and enforced `ECNLP_ALLOWED_ROOTS` path confinement in `ecnlp-mcp`.

---

## Pre-Release Internal Audit (`v0.1.0-rc1`)

Identified and resolved initial prototype shortcuts before public release (`973a713` → `23bccab`), though Round 1 subsequently proved internal C2 and C4 were not yet fully effective — demonstrating why independent external adversarial audits with executable reproduction scripts are indispensable.
