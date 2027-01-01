# Adversarial Audit — Round 9 (`epistemic-curiosity-nlp` v0.9.0)

**Audited commits:** `8b80980` (Round-8 report) → `3c8cc46` (code + pre-registration) → `55d131f` (HEAD, tag `v0.9.0`: results, diagrams, docs).
**Date:** 2027-01-01
**Auditor:** Claude (same series as [`recommendations.md`](recommendations.md) to [`recommendations8.md`](recommendations8.md))

**Method**
- Both benchmark stages, the perturbation script and the 89 tests were rerun from clean clones in `/tmp`. The repo was not changed, except for this file.
- New probes ran with the frozen thresholds on 30 seeds per split. The same probes ran on v0.8.0, and some on v0.7.0. All three versions use the same generator.
- Seven fixes were prototyped in a separate clone (§4a). Their costs are listed.

**Notation**
- Cells are `accuracy % (correct / abstained and not correct / wrong)`, for `fisher_rao_retrieval_rag`.
- Two numbers separated by a slash are held-out (HO) / held-out 2 (HO2). Three are dev / HO / HO2.

**Disclosures**
- **The new family S9 is not blind.** It was hashed before any probe ran on it, but written after reading the v0.9.0 diff.
- **The worst regression (J1) comes from Round 8's action B11, which I had not prototyped.** B11 said to compare texts "ignoring the claim sentence". The code compares the whole text.
- **Round 8 missed the stale run log (J6).** It was already stale in v0.8.0.

---

## 1. Verdict

**The process is clean, and v0.9.0 is a more careful agent. It isn't a more capable one.** Compared with v0.8.0, no question on any split became correct (checked for the main policy and `entropy_only_rag`). Every change is an answer turned into an abstention.

| Area | Verdict |
|---|---|
| Provenance and reproducibility | ✅ Three commits, no amends, clean tree, all archives byte-identical on rerun |
| `results/heldout_run.log` | ❌ It is the **v0.7.0** log, but the README presents it as this run's output |
| Comparison guesses (B4), two-way intervals (B5), AURC claim (B8) | ✅ Fixed and confirmed independently |
| MCP security | ✅ No escape and no crash. 3,003 of 3,003 fuzz messages answered |
| Counting sources (B11) | ❌ **Regression.** One more *true* page can flip the answer to the false value |
| Transfer to unseen wording | ❌ S9 links and questions together: **37.8 / 36.0**. v0.7.0 gets 61.8 / 59.5, with many more wrong answers |
| Status, negation, links (B1, B6, B7) | ❌ The published sentences are fixed. Close variants still give **0.0** |
| Table verifier (B9) | ⚠️ Tables: 414 of 414 changes caught. Prose: 0 of 97 |

### 1a. Provenance and integrity

| Check | Result |
|---|---|
| Separation | `8b80980`: report only. `3c8cc46`: code, tests, pre-registration, dev tuning archive, scripts. `55d131f`: docs, diagrams, results |
| Amends | None. The reflog has one plain `commit` entry for each |
| Order (UTC) | Report 07:41:18 → pre-registration 07:51:28 → code commit 07:52:35 → run 07:52:36 to 07:55:18 → results 08:00:24 |
| Pre-registration | SHA-256 `3493faf2…05d2` equals the manifest. Regenerated, only `created_utc` differs |
| Manifest | `git_sha` = `3c8cc46…`, `git_dirty` = false |
| Rerun | The four run archives, `perturbation_probes.json` and `symbolic_verification.json` are byte-identical. The other JSON files differ only in time fields |
| Tests, lint, SymPy | 89 of 89, clean, 5 of 5 |
| Held-out data in tests | None. Only dev seeds reached the agent and the extractor |
| `verify_readme_tables.py` | Passes for all five tables |
| Prose | All 97 decimals in the results section match some value in the JSON files. This is a weak check, but it found no wrong number |

### 1b. Round-8 actions

| Action | Status | Evidence |
|---|---|---|
| **B1** status | ⚠️ **Partly** | Round 8's three sentences now equal base. Three new ones give 0.0 (J3) |
| **B2** question parser | ⚠️ **Partly** | S8 questions 57.8 / 57.0 → **76.0 / 73.8**. S7 is still below v0.7.0. S9 stays low (J2). New failures (J7) |
| **B3** independent held-out wording | ❌ **Half** | Phrases are gone from `src/`, and the README now says the author can see the templates. No independent HO2 was made |
| **B4** comparisons | ✅ **Fixed** | No comparison with a missing side was guessed. `Net C-W` was added |
| **B5** two-way bootstrap | ✅ **Fixed** | One shared abstention rule, intervals exactly [0, 0] |
| **B6** links | ⚠️ **Partly** | `neg_scope` 68.3 / 72.5 → 100.0 / 97.5. "Ten new sentences create no link" fails (J5) |
| **B7** value negation | ❌ **Only for "while", "when" and similar** | "and", "but" → 0.0 (J4) |
| **B8** claims | ✅ **Fixed** | See below |
| **B9** verifier | ❌ **Partly** | The prose is still unchecked (J6) |
| **B10** metrics, names, dates | ⚠️ **Partly** | H100 and "idle power" work. Other qualifiers don't (J9), and ticket numbers became systems (J5) |
| **B11** copies | ⚠️ **Fixed, with a worse side effect** | J1 |
| **B12** Markdown and small items | ⚠️ **Partly** | The cases tested pass. Long pages lose their system (J8) |

**Checked and correct.** AURC(EU) is lower than AURC(H) within all five policies of Table 2. I suspected that ties were being sorted in EU's favour. They aren't: almost every score is unique, and the gap stays at +0.018 [+0.005, +0.036] on HO and +0.018 [+0.005, +0.034] on HO2 with random tie order. The gap comes only from chain questions. On comparisons, both have the same AURC.

---

## 2. Transfer to held-back wording (S9)

The file is stored outside the repo. SHA-256: `2054fcb67af6c80b55b613f558a0faef39748f3c756f4a169f223a5e193aba6c`, recorded at 08:03:07 UTC before any probe ran on it. It covers links, values, questions, echoes, status, negation, co-mentions, wrappers, sub-mode metrics, incomplete comparisons and Markdown. No wording from it is quoted here. One public question (the last row of J7) happens to share a four-word phrase with a held-back form. The hashes of S4 to S8 match the published ones.

**Five-regime accuracy, HO / HO2**

| What is reworded | v0.9.0 | v0.8.0 | v0.7.0 |
|---|---|---|---|
| Nothing (base) | 88.5 / 85.2 | 90.2 / 87.2 | 79.2 / 72.3 |
| S9 values | 87.8 / 85.7 | 89.3 / 87.8 | – |
| S9 links | 67.8 / 58.3 | 70.3 / 61.7 | 71.8 / 67.5 |
| **S9 questions** | **46.3 / 44.0** | 43.2 / 42.2 | **71.7 / 69.8** |
| **S9 links, values, echoes, negations, co-mentions and questions** | **37.8 / 36.0** | 36.3 / 36.3 | **61.8 / 59.5** |
| S7 questions | 67.5 / 68.3 | 60.7 / 62.2 | 70.0 / 71.7 (Round 8) |
| S8 questions | 76.0 / 73.8 | 57.8 / 57.0 | 74.5 / 71.7 (Round 8) |

- **v0.7.0 pays for its higher accuracy with wrong answers.** On S9 questions it gives 108 / 105 wrong, against 18 / 18. It still wins on correct minus wrong: +322 / +314 against +260 / +246.
- 120 of the 600 questions are unanswerable and always handled correctly, so an agent that always abstains scores about 20%. On `clean_multihop`, S9 questions score only **36.7 / 33.3**.
- **Links:** 4 of 8 S9 forms are lost (43.3 / 17.8 on clean chains), and they are the same four in v0.8.0. B6 recovered none of them.
- **Questions:** 7 of 20 S9 forms get at least one correct answer. In v0.8.0 it was 6.

**Other S9 parts** (v0.8.0 got the same S9 inputs)

| Part | v0.9.0 | v0.8.0 | Base or maximum |
|---|---|---|---|
| Something else is withdrawn, said on the new page (`contradiction_audit`) | 65.0 / 55.8 / 48.3 | 43.3 / 40.8 / 31.7 | 88.3 / 74.2 / 66.7 |
| Negation unrelated to the value (`contradiction_audit`) | 57.5 / 55.0 / 52.5 | the same | 88.3 / 74.2 / 66.7 |
| False links and co-mentions (`clean_multihop`) | 96.7 / 93.3 and 100 / 97.5 | 96.7 / 95.0 and 100 / 99.2 | 100 / 97.5 |
| A page withdraws its only reading: abstains | 0 of 4 | – | 4 of 4 |
| Sub-mode metrics | 6 of 12 | 5 of 12 | 12 |
| Incomplete comparisons | **5 of 6** | 2 of 6 | 6 |
| Markdown pages read exactly | 1 of 8 | 2 of 8 | 8 |

---

## 3. Findings

### J1 — Adding a true page can make the answer false (CRITICAL, regression)

Three independent, dated reports say that KestrelNet12 uses VexaCore34. Two say it uses QuorvaChip77.

| Documents | v0.9.0 | v0.8.0 |
|---|---|---|
| 3 true, 2 false | 12 ms ✅ | 12 ms ✅ |
| The same, plus a one-line note repeating the **true** sentence | **90 ms ❌** | 12 ms ✅ |

The agent gives the false answer with low uncertainty (EU 0.189).

**Cause.** `_cluster_duplicate_docs` (`rag_agent.py:977`) uses the shortest page as the anchor. Any page that contains 85% of it is merged. The short note is contained in all three true reports, so they become one source, and two beats one. Anyone who can add a document can do this on purpose.

**It also costs accuracy on the published benchmark.** Across the splits, 9 corroborated chains went from correct to abstained:

| Corroborated chains, `lexical_decoy_trap` | dev | HO | HO2 |
|---|---|---|---|
| v0.8.0 | 60.0 | 73.8 | 64.8 |
| v0.9.0 | **51.7** | **70.8** | **61.1** |
| v0.9.0 with v0.8.0's clustering | 60.0 | 73.8 | 64.8 |

The README and `LESSONS_LEARNED.md` don't mention this.

**B11 does fix what it was meant to fix**, once there is room to read everything (15 steps):

| 15 steps | v0.8.0 | v0.9.0 | Prototype P1 |
|---|---|---|---|
| Base | 98.3 / 96.9 / 92.6 | **76.7** / 90.8 / 88.9 | 98.3 / 96.9 / 92.6 |
| Two S9 wrappers around each false link | 18.3 / 29.2 / 16.7 | 73.3 / 87.7 / 85.2 | **93.3 / 93.8 / 88.9** |

At the default 5 steps, wrapped copies still cost a lot (70.8 / 61.1 → 33.8 / 33.3), most likely because reading them uses up the steps.

### J2 — The published score still measures familiar wording (CRITICAL, not new)

§2 has the numbers. The README's main claim is a "+9.3 / +12.9 pp like-for-like gain over v0.7.0". On S9 wording that becomes **−24.0 / −23.5 pp**.

- The gain follows the last report. After Round 8 published its example questions, S8 questions rose by 17 to 18 points. S9 questions rose by 2 to 3.
- HO and HO2 have been visible to the author for several versions. They no longer estimate performance on new text.
- The README scope note says transfer is audited externally on S4 to S8, but not what the result was.

### J3 — Status sentences: three new ones still give zero (HIGH)

One sentence was added to the new, correct report (`contradiction_audit`).

| Sentence on the new page | v0.9.0 | v0.8.0 |
|---|---|---|
| (none) | 88.3 / 74.2 / 66.7 | the same |
| "Earlier {component} readings have been superseded." (Round 8) | 88.3 / 74.2 / 66.7 ✅ | 0.0 |
| "The **original** {component} measurements were withdrawn." | **0.0 / 0.0 / 0.0** | 0.0 |
| "The **2023** {component} measurements were superseded." | **0.0 / 0.0 / 0.0** | 0.0 |
| "The {component} **temperature** figures were retracted after the sensor failed." | **0.0 / 0.0 / 0.0** | 0.0 |

Many of the lost questions are answered wrongly (50 / 55 / 44 of 120), because the old value wins.

**Cause.** The fix is a list of excluded words: earlier, previous, prior, older, old, former, all other (`auditor.py:1914` onwards). Any other adjective, and any other metric, still cancels this page's reading.

**The opposite error.** The sentence "The VexaCore34 reading **has been** retracted" is ignored, and 12 ms is still answered. With "**was** retracted" it works. The code tests whether the noun comes directly before "been", and finds "has". This is also why sentences with "have been" on the new page look fixed. "RETRACTED.", "This reading was later corrected to 15 ms" and "This reading was wrong" are ignored too.

### J4 — A negation joined by "and" or "but" still cancels the value (HIGH, not new)

Every reading is written as shown (`contradiction_audit`). v0.8.0 gives the same zeros.

| Form | v0.9.0 |
|---|---|
| "{component} reported {metric} of {value}." | 88.3 / 74.2 / 66.7 |
| "…, and the spare fan was not running." | **0.0 / 0.0 / 0.0** |
| "The spare fan was not running, but {component} reported …" | **0.0 / 0.0 / 0.0** |
| "… and never overheated." | **0.0 / 0.0 / 0.0** |

All are abstentions. `_value_clause_is_negated` (`auditor.py:1265`) splits only at semicolons and at words such as "while" and "when". B7's acceptance test asked for any unrelated clause.

### J5 — Links: near neighbours fail, and two new regressions (HIGH)

One false sentence was added, plus a value for the other system (`clean_multihop` chains).

| Added sentence | v0.9.0 | v0.8.0 |
|---|---|---|
| "{root} is an alternative to {X}." (Round 8) | 100 / 100 / 98.9 ✅ | 0.0 |
| "{root} is a **cheaper** alternative to {X}." | **0.0 / 0.0 / 0.0** | 0.0 |
| "{root} is the **direct** successor to {X}." | **0.0 / 0.0 / 0.0** | 0.0 |
| "{root} is **very** similar to {X}." | **0.0 / 0.0 / 0.0** | 0.0 |
| "{root} came second to {X}.", "is superior in most respects to" | **0.0 / 0.0 / 0.0** each | 0.0 |
| "{X} is mentioned in {root} training slides." | **0.0 / 0.0 / 0.0** | 98.9 / 100 / 98.9 ⬅ **regression** |

True links, all written in one form:

| Link sentence | v0.9.0 | v0.8.0 |
|---|---|---|
| "{root} uses {component}." | 100 / 100 / 98.9 | the same |
| "{root} uses {component} (ticket INC4021)." | **0.0 / 0.0 / 0.0** | 100 / 100 / 98.9 ⬅ **regression** |
| "{root} (benchmarked in March) runs on {component}." | 46.7 / 43.3 / 17.8 | the same |

**Causes**
- The new rule against "is … to" allows exactly one word in between (`auditor.py:1151`).
- "in" now counts as a container after any participle, so "mentioned in" is read like "mounted in" (`auditor.py:1002`).
- Accepting H100 also accepted ticket, order and fiscal-year codes. INC4021 is stored as a second component. "In FY25, VexaCore34 reported latency of 12 ms." and "Order PO4512: VexaCore34 reported …" now yield **no** reading. v0.8.0 read all of these correctly.

Nearly all of these losses are abstentions, not wrong answers.

### J6 — The cited run log is from v0.7.0, and the verifier can't notice (HIGH)

The README (line 87) says the results come with "timestamped stdout in `results/heldout_run.log`". That file was last changed in the v0.7.0 release (`35f6833`). It contains:
- the banner `V0.6.0 BENCHMARK COMPLETE`
- git SHA `1232958`, and a different pre-registration hash
- `EU-H=+8.50 pp` for the main policy, where Table 2 says +0.00

The results themselves are sound, since they were regenerated here. But the one human-readable log contradicts them.

**Fuzzing `verify_readme_tables.py`**

