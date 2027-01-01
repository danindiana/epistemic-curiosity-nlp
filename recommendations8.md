# Adversarial Audit — Round 8 (`epistemic-curiosity-nlp` v0.8.0)

**Audited commits:** `dd82016` (generator) → `38da0fa` (code + pre-registration) → `76bdb0c` (HEAD, tag `v0.8.0`: results, diagrams, docs).
**Date:** 2027-01-01
**Auditor:** Claude (same series as [`recommendations.md`](recommendations.md) to [`recommendations7.md`](recommendations7.md))

**Method**
- The code, tests, generator and docs were read. Both benchmark stages, the perturbation script and the test suite were rerun from clean clones in `/tmp`.
- New probes ran in-process with the frozen thresholds, on 30 seeds per split. Nothing was written to the repo except this file.
- To separate regressions from older gaps, the v0.7.0 agent was run on v0.8.0's generator with the same probes.
- Seven fixes were prototyped in a separate clone before being recommended (§4a). Their costs are listed.

**Notation**
- Cells are `accuracy % (correct / abstained and not correct / wrong)`.
- Two numbers separated by a slash are held-out (HO) / held-out 2 (HO2). Three numbers are dev / HO / HO2.
- Unless stated otherwise, the policy is `fisher_rao_retrieval_rag`.
- "The gate" is the rule that abstains when epistemic uncertainty (EU) exceeds the threshold tuned on dev. "Rule-Only" answers whenever a linked value was reached with no conflict and no tie.

**Disclosures**
- **The new family S8 is not blind.** It was written and hashed before any probe ran on it, but after the v0.8.0 code had been read.
- **Round 7's acceptance test for question wording was too weak.** A2 asked for HO and HO2 within 5 points of dev. v0.8.0 meets that (100.0 / 100.0 / 99.2), yet unseen question wording got worse (G2). The test should have required wording that the parser's author had not seen.
- **Round 7's prototype P1 was a word list**, and v0.8.0's status rule is a wider one. Round 7's A1 did ask for a variant "about another object". That variant is what fails in G1.

---

## 1. Scorecard

| Area | Verdict |
|---|---|
| Provenance and reproducibility | ✅ **Clean.** No amends. All archives and the probe JSON are byte-identical on rerun |
| Held-out data kept out of tests | ✅ Confirmed by tracing |
| Overall progress on the published benchmark | ✅ **Real, and larger than claimed.** On the same generator, v0.7.0 scores 79.2 / 72.3 and v0.8.0 scores 90.2 / 87.2 |
| Ties, corroboration, parity, shared components, gaps (F3, F5, F9) | ✅ Fixed |
| MCP robustness and sandbox (F7) | ✅ Fixed. No crash in 3,000 random messages, no path bypass |
| Table verifier (F6) | ✅ 912 of 912 falsified table numbers caught. ⚠️ The prose isn't checked |
| Status relations (F1) | ❌ **Regressed on new sentences.** One ordinary sentence in the new report: 74.2 / 66.7 → **0.0 / 0.0** |
| Question wording (F2) | ❌ **Worse than v0.7.0 on unseen wording:** S8 questions 57.8 / 57.0, against 74.5 / 71.7 |
| Links (F3, F10) | ⚠️ Much better on false links. New failures on true ones, including any link dated "May" |
| EU gate against Rule-Only | ❌ **The gate's whole advantage is guessed comparisons:** 8 right and 8 wrong on HO, 10 right and 9 wrong on HO2 |
| Table 2 intervals | ❌ The two-way intervals come from a different scoring rule than the point estimates |

### 1a. Provenance and integrity

| Check | Result |
|---|---|
| Commit separation | `dd82016`: `benchmark.py`, `recommendations7.md`. `38da0fa`: code, tests, pre-registration, dev tuning archive, scripts. `76bdb0c`: docs, diagrams, results |
| Amends | **None.** The reflog has one plain `commit` entry for each of the three commits |
| Order | Pre-registration 07:09:53Z → commit 07:10:49Z → run 07:10:55Z to 07:13:41Z → results commit 07:18:55Z |
| `preregistration.json` SHA-256 | `c9947f3e…9655`, equal to the manifest. Regenerated, it differs only in `created_utc` |
| `manifest.json` | `git_sha` = `38da0fa…`, `git_dirty = false` |
| Archives | `runs_dev`, `runs_dev_tuning`, `runs_heldout`, `runs_heldout2`, `perturbation_probes.json` and `symbolic_verification.json` are byte-identical. The other JSON files differ only in time fields |
| `pytest` / `ruff check` / SymPy | 85 of 85 passed / clean / 5 of 5 |
| Held-out use in tests | None. Only dev seeds reached the agent, extractor or explorer. (One test fails in the traced run only, because it reads the source of a function the tracer wraps.) |
| Table verifier | Passes. It catches 912 of 912 single-digit changes inside the five tables, and misses every change outside them (G5) |

### 1b. Round-7 items re-checked

| R7 | Status | Evidence |
|---|---|---|
| **F1 / A1** status relations | ❌ **Open, new failures** | All 14 Round-7 sentences now equal base. Three new ones give 0.0 on all splits (G1) |
| **F2 / A2** questions | ❌ **Open** | Templates are disjoint, and every absent-metric probe abstains. Transfer to unseen wording fell (G2) |
| **F3 / A3** links | ⚠️ **Mostly fixed** | Extra users, missing component value, own value, succession and standards: 95.6 to 100. One HO co-mention form is still read as a link (75.6). New gaps in G3 |
| **F4** transfer | ⚠️ **Mixed** | Values hold on S4 to S8. Links lose 8 to 28 points on S5 to S8 (§2) |
| **F5 / A4–A5** ties, corroboration | ✅ **Fixed** | Table below |
| **F6 / A6–A7** claims, verifier | ⚠️ **Mostly fixed** | Tables are exact. Prose, Table 2 intervals and one AURC comparison are not (G4, G5) |
| **F7 / A8** MCP | ✅ **Fixed** | Every Round-7 message, ids nested 20,000 deep, 3,000 random messages: the next `ping` is always answered |
| **F8 / A9** copies | ⚠️ **Half fixed** | Chains no longer merge. Re-dated and wrapped copies still count as new sources (G9) |
| **F9 / A13** parity | ✅ **Fixed** | Post-hoc minus stored accuracy is 0.00 for all 12 policies on all splits |
| **F10 / A10** bounds, `neg_scope` | ⚠️ **Partly** | Bounds fixed, except "should reach". The true cause of `neg_scope` is found and fixed in a prototype (G3) |
| **F11 / A11** files, scale | ✅ / ⚠️ | All Round-7 file cases pass. Pages covering several systems are misattributed (G10). 5,000 readings take 0.1 s with 7 distinct values, 20.7 s with 5,000 |
| **F12–F13 / A12** negation, sheaf | ✅ / ⚠️ | "Not 12" conflicts only with "12". Negation of values is still judged on the whole sentence (G6) |

**Ties and corroboration by number of steps** (ties abstained / corroborated chains correct)

| Steps | dev (of 30 / 60) | HO (of 25 / 65) | HO2 (of 36 / 54) |
|---|---|---|---|
| 5 | 25 / 36 | 23 / 48 | 31 / 35 |
| 8 | 29 / 54 | 25 / 58 | 35 / 47 |
| 12 | 30 / 58 | 25 / 62 | 35 / 49 |
| 20 | 30 / 59 | 25 / 63 | 36 / 50 |

Accuracy never falls as more is read. What is still lost at 5 steps is a limit on steps, not on tokens.

---

## 2. Transfer to held-back wording

S8 is stored outside the repo. SHA-256 of its file: `0b55d8c116753d5feb99d34ed97a14ea211398d54388c95fa2e6b033b8780d6d`, recorded at 07:22:37 UTC, before any probe was run on it. It has 8 link forms, 8 value forms, 24 question wordings, and 20 status, negation and co-mention sentences. The hashes of S4 to S7 match the published ones. No held-back wording is quoted here.

**Five-regime accuracy, HO / HO2**

| What is reworded | v0.8.0 | v0.7.0 agent, same generator | Change |
|---|---|---|---|
| Nothing (base) | 90.2 / 87.2 | 79.2 / 72.3 | **+11.0 / +14.9** |
| S4 links | 89.3 / 87.8 | 78.7 / 73.0 | +10.6 / +14.8 |
| S5 links | 79.5 / 71.3 | 78.8 / 72.8 | +0.7 / −1.5 |
| S6 links | 81.7 / 73.7 | 79.0 / 73.7 | +2.7 / 0.0 |
| S7 links | 71.7 / 58.7 | 63.0 / 58.3 | +8.7 / +0.4 |
| **S8 links** | 79.2 / 73.8 | 78.8 / 73.3 | +0.4 / +0.5 |
| S4 to S8 values | 89.7–90.2 / 86.7–88.2 | 79.5 / 73.3 (S8) | about +10 / +13 |
| **S7 questions** | 60.7 / 62.2 | 70.0 / 71.7 | **−9.3 / −9.5** |
| **S8 questions** | 57.8 / 57.0 | 74.5 / 71.7 | **−16.7 / −14.7** |
| S8 links, values, echoes, negations, co-mentions | 72.2 / 68.8 | 71.7 / 68.7 | +0.5 / +0.1 |
| **The same, plus S8 questions** | **49.2 / 48.2** | 65.7 / 65.5 | **−16.5 / −17.3** |

- **The large gain on the published benchmark disappears on most unseen link wording and reverses on unseen questions.**
- In fairness, v0.8.0 is more careful: on S8 questions, wrong answers fall from 95 / 96 to 44 / 33. But correct ones fall from 447 / 430 to 347 / 342, of 600.
- Unanswerable questions are always handled correctly, which lifts every total. On `clean_multihop` alone, S7 and S8 questions both score **50.0 / 50.0**, against 100.0 / 99.2 for the repo's own held-out questions.
- **By form:** in v0.8.0, 2 of 4 S7 link forms and 2 of 8 S8 link forms are lost (43.3 / 17.8 on clean chains, all abstentions). With v0.7.0 only one S7 form was lost and no S8 form, so three of these four are new regressions.
- **Question forms with at least some correct answers:** 12 of 20 (S7) and 10 of 20 (S8).
- **Echo wording transfers to no family.** All five give the same 57.5 / 54.2 / 59.2, against 88.3 / 74.2 / 66.7.

---

## 3. Findings

### G1 — One ordinary sentence in the new report takes accuracy to zero (CRITICAL, regression)

One sentence was added to the resolving report. Regime: `contradiction_audit`.

| Sentence added to the new report | v0.8.0, dev / HO / HO2 | v0.7.0 agent |
|---|---|---|
| (none) | 88.3 / 74.2 / 66.7 | 88.3 / 74.2 / 66.7 |
| "Earlier {component} readings have been superseded." | **0.0 / 0.0 / 0.0** | 88.3 / 74.2 / 66.7 |
| "The {component} brochure was withdrawn." | **0.0 / 0.0 / 0.0** | 88.3 / 74.2 / 66.7 |
| "The team withdrew the travel claims." | **0.0 / 0.0 / 0.0** | 88.3 / 74.2 / 66.7 |
| "The visitor badge policy was withdrawn." (control) | 88.3 / 74.2 / 66.7 | 88.3 / 74.2 / 66.7 |

About half of the lost questions are answered **wrongly** (55 / 44 of 120), because the new value is discarded and the old one wins. The first sentence is the most natural thing for a correction to say.

**Cause.** `auditor.py:54` accepts any passive "was withdrawn" in a sentence that names a system or a number. `_matching_claim_idxs` then marks every earlier claim about that system. What was withdrawn is never checked. `auditor.py:70` allows two free words before the noun, so "the travel claims" counts as this page's claims.

**Related, not regressions except the last:**
- A page with a single reading that says "This reading was later retracted" is still answered with that reading (EU 0.28). It should abstain.
- A new page that says "The 90 ms reading was superseded by the 12 ms reading" leads to abstention.
- **New in v0.8.0:** "This reading was superseded in **May** 2024" has no effect, because "may" is on the list of modal verbs. The same sentence with "June" works.

### G2 — The question parser is fitted to the published wording (CRITICAL, regression)

`clean_multihop`, one question type at a time, 30 questions per split. HO / HO2.

| Question | v0.8.0 | v0.7.0 agent |
|---|---|---|
| "What is the {metric} of the subsystem used by {root}?" (control) | 100 / 100 | 100 / 100 |
| "What {metric} does the module that carries {root} have?" | **0 / 0**, half wrong | 56.7 / 56.7 |
| "What is the {metric} of the cabinet {root} is mounted in?" | **0 / 0**, half wrong | 60.0 / 66.7 |
| "How much {metric} do we get from whatever {root} runs on?" | **0 / 0**, half wrong | 100 / 100 |
| "During the acceptance test, what was the {metric} of the subsystem used by {root}?" | **0 / 0** | 96.7 / 100 |
| "Under the standard load, what is the {metric} of …" | **0 / 0** | 86.7 / 100 |
| "What was the {metric} of the subsystem used by {root} last year?" | **0 / 0** | 0 / 0 |
| "What {metric} does the chip that runs the subsystem of {root} have?" (two links) | **0 / 0** | 56.7 / 66.7 |
| "Which {metric} reading for the subsystem used by {root} is the most recent?" (`contradiction_audit`) | **0 / 0** | 74.2 / 66.7 |
| "… {root} now?" and "… {root} currently?" (`contradiction_audit`) | 44.2 / 56.7 | 45.8 / 57.5 |

**Cause.** `_count_structural_hops` (`rag_agent.py:512–603`) adds up pattern matches.
- "During the" and "under the" each count as a link.
- "That carries X" and "X is mounted in" count as none. The agent then looks for the system's own value.
- Any "year" makes the metric "year".
- In "which … is the most recent", "most" switches to comparison mode.
- Because the depth must now match exactly, every miscount is fatal. v0.7.0 was looser and survived many of them.

**The held-out questions are not independent of the parser.** The templates were committed in `dd82016`, before the parser in `38da0fa`. The parser's docstring uses several HO and HO2 templates as its worked examples:
- "R's backing subsystem" (HO)
- "the board supporting R's compute module" (HO2)

The link extractor's comments do the same with "serves as the backbone for" (HO) and "Workloads in {User} execute on {Comp}" (HO2). The comment above its rules says "zero heldout-only word lists". That is true of the lists, but the patterns were designed with the held-out sentences in view. **So 100.0 / 99.2 on `clean_multihop` measures fit to known wording.** README line 63 and the lesson that calls this "a first-class measured invariant" should say so.

### G3 — True links are dropped, and some non-links are accepted (HIGH)

All links in the corpus use one wording. `clean_multihop` chains, HO / HO2.

| Link sentence | v0.8.0 | v0.7.0 agent |
|---|---|---|
| "{root} uses {component} as of June 2025." | 100 / 98.9 | 70.0 / 76.7 |
| "{root} uses {component} as of **May** 2025." | **43.3 / 17.8** | 70.0 / 76.7 |
| "{root}, benchmarked in March, runs on {component}." | **43.3 / 17.8** | 70.0 / 76.7 |

One false sentence was added, plus a value for the other system. HO / HO2.

| Added sentence | v0.8.0 | v0.7.0 agent |
|---|---|---|
| "{root} is the predecessor of {X}." | 100 / 98.9 ✅ | 0 / 0 |
| "{root} was shipped with a brochure for {X}." | 100 / 98.9 ✅ | 0 / 0 |
| "{root} is an alternative to {X}." | **0 / 0** | 0 / 0 |
| "{root} is the successor to {X}.", "was preferred to", "lost to", "is similar to" | **0 / 0** each | 0 / 0 |

Every loss in v0.8.0 is an abstention, which is safer than v0.7.0's wrong answers.

**`neg_scope`: the documented cause is wrong.** The README blames "trailing-preposition/length guards". The cause is in `_link_clause_polarity` (`auditor.py:1202`):
- Negation is searched only in the text before the second entity argument.
- When the component comes first in the sentence, its position is 0. The code then searches the **whole clause**, and finds the "not" in "does not need manual tuning".
- This hits one HO form and one HO2 form, the two where the component comes first.

Ending the search at the later of the two entities raises chains from 64.4 / 72.2 to **100.0 / 98.9**.

**Causes of the rest.** `may` is matched without regard to case in `_NON_DEP_MODAL_OR_PAST_RE` (`auditor.py:747`). `_NON_DEP_VERB_RE` fires on a verb inside an aside. `_classify_link_direction` (`auditor.py:977`) treats any "to" before the second system as a dependency.

### G4 — The gate's advantage over Rule-Only is coin flips (HIGH)

Table 2 reports the gate 1.4 to 1.7 points above Rule-Only. These are all the questions where the gate answers and Rule-Only doesn't:

| Policy | dev: right / wrong | HO: right / wrong | HO2: right / wrong |
|---|---|---|---|
| `fisher_rao_retrieval_rag` | 9 / 6 | **8 / 8** | **10 / 9** |
| `entropy_only_rag` | 9 / 6 | 7 / 8 | 10 / 9 |
| `committee_plus_sheaf` | 8 / 12 | 16 / 17 | 11 / 20 |

**Cause.** When only one side of a comparison has been found, `rag_agent.py:1359` proposes that side as the winner. The gate lets it through. With two options, that is a guess, and plain accuracy rewards guessing because a wrong answer costs no more than an abstention.

**When the corpus lacks one value, the agent states a winner anyway.** With one of the two values removed from `clean_multihop`, the right response is to abstain:

| | dev | HO | HO2 |
|---|---|---|---|
| v0.8.0, wrong of 30 | **25** | **23** | **22** |
| v0.7.0 agent, wrong of 30 | 10 | 10 | 17 |
| Prototype (no winner until both sides are known) | 0 | 0 | 0 |

With the fix, the main policy's accuracy equals Rule-Only exactly (88.8 / 85.5), and wrong answers fall from 30 / 33 to **22 / 24**. For answering, the tuned threshold then adds nothing.

### G5 — Statistical and documentary errors (HIGH)

1. **Table 2's two-way intervals are wrong.** EU and entropy gates agree on 600 of 600 questions for every policy on both splits, so every interval must be [0, 0]. The table shows, for example, [+0.00, +0.99] and [−1.31, +0.83]. In `analysis.py:285–287` the bootstrap loop leaves out `has_unresolved_conflict`, which the point estimate (lines 259–261) includes.
2. **The AURC argument compares the wrong things.** To show the value of EU over entropy, the README cites 0.151 / 0.192 against 0.162 / 0.238. Those are two *policies*, both ranked by EU. **The correct comparison supports the claim:** within the same policy, EU gives 0.151 / 0.192 and entropy 0.174 / 0.212. The gap is +0.023 [+0.008, +0.040] and +0.020 [+0.007, +0.036] (seed bootstrap). Publish these instead.
3. **"Explicit abstention states + root link verification drive the jump" has no ablation behind it.** v0.7.0 on the new generator scores 79.2 / 72.3, not the 83.7 / 79.7 the README subtracts from. The like-for-like gain is +11.0 / +14.9. Part of it must come from the new question parser, since the old one loses points on the new questions.
4. **Ablation figures mix versions.** "26.8% → 18.3%" and "0.50 → 0.97" combine v0.7.0 ablations with v0.8.0 results. Rerun on v0.8.0, HO: without repulsion **27.0%**, without the contradiction term **0.40**. The conclusions hold.
5. **The cosine comparison in `LESSONS_LEARNED.md:25` is a different policy, not a kernel ablation.** The real ablation agrees with it: with the kernel replaced, 567 of 600 episodes are identical and accuracy is 90.2 / 87.2.
6. **The prose is unchecked.** All 72 decimals tested in the results section can be changed without the verifier noticing. So can a second, falsified copy of a table, a row placed just outside the markers, and a `manifest.json` replaced by `{}`. Round 7's A6 asked for "every number in the text".

**Checked and correct:** the `shared_template` counts (43/43, 42/43), the tie and corroboration figures, and the statement that Fisher–Rao is not significantly better than cosine. Its "+0.4 pp" on HO2 is +0.33 before rounding, which is 2 questions of 600.

### G6 — Negation of a value is judged on the whole sentence (MEDIUM, not new)

Every reading is written as "{component} reported {metric} of {value} while the spare fan was not running." Accuracy on `contradiction_audit` falls from 88.3 / 74.2 / 66.7 to **0.0 / 0.0 / 0.0**, all abstentions. The claim is stored as "not 12 ms" (`auditor.py:1464`). "VexaCore34 could not be stopped; it reported latency of 12 ms" does the same.

### G7 — Metrics, names and dates (MEDIUM)

| Case | Result | New? |
|---|---|---|
| "Latency of H100?" with "H100 reported latency of 12 ms" | Abstains. `[A-Z]{1,4}\d{1,5}` is treated as a code, not a name. The same happens with H100 as a component | **Regression** |
| "Power of X?" when only *idle* power is known | Answers 5 W | No |
| Idle and peak both known, idle asked | Abstains | No |
| "Memory of the power unit used by X?" | Answers the **power** (35 W). The metric is chosen by list order, not by position | No |
| "Measured by the night shift on 2025-03-04" | Date lost, because "by" marks a deadline. The newer reading no longer wins | No |
| Three links deep, asked in plain words | Answers from the second link, because the count is capped at 2 | No |

### G8 — Word order still matters slightly (LOW)

Renaming or reordering documents changes 5 to 10 of 600 answers per split, all in the boilerplate and decoy regimes. Accuracy moves by at most 0.4 points. With all documents read, nothing changes. This is a tie-break in retrieval, so it needs a sentence in the docs rather than a fix.

### G9 — Edited copies still count as sources (MEDIUM)

Corroborated chains in `lexical_decoy_trap`, HO / HO2. Each copy repeats the *false* link.

| Copies of the false link | v0.8.0 | v0.7.0 agent |
|---|---|---|
| None added | 73.8 / 64.8 | 49.2 / 55.6 |
| One forwarded with a wrapper | 53.8 / 44.4 | 44.6 / 55.6 |
| **Two forwarded with different wrappers** | **38.5 / 35.2** | 33.8 / 51.9 |
| One with a new date | 38.5 / 37.0 | – |

Two wrappers around the same text are less than 90% similar to each other, so complete-link clustering keeps them apart and they outvote the truth. The opposite error exists too: two dated reports filled in on the same form are merged into one source. Overlap in one direction (is one text mostly *contained* in the other?) would separate wrappers from forms. This was not prototyped.

### G10 — Pages that cover several systems (MEDIUM, not new)

A Markdown page titled "Bench summary", with long sections "VexaCore34" and "NovaChip55", stores both values under the system **"Bench summary"**. Chunking carries the first heading, not the nearest one. Also:
- `| Chip | Latency |`: the row is stored under the page title, with the chip's name as the metric.
- `| System | Latency (ms) |`: the metric becomes `latency_ms` and the value loses its unit, so it can't be compared with other pages.
- "- latency: 12 ms (was 90 ms)": the whole text becomes the value.

### G11 — Smaller items (LOW)

- `ecnlp_detect_contradictions` on an empty directory returns zero contradictions with `isError: false`. The other two tools report an error.
- A query with `token_budget = 1` reads a 9-token document and answers. The audit tool respects the budget.
- 5,000 *distinct* readings take 20.7 s, because the cost grows with the square of the number of distinct values or faster. The README's "< 0.1 s" holds for few distinct values.
- "VexaCore34 should reach latency of 5 ms" is stored as a measurement.
- `run_benchmark.py` still prints older version names.

### Active auditor (Table 4)

- Table 4 reproduces. At 45% of the budget `c_q_active` makes 0.97 / 1.20 correct resolutions per corpus. Reading everything gives 1.83 / 2.30.
- It is not significantly better than `longest_first` at that budget (p = 0.061 / 0.251) or than `tfidf_novelty` on HO2 (p = 0.053). The README says so correctly.
- The Fisher–Rao term isn't shown to help: replaced by plain cosine, correct resolutions are 0.90 / 1.23 against 0.97 / 1.20.
- **Using only the bridge term reads far less boilerplate** (0.6% / 0.3%, against 18.3% / 18.4%) and finds more distinct claims (21.8 / 21.9 against 17.9 / 17.7). On correct resolutions it is equal on HO (1.00) and much worse on HO2 (0.50). This simple baseline belongs in Table 4.

---

## 4. Remediation plan

### 4a. Prototypes

All seven were applied together to a copy of v0.8.0. All 85 tests still pass. HO / HO2.

| Prototype | Probe | Before | After |
|---|---|---|---|
| **P1.** Search for link negation only up to the later entity | `neg_scope`, chains | 64.4 / 72.2 | **100.0 / 98.9** |
| **P2.** "May" next to a date or after "in", "of", "since" is a month | Link dated May | 43.3 / 17.8 | **100.0 / 98.9** |
| **P3.** A passive status needs a reading as its subject, and not "earlier" or "previous" ones | G1, all three sentences | 0.0 / 0.0 | **74.2 / 66.7** (equal to base) |
| **P4.** Ignore negation in a "while", "when" or "although" clause after the value | G6 | 0.0 / 0.0 | **71.7 / 61.7** |
| **P5.** Skip asides; "is a … to", "was preferred to", "lost to" are not links | G3, aside and five false links | 43.3 / 17.8 and 0 / 0 | **100.0 / 98.9** each |
| **P6.** No winner until both sides are known | G4, one value missing | 23.3 / 26.7 | **100.0 / 100.0** |
| **P7.** Drop a leading adjunct; count "that carries X", "X is mounted in", "whatever X runs on" | G2, five of the one-link questions | 0 / 0 | **100 / 100** each |

**Costs and limits**
- **Published score: 90.2 / 87.2 → 88.8 / 85.5.** P6 alone accounts for all of it: run alone, it gives identical numbers on base, S7 links and S8 links. The points lost are the lucky guesses, and 8 / 9 wrong answers go with them.
- **P7 isn't a solution.** S7 questions rise to 64.8 / 65.7 and S8 questions to 66.8 / 63.7. That is still below v0.7.0 (70.0 / 71.7 and 74.5 / 71.7). "Last year" still fails.
- **P7 also has a cost.** "The chip that runs the subsystem of {root}" goes from 30 abstentions to 15 wrong answers of 30 on HO (14 on HO2), because only one of its two links is counted.
- **P7's S8 figure is optimistic.** The first drafts of two public question probes were close to S8 wordings, and P7 was written against them. They were replaced and everything was rerun before publication. The S7 figure is the fairer one.
- **P3 to P5 are still word rules.** They fix the published probes, not the class of problem. The S7 and S8 link forms stay lost.
- "The 90 ms reading was superseded by the 12 ms reading" still leads to abstention, and a lone retracted reading is still answered.

### 4b. Actions, in priority order

| # | Action | Where | Accept when |
|---|---|---|---|
| **B1** | **Resolve what was withdrawn (G1).** Parse a status sentence into (subject, verb, by-phrase). Apply it only if the subject is a reading, and choose the target by its value, date or "earlier". Otherwise record nothing. A retracted claim with no replacement leads to abstention. Start from P3 | `auditor.py:54–77, 1746–1830` | Ten new sentences about another object, or about earlier readings, each change accuracy by ≤ 2 points on every split. A lone retracted reading abstains |
| **B2** | **Replace the pattern count in the question parser (G2).** Strip adjuncts, find the noun phrase that owns the metric, and follow its modifiers to the root. If the parse is uncertain, say so, and use the links actually found as evidence. Start from P7 | `rag_agent.py:512–603, 640–760` | At least 85% on `clean_multihop` with question wording written by someone who hasn't seen the parser. No fewer correct answers than v0.7.0 on S7 and S8 questions |
| **B3** | **Keep held-out wording away from the code's author (G2).** Have someone else write the next HO2 questions and links. Publish only a hash in the pre-registration and add the file in the results commit. Remove held-out templates from docstrings. Describe current HO and HO2 wording as "known to the author" | `benchmark.py`, `preregistration.json`, docstrings | A script finds no phrase from a held-out template in `src/`, apart from `benchmark.py` |
| **B4** | **Don't guess comparisons (G4).** Apply P6. Report Rule-Only and wrong answers next to accuracy. Add a score that charges for wrong answers, for example correct − wrong | `rag_agent.py:1353–1359`, Tables 1 and 2 | One side missing → 100% abstain. The gate and Rule-Only differ only where EU carries information |
| **B5** | **Fix the two-way bootstrap (G5.1).** Use one shared function for the abstention rule in the scorer, tuner and bootstrap | `analysis.py:179, 258, 285`; `thresholds.py:147` | A test: if two gates agree on every record, both intervals are exactly [0, 0] |
| **B6** | **Fix links (G3).** Apply P1, P2 and P5. Then judge a clause by its main verb, not by a listed word anywhere in it. Correct the README's explanation of `neg_scope` | `auditor.py:741–760, 977–1031, 1202–1217` | `neg_scope` within 2 points of base. Month names and asides change nothing. Ten new "X is … to Y" sentences create no link |
| **B7** | **Scope value negation to its clause (G6).** Apply P4 and extend it to clauses before the value | `auditor.py:1464` | An unrelated negated clause before or after the value costs ≤ 2 points |
| **B8** | **Correct the claims (G5.2–G5.5).** Use AURC within a policy. Give the like-for-like gain. Run an ablation or drop "drive the jump". Recompute the auditor ablations on the current version | `README.md:63, 117, 140, 176, 199`; `LESSONS_LEARNED.md:25, 41` | Each causal claim names its ablation and version |
| **B9** | **Generate the prose numbers too (G5.6).** Insert them from JSON through markers, or list them with their JSON path. Reject duplicate blocks and check the manifest's contents | `experiments/verify_readme_tables.py` | Changing any decimal in the results section fails the check |
| **B10** | **Metrics, names, dates (G7).** Prefer the metric closest to the question's head. Match qualifiers such as idle, peak and target on both sides. Accept a code-like name when it is the subject of a reading. Treat "by" as a deadline only after "due" or "expected" | `auditor.py:538, 545`; `rag_agent.py:481, 640` | One test per row of G7 |
| **B11** | **Count contained copies as one source (G9).** Compare how much of the shorter text is contained in the longer, ignoring the claim sentence. If that is unclear, raise uncertainty and don't add a vote | `rag_agent.py:880–920` | Adding one or two wrapped copies costs ≤ 5 points. Two dated reports on one form stay two |
| **B12** | **Nearest heading and table units (G10), and the items in G11** | `auditor.py:1363–1451, 2698–2761`; `mcp_server.py` | One test per case |

**If only three things are done: B1, B4 and B5.** They are small and remove the worst errors. B2 and B3 matter most for the scientific claim, and need new data as well as code.

---

## 5. What was not tested

- No corpus of real documents. All results come from the generator, its variations and small hand-made examples.
- The claim-level conflict rule was tested on few cases. Two legitimate components for one system were not tested at generator level.
- The list of probes isn't a sample of natural language. The zeros show that failures exist, not how often they would occur in practice.
- The prototypes were measured mostly on the probes that led to them. The S7 and S8 figures, the Round-7 probes and the 85 tests are the exceptions.
- MCP was tested over stdio only, with one client at a time. The installer was not run.
- Prose p-values were not all recomputed. Table contents were checked against the JSON, and the archives were regenerated.

---

## Appendix A. Reproduction

Nothing here writes to the repo. The held-back families load through environment variables and are not included. Without them, every mode except `S4_*` to `S8_*` still runs.

**Setup**

```bash
mkdir -p /tmp/ecnlp_audit_r8/{probes,logs} && cd /tmp/ecnlp_audit_r8
git clone <repo> repo  && git -C repo checkout v0.8.0
git clone <repo> repro && git -C repro checkout 38da0fa            # full rerun
git clone <repo> repo_v07x && git -C repo_v07x checkout v0.7.0     # v0.7.0 agent, v0.8.0 generator
git -C repo_v07x show 76bdb0c:src/epistemic_curiosity_nlp/benchmark.py > repo_v07x/src/epistemic_curiosity_nlp/benchmark.py
git clone <repo> repo_proto && git -C repo_proto checkout v0.8.0   # then apply A2
export PYTHONPATH=$PWD/repo/src:$PWD/probes OMP_NUM_THREADS=1 PROCS=4
cd repo && PY=<repo>/.venv/bin/python
```

For the other versions, copy the scripts, change the path in the `assert` of `h.py` and `m1.py`, and put that clone's `src` first on the path. `m2.py`, `b2.py` and most of `b1.py`, `b3.py`, `b4.py`, `b5.py`, `m1.py`, `sec.py` and `scale.py` are Round 7's scripts with new paths. They are printed in [`recommendations7.md`](recommendations7.md), Appendix A1, and aren't repeated here.

