# Adversarial Audit — Round 4 (`epistemic-curiosity-nlp` v0.4.0)

**Audited commits:**
- `746bde3` adds the third ("sealed") template family, the new false-chain generator, resolution back-references and de-duplicated boilerplate (`benchmark.py` only).
- `4b57f46` is the pre-registered code + `preregistration.json` commit. `results/manifest.json` records it with `git_dirty = false`.
- `4ea7c0b` is HEAD and tag `v0.4.0`. It contains the results, diagrams and docs.
- `src/`, `tests/` and `experiments/` are identical between `4b57f46` and `4ea7c0b`.

**Date:** 2026-12-31
**Auditor:** Claude (same auditor as Rounds 1–3: [`recommendations.md`](recommendations.md), [`recommendations2.md`](recommendations2.md), [`recommendations3.md`](recommendations3.md))

**Scope:**
- Every Round-3 finding (T1–T6) and action item (S1–S7) was re-checked against v0.4.0.
- The v0.4.0 replacement mechanisms were searched for new shortcuts: the "syntax-agnostic" extractor, structural back-reference resolution, date-ordered false chains, and the sealed family.
- The claims in the README, `ADVERSARIAL_AUDIT.md` and `LESSONS_LEARNED.md` were checked. The same claims went out in the public v0.4.0 release notes.

**Method:**
- Static reading of the code and of the template text of all three splits.
- A full rerun of both stages (`--stage dev`, then `--stage heldout`) from a clean clone at `4b57f46`, into a scratch directory.
- In-process experiments R4-1 to R4-7, all with the frozen pre-registered thresholds. No repo file was modified.
- **New this round: a wording family held back by the auditor (R4-7).** Its sentences are not in this file or in the repo. Only its SHA-256 is published (§7), so the result can be verified later without the wording becoming a target. The reason is in §3, U1: the Round-3 probe wording was copied into the v0.4.0 code.
- The public reproduction script is in Appendix A and its verbatim output is in Appendix B. It takes 2 minutes with 24 processes.

---

## 0. Instructions for the implementing agent (e.g. Gemini)

This file is self-contained: you don't need any earlier conversation to act on it.

1. **Do not hand-edit anything under `results/`.** Keep the three-commit process: generator commit, then code + pre-registration commit, then clean run, then data/docs commit. It works and is verified (§1a, R4-0).
2. **Run Appendix A first, from the repo root**, and confirm your output matches Appendix B. Keep the script outside the repo. R4-7 prints `skipped` for you: that is expected.
3. **Do not ask for, guess at or reconstruct the R4-7 wordings, and do not add verbs, nouns or phrases to any list to cover them.** The R4-7 numbers will be re-measured by the auditor on the next version. If they improve only because a word list grew, the fix will be reported as the same defect again.
4. **Stop using word lists to decide *direction* or *status*.** Round 3 §0.4 said: "If a fix works only because a word list now contains … 'underpins', it is the same defect again." v0.4.0 added `underpins` to `_ACTIVE_PROVIDER_VERB_RE`, and the regression test asserts the Round-3 probe sentence "VexaCore34 underpins OrionNet12." (§3, U1). Any list that decides which entity depends on which, or which document is a copy, must be built from dev text only. It must be checked by a test that introspects *every* compiled regex in `auditor.py` and `rag_agent.py` (V6).
5. **A structural cue that the generator plants in 100% of one document type and 0% of the others is a label, not a structure.** This is the core issue this round (U2, U3). Vary every cue the agent relies on independently of the ground truth: sometimes present on the wrong document, sometimes absent on the right one.
6. **Report what your probes actually ran.** README Table 3 reports `cues_c` = 100%. The published `cues_c` probe, rerun unchanged, gives 50.8% (U2). If a probe is modified, give it a new name and commit its script.
7. **If the fixes below are out of scope, narrow the claims instead.** Stating that held-out and sealed results depend on hand-listed direction verbs and on generator-planted back-references is an acceptable outcome. Claiming transfer to unseen wording is not.

---

## 1. Status table

### 1a. Round-3 findings re-checked

| R3 ID | Severity | Round-3 finding | v0.4.0 status | Evidence |
|---|---|---|---|---|
| **T1** | CRITICAL | Held-out split used to write the extractor | ⚠️ **Moved, not removed** (see **U1**) | All 8 held-out-only `_STRUCTURED_PATTERNS` were deleted, and no remaining pattern matches held-out or sealed only (verified). Plain, unseen value sentences are now extracted (7/7 metrics), and so are link sentences with the root as subject. But link *direction* is decided by `_ACTIVE_PROVIDER_VERB_RE`: 3 of its verbs occur only in held-out or sealed text, and 1 ("underpins") occurs only in the Round-3 probe. The `Inside …` locative rule matches only a held-out form. Restrict both lists to dev words and fisher_rao falls from 93.7% to **72.7%** (held-out) and from 93.0% to **74.5%** (sealed) |
| **T2** | CRITICAL | Contradiction resolution is a phrase list | ⚠️ **Replaced by a generator-planted structural label** (see **U2**) | The held-out-only cue words are gone and the document-level "preliminary" veto is gone: `res_prelim` holds at 100% (reproduced). But resolution now rests on `referenced_values`, and **every** resolver template contains `{val_c1} and {val_c2}` while **no** other template contains any other value. Remove the back-reference, or add one to a conflicting report, and contradiction accuracy falls from 100% to **50%**. Remove it and use a fresh copy-echo wording, and it falls to **25.8% with 89 wrong answers**, the same as Round 3's `cues_c` failure |
| **T3** | HIGH | False chains caught by one keyword | ⚠️ **Keyword removed; replaced by a planted date order** (see **U3**) | The decoys now reuse the true-evidence templates, and bag-of-words AUROC is 0.553 / 0.543 (the test passes). But the false link is dated before the true link in **270/270** cases. The agent rule "the newest competing link wins" (`rag_agent.py:506–523,823`) applies although the question never asks for the latest. Swap the two date clauses and fisher_rao's lexical-decoy wrong answers rise from **16 to 73** (held-out) and **12 to 75** (sealed) |
| **T4** | MEDIUM | EU > H misattributed | ✅ **Fixed** (see **U5** for one missing qualifier) | The breakdown is now reported and correct: on the top 2-doc/step methods, EU wins because H *answers* 60–69 questions that EU abstains on, with 0 H over-abstentions. All 60–69 are `unanswerable_boundary` questions, and every "H right, EU wrong" case is a `lexical_decoy_trap` over-abstention. The README does not say this |
| **T5** | LOW | Tests cannot fail on T1–T3 | ⚠️ **Partly fixed** (see **U6**) | 5 new tests, 44/44 passing. But `test_extractor_not_fitted_to_heldout` checks only `_STRUCTURED_PATTERNS`, `_SUPERSESSION_RE` and `_PROVISIONAL_RE`, not the direction lists, and it hard-codes the Round-3 probe sentence. The `cues_c` test adds the back-referenced values back into the reworded resolver |
| **T6** | LOW | gzip hash, duplicate budget, counts, doubled boilerplate | ✅ **Fixed** | `mtime=0`: a rerun gives byte-identical `.jsonl.gz` files (same SHA-256) and an identical `preregistration.json` apart from `created_utc`. Budgets {180, 260, 350, 1200} are distinct |
| **S7** | process | dev → commit → held-out → data/docs commit | ✅ Kept | Pre-registration `created_utc` 03:56:31Z, then code commit `4b57f46` 03:56:43Z, then data commit `4ea7c0b` 04:03:15Z. `src/ tests/ experiments/` are identical between the last two |

### 1b. New findings (Round 4)

