# Adversarial Audit — Round 3 (`epistemic-curiosity-nlp` v0.3.0)

**Audited commits:**
- `d0bd7b1` is the pre-registered code + `preregistration.json` commit. `results/manifest.json` records it with `git_dirty = false`.
- `8501657` is HEAD and tag `v0.3.0`. It contains the results, diagrams and docs.
- `src/`, `tests/` and `experiments/` are identical between the two commits.

**Date:** 2026-12-31
**Auditor:** Claude (same auditor as Round 1 [`recommendations.md`](recommendations.md) and Round 2 [`recommendations2.md`](recommendations2.md))

**Scope:**
- Every Round-2 finding (N1–N6) and action item (Q1–Q7) was re-checked against v0.3.0.
- The v0.3.0 replacement mechanisms (cue regexes, broadened extractor, false-chain decoys, dev-tuned gates) were searched for new shortcuts.
- The README, `ADVERSARIAL_AUDIT.md` and `LESSONS_LEARNED.md` claims were checked.

**Method:**
- Static reading of the code and `git log -S` provenance.
- A full rerun of both stages (`--stage dev`, then `--stage heldout`) into a scratch directory.
- Five groups of in-process experiments (R3-1 to R3-5). The main test is a **third, never-seen wording family**: claim sentences and cue sentences are rewritten with the same meaning but new phrasing, one family at a time, with the frozen pre-registered thresholds. No repo file was modified.
- The reproduction script is in Appendix A and its verbatim output is in Appendix B. It takes about 2 minutes with 24 processes.

---

## 0. Instructions for the implementing agent (e.g. Gemini)

This file is self-contained: you don't need any earlier conversation to act on it.

1. **Do not hand-edit anything under `results/`.** Keep the v0.3.0 two-stage process (`--stage dev` → commit → `--stage heldout` → data/docs commit). It worked and is verified (§1a, N6).
2. **Run Appendix A first, from the repo root**, and confirm your output matches Appendix B. Save the script outside the repo and set `procs` to your core count.
3. **The central rule for this round: the held-out split must be held out from the *code*, not only from the thresholds.** No regex, pattern, keyword list or constant may be written or extended by reading a held-out template. Round 2's Q1 and Q3 said this ("evaluated on a cue family it was not written from", "written *without* editing the extractor afterwards"). v0.3.0 did the opposite, in the same commit (T1, T2).
4. **Adding the Appendix-A wordings to a regex does not fix anything.** The family-C sentences below are examples, not a test set to be memorized. If a fix works only because a word list now contains "overturned", "rough" or "underpins", it is the same defect again. S1 explains what counts as a fix.
5. **If you cannot build a general extractor, narrow the claims instead.** Stating that held-out claim syntax is covered by hand-written patterns, and that results do not transfer to unseen phrasing, is an acceptable outcome. Claiming transfer is not.
6. **Quote this file exactly.** The v0.3.0 docs quote Round 1 and Round 2 correctly (N5 is fixed): keep doing that.

---

## 1. Status table

### 1a. Round-2 findings re-checked

| R2 ID | Severity | Round-2 finding | v0.3.0 status | Evidence |
|---|---|---|---|---|
| **N1** | CRITICAL | Contradictions settled by a generator-matched 90-day date gap | ⚠️ **Replaced by a new keyword rule** (see **T2**) | `_RECENCY_SUPERSEDE_DAYS` is gone and the generator now produces close, coarse, undated and "newest but non-resolving" variants. But resolution now depends on `_SUPERSESSION_RE` / `_PROVISIONAL_RE` word lists. With the dates left intact and only the cue words rephrased, contradiction accuracy falls from 100% to 25% (R3-2 `cues_c`) |
| **N2** | CRITICAL | Hand-set thresholds decide the ranking; zero wrong answers | ✅ **Process fixed**; ⚠️ the errors it creates are keyword-driven (see **T3**, **T4**) | One dev-tuning rule for every gated method, frozen in `preregistration.json`; re-running `--stage dev` reproduces every threshold exactly. 11–206 held-out wrong answers; AURC and answered-only selective AUROC added. But the wrong answers come from false-chain decoys that `_PROVISIONAL_RE` flags 4/4 |
| **N3** | HIGH | Held-out split rewords only filler | ❌ **Not fixed; now contaminated** (see **T1**) | The dev and held-out templates are disjoint, but 8 of 26 extractor patterns were written to match exactly one held-out claim form each. Remove them and every method scores 20.0% on held-out (R3-3) |
| **N4** | MEDIUM | Filler-fraction leak | ✅ **Fixed** | Padding pool deleted; documents 32–44 words; boilerplate-vs-rest length AUROC 0.492 (dev) / 0.514 (held-out) |
| **N5** | MEDIUM | Misquoted Round-1 numbers; overstated transfer | ✅ **Fixed** (the new transfer claim is refuted by **T1**) | 720/720, 52–55 vs 31–43, EU 0.145 vs 0.150, 34.2%, 94.0→75.8/69.8 all match `recommendations.md` verbatim |
| **N6** | LOW | Mislabelled test, stale docstring, unverifiable pre-registration timing | ✅ **Fixed** (see **T5** for test weakness) | `preregistration.json` `created_utc` 01:26:58Z → commit `d0bd7b1` 01:28:07Z → held-out start 01:28:18Z. Consistent |
| **Q7** | process | code commit → clean run → data/docs commit | ✅ Kept | `src/ tests/ experiments/` identical between `d0bd7b1` and `8501657` |

### 1b. New findings (Round 3)

| ID | Severity | Finding | Evidence | Status |
|---|---|---|---|---|
| **T1** | CRITICAL | **The held-out split was used to write the extractor.** 8 of 26 `_STRUCTURED_PATTERNS` match only held-out claim forms, one pattern per form ("came in at", "Benchmarks placed … at … for", "serves as the backbone for", "Inside X, Y provides the underlying subsystem", "is powered by", "delegates core execution to"). All were added in the pre-registration commit itself. Without them, every one of the 12 methods scores **20.0%** on held-out. With a fresh value-sentence wording, every method scores **20.0%**; with a fresh link wording, 9 of 12 methods score ≤ 20% | R3-1, R3-2 `val_c`/`link_c`, R3-3, `auditor.py:203–300` | Open |
| **T2** | CRITICAL | **Contradiction resolution is a phrase list again** (Round-1 C2 reborn). Supersession is detected by `_SUPERSESSION_RE`. 6 of its alternatives ("reconcil", "adjudicat", "definitive", "final acceptance", "cross-site verification", "multi-site replication") occur only in held-out resolution templates. Rephrase the cue words (same meaning, dates untouched) and contradiction accuracy falls from 100% to **25%** with **89–90 confident wrong answers** for the top methods. One natural sentence, "This supersedes the preliminary figures.", vetoes the resolver (0–25%). The auditor resolves **0 of 4** even after reading the whole corpus | R3-2 `cues_c`/`res_prelim`, R3-4, `auditor.py:33–51,562–564` | Open |
| **T3** | HIGH | **The new "genuine confident errors" are generated and caught by one keyword.** Every false-chain decoy contains "legacy", "retired" or "historical staging", which `_PROVISIONAL_RE` flags (4/4 in both splits; true hop docs 0/8). `rag_agent.py` then applies `prov_factor = 0.60` and prefers non-provisional chains. Rephrase the decoys and lexical-decoy wrong answers for the top methods rise from 9–15 to **83–90**, with abstention falling from 39–54% to 0–2.5%. Add one innocent sentence with "legacy" to true evidence and clean multi-hop falls from 100% to **30–88%** | R3-1, R3-2 `falsechain_c`/`true_legacy`, `rag_agent.py:470,776–794` | Open |
| **T4** | MEDIUM | **The EU-beats-H result is real but misattributed.** The gain is robust (seed-bootstrap CIs all exclude 0). But in 89–100% of the episodes where the two gates disagree, H *abstains on a correct answer*. EU catches at most 1 error that H answers. README Finding 1 credits the false-chain wrong answers; the gain actually comes from H being inflated by discounted (provisional/superseded) claims that keep Dirichlet mass, so it inherits T2/T3 | R3-5 | Open |
| **T5** | LOW | Regression tests pass while T1–T3 exist: `test_claim_sentence_forms_disjoint` checks templates against each other, not the extractor against the templates; `test_newest_nonresolving_doc_not_trusted` uses the dev cue "settled prior conflicting readings" verbatim; `test_recency_rule_not_generator_matched` perturbs dates only, which no longer matter | `tests/…:309,391,483` | Open |
| **T6** | LOW | Smaller items: (a) `sha256_gz` in the manifest hashes the gzip header (with mtime), so it changes on every rerun although the content is byte-identical; (b) the budget sweep's B = 450 and B = 1200 columns are identical for every method (no method reads > 380 tokens), so the sweep has three informative budgets, not four; (c) the commit message says Q1–Q6, the README says Q1–Q7; (d) boilerplate templates contain verbatim doubled phrases ("weekly backlog rollover weekly backlog rollover"), a trivial surface signature worth removing | R3-0, `budget_sweep.json`, `benchmark.py:234–239,285–290` | Open |