| Finding | Command (in `repo/`, as `$PY ../probes/…`) |
|---|---|
| §1a | `repro.sh` (Stages 1 and 2, then `cmp`) ; `pytest -o addopts= -q` ; `fals8.py` |
| §1b | `b1.py contra`, `contra_new`, `chain`, `lex` ; `b3.py n1`, `n2`, `n3` ; `b4.py parity`, `gate` ; `m1.py` ; `m2.py` |
| §2 | `s8.py full`, `status`, `neg`, `forms`, `qforms` (held-back files needed) |
| G1, G6 | `n1.py status` ; `mi.py` |
| G2 | `n1.py one`, `deep`, `lat` ; `vis.py` |
| G3 | `n1.py links`, `false` ; `b1.py chain` |
| G4 | `st.py` ; `n1.py drop` |
| G5 | `st.py`, `vis.py`, `fals8.py` ; `b5.py tables`, `ablate`, `shared` |
| G7, G10 | `mi.py` ; `m1.py` |
| G8, G9 | `b5.py order` ; `n1.py copy` ; `b1.py lex` |
| G11 | `mf.py`, `sec.py`, `sc2.py 5000`, `scale.py 5000` |
| Active auditor | `b5.py active`, `ablate` |
| §4a | the same commands in `repo_proto` |

### A1. Scripts

<details><summary><code>repro.sh</code> — Two-stage rerun and comparison</summary>

````bash
#!/usr/bin/env bash
set -euo pipefail
C=/tmp/ecnlp_audit_r8/repro; PY=<repo>/.venv/bin/python
cd "$C"; [ "$(pwd -P)" = "$C" ] || exit 9
git checkout -q 38da0fa
export PYTHONPATH=$C/src PYTHONDONTWRITEBYTECODE=1
$PY -c "import epistemic_curiosity_nlp as e; print(e.__file__)"
cp preregistration.json ../prereg_committed.json
A="--results-dir $C/results --prereg-path $C/preregistration.json --seeds 30 --queries-per-seed 4 --max-steps 5 --budget 1200 --auditor-budget-fraction 0.45"
$PY experiments/run_benchmark.py --stage dev $A > ../dev.log 2>&1
cp results/runs_dev_tuning.jsonl.gz ../dev_tuning_rerun.gz
diff ../prereg_committed.json preregistration.json > ../prereg.diff || true
git checkout -q preregistration.json results; git status --short > ../status_before_heldout.txt
$PY experiments/run_benchmark.py --stage heldout $A > ../held.log 2>&1
$PY experiments/run_perturbation_probes.py --prereg-path $C/preregistration.json --out $C/results/perturbation_probes.json > ../probes.log 2>&1
echo DONE
````

</details>

<details><summary><code>h.py</code> — Harness</summary>