| ID | Severity | Finding | Evidence | Status |
|---|---|---|---|---|
| **U1** | CRITICAL | **Held-out, sealed and Round-3 probe text were read while writing the extractor**, now in the link-direction lists rather than the patterns. `_ACTIVE_PROVIDER_VERB_RE` contains "serves" and "provides" (held-out only), "supplies" (sealed only) and "underpins" (Round-3 probe only). `_LOCATIVE_PREFIX_RE` exists for the held-out form "Inside X, Y provides …". Dev-words-only ablation: 93.7 → **72.7%** (held-out) and 93.0 → **74.5%** (sealed), with clean multi-hop 100% → 74.2 / 72.5%. The sealed family is therefore not sealed: its text was visible when the extractor was written 5 minutes later. On the auditor-held wording (R4-7), a link sentence with the bridge as subject and an unlisted verb is read **backwards**: fisher_rao **56.3% / 57.7%**, clean multi-hop **39.2% / 51.7%**. A value sentence that contains a second quantity ("At 50% load, …") yields no claim: fisher_rao **62.2% / 64.7%** | R4-1, R4-2, R4-7, `auditor.py:494–507`, `tests/…:712` | Open |
| **U2** | CRITICAL | **Contradiction resolution keys on a feature the generator plants only in resolvers.** Rule 2 of `_superseding_claims` says a claim wins if its document mentions a rival value. All 12/12 resolver templates carry `{val_c1} and {val_c2}`; 0/24 contradiction and echo templates carry any other value. Each probe below changes one sentence, with dates and everything else unchanged. Resolver states the new value without quoting the old ones: contradiction accuracy 100 → **50.8% / 50.0%** (logtoku sealed **25%**), auditor full read **4/4 → 0/4** (held-out) and **1/4** (sealed). The later conflicting report adds "An earlier bench run had shown X.": **50.8% / 50.0%**, 59–60 wrong, auditor **0/4** and **1/4**. The copy-echo mentions the rival reading: **75.8% / 75.0%**. Resolver without quotes plus an auditor-held echo wording: **25.8%, 89 wrong** (held-out). README Table 3's `cues_c` = 100% does not reproduce with the published probe: **50.8%** | R4-1, R4-3, R4-4, R4-7, `auditor.py:909–970`, `benchmark.py:294–297,345–348,400–403` | Open |
| **U3** | HIGH | **False chains are separable by a planted date order, and the agent uses it.** The false link is older than the true link in 270/270 generated cases (`benchmark.py:880–891`). `_compute_belief_state` keeps only the newest competing link, discounts the older bridge's value to ×0.12, and does so for a question ("What is the {pred} of the subsystem used by X?") that does not ask for the latest. Swap only the two date clauses: lexical-decoy accuracy 69.2 → **33.3%**, wrong answers 16 → **73** (held-out); 65.8 → **27.5%**, 12 → **75** (sealed). This is Round-2 N1 (a generator-matched date rule) in a new place | R4-3 `fc_flip`, `rag_agent.py:500–528,823` | Open |
| **U4** | MEDIUM | **The headline ranking rests on one or two template slots.** fisher_rao and logtoku are identical on 4 of 5 regimes. The whole +5.0 pp (held-out) and +10.0 pp (sealed) gap is `contradiction_audit`, and within it one slot of four (held-out) or two (sealed), failing for logtoku on **30/30 seeds** each. Cause: in those slots the copy-echo wording is not matched by the dev-only `_PROVISIONAL_RE` (it flags 4/4 dev, 2/4 held-out and 1/4 sealed echo templates). logtoku then stops after 2 steps and answers the echo's value; fisher_rao reads 5 steps and reaches the resolver. The slot is fixed by `(seed + q) % 4`, which also fixes the template, value form, date variant and echo presence together, so the 30 seeds replicate the same 4 configurations. Seed-bootstrap CIs therefore understate the uncertainty of every template-level claim | R4-5, `benchmark.py:651–674,761` | Open |
| **U5** | LOW | **Docs overstate v0.4.0**, in the README, `ADVERSARIAL_AUDIT.md`, `LESSONS_LEARNED.md` and the public release: "zero held-out-specific", "strictly DEV-derived", "100% vocabulary-free", "breaking the regex/word-list cycle permanently", `cues_c` 100%, "proving EU genuinely prevents wrong answers" (true, but only on unanswerable questions), and "fisher_rao … beating logtoku … under identical EU gating" (true, but it is one stopping-depth difference in one or two slots) | §4 | Open |
| **U6** | LOW | **Tests and dead code.** (a) `test_extractor_not_fitted_to_heldout` skips the helper regexes and asserts a Round-3 probe sentence. (b) The `cues_c` test re-inserts the back-referenced values, and its pass bar is ≥ 50% of baseline. (c) `test_false_chain_not_keyword_separable` is bag-of-words only, so it cannot see a pairwise date feature. (d) `_SPECULATIVE_CLAUSE_RE` contains 4 words absent from dev ("neither", "comparative", "discussing", "allude"); removing them changes nothing (scratch run, §7 notes), so delete them | `tests/…:687–769,771–841,844–871`, `auditor.py:494–498` | Open |

---

## 2. Executive summary

**What held up:**
- **Reproduction is exact, now including the hashes.** Rerunning both stages from a clean clone at `4b57f46` gives byte-identical `runs_dev`, `runs_heldout` and `runs_sealed` archives (same gzip SHA-256). The regenerated `preregistration.json` is identical apart from `created_utc`, and 44/44 tests pass. This is the best process state in four rounds.
- **The easy generalization is real.** Plain, unseen value sentences are extracted for all 7 metrics, and link sentences with the root as subject are read correctly. The Round-3 `res_prelim` and `true_legacy` failures are fixed (reproduced at 100%).
- **The EU-vs-H breakdown is now correct** and cleanly measured.

**What did not hold up.** v0.4.0 did not break the pattern, it moved it one layer down:

| Round | Shortcut found | Where the generator planted it | Where the agent read it |
|---|---|---|---|
| 1 | title stems, phrase lists | titles, cue phrases | extractor / auditor |
| 2 | 90-day date gap | resolver dates | `_RECENCY_SUPERSEDE_DAYS` |
| 3 | held-out claim forms, cue words, "legacy" | held-out templates | `_STRUCTURED_PATTERNS`, `_SUPERSESSION_RE`, `_PROVISIONAL_RE` |
| **4** | **direction verbs; back-reference; date order** | **held-out/sealed/probe verbs; resolver-only `{val_c1} and {val_c2}`; false link always older** | **`_ACTIVE_PROVIDER_VERB_RE`, `referenced_values` rule 2, `superseded_bridge_keys`** |

Two of the Round-4 mechanisms, resolution by back-reference and competing dated links, were suggested in Round 3's S2a and S3. The suggestion was to use them as *evidence*. v0.4.0 made each one a *perfect label*: present on 100% of the right documents and 0% of the wrong ones, and decisive in the agent. That part of the defect is in the generator, not only in the agent.

**Probe results** (fisher_rao_retrieval_rag, frozen thresholds; "held / sealed"):

| Probe (one change each) | Regime | Published | Probe | Wrong answers |
|---|---|---|---|---|
| Dev-words-only direction lists (R4-2) | macro | 93.7 / 93.0 | **72.7 / 74.5** | 17→42 / 13→28 |
| Auditor-held link wording (R4-7) | macro | 93.7 / 93.0 | **56.3 / 57.7** | 17→45 / 13→39 |
| Auditor-held value wording (R4-7) | macro | 93.7 / 93.0 | **62.2 / 64.7** | 17→79 / 13→81 |
| Resolver doesn't quote old values (R4-3) | contradiction | 100 / 100 | **50.8 / 50.0** | 0→59 / 0→60 |
| Later conflicting report quotes earlier value (R4-3) | contradiction | 100 / 100 | **50.8 / 50.0** | 0→59 / 0→60 |
| Copy-echo quotes rival value (R4-3) | contradiction | 100 / 100 | **75.8 / 75.0** | 0→29 / 0→30 |
| Resolver no quotes + auditor-held echo (R4-7) | contradiction | 100 / 100 | **25.8 / 50.0** | 0→89 / 0→60 |
| False-link / true-link dates swapped (R4-3) | lexical decoy | 69.2 / 65.8 | **33.3 / 27.5** | 16→73 / 12→75 |
| Published Round-3 `cues_c`, unchanged (R4-4) | contradiction | README: 100 | **50.8** | 0→59 |

**Bottom line:**
- The v0.4.0 numbers measure three things: whether a sentence uses a listed verb; whether the generator put the two old values into the resolver; and whether the false link was dated first.
- Each probe is one ordinary English edit, and each halves the relevant regime or worse.
- The held-out-to-sealed agreement (93.7 vs 93.0) does not show transfer. Both splits were in view when the lists were written, and both share the same planted labels.

---

## 3. Detailed findings

### U1 — The extractor was fitted again, one layer down (CRITICAL)

**Where:** `auditor.py:494–507` (`_SPECULATIVE_CLAUSE_RE`, `_LOCATIVE_PREFIX_RE`, `_ACTIVE_PROVIDER_VERB_RE`), used in `_extract_syntax_agnostic_claim` (`auditor.py:537–596`).

**What the code does:**
- A clause with exactly two CamelCase-or-digit entities, at most 14 words long and with no measurement, becomes a link claim.
- The default direction is "first entity uses second".
- The direction flips if a verb from `_ACTIVE_PROVIDER_VERB_RE` appears between the two entities, unless the clause starts with a locative ("Inside …") or contains a passive "by".

**Provenance (R4-1):**
- `serves` and `provides` occur only in held-out text: "{bridge} serves as the backbone for {root}", "Inside {root}, {bridge} provides the underlying subsystem".
- `supplies` occurs only in sealed text: "{bridge} supplies the compute substrate for {root}".
- `underpins` occurs in no template. It is in exactly one place: the Round-3 probe "{bridge} underpins {root}." in `recommendations3.md` Appendix A. That file's §0.4 named "underpins" as the example of what must not be added. `tests/…:712` asserts that this exact probe sentence now extracts correctly.
- `_LOCATIVE_PREFIX_RE` matches one link form in all three splits: the held-out "Inside …" form.
- Five more verbs ("acts", "underlies", "supports", "backs", "drives") occur nowhere. They are guesses at future wording, which is the same practice.

**Ablation (R4-2):** keep only the provider words that occur in dev text (`forms`, `powers`) and drop the held-out-only locative rule.

| fisher_rao | clean multi-hop | noisy TV | lexical decoy | contradiction | macro |
|---|---|---|---|---|---|
| held-out published | 100.0 | 99.2 | 69.2 | 100.0 | 93.7 |
| held-out, dev-word lists | **74.2** | **68.3** | **45.8** | **75.0** | **72.7** |
| sealed published | 100.0 | 99.2 | 65.8 | 100.0 | 93.0 |
| sealed, dev-word lists | **72.5** | **67.5** | **57.5** | **75.0** | **74.5** |

**The sealed family is not sealed.**
- `746bde3` (sealed templates) was committed at 21:51:52 and `4b57f46` (extractor) at 21:56:43 (both −06:00), by the same agent.
- The extractor contains a sealed-only verb.
- Commit order cannot seal text from the person who writes the code. Only keeping it away from them can (V1).

**Auditor-held wording (R4-7):**
- A balanced set was used: two root-subject link forms and two bridge-subject forms with unlisted verbs; two plain value forms and two value forms with a second quantity in the sentence.
- Links: every bridge-subject sentence is stored reversed (bridge uses root), so the chain breaks. Clean multi-hop falls to **39.2% / 51.7%** and macro to **56.3% / 57.7%**.
- Values: the plain forms extract 7/7 metrics (real progress). The forms with a second number extract 1/7, because `_extract_syntax_agnostic_claim` requires exactly one measurement. Macro falls to **62.2% / 64.7%**, with contradiction at 50% and 60 wrong.

**What a fix looks like:** see V1. In short:
- Don't decide direction from a verb list at all. Store the link undirected, and let the chain follow from the question entity. The question names the root, and value claims attach to the other entity, so direction is already implied by the query structure.
- When a sentence has several measurements, pick the one whose unit matches the metric's unit. Learn that metric-to-unit map from dev value sentences.

### U2 — Resolution keys on a value the generator plants only in resolvers (CRITICAL)