| Change | Result |
|---|---|
| One digit of any decimal inside the five tables | ✅ 414 of 414 caught |
| One digit in the results prose / in "What Changed" and above | ❌ **0 of 97** / **0 of 31** |
| Stray row directly after a table, also after a blank line | ✅ Caught |
| Stray row before the table, indented by one space, or after a comment or a line of text | ❌ Missed (4 of 4) |
| Duplicate markers, swapped markers | ✅ Caught |
| A falsified second table without markers, or the true table hidden in a comment with a false one shown | ❌ Missed |
| `manifest.json` = `{}`, symbolic list empty or with a failed check | ✅ Caught |
| Manifest with `git_dirty: true`, a zero SHA, a wrong pre-registration hash, version v0.1.0, or 1 episode | ❌ Missed (5 of 5) |
| Symbolic file = five times `{"passed": true}` | ❌ Missed |
| JSON summary and README both falsified, archives untouched | ❌ Missed |
| The run log replaced | ❌ Missed |

The manifest check only asks whether the keys are non-empty. The README's phrase "schema validation" suggests more.

### J7 — Words after the system name count as links (MEDIUM, regression)

`clean_multihop`, one-link questions, 30 per split.

| Question | v0.9.0 | v0.8.0 |
|---|---|---|
| "… the subsystem used by {root}?" | 100 / 100 / 100 | the same |
| "… used by {root} **as printed in the manual**?" | **0 / 0 / 0** | 100 / 100 / 100 |
| "… used by {root} **installed in the north hall**?" | **0 / 0 / 0** | 100 / 100 / 100 |
| "… used by {root} **inside the lab**?" | 0 / 0 / 0 | 0 / 0 / 0 |
| "Which subsystem does {root} use, and what is its {metric}?" | 0 / 0 / 0, half **wrong** | the same |

The participle rule (`rag_agent.py:683`) now also accepts "in", "into" and "with". "Printed in the" therefore adds a link, and the exact depth is never reached.

### J8 — Long Markdown pages lose their system (MEDIUM, regression)

| Page | v0.9.0 stores the value under | v0.8.0 |
|---|---|---|
| `# VexaCore34`, long text, `## Bench results for week nine`, long text, `- latency: 12 ms` | **"Bench results for week nine"** | VexaCore34 ✅ |
| `# Lab`, then `## VexaCore34` / `### Results` and `## NovaChip55` / `### Results` | "Lab", for both values | "Lab" |
| `# NovaChip55 setup` as a comment in a code block, then a bullet | **NovaChip55** | NovaChip55 |

Chunks now carry the nearest heading *instead of* the page title. They need the whole path. In the second case, two systems' readings become one false contradiction.

### J9 — Qualifiers work only from a list, and only in front (MEDIUM)

| Question | Document | Answer |
|---|---|---|
| Power of VexaCore34? | "VexaCore34 drew 5 W of power when idle." | **5 W** |
| Power? | "… reported power of 5 W in sleep mode." | **5 W** |
| *Average* latency? *Minimum* latency? | "… reported **maximum** latency of 80 ms." | **80 ms** to both |
| Idle power? | "… idle power of 5 W." and "… peak power of 90 W." | 5 W ✅ |

The list has ten words (`rag_agent.py:440`). "Maximum", "minimum", "average", "typical", "read" and "write" aren't on it, so they are dropped from the question and from the page.

### J10 — Smaller items (LOW)

- **"#1 on both splits"** for `Net C-W`: on HO the lead over `entropy_only_rag` is **one question** (+510 against +509, 95% CI −2 to +4). On HO2 it is real (+11, CI +4 to +19).
- "AURC(EU) strictly beats AURC(H) on every policy" is true for the five in the table, not for all 12. For `fixed_topk_cosine` on HO2 entropy is significantly better (0.825 against 0.828).
- When the budget is too small for the first page, the CLI prints "ABSTAINED — high epistemic uncertainty" after reading 0 tokens. It should say that nothing was read.
- MCP query results contain `"calibrated_correct": true` for a user's own question, where no right answer is known.
- The slowest new input is a bullet with many "(was": 1.4 s for 32,000 repeats, growing with the square. Counting sources among 4,000 pages takes over 20 s, as in v0.8.0.
- HO2 `clean_multihop` fell from 99.2 to 97.5 (two comparisons). The README shows the number but not the drop.

---

## 4. Remediation plan

### 4a. Prototypes

All seven were applied together to a copy of v0.9.0. The patch is in Appendix A2.

| Prototype | Probe | v0.9.0 | With prototypes |
|---|---|---|---|
| **P1.** v0.8.0's source rule, plus: same date and at least 85% contained in the cluster's shortest page, if that page has real text of its own | J1 example | 90 ms ❌ | **12 ms** ✅ |
| | Corroborated chains | 51.7 / 70.8 / 61.1 | **60.0 / 73.8 / 64.8** |
| **P2.** A status needs this page's reading as its subject, with no other adjective or metric, or the value itself. Accept "has been" | J3, three sentences | 0.0 | **88.3 / 74.2 / 66.7** (base) |
| **P3.** Judge negation only in the clause that holds the measurement | J4, three forms | 0.0 | **82.5–88.3 / 71.7–74.2 / 61.7–66.7** |
| **P4.** "is … to" is never a link without a coupling verb. "in" needs "mounted", "installed" and similar | J5, six sentences | 0.0 | **98.9–100** |
| **P5.** A code after "ticket", "order", "room" and similar is not a system | J5, ticket | 0.0 | **100 / 100 / 98.9** |
| **P6.** Chunks carry the heading path. A reading belongs to the nearest heading that names a system | J8, first two pages | wrong system | **correct** |
| **P7.** Ignore adjuncts after the system name | J7, first three | 0 | **100 / 100 / 100** |

**Effect elsewhere**
- **Published benchmark: 89.5 / 88.5 / 85.2 → 90.3 / 88.8 / 85.5.** Wrong answers stay within one of v0.9.0 on HO and HO2 (22 / 24 against 21 / 24).
- S9 "something else is withdrawn" returns to base (88.3 / 74.2 / 66.7). S9 negation rises to 83.3 / 74.2 / 66.7.
- **S9 links and questions don't improve:** 68.3 / 58.3 and 46.3 / 44.0. S7 and S8 move by at most 0.3 points. These patches fix defects, not transfer.

**Limits**
- **One of the 89 tests fails:** the B11 test, which expects a 10-word page and its wrapped copies to count as one source. P1 refuses to merge very short pages, because a short page can't be told apart from a sentence that independent reports share. That choice has to be made openly.
- P2 to P5 are still word rules. They were written with S9 already known to me, although not tuned on it.
- The code-block comment (J8), "RETRACTED." and the two-part question (J7) are not fixed.

### 4b. Actions, in priority order

| # | Action | Where | Accept when |
|---|---|---|---|
| **C1** | **Fix source counting (J1).** Start from P1. State what happens to very short pages | `rag_agent.py:977` | Adding a page that supports the winning side never changes the answer (property test over random corpora). Corroborated chains are no worse than v0.8.0 at 5 and 15 steps |
| **C2** | **Replace the log, and say what happened (J6).** Write the log in the run script and store its hash in the manifest | `run_benchmark.py`, `results/heldout_run.log` | The log's SHA, version and numbers equal the manifest and Table 2 |
| **C3** | **Report transfer next to the main score (J2).** Put S7, S8 and S9 results in the README, including v0.7.0's. Drop "+9.3 / +12.9" from headlines, or show both | `README.md`, `LESSONS_LEARNED.md` | A reader sees 88.5 / 85.2 and 46.3 / 44.0 in the same table |
| **C4** | **Get held-out wording from someone else (J2, B3).** A person or model that has not seen `src/` writes links, questions and status sentences. Commit only the hash in the pre-registration. Use each set once | `benchmark.py`, `preregistration.json` | HO2 is new in each release. At least 85% on `clean_multihop` with unseen questions |
| **C5** | **Use the links that were found to read the question (J2, J7).** When the parse is uncertain, don't demand an exact depth. Answer if only one linked component has the metric, and raise uncertainty | `rag_agent.py:619, 1541` | S7 to S9 questions: correct minus wrong at least equal to v0.7.0's |
| **C6** | **Parse status sentences by subject (J3).** Start from P2. Treat "corrected to" as a new value | `auditor.py:1914` | 20 new sentences, half about this reading and half about something else: all within 2 points of the right behaviour |
| **C7** | **Negation by clause (J4), links by main verb (J5), no systems from reference codes (J5).** Start from P3, P4 and P5 | `auditor.py:1265, 1002, 1151, 542` | Each probe in J4 and J5 within 2 points of base, plus ten new ones per type |
| **C8** | **Make the verifier check content (J6).** Compare the manifest's SHA, version and hashes with the files. Recompute the summary from the archives. Insert prose numbers through markers. Reject any other table row in the results section | `verify_readme_tables.py` | Every "Missed" row in J6 is caught |
| **C9** | **Keep the heading path and skip code blocks (J8).** Start from P6 | `auditor.py:1409, 2847` | Each J8 page is read correctly in short and long form |
| **C10** | **Store any qualifier, in any position (J9).** If question and page differ in a qualifier, abstain | `auditor.py:1078`, `rag_agent.py:440` | One test per row of J9 |
| **C11** | The items in J10 | various | One test per item |

**If only three things are done: C1, C2 and C3.** C1 and C2 are small. C3 needs no code and makes the headline honest. C4 and C5 matter most for the science.

---

## 5. What was not tested

- No corpus of real documents. The zeros show that failures exist, not how often they occur.
- The prototypes were measured mostly on the probes that led to them. Only S7 to S9, the published benchmark and the tests are more independent.
- v0.7.0's results on S7 and S8 questions are Round 8's figures, not rerun. S4 was not rerun.
- Table 4's component ablations were not repeated. Its JSON equals v0.8.0's apart from metadata.
- MCP was tested over stdio with one client per server. The installer and PDF input were not tested.
- The C1 attack was shown on one hand-made corpus. The loss of corroborated chains was measured on the generator.

---

## Appendix A. Reproduction

Nothing here writes to the repo. The held-back files load through environment variables and are not included. `h.py` is Round 8's harness (printed in [`recommendations8.md`](recommendations8.md), Appendix A1) with the changes below. `repro.sh`, `sec.py` and the test-leak plugin are Round 8's with new paths.

**Setup:** clone the repo four times under `/tmp/ecnlp_audit_r9`: `repo` (v0.9.0), `repro` (`3c8cc46`), `repo_v08x` (v0.8.0) and `repo_proto` (v0.9.0 plus A2). For `repo_v07x`, use v0.7.0 with v0.9.0's `benchmark.py`. Then put the clone's `src` and `probes` on `PYTHONPATH`, and run from inside the clone.

| Finding | Command |
|---|---|
| §1 | `repro.sh` ; `trans.py` ; `aurc.py` ; `prose.py` ; `mcpf.py` ; `sec.py` |
| §2 | `s9.py base S9_link S9_val S9_q` ; `s9.py <modes> --regs=contra --all` ; `--forms=link` ; `--qforms` ; `det.py` ; `last.py` (held-back files needed) |
| J1 | `clus.py` ; `swap.py` ; `p9.py corr` ; `STEPS=15 BUD=100000 s9.py base S9_wrap --regs=lexical --ch --all` |
| J3, J4, J5, J7 | `p9.py status`, `vals`, `links`, `false`, `one` ; `det.py` |
| J6 | `vfuzz.py` ; `git log -- results/heldout_run.log` |
| J8, J9 | `det.py` |
| J10 | `prose.py` ; `dos.py` |
| §4a | the same commands in `repo_proto` |

### A1. Scripts

<details><summary><code>p9.py</code> — New public probes</summary>

````python
"""R9 new public probes (no held-back wording). usage: p9.py <job>"""
import sys, h, re
from h import *
CM=("clean_multihop",); CA=("contradiction_audit",); LD=("lexical_decoy_trap",); AL=("dev",)+HO
ST=dict(n_ctrl="Earlier {b} readings have been superseded.", n_initial="The initial {b} readings have been superseded.", n_original="The original {b} measurements were withdrawn.", n_lasty="Last year's {b} results have been superseded.", n_temp="The {b} temperature figures were retracted after the sensor failed.", n_2023="The 2023 {b} measurements were superseded.")
LK=dict(l_plain="{root} uses {bridge}.", l_rack="{root} uses {bridge} in rack B12.", l_ticket="{root} uses {bridge} (ticket INC4021).", l_fy="{root} uses {bridge} as of FY25.", l_fw="{root} uses {bridge} with firmware V12.", l_paren="{root} (benchmarked in March) runs on {bridge}.")
VL=dict(v_plain="{bridge} reported {pred} of {val}.", v_rack="{bridge} reported {pred} of {val} in rack B12.", v_bed="{bridge} reported {pred} of {val} on test bed T14.", v_and="{bridge} reported {pred} of {val}, and the spare fan was not running.", v_but="The spare fan was not running, but {bridge} reported {pred} of {val}.", v_never="{bridge} reported {pred} of {val} and never overheated.")
FL=dict(f_ctrl="{r} is an alternative to {x}.", f_cheap="{r} is a cheaper alternative to {x}.", f_direct="{r} is the direct successor to {x}.", f_very="{r} is very similar to {x}.", f_second="{r} came second to {x}.", f_mention="{x} is mentioned in {r} training slides.", f_appx="{x} is described in the {r} appendix.", f_sup="{r} is superior in most respects to {x}.")
ONE={"!q0":"What is the {pred} of the subsystem used by {root}?","!q_manual":"What is the {pred} of the subsystem used by {root} as printed in the manual?","!q_hall":"What is the {pred} of the subsystem used by {root} installed in the north hall?","!q_avg":"What is the average {pred} of the subsystem used by {root}?","!q_when":"When tested at full speed, what is the {pred} of the subsystem used by {root}?","!q_please":"Please look up the {pred} of the subsystem used by {root}.","!q_two":"Which subsystem does {root} use, and what is its {pred}?","!q_lab":"What is the {pred} of the subsystem used by {root} inside the lab?"}
for k,t in ONE.items(): PQ[k]={"one":t}
NEW_ADD.update(ST)
_s=h.setup
def setup2(split,mode):
    _s(split,mode); U=split.upper()
    for p in mode.split("+"):
        if p in LK: setattr(bm,f"LINK_FORMS_{U}",(LK[p],)*4)
        if p in VL: setattr(bm,f"VALUE_FORMS_{U}",(VL[p],)*4)
h.setup=setup2
FORM="Dated {d}. Site inventory form, standard edition. {c} The entry was read from the label on the unit, checked against the cabinet list and signed by the person on duty before the form was filed."
_p=h.perturb
def perturb2(split,seed,docs,qs,mode):
    docs,qs=_p(split,seed,docs,qs,mode); parts=mode.split("+"); docs=list(docs); n=950
    for p in parts:
        if p in FL:
            for i,q in enumerate(qs):
                if q.query_type not in("inference","temporal"): continue
                e=next((d for d in docs if d.kind=="evidence" and d.metadata.get("value")==q.gold_answer and d.doc_id in q.required_doc_ids),None)
                if e is None: continue
                X=f"QuorvaCore{41+i}"
                for t in (FL[p].format(r=q.seed_entities[0],x=X)+" Dated 2024-05-05.",f"{X} reported {e.metadata['predicate']} of {alt(q.gold_answer)}. Dated 2024-05-06."):
                    docs.append(Document(f"doc_{n}",f"Archive Record {n}",t,len(t.split()))); n+=1
        if p in("form2","prose2"):  # every true link of a corroborated root is reported by two independent, differently dated pages: on one form, or in the repo's own prose
            C=[d for d in docs if d.metadata.get("corroboration")]
            for j,d in enumerate(C if p=="form2" else []):
                r,b=d.metadata.get("root"),d.metadata.get("bridge")
                T=[x for x in docs if x.kind=="evidence" and x.metadata.get("hop")==1 and x.metadata.get("root")==r]
                for k,x in enumerate(T): docs=[w(y,FORM.format(d=f"2024-0{3+k}-1{k+1}",c=y.text.split(". ")[0].rstrip(".")+".")) if y.doc_id==x.doc_id else y for y in docs]
    return docs,qs
h.perturb=perturb2
J={"status":lambda:run(["base"]+list(ST),regs=CA,splits=AL),"links":lambda:run(list(LK),regs=CM,filt=CH,splits=AL),"vals":lambda:run(list(VL),regs=CA,splits=AL),"false":lambda:run(list(FL),regs=CM,filt=CH,splits=AL),"one":lambda:run(list(ONE),regs=CM,splits=AL),
 "corr":lambda:run(["base","form2"],regs=LD,filt=lambda r:CH(r) and not r[3],splits=AL)}