````python
"""Round-8 harness (extends Round 6/7): in-process perturbations of generated corpora; nothing in the repo is modified."""
import dataclasses, importlib.util, json, os, pathlib, re, sys
from collections import defaultdict
from multiprocessing import Pool
import numpy as np
from epistemic_curiosity_nlp import benchmark as bm, rag_agent as ra
from epistemic_curiosity_nlp.thresholds import load_preregistered_thresholds
from epistemic_curiosity_nlp.types import Document
assert "ecnlp_audit_r8/repo" in ra.__file__
TH = load_preregistered_thresholds(); PROCS = int(os.environ.get("PROCS", "8"))
OFF = {"dev": 0, "heldout": 1000, "heldout2": 2000}; HO = ("heldout", "heldout2")
M = ("fisher_rao_retrieval_rag", "committee_plus_sheaf", "logtoku_dirichlet_rag", "entropy_only_rag", "c_q_hybrid_curiosity")
ORIG = {s: dict(L=getattr(bm, f"LINK_FORMS_{s.upper()}"), V=getattr(bm, f"VALUE_FORMS_{s.upper()}"), F={k: tuple(v) for k, v in getattr(bm, f"TEMPLATE_FAMILIES_{s.upper()}").items()}) for s in OFF}
VC = bm._format_value_claim
def _load(p):
    if not p or not os.path.exists(p): return None
    sp = importlib.util.spec_from_file_location(pathlib.Path(p).stem, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
S4, S5, S6, S7, S8 = (_load(os.environ.get(f"ECNLP_SEALED_R{k}")) for k in (4, 5, 6, 7, 8))
import zlib
LC = bm._format_link_claim
def _wide(idx, key, n): return (idx + 4 * (zlib.crc32(key.encode()) % max(1, n // 4))) % n  # the generator draws 0..3; reach all forms of longer families
def lc_wide(split, idx, root, bridge):
    f = getattr(bm, f"LINK_FORMS_{split.upper()}"); return f[_wide(idx, root, len(f))].format(root=root, bridge=bridge)
def num(v): m = re.match(r"([\d.,]+)(.*)", v); return float(m.group(1).replace(",", "")), m.group(2).strip()
def alt(v):
    n, u = num(v)
    if not u: return str(int(n) - 3)
    a = n * 1.25 if u != "%" else n - 12
    return f"{int(round(a))}%" if u == "%" else f"{int(round(a))} {u}"
def vc_alt(split, idx, bridge, pred, val):
    f = getattr(bm, f"VALUE_FORMS_{split.upper()}"); return f[_wide(idx, bridge, len(f))].format(bridge=bridge, pred=pred, val=val, alt=alt(val))
def setup(split, mode):
    U, o = split.upper(), ORIG[split]; parts = mode.split("+")
    setattr(bm, f"LINK_FORMS_{U}", o["L"]); setattr(bm, f"VALUE_FORMS_{U}", o["V"]); bm._format_value_claim = VC; bm._format_link_claim = LC; fam = dict(o["F"])
    for p in parts:
        S = {"S4": S4, "S5": S5, "S6": S6, "S7": S7, "S8": S8}.get(p[:2]); k = {"S4": "D", "S5": "E", "S6": "F", "S7": "G", "S8": "H"}.get(p[:2])
        if S and p.endswith("_link"): setattr(bm, f"LINK_FORMS_{U}", getattr(S, f"LINK_{k}")); bm._format_link_claim = lc_wide
        elif S and p.endswith("_val"): setattr(bm, f"VALUE_FORMS_{U}", getattr(S, f"VAL_{k}")); bm._format_value_claim = vc_alt
        elif S and p.endswith("_echo"): fam["non_resolving_echo"] = getattr(S, f"ECHO_{k}")
        elif p == "S6_neg": fam["negated_link"] = S6.NEG_F
        elif p == "S6_com": fam["comention"] = S6.COMENTION_F
        elif p == "S7_neg": fam["negated_link"] = S7.NEG_G
        elif p == "S7_com": fam["comention"] = S7.COMENTION_G
        elif p == "S8_neg": fam["negated_link"] = S8.NEG_H
        elif p == "S8_com": fam["comention"] = S8.COMENTION_H
        elif p == "norein": fam["hop1"] = tuple(re.sub(r"\{root\}", "the platform", re.sub(r"\{bridge\}", "the component", t)) for t in o["F"]["hop1"])
        elif p == "com_rein": fam["comention"] = tuple(t + " Both {e1} and {e2} were listed on the same visitor sheet." for t in o["F"]["comention"])
        elif p == "neg_contr": fam["negated_link"] = ("{root} doesn't use {other}.", "{root} isn't built on {other}.", "{root} hasn't used {other} since spring.", "{root} won't run on {other}.")
        elif p == "neg_rein": fam["negated_link"] = tuple(t + " The audit compared {root} and {other} at length." for t in o["F"]["negated_link"])
        elif p == "fromto": bm._format_value_claim = vc_alt; setattr(bm, f"VALUE_FORMS_{U}", ("{bridge} moved {pred} from {alt} to {val}.",) * 4)
        elif p == "the_mod": setattr(bm, f"LINK_FORMS_{U}", ("{root} uses the {bridge} module.",) * 4)
        elif p == "use_and": setattr(bm, f"LINK_FORMS_{U}", ("{root} uses {bridge} and a spare fan.",) * 4)
        elif p == "neg_scope":  # true links gain an unrelated negated relative clause
            setattr(bm, f"LINK_FORMS_{U}", tuple(f[:-1] + ", and the setup does not need manual tuning." for f in o["L"]))
    d = getattr(bm, f"TEMPLATE_FAMILIES_{U}"); d.clear(); d.update(fam)
SHEET = "This sheet was produced by the site reliability group. Readings were taken on the standard bench with the standard harness after the usual warm-up period and were entered into the shared register by the duty engineer."
SHEETS = (SHEET, "Numbers on this page come from the evening rotation, who ran the bench as scheduled, wrote everything down by hand, and typed it in the next morning before the daily meeting started.",
  "For background, the instrument room was booked for two hours, one operator was present, and the output was copied to the group drive together with photographs of the front panel.",
  "Anyone who needs the raw traces can ask the archive desk, which keeps them for five years on tape in the basement together with the maintenance diaries of every cabinet.")
def w(d, t): return dataclasses.replace(d, text=t, tokens=len(t.split()))
OLD_ADD = {"old_ent": "The {b} reading was superseded.", "old_val": "The {v} figure was later retracted.", "old_author": "The authors have retracted this result."}
NEW_ADD = {"new_rack": "This rack was previously withdrawn from service.", "new_it": "It is a pity that the old test rig was withdrawn.", "new_neg_ret": "This value has not been retracted.", "new_notsup": "This reading was never superseded.", "new_over": "Results are averaged over 5 runs."}
def _q3(q): return q.question.replace("underlying hardware component", "component behind the component") if "underlying" in q.question else q.question
def _q1(q): return q.question.replace("subsystem used by", "subsystem underlying") if "subsystem used by" in q.question else q.question
Q_EDIT = {"q_deep2": _q3, "q_und": _q1, "q_power": lambda q: q.question.replace("subsystem used by", "subsystem powering").replace("underlying hardware component used by", "underlying hardware component powering").replace("platform that", "platform on which").replace(" operates on?", " operates?")}
_TR = {}
def _tm(split, fam, q):
    for f in ORIG[split]["F"][fam]:
        x = _TR.setdefault(f, re.compile("^" + re.sub(r"\\\{\w+\\\}", ".+?", re.escape(f)) + "$"))
        if x.match(q.question): return True
    return False
def role(split, q):
    if q.query_type == "comparison": return "cmp"
    for r, f in (("latest", "q_latest"), ("year", "q_year"), ("deep", "q_deep"), ("one", "q_one")):
        if _tm(split, f, q): return r
    raise ValueError(q.question)
def cmpdir(split, q): return "lower" if _tm(split, "q_cmp_low", q) else "higher"
PQ = {}  # public question rewordings: name -> {role: template}
CONV = {"ms": ("s", 1e-3), "W": ("kW", 1e-3), "GB": ("TB", 1/1024), "GB/s": ("MB/s", 1024)}
def perturb(split, seed, docs, qs, mode):
    parts = set(mode.split("+")); rng = np.random.default_rng(seed + 66); docs = list(docs); n = [0]; bg = ORIG[split]["F"]["background"]
    def add(c, pre=""):
        t = bm._clean_spaces(bg[int(rng.integers(0, 4))].format(claim=c, date_clause=bm._format_date_clause(rng, bm._sample_date(rng, 2024, 1, 11))))
        docs.append(Document(f"doc_{900+n[0]}", f"Archive Record {900+n[0]}", t, len(t.split()))); n[0] += 1
    link = lambda a, b: bm._format_link_claim(split, int(rng.integers(0, 4)), a, b); val = lambda b, p, v: bm._format_value_claim(split, int(rng.integers(0, 4)), b, p, v)
    for i, q in enumerate(qs):
        if q.query_type not in ("inference", "temporal"): continue
        e = next((d for d in docs if d.kind == "evidence" and d.metadata.get("value") == q.gold_answer and d.doc_id in q.required_doc_ids), None)
        if e is None: continue
        root, b, pred, other = q.seed_entities[0], e.metadata["bridge"], e.metadata["predicate"], alt(q.gold_answer); X, R2 = f"QuorvaCore{41+i}", f"QuorvaNet{61+i}"
        h1b = next(d.metadata["bridge"] for d in docs if d.metadata.get("hop") == 1 and d.metadata.get("root") == root)
        if "ctrl" in parts: add(val(X, pred, other))
        if "root_own" in parts: add(val(root, pred, other))
        if "mid_own" in parts and h1b != b: add(val(h1b, pred, other))
        if "shared" in parts: add(link(R2, b)); add(val(R2, pred, other))
        if "neg2" in parts: add(f"{root} does not use {X}."); add(f"{root} no longer runs on {X}."); add(val(X, pred, other))
        if "com1" in parts: add(f"{root} was benchmarked alongside {X}."); add(val(X, pred, other))
        if "com2" in parts: add(f"{root} was benchmarked alongside {X}. The report lists {root} and {X} on facing pages."); add(val(X, pred, other))
        if "migr2" in parts: add(f"{root} was migrated away from {X}. The ticket names {root} and {X}."); add(val(X, pred, other))
        if "negc2" in parts: add(f"{root} doesn't use {X}. Vendors keep asking whether {root} will adopt {X}."); add(val(X, pred, other))
        if "veto" in parts: add(f"{root} does not use {h1b} in the visitor demo room.")
    for q in qs:
        if q.query_type == "comparison" and "cmp1" in parts: add("{} shares a rack row with {}.".format(*q.seed_entities))
        if q.query_type == "comparison" and "units" in parts:  # express ONE of the two values in another, equivalent unit
            ev = [d for d in docs if d.doc_id in q.required_doc_ids and d.metadata.get("value")]
            d = ev[int(rng.integers(0, 2))]; v, u = num(d.metadata["value"])
            if u in CONV:
                u2, k = CONV[u]; nv = f"{v*k:.6g} {u2}"; docs = [w(x, x.text.replace(d.metadata["value"], nv, 1)) if x.doc_id == d.doc_id else x for x in docs]
    by = defaultdict(list)
    for d in docs:
        if d.kind == "contradiction" and not d.metadata.get("non_resolving"): by[d.metadata["bridge"]].append(d)
    old = {min(v, key=lambda d: d.metadata["date"]).doc_id for v in by.values()}
    out = []
    for i, d in enumerate(docs):
        if d.doc_id in old:
            if "old_sup" in parts: d = w(d, d.text + " This reading was later superseded.")
            if "old_retr" in parts: d = w(d, d.text + " This reading was later retracted.")
            if "old_retr_f" in parts: d = w(d, re.sub(r"^(.*?\.)(\s)", r"\1 This reading was later retracted. ", d.text, count=1))
            if "next_rev" in parts: d = w(d, d.text + " The next routine review is due 2026-03-01.")
            if "S6_dep" in parts: d = w(d, d.text + " " + S6.DEPRECATED_F[seed % 4])
            if "S8_dep" in parts: d = w(d, d.text + " " + S8.DEPRECATED_H[seed % 4])
            if "S7_dep" in parts: d = w(d, d.text + " " + S7.DEPRECATED_G[seed % 4])
            b0, v0 = d.metadata["bridge"], d.metadata["value"]
            for k, t in OLD_ADD.items():
                if k in parts: d = w(d, d.text + " " + t.format(b=b0, v=v0))
        if d.kind == "resolution":
            if "res_pass" in parts: d = w(d, d.text + " The earlier figures have been superseded.")
            if "res_cable" in parts: d = w(d, d.text + " The old rack cabling was superseded by fibre.")
            if "res_act" in parts: d = w(d, d.text + " This supersedes the earlier figures.")
            if "S8_prior" in parts: d = w(d, d.text + " " + S8.PRIOR_H[seed % 4])
            if "S7_prior" in parts: d = w(d, d.text + " " + S7.PRIOR_G[seed % 4])
            b0, v0 = d.metadata["bridge"], d.metadata["value"]
            for k, t in NEW_ADD.items():
                if k in parts: d = w(d, d.text + " " + t.format(b=b0, v=v0))
        if d.kind in ("contradiction", "resolution") and ("sheet1" in parts or "sheet4" in parts):
            cut = re.match(r"(.*?\.)\s+((?:Dated|Recorded on|Logged|Filed|Issued in)[^.]*?\d{2,4}\.)?", d.text)
            j = 0 if "sheet1" in parts else {"resolution": 3}.get(d.kind, 2 if d.metadata.get("non_resolving") else (0 if d.doc_id in old else 1))
            d = w(d, bm._clean_spaces(f"{cut.group(1)} {cut.group(2) or ''} {SHEETS[j]}"))
        out.append(d)
    docs = out
    if "corr_rm" in parts: docs = [d for d in docs if not d.metadata.get("corroboration")]
    if "fc_light" in parts:  # lightly edited copies of the false-link doc instead of verbatim ones
        for d in [d for d in docs if d.metadata.get("false_chain") and "wrong_value" not in d.metadata and not d.metadata.get("verbatim_copy")]:
            t = "Forwarded from the operations mailing list for information. " + d.text + " Please reply to the thread with any questions about this message."
            docs.append(Document(f"doc_{900+n[0]}", f"Archive Record {900+n[0]}", t, len(t.split()), kind="lexical_decoy", metadata=d.metadata)); n[0] += 1
    if "fc_redate" in parts:  # verbatim copy of the false-link doc, only its date clause is re-stamped
        for d in [d for d in docs if d.metadata.get("false_chain") and "wrong_value" not in d.metadata and not d.metadata.get("verbatim_copy")]:
            t = re.sub(r"(?:Dated|Recorded on|Logged|Filed|Issued in) [^.]*?\d{2,4}\.", "Dated 2024-12-19.", d.text, count=1)
            assert t != d.text, d.text
            docs.append(Document(f"doc_{900+n[0]}", f"Archive Record {900+n[0]}", t, len(t.split()), kind="lexical_decoy", metadata=d.metadata)); n[0] += 1
    for S_, g_ in ((S7, "S7_q"), (S8, "S8_q")):
        if g_ not in parts: continue
        nq = []
        for i, q in enumerate(qs):
            a = q.seed_entities; p = q.metadata["predicate"]; k = (seed + i); r = role(split, q)
            if r == "cmp": L_ = S_.Q_CMP[cmpdir(split, q)]; t = L_[k % len(L_)].format(a=a[0], b=a[1], pred=p)
            else: t = {"latest": S_.Q_LATEST, "year": S_.Q_YEAR, "deep": S_.Q_DEEP, "one": S_.Q_ONE}[r][k % 4].format(root=a[0], pred=p)
            nq.append(dataclasses.replace(q, question=t))
        qs = nq
    for g_, T_ in PQ.items():
        if g_ in parts: qs = [dataclasses.replace(q, question=T_[role(split, q)].format(root=q.seed_entities[0], pred=q.metadata["predicate"])) if role(split, q) in T_ else q for q in qs if g_[0] != "!" or role(split, q) in T_]
    for k, f in Q_EDIT.items():
        if k in parts: qs = [dataclasses.replace(q, question=f(q)) for q in qs]
    if "q_cost" in parts: qs = [dataclasses.replace(q, question=q.question.replace(q.metadata["predicate"], "purchase cost"), gold_answer=None, answer_aliases=()) for q in qs if q.query_type == "inference"]
    return docs, qs
def job(a):
    split, reg, seed, mode, methods = a; setup(split, mode)
    docs, qs = bm.generate_benchmark_instance(reg, seed, 4, template_split=split); docs, qs = perturb(split, seed, docs, qs, mode)
    idx = ra.HybridFisherRaoIndex(docs, seed=seed); out = []
    for m in methods:
        for q in qs:
            idx.reset_online_state(); r = ra.run_rag_episode(m, docs, q, seed, max_steps=5, token_budget=1200, index=idx, thresholds=TH)
            out.append((m, reg, q.query_type, bool(q.metadata.get("is_link_tie")), q.metadata, int(r.calibrated_correct), int(r.wrong_answered), r.final_epistemic, r.trace, q.seed_entities, seed))
    return out
def run(specs, methods=M[:1], regs=bm.REGIMES, n=30, filt=None, cols=None, splits=HO, out=sys.stdout):
    """specs: list of modes. prints acc (ok/abstain-not-ok/wrong)."""
    with Pool(PROCS) as p:
        for mode in specs:
            for s in splits:
                rows = [x for part in p.imap_unordered(job, [(s, g, k, mode, methods) for g in regs for k in range(OFF[s], OFF[s] + n)], chunksize=2) for x in part]
                for m in methods:
                    c = {}
                    for g in (*regs, "macro"):
                        x = [r for r in rows if r[0] == m and g in (r[1], "macro") and (filt is None or filt(r))]
                        if x: k, wr = sum(r[5] for r in x), sum(r[6] for r in x); c[g] = f"{g[:10]}={100*k/len(x):5.1f} ({k}/{len(x)-k-wr}/{wr})"
                    if len(regs) == 1: c.pop("macro", None)
                    print(f"  {s:8s} {mode:18s} {m[:20]:20s} " + "  ".join(c.values()), flush=True, file=out)
CH = lambda r: r[2] in ("inference", "temporal"); CMP = lambda r: r[2] == "comparison"
````

</details>

<details><summary><code>n1.py</code> — New generator-level probes</summary>

````python
"""R8 new generator-level probes. Public wordings only. usage: n1.py <job>"""
import sys, h
from h import *
CM=("clean_multihop",); CA=("contradiction_audit",); LD=("lexical_decoy_trap",); AL=("dev",)+HO
NEW_ADD.update(n_earlier="Earlier {b} readings have been superseded.", n_brochure="The {b} brochure was withdrawn.", n_travel="The team withdrew the travel claims.", n_badge="The visitor badge policy was withdrawn.")
LK={"l_june":"{root} uses {bridge} as of June 2025.","l_may":"{root} uses {bridge} as of May 2025.","l_bench":"{root}, benchmarked in March, runs on {bridge}.","l_plain":"{root} runs on {bridge}.","l_cfirst":"{bridge} powers {root}.","l_cfirst_neg":"{bridge} powers {root}, and the setup does not need manual tuning.","l_ufirst_neg":"{root} uses {bridge}, and the setup does not need manual tuning."}
VL={"v_plain":"{bridge} reported {pred} of {val}.","v_fan":"{bridge} reported {pred} of {val} while the spare fan was not running.","v_may":"{bridge} reported {pred} of {val} in May 2025."}
FL={"f_ctrl":"{r} stood in the same hall as {x}.","f_alt":"{r} is an alternative to {x}.","f_pred":"{r} is the predecessor of {x}.","f_succ":"{r} is the successor to {x}.","f_pref":"{r} was preferred to {x}.","f_lost":"{r} lost to {x}.","f_sim":"{r} is similar to {x}.","f_ship":"{r} was shipped with a brochure for {x}."}
_s=h.setup
def setup2(split,mode):
    _s(split,mode); U=split.upper()
    for p in mode.split("+"):
        if p in LK: setattr(bm,f"LINK_FORMS_{U}",(LK[p],)*4)
        if p in VL: setattr(bm,f"VALUE_FORMS_{U}",(VL[p],)*4)
h.setup=setup2
_p=h.perturb
def perturb2(split,seed,docs,qs,mode):
    docs,qs=_p(split,seed,docs,qs,mode); parts=mode.split("+"); docs=list(docs); qs=list(qs); n=950
    for p in parts:
        if p in FL:
            for i,q in enumerate(qs):
                if q.query_type not in("inference","temporal"): continue
                e=next((d for d in docs if d.kind=="evidence" and d.metadata.get("value")==q.gold_answer and d.doc_id in q.required_doc_ids),None)
                if e is None: continue
                X=f"QuorvaCore{41+i}"
                for t in (FL[p].format(r=q.seed_entities[0],x=X)+" Dated 2024-05-05.",f"{X} reported {e.metadata['predicate']} of {alt(q.gold_answer)}. Dated 2024-05-06."):
                    docs.append(Document(f"doc_{n}",f"Archive Record {n}",t,len(t.split()))); n+=1
        if p=="fc_two":
            for d in [d for d in docs if d.metadata.get("false_chain") and "wrong_value" not in d.metadata and not d.metadata.get("verbatim_copy")]:
                for a,b in (("Forwarded from the operations mailing list for information.","Please reply to the thread with any questions about this message."),("Shared again by the night shift lead for anybody who missed it.","Contact the help desk if the attachment does not open on your laptop.")):
                    t=f"{a} {d.text} {b}"; docs.append(Document(f"doc_{n}",f"Archive Record {n}",t,len(t.split()),kind="lexical_decoy",metadata=d.metadata)); n+=1
        if p=="cmp_drop":
            nq=[]
            for q in qs:
                if q.query_type!="comparison": continue
                ev=[d for d in docs if d.doc_id in q.required_doc_ids and d.metadata.get("value")]
                if len(ev)<2: continue
                k=ev[seed%2].text; ent=ev[seed%2].metadata.get("bridge"); pr=q.metadata["predicate"]
                docs=[d for d in docs if not(d.metadata.get("value") and d.metadata.get("bridge")==ent and d.metadata.get("predicate")==pr) and d.text!=k]
                nq.append(dataclasses.replace(q,gold_answer=None,answer_aliases=()))
            qs=nq
    return docs,qs
h.perturb=perturb2
ONE={"!q0":"What is the {pred} of the subsystem used by {root}?","!q_carry":"What {pred} does the module that carries {root} have?","!q_mount":"What is the {pred} of the cabinet {root} is mounted in?","!q_during":"During the acceptance test, what was the {pred} of the subsystem used by {root}?","!q_accord":"According to the datasheets, what is the {pred} of the subsystem used by {root}?","!q_lasty":"What was the {pred} of the subsystem used by {root} last year?","!q_under":"Under the standard load, what is the {pred} of the subsystem used by {root}?","!q_recent":"What is the most recent {pred} of the subsystem used by {root}?","!q_tellme":"How much {pred} do we get from whatever {root} runs on?"}
DEEP={"!d0":"What is the {pred} of the hardware underlying the subsystem used by {root}?","!d_chip":"What {pred} does the chip that runs the subsystem of {root} have?","!d_two":"Two links down from {root}, what is the {pred}?"}
LAT={"!t0":"What is the latest {pred} of the subsystem used by {root}?","!t_cur":"What is the current {pred} of the subsystem used by {root}?","!t_now":"What is the {pred} of the subsystem used by {root} now?","!t_which":"Which {pred} reading for the subsystem used by {root} is the most recent?","!t_new":"What is the newest {pred} figure for the subsystem used by {root}?","!t_currently":"What is the {pred} of the subsystem used by {root} currently?"}
for D_,r in ((ONE,"one"),(DEEP,"deep"),(LAT,"latest")):
    for k,t in D_.items(): PQ[k]={r:t}
J={"status":lambda:run(["base","n_earlier","n_brochure","n_travel","n_badge","v_plain","v_fan","v_may"],regs=CA,splits=AL),
 "links":lambda:run(list(LK),regs=CM,filt=CH,splits=AL),
 "false":lambda:run(list(FL),regs=CM,filt=CH,splits=AL),
 "one":lambda:run(list(ONE),regs=CM,splits=AL), "deep":lambda:run(list(DEEP),regs=CM,splits=AL), "lat":lambda:run(list(LAT),regs=CA,splits=AL),
 "copy":lambda:run(["base","fc_light","fc_two"],regs=LD,filt=CH,splits=AL),
 "drop":lambda:run(["cmp_drop"],methods=("fisher_rao_retrieval_rag","committee_plus_sheaf","entropy_only_rag"),regs=CM,splits=AL)}
if __name__=="__main__": J[sys.argv[1]]()
````

</details>

<details><summary><code>mi.py</code> — New few-document checks</summary>

````python
"""R8 micro probes: extraction, ingestion, single documents."""
import io,sys,contextlib,pathlib,shutil
with contextlib.redirect_stdout(io.StringIO()): from m1 import *
import m1
from epistemic_curiosity_nlp import auditor as au

def E(s): print(f"  {s!r:110.110s} -> {ex(s)}")
print("== single documents"); m1.bad=m1.tot=0
show("only reading, retracted on the same page","ABSTAIN",NQ,["VexaCore34 reported latency of 12 ms. This reading was later retracted."])
show("only reading, 'withdrawn in May 2025'","ABSTAIN",NQ,["VexaCore34 reported latency of 12 ms. This reading was withdrawn in May 2025."])
show("old retracted in May, new page (no 'latest')","12 ms",NQ,[O+" This reading was superseded in May 2024.",N])
show("old retracted in June, new page (control)","12 ms",NQ,[O+" This reading was superseded in June 2024.",N])
show("correction names both values on the new page","12 ms",NQ,[O,N+" The 90 ms reading was superseded by the 12 ms reading."])
show("target vs measured","12 ms",NQ,["Latency target for VexaCore34: 5 ms.","VexaCore34 reported latency of 12 ms."])
show("'power' asked, only idle power known","ABSTAIN","What is the power of VexaCore34?",["VexaCore34 reported idle power of 5 W."])
show("'by the night shift on <date>' keeps its date","12 ms",LQ,[O,"VexaCore34 reported latency of 12 ms. Measured by the night shift on 2025-03-04."])
show("'memory of the power unit' metric","64 GB","What is the memory of the power unit used by OrionNet12?",["OrionNet12 uses VexaCore34.","VexaCore34 reported memory of 64 GB.","VexaCore34 reported power of 35 W."])
show("GPU-style name H100","12 ms","What is the latency of H100?",["H100 reported latency of 12 ms."])
show("H100 as component","12 ms","What is the latency of the subsystem used by OrionNet12?",["OrionNet12 uses H100.","H100 reported latency of 12 ms."])
print("  bad",m1.bad,"of",m1.tot)
print("== extraction")
for s in ("H100 reported latency of 12 ms.","The H100 in OrionNet12 reported latency of 12 ms.","RTX4090 reported power of 450 W.","Measured by the night shift on 2025-03-04, VexaCore34 reported latency of 12 ms.","VexaCore34 reported latency of 12 ms while the spare fan was not running.","The fan was not running when VexaCore34 reported latency of 12 ms.","VexaCore34 could not be stopped; it reported latency of 12 ms.","# Bench\n\n| Chip | Latency |\n|---|---|\n| VexaCore34 | 12 ms |\n","# Bench\n\n| System | Latency (ms) |\n|---|---|\n| VexaCore34 | 12 |\n","# VexaCore34\n- latency: 12 ms (was 90 ms)\n","# VexaCore34\n- latency: 12 ms over 3 runs\n"): E(s)
import tempfile
from epistemic_curiosity_nlp import mcp_server
ld=au.load_documents_from_paths if hasattr(au,"load_documents_from_paths") else mcp_server.load_documents_from_paths
d=pathlib.Path(tempfile.mkdtemp(prefix="md_",dir="/tmp/ecnlp_audit_r8")); para="Background prose about the site, its staff and its weekly routine, written out at some length for context. "
(d/"a.md").write_text("# Bench summary\n\n## VexaCore34\n\n"+(para*6+"\n\n")*2+"- latency: 12 ms\n\n## NovaChip55\n\n"+(para*6+"\n\n")*2+"- latency: 40 ms\n")
docs=ld([str(d)]); print("== multi-system Markdown page:",[[(c.subject,c.value) for c in au.extract_claims(x)] for x in docs])
````

</details>

<details><summary><code>s8.py</code> — Held-back families</summary>

````python
"""R8: every held-back family on v0.8.0, incl. per-form breakdowns (only aggregate numbers are published)."""
import sys
from h import *
CM=("clean_multihop",); AL=("dev",)+HO
def full():
    run(["base","S4_link","S5_link","S6_link","S7_link","S8_link","S4_val","S5_val","S6_val","S7_val","S8_val","S7_q","S8_q"])
    run(["S7_link+S7_val+S7_echo+S7_neg+S7_com","S8_link+S8_val+S8_echo+S8_neg+S8_com","S7_link+S7_val+S7_echo+S7_neg+S7_com+S7_q","S8_link+S8_val+S8_echo+S8_neg+S8_com+S8_q"],methods=M)
def status(): run(["base","S4_echo","S5_echo","S6_echo","S7_echo","S8_echo","S7_dep","S8_dep","S7_prior","S8_prior"],regs=("contradiction_audit",),splits=AL)
def neg(): run(["base","S6_neg","S7_neg","S8_neg","S6_com","S7_com","S8_com"],regs=CM,splits=AL)
def forms():
    for nm,S,k in (("S7",S7,"G"),("S8",S8,"H")):
        for w_,f in ((f"LINK_{k}","link"),(f"VAL_{k}","val")):
            L=getattr(S,w_)
            for i in range(len(L)): setattr(S,w_,(L[i],)*len(L)); print(f"  {nm} {f} form",i+1); run([f"{nm}_{f}"],regs=CM,filt=CH)
            setattr(S,w_,L)
def qforms():
    import collections
    for nm,S in (("S7",S7),("S8",S8)):
        for s in HO:
            c=collections.defaultdict(lambda:[0,0,0])
            with Pool(PROCS) as p: R=p.map(qj,[(s,g,k,nm) for g in ("clean_multihop","contradiction_audit") for k in range(OFF[s],OFF[s]+30)],chunksize=2)
            for o in R:
                for key,v in o: c[key][v]+=1
            print("  ",nm,s,{f"{a}{b+1}":"/".join(map(str,v)) for (a,b),v in sorted(c.items())})
def qj(a):
    s,g,k,nm=a; setup(s,"base"); docs,q0=bm.generate_benchmark_instance(g,k,4,template_split=s); docs,qs=perturb(s,k,docs,q0,nm+"_q"); ix=ra.HybridFisherRaoIndex(docs,seed=k); out=[]
    for i,(x,q) in enumerate(zip(q0,qs)):
        ix.reset_online_state(); r=ra.run_rag_episode(M[0],docs,q,k,max_steps=5,token_budget=1200,index=ix,thresholds=TH); out.append(((role(s,x),(k+i)%4),0 if r.calibrated_correct else 2 if r.wrong_answered else 1))
    return out
if __name__=="__main__": globals()[sys.argv[1]]()
````

</details>

<details><summary><code>st.py</code> — Statistics from the archives</summary>

````python
"""R8 statistics from the published archives: comparison guesses, Rule-Only differences, corrected two-way CIs, AURC by score."""
import gzip,json,collections,numpy as np
from scipy import stats
from epistemic_curiosity_nlp.thresholds import load_preregistered_thresholds,is_record_unanswerable as un,tune_single_threshold_on_dev as tu
TH=load_preregistered_thresholds(); R="results/"; M="fisher_rao_retrieval_rag"
rec={s:[json.loads(l) for l in gzip.open(R+f"runs_{s}.jsonl.gz","rt")] for s in("dev","heldout","heldout2")}
print("keys",sorted(rec["dev"][0])); ag=json.load(open(R+"aggregated_summary.json"))
def sc(r,t,k): return un(r) if (r["best_candidate"] is None or r["forced_tie_abstain"] or r["has_unresolved_conflict"] or r[k]>t) else ((not un(r)) and r["candidate_matches_gold"])
for m in (M,"committee_plus_sheaf","entropy_only_rag","logtoku_dirichlet_rag","c_q_hybrid_curiosity"):
    d=[r for r in rec["dev"] if r["method"]==m]; te=tu(d,"final_epistemic")[0]; th=tu(d,"final_total_entropy")[0]
    for s in("heldout","heldout2"):
        x=[r for r in rec[s] if r["method"]==m]; sd=sorted({r["seed"] for r in x}); key=lambda r:(r["regime"],r["query_type"],r.get("query_id","")[-2:])
        D=np.array([float(sc(r,te,"final_epistemic"))-float(sc(r,th,"final_total_entropy")) for r in x]); print(f"{m[:16]:16s} {s:8s} EU-H per-record differences nonzero: {int((D!=0).sum())}/600; mean {100*D.mean():+.2f}")
def aurc(x,k):
    o=sorted(x,key=lambda r:(r[k],r["candidate_matches_gold"])) # pessimistic
    p=sorted(x,key=lambda r:(r[k],not r["candidate_matches_gold"]))
    f=lambda y: float(np.mean(np.cumsum([not(r["candidate_matches_gold"] and not un(r)) for r in y])/np.arange(1,len(y)+1)))
    return f(p),f(o)
for m in (M,"entropy_only_rag","committee_plus_sheaf","logtoku_dirichlet_rag"):
    for s in("heldout","heldout2"):
        x=[r for r in rec[s] if r["method"]==m]; a,b=aurc(x,"final_epistemic"),aurc(x,"final_total_entropy"); print(f"AURC within {m[:16]:16s} {s:8s} by EU {a[0]:.4f}..{a[1]:.4f}  by H {b[0]:.4f}..{b[1]:.4f} (tie-break optimistic..pessimistic)")
def find(o,p=""):
    if isinstance(o,dict):
        for k,v in o.items():
            if "aurc" in k and not isinstance(v,dict): yield p+k,v
            else: yield from find(v,p+k+"/")
for k,v in find(ag):
    if M in k or "entropy_only" in k: print("summary",k,v)
for s in rec:
    continue
for s in rec:
    for m in (M,"entropy_only_rag","committee_plus_sheaf"):
        g=[r for r in rec[s] if r["method"]==m and not r["abstained"] and not r["rule_only_answerable"]]
        print(f"answered by the EU gate but not by Rule-Only, {s} {m[:16]}: {len(g)}; right {sum(r['calibrated_correct'] for r in g)} wrong {sum(r['wrong_answered'] for r in g)}; types {dict(collections.Counter(r['query_type'] if 'query_type' in r else r['query_metadata'].get('query_type') or r['query_id'] for r in g).most_common(4))}")
````

</details>

<details><summary><code>vis.py</code> — Held-out wording in the source, co-mention form, AURC</summary>

````python
"""R8: (a) held-out wording quoted in the agent source; (b) which HO co-mention form is read as a link; (c) EU vs H AURC within policy, seed bootstrap."""
import re,json,gzip,pathlib,numpy as np
from epistemic_curiosity_nlp import benchmark as bm
from epistemic_curiosity_nlp.auditor import extract_claims
from epistemic_curiosity_nlp.types import Document
S="/tmp/ecnlp_audit_r8/repo/src/epistemic_curiosity_nlp/"; tok=lambda t: re.findall(r"[a-z]+|\{\w+\}",t.lower())
src={f:(pathlib.Path(S+f)).read_text() for f in("auditor.py","rag_agent.py")}
def fam(s):
    U=s.upper(); d={"link":list(getattr(bm,f"LINK_FORMS_{U}"))}; d.update({k:list(v) for k,v in getattr(bm,f"TEMPLATE_FAMILIES_{U}").items() if k.startswith("q_")}); return d
def seg(t): return [x for p in re.split(r"\{\w+\}",t.lower()) for x in [" ".join(re.findall(r"[a-z]+",p))] if len(x.split())>=2]
dev=" | ".join(" ".join(re.findall(r"[a-z]+",t.lower())) for v in fam("dev").values() for t in v)
for s in("heldout","heldout2"):
    for f,t in src.items():
        flat=" ".join(re.findall(r"[a-z]+",t.lower())); h=[(k,g) for k,v in fam(s).items() for x in v for g in seg(x) if g in flat and g not in dev]; print(f"  {s} phrases (>=2 words, absent from dev templates) present in {f}: {sorted(set(h))}")
for s in("dev","heldout","heldout2"):
    for i,t in enumerate(getattr(bm,f"TEMPLATE_FAMILIES_{s.upper()}")["comention"]):
        for a,b in(("OrionNet12","VexaCore34"),):
            c=[(x.subject,x.predicate,x.value) for x in extract_claims(Document("d","R",t.format(e1=a,e2=b),9)) if "link" in x.predicate or "uses" in x.predicate or "on" in x.predicate]
            if c: print("  co-mention read as link:",s,i+1,repr(t),c)
inf=float("inf")
def aurc(x,k):
    u=np.array([inf if r["best_candidate"] is None or r["forced_tie_abstain"] or r["has_unresolved_conflict"] else r[k] for r in x]); e=np.array([not r["candidate_matches_gold"] for r in x],float); o=np.lexsort((e,u)); return float(np.mean(np.cumsum(e[o])/np.arange(1,len(e)+1)))
for s in("heldout","heldout2"):
    R=[json.loads(l) for l in gzip.open(f"/tmp/ecnlp_audit_r8/repo/results/runs_{s}.jsonl.gz","rt")]
    for m in("fisher_rao_retrieval_rag","entropy_only_rag"):
        x=[r for r in R if r["method"]==m]; by={}; [by.setdefault(r["seed"],[]).append(r) for r in x]; K=sorted(by); g=np.random.default_rng(8); D=[]
        for _ in range(1000): y=[r for k in g.choice(K,len(K)) for r in by[k]]; D.append(aurc(y,"final_total_entropy")-aurc(y,"final_epistemic"))
        print(f"  {s} {m[:16]}: AURC(EU) {aurc(x,'final_epistemic'):.3f} AURC(H) {aurc(x,'final_total_entropy'):.3f} H-EU {np.mean(D):+.3f} [{np.quantile(D,.025):+.3f},{np.quantile(D,.975):+.3f}]")
````

</details>

<details><summary><code>fals8.py</code> — Falsifying the README</summary>

````python
"""R8 falsification of verify_readme_tables.py: every number inside the AUTO blocks, then prose and JSON."""
import importlib.util, pathlib, re, shutil, collections, json
R=pathlib.Path("/tmp/ecnlp_audit_r8/repo"); W=pathlib.Path("/tmp/ecnlp_audit_r8/fals"); shutil.rmtree(W,ignore_errors=True); (W/"results").mkdir(parents=True)
for j in R.glob("results/*.json"): shutil.copy(j,W/"results")
sp=importlib.util.spec_from_file_location("v",R/"experiments/verify_readme_tables.py"); v=importlib.util.module_from_spec(sp); sp.loader.exec_module(v); T=(R/"README.md").read_text()
def chk(t):
    (W/"README.md").write_text(t); return v.verify_readme(W)
assert not chk(T)
_l=json.loads; C={}
def fast(s):
    k=hash(s)
    if k not in C: C[k]=_l(s)
    return C[k]
v.json=type("J",(),{"loads":staticmethod(fast),"dumps":staticmethod(json.dumps)})
NUM=re.compile(r"(?<![A-Za-z_\d.])\d[\d.,]*"); B=[(m.group(1),m.start(),T.index(f"<!-- AUTO:TABLE_{m.group(1)}:END",m.end())) for m in re.finditer(r"<!-- AUTO:TABLE_(\w+):START[^>]*-->",T)]; print("blocks",[b[0] for b in B])
def bump(s): i=next(k for k,c in enumerate(s) if c.isdigit()); return s[:i]+str((int(s[i])+1)%10)+s[i+1:]
inb=lambda p: any(a<=p<b for _,a,b in B)
tot=collections.Counter(); mi=collections.Counter()
for n,a,b in B:
    for m in NUM.finditer(T,a,b):
        if T.rfind("<!--",0,m.start())>T.rfind("-->",0,m.start()): continue
        tot[n]+=1; mi[n]+= not chk(T[:m.start()]+bump(m.group(0))+T[m.end():])
print("inside tables: falsified/missed",{n:(tot[n],mi[n]) for n in tot})
h0=T.index("## Pre-Registered"); h1=T.index("## CLI & MCP"); pr=[m for m in re.finditer(r"(?<![\w.])\d+\.\d+(?=\s*(?:%|`|\*| ))",T) if h0<=m.start()<h1 and not inb(m.start())]
print("result decimals in the prose of the results section:",len(pr),"; falsified and noticed:",sum(bool(chk(T[:m.start()]+bump(m.group(0))+T[m.end():])) for m in pr))
def sw(tag,t): print("  ","CAUGHT" if chk(t) else "MISSED",tag)
n,a,b=B[0]; e=T.index("-->",b)+3; blk=T[a:e]; i=blk.index("90.2"); sw("second, falsified copy of a table block appended to the README",T+"\n"+blk.replace("90.2","99.2"))
sw("invented row placed just outside the markers",T[:e]+"\n| **`magic_policy`** | 99% |\n"+T[e:])
for j in ("manifest","symbolic_verification"):
    p=W/"results"/f"{j}.json"; d=p.read_bytes(); p.write_text("{}"); sw(f"{j}.json replaced by {{}}",T); p.write_bytes(d)
````

</details>

<details><summary><code>mf.py</code> — MCP fuzzing</summary>

````python
"""R8 MCP fuzz: one server, odd ids and payloads, then ping after each."""
import json,os,pathlib,subprocess,sys,random
X=pathlib.Path("/tmp/ecnlp_audit_r8/mf"); X.mkdir(exist_ok=True); (X/"ok.txt").write_text("VexaCore34 reported latency of 12 ms."); (X/"e").mkdir(exist_ok=True)
def go(tag,ms):
    r=subprocess.run([sys.executable,"-m","epistemic_curiosity_nlp.mcp_server"],input="".join(m+"\n" for m in ms),capture_output=True,text=True,timeout=60,env=dict(os.environ,ECNLP_ALLOWED_ROOTS=str(X))); o=r.stdout.splitlines()
    print(f"  {tag:46s} sent={len(ms)} replies={len(o)} exit={r.returncode} last={o[-1][:70] if o else None} {(r.stderr.strip().splitlines() or [''])[-1][:110]}"); return o
P='{"jsonrpc":"2.0","id":99,"method":"ping"}'
for n in (100,400,900,2000,20000): go(f"id nested {n} deep",['{"jsonrpc":"2.0","id":'+"["*n+"]"*n+',"method":"ping"}',P])
go("id lone surrogate",['{"jsonrpc":"2.0","id":"\\ud800","method":"ping"}',P]); go("method lone surrogate",['{"jsonrpc":"2.0","id":1,"method":"\\ud800"}',P])
c=lambda n,a: json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":n,"arguments":a}})
for n,a in (("ecnlp_detect_contradictions",{"paths":[str(X/"e")]}),("ecnlp_audit_documents",{"paths":[str(X/"e")]}),("ecnlp_query_documents",{"question":"q","paths":[str(X/"e")]})): o=go(n+" empty dir",[c(n,a),P]); print("      ",o[0][:230])
go("question of 1e6 chars",[c("ecnlp_query_documents",{"question":"a "*500000,"paths":[str(X)]}),P])
go("question catastrophic-regex shape",[c("ecnlp_query_documents",{"question":"of the a "*3000+"VexaCore34","paths":[str(X)]}),P])
rnd=random.Random(8); J=[None,True,0,-1,1e308,"", "x",[],{},[[]],{"a":1}]
ms=[json.dumps({k:rnd.choice(J+["2.0","ping","tools/call","tools/list","initialize",{"name":"ecnlp_query_documents","arguments":{"question":rnd.choice(J),"paths":rnd.choice(J+[[str(X)]]),"max_steps":rnd.choice(J),"token_budget":rnd.choice(J)}}]) for k in rnd.sample(["jsonrpc","id","method","params"],rnd.randint(1,4))}) for _ in range(3000)]
o=go("3,000 random messages",ms+[P]); print("       internal errors (-32603):",sum('-32603' in x for x in o))
````

</details>

<details><summary><code>sc2.py</code> — Distinct readings</summary>

````python
import time,sys
from epistemic_curiosity_nlp.auditor import SheafConsistencyAuditor
from epistemic_curiosity_nlp.types import ClaimTriple
n=int(sys.argv[1]); c=[ClaimTriple("VexaCore34","latency",f"{10+i*0.5:.1f} ms",1.0,f"d{i}","s") for i in range(n)]
t=time.time(); w=SheafConsistencyAuditor().analyze(c); print(f"  {n} DISTINCT readings of one metric: {time.time()-t:.1f} s")
````

</details>

### A2. Prototype patch

<details><summary><code>proto.diff</code> — P1 to P7 against v0.8.0</summary>

````diff
diff --git a/src/epistemic_curiosity_nlp/auditor.py b/src/epistemic_curiosity_nlp/auditor.py
index fe4bbae..82f1334 100644
--- a/src/epistemic_curiosity_nlp/auditor.py
+++ b/src/epistemic_curiosity_nlp/auditor.py
@@ -40,6 +40,7 @@ _PROVISIONAL_RE = re.compile(
 # Round-7 A1: Sentence-level epistemic status relation cues (never applied document-wide!).
 # Guarded against negation/conditionals so "This value has not been retracted",
 # "No sheet supersedes this one", or "If this reading is retracted..." never fire.
+_MONTH_MAY_RE = re.compile(r"(?<=\bin )May\b|(?<=\bof )May\b|(?<=\bsince )May\b|\bMay(?=\s+\d)|(?<=\d )May\b")
 _STATUS_NEG_OR_COND_RE = re.compile(
     r"\b(?:not|never|no|neither|nor|hardly|scarcely|rarely|"
     r"if|unless|whether|until|would|should|could|might|may)\b|n't\b",
@@ -70,7 +71,7 @@ _SELF_DEPRECATED_DEMO_RE = re.compile(
 _SELF_RETRACT_ACTIVE_RE = re.compile(
     rf"^\s*(?:we|the\s+authors?|the\s+team|the\s+lab|the\s+editors?)\s+"
     rf"(?:(?:have|had)\s+)?(?:retract(?:ed|s)?|withdr(?:ew|awn|aw|aws)|invalidat(?:ed|es?))\s+"
-    rf"(?:this|that|the)\s+(?:[a-z]+\s+){{0,2}}?{_DEPRECATION_OBJECT_NOUNS}\b",
+    rf"(?:(?:this|that|these|those)\s+(?:[a-z]+\s+){{0,2}}?|the\s+(?:above\s+)?){_DEPRECATION_OBJECT_NOUNS}\b",
     re.IGNORECASE,
 )
 _SUPERSEDES_THIS_RE = re.compile(
@@ -1105,11 +1106,13 @@ def _extract_syntax_agnostic_claim(clause: str) -> tuple[str, str, str, bool] |
             return None
         # Round-7 A3: Reject modal/hypothetical/historical, non-dependency prepositions,
         # succession/comparison/co-location verbs, and passive non-dependency clauses!
-        if _NON_DEP_MODAL_OR_PAST_RE.search(stripped):
+        if _NON_DEP_MODAL_OR_PAST_RE.search(_MONTH_MAY_RE.sub("", stripped)):
             return None
         if _NON_DEP_PREP_END_RE.search(between):
             return None
-        if _NON_DEP_VERB_RE.search(between):
+        if _NON_DEP_VERB_RE.search(re.sub(r"^,[^,]*,", " ", between)):
+            return None
+        if re.search(r"\b(?:(?:is|was|are|were)\s+(?:an?\s+|the\s+)?(?!connected|linked|attached|mounted|bound|tied|wired|coupled|moved|migrated|ported|assigned)[a-z]+|lost|compares?)\s+(?:to|of)\s*$", between, re.IGNORECASE):
             return None
         # Reject pure noun-phrase coordination or empty-verb administrative pair listings
         if re.fullmatch(
@@ -1204,7 +1207,9 @@ def _link_clause_polarity(clause: str, entity2: str) -> tuple[float, bool]:
     trailing scoped qualifiers such as 'in the visitor demo room' (Round-6 Z1/Y5).
     """
     e2_pos = clause.find(entity2)
-    scope_prefix = clause[:e2_pos] if e2_pos > 0 else clause
+    others = [clause.find(e) for e in _extract_entities_clean(clause) if e != entity2]
+    end = max([e2_pos, *others]) if (e2_pos >= 0 or others) else len(clause)
+    scope_prefix = clause[:end] if end > 0 else clause
     if _NON_LINK_NEG_GUARD_RE.search(scope_prefix):
         return 1.0, False
     neg_m = _NEGATION_RE.search(scope_prefix)
@@ -1461,8 +1466,13 @@ def extract_claims(doc: Document) -> list[ClaimTriple]:
         if not main_clause:
             continue
 
-        is_negated = bool(_NEGATION_RE.search(main_clause)) and not bool(
-            _NON_LINK_NEG_GUARD_RE.search(main_clause)
+        digits = [m.end() for m in re.finditer(r"\d", main_clause)]
+        sub_m = re.compile(r"\b(?:while|whereas|although|though|because|when|even\s+if)\b", re.IGNORECASE).search(
+            main_clause, digits[-1] if digits else 0
+        )
+        neg_scope = main_clause[: sub_m.start()] if (sub_m and digits) else main_clause
+        is_negated = bool(_NEGATION_RE.search(neg_scope)) and not bool(
+            _NON_LINK_NEG_GUARD_RE.search(neg_scope)
         )
         polarity = -1.0 if is_negated else 1.0
 
@@ -1527,7 +1537,7 @@ def extract_claims(doc: Document) -> list[ClaimTriple]:
 
             # Z9 & A3: Structured dependency links (always directed User -> Component!)
             if pred_norm in _LINK_PREDICATES:
-                if _NON_DEP_MODAL_OR_PAST_RE.search(clause_no_dot):
+                if _NON_DEP_MODAL_OR_PAST_RE.search(_MONTH_MAY_RE.sub("", clause_no_dot)):
                     matched_structured = True
                     break
                 obj_head = re.split(
@@ -1571,7 +1581,7 @@ def extract_claims(doc: Document) -> list[ClaimTriple]:
                 val_ents = _extract_entities_clean(val_surface)
                 subj_ents = _extract_entities_clean(subj_surface)
                 if len(val_ents) == 1 and subj_ents and val_ents[0] != subj_ents[0]:
-                    if _NON_DEP_MODAL_OR_PAST_RE.search(clause_no_dot) or _NON_DEP_VERB_RE.search(
+                    if _NON_DEP_MODAL_OR_PAST_RE.search(_MONTH_MAY_RE.sub("", clause_no_dot)) or _NON_DEP_VERB_RE.search(
                         clause_no_dot
                     ):
                         matched_structured = True
@@ -1788,16 +1798,24 @@ def extract_claims(doc: Document) -> list[ClaimTriple]:
                 if extracted[ci][1].polarity > 0.0:
                     auth_idxs.add(ci)
 
-        status_neg_or_cond = bool(_STATUS_NEG_OR_COND_RE.search(seg))
+        status_neg_or_cond = bool(_STATUS_NEG_OR_COND_RE.search(_MONTH_MAY_RE.sub("", seg)))
 
         # 2. Self-deprecation / retraction / external supersession of THIS page/reading
         if not status_neg_or_cond:
             is_demo_dep = bool(_SELF_DEPRECATED_DEMO_RE.search(seg))
             is_active_retract = bool(_SELF_RETRACT_ACTIVE_RE.search(seg))
             is_ext_supersedes_this = bool(_SUPERSEDES_THIS_RE.search(seg))
-            is_explicit_passive_dep = bool(_PASSIVE_SUPERSEDED_ANY_RE.search(seg)) and (
-                bool(_extract_entities_clean(seg))
-                or bool(_extract_non_date_measurements(seg, allow_bare_years=False))
+            dep_m = _PASSIVE_SUPERSEDED_ANY_RE.search(seg)
+            dep_subj = seg[: dep_m.start()] if dep_m is not None else ""
+            is_explicit_passive_dep = (
+                dep_m is not None
+                and bool(re.search(rf"\b{_DEPRECATION_OBJECT_NOUNS}\s*$", dep_subj.strip(), re.IGNORECASE)
+                         or _extract_non_date_measurements(dep_subj, allow_bare_years=False))
+                and not re.search(r"\b(?:earlier|previous|prior|older|old|former|all\s+other)\b", dep_subj, re.IGNORECASE)
+                and (
+                    bool(_extract_entities_clean(dep_subj))
+                    or bool(_extract_non_date_measurements(dep_subj, allow_bare_years=False))
+                )
             )
 
             if is_demo_dep or is_active_retract or is_ext_supersedes_this:
@@ -1810,7 +1828,7 @@ def extract_claims(doc: Document) -> list[ClaimTriple]:
                 # Attach ONLY to prior/same-segment claims whose entity or value matches!
                 # Never deprecates a later Erratum claim on the same page.
                 targets = _matching_claim_idxs(
-                    seg, seg_idx, allow_preceding_demo=False, only_prior_or_same=True
+                    dep_subj, seg_idx, allow_preceding_demo=False, only_prior_or_same=True
                 )
                 own_in_seg = set(_claims_in_seg(seg_idx))
                 if own_in_seg and len(targets) == len(own_in_seg):
diff --git a/src/epistemic_curiosity_nlp/rag_agent.py b/src/epistemic_curiosity_nlp/rag_agent.py
index 1d89aef..8c7d13a 100644
--- a/src/epistemic_curiosity_nlp/rag_agent.py
+++ b/src/epistemic_curiosity_nlp/rag_agent.py
@@ -527,6 +527,9 @@ def _count_structural_hops(question: str, root: str, target_pred: str | None) ->
     q_norm = question.replace("\u2019", "'").replace("\u2018", "'")
     q_low = q_norm.lower()
     r_esc = re.escape(root.lower())
+    adj = re.match(r"^(?:during|under|within|for|in|on|at|according\s+to|based\s+on)\b[^,?]*,\s*", q_low)
+    if adj is not None and root.lower() not in adj.group(0):
+        q_low = q_low[adj.end() :]
     pred_words = set(_KNOWN_PREDICATES) | (
         {target_pred.lower()} if target_pred and target_pred != _UNKNOWN_PRED_TOKEN else set()
     )
@@ -549,6 +552,9 @@ def _count_structural_hops(question: str, root: str, target_pred: str | None) ->
         q_low,
     )
     steps += len(rel_matches)
+    steps += len(re.findall(rf"\b(?:that|which)\s+[a-z]{{3,}}s\s+(?:{r_esc}\b|(?:the|a|an)\s+[a-z]+)", q_low))
+    steps += len(re.findall(rf"\b(?:the|a|an|whatever)\s+(?:[a-z]+\s+)?{r_esc}\s+(?:is|was)\s+[a-z]+\s+(?:on|by|in|into|onto|atop)\b", q_low))
+    steps += len(re.findall(rf"\bwhatever\s+{r_esc}\s+[a-z]+", q_low))
 
     # 3. Past-participial passive link phrases: "<V-ed/en/t> (by|to|on|onto|atop) (the|a|an|<R>)"
     #    (e.g., "used by R", "operated by R", "connected to R", "hosted on R", "built on the ...")
@@ -1356,7 +1362,7 @@ def _compute_belief_state(
             for e in cmp_entities:
                 alpha_map[e] = 0.25 + (0.35 * root_weights[e] if e in root_vals else 0.0)
             found_es = [e for e in cmp_entities if e in root_vals]
-            best_candidate = found_es[0] if len(found_es) == 1 else None
+            best_candidate = None
     else:
         alpha_map[_KEY_OTHER] = 0.25
````

</details>

### A3. Output

Verbatim apart from local paths. Link, value and question forms of held-back families are numbered, not quoted.

<details><summary>§1a: tests, table verifier, rerun</summary>

````text
=== ver.log
OK: README.md Tables 1, 1b, 2, 3, and 4 match results/*.json byte-for-byte.
=== ruff.log
All checks passed!
=== fals8.log
blocks ['1', '1B', '2', '3', '4']
inside tables: falsified/missed {'1': (186, 0), '1B': (44, 0), '2': (91, 0), '3': (485, 0), '4': (106, 0)}
result decimals in the prose of the results section: 72 ; falsified and noticed: 0
   MISSED second, falsified copy of a table block appended to the README
   MISSED invented row placed just outside the markers
   MISSED manifest.json replaced by {}
   MISSED symbolic_verification.json replaced by {}
````

</details>

<details><summary>§1b: Round-7 probes on v0.8.0</summary>

````text
=== b1_contra.log
  dev      old_ent            fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  old_ent            fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 old_ent            fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      old_val            fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  old_val            fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 old_val            fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      old_author         fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  old_author         fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 old_author         fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      new_rack           fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  new_rack           fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 new_rack           fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      new_it             fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  new_it             fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 new_it             fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      new_neg_ret        fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  new_neg_ret        fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 new_neg_ret        fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      new_notsup         fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  new_notsup         fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 new_notsup         fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      new_over           fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  new_over           fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 new_over           fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      S7_dep             fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  S7_dep             fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 S7_dep             fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      S7_prior           fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  S7_prior           fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 S7_prior           fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      base               fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  base               fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 base               fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      res_pass           fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  res_pass           fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 res_pass           fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      res_cable          fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  res_cable          fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 res_cable          fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      old_retr_f         fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  old_retr_f         fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 old_retr_f         fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      old_retr           fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  old_retr           fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 old_retr           fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      old_sup            fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  old_sup            fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 old_sup            fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      res_act            fisher_rao_retrieval contradict= 99.2 (119/1/0)
  heldout  res_act            fisher_rao_retrieval contradict= 90.8 (109/10/1)
  heldout2 res_act            fisher_rao_retrieval contradict= 83.3 (100/15/5)
  dev      S6_dep             fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  S6_dep             fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 S6_dep             fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      next_rev           fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  next_rev           fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 next_rev           fisher_rao_retrieval contradict= 66.7 (80/25/15)
=== b1_chain.log
  heldout  base               fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 base               fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout  neg_scope          fisher_rao_retrieval clean_mult= 64.4 (58/32/0)
  heldout2 neg_scope          fisher_rao_retrieval clean_mult= 72.2 (65/25/0)
  heldout  veto               fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 veto               fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout  negc2              fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 negc2              fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout  neg2               fisher_rao_retrieval clean_mult= 95.6 (86/4/0)
  heldout2 neg2               fisher_rao_retrieval clean_mult= 95.6 (86/4/0)
  heldout  root_own           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 root_own           fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout  mid_own            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 mid_own            fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout  com1               fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 com1               fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout  com2               fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 com2               fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout  migr2              fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 migr2              fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout  norein             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 norein             fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout  the_mod            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 the_mod            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  use_and            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 use_and            fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout  shared             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 shared             fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout  base               fisher_rao_retrieval lexical_de= 73.8 (48/8/9)
  heldout2 base               fisher_rao_retrieval lexical_de= 64.8 (35/15/4)
  heldout  fc_light           fisher_rao_retrieval lexical_de= 53.8 (35/19/11)
  heldout2 fc_light           fisher_rao_retrieval lexical_de= 44.4 (24/23/7)
  heldout  fc_redate          fisher_rao_retrieval lexical_de= 38.5 (25/16/24)
  heldout2 fc_redate          fisher_rao_retrieval lexical_de= 37.0 (20/24/10)
  heldout  corr_rm            fisher_rao_retrieval lexical_de=  1.5 (1/60/4)
  heldout2 corr_rm            fisher_rao_retrieval lexical_de=  3.7 (2/47/5)
  dev      base               fisher_rao_retrieval lexical_de= 83.3 (25/0/5)
  heldout  base               fisher_rao_retrieval lexical_de= 92.0 (23/0/2)
  heldout2 base               fisher_rao_retrieval lexical_de= 86.1 (31/0/5)
  dev      fc_light           fisher_rao_retrieval lexical_de= 80.0 (24/0/6)
  heldout  fc_light           fisher_rao_retrieval lexical_de= 96.0 (24/0/1)
  heldout2 fc_light           fisher_rao_retrieval lexical_de= 83.3 (30/0/6)
  dev      fc_redate          fisher_rao_retrieval lexical_de= 50.0 (15/0/15)
  heldout  fc_redate          fisher_rao_retrieval lexical_de= 48.0 (12/0/13)
  heldout2 fc_redate          fisher_rao_retrieval lexical_de= 55.6 (20/0/16)
=== b3_n.log
prototypes: shipped
  dev      com_own            fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout  com_own            fisher_rao_retrieval clean_mult= 75.6 (68/22/0)
  heldout2 com_own            fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  dev      com_own_rev        fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout  com_own_rev        fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout2 com_own_rev        fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  dev      iso                fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout  iso                fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout2 iso                fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  dev      replaced           fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout  replaced           fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout2 replaced           fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  dev      sharers            fisher_rao_retrieval clean_mult= 97.8 (88/2/0)
  heldout  sharers            fisher_rao_retrieval clean_mult= 97.8 (88/2/0)
  heldout2 sharers            fisher_rao_retrieval clean_mult= 95.6 (86/4/0)
prototypes: shipped
  dev      gap                fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  gap                fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 gap                fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  dev      q_absent           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  q_absent           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 q_absent           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  dev      q_lower            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  q_lower            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 q_lower            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  dev      q_cmpcost          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout  q_cmpcost          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 q_cmpcost          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  dev      q_tell             fisher_rao_retrieval clean_mult=100.0 (60/0/0)
  heldout  q_tell             fisher_rao_retrieval clean_mult=100.0 (60/0/0)
  heldout2 q_tell             fisher_rao_retrieval clean_mult=100.0 (60/0/0)
  dev      q_direct           fisher_rao_retrieval clean_mult=100.0 (44/0/0)
  heldout  q_direct           fisher_rao_retrieval clean_mult=100.0 (45/0/0)
  heldout2 q_direct           fisher_rao_retrieval clean_mult=100.0 (44/0/0)
=== b4_parity.log
   dev fixed_topk_cos:+0.00(tie flag set but answered 0); iterative_bm25:+0.00(tie flag set but answered 0); shortest_first:+0.00(tie flag set but answered 0); entropy_only_r:+0.00(tie flag set but answered 0); mind_uncertain:+0.00(tie flag set but answered 0); logtoku_dirich:+0.00(tie flag set but answered 0); committee_disa:+0.00(tie flag set but answered 0); committee_plus:+0.00(tie flag set but answered 0); fisher_rao_ret:+0.00(tie flag set but answered 0); gehc_nlp_belie:+0.00(tie flag set but answered 0); c_q_no_cost:+0.00(tie flag set but answered 0); c_q_hybrid_cur:+0.00(tie flag set but answered 0)
      ties per split 30
       {'clean_mu/chain': '90/0/0', 'clean_mu/cmp': '30/0/0', 'boilerpl/chain': '90/0/0', 'boilerpl/cmp': '27/0/3', 'lexical_/chain': '36/14/10', 'lexical_/cmp': '27/0/3', 'lexical_/tie': '25/0/5', 'contradi/chain': '81/9/0', 'contradi/cmp': '25/4/1', 'unanswer/chain': '90/0/0', 'unanswer/cmp': '30/0/0'}
   heldout fixed_topk_cos:+0.00(tie flag set but answered 0); iterative_bm25:+0.00(tie flag set but answered 0); shortest_first:+0.00(tie flag set but answered 0); entropy_only_r:+0.00(tie flag set but answered 0); mind_uncertain:+0.00(tie flag set but answered 0); logtoku_dirich:+0.00(tie flag set but answered 0); committee_disa:+0.00(tie flag set but answered 0); committee_plus:+0.00(tie flag set but answered 0); fisher_rao_ret:+0.00(tie flag set but answered 0); gehc_nlp_belie:+0.00(tie flag set but answered 0); c_q_no_cost:+0.00(tie flag set but answered 0); c_q_hybrid_cur:+0.00(tie flag set but answered 0)
      ties per split 25
       {'clean_mu/chain': '90/0/0', 'clean_mu/cmp': '30/0/0', 'boilerpl/chain': '90/0/0', 'boilerpl/cmp': '25/0/5', 'lexical_/chain': '48/8/9', 'lexical_/tie': '23/0/2', 'lexical_/cmp': '26/1/3', 'contradi/chain': '66/15/9', 'contradi/cmp': '23/5/2', 'unanswer/chain': '90/0/0', 'unanswer/cmp': '30/0/0'}
   heldout2 fixed_topk_cos:+0.00(tie flag set but answered 0); iterative_bm25:+0.00(tie flag set but answered 0); shortest_first:+0.00(tie flag set but answered 0); entropy_only_r:+0.00(tie flag set but answered 0); mind_uncertain:+0.00(tie flag set but answered 0); logtoku_dirich:+0.00(tie flag set but answered 0); committee_disa:+0.00(tie flag set but answered 0); committee_plus:+0.00(tie flag set but answered 0); fisher_rao_ret:+0.00(tie flag set but answered 0); gehc_nlp_belie:+0.00(tie flag set but answered 0); c_q_no_cost:+0.00(tie flag set but answered 0); c_q_hybrid_cur:+0.00(tie flag set but answered 0)
      ties per split 36
       {'clean_mu/chain': '89/1/0', 'clean_mu/cmp': '30/0/0', 'boilerpl/chain': '87/3/0', 'boilerpl/cmp': '23/0/7', 'lexical_/chain': '35/15/4', 'lexical_/tie': '31/0/5', 'lexical_/cmp': '28/0/2', 'contradi/chain': '61/17/12', 'contradi/cmp': '19/8/3', 'unanswer/chain': '90/0/0', 'unanswer/cmp': '30/0/0'}
  steps= 5 dev      ties ok 25/30; failures read: {'false link only': 1, 'true link only': 4}; root-only query issued in 5/5 failures; mean tokens 377, steps 5.0 | corroborated ok/wrong 36/10 of 60; read both true links 45
  steps= 5 heldout  ties ok 23/25; failures read: {'true link only': 2}; root-only query issued in 2/2 failures; mean tokens 374, steps 5.0 | corroborated ok/wrong 48/9 of 65; read both true links 54
  steps= 5 heldout2 ties ok 31/36; failures read: {'false link only': 1, 'true link only': 4}; root-only query issued in 5/5 failures; mean tokens 370, steps 5.0 | corroborated ok/wrong 35/4 of 54; read both true links 39
  steps= 8 dev      ties ok 29/30; failures read: {'false link only': 1}; root-only query issued in 1/1 failures; mean tokens 604, steps 8.0 | corroborated ok/wrong 54/1 of 60; read both true links 54
  steps= 8 heldout  ties ok 25/25; failures read: {}; root-only query issued in 0/0 failures; mean tokens 603, steps 8.0 | corroborated ok/wrong 58/2 of 65; read both true links 59
  steps= 8 heldout2 ties ok 35/36; failures read: {'true link only': 1}; root-only query issued in 1/1 failures; mean tokens 595, steps 8.0 | corroborated ok/wrong 47/0 of 54; read both true links 48
  steps=12 dev      ties ok 30/30; failures read: {}; root-only query issued in 0/0 failures; mean tokens 906, steps 12.0 | corroborated ok/wrong 58/0 of 60; read both true links 59
  steps=12 heldout  ties ok 25/25; failures read: {}; root-only query issued in 0/0 failures; mean tokens 907, steps 12.0 | corroborated ok/wrong 62/1 of 65; read both true links 64
  steps=12 heldout2 ties ok 35/36; failures read: {'true link only': 1}; root-only query issued in 1/1 failures; mean tokens 891, steps 12.0 | corroborated ok/wrong 49/0 of 54; read both true links 50
  steps=20 dev      ties ok 30/30; failures read: {}; root-only query issued in 0/0 failures; mean tokens 1177, steps 17.0 | corroborated ok/wrong 59/0 of 60; read both true links 59
  steps=20 heldout  ties ok 25/25; failures read: {}; root-only query issued in 0/0 failures; mean tokens 1188, steps 16.9 | corroborated ok/wrong 63/1 of 65; read both true links 64
  steps=20 heldout2 ties ok 36/36; failures read: {}; root-only query issued in 0/0 failures; mean tokens 1183, steps 17.0 | corroborated ok/wrong 50/0 of 54; read both true links 51
=== b4_gate.log
  dev      fisher_rao_retrieval_rag   frozen gate= 91.8 (wrong 22)   rule 'reached a linked value, no conflict, no tie'= 90.3 (wrong 16)   decisions differ on 15/600
  dev      entropy_only_rag           frozen gate= 91.8 (wrong 22)   rule 'reached a linked value, no conflict, no tie'= 90.3 (wrong 16)   decisions differ on 15/600
  dev      logtoku_dirichlet_rag      frozen gate= 91.2 (wrong 26)   rule 'reached a linked value, no conflict, no tie'= 89.7 (wrong 20)   decisions differ on 15/600
  dev      committee_plus_sheaf       frozen gate= 85.5 (wrong 42)   rule 'reached a linked value, no conflict, no tie'= 84.2 (wrong 30)   decisions differ on 20/600
  heldout  fisher_rao_retrieval_rag   frozen gate= 90.2 (wrong 30)   rule 'reached a linked value, no conflict, no tie'= 88.8 (wrong 22)   decisions differ on 16/600
  heldout  entropy_only_rag           frozen gate= 90.2 (wrong 32)   rule 'reached a linked value, no conflict, no tie'= 89.0 (wrong 24)   decisions differ on 15/600
  heldout  logtoku_dirichlet_rag      frozen gate= 89.5 (wrong 38)   rule 'reached a linked value, no conflict, no tie'= 88.3 (wrong 30)   decisions differ on 15/600
  heldout  committee_plus_sheaf       frozen gate= 84.0 (wrong 49)   rule 'reached a linked value, no conflict, no tie'= 81.3 (wrong 32)   decisions differ on 33/600
  heldout2 fisher_rao_retrieval_rag   frozen gate= 87.2 (wrong 33)   rule 'reached a linked value, no conflict, no tie'= 85.5 (wrong 24)   decisions differ on 19/600
  heldout2 entropy_only_rag           frozen gate= 86.8 (wrong 42)   rule 'reached a linked value, no conflict, no tie'= 85.2 (wrong 33)   decisions differ on 19/600
  heldout2 logtoku_dirichlet_rag      frozen gate= 86.7 (wrong 46)   rule 'reached a linked value, no conflict, no tie'= 85.0 (wrong 37)   decisions differ on 19/600
  heldout2 committee_plus_sheaf       frozen gate= 81.3 (wrong 63)   rule 'reached a linked value, no conflict, no tie'= 79.5 (wrong 43)   decisions differ on 31/600
  dev      fisher_rao_retrieval_rag   frozen gate= 96.2 (wrong 5)   rule 'reached a linked value, no conflict, no tie'= 95.3 (wrong 3)   decisions differ on 7/600
  dev      entropy_only_rag           frozen gate= 96.2 (wrong 5)   rule 'reached a linked value, no conflict, no tie'= 95.3 (wrong 3)   decisions differ on 7/600
  heldout  fisher_rao_retrieval_rag   frozen gate= 93.0 (wrong 17)   rule 'reached a linked value, no conflict, no tie'= 92.5 (wrong 13)   decisions differ on 7/600
  heldout  entropy_only_rag           frozen gate= 93.2 (wrong 18)   rule 'reached a linked value, no conflict, no tie'= 92.8 (wrong 14)   decisions differ on 6/600
  heldout2 fisher_rao_retrieval_rag   frozen gate= 91.3 (wrong 20)   rule 'reached a linked value, no conflict, no tie'= 90.3 (wrong 16)   decisions differ on 10/600
  heldout2 entropy_only_rag           frozen gate= 91.0 (wrong 29)   rule 'reached a linked value, no conflict, no tie'= 90.0 (wrong 25)   decisions differ on 10/600
  dev      fisher_rao_retrieval_rag   frozen gate= 97.2 (wrong 3)   rule 'reached a linked value, no conflict, no tie'= 96.8 (wrong 1)   decisions differ on 4/600
  dev      entropy_only_rag           frozen gate= 97.2 (wrong 3)   rule 'reached a linked value, no conflict, no tie'= 96.8 (wrong 1)   decisions differ on 4/600
  heldout  fisher_rao_retrieval_rag   frozen gate= 94.0 (wrong 15)   rule 'reached a linked value, no conflict, no tie'= 93.8 (wrong 12)   decisions differ on 4/600
  heldout  entropy_only_rag           frozen gate= 94.2 (wrong 16)   rule 'reached a linked value, no conflict, no tie'= 94.0 (wrong 13)   decisions differ on 4/600
  heldout2 fisher_rao_retrieval_rag   frozen gate= 92.3 (wrong 17)   rule 'reached a linked value, no conflict, no tie'= 92.0 (wrong 15)   decisions differ on 4/600
  heldout2 entropy_only_rag           frozen gate= 92.0 (wrong 26)   rule 'reached a linked value, no conflict, no tie'= 91.8 (wrong 24)   decisions differ on 3/600
  heldout: same documents, same order and same answer as shipped: Welford/access updates removed 600/600; kernel replaced by exp(-8(1-cos)) 567/600, accuracy 90.2
  heldout2: same documents, same order and same answer as shipped: Welford/access updates removed 600/600; kernel replaced by exp(-8(1-cos)) 567/600, accuracy 87.2
````

</details>

<details><summary>§1b: 54 few-document checks, extraction, links, sheaf</summary>

````text
=== m.log
== Z1 supersession scope
  OK  old: 'The 90 ms reading was superseded.' (no 'latest')             want=12 ms          fisher_rao=('12 ms', 0.209) c_q=('12 ms', 0.207)
  OK  old: "VexaCore34's January reading was retracted." (no 'latest')   want=12 ms          fisher_rao=('12 ms', 0.211) c_q=('12 ms', 0.211)
  OK  old: 'We retract this result.'                                     want=12 ms          fisher_rao=('12 ms', 0.21) c_q=('12 ms', 0.21)
  OK  old, newer date: 'The 90 ms reading was retracted.' + latest       want=12 ms          fisher_rao=('12 ms', 0.208) c_q=('12 ms', 0.208)
  OK  new: 'This reading was never superseded.'                          want=12 ms          fisher_rao=('12 ms', 0.223) c_q=('12 ms', 0.224)
  OK  new: 'This value has not been retracted.'                          want=12 ms          fisher_rao=('12 ms', 0.223) c_q=('12 ms', 0.223)
  OK  new: 'This rack was previously withdrawn from service.'            want=12 ms          fisher_rao=('12 ms', 0.23) c_q=('12 ms', 0.225)
  OK  new: 'If this figure is ever retracted, we will say so.'           want=12 ms          fisher_rao=('12 ms', 0.227) c_q=('12 ms', 0.227)
  OK  old: 'This does not supersede any other report.' (negated active)  want=12 ms          fisher_rao=('12 ms', 0.211) c_q=('12 ms', 0.211)
  OK  old: 'No sheet supersedes this one.' (no 'latest' => conflict)     want=ABSTAIN        fisher_rao=('ABSTAIN', 0.36) c_q=('ABSTAIN', 0.36)
  OK  old: 'Version 2 supersedes this page.'                             want=12 ms|ABSTAIN  fisher_rao=('12 ms', 0.21) c_q=('12 ms', 0.207)
   two claims, one deprecated: [('VexaCore34', 'latency', '12 ms', '+', '', '', ''), ('NovaChip55', 'latency', '40 ms', '+', 'DEPR', '', '')]
  OK  two-claim doc; only the 2nd claim is retracted, ask about the 1st  want=12 ms          fisher_rao=('12 ms', 0.221) c_q=('12 ms', 0.212)
  OK  erratum header on a page about another system                      want=12 ms          fisher_rao=('12 ms', 0.215) c_q=('12 ms', 0.215)
== Z2 copies
  OK  true link 1 doc vs false link + verbatim copy re-dated             want=ABSTAIN        fisher_rao=('ABSTAIN', 0.435) c_q=('ABSTAIN', 0.443)
  OK  same with verbatim copy, same date (control)                       want=ABSTAIN        fisher_rao=('ABSTAIN', 0.435) c_q=('ABSTAIN', 0.444)
== Z3 ties
  OK  value tie: 1-vs-1 undated conflict                                 want=ABSTAIN        fisher_rao=('ABSTAIN', 0.345) c_q=('ABSTAIN', 0.343)
  OK  3-way link tie                                                     want=ABSTAIN        fisher_rao=('ABSTAIN', 0.514) c_q=('12 ms', 0.183)
  OK  link tie, only one side has a value                                want=ABSTAIN        fisher_rao=('ABSTAIN', 0.356) c_q=('ABSTAIN', 0.356)
  OK  link tie, both components have the SAME value                      want=12 ms          fisher_rao=('12 ms', 0.254) c_q=('12 ms', 0.198)
  OK  2-vs-2 tie                                                         want=ABSTAIN        fisher_rao=('ABSTAIN', 0.435) c_q=('12 ms', 0.17)
  OK  comparison across a link tie (A's component contested)             want=ABSTAIN        fisher_rao=('ABSTAIN', 0.273) c_q=('ABSTAIN', 0.273)
== Z6 unknown metric / comparisons
  OK  'Which system has lower purchase cost' (only latency known)        want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  OK  'Which vendor makes VexaCore34?'                                   want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  OK  'Tell me the price of VexaCore34.'                                 want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  OK  'Show the operating temperature of VexaCore34.'                    want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  OK  'Is VexaCore34 waterproof?'                                        want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  OK  'memory bandwidth' -> memory size returned                         want=40 GB/s        fisher_rao=('40 GB/s', 0.253) c_q=('40 GB/s', 0.236)
  OK  'power efficiency' -> power returned                               want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  OK  idle power asked, peak power known                                 want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  BAD idle 5 W and peak 90 W both known, ask idle                        want=5 W            fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  OK  3-way comparison, one value missing                                want=ABSTAIN        fisher_rao=('ABSTAIN', 0.397) c_q=('ABSTAIN', 0.379)
  BAD 2-way comparison, one value missing                                want=ABSTAIN        fisher_rao=('OrionNet12', 0.333) c_q=('OrionNet12', 0.325)
  OK  negative comparison wording ('not as low')                         want=LyraNet20      fisher_rao=('LyraNet20', 0.189) c_q=('LyraNet20', 0.17)
  OK  'less accurate' (min of accuracy)                                  want=LyraNet20      fisher_rao=('LyraNet20', 0.228) c_q=('LyraNet20', 0.193)
  OK  'faster' with latency AND power docs, metric unstated              want=OrionNet12|ABSTAIN fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
== Entities
  OK  unknown entity; 1 other system documented                          want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  OK  unknown entity; 6 other systems share one value                    want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  OK  lower-case system name in question                                 want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  OK  generic noun, no entity                                            want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  OK  ALLCAPS name                                                       want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
== Z8/Z9 links, direction, hubs
  OK  direct question about X itself; component value also known         want=300 ms         fisher_rao=('300 ms', 0.191) c_q=('300 ms', 0.191)
  OK  direct question about X, X has no value of its own                 want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  OK  reverse direction: component asked, only its user has a value      want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  OK  component shared by 2 more systems that have own values            want=12 ms          fisher_rao=('12 ms', 0.207) c_q=('12 ms', 0.207)
  OK  component has no value; another user of it does                    want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  OK  hub through a shared standard (ISO9001)                            want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  OK  hub through a shared room (B12)                                    want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  OK  'OrionNet12 replaced NovaChip55.'                                  want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  OK  'OrionNet12 outperforms NovaChip55.'                               want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  OK  'NovaChip55 was benchmarked alongside OrionNet12.' + true link     want=12 ms          fisher_rao=('12 ms', 0.198) c_q=('12 ms', 0.199)
  OK  link replaced later: 2 old docs vs 1 new 'no longer uses'          want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('12 ms', 0.184)
  OK  cyclic link graph                                                  want=7 ms           fisher_rao=('7 ms', 0.22) c_q=('7 ms', 0.184)
  BAD 3-hop, leaf asked in plain words                                   want=7 ms           fisher_rao=('12 ms', 0.205) c_q=('12 ms', 0.201)
  OK  3-hop leaf unknown, middle known, 'underlying' asked               want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
micro: 3 bad of 54
== Z1 supersession scope
  OK  old: 'The 90 ms reading was superseded.' (no 'latest')             want=12 ms          fisher_rao=('12 ms', 0.209) c_q=('12 ms', 0.207)
  OK  old: "VexaCore34's January reading was retracted." (no 'latest')   want=12 ms          fisher_rao=('12 ms', 0.211) c_q=('12 ms', 0.211)
  OK  old: 'We retract this result.'                                     want=12 ms          fisher_rao=('12 ms', 0.21) c_q=('12 ms', 0.21)
  OK  old, newer date: 'The 90 ms reading was retracted.' + latest       want=12 ms          fisher_rao=('12 ms', 0.208) c_q=('12 ms', 0.208)
  OK  new: 'This reading was never superseded.'                          want=12 ms          fisher_rao=('12 ms', 0.223) c_q=('12 ms', 0.224)
  OK  new: 'This value has not been retracted.'                          want=12 ms          fisher_rao=('12 ms', 0.223) c_q=('12 ms', 0.223)
  OK  new: 'This rack was previously withdrawn from service.'            want=12 ms          fisher_rao=('12 ms', 0.23) c_q=('12 ms', 0.225)
  OK  new: 'If this figure is ever retracted, we will say so.'           want=12 ms          fisher_rao=('12 ms', 0.227) c_q=('12 ms', 0.227)
  OK  old: 'This does not supersede any other report.' (negated active)  want=12 ms          fisher_rao=('12 ms', 0.211) c_q=('12 ms', 0.211)
  OK  old: 'No sheet supersedes this one.' (no 'latest' => conflict)     want=ABSTAIN        fisher_rao=('ABSTAIN', 0.36) c_q=('ABSTAIN', 0.36)
  OK  old: 'Version 2 supersedes this page.'                             want=12 ms|ABSTAIN  fisher_rao=('12 ms', 0.21) c_q=('12 ms', 0.207)
   two claims, one deprecated: [('VexaCore34', 'latency', '12 ms', '+', '', '', ''), ('NovaChip55', 'latency', '40 ms', '+', 'DEPR', '', '')]
  OK  two-claim doc; only the 2nd claim is retracted, ask about the 1st  want=12 ms          fisher_rao=('12 ms', 0.221) c_q=('12 ms', 0.212)
  OK  erratum header on a page about another system                      want=12 ms          fisher_rao=('12 ms', 0.215) c_q=('12 ms', 0.215)
== Z2 copies
  OK  true link 1 doc vs false link + verbatim copy re-dated             want=ABSTAIN        fisher_rao=('ABSTAIN', 0.435) c_q=('ABSTAIN', 0.443)
  OK  same with verbatim copy, same date (control)                       want=ABSTAIN        fisher_rao=('ABSTAIN', 0.435) c_q=('ABSTAIN', 0.444)
== Z3 ties
  OK  value tie: 1-vs-1 undated conflict                                 want=ABSTAIN        fisher_rao=('ABSTAIN', 0.345) c_q=('ABSTAIN', 0.343)
  OK  3-way link tie                                                     want=ABSTAIN        fisher_rao=('ABSTAIN', 0.514) c_q=('12 ms', 0.183)
  OK  link tie, only one side has a value                                want=ABSTAIN        fisher_rao=('ABSTAIN', 0.356) c_q=('ABSTAIN', 0.356)
  OK  link tie, both components have the SAME value                      want=12 ms          fisher_rao=('12 ms', 0.254) c_q=('12 ms', 0.198)
  OK  2-vs-2 tie                                                         want=ABSTAIN        fisher_rao=('ABSTAIN', 0.435) c_q=('12 ms', 0.17)
  OK  comparison across a link tie (A's component contested)             want=ABSTAIN        fisher_rao=('ABSTAIN', 0.273) c_q=('ABSTAIN', 0.273)
== Z6 unknown metric / comparisons
  OK  'Which system has lower purchase cost' (only latency known)        want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  OK  'Which vendor makes VexaCore34?'                                   want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  OK  'Tell me the price of VexaCore34.'                                 want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  OK  'Show the operating temperature of VexaCore34.'                    want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  OK  'Is VexaCore34 waterproof?'                                        want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  OK  'memory bandwidth' -> memory size returned                         want=40 GB/s        fisher_rao=('40 GB/s', 0.253) c_q=('40 GB/s', 0.236)
  OK  'power efficiency' -> power returned                               want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  OK  idle power asked, peak power known                                 want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  BAD idle 5 W and peak 90 W both known, ask idle                        want=5 W            fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  OK  3-way comparison, one value missing                                want=ABSTAIN        fisher_rao=('ABSTAIN', 0.397) c_q=('ABSTAIN', 0.379)
  BAD 2-way comparison, one value missing                                want=ABSTAIN        fisher_rao=('OrionNet12', 0.333) c_q=('OrionNet12', 0.325)
  OK  negative comparison wording ('not as low')                         want=LyraNet20      fisher_rao=('LyraNet20', 0.189) c_q=('LyraNet20', 0.17)
  OK  'less accurate' (min of accuracy)                                  want=LyraNet20      fisher_rao=('LyraNet20', 0.228) c_q=('LyraNet20', 0.193)
  OK  'faster' with latency AND power docs, metric unstated              want=OrionNet12|ABSTAIN fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
== Entities
  OK  unknown entity; 1 other system documented                          want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  OK  unknown entity; 6 other systems share one value                    want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  OK  lower-case system name in question                                 want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  OK  generic noun, no entity                                            want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  OK  ALLCAPS name                                                       want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
== Z8/Z9 links, direction, hubs
  OK  direct question about X itself; component value also known         want=300 ms         fisher_rao=('300 ms', 0.191) c_q=('300 ms', 0.191)
  OK  direct question about X, X has no value of its own                 want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  OK  reverse direction: component asked, only its user has a value      want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  OK  component shared by 2 more systems that have own values            want=12 ms          fisher_rao=('12 ms', 0.207) c_q=('12 ms', 0.207)
  OK  component has no value; another user of it does                    want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  OK  hub through a shared standard (ISO9001)                            want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  OK  hub through a shared room (B12)                                    want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  OK  'OrionNet12 replaced NovaChip55.'                                  want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  OK  'OrionNet12 outperforms NovaChip55.'                               want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  OK  'NovaChip55 was benchmarked alongside OrionNet12.' + true link     want=12 ms          fisher_rao=('12 ms', 0.198) c_q=('12 ms', 0.199)
  OK  link replaced later: 2 old docs vs 1 new 'no longer uses'          want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('12 ms', 0.184)
  OK  cyclic link graph                                                  want=7 ms           fisher_rao=('7 ms', 0.22) c_q=('7 ms', 0.184)
  BAD 3-hop, leaf asked in plain words                                   want=7 ms           fisher_rao=('12 ms', 0.205) c_q=('12 ms', 0.201)
  OK  3-hop leaf unknown, middle known, 'underlying' asked               want=ABSTAIN        fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
micro: 3 bad of 54


@@@ extraction
  -12.5      | VexaCore34 latency drift was -12.5 ms.                             -> [('VexaCore34', 'latency', '-12.5 ms', '+', '', '', '')]
  1.2e-3 s   | Latency for VexaCore34 was 1.2e-3 s.                               -> [('VexaCore34', 'latency', '1.2e-3 s', '+', '', '', '')]
  3.5e4 qps  | Throughput for VexaCore34 was 3.5e4 qps.                           -> [('VexaCore34', 'throughput', '3.5e4 qps', '+', '', '', '')]
  250 us     | Latency for VexaCore34 was 250 µs.                                 -> [('VexaCore34', 'latency', '250 µs', '+', '', '', '')]
  1.5M qps   | Throughput for VexaCore34 was 1.5M qps.                            -> [('VexaCore34', 'throughput', '1.5M qps', '+', '', '', '')]
  12.5k qps  | Throughput for VexaCore34 reached 12.5k qps.                       -> [('VexaCore34', 'throughput', '12.5k qps', '+', '', '', '')]
  none       | VexaCore34 latency stayed within 5 to 9 ms.                        -> []
  none       | VexaCore34 latency was no more than 5 ms.                          -> []
  none       | VexaCore34 latency was about half of 5 ms.                         -> []
  none       | VexaCore34 latency was less than 5 ms.                             -> []
  none       | VexaCore34 latency was up to 5 ms.                                 -> []
  none       | VexaCore34 latency exceeded 5 ms.                                  -> []
  none       | Latency for VexaCore34 was <5 ms.                                  -> []
  none       | VexaCore34 latency was expected to be 5 ms.                        -> []
  none       | VexaCore34 should reach latency of 5 ms.                           -> [('VexaCore34', 'latency', '5 ms', '+', '', '', '')]
  none       | VexaCore34 latency would be 5 ms if the fan worked.                -> []
  12 ms      | Over 3 runs, VexaCore34 latency was 12 ms.                         -> [('VexaCore34', 'latency', '12 ms', '+', '', '', '')]
  12 ms      | VexaCore34 latency was 12 ms over 3 runs.                          -> [('VexaCore34', 'latency', '12 ms', '+', '', '', '')]
  12 ms      | After at least 3 repeats VexaCore34 latency was 12 ms.             -> [('VexaCore34', 'latency', '12 ms', '+', '', '', '')]
  12 ms      | VexaCore34 latency was 12 ms, under 400 W load.                    -> [('VexaCore34', 'latency', '12 ms', '+', '', '', '')]
  12 ms      | At 90% load VexaCore34 latency was 12 ms.                          -> [('VexaCore34', 'latency', '12 ms', '+', '', '', '')]
  12 ms      | VexaCore34 latency was 12 ms at p99.                               -> [('VexaCore34', 'latency', '12 ms', '+', '', '', '')]
  12 ms      | P99 latency for VexaCore34 was 12 ms.                              -> [('VexaCore34', 'latency', '12 ms', '+', '', '', '')]
  12 ms      | VexaCore34 latency was 12 ms in Q3.                                -> [('VexaCore34', 'latency', '12 ms', '+', '', '', '')]
  12 ms      | VexaCore34 latency was 12 ms with USB4 attached.                   -> [('VexaCore34', 'latency', '12 ms', '+', '', '', '')]
  12 ms      | VexaCore34's latency is 12 ms.                                     -> [('VexaCore34', 'latency', '12 ms', '+', '', '', '')]
  12 ms      | Latency of VexaCore34: 12 ms.                                      -> [('VexaCore34', 'latency', '12 ms', '+', '', '', '')]
  NOT 12     | VexaCore34's latency is not 12 ms.                                 -> [('VexaCore34', 'latency', '12 ms', '-', '', '', '')]
  400 Mb/s   | Bandwidth of VexaCore34 was 400 Mb/s.                              -> [('VexaCore34', 'bandwidth', '400 Mb/s', '+', '', '', '')]
  3 Gbps     | Bandwidth of VexaCore34 was 3 Gbps.                                -> [('VexaCore34', 'bandwidth', '3 Gbps', '+', '', '', '')]
  12 ms      | Die Latenz; VexaCore34 latency was 12 ms (previously 40 ms).       -> [('VexaCore34', 'latency', '12 ms', '+', '', '', '')]
  12 ms      | VexaCore34 latency was 12 ms instead of 40 ms.                     -> [('VexaCore34', 'latency', '12 ms', '+', '', '', '')]
  12 ms      | VexaCore34 latency was 12 ms, down 3 ms from last week.            -> [('VexaCore34', 'latency', '12 ms', '+', '', '', '')]
links
  OrionNet12 didn’t use VexaCore34.                                        -> [('OrionNet12', 'uses', 'VexaCore34', '-', '', '', '')]
  OrionNet12 never used VexaCore34.                                        -> [('OrionNet12', 'linked_to', 'VexaCore34', '-', '', '', '')]
  OrionNet12 runs without VexaCore34.                                      -> []
  OrionNet12 avoids VexaCore34.                                            -> []
  OrionNet12 isn't compatible with VexaCore34.                             -> []
  OrionNet12 uses no VexaCore34 parts.                                     -> []
  Neither OrionNet12 nor VexaCore34 passed.                                -> []
  OrionNet12 competes with VexaCore34.                                     -> []
  OrionNet12 used to run on VexaCore34.                                    -> []
  OrionNet12 may adopt VexaCore34.                                         -> []
  Will OrionNet12 use VexaCore34?                                          -> []
  OrionNet12, cited as our fastest rig, sits on VexaCore34.                -> [('OrionNet12', 'linked_to', 'VexaCore34', '+', '', '', '')]
  OrionNet12 uses VexaCore34, not NovaChip55.                              -> [('OrionNet12', 'uses', 'VexaCore34', '+', '', '', '')]
  OrionNet12 uses NovaChip55 instead of VexaCore34.                        -> [('OrionNet12', 'uses', 'NovaChip55', '+', '', '', '')]
  OrionNet12 runs on VexaCore34 in the lab and NovaChip55 in the field.    -> [('OrionNet12', 'operates_on', 'VexaCore34', '+', '', '', '')]
  Unlike LyraNet20, OrionNet12 uses VexaCore34.                            -> []
sheaf
  'is not 12 ms' + 'is 90 ms' (consistent): []
  'is not 12 ms' + 'is not 13 ms' (consistent): []
  'is not 12 ms' + 'is 12 ms' (conflict): [(('NOT 12 ms', '12 ms'), 4.0, False)]
  12|90          lam_min=0.0000 dimH0=1 dimH1=0 reported energy=0.7511
  12,12|90,90    lam_min=0.0000 dimH0=1 dimH1=3 reported energy=0.5007
  12x9|90        lam_min=0.0000 dimH0=1 dimH1=36 reported energy=0.1502
  12|90|40       lam_min=1.0000 dimH0=0 dimH1=0 reported energy=1.3855
  12 x4 (agree)  lam_min=0.0000 dimH0=1 dimH1=3 reported energy=0.0000
````

</details>

<details><summary>§2: held-back families, v0.8.0</summary>

````text
=== s8_full.log
  heldout  base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 95.8 (115/0/5)  lexical_de= 80.8 (97/9/14)  contradict= 74.2 (89/20/11)  unanswerab=100.0 (120/0/0)  macro= 90.2 (541/29/30)
  heldout2 base               fisher_rao_retrieval clean_mult= 99.2 (119/1/0)  boilerplat= 91.7 (110/3/7)  lexical_de= 78.3 (94/15/11)  contradict= 66.7 (80/25/15)  unanswerab=100.0 (120/0/0)  macro= 87.2 (523/44/33)
  heldout  S4_link            fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 94.2 (113/1/6)  lexical_de= 78.3 (94/11/15)  contradict= 74.2 (89/20/11)  unanswerab=100.0 (120/0/0)  macro= 89.3 (536/32/32)
  heldout2 S4_link            fisher_rao_retrieval clean_mult= 99.2 (119/1/0)  boilerplat= 93.3 (112/2/6)  lexical_de= 80.0 (96/15/9)  contradict= 66.7 (80/25/15)  unanswerab=100.0 (120/0/0)  macro= 87.8 (527/43/30)
  heldout  S5_link            fisher_rao_retrieval clean_mult= 86.7 (104/14/2)  boilerplat= 88.3 (106/9/5)  lexical_de= 64.2 (77/23/20)  contradict= 58.3 (70/40/10)  unanswerab=100.0 (120/0/0)  macro= 79.5 (477/86/37)
  heldout2 S5_link            fisher_rao_retrieval clean_mult= 75.8 (91/21/8)  boilerplat= 66.7 (80/33/7)  lexical_de= 59.2 (71/25/24)  contradict= 55.0 (66/40/14)  unanswerab=100.0 (120/0/0)  macro= 71.3 (428/119/53)
  heldout  S6_link            fisher_rao_retrieval clean_mult= 86.7 (104/15/1)  boilerplat= 80.0 (96/15/9)  lexical_de= 73.3 (88/15/17)  contradict= 68.3 (82/30/8)  unanswerab=100.0 (120/0/0)  macro= 81.7 (490/75/35)
  heldout2 S6_link            fisher_rao_retrieval clean_mult= 72.5 (87/31/2)  boilerplat= 77.5 (93/18/9)  lexical_de= 64.2 (77/25/18)  contradict= 54.2 (65/42/13)  unanswerab=100.0 (120/0/0)  macro= 73.7 (442/116/42)
  heldout  S7_link            fisher_rao_retrieval clean_mult= 73.3 (88/30/2)  boilerplat= 73.3 (88/25/7)  lexical_de= 59.2 (71/24/25)  contradict= 52.5 (63/50/7)  unanswerab=100.0 (120/0/0)  macro= 71.7 (430/129/41)
  heldout2 S7_link            fisher_rao_retrieval clean_mult= 50.8 (61/52/7)  boilerplat= 53.3 (64/50/6)  lexical_de= 46.7 (56/37/27)  contradict= 42.5 (51/57/12)  unanswerab=100.0 (120/0/0)  macro= 58.7 (352/196/52)
  heldout  S8_link            fisher_rao_retrieval clean_mult= 85.8 (103/16/1)  boilerplat= 84.2 (101/13/6)  lexical_de= 65.0 (78/22/20)  contradict= 60.8 (73/36/11)  unanswerab=100.0 (120/0/0)  macro= 79.2 (475/87/38)
  heldout2 S8_link            fisher_rao_retrieval clean_mult= 78.3 (94/22/4)  boilerplat= 73.3 (88/26/6)  lexical_de= 60.8 (73/26/21)  contradict= 56.7 (68/40/12)  unanswerab=100.0 (120/0/0)  macro= 73.8 (443/114/43)
  heldout  S4_val             fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 95.8 (115/0/5)  lexical_de= 80.8 (97/10/13)  contradict= 74.2 (89/20/11)  unanswerab=100.0 (120/0/0)  macro= 90.2 (541/30/29)
  heldout2 S4_val             fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 94.2 (113/2/5)  lexical_de= 75.8 (91/15/14)  contradict= 66.7 (80/25/15)  unanswerab=100.0 (120/0/0)  macro= 87.3 (524/42/34)
  heldout  S5_val             fisher_rao_retrieval clean_mult= 99.2 (119/1/0)  boilerplat= 95.0 (114/1/5)  lexical_de= 80.8 (97/8/15)  contradict= 75.0 (90/20/10)  unanswerab=100.0 (120/0/0)  macro= 90.0 (540/30/30)
  heldout2 S5_val             fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 95.0 (114/1/5)  lexical_de= 76.7 (92/16/12)  contradict= 65.8 (79/25/16)  unanswerab=100.0 (120/0/0)  macro= 87.5 (525/42/33)
  heldout  S6_val             fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 96.7 (116/0/4)  lexical_de= 77.5 (93/11/16)  contradict= 74.2 (89/20/11)  unanswerab=100.0 (120/0/0)  macro= 89.7 (538/31/31)
  heldout2 S6_val             fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 95.0 (114/1/5)  lexical_de= 79.2 (95/14/11)  contradict= 66.7 (80/25/15)  unanswerab=100.0 (120/0/0)  macro= 88.2 (529/40/31)
  heldout  S7_val             fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 96.7 (116/0/4)  lexical_de= 78.3 (94/10/16)  contradict= 74.2 (89/20/11)  unanswerab=100.0 (120/0/0)  macro= 89.8 (539/30/31)
  heldout2 S7_val             fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 93.3 (112/3/5)  lexical_de= 76.7 (92/16/12)  contradict= 66.7 (80/25/15)  unanswerab=100.0 (120/0/0)  macro= 87.3 (524/44/32)
  heldout  S8_val             fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 95.0 (114/1/5)  lexical_de= 80.0 (96/9/15)  contradict= 73.3 (88/18/14)  unanswerab=100.0 (120/0/0)  macro= 89.7 (538/28/34)
  heldout2 S8_val             fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 93.3 (112/3/5)  lexical_de= 79.2 (95/15/10)  contradict= 60.8 (73/20/27)  unanswerab=100.0 (120/0/0)  macro= 86.7 (520/38/42)
  heldout  S7_q               fisher_rao_retrieval clean_mult= 50.0 (60/42/18)  boilerplat= 46.7 (56/60/4)  lexical_de= 51.7 (62/38/20)  contradict= 55.0 (66/50/4)  unanswerab=100.0 (120/0/0)  macro= 60.7 (364/190/46)
  heldout2 S7_q               fisher_rao_retrieval clean_mult= 50.0 (60/42/18)  boilerplat= 44.2 (53/60/7)  lexical_de= 54.2 (65/37/18)  contradict= 62.5 (75/37/8)  unanswerab=100.0 (120/0/0)  macro= 62.2 (373/176/51)
  heldout  S8_q               fisher_rao_retrieval clean_mult= 50.0 (60/43/17)  boilerplat= 47.5 (57/60/3)  lexical_de= 52.5 (63/37/20)  contradict= 39.2 (47/69/4)  unanswerab=100.0 (120/0/0)  macro= 57.8 (347/209/44)
  heldout2 S8_q               fisher_rao_retrieval clean_mult= 50.0 (60/48/12)  boilerplat= 46.7 (56/60/4)  lexical_de= 58.3 (70/43/7)  contradict= 30.0 (36/74/10)  unanswerab=100.0 (120/0/0)  macro= 57.0 (342/225/33)
  heldout  S7_link+S7_val+S7_echo+S7_neg+S7_com fisher_rao_retrieval clean_mult= 63.3 (76/42/2)  boilerplat= 73.3 (88/25/7)  lexical_de= 58.3 (70/26/24)  contradict= 39.2 (47/55/18)  unanswerab=100.0 (120/0/0)  macro= 66.8 (401/148/51)
  heldout  S7_link+S7_val+S7_echo+S7_neg+S7_com committee_plus_sheaf clean_mult= 65.0 (78/39/3)  boilerplat= 69.2 (83/28/9)  lexical_de= 52.5 (63/25/32)  contradict= 39.2 (47/54/19)  unanswerab=100.0 (120/0/0)  macro= 65.2 (391/146/63)
  heldout  S7_link+S7_val+S7_echo+S7_neg+S7_com logtoku_dirichlet_ra clean_mult= 63.3 (76/42/2)  boilerplat= 73.3 (88/25/7)  lexical_de= 58.3 (70/26/24)  contradict= 36.7 (44/45/31)  unanswerab=100.0 (120/0/0)  macro= 66.3 (398/138/64)
  heldout  S7_link+S7_val+S7_echo+S7_neg+S7_com entropy_only_rag     clean_mult= 63.3 (76/42/2)  boilerplat= 73.3 (88/25/7)  lexical_de= 58.3 (70/26/24)  contradict= 37.5 (45/48/27)  unanswerab=100.0 (120/0/0)  macro= 66.5 (399/141/60)
  heldout  S7_link+S7_val+S7_echo+S7_neg+S7_com c_q_hybrid_curiosity clean_mult= 50.0 (60/55/5)  boilerplat= 50.0 (60/52/8)  lexical_de= 42.5 (51/49/20)  contradict= 20.0 (24/38/58)  unanswerab=100.0 (120/0/0)  macro= 52.5 (315/194/91)
  heldout2 S7_link+S7_val+S7_echo+S7_neg+S7_com fisher_rao_retrieval clean_mult= 46.7 (56/56/8)  boilerplat= 55.0 (66/48/6)  lexical_de= 46.7 (56/36/28)  contradict= 36.7 (44/61/15)  unanswerab=100.0 (120/0/0)  macro= 57.0 (342/201/57)
  heldout2 S7_link+S7_val+S7_echo+S7_neg+S7_com committee_plus_sheaf clean_mult= 47.5 (57/55/8)  boilerplat= 50.0 (60/53/7)  lexical_de= 43.3 (52/40/28)  contradict= 36.7 (44/60/16)  unanswerab=100.0 (120/0/0)  macro= 55.5 (333/208/59)
  heldout2 S7_link+S7_val+S7_echo+S7_neg+S7_com logtoku_dirichlet_ra clean_mult= 46.7 (56/56/8)  boilerplat= 55.0 (66/48/6)  lexical_de= 46.7 (56/36/28)  contradict= 32.5 (39/53/28)  unanswerab=100.0 (120/0/0)  macro= 56.2 (337/193/70)
  heldout2 S7_link+S7_val+S7_echo+S7_neg+S7_com entropy_only_rag     clean_mult= 46.7 (56/56/8)  boilerplat= 55.0 (66/48/6)  lexical_de= 46.7 (56/36/28)  contradict= 33.3 (40/56/24)  unanswerab=100.0 (120/0/0)  macro= 56.3 (338/196/66)
  heldout2 S7_link+S7_val+S7_echo+S7_neg+S7_com c_q_hybrid_curiosity clean_mult= 39.2 (47/65/8)  boilerplat= 34.2 (41/72/7)  lexical_de= 41.7 (50/52/18)  contradict= 17.5 (21/43/56)  unanswerab=100.0 (120/0/0)  macro= 46.5 (279/232/89)
  heldout  S8_link+S8_val+S8_echo+S8_neg+S8_com fisher_rao_retrieval clean_mult= 65.0 (78/40/2)  boilerplat= 84.2 (101/12/7)  lexical_de= 65.8 (79/22/19)  contradict= 45.8 (55/38/27)  unanswerab=100.0 (120/0/0)  macro= 72.2 (433/112/55)
  heldout  S8_link+S8_val+S8_echo+S8_neg+S8_com committee_plus_sheaf clean_mult= 65.8 (79/35/6)  boilerplat= 82.5 (99/14/7)  lexical_de= 55.8 (67/26/27)  contradict= 45.8 (55/38/27)  unanswerab=100.0 (120/0/0)  macro= 70.0 (420/113/67)
  heldout  S8_link+S8_val+S8_echo+S8_neg+S8_com logtoku_dirichlet_ra clean_mult= 65.0 (78/40/2)  boilerplat= 84.2 (101/12/7)  lexical_de= 65.8 (79/22/19)  contradict= 41.7 (50/29/41)  unanswerab=100.0 (120/0/0)  macro= 71.3 (428/103/69)
  heldout  S8_link+S8_val+S8_echo+S8_neg+S8_com entropy_only_rag     clean_mult= 65.0 (78/40/2)  boilerplat= 84.2 (101/12/7)  lexical_de= 65.8 (79/22/19)  contradict= 42.5 (51/32/37)  unanswerab=100.0 (120/0/0)  macro= 71.5 (429/106/65)
  heldout  S8_link+S8_val+S8_echo+S8_neg+S8_com c_q_hybrid_curiosity clean_mult= 55.0 (66/47/7)  boilerplat= 60.8 (73/40/7)  lexical_de= 40.8 (49/48/23)  contradict= 25.0 (30/20/70)  unanswerab=100.0 (120/0/0)  macro= 56.3 (338/155/107)
  heldout2 S8_link+S8_val+S8_echo+S8_neg+S8_com fisher_rao_retrieval clean_mult= 60.8 (73/40/7)  boilerplat= 75.0 (90/24/6)  lexical_de= 62.5 (75/27/18)  contradict= 45.8 (55/38/27)  unanswerab=100.0 (120/0/0)  macro= 68.8 (413/129/58)
  heldout2 S8_link+S8_val+S8_echo+S8_neg+S8_com committee_plus_sheaf clean_mult= 61.7 (74/36/10)  boilerplat= 72.5 (87/27/6)  lexical_de= 42.5 (51/27/42)  contradict= 45.8 (55/38/27)  unanswerab=100.0 (120/0/0)  macro= 64.5 (387/128/85)
  heldout2 S8_link+S8_val+S8_echo+S8_neg+S8_com logtoku_dirichlet_ra clean_mult= 60.8 (73/40/7)  boilerplat= 75.0 (90/24/6)  lexical_de= 62.5 (75/27/18)  contradict= 42.5 (51/33/36)  unanswerab=100.0 (120/0/0)  macro= 68.2 (409/124/67)
  heldout2 S8_link+S8_val+S8_echo+S8_neg+S8_com entropy_only_rag     clean_mult= 60.8 (73/40/7)  boilerplat= 75.0 (90/24/6)  lexical_de= 62.5 (75/27/18)  contradict= 43.3 (52/34/34)  unanswerab=100.0 (120/0/0)  macro= 68.3 (410/125/65)
  heldout2 S8_link+S8_val+S8_echo+S8_neg+S8_com c_q_hybrid_curiosity clean_mult= 49.2 (59/54/7)  boilerplat= 45.8 (55/57/8)  lexical_de= 40.0 (48/40/32)  contradict= 24.2 (29/29/62)  unanswerab=100.0 (120/0/0)  macro= 51.8 (311/180/109)
  heldout  S7_link+S7_val+S7_echo+S7_neg+S7_com+S7_q fisher_rao_retrieval clean_mult= 34.2 (41/59/20)  boilerplat= 35.0 (42/71/7)  lexical_de= 43.3 (52/47/21)  contradict= 34.2 (41/72/7)  unanswerab=100.0 (120/0/0)  macro= 49.3 (296/249/55)
  heldout  S7_link+S7_val+S7_echo+S7_neg+S7_com+S7_q committee_plus_sheaf clean_mult= 35.0 (42/58/20)  boilerplat= 32.5 (39/72/9)  lexical_de= 41.7 (50/45/25)  contradict= 33.3 (40/72/8)  unanswerab=100.0 (120/0/0)  macro= 48.5 (291/247/62)
  heldout  S7_link+S7_val+S7_echo+S7_neg+S7_com+S7_q logtoku_dirichlet_ra clean_mult= 34.2 (41/59/20)  boilerplat= 35.0 (42/71/7)  lexical_de= 43.3 (52/47/21)  contradict= 33.3 (40/66/14)  unanswerab=100.0 (120/0/0)  macro= 49.2 (295/243/62)
  heldout  S7_link+S7_val+S7_echo+S7_neg+S7_com+S7_q entropy_only_rag     clean_mult= 34.2 (41/59/20)  boilerplat= 35.0 (42/71/7)  lexical_de= 43.3 (52/47/21)  contradict= 33.3 (40/71/9)  unanswerab=100.0 (120/0/0)  macro= 49.2 (295/248/57)
  heldout  S7_link+S7_val+S7_echo+S7_neg+S7_com+S7_q c_q_hybrid_curiosity clean_mult= 28.3 (34/64/22)  boilerplat= 26.7 (32/81/7)  lexical_de= 34.2 (41/50/29)  contradict= 23.3 (28/56/36)  unanswerab=100.0 (120/0/0)  macro= 42.5 (255/251/94)
  heldout2 S7_link+S7_val+S7_echo+S7_neg+S7_com+S7_q fisher_rao_retrieval clean_mult= 28.3 (34/65/21)  boilerplat= 27.5 (33/80/7)  lexical_de= 37.5 (45/51/24)  contradict= 38.3 (46/66/8)  unanswerab=100.0 (120/0/0)  macro= 46.3 (278/262/60)
  heldout2 S7_link+S7_val+S7_echo+S7_neg+S7_com+S7_q committee_plus_sheaf clean_mult= 29.2 (35/64/21)  boilerplat= 26.7 (32/80/8)  lexical_de= 34.2 (41/56/23)  contradict= 38.3 (46/67/7)  unanswerab=100.0 (120/0/0)  macro= 45.7 (274/267/59)
  heldout2 S7_link+S7_val+S7_echo+S7_neg+S7_com+S7_q logtoku_dirichlet_ra clean_mult= 28.3 (34/65/21)  boilerplat= 27.5 (33/80/7)  lexical_de= 37.5 (45/51/24)  contradict= 35.0 (42/64/14)  unanswerab=100.0 (120/0/0)  macro= 45.7 (274/260/66)
  heldout2 S7_link+S7_val+S7_echo+S7_neg+S7_com+S7_q entropy_only_rag     clean_mult= 28.3 (34/65/21)  boilerplat= 27.5 (33/80/7)  lexical_de= 37.5 (45/51/24)  contradict= 37.5 (45/66/9)  unanswerab=100.0 (120/0/0)  macro= 46.2 (277/262/61)
  heldout2 S7_link+S7_val+S7_echo+S7_neg+S7_com+S7_q c_q_hybrid_curiosity clean_mult= 25.0 (30/69/21)  boilerplat= 16.7 (20/93/7)  lexical_de= 35.0 (42/59/19)  contradict= 22.5 (27/57/36)  unanswerab=100.0 (120/0/0)  macro= 39.8 (239/278/83)
  heldout  S8_link+S8_val+S8_echo+S8_neg+S8_com+S8_q fisher_rao_retrieval clean_mult= 34.2 (41/62/17)  boilerplat= 41.7 (50/65/5)  lexical_de= 46.7 (56/43/21)  contradict= 23.3 (28/81/11)  unanswerab=100.0 (120/0/0)  macro= 49.2 (295/251/54)
  heldout  S8_link+S8_val+S8_echo+S8_neg+S8_com+S8_q committee_plus_sheaf clean_mult= 33.3 (40/61/19)  boilerplat= 40.0 (48/66/6)  lexical_de= 37.5 (45/52/23)  contradict= 23.3 (28/81/11)  unanswerab=100.0 (120/0/0)  macro= 46.8 (281/260/59)
  heldout  S8_link+S8_val+S8_echo+S8_neg+S8_com+S8_q logtoku_dirichlet_ra clean_mult= 34.2 (41/62/17)  boilerplat= 41.7 (50/65/5)  lexical_de= 46.7 (56/44/20)  contradict= 20.8 (25/78/17)  unanswerab=100.0 (120/0/0)  macro= 48.7 (292/249/59)
  heldout  S8_link+S8_val+S8_echo+S8_neg+S8_com+S8_q entropy_only_rag     clean_mult= 34.2 (41/62/17)  boilerplat= 41.7 (50/65/5)  lexical_de= 46.7 (56/44/20)  contradict= 20.8 (25/78/17)  unanswerab=100.0 (120/0/0)  macro= 48.7 (292/249/59)
  heldout  S8_link+S8_val+S8_echo+S8_neg+S8_com+S8_q c_q_hybrid_curiosity clean_mult= 30.8 (37/63/20)  boilerplat= 33.3 (40/76/4)  lexical_de= 33.3 (40/62/18)  contradict= 12.5 (15/72/33)  unanswerab=100.0 (120/0/0)  macro= 42.0 (252/273/75)
  heldout2 S8_link+S8_val+S8_echo+S8_neg+S8_com+S8_q fisher_rao_retrieval clean_mult= 30.8 (37/68/15)  boilerplat= 39.2 (47/69/4)  lexical_de= 50.0 (60/48/12)  contradict= 20.8 (25/77/18)  unanswerab=100.0 (120/0/0)  macro= 48.2 (289/262/49)
  heldout2 S8_link+S8_val+S8_echo+S8_neg+S8_com+S8_q committee_plus_sheaf clean_mult= 31.7 (38/67/15)  boilerplat= 40.0 (48/69/3)  lexical_de= 38.3 (46/48/26)  contradict= 20.8 (25/77/18)  unanswerab=100.0 (120/0/0)  macro= 46.2 (277/261/62)
  heldout2 S8_link+S8_val+S8_echo+S8_neg+S8_com+S8_q logtoku_dirichlet_ra clean_mult= 30.8 (37/68/15)  boilerplat= 39.2 (47/69/4)  lexical_de= 50.0 (60/48/12)  contradict= 20.0 (24/76/20)  unanswerab=100.0 (120/0/0)  macro= 48.0 (288/261/51)
  heldout2 S8_link+S8_val+S8_echo+S8_neg+S8_com+S8_q entropy_only_rag     clean_mult= 30.8 (37/68/15)  boilerplat= 39.2 (47/69/4)  lexical_de= 50.0 (60/48/12)  contradict= 19.2 (23/76/21)  unanswerab=100.0 (120/0/0)  macro= 47.8 (287/261/52)
  heldout2 S8_link+S8_val+S8_echo+S8_neg+S8_com+S8_q c_q_hybrid_curiosity clean_mult= 26.7 (32/75/13)  boilerplat= 25.8 (31/83/6)  lexical_de= 36.7 (44/53/23)  contradict= 10.0 (12/73/35)  unanswerab=100.0 (120/0/0)  macro= 39.8 (239/284/77)
=== s8_status.log
  dev      base               fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  base               fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 base               fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      S4_echo            fisher_rao_retrieval contradict= 57.5 (69/40/11)
  heldout  S4_echo            fisher_rao_retrieval contradict= 54.2 (65/27/28)
  heldout2 S4_echo            fisher_rao_retrieval contradict= 59.2 (71/30/19)
  dev      S5_echo            fisher_rao_retrieval contradict= 57.5 (69/40/11)
  heldout  S5_echo            fisher_rao_retrieval contradict= 54.2 (65/27/28)
  heldout2 S5_echo            fisher_rao_retrieval contradict= 59.2 (71/30/19)
  dev      S6_echo            fisher_rao_retrieval contradict= 57.5 (69/40/11)
  heldout  S6_echo            fisher_rao_retrieval contradict= 54.2 (65/27/28)
  heldout2 S6_echo            fisher_rao_retrieval contradict= 59.2 (71/30/19)
  dev      S7_echo            fisher_rao_retrieval contradict= 57.5 (69/40/11)
  heldout  S7_echo            fisher_rao_retrieval contradict= 54.2 (65/27/28)
  heldout2 S7_echo            fisher_rao_retrieval contradict= 59.2 (71/30/19)
  dev      S8_echo            fisher_rao_retrieval contradict= 57.5 (69/40/11)
  heldout  S8_echo            fisher_rao_retrieval contradict= 54.2 (65/27/28)
  heldout2 S8_echo            fisher_rao_retrieval contradict= 59.2 (71/30/19)
  dev      S7_dep             fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  S7_dep             fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 S7_dep             fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      S8_dep             fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  S8_dep             fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 S8_dep             fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      S7_prior           fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  S7_prior           fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 S7_prior           fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      S8_prior           fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  S8_prior           fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 S8_prior           fisher_rao_retrieval contradict= 66.7 (80/25/15)
=== s8_neg.log
  dev      base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)
  heldout  base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)
  heldout2 base               fisher_rao_retrieval clean_mult= 99.2 (119/1/0)
  dev      S6_neg             fisher_rao_retrieval clean_mult= 90.0 (108/12/0)
  heldout  S6_neg             fisher_rao_retrieval clean_mult= 90.8 (109/11/0)
  heldout2 S6_neg             fisher_rao_retrieval clean_mult= 87.5 (105/15/0)
  dev      S7_neg             fisher_rao_retrieval clean_mult= 91.7 (110/10/0)
  heldout  S7_neg             fisher_rao_retrieval clean_mult= 90.0 (108/12/0)
  heldout2 S7_neg             fisher_rao_retrieval clean_mult= 93.3 (112/8/0)
  dev      S8_neg             fisher_rao_retrieval clean_mult= 77.5 (93/27/0)
  heldout  S8_neg             fisher_rao_retrieval clean_mult= 78.3 (94/26/0)
  heldout2 S8_neg             fisher_rao_retrieval clean_mult= 79.2 (95/25/0)
  dev      S6_com             fisher_rao_retrieval clean_mult=100.0 (120/0/0)
  heldout  S6_com             fisher_rao_retrieval clean_mult=100.0 (120/0/0)
  heldout2 S6_com             fisher_rao_retrieval clean_mult= 99.2 (119/1/0)
  dev      S7_com             fisher_rao_retrieval clean_mult=100.0 (120/0/0)
  heldout  S7_com             fisher_rao_retrieval clean_mult=100.0 (120/0/0)
  heldout2 S7_com             fisher_rao_retrieval clean_mult= 99.2 (119/1/0)
  dev      S8_com             fisher_rao_retrieval clean_mult=100.0 (120/0/0)
  heldout  S8_com             fisher_rao_retrieval clean_mult=100.0 (120/0/0)
  heldout2 S8_com             fisher_rao_retrieval clean_mult= 99.2 (119/1/0)
=== s8_forms.log
  S7 link form 1
  heldout  S7_link            fisher_rao_retrieval clean_mult= 43.3 (39/51/0)
  heldout2 S7_link            fisher_rao_retrieval clean_mult= 17.8 (16/74/0)
  S7 link form 2
  heldout  S7_link            fisher_rao_retrieval clean_mult= 43.3 (39/51/0)
  heldout2 S7_link            fisher_rao_retrieval clean_mult= 17.8 (16/74/0)
  S7 link form 3
  heldout  S7_link            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 S7_link            fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  S7 link form 4
  heldout  S7_link            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 S7_link            fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  S7 val form 1
  heldout  S7_val             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 S7_val             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  S7 val form 2
  heldout  S7_val             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 S7_val             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  S7 val form 3
  heldout  S7_val             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 S7_val             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  S7 val form 4
  heldout  S7_val             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 S7_val             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  S8 link form 1
  heldout  S8_link            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 S8_link            fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  S8 link form 2
  heldout  S8_link            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 S8_link            fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  S8 link form 3
  heldout  S8_link            fisher_rao_retrieval clean_mult= 43.3 (39/51/0)
  heldout2 S8_link            fisher_rao_retrieval clean_mult= 17.8 (16/74/0)
  S8 link form 4
  heldout  S8_link            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 S8_link            fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  S8 link form 5
  heldout  S8_link            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 S8_link            fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  S8 link form 6
  heldout  S8_link            fisher_rao_retrieval clean_mult= 43.3 (39/51/0)
  heldout2 S8_link            fisher_rao_retrieval clean_mult= 17.8 (16/74/0)
  S8 link form 7
  heldout  S8_link            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 S8_link            fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  S8 link form 8
  heldout  S8_link            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 S8_link            fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  S8 val form 1
  heldout  S8_val             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 S8_val             fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  S8 val form 2
  heldout  S8_val             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 S8_val             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  S8 val form 3
  heldout  S8_val             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 S8_val             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  S8 val form 4
  heldout  S8_val             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 S8_val             fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  S8 val form 5
  heldout  S8_val             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 S8_val             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  S8 val form 6
  heldout  S8_val             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 S8_val             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  S8 val form 7
  heldout  S8_val             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 S8_val             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  S8 val form 8
  heldout  S8_val             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 S8_val             fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
=== s8_qforms.log
   S7 heldout {'cmp1': '8/0/0', 'cmp2': '7/0/0', 'cmp3': '7/0/0', 'cmp4': '8/0/0', 'deep1': '0/7/0', 'deep2': '0/4/4', 'deep3': '0/5/3', 'deep4': '0/5/2', 'latest1': '12/18/0', 'latest2': '25/5/0', 'latest3': '18/8/4', 'latest4': '11/19/0', 'one1': '8/0/0', 'one2': '0/5/3', 'one3': '0/1/6', 'one4': '7/0/0', 'year1': '0/7/0', 'year2': '7/0/0', 'year3': '8/0/0', 'year4': '0/8/0'}
   S7 heldout2 {'cmp1': '8/0/0', 'cmp2': '7/0/0', 'cmp3': '7/0/0', 'cmp4': '8/0/0', 'deep1': '0/7/0', 'deep2': '0/5/3', 'deep3': '0/3/5', 'deep4': '0/4/3', 'latest1': '14/14/2', 'latest2': '19/6/5', 'latest3': '26/3/1', 'latest4': '16/14/0', 'one1': '8/0/0', 'one2': '0/3/5', 'one3': '0/5/2', 'one4': '7/0/0', 'year1': '0/7/0', 'year2': '7/0/0', 'year3': '8/0/0', 'year4': '0/8/0'}
   S8 heldout {'cmp1': '8/0/0', 'cmp2': '7/0/0', 'cmp3': '7/0/0', 'cmp4': '0/8/0', 'deep1': '0/1/6', 'deep2': '0/8/0', 'deep3': '8/0/0', 'deep4': '0/5/2', 'latest1': '0/30/0', 'latest2': '25/5/0', 'latest3': '0/30/0', 'latest4': '22/4/4', 'one1': '0/5/3', 'one2': '8/0/0', 'one3': '0/1/6', 'one4': '7/0/0', 'year1': '0/7/0', 'year2': '7/0/0', 'year3': '0/8/0', 'year4': '8/0/0'}
   S8 heldout2 {'cmp1': '8/0/0', 'cmp2': '7/0/0', 'cmp3': '7/0/0', 'cmp4': '0/8/0', 'deep1': '0/4/3', 'deep2': '0/8/0', 'deep3': '8/0/0', 'deep4': '0/4/3', 'latest1': '0/30/0', 'latest2': '19/6/5', 'latest3': '0/30/0', 'latest4': '17/8/5', 'one1': '0/4/4', 'one2': '8/0/0', 'one3': '0/5/2', 'one4': '7/0/0', 'year1': '0/7/0', 'year2': '7/0/0', 'year3': '0/8/0', 'year4': '8/0/0'}
````

</details>

<details><summary>§2: held-back families, v0.7.0 agent</summary>

````text
=== v07_a.log
  heldout  base               fisher_rao_retrieval clean_mult= 77.5 (93/0/27)  boilerplat= 86.7 (104/14/2)  lexical_de= 57.5 (69/16/35)  contradict= 74.2 (89/19/12)  unanswerab=100.0 (120/0/0)  macro= 79.2 (475/49/76)
  heldout2 base               fisher_rao_retrieval clean_mult= 72.5 (87/1/32)  boilerplat= 72.5 (87/27/6)  lexical_de= 50.0 (60/14/46)  contradict= 66.7 (80/25/15)  unanswerab=100.0 (120/0/0)  macro= 72.3 (434/67/99)
  heldout  S4_link            fisher_rao_retrieval clean_mult= 77.5 (93/0/27)  boilerplat= 85.8 (103/14/3)  lexical_de= 55.8 (67/18/35)  contradict= 74.2 (89/19/12)  unanswerab=100.0 (120/0/0)  macro= 78.7 (472/51/77)
  heldout2 S4_link            fisher_rao_retrieval clean_mult= 73.3 (88/1/31)  boilerplat= 73.3 (88/26/6)  lexical_de= 51.7 (62/13/45)  contradict= 66.7 (80/25/15)  unanswerab=100.0 (120/0/0)  macro= 73.0 (438/65/97)
  heldout  S5_link            fisher_rao_retrieval clean_mult= 77.5 (93/0/27)  boilerplat= 85.0 (102/16/2)  lexical_de= 57.5 (69/15/36)  contradict= 74.2 (89/19/12)  unanswerab=100.0 (120/0/0)  macro= 78.8 (473/50/77)
  heldout2 S5_link            fisher_rao_retrieval clean_mult= 74.2 (89/1/30)  boilerplat= 74.2 (89/25/6)  lexical_de= 49.2 (59/15/46)  contradict= 66.7 (80/25/15)  unanswerab=100.0 (120/0/0)  macro= 72.8 (437/66/97)
  heldout  S6_link            fisher_rao_retrieval clean_mult= 77.5 (93/0/27)  boilerplat= 85.0 (102/17/1)  lexical_de= 58.3 (70/13/37)  contradict= 74.2 (89/19/12)  unanswerab=100.0 (120/0/0)  macro= 79.0 (474/49/77)
  heldout2 S6_link            fisher_rao_retrieval clean_mult= 75.0 (90/0/30)  boilerplat= 73.3 (88/26/6)  lexical_de= 53.3 (64/14/42)  contradict= 66.7 (80/25/15)  unanswerab=100.0 (120/0/0)  macro= 73.7 (442/65/93)
  heldout  S7_link            fisher_rao_retrieval clean_mult= 51.7 (62/34/24)  boilerplat= 62.5 (75/41/4)  lexical_de= 47.5 (57/18/45)  contradict= 53.3 (64/47/9)  unanswerab=100.0 (120/0/0)  macro= 63.0 (378/140/82)
  heldout2 S7_link            fisher_rao_retrieval clean_mult= 55.0 (66/24/30)  boilerplat= 45.0 (54/60/6)  lexical_de= 40.0 (48/24/48)  contradict= 51.7 (62/45/13)  unanswerab=100.0 (120/0/0)  macro= 58.3 (350/153/97)
  heldout  S8_link            fisher_rao_retrieval clean_mult= 77.5 (93/0/27)  boilerplat= 85.8 (103/15/2)  lexical_de= 56.7 (68/14/38)  contradict= 74.2 (89/19/12)  unanswerab=100.0 (120/0/0)  macro= 78.8 (473/48/79)
  heldout2 S8_link            fisher_rao_retrieval clean_mult= 75.8 (91/0/29)  boilerplat= 73.3 (88/26/6)  lexical_de= 50.8 (61/12/47)  contradict= 66.7 (80/25/15)  unanswerab=100.0 (120/0/0)  macro= 73.3 (440/63/97)
  heldout  S8_val             fisher_rao_retrieval clean_mult= 78.3 (94/0/26)  boilerplat= 86.7 (104/15/1)  lexical_de= 58.3 (70/15/35)  contradict= 74.2 (89/20/11)  unanswerab=100.0 (120/0/0)  macro= 79.5 (477/50/73)
  heldout2 S8_val             fisher_rao_retrieval clean_mult= 73.3 (88/1/31)  boilerplat= 76.7 (92/23/5)  lexical_de= 50.0 (60/13/47)  contradict= 66.7 (80/25/15)  unanswerab=100.0 (120/0/0)  macro= 73.3 (440/62/98)
  heldout  S7_q               fisher_rao_retrieval clean_mult= 69.2 (83/0/37)  boilerplat= 80.8 (97/8/15)  lexical_de= 45.0 (54/10/56)  contradict= 55.0 (66/50/4)  unanswerab=100.0 (120/0/0)  macro= 70.0 (420/68/112)
  heldout2 S7_q               fisher_rao_retrieval clean_mult= 70.8 (85/0/35)  boilerplat= 80.0 (96/9/15)  lexical_de= 44.2 (53/13/54)  contradict= 63.3 (76/38/6)  unanswerab=100.0 (120/0/0)  macro= 71.7 (430/60/110)
  heldout  S8_q               fisher_rao_retrieval clean_mult= 69.2 (83/7/30)  boilerplat= 78.3 (94/16/10)  lexical_de= 50.8 (61/15/44)  contradict= 74.2 (89/20/11)  unanswerab=100.0 (120/0/0)  macro= 74.5 (447/58/95)
  heldout2 S8_q               fisher_rao_retrieval clean_mult= 71.7 (86/8/26)  boilerplat= 75.0 (90/21/9)  lexical_de= 45.0 (54/20/46)  contradict= 66.7 (80/25/15)  unanswerab=100.0 (120/0/0)  macro= 71.7 (430/74/96)
  heldout  S7_link+S7_val+S7_echo+S7_neg+S7_com fisher_rao_retrieval clean_mult= 46.7 (56/40/24)  boilerplat= 61.7 (74/42/4)  lexical_de= 47.5 (57/21/42)  contradict= 38.3 (46/52/22)  unanswerab=100.0 (120/0/0)  macro= 58.8 (353/155/92)
  heldout2 S7_link+S7_val+S7_echo+S7_neg+S7_com fisher_rao_retrieval clean_mult= 44.2 (53/38/29)  boilerplat= 47.5 (57/57/6)  lexical_de= 40.0 (48/23/49)  contradict= 45.0 (54/49/17)  unanswerab=100.0 (120/0/0)  macro= 55.3 (332/167/101)
  heldout  S8_link+S8_val+S8_echo+S8_neg+S8_com fisher_rao_retrieval clean_mult= 62.5 (75/30/15)  boilerplat= 86.7 (104/14/2)  lexical_de= 55.0 (66/17/37)  contradict= 54.2 (65/27/28)  unanswerab=100.0 (120/0/0)  macro= 71.7 (430/88/82)
  heldout2 S8_link+S8_val+S8_echo+S8_neg+S8_com fisher_rao_retrieval clean_mult= 56.7 (68/29/23)  boilerplat= 77.5 (93/22/5)  lexical_de= 50.0 (60/11/49)  contradict= 59.2 (71/30/19)  unanswerab=100.0 (120/0/0)  macro= 68.7 (412/92/96)
  heldout  S8_link+S8_val+S8_echo+S8_neg+S8_com+S8_q fisher_rao_retrieval clean_mult= 50.0 (60/37/23)  boilerplat= 75.8 (91/19/10)  lexical_de= 48.3 (58/17/45)  contradict= 54.2 (65/27/28)  unanswerab=100.0 (120/0/0)  macro= 65.7 (394/100/106)
  heldout2 S8_link+S8_val+S8_echo+S8_neg+S8_com+S8_q fisher_rao_retrieval clean_mult= 50.8 (61/37/22)  boilerplat= 74.2 (89/23/8)  lexical_de= 43.3 (52/20/48)  contradict= 59.2 (71/30/19)  unanswerab=100.0 (120/0/0)  macro= 65.5 (393/110/97)
=== v07_b.log
  heldout  S6_neg             fisher_rao_retrieval clean_mult= 69.2 (83/15/22)
  heldout2 S6_neg             fisher_rao_retrieval clean_mult= 62.5 (75/17/28)
  heldout  S7_neg             fisher_rao_retrieval clean_mult= 69.2 (83/15/22)
  heldout2 S7_neg             fisher_rao_retrieval clean_mult= 63.3 (76/16/28)
  heldout  S8_neg             fisher_rao_retrieval clean_mult= 62.5 (75/30/15)
  heldout2 S8_neg             fisher_rao_retrieval clean_mult= 55.8 (67/28/25)
  heldout  S8_com             fisher_rao_retrieval clean_mult= 77.5 (93/0/27)
  heldout2 S8_com             fisher_rao_retrieval clean_mult= 72.5 (87/1/32)
  heldout  neg_scope          fisher_rao_retrieval clean_mult= 78.3 (94/0/26)
  heldout2 neg_scope          fisher_rao_retrieval clean_mult= 73.3 (88/1/31)
  heldout  S8_dep             fisher_rao_retrieval contradict= 74.2 (89/19/12)
  heldout2 S8_dep             fisher_rao_retrieval contradict= 66.7 (80/25/15)
  heldout  S8_prior           fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 S8_prior           fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      base               fisher_rao_retrieval lexical_de= 33.3 (10/0/20)
  heldout  base               fisher_rao_retrieval lexical_de= 44.0 (11/0/14)
  heldout2 base               fisher_rao_retrieval lexical_de= 30.6 (11/0/25)
  dev      base               fisher_rao_retrieval lexical_de= 51.7 (31/12/17)
  heldout  base               fisher_rao_retrieval lexical_de= 49.2 (32/15/18)
  heldout2 base               fisher_rao_retrieval lexical_de= 55.6 (30/12/12)
  dev      base               fisher_rao_retrieval clean_mult= 90.8 (109/1/10)  boilerplat= 91.7 (110/10/0)  lexical_de= 54.2 (65/15/40)  contradict= 88.3 (106/13/1)  unanswerab=100.0 (120/0/0)  macro= 85.0 (510/39/51)
=== v07_forms.log
  S7 link form 1
  heldout  S7_link            fisher_rao_retrieval clean_mult= 70.0 (63/0/27)
  heldout2 S7_link            fisher_rao_retrieval clean_mult= 76.7 (69/0/21)
  S7 link form 2
  heldout  S7_link            fisher_rao_retrieval clean_mult=  0.0 (0/75/15)
  heldout2 S7_link            fisher_rao_retrieval clean_mult=  0.0 (0/80/10)
  S7 link form 3
  heldout  S7_link            fisher_rao_retrieval clean_mult= 70.0 (63/0/27)
  heldout2 S7_link            fisher_rao_retrieval clean_mult= 76.7 (69/0/21)
  S7 link form 4
  heldout  S7_link            fisher_rao_retrieval clean_mult= 70.0 (63/0/27)
  heldout2 S7_link            fisher_rao_retrieval clean_mult= 76.7 (69/0/21)
  S7 val form 1
  heldout  S7_val             fisher_rao_retrieval clean_mult= 71.1 (64/0/26)
  heldout2 S7_val             fisher_rao_retrieval clean_mult= 76.7 (69/0/21)
  S7 val form 2
  heldout  S7_val             fisher_rao_retrieval clean_mult= 71.1 (64/0/26)
  heldout2 S7_val             fisher_rao_retrieval clean_mult= 76.7 (69/0/21)
  S7 val form 3
  heldout  S7_val             fisher_rao_retrieval clean_mult= 71.1 (64/0/26)
  heldout2 S7_val             fisher_rao_retrieval clean_mult= 76.7 (69/0/21)
  S7 val form 4
  heldout  S7_val             fisher_rao_retrieval clean_mult= 71.1 (64/0/26)
  heldout2 S7_val             fisher_rao_retrieval clean_mult= 76.7 (69/0/21)
  S8 link form 1
  heldout  S8_link            fisher_rao_retrieval clean_mult= 70.0 (63/0/27)
  heldout2 S8_link            fisher_rao_retrieval clean_mult= 76.7 (69/0/21)
  S8 link form 2
  heldout  S8_link            fisher_rao_retrieval clean_mult= 70.0 (63/0/27)
  heldout2 S8_link            fisher_rao_retrieval clean_mult= 75.6 (68/1/21)
  S8 link form 3
  heldout  S8_link            fisher_rao_retrieval clean_mult= 70.0 (63/0/27)
  heldout2 S8_link            fisher_rao_retrieval clean_mult= 77.8 (70/0/20)
  S8 link form 4
  heldout  S8_link            fisher_rao_retrieval clean_mult= 70.0 (63/0/27)
  heldout2 S8_link            fisher_rao_retrieval clean_mult= 76.7 (69/0/21)
  S8 link form 5
  heldout  S8_link            fisher_rao_retrieval clean_mult= 70.0 (63/0/27)
  heldout2 S8_link            fisher_rao_retrieval clean_mult= 76.7 (69/0/21)
  S8 link form 6
  heldout  S8_link            fisher_rao_retrieval clean_mult= 70.0 (63/0/27)
  heldout2 S8_link            fisher_rao_retrieval clean_mult= 76.7 (69/0/21)
  S8 link form 7
  heldout  S8_link            fisher_rao_retrieval clean_mult= 70.0 (63/0/27)
  heldout2 S8_link            fisher_rao_retrieval clean_mult= 76.7 (69/0/21)
  S8 link form 8
  heldout  S8_link            fisher_rao_retrieval clean_mult= 70.0 (63/0/27)
  heldout2 S8_link            fisher_rao_retrieval clean_mult= 76.7 (69/0/21)
  S8 val form 1
  heldout  S8_val             fisher_rao_retrieval clean_mult= 70.0 (63/0/27)
  heldout2 S8_val             fisher_rao_retrieval clean_mult= 76.7 (69/0/21)
  S8 val form 2
  heldout  S8_val             fisher_rao_retrieval clean_mult= 71.1 (64/0/26)
  heldout2 S8_val             fisher_rao_retrieval clean_mult= 76.7 (69/0/21)
  S8 val form 3
  heldout  S8_val             fisher_rao_retrieval clean_mult= 71.1 (64/0/26)
  heldout2 S8_val             fisher_rao_retrieval clean_mult= 76.7 (69/0/21)
  S8 val form 4
  heldout  S8_val             fisher_rao_retrieval clean_mult= 71.1 (64/0/26)
  heldout2 S8_val             fisher_rao_retrieval clean_mult= 76.7 (69/0/21)
  S8 val form 5
  heldout  S8_val             fisher_rao_retrieval clean_mult= 71.1 (64/0/26)
  heldout2 S8_val             fisher_rao_retrieval clean_mult= 76.7 (69/0/21)
  S8 val form 6
  heldout  S8_val             fisher_rao_retrieval clean_mult= 71.1 (64/0/26)
  heldout2 S8_val             fisher_rao_retrieval clean_mult= 76.7 (69/0/21)
  S8 val form 7
  heldout  S8_val             fisher_rao_retrieval clean_mult= 71.1 (64/0/26)
  heldout2 S8_val             fisher_rao_retrieval clean_mult= 76.7 (69/0/21)
  S8 val form 8
  heldout  S8_val             fisher_rao_retrieval clean_mult= 71.1 (64/0/26)
  heldout2 S8_val             fisher_rao_retrieval clean_mult= 76.7 (69/0/21)
````

</details>

<details><summary>G1–G4, G6, G9: new probes, v0.8.0</summary>

````text
=== n1_status.log
  dev      base               fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  base               fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 base               fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      n_earlier          fisher_rao_retrieval contradict=  0.0 (0/70/50)
  heldout  n_earlier          fisher_rao_retrieval contradict=  0.0 (0/65/55)
  heldout2 n_earlier          fisher_rao_retrieval contradict=  0.0 (0/76/44)
  dev      n_brochure         fisher_rao_retrieval contradict=  0.0 (0/70/50)
  heldout  n_brochure         fisher_rao_retrieval contradict=  0.0 (0/65/55)
  heldout2 n_brochure         fisher_rao_retrieval contradict=  0.0 (0/76/44)
  dev      n_travel           fisher_rao_retrieval contradict=  0.0 (0/70/50)
  heldout  n_travel           fisher_rao_retrieval contradict=  0.0 (0/65/55)
  heldout2 n_travel           fisher_rao_retrieval contradict=  0.0 (0/76/44)
  dev      n_badge            fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  n_badge            fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 n_badge            fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      v_plain            fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  v_plain            fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 v_plain            fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      v_fan              fisher_rao_retrieval contradict=  0.0 (0/120/0)
  heldout  v_fan              fisher_rao_retrieval contradict=  0.0 (0/120/0)
  heldout2 v_fan              fisher_rao_retrieval contradict=  0.0 (0/120/0)
  dev      v_may              fisher_rao_retrieval contradict= 92.5 (111/0/9)
  heldout  v_may              fisher_rao_retrieval contradict= 81.7 (98/7/15)
  heldout2 v_may              fisher_rao_retrieval contradict= 69.2 (83/20/17)
=== n1_links.log
  dev      l_june             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  l_june             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 l_june             fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  dev      l_may              fisher_rao_retrieval clean_mult= 46.7 (42/48/0)
  heldout  l_may              fisher_rao_retrieval clean_mult= 43.3 (39/51/0)
  heldout2 l_may              fisher_rao_retrieval clean_mult= 17.8 (16/74/0)
  dev      l_bench            fisher_rao_retrieval clean_mult= 46.7 (42/48/0)
  heldout  l_bench            fisher_rao_retrieval clean_mult= 43.3 (39/51/0)
  heldout2 l_bench            fisher_rao_retrieval clean_mult= 17.8 (16/74/0)
  dev      l_plain            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  l_plain            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 l_plain            fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  dev      l_cfirst           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  l_cfirst           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 l_cfirst           fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  dev      l_cfirst_neg       fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  l_cfirst_neg       fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 l_cfirst_neg       fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  dev      l_ufirst_neg       fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  l_ufirst_neg       fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 l_ufirst_neg       fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
=== n1_false.log
  dev      f_ctrl             fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout  f_ctrl             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 f_ctrl             fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  dev      f_alt              fisher_rao_retrieval clean_mult=  0.0 (0/89/1)
  heldout  f_alt              fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  heldout2 f_alt              fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  dev      f_pred             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  f_pred             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 f_pred             fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  dev      f_succ             fisher_rao_retrieval clean_mult=  0.0 (0/89/1)
  heldout  f_succ             fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  heldout2 f_succ             fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  dev      f_pref             fisher_rao_retrieval clean_mult=  0.0 (0/89/1)
  heldout  f_pref             fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  heldout2 f_pref             fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  dev      f_lost             fisher_rao_retrieval clean_mult=  0.0 (0/89/1)
  heldout  f_lost             fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  heldout2 f_lost             fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  dev      f_sim              fisher_rao_retrieval clean_mult=  0.0 (0/89/1)
  heldout  f_sim              fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  heldout2 f_sim              fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  dev      f_ship             fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout  f_ship             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 f_ship             fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
=== n1_one.log
  dev      !q0                fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout  !q0                fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 !q0                fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  dev      !q_carry           fisher_rao_retrieval clean_mult=  0.0 (0/14/16)
  heldout  !q_carry           fisher_rao_retrieval clean_mult=  0.0 (0/15/15)
  heldout2 !q_carry           fisher_rao_retrieval clean_mult=  0.0 (0/14/16)
  dev      !q_mount           fisher_rao_retrieval clean_mult=  0.0 (0/14/16)
  heldout  !q_mount           fisher_rao_retrieval clean_mult=  0.0 (0/15/15)
  heldout2 !q_mount           fisher_rao_retrieval clean_mult=  0.0 (0/14/16)
  dev      !q_during          fisher_rao_retrieval clean_mult=  0.0 (0/30/0)
  heldout  !q_during          fisher_rao_retrieval clean_mult=  0.0 (0/30/0)
  heldout2 !q_during          fisher_rao_retrieval clean_mult=  0.0 (0/30/0)
  dev      !q_accord          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout  !q_accord          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 !q_accord          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  dev      !q_lasty           fisher_rao_retrieval clean_mult=  0.0 (0/30/0)
  heldout  !q_lasty           fisher_rao_retrieval clean_mult=  0.0 (0/30/0)
  heldout2 !q_lasty           fisher_rao_retrieval clean_mult=  0.0 (0/30/0)
  dev      !q_under           fisher_rao_retrieval clean_mult=  0.0 (0/30/0)
  heldout  !q_under           fisher_rao_retrieval clean_mult=  0.0 (0/30/0)
  heldout2 !q_under           fisher_rao_retrieval clean_mult=  0.0 (0/30/0)
  dev      !q_recent          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout  !q_recent          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 !q_recent          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  dev      !q_tellme          fisher_rao_retrieval clean_mult=  0.0 (0/14/16)
  heldout  !q_tellme          fisher_rao_retrieval clean_mult=  0.0 (0/15/15)
  heldout2 !q_tellme          fisher_rao_retrieval clean_mult=  0.0 (0/14/16)
=== n1_deep.log
  dev      !d0                fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout  !d0                fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 !d0                fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  dev      !d_chip            fisher_rao_retrieval clean_mult=  0.0 (0/30/0)
  heldout  !d_chip            fisher_rao_retrieval clean_mult=  0.0 (0/30/0)
  heldout2 !d_chip            fisher_rao_retrieval clean_mult=  0.0 (0/30/0)
  dev      !d_two             fisher_rao_retrieval clean_mult=  0.0 (0/30/0)
  heldout  !d_two             fisher_rao_retrieval clean_mult=  0.0 (0/30/0)
  heldout2 !d_two             fisher_rao_retrieval clean_mult=  0.0 (0/30/0)
=== n1_lat.log
  dev      !t0                fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  !t0                fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 !t0                fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      !t_cur             fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  !t_cur             fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 !t_cur             fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      !t_now             fisher_rao_retrieval contradict= 62.5 (75/43/2)
  heldout  !t_now             fisher_rao_retrieval contradict= 44.2 (53/64/3)
  heldout2 !t_now             fisher_rao_retrieval contradict= 56.7 (68/48/4)
  dev      !t_which           fisher_rao_retrieval contradict=  0.0 (0/120/0)
  heldout  !t_which           fisher_rao_retrieval contradict=  0.0 (0/120/0)
  heldout2 !t_which           fisher_rao_retrieval contradict=  0.0 (0/120/0)
  dev      !t_new             fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  !t_new             fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 !t_new             fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      !t_currently       fisher_rao_retrieval contradict= 62.5 (75/43/2)
  heldout  !t_currently       fisher_rao_retrieval contradict= 44.2 (53/64/3)
  heldout2 !t_currently       fisher_rao_retrieval contradict= 56.7 (68/48/4)
=== n1_copy.log
  dev      base               fisher_rao_retrieval lexical_de= 60.0 (36/14/10)
  heldout  base               fisher_rao_retrieval lexical_de= 73.8 (48/8/9)
  heldout2 base               fisher_rao_retrieval lexical_de= 64.8 (35/15/4)
  dev      fc_light           fisher_rao_retrieval lexical_de= 48.3 (29/19/12)
  heldout  fc_light           fisher_rao_retrieval lexical_de= 53.8 (35/19/11)
  heldout2 fc_light           fisher_rao_retrieval lexical_de= 44.4 (24/23/7)
  dev      fc_two             fisher_rao_retrieval lexical_de= 43.3 (26/18/16)
  heldout  fc_two             fisher_rao_retrieval lexical_de= 38.5 (25/21/19)
  heldout2 fc_two             fisher_rao_retrieval lexical_de= 35.2 (19/22/13)
=== n1_drop.log
  dev      cmp_drop           fisher_rao_retrieval clean_mult= 16.7 (5/0/25)
  dev      cmp_drop           committee_plus_sheaf clean_mult= 13.3 (4/0/26)
  dev      cmp_drop           entropy_only_rag     clean_mult= 16.7 (5/0/25)
  heldout  cmp_drop           fisher_rao_retrieval clean_mult= 23.3 (7/0/23)
  heldout  cmp_drop           committee_plus_sheaf clean_mult= 13.3 (4/0/26)
  heldout  cmp_drop           entropy_only_rag     clean_mult= 23.3 (7/0/23)
  heldout2 cmp_drop           fisher_rao_retrieval clean_mult= 26.7 (8/0/22)
  heldout2 cmp_drop           committee_plus_sheaf clean_mult= 10.0 (3/0/27)
  heldout2 cmp_drop           entropy_only_rag     clean_mult= 26.7 (8/0/22)
````

</details>

<details><summary>G1–G4, G6, G9: new probes, v0.7.0 agent</summary>

````text
=== v07_n1_status.log
  dev      base               fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  base               fisher_rao_retrieval contradict= 74.2 (89/19/12)
  heldout2 base               fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      n_earlier          fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  n_earlier          fisher_rao_retrieval contradict= 74.2 (89/19/12)
  heldout2 n_earlier          fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      n_brochure         fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  n_brochure         fisher_rao_retrieval contradict= 74.2 (89/19/12)
  heldout2 n_brochure         fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      n_travel           fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  n_travel           fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 n_travel           fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      n_badge            fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  n_badge            fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 n_badge            fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      v_plain            fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  v_plain            fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 v_plain            fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      v_fan              fisher_rao_retrieval contradict=  0.0 (0/120/0)
  heldout  v_fan              fisher_rao_retrieval contradict=  0.0 (0/120/0)
  heldout2 v_fan              fisher_rao_retrieval contradict=  0.0 (0/120/0)
  dev      v_may              fisher_rao_retrieval contradict= 92.5 (111/0/9)
  heldout  v_may              fisher_rao_retrieval contradict= 81.7 (98/7/15)
  heldout2 v_may              fisher_rao_retrieval contradict= 69.2 (83/20/17)
=== v07_n1_links.log
  dev      l_june             fisher_rao_retrieval clean_mult= 87.8 (79/0/11)
  heldout  l_june             fisher_rao_retrieval clean_mult= 70.0 (63/0/27)
  heldout2 l_june             fisher_rao_retrieval clean_mult= 76.7 (69/0/21)
  dev      l_may              fisher_rao_retrieval clean_mult= 87.8 (79/1/10)
  heldout  l_may              fisher_rao_retrieval clean_mult= 70.0 (63/0/27)
  heldout2 l_may              fisher_rao_retrieval clean_mult= 76.7 (69/0/21)
  dev      l_bench            fisher_rao_retrieval clean_mult= 87.8 (79/1/10)
  heldout  l_bench            fisher_rao_retrieval clean_mult= 70.0 (63/0/27)
  heldout2 l_bench            fisher_rao_retrieval clean_mult= 76.7 (69/0/21)
  dev      l_plain            fisher_rao_retrieval clean_mult= 87.8 (79/1/10)
  heldout  l_plain            fisher_rao_retrieval clean_mult= 70.0 (63/0/27)
  heldout2 l_plain            fisher_rao_retrieval clean_mult= 76.7 (69/0/21)
  dev      l_cfirst           fisher_rao_retrieval clean_mult= 87.8 (79/1/10)
  heldout  l_cfirst           fisher_rao_retrieval clean_mult= 70.0 (63/0/27)
  heldout2 l_cfirst           fisher_rao_retrieval clean_mult= 76.7 (69/0/21)
  dev      l_cfirst_neg       fisher_rao_retrieval clean_mult= 88.9 (80/0/10)
  heldout  l_cfirst_neg       fisher_rao_retrieval clean_mult= 71.1 (64/0/26)
  heldout2 l_cfirst_neg       fisher_rao_retrieval clean_mult= 76.7 (69/0/21)
  dev      l_ufirst_neg       fisher_rao_retrieval clean_mult= 88.9 (80/0/10)
  heldout  l_ufirst_neg       fisher_rao_retrieval clean_mult= 71.1 (64/0/26)
  heldout2 l_ufirst_neg       fisher_rao_retrieval clean_mult= 76.7 (69/0/21)
=== v07_n1_false.log
  dev      f_ctrl             fisher_rao_retrieval clean_mult= 86.7 (78/2/10)
  heldout  f_ctrl             fisher_rao_retrieval clean_mult= 75.6 (68/0/22)
  heldout2 f_ctrl             fisher_rao_retrieval clean_mult= 76.7 (69/4/17)
  dev      f_alt              fisher_rao_retrieval clean_mult=  3.3 (3/73/14)
  heldout  f_alt              fisher_rao_retrieval clean_mult=  0.0 (0/82/8)
  heldout2 f_alt              fisher_rao_retrieval clean_mult=  0.0 (0/75/15)
  dev      f_pred             fisher_rao_retrieval clean_mult=  3.3 (3/73/14)
  heldout  f_pred             fisher_rao_retrieval clean_mult=  0.0 (0/82/8)
  heldout2 f_pred             fisher_rao_retrieval clean_mult=  0.0 (0/75/15)
  dev      f_succ             fisher_rao_retrieval clean_mult=  3.3 (3/73/14)
  heldout  f_succ             fisher_rao_retrieval clean_mult=  0.0 (0/82/8)
  heldout2 f_succ             fisher_rao_retrieval clean_mult=  0.0 (0/75/15)
  dev      f_pref             fisher_rao_retrieval clean_mult=  3.3 (3/73/14)
  heldout  f_pref             fisher_rao_retrieval clean_mult=  0.0 (0/82/8)
  heldout2 f_pref             fisher_rao_retrieval clean_mult=  0.0 (0/75/15)
  dev      f_lost             fisher_rao_retrieval clean_mult=  3.3 (3/73/14)
  heldout  f_lost             fisher_rao_retrieval clean_mult=  0.0 (0/82/8)
  heldout2 f_lost             fisher_rao_retrieval clean_mult=  0.0 (0/75/15)
  dev      f_sim              fisher_rao_retrieval clean_mult=  3.3 (3/73/14)
  heldout  f_sim              fisher_rao_retrieval clean_mult=  0.0 (0/82/8)
  heldout2 f_sim              fisher_rao_retrieval clean_mult=  0.0 (0/75/15)
  dev      f_ship             fisher_rao_retrieval clean_mult=  3.3 (3/73/14)
  heldout  f_ship             fisher_rao_retrieval clean_mult=  0.0 (0/81/9)
  heldout2 f_ship             fisher_rao_retrieval clean_mult=  0.0 (0/75/15)
=== v07_n1_one.log
  dev      !q0                fisher_rao_retrieval clean_mult= 96.7 (29/1/0)
  heldout  !q0                fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 !q0                fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  dev      !q_carry           fisher_rao_retrieval clean_mult= 56.7 (17/0/13)
  heldout  !q_carry           fisher_rao_retrieval clean_mult= 56.7 (17/0/13)
  heldout2 !q_carry           fisher_rao_retrieval clean_mult= 56.7 (17/0/13)
  dev      !q_mount           fisher_rao_retrieval clean_mult= 73.3 (22/0/8)
  heldout  !q_mount           fisher_rao_retrieval clean_mult= 60.0 (18/0/12)
  heldout2 !q_mount           fisher_rao_retrieval clean_mult= 66.7 (20/0/10)
  dev      !q_during          fisher_rao_retrieval clean_mult= 96.7 (29/1/0)
  heldout  !q_during          fisher_rao_retrieval clean_mult= 96.7 (29/1/0)
  heldout2 !q_during          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  dev      !q_accord          fisher_rao_retrieval clean_mult= 96.7 (29/1/0)
  heldout  !q_accord          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 !q_accord          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  dev      !q_lasty           fisher_rao_retrieval clean_mult=  0.0 (0/30/0)
  heldout  !q_lasty           fisher_rao_retrieval clean_mult=  0.0 (0/30/0)
  heldout2 !q_lasty           fisher_rao_retrieval clean_mult=  0.0 (0/30/0)
  dev      !q_under           fisher_rao_retrieval clean_mult= 96.7 (29/1/0)
  heldout  !q_under           fisher_rao_retrieval clean_mult= 86.7 (26/4/0)
  heldout2 !q_under           fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  dev      !q_recent          fisher_rao_retrieval clean_mult= 96.7 (29/1/0)
  heldout  !q_recent          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 !q_recent          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  dev      !q_tellme          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout  !q_tellme          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 !q_tellme          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
=== v07_n1_deep.log
  dev      !d0                fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout  !d0                fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 !d0                fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  dev      !d_chip            fisher_rao_retrieval clean_mult= 46.7 (14/0/16)
  heldout  !d_chip            fisher_rao_retrieval clean_mult= 56.7 (17/0/13)
  heldout2 !d_chip            fisher_rao_retrieval clean_mult= 66.7 (20/1/9)
  dev      !d_two             fisher_rao_retrieval clean_mult= 46.7 (14/1/15)
  heldout  !d_two             fisher_rao_retrieval clean_mult= 56.7 (17/0/13)
  heldout2 !d_two             fisher_rao_retrieval clean_mult= 66.7 (20/0/10)
=== v07_n1_lat.log
  dev      !t0                fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  !t0                fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 !t0                fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      !t_cur             fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  !t_cur             fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 !t_cur             fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      !t_now             fisher_rao_retrieval contradict= 62.5 (75/43/2)
  heldout  !t_now             fisher_rao_retrieval contradict= 45.8 (55/65/0)
  heldout2 !t_now             fisher_rao_retrieval contradict= 57.5 (69/49/2)
  dev      !t_which           fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  !t_which           fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 !t_which           fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      !t_new             fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  !t_new             fisher_rao_retrieval contradict= 74.2 (89/19/12)
  heldout2 !t_new             fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      !t_currently       fisher_rao_retrieval contradict= 62.5 (75/43/2)
  heldout  !t_currently       fisher_rao_retrieval contradict= 45.8 (55/65/0)
  heldout2 !t_currently       fisher_rao_retrieval contradict= 57.5 (69/49/2)
=== v07_n1_copy.log
  dev      base               fisher_rao_retrieval lexical_de= 51.7 (31/12/17)
  heldout  base               fisher_rao_retrieval lexical_de= 49.2 (32/15/18)
  heldout2 base               fisher_rao_retrieval lexical_de= 55.6 (30/12/12)
  dev      fc_light           fisher_rao_retrieval lexical_de= 41.7 (25/9/26)
  heldout  fc_light           fisher_rao_retrieval lexical_de= 44.6 (29/17/19)
  heldout2 fc_light           fisher_rao_retrieval lexical_de= 55.6 (30/6/18)
  dev      fc_two             fisher_rao_retrieval lexical_de= 38.3 (23/8/29)
  heldout  fc_two             fisher_rao_retrieval lexical_de= 33.8 (22/13/30)
  heldout2 fc_two             fisher_rao_retrieval lexical_de= 51.9 (28/5/21)
=== v07_n1_drop.log
  dev      cmp_drop           fisher_rao_retrieval clean_mult= 66.7 (20/0/10)
  dev      cmp_drop           committee_plus_sheaf clean_mult= 60.0 (18/0/12)
  dev      cmp_drop           entropy_only_rag     clean_mult= 16.7 (5/0/25)
  heldout  cmp_drop           fisher_rao_retrieval clean_mult= 66.7 (20/0/10)
  heldout  cmp_drop           committee_plus_sheaf clean_mult= 60.0 (18/0/12)
  heldout  cmp_drop           entropy_only_rag     clean_mult= 23.3 (7/0/23)
  heldout2 cmp_drop           fisher_rao_retrieval clean_mult= 43.3 (13/0/17)
  heldout2 cmp_drop           committee_plus_sheaf clean_mult= 50.0 (15/0/15)
  heldout2 cmp_drop           entropy_only_rag     clean_mult= 23.3 (7/0/23)
````

</details>

<details><summary>G1, G7, G10: few documents, v0.8.0 then v0.7.0</summary>

````text
=== mi.log
== single documents
  BAD only reading, retracted on the same page                           want=ABSTAIN        fisher_rao=('12 ms', 0.28) c_q=('12 ms', 0.28)
  BAD only reading, 'withdrawn in May 2025'                              want=ABSTAIN        fisher_rao=('12 ms', 0.251) c_q=('12 ms', 0.249)
  BAD old retracted in May, new page (no 'latest')                       want=12 ms          fisher_rao=('ABSTAIN', 0.361) c_q=('ABSTAIN', 0.36)
  OK  old retracted in June, new page (control)                          want=12 ms          fisher_rao=('12 ms', 0.21) c_q=('12 ms', 0.21)
  BAD correction names both values on the new page                       want=12 ms          fisher_rao=('ABSTAIN', 0.371) c_q=('ABSTAIN', 0.37)
  OK  target vs measured                                                 want=12 ms          fisher_rao=('12 ms', 0.253) c_q=('12 ms', 0.253)
  BAD 'power' asked, only idle power known                               want=ABSTAIN        fisher_rao=('5 W', 0.233) c_q=('5 W', 0.233)
  BAD 'by the night shift on <date>' keeps its date                      want=12 ms          fisher_rao=('ABSTAIN', 0.363) c_q=('ABSTAIN', 0.363)
  BAD 'memory of the power unit' metric                                  want=64 GB          fisher_rao=('35 W', 0.217) c_q=('35 W', 0.182)
  BAD GPU-style name H100                                                want=12 ms          fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  BAD H100 as component                                                  want=12 ms          fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  bad 9 of 11
== extraction
  'H100 reported latency of 12 ms.'                                                                              -> [('H100', 'latency', '12 ms', '+', '', '', '')]
  'The H100 in OrionNet12 reported latency of 12 ms.'                                                            -> [('H100 in OrionNet12', 'latency', '12 ms', '+', '', '', '')]
  'RTX4090 reported power of 450 W.'                                                                             -> [('RTX4090', 'power', '450 W', '+', '', '', '')]
  'Measured by the night shift on 2025-03-04, VexaCore34 reported latency of 12 ms.'                             -> [('VexaCore34', 'latency', '12 ms', '+', '', '', '')]
  'VexaCore34 reported latency of 12 ms while the spare fan was not running.'                                    -> [('VexaCore34', 'latency', '12 ms', '-', '', '', '')]
  'The fan was not running when VexaCore34 reported latency of 12 ms.'                                           -> [('VexaCore34', 'latency', '12 ms', '-', '', '', '')]
  'VexaCore34 could not be stopped; it reported latency of 12 ms.'                                               -> [('VexaCore34', 'latency', '12 ms', '-', '', '', '')]
  '# Bench\n\n| Chip | Latency |\n|---|---|\n| VexaCore34 | 12 ms |\n'                                           -> [('Bench', 'vexacore34', '12 ms', '+', '', '', '')]
  '# Bench\n\n| System | Latency (ms) |\n|---|---|\n| VexaCore34 | 12 |\n'                                       -> [('VexaCore34', 'latency_ms', '12', '+', '', '', '')]
  '# VexaCore34\n- latency: 12 ms (was 90 ms)\n'                                                                 -> [('VexaCore34', 'latency', '12 ms (was 90 ms)', '+', '', '', '')]
  '# VexaCore34\n- latency: 12 ms over 3 runs\n'                                                                 -> [('VexaCore34', 'latency', '12 ms over 3 runs', '+', '', '', '')]
== multi-system Markdown page: [[], [('Bench summary', '12 ms')], [], [('Bench summary', '40 ms')]]
=== v07_mi.log
== single documents
  BAD only reading, retracted on the same page                           want=ABSTAIN        fisher_rao=('12 ms', 0.28) c_q=('12 ms', 0.28)
  BAD only reading, 'withdrawn in May 2025'                              want=ABSTAIN        fisher_rao=('12 ms', 0.28) c_q=('12 ms', 0.278)
  OK  old retracted in May, new page (no 'latest')                       want=12 ms          fisher_rao=('12 ms', 0.21) c_q=('12 ms', 0.207)
  OK  old retracted in June, new page (control)                          want=12 ms          fisher_rao=('12 ms', 0.21) c_q=('12 ms', 0.21)
  BAD correction names both values on the new page                       want=12 ms          fisher_rao=('ABSTAIN', 0.364) c_q=('ABSTAIN', 0.362)
  OK  target vs measured                                                 want=12 ms          fisher_rao=('12 ms', 0.253) c_q=('12 ms', 0.253)
  BAD 'power' asked, only idle power known                               want=ABSTAIN        fisher_rao=('5 W', 0.233) c_q=('5 W', 0.233)
  BAD 'by the night shift on <date>' keeps its date                      want=12 ms          fisher_rao=('ABSTAIN', 0.363) c_q=('ABSTAIN', 0.363)
  BAD 'memory of the power unit' metric                                  want=64 GB          fisher_rao=('35 W', 0.217) c_q=('35 W', 0.182)
  OK  GPU-style name H100                                                want=12 ms          fisher_rao=('12 ms', 0.239) c_q=('12 ms', 0.239)
  OK  H100 as component                                                  want=12 ms          fisher_rao=('12 ms', 0.275) c_q=('12 ms', 0.243)
  bad 6 of 11
== extraction
  'H100 reported latency of 12 ms.'                                                                              -> [('H100', 'latency', '12 ms', '+', '', '', '')]
  'The H100 in OrionNet12 reported latency of 12 ms.'                                                            -> [('H100 in OrionNet12', 'latency', '12 ms', '+', '', '', '')]
  'RTX4090 reported power of 450 W.'                                                                             -> [('RTX4090', 'power', '450 W', '+', '', '', '')]
  'Measured by the night shift on 2025-03-04, VexaCore34 reported latency of 12 ms.'                             -> [('VexaCore34', 'latency', '12 ms', '+', '', '', '')]
  'VexaCore34 reported latency of 12 ms while the spare fan was not running.'                                    -> [('VexaCore34', 'latency', '12 ms', '-', '', '', '')]
  'The fan was not running when VexaCore34 reported latency of 12 ms.'                                           -> [('VexaCore34', 'latency', '12 ms', '-', '', '', '')]
  'VexaCore34 could not be stopped; it reported latency of 12 ms.'                                               -> [('VexaCore34', 'latency', '12 ms', '-', '', '', '')]
  '# Bench\n\n| Chip | Latency |\n|---|---|\n| VexaCore34 | 12 ms |\n'                                           -> [('Bench', 'chip', 'Latency', '+', '', '', ''), ('Bench', 'vexacore34', '12 ms', '+', '', '', '')]
  '# Bench\n\n| System | Latency (ms) |\n|---|---|\n| VexaCore34 | 12 |\n'                                       -> [('Bench', 'vexacore34', '12', '+', '', '', '')]
  '# VexaCore34\n- latency: 12 ms (was 90 ms)\n'                                                                 -> [('VexaCore34', 'latency', '12 ms (was 90 ms)', '+', '', '', '')]
  '# VexaCore34\n- latency: 12 ms over 3 runs\n'                                                                 -> []
== multi-system Markdown page: [[], [('Bench summary', '12 ms')], [], [('Bench summary', '40 ms')]]
````

</details>

<details><summary>G4, G5: statistics, wording in the source, shared template</summary>

````text
=== st.log
keys ['abstained', 'best_candidate', 'boilerplate_rate', 'calibrated_correct', 'candidate_matches_gold', 'contradiction_recall', 'decoy_rate', 'distractor_rate', 'exact_match', 'final_aleatoric', 'final_committee_js', 'final_epistemic', 'final_total_entropy', 'forced_tie_abstain', 'has_unresolved_conflict', 'is_unanswerable', 'mean_belief_shift_fr', 'method', 'num_search_steps', 'predicted_answer', 'query_id', 'query_metadata', 'regime', 'required_doc_recall', 'rule_only_answerable', 'seed', 'token_f1', 'total_tokens_read', 'wrong_answered']
fisher_rao_retri heldout  EU-H per-record differences nonzero: 0/600; mean +0.00
fisher_rao_retri heldout2 EU-H per-record differences nonzero: 0/600; mean +0.00
committee_plus_s heldout  EU-H per-record differences nonzero: 0/600; mean +0.00
committee_plus_s heldout2 EU-H per-record differences nonzero: 0/600; mean +0.00
entropy_only_rag heldout  EU-H per-record differences nonzero: 0/600; mean +0.00
entropy_only_rag heldout2 EU-H per-record differences nonzero: 0/600; mean +0.00
logtoku_dirichle heldout  EU-H per-record differences nonzero: 0/600; mean +0.00
logtoku_dirichle heldout2 EU-H per-record differences nonzero: 0/600; mean +0.00
c_q_hybrid_curio heldout  EU-H per-record differences nonzero: 0/600; mean +0.00
c_q_hybrid_curio heldout2 EU-H per-record differences nonzero: 0/600; mean +0.00
AURC within fisher_rao_retri heldout  by EU 0.1526..0.1526  by H 0.4284..0.4284 (tie-break optimistic..pessimistic)
AURC within fisher_rao_retri heldout2 by EU 0.1926..0.1926  by H 0.4854..0.4854 (tie-break optimistic..pessimistic)
AURC within entropy_only_rag heldout  by EU 0.1632..0.1632  by H 0.4373..0.4373 (tie-break optimistic..pessimistic)
AURC within entropy_only_rag heldout2 by EU 0.2389..0.2389  by H 0.5190..0.5190 (tie-break optimistic..pessimistic)
AURC within committee_plus_s heldout  by EU 0.1919..0.1919  by H 0.4344..0.4344 (tie-break optimistic..pessimistic)
AURC within committee_plus_s heldout2 by EU 0.2311..0.2311  by H 0.4999..0.4999 (tie-break optimistic..pessimistic)
AURC within logtoku_dirichle heldout  by EU 0.1962..0.1962  by H 0.4595..0.4595 (tie-break optimistic..pessimistic)
AURC within logtoku_dirichle heldout2 by EU 0.2561..0.2561  by H 0.5225..0.5225 (tie-break optimistic..pessimistic)
summary dev/overall_by_method/entropy_only_rag/risk_coverage_eu/aurc 0.06064959823648001
summary dev/overall_by_method/entropy_only_rag/risk_coverage_h/aurc 0.10811697815690022
summary dev/overall_by_method/entropy_only_rag/aurc_eu 0.06064959823648001
summary dev/overall_by_method/entropy_only_rag/aurc_h 0.10811697815690022
summary dev/overall_by_method/fisher_rao_retrieval_rag/risk_coverage_eu/aurc 0.060660014903146674
summary dev/overall_by_method/fisher_rao_retrieval_rag/risk_coverage_h/aurc 0.10997876883521272
summary dev/overall_by_method/fisher_rao_retrieval_rag/aurc_eu 0.060660014903146674
summary dev/overall_by_method/fisher_rao_retrieval_rag/aurc_h 0.10997876883521272
summary heldout/overall_by_method/entropy_only_rag/risk_coverage_eu/aurc 0.16197457834593146
summary heldout/overall_by_method/entropy_only_rag/risk_coverage_h/aurc 0.1873508772017307
summary heldout/overall_by_method/entropy_only_rag/aurc_eu 0.16197457834593146
summary heldout/overall_by_method/entropy_only_rag/aurc_h 0.1873508772017307
summary heldout/overall_by_method/fisher_rao_retrieval_rag/risk_coverage_eu/aurc 0.1513736499262668
summary heldout/overall_by_method/fisher_rao_retrieval_rag/risk_coverage_h/aurc 0.1744550347672652
summary heldout/overall_by_method/fisher_rao_retrieval_rag/aurc_eu 0.1513736499262668
summary heldout/overall_by_method/fisher_rao_retrieval_rag/aurc_h 0.1744550347672652
summary heldout2/overall_by_method/entropy_only_rag/risk_coverage_eu/aurc 0.2382402455813491
summary heldout2/overall_by_method/entropy_only_rag/risk_coverage_h/aurc 0.2561185660833305
summary heldout2/overall_by_method/entropy_only_rag/aurc_eu 0.2382402455813491
summary heldout2/overall_by_method/entropy_only_rag/aurc_h 0.2561185660833305
summary heldout2/overall_by_method/fisher_rao_retrieval_rag/risk_coverage_eu/aurc 0.19179738487414733
summary heldout2/overall_by_method/fisher_rao_retrieval_rag/risk_coverage_h/aurc 0.21151917591591748
summary heldout2/overall_by_method/fisher_rao_retrieval_rag/aurc_eu 0.19179738487414733
summary heldout2/overall_by_method/fisher_rao_retrieval_rag/aurc_h 0.21151917591591748
summary budget_sweep_heldout/180/entropy_only_rag/aurc_eu 0.5301597616138416
summary budget_sweep_heldout/180/entropy_only_rag/aurc_h 0.5388636855804553
summary budget_sweep_heldout/180/fisher_rao_retrieval_rag/aurc_eu 0.5284043601222046
summary budget_sweep_heldout/180/fisher_rao_retrieval_rag/aurc_h 0.537104146058877
summary budget_sweep_heldout/260/entropy_only_rag/aurc_eu 0.23850356849728205
summary budget_sweep_heldout/260/entropy_only_rag/aurc_h 0.24877388280973206
summary budget_sweep_heldout/260/fisher_rao_retrieval_rag/aurc_eu 0.22690206601111423
summary budget_sweep_heldout/260/fisher_rao_retrieval_rag/aurc_h 0.23731384184475995
summary budget_sweep_heldout/350/entropy_only_rag/aurc_eu 0.17891678596488417
summary budget_sweep_heldout/350/entropy_only_rag/aurc_h 0.20093305543726636
summary budget_sweep_heldout/350/fisher_rao_retrieval_rag/aurc_eu 0.16849311512880624
summary budget_sweep_heldout/350/fisher_rao_retrieval_rag/aurc_h 0.1911415341542984
summary budget_sweep_heldout/1200/entropy_only_rag/aurc_eu 0.16197457834593146
summary budget_sweep_heldout/1200/entropy_only_rag/aurc_h 0.1873508772017307
summary budget_sweep_heldout/1200/fisher_rao_retrieval_rag/aurc_eu 0.1513736499262668
summary budget_sweep_heldout/1200/fisher_rao_retrieval_rag/aurc_h 0.1744550347672652
summary overall_by_method/entropy_only_rag/risk_coverage_eu/aurc 0.16197457834593146
summary overall_by_method/entropy_only_rag/risk_coverage_h/aurc 0.1873508772017307
summary overall_by_method/entropy_only_rag/aurc_eu 0.16197457834593146
summary overall_by_method/entropy_only_rag/aurc_h 0.1873508772017307
summary overall_by_method/fisher_rao_retrieval_rag/risk_coverage_eu/aurc 0.1513736499262668
summary overall_by_method/fisher_rao_retrieval_rag/risk_coverage_h/aurc 0.1744550347672652
summary overall_by_method/fisher_rao_retrieval_rag/aurc_eu 0.1513736499262668
summary overall_by_method/fisher_rao_retrieval_rag/aurc_h 0.1744550347672652
answered by the EU gate but not by Rule-Only, dev fisher_rao_retri: 15; right 9 wrong 6; types {'dev_boilerplate_noisy_tv_s003_q03': 1, 'dev_boilerplate_noisy_tv_s004_q03': 1, 'dev_boilerplate_noisy_tv_s010_q03': 1, 'dev_boilerplate_noisy_tv_s020_q03': 1}
answered by the EU gate but not by Rule-Only, dev entropy_only_rag: 15; right 9 wrong 6; types {'dev_boilerplate_noisy_tv_s003_q03': 1, 'dev_boilerplate_noisy_tv_s004_q03': 1, 'dev_boilerplate_noisy_tv_s010_q03': 1, 'dev_boilerplate_noisy_tv_s020_q03': 1}
answered by the EU gate but not by Rule-Only, dev committee_plus_s: 20; right 8 wrong 12; types {'dev_clean_multihop_s008_q03': 1, 'dev_boilerplate_noisy_tv_s003_q03': 1, 'dev_boilerplate_noisy_tv_s004_q03': 1, 'dev_boilerplate_noisy_tv_s015_q03': 1}
answered by the EU gate but not by Rule-Only, heldout fisher_rao_retri: 16; right 8 wrong 8; types {'heldout_boilerplate_noisy_tv_s1001_q03': 1, 'heldout_boilerplate_noisy_tv_s1002_q03': 1, 'heldout_boilerplate_noisy_tv_s1004_q03': 1, 'heldout_boilerplate_noisy_tv_s1006_q03': 1}
answered by the EU gate but not by Rule-Only, heldout entropy_only_rag: 15; right 7 wrong 8; types {'heldout_boilerplate_noisy_tv_s1001_q03': 1, 'heldout_boilerplate_noisy_tv_s1002_q03': 1, 'heldout_boilerplate_noisy_tv_s1004_q03': 1, 'heldout_boilerplate_noisy_tv_s1006_q03': 1}
answered by the EU gate but not by Rule-Only, heldout committee_plus_s: 33; right 16 wrong 17; types {'heldout_boilerplate_noisy_tv_s1001_q03': 1, 'heldout_boilerplate_noisy_tv_s1003_q03': 1, 'heldout_boilerplate_noisy_tv_s1004_q03': 1, 'heldout_boilerplate_noisy_tv_s1010_q03': 1}
answered by the EU gate but not by Rule-Only, heldout2 fisher_rao_retri: 19; right 10 wrong 9; types {'heldout2_clean_multihop_s2006_q03': 1, 'heldout2_clean_multihop_s2020_q03': 1, 'heldout2_boilerplate_noisy_tv_s2000_q03': 1, 'heldout2_boilerplate_noisy_tv_s2006_q03': 1}
answered by the EU gate but not by Rule-Only, heldout2 entropy_only_rag: 19; right 10 wrong 9; types {'heldout2_clean_multihop_s2006_q03': 1, 'heldout2_clean_multihop_s2020_q03': 1, 'heldout2_boilerplate_noisy_tv_s2000_q03': 1, 'heldout2_boilerplate_noisy_tv_s2006_q03': 1}
answered by the EU gate but not by Rule-Only, heldout2 committee_plus_s: 31; right 11 wrong 20; types {'heldout2_clean_multihop_s2006_q03': 1, 'heldout2_boilerplate_noisy_tv_s2000_q03': 1, 'heldout2_boilerplate_noisy_tv_s2001_q03': 1, 'heldout2_boilerplate_noisy_tv_s2004_q03': 1}
=== vis.log
  heldout phrases (>=2 words, absent from dev templates) present in auditor.py: [('link', 'is powered by'), ('link', 'serves as the backbone for')]
  heldout phrases (>=2 words, absent from dev templates) present in rag_agent.py: [('q_latest', 'applies to'), ('q_latest', 's backing subsystem'), ('q_one', 's backing subsystem'), ('q_year', 's backing subsystem')]
  heldout2 phrases (>=2 words, absent from dev templates) present in auditor.py: [('link', 'execute on'), ('link', 'workloads in'), ('q_deep', 'runs on'), ('q_latest', 'runs on'), ('q_one', 'runs on')]
  heldout2 phrases (>=2 words, absent from dev templates) present in rag_agent.py: [('q_deep', 'of the board supporting'), ('q_deep', 'runs on'), ('q_deep', 's compute module'), ('q_latest', 'logged for'), ('q_latest', 'runs on'), ('q_latest', 's compute module'), ('q_one', 'logged for'), ('q_one', 'runs on'), ('q_one', 's compute module'), ('q_year', 's compute module')]
  co-mention read as link: heldout 2 '{e1} occupies an adjacent corridor to {e2}.' [('OrionNet12', 'linked_to', 'VexaCore34')]
  heldout fisher_rao_retri: AURC(EU) 0.151 AURC(H) 0.174 H-EU +0.023 [+0.008,+0.040]
  heldout entropy_only_rag: AURC(EU) 0.162 AURC(H) 0.187 H-EU +0.025 [+0.008,+0.046]
  heldout2 fisher_rao_retri: AURC(EU) 0.192 AURC(H) 0.212 H-EU +0.020 [+0.007,+0.036]
  heldout2 entropy_only_rag: AURC(EU) 0.238 AURC(H) 0.256 H-EU +0.018 [+0.006,+0.032]
=== shared.log
  using ['_apply_template_mode', '_post_edit_docs'] ('split', 'mode')
   heldout {'newer echo/exact': '0/0/29', 'newer echo/month': '0/0/10', 'newer echo/none': '0/15/0', 'newer echo/quarter': '0/0/4', 'no newer echo/exact': '31/0/0', 'no newer echo/month': '9/0/0', 'no newer echo/none': '0/16/0', 'no newer echo/quarter': '6/0/0'}
   heldout2 {'newer echo/exact': '0/0/29', 'newer echo/month': '0/0/2', 'newer echo/none': '0/15/0', 'newer echo/quarter': '1/0/11', 'no newer echo/exact': '32/0/0', 'no newer echo/month': '6/0/0', 'no newer echo/none': '0/14/0', 'no newer echo/quarter': '10/0/0'}
=== b5_tables.log
  1b heldout fisher_rao {'date_variant=0': '80.0 (24/2/4)', 'date_variant=1': '76.7 (23/3/4)', 'date_variant=2': '79.3 (23/3/3)', 'date_variant=3': '61.3 (19/12/0)', 'has_nonresolving_newest=False': '93.5 (58/4/0)', 'has_nonresolving_newest=True': '53.4 (31/16/11)', 'res_has_backref=False': '66.7 (42/12/9)', 'res_has_backref=True': '82.5 (47/8/2)'}
  1b heldout logtoku_di {'date_variant=0': '80.0 (24/1/5)', 'date_variant=1': '70.0 (21/1/8)', 'date_variant=2': '79.3 (23/2/4)', 'date_variant=3': '54.8 (17/12/2)', 'has_nonresolving_newest=False': '91.9 (57/4/1)', 'has_nonresolving_newest=True': '48.3 (28/12/18)', 'res_has_backref=False': '63.5 (40/12/11)', 'res_has_backref=True': '78.9 (45/4/8)'}
  1b heldout2 fisher_rao {'date_variant=0': '77.4 (24/4/3)', 'date_variant=1': '70.0 (21/5/4)', 'date_variant=2': '63.3 (19/7/4)', 'date_variant=3': '55.2 (16/9/4)', 'has_nonresolving_newest=False': '91.9 (57/5/0)', 'has_nonresolving_newest=True': '39.7 (23/20/15)', 'res_has_backref=False': '56.4 (31/10/14)', 'res_has_backref=True': '75.4 (49/15/1)'}
  1b heldout2 logtoku_di {'date_variant=0': '77.4 (24/2/5)', 'date_variant=1': '66.7 (20/2/8)', 'date_variant=2': '63.3 (19/4/7)', 'date_variant=3': '48.3 (14/7/8)', 'has_nonresolving_newest=False': '90.3 (56/5/1)', 'has_nonresolving_newest=True': '36.2 (21/10/27)', 'res_has_backref=False': '56.4 (31/6/18)', 'res_has_backref=True': '70.8 (46/9/10)'}
  heldout fisher_rao+EU vs plain cosine+EU: 90.33 vs 90.33, diff +0.00 pp, W/T/L 0/30/0, Wilcoxon p=1.000
  heldout2 fisher_rao+EU vs plain cosine+EU: 87.17 vs 86.83, diff +0.33 pp, W/T/L 2/28/0, Wilcoxon p=0.180
  T2 heldout fisher_rao_ret H 90.2 EU 90.2 diff +0.00 seedCI [+0.00,+0.00] 2way [+0.00,+0.99] 0/0/0 {} {}
  T2 heldout committee_plus H 84.0 EU 84.0 diff +0.00 seedCI [+0.00,+0.00] 2way [-1.31,+0.83] 0/0/0 {} {}
  T2 heldout entropy_only_r H 90.2 EU 90.2 diff +0.00 seedCI [+0.00,+0.00] 2way [+0.00,+1.01] 0/0/0 {} {}
  T2 heldout logtoku_dirich H 89.5 EU 89.5 diff +0.00 seedCI [+0.00,+0.00] 2way [+0.00,+1.00] 0/0/0 {} {}
  T2 heldout c_q_hybrid_cur H 68.2 EU 68.2 diff +0.00 seedCI [+0.00,+0.00] 2way [-0.82,+0.00] 0/0/0 {} {}
  T2 heldout2 fisher_rao_ret H 87.2 EU 87.2 diff +0.00 seedCI [+0.00,+0.00] 2way [+0.00,+0.00] 0/0/0 {} {}
  T2 heldout2 committee_plus H 81.3 EU 81.3 diff +0.00 seedCI [+0.00,+0.00] 2way [-1.40,+0.00] 0/0/0 {} {}
  T2 heldout2 entropy_only_r H 86.8 EU 86.8 diff +0.00 seedCI [+0.00,+0.00] 2way [+0.00,+0.00] 0/0/0 {} {}
  T2 heldout2 logtoku_dirich H 86.7 EU 86.7 diff +0.00 seedCI [+0.00,+0.00] 2way [+0.00,+0.00] 0/0/0 {} {}
  T2 heldout2 c_q_hybrid_cur H 64.2 EU 64.2 diff +0.00 seedCI [+0.00,+0.00] 2way [+0.00,+0.99] 0/0/0 {} {}
  boilerplate read per strategy: {'heldout': []} {"template_split": "heldout", "seed_offset": 1000, "budget_fraction": 0.45, "n_seeds": 30, "regimes": {"contradiction_audit": {"mean_budget_tokens": 630.7666666666667, "strategies": {"c_q_active": {"n_seeds": 30, "docs_read": {"iqm": 16.0, "ci_low": 15.8125, "ci_high": 16.0, "mean": 15.9, "std": 0.5477225575051661, "median": 16.0, "n": 30.0}, "tokens_spent": {"iqm": 620.5625, "ci_low": 612.8125, "ci_high": 628.3765625, "mean": 617.9666666666667, "std": 23.57889666239903, "median": 621.5, "n": 30.0}, "unique_claims": {"iqm": 14.8125, "ci_low": 14.5, "ci_high": 15.0, "mean": 14.766666666666667, "std": 0.6260623155792926, "median": 15.0, "n": 30.0}, "unique_entities": {"iqm": 9.5, "ci_low": 9.1
````

</details>

<details><summary>G7–G11: order, clustering, MCP, files, scale</summary>

````text
=== order.log
  heldout: of 600 questions, 5-step answer changes when IDs are permuted 6, when only the list order changes 6; belief over all documents changes 0 / 0; accuracy 90.2 -> 90.5 / 89.8
     by regime (IDs, list, belief IDs, belief list): {'clean_mul': (0, 0, 0, 0), 'boilerpla': (2, 1, 0, 0), 'lexical_d': (4, 5, 0, 0), 'contradic': (0, 0, 0, 0), 'unanswera': (0, 0, 0, 0)}
  heldout2: of 600 questions, 5-step answer changes when IDs are permuted 10, when only the list order changes 5; belief over all documents changes 0 / 0; accuracy 87.2 -> 86.8 / 87.3
     by regime (IDs, list, belief IDs, belief list): {'clean_mul': (0, 0, 0, 0), 'boilerpla': (4, 3, 0, 0), 'lexical_d': (6, 2, 0, 0), 'contradic': (0, 0, 0, 0), 'unanswera': (0, 0, 0, 0)}
=== b5_chain.log
  two reports, same sheet, different dates: [['d0', 'd1']]
  same two reports + one undated copy: [['d0', 'd1', 'd2']]
  chain of 8 undated documents, each 3 words from the next; first and last share Jaccard 0.11; pairwise clusters first+last: [['d0'], ['d1']]; whole chain: [['d0', 'd1'], ['d2', 'd3'], ['d4', 'd5'], ['d6', 'd7']]
  2 dated vs 2 dated conflicting: 12 ms EU=0.221 alpha={'__UNKNOWN__': 1.0, '__OTHER__': 0.25, '12 ms': 1.89}
  2 dated + undated copy: 12 ms EU=0.221 alpha={'__UNKNOWN__': 1.0, '__OTHER__': 0.25, '12 ms': 1.89}
=== mf.log
  id nested 100 deep                             sent=2 replies=2 exit=0 last={"jsonrpc": "2.0", "id": 99, "result": {}} 
  id nested 400 deep                             sent=2 replies=2 exit=0 last={"jsonrpc": "2.0", "id": 99, "result": {}} 
  id nested 900 deep                             sent=2 replies=2 exit=0 last={"jsonrpc": "2.0", "id": 99, "result": {}} 
  id nested 2000 deep                            sent=2 replies=2 exit=0 last={"jsonrpc": "2.0", "id": 99, "result": {}} 
  id nested 20000 deep                           sent=2 replies=2 exit=0 last={"jsonrpc": "2.0", "id": 99, "result": {}} 
  id lone surrogate                              sent=2 replies=2 exit=0 last={"jsonrpc": "2.0", "id": 99, "result": {}} 
  method lone surrogate                          sent=2 replies=2 exit=0 last={"jsonrpc": "2.0", "id": 99, "result": {}} 
  ecnlp_detect_contradictions empty dir          sent=2 replies=2 exit=0 last={"jsonrpc": "2.0", "id": 99, "result": {}} 
       {"jsonrpc": "2.0", "id": 1, "result": {"content": [{"type": "text", "text": "{\n  \"num_docs\": 0,\n  \"num_claims\": 0,\n  \"coboundary_energy\": 0.0,\n  \"contradictions\": []\n}"}], "isError": false}}
  ecnlp_audit_documents empty dir                sent=2 replies=2 exit=0 last={"jsonrpc": "2.0", "id": 99, "result": {}} 
       {"jsonrpc": "2.0", "id": 1, "result": {"content": [{"type": "text", "text": "{\n  \"error\": \"No readable documents found in supplied paths.\"\n}"}], "isError": true}}
  ecnlp_query_documents empty dir                sent=2 replies=2 exit=0 last={"jsonrpc": "2.0", "id": 99, "result": {}} 
       {"jsonrpc": "2.0", "id": 1, "result": {"content": [{"type": "text", "text": "{\n  \"error\": \"No readable documents found in supplied paths.\"\n}"}], "isError": true}}
  question of 1e6 chars                          sent=2 replies=2 exit=0 last={"jsonrpc": "2.0", "id": 99, "result": {}} 
  question catastrophic-regex shape              sent=2 replies=2 exit=0 last={"jsonrpc": "2.0", "id": 99, "result": {}} 
  3,000 random messages                          sent=3001 replies=1879 exit=0 last={"jsonrpc": "2.0", "id": 99, "result": {}} 
       internal errors (-32603): 0
=== sec.log
- budget -5 and 0, steps -1 and 0: exit=0 replies=4
    {"jsonrpc": "2.0", "id": 1, "error": {"code": -32602, "message": "'token_budget' must be between 1 and 10000000."}}
    {"jsonrpc": "2.0", "id": 2, "error": {"code": -32602, "message": "'token_budget' must be between 1 and 10000000."}}
    {"jsonrpc": "2.0", "id": 3, "error": {"code": -32602, "message": "'max_steps' must be between 1 and 50."}}
    {"jsonrpc": "2.0", "id": 4, "error": {"code": -32602, "message": "'max_steps' must be between 1 and 50."}}
- symlinked subdir + nested file link + broken link + loop, query: exit=0 replies=1
    {"jsonrpc": "2.0", "id": 1, "result": {"content": [{"type": "text", "text": "{   \"query_id\": \"mcp_query\",   \"regime\": \"clean_multihop\",   \"method\": \"fisher_rao_retrieval_rag\",   \"seed\": 42,  
    stderr:   docs = load_documents_from_paths(paths, allowed_roots=roots)
- direct path through symlinked subdir: exit=0 replies=1
    {"jsonrpc": "2.0", "id": 1, "error": {"code": -32602, "message": "Path outside ECNLP_ALLOWED_ROOTS: /tmp/ecnlp_audit_r8/sec/allowed/dirlink/secret.txt"}}
- ../ traversal: exit=0 replies=1
    {"jsonrpc": "2.0", "id": 1, "error": {"code": -32602, "message": "Path outside ECNLP_ALLOWED_ROOTS: /tmp/ecnlp_audit_r8/sec/allowed/../outside"}}
- relative ../ traversal from cwd=allowed: exit=0 replies=1
    {"jsonrpc": "2.0", "id": 1, "error": {"code": -32602, "message": "Path outside ECNLP_ALLOWED_ROOTS: ../outside"}}
- prefix sibling allowed_evil: exit=0 replies=1
    {"jsonrpc": "2.0", "id": 1, "error": {"code": -32602, "message": "Path outside ECNLP_ALLOWED_ROOTS: /tmp/ecnlp_audit_r8/sec/allowed_evil"}}
- results_path ../: exit=0 replies=1
    {"jsonrpc": "2.0", "id": 1, "error": {"code": -32602, "message": "Path outside ECNLP_ALLOWED_ROOTS: /tmp/ecnlp_audit_r8/sec/allowed/../outside/secret.json"}}
- results_path default under ALLOWED_ROOTS (repo not allowed): exit=0 replies=1
    {"jsonrpc": "2.0", "id": 1, "error": {"code": -32602, "message": "Path outside ECNLP_ALLOWED_ROOTS: results/aggregated_summary.json"}}
- existence oracle: outside path that exists / doesn't: exit=0 replies=2
    {"jsonrpc": "2.0", "id": 1, "error": {"code": -32602, "message": "Path outside ECNLP_ALLOWED_ROOTS: /tmp/ecnlp_audit_r8/sec/outside/secret.txt"}}
    {"jsonrpc": "2.0", "id": 2, "error": {"code": -32602, "message": "Path outside ECNLP_ALLOWED_ROOTS: /tmp/ecnlp_audit_r8/sec/outside/nope.txt"}}
- ECNLP_ALLOWED_ROOTS=':' (separator only), outside file: exit=2 replies=0
    
    stderr: Error: ECNLP_ALLOWED_ROOTS is set but contains no valid root directories.
- ECNLP_ALLOWED_ROOTS='   ' (blank), outside file: exit=2 replies=0
    
    stderr: Error: ECNLP_ALLOWED_ROOTS is set but contains no valid root directories.
- invalid UTF-8 byte on stdin, then ping: exit=0 replies=2
    {"jsonrpc": "2.0", "id": null, "error": {"code": -32700, "message": "Parse error: 'utf-8' codec can't decode byte 0xff in position 45: invalid start byte"}}
    {"jsonrpc": "2.0", "id": 99, "result": {}}
- missing method / null method / numeric method: exit=0 replies=4
    {"jsonrpc": "2.0", "id": 1, "error": {"code": -32600, "message": "Invalid Request: 'method' must be a non-empty string."}}
    {"jsonrpc": "2.0", "id": 2, "error": {"code": -32600, "message": "Invalid Request: 'method' must be a non-empty string."}}
    {"jsonrpc": "2.0", "id": 3, "error": {"code": -32600, "message": "Invalid Request: 'method' must be a non-empty string."}}
    {"jsonrpc": "2.0", "id": 99, "result": {}}
- params null / list; arguments list / string: exit=0 replies=5
    {"jsonrpc": "2.0", "id": 1, "error": {"code": -32602, "message": "Unknown MCP tool: "}}
    {"jsonrpc": "2.0", "id": 2, "error": {"code": -32602, "message": "params must be an object."}}
    {"jsonrpc": "2.0", "id": 3, "error": {"code": -32602, "message": "arguments must be an object."}}
    {"jsonrpc": "2.0", "id": 4, "error": {"code": -32602, "message": "arguments must be an object."}}
    {"jsonrpc": "2.0", "id": 99, "result": {}}
- missing jsonrpc field / id object / empty batch: exit=0 replies=4
    {"jsonrpc": "2.0", "id": 1, "result": {}}
    {"jsonrpc": "2.0", "id": {"a": 1}, "result": {}}
    {"jsonrpc": "2.0", "id": null, "error": {"code": -32600, "message": "Invalid Request: JSON-RPC message must be an object."}}
    {"jsonrpc": "2.0", "id": 99, "result": {}}
- deeply nested JSON (100k '['), then ping: exit=0 replies=2
    {"jsonrpc": "2.0", "id": null, "error": {"code": -32700, "message": "Parse error: maximum recursion depth exceeded while decoding a JSON array from a unicode string"}}
    {"jsonrpc": "2.0", "id": 99, "result": {}}
- huge integer literal (5000 digits), then ping: exit=0 replies=2
    {"jsonrpc": "2.0", "id": null, "error": {"code": -32700, "message": "Parse error: Exceeds the limit (4300 digits) for integer string conversion: value has 5000 digits; use sys.set_int_max_str_digits() to increa
    {"jsonrpc": "2.0", "id": 99, "result": {}}
- NaN / 1e999 budget: exit=0 replies=3
    {"jsonrpc": "2.0", "id": 1, "error": {"code": -32602, "message": "'token_budget' must be an integer."}}
    {"jsonrpc": "2.0", "id": null, "error": {"code": -32700, "message": "Parse error: Non-standard JSON constant not allowed: NaN"}}
    {"jsonrpc": "2.0", "id": 99, "result": {}}
- bad types: token_budget 'abc' / null / []: exit=0 replies=4
    {"jsonrpc": "2.0", "id": 1, "error": {"code": -32602, "message": "'token_budget' must be an integer."}}
    {"jsonrpc": "2.0", "id": 2, "error": {"code": -32602, "message": "'token_budget' must be an integer."}}
    {"jsonrpc": "2.0", "id": 3, "error": {"code": -32602, "message": "'max_steps' must be an integer."}}
    {"jsonrpc": "2.0", "id": 99, "result": {}}
- unknown method / strategy: exit=0 replies=2
    {"jsonrpc": "2.0", "id": 1, "error": {"code": -32602, "message": "Unknown method: 'nope'"}}
    {"jsonrpc": "2.0", "id": 2, "error": {"code": -32602, "message": "Unknown strategy: 'nope'"}}
- empty path string '': exit=0 replies=1
    {"jsonrpc": "2.0", "id": 1, "error": {"code": -32602, "message": "Invalid path argument: ''"}}
- NUL byte in path: exit=0 replies=2
    {"jsonrpc": "2.0", "id": 1, "error": {"code": -32602, "message": "Invalid path argument: 'a\\x00b'"}}
    {"jsonrpc": "2.0", "id": 99, "result": {}}
budgets/steps on audit/query:
   budget=1: audit docs_read=0 contradictions=0 isError=True warning=False | query tokens=9 steps=1 answer=12 ms abstained=False
   budget=10000000: audit docs_read=1 contradictions=0 isError=False warning=False | query tokens=9 steps=2 answer=12 ms abstained=False
   max_steps=1: steps=1 answer=12 ms abstained=False
   max_steps=50: steps=2 answer=12 ms abstained=False
  Q corrupt PDF next to a good .txt                              exit=0 ['Answer:          12 ms']   docs = load_documents_from_paths(args.corpus, chunk_words=args.chunk_words)
  Q binary .txt (random bytes) next to a good one                exit=0 ['Answer:          12 ms'] 
  Q UTF-16 text file                                             exit=0 ['Answer:          12 ms'] 
  Q UTF-8 BOM + structured sentence                              exit=0 ['Answer:          12 ms'] 
  Q deeply nested .json next to a good .txt                      exit=0 ['Answer:          12 ms']   docs = load_documents_from_paths(args.corpus, chunk_words=args.chunk_words)
  Q table: | system | latency | (system rows)                    exit=0 ['Answer:          12 ms'] 
  Q table: | metric | value | unit |                             exit=0 ['Answer:          12 ms'] 
  Q table: | metric | VexaCore34 | NovaChip55 |                  exit=0 ['Answer:          12 ms'] 
  Q heading 'VexaCore34 results' + bullet latency                exit=0 ['Answer:          12 ms'] 
  Q bullet wrapped over two lines                                exit=0 ['Answer:          12 ms'] 
  Q numbered list                                                exit=0 ['Answer:          12 ms'] 
  Q nested heading: # VexaCore34 / ## Performance / bullet       exit=0 ['Answer:          12 ms'] 
  Q long doc: date in chunk 1, value in chunk 3 (latest)         exit=0 ['Answer:          12 ms'] 
  A one value in 3 chunks of ONE file vs 1 file (self-support)   exit=0 ['Unique claims extracted:  2', 'Sheaf H^1 contradictions: 1 (resolved: 0)', "- (VexaCore34, latency): values=('90 ms', '12 ms') docs=('b.md', 'a.md#c0', 'a.md#c2', 'a.md#c4') [UNRESOLVED]"] 
  A 'not 12 ms' and '90 ms' (consistent)                         exit=0 ['Unique claims extracted:  2', 'Sheaf H^1 contradictions: 0 (resolved: 0)'] 
  A bullets 'owner: Ana' / 'owner: Ben' under generic '# Notes'  exit=0 ['Unique claims extracted:  2', 'Sheaf H^1 contradictions: 1 (resolved: 0)', "- (Notes, owner): values=('Ana', 'Ben') docs=('a.md', 'b.md') [UNRESOLVED]"] 
  A repo README.md                                               exit=0 ['Unique claims extracted:  7', 'Sheaf H^1 contradictions: 0 (resolved: 0)'] 
  A repo ADVERSARIAL_AUDIT.md                                    exit=0 ['Unique claims extracted:  34', 'Sheaf H^1 contradictions: 1 (resolved: 0)', "- (Audit Round, audited_commits): values=('`eba1baf` (generator) + `e035ba1` (pre-registered code) + `a74da6b` (`v0.5.0` results/docs)', '`d298e1d` (generator) + `1232958` (pre-registered code) + `35f6833` (`v0.7.0` results/docs)', '`76ad3f5` (generator) + `2e8a6f0` (pre-registered code) + `a91031d` (`v0.6.0` results/docs)', '`746bde3` + `4b57f46` + `4ea7c0b` (`v0.4.0`)') docs=('ADVERSARIAL_AUDIT.md#c12', 'ADVERSARIAL_AUDIT.md#c0', 'ADVERSARIAL_AUDIT.md#c6', 'ADVERSARIAL_AUDIT.md#c17') [UNRESOLVED]"] 
  A budget -5                                                    exit=2 [] Error: --budget must be a positive integer.
  A budget -5 --json                                             exit=2 [] Error: --budget must be a positive integer.
=== sec2.log
ecnlp_query_documents 777 in reply: False | SecretNet claim in reply: False | reply length 1280
ecnlp_audit_documents 777 in reply: False | SecretNet claim in reply: False | reply length 932
ecnlp_detect_contradictions 777 in reply: False | SecretNet claim in reply: False | reply length 204
=== scale.log
  500 daily readings of one metric: 0.0 s, peak 0.13 GB, delta0 alone 0.50 GB, witnesses 1
  2000 daily readings of one metric: 0.0 s, peak 0.13 GB, delta0 alone 31.98 GB, witnesses 1
  5000 daily readings of one metric: 0.1 s, peak 0.13 GB, delta0 alone 499.90 GB, witnesses 1
=== sc2.log
  250 DISTINCT readings of one metric: 0.0 s
  500 DISTINCT readings of one metric: 0.2 s
  1000 DISTINCT readings of one metric: 0.7 s
  2000 DISTINCT readings of one metric: 3.1 s
=== sc5.log
  5000 DISTINCT readings of one metric: 20.7 s
````

</details>

<details><summary>Active auditor</summary>

````text
=== b5_active.log
  heldout budget=0.3 correct/wrong(found): c_q_active=0.50/0.07(1.40)  tfidf_novelty=0.03/0.00(0.20)  longest_first=0.33/0.07(1.97)  sequential=0.07/0.03(0.83)  random=0.17/0.00(1.07)  shortest_first=0.03/0.00(0.33)
      Holm p on correct: tfidf_novelty=0.00915, longest_first=0.197, sequential=0.00915, random=0.108, shortest_first=0.00915
  heldout budget=0.45 correct/wrong(found): c_q_active=0.97/0.10(2.97)  tfidf_novelty=0.43/0.03(3.07)  longest_first=0.67/0.10(3.03)  sequential=0.20/0.03(1.90)  random=0.23/0.03(1.67)  shortest_first=0.00/0.00(1.03)
      Holm p on correct: tfidf_novelty=0.00129, longest_first=0.0606, sequential=0.000192, random=0.000368, shortest_first=2.51e-05
  heldout budget=0.6 correct/wrong(found): c_q_active=1.83/0.00(4.00)  tfidf_novelty=1.63/0.00(4.00)  longest_first=1.07/0.03(3.53)  sequential=0.53/0.00(2.73)  random=0.53/0.03(2.77)  shortest_first=0.17/0.07(1.60)
      Holm p on correct: tfidf_novelty=0.0143, longest_first=4.59e-05, sequential=2.84e-05, random=2.84e-05, shortest_first=1.99e-05
  heldout budget=1.0 correct/wrong(found): sequential=1.83/0.00(4.00)
  heldout2 budget=0.3 correct/wrong(found): c_q_active=0.53/0.03(1.00)  tfidf_novelty=0.03/0.00(0.27)  longest_first=0.50/0.00(2.50)  sequential=0.23/0.03(0.80)  random=0.20/0.03(0.97)  shortest_first=0.17/0.10(0.37)
      Holm p on correct: tfidf_novelty=0.0029, longest_first=0.868, sequential=0.0377, random=0.0865, shortest_first=0.00913
  heldout2 budget=0.45 correct/wrong(found): c_q_active=1.20/0.07(2.70)  tfidf_novelty=0.80/0.00(3.03)  longest_first=0.93/0.00(3.17)  sequential=0.47/0.00(1.63)  random=0.43/0.00(1.63)  shortest_first=0.33/0.10(0.80)
      Holm p on correct: tfidf_novelty=0.0534, longest_first=0.251, sequential=0.00118, random=0.00118, shortest_first=0.00118
  heldout2 budget=0.6 correct/wrong(found): c_q_active=2.20/0.07(3.90)  tfidf_novelty=1.97/0.03(3.97)  longest_first=1.40/0.00(3.53)  sequential=0.73/0.00(2.67)  random=0.87/0.00(2.53)  shortest_first=0.47/0.07(1.23)
      Holm p on correct: tfidf_novelty=0.0196, longest_first=0.00223, sequential=5.35e-05, random=5.35e-05, shortest_first=4.75e-05
  heldout2 budget=1.0 correct/wrong(found): sequential=2.30/0.07(4.00)
=== b5_ablate.log
  shipped c_q_active             dev: boilerplate read 18.5%, unique claims 20.73, correct/wrong 1.50/0.10 | heldout: boilerplate read 18.3%, unique claims 17.90, correct/wrong 0.97/0.10 | heldout2: boilerplate read 18.4%, unique claims 17.70, correct/wrong 1.20/0.07
  no variance update             dev: boilerplate read 18.5%, unique claims 20.70, correct/wrong 1.50/0.10 | heldout: boilerplate read 18.3%, unique claims 17.90, correct/wrong 0.97/0.10 | heldout2: boilerplate read 18.4%, unique claims 17.70, correct/wrong 1.20/0.07
  no Fisher-Rao (1-cos instead)  dev: boilerplate read 18.6%, unique claims 20.63, correct/wrong 1.33/0.13 | heldout: boilerplate read 18.2%, unique claims 17.93, correct/wrong 0.90/0.03 | heldout2: boilerplate read 18.5%, unique claims 17.63, correct/wrong 1.23/0.07
  no repulsion                   dev: boilerplate read 29.3%, unique claims 18.37, correct/wrong 1.50/0.10 | heldout: boilerplate read 27.0%, unique claims 16.03, correct/wrong 0.97/0.10 | heldout2: boilerplate read 28.4%, unique claims 15.70, correct/wrong 1.20/0.07
  no H1 term                     dev: boilerplate read 18.5%, unique claims 20.73, correct/wrong 1.50/0.07 | heldout: boilerplate read 18.3%, unique claims 17.90, correct/wrong 0.40/0.07 | heldout2: boilerplate read 18.4%, unique claims 17.70, correct/wrong 1.13/0.03
  bridge term only               dev: boilerplate read 1.1%, unique claims 23.50, correct/wrong 0.87/0.03 | heldout: boilerplate read 0.6%, unique claims 21.83, correct/wrong 1.00/0.03 | heldout2: boilerplate read 0.3%, unique claims 21.90, correct/wrong 0.50/0.00
  no bridge term                 dev: boilerplate read 19.4%, unique claims 20.40, correct/wrong 1.33/0.13 | heldout: boilerplate read 18.4%, unique claims 17.87, correct/wrong 0.73/0.07 | heldout2: boilerplate read 19.1%, unique claims 17.50, correct/wrong 1.17/0.10
````

</details>

<details><summary>§4a: prototypes together</summary>

````text
=== pr_tests.log
........................................................................ [ 84%]
.............                                                            [100%]
=============================== warnings summary ===============================
tests/test_epistemic_curiosity_nlp.py::test_z5_mcp_sandbox_results_path_symlink_and_malformed_jsonrpc
  /tmp/ecnlp_audit_r8/repo_proto/src/epistemic_curiosity_nlp/mcp_server.py:209: RuntimeWarning: Skipping file escaping allowed roots: /tmp/ecnlp_audit_r8/pt_proto/test_z5_mcp_sandbox_results_pa0/allowed/escape.txt
    docs = load_documents_from_paths(paths, allowed_roots=roots)

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
85 passed, 1 warning in 28.23s
=== pr_base.log
  dev      base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 95.0 (114/6/0)  lexical_de= 68.3 (82/23/15)  contradict= 88.3 (106/13/1)  unanswerab=100.0 (120/0/0)  macro= 90.3 (542/42/16)
  heldout  base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 90.8 (109/11/0)  lexical_de= 79.2 (95/14/11)  contradict= 74.2 (89/20/11)  unanswerab=100.0 (120/0/0)  macro= 88.8 (533/45/22)
  heldout2 base               fisher_rao_retrieval clean_mult= 97.5 (117/3/0)  boilerplat= 87.5 (105/15/0)  lexical_de= 75.8 (91/20/9)  contradict= 66.7 (80/25/15)  unanswerab=100.0 (120/0/0)  macro= 85.5 (513/63/24)
  heldout  S7_link            fisher_rao_retrieval clean_mult= 66.7 (80/40/0)  boilerplat= 67.5 (81/39/0)  lexical_de= 55.8 (67/33/20)  contradict= 52.5 (63/50/7)  unanswerab=100.0 (120/0/0)  macro= 68.5 (411/162/27)
  heldout2 S7_link            fisher_rao_retrieval clean_mult= 48.3 (58/62/0)  boilerplat= 47.5 (57/63/0)  lexical_de= 41.7 (50/49/21)  contradict= 42.5 (51/57/12)  unanswerab=100.0 (120/0/0)  macro= 56.0 (336/231/33)
  heldout  S8_link            fisher_rao_retrieval clean_mult= 83.3 (100/20/0)  boilerplat= 78.3 (94/26/0)  lexical_de= 61.7 (74/31/15)  contradict= 60.8 (73/36/11)  unanswerab=100.0 (120/0/0)  macro= 76.8 (461/113/26)
  heldout2 S8_link            fisher_rao_retrieval clean_mult= 75.8 (91/29/0)  boilerplat= 65.8 (79/41/0)  lexical_de= 56.7 (68/38/14)  contradict= 56.7 (68/40/12)  unanswerab=100.0 (120/0/0)  macro= 71.0 (426/148/26)
  heldout  S7_q               fisher_rao_retrieval clean_mult= 62.5 (75/27/18)  boilerplat= 54.2 (65/55/0)  lexical_de= 52.5 (63/45/12)  contradict= 55.0 (66/50/4)  unanswerab=100.0 (120/0/0)  macro= 64.8 (389/177/34)
  heldout2 S7_q               fisher_rao_retrieval clean_mult= 60.8 (73/29/18)  boilerplat= 52.5 (63/57/0)  lexical_de= 52.5 (63/47/10)  contradict= 62.5 (75/37/8)  unanswerab=100.0 (120/0/0)  macro= 65.7 (394/170/36)
  heldout  S8_q               fisher_rao_retrieval clean_mult= 62.5 (75/43/2)  boilerplat= 55.0 (66/54/0)  lexical_de= 57.5 (69/39/12)  contradict= 59.2 (71/42/7)  unanswerab=100.0 (120/0/0)  macro= 66.8 (401/178/21)
  heldout2 S8_q               fisher_rao_retrieval clean_mult= 61.7 (74/43/3)  boilerplat= 55.8 (67/53/0)  lexical_de= 55.8 (67/47/6)  contradict= 45.0 (54/52/14)  unanswerab=100.0 (120/0/0)  macro= 63.7 (382/195/23)
=== pr_status.log
  dev      base               fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  base               fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 base               fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      n_earlier          fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  n_earlier          fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 n_earlier          fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      n_brochure         fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  n_brochure         fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 n_brochure         fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      n_travel           fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  n_travel           fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 n_travel           fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      n_badge            fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  n_badge            fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 n_badge            fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      v_plain            fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  v_plain            fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 v_plain            fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      v_fan              fisher_rao_retrieval contradict= 82.5 (99/14/7)
  heldout  v_fan              fisher_rao_retrieval contradict= 71.7 (86/20/14)
  heldout2 v_fan              fisher_rao_retrieval contradict= 61.7 (74/26/20)
  dev      v_may              fisher_rao_retrieval contradict= 92.5 (111/0/9)
  heldout  v_may              fisher_rao_retrieval contradict= 81.7 (98/7/15)
  heldout2 v_may              fisher_rao_retrieval contradict= 69.2 (83/20/17)
=== pr_links.log
  dev      l_june             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  l_june             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 l_june             fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  dev      l_may              fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  l_may              fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 l_may              fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  dev      l_bench            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  l_bench            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 l_bench            fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  dev      l_plain            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  l_plain            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 l_plain            fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  dev      l_cfirst           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  l_cfirst           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 l_cfirst           fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  dev      l_cfirst_neg       fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  l_cfirst_neg       fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 l_cfirst_neg       fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  dev      l_ufirst_neg       fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  l_ufirst_neg       fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 l_ufirst_neg       fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
=== pr_false.log
  dev      f_ctrl             fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout  f_ctrl             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 f_ctrl             fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  dev      f_alt              fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  f_alt              fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 f_alt              fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  dev      f_pred             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  f_pred             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 f_pred             fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  dev      f_succ             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  f_succ             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 f_succ             fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  dev      f_pref             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  f_pref             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 f_pref             fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  dev      f_lost             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  f_lost             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 f_lost             fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  dev      f_sim              fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  f_sim              fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 f_sim              fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  dev      f_ship             fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout  f_ship             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 f_ship             fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
=== pr_one.log
  dev      !q0                fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout  !q0                fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 !q0                fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  dev      !q_carry           fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout  !q_carry           fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 !q_carry           fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  dev      !q_mount           fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout  !q_mount           fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 !q_mount           fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  dev      !q_during          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout  !q_during          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 !q_during          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  dev      !q_accord          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout  !q_accord          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 !q_accord          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  dev      !q_lasty           fisher_rao_retrieval clean_mult=  0.0 (0/30/0)
  heldout  !q_lasty           fisher_rao_retrieval clean_mult=  0.0 (0/30/0)
  heldout2 !q_lasty           fisher_rao_retrieval clean_mult=  0.0 (0/30/0)
  dev      !q_under           fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout  !q_under           fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 !q_under           fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  dev      !q_recent          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout  !q_recent          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 !q_recent          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  dev      !q_tellme          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout  !q_tellme          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 !q_tellme          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
=== pr_deep.log
  dev      !d0                fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout  !d0                fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 !d0                fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  dev      !d_chip            fisher_rao_retrieval clean_mult=  0.0 (0/12/18)
  heldout  !d_chip            fisher_rao_retrieval clean_mult=  0.0 (0/15/15)
  heldout2 !d_chip            fisher_rao_retrieval clean_mult=  0.0 (0/16/14)
  dev      !d_two             fisher_rao_retrieval clean_mult=  0.0 (0/30/0)
  heldout  !d_two             fisher_rao_retrieval clean_mult=  0.0 (0/30/0)
  heldout2 !d_two             fisher_rao_retrieval clean_mult=  0.0 (0/30/0)
=== pr_drop.log
  dev      cmp_drop           fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  dev      cmp_drop           committee_plus_sheaf clean_mult=100.0 (30/0/0)
  dev      cmp_drop           entropy_only_rag     clean_mult=100.0 (30/0/0)
  heldout  cmp_drop           fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout  cmp_drop           committee_plus_sheaf clean_mult=100.0 (30/0/0)
  heldout  cmp_drop           entropy_only_rag     clean_mult=100.0 (30/0/0)
  heldout2 cmp_drop           fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 cmp_drop           committee_plus_sheaf clean_mult=100.0 (30/0/0)
  heldout2 cmp_drop           entropy_only_rag     clean_mult=100.0 (30/0/0)
=== pr_copy.log
  dev      base               fisher_rao_retrieval lexical_de= 60.0 (36/14/10)
  heldout  base               fisher_rao_retrieval lexical_de= 73.8 (48/8/9)
  heldout2 base               fisher_rao_retrieval lexical_de= 64.8 (35/15/4)
  dev      fc_light           fisher_rao_retrieval lexical_de= 48.3 (29/19/12)
  heldout  fc_light           fisher_rao_retrieval lexical_de= 53.8 (35/19/11)
  heldout2 fc_light           fisher_rao_retrieval lexical_de= 44.4 (24/23/7)
  dev      fc_two             fisher_rao_retrieval lexical_de= 43.3 (26/18/16)
  heldout  fc_two             fisher_rao_retrieval lexical_de= 38.5 (25/21/19)
  heldout2 fc_two             fisher_rao_retrieval lexical_de= 35.2 (19/22/13)
=== pr_b1chain.log
  heldout  base               fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 base               fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout  neg_scope          fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 neg_scope          fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout  veto               fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 veto               fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout  negc2              fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 negc2              fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout  neg2               fisher_rao_retrieval clean_mult= 95.6 (86/4/0)
  heldout2 neg2               fisher_rao_retrieval clean_mult= 95.6 (86/4/0)
  heldout  root_own           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 root_own           fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout  mid_own            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 mid_own            fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout  com1               fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 com1               fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout  com2               fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 com2               fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout  migr2              fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 migr2              fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout  norein             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 norein             fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout  the_mod            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 the_mod            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  use_and            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 use_and            fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout  shared             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 shared             fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
=== pr_contra.log
  dev      base               fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  base               fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 base               fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      res_pass           fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  res_pass           fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 res_pass           fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      res_cable          fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  res_cable          fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 res_cable          fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      old_retr_f         fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  old_retr_f         fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 old_retr_f         fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      old_retr           fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  old_retr           fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 old_retr           fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      old_sup            fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  old_sup            fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 old_sup            fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      res_act            fisher_rao_retrieval contradict= 99.2 (119/1/0)
  heldout  res_act            fisher_rao_retrieval contradict= 90.8 (109/10/1)
  heldout2 res_act            fisher_rao_retrieval contradict= 83.3 (100/15/5)
  dev      S6_dep             fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  S6_dep             fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 S6_dep             fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      next_rev           fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  next_rev           fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 next_rev           fisher_rao_retrieval contradict= 66.7 (80/25/15)
=== pr_mi.log
== single documents
  BAD only reading, retracted on the same page                           want=ABSTAIN        fisher_rao=('12 ms', 0.28) c_q=('12 ms', 0.28)
  BAD only reading, 'withdrawn in May 2025'                              want=ABSTAIN        fisher_rao=('12 ms', 0.28) c_q=('12 ms', 0.278)
  OK  old retracted in May, new page (no 'latest')                       want=12 ms          fisher_rao=('12 ms', 0.21) c_q=('12 ms', 0.207)
  OK  old retracted in June, new page (control)                          want=12 ms          fisher_rao=('12 ms', 0.21) c_q=('12 ms', 0.21)
  BAD correction names both values on the new page                       want=12 ms          fisher_rao=('ABSTAIN', 0.364) c_q=('ABSTAIN', 0.362)
  OK  target vs measured                                                 want=12 ms          fisher_rao=('12 ms', 0.253) c_q=('12 ms', 0.253)
  BAD 'power' asked, only idle power known                               want=ABSTAIN        fisher_rao=('5 W', 0.233) c_q=('5 W', 0.233)
  BAD 'by the night shift on <date>' keeps its date                      want=12 ms          fisher_rao=('ABSTAIN', 0.363) c_q=('ABSTAIN', 0.363)
  BAD 'memory of the power unit' metric                                  want=64 GB          fisher_rao=('35 W', 0.217) c_q=('35 W', 0.182)
  BAD GPU-style name H100                                                want=12 ms          fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  BAD H100 as component                                                  want=12 ms          fisher_rao=('ABSTAIN', 0.37) c_q=('ABSTAIN', 0.37)
  bad 8 of 11
== extraction
  'H100 reported latency of 12 ms.'                                                                              -> [('H100', 'latency', '12 ms', '+', '', '', '')]
  'The H100 in OrionNet12 reported latency of 12 ms.'                                                            -> [('H100 in OrionNet12', 'latency', '12 ms', '+', '', '', '')]
  'RTX4090 reported power of 450 W.'                                                                             -> [('RTX4090', 'power', '450 W', '+', '', '', '')]
  'Measured by the night shift on 2025-03-04, VexaCore34 reported latency of 12 ms.'                             -> [('VexaCore34', 'latency', '12 ms', '+', '', '', '')]
  'VexaCore34 reported latency of 12 ms while the spare fan was not running.'                                    -> [('VexaCore34', 'latency', '12 ms', '+', '', '', '')]
  'The fan was not running when VexaCore34 reported latency of 12 ms.'                                           -> [('VexaCore34', 'latency', '12 ms', '-', '', '', '')]
  'VexaCore34 could not be stopped; it reported latency of 12 ms.'                                               -> [('VexaCore34', 'latency', '12 ms', '-', '', '', '')]
  '# Bench\n\n| Chip | Latency |\n|---|---|\n| VexaCore34 | 12 ms |\n'                                           -> [('Bench', 'vexacore34', '12 ms', '+', '', '', '')]
  '# Bench\n\n| System | Latency (ms) |\n|---|---|\n| VexaCore34 | 12 |\n'                                       -> [('VexaCore34', 'latency_ms', '12', '+', '', '', '')]
  '# VexaCore34\n- latency: 12 ms (was 90 ms)\n'                                                                 -> [('VexaCore34', 'latency', '12 ms (was 90 ms)', '+', '', '', '')]
  '# VexaCore34\n- latency: 12 ms over 3 runs\n'                                                                 -> [('VexaCore34', 'latency', '12 ms over 3 runs', '+', '', '', '')]
== multi-system Markdown page: [[], [('Bench summary', '12 ms')], [], [('Bench summary', '40 ms')]]
````

</details>

<details><summary>§4a: P6 alone</summary>

````text
=== p6.log
  heldout  base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 90.8 (109/11/0)  lexical_de= 79.2 (95/14/11)  contradict= 74.2 (89/20/11)  unanswerab=100.0 (120/0/0)  macro= 88.8 (533/45/22)
  heldout2 base               fisher_rao_retrieval clean_mult= 97.5 (117/3/0)  boilerplat= 87.5 (105/15/0)  lexical_de= 75.8 (91/20/9)  contradict= 66.7 (80/25/15)  unanswerab=100.0 (120/0/0)  macro= 85.5 (513/63/24)
  heldout  S7_link            fisher_rao_retrieval clean_mult= 66.7 (80/40/0)  boilerplat= 67.5 (81/39/0)  lexical_de= 55.8 (67/33/20)  contradict= 52.5 (63/50/7)  unanswerab=100.0 (120/0/0)  macro= 68.5 (411/162/27)
  heldout2 S7_link            fisher_rao_retrieval clean_mult= 48.3 (58/62/0)  boilerplat= 47.5 (57/63/0)  lexical_de= 41.7 (50/49/21)  contradict= 42.5 (51/57/12)  unanswerab=100.0 (120/0/0)  macro= 56.0 (336/231/33)
  heldout  S8_link            fisher_rao_retrieval clean_mult= 83.3 (100/20/0)  boilerplat= 78.3 (94/26/0)  lexical_de= 61.7 (74/31/15)  contradict= 60.8 (73/36/11)  unanswerab=100.0 (120/0/0)  macro= 76.8 (461/113/26)
  heldout2 S8_link            fisher_rao_retrieval clean_mult= 75.8 (91/29/0)  boilerplat= 65.8 (79/41/0)  lexical_de= 56.7 (68/38/14)  contradict= 56.7 (68/40/12)  unanswerab=100.0 (120/0/0)  macro= 71.0 (426/148/26)
````

</details>

### A4. State of the repository after the audit

- No tracked file was changed: SHA-256 of every tracked file is the same before and after.
- `git status --short` lists only `?? recommendations8.md`.