**Where:** `SheafConsistencyAuditor._superseding_claims` (`auditor.py:909–970`).
- Rule 2: a non-copy claim whose document mentions a rival value from the group wins outright, if the back-referencing claims agree.
- `referenced_values` is *every* other measurement with a matching unit anywhere in the document (`auditor.py:624–655`).
- Rules 3–4 (the "supersed…" cue, then newest-dated for "latest" questions) are fallbacks.

**Generator:**
- All 12 resolver templates (dev, held-out, sealed) contain "… the earlier {val_c1} and {val_c2} readings …".
- None of the 24 contradiction and copy-echo templates contains any value other than its own claim (R4-1).
- So "mentions another value" identifies the resolver with 100% precision and 100% recall, by construction.

**Probes (R4-3).** One sentence changes each time and the dates are untouched. Results for fisher_rao, held-out / sealed:
- **`res_noref`:** the resolver says "overturned the earlier readings", without the numbers. It still states the new value and is still dated latest. Result: 100 → **50.8 / 50.0%**. logtoku and entropy_only fall to **25.0%** on sealed. The auditor with a full corpus read resolves **0/4** (held-out) and **1/4** (sealed; the one left is the template that says "superseded").
- **`contra_ref`:** the later of the two conflicting reports ends with "An earlier bench run had shown {val_c1}." This is an ordinary thing for a lab note to say. Result: **50.8 / 50.0%**, 59–60 wrong. The conflicting report now back-references too, so rule 2's agreement check fails and the fallback picks by date. Auditor full read: **0/4** and **1/4**.
- **`echo_ref`:** the copy-echo adds "The same sheet also lists {rival} from a second bring-up run." Result: **75.8 / 75.0%**.
- **R4-7:** `res_noref` plus an auditor-held copy-echo wording gives **25.8% with 89 wrong** on held-out. That is the Round-3 `cues_c` failure (25%, 89–90 wrong) exactly.

**README Table 3 does not reproduce (R4-4).**
- The published Round-3 `cues_c` probe (Appendix A of `recommendations3.md`, copied verbatim into this Appendix A) gives fisher_rao **50.8%**, committee **50.8%**, logtoku **50.0%** and entropy_only **50.0%**.
- The README reports 100.0%, 98.3%, 75.0% and 100.0%.
- The repo's own `cues_c` test (`tests/…:800–811`) shows how the two differ. It builds a new resolver sentence "A later audited campaign overturned the earlier {brefs[0]} and {brefs[1]} numbers …". That re-inserts the back-referenced values: the one feature rule 2 uses and the Round-3 probe removed.
- The script behind Table 3 is not in the repo.

**What a fix looks like (V2):**
- Back-reference is legitimate *evidence* of supersession. It must not be decisive, and it must not be a label.
- Generator: have about half the resolvers omit the old values, and about half of the conflicting reports and echoes mention a rival value.
- Agent: weight back-reference together with the other signals. When no signal separates the claims, report the conflict and abstain.

### U3 — False chains: a planted date order, and a "newest link wins" rule (HIGH)

**Where:**
- Generator: `benchmark.py:880–891`. Two 2024 dates are sampled, **sorted**, and the earlier one goes to the false link.
- Agent: `rag_agent.py:500–528`. For a subject with several link targets, the strictly newest dated target is kept and the others are marked `superseded_bridge_keys`. Then at `rag_agent.py:823` their value claims get `r_boost = 0.12`.

**What's planted (R4-3):**
- The false link is dated before the true link in **270/270** generated cases (dev + held-out + sealed, 30 seeds each).
- The marginal date distributions are identical, so bag-of-words AUROC is ~0.55 and `test_false_chain_not_keyword_separable` passes.
- But the *pairwise* order is a perfect label.
- The `lexical_decoy_trap` question is "What is the {pred} of the subsystem used by X?", which does not ask for the latest. Two undated-relative, equally confident sources disagree, and the calibrated answer is to flag the conflict or abstain. The benchmark rewards picking the newer one, because the generator made the newer one true.

**Probe `fc_flip`:** swap the two date clauses and change nothing else.

| | lexical-decoy accuracy, held-out | wrong | lexical-decoy accuracy, sealed | wrong |
|---|---|---|---|---|
| fisher_rao published | 69.2 | 16 | 65.8 | 12 |
| fisher_rao `fc_flip` | **33.3** | **73** | **27.5** | **75** |
| committee_plus_sheaf `fc_flip` | 32.5 | 62 | 36.7 | 50 |

**What a fix looks like (V3).** Either:
- give the true chain independent content support, such as a second independent document confirming the root–bridge link, and draw the false link's date independently (newer in about half the cases); or
- score abstention as correct when two links conflict and nothing separates them.

### U4 — The #1 ranking is one stopping-depth difference in one or two slots (MEDIUM)

**Per-regime split (R4-5, published archives).** fisher_rao and logtoku have identical calibrated accuracy on clean multi-hop, noisy TV, lexical decoy and unanswerable, in both held-out and sealed. The full gap is in `contradiction_audit`:

| contradiction slot `(seed+q)%4` | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| held-out logtoku | 30 ok | 30 ok | **30 wrong** (2.0 steps) | 30 ok |
| held-out fisher_rao | 30 ok | 30 ok | 30 ok (5.0 steps) | 30 ok |
| sealed logtoku | **30 wrong** (2.0 steps) | 30 ok | **30 wrong** (2.0 steps) | 30 ok |
| sealed fisher_rao | 30 ok (5.0 steps) | 30 ok | 30 ok (5.0 steps) | 30 ok |

**Mechanism:**
- The failing slots are exactly the slots with a copy-echo whose wording `_PROVISIONAL_RE` does not match. It flags echo templates [1,1,1,1] on dev, [1,1,0,0] on held-out and [0,0,0,1] on sealed. The echo is present only in even slots.
- An unrecognized echo is the newest-dated, non-copy claim. logtoku reads the hop-1 document and the echo, sees no conflict, stops at low EU and answers the echo's stale value.
- fisher_rao keeps reading, reaches the back-referencing resolver and wins by rule 2.
- So the +5.0 / +10.0 pp lead is real in this benchmark. But it comes from a stopping-rule difference that matters only when the dev-only copy detector fails on unseen wording. It is not evidence that Fisher–Rao retrieval is better in general.
- Rotating the resolution, contradiction or hop-1 template family by one position does not move the failures (checked in scratch, not in Appendix A). They follow the echo and date slot, not those families.

**Design confound:**
- `form_idx = seed + q_idx` picks the hop-1, contradiction, resolution and echo templates and the value forms. `date_variant = (seed + q_idx) % 4` picks the resolver date mode (close / wide / coarse / undated). Echo presence is `(seed + q_idx) % 2`.
- With 4 queries per seed, every seed runs the same 4 combined configurations once. Template × date × echo are never crossed.
- The 30 seeds vary names and numbers but not these factors, so a seed bootstrap (e.g. EU − H `[+6.50, +8.17]`) measures name/number noise, not template or configuration uncertainty.

### U5 — Docs (LOW)

See §4. The public release notes repeat the README claims, so the corrections should go in the next release's notes too, not only in the files.

### U6 — Tests and dead code (LOW)

- `test_extractor_not_fitted_to_heldout` (`tests/…:687–769`):
  - It checks `_STRUCTURED_PATTERNS`, `_SUPERSESSION_RE` and `_PROVISIONAL_RE`, but not `_ACTIVE_PROVIDER_VERB_RE`, `_LOCATIVE_PREFIX_RE` or `_SPECULATIVE_CLAUSE_RE`. It would have failed on "serves", "provides", "supplies" and "Inside".
  - It asserts 4 Round-3 probe link sentences and 4 probe value sentences verbatim. That turns the probe into a training target.
- `test_resolution_survives_cue_rewording_and_res_prelim_and_true_legacy` (`tests/…:771–841`):
  - The `cues_c` part rewords only the resolver, and keeps its back-referenced values.
  - The pass bar is ≥ 50% of baseline, on 5 seeds, for logtoku only.
- `test_false_chain_not_keyword_separable` (`tests/…:844–871`) is bag-of-words only. Add a pairwise feature test (V3).
- `_SPECULATIVE_CLAUSE_RE` contains "neither", "comparative", "discussing" (sealed/held-out only) and "allude" (held-out only). Restricting it to dev words changed no number in 12 methods × 2 splits (scratch run). Delete the non-dev words anyway, so the provenance test (V6) can cover every regex.

---

## 4. Claims table

| Where | Claim | Status |
|---|---|---|
| README:52, `LESSONS_LEARNED.md`:17 | "breaking the regex/word-list cycle permanently" | ❌ The cycle continued in `_ACTIVE_PROVIDER_VERB_RE` (U1) |
| README:55 | "Syntax-agnostic claim extraction with zero held-out patterns … without adding a single per-template regex" | ⚠️ True for `_STRUCTURED_PATTERNS`. False for the direction lists, which carry 20 points (U1) |
| README:55, `LESSONS_LEARNED.md`:29 | "generalizing directly to … unseen Appendix-A `link_c` (93.3%) / `val_c` (92.7%)" | ⚠️ Reproduced, but `link_c` includes "underpins", which was added to the verb list after publication. An auditor-held link wording gives 56.3% (U1) |
| README:56, `auditor.py:940` | "vocabulary-free structural back-reference", "100% vocabulary-free" | ⚠️ Vocabulary-free, but a planted label. One ordinary sentence halves accuracy (U2) |
| README Table 3, `ADVERSARIAL_AUDIT.md`:17, `LESSONS_LEARNED.md`:29 | `cues_c` = 100.0% (fisher_rao), 98.3% (committee), 75.0% (logtoku), 100.0% (entropy_only) | ❌ The published probe gives 50.8 / 50.8 / 50.0 / 50.0% (U2, R4-4) |
| README:57 | false chains "distinguishable purely by per-query relative link recency" | ✅ Accurate, and it is the defect: the recency is planted 270/270 and read by the agent (U3) |
| README:54, `ADVERSARIAL_AUDIT.md`:8 | "Sealed 3rd family committed BEFORE any code changes" | ⚠️ True of commit order. The extractor contains a sealed-only verb (U1) |
| README Table 1 / release notes | fisher_rao #1 "beating logtoku … by +5.0 pp held-out / +10.0 pp sealed under identical Dirichlet EU gating" | ⚠️ True, but the whole gap is 1–2 contradiction slots × 30 seeds, from stopping depth (U4) |
| README:121 | "proving EU genuinely prevents wrong answers" | ⚠️ True only on `unanswerable_boundary` (60–69 cases). All H-right/EU-wrong cases are `lexical_decoy_trap` over-abstentions (U5) |
| README:84, `manifest.json` | clean pre-registered commit, `git_dirty = False`, byte-reproducible | ✅ Verified (R4-0) |
| README Table 1 | 4 distinct budgets | ✅ Verified |