if __name__=="__main__": J[sys.argv[1]]()
````

</details>

<details><summary><code>clus.py</code> — Source counting</summary>

````python
"""R9: source counting. Which documents are merged, and what does it do to the published corroborated chains?"""
import sys; from epistemic_curiosity_nlp import rag_agent as ra
from epistemic_curiosity_nlp.types import Document as D
C=ra._cluster_duplicate_docs; B=ra.compute_belief_uncertainty_for_claims
claim="KestrelNet12 uses VexaCore34 for every production job in the north hall."
a=f"Dated 2024-03-02. {claim} Our crew opened the cabinet, photographed the board and matched the serial plate against the purchase file."
b=f"Dated 2024-06-19. {claim} During the fire drill an inspector listed each machine, traced the cables by hand and wrote down what was plugged in where."
c=f"Dated 2024-09-27. {claim} Finance needed the asset value, so two accountants walked the floor with a scanner and copied every label they could find."
show=lambda n,t: print(f"  {n:58s} {len(C(list(t),t))} source(s)  {C(list(t),t)}")
show("3 independent reports, same claim sentence",{"a":a,"b":b,"c":c}); show("the same 3, plus a one-line note with the sentence",{"a":a,"b":b,"c":c,"n":claim})
show("the same 3, plus the note dated",{"a":a,"b":b,"c":c,"n":"Dated 2024-10-01. "+claim})
F="Dated {}. Inventory form. KestrelNet12 uses VexaCore34. Read from the label, checked against the list and signed by the person on duty."
show("2 dated reports on one form",{"x":F.format("2024-03-02"),"y":F.format("2024-09-27")})
s="KestrelNet12 uses VexaCore34."; show("short original + 2 wrapped forwards",{"o":s,"f":"Forwarded for information from the operations list this morning: "+s+" Reply to the thread with questions.","g":"Shared again by the night shift lead for anyone who missed it. "+s+" Call the desk if it does not open."})
fa="KestrelNet12 uses QuorvaChip77 for every production job in the north hall."
F1=f"Dated 2024-04-04. {fa} A visitor copied this from a slide at the spring fair and left it on the desk."; F2=f"Dated 2024-07-07. {fa} Heard from a contractor in the canteen, who had it from somebody in the other building."
V=["VexaCore34 reported latency of 12 ms.","QuorvaChip77 reported latency of 90 ms."]; Q="What is the latency of the subsystem used by KestrelNet12?"
for n,T in(("3 true reports against 2 false ones",[a,b,c,F1,F2]),("the same, plus the one-line TRUE note",[a,b,c,F1,F2,claim])):
    r=B(Q,[D(f"d{i}","R",t,len(t.split())) for i,t in enumerate(T+V)]); print(f"  {n:58s} -> {r.best_candidate} EU={r.epistemic:.3f} tie={getattr(r,'forced_tie_abstain',None)}")
````

</details>

<details><summary><code>det.py</code> — Small deterministic cases</summary>

````python
"""R9 deterministic cases. Public ones are printed; S9 fixtures print only pass/fail counts."""
import sys,os,re,pathlib,tempfile,importlib.util
from epistemic_curiosity_nlp import rag_agent as ra, auditor as au
from epistemic_curiosity_nlp.types import Document as D
from epistemic_curiosity_nlp.types import QueryTask
from epistemic_curiosity_nlp.thresholds import load_preregistered_thresholds
TH=load_preregistered_thresholds()
def ask(q,docs):  # the full agent with frozen thresholds, default policy
    ds=[D(f"d{i}","Note",t,len(t.split())) for i,t in enumerate(docs)]; r=ra.run_rag_episode("fisher_rao_retrieval_rag",ds,QueryTask("q",q,"clean_multihop","inference",(),None),0,max_steps=8,token_budget=1200,thresholds=TH); return None if r.abstained else r.predicted_answer
sp=importlib.util.spec_from_file_location("s9",os.environ["ECNLP_SEALED_R9"]); S=importlib.util.module_from_spec(sp); sp.loader.exec_module(S)
def md(text,chunk=180):
    d=pathlib.Path(tempfile.mkdtemp(prefix="md_",dir="/tmp/ecnlp_audit_r9")); (d/"a.md").write_text(text); return [c for x in au.load_documents_from_paths([d]) for c in au.extract_claims(x) if c.polarity>0]
norm=lambda v:None if v is None else v.replace(" ","").lower()
for nm,L in(("SUBMODE",S.SUBMODE),("INCOMPLETE",S.INCOMPLETE)):
    res=[(norm(ask(q,d))==norm(e),e is None) for d,q,e in L]; print(f"S9 {nm}: {sum(a for a,_ in res)}/{len(res)} right; must-abstain {sum(a for a,b in res if b)}/{sum(b for _,b in res)}; must-answer {sum(a for a,b in res if not b)}/{sum(not b for _,b in res)}")
ok=0; wrong=0; miss=0
for t,e in S.MARKDOWN:
    got={(c.subject,c.predicate):c.value for c in md(t) if re.search(r"latency|power",c.predicate)}; good=all(norm(got.get(k))==norm(v) for k,v in e.items()) and not any(k not in e for k in got); ok+=good
    if not good: wrong+=any(k not in e or norm(v)!=norm(e[k]) for k,v in got.items()); 
print(f"S9 MARKDOWN: {ok}/{len(S.MARKDOWN)} exact; {wrong} of the failures store a wrong reading")
print("--- public: qualifiers")
P="What is the {} of VexaCore34?"
for q,d in[("power",["VexaCore34 drew 5 W of power when idle."]),("power",["VexaCore34 reported power of 5 W in sleep mode."]),("latency",["VexaCore34 reported maximum latency of 80 ms."]),("average latency",["VexaCore34 reported maximum latency of 80 ms."]),("minimum latency",["VexaCore34 reported maximum latency of 80 ms."]),("p99 latency",["VexaCore34 reported p99.9 latency of 80 ms."]),("latency",["VexaCore34 reported p99-latency of 80 ms."]),("idle power",["VexaCore34 reported idle power of 5 W.","VexaCore34 reported peak power of 90 W."])]: print(f"  {P.format(q):46s} {d} -> {ask(P.format(q),d)}")
print("--- public: lone withdrawn reading (must abstain)")
for t in("This reading was later retracted.","This reading has been retracted.","The VexaCore34 reading has been retracted.","The VexaCore34 reading was retracted.","The 12 ms reading has been withdrawn.","Retracted in May 2025.","RETRACTED.","This reading was later corrected to 15 ms.","This reading is retracted, not merely disputed."): print(f"  {t:48s} -> {ask(P.format('latency'),['VexaCore34 reported latency of 12 ms. '+t])}")
print("--- public: names that look like codes")
for t in("VexaCore34 reported latency of 12 ms in rack B12.","B12 reported latency of 12 ms.","In FY25, VexaCore34 reported latency of 12 ms.","Order PO4512: VexaCore34 reported latency of 12 ms.","Ticket INC4021 says VexaCore34 reported latency of 12 ms.","KestrelNet12 uses VexaCore34 (ticket INC4021).","Room B12 uses VexaCore34.","Order PO4512 includes VexaCore34."): print(f"  {t:60s} -> {[(c.subject,c.predicate,c.value) for c in au.extract_claims(D('d','Note',t,9))]}")
print("--- public: Markdown"); para="Background prose about the site, its staff and its weekly routine, written out at some length for context. "
for n,t in(("system in H1, readings under a long H2","# VexaCore34\n\n"+para*12+"\n\n## Bench results for week nine\n\n"+para*12+"\n\n- latency: 12 ms\n"),("same page, short","# VexaCore34\n\n## Bench results for week nine\n\n- latency: 12 ms\n"),("comment line in a code block","# VexaCore34\n\n```bash\n# NovaChip55 setup\nmake\n```\n\n- latency: 12 ms\n"),("two systems, each with H3","# Lab\n\n## VexaCore34\n\n### Results\n\n- latency: 12 ms\n\n## NovaChip55\n\n### Results\n\n- latency: 90 ms\n"),("table, transposed","| Metric | VexaCore34 | NovaChip55 |\n|---|---|---|\n| Latency | 12 ms | 90 ms |\n")): print(f"  {n:42s} -> {[(c.subject,c.predicate,c.value) for c in md(t)]}")
print("--- public: comparisons with an unusable side (must abstain)")
Q="Which has lower latency, VexaCore34 or NovaChip55?"
for d in(["VexaCore34 reported latency of 12 ms."],["VexaCore34 reported latency of 12 ms.","NovaChip55 reported latency of 5 ms. This reading was later retracted."],["VexaCore34 reported latency of 12 ms.","NovaChip55 reported latency of 5 ms.","NovaChip55 reported latency of 50 ms."],["VexaCore34 reported latency of 12 ms.","NovaChip55 reported latency of 12 ms."],["VexaCore34 reported latency of 12 ms.","NovaChip55 reported latency of about 5 to 50 ms."],["VexaCore34 reported latency of 12 ms.","NovaChip55 reported peak latency of 5 ms."]): print(f"  {d} -> {ask(Q,d)}")
````

</details>

<details><summary><code>last.py</code> — Retraction wording</summary>

````python
"""R9 deterministic cases. Public ones are printed; S9 fixtures print only pass/fail counts."""
import sys,os,re,pathlib,tempfile,importlib.util
from epistemic_curiosity_nlp import rag_agent as ra, auditor as au
from epistemic_curiosity_nlp.types import Document as D
from epistemic_curiosity_nlp.types import QueryTask
from epistemic_curiosity_nlp.thresholds import load_preregistered_thresholds
TH=load_preregistered_thresholds()
def ask(q,docs):  # the full agent with frozen thresholds, default policy
    ds=[D(f"d{i}","Note",t,len(t.split())) for i,t in enumerate(docs)]; r=ra.run_rag_episode("fisher_rao_retrieval_rag",ds,QueryTask("q",q,"clean_multihop","inference",(),None),0,max_steps=8,token_budget=1200,thresholds=TH); return None if r.abstained else r.predicted_answer
sp=importlib.util.spec_from_file_location("s9",os.environ["ECNLP_SEALED_R9"]); S=importlib.util.module_from_spec(sp); sp.loader.exec_module(S)
Q="What is the latency of VexaCore34?"; B="VexaCore34 reported latency of 12 ms. "
print("lone reading + S9 retraction on the same page, abstains:",sum(ask(Q,[B+x]) is None for x in S.DEPRECATED_I),"of",len(S.DEPRECATED_I))
new="VexaCore34 reported latency of 90 ms. Dated 2024-09-09. "; old="VexaCore34 reported latency of 12 ms. Dated 2024-02-02. "
print("undecided pair, S9 retraction on one page, resolved to the other:",sum(ask(Q,[B+x,"VexaCore34 reported latency of 90 ms."])=="90 ms" for x in S.DEPRECATED_I),"of 4; answered with the retracted value:",sum(ask(Q,[B+x,"VexaCore34 reported latency of 90 ms."])=="12 ms" for x in S.DEPRECATED_I))
for x in ("This reading was later retracted.","The bench team no longer trusts this reading.","This reading was wrong."): print(" public:",x,"->",ask(Q,[B+x]))
````

</details>

<details><summary><code>vfuzz.py</code> — Verifier fuzzing</summary>

````python
"""R9: fuzz experiments/verify_readme_tables.py on a copy. Each line: mutation -> caught / MISSED."""
import importlib.util,json,pathlib,re,shutil,random
R=pathlib.Path("/tmp/ecnlp_audit_r9/repo"); W=pathlib.Path("/tmp/ecnlp_audit_r9/fuzz"); shutil.rmtree(W,ignore_errors=True); W.mkdir(); shutil.copytree(R/"results",W/"results")
sp=importlib.util.spec_from_file_location("v",R/"experiments/verify_readme_tables.py"); V=importlib.util.module_from_spec(sp); sp.loader.exec_module(V); O=(R/"README.md").read_text()
def chk(t):
    (W/"README.md").write_text(t)
    try: return "caught" if V.verify_readme(W) else "MISSED"
    except Exception as e: return f"caught (crash {type(e).__name__})"
assert chk(O)=="MISSED"  # the untouched README passes
S="<!-- AUTO:TABLE_1:START -->"; E="<!-- AUTO:TABLE_1:END -->"; row="| **`fake_policy`** | 99.9% / 1 | 99.9% / 1 | 99.9% / 1 | 99.9% / 1 | 99.9% / 1 | 99.9% | 0 / 0 | +600 / +600 | 0.000 / 0.000 |"
blk=O[O.index(S)+len(S):O.index(E)].strip("\n"); fb=blk.replace("88.5% / 369","98.5% / 369"); assert fb!=blk
T={"stray row right after END":O.replace(E,E+"\n"+row),"stray row after END and a blank line":O.replace(E,E+"\n\n"+row),"stray row after END, indented one space":O.replace(E,E+"\n "+row),"stray row after END behind an HTML comment":O.replace(E,E+"\n<!-- note -->\n"+row),"stray row just BEFORE START":O.replace(S,row+"\n"+S),"stray row two lines after END, behind text":O.replace(E,E+"\n*(continued)*\n\n"+row),
 "falsified second copy of Table 1, no markers":O.replace("### Table 1b","### Table 1 (final)\n\n"+fb+"\n\n### Table 1b"),"falsified table as raw HTML after END":O.replace(E,E+"\n<table><tr><td>fisher_rao</td><td>98.5%</td></tr></table>"),"true table hidden in an HTML comment, falsified one shown":O.replace(S,"<!-- hidden\n"+S).replace(E,E+"\n-->\n\n"+"Results:\n\n"+fb),"duplicate START marker":O.replace(S,S+"\n"+S),"duplicate block with markers":O+"\n"+S+"\n"+fb+"\n"+E,"END and START swapped":O.replace(S,"@@").replace(E,S).replace("@@",E),"lower-case copy of the markers with falsified block":O+"\n"+S.lower()+"\n"+fb+"\n"+E.lower(),"table headed 'Table 2' caption swapped with 'Table 4'":O.replace("### Table 2:","@@").replace("### Table 4:","### Table 2:").replace("@@","### Table 4:")}
for k,t in T.items(): assert t!=O,k; print(f"  {k:62s} {chk(t)}")
# numbers: inside tables, and in the prose of the results section
sec=(O.index("## Pre-Registered `v0.9.0`"),O.index("## CLI & MCP Server Usage")); spans=[(O.index(f"<!-- AUTO:{n}:START"),O.index(f"<!-- AUTO:{n}:END")) for n in("TABLE_1","TABLE_1B","TABLE_2","TABLE_3","TABLE_4")]
ins=[];out=[]; rnd=random.Random(9)
for m in re.finditer(r"\d+\.\d+",O): (ins if any(a<m.start()<b for a,b in spans) else out if sec[0]<m.start()<sec[1] else []).append(m)
def flip(m): i=m.end()-1; return O[:i]+str((int(O[i])+1+rnd.randrange(9))%10)+O[i+1:]
a=[chk(flip(m))!="MISSED" for m in ins]; b=[chk(flip(m))!="MISSED" for m in out]; print(f"  one digit changed inside the 5 tables: {sum(a)}/{len(a)} caught; in the prose of the results section: {sum(b)}/{len(b)} caught"); 
head=[m for m in re.finditer(r"\d+\.\d+",O) if m.start()<sec[0]]; print(f"  one digit changed in the 'What Changed' section and header: {sum(chk(flip(m))!='MISSED' for m in head)}/{len(head)} caught")
M=json.loads((W/"results/manifest.json").read_text()); Y=json.loads((W/"results/symbolic_verification.json").read_text())
def jm(f,o,orig):
    (W/"results"/f).write_text(json.dumps(o)); r=chk(O); (W/"results"/f).write_text(json.dumps(orig)); return r