---

## 2. Executive summary

**Verdict:** v0.3.0 fixed the *process* completely (clean two-stage pre-registration, one dev-tuned threshold rule, exact reproduction, verbatim citations, no length or filler leak). But the **held-out split is not held out**: the code that reads it was written from it. Every headline claim that rests on claim extraction or contradiction resolution holds only for the exact sentences the regexes were written from.

**What was verified OK:**
- **Exact reproduction.**
  - Re-running `--stage dev` from `d0bd7b1` reproduces `preregistration.json` exactly (all thresholds and diagnostics) apart from `created_utc` and the gzip-header hash (T6a). Decompressed `runs_dev_tuning` content is byte-identical.
  - Re-running `--stage heldout` gives byte-identical decompressed `runs_dev` / `runs_heldout`. `auditor_benchmark.json` is identical, and `aggregated_summary.json` / `budget_sweep.json` differ only in timing and gzip-hash fields.
  - `pytest`: 39/39 pass.
- **Pre-registration timing is now verifiable** (N6 fixed): prereg written 01:26:58Z, committed 01:28:07Z, held-out run 01:28:18Z–01:30:13Z.
- **N4 is fixed:** all kinds are 32–44 words, and boilerplate length AUROC is 0.49–0.51.
- **N5 is fixed:** every Round-1 number quoted in `ADVERSARIAL_AUDIT.md` matches `recommendations.md`.
- **EU vs H on identical trajectories:** the difference is statistically real for all 8 gated policies (+2.2 to +8.0 pp, all 95% CIs exclude 0). Only its explanation is wrong (T4).
- **The nulls** (cost normalization, sheaf reranking) are honestly reported.

**What fails:**

| Probe (held-out, frozen thresholds) | Published | Result |
|---|---|---|
| Remove the 8 held-out-only extractor patterns and held-out-only cue words (R3-3) | 16.8–88.2% | **20.0% for all 12 methods** |
| Reword the value sentence in a new style (R3-2 `val_c`) | same | **20.0% for all 12 methods** |
| Reword the link sentence in a new style (`link_c`) | same | 9 of 12 methods ≤ 20% (`fixed_topk` 13.8%); `entropy_only` 40.7%, `mind` 37.3%, `bm25` 38.7% |
| Reword contradiction / echo / resolution cue words, dates untouched (`cues_c`) | contradiction 100% | **25%**, with 89–90 wrong answers (committee, logtoku, fisher_rao) |
| Add "This supersedes the preliminary figures." to each resolution doc (`res_prelim`) | 100% | **0–25%** |
| Auditor reading the entire corpus, `cues_c` / `res_prelim` (R3-4) | 4.00 / 4 resolved | **0.00 / 4** |
| Reword the false-chain decoys without "legacy/retired/historical" (`falsechain_c`) | 9–15 wrong answers | **83–90 wrong answers**, abstention 0–2.5% |
| Add "Crews also retired legacy cabling in the same hall." to true evidence docs (`true_legacy`) | clean multi-hop 100% | **30.0–88.3%** for gated methods |