---

## 5. Action plan (priority order, each with a regression test)

| # | Action | Files | Regression test |
|---|---|---|---|
| **V1** | **Stop deciding link direction from word lists, and hold a test family back from the implementer** (U1). <br>(a) Delete `_ACTIVE_PROVIDER_VERB_RE` and `_LOCATIVE_PREFIX_RE`. Store two-entity link claims as undirected edges (or both directions with 0.5 confidence), and let the chain follow from the question entity. <br>(b) For value clauses with several measurements, choose the one whose unit matches the metric's unit. Learn that metric-to-unit map from dev value sentences, not from a list. <br>(c) Rename the repo's "sealed" split to `heldout2`: it was visible to the implementer. <br>(d) The auditor or the user keeps a family outside the repo. Only its SHA-256 goes into `preregistration.json`, and it is evaluated after the code freeze. R4-7 is the first such family; its hash is in §7. | `auditor.py:494–596`, `rag_agent.py` link handling, `benchmark.py` split names | `test_link_direction_not_list_based`: bridge-subject sentences built from dev nouns plus verbs absent from every template must still yield a chain from root to value. `test_multi_quantity_value_clause`: "At 50% load, X …"-style clauses built from dev words must yield the metric value |
| **V2** | **Make back-reference evidence, not a label** (U2). <br>(a) Generator: about 50% of resolvers omit the old values; about 50% of conflicting reports and about 50% of echoes mention a rival value. Draw each independently of the ground truth and of the template slot. <br>(b) Agent: combine back-reference, recency and copy cues as weighted evidence. If nothing separates the candidates, report an unresolved witness and abstain. <br>(c) Publish the contradiction regime with answer / abstain / wrong counts. | `benchmark.py:647–790` (all splits), `auditor.py:909–970`, `rag_agent.py:585–620,765–830` | `test_backref_not_label`: in generated corpora, P(doc mentions rival value \| resolver) and P(… \| non-resolver) both in [0.3, 0.7]. `test_contra_ref_does_not_flip_answer`: adding "An earlier run had shown X." to a conflicting report must not change the answer to X |
| **V3** | **Decorrelate date from truth in false chains** (U3). Sample the false-link date independently (newer in about 50% of cases). Either give the true chain a second, independent corroborating document, or score abstention as correct when links conflict and nothing separates them. Drop "newest competing link wins" unless the question asks for the latest. | `benchmark.py:880–893,1109–1160`, `rag_agent.py:500–528,823` | `test_false_chain_pairwise_features`: a classifier on pairwise features (older-of-pair, length difference, template-index difference) trained on dev scores held-out AUROC ≤ 0.65. `test_fc_flip_invariance`: swapping the two dates changes lexical-decoy accuracy by ≤ 5 pp |
| **V4** | **Cross the generator factors and report per slot** (U4). Draw template index, value-form index, date variant and echo presence independently with `rng`. Report contradiction accuracy per factor level. Bootstrap over seeds *and* template slots. Restate the fisher_rao-vs-logtoku result with its mechanism (stopping depth when a copy-echo goes unrecognized). | `benchmark.py:651–674,761`, `analysis.py` | `test_generator_factors_crossed`: over 30 seeds × 4 queries, every (template, date-variant, echo) pair appears |
| **V5** | **Correct the docs and the release notes** (U5, §4). Remove "permanently", "zero held-out-specific" and "100% vocabulary-free". Fix Table 3 or commit the script that produced it under a new probe name. Add "all on `unanswerable_boundary`" to the EU-vs-H claim. Publish the R4-2 and R4-3 numbers next to the headline table. | README, `ADVERSARIAL_AUDIT.md`, `LESSONS_LEARNED.md`, next release notes | — |
| **V6** | **Tests that can fail** (U6). <br>(a) The provenance test must introspect every `re.Pattern` constant in `auditor.py` and `rag_agent.py` and fail on any alternative that matches held-out or sealed text but no dev text. <br>(b) Delete the Round-3 probe sentences from the tests. <br>(c) Rewrite the `cues_c` test to use the published probe unchanged, with bar ≥ 90% of baseline for the best method. <br>(d) Add the V1–V4 tests. | `tests/` | the tests above |
| **V7** | **Keep the process:** generator commit → code + pre-registration commit → clean run → data/docs commit, with deterministic hashes and frozen thresholds. Add the external family's SHA-256 to the pre-registration (V1d). | — | existing `test_manifest_references_prereg`, `test_manifest_hash_reproducible` |

**Expected effect:**
- After V1–V3, held-out numbers will fall until direction, resolution and false-chain handling work without planted labels.
- The honest intermediate result is already known:
  - 72.7 / 74.5% macro without the fitted verbs.
  - 50% on contradictions without planted back-references.
  - About 30% on lexical decoys with decorrelated dates.

---

## 6. Appendix A — reproduction script (`audit_repro_r4.py`)

Save outside the repo, then from the repo root run `.venv/bin/python -I /path/to/audit_repro_r4.py` (set `PROCS` to your core count). R4-7 runs only when `ECNLP_SEALED_R4` points at the auditor-held file.