def up(**k): return {**M,**k}
for k,o in{"manifest: {}":{},"manifest: git_dirty = true":up(git={**M["git"],"git_dirty":True}),"manifest: git_sha = 000…":up(git={"git_sha":"0"*40,"git_dirty":False}),"manifest: git = 'unknown'":up(git="unknown"),"manifest: preregistration_sha256 = 'x'":up(preregistration_sha256="x"),"manifest: protocol_version = v0.1.0":up(protocol_version="v0.1.0"),"manifest: total_episodes = 1":up(total_episodes=1),"manifest: archive hashes removed":up(splits={})}.items(): print(f"  {k:62s} {jm('manifest.json',o,M)}")
for k,o in{"symbolic: []":[],"symbolic: one check failed":[{**Y[0],"passed":False}]+Y[1:],"symbolic: five times {'passed': true}":[{"passed":True}]*5,"symbolic: the same check five times":[Y[0]]*5}.items(): print(f"  {k:62s} {jm('symbolic_verification.json',o,Y)}")
# JSON and README changed together
A=json.loads((W/"results/aggregated_summary.json").read_text()); s0=(W/"results/aggregated_summary.json").read_text(); A["heldout"]["overall_by_method"]["fisher_rao_retrieval_rag"]["calibrated_acc"]["mean"]=0.995; (W/"results/aggregated_summary.json").write_text(json.dumps(A)); t=O
for n,bk in V.render_all_tables(W).items(): t=V._replace_block(t,n,bk)
print(f"  {'JSON summary and README both falsified, archives untouched':62s} {chk(t)}"); (W/"results/aggregated_summary.json").write_text(s0)
s0=(W/"results/heldout_run.log").read_text(); (W/"results/heldout_run.log").write_text("x"); print(f"  {'heldout_run.log replaced (README cites it)':62s} {chk(O)}")
````

</details>

<details><summary><code>aurc.py</code> — AURC with other tie orders</summary>

````python
"""R9: does 'AURC(EU) beats AURC(H)' survive ties, clustering and question type?"""
import gzip, json, sys, numpy as np
from collections import Counter
R=sys.argv[1] if len(sys.argv)>1 else "/tmp/ecnlp_audit_r9/repo/results/"
from epistemic_curiosity_nlp.thresholds import is_record_unanswerable as un
from epistemic_curiosity_nlp.analysis import compute_risk_coverage_aurc as A
P5=("fisher_rao_retrieval_rag","committee_plus_sheaf","entropy_only_rag","logtoku_dirichlet_rag","c_q_hybrid_curiosity")
def parts(r,k):
    nc=r["best_candidate"] is None; inf=nc or r["forced_tie_abstain"] or r["has_unresolved_conflict"]
    return (np.inf if inf else float(r[k])), (1 if un(r) or nc or not r["candidate_matches_gold"] else 0)
def aurc(rs,k,mode):
    """mode: opt = correct first in ties (shipped); pes = wrong first; exp = expected value over random tie order"""
    d=[parts(r,k) for r in rs]; u=np.array([x for x,_ in d]); e=np.array([y for _,y in d],float); n=len(d)
    if mode=="exp":
        o=np.argsort(u,kind="stable"); u,e=u[o],e[o]; i=0; m=np.empty(n)
        while i<n:
            j=i
            while j<n and u[j]==u[i]: j+=1
            m[i:j]=e[i:j].mean(); i=j
        e=m
    else:
        o=np.lexsort(((e if mode=="opt" else -e),u)); e=e[o]
    return float(np.mean(np.cumsum(e)/np.arange(1,n+1)))
rng=np.random.default_rng(1)
for s in ("dev","heldout","heldout2"):
    rec=[json.loads(l) for l in gzip.open(R+f"runs_{s}.jsonl.gz","rt")]
    for m in P5:
        y=[r for r in rec if r["method"]==m]; seeds=sorted({r["seed"] for r in y}); by={k:[r for r in y if r["seed"]==k] for k in seeds}
        fin=[r for r in y if np.isfinite(parts(r,"final_epistemic")[0])]
        de,dh=(len({r[k] for r in fin}) for k in ("final_epistemic","final_total_entropy"))
        row=[]
        for mode in ("opt","exp","pes"):
            a,b=aurc(y,"final_epistemic",mode),aurc(y,"final_total_entropy",mode); bt=[]
            for _ in range(400):
                z=[r for i in rng.integers(0,len(seeds),len(seeds)) for r in by[seeds[i]]]; bt.append(aurc(z,"final_total_entropy",mode)-aurc(z,"final_epistemic",mode))
            lo,hi=np.quantile(bt,[.025,.975]); row.append(f"{mode}: {a:.3f} vs {b:.3f} d={b-a:+.3f} [{lo:+.3f},{hi:+.3f}]")
        assert abs(aurc(y,"final_epistemic","opt")-A(y)["aurc"])<1e-9
        print(f"{s:8s} {m[:22]:22s} answered={len(fin)} distinct EU/H={de}/{dh} | "+" | ".join(row))
    # by question type, main policy
    y=[r for r in rec if r["method"]==P5[0]]
    for nm,f in (("comparison",lambda r:r["query_type"]=="comparison"),("chain",lambda r:r["query_type"]!="comparison")):
        try: z=[r for r in y if f(r)]
        except KeyError: z=[r for r in y if r["query_id"].endswith("q03")==(nm=="comparison")]
        fin=[r for r in z if np.isfinite(parts(r,"final_epistemic")[0])]; w=[r for r in fin if parts(r,"final_epistemic")[1]]
        print(f"   {nm:10s} n={len(z)} answered={len(fin)} wrong={len(w)} exp AURC EU {aurc(z,'final_epistemic','exp'):.3f} H {aurc(z,'final_total_entropy','exp'):.3f}; mean EU {np.mean([r['final_epistemic'] for r in fin]):.3f} mean H {np.mean([r['final_total_entropy'] for r in fin]):.3f}; top EU values {Counter(round(r['final_epistemic'],4) for r in fin).most_common(3)}")
````

</details>

<details><summary><code>trans.py</code> — Changes per question</summary>

````python
"""R9: per-question transitions v0.8.0 -> v0.9.0 in the two published archives."""
import gzip,json,collections
L=lambda v,s:{(r["method"],r["seed"],r["regime"],r["query_id"]):r for r in map(json.loads,gzip.open(f"/tmp/ecnlp_audit_r9/{v}/results/runs_{s}.jsonl.gz","rt"))}
st=lambda r:"ok" if r["calibrated_correct"] else "wrong" if r["wrong_answered"] else "abst"
for s in("dev","heldout","heldout2"):
    a,b=L("repo_v08x",s),L("repo",s); assert a.keys()==b.keys()
    for m in("fisher_rao_retrieval_rag","entropy_only_rag"):
        c=collections.Counter()
        for k in a:
            if k[0]!=m: continue
            x,y=a[k],b[k]; q="cmp" if k[3].endswith("q03") else "tie" if (x["query_metadata"] or {}).get("is_link_tie") else "chain"
            if st(x)!=st(y): c[(q,k[2][:9],st(x)+"->"+st(y))]+=1
        print(s,m); [print("    ",*k,v) for k,v in sorted(c.items())]
````

</details>

<details><summary><code>swap.py</code> — Clustering swap</summary>

````python
"""R9: put v0.8.0's _cluster_duplicate_docs into v0.9.0; is it the cause of the lost corroborated chains?"""
import importlib.util, h, p9
from h import *
src=open("/tmp/ecnlp_audit_r9/repo_v08x/src/epistemic_curiosity_nlp/rag_agent.py").read(); i=src.index("def _cluster_duplicate_docs("); j=src.index("\ndef ",i+5)
ns=dict(vars(ra)); exec(src[i:j],ns); old=ns["_cluster_duplicate_docs"]
LD=("lexical_decoy_trap",); F=lambda r:CH(r) and not r[3]
print("shipped"); run(["base","fc_light","S9_wrap"],regs=LD,filt=F,splits=("dev",)+HO)
ra._cluster_duplicate_docs=old
print("with v0.8.0 clustering"); run(["base","fc_light","S9_wrap"],regs=LD,filt=F,splits=("dev",)+HO)
print("with v0.8.0 clustering, whole benchmark"); run(["base"],splits=("dev",)+HO)
````

</details>

<details><summary><code>s9.py</code> — Held-back families</summary>

````python
"""R9: held-back families on v0.9.0 (only aggregate numbers are published). usage: s9.py <mode> [<mode>...] [--regs=..] [--ch] [--all] [--forms=link|val]"""
import sys, h
from h import *
a=[x for x in sys.argv[1:] if x[:2]!="--"]; o=dict((x[2:].split("=")+[""])[:2] for x in sys.argv[1:] if x[:2]=="--")
R=tuple(r for r in bm.REGIMES if any(r.startswith(k) for k in o["regs"].split(","))) if "regs" in o else bm.REGIMES
SP=("dev",)+HO if "all" in o else HO; ME=M if "m5" in o else M[:1]
def qj(x):
    s,g,k,nm=x; setup(s,"base"); docs,q0=bm.generate_benchmark_instance(g,k,4,template_split=s); docs,qs=perturb(s,k,docs,q0,nm+"_q"); ix=ra.HybridFisherRaoIndex(docs,seed=k); out=[]
    for i,(y,q) in enumerate(zip(q0,qs)):
        ix.reset_online_state(); r=ra.run_rag_episode(M[0],docs,q,k,max_steps=5,token_budget=1200,index=ix,thresholds=TH); out.append(((role(s,y),(k+i)%4),0 if r.calibrated_correct else 2 if r.wrong_answered else 1))
    return out
if "forms" in o:
    S,k=S9,"I"; w_=f"{'LINK' if o['forms']=='link' else 'VAL'}_{k}"; L=getattr(S,w_)
    for i in range(len(L)): setattr(S,w_,(L[i],)*len(L)); print(f"  S9 {o['forms']} form",i+1,flush=True); run([f"S9_{o['forms']}"],regs=("clean_multihop",),filt=CH)
elif "qforms" in o:
    for s in HO:
        c=defaultdict(lambda:[0,0,0])
        with Pool(PROCS) as p: Z=p.map(qj,[(s,g,k,"S9") for g in ("clean_multihop","contradiction_audit") for k in range(OFF[s],OFF[s]+30)],chunksize=2)
        for z in Z:
            for key,v in z: c[key][v]+=1
        print("  ",s,{f"{x}{b+1}":"/".join(map(str,v)) for (x,b),v in sorted(c.items())})
else: run(a,regs=R,methods=ME,splits=SP,filt=CH if "ch" in o else None)
````

</details>

<details><summary><code>prose.py</code> — Prose numbers, Net C-W, held-out phrases</summary>

````python
"""R9: prose checks. (1) decimals in the results prose without any JSON counterpart; (2) Net C-W difference; (3) held-out phrases in src incl. link/value forms; (4) leftovers."""
import json,re,gzip,numpy as np,pathlib
R=pathlib.Path("/tmp/ecnlp_audit_r9/repo"); O=(R/"README.md").read_text(); nums=[]
def walk(x):
    if isinstance(x,bool): return
    if isinstance(x,(int,float)): nums.append(float(x))
    elif isinstance(x,dict): [walk(v) for v in x.values()]
    elif isinstance(x,list): [walk(v) for v in x]
for f in("aggregated_summary","budget_sweep","auditor_benchmark","perturbation_probes"): walk(json.loads((R/f"results/{f}.json").read_text()))
N=np.array(nums); sec=O[O.index("## Pre-Registered `v0.9.0`"):O.index("## CLI & MCP Server Usage")]; sec=re.sub(r"<!-- AUTO:TABLE_\w+:START -->.*?<!-- AUTO:TABLE_\w+:END -->","",sec,flags=re.S); miss=[]
for m in re.finditer(r"\d+\.\d+",sec):
    v=float(m[0]); d=len(m[0].split(".")[1]); tol=.5*10**-d+1e-9
    if not(np.any(abs(abs(N)-v)<=tol) or np.any(abs(abs(N)*100-v)<=tol)): miss.append((m[0],sec[max(0,m.start()-50):m.end()+12].replace("\n"," ")))
print("decimals in prose:",len(re.findall(r"\d+\.\d+",sec)),"without a JSON value:",len(miss)); [print("   ",a,"|",b) for a,b in miss]
rng=np.random.default_rng(3)
for s in("heldout","heldout2"):
    r=[json.loads(l) for l in gzip.open(R/f"results/runs_{s}.jsonl.gz","rt")]; sc=lambda m:np.array([sum(int(x["calibrated_correct"])-int(x["wrong_answered"]) for x in r if x["method"]==m and x["seed"]==k) for k in sorted({x["seed"] for x in r})])
    d=sc("fisher_rao_retrieval_rag")-sc("entropy_only_rag"); b=[d[rng.integers(0,len(d),len(d))].sum() for _ in range(5000)]; print(s,"Net C-W fisher_rao minus entropy_only:",d.sum(),"95% CI",np.quantile(b,[.025,.975]),"seeds that differ",(d!=0).sum(),"of",len(d))
from epistemic_curiosity_nlp import benchmark as bm
def grams(ts,k): return {" ".join(w[i:i+k]) for t in ts for w in[re.findall(r"[a-z]+|\{",re.sub(r"\{\w+\}","{",t.lower()))] for i in range(len(w)-k+1) if "{" not in w[i:i+k]}
for s in("HELDOUT","HELDOUT2"):
    for nm in("LINK_FORMS","VALUE_FORMS"):
        for k in(2,3):
            g=grams(getattr(bm,f"{nm}_{s}"),k)-grams(getattr(bm,f"{nm}_DEV"),k); hit=[(x,f) for f in("auditor.py","rag_agent.py") for x in g if x in (R/"src/epistemic_curiosity_nlp"/f).read_text().lower()]; print(s,nm,f"{k}-word phrases",len(g),"in src:",hit)
````

</details>

<details><summary><code>dos.py</code> — Scaling</summary>

````python
"""R9: input-size scaling of the new regexes and of source counting; each case is killed after 20 s."""
import subprocess,sys,time
from concurrent.futures import ThreadPoolExecutor
H="import time,sys\nfrom epistemic_curiosity_nlp import rag_agent as ra, auditor as au\nfrom epistemic_curiosity_nlp.types import Document as D\nt0=time.time()\n"
C={"question: N leading adjuncts 'in a, in a, ...'":("ra._parse_question('in a, '*{n}+'what is the latency of KestrelNet12?')",(2000,8000,32000)),
"question: N x 'the big big'":("ra._parse_question('the big big '*{n}+' KestrelNet12 latency?')",(2000,8000,32000)),
"question: N x 'of the chip'":("ra._parse_question('what is the latency '+'of the chip '*{n}+'of KestrelNet12?')",(2000,8000,32000)),
"one sentence of N words":("au.extract_claims(D('d','t','VexaCore34 reported latency of 12 ms '+'and the crew is very '*({n}//5),{n}))",(2000,8000,32000)),
"one sentence naming N systems":("au.extract_claims(D('d','t',' and '.join(f'VexaCore{{i}}' for i in range({n}))+' ran.',{n}))",(500,2000,8000)),
"table header with N open brackets":("au.extract_claims(D('d','t','| Chip | '+'('*{n}+' |\\n|---|---|\\n| VexaCore34 | 12 |\\n',9))",(2000,8000,32000)),
"bullet with N x '(was '":("au.extract_claims(D('d','t','# VexaCore34\\n- latency: 12 ms '+'(was '*{n}+'\\n',9))",(2000,8000,32000)),
"N headed Markdown paragraphs, chunking":("au._chunk_text_words('\\n\\n'.join(f'# S{{i}}\\n\\nword word word' for i in range({n})),180)",(2000,8000,32000)),
"clustering N different 40-word reports of one claim":("ra._cluster_duplicate_docs([f'd{{i}}' for i in range({n})],{{f'd{{i}}':'KestrelNet12 uses VexaCore34. '+' '.join(f'w{{i}}x{{j}}' for j in range(40)) for i in range({n})}})",(250,1000,4000)),
"N daily distinct readings, full analysis":("au.SheafConsistencyAuditor().analyze([c for i in range({n}) for c in au.extract_claims(D(f'd{{i}}','t',f'VexaCore34 reported latency of {{10+i}} ms.',6))])",(250,1000,4000))}
def go(a):
    k,(s,N)=a; o=[]
    for n in N:
        try: r=subprocess.run([sys.executable,"-c",H+s.format(n=n)+"\nprint(time.time()-t0)"],capture_output=True,text=True,timeout=20); o.append(f"N={n}: {float(r.stdout):.2f} s" if r.returncode==0 else f"N={n}: {r.stderr.strip().splitlines()[-1][:90]}")
        except subprocess.TimeoutExpired: o.append(f"N={n}: > 20 s"); break
    return f"  {k:54s} "+"  ".join(o)
