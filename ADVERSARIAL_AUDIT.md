# Adversarial Red-Team Audit Log (`epistemic-curiosity-nlp`)

This document tracks every internal and external adversarial scientific audit conducted against `epistemic-curiosity-nlp`, preserving all historical findings verbatim alongside their verified fixes and permanent regression tests.

---

## Audit Round 5 — External Audit of `v0.5.0` ([`recommendations5.md`](recommendations5.md)) → Fixed in `v0.6.0`

**Audited commits:** `eba1baf` (generator) + `e035ba1` (pre-registered code) + `a74da6b` (`v0.5.0` results/docs).

**Verified OK by Round-5 Auditor:** **Genuine wording transfer** on two auditor-held families unseen by the implementer (`S4` and `S5`, scoring **`86.0%–90.0%`** macro vs. `56–65%` in Round 4), exact byte-identical archive and probe JSON reproduction, `51/51` tests, crossed factors, noise avoidance, and recency gated on `"latest"`.

**Findings (`X1–X9`) & Action Plan (`W1–W10`) Remediated in `v0.6.0` (`76ad3f5` → `2e8a6f0`):**

| ID | Severity | Round-5 Finding (Verbatim Evidence) | `v0.6.0` Fix & Verification |
| :--- | :---: | :--- | :--- |
| **X1 / W1** | CRITICAL | Any two-entity sentence became an undirected link even when negated (`neg_link2` `21.1% / 12.2%`), a neutral co-mention inverted comparisons (`100% → 6.7% / 3.3%`, `28–29/30` wrong), and shared components dropped chain queries (`82.2% / 72.2%`). | **Fixed (`76ad3f5` + `2e8a6f0`):** Ignored negative-polarity links and blocked `negated_edges` (`test_negated_link_ignored`). Prevented BFS from crossing other question roots or expanding past target-bearing bridges (`test_shared_component`), prioritized nearest depth in comparisons (`test_comention_does_not_change_answer`), and separated strong (body-reinforced/structured) links from weak co-mentions. Added split-disjoint precision negative examples natively across all 3 splits (`clean_multihop` holds **`100.0%`** on all 3 splits). |
| **X2 / W2** | HIGH | True links always had 2 docs vs. 1 for false (`270/270`), verbatim copies counted as independent sources (`fc_dup` `30.0% / 33.3%`), and 1-vs-1 ties were still answered wrongly (`30/24` of 90). | **Fixed (`76ad3f5` + `2e8a6f0`):** Collapsed near-duplicate / verbatim copies via 3-word shingle Jaccard `>= 0.70` before accumulating link support or Dirichlet masses (`test_duplicate_doc_adds_no_support`). Added ~1/3 genuine 1-vs-1 ties (`gold_answer=None`) + random verbatim copies on false links (`raw_cnt_auc = 0.450 / 0.432 <= 0.65`; `test_corroboration_not_label`) and strengthened 1-vs-1 tie EU discounting. |
| **X3 / W3** | HIGH | Any `"supersed..."` marked the doc as winning; passive `"This reading was later superseded"` made the stale reading win (`65.0 → 32.5%`, dev `89.2 → 54.2%`) and turned off echo detection (`89.2 → 48.3%`). | **Fixed (`2e8a6f0`):** Added grammatical passive `_PASSIVE_SUPERSEDED_RE` setting `is_deprecated = True` (`-1.0` in Condorcet margin) without disabling copy detection; removed unresolved-conflict fallback in `rag_agent.py` (`test_marked_superseded_never_wins`). `old_superseded` = **`78.3% / 64.2%`** (`4/13` wrong); `echo_superseded` = **`90.0% / 85.8%`** (`1/1` wrong). |
| **X4 / W4** | HIGH | `"12.5 ms"` truncated to `"12"` via `[^.;]+`; `"1,250 ms"` became `"250 ms"`; `"from 40 ms to 12 ms"` picked `40 ms` (`val_fromto` `34.0% / 34.3%`); trailing prose polluted values/links. | **Fixed (`76ad3f5` + `2e8a6f0`):** Unified decimal/thousands regexes, added directional `_FROM_TO_SPAN_RE` (`B` wins; ambiguous same-clause ranges return `None`), trimmed trailing clauses (`test_number_formats_and_from_to`), and added native decimals & thousands separators to all splits. |
| **X5 / W5–W6** | MEDIUM | (a) Table 4 `"Resolved H¹"` counted wrong resolutions (`32%` wrong for `c_q_active` on HO; HO2 p=0.45 on correct-only). (b) Agent tests ran on held-out seeds `1000–1009` before freeze. | **Fixed (`2e8a6f0`):** Split auditor resolutions into `contradictions_resolved_correct` & `contradictions_resolved_wrong` (`test_resolution_correctness_reported`), tightened non-latest partial-corpus back-ref margin (`0.75`), cutting wrong resolutions to `0.07` (HO) / `0.13` (HO2) while beating all 5 baselines on HO correct resolutions ($p_{\text{holm}} \le 0.0153$). Moved ALL agent tests off held-out/heldout2 evaluation seeds (`test_no_heldout_eval_in_tests`). |
| **X6 / W7** | MEDIUM | `fisher_rao` vs. `logtoku` (+0.67 pp) was not pre-registered; `entropy_only + EU gate` nearly matched `fisher_rao`. | **Fixed (`76ad3f5` + `2e8a6f0`):** Pre-registered `fisher_rao` vs. `logtoku` and `committee_plus_sheaf` in `PREREGISTERED_CONTRASTS` (both honestly reported n.s.: $p_{\text{holm}} = 0.467 / 0.250$), added `tt_flip` control, and stated explicitly that the EU gate drives most of the accuracy gain. |
| **X7–X9 / W8–W10** | LOW | Table 1 `"Wrong Ans"` omitted unanswerable wrong answers; Table 3 macro counts double-counted abstentions; 3 Table 4 cells mismatched JSON; `coboundary_energy > 0` on clean corpora; `"Helios Protocol"` failed CLI linking; `_learn_dev_metric_unit_map` imported benchmark at runtime; echoes never cited gold. | **Fixed (`76ad3f5` + `2e8a6f0`):** Table 1 now reports total `Wrong All`; Table 3 uses disjoint `ok / abst_not_ok / wrong`; added `experiments/verify_readme_tables.py` verifying Tables 1 & 4 against JSON; skipped `linked_to` in `coboundary_energy`; added multi-word proper-noun entity extraction (`test_coboundary_energy_zero_on_clean_and_multiword_cli`); stored `_DEV_METRIC_UNIT_MAP` as static data (`test_dev_metric_unit_map_matches_dev`); split-disjoint backref notes + ~50% of backref echoes citing gold; recorded both Round-4 & Round-5 external sealed hashes in `preregistration.json`. |