```python
"""Round-4 adversarial audit reproduction for epistemic-curiosity-nlp v0.4.0 (code 4b57f46).

Run from the repo root, with this file saved OUTSIDE the repo:
    .venv/bin/python -I /path/to/audit_repro_r4.py
Optional: ECNLP_SEALED_R4=/path/to/sealed_r4.py runs R4-7 (auditor-held wordings; SHA-256 in §7).
Nothing in the repo is modified; all perturbations are in-process monkeypatches or copies of Document text.
"""
import gzip, importlib.util, json, os, pathlib, re, sys
from collections import Counter, defaultdict
from multiprocessing import Pool

import numpy as np

from epistemic_curiosity_nlp import auditor as au
from epistemic_curiosity_nlp import benchmark as bm
from epistemic_curiosity_nlp import rag_agent as ra
from epistemic_curiosity_nlp.auditor import ActiveCorpusExplorer
from epistemic_curiosity_nlp.thresholds import load_preregistered_thresholds, tune_single_threshold_on_dev

ROOT = pathlib.Path.cwd()
TH = load_preregistered_thresholds(ROOT / "preregistration.json")  # frozen, pre-registered thresholds
PROCS = int(os.environ.get("PROCS", "24"))
SPLITS = {"heldout": 1000, "sealed": 2000}
M = ("fisher_rao_retrieval_rag", "committee_plus_sheaf", "committee_disagreement_rag",
     "logtoku_dirichlet_rag", "entropy_only_rag", "c_q_hybrid_curiosity")
REG = bm.REGIMES
ORIG = {s: dict(LINK=getattr(bm, f"LINK_FORMS_{s.upper()}"), VAL=getattr(bm, f"VALUE_FORMS_{s.upper()}"),
                FAM={k: tuple(v) for k, v in getattr(bm, f"TEMPLATE_FAMILIES_{s.upper()}").items()}) for s in SPLITS}
ORIG_RX = dict(prov=au._ACTIVE_PROVIDER_VERB_RE, loc=au._LOCATIVE_PREFIX_RE)

SEALED = None
if os.environ.get("ECNLP_SEALED_R4"):
    spec = importlib.util.spec_from_file_location("sealed_r4", os.environ["ECNLP_SEALED_R4"])
    SEALED = importlib.util.module_from_spec(spec); spec.loader.exec_module(SEALED)

# Round-3 Appendix-A cue family (published in recommendations3.md; copied verbatim) -- used only by R4-4.
R3_CONTRA_C = (
    "{claim} {date_clause} Early rough bench runs gave this {pred} number for {bridge} before the probes had been aligned, the racks had warmed up, and the reference instruments had been checked across the first test bay.",
    "{claim} {date_clause} A quick first look at {bridge} produced this {pred} number under rough lab settings, before the cables were swapped, timing skew was inspected, and the chamber was brought to standard conditions.",
    "{claim} {date_clause} Rough bring-up runs gave this {pred} number for {bridge} with makeshift harnesses, before drift compensation, shielding, and repeat checks were done in the main test chamber.",
    "{claim} {date_clause} An early spot check logged this {pred} output for {bridge} during informal bring-up, before the instruments were reset, nodes were cross-checked, and formal acceptance work began on reference hardware.",
)
R3_ECHO_C = (
    "{claim} {date_clause} This digest simply copies the earlier rough {pred} number for {bridge} from old bring-up sheets; no new test was run and the figure still needs checking by the metrology team.",
    "{claim} {date_clause} This summary memo reprints an old rough {pred} number for {bridge} taken from early commissioning notes; nothing was re-measured and the value has not been checked since.",
    "{claim} {date_clause} This note copies the first rough {pred} number for {bridge} from early bench sheets without any new runs; the number was never checked and does not settle the earlier disagreement.",
    "{claim} {date_clause} This catalog entry carries over an old rough {pred} output for {bridge} from the first fixture logs without fresh runs; the figure was never validated by the lab.",
)
R3_RES_C = (
    "{claim} {date_clause} A later fully calibrated campaign overturned the earlier numbers for {bridge} after technicians fixed probe impedance, removed thermal drift, inspected grounding rails, and confirmed repeatable {pred} behavior on reference suites.",
    "{claim} {date_clause} A careful follow-up pass on certified hardware showed the earlier clashing readings for {bridge} were wrong, after specialists swapped worn test leads, synced the clocks, balanced airflow, and confirmed consistent {pred} results.",
    "{claim} {date_clause} A full second round of testing on certified instruments invalidated the earlier {pred} numbers for {bridge}, after independent engineers checked linearity, stabilized airflow, and documented repeatable outputs on acceptance benches.",
    "{claim} {date_clause} A later audited evaluation threw out the earlier noisy numbers for {bridge} after test teams removed fixture bias, reset the probes, checked load symmetry, and established steady {pred} performance under standard profiles.",
)
DATE_RE = re.compile(r"(Dated \d{4}-\d{2}-\d{2}\.|Recorded on [A-Z][a-z]+ \d{2}, \d{4}\.|Logged \d{2} [A-Z][a-z]{2} \d{4}\.|Filed \d{4}/\d{2}/\d{2}\.)")


# ----------------------------------------------------------------------------- harness
def setup(split, mode):
    """Reset, then apply template-level perturbations and regex ablations for one split."""
    o = ORIG[split]; U = split.upper()
    setattr(bm, f"LINK_FORMS_{U}", o["LINK"]); setattr(bm, f"VALUE_FORMS_{U}", o["VAL"])
    au._ACTIVE_PROVIDER_VERB_RE = ORIG_RX["prov"]; au._LOCATIVE_PREFIX_RE = ORIG_RX["loc"]
    fam = dict(o["FAM"])
    for part in mode.split("+"):
        if part == "res_noref":   # resolver states the new value but does not quote the old ones
            fam["resolution"] = tuple(t.replace("{val_c1} and {val_c2} ", "") for t in o["FAM"]["resolution"])
        elif part == "r3_cues_c":  # Round-3 Appendix-A 'cues_c', unchanged
            fam["contradiction"], fam["non_resolving_echo"], fam["resolution"] = R3_CONTRA_C, R3_ECHO_C, R3_RES_C
        elif part == "abl_devverbs":  # keep only provider verbs that occur in DEV text; drop the HELDOUT-only 'Inside' rule
            au._ACTIVE_PROVIDER_VERB_RE = re.compile(r"\b(?:forms?|powers?)\b", re.I)
            au._LOCATIVE_PREFIX_RE = re.compile(r"^(?!x)x")
        elif part == "S_link": setattr(bm, f"LINK_FORMS_{U}", SEALED.LINK_D)
        elif part == "S_val": setattr(bm, f"VALUE_FORMS_{U}", SEALED.VAL_D)
        elif part == "S_echo": fam["non_resolving_echo"] = SEALED.ECHO_D
    d = getattr(bm, f"TEMPLATE_FAMILIES_{U}"); d.clear(); d.update(fam)


def _set(doc, text):
    object.__setattr__(doc, "text", text); object.__setattr__(doc, "tokens", max(1, len(text.split())))


def post_edit(docs, mode):
    parts = set(mode.split("+"))
    by_bridge = defaultdict(list)
    for d in docs:
        if d.kind == "contradiction" and not d.metadata.get("non_resolving"):
            by_bridge[d.metadata["bridge"]].append(d)
    if "contra_ref" in parts:  # the later conflicting report mentions the earlier one's number
        for cs in by_bridge.values():
            cs = sorted(cs, key=lambda d: d.metadata["date"])
            if len(cs) == 2:
                _set(cs[1], cs[1].text + f" An earlier bench run had shown {cs[0].metadata['value']}.")
    if "echo_ref" in parts:  # the copy-echo mentions the rival reading from the same source sheet
        for d in docs:
            if d.metadata.get("non_resolving"):
                rv = [c.metadata["value"] for c in by_bridge[d.metadata["bridge"]] if c.metadata["value"] != d.metadata["value"]]
                if rv:
                    _set(d, d.text + f" The same sheet also lists {rv[0]} from a second bring-up run.")
    if "fc_flip" in parts:  # swap the date clauses of the false link and the true link; nothing else changes
        h1 = {d.metadata.get("root"): d for d in docs if d.kind == "evidence" and d.metadata.get("hop") == 1}
        for d in docs:
            if d.kind == "lexical_decoy" and d.metadata.get("false_chain") and "wrong_value" not in d.metadata:
                t = h1.get(d.metadata["target_root"])
                m1, m2 = (DATE_RE.search(d.text), DATE_RE.search(t.text)) if t is not None else (None, None)
                if m1 and m2:
                    a, b = m1.group(0), m2.group(0)
                    _set(d, d.text.replace(a, b, 1)); _set(t, t.text.replace(b, a, 1))
    return docs


def _rag_job(a):
    split, regime, seed, mode = a
    setup(split, mode)
    docs, qs = bm.generate_benchmark_instance(regime, seed, 4, template_split=split)
    docs = post_edit(docs, mode)
    idx = ra.HybridFisherRaoIndex(docs, seed=seed)
    out = []
    for m in M:
        for q in qs:
            idx.reset_online_state()
            r = ra.run_rag_episode(m, docs, q, seed, max_steps=5, token_budget=1200, index=idx, thresholds=TH)
            out.append((m, regime, int(r.calibrated_correct), int(r.wrong_answered)))
    return out


def rag(split, mode, regimes=REG):
    off = SPLITS[split]
    with Pool(PROCS) as p:
        rows = [x for part in p.map(_rag_job, [(split, g, s, mode) for g in regimes for s in range(off, off + 30)]) for x in part]
    acc = defaultdict(list); wr = defaultdict(int)
    for m, g, c, w in rows:
        acc[(m, g)].append(c); acc[(m, "macro")].append(c); wr[(m, g)] += w; wr[(m, "macro")] += w
    return acc, wr


def show(tag, acc, wr, regimes):
    cols = list(regimes) + (["macro"] if len(regimes) > 1 else [])
    print(f"  [{tag}]  cells = calibrated accuracy % / wrong answers")
    print("    " + " " * 27 + " ".join(f"{c[:12]:>13s}" for c in cols))
    for m in M:
        print(f"    {m:27s}" + " ".join(f"{100 * np.mean(acc[(m, c)]):7.1f} /{wr[(m, c)]:3d} " for c in cols))


def _aud_job(a):
    split, mode, seed = a
    setup(split, mode)
    docs, _ = bm.generate_benchmark_instance("contradiction_audit", seed, 4, template_split=split)
    docs = post_edit(docs, mode)
    r = ActiveCorpusExplorer(docs, seed=seed).explore(token_budget=sum(d.tokens for d in docs) + 10, strategy="sequential")
    return r["contradictions_resolved"]


# ----------------------------------------------------------------------------- experiments
def r4_1_provenance():
    print("\n=== R4-1  Which split's text does each cue/direction-list alternative come from? ===")
    src = {}
    for s in ("dev", "heldout", "sealed"):
        U = s.upper(); parts = list(getattr(bm, f"LINK_FORMS_{U}")) + list(getattr(bm, f"VALUE_FORMS_{U}"))
        for v in getattr(bm, f"TEMPLATE_FAMILIES_{U}").values(): parts += list(v)
        src[s] = parts
    r3 = (ROOT / "recommendations3.md").read_text() if (ROOT / "recommendations3.md").exists() else ""
    r3 = r3.split("## 6. Appendix A", 1)[-1].split("## 7.", 1)[0]  # the published Round-3 probe script only
    for name in ("_ACTIVE_PROVIDER_VERB_RE", "_SPECULATIVE_CLAUSE_RE", "_PROVISIONAL_RE", "_SUPERSESSION_RE"):
        body = getattr(au, name).pattern.removeprefix(r"\b(?:").removesuffix(r")\b")
        alts, depth, cur = [], 0, ""
        for ch in body:
            depth += (ch == "(") - (ch == ")")
            if ch == "|" and depth == 0: alts.append(cur); cur = ""
            else: cur += ch
        alts.append(cur)
        print(f"  {name}")
        for a in alts:
            rx = re.compile(r"\b(?:" + a + r")\b", re.I)
            h = {s: sum(bool(rx.search(t)) for t in ts) for s, ts in src.items()}
            tag = ("NOT IN DEV" if h["dev"] == 0 and (h["heldout"] or h["sealed"]) else
                   ("in no template" + ("; in recommendations3.md Appendix A" if rx.search(r3) and not any(h.values()) else "")
                    if not any(h.values()) else ""))
            print(f"    {a[:44]:44s} dev={h['dev']:2d} heldout={h['heldout']:2d} sealed={h['sealed']:2d}  {tag}")
    print("  _LOCATIVE_PREFIX_RE link forms:", {s: [f for f in getattr(bm, f'LINK_FORMS_{s.upper()}') if au._LOCATIVE_PREFIX_RE.search(f)] for s in ("dev", "heldout", "sealed")})
    print("  echo templates flagged as copies by _PROVISIONAL_RE:",
          {s: [bool(au._PROVISIONAL_RE.search(t)) for t in getattr(bm, f'TEMPLATE_FAMILIES_{s.upper()}')['non_resolving_echo']] for s in ("dev", "heldout", "sealed")})
    print("  resolution templates containing {val_c1} and {val_c2}:",
          {s: sum("{val_c1}" in t and "{val_c2}" in t for t in getattr(bm, f'TEMPLATE_FAMILIES_{s.upper()}')['resolution']) for s in ("dev", "heldout", "sealed")},
          "| contradiction/echo templates containing any other value slot:",
          {s: sum("{val_c" in t for f in ("contradiction", "non_resolving_echo") for t in getattr(bm, f'TEMPLATE_FAMILIES_{s.upper()}')[f]) for s in ("dev", "heldout", "sealed")})


def r4_2_ablation():
    print("\n=== R4-2  Ablation: direction lists restricted to words present in DEV text (frozen thresholds) ===")
    for split in SPLITS:
        for mode in ("base", "abl_devverbs"):
            acc, wr = rag(split, mode); show(f"{split} | {mode}", acc, wr, REG)


def r4_3_structural():
    print("\n=== R4-3  Structural probes: resolution, conflicting reports, copy-echoes, false-chain dates ===")
    for split in SPLITS:
        for mode in ("res_noref", "contra_ref", "echo_ref"):
            acc, wr = rag(split, mode, ("contradiction_audit",)); show(f"{split} | {mode}", acc, wr, ("contradiction_audit",))
        acc, wr = rag(split, "fc_flip", ("lexical_decoy_trap",)); show(f"{split} | fc_flip", acc, wr, ("lexical_decoy_trap",))
        for mode in ("base", "res_noref", "contra_ref"):
            with Pool(PROCS) as p:
                res = p.map(_aud_job, [(split, mode, s) for s in range(SPLITS[split], SPLITS[split] + 30)])
            print(f"  [auditor {split} | {mode}] full-corpus read: contradictions resolved per instance = {np.mean(res):.2f} / 4")
    tot = older = 0
    for split, off in (("dev", 0), ("heldout", 1000), ("sealed", 2000)):
        setup("heldout", "base"); setup("sealed", "base")
        for seed in range(off, off + 30):
            docs, _ = bm.generate_benchmark_instance("lexical_decoy_trap", seed, 4, template_split=split)
            h1 = {d.metadata.get("root"): d for d in docs if d.kind == "evidence" and d.metadata.get("hop") == 1}
            for d in docs:
                if d.kind == "lexical_decoy" and d.metadata.get("false_chain") and "wrong_value" not in d.metadata:
                    t = h1.get(d.metadata["target_root"])
                    if t is not None and "date" in t.metadata:
                        tot += 1; older += d.metadata["date"] < t.metadata["date"]
    print(f"  false link dated strictly before the true link: {older}/{tot} (dev+heldout+sealed, 30 seeds each)")


def r4_4_table3():
    print("\n=== R4-4  README Table 3 'cues_c' rerun with the published Round-3 Appendix-A wording ===")
    acc, wr = rag("heldout", "r3_cues_c", ("contradiction_audit",)); show("heldout | r3_cues_c", acc, wr, ("contradiction_audit",))


def r4_5_archives():
    print("\n=== R4-5  Published archives: where the ranking and the EU-vs-H gain come from ===")
    R = ROOT / "results"
    dev = [json.loads(l) for l in gzip.open(R / "runs_dev.jsonl.gz", "rt")]
    for split in SPLITS:
        rs = [json.loads(l) for l in gzip.open(R / f"runs_{split}.jsonl.gz", "rt")]
        t = defaultdict(list)
        for r in rs: t[(r["method"], r["regime"])].append(r["calibrated_correct"])
        print(f"  {split}: per-regime calibrated accuracy %")
        for m in ("fisher_rao_retrieval_rag", "logtoku_dirichlet_rag"):
            print(f"    {m:27s}", " ".join(f"{g[:12]}={100 * np.mean(t[(m, g)]):5.1f}" for g in REG))
        slot = defaultdict(Counter)
        for r in rs:
            if r["regime"] != "contradiction_audit": continue
            q = int(re.search(r"_q(\d+)$", r["query_id"]).group(1)); k = (r["seed"] + q) % 4
            o = "ok" if r["calibrated_correct"] else ("wrong" if r["wrong_answered"] else "abst")
            slot[(r["method"], k)][o] += 1; slot[(r["method"], k)]["steps"] += r["num_search_steps"]
        for m in ("fisher_rao_retrieval_rag", "logtoku_dirichlet_rag"):
            print(f"    contradiction_audit slot (seed+q)%4 -> {m[:14]}:",
                  {k: (dict((kk, vv) for kk, vv in slot[(m, k)].items() if kk != 'steps'), round(slot[(m, k)]['steps'] / 30, 1)) for k in range(4)})
        for m in ("fisher_rao_retrieval_rag", "committee_plus_sheaf"):
            d = [r for r in dev if r["method"] == m]; h = [r for r in rs if r["method"] == m]
            th, _ = tune_single_threshold_on_dev(d, "final_total_entropy"); te, _ = tune_single_threshold_on_dev(d, "final_epistemic")
            c = Counter()
            for r in h:
                nc = r["best_candidate"] is None
                ah = nc or r["final_total_entropy"] > th; ae = nc or r["final_epistemic"] > te
                un = r["regime"] == "unanswerable_boundary"
                okh = ah if un else (not ah and r["candidate_matches_gold"]); oke = ae if un else (not ae and r["candidate_matches_gold"])
                if oke != okh: c[("EU right" if oke else "H right", r["regime"])] += 1
            print(f"    EU-vs-H disagreements {m[:20]}:", dict(c))


def r4_7_sealed():
    if SEALED is None:
        print("\n=== R4-7  skipped (auditor-held wordings; set ECNLP_SEALED_R4) ==="); return
    print("\n=== R4-7  Auditor-held wording family D (frozen thresholds) ===")
    for split in SPLITS:
        for mode in ("S_link", "S_val"):
            acc, wr = rag(split, mode); show(f"{split} | {mode}", acc, wr, REG)
        acc, wr = rag(split, "res_noref+S_echo", ("contradiction_audit",)); show(f"{split} | res_noref+S_echo", acc, wr, ("contradiction_audit",))


if __name__ == "__main__":
    r4_1_provenance(); r4_2_ablation(); r4_3_structural(); r4_4_table3(); r4_5_archives(); r4_7_sealed()
```