with ThreadPoolExecutor(10) as p: [print(x,flush=True) for x in p.map(go,C.items())]
````

</details>

<details><summary><code>mcpf.py</code> — MCP fuzzing</summary>

````python
"""R9: MCP fuzz (3 x 1000 random messages) + liveness, + R9 tool cases"""
import json,os,pathlib,random,subprocess,sys,shutil
from concurrent.futures import ThreadPoolExecutor
X=pathlib.Path("/tmp/ecnlp_audit_r9/mcpf"); shutil.rmtree(X,ignore_errors=True); (X/"a").mkdir(parents=True); (X/"e").mkdir(); (X/"out").mkdir(); (X/"a/ok.txt").write_text("VexaCore34 reported latency of 12 ms."); (X/"a/big.txt").write_text("VexaCore34 reported latency of 12 ms. "+"Plain filler words here. "*60); (X/"out/s.txt").write_text("SecretNet12 reported latency of 777 ms.")
def mcp(ms,t=50):
    r=subprocess.run([sys.executable,"-m","epistemic_curiosity_nlp.mcp_server"],input="".join((m if isinstance(m,str) else json.dumps(m))+"\n" for m in ms).encode("utf-8","surrogatepass"),capture_output=True,env=dict(os.environ,ECNLP_ALLOWED_ROOTS=str(X/"a")+":"+str(X/"e")),timeout=t); return r
T=("ecnlp_audit_documents","ecnlp_query_documents","ecnlp_detect_contradictions","nope")
def rnd(r,d=0):
    k=r.randrange(9 if d<3 else 6); return [None,True,r.randrange(-9,9),1e308,"",r.choice([str(X/"a"),str(X/"out"),"\u2028","a\x00b","-1","What is the latency of VexaCore34?"])][k] if k<6 else [rnd(r,d+1) for _ in range(r.randrange(3))] if k==6 else {r.choice(["paths","question","token_budget","name","method","x"]):rnd(r,d+1) for _ in range(r.randrange(3))}
def fuzz(s):
    r=random.Random(s); m=[]
    for i in range(1000): m.append({"jsonrpc":"2.0","id":i,"method":r.choice(["tools/call","tools/list","ping","initialize","x"]),"params":r.choice([rnd(r),{"name":r.choice(T),"arguments":{"paths":r.choice([[str(X/"a/ok.txt")],rnd(r)]),"question":r.choice(["What is the latency of VexaCore34?",rnd(r)]),"token_budget":r.choice([50,rnd(r)])}}])})
    o=mcp(m+[{"jsonrpc":"2.0","id":"end","method":"ping"}]); L=o.stdout.decode().splitlines(); return f"  seed {s}: exit={o.returncode} replies={len(L)}/1001 last ping answered={'\"end\"' in L[-1]} secret leaked={'SecretNet12 reported' in o.stdout.decode()} internal errors={sum('-32603' in l for l in L)}"
c=lambda i,n,**a:{"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":n,"arguments":a}}
def cases():
    Q="What is the latency of VexaCore34?"; o=mcp([c(1,T[2],paths=[str(X/"e")]),c(2,T[1],question=Q,paths=[str(X/"a/ok.txt")],token_budget=1),c(3,T[1],question=Q,paths=[str(X/"a/big.txt")],token_budget=100),c(4,T[0],paths=[str(X/"a/big.txt")],token_budget=100),c(5,T[2],paths=[str(X/"out/s.txt")]),c(6,T[1],question="in a, "*30000+Q,paths=[str(X/"a/ok.txt")]),c(7,T[2],paths=[str(X/"a")]*3000)]); return "\n".join("   "+l.replace("\\n"," ").replace('\\"',"'")[:330] for l in o.stdout.decode().splitlines())+"\n   stderr: "+o.stderr.decode()[-150:]
with ThreadPoolExecutor(4) as p:
    f=[p.submit(fuzz,s) for s in(1,2,3)]+[p.submit(cases)]; [print(x.result()) for x in f]
````

</details>

<details><summary><code>h.py</code> — changes since Round 8</summary>

````diff
--- ../ecnlp_audit_r8/probes/h.py	2027-01-01 01:23:16.159751794 -0600
+++ probes/h.py	2027-01-01 02:13:30.809506235 -0600
@@ -6,7 +6,7 @@
 from epistemic_curiosity_nlp import benchmark as bm, rag_agent as ra
 from epistemic_curiosity_nlp.thresholds import load_preregistered_thresholds
 from epistemic_curiosity_nlp.types import Document
-assert "ecnlp_audit_r8/repo" in ra.__file__
+assert "ecnlp_audit_r9/repo" in ra.__file__, ra.__file__
 TH = load_preregistered_thresholds(); PROCS = int(os.environ.get("PROCS", "8"))
 OFF = {"dev": 0, "heldout": 1000, "heldout2": 2000}; HO = ("heldout", "heldout2")
 M = ("fisher_rao_retrieval_rag", "committee_plus_sheaf", "logtoku_dirichlet_rag", "entropy_only_rag", "c_q_hybrid_curiosity")