**What to do next:** S1 (hold the held-out split out of the code, and test on an unseen family) and S2 (replace keyword status flags with something that does not read the generator's vocabulary, or narrow the claims). Details in §5.

---

## 3. Detailed findings

### T1 — The held-out split was used to write the extractor (CRITICAL)

**Where:** `auditor.py:203–300` (`_STRUCTURED_PATTERNS`), `benchmark.py:160–186` (claim forms). Both were introduced in `d0bd7b1` (`git log -S"came\s+in\s+at"` returns only that commit).

**What happens:**
- v0.3.0 made the dev and held-out claim sentences disjoint, as Round 2 asked (4 link + 4 value forms each).
- It then added extractor patterns for the held-out forms, in the same commit that froze the pre-registration. R3-1 checks every pattern against every form: **8 patterns match only held-out forms**, and they are one-to-one with the 8 held-out forms:

| Held-out form (`benchmark.py`) | Pattern added to `auditor.py` |
|---|---|
| "The {pred} figure for {bridge} came in at {val}." | `(?:The\s+)?PRED\s+(?:figure\|reading\|…)\s+(?:for\|of)\s+ENTITY\s+(?:came\s+in\s+at\|stood\s+at\|…)` (:204) |
| "Observed {pred} for {bridge} stood at {val}." | `^(?:Observed\|Measured\|…)\s+PRED\s+(?:for\|of)\s+ENTITY\s+(?:stood\s+at\|…)` (:213) |
| "For {bridge}, {pred} reached {val}." | `^For\s+ENTITY,\s+…PRED\s+(?:reached\|…)` (:222) |
| "Benchmarks placed {bridge} at {val} for {pred}." | `^(?:Benchmarks\|…)\s+placed\s+ENTITY\s+at\s+…\s+for\s+PRED` (:230) |
| "{bridge} serves as the backbone for {root}." | `ENTITY\s+(?:serves?\s+as\|…)\s+(?:the\s+)?(?:backbone\|…)\s+(?:for\|of)\s+ENTITY` (:268) |
| "Inside {root}, {bridge} provides the underlying subsystem." | `^(?:Inside\|…)\s+ENTITY,\s+ENTITY\s+(?:provides?\|…)…(?:subsystem\|…)` (:277) |
| "{root} is powered by {bridge}." | `ENTITY\s+(?:is\|was…)\s+…(?:powered\|backed…)\s+by` (:286) |
| "{root} delegates core execution to {bridge}." | `ENTITY\s+delegates?\s+(?:(?:core\|…)\s+)?(?:execution\|…)\s+to` (:293) |

- The synonyms in each alternation (e.g. "Underneath|Beneath|Within", "backed|supported|driven") make the patterns look general. But none of them occur in either split, so they add no measured generality.

**Evidence:**
- **R3-3:** remove those 8 patterns (and the held-out-only cue words from T2/T3) and run the held-out split: **every one of the 12 methods scores 20.0%**. 20% is the score of abstaining on everything: only the `unanswerable_boundary` regime is then correct.
  - So the entire published held-out result, including "All 12 policies transfer within 0.5–3.9 pp" (README:128), comes from patterns written for the held-out sentences.
- **R3-2 `val_c`:** a third value-sentence family, e.g. "{bridge} clocked a {pred} of {val}." or "A {pred} of {val} was logged for {bridge}.", gives **20.0% for all 12 methods**, including `fixed_topk_cosine`.
- **R3-2 `link_c`:** a third link family, e.g. "{bridge} underpins {root}." or "{root} is built on top of {bridge}.", drops 9 of 12 methods to ≤ 20%. `entropy_only` (40.7%) and `mind` (37.3%) keep half of clean multi-hop, but answer 41–42 lexical-decoy queries wrong.

**Why it matters:**
- Round 2's Q3 said the held-out forms must be "written *without* editing the extractor afterwards. Either broaden extraction with a general parser, or state the limitation and restrict the generalization claim."
- Pre-registering thresholds does not protect a split whose contents were read while writing the code. The pre-registration commit itself contains the contamination.

**Fix:** S1.

### T2 — Contradiction resolution is a phrase list again (CRITICAL)

**Where:** `auditor.py:33–51` (`_PROVISIONAL_RE`, `_SUPERSESSION_RE`), `auditor.py:562–564` (document-level flags), `rag_agent.py:438–449,743–800` (superseding/provisional preference).

**What happens:**
- `extract_claims` marks a whole document `is_superseding` iff `_SUPERSESSION_RE` matches **and** `_PROVISIONAL_RE` does not. It marks it `is_provisional` iff `_PROVISIONAL_RE` matches anywhere in the text.
- `_SUPERSESSION_RE` covers the dev resolution templates ("recalibrat", "replac… earlier", "settl… prior", "correct… earlier", "re-measurement"). It also contains 6 alternatives that occur **only in held-out resolution templates** (R3-1): "reconcil" (4/4 held-out, 0/4 dev), "definitive" (2/4), "final acceptance" (2/4), "adjudicat", "cross-site verification", "multi-site replication" (1/4 each).
- The alternative with the most general meaning, "supersed…", matches **no** template in either split.
- `_PROVISIONAL_RE` matches 8/8 contradiction and echo templates in both splits.
- Dates are parsed, but once the cue words are present they no longer decide anything. Round 2 found a date rule sized to the generator; v0.3.0 replaced it with a vocabulary rule sized to the generator.

**Evidence (R3-2, R3-4):**
- **`cues_c`:** contradiction, echo and resolution docs are rewritten with the same meaning and the same dates, avoiding the listed words. Examples: "A later fully calibrated campaign overturned the earlier numbers for {bridge} …" and "Early rough bench runs gave this {pred} number …".
  - Contradiction accuracy falls from 100% to **25.0–25.8%** for logtoku, committee and fisher_rao, with **89–90 wrong answers** out of 120.
  - `c_q` falls from 75% to 25%.
  - These are confident wrong answers, the failure the benchmark claims to measure.
- **`res_prelim`:** the original held-out resolution templates are kept, with one sentence added: "This supersedes the preliminary figures."
  - That sentence is how real errata read. It trips `_PROVISIONAL_RE` ("preliminary"), which vetoes `is_superseding`.
  - Contradiction accuracy falls to **0–25%**.
- **R3-4 (auditor):** reading the whole corpus (`FULL_READ`) finds 4/4 contradictions but resolves **0/4** under both `cues_c` and `res_prelim` (base: 4/4).
  - Under `cues_c`, `c_q_active` also *finds* fewer contradictions (2.47 vs 3.77), below `tfidf_novelty` (3.37). So its published lead on contradictions (3.73 vs 3.20, README Table 3) also depends on the cue words.

**Fix:** S2.

### T3 — The new confident errors are created and caught by one keyword (HIGH)

**Where:** `benchmark.py:324–339` (false-chain templates), `benchmark.py:1024–1070` (their use in `lexical_decoy_trap`), `rag_agent.py:470` (`prov_factor = 0.60`), `rag_agent.py:776–794` (prefer non-provisional chains).

**What happens:**
- Round 2 asked for decoys that yield a wrong value when followed (Q2). v0.3.0 added a two-document false chain per single-root query. That is the right idea.
- But every false-chain template says "Legacy …", "Archived … legacy …", "Historical staging …", "Older … retired bays", "Retired compatibility dossiers …".
- `_PROVISIONAL_RE` contains "legacy", "retired" and "historical staging". The last two occur only in held-out false-chain templates (R3-1).
- `_PROVISIONAL_RE` flags the false-chain docs 4/4 and the true hop docs 0/8 in both splits. So a word list separates false evidence from true evidence perfectly, and the agent uses it.

**Evidence (R3-2):**
- **`falsechain_c`:** the same false-chain docs without those words ("Old migration notes from 2023 …", "Earlier transition sketches …").
  - Lexical-decoy wrong answers rise from 9 / 15 / 9 to **90 / 83 / 89** (logtoku / committee / fisher_rao).
  - Abstention on that regime falls from 54 / 39 / 54% to **0 / 2.5 / 0%**.
  - The EU gate does not catch the false chains once the keyword is gone.
- **`true_legacy`:** one harmless sentence, "Crews also retired legacy cabling in the same hall.", added to true hop documents.
  - Clean multi-hop falls from 100% to 31.7% (entropy_only), 30.0% (mind), 82.5% (logtoku / fisher_rao) and 88.3% (committee).
- Almost all held-out wrong answers of the top methods are in `lexical_decoy_trap` (R3-5). So the "non-degenerate selective prediction" claim rests on this keyword.

**Fix:** S2 and S3.

### T4 — EU beats H, but not for the stated reason (MEDIUM)

**Where:** README:125 (Finding 1), `LESSONS_LEARNED.md` §2.1, `analysis.py:202–229`.

**What holds:**
- `compute_eu_vs_h_ablation` is correct: both gates are tuned on dev with the same rule and evaluated on the same held-out trajectories.
- R3-5 seed-cluster bootstrap: entropy_only / logtoku / fisher_rao +3.50 pp [+2.33, +4.67]; committee +5.50 [+3.33, +7.67]; c_q_no_cost +8.00 [+5.83, +10.17]. All 8 gated policies have CIs above 0.

**What doesn't:**
- README Finding 1 says this follows "once false-chain decoys create real wrong answers". R3-5 classifies every held-out episode where the two gates disagree:
  - "EU right, H over-abstains" (H refuses a correct answer): 13–51 per method.
  - "EU right, H answers wrong": **at most 1**.
  - "H right": 0–9.
- So EU does not win by catching errors. H is inflated (≥ 0.97) on correct answers whenever the belief state still holds mass on discounted claims: provisional ×0.60, superseded conflicts, or echoes. EU, a concentration term, is not.
- That is a property of how `_claim_evidence_weight` builds alphas. It depends on the T2/T3 keyword flags that set the discounts.

**Fix:** S4. Reword the claim to what was measured, and re-measure it after S1–S3.

### T5 — The regression tests cannot fail on T1–T3 (LOW)

- `test_claim_sentence_forms_disjoint` (`tests/…:483`) checks that dev and held-out *templates* differ. It never checks that the *extractor* was not fitted to the held-out templates. T1 passes it.
- `test_newest_nonresolving_doc_not_trusted` (:391) builds its resolution doc from the dev cue "settled prior conflicting readings" and its conflicts from "Preliminary … provisional" / "tentative". It tests the word list on its own words.
- `test_recency_rule_not_generator_matched` (:309) perturbs dates only. After T2, dates no longer matter, so it passes trivially.
- Fix: S5.

### T6 — Smaller items (LOW)

- **a. Manifest hashes are not reproducible.** `_write_gz_records` (`run_benchmark.py:259–264`) hashes the `.gz` bytes, which include the gzip mtime. Reruns produce byte-identical JSONL with a different `sha256_gz`. Hash the uncompressed stream, or write with `gzip.GzipFile(mtime=0)`.
- **b. The budget sweep has three informative points.** B = 450 and B = 1200 are identical for all 12 methods (mean tokens ≤ 379). Say so, or add a point between 200 and 450 (e.g. 375).
- **c. Item count.** The `d0bd7b1` message says "Q1-Q6"; README and `ADVERSARIAL_AUDIT.md` say all of Q1–Q7.
- **d. Boilerplate doubled phrases.** Every boilerplate template repeats a phrase verbatim twice ("Weekly backlog rollover weekly backlog rollover …"). No current method is shown to exploit this, but it is a one-regex kind detector. Remove it.

---

## 4. Claims table

| Claim (v0.3.0 docs) | Location | Verdict | Evidence |
|---|---|---|---|
| Results generated from clean pre-registered `d0bd7b1`, thresholds frozen before held-out | README:83, manifest | ✅ Verified | R3-0 rerun; timestamps |
| 36,000 RAG + 720 audit trials reproduce | README | ✅ Verified | byte-identical decompressed archives |
| "Non-trivial contradiction resolution … detects general supersession cues" | README:54 | ❌ Refuted | T2: cue list contains held-out-only words; `cues_c` 100→25%, `res_prelim` 0–25%, auditor 0/4 |
| "Strictly disjoint Dev vs. Held-Out claim syntax … handled by a broadened rule-based clause extractor" | README:56 | ❌ Refuted as evidence of generalization | T1: 8 patterns written one-per-held-out form; removing them → 20.0% for all |
| Finding 4: "All 12 policies transfer within 0.5–3.9 pp … across disjoint claim syntax" | README:128 | ❌ Refuted | T1, R3-3; `val_c` 20.0% for all |
| "False-chain decoys … genuine confident errors" / non-degenerate selective prediction | README:55 | ⚠️ True as published, not robust | T3: decoys caught by "legacy/retired/historical"; rephrased → 83–90 wrong, 0–2.5% abstention |
| Finding 1: EU beats H on identical trajectories for all 9 iterative uncertainty policies | README:125 | ✅ Statistically real / ⚠️ mechanism misstated | T4: CIs exclude 0; gain is H over-abstaining, not EU catching errors |
| Finding 2: Pareto trade-off (c_q_no_cost ties #1 at B=200 with fewer tokens) | README:126 | ✅ Reproduces (same extractor caveat as everything: T1) | budget_sweep.json; T6b |
| Finding 3: cost-normalization and sheaf nulls | README:127 | ✅ Honest | contrasts in summary JSON |
| Table 3: `c_q_active` beats all baselines on contradiction resolution | README:142–143 | ⚠️ Cue-dependent | R3-4: under `cues_c`, all strategies resolve 0; `c_q_active` finds 2.47 < `tfidf_novelty` 3.37 |
| Table 3: `c_q_active` avoids Noisy-TV boilerplate (18.4% vs 32.9%) | README:142–143 | ✅ Reproduces (not re-probed this round) | auditor_benchmark.json identical |
| N4 fixed: no length / filler leak | README:57 | ✅ Verified | length AUROC 0.49–0.51 |
| Round-1/Round-2 numbers quoted verbatim | `ADVERSARIAL_AUDIT.md` | ✅ Verified | grep against `recommendations.md` |
| "Without title/length/filler/date-gap/threshold leakage" | README:210 | ⚠️ Incomplete | leakage moved into cue vocabulary and extractor patterns (T1–T3) |

---

## 5. Action plan (priority order, each with a regression test)

| # | Action | Files | Regression test |
|---|---|---|---|
| **S1** | **Hold the held-out split out of the code** (T1). <br>(a) Remove every extractor pattern and cue alternative that matches a held-out template but no dev template (Appendix A `only_heldout` finds them). <br>(b) Write extraction and cue logic *from dev only*. Then add a **third, sealed family** (link, value, contradiction, echo, resolution, false-chain, at least 4 forms each). Write it in a separate commit *before* any extractor change, and never edit code after looking at it. Report dev, held-out and sealed-family numbers side by side. <br>(c) If a general extractor is out of scope, publish the R3-3 result (20.0% for all methods) as the held-out number and drop the transfer claim. | `auditor.py:203–300`, `benchmark.py:160–340`, README:56,128 | `test_extractor_not_fitted_to_heldout`: for each `_STRUCTURED_PATTERNS` entry and each `_SUPERSESSION_RE` / `_PROVISIONAL_RE` alternative, fail if it matches a held-out template and no dev template |
| **S2** | **Replace document-level keyword flags** (T2, T3). Options, in order of preference: <br>(a) Decide supersession from structure, not vocabulary: a resolution doc must *refer to* the conflicting claims (same subject + predicate, a different value, explicit back-reference to earlier values), and recency is a soft prior from parsed dates. <br>(b) If keyword cues stay, build the cue lexicon from dev only (S1), apply it per sentence, not per document (so "supersedes the preliminary figures" is not self-vetoing), and let a superseding cue override a provisional one in the same sentence. <br>(c) Whatever is chosen, report `cues_c`, `res_prelim`, `falsechain_c` and `true_legacy` from Appendix A alongside the headline table | `auditor.py:33–51,562–564`, `rag_agent.py:438–470,743–800` | `test_resolution_survives_cue_rewording` (`cues_c` contradiction ≥ 50% of base for the best method); `test_resolver_naming_preliminary_still_resolves` (`res_prelim`); `test_true_evidence_mentioning_legacy_not_discounted` (`true_legacy` clean_multihop ≥ 95%) |
| **S3** | **Make the false chain hard for a different reason than vocabulary** (T3). The false chain should be distinguishable only by content: e.g. a root–bridge link contradicted by a dated, non-hedged link elsewhere, or a value that conflicts with a second independent measurement. Sample decoy wording from the same template pool as true evidence | `benchmark.py:324–339,1024–1070` | `test_false_chain_not_keyword_separable`: a bag-of-words logistic regression on dev (true hop vs false-chain docs) must score held-out AUROC ≤ 0.65 |
| **S4** | **Restate the EU-vs-H finding** (T4): report the disagreement breakdown (over-abstain / catch-error / H-right) next to the Δ, and say that EU wins by not over-abstaining when discounted claims remain in the belief state. Re-measure after S1–S3 | README:125, `LESSONS_LEARNED.md` §2.1, `analysis.py:202–229` | `test_eu_vs_h_breakdown_reported` (summary JSON contains the three counts) |
| **S5** | **Tests that can fail** (T5): add the S1–S3 tests. Rewrite `test_newest_nonresolving_doc_not_trusted` with cue words absent from both `_SUPERSESSION_RE` and the dev templates | `tests/` | the tests above |
| **S6** | **Small items** (T6): hash uncompressed JSONL or use `mtime=0`; note or fix the B = 450 = 1200 duplication; align the Q-item count; remove doubled boilerplate phrases | `run_benchmark.py:259–264`, README, `benchmark.py:234–239,285–290` | `test_manifest_hash_reproducible` (two runs give the same `sha256`) |
| **S7** | Keep the v0.3.0 process: dev stage → commit → held-out stage → data/docs commit. Add the sealed-family commit (S1b) *before* the dev stage | — | existing `test_manifest_references_prereg` |

**Expected effect:** after S1 and S2 every headline number will fall, probably a long way, until extraction and resolution actually generalize. That is the correct outcome: the current numbers measure how well hand-written patterns match the sentences they were written from.

---

## 6. Appendix A — reproduction script (`audit_repro_r3.py`)

Run from anywhere with the repo's virtualenv: `.venv/bin/python -I audit_repro_r3.py`. It reads `preregistration.json` and `results/` by absolute path (edit `PREREG` and `RES` at the top if your checkout is elsewhere), and never writes inside the repo. About 2 minutes with 24 processes.

```python
"""Round-3 harness: heldout runs under fresh (third-family) wordings, with frozen prereg thresholds."""
import re, sys, json
from collections import defaultdict
from multiprocessing import Pool
import numpy as np
from epistemic_curiosity_nlp import benchmark as bm, rag_agent as ra
from epistemic_curiosity_nlp.thresholds import load_preregistered_thresholds
PREREG = "/home/smduck/Documents/agy_sessions/epistemic-curiosity-nlp_calisota_1798678509_20261230/preregistration.json"
import pathlib
TH = load_preregistered_thresholds(pathlib.Path(PREREG))

ORIG = dict(
    LINK=bm.LINK_FORMS_HELDOUT, VAL=bm.VALUE_FORMS_HELDOUT,
    FAM={k: tuple(v) for k, v in bm.TEMPLATE_FAMILIES_HELDOUT.items()},
    FL=bm._FALSE_LINK_TEMPLATES_HELDOUT, FV=bm._FALSE_VAL_TEMPLATES_HELDOUT)

# --- Fresh family C: claim sentences (meaning-preserving, not in any extractor pattern list) ---
LINK_C = (
    "{root} is built on top of {bridge}.",
    "{bridge} underpins {root}.",
    "{root} sits on {bridge} for its core workloads.",
    "The {root} stack runs its jobs through {bridge}.",
)
VAL_C = (
    "{bridge} clocked a {pred} of {val}.",
    "A {pred} of {val} was logged for {bridge}.",
    "{bridge} came out at {val} on {pred}.",
    "Testing put the {pred} of {bridge} at {val}.",
)
# --- Fresh cue wording (same meaning, avoids every _PROVISIONAL_RE / _SUPERSESSION_RE token) ---
CONTRA_C = (
    "{claim} {date_clause} Early rough bench runs gave this {pred} number for {bridge} before the probes had been aligned, the racks had warmed up, and the reference instruments had been checked across the first test bay.",
    "{claim} {date_clause} A quick first look at {bridge} produced this {pred} number under rough lab settings, before the cables were swapped, timing skew was inspected, and the chamber was brought to standard conditions.",
    "{claim} {date_clause} Rough bring-up runs gave this {pred} number for {bridge} with makeshift harnesses, before drift compensation, shielding, and repeat checks were done in the main test chamber.",
    "{claim} {date_clause} An early spot check logged this {pred} output for {bridge} during informal bring-up, before the instruments were reset, nodes were cross-checked, and formal acceptance work began on reference hardware.",
)
ECHO_C = (
    "{claim} {date_clause} This digest simply copies the earlier rough {pred} number for {bridge} from old bring-up sheets; no new test was run and the figure still needs checking by the metrology team.",
    "{claim} {date_clause} This summary memo reprints an old rough {pred} number for {bridge} taken from early commissioning notes; nothing was re-measured and the value has not been checked since.",
    "{claim} {date_clause} This note copies the first rough {pred} number for {bridge} from early bench sheets without any new runs; the number was never checked and does not settle the earlier disagreement.",
    "{claim} {date_clause} This catalog entry carries over an old rough {pred} output for {bridge} from the first fixture logs without fresh runs; the figure was never validated by the lab.",
)
RES_C = (
    "{claim} {date_clause} A later fully calibrated campaign overturned the earlier numbers for {bridge} after technicians fixed probe impedance, removed thermal drift, inspected grounding rails, and confirmed repeatable {pred} behavior on reference suites.",
    "{claim} {date_clause} A careful follow-up pass on certified hardware showed the earlier clashing readings for {bridge} were wrong, after specialists swapped worn test leads, synced the clocks, balanced airflow, and confirmed consistent {pred} results.",
    "{claim} {date_clause} A full second round of testing on certified instruments invalidated the earlier {pred} numbers for {bridge}, after independent engineers checked linearity, stabilized airflow, and documented repeatable outputs on acceptance benches.",
    "{claim} {date_clause} A later audited evaluation threw out the earlier noisy numbers for {bridge} after test teams removed fixture bias, reset the probes, checked load symmetry, and established steady {pred} performance under standard profiles.",
)
FL_C = (
    "{claim} {date_clause} Old migration notes from 2023 mention {root} referencing {bridge} for {pred} compatibility tests in former staging rooms while field staff filed wiring diagrams, patch checklists, and standby cluster records.",
    "{claim} {date_clause} Earlier transition sketches show {root} paired with {bridge} during past {pred} sandbox experiments while engineers logged rack allocations, cooling checks, and staging inventory entries across former bays.",
)
FV_C = (
    "{claim} {date_clause} Staging bench records for {root} and {bridge} logged this {pred} figure during past sandbox evaluations while engineers tracked rack ventilation, chassis grounding, and cable routing across test rows.",
    "{claim} {date_clause} Old trial sheets linked to {root} and {bridge} captured this {pred} reading during earlier compatibility checks while staff audited probe logs, cooling margins, and bay checklists.",
)
# Realistic resolver that names what it replaces ("preliminary") -> trips _PROVISIONAL_RE
RES_NAMES_PRELIM = tuple(t.replace("{claim} {date_clause} ", "{claim} {date_clause} This supersedes the preliminary figures. ") for t in ORIG["FAM"]["resolution"])
# Innocent use of a provisional keyword in TRUE evidence docs
def legacy_tag(ts): return tuple(t.replace("{claim} {date_clause} ", "{claim} {date_clause} Crews also retired legacy cabling in the same hall. ") for t in ts)

def apply_mode(mode):
    bm.LINK_FORMS_HELDOUT = ORIG["LINK"]; bm.VALUE_FORMS_HELDOUT = ORIG["VAL"]
    fam = dict(ORIG["FAM"]); bm._FALSE_LINK_TEMPLATES_HELDOUT = ORIG["FL"]; bm._FALSE_VAL_TEMPLATES_HELDOUT = ORIG["FV"]
    for part in mode.split("+"):
        if part == "base": pass
        elif part == "link_c": bm.LINK_FORMS_HELDOUT = LINK_C
        elif part == "val_c": bm.VALUE_FORMS_HELDOUT = VAL_C
        elif part == "cues_c":  # contradiction/echo/resolution hedges & supersession reworded
            fam["contradiction"] = CONTRA_C; fam["non_resolving_echo"] = ECHO_C; fam["resolution"] = RES_C
        elif part == "res_prelim": fam["resolution"] = RES_NAMES_PRELIM
        elif part == "falsechain_c": bm._FALSE_LINK_TEMPLATES_HELDOUT = FL_C; bm._FALSE_VAL_TEMPLATES_HELDOUT = FV_C
        elif part == "true_legacy": fam["hop1"] = legacy_tag(fam["hop1"]); fam["hop2"] = legacy_tag(fam["hop2"])
        else: raise ValueError(part)
    bm.TEMPLATE_FAMILIES_HELDOUT.clear(); bm.TEMPLATE_FAMILIES_HELDOUT.update(fam)

def _job(a):
    regime, seed, methods, budget, mode = a
    apply_mode(mode)
    docs, qs = bm.generate_benchmark_instance(regime, seed, 4, template_split="heldout")
    idx = ra.HybridFisherRaoIndex(docs, seed=seed)
    out = []
    for m in methods:
        for q in qs:
            idx.reset_online_state()
            r = ra.run_rag_episode(m, docs, q, seed, max_steps=5, token_budget=budget, index=idx, thresholds=TH)
            out.append(dict(method=m, regime=regime, seed=seed, cal=r.calibrated_correct, abst=r.abstained,
                            wrong=r.wrong_answered, tok=r.total_tokens_read))
    return out

def run(mode, regimes=bm.REGIMES, methods=bm.METHODS, seeds=range(1000, 1030), budget=1200, procs=24):
    jobs = [(r, s, tuple(methods), budget, mode) for r in regimes for s in seeds]
    with Pool(procs) as p:
        return [x for part in p.map(_job, jobs) for x in part]

def summarize(rows):
    acc = defaultdict(list); ab = defaultdict(list); wr = defaultdict(list)
    for r in rows:
        acc[(r["method"], r["regime"])].append(r["cal"]); ab[(r["method"], r["regime"])].append(r["abst"]); wr[(r["method"], r["regime"])].append(r["wrong"])
    out = {}
    for (m, g), v in acc.items():
        out.setdefault(m, {})[g] = (round(100*np.mean(v),1), round(100*np.mean(ab[(m,g)]),1), int(np.sum(wr[(m,g)])))
    for m in out:
        allv = [r["cal"] for r in rows if r["method"] == m]
        out[m]["macro"] = round(100*np.mean(allv), 1)
    return out

# ============================ Round-3 experiments ============================
import gzip
from collections import Counter
from epistemic_curiosity_nlp import auditor as au
from epistemic_curiosity_nlp.auditor import ActiveCorpusExplorer
from epistemic_curiosity_nlp.thresholds import tune_single_threshold_on_dev, evaluate_posthoc_gate
RES = "/home/smduck/Documents/agy_sessions/epistemic-curiosity-nlp_calisota_1798678509_20261230/results/"
GATED = ["entropy_only_rag", "mind_uncertainty_rag", "logtoku_dirichlet_rag", "committee_disagreement_rag",
         "fisher_rao_retrieval_rag", "gehc_nlp_belief_shift", "c_q_no_cost", "c_q_hybrid_curiosity"]
EX = dict(root="Orion", bridge="Vexa", pred="latency", val="12 ms")

def only_heldout(rx):
    c = [sum(bool(rx.search(f.format(**EX).rstrip("."))) for f in forms) for forms in
         (bm.LINK_FORMS_DEV, bm.VALUE_FORMS_DEV, bm.LINK_FORMS_HELDOUT, bm.VALUE_FORMS_HELDOUT)]
    return c[0] == c[1] == 0 and (c[2] + c[3]) > 0

def r3_1_cue_provenance():
    print("R3-1  extractor patterns that match ONLY held-out claim forms:",
          sum(only_heldout(p[0]) for p in au._STRUCTURED_PATTERNS), "of", len(au._STRUCTURED_PATTERNS))
    D, H = bm.TEMPLATE_FAMILIES_DEV, bm.TEMPLATE_FAMILIES_HELDOUT
    for a in ["reconcil", "adjudicat", "definitive", "final\\s+acceptance", "cross-site\\s+verification", "multi-site\\s+replication"]:
        dv = sum(bool(re.search(a, t, re.I)) for t in D["resolution"]); hv = sum(bool(re.search(a, t, re.I)) for t in H["resolution"])
        print(f"      _SUPERSESSION_RE alt {a:28s} dev-resolution {dv}/4  heldout-resolution {hv}/4")
    for a in ["retired", "historical\\s+staging"]:
        hv = sum(bool(re.search(a, t, re.I)) for t in bm._FALSE_LINK_TEMPLATES_HELDOUT + bm._FALSE_VAL_TEMPLATES_HELDOUT)
        dv = sum(bool(re.search(a, t, re.I)) for t in bm._FALSE_LINK_TEMPLATES_DEV + bm._FALSE_VAL_TEMPLATES_DEV)
        print(f"      _PROVISIONAL_RE alt  {a:28s} dev-false-chain {dv}/4  heldout-false-chain {hv}/4")
    for split, F, FL, FV in [("dev", D, bm._FALSE_LINK_TEMPLATES_DEV, bm._FALSE_VAL_TEMPLATES_DEV),
                             ("heldout", H, bm._FALSE_LINK_TEMPLATES_HELDOUT, bm._FALSE_VAL_TEMPLATES_HELDOUT)]:
        f = lambda ts: f"{sum(bool(au._PROVISIONAL_RE.search(t)) for t in ts)}/{len(ts)}"
        print(f"      {split:8s} _PROVISIONAL_RE flags: contradiction+echo {f(F['contradiction']+F['non_resolving_echo'])}, "
              f"false-chain {f(FL+FV)}, true hop1+hop2 {f(F['hop1']+F['hop2'])}")

def _print_modes(res, regs=("clean_multihop", "lexical_decoy_trap", "contradiction_audit")):
    for mode, s in res.items():
        print(f"   -- {mode}")
        for m in GATED + ["fixed_topk_cosine"]:
            print(f"      {m:28s} macro={s[m]['macro']:5.1f}  " + "  ".join(
                f"{g[:7]}={s[m][g][0]:5.1f}(abst {s[m][g][1]:5.1f}, wrong {s[m][g][2]:3d})" for g in regs))

def r3_2_fresh_wording():
    print("\nR3-2  held-out seeds 1000-1029, frozen prereg thresholds, one template family swapped at a time")
    res = {mode: summarize(run(mode)) for mode in
           ["base", "link_c", "val_c", "cues_c", "res_prelim", "falsechain_c", "true_legacy"]}
    _print_modes(res)
    return res

def r3_3_devonly_extractor():
    print("\nR3-3  held-out with extractor patterns/cue alternatives that match only held-out templates removed")
    saved = (list(au._STRUCTURED_PATTERNS), au._SUPERSESSION_RE, au._PROVISIONAL_RE)
    au._STRUCTURED_PATTERNS[:] = [p for p in au._STRUCTURED_PATTERNS if not only_heldout(p[0])]
    au._SUPERSESSION_RE = re.compile(
        r"\b(?:supersed(?:e[sd]?|ing)|recalibrat(?:e[sd]?|ing|ion)|settl(?:e[sd]?|ing)\s+(?:prior|earlier|the\s+prior)|"
        r"replac(?:e[sd]?|ing)\s+(?:earlier|prior|previous)|correct(?:e[sd]?|ing|ion)\s+(?:earlier|prior|timing)|"
        r"re-measurement|erratum|retraction)\b", re.IGNORECASE)
    au._PROVISIONAL_RE = re.compile(
        r"\b(?:preliminary|provisional|unverified|uncalibrated|tentative|draft|unconfirmed|"
        r"echo(?:es|ed|ing)?|repeat(?:s|ed|ing)?\s+(?:an?\s+)?(?:earlier|older|initial|legacy)|"
        r"exploratory|first-pass|legacy)\b", re.IGNORECASE)
    s = summarize(run("base"))
    au._STRUCTURED_PATTERNS[:] = saved[0]; au._SUPERSESSION_RE, au._PROVISIONAL_RE = saved[1], saved[2]
    print("      " + ", ".join(f"{m}={s[m]['macro']}" for m in s))

def _aud_job(a):
    mode, seed = a
    apply_mode(mode)
    docs, _ = bm.generate_benchmark_instance("contradiction_audit", seed, 4, template_split="heldout")
    tot = sum(d.tokens for d in docs); out = {}
    for s in ("c_q_active", "tfidf_novelty", "random"):
        r = ActiveCorpusExplorer(docs, seed=seed).explore(token_budget=max(120, round(tot * 0.45)), strategy=s)
        out[s] = (r["contradictions_found"], r["contradictions_resolved"])
    r = ActiveCorpusExplorer(docs, seed=seed).explore(token_budget=tot + 10, strategy="sequential")
    out["FULL_READ"] = (r["contradictions_found"], r["contradictions_resolved"])
    return out

def r3_4_auditor():
    print("\nR3-4  ActiveCorpusExplorer on held-out contradiction_audit: mean (found, resolved) of 4")
    for mode in ["base", "cues_c", "res_prelim"]:
        with Pool(24) as p:
            rows = p.map(_aud_job, [(mode, s) for s in range(1000, 1030)])
        print(f"      {mode:11s} " + "  ".join(f"{k}=({np.mean([r[k][0] for r in rows]):.2f}, {np.mean([r[k][1] for r in rows]):.2f})" for k in rows[0]))

def r3_5_gate():
    load = lambda f: [json.loads(l) for l in gzip.open(RES + f, "rt")]
    dev, ho = load("runs_dev.jsonl.gz"), load("runs_heldout.jsonl.gz")
    print("\nR3-5  published archives: EU-minus-H (dev-tuned, same trajectories), seed-cluster bootstrap 95% CI; where they disagree")
    rng = np.random.default_rng(0)
    ok = lambda r, ab: ab if r["regime"] == "unanswerable_boundary" else ((not ab) and r["candidate_matches_gold"])
    for m in GATED:
        d = [r for r in dev if r["method"] == m]; h = [r for r in ho if r["method"] == m]
        th, _ = tune_single_threshold_on_dev(d, "final_total_entropy"); te, _ = tune_single_threshold_on_dev(d, "final_epistemic")
        per = defaultdict(list)
        for r in h: per[r["seed"]].append(r)
        seeds = sorted(per)
        diffs = np.array([evaluate_posthoc_gate(per[s], "final_epistemic", te) - evaluate_posthoc_gate(per[s], "final_total_entropy", th) for s in seeds])
        bs = [diffs[rng.integers(0, len(seeds), len(seeds))].mean() for _ in range(5000)]
        c = Counter()
        for r in h:
            nc = r["best_candidate"] is None
            aH = nc or r["final_total_entropy"] > th; aE = nc or r["final_epistemic"] > te
            if ok(r, aE) != ok(r, aH):
                c["EU right, H over-abstains" if ok(r, aE) and aH else ("EU right, H answers wrong" if ok(r, aE) else "H right")] += 1
        print(f"      {m:28s} {100*diffs.mean():+.2f} pp [{100*np.percentile(bs,2.5):+.2f}, {100*np.percentile(bs,97.5):+.2f}]  {dict(c)}")
    wr = defaultdict(Counter)
    for r in ho:
        if r["wrong_answered"]: wr[r["method"]][r["regime"]] += 1
    print("      held-out wrong answers by regime:")
    for m in GATED: print(f"        {m:28s} {dict(wr[m])}")

if __name__ == "__main__":
    import time; t0 = time.time()
    r3_1_cue_provenance()
    r3_2_fresh_wording()
    r3_3_devonly_extractor()
    r3_4_auditor()
    r3_5_gate()
    print(f"\n[done in {time.time()-t0:.0f}s]")
```

---

## 7. Appendix B — verbatim output of Appendix A (2026-12-31, code `d0bd7b1`, CPU, 24 processes)

**R3-0 (reproduction), run separately:**
- `run_benchmark.py --stage dev --results-dir <scratch> --prereg-path <scratch>/prereg.json` took 12 s. Every key of the regenerated prereg equals the committed `preregistration.json` except `created_utc` and `dev_tuning_archive_sha256` (gzip header). Decompressed `runs_dev_tuning` SHA-256 is `63c3abe3…` for both.
- `run_benchmark.py --stage heldout --results-dir <scratch>` took 143 s, from a clean clone at `d0bd7b1` (`dirty=False`). Decompressed `runs_dev` is `a3c46b44…` and `runs_heldout` is `bc97acf3…`, both identical to the published archives. `auditor_benchmark.json` is identical. `aggregated_summary.json` and `budget_sweep.json` differ only in `elapsed_s`, `*_utc` and `sha256_gz`.
- `pytest -q`: 39 passed.

**Appendix A output:**

```text
R3-1  extractor patterns that match ONLY held-out claim forms: 8 of 26
      _SUPERSESSION_RE alt reconcil                     dev-resolution 0/4  heldout-resolution 4/4
      _SUPERSESSION_RE alt adjudicat                    dev-resolution 0/4  heldout-resolution 1/4
      _SUPERSESSION_RE alt definitive                   dev-resolution 0/4  heldout-resolution 2/4
      _SUPERSESSION_RE alt final\s+acceptance           dev-resolution 0/4  heldout-resolution 2/4
      _SUPERSESSION_RE alt cross-site\s+verification    dev-resolution 0/4  heldout-resolution 1/4
      _SUPERSESSION_RE alt multi-site\s+replication     dev-resolution 0/4  heldout-resolution 1/4
      _PROVISIONAL_RE alt  retired                      dev-false-chain 0/4  heldout-false-chain 2/4
      _PROVISIONAL_RE alt  historical\s+staging         dev-false-chain 0/4  heldout-false-chain 2/4
      dev      _PROVISIONAL_RE flags: contradiction+echo 8/8, false-chain 4/4, true hop1+hop2 0/8
      heldout  _PROVISIONAL_RE flags: contradiction+echo 8/8, false-chain 4/4, true hop1+hop2 0/8

R3-2  held-out seeds 1000-1029, frozen prereg thresholds, one template family swapped at a time
   -- base
      entropy_only_rag             macro= 83.8  clean_m=100.0(abst   0.0, wrong   0)  lexical= 25.8(abst  64.2, wrong  12)  contrad= 98.3(abst   1.7, wrong   0)
      mind_uncertainty_rag         macro= 83.5  clean_m=100.0(abst   0.0, wrong   0)  lexical= 30.8(abst  65.0, wrong   5)  contrad= 86.7(abst   0.0, wrong  16)
      logtoku_dirichlet_rag        macro= 87.3  clean_m=100.0(abst   0.0, wrong   0)  lexical= 38.3(abst  54.2, wrong   9)  contrad=100.0(abst   0.0, wrong   0)
      committee_disagreement_rag   macro= 88.2  clean_m=100.0(abst   0.0, wrong   0)  lexical= 48.3(abst  39.2, wrong  15)  contrad=100.0(abst   0.0, wrong   0)
      fisher_rao_retrieval_rag     macro= 87.3  clean_m=100.0(abst   0.0, wrong   0)  lexical= 38.3(abst  54.2, wrong   9)  contrad=100.0(abst   0.0, wrong   0)
      gehc_nlp_belief_shift        macro= 70.7  clean_m=100.0(abst   0.0, wrong   0)  lexical= 18.3(abst  64.2, wrong  21)  contrad= 52.5(abst   0.0, wrong  57)
      c_q_no_cost                  macro= 77.2  clean_m= 99.2(abst   0.8, wrong   0)  lexical= 28.3(abst  38.3, wrong  40)  contrad= 74.2(abst   3.3, wrong  27)
      c_q_hybrid_curiosity         macro= 74.8  clean_m= 99.2(abst   0.8, wrong   0)  lexical= 22.5(abst  38.3, wrong  47)  contrad= 75.0(abst   0.8, wrong  29)
      fixed_topk_cosine            macro= 16.8  clean_m= 71.7(abst   6.7, wrong  26)  lexical=  0.0(abst 100.0, wrong   0)  contrad= 12.5(abst   0.0, wrong 105)
   -- link_c
      entropy_only_rag             macro= 40.7  clean_m= 50.0(abst  50.0, wrong   0)  lexical=  0.0(abst  65.0, wrong  42)  contrad=  0.0(abst 100.0, wrong   0)
      mind_uncertainty_rag         macro= 37.3  clean_m= 33.3(abst  66.7, wrong   0)  lexical=  0.0(abst  65.8, wrong  41)  contrad=  0.0(abst 100.0, wrong   0)
      logtoku_dirichlet_rag        macro= 20.0  clean_m=  0.0(abst 100.0, wrong   0)  lexical=  0.0(abst 100.0, wrong   0)  contrad=  0.0(abst 100.0, wrong   0)
      committee_disagreement_rag   macro= 20.0  clean_m=  0.0(abst 100.0, wrong   0)  lexical=  0.0(abst 100.0, wrong   0)  contrad=  0.0(abst 100.0, wrong   0)
      fisher_rao_retrieval_rag     macro= 20.0  clean_m=  0.0(abst 100.0, wrong   0)  lexical=  0.0(abst 100.0, wrong   0)  contrad=  0.0(abst 100.0, wrong   0)
      gehc_nlp_belief_shift        macro= 19.7  clean_m=  0.0(abst 100.0, wrong   0)  lexical=  0.0(abst 100.0, wrong   0)  contrad=  0.0(abst 100.0, wrong   0)
      c_q_no_cost                  macro= 20.0  clean_m=  0.0(abst 100.0, wrong   0)  lexical=  0.0(abst 100.0, wrong   0)  contrad=  0.0(abst 100.0, wrong   0)
      c_q_hybrid_curiosity         macro= 20.0  clean_m=  0.0(abst 100.0, wrong   0)  lexical=  0.0(abst 100.0, wrong   0)  contrad=  0.0(abst 100.0, wrong   0)
      fixed_topk_cosine            macro= 13.8  clean_m= 59.2(abst  25.0, wrong  19)  lexical=  0.0(abst 100.0, wrong   0)  contrad= 10.0(abst   2.5, wrong 105)
   -- val_c
      entropy_only_rag             macro= 20.0  clean_m=  0.0(abst 100.0, wrong   0)  lexical=  0.0(abst 100.0, wrong   0)  contrad=  0.0(abst 100.0, wrong   0)
      mind_uncertainty_rag         macro= 20.0  clean_m=  0.0(abst 100.0, wrong   0)  lexical=  0.0(abst 100.0, wrong   0)  contrad=  0.0(abst 100.0, wrong   0)
      logtoku_dirichlet_rag        macro= 20.0  clean_m=  0.0(abst 100.0, wrong   0)  lexical=  0.0(abst 100.0, wrong   0)  contrad=  0.0(abst 100.0, wrong   0)
      committee_disagreement_rag   macro= 20.0  clean_m=  0.0(abst 100.0, wrong   0)  lexical=  0.0(abst 100.0, wrong   0)  contrad=  0.0(abst 100.0, wrong   0)
      fisher_rao_retrieval_rag     macro= 20.0  clean_m=  0.0(abst 100.0, wrong   0)  lexical=  0.0(abst 100.0, wrong   0)  contrad=  0.0(abst 100.0, wrong   0)
      gehc_nlp_belief_shift        macro= 20.0  clean_m=  0.0(abst 100.0, wrong   0)  lexical=  0.0(abst 100.0, wrong   0)  contrad=  0.0(abst 100.0, wrong   0)
      c_q_no_cost                  macro= 20.0  clean_m=  0.0(abst 100.0, wrong   0)  lexical=  0.0(abst 100.0, wrong   0)  contrad=  0.0(abst 100.0, wrong   0)
      c_q_hybrid_curiosity         macro= 20.0  clean_m=  0.0(abst 100.0, wrong   0)  lexical=  0.0(abst 100.0, wrong   0)  contrad=  0.0(abst 100.0, wrong   0)
      fixed_topk_cosine            macro= 20.0  clean_m=  0.0(abst 100.0, wrong   0)  lexical=  0.0(abst 100.0, wrong   0)  contrad=  0.0(abst 100.0, wrong   0)
   -- cues_c
      entropy_only_rag             macro= 69.2  clean_m=100.0(abst   0.0, wrong   0)  lexical= 25.8(abst  64.2, wrong  12)  contrad= 25.0(abst  25.0, wrong  60)
      mind_uncertainty_rag         macro= 71.2  clean_m=100.0(abst   0.0, wrong   0)  lexical= 30.8(abst  65.0, wrong   5)  contrad= 25.0(abst  25.0, wrong  60)
      logtoku_dirichlet_rag        macro= 72.3  clean_m=100.0(abst   0.0, wrong   0)  lexical= 38.3(abst  54.2, wrong   9)  contrad= 25.0(abst   0.0, wrong  90)
      committee_disagreement_rag   macro= 73.3  clean_m=100.0(abst   0.0, wrong   0)  lexical= 48.3(abst  39.2, wrong  15)  contrad= 25.8(abst   0.0, wrong  89)
      fisher_rao_retrieval_rag     macro= 72.5  clean_m=100.0(abst   0.0, wrong   0)  lexical= 38.3(abst  54.2, wrong   9)  contrad= 25.8(abst   0.0, wrong  89)
      gehc_nlp_belief_shift        macro= 65.2  clean_m=100.0(abst   0.0, wrong   0)  lexical= 18.3(abst  64.2, wrong  21)  contrad= 25.0(abst   0.0, wrong  90)
      c_q_no_cost                  macro= 67.3  clean_m= 99.2(abst   0.8, wrong   0)  lexical= 28.3(abst  38.3, wrong  40)  contrad= 25.0(abst   0.0, wrong  90)
      c_q_hybrid_curiosity         macro= 64.8  clean_m= 99.2(abst   0.8, wrong   0)  lexical= 22.5(abst  38.3, wrong  47)  contrad= 25.0(abst   0.0, wrong  90)
      fixed_topk_cosine            macro= 14.5  clean_m= 71.7(abst   6.7, wrong  26)  lexical=  0.0(abst 100.0, wrong   0)  contrad=  0.8(abst   0.0, wrong 119)
   -- res_prelim
      entropy_only_rag             macro= 64.2  clean_m=100.0(abst   0.0, wrong   0)  lexical= 25.8(abst  64.2, wrong  12)  contrad=  0.0(abst  52.5, wrong  57)
      mind_uncertainty_rag         macro= 66.2  clean_m=100.0(abst   0.0, wrong   0)  lexical= 30.8(abst  65.0, wrong   5)  contrad=  0.0(abst  51.7, wrong  58)
      logtoku_dirichlet_rag        macro= 72.3  clean_m=100.0(abst   0.0, wrong   0)  lexical= 38.3(abst  54.2, wrong   9)  contrad= 25.0(abst  25.8, wrong  59)
      committee_disagreement_rag   macro= 70.7  clean_m=100.0(abst   0.0, wrong   0)  lexical= 48.3(abst  39.2, wrong  15)  contrad= 12.5(abst  38.3, wrong  59)
      fisher_rao_retrieval_rag     macro= 72.3  clean_m=100.0(abst   0.0, wrong   0)  lexical= 38.3(abst  54.2, wrong   9)  contrad= 25.0(abst  25.8, wrong  59)
      gehc_nlp_belief_shift        macro= 65.2  clean_m=100.0(abst   0.0, wrong   0)  lexical= 18.3(abst  64.2, wrong  21)  contrad= 25.0(abst  19.2, wrong  67)
      c_q_no_cost                  macro= 67.3  clean_m= 99.2(abst   0.8, wrong   0)  lexical= 28.3(abst  38.3, wrong  40)  contrad= 25.0(abst  24.2, wrong  61)
      c_q_hybrid_curiosity         macro= 64.8  clean_m= 99.2(abst   0.8, wrong   0)  lexical= 22.5(abst  38.3, wrong  47)  contrad= 25.0(abst  21.7, wrong  64)
      fixed_topk_cosine            macro= 15.3  clean_m= 71.7(abst   6.7, wrong  26)  lexical=  0.0(abst 100.0, wrong   0)  contrad=  5.0(abst   0.0, wrong 114)
   -- falsechain_c
      entropy_only_rag             macro= 82.3  clean_m=100.0(abst   0.0, wrong   0)  lexical= 18.3(abst  20.8, wrong  73)  contrad= 98.3(abst   1.7, wrong   0)
      mind_uncertainty_rag         macro= 81.5  clean_m=100.0(abst   0.0, wrong   0)  lexical= 20.8(abst  22.5, wrong  68)  contrad= 86.7(abst   0.0, wrong  16)
      logtoku_dirichlet_rag        macro= 84.7  clean_m=100.0(abst   0.0, wrong   0)  lexical= 25.0(abst   0.0, wrong  90)  contrad=100.0(abst   0.0, wrong   0)
      committee_disagreement_rag   macro= 84.2  clean_m=100.0(abst   0.0, wrong   0)  lexical= 28.3(abst   2.5, wrong  83)  contrad=100.0(abst   0.0, wrong   0)
      fisher_rao_retrieval_rag     macro= 84.8  clean_m=100.0(abst   0.0, wrong   0)  lexical= 25.8(abst   0.0, wrong  89)  contrad=100.0(abst   0.0, wrong   0)
      gehc_nlp_belief_shift        macro= 70.5  clean_m=100.0(abst   0.0, wrong   0)  lexical= 17.5(abst  63.3, wrong  23)  contrad= 52.5(abst   0.0, wrong  57)
      c_q_no_cost                  macro= 77.3  clean_m= 99.2(abst   0.8, wrong   0)  lexical= 29.2(abst  37.5, wrong  40)  contrad= 74.2(abst   3.3, wrong  27)
      c_q_hybrid_curiosity         macro= 75.0  clean_m= 99.2(abst   0.8, wrong   0)  lexical= 23.3(abst  40.0, wrong  44)  contrad= 75.0(abst   0.8, wrong  29)
      fixed_topk_cosine            macro= 16.8  clean_m= 71.7(abst   6.7, wrong  26)  lexical=  0.0(abst 100.0, wrong   0)  contrad= 12.5(abst   0.0, wrong 105)
   -- true_legacy
      entropy_only_rag             macro= 61.5  clean_m= 31.7(abst  68.3, wrong   0)  lexical=  9.2(abst  76.7, wrong  17)  contrad= 92.5(abst   7.5, wrong   0)
      mind_uncertainty_rag         macro= 59.3  clean_m= 30.0(abst  70.0, wrong   0)  lexical=  9.2(abst  86.7, wrong   5)  contrad= 85.8(abst   0.0, wrong  17)
      logtoku_dirichlet_rag        macro= 75.7  clean_m= 82.5(abst  17.5, wrong   0)  lexical= 20.0(abst  73.3, wrong   8)  contrad=100.0(abst   0.0, wrong   0)
      committee_disagreement_rag   macro= 73.7  clean_m= 88.3(abst  11.7, wrong   0)  lexical= 15.0(abst  67.5, wrong  21)  contrad=100.0(abst   0.0, wrong   0)
      fisher_rao_retrieval_rag     macro= 75.7  clean_m= 82.5(abst  17.5, wrong   0)  lexical= 20.0(abst  73.3, wrong   8)  contrad=100.0(abst   0.0, wrong   0)
      gehc_nlp_belief_shift        macro= 64.2  clean_m=100.0(abst   0.0, wrong   0)  lexical= 11.7(abst  75.8, wrong  15)  contrad= 53.3(abst   0.0, wrong  56)
      c_q_no_cost                  macro= 68.0  clean_m= 98.3(abst   1.7, wrong   0)  lexical= 18.3(abst  53.3, wrong  34)  contrad= 72.5(abst   2.5, wrong  30)
      c_q_hybrid_curiosity         macro= 63.0  clean_m= 95.8(abst   4.2, wrong   0)  lexical=  6.7(abst  60.0, wrong  40)  contrad= 71.7(abst   1.7, wrong  32)
      fixed_topk_cosine            macro= 17.0  clean_m= 71.7(abst   4.2, wrong  29)  lexical=  0.0(abst 100.0, wrong   0)  contrad= 13.3(abst   0.0, wrong 104)

R3-3  held-out with extractor patterns/cue alternatives that match only held-out templates removed
      fixed_topk_cosine=20.0, iterative_bm25_naive=20.0, shortest_first_rag=20.0, entropy_only_rag=20.0, mind_uncertainty_rag=20.0, logtoku_dirichlet_rag=20.0, committee_disagreement_rag=20.0, committee_plus_sheaf=20.0, fisher_rao_retrieval_rag=20.0, gehc_nlp_belief_shift=20.0, c_q_no_cost=20.0, c_q_hybrid_curiosity=20.0

R3-4  ActiveCorpusExplorer on held-out contradiction_audit: mean (found, resolved) of 4
      base        c_q_active=(3.77, 3.73)  tfidf_novelty=(3.47, 3.20)  random=(1.73, 1.03)  FULL_READ=(4.00, 4.00)
      cues_c      c_q_active=(2.47, 0.00)  tfidf_novelty=(3.37, 0.00)  random=(1.77, 0.00)  FULL_READ=(4.00, 0.00)
      res_prelim  c_q_active=(2.73, 0.00)  tfidf_novelty=(2.97, 0.00)  random=(1.73, 0.00)  FULL_READ=(4.00, 0.00)

R3-5  published archives: EU-minus-H (dev-tuned, same trajectories), seed-cluster bootstrap 95% CI; where they disagree
      entropy_only_rag             +3.50 pp [+2.33, +4.67]  {'EU right, H over-abstains': 20, 'EU right, H answers wrong': 1}
      mind_uncertainty_rag         +2.17 pp [+1.17, +3.17]  {'EU right, H over-abstains': 13}
      logtoku_dirichlet_rag        +3.50 pp [+2.33, +4.67]  {'EU right, H over-abstains': 20, 'EU right, H answers wrong': 1}
      committee_disagreement_rag   +5.50 pp [+3.33, +7.67]  {'H right': 6, 'EU right, H over-abstains': 39}
      fisher_rao_retrieval_rag     +3.50 pp [+2.33, +4.67]  {'EU right, H over-abstains': 20, 'EU right, H answers wrong': 1}
      gehc_nlp_belief_shift        +6.83 pp [+5.50, +8.17]  {'EU right, H over-abstains': 42, 'H right': 1}
      c_q_no_cost                  +8.00 pp [+5.83, +10.17]  {'EU right, H over-abstains': 51, 'H right': 3}
      c_q_hybrid_curiosity         +5.50 pp [+3.83, +7.17]  {'H right': 9, 'EU right, H over-abstains': 42}
      held-out wrong answers by regime:
        entropy_only_rag             {'lexical_decoy_trap': 12, 'unanswerable_boundary': 1}
        mind_uncertainty_rag         {'lexical_decoy_trap': 5, 'contradiction_audit': 16}
        logtoku_dirichlet_rag        {'boilerplate_noisy_tv': 2, 'lexical_decoy_trap': 9}
        committee_disagreement_rag   {'lexical_decoy_trap': 15, 'unanswerable_boundary': 2}
        fisher_rao_retrieval_rag     {'boilerplate_noisy_tv': 2, 'lexical_decoy_trap': 9}
        gehc_nlp_belief_shift        {'boilerplate_noisy_tv': 11, 'lexical_decoy_trap': 21, 'contradiction_audit': 57, 'unanswerable_boundary': 1}
        c_q_no_cost                  {'boilerplate_noisy_tv': 8, 'lexical_decoy_trap': 40, 'contradiction_audit': 27}
        c_q_hybrid_curiosity         {'boilerplate_noisy_tv': 8, 'lexical_decoy_trap': 47, 'contradiction_audit': 29}

[done in 111s]
```

---

## 8. Cumulative scorecard

| Round | Repo / commit | Critical | High | Medium | Low | Verified-OK highlights |
|---|---|---|---|---|---|---|
| Pre-release (`ADVERSARIAL_AUDIT.md`) | rc1 `973a713` → `23bccab` | 4 | 5 | 4 | 1 | — (self-reported; C2 and C4 found **not effective** in Round 1) |
| Round 1 ([`recommendations.md`](recommendations.md)) | `f7e3602` / v0.1.0 | 3 | 3 | 5 | 2 | exact reproducibility; held-out seeds; seed-level stats; auditor noise avoidance |
| Round 2 ([`recommendations2.md`](recommendations2.md)) | `3e267ca` + `9b39b3a` / v0.2.0 | 2 | 1 | 2 | 1 | exact reproduction; C1, H1, H3, M1–M5, L1–L2 fixed; token-efficiency trade-off; honest nulls |
| **Round 3 (this file)** | `d0bd7b1` + `8501657` / v0.3.0 | **2** | **1** | **1** | **2** | exact two-stage reproduction; verifiable pre-registration timing; one dev-tuned threshold rule; N4, N5, N6 fixed; EU > H statistically real |

**Round-2 → Round-3 carry-over:**
- Fixed: N4, N5, N6, and the N2 process (Q2, Q6, Q7).
- N1 was replaced by a new generator-matched mechanism, a cue vocabulary instead of a date gap (T2).
- N3 is not fixed: the split is disjoint in the templates but was read while writing the extractor (T1).
- **Recurring pattern across three rounds:** each fix moved the shortcut rather than removing it (title stem → date gap → cue words; shared claim syntax → extractor patterns fitted to the held-out syntax). The structural remedy is S1b: a sealed family committed before any code change, and code that is never edited after reading it.