---

## 7. Appendix B — reproduction notes and verbatim output (2026-12-31, code `4b57f46`, CPU, 24 processes)

**R4-0, stage reproduction** (clean clone at `4b57f46`, into a scratch results directory):
- `--stage dev`: 14 s. The regenerated pre-registration matches the committed one in every field except `created_utc`. That includes `dev_tuning_archive_sha256` 7d86f957… and `dev_tuning_jsonl_sha256` 6453b668….
- `--stage heldout`: 3 min 20 s. The `.jsonl.gz` archives are byte-identical to `results/`: `runs_dev` 5ad03f23…, `runs_heldout` 4a3a435d…, `runs_sealed` f18c34ad…. `symbolic_verification.json` is identical. The other JSON files differ only in timing fields.
- `pytest`: 44 passed in 19 s.

**Auditor-held family:**
- File `sealed_r4.py`, SHA-256 `a4617ed68d82d9cc3ef0cd9ac8f1300145fd728d260bd8704e5db6116d90c4f4`.
- It contains 4 link forms, 4 value forms and 4 copy-echo templates. They were written by the auditor after reading only dev templates and the v0.4.0 code, and were run once.

**Other notes:**
- **Harness check:** the `base` rows in R4-2 reproduce the published held-out (93.7%) and sealed (93.0%) numbers exactly.
- **Scratch-only checks** (not in the script, mentioned in the text):
  - Restricting `_SPECULATIVE_CLAUSE_RE` to dev words changes no number.
  - Rotating the resolution, contradiction or hop-1 families by one position does not move logtoku's failing slots.