---

## Audit Round 4 — External Audit of `v0.4.0` ([`recommendations4.md`](recommendations4.md)) → Fixed in `v0.5.0`

**Audited commits:** `746bde3` + `4b57f46` + `4ea7c0b` (`v0.4.0`).

**Findings (`U1–U6`, `V1–V7`) Fixed in `v0.5.0` (`eba1baf` → `e035ba1`):** Deleted direction verb lists (`_ACTIVE_PROVIDER_VERB_RE`, `_LOCATIVE_PREFIX_RE`), added undirected links + DEV-learned multi-quantity extraction (verified at `86–90%` on unseen auditor-held families `S4` and `S5` in Round 5!), decorrelated back-references ~50/50 + pairwise Condorcet resolution, decorrelated false-chain dates, orthogonally crossed all 32 contradiction cells, renamed `sealed` → `heldout2`, committed `experiments/run_perturbation_probes.py`, and recorded external sealed SHA-256.

---

## Audit Round 3 — External Audit of `v0.3.0` ([`recommendations3.md`](recommendations3.md)) → Fixed in `v0.4.0`

**Findings (`T1–T6`, `S1–S7`):** Deleted 8 held-out `_STRUCTURED_PATTERNS`, 6 held-out cue alternatives, and `"legacy"`/`"retired"`/`"preliminary"` vetoes; added EU-vs-$H$ disagreement breakdown, deterministic `mtime=0` gzip archives, 4 distinct budgets, and non-doubled boilerplate.

---

## Audit Round 2 — External Audit of `v0.2.0` ([`recommendations2.md`](recommendations2.md)) → Fixed in `v0.3.0`

**Findings (`N1–N6`, `Q1–Q7`):** Removed fixed 90-day date gap, added unified DEV threshold pre-registration (`Stage 1` → commit → `Stage 2`), disjoint DEV/HELDOUT claim syntax, native grammatical templates without shared filler, fixed `retrieval.py` consonant-run bug, and strengthened SymPy checks #1 and #5.

---

## Audit Round 1 — External Audit of `v0.1.0` ([`recommendations.md`](recommendations.md)) → Fixed in `v0.2.0`

**Findings (`C1–C3`, `H1–H3`, `M1–M5`, `L1–L2`, `P1–P9`):** Neutral shared titles, matched native document lengths, strict `_ReadAccountedCorpus` boundary, held-out seeds, ablations (`shortest_first_rag`, `c_q_no_cost`, `committee_plus_sheaf`), seed-level Wilcoxon + Holm/BH-FDR, non-degenerate `gehc_nlp_belief_shift`, and `ECNLP_ALLOWED_ROOTS` MCP confinement.

---

## Pre-Release Internal Audit (`v0.1.0-rc1`)

Resolved initial prototype shortcuts (`973a713` → `23bccab`), establishing the baseline before independent external audits began.