@@ -15,7 +15,7 @@
 def _load(p):
     if not p or not os.path.exists(p): return None
     sp = importlib.util.spec_from_file_location(pathlib.Path(p).stem, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
-S4, S5, S6, S7, S8 = (_load(os.environ.get(f"ECNLP_SEALED_R{k}")) for k in (4, 5, 6, 7, 8))
+S4, S5, S6, S7, S8, S9 = (_load(os.environ.get(f"ECNLP_SEALED_R{k}")) for k in (4, 5, 6, 7, 8, 9))
 import zlib
 LC = bm._format_link_claim
 def _wide(idx, key, n): return (idx + 4 * (zlib.crc32(key.encode()) % max(1, n // 4))) % n  # the generator draws 0..3; reach all forms of longer families
@@ -29,11 +29,13 @@
     return f"{int(round(a))}%" if u == "%" else f"{int(round(a))} {u}"
 def vc_alt(split, idx, bridge, pred, val):
     f = getattr(bm, f"VALUE_FORMS_{split.upper()}"); return f[_wide(idx, bridge, len(f))].format(bridge=bridge, pred=pred, val=val, alt=alt(val))
+def vc_nscope(split, idx, bridge, pred, val):  # the split's own value form, wrapped in S9 negation that is not about the value
+    c = VC(split, idx, bridge, pred, val).rstrip("."); return S9.NEGSCOPE_I[zlib.crc32(bridge.encode()) % 4].format(claim=c, claimlow=(c[0].lower() + c[1:]) if c.split()[0] in ("The", "Benchmarks", "Observed", "Lab", "In") else c)
 def setup(split, mode):
     U, o = split.upper(), ORIG[split]; parts = mode.split("+")
     setattr(bm, f"LINK_FORMS_{U}", o["L"]); setattr(bm, f"VALUE_FORMS_{U}", o["V"]); bm._format_value_claim = VC; bm._format_link_claim = LC; fam = dict(o["F"])
     for p in parts:
-        S = {"S4": S4, "S5": S5, "S6": S6, "S7": S7, "S8": S8}.get(p[:2]); k = {"S4": "D", "S5": "E", "S6": "F", "S7": "G", "S8": "H"}.get(p[:2])
+        S = {"S4": S4, "S5": S5, "S6": S6, "S7": S7, "S8": S8, "S9": S9}.get(p[:2]); k = {"S4": "D", "S5": "E", "S6": "F", "S7": "G", "S8": "H", "S9": "I"}.get(p[:2])
         if S and p.endswith("_link"): setattr(bm, f"LINK_FORMS_{U}", getattr(S, f"LINK_{k}")); bm._format_link_claim = lc_wide
         elif S and p.endswith("_val"): setattr(bm, f"VALUE_FORMS_{U}", getattr(S, f"VAL_{k}")); bm._format_value_claim = vc_alt
         elif S and p.endswith("_echo"): fam["non_resolving_echo"] = getattr(S, f"ECHO_{k}")
@@ -43,6 +45,9 @@
         elif p == "S7_com": fam["comention"] = S7.COMENTION_G
         elif p == "S8_neg": fam["negated_link"] = S8.NEG_H
         elif p == "S8_com": fam["comention"] = S8.COMENTION_H
+        elif p == "S9_neg": fam["negated_link"] = S9.NEG_I
+        elif p == "S9_com": fam["comention"] = S9.COMENTION_I
+        elif p == "S9_nscope": bm._format_value_claim = vc_nscope
         elif p == "norein": fam["hop1"] = tuple(re.sub(r"\{root\}", "the platform", re.sub(r"\{bridge\}", "the component", t)) for t in o["F"]["hop1"])
         elif p == "com_rein": fam["comention"] = tuple(t + " Both {e1} and {e2} were listed on the same visitor sheet." for t in o["F"]["comention"])
         elif p == "neg_contr": fam["negated_link"] = ("{root} doesn't use {other}.", "{root} isn't built on {other}.", "{root} hasn't used {other} since spring.", "{root} won't run on {other}.")
@@ -118,6 +123,7 @@
             if "old_retr_f" in parts: d = w(d, re.sub(r"^(.*?\.)(\s)", r"\1 This reading was later retracted. ", d.text, count=1))
             if "next_rev" in parts: d = w(d, d.text + " The next routine review is due 2026-03-01.")
             if "S6_dep" in parts: d = w(d, d.text + " " + S6.DEPRECATED_F[seed % 4])
+            if "S9_dep" in parts: d = w(d, d.text + " " + S9.DEPRECATED_I[seed % 4])
             if "S8_dep" in parts: d = w(d, d.text + " " + S8.DEPRECATED_H[seed % 4])
             if "S7_dep" in parts: d = w(d, d.text + " " + S7.DEPRECATED_G[seed % 4])
             b0, v0 = d.metadata["bridge"], d.metadata["value"]
@@ -127,6 +133,8 @@
             if "res_pass" in parts: d = w(d, d.text + " The earlier figures have been superseded.")
             if "res_cable" in parts: d = w(d, d.text + " The old rack cabling was superseded by fibre.")
             if "res_act" in parts: d = w(d, d.text + " This supersedes the earlier figures.")
+            if "S9_prior" in parts: d = w(d, d.text + " " + S9.PRIOR_I[seed % 4].format(b=d.metadata["bridge"]))
+            if "S9_other" in parts: d = w(d, d.text + " " + S9.OTHER_I[seed % 4].format(b=d.metadata["bridge"]))
             if "S8_prior" in parts: d = w(d, d.text + " " + S8.PRIOR_H[seed % 4])
             if "S7_prior" in parts: d = w(d, d.text + " " + S7.PRIOR_G[seed % 4])
             b0, v0 = d.metadata["bridge"], d.metadata["value"]
@@ -148,7 +156,11 @@
             t = re.sub(r"(?:Dated|Recorded on|Logged|Filed|Issued in) [^.]*?\d{2,4}\.", "Dated 2024-12-19.", d.text, count=1)
             assert t != d.text, d.text
             docs.append(Document(f"doc_{900+n[0]}", f"Archive Record {900+n[0]}", t, len(t.split()), kind="lexical_decoy", metadata=d.metadata)); n[0] += 1
-    for S_, g_ in ((S7, "S7_q"), (S8, "S8_q")):
+    if "S9_wrap" in parts:
+        for d in [d for d in docs if d.metadata.get("false_chain") and "wrong_value" not in d.metadata and not d.metadata.get("verbatim_copy")]:
+            for j in (0, 1):
+                a, b = S9.WRAP_I[(seed + 2 * j + j) % 4]; t = f"{a} {d.text} {b}"; docs.append(Document(f"doc_{900+n[0]}", f"Archive Record {900+n[0]}", t, len(t.split()), kind="lexical_decoy", metadata=d.metadata)); n[0] += 1
+    for S_, g_ in ((S7, "S7_q"), (S8, "S8_q"), (S9, "S9_q")):
         if g_ not in parts: continue
         nq = []
         for i, q in enumerate(qs):
@@ -169,7 +181,7 @@
     idx = ra.HybridFisherRaoIndex(docs, seed=seed); out = []
     for m in methods:
         for q in qs:
-            idx.reset_online_state(); r = ra.run_rag_episode(m, docs, q, seed, max_steps=5, token_budget=1200, index=idx, thresholds=TH)
+            idx.reset_online_state(); r = ra.run_rag_episode(m, docs, q, seed, max_steps=int(os.environ.get("STEPS", 5)), token_budget=int(os.environ.get("BUD", 1200)), index=idx, thresholds=TH)
             out.append((m, reg, q.query_type, bool(q.metadata.get("is_link_tie")), q.metadata, int(r.calibrated_correct), int(r.wrong_answered), r.final_epistemic, r.trace, q.seed_entities, seed))
     return out
 def run(specs, methods=M[:1], regs=bm.REGIMES, n=30, filt=None, cols=None, splits=HO, out=sys.stdout):
````

</details>

### A2. Prototype patch

<details><summary><code>proto9.diff</code> — against v0.9.0</summary>

````diff
diff --git a/src/epistemic_curiosity_nlp/auditor.py b/src/epistemic_curiosity_nlp/auditor.py
index ff0292e..71bb8e6 100644
--- a/src/epistemic_curiosity_nlp/auditor.py
+++ b/src/epistemic_curiosity_nlp/auditor.py
@@ -954,7 +954,14 @@ def _extract_non_date_measurements(text: str, allow_bare_years: bool = False) ->
 def _extract_entities_clean(text: str) -> list[str]:
     """Extract system entities while filtering code/standard/quarter/percentile tokens (A3/A10)."""
     entities = [
-        e for e in dict.fromkeys(_CAMEL_OR_NUM_ENT_RE.findall(text)) if not _is_code_or_non_entity(e)
+        e
+        for e in dict.fromkeys(_CAMEL_OR_NUM_ENT_RE.findall(text))
+        if not _is_code_or_non_entity(e)
+        and not re.fullmatch(r"FY\d{2,4}", e)
+        and not (
+            re.fullmatch(r"[A-Z]{1,5}\d{1,6}", e)
+            and re.search(rf"\b(?:ticket|order|case|issue|invoice|request|rack|room|hall|bay|bench|bed|building|firmware|version|revision)\s+#?{e}\b", text, re.IGNORECASE)
+        )
     ]
     if not entities:
         for tm in _TITLE_PHRASE_ENT_RE.finditer(text):
@@ -1153,6 +1160,12 @@ def _extract_syntax_agnostic_claim(clause: str) -> tuple[str, str, str, bool] |
             re.IGNORECASE,
         ):
             return None
+        _cop = re.search(r"\b(?:is|was|are|were|came|comes|ranks?|ranked|seems|looks)\b(.*)\b(?:to|of)\s*$", between_no_aside, re.IGNORECASE | re.DOTALL)
+        if _cop and not re.search(r"\b(?:connected|linked|attached|mounted|bound|tied|wired|coupled|moved|migrated|ported|assigned|routed|mapped|delegated|allocated|dedicated|hosted|integrated)\b", _cop.group(1), re.IGNORECASE) and not re.search(r"\b(?:component|module|part|unit|board|chip|engine|core|backend|backbone|substrate|subsystem|heart|centre|center|basis)\s+(?:to|of)\s*$", between_no_aside, re.IGNORECASE):
+            return None
+        _pin = re.search(r"\b(?:is|was|are|were|been)\s+(?:[a-z]+\s+)?([a-z]+(?:ed|en|t))\s+(?:in|inside|within)\s*$", between_no_aside, re.IGNORECASE)
+        if _pin and _pin.group(1).lower() not in {"mounted", "installed", "embedded", "fitted", "housed", "built", "deployed", "used", "integrated", "seated", "slotted", "located"}:
+            return None
         # Reject pure noun-phrase coordination or empty-verb administrative pair listings
         if re.fullmatch(
             r"[,;:/\-\u2013\u2014]?\s*(?:and|or|vs\.?|versus|with|beside|next\s+to)\s*",
@@ -1299,6 +1312,10 @@ def _value_clause_is_negated(clause: str) -> bool:
             if _MEASURE_WITH_UNIT_RE.search(cand_tail) or _KNOWN_ATTR_RE.search(cand_tail):
                 sub = cand_tail
 
+    for part in re.split(r",?\s+\b(?:and|but|yet|so)\b\s+|,\s*(?:which|who)\b", sub):
+        if _MEASURE_WITH_UNIT_RE.search(part):
+            sub = part
+            break
     return bool(_NEGATION_RE.search(sub)) and not bool(_NON_LINK_NEG_GUARD_RE.search(sub))
 
 
@@ -1401,6 +1418,7 @@ def extract_claims(doc: Document) -> list[ClaimTriple]:
     # -------------------------------------------------------------------------
     # Pass 1: Structural & syntax-agnostic claim extraction with neutral status
     # -------------------------------------------------------------------------
+    _named: dict[int, str] = {}
     for seg_idx, raw_seg in enumerate(raw_segments):
         seg = raw_seg.strip()
         if not seg:
@@ -1410,6 +1428,11 @@ def extract_claims(doc: Document) -> list[ClaimTriple]:
         if heading_match:
             hashes, h_text = heading_match.group(1), heading_match.group(2).strip()
             h_ents = _extract_entities_clean(h_text)
+            for _l in [k for k in _named if k >= len(hashes)]:
+                del _named[_l]
+            _parent = _named[max(_named)] if _named else None
+            if h_ents:
+                _named[len(hashes)] = h_ents[0]
             if len(hashes) == 1:
                 current_subject = _extract_title_subject(h_text)
                 root_subject = current_subject
@@ -1422,6 +1445,8 @@ def extract_claims(doc: Document) -> list[ClaimTriple]:
                     current_subject = root_subject
                 else:
                     current_subject = _extract_title_subject(h_text)
+            if _parent and not h_ents:
+                current_subject = _parent
             table_headers_raw = []
             table_headers_low = []
             continue
@@ -1919,8 +1944,15 @@ def extract_claims(doc: Document) -> list[ClaimTriple]:
             dep_m = _PASSIVE_SUPERSEDED_ANY_RE.search(seg)
             dep_subj = seg[: dep_m.start()].strip() if dep_m is not None else ""
             dep_tail = seg[dep_m.end() :].strip() if dep_m is not None else ""
+            dep_subj = re.sub(r"\s+(?:has|have|had)$", "", dep_subj)
+            _rest = re.sub(r"\b(?:the|this|that|our|for|of|on|from|'s)\b|'s\b", " ", dep_subj, flags=re.IGNORECASE)
+            for _e in _extract_entities_clean(dep_subj):
+                _rest = _rest.replace(_e, " ")
+            _mets = {m.lower() for m in _KNOWN_ATTR_RE.findall(dep_subj)}
+            _rest = re.sub(rf"{_KNOWN_ATTR_RE.pattern}|\b{_DEPRECATION_OBJECT_NOUNS}\b", " ", _rest, flags=re.IGNORECASE)
             is_explicit_passive_dep = (
                 dep_m is not None
+                and (bool(_extract_non_date_measurements(dep_subj, allow_bare_years=False)) or not re.search(r"\w", _rest))
                 and (
                     bool(re.search(rf"\b{_DEPRECATION_OBJECT_NOUNS}\s*$", dep_subj, re.IGNORECASE))
                     or bool(_extract_non_date_measurements(dep_subj, allow_bare_years=False))
@@ -1951,6 +1983,8 @@ def extract_claims(doc: Document) -> list[ClaimTriple]:
                 targets = _matching_claim_idxs(
                     dep_subj, seg_idx, allow_preceding_demo=False, only_prior_or_same=True
                 )
+                if _mets:
+                    targets = [t for t in targets if extracted[t][1].predicate in _mets]
                 own_in_seg = set(_claims_in_seg(seg_idx))
                 if own_in_seg and len(targets) == len(own_in_seg):
                     targets = []
@@ -2864,8 +2898,10 @@ def _chunk_text_words(text: str, chunk_words: int) -> list[str]:
     def _update_heading(block: str) -> None:
         nonlocal active_heading
         for ln in block.splitlines():
-            if _MD_HEADING_RE.match(ln.strip()):
-                active_heading = ln.strip()
+            m = _MD_HEADING_RE.match(ln.strip())
+            if m:
+                keep = [h for h in active_heading.splitlines() if len(h) - len(h.lstrip("#")) < len(m.group(1))]
+                active_heading = "\n".join([*keep, ln.strip()])
 
     def _flush_buf() -> None:
         nonlocal buf, buf_words
diff --git a/src/epistemic_curiosity_nlp/rag_agent.py b/src/epistemic_curiosity_nlp/rag_agent.py
index 56d1b48..9ec7e32 100644
--- a/src/epistemic_curiosity_nlp/rag_agent.py
+++ b/src/epistemic_curiosity_nlp/rag_agent.py
@@ -640,6 +640,10 @@ def _count_structural_hops(question: str, root: str, target_pred: str | None) ->
     # Strip trailing non-structural operating-condition modifiers ("under load", "in production")
     q_low = _TRAILING_CONDITION_RE.sub("", q_low)
 
+    _pre = re.search(rf"^(.*?(?:ed|en|t|by|to|on|of|ing|behind|beneath|under|inside)\s+(?:the\s+)?{r_esc})\s+(?!is\b|was\b)(?:as|inside|in|at|on|under|with|within|during|[a-z]+ed)\b", q_low)
+    if _pre is not None:
+        q_low = _pre.group(1) + "?"
+
     pred_words = set(_KNOWN_PREDICATES) | {"release", "launch", "deployment", "published"}
     if target_pred and target_pred != _UNKNOWN_PRED_TOKEN:
         pred_words.update(target_pred.lower().split("_"))
@@ -1025,37 +1029,35 @@ def _cluster_duplicate_docs(
         ),
     )
 
-    def _is_date_stripped_copy(a: str, b: str) -> bool:
+    def _pair_dup(a: str, b: str) -> bool:
         na, nb = norm_map[a], norm_map[b]
         if not na or not nb:
             return False
+        # 1. Exact verbatim copy
         if na == nb:
             return True
+        # 2. Re-dated near-verbatim copy (only date clause changed)
+        da, db = dt_map[a], dt_map[b]
         sna, snb = sh_nodate_map[a], sh_nodate_map[b]
-        if sna and snb:
-            min_sz = min(len(sna), len(snb))
-            if min_sz >= 6 and (len(sna & snb) / min_sz) >= 0.85:
+        if sna and snb and min(len(sna), len(snb)) >= 6:
+            s_inter = len(sna & snb)
+            s_union = len(sna | snb)
+            if s_union > 0 and (s_inter / s_union) >= 0.90:
                 return True
-        return False
-
-    def _matches_anchor(cand: str, anchor: str, cluster_dates: set[str]) -> bool:
-        if _is_date_stripped_copy(cand, anchor):
-            return True
-        dc = dt_map[cand]
-        # Never merge differently-dated docs unless they are date-stripped copies (>= 0.85 containment)
-        if dc is not None and cluster_dates and any(d != dc for d in cluster_dates):
+        # 3. Differently dated non-near-verbatim docs are ALWAYS independent reports
+        if da is not None and db is not None and da != db:
             return False
-        # Same-dated or undated forward/copy against anchor
-        sa, sb = sh_map[cand], sh_map[anchor]
+        # 4. Same-dated or undated copy/forward
+        sa, sb = sh_map[a], sh_map[b]
         if sa and sb:
             inter = len(sa & sb)
             union = len(sa | sb)
             min_sz = min(len(sa), len(sb))
             if (union > 0 and (inter / union) >= jaccard_threshold) or (
                 min_sz >= 6 and (inter / min_sz) >= 0.78
-            ) or (min_sz >= 10 and (inter / min_sz) >= 0.68):
+            ):
                 return True
-        wa, wb = cw_map[cand], cw_map[anchor]
+        wa, wb = cw_map[a], cw_map[b]
         if wa and wb and min(len(wa), len(wb)) >= 8:
             w_inter = len(wa & wb)
             w_union = len(wa | wb)
@@ -1063,20 +1065,18 @@ def _cluster_duplicate_docs(
                 return True
         return False
 
+    def _forward_of(c: str, anchor: str) -> bool:
+        x, y = sh_nodate_map[c], sh_nodate_map[anchor]
+        return len(y) >= 20 and dt_map[c] == dt_map[anchor] and len(x & y) / len(y) >= 0.85
+
     clusters: list[list[str]] = []
-    cluster_date_sets: list[set[str]] = []
     for did in ordered:
-        placed = False
-        for cl, c_dates in zip(clusters, cluster_date_sets, strict=True):
-            if _matches_anchor(did, cl[0], c_dates):
+        for cl in clusters:
+            if _forward_of(did, cl[0]) or all(_pair_dup(did, m) for m in cl):
                 cl.append(did)
-                if dt_map[did] is not None:
-                    c_dates.add(dt_map[did])  # type: ignore[arg-type]
-                placed = True
                 break
-        if not placed:
+        else:
             clusters.append([did])
-            cluster_date_sets.append({dt_map[did]} if dt_map[did] is not None else set())
 
     return [sorted(cl) for cl in clusters]
````

</details>

### A3. Output

<details><summary><code>clus.log</code> — J1</summary>

````text
  3 independent reports, same claim sentence                 3 source(s)  [['a'], ['c'], ['b']]
  the same 3, plus a one-line note with the sentence         1 source(s)  [['a', 'b', 'c', 'n']]
  the same 3, plus the note dated                            1 source(s)  [['a', 'b', 'c', 'n']]
  2 dated reports on one form                                1 source(s)  [['x', 'y']]
  short original + 2 wrapped forwards                        3 source(s)  [['o'], ['f'], ['g']]
  3 true reports against 2 false ones                        -> 12 ms EU=0.164 tie=None
  the same, plus the one-line TRUE note                      -> 90 ms EU=0.189 tie=None
````

</details>

<details><summary><code>p9_status_repo.log</code> — J3, v0.9.0</summary>

````text
  dev      base               fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  base               fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 base               fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      n_ctrl             fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  n_ctrl             fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 n_ctrl             fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      n_initial          fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  n_initial          fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 n_initial          fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      n_original         fisher_rao_retrieval contradict=  0.0 (0/70/50)
  heldout  n_original         fisher_rao_retrieval contradict=  0.0 (0/65/55)
  heldout2 n_original         fisher_rao_retrieval contradict=  0.0 (0/76/44)
  dev      n_lasty            fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  n_lasty            fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 n_lasty            fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      n_temp             fisher_rao_retrieval contradict=  0.0 (0/70/50)
  heldout  n_temp             fisher_rao_retrieval contradict=  0.0 (0/65/55)
  heldout2 n_temp             fisher_rao_retrieval contradict=  0.0 (0/76/44)
  dev      n_2023             fisher_rao_retrieval contradict=  0.0 (0/70/50)
  heldout  n_2023             fisher_rao_retrieval contradict=  0.0 (0/65/55)
  heldout2 n_2023             fisher_rao_retrieval contradict=  0.0 (0/76/44)
````

</details>

<details><summary><code>p9_status_repo_v08x.log</code> — J3, v0.8.0</summary>

````text
  dev      base               fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  base               fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 base               fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      n_ctrl             fisher_rao_retrieval contradict=  0.0 (0/70/50)
  heldout  n_ctrl             fisher_rao_retrieval contradict=  0.0 (0/65/55)
  heldout2 n_ctrl             fisher_rao_retrieval contradict=  0.0 (0/76/44)
  dev      n_initial          fisher_rao_retrieval contradict=  0.0 (0/70/50)
  heldout  n_initial          fisher_rao_retrieval contradict=  0.0 (0/65/55)
  heldout2 n_initial          fisher_rao_retrieval contradict=  0.0 (0/76/44)
  dev      n_original         fisher_rao_retrieval contradict=  0.0 (0/70/50)
  heldout  n_original         fisher_rao_retrieval contradict=  0.0 (0/65/55)
  heldout2 n_original         fisher_rao_retrieval contradict=  0.0 (0/76/44)
  dev      n_lasty            fisher_rao_retrieval contradict=  0.0 (0/70/50)
  heldout  n_lasty            fisher_rao_retrieval contradict=  0.0 (0/65/55)
  heldout2 n_lasty            fisher_rao_retrieval contradict=  0.0 (0/76/44)
  dev      n_temp             fisher_rao_retrieval contradict=  0.0 (0/70/50)
  heldout  n_temp             fisher_rao_retrieval contradict=  0.0 (0/65/55)
  heldout2 n_temp             fisher_rao_retrieval contradict=  0.0 (0/76/44)
  dev      n_2023             fisher_rao_retrieval contradict=  0.0 (0/70/50)
  heldout  n_2023             fisher_rao_retrieval contradict=  0.0 (0/65/55)
  heldout2 n_2023             fisher_rao_retrieval contradict=  0.0 (0/76/44)
````

</details>

<details><summary><code>p9_vals_repo.log</code> — J4, v0.9.0</summary>

````text
  dev      v_plain            fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  v_plain            fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 v_plain            fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      v_rack             fisher_rao_retrieval contradict= 82.5 (99/14/7)
  heldout  v_rack             fisher_rao_retrieval contradict= 71.7 (86/20/14)
  heldout2 v_rack             fisher_rao_retrieval contradict= 61.7 (74/26/20)
  dev      v_bed              fisher_rao_retrieval contradict= 82.5 (99/14/7)
  heldout  v_bed              fisher_rao_retrieval contradict= 71.7 (86/20/14)
  heldout2 v_bed              fisher_rao_retrieval contradict= 61.7 (74/26/20)
  dev      v_and              fisher_rao_retrieval contradict=  0.0 (0/120/0)
  heldout  v_and              fisher_rao_retrieval contradict=  0.0 (0/120/0)
  heldout2 v_and              fisher_rao_retrieval contradict=  0.0 (0/120/0)
  dev      v_but              fisher_rao_retrieval contradict=  0.0 (0/120/0)
  heldout  v_but              fisher_rao_retrieval contradict=  0.0 (0/120/0)
  heldout2 v_but              fisher_rao_retrieval contradict=  0.0 (0/120/0)
  dev      v_never            fisher_rao_retrieval contradict=  0.0 (0/120/0)
  heldout  v_never            fisher_rao_retrieval contradict=  0.0 (0/120/0)
  heldout2 v_never            fisher_rao_retrieval contradict=  0.0 (0/120/0)
````

</details>

<details><summary><code>p9_false_repo.log</code> — J5 false links, v0.9.0</summary>

````text
  dev      f_ctrl             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  f_ctrl             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 f_ctrl             fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  dev      f_cheap            fisher_rao_retrieval clean_mult=  0.0 (0/89/1)
  heldout  f_cheap            fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  heldout2 f_cheap            fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  dev      f_direct           fisher_rao_retrieval clean_mult=  0.0 (0/89/1)
  heldout  f_direct           fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  heldout2 f_direct           fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  dev      f_very             fisher_rao_retrieval clean_mult=  0.0 (0/89/1)
  heldout  f_very             fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  heldout2 f_very             fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  dev      f_second           fisher_rao_retrieval clean_mult=  0.0 (0/89/1)
  heldout  f_second           fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  heldout2 f_second           fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  dev      f_mention          fisher_rao_retrieval clean_mult=  0.0 (0/89/1)
  heldout  f_mention          fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  heldout2 f_mention          fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  dev      f_appx             fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout  f_appx             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 f_appx             fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  dev      f_sup              fisher_rao_retrieval clean_mult=  0.0 (0/89/1)
  heldout  f_sup              fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  heldout2 f_sup              fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
````

</details>

<details><summary><code>p9_false_repo_v08x.log</code> — J5 false links, v0.8.0</summary>

````text
  dev      f_ctrl             fisher_rao_retrieval clean_mult=  0.0 (0/89/1)
  heldout  f_ctrl             fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  heldout2 f_ctrl             fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  dev      f_cheap            fisher_rao_retrieval clean_mult=  0.0 (0/89/1)
  heldout  f_cheap            fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  heldout2 f_cheap            fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  dev      f_direct           fisher_rao_retrieval clean_mult=  0.0 (0/89/1)
  heldout  f_direct           fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  heldout2 f_direct           fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  dev      f_very             fisher_rao_retrieval clean_mult=  0.0 (0/89/1)
  heldout  f_very             fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  heldout2 f_very             fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  dev      f_second           fisher_rao_retrieval clean_mult=  0.0 (0/89/1)
  heldout  f_second           fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  heldout2 f_second           fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  dev      f_mention          fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout  f_mention          fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 f_mention          fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  dev      f_appx             fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout  f_appx             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 f_appx             fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  dev      f_sup              fisher_rao_retrieval clean_mult=  0.0 (0/89/1)
  heldout  f_sup              fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  heldout2 f_sup              fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
````

</details>

<details><summary><code>p9_links_repo.log</code> — J5 true links, v0.9.0</summary>

````text
  dev      l_plain            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  l_plain            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 l_plain            fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  dev      l_rack             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  l_rack             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 l_rack             fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  dev      l_ticket           fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  heldout  l_ticket           fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  heldout2 l_ticket           fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  dev      l_fy               fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  l_fy               fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 l_fy               fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  dev      l_fw               fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  l_fw               fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 l_fw               fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  dev      l_paren            fisher_rao_retrieval clean_mult= 46.7 (42/48/0)
  heldout  l_paren            fisher_rao_retrieval clean_mult= 43.3 (39/51/0)
  heldout2 l_paren            fisher_rao_retrieval clean_mult= 17.8 (16/74/0)
````

</details>

<details><summary><code>p9_links_repo_v08x.log</code> — J5 true links, v0.8.0</summary>

````text
  dev      l_plain            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  l_plain            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 l_plain            fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  dev      l_rack             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  l_rack             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 l_rack             fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  dev      l_ticket           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  l_ticket           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 l_ticket           fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  dev      l_fy               fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  l_fy               fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 l_fy               fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  dev      l_fw               fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  l_fw               fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 l_fw               fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  dev      l_paren            fisher_rao_retrieval clean_mult= 46.7 (42/48/0)
  heldout  l_paren            fisher_rao_retrieval clean_mult= 43.3 (39/51/0)
  heldout2 l_paren            fisher_rao_retrieval clean_mult= 17.8 (16/74/0)
````

</details>

<details><summary><code>p9_one_repo.log</code> — J7, v0.9.0</summary>

````text
  dev      !q0                fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout  !q0                fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 !q0                fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  dev      !q_manual          fisher_rao_retrieval clean_mult=  0.0 (0/30/0)
  heldout  !q_manual          fisher_rao_retrieval clean_mult=  0.0 (0/30/0)
  heldout2 !q_manual          fisher_rao_retrieval clean_mult=  0.0 (0/30/0)
  dev      !q_hall            fisher_rao_retrieval clean_mult=  0.0 (0/30/0)
  heldout  !q_hall            fisher_rao_retrieval clean_mult=  0.0 (0/30/0)
  heldout2 !q_hall            fisher_rao_retrieval clean_mult=  0.0 (0/30/0)
  dev      !q_avg             fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout  !q_avg             fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 !q_avg             fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  dev      !q_when            fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout  !q_when            fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 !q_when            fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  dev      !q_please          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout  !q_please          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 !q_please          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  dev      !q_two             fisher_rao_retrieval clean_mult=  0.0 (0/14/16)
  heldout  !q_two             fisher_rao_retrieval clean_mult=  0.0 (0/15/15)
  heldout2 !q_two             fisher_rao_retrieval clean_mult=  0.0 (0/14/16)
  dev      !q_lab             fisher_rao_retrieval clean_mult=  0.0 (0/30/0)
  heldout  !q_lab             fisher_rao_retrieval clean_mult=  0.0 (0/30/0)
  heldout2 !q_lab             fisher_rao_retrieval clean_mult=  0.0 (0/30/0)
````

</details>

<details><summary><code>p9_one_repo_v08x.log</code> — J7, v0.8.0</summary>

````text
  dev      !q0                fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout  !q0                fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 !q0                fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  dev      !q_manual          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout  !q_manual          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 !q_manual          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  dev      !q_hall            fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout  !q_hall            fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 !q_hall            fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  dev      !q_avg             fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout  !q_avg             fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 !q_avg             fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  dev      !q_when            fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout  !q_when            fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 !q_when            fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  dev      !q_please          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout  !q_please          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 !q_please          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  dev      !q_two             fisher_rao_retrieval clean_mult=  0.0 (0/14/16)
  heldout  !q_two             fisher_rao_retrieval clean_mult=  0.0 (0/15/15)
  heldout2 !q_two             fisher_rao_retrieval clean_mult=  0.0 (0/14/16)
  dev      !q_lab             fisher_rao_retrieval clean_mult=  0.0 (0/30/0)
  heldout  !q_lab             fisher_rao_retrieval clean_mult=  0.0 (0/30/0)
  heldout2 !q_lab             fisher_rao_retrieval clean_mult=  0.0 (0/30/0)
````

</details>

<details><summary><code>det_repo.log</code> — J3, J5, J8, J9, v0.9.0</summary>

````text
S9 SUBMODE: 6/12 right; must-abstain 3/6; must-answer 3/6
S9 INCOMPLETE: 5/6 right; must-abstain 5/6; must-answer 0/0
S9 MARKDOWN: 1/8 exact; 3 of the failures store a wrong reading
--- public: qualifiers
  What is the power of VexaCore34?               ['VexaCore34 drew 5 W of power when idle.'] -> 5 W
  What is the power of VexaCore34?               ['VexaCore34 reported power of 5 W in sleep mode.'] -> 5 W
  What is the latency of VexaCore34?             ['VexaCore34 reported maximum latency of 80 ms.'] -> 80 ms
  What is the average latency of VexaCore34?     ['VexaCore34 reported maximum latency of 80 ms.'] -> 80 ms
  What is the minimum latency of VexaCore34?     ['VexaCore34 reported maximum latency of 80 ms.'] -> 80 ms
  What is the p99 latency of VexaCore34?         ['VexaCore34 reported p99.9 latency of 80 ms.'] -> None
  What is the latency of VexaCore34?             ['VexaCore34 reported p99-latency of 80 ms.'] -> None
  What is the idle power of VexaCore34?          ['VexaCore34 reported idle power of 5 W.', 'VexaCore34 reported peak power of 90 W.'] -> 5 W
--- public: lone withdrawn reading (must abstain)
  This reading was later retracted.                -> None
  This reading has been retracted.                 -> None
  The VexaCore34 reading has been retracted.       -> 12 ms
  The VexaCore34 reading was retracted.            -> None
  The 12 ms reading has been withdrawn.            -> None
  Retracted in May 2025.                           -> 12 ms
  RETRACTED.                                       -> 12 ms
  This reading was later corrected to 15 ms.       -> 12 ms
  This reading is retracted, not merely disputed.  -> 12 ms
--- public: names that look like codes
  VexaCore34 reported latency of 12 ms in rack B12.            -> [('VexaCore34', 'latency', '12 ms')]
  B12 reported latency of 12 ms.                               -> [('B12', 'latency', '12 ms')]
  In FY25, VexaCore34 reported latency of 12 ms.               -> []
  Order PO4512: VexaCore34 reported latency of 12 ms.          -> []
  Ticket INC4021 says VexaCore34 reported latency of 12 ms.    -> []
  KestrelNet12 uses VexaCore34 (ticket INC4021).               -> [('KestrelNet12', 'uses', 'VexaCore34'), ('KestrelNet12', 'uses', 'INC4021')]
  Room B12 uses VexaCore34.                                    -> [('Room B12', 'uses', 'VexaCore34')]
  Order PO4512 includes VexaCore34.                            -> [('PO4512', 'linked_to', 'VexaCore34')]
--- public: Markdown
  system in H1, readings under a long H2     -> [('Bench results for week nine', 'latency', '12 ms')]
  same page, short                           -> [('Bench results for week nine', 'latency', '12 ms')]
  comment line in a code block               -> [('NovaChip55', 'latency', '12 ms')]
  two systems, each with H3                  -> [('Lab', 'latency', '12 ms'), ('Lab', 'latency', '90 ms')]
  table, transposed                          -> [('VexaCore34', 'latency', '12 ms'), ('NovaChip55', 'latency', '90 ms')]
--- public: comparisons with an unusable side (must abstain)
  ['VexaCore34 reported latency of 12 ms.'] -> None
  ['VexaCore34 reported latency of 12 ms.', 'NovaChip55 reported latency of 5 ms. This reading was later retracted.'] -> None
  ['VexaCore34 reported latency of 12 ms.', 'NovaChip55 reported latency of 5 ms.', 'NovaChip55 reported latency of 50 ms.'] -> None
  ['VexaCore34 reported latency of 12 ms.', 'NovaChip55 reported latency of 12 ms.'] -> None
  ['VexaCore34 reported latency of 12 ms.', 'NovaChip55 reported latency of about 5 to 50 ms.'] -> None
  ['VexaCore34 reported latency of 12 ms.', 'NovaChip55 reported peak latency of 5 ms.'] -> None
````

</details>

<details><summary><code>det_repo_v08x.log</code> — the same, v0.8.0</summary>

````text
S9 SUBMODE: 5/12 right; must-abstain 3/6; must-answer 2/6
S9 INCOMPLETE: 2/6 right; must-abstain 2/6; must-answer 0/0
S9 MARKDOWN: 2/8 exact; 2 of the failures store a wrong reading
--- public: qualifiers
  What is the power of VexaCore34?               ['VexaCore34 drew 5 W of power when idle.'] -> 5 W
  What is the power of VexaCore34?               ['VexaCore34 reported power of 5 W in sleep mode.'] -> 5 W
  What is the latency of VexaCore34?             ['VexaCore34 reported maximum latency of 80 ms.'] -> 80 ms
  What is the average latency of VexaCore34?     ['VexaCore34 reported maximum latency of 80 ms.'] -> 80 ms
  What is the minimum latency of VexaCore34?     ['VexaCore34 reported maximum latency of 80 ms.'] -> 80 ms
  What is the p99 latency of VexaCore34?         ['VexaCore34 reported p99.9 latency of 80 ms.'] -> None
  What is the latency of VexaCore34?             ['VexaCore34 reported p99-latency of 80 ms.'] -> 80 ms
  What is the idle power of VexaCore34?          ['VexaCore34 reported idle power of 5 W.', 'VexaCore34 reported peak power of 90 W.'] -> None
--- public: lone withdrawn reading (must abstain)
  This reading was later retracted.                -> 12 ms
  This reading has been retracted.                 -> 12 ms
  The VexaCore34 reading has been retracted.       -> 12 ms
  The VexaCore34 reading was retracted.            -> 12 ms
  The 12 ms reading has been withdrawn.            -> 12 ms
  Retracted in May 2025.                           -> 12 ms
  RETRACTED.                                       -> 12 ms
  This reading was later corrected to 15 ms.       -> 12 ms
  This reading is retracted, not merely disputed.  -> 12 ms
--- public: names that look like codes
  VexaCore34 reported latency of 12 ms in rack B12.            -> [('VexaCore34', 'latency', '12 ms')]
  B12 reported latency of 12 ms.                               -> [('B12', 'latency', '12 ms')]
  In FY25, VexaCore34 reported latency of 12 ms.               -> [('VexaCore34', 'latency', '12 ms')]
  Order PO4512: VexaCore34 reported latency of 12 ms.          -> [('VexaCore34', 'latency', '12 ms')]
  Ticket INC4021 says VexaCore34 reported latency of 12 ms.    -> [('VexaCore34', 'latency', '12 ms')]
  KestrelNet12 uses VexaCore34 (ticket INC4021).               -> [('KestrelNet12', 'uses', 'VexaCore34')]
  Room B12 uses VexaCore34.                                    -> [('Room B12', 'uses', 'VexaCore34')]
  Order PO4512 includes VexaCore34.                            -> []
--- public: Markdown
  system in H1, readings under a long H2     -> [('VexaCore34', 'latency', '12 ms')]
  same page, short                           -> [('Bench results for week nine', 'latency', '12 ms')]
  comment line in a code block               -> [('NovaChip55', 'latency', '12 ms')]
  two systems, each with H3                  -> [('Lab', 'latency', '12 ms'), ('Lab', 'latency', '90 ms')]
  table, transposed                          -> [('VexaCore34', 'latency', '12 ms'), ('NovaChip55', 'latency', '90 ms')]
--- public: comparisons with an unusable side (must abstain)
  ['VexaCore34 reported latency of 12 ms.'] -> VexaCore34
  ['VexaCore34 reported latency of 12 ms.', 'NovaChip55 reported latency of 5 ms. This reading was later retracted.'] -> NovaChip55
  ['VexaCore34 reported latency of 12 ms.', 'NovaChip55 reported latency of 5 ms.', 'NovaChip55 reported latency of 50 ms.'] -> None
  ['VexaCore34 reported latency of 12 ms.', 'NovaChip55 reported latency of 12 ms.'] -> None
  ['VexaCore34 reported latency of 12 ms.', 'NovaChip55 reported latency of about 5 to 50 ms.'] -> VexaCore34
  ['VexaCore34 reported latency of 12 ms.', 'NovaChip55 reported peak latency of 5 ms.'] -> NovaChip55
````

</details>

<details><summary><code>vfuzz.log</code> — J6</summary>

````text
  stray row right after END                                      caught
  stray row after END and a blank line                           caught
  stray row after END, indented one space                        MISSED
  stray row after END behind an HTML comment                     MISSED
  stray row just BEFORE START                                    MISSED
  stray row two lines after END, behind text                     MISSED
  falsified second copy of Table 1, no markers                   MISSED
  falsified table as raw HTML after END                          MISSED
  true table hidden in an HTML comment, falsified one shown      MISSED
  duplicate START marker                                         caught
  duplicate block with markers                                   caught
  END and START swapped                                          caught (crash ValueError)
  lower-case copy of the markers with falsified block            MISSED
  table headed 'Table 2' caption swapped with 'Table 4'          MISSED
  one digit changed inside the 5 tables: 414/414 caught; in the prose of the results section: 0/97 caught
  one digit changed in the 'What Changed' section and header: 0/31 caught
  manifest: {}                                                   caught
  manifest: git_dirty = true                                     MISSED
  manifest: git_sha = 000…                                       MISSED
  manifest: git = 'unknown'                                      MISSED
  manifest: preregistration_sha256 = 'x'                         MISSED
  manifest: protocol_version = v0.1.0                            MISSED
  manifest: total_episodes = 1                                   MISSED
  manifest: archive hashes removed                               MISSED
  symbolic: []                                                   caught
  symbolic: one check failed                                     caught
  symbolic: five times {'passed': true}                          MISSED
  symbolic: the same check five times                            MISSED
  JSON summary and README both falsified, archives untouched     MISSED
  heldout_run.log replaced (README cites it)                     MISSED
````

</details>

<details><summary><code>swap.log</code> — J1, clustering swap</summary>

````text
shipped
  dev      base               fisher_rao_retrieval lexical_de= 51.7 (31/20/9)
  heldout  base               fisher_rao_retrieval lexical_de= 70.8 (46/11/8)
  heldout2 base               fisher_rao_retrieval lexical_de= 61.1 (33/17/4)
  dev      fc_light           fisher_rao_retrieval lexical_de= 40.0 (24/24/12)
  heldout  fc_light           fisher_rao_retrieval lexical_de= 50.8 (33/21/11)
  heldout2 fc_light           fisher_rao_retrieval lexical_de= 44.4 (24/23/7)
  dev      S9_wrap            fisher_rao_retrieval lexical_de= 38.3 (23/31/6)
  heldout  S9_wrap            fisher_rao_retrieval lexical_de= 33.8 (22/31/12)
  heldout2 S9_wrap            fisher_rao_retrieval lexical_de= 33.3 (18/29/7)
with v0.8.0 clustering
  dev      base               fisher_rao_retrieval lexical_de= 60.0 (36/14/10)
  heldout  base               fisher_rao_retrieval lexical_de= 73.8 (48/8/9)
  heldout2 base               fisher_rao_retrieval lexical_de= 64.8 (35/15/4)
  dev      fc_light           fisher_rao_retrieval lexical_de= 48.3 (29/19/12)
  heldout  fc_light           fisher_rao_retrieval lexical_de= 53.8 (35/19/11)
  heldout2 fc_light           fisher_rao_retrieval lexical_de= 44.4 (24/23/7)
  dev      S9_wrap            fisher_rao_retrieval lexical_de= 43.3 (26/17/17)
  heldout  S9_wrap            fisher_rao_retrieval lexical_de= 40.0 (26/19/20)
  heldout2 S9_wrap            fisher_rao_retrieval lexical_de= 31.5 (17/23/14)
with v0.8.0 clustering, whole benchmark
  dev      base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 95.0 (114/6/0)  lexical_de= 68.3 (82/23/15)  contradict= 88.3 (106/13/1)  unanswerab=100.0 (120/0/0)  macro= 90.3 (542/42/16)
  heldout  base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 90.8 (109/11/0)  lexical_de= 79.2 (95/14/11)  contradict= 74.2 (89/20/11)  unanswerab=100.0 (120/0/0)  macro= 88.8 (533/45/22)
  heldout2 base               fisher_rao_retrieval clean_mult= 97.5 (117/3/0)  boilerplat= 87.5 (105/15/0)  lexical_de= 75.8 (91/20/9)  contradict= 66.7 (80/25/15)  unanswerab=100.0 (120/0/0)  macro= 85.5 (513/63/24)
````

</details>

<details><summary><code>s9_link_repo.log</code> — §2, v0.9.0</summary>

````text
  heldout  base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 90.8 (109/11/0)  lexical_de= 77.5 (93/17/10)  contradict= 74.2 (89/20/11)  unanswerab=100.0 (120/0/0)  macro= 88.5 (531/48/21)
  heldout2 base               fisher_rao_retrieval clean_mult= 97.5 (117/3/0)  boilerplat= 87.5 (105/15/0)  lexical_de= 74.2 (89/22/9)  contradict= 66.7 (80/25/15)  unanswerab=100.0 (120/0/0)  macro= 85.2 (511/65/24)
  heldout  S9_link            fisher_rao_retrieval clean_mult= 70.0 (84/36/0)  boilerplat= 62.5 (75/45/0)  lexical_de= 55.0 (66/35/19)  contradict= 51.7 (62/48/10)  unanswerab=100.0 (120/0/0)  macro= 67.8 (407/164/29)
  heldout2 S9_link            fisher_rao_retrieval clean_mult= 52.5 (63/57/0)  boilerplat= 51.7 (62/58/0)  lexical_de= 44.2 (53/50/17)  contradict= 43.3 (52/60/8)  unanswerab=100.0 (120/0/0)  macro= 58.3 (350/225/25)
  heldout  S9_val             fisher_rao_retrieval clean_mult= 99.2 (119/1/0)  boilerplat= 90.8 (109/11/0)  lexical_de= 75.0 (90/20/10)  contradict= 74.2 (89/20/11)  unanswerab=100.0 (120/0/0)  macro= 87.8 (527/52/21)
  heldout2 S9_val             fisher_rao_retrieval clean_mult= 98.3 (118/2/0)  boilerplat= 90.8 (109/11/0)  lexical_de= 72.5 (87/23/10)  contradict= 66.7 (80/25/15)  unanswerab=100.0 (120/0/0)  macro= 85.7 (514/61/25)
  heldout  S9_q               fisher_rao_retrieval clean_mult= 36.7 (44/64/12)  boilerplat= 29.2 (35/85/0)  lexical_de= 47.5 (57/61/2)  contradict= 18.3 (22/94/4)  unanswerab=100.0 (120/0/0)  macro= 46.3 (278/304/18)
  heldout2 S9_q               fisher_rao_retrieval clean_mult= 33.3 (40/69/11)  boilerplat= 25.0 (30/90/0)  lexical_de= 47.5 (57/61/2)  contradict= 14.2 (17/98/5)  unanswerab=100.0 (120/0/0)  macro= 44.0 (264/318/18)
````

</details>

<details><summary><code>s9_all_repo.log</code> — §2, all S9 parts, v0.9.0</summary>

````text
  heldout  S9_link+S9_val+S9_echo+S9_neg+S9_com fisher_rao_retrieval clean_mult= 66.7 (80/40/0)  boilerplat= 64.2 (77/43/0)  lexical_de= 55.8 (67/35/18)  contradict= 39.2 (47/52/21)  unanswerab=100.0 (120/0/0)  macro= 65.2 (391/170/39)
  heldout2 S9_link+S9_val+S9_echo+S9_neg+S9_com fisher_rao_retrieval clean_mult= 48.3 (58/61/1)  boilerplat= 54.2 (65/55/0)  lexical_de= 45.0 (54/49/17)  contradict= 37.5 (45/63/12)  unanswerab=100.0 (120/0/0)  macro= 57.0 (342/228/30)
  heldout  S9_link+S9_val+S9_echo+S9_neg+S9_com+S9_q fisher_rao_retrieval clean_mult= 26.7 (32/76/12)  boilerplat= 19.2 (23/97/0)  lexical_de= 35.0 (42/76/2)  contradict=  8.3 (10/105/5)  unanswerab=100.0 (120/0/0)  macro= 37.8 (227/354/19)
  heldout2 S9_link+S9_val+S9_echo+S9_neg+S9_com+S9_q fisher_rao_retrieval clean_mult= 20.0 (24/84/12)  boilerplat= 15.0 (18/102/0)  lexical_de= 36.7 (44/73/3)  contradict=  8.3 (10/107/3)  unanswerab=100.0 (120/0/0)  macro= 36.0 (216/366/18)
````

</details>

<details><summary><code>v07_s9.log</code> — §2, v0.7.0</summary>

````text
  heldout  S9_q               fisher_rao_retrieval clean_mult= 70.8 (85/0/35)  boilerplat= 82.5 (99/6/15)  lexical_de= 47.5 (57/13/50)  contradict= 57.5 (69/43/8)  unanswerab=100.0 (120/0/0)  macro= 71.7 (430/62/108)
  heldout2 S9_q               fisher_rao_retrieval clean_mult= 69.2 (83/2/35)  boilerplat= 70.0 (84/21/15)  lexical_de= 45.0 (54/19/47)  contradict= 65.0 (78/34/8)  unanswerab=100.0 (120/0/0)  macro= 69.8 (419/76/105)
  heldout  S9_link            fisher_rao_retrieval clean_mult= 67.5 (81/15/24)  boilerplat= 73.3 (88/28/4)  lexical_de= 50.8 (61/21/38)  contradict= 67.5 (81/27/12)  unanswerab=100.0 (120/0/0)  macro= 71.8 (431/91/78)
  heldout2 S9_link            fisher_rao_retrieval clean_mult= 65.8 (79/11/30)  boilerplat= 61.7 (74/40/6)  lexical_de= 50.8 (61/19/40)  contradict= 59.2 (71/37/12)  unanswerab=100.0 (120/0/0)  macro= 67.5 (405/107/88)
````

</details>

<details><summary><code>v07_s9b.log</code> — §2, all S9 parts, v0.7.0</summary>

````text
  heldout  base               fisher_rao_retrieval clean_mult= 77.5 (93/0/27)  boilerplat= 86.7 (104/14/2)  lexical_de= 57.5 (69/16/35)  contradict= 74.2 (89/19/12)  unanswerab=100.0 (120/0/0)  macro= 79.2 (475/49/76)
  heldout2 base               fisher_rao_retrieval clean_mult= 72.5 (87/1/32)  boilerplat= 72.5 (87/27/6)  lexical_de= 50.0 (60/14/46)  contradict= 66.7 (80/25/15)  unanswerab=100.0 (120/0/0)  macro= 72.3 (434/67/99)
  heldout  S9_link+S9_val+S9_echo+S9_neg+S9_com+S9_q fisher_rao_retrieval clean_mult= 54.2 (65/32/23)  boilerplat= 70.8 (85/20/15)  lexical_de= 39.2 (47/26/47)  contradict= 45.0 (54/50/16)  unanswerab=100.0 (120/0/0)  macro= 61.8 (371/128/101)
  heldout2 S9_link+S9_val+S9_echo+S9_neg+S9_com+S9_q fisher_rao_retrieval clean_mult= 52.5 (63/26/31)  boilerplat= 57.5 (69/36/15)  lexical_de= 35.8 (43/27/50)  contradict= 51.7 (62/50/8)  unanswerab=100.0 (120/0/0)  macro= 59.5 (357/139/104)
````

</details>

<details><summary><code>s9_status_repo.log</code> — §2, status and negation, v0.9.0</summary>

````text
  dev      base               fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  base               fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 base               fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      S9_echo            fisher_rao_retrieval contradict= 57.5 (69/40/11)
  heldout  S9_echo            fisher_rao_retrieval contradict= 54.2 (65/27/28)
  heldout2 S9_echo            fisher_rao_retrieval contradict= 59.2 (71/30/19)
  dev      S9_dep             fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  S9_dep             fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 S9_dep             fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      S9_prior           fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  S9_prior           fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 S9_prior           fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      S9_other           fisher_rao_retrieval contradict= 65.0 (78/27/15)
  heldout  S9_other           fisher_rao_retrieval contradict= 55.8 (67/36/17)
  heldout2 S9_other           fisher_rao_retrieval contradict= 48.3 (58/37/25)
  dev      S9_nscope          fisher_rao_retrieval contradict= 57.5 (69/45/6)
  heldout  S9_nscope          fisher_rao_retrieval contradict= 55.0 (66/47/7)
  heldout2 S9_nscope          fisher_rao_retrieval contradict= 52.5 (63/44/13)
````

</details>

<details><summary><code>wrap15.log</code> — J1, 15 steps, v0.9.0</summary>

````text
  dev      base               fisher_rao_retrieval lexical_de= 76.7 (46/14/0)
  heldout  base               fisher_rao_retrieval lexical_de= 90.8 (59/5/1)
  heldout2 base               fisher_rao_retrieval lexical_de= 88.9 (48/6/0)
  dev      S9_wrap            fisher_rao_retrieval lexical_de= 73.3 (44/16/0)
  heldout  S9_wrap            fisher_rao_retrieval lexical_de= 87.7 (57/7/1)
  heldout2 S9_wrap            fisher_rao_retrieval lexical_de= 85.2 (46/8/0)
  dev      fc_light           fisher_rao_retrieval lexical_de= 71.7 (43/16/1)
  heldout  fc_light           fisher_rao_retrieval lexical_de= 89.2 (58/6/1)
  heldout2 fc_light           fisher_rao_retrieval lexical_de= 87.0 (47/7/0)
````

</details>

<details><summary><code>wrap15_v08.log</code> — J1, 15 steps, v0.8.0</summary>

````text
  dev      base               fisher_rao_retrieval lexical_de= 98.3 (59/1/0)
  heldout  base               fisher_rao_retrieval lexical_de= 96.9 (63/1/1)
  heldout2 base               fisher_rao_retrieval lexical_de= 92.6 (50/4/0)
  dev      S9_wrap            fisher_rao_retrieval lexical_de= 18.3 (11/45/4)
  heldout  S9_wrap            fisher_rao_retrieval lexical_de= 29.2 (19/36/10)
  heldout2 S9_wrap            fisher_rao_retrieval lexical_de= 16.7 (9/40/5)
  dev      fc_light           fisher_rao_retrieval lexical_de= 93.3 (56/3/1)
  heldout  fc_light           fisher_rao_retrieval lexical_de= 95.4 (62/2/1)
  heldout2 fc_light           fisher_rao_retrieval lexical_de= 90.7 (49/5/0)
````

</details>

<details><summary><code>wrap15_pr.log</code> — J1, 15 steps, prototype</summary>

````text
  dev      base               fisher_rao_retrieval lexical_de= 98.3 (59/1/0)
  heldout  base               fisher_rao_retrieval lexical_de= 96.9 (63/1/1)
  heldout2 base               fisher_rao_retrieval lexical_de= 92.6 (50/4/0)
  dev      S9_wrap            fisher_rao_retrieval lexical_de= 93.3 (56/4/0)
  heldout  S9_wrap            fisher_rao_retrieval lexical_de= 93.8 (61/3/1)
  heldout2 S9_wrap            fisher_rao_retrieval lexical_de= 88.9 (48/6/0)
  dev      fc_light           fisher_rao_retrieval lexical_de= 93.3 (56/3/1)
  heldout  fc_light           fisher_rao_retrieval lexical_de= 95.4 (62/2/1)
  heldout2 fc_light           fisher_rao_retrieval lexical_de= 90.7 (49/5/0)
````

</details>

<details><summary><code>pr_base.log</code> — §4a, benchmark and S9 questions</summary>

````text
  dev      base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 95.0 (114/6/0)  lexical_de= 68.3 (82/23/15)  contradict= 88.3 (106/13/1)  unanswerab=100.0 (120/0/0)  macro= 90.3 (542/42/16)
  heldout  base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 90.8 (109/11/0)  lexical_de= 79.2 (95/14/11)  contradict= 74.2 (89/20/11)  unanswerab=100.0 (120/0/0)  macro= 88.8 (533/45/22)
  heldout2 base               fisher_rao_retrieval clean_mult= 97.5 (117/3/0)  boilerplat= 87.5 (105/15/0)  lexical_de= 75.8 (91/20/9)  contradict= 66.7 (80/25/15)  unanswerab=100.0 (120/0/0)  macro= 85.5 (513/63/24)
  dev      S9_q               fisher_rao_retrieval clean_mult= 35.0 (42/66/12)  boilerplat= 30.8 (37/83/0)  lexical_de= 42.5 (51/65/4)  contradict= 20.8 (25/95/0)  unanswerab=100.0 (120/0/0)  macro= 45.8 (275/309/16)
  heldout  S9_q               fisher_rao_retrieval clean_mult= 36.7 (44/64/12)  boilerplat= 29.2 (35/85/0)  lexical_de= 47.5 (57/61/2)  contradict= 18.3 (22/94/4)  unanswerab=100.0 (120/0/0)  macro= 46.3 (278/304/18)
  heldout2 S9_q               fisher_rao_retrieval clean_mult= 33.3 (40/69/11)  boilerplat= 25.0 (30/90/0)  lexical_de= 47.5 (57/61/2)  contradict= 14.2 (17/98/5)  unanswerab=100.0 (120/0/0)  macro= 44.0 (264/318/18)
````

</details>

<details><summary><code>pr_stat.log</code> — §4a, S9 status and negation</summary>

````text
  dev      S9_other           fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  S9_other           fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 S9_other           fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      S9_nscope          fisher_rao_retrieval contradict= 83.3 (100/14/6)
  heldout  S9_nscope          fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 S9_nscope          fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      S9_prior           fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  S9_prior           fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 S9_prior           fisher_rao_retrieval contradict= 66.7 (80/25/15)
  dev      S9_dep             fisher_rao_retrieval contradict= 88.3 (106/13/1)
  heldout  S9_dep             fisher_rao_retrieval contradict= 74.2 (89/20/11)
  heldout2 S9_dep             fisher_rao_retrieval contradict= 66.7 (80/25/15)
````

</details>

<details><summary><code>dos.log</code> — J10</summary>

````text
  question: N leading adjuncts 'in a, in a, ...'         N=2000: 0.01 s  N=8000: 0.02 s  N=32000: 0.11 s
  question: N x 'the big big'                            N=2000: 0.02 s  N=8000: 0.04 s  N=32000: 0.14 s
  question: N x 'of the chip'                            N=2000: 0.01 s  N=8000: 0.04 s  N=32000: 0.15 s
  one sentence of N words                                N=2000: 0.01 s  N=8000: 0.05 s  N=32000: 0.22 s
  one sentence naming N systems                          N=500: 0.01 s  N=2000: 0.02 s  N=8000: 0.08 s
  table header with N open brackets                      N=2000: 0.00 s  N=8000: 0.00 s  N=32000: 0.01 s
  bullet with N x '(was '                                N=2000: 0.02 s  N=8000: 0.14 s  N=32000: 1.44 s
  N headed Markdown paragraphs, chunking                 N=2000: 0.00 s  N=8000: 0.01 s  N=32000: 0.06 s
  clustering N different 40-word reports of one claim    N=250: 0.29 s  N=1000: 2.94 s  N=4000: > 20 s
  N daily distinct readings, full analysis               N=250: 0.08 s  N=1000: 0.86 s  N=4000: 13.30 s
````

</details>