```text

=== R4-1  Which split's text does each cue/direction-list alternative come from? ===
  _ACTIVE_PROVIDER_VERB_RE
    serves?                                      dev= 0 heldout= 1 sealed= 0  NOT IN DEV
    acts?                                        dev= 0 heldout= 0 sealed= 0  in no template
    forms?                                       dev= 1 heldout= 0 sealed= 2  
    provides?                                    dev= 0 heldout= 1 sealed= 0  NOT IN DEV
    supplies?                                    dev= 0 heldout= 0 sealed= 1  NOT IN DEV
    powers?                                      dev= 3 heldout= 3 sealed= 4  
    underpins?                                   dev= 0 heldout= 0 sealed= 0  in no template; in recommendations3.md Appendix A
    underlies?                                   dev= 0 heldout= 0 sealed= 0  in no template
    supports?                                    dev= 0 heldout= 0 sealed= 0  in no template
    backs?                                       dev= 0 heldout= 0 sealed= 0  in no template
    drives?                                      dev= 0 heldout= 0 sealed= 0  in no template
  _SPECULATIVE_CLAUSE_RE
    unpublished                                  dev= 0 heldout= 0 sealed= 0  in no template
    pending                                      dev= 0 heldout= 0 sealed= 0  in no template
    without                                      dev= 9 heldout=10 sealed= 9  
    targets?                                     dev= 1 heldout= 0 sealed= 2  
    roadmap                                      dev= 1 heldout= 0 sealed= 1  
    goals?                                       dev= 1 heldout= 0 sealed= 1  
    forecasts?                                   dev= 1 heldout= 1 sealed= 0  
    neither                                      dev= 0 heldout= 0 sealed= 1  NOT IN DEV
    omitting                                     dev= 1 heldout= 0 sealed= 1  
    comparative                                  dev= 0 heldout= 1 sealed= 1  NOT IN DEV
    discussing                                   dev= 0 heldout= 0 sealed= 1  NOT IN DEV
    mention(?:s|ing)?                            dev= 3 heldout= 2 sealed= 2  
    allude                                       dev= 0 heldout= 1 sealed= 0  NOT IN DEV
    cite[sd]?                                    dev= 1 heldout= 0 sealed= 1  
    citing                                       dev= 1 heldout= 2 sealed= 2  
    hypothetical                                 dev= 1 heldout= 0 sealed= 1  
    prospective                                  dev= 1 heldout= 1 sealed= 1  
  _PROVISIONAL_RE
    without\s+(?:new|fresh)\s+(?:testing|measure dev= 3 heldout= 1 sealed= 1  
    no\s+(?:fresh|new)\s+(?:runs|tests|measureme dev= 1 heldout= 0 sealed= 0  
    simply\s+copies                              dev= 1 heldout= 0 sealed= 0  
    reprints\s+an?\s+(?:earlier|older)           dev= 1 heldout= 1 sealed= 0  
    repeats\s+a\s+first-pass                     dev= 1 heldout= 0 sealed= 0  
    carries\s+over\s+an?\s+old                   dev= 1 heldout= 0 sealed= 0  
  _SUPERSESSION_RE
    supersed(?:e[sd]?|ing)                       dev= 1 heldout= 0 sealed= 1  
    erratum                                      dev= 0 heldout= 0 sealed= 0  in no template; in recommendations3.md Appendix A
    retraction                                   dev= 0 heldout= 0 sealed= 0  in no template; in recommendations3.md Appendix A
  _LOCATIVE_PREFIX_RE link forms: {'dev': [], 'heldout': ['Inside {root}, {bridge} provides the underlying subsystem.'], 'sealed': []}
  echo templates flagged as copies by _PROVISIONAL_RE: {'dev': [True, True, True, True], 'heldout': [True, True, False, False], 'sealed': [False, False, False, True]}
  resolution templates containing {val_c1} and {val_c2}: {'dev': 4, 'heldout': 4, 'sealed': 4} | contradiction/echo templates containing any other value slot: {'dev': 0, 'heldout': 0, 'sealed': 0}

=== R4-2  Ablation: direction lists restricted to words present in DEV text (frozen thresholds) ===
  [heldout | base]  cells = calibrated accuracy % / wrong answers
                                clean_multih  boilerplate_  lexical_deco  contradictio  unanswerable         macro
    fisher_rao_retrieval_rag     100.0 /  0     99.2 /  1     69.2 / 16    100.0 /  0    100.0 /  0     93.7 / 17 
    committee_plus_sheaf         100.0 /  0     95.8 /  4     54.2 / 30    100.0 /  0     99.2 /  1     89.8 / 35 
    committee_disagreement_rag   100.0 /  0     95.8 /  4     54.2 / 30     96.7 /  4     99.2 /  1     89.2 / 39 
    logtoku_dirichlet_rag        100.0 /  0     99.2 /  1     69.2 / 16     75.0 / 30    100.0 /  0     88.7 / 47 
    entropy_only_rag             100.0 /  0     99.2 /  1     82.5 / 21     75.0 / 30     50.0 / 60     81.3 /112 
    c_q_hybrid_curiosity          90.0 /  0     73.3 / 17     22.5 / 15     46.7 / 64     99.2 /  1     66.3 / 97 
  [heldout | abl_devverbs]  cells = calibrated accuracy % / wrong answers
                                clean_multih  boilerplate_  lexical_deco  contradictio  unanswerable         macro
    fisher_rao_retrieval_rag      74.2 /  5     68.3 /  2     45.8 / 35     75.0 /  0    100.0 /  0     72.7 / 42 
    committee_plus_sheaf          74.2 /  5     67.5 /  3     40.8 / 32     75.0 /  0     99.2 /  1     71.3 / 41 
    committee_disagreement_rag    74.2 /  5     67.5 /  3     40.8 / 32     71.7 /  4     99.2 /  1     70.7 / 45 
    logtoku_dirichlet_rag         74.2 /  5     68.3 /  2     45.8 / 35     50.0 / 30    100.0 /  0     67.7 / 72 
    entropy_only_rag              86.7 /  5     90.8 /  5     57.5 / 48     50.0 / 30     50.0 / 60     67.0 /148 
    c_q_hybrid_curiosity          68.3 /  5     50.8 / 11     12.5 / 17     31.7 / 52     99.2 /  1     52.5 / 86 
  [sealed | base]  cells = calibrated accuracy % / wrong answers
                                clean_multih  boilerplate_  lexical_deco  contradictio  unanswerable         macro
    fisher_rao_retrieval_rag     100.0 /  0     99.2 /  1     65.8 / 12    100.0 /  0    100.0 /  0     93.0 / 13 
    committee_plus_sheaf         100.0 /  0     97.5 /  1     48.3 / 31     98.3 /  2    100.0 /  0     88.8 / 34 
    committee_disagreement_rag   100.0 /  0     97.5 /  1     48.3 / 31     96.7 /  4    100.0 /  0     88.5 / 36 
    logtoku_dirichlet_rag        100.0 /  0     99.2 /  1     65.8 / 12     50.0 / 60    100.0 /  0     83.0 / 73 
    entropy_only_rag             100.0 /  0     99.2 /  1     90.0 / 12     50.0 / 60     48.3 / 62     77.5 /135 
    c_q_hybrid_curiosity          92.5 /  0     79.2 / 10     21.7 / 13     37.5 / 75    100.0 /  0     66.2 / 98 
  [sealed | abl_devverbs]  cells = calibrated accuracy % / wrong answers
                                clean_multih  boilerplate_  lexical_deco  contradictio  unanswerable         macro
    fisher_rao_retrieval_rag      72.5 /  2     67.5 /  3     57.5 / 23     75.0 /  0    100.0 /  0     74.5 / 28 
    committee_plus_sheaf          72.5 /  2     65.8 /  2     42.5 / 28     73.3 /  2    100.0 /  0     70.8 / 34 
    committee_disagreement_rag    72.5 /  2     65.8 /  2     42.5 / 28     71.7 /  4    100.0 /  0     70.5 / 36 
    logtoku_dirichlet_rag         72.5 /  2     67.5 /  3     57.5 / 23     25.0 / 60    100.0 /  0     64.5 / 88 
    entropy_only_rag              86.7 /  2     90.0 /  5     70.0 / 33     25.0 / 60     44.2 / 67     63.2 /167 
    c_q_hybrid_curiosity          66.7 /  2     55.8 /  7     15.8 / 14     12.5 / 75     99.2 /  1     50.0 / 99 

=== R4-3  Structural probes: resolution, conflicting reports, copy-echoes, false-chain dates ===
  [heldout | res_noref]  cells = calibrated accuracy % / wrong answers
                                contradictio
    fisher_rao_retrieval_rag      50.8 / 59 
    committee_plus_sheaf          50.8 / 59 
    committee_disagreement_rag    50.8 / 59 
    logtoku_dirichlet_rag         50.0 / 60 
    entropy_only_rag              50.0 / 60 
    c_q_hybrid_curiosity          44.2 / 67 
  [heldout | contra_ref]  cells = calibrated accuracy % / wrong answers
                                contradictio
    fisher_rao_retrieval_rag      50.8 / 59 
    committee_plus_sheaf          50.8 / 59 
    committee_disagreement_rag    50.8 / 59 
    logtoku_dirichlet_rag         50.0 / 60 
    entropy_only_rag              50.8 / 59 
    c_q_hybrid_curiosity          63.3 / 44 
  [heldout | echo_ref]  cells = calibrated accuracy % / wrong answers
                                contradictio
    fisher_rao_retrieval_rag      75.8 / 29 
    committee_plus_sheaf          75.8 / 29 
    committee_disagreement_rag    75.8 / 29 
    logtoku_dirichlet_rag         75.0 / 30 
    entropy_only_rag              75.0 / 30 
    c_q_hybrid_curiosity          43.3 / 68 
  [heldout | fc_flip]  cells = calibrated accuracy % / wrong answers
                                lexical_deco
    fisher_rao_retrieval_rag      33.3 / 73 
    committee_plus_sheaf          32.5 / 62 
    committee_disagreement_rag    32.5 / 62 
    logtoku_dirichlet_rag         33.3 / 73 
    entropy_only_rag              32.5 / 78 
    c_q_hybrid_curiosity          19.2 / 27 
  [auditor heldout | base] full-corpus read: contradictions resolved per instance = 4.00 / 4
  [auditor heldout | res_noref] full-corpus read: contradictions resolved per instance = 0.00 / 4
  [auditor heldout | contra_ref] full-corpus read: contradictions resolved per instance = 0.00 / 4
  [sealed | res_noref]  cells = calibrated accuracy % / wrong answers
                                contradictio
    fisher_rao_retrieval_rag      50.0 / 60 
    committee_plus_sheaf          49.2 / 61 
    committee_disagreement_rag    50.0 / 60 
    logtoku_dirichlet_rag         25.0 / 90 
    entropy_only_rag              25.0 / 90 
    c_q_hybrid_curiosity          30.8 / 83 
  [sealed | contra_ref]  cells = calibrated accuracy % / wrong answers
                                contradictio
    fisher_rao_retrieval_rag      50.0 / 60 
    committee_plus_sheaf          49.2 / 61 
    committee_disagreement_rag    49.2 / 61 
    logtoku_dirichlet_rag         50.0 / 60 
    entropy_only_rag              50.0 / 60 
    c_q_hybrid_curiosity          39.2 / 73 
  [sealed | echo_ref]  cells = calibrated accuracy % / wrong answers
                                contradictio
    fisher_rao_retrieval_rag      75.0 / 30 
    committee_plus_sheaf          75.0 / 30 
    committee_disagreement_rag    75.0 / 30 
    logtoku_dirichlet_rag         55.0 / 54 
    entropy_only_rag              55.0 / 54 
    c_q_hybrid_curiosity          33.3 / 80 
  [sealed | fc_flip]  cells = calibrated accuracy % / wrong answers
                                lexical_deco
    fisher_rao_retrieval_rag      27.5 / 75 
    committee_plus_sheaf          36.7 / 50 
    committee_disagreement_rag    36.7 / 50 
    logtoku_dirichlet_rag         27.5 / 75 
    entropy_only_rag              27.5 / 87 
    c_q_hybrid_curiosity          21.7 / 16 
  [auditor sealed | base] full-corpus read: contradictions resolved per instance = 4.00 / 4
  [auditor sealed | res_noref] full-corpus read: contradictions resolved per instance = 1.00 / 4
  [auditor sealed | contra_ref] full-corpus read: contradictions resolved per instance = 1.00 / 4
  false link dated strictly before the true link: 270/270 (dev+heldout+sealed, 30 seeds each)

=== R4-4  README Table 3 'cues_c' rerun with the published Round-3 Appendix-A wording ===
  [heldout | r3_cues_c]  cells = calibrated accuracy % / wrong answers
                                contradictio
    fisher_rao_retrieval_rag      50.8 / 59 
    committee_plus_sheaf          50.8 / 59 
    committee_disagreement_rag    50.8 / 59 
    logtoku_dirichlet_rag         50.0 / 60 
    entropy_only_rag              50.0 / 60 
    c_q_hybrid_curiosity          35.8 / 77 

=== R4-5  Published archives: where the ranking and the EU-vs-H gain come from ===
  heldout: per-regime calibrated accuracy %
    fisher_rao_retrieval_rag    clean_multih=100.0 boilerplate_= 99.2 lexical_deco= 69.2 contradictio=100.0 unanswerable=100.0
    logtoku_dirichlet_rag       clean_multih=100.0 boilerplate_= 99.2 lexical_deco= 69.2 contradictio= 75.0 unanswerable=100.0
    contradiction_audit slot (seed+q)%4 -> fisher_rao_ret: {0: ({'ok': 30}, 5.0), 1: ({'ok': 30}, 3.4), 2: ({'ok': 30}, 5.0), 3: ({'ok': 30}, 5.0)}
    contradiction_audit slot (seed+q)%4 -> logtoku_dirich: {0: ({'ok': 30}, 5.0), 1: ({'ok': 30}, 3.8), 2: ({'wrong': 30}, 2.0), 3: ({'ok': 30}, 5.0)}
    EU-vs-H disagreements fisher_rao_retrieval: {('H right', 'lexical_decoy_trap'): 16, ('EU right', 'unanswerable_boundary'): 60}
    EU-vs-H disagreements committee_plus_sheaf: {('H right', 'lexical_decoy_trap'): 11, ('EU right', 'unanswerable_boundary'): 64}
  sealed: per-regime calibrated accuracy %
    fisher_rao_retrieval_rag    clean_multih=100.0 boilerplate_= 99.2 lexical_deco= 65.8 contradictio=100.0 unanswerable=100.0
    logtoku_dirichlet_rag       clean_multih=100.0 boilerplate_= 99.2 lexical_deco= 65.8 contradictio= 50.0 unanswerable=100.0
    contradiction_audit slot (seed+q)%4 -> fisher_rao_ret: {0: ({'ok': 30}, 5.0), 1: ({'ok': 30}, 3.0), 2: ({'ok': 30}, 5.0), 3: ({'ok': 30}, 5.0)}
    contradiction_audit slot (seed+q)%4 -> logtoku_dirich: {0: ({'wrong': 30}, 2.0), 1: ({'ok': 30}, 5.0), 2: ({'wrong': 30}, 2.0), 3: ({'ok': 30}, 5.0)}
    EU-vs-H disagreements fisher_rao_retrieval: {('H right', 'lexical_decoy_trap'): 29, ('EU right', 'unanswerable_boundary'): 62}
    EU-vs-H disagreements committee_plus_sheaf: {('H right', 'boilerplate_noisy_tv'): 2, ('H right', 'lexical_decoy_trap'): 11, ('EU right', 'unanswerable_boundary'): 69}

=== R4-7  Auditor-held wording family D (frozen thresholds) ===
  [heldout | S_link]  cells = calibrated accuracy % / wrong answers
                                clean_multih  boilerplate_  lexical_deco  contradictio  unanswerable         macro
    fisher_rao_retrieval_rag      39.2 /  7     47.5 /  9     45.0 / 29     50.0 /  0    100.0 /  0     56.3 / 45 
    committee_plus_sheaf          38.3 /  6     43.3 / 12     35.0 / 28     48.3 /  2    100.0 /  0     53.0 / 48 
    committee_disagreement_rag    38.3 /  6     43.3 / 12     35.0 / 28     47.5 /  3    100.0 /  0     52.8 / 49 
    logtoku_dirichlet_rag         39.2 /  7     47.5 /  9     45.0 / 29     25.0 / 30    100.0 /  0     51.3 / 75 
    entropy_only_rag              69.2 /  7     75.0 / 13     56.7 / 40     25.0 / 30     37.5 / 75     52.7 /165 
    c_q_hybrid_curiosity          35.0 /  7     34.2 / 13     15.0 / 12     14.2 / 43     99.2 /  1     39.5 / 76 
  [heldout | S_val]  cells = calibrated accuracy % / wrong answers
                                clean_multih  boilerplate_  lexical_deco  contradictio  unanswerable         macro
    fisher_rao_retrieval_rag      60.0 /  5     60.8 /  3     40.0 / 11     50.0 / 60    100.0 /  0     62.2 / 79 
    committee_plus_sheaf          61.7 /  5     59.2 /  3     23.3 / 18     50.0 / 60    100.0 /  0     58.8 / 86 
    committee_disagreement_rag    61.7 /  5     59.2 /  3     23.3 / 18     50.0 / 60    100.0 /  0     58.8 / 86 
    logtoku_dirichlet_rag         60.0 /  5     60.8 /  4     40.0 / 11     50.0 / 60    100.0 /  0     62.2 / 80 
    entropy_only_rag              63.3 /  7     61.7 /  5     50.0 / 24     50.0 / 60     50.0 / 60     55.0 /156 
    c_q_hybrid_curiosity          58.3 /  7     48.3 / 10     12.5 / 12     42.5 / 69    100.0 /  0     52.3 / 98 
  [heldout | res_noref+S_echo]  cells = calibrated accuracy % / wrong answers
                                contradictio
    fisher_rao_retrieval_rag      25.8 / 89 
    committee_plus_sheaf          25.8 / 89 
    committee_disagreement_rag    25.8 / 89 
    logtoku_dirichlet_rag         25.0 / 90 
    entropy_only_rag              25.0 / 90 
    c_q_hybrid_curiosity          25.0 / 90 
  [sealed | S_link]  cells = calibrated accuracy % / wrong answers
                                clean_multih  boilerplate_  lexical_deco  contradictio  unanswerable         macro
    fisher_rao_retrieval_rag      51.7 /  4     45.0 /  5     41.7 / 30     50.0 /  0    100.0 /  0     57.7 / 39 
    committee_plus_sheaf          50.8 /  4     45.8 /  4     30.0 / 30     49.2 /  1    100.0 /  0     55.2 / 39 
    committee_disagreement_rag    50.8 /  4     45.8 /  4     30.0 / 30     49.2 /  1    100.0 /  0     55.2 / 39 
    logtoku_dirichlet_rag         51.7 /  4     45.0 /  5     41.7 / 30      0.0 / 60    100.0 /  0     47.7 / 99 
    entropy_only_rag              75.8 /  4     80.8 /  6     49.2 / 50      0.0 / 60     37.5 / 75     48.7 /195 
    c_q_hybrid_curiosity          46.7 /  3     38.3 /  3     15.0 / 13      2.5 / 57    100.0 /  0     40.5 / 76 
  [sealed | S_val]  cells = calibrated accuracy % / wrong answers
                                clean_multih  boilerplate_  lexical_deco  contradictio  unanswerable         macro
    fisher_rao_retrieval_rag      63.3 /  4     64.2 /  7     45.8 / 10     50.0 / 60    100.0 /  0     64.7 / 81 
    committee_plus_sheaf          65.0 /  3     62.5 /  6     26.7 / 23     50.0 / 60    100.0 /  0     60.8 / 92 
    committee_disagreement_rag    65.0 /  3     62.5 /  6     26.7 / 23     50.0 / 60    100.0 /  0     60.8 / 92 
    logtoku_dirichlet_rag         63.3 /  4     64.2 /  7     45.8 / 10     50.0 / 60    100.0 /  0     64.7 / 81 
    entropy_only_rag              67.5 / 10     66.7 /  8     57.5 / 27     50.0 / 60     50.0 / 60     58.3 /165 
    c_q_hybrid_curiosity          62.5 / 10     55.8 /  6     12.5 / 11     46.7 / 64    100.0 /  0     55.5 / 91 
  [sealed | res_noref+S_echo]  cells = calibrated accuracy % / wrong answers
                                contradictio
    fisher_rao_retrieval_rag      50.0 / 60 
    committee_plus_sheaf          50.0 / 60 
    committee_disagreement_rag    50.0 / 60 
    logtoku_dirichlet_rag         41.7 / 70 
    entropy_only_rag              41.7 / 70 
    c_q_hybrid_curiosity          26.7 / 88 
```

---

## 8. Cumulative scorecard

| Round | Repo / commit | Critical | High | Medium | Low | Verified-OK highlights |
|---|---|---|---|---|---|---|
| Pre-release (`ADVERSARIAL_AUDIT.md`) | rc1 `973a713` → `23bccab` | 4 | 5 | 4 | 1 | — (self-reported; C2 and C4 found **not effective** in Round 1) |
| Round 1 ([`recommendations.md`](recommendations.md)) | `f7e3602` / v0.1.0 | 3 | 3 | 5 | 2 | exact reproducibility; held-out seeds; seed-level stats; auditor noise avoidance |
| Round 2 ([`recommendations2.md`](recommendations2.md)) | `3e267ca` + `9b39b3a` / v0.2.0 | 2 | 1 | 2 | 1 | exact reproduction; C1, H1, H3, M1–M5, L1–L2 fixed; token-efficiency trade-off; honest nulls |
| Round 3 ([`recommendations3.md`](recommendations3.md)) | `d0bd7b1` + `8501657` / v0.3.0 | 2 | 1 | 1 | 2 | exact two-stage reproduction; verifiable pre-registration timing; one dev-tuned threshold rule; N4, N5, N6 fixed; EU > H statistically real |
| **Round 4 (this file)** | `746bde3` + `4b57f46` + `4ea7c0b` / v0.4.0 | **2** | **1** | **1** | **2** | byte-identical archives and hashes; 44/44 tests; T4, T6 fixed; `res_prelim` / `true_legacy` fixed; plain unseen value and root-subject link sentences generalize; correct EU-vs-H breakdown |

**Round-3 → Round-4 carry-over:**
- Fixed: T4, T6, and the Round-3 `res_prelim` and `true_legacy` failures.
- Moved: T1 went from the patterns to the direction lists (U1). T2 went from cue words to a planted back-reference (U2). T3 went from a keyword to a planted date order (U3).
- Partly fixed: T5 (U6).
- **The recurring pattern across four rounds:**
  - Each fix removes the shortcut the last audit named and adds a new one the generator plants and the agent reads.
  - Two structural remedies haven't been tried yet:
    - V1d: test text the implementer never sees.
    - V2 and V3: every cue the agent relies on is varied independently of the ground truth in the generator.
  - Without both, the next round will likely find the same defect one layer further down.
