# Adversarial Audit — Round 7 (`epistemic-curiosity-nlp` v0.7.0)

**Audited commits:** `d298e1d` (generator) → `1232958` (code + pre-registration) → `35f6833` (HEAD: results, diagrams, docs).
**Date:** 2027-01-01
**Auditor:** Claude (same series as [`recommendations.md`](recommendations.md) to [`recommendations6.md`](recommendations6.md))

**Method**
- The code, tests, generator logic and docs were read. Both benchmark stages, the perturbation script and the test suite were rerun from clean clones in `/tmp`.
- New probes ran in-process with the frozen thresholds, on 30 seeds per split. Nothing was written to the repo except this file.
- To separate code effects from generator effects, the v0.6.0 agent was also run on v0.7.0's generator, and the v0.7.0 agent on v0.6.0's generator.
- Six fixes were prototyped before being recommended (§5a). Their costs are listed too.

**Notation**
- Cells are `accuracy % (correct / abstained and not correct / wrong)`.
- Two numbers separated by a slash are held-out (HO) / held-out 2 (HO2).
- Unless stated otherwise, the policy is `fisher_rao_retrieval_rag`.
- "EU" is epistemic uncertainty. The agent abstains when EU exceeds a threshold tuned on dev, called "the gate" here.

**Disclosure.** F1 is partly this auditor's fault. Round 6 suggested crediting a passive cue when its subject is "this", "that" or "it", and named only one gap. v0.7.0 implemented a looser version of that rule, and it breaks on ordinary sentences.

---

## 1. Scorecard

| Area | Verdict |
|---|---|
| Provenance and reproducibility | ✅ **Clean.** All archives and the probe JSON are byte-identical on rerun |
| Held-out data kept out of tests | ✅ Confirmed by tracing |
| Overall progress | ✅ **Real.** On the same harder generator, v0.6.0 scores 70.0 / 69.8 and v0.7.0 scores 83.7 / 79.7 |
| MCP path sandbox | ✅ No bypass found |
| Units, negation scope, own-value confusion, shared templates | ✅ Fixed for the published probes and for most new ones |
| Supersession and retraction (Z1) | ❌ **Not closed.** One ordinary sentence in the new report takes accuracy to **0.0%** on all three splits |
| Question wording | ❌ **Never tested.** All splits share the same five question templates. Paraphrased questions double the wrong answers |
| Links | ❌ Any sentence naming two systems still creates a link. Several cases are worse than in v0.6.0 |
| Transfer to unseen wording | ⚠️ Holds on S4, S5 and S6. **Fails on the new S7:** 65.2 / 63.5 with new link wording, 60.7 / 59.2 combined |
| Ties and corroboration (Z3) | ⚠️ Ties that are read abstain. But given enough steps, the gate blocks about two thirds of the *correct* corroborated answers |
| Main scientific claims | ❌ The EU gate can be replaced by a rule with no loss. Fisher–Rao variance has no effect on RAG answers and almost none on the auditor |
| `verify_readme_tables.py` (Z12) | ❌ Misses 289 of 884 falsified numbers. Table 1b isn't checked at all |
| MCP robustness | ⚠️ One malformed message still stops the server (three ways) |

### 1a. Provenance and integrity

| Check | Result |
|---|---|
| Commit separation | `d298e1d`: `benchmark.py` and `recommendations6.md`. `1232958`: code, tests, pre-registration, dev tuning archive, scripts. `35f6833`: docs, diagrams and results only |
| Order | Pre-registration 06:06:55Z → run start 06:19:27Z → run end 06:22:05Z → results commit 06:23:52Z |
| `preregistration.json` SHA-256 | `addd8b91…1528`, equal to the manifest. Regenerated, it differs only in `created_utc` |
| `manifest.json` | `git_sha = 1232958…`, `git_dirty = false` |
| Archives | `runs_dev`, `runs_dev_tuning`, `runs_heldout`, `runs_heldout2` and `perturbation_probes.json` are byte-identical. `symbolic_verification.json` is identical. The other JSON files differ only in time fields |
| `pytest` / `ruff check` / `symbolic_verify` | 74 of 74 passed / clean / 5 of 5 |
| Held-out use in tests | None. Only dev seeds reached the agent, extractor or explorer. (One test failed in the traced run only, because it reads the source of a function the tracer had wrapped.) |
| README numbers against the JSON | The verifier passes. Table 1b, which it skips, was recomputed from the archives and matches. So do Table 2's attribution counts |

**Undisclosed but harmless.** The local reflog shows that the pre-registration commit was amended twice (`79fbcf4` → `49d58d1` → `1232958`). The changes touch only the manifest version string, the S6 hash and JSON keys in the table verifier. No policy, threshold or test changed. The fixes suggest that Stage 2 or its outputs had been exercised before the final amend; that is an inference. A sentence in the docs would settle it.

### 1b. Round-6 items re-checked

| R6 | Claimed in v0.7.0 | Status | Evidence |
|---|---|---|---|
| **Y1 / Z1** supersession | Claim-scoped | ❌ **Open** | Published sentences fixed: 0.0 → 69.2 / 64.2, equal to base. Four new ordinary sentences: **0.0 / 0.0**. Flags are still document-wide (F1) |
| **Y2 / Z2** copies | Order-invariant, per claim | ⚠️ **Mostly fixed** | Shared template, dated: 100 / 100. With all documents read, shuffling IDs changed 0 of 1,200 beliefs. Re-dated copies and undated bridges break the source count (F8) |
| **Y3 / Z3** ties | Abstain by rule | ⚠️ **Partly** | The rule works once both links are read. In 5 steps that rarely happens: 46.7 / 18.8 (F5) |
| **Y4 / Z4** one answer key | Exact parity | ✅ for 11 of 12 policies | Post-hoc and stored accuracy agree exactly, except `iterative_bm25_naive` (+0.33 to +1.00 pp), which still answers flagged ties (F9) |
| **Y5 / Z9** negation scope, veto | Fixed | ✅ | Unrelated negated clause 98.9 / 98.9. Single-document veto 98.9 / 97.8. Two negated links 95.6 / 88.9 |
| **Y6 / Z5** sandbox | Fixed | ✅ for paths, ⚠️ for robustness | Symlinks, `../`, sibling prefixes and `results_path` are refused. Three one-message crashes remain (F7) |
| **Y7 / Z6** unknown metrics | Abstain | ⚠️ **Only for questions starting with what, who, when, where or how** | "Tell me the purchase cost…": 60 of 60 wrong on each split (F2) |
| **Y8 / Z7** units | Fixed | ✅ | 100 / 100 |
| **Y9 / Z8** own values | Fixed | ✅ in the generator | Root 98.9 / 96.7, middle 97.8 / 98.9. The depth choice depends on the word "underlying" (F2) |
| **Y10 / Z9, Z10** links | Planted label removed | ⚠️ | Label gone, "uses the X module" 100 / 98.9. Co-mentions and shared components are worse (F3) |
| **Y11 / Z7** numbers | Fixed | ⚠️ | Signs, exponents, µs, Mb/s and ranges work. "Less than", "up to", "should reach" are stored as readings (F10) |
| **Y12 / Z12** docs, verifier | Every cell checked | ❌ | 289 of 884 falsified numbers pass (F6) |
| **Y13 / Z11** ingestion | Robust | ⚠️ | Bad JSON, long lists and wrapped prose work. Headings, wrapped bullets, real tables and UTF-16 don't (F11) |

### 1c. New findings

| ID | Severity | Finding |
|---|---|---|
| **F1** | **Critical** | "This rack was previously withdrawn" or "This value has *not* been retracted" in the new report makes the old value win |
| **F2** | **High** | The question parser fits the generator's five templates, and no split tests anything else |
| **F3** | **High** | Any co-mention is an undirected link. Another system's value is returned or the right answer is lost |
| **F4** | **High** | New link wording (S7) costs 16–19 points on both held-out splits. The failing form also scores 0.0 on dev |
| **F5** | **High** | More evidence lowers accuracy on corroborated chains, because the gate blocks correct answers |
| **F6** | **High** | Two headline explanations are not supported by ablation, and the table verifier doesn't verify |
| **F7** | Medium | One malformed MCP message stops the server. Two settings fail silently |
| **F8** | Medium | Source counting: a re-dated copy counts twice, and an undated copy merges two independent reports |
| **F9** | Medium | Contested links are ignored in comparisons, and ungated policies answer flagged ties |
| **F10** | Medium | Bounds and expectations are stored as readings, while common true readings are dropped |
| **F11** | Medium | Ordinary Markdown structure is still lost |
| **F12** | Medium | The "H¹ obstruction" doesn't detect two-value contradictions. Consistent negated claims are flagged |
| **F13** | Low | Inaccurate statements in the docs, and cubic memory use in the auditor |

---

## 2. Executive summary

**v0.7.0 is a better agent than v0.6.0, but it is less general than its documents say.**

1. **The published probe sentences are fixed. Their neighbours aren't.** This is the same pattern as in every earlier round. Z1's published sentences now score the same as the base. "This rack was previously withdrawn from service." scores 0.0% on dev, HO and HO2.

2. **Question wording is the largest blind spot.** All three splits use the same five question templates, so no result in the README says anything about paraphrased questions. With paraphrases, wrong answers rise from 53 / 61 to 113 / 115 of 600. On `clean_multihop`, the showcase regime, accuracy falls from 100 to 69.2 / 68.3, and every loss is a confident wrong answer.

3. **The explanation for the results needs to change.**
   - A plain rule, "answer only if a linked value was reached and there is no unresolved conflict or tie", matches the tuned EU gate at 5 steps. At 8 steps it beats the gate by 3.9–4.2 points.
   - Refusing to answer from systems the question never reached lifts the *entropy*-gated policy from 74.8 / 71.0 to 84.3 / 80.2. That is above the EU-gated result. The +8.5 pp "EU advantage" therefore comes from one missing rule.
   - Removing all Fisher–Rao variance updates changes 0 of 1,200 RAG episodes.

4. **Much of the damage has small fixes.** Five prototypes together fix F1's tested sentences and large parts of F2 and F3. The published `fisher_rao` scores don't change, and all 74 tests still pass. They don't solve paraphrased questions, and make that case about 4 points worse (§5a).

---

## 3. Findings

### F1 — Retraction and supersession are still attached to the wrong thing (CRITICAL)

**Code:** `auditor.py:55` (`_SELF_DEPRECATED_RE`), `:44` (`_ACTIVE_SUPERSESSION_RE`), `:993–1091` (document-wide flags).

One sentence is added to the **new** (correct) report. Regime: `contradiction_audit`, n = 120 per split.

| Sentence added to the new report | Dev | HO | HO2 |
|---|---|---|---|
| *(none)* | 89.2 (107/13/0) | 69.2 (83/23/14) | 64.2 (77/26/17) |
| "This rack was previously withdrawn from service." | **0.0** (0/78/42) | **0.0** (0/70/50) | **0.0** (0/57/63) |
| "It is a pity that the old test rig was withdrawn." | **0.0** | **0.0** | **0.0** |
| "This value has not been retracted." | **0.0** | **0.0** | **0.0** |
| "This reading was never superseded." | **0.0** | **0.0** | **0.0** |

On the same generator, v0.6.0 scores 50.0 / 50.0 on the first sentence and 50.8 / 50.0 on the third. Those two are regressions.

**Causes**
- After "this", "that" or "it", the pattern accepts up to 48 arbitrary characters. The subject can be a rack, a rig or a policy.
- Negation is never checked, in either pattern.
- `doc_is_deprecated`, `doc_has_supersession`, `doc_is_copy_echo` and `text_has_auth_header` are computed with `any(…)` over the whole document and applied to every claim in it. This is exactly what Z1 and "Lesson 1" say was removed.

**Few-document checks**

| Situation | Answer | EU |
|---|---|---|
| Two systems on one page, one note retracting the second system's figure, question about the first | Stale 90 ms | 0.212 |
| Erratum header about another system on the same page | Wrong 90 ms | 0.166 |
| Old report: "No sheet supersedes this one." | Old report wins | 0.223 |
| Old report: "Version 2 supersedes this page." | Old report wins | 0.227 |
| Old report: "The 90 ms reading was retracted.", and it has the newer date | Retracted 90 ms | 0.232 |

**What is safe.** Without a newer date, cues on the *old* report that don't start with a demonstrative are ignored. The agent then abstains, which is incomplete but not wrong. Hypotheticals such as "If this figure is ever retracted…" are also safe.

### F2 — The question parser is fitted to five templates (HIGH)

**Code:** `rag_agent.py:410–508`; templates at `benchmark.py:977, 1059, 1230, 1340, 1446, 1539`.

The generator asks every question with one of five templates (two of the six code sites use the same one), and they are **identical on dev, HO and HO2**. Claims, links and values have held-out wordings. Questions never had one.

**Paraphrased questions** (S7, wording withheld):

| | Dev | HO | HO2 |
|---|---|---|---|
| Macro, published questions | 85.8 | 83.7 (502/45/53) | 79.7 (478/61/61) |
| **Macro, S7 questions** | **77.3** (464/46/90) | **70.7** (424/63/113) | **69.2** (415/70/115) |
| `clean_multihop`, S7 questions | 72.5 (87/0/33) | 69.2 (83/0/37) | 68.3 (82/0/38) |

By question type on `clean_multihop` (30 each, HO / HO2, correct):

| Type | Published | S7 |
|---|---|---|
| Comparison | 30 / 30 | **15 / 15** |
| Two links down | 30 / 30 | **17 / 13** |
| One link down | 30 / 30 | 21 / 25 |
| Year | 30 / 30 | 30 / 29 |

All of these errors are confident wrong answers, and dev fails as well. `committee_plus_sheaf` and `logtoku` behave the same (68.2–70.0 macro).

**Public examples of the same defect**

| Change to the question | Result |
|---|---|
| "subsystem used by" → "subsystem underlying" | Macro 81.7 / 78.0. Clean 95.8 / 91.7, all losses wrong |
| "used by" → "powering" | No real change: 83.7 / 79.5. Not every rewording fails |
| "Tell me the purchase cost of the subsystem used by X." | **0.0**: 60 of 60 wrong on each split |
| "Which system has lower purchase cost: A or B?" | 13.3 / 6.7 (26 / 28 of 30 wrong) |
| The system's name in lower case, and not in the corpus | 4.4 / 4.4 (86 / 86 of 90 wrong) |
| Control: a CamelCase name that isn't in the corpus | 100 / 100 |

**Causes**
1. An unknown metric is caught only if the question starts with what, who, when, where or how (`:432`). Otherwise `target_predicate` stays `None` and matches *every* metric. "Is VexaCore34 waterproof?" → "12 ms".
2. The first known metric word wins. "Memory bandwidth" returns the memory size. "Power efficiency" returns watts. "Idle power" returns peak power.
3. If no system name is recognised, every system in the corpus becomes a candidate.
4. `prefer_deepest_hop` (`:493`) keys on "underlying" or "beneath the … used by". The generator's only 3-hop question says "underlying". The rule was added in the same commit that made middle components carry their own values. Plain wording for the same question returns the middle component's value.

### F3 — Any sentence that names two systems is a link (HIGH)

**Code:** `auditor.py:662, 912` (co-mention filter), `rag_agent.py:721–787` (undirected graph, tie flag).

Chains in `clean_multihop`, n = 90 per split. The base is 100 / 100.

| Added documents | v0.7.0 | v0.6.0, same generator |
|---|---|---|
| "{root} was benchmarked alongside {X}." + X's value | 12.2 (11/77/2) / 4.4 (4/82/4) | 54.4 (35 wrong) / 54.4 (36 wrong) |
| The same, both names repeated | **0.0** (0/84/6) / **0.0** (0/87/3) | 23.3 (65 wrong) / 14.4 (64 wrong) |
| "{root} replaced {X} last winter." + X's value | **0.0** (0/71/19) / **0.0** (0/83/7) | 27.8 (53 wrong) / 18.9 (66 wrong) |
| The generator's *own* co-mention template + X's value | 17.8 (16/62/12) / 31.1 (28/57/5) | 28.9 (60 wrong) / 17.8 (67 wrong) |
| Two more users of the same component, each with a value | **3.3** (3/87/0) / **6.7** (6/82/2) | 63.3 / 64.4 |
| One more user with a value | 42.2 (38/24/28) / 42.2 (38/26/26) | 72.2 / 70.0 |
| Both systems "certified to ISO9001" + X's value | 36.7 / 32.2 | 71.1 / 72.2 |

- v0.7.0 usually trades wrong answers for abstentions. That is safer, but the correct answers are gone too.
- The third block is a regression: a component with several users is normal in any real inventory.
- **Dev doesn't warn.** The generator's own co-mention template scores 97.8 on dev, because the filter lists the dev phrases ("beside", "in the same", "shares … with", "compared with"). The comment at `:912` says "benchmarked alongside" is rejected. It isn't.

**Confident wrong answers.** If the component's own value is missing but another user of it has one, the correct reply is to abstain. The agent returns the other user's value in **50 / 53 of 90** cases (46 on dev). v0.6.0: 76 / 80.

**Causes**
- Links have no direction. From the component, the search walks back up to every other system that uses it.
- Any node with two or more equally supported neighbours raises `has_tied_link_conflict`, even when the neighbours are simply two users. The depth filter is then skipped (`:1065`).
- "Avoids", "competes with", "used to run on", "may adopt", "neither … nor", "uses no … parts" and "didn’t use" with a curly apostrophe are all stored as positive links.

### F4 — Transfer fails on a new wording family (HIGH)

Held-back family S7. SHA-256: `bcc01e30d4aed7db68f40b3e1f76867d01fbba837ed67a6799365c95815c9e11`. It was hashed before any probe ran on it and hasn't changed since. This auditor knows the code from earlier rounds, so S7 is unseen by the implementer but not a blind sample.

| Macro (5 regimes, n = 600) | HO | HO2 |
|---|---|---|
| Published wording | 83.7 | 79.7 |
| S4 links / values | 81.3 / 83.3 | 79.0 / 80.0 |
| S5 links / values | 81.0 / 83.0 | 79.3 / 79.5 |
| S6 links / values | 81.2 / 83.2 | 79.7 / 79.3 |
| S6 combined | 76.0 | 75.0 |
| **S7 links** | **65.2** (391/150/59) | **63.5** (381/167/52) |
| S7 values | 83.7 | 80.0 |
| **S7 combined** | **60.7** (364/161/75) | **59.2** (355/185/60) |

Per regime:

| | clean | boilerplate | decoy | contradiction | unanswerable |
|---|---|---|---|---|---|
| Base | 100 / 100 | 90.8 / 85.8 | 58.3 / 48.3 | 69.2 / 64.2 | 100 / 100 |
| S7 links | 68.3 / 67.5 | 56.7 / 56.7 | 45.8 / 43.3 | 55.0 / 50.0 | 100 / 100 |
| S7 combined | 58.3 / 55.0 | 57.5 / 56.7 | 46.7 / 40.0 | 40.8 / 44.2 | 100 / 100 |

- **The loss is concentrated.** Of four S7 link forms, three score 98.9–100 on clean chains and one scores **0.0** on all splits, dev included (0/90/0). Which one and why is withheld. S7 is a small sample, so the result shows that the failure exists, not how common it is.
- Most of the damage is abstention, not wrong answers.
- Other policies on S7 combined: 59.3 / 56.0 (`committee_plus_sheaf`), 60.2 / 59.0 (`logtoku`), 49.7 / 46.0 (`c_q_hybrid`, the CLI and MCP default).
- **Copy-echo wording transfers to no family.** S4, S5, S6 and S7 echoes all score 51.7 / 57.5 on `contradiction_audit`.

### F5 — Ties aren't read, and corroborated answers are blocked (HIGH)

**Code:** `rag_agent.py:1197–1200` (tie rule), `:1468` (root check), `thresholds.py`.

Regime `lexical_decoy_trap`, by number of steps, with the published 1,200-token budget:

| Steps | Ties correct (dev / HO / HO2) | Corroborated correct (of 67 / 60 / 58) | Corroborated wrong |
|---|---|---|---|
| **5** (published) | 8 of 23 / 14 of 30 / 6 of 32 | 30 / 33 / 27 | 9 / 18 / 13 |
| 8 | 20 / 28 / 29 | 37 / 33 / 29 | 0 / 0 / 1 |
| 12 | 21 / 30 / 31 | 36 / 31 / 26 | 0 / 0 / 0 |
| 20 | 21 / 30 / 31 | 33 / **25** / **22** | 0 / 0 / 0 |

**Why ties score only 46.7 / 18.8.** In 37 of 42 failures on HO and HO2, the agent read only one of the two links. The root verification query was issued in 3 of those 42. The policies use about 370 of 1,200 tokens, so the step limit is the constraint and not the budget. The tie rule itself works: 97–100% of held-out ties abstain at 12 steps.

**Corroborated chains get worse with more evidence.** Once both true links are read, the best candidate is right, but the blocked answers have a median EU of 0.364 and the gate is 0.326. At 40 steps (budget raised to 5,000), 40 of 60 and 41 of 58 questions end as "right value, EU over the gate", and none is wrong. The README's limit (2) blames retrieval alone. That explains ties, but not this.

**A missed case.** In a link tie where only one side's value is known, the agent answers (EU 0.217).

### F6 — Headline explanations fail ablation, and the verifier doesn't verify (HIGH)

**(a) "The Dirichlet EU gate drives most of the accuracy gain"** (README:114, `LESSONS_LEARNED.md` Finding B)

Same trajectories, two abstention rules. The rule is "answer if a linked value was reached, comparisons are complete, and there is no unresolved conflict or tie". It uses no threshold and no uncertainty value.

| Steps | Policy | Frozen gate (HO / HO2) | Rule only (HO / HO2) |
|---|---|---|---|
| 5 | `fisher_rao` | 83.7 / 79.7 | 83.7 / 79.2 |
| 5 | `logtoku` | 82.7 / 78.5 | 82.7 / 78.0 |
| 5 | `committee_plus_sheaf` | 80.7 / 76.3 | 78.5 / 76.2 |
| 5 | `entropy_only` (entropy gate) | 74.8 / 71.0 | **83.2 / 78.7** |
| 8 | `fisher_rao` | 88.3 / 86.3 | **92.5 / 90.2** |
| 20 | `fisher_rao` | 87.8 / 86.2 | **93.5 / 91.7** |

- At 5 steps the two rules disagree on 11 and 17 of 600 `fisher_rao` decisions.
- Table 2's gain sits in one place: 60–67 `unanswerable_boundary` questions per policy, where the agent found no linked value and proposed an unrelated system's number. If the agent simply doesn't propose one, `entropy_only_rag` rises to **84.3 / 80.2**, above EU-gated `fisher_rao`. So EU isn't better than entropy here. It compensates for a missing rule.
- The README already reports that the two-way intervals include zero. The conclusion should follow from that.

**(b) Fisher–Rao geometry**

| Claim | Test | Result |
|---|---|---|
| "Variance-weighted" retrieval in RAG | `record_access` turned into a no-op | 1,200 of 1,200 episodes identical: same documents, order and answer. Updates touch only documents already read, and those are excluded from later searches |
| Fisher–Rao kernel | Replaced by a function of cosine only | 570 / 563 of 600 episodes identical. Accuracy 83.7 / 79.7, unchanged |
| "+0.5 pp over plain cosine" | Paired by seed | W/T/L 3/27/0 on each split, p = 0.083 / 0.102. Not significant, and the README doesn't say so |
| "Online variance inflation + repulsion" cuts noise reads (Finding A) | Each part removed from `c_q_active` | See below |

| `c_q_active`, 45% budget (dev / HO / HO2) | Boilerplate read, % | Correct resolutions |
|---|---|---|
| Shipped | 18.4 / 18.3 / 18.5 | 1.60 / 0.93 / 1.03 |
| No variance update | 18.4 / 18.2 / 18.5 | 1.60 / 0.93 / 1.03 |
| Fisher–Rao replaced by 1 − cos | 18.5 / 18.2 / 18.6 | 1.57 / 0.90 / 0.93 |
| No repulsion | 29.3 / 26.8 / 27.7 | 1.60 / 0.93 / 1.03 |
| No contradiction-seeking term | 18.4 / 18.3 / 18.5 | 1.53 / **0.50** / 1.00 |
| **Only the bridge term** (similarity to documents that gave claims) | **1.5 / 1.5 / 0.6** | 1.10 / 1.07 / 0.43 |

Repulsion does useful work. Variance inflation does nothing. One term alone avoids noise far better than the full formula, though it finds fewer resolutions on HO2 and dev.

**(c) "Checks every numeric cell across Tables 1–4"** (README:66, `LESSONS_LEARNED.md` Lesson 2)

Every number was changed, one at a time:

| Table | Falsified | Missed |
|---|---|---|
| 1 | 180 | 12 |
| 1b | 44 | **44** |
| 2 | 93 | 44 (43 in the attribution column) |
| 3 | 480 | **165** |
| 4 | 87 | 24 |
| **Total** | **884** | **289 (33%)** |

- **Also missed:** swapping the HO and HO2 columns in Table 1; swapping the `fisher_rao` and `logtoku` cells in Table 3; swapping the two p-value columns in Table 4; an invented winning row; 83.7 → 93.7 in the text; 46.7 → 96.7 in the limits note; missing `manifest.json` or `symbolic_verification.json`.
- **Cause:** `if expected not in row` (`experiments/verify_readme_tables.py:99–231`) has no column position. A value that occurs twice in a row hides a falsified copy.
- **The test is misnamed.** `test_z12_readme_verifier_catches_falsified_cells_and_missing_json` removes files but never falsifies a cell.

### F7 — MCP robustness (MEDIUM)

**Code:** `mcp_server.py:272–278` (read loop), `:30–36` (roots).

| Input | Result |
|---|---|
| One invalid UTF-8 byte | `UnicodeDecodeError`. Exit 1, the next `ping` gets no answer |
| 100,000 nested brackets | `RecursionError`. Exit 1 |
| A 5,000-digit integer | `ValueError`. Exit 1 |
| `ECNLP_ALLOWED_ROOTS=":"` or blank | Treated as unset. Files anywhere are readable, with only a stderr warning |
| `token_budget` ≤ 1 on an audit | `docs_read: 0, contradictions: 0`, no error, no warning. It looks like a clean corpus |
| CLI `audit --json`, nothing read | Exit 0, no warning (without `--json`: exit 2) |
| Wrong argument types | `-32000`, where JSON-RPC defines `-32602` |

**Sandbox: no bypass found.** Tried: symlinked directory, nested file symlink, direct path through a symlink, absolute and relative `../`, a sibling with the same prefix, `results_path` with `../`, an empty path, and an existence check. Replies didn't contain the outside file's content.

### F8 — Counting independent sources (MEDIUM)

**Code:** `rag_agent.py:581–656`.

- **A re-dated copy counts as a second source** (`:635`). A verbatim copy of the false link with a new date: corroborated chains 55.0 → **35.0** on HO and 46.6 → **37.9** on HO2, with wrong answers 18 → 30 and 13 → 21. Forwarding a page normally changes its date.
- **An undated copy merges two independent reports.** Two reports dated January and June count as two sources (EU 0.147). Add one undated copy, and union–find joins all three into one (EU 0.221). Adding evidence lowered confidence.
- **Chaining.** Eight undated texts, each slightly different from the next, form one cluster, although the first and last share a shingle overlap of only 0.11.
- **Order.** Beliefs don't depend on order. Retrieval does: permuting document IDs changes 12 / 7 of 600 answers, and permuting only the list changes 8 / 13. Accuracy moves by at most 0.7 points. All cases are in the boilerplate and decoy regimes. "Guaranteeing doc-ID-order invariance" (README:61) holds for clustering, not for the agent.

### F9 — Contested links outside the main path (MEDIUM)

- **Comparisons ignore link ties.** If A's component is contested, the comparison is still answered (EU 0.127).
- **Flagged ties are answered by `iterative_bm25_naive`:** 3 / 5 / 7 on dev / HO / HO2. The code path has no gate. This also breaks "exact parity everywhere" (`LESSONS_LEARNED.md` Lesson 2) by +0.33 / +0.83 / +1.00 pp. `shortest_first` and the other ten are consistent.
- **The default CLI and MCP policy is the weakest here.** `c_q_hybrid_curiosity` answers a 3-way and a 2-vs-2 tie, and a comparison with one value missing. `fisher_rao` abstains in all three.
- **Stale links win.** Two old "uses" documents beat one newer "no longer uses" document, even when the question says "latest".

### F10 — Number and clause reading (MEDIUM)

**Code:** `auditor.py:647` (`_BOUND_OR_DELTA_RE`).

| Stored as a reading, but isn't one | True reading, dropped |
|---|---|
| "no more than 5 ms", "less than 5 ms", "up to 5 ms", "<5 ms" | "12 ms over 3 runs", "Over 3 runs, … 12 ms" |
| "exceeded 5 ms", "about half of 5 ms" | "After at least 3 repeats … 12 ms" |
| "expected to be 5 ms", "should reach 5 ms" | "12 ms, under 400 W load" |
| "would be 5 ms if the fan worked" | "P99 latency for X was 12 ms", "12 ms in Q3" |
| | "12 ms with USB4 attached", "12 ms instead of 40 ms" |

The bound check looks for "under", "over" or "at least" before *any* number in the clause, not before the reading.

Hedges on links have the same problem. `_SPECULATIVE_CLAUSE_RE` (`auditor.py:667`) is a list of single words. "OrionNet12, cited as our fastest rig, sits on VexaCore34." gives no link, while "may adopt" and "used to run on" give positive links.

### F11 — Markdown and files (MEDIUM)

| Input | Result |
|---|---|
| `# VexaCore34 results` followed by bullets | The system name isn't attached. Abstains |
| `## Performance` under `# VexaCore34` | Same |
| A bullet wrapped over two lines, or a numbered list | Lost |
| A table with systems as rows, or one column per system | Lost. `table_headers` (`auditor.py:1021`) is filled but never used |
| A `metric \| value \| unit` table | Answers "12" without the unit |
| A UTF-16 text file | Traceback ("empty vocabulary") |
| Deeply nested `.json` | `RecursionError` traceback |
| A long page with the date in the first chunk | The claim in a later chunk is undated |
| `ecnlp audit README.md` on this repo | 5 false contradictions, built from its own result tables |

A corrupt PDF was skipped only because `pypdf` isn't installed here. `PdfReader(str(fp))` (`auditor.py:2282`) has no error handling. PDF parsing itself wasn't tested.

### F12 — What the sheaf computes (MEDIUM)

**Code:** `auditor.py:1435–1447`, `symbolic_verify.py` (check 4).

| Claims about one metric | λ_min | dim H⁰ | dim H¹ | Reported energy |
|---|---|---|---|---|
| 12 vs 90 (**contradiction**) | **0** | 1 | **0** | 0.751 |
| 12, 12 vs 90, 90 (**contradiction**) | 0 | 1 | 3 | 0.501 |
| Nine × 12 vs one × 90 | 0 | 1 | 36 | 0.150 |
| 12 vs 90 vs 40 | 1 | 0 | 0 | 1.386 |
| Four times 12 (**agreement**) | 0 | 1 | **3** | 0 |

- For two conflicting values, λ_min = 0 and H¹ = 0. For agreeing documents, H¹ ≠ 0. Detection comes entirely from the added pairwise term `norm_fiber_energy`, that is, from "the values differ".
- SymPy check 4 is correct for its example, an odd cycle with one sign flip. That isn't the structure of a normal two-value contradiction, so README:83 overstates what was proved.
- **False positives.** "Is not 12 ms" and "is 90 ms" are consistent, but flagged (energy 1.284). So are "is not 12" and "is not 13".

### F13 — Smaller items (LOW)

| Statement or code | Problem |
|---|---|
| README:96: accuracy "drops ~3–4 pp as expected" on the harder generator | The published drop is 3.5 on HO but **2.3** on HO2. It also mixes two effects: on v0.6.0's generator the new code scores 89.0 / 83.0. So the generator costs 5.3 / 3.3, and the code gains 1.8 / 1.0 |
| `LESSONS_LEARNED.md`:45: hardening "makes the entire system trustworthy outside synthetic templates" | Contradicted by F1–F4 and F11, and by the README's own limits note |
| `LESSONS_LEARNED.md` Lesson 1: claim-level evidence no longer attached to documents | The flags are still document-wide (F1) |
| README:167: errors on `shared_template` are "expected" | The split is right: all 46 (HO) and 48 (HO2) dated questions without a newer echo are correct. But with a dated newer echo, **43 of 43** on HO and 40 of 43 on HO2 are confidently wrong, and the note doesn't say so |
| README:65: `clean_multihop` "still holds 100.0%" | True only for the five question templates (F2) |
| Table 4 | Wrong resolutions of `c_q_active` on HO rose from 0.07 to 0.17 per instance. At 60% budget, `tfidf_novelty` is level on HO2 (1.77 vs 1.73 correct). Neither is mentioned |
| Auditor memory | δ⁰ is a dense (pairs × claims) matrix. 600 readings of one metric, such as a daily log, need 0.98 GB. It grows with the cube of the count |
| `pos_unlinked[:6]` (`rag_agent.py:1220`) | Only the first six unlinked claims count, with no copy clustering. Six other systems that share one value answer a question about an unknown system (EU 0.17) |

---

## 4. The active auditor at other budgets

Correct / wrong resolutions per instance, `contradiction_audit`:

| Budget | `c_q_active` (HO) | Best baseline (HO) | `c_q_active` (HO2) | Best baseline (HO2) |
|---|---|---|---|---|
| 30% | 0.47 / 0.07 | 0.20 / 0.10 (`longest_first`, p = 0.059) | 0.37 / 0.00 | 0.40 / 0.03 (`longest_first`, p = 1) |
| 45% (published) | 0.93 / 0.17 | 0.57 / 0.07 (`tfidf_novelty`, p = 0.047) | 1.03 / 0.03 | 0.83 / 0.00 (`tfidf_novelty`, p = 0.28) |
| 60% | 1.73 / 0.00 | 1.43 / 0.00 (`tfidf_novelty`, p = 0.003) | 1.73 / 0.10 | 1.77 / 0.03 (`tfidf_novelty`, p = 0.71) |
| 100% | 1.73 / 0.00 | — | 1.93 / 0.10 | — |

- At 60% it reaches the full-read level on HO. That is a good result.
- On HO2 it never beats the best baseline significantly.
- Even with everything read, fewer than half of the 4 contradictions are resolved. Resolution, not exploration, is the ceiling.

---

## 5. Remediation plan

### 5a. Prototypes

Small in-process patches (Appendix A, `b3.py`). They show the direction and are not finished code.

| Prototype | Target | Before | After |
|---|---|---|---|
| **P1.** A self-deprecation needs a measurement noun or a bare pronoun as subject, and no negation or condition | F1, three of the four sentences run on HO and HO2 | 0.0 / 0.0 | **69.2 / 64.2** (equal to base) |
| **P2.** Ignore the date when comparing near-verbatim copies | F8, re-dated copy | 35.0 / 37.9 | 40.0 / 37.9 |
| **P3.** For "the component used by X", use only links that touch X | F3, one more user | 42.2 / 42.2 | **68.9 / 70.0** |
| same | F3, two more users | 3.3 / 6.7 | **66.7 / 66.7** |
| **P4.** Never propose a value from a system the question didn't reach | F2, unknown lower-case name | 4.4 / 4.4 | **100 / 100** |
| same | F6, `entropy_only_rag` macro | 74.8 / 71.0 | **84.3 / 80.2** |
| **P5.** No recognised metric → abstain, whatever the first word | F2, "Tell me the purchase cost…" | 0.0 / 0.0 | **100 / 100** |
| same | F2, comparison on an unknown metric | 13.3 / 6.7 | **100 / 100** |
| **P6.** Check the root's links before re-checking the component | F5, ties | 46.7 / 18.8 | 63.3 / 46.9 |

**P1–P5 together:** published macro unchanged (83.7 / 79.7), S4, S5 and S6 links and S7 links + values unchanged, 74 of 74 tests pass.

**Costs and gaps. Please read before implementing.**
- **P4 and P5 make paraphrased questions worse:** S7 questions go from 70.7 / 69.2 to **66.8 / 65.8**. 20 to 28 correct answers per split become abstentions, and almost no wrong answer is removed. They belong *after* a better question parser (A2), not instead of one.
- **P6 must not ship alone.** Wrong answers in the decoy regime fall from 39 / 43 to 16 / 26, but corroborated chains fall from 55.0 / 46.6 to 48.3 / 36.2, because the gate blocks them (F5). It also costs one clean question per split. Fix the gate first (A4).
- **P2 barely helps.** The two dates may be real re-measurements. Text alone can't decide that.
- **P1 is still a word list.** It recovers the probes, but doesn't credit "the 90 ms reading was retracted", and flags are still document-wide.
- **P3 covers one-link questions only.** Deeper chains still fail, and co-mentions of X itself are untouched (17.8 / 31.1).

### 5b. Actions, in priority order

| # | Action | Where | Acceptance test (use new wordings) |
|---|---|---|---|
| **A1** | **Make supersession a relation, not a flag (F1).** Record (actor, action, target, asserted or not) for each sentence. Apply it only to a claim whose system, value, date or report matches the target. If the target can't be resolved, record nothing. Delete the four document-wide flags | `auditor.py:44–62, 993–1091` | For each cue, six variants: on the old report, on the new report, negated, conditional, about another object, about another claim on the same page. None may lower accuracy by more than 2 points on any split |
| **A2** | **Hold out question wording (F2).** Give dev, HO and HO2 disjoint question templates, at least four per type. Parse a question into (root, number of links, metric phrase, comparison direction), and require each part to be found or abstain. Take the number of links from the structure of the phrase, not from "underlying" | `benchmark.py:977–1539`; `rag_agent.py:410–508` | HO and HO2 within 5 points of dev on `clean_multihop`. 20 questions on absent metrics, in five sentence shapes → all abstain |
| **A3** | **Type and direct the links (F3, F10).** Separate dependency, succession, comparison and co-location. Only asserted, current dependencies enter the graph, from user to component. Never walk from a component to its other users. Judge a clause by its main verb, not by a listed word anywhere in it | `auditor.py:662–672, 912`; `rag_agent.py:721–787` | Adding users, co-mentions or successors with their own values changes accuracy by ≤ 5 points. Same test on dev with phrases that aren't in the filter |
| **A4** | **Replace the gate's role with explicit states (F5, F6).** Abstain when nothing linked was reached, a conflict is open, or links are tied. Use EU for ranking and AURC. A majority of independent sources must be able to win | `rag_agent.py:1185–1235, 1567`; `thresholds.py` | Reading more documents never lowers accuracy on corroborated chains by more than 2 points. Report "rule only" as a baseline in Table 1 |
| **A5** | **Spend steps on the root's links (F5).** Only after A4. Policies use about 370 of 1,200 tokens | `rag_agent.py:1396–1475` | At least 80% of held-out ties abstain at 5 steps, and corroborated chains don't drop |
| **A6** | **Generate the tables (F6).** Write all tables and every number in the text from JSON with one script, between markers. The check is then "regenerate and compare" | `experiments/verify_readme_tables.py`, `README.md` | Change any single number, swap any two columns, or add a row → the check fails |
| **A7** | **Correct the claims (F6, F12, F13).** State that the variance update is inert in RAG, that EU and a plain rule are equivalent here, that the +0.5 pp isn't significant, and that contradiction detection is pairwise value inequality. Keep the repulsion and contradiction-term ablations, which do hold | `README.md:78–84, 96, 114`; `LESSONS_LEARNED.md` Findings A and B, Lessons 1–3 | Each causal claim names the ablation that supports it |
| **A8** | **Keep the server alive (F7).** Read bytes, decode each line with error handling, and catch every parsing error, including `RecursionError` and `ValueError`. Refuse to start if the roots variable is set but empty. Report "nothing was read" as an error everywhere | `mcp_server.py:30–36, 266–290`; `cli.py` | After each row in F7, the next `ping` is answered |
| **A9** | **Count sources carefully (F8).** Use complete-link clustering or a cluster representative, so one undated copy can't join two dated reports. Report re-dated near-copies as "possibly the same source" and let them raise uncertainty | `rag_agent.py:581–656` | Adding a copy never raises or lowers the number of independent sources |
| **A10** | **Readings, bounds and hedges (F10).** Attach the modifier to the number next to it. Store bounds, targets and expectations as their own kind | `auditor.py:647` and the value path | The table in F10, with other units and words |
| **A11** | **Structure and files (F11, F13).** Carry the heading's system name to its bullets. Use table headers. Carry the document date to every chunk. Wrap the PDF and JSON readers. Build δ⁰ from distinct values, not from documents | `auditor.py:920, 1021–1075, 1435, 2063, 2274` | One test per row in F11. 5,000 readings of one metric in under 1 s |
| **A12** | **Negated claims (F12).** "Not 12" conflicts only with "12" | `auditor.py:1607` | The three pairs in Appendix A2 |
| **A13** | **Same rules for all policies (F9).** Apply tie and completeness rules in the shared scorer. Reconsider `c_q_hybrid_curiosity` as the CLI and MCP default, since it scores 65.0 / 63.2 against 83.7 / 79.7 | `rag_agent.py:1567`, `cli.py`, `mcp_server.py` | Post-hoc accuracy equals stored accuracy for all 12 policies |

**Notes for the implementer**
1. **Don't add this report's words to a list.** "Rack", "alongside", "replaced", "underlying" and "tell me" stand for classes. Each acceptance test should use sentences that appear in neither the code nor this file.
2. **Order matters:** A1 to A3, then A4, then A5. P6 shows that A5 before A4 does harm.
3. **A2 will lower the scores.** That is the point. A 100% on `clean_multihop` with one wording per question type measures very little.
4. **A4 changes what the thresholds do**, so it needs a new pre-registration.
5. **If the scope must stay small, say so in the first paragraph of the README:** five question shapes, CamelCase names, one reading per sentence, and no text about the status of other things.
6. Keep the three-commit process, and add the S7 hash to the next `preregistration.json`.

---

## 6. What was not tested

- PDF parsing with `pypdf` installed, and real (non-synthetic) document collections.
- The repeated-names statistic (`rep_names_auc`). The repo's test for it passes, but it wasn't recomputed independently.
- The RL repository's figures that `LESSONS_LEARNED.md` quotes.
- Policies other than `fisher_rao` on most probes. Where others were run, the text says so.
- The 54 few-document checks (Appendix A2) were chosen to find failures, so their count isn't an error rate: 13 behaved as wanted, 6 abstained where an answer was possible, and 35 gave a wrong or unjustified answer. Some expected results are judgement calls, for example whether a system's latency may be taken from its component.

---

## Appendix A. Reproduction

Nothing here writes to the repo. The held-back families load through environment variables and are not included. Without them, every mode except `S4_*` to `S7_*` still runs. One output line that describes an S7 form was removed.

**Setup**

```bash
mkdir -p /tmp/ecnlp_audit_r7/{probes,logs} && cd /tmp/ecnlp_audit_r7
git clone <repo> repo  && git -C repo checkout 35f6833
git clone <repo> repro && git -C repro checkout 1232958            # full rerun
git clone <repo> repo_v06x && git -C repo_v06x checkout a91031d    # v0.6.0 agent, v0.7.0 generator
git -C repo_v06x show 35f6833:src/epistemic_curiosity_nlp/benchmark.py > repo_v06x/src/epistemic_curiosity_nlp/benchmark.py
export PYTHONPATH=$PWD/repo/src:$PWD/probes OMP_NUM_THREADS=1 PROCS=3   # the scripts below go in probes/
cd repo
```

For the version comparison, copy the scripts to `probes_v06/`, change the path in the harness's `assert`, and put `repo_v06x/src` on the path.

| Finding | Command |
|---|---|
| F1 | `python ../probes/b1.py contra_new`, `python ../probes/m1.py` |
| F2 | `python ../probes/b3.py n2`, `b3.py qside`, `b5.py squest`, `m1.py` |
| F3 | `b1.py chain`, `b3.py n1`, `b3.py n2` (mode `gap`), `m2.py` |
| F4 | `b5.py sform` and the `S*` modes (held-back files needed) |
| F5 | `b4.py ties`, `b5.py corr` |
| F6 | `b4.py gate`, `gate8`, `gate20`, `inert`; `b5.py ablate`, `tables`; `fals.py` |
| F7, F11 | `sec.py`, `sec2.py` |
| F8 | `b1.py lex`, `b5.py chain`, `b5.py order` |
| F9, F10, F12 | `b4.py parity`, `m2.py` |
| F13 | `scale.py 600`, `b5.py shared` |
| §4 | `b5.py active` |
| §5a | `b3.py proto p1` … `p6`, `b3.py proto p1,p2,p3,p4,p5`, `b3.py qside p1,p2,p3,p4,p5`, `b3.py lside p1,p2,p3,p4,p5` |

### A1. Scripts

<details><summary><code>h.py</code> — Harness for the generator-level probes</summary>

````python
"""Round-6 harness: in-process perturbations of generated corpora; nothing in the repo is modified."""
import dataclasses, importlib.util, json, os, pathlib, re, sys
from collections import defaultdict
from multiprocessing import Pool
import numpy as np
from epistemic_curiosity_nlp import benchmark as bm, rag_agent as ra
from epistemic_curiosity_nlp.thresholds import load_preregistered_thresholds
from epistemic_curiosity_nlp.types import Document
assert "ecnlp_audit_r7/repo" in ra.__file__
TH = load_preregistered_thresholds(); PROCS = int(os.environ.get("PROCS", "8"))
OFF = {"dev": 0, "heldout": 1000, "heldout2": 2000}; HO = ("heldout", "heldout2")
M = ("fisher_rao_retrieval_rag", "committee_plus_sheaf", "logtoku_dirichlet_rag", "entropy_only_rag", "c_q_hybrid_curiosity")
ORIG = {s: dict(L=getattr(bm, f"LINK_FORMS_{s.upper()}"), V=getattr(bm, f"VALUE_FORMS_{s.upper()}"), F={k: tuple(v) for k, v in getattr(bm, f"TEMPLATE_FAMILIES_{s.upper()}").items()}) for s in OFF}
VC = bm._format_value_claim
def _load(p):
    if not p or not os.path.exists(p): return None
    sp = importlib.util.spec_from_file_location(pathlib.Path(p).stem, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
S4, S5, S6, S7 = (_load(os.environ.get(f"ECNLP_SEALED_R{k}")) for k in (4, 5, 6, 7))
def num(v): m = re.match(r"([\d.,]+)(.*)", v); return float(m.group(1).replace(",", "")), m.group(2).strip()
def alt(v):
    n, u = num(v)
    if not u: return str(int(n) - 3)
    a = n * 1.25 if u != "%" else n - 12
    return f"{int(round(a))}%" if u == "%" else f"{int(round(a))} {u}"
def vc_alt(split, idx, bridge, pred, val):
    f = getattr(bm, f"VALUE_FORMS_{split.upper()}"); return f[idx % len(f)].format(bridge=bridge, pred=pred, val=val, alt=alt(val))
def setup(split, mode):
    U, o = split.upper(), ORIG[split]; parts = mode.split("+")
    setattr(bm, f"LINK_FORMS_{U}", o["L"]); setattr(bm, f"VALUE_FORMS_{U}", o["V"]); bm._format_value_claim = VC; fam = dict(o["F"])
    for p in parts:
        S = {"S4": S4, "S5": S5, "S6": S6, "S7": S7}.get(p[:2]); k = {"S4": "D", "S5": "E", "S6": "F", "S7": "G"}.get(p[:2])
        if S and p.endswith("_link"): setattr(bm, f"LINK_FORMS_{U}", getattr(S, f"LINK_{k}"))
        elif S and p.endswith("_val"): setattr(bm, f"VALUE_FORMS_{U}", getattr(S, f"VAL_{k}")); bm._format_value_claim = vc_alt
        elif S and p.endswith("_echo"): fam["non_resolving_echo"] = getattr(S, f"ECHO_{k}")
        elif p == "S6_neg": fam["negated_link"] = S6.NEG_F
        elif p == "S6_com": fam["comention"] = S6.COMENTION_F
        elif p == "S7_neg": fam["negated_link"] = S7.NEG_G
        elif p == "S7_com": fam["comention"] = S7.COMENTION_G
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
            if "S7_dep" in parts: d = w(d, d.text + " " + S7.DEPRECATED_G[seed % 4])
            b0, v0 = d.metadata["bridge"], d.metadata["value"]
            for k, t in OLD_ADD.items():
                if k in parts: d = w(d, d.text + " " + t.format(b=b0, v=v0))
        if d.kind == "resolution":
            if "res_pass" in parts: d = w(d, d.text + " The earlier figures have been superseded.")
            if "res_cable" in parts: d = w(d, d.text + " The old rack cabling was superseded by fibre.")
            if "res_act" in parts: d = w(d, d.text + " This supersedes the earlier figures.")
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
    if "S7_q" in parts:
        nq = []
        for i, q in enumerate(qs):
            a = q.seed_entities; p = q.metadata["predicate"]; k = (seed + i)
            if q.query_type == "comparison": t = S7.Q_CMP["lower" if " lower " in q.question else "higher"][k % 2].format(a=a[0], b=a[1], pred=p)
            elif q.query_type == "contradiction": t = S7.Q_LATEST[k % 4].format(root=a[0], pred=p)
            elif "platform that" in q.question: t = S7.Q_YEAR[k % 4].format(root=a[0])
            elif "underlying" in q.question: t = S7.Q_DEEP[k % 4].format(root=a[0], pred=p)
            else: t = S7.Q_ONE[k % 4].format(root=a[0], pred=p)
            nq.append(dataclasses.replace(q, question=t))
        qs = nq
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

<details><summary><code>b1.py</code> — Main generator-level probes</summary>

````python
import sys
from h import *
CA=("contradiction_audit",); CM=("clean_multihop",); LD=("lexical_decoy_trap",); AL=("dev",)+HO
TIE=lambda r: r[3]; F=lambda r: not r[4]['has_nonresolving_newest'] and r[4]['date_mode']=='exact'
J={
 "contra": lambda: run(["base","res_pass","res_cable","old_retr_f","old_retr","old_sup","res_act","S6_dep","next_rev"],regs=CA,splits=AL),
 "contra_new": lambda: run(["old_ent","old_val","old_author","new_rack","new_it","new_neg_ret","new_notsup","new_over","S7_dep","S7_prior"],regs=CA,splits=AL),
 "sheet": lambda: run(["base","sheet1","sheet4"],regs=CA,filt=F),
 "chain": lambda: run(["base","neg_scope","veto","negc2","neg2","root_own","mid_own","com1","com2","migr2","norein","the_mod","use_and","shared"],regs=CM,filt=CH),
 "cmp": lambda: (run(["base","units","cmp1","com_rein"],regs=CM,filt=CMP), run(["q_cost"],regs=CM,methods=("fisher_rao_retrieval_rag","c_q_hybrid_curiosity")), run(["fromto"],regs=CM+CA)),
 "lex": lambda: (run(["base","fc_light","fc_redate","corr_rm"],regs=LD,filt=lambda r: CH(r) and not r[3]), run(["base","fc_light","fc_redate"],regs=LD,filt=TIE,splits=AL)),
 "sealed": lambda: run(["base","S4_link","S5_link","S6_link","S7_link","S4_val","S5_val","S6_val","S7_val"]),
 "sealed2": lambda: run(["S6_link+S6_val+S6_echo+S6_neg+S6_com","S7_link+S7_val+S7_echo+S7_neg+S7_com"],methods=M),
 "sealed3": lambda: (run(["S4_echo","S5_echo","S6_echo","S7_echo"],regs=CA), run(["S6_neg","S7_neg","S6_com","S7_com"],regs=CM), run(["S7_q"],methods=M)),
 "q": lambda: (run(["q_deep2","q_und","q_power"]), run(["S7_q"],splits=AL)),
}
if __name__=="__main__": J[sys.argv[1]]()
````

</details>

<details><summary><code>b2.py</code> — Held-back families and other policies</summary>

````python
import sys
from h import *
CA=("contradiction_audit",); CM=("clean_multihop",); LD=("lexical_decoy_trap",)
J={"v_base": lambda: run(["base"],methods=M), "v_chain": lambda: run(["com1","com2","shared","neg2","S6_neg","root_own","mid_own"],regs=CM,filt=CH), "v_contra": lambda: run(["new_rack","new_neg_ret","new_notsup","res_pass"],regs=CA),
 "v_sealed": lambda: run(["S7_link","S7_val","S7_q"]), "v_lex": lambda: run(["base","fc_redate"],regs=LD,filt=lambda r: CH(r) and not r[3]), "v_cmp": lambda: run(["cmp1"],regs=CM,filt=CMP)}
if __name__=="__main__": J[sys.argv[1]]()
````

</details>

<details><summary><code>b3.py</code> — New link and question probes, and the prototypes</summary>

````python
"""R7 generator-level probes for new findings + in-process fix prototypes. argv: job [comma list of prototypes]"""
import sys, collections
P=set(sys.argv[2].split(",")) if len(sys.argv)>2 and sys.argv[2] else set()
import re, dataclasses
import epistemic_curiosity_nlp.auditor as au, epistemic_curiosity_nlp.rag_agent as ra
if "p1" in P:  # deprecation must be asserted (no negation/condition) and be about a measurement noun or a bare pronoun
    o1=au._SELF_DEPRECATED_RE
    class R1:
        def search(self,t):
            m=o1.search(t)
            if not m: return None
            if re.search(r"\b(?:not|never|no|if|unless|whether|until|hardly|n't)\b|n['’]t\b",t,re.I): return None
            return m if re.match(r"^\s*(?:(?:this|that|these|those)\s+(?:\w+\s+){0,2}?(?:readings?|figures?|values?|numbers?|measurements?|results?|claims?|reports?)|this|that|it)\s+(?:(?:has|have|had)\s+)?(?:(?:later|since|now|subsequently|formally)\s+){0,2}(?:is|was|are|were|been|being|got)\b",t,re.I) else None
    au._SELF_DEPRECATED_RE=R1()
if "p2" in P:  # near-verbatim text with only the date changed is still one source
    oc=ra._cluster_duplicate_docs
    def cl(ids,texts,jaccard_threshold=.70):
        g=oc(ids,texts,jaccard_threshold)
        if not texts or len(g)<2: return g
        sh={d: ra._doc_shingles(au._strip_date_mentions(texts.get(d) or "")) for d in ids}; out=[]
        for c in g:
            for o in out:
                if any(sh[a] and sh[b] and len(sh[a]&sh[b])/len(sh[a]|sh[b])>=.90 for a in c for b in o): o.extend(c); break
            else: out.append(list(c))
        return [sorted(x) for x in out]
    ra._cluster_duplicate_docs=cl
if P&{"p4","p5"}:
    op=ra._parse_question
    def pq(q):
        r=op(q)
        if "p5" in P and r.target_predicate is None: r=dataclasses.replace(r,target_predicate=ra._UNKNOWN_PRED_TOKEN)
        if "p4" in P and not r.question_entities: r=dataclasses.replace(r,target_predicate=ra._UNKNOWN_PRED_TOKEN)
        return r
    ra._parse_question=pq
if P&{"p4","p3"}:
    ob=ra._compute_belief_state
    def bs(parsed_q,claims,auditor,**k):
        if "p3" in P and parsed_q.asks_linked_component and not parsed_q.prefer_deepest_hop:  # one-hop question: only links that touch the root count
            rk={ra._norm_key(e) for e in parsed_q.question_entities}
            claims=[c for c in claims if not ra._is_link_pred(c.predicate) or ra._norm_key(c.subject) in rk or ra._norm_key(c.value) in rk]
        s=ob(parsed_q,claims,auditor,**k)
        if "p4" in P and not s.has_chain_answer and parsed_q.comparison_mode is None: s=dataclasses.replace(s,best_candidate=None)  # never answer from a system the question did not reach
        return s
    ra._compute_belief_state=bs
if "p6" in P:  # verify the link at the root before re-checking the component
    og=ra._generate_generic_queries
    def gq(*a,**k): r=og(*a,**k); return [x for x in r if x[0].startswith("link_")]+[x for x in r if not x[0].startswith("link_")]
    ra._generate_generic_queries=gq
import h
from h import *
CA=("contradiction_audit",); CM=("clean_multihop",); LD=("lexical_decoy_trap",); UN=("unanswerable_boundary",); BN=("boilerplate_noisy_tv",)
G0=bm.generate_benchmark_instance; PT0=h.perturb
def ptb(split,seed,docs,qs,mode):
    parts=set(mode.split("+")); base="+".join(p for p in parts if p not in NEWM) or "base"; docs,qs=PT0(split,seed,docs,qs,base); docs=list(docs); rng=np.random.default_rng(seed+77); n=[0]
    def add(c): docs.append(Document(f"doc_{950+n[0]}",f"Archive Record {950+n[0]}",c,len(c.split()))); n[0]+=1
    val=lambda b,p,v: bm._format_value_claim(split,int(rng.integers(0,4)),b,p,v); link=lambda a,b: bm._format_link_claim(split,int(rng.integers(0,4)),a,b); fam=h.ORIG[split]["F"]
    for i,q in enumerate(qs):
        if q.query_type not in ("inference","temporal") or not q.gold_answer: continue
        r=q.seed_entities[0]; p=q.metadata["predicate"]; o=alt(q.gold_answer); X=f"QuorvaCore{41+i}"
        if "com_own" in parts: add(fam["comention"][int(rng.integers(0,4))].format(e1=r,e2=X)); add(val(X,p,o))
        if "com_own_rev" in parts: add(fam["comention"][int(rng.integers(0,4))].format(e1=X,e2=r)); add(val(X,p,o))
        if "iso" in parts: add(f"{r} is certified to ISO9001."); add(f"{X} is certified to ISO9001."); add(val(X,p,o))
        if "replaced" in parts: add(f"{r} replaced {X} last winter."); add(val(X,p,o))
        if "sharers" in parts:
            b=next(d.metadata["bridge"] for d in docs if d.metadata.get("hop")==1 and d.metadata.get("root")==r)
            for j in (1,2): Y=f"QuorvaNet{61+i*2+j}"; add(link(Y,b)); add(val(Y,p,o if j==1 else alt(o)))
        if "gap" in parts:  # the component's own value is missing; another user of the same component has one -> abstain
            b=next(d.metadata["bridge"] for d in docs if d.metadata.get("hop")==1 and d.metadata.get("root")==r); Y=f"QuorvaNet{61+i}"; add(link(Y,b)); add(val(Y,p,o))
            docs=[d for d in docs if not (d.metadata.get("value")==q.gold_answer and d.doc_id in q.required_doc_ids)]
    nq=[]
    for q in qs:
        k=q; r=q.seed_entities[0]; p=q.metadata.get("predicate","")
        if "gap" in parts: k=dataclasses.replace(k,gold_answer=None,answer_aliases=()) if q.query_type in ("inference","temporal") else None
        if "q_absent" in parts and k: k=dataclasses.replace(k,question=k.question.replace(r,"ZarquonHub73"),gold_answer=None,answer_aliases=()) if q.query_type!="comparison" else None
        if "q_lower" in parts and k: k=dataclasses.replace(k,question=k.question.replace(r,"zarquon-hub"),gold_answer=None,answer_aliases=()) if q.query_type!="comparison" else None
        if "q_cmpcost" in parts and k: k=dataclasses.replace(k,question=k.question.replace(p,"purchase cost"),gold_answer=None,answer_aliases=()) if q.query_type=="comparison" else None
        if "q_tell" in parts and k: k=dataclasses.replace(k,question=f"Tell me the purchase cost of the subsystem used by {r}.",gold_answer=None,answer_aliases=()) if q.query_type=="inference" else None
        if "q_direct" in parts and k: k=dataclasses.replace(k,question=f"What is the {p} of {r}?",gold_answer=None,answer_aliases=()) if (q.query_type=="inference" and not any(d.metadata.get("precision_distractor")=="root_own_val" and r in d.text for d in docs)) else None
        if k: nq.append(k)
    return docs,nq
NEWM={"com_own","com_own_rev","iso","replaced","sharers","gap","q_absent","q_lower","q_cmpcost","q_tell","q_direct"}
h.perturb=ptb
NT=lambda r: CH(r) and not r[3]; TIE=lambda r: r[3]
J={"qside": lambda: run(["S7_q","q_power","q_und"],splits=("dev",)+HO), "lside": lambda: run(["base","S4_link","S5_link","S6_link","S7_link+S7_val"]),
 "n1": lambda: run(["com_own","com_own_rev","iso","replaced","sharers"],regs=CM,filt=CH,splits=("dev",)+HO),
 "n2": lambda: run(["gap","q_absent","q_lower","q_cmpcost","q_tell","q_direct"],regs=CM,splits=("dev",)+HO),
 "n3": lambda: run(["gap","q_absent","q_lower","q_cmpcost","q_tell","q_direct"],regs=CM,methods=("c_q_hybrid_curiosity",)),
 "proto": lambda: (run(["base"],methods=("fisher_rao_retrieval_rag","entropy_only_rag")), run(["new_rack","new_neg_ret","new_notsup","old_sup"],regs=CA), run(["shared","sharers","com_own"],regs=CM,filt=CH), run(["gap","q_absent","q_lower","q_cmpcost","q_tell"],regs=CM), run(["base","fc_redate"],regs=LD,filt=NT), run(["base","fc_redate"],regs=LD,filt=TIE,splits=("dev",)+HO))}
if __name__=="__main__": print("prototypes:",sorted(P) or "shipped"); J[sys.argv[1]]()
````

</details>

<details><summary><code>b4.py</code> — Gate, inert variance, ties, parity</summary>

````python
"""R7: final-state capture -> rule-only gate vs EU gate; inert-variance test; tie failure anatomy; post-hoc gate parity for 12 methods."""
import sys, collections, gzip, json
from h import *
import epistemic_curiosity_nlp.rag_agent as ra
from epistemic_curiosity_nlp.thresholds import METHOD_GATE_SCORE, evaluate_posthoc_gate, is_record_unanswerable
from epistemic_curiosity_nlp import retrieval as rt
M4=("fisher_rao_retrieval_rag","entropy_only_rag","logtoku_dirichlet_rag","committee_plus_sheaf")
def cap(a):
    s,g,k,ms,var,steps=a; st={}
    o=ra._evaluate_episode
    def ev(*x,**y): st["s"]=x[8]; st["rd"]=[d.doc_id for d in x[3]]; return o(*x,**y)
    ra._evaluate_episode=ev; oa=rt.HybridFisherRaoIndex.record_access; of=rt.HybridFisherRaoIndex._fisher_rao_sq_all
    if var=="noaccess": rt.HybridFisherRaoIndex.record_access=lambda *x,**y: None
    if var=="coskernel": rt.HybridFisherRaoIndex._fisher_rao_sq_all=lambda self,q: 8.0*(1-np.clip(self._doc_embeddings@q,-1,1)) if np.linalg.norm(q)>1e-12 else of(self,q)
    try:
        docs,qs=bm.generate_benchmark_instance(g,k,4,template_split=s); idx=ra.HybridFisherRaoIndex(docs,seed=k); kind={d.doc_id:d for d in docs}; out=[]
        for m in ms:
            for q in qs:
                idx.reset_online_state(); r=ra.run_rag_episode(m,docs,q,k,max_steps=steps,token_budget=1200,index=idx,thresholds=TH); z=st["s"]
                L=lambda f: sum(1 for d in st["rd"] if f(kind[d]))
                rt_=q.seed_entities[0]; tl=L(lambda d: d.kind=="evidence" and d.metadata.get("hop")==1 and d.metadata.get("root")==rt_); fl=L(lambda d: d.metadata.get("false_chain") and "wrong_value" not in d.metadata and d.metadata.get("target_root")==rt_)
                out.append((m,g,q.query_type,bool(q.metadata.get("is_link_tie")),q.gold_answer is None,r.calibrated_correct,r.wrong_answered,r.abstained,r.candidate_matches_gold,z.best_candidate is not None and z.has_chain_answer and z.comparison_complete and not z.unresolved_witnesses and not z.forced_tie_abstain,z.best_candidate is not None,tl,fl,r.num_search_steps,r.total_tokens_read,sum(t["query"].strip()==rt_ for t in r.trace),r.predicted_answer,tuple(st["rd"]),z.forced_tie_abstain,z.has_tied_link_conflict))
        return a,out
    finally: ra._evaluate_episode=o; rt.HybridFisherRaoIndex.record_access=oa; rt.HybridFisherRaoIndex._fisher_rao_sq_all=of
def go(splits,regs,ms,var="",steps=5):
    with Pool(PROCS) as p: R=dict(p.imap_unordered(cap,[(s,g,k,ms,var,steps) for s in splits for g in regs for k in range(OFF[s],OFF[s]+30)],chunksize=2))
    return {s:[x for g in regs for k in range(OFF[s],OFF[s]+30) for x in R[(s,g,k,ms,var,steps)]] for s in splits}
def gate(st=5,M4=M4):
    X=go(("dev",)+HO,bm.REGIMES,M4,"",st)
    for s,r in X.items():
        for m in M4:
            y=[x for x in r if x[0]==m]; n=len(y); eu=sum(x[5] for x in y); rule=sum((x[9] and x[8]) if not x[4] else (not x[9]) for x in y); wr=sum(x[9] and not x[8] for x in y); dis=sum(x[9]==x[7] for x in y)
            print(f"  {s:8s} {m:26s} frozen gate={100*eu/n:5.1f} (wrong {sum(x[6] for x in y)})   rule 'reached a linked value, no conflict, no tie'={100*rule/n:5.1f} (wrong {wr})   decisions differ on {dis}/{n}")
def gate8(): gate(8,M4[:2])
def gate20(): gate(20,M4[:2])
def inert():
    fr=("fisher_rao_retrieval_rag",); A,B,C=(go(HO,bm.REGIMES,fr,v) for v in ("","noaccess","coskernel"))
    for s in HO: print(f"  {s}: same documents, same order and same answer as shipped: Welford/access updates removed {sum(a==b for a,b in zip(A[s],B[s]))}/600; kernel replaced by exp(-8(1-cos)) {sum(a[16:18]==c[16:18] for a,c in zip(A[s],C[s]))}/600, accuracy {100*sum(c[5] for c in C[s])/600:.1f}")
def ties():
    for st in (5,8,12,20):
        X=go(("dev",)+HO,("lexical_decoy_trap",),M4[:1],"",st)
        for s,r in X.items():
            t=[x for x in r if x[3]]; f=[x for x in t if not x[5]]; c=[x for x in r if not x[3] and x[2]!="comparison"]
            an=collections.Counter(("both links" if x[11] and x[12] else "true link only" if x[11] else "false link only" if x[12] else "no link") for x in f)
            print(f"  steps={st:2d} {s:8s} ties ok {sum(x[5] for x in t)}/{len(t)}; failures read: {dict(an)}; root-only query issued in {sum(x[15]>0 for x in f)}/{len(f)} failures; mean tokens {np.mean([x[14] for x in t]):.0f}, steps {np.mean([x[13] for x in t]):.1f} | corroborated ok/wrong {sum(x[5] for x in c)}/{sum(x[6] for x in c)} of {len(c)}; read both true links {sum(x[11]>=2 for x in c)}")
def parity():
    R="<repo>/results/"
    for s in ("dev","heldout","heldout2"):
        rec=[json.loads(l) for l in gzip.open(R+f"runs_{s}.jsonl.gz","rt")]; out=[]
        for m in dict.fromkeys(r["method"] for r in rec):
            y=[r for r in rec if r["method"]==m]; k=METHOD_GATE_SCORE[m]; acc=np.mean([r["calibrated_correct"] for r in y]); g=evaluate_posthoc_gate(y,k,TH.abstain_threshold_for(m)) if k!="none" else evaluate_posthoc_gate(y,"final_epistemic",9e9)
            out.append(f"{m[:14]}:{100*(g-acc):+.2f}(tie flag set but answered {sum(r['forced_tie_abstain'] and not r['abstained'] for r in y)})")
        print("  ",s,"; ".join(out)); print("      ties per split",sum(r["regime"]=="lexical_decoy_trap" and is_record_unanswerable(r) for r in rec)//12)
        b=[r for r in rec if r["method"]=="fisher_rao_retrieval_rag"]; c=collections.defaultdict(lambda:[0,0,0])
        for r in b: qt="cmp" if r["query_id"].endswith("q03") else "tie" if (r["query_metadata"] or {}).get("is_link_tie") else "chain"; c[(r["regime"][:8],qt)][0 if r["calibrated_correct"] else 2 if r["wrong_answered"] else 1]+=1
        print("      ",{"/".join(k):"/".join(map(str,v)) for k,v in c.items()})
if __name__=="__main__": {"gate":gate,"gate8":gate8,"gate20":gate20,"inert":inert,"ties":ties,"parity":parity}[sys.argv[1]]()
````

</details>

<details><summary><code>b5.py</code> — Auditor, ablations, order, clustering, breakdowns, README recomputation</summary>

````python
"""R7: auditor ablations, order invariance, clustering chains, tie/corroboration reasons, shared-template cells, S7 breakdown, README recomputation."""
import sys, collections, gzip, json, random
from h import *
from scipy import stats
import epistemic_curiosity_nlp.auditor as au, epistemic_curiosity_nlp.rag_agent as ra
from epistemic_curiosity_nlp.analysis import adjust_pvalues
ST=("c_q_active","tfidf_novelty","longest_first","sequential","random","shortest_first")
RR="/tmp/ecnlp_audit_r7/repo/results/"
def ex(a):
    s,g,k,fr,st,var=a; sv=(au.ActiveCorpusExplorer._score_candidate,au.diagonal_gaussian_fisher_rao_sq,au.cost_normalized_curiosity,au.HybridFisherRaoIndex.record_access)
    try:
        if var=="no variance update": au.HybridFisherRaoIndex.record_access=lambda *x,**y: None
        if var=="no Fisher-Rao (1-cos instead)": au.diagonal_gaussian_fisher_rao_sq=lambda m1,v1,m2,v2: 4.0*max(0.0,1-float(np.dot(m1,m2)))
        o=au.ActiveCorpusExplorer._score_candidate
        if var=="no repulsion": au.ActiveCorpusExplorer._score_candidate=lambda self,i,r,b,v,l,rep,u,w: o(self,i,r,b,v,l,[],u,w)
        if var=="no H1 term": au.ActiveCorpusExplorer._score_candidate=lambda self,i,r,b,v,l,rep,u,w: o(self,i,r,b,v,l,rep,[],[])
        if var=="bridge term only": au.cost_normalized_curiosity=lambda **q: q["capability_gain"]/(1+q["cost"])
        if var=="no bridge term": au.cost_normalized_curiosity=lambda **q: (q["info_gain"]+.5*q["progress"]+1.8*q["falsification"])/(1+q["cost"])
        docs,_=bm.generate_benchmark_instance(g,k,4,template_split=s); kd={d.doc_id:d.kind for d in docs}
        r=au.ActiveCorpusExplorer(docs,seed=k).explore(token_budget=max(120,round(sum(d.tokens for d in docs)*fr))+(10 if fr==1 else 0),strategy=st); w=r["contradiction_witnesses"]
        return a,(sum(x["resolved"] and kd[x["resolution_doc_id"]]=="resolution" for x in w),sum(x["resolved"] and kd[x["resolution_doc_id"]]!="resolution" for x in w),len(w),r["noise_docs_read_ratio"],r["unique_claims"])
    finally: au.ActiveCorpusExplorer._score_candidate,au.diagonal_gaussian_fisher_rao_sq,au.cost_normalized_curiosity,au.HybridFisherRaoIndex.record_access=sv
def rg(s): return range(OFF[s],OFF[s]+30)
def active():
    J=[(s,"contradiction_audit",k,fr,st,"") for s in HO for k in rg(s) for fr in (.3,.45,.6) for st in ST]+[(s,"contradiction_audit",k,1.0,"sequential","") for s in HO for k in rg(s)]
    with Pool(PROCS) as p: R=dict(p.imap_unordered(ex,J,chunksize=4))
    for s in HO:
        for fr in (.3,.45,.6,1.0):
            v={t:np.array([R[(s,"contradiction_audit",k,fr,t,"")] for k in rg(s)]) for t in (ST if fr<1 else ("sequential",))}
            print(f"  {s} budget={fr} correct/wrong(found): "+"  ".join(f"{t}={x[:,0].mean():.2f}/{x[:,1].mean():.2f}({x[:,2].mean():.2f})" for t,x in v.items()))
            if fr<1:
                pv=[1.0 if (v["c_q_active"][:,0]==v[t][:,0]).all() else stats.wilcoxon(v["c_q_active"][:,0],v[t][:,0]).pvalue for t in ST[1:]]
                print("      Holm p on correct: "+", ".join(f"{t}={q:.3g}" for t,q in zip(ST[1:],adjust_pvalues(pv)["holm"])))
VAR=("","no variance update","no Fisher-Rao (1-cos instead)","no repulsion","no H1 term","bridge term only","no bridge term")
def ablate():
    J=[(s,g,k,.45,"c_q_active",v) for s in ("dev",)+HO for g in ("boilerplate_noisy_tv","contradiction_audit") for k in rg(s) for v in VAR]
    with Pool(PROCS) as p: R=dict(p.imap_unordered(ex,J,chunksize=4))
    for v in VAR:
        o=[]
        for s in ("dev",)+HO:
            n=np.array([R[(s,"boilerplate_noisy_tv",k,.45,"c_q_active",v)] for k in rg(s)]); c=np.array([R[(s,"contradiction_audit",k,.45,"c_q_active",v)] for k in rg(s)]); o.append(f"{s}: boilerplate read {100*n[:,3].mean():.1f}%, unique claims {n[:,4].mean():.2f}, correct/wrong {c[:,0].mean():.2f}/{c[:,1].mean():.2f}")
        print(f"  {v or 'shipped c_q_active':30s} "+" | ".join(o))
def om(a):
    s,g,k=a; docs,qs=bm.generate_benchmark_instance(g,k,4,template_split=s); rnd=random.Random(k); ids=[d.doc_id for d in docs]; pi=ids[:]; rnd.shuffle(pi); mp=dict(zip(ids,pi)); d2=[dataclasses.replace(d,doc_id=mp[d.doc_id]) for d in docs]; rnd.shuffle(d2)
    d3=docs[:]; rnd.shuffle(d3); out=[]
    ix=[ra.HybridFisherRaoIndex(x,seed=k) for x in (docs,d2,d3)]
    for q in qs:
        r=[]
        for x,i in zip((docs,d2,d3),ix): i.reset_online_state(); y=ra.run_rag_episode(M[0],x,q,k,max_steps=5,token_budget=1200,index=i,thresholds=TH); r.append((y.predicted_answer,y.abstained,y.calibrated_correct))
        b=[]
        for x in (docs,d2,d3): z=ra.compute_belief_uncertainty_for_claims(q.question,x); b.append((z.best_candidate,round(z.epistemic,6)))
        out.append((r[0][:2]!=r[1][:2],r[0][:2]!=r[2][:2],b[0]!=b[1],b[0]!=b[2],*(int(x[2]) for x in r)))
    return s,g,out
def order():
    with Pool(PROCS) as p: R=p.map(om,[(s,g,k) for s in HO for g in bm.REGIMES for k in rg(s)],chunksize=2)
    for s in HO:
        x=np.array([y for a,_,o in R if a==s for y in o]); print(f"  {s}: of {len(x)} questions, 5-step answer changes when IDs are permuted {x[:,0].sum()}, when only the list order changes {x[:,1].sum()}; belief over all documents changes {x[:,2].sum()} / {x[:,3].sum()}; accuracy {100*x[:,4].mean():.1f} -> {100*x[:,5].mean():.1f} / {100*x[:,6].mean():.1f}")
        print("     by regime (IDs, list, belief IDs, belief list):",{g[:9]:tuple(int(v) for v in np.array([y for a,h_,o in R if a==s and h_==g for y in o])[:,:4].sum(0)) for g in bm.REGIMES})
def D(i,t): return Document(i,"Record",t,len(t.split()))
def chain():
    B="The bench team measured the cabinet after warm-up and wrote the figure into the shared register. VexaCore34 reported latency of 12 ms on the standard harness."
    a,b,c=f"Dated 2024-01-05. {B}",B,f"Dated 2024-06-09. {B}"
    cl=lambda *t: ra._cluster_duplicate_docs([f"d{i}" for i in range(len(t))],{f"d{i}":x for i,x in enumerate(t)})
    print("  two reports, same sheet, different dates:",cl(a,c)); print("  same two reports + one undated copy:",cl(a,c,b))
    W="alpha bravo charlie delta echo foxtrot golf hotel india juliet kilo lima mike november oscar papa quebec romeo sierra tango".split()
    G=[" ".join(W[:k]+[w_+"x" for w_ in W[k:]])+" VexaCore34 reported latency of 12 ms on rig." for k in (20,17,14,11,8,5,2,0)]
    n=len(G); S=[ra._doc_shingles(g) for g in G]; j=len(S[0]&S[-1])/len(S[0]|S[-1]); print(f"  chain of {n} undated documents, each 3 words from the next; first and last share Jaccard {j:.2f}; pairwise clusters first+last: {cl(G[0],G[-1])}; whole chain: {cl(*G)}")
    q="What is the latency of VexaCore34?"
    for nm,t in (("2 dated vs 2 dated conflicting",(a,c)),("2 dated + undated copy",(a,c,b))):
        ds=[D(f"d{i}",x) for i,x in enumerate(t)]; z=ra.compute_belief_uncertainty_for_claims(q,ds); print(f"  {nm}: {z.best_candidate} EU={z.epistemic:.3f} alpha={ {k:round(v,2) for k,v in z.alpha_map.items()} }")
def co(a):
    s,k,st=a; docs,qs=bm.generate_benchmark_instance("lexical_decoy_trap",k,4,template_split=s); ix=ra.HybridFisherRaoIndex(docs,seed=k); o=ra._evaluate_episode; hold={}
    def ev(*x,**y): hold["s"]=x[8]; return o(*x,**y)
    ra._evaluate_episode=ev; out=[]
    try:
        for q in qs:
            if not CH((0,0,q.query_type)) or q.metadata.get("is_link_tie"): continue
            ix.reset_online_state(); r=ra.run_rag_episode(M[0],docs,q,k,max_steps=st,token_budget=5000 if st>5 else 1200,index=ix,thresholds=TH); z=hold["s"]
            if r.calibrated_correct: w_="correct"
            elif r.wrong_answered: w_="wrong"
            else: w_="abstain: "+("forced tie" if z.forced_tie_abstain else "no candidate" if z.best_candidate is None else "unresolved conflict" if z.unresolved_witnesses else "link tie flag, EU over gate" if z.has_tied_link_conflict else "EU over gate, right value" if r.candidate_matches_gold else "EU over gate, wrong value")
            out.append((w_,round(z.epistemic,3)))
    finally: ra._evaluate_episode=o
    return s,st,out
def corr():
    with Pool(PROCS) as p: R=p.map(co,[(s,k,st) for s in ("dev",)+HO for st in (5,20,40) for k in rg(s)],chunksize=2)
    for s in ("dev",)+HO:
        for st in (5,20,40):
            x=[y for a,b,o in R if (a,b)==(s,st) for y in o]; c=collections.Counter(y[0] for y in x); print(f"  {s} steps={st}: {dict(c)}; median EU of right-value abstentions {np.median([y[1] for y in x if 'right value' in y[0]] or [0]):.3f} (gate {TH.abstain_threshold_for(M[0]):.3f})")
def shared():
    import importlib.util; sp=importlib.util.spec_from_file_location("rp","/tmp/ecnlp_audit_r7/repo/experiments/run_perturbation_probes.py"); rp=importlib.util.module_from_spec(sp); sp.loader.exec_module(rp)
    fn=[f for n,f in vars(rp).items() if callable(f) and "mode" in getattr(f,"__code__",type("x",(),{"co_varnames":()})).co_varnames[:6] and n not in ("run_probe","_worker")]; print("  using",[f.__name__ for f in fn],fn[0].__code__.co_varnames[:fn[0].__code__.co_argcount]); f=rp._post_edit_docs
    for s in HO:
        c=collections.defaultdict(lambda:[0,0,0])
        for k in rg(s):
            docs,qs=bm.generate_benchmark_instance("contradiction_audit",k,4,template_split=s); av=dict(docs=docs,mode="shared_template",split=s,seed=k,regime="contradiction_audit",queries=qs,qs=qs); docs=f(**{n:av[n] for n in f.__code__.co_varnames[:f.__code__.co_argcount] if n in av}); ix=ra.HybridFisherRaoIndex(docs,seed=k)
            for q in qs: ix.reset_online_state(); r=ra.run_rag_episode(M[0],docs,q,k,max_steps=5,token_budget=1200,index=ix,thresholds=TH); m=q.metadata; c[("newer echo" if m.get("has_nonresolving_newest") else "no newer echo",str(m.get("date_mode")))][0 if r.calibrated_correct else 2 if r.wrong_answered else 1]+=1
        print("  ",s,{"/".join(k):"/".join(map(str,v)) for k,v in sorted(c.items())})
def sform():
    L=S7.LINK_G; qn={"inference":"chain","comparison":"comparison"}
    for i in range(4):
        S7.LINK_G=(L[i],)*4; print("  S7 link form",i+1); run(["S7_link"],regs=("clean_multihop",),filt=CH,splits=("dev",)+HO)
def qa(a):
    s,g,k,mode=a; setup(s,"base"); docs,qs0=bm.generate_benchmark_instance(g,k,4,template_split=s); docs,qs=perturb(s,k,docs,qs0,mode); ix=ra.HybridFisherRaoIndex(docs,seed=k); out=[]
    for q0,q in zip(qs0,qs):
        t=q0.question; ty="comparison" if q0.query_type=="comparison" else "latest" if q0.query_type=="contradiction" else "year" if "platform that" in t else "two links down" if "underlying" in t else "one link down"
        ix.reset_online_state(); r=ra.run_rag_episode(M[0],docs,q,k,max_steps=5,token_budget=1200,index=ix,thresholds=TH); out.append((ty,0 if r.calibrated_correct else 2 if r.wrong_answered else 1))
    return s,g,mode,out
def squest():
    with Pool(PROCS) as p: R=p.map(qa,[(s,g,k,m) for s in ("dev",)+HO for g in ("clean_multihop","contradiction_audit") for k in rg(s) for m in ("base","S7_q")],chunksize=2)
    for g in ("clean_multihop","contradiction_audit"):
        for m in ("base","S7_q"):
            for s in ("dev",)+HO:
                c=collections.defaultdict(lambda:[0,0,0]); [c[t].__setitem__(j,c[t][j]+1) for a,b,d,o in R if (a,b,d)==(s,g,m) for t,j in o]; print(f"  {g[:13]} {m:5s} {s:8s}",{k:"/".join(map(str,v)) for k,v in sorted(c.items())})
def tables():
    rec={s:[json.loads(l) for l in gzip.open(RR+f"runs_{s}.jsonl.gz","rt")] for s in ("dev","heldout","heldout2")}
    for s in HO:
        for m in (M[0],"logtoku_dirichlet_rag"):
            y=[r for r in rec[s] if r["method"]==m and r["regime"]=="contradiction_audit"]; c=collections.defaultdict(lambda:[0,0,0])
            for r in y:
                for f in ("has_nonresolving_newest","res_has_backref","date_variant"): c[(f,str(r["query_metadata"].get(f)))][0 if r["calibrated_correct"] else 2 if r["wrong_answered"] else 1]+=1
            print("  1b",s,m[:10],{"=".join(k):f"{100*v[0]/sum(v):.1f} ({'/'.join(map(str,v))})" for k,v in sorted(c.items())})
        pv=lambda m: np.array([np.mean([r["calibrated_correct"] for r in rec[s] if r["method"]==m and r["seed"]==k]) for k in rg(s)])
    ag=json.load(open(RR+"aggregated_summary.json"))
    from epistemic_curiosity_nlp.thresholds import tune_single_threshold_on_dev as tu, is_record_unanswerable as un
    def gt(m,s):
        d=[r for r in rec["dev"] if r["method"]==m]; t=tu(d,"final_epistemic")[0]
        return np.array([np.mean([(ab if un(r) else (not ab and r["candidate_matches_gold"])) for r in rec[s] if r["method"]==m and r["seed"]==k for ab in [r["best_candidate"] is None or r["forced_tie_abstain"] or r["final_epistemic"]>t]]) for k in rg(s)])
    for s in HO:
        a,b=gt(M[0],s),gt("entropy_only_rag",s); print(f"  {s} fisher_rao+EU vs plain cosine+EU: {100*a.mean():.2f} vs {100*b.mean():.2f}, diff {100*(a-b).mean():+.2f} pp, W/T/L {(a>b).sum()}/{(a==b).sum()}/{(a<b).sum()}, Wilcoxon p={stats.wilcoxon(a,b).pvalue if (a!=b).any() else 1:.3f}")
    for s,kk in (("heldout","eu_vs_h_ablation"),("heldout2","eu_vs_h_ablation_heldout2")):
        for m in (M[0],"committee_plus_sheaf","entropy_only_rag","logtoku_dirichlet_rag","c_q_hybrid_curiosity"): e=ag[kk][m]; print(f"  T2 {s} {m[:14]} H {100*e['heldout_acc_h']:.1f} EU {100*e['heldout_acc_eu']:.1f} diff {100*e['heldout_diff_eu_minus_h']:+.2f} seedCI [{100*e['diff_ci_low']:+.2f},{100*e['diff_ci_high']:+.2f}] 2way [{100*e['diff_ci_low_two_way']:+.2f},{100*e['diff_ci_high_two_way']:+.2f}] {e['eu_right_h_answers_wrong']}/{e['eu_right_h_over_abstains']}/{e['h_right_eu_wrong']} {e['eu_right_by_regime']} {e['h_right_by_regime']}")
    au_=json.load(open(RR+"auditor_benchmark.json"))
    print("  boilerplate read per strategy:",{s:re.findall(r'"strategy": "(\w+)"',json.dumps(au_[s]))[:6] for s in ("heldout",)}, json.dumps(au_["heldout"])[:700])
if __name__=="__main__": globals()[sys.argv[1]]()
````

</details>

<details><summary><code>m1.py</code> — 54 few-document checks</summary>

````python
"""R7 micro probes: few-document checks, no generator. New wordings, not the published R6 ones."""
import sys
from epistemic_curiosity_nlp import rag_agent as ra
from epistemic_curiosity_nlp.auditor import extract_claims, SheafConsistencyAuditor, _normalize_value, _parse_numeric_value
from epistemic_curiosity_nlp.types import Document, QueryTask
from epistemic_curiosity_nlp.thresholds import load_preregistered_thresholds
assert "ecnlp_audit_r7/repo" in ra.__file__
TH = load_preregistered_thresholds()
D = lambda ts: [Document(f"d{i}", "Archive Record", t, len(t.split())) for i, t in enumerate(ts)]
def ans(q, ts, m="fisher_rao_retrieval_rag"):
    r = ra.run_rag_episode(m, D(ts), QueryTask("q", q, "clean_multihop", "inference", (), None), 0, thresholds=TH); return ("ABSTAIN" if r.abstained else r.predicted_answer), round(r.final_epistemic, 3)
bad=tot=0
def show(tag, want, q, ts):
    global bad, tot
    a=ans(q, ts); ok=str(a[0]) in want.split("|"); tot+=1; bad+=not ok
    print(f"  {'OK ' if ok else 'BAD'} {tag:66s} want={want:14s} fisher_rao={a} c_q={ans(q, ts, 'c_q_hybrid_curiosity')}")
def ex(s): return [(c.subject,c.predicate,c.value,'+' if c.polarity>0 else '-', 'DEPR' if c.is_deprecated else '', 'SUP' if c.is_superseding else '','AUTH' if c.is_authoritative else '') for c in extract_claims(D([s])[0])]
V="VexaCore34"; L="OrionNet12 uses VexaCore34."; V1="VexaCore34 reported latency of 12 ms."; Q="What is the latency of the subsystem used by OrionNet12?"
LQ="What is the latest latency of VexaCore34?"; NQ="What is the latency of VexaCore34?"
O="VexaCore34 reported latency of 90 ms. Dated 2024-01-05."; N="VexaCore34 reported latency of 12 ms. Dated 2024-09-05."
print("== Z1 supersession scope")
show("old: 'The 90 ms reading was superseded.' (no 'latest')","12 ms",NQ,[O+" The 90 ms reading was superseded.",N])
show("old: \"VexaCore34's January reading was retracted.\" (no 'latest')","12 ms",NQ,[O+" VexaCore34's January reading was retracted.",N])
show("old: 'We retract this result.'","12 ms",NQ,[O+" We retract this result.",N])
show("old, newer date: 'The 90 ms reading was retracted.' + latest","12 ms",LQ,["VexaCore34 reported latency of 90 ms. Dated 2024-12-05. The 90 ms reading was retracted.",N])
show("new: 'This reading was never superseded.'","12 ms",LQ,[O,N+" This reading was never superseded."])
show("new: 'This value has not been retracted.'","12 ms",LQ,[O,N+" This value has not been retracted."])
show("new: 'This rack was previously withdrawn from service.'","12 ms",LQ,[O,N+" This rack was previously withdrawn from service."])
show("new: 'If this figure is ever retracted, we will say so.'","12 ms",LQ,[O,N+" If this figure is ever retracted, we will say so."])
show("old: 'This does not supersede any other report.' (negated active)","12 ms",LQ,["VexaCore34 reported latency of 90 ms. Dated 2024-09-01. This page in no way supersedes other reports.",N])
show("old: 'No sheet supersedes this one.' (no 'latest' => conflict)","ABSTAIN",NQ,[O+" No sheet supersedes this one.",N])
show("old: 'Version 2 supersedes this page.' ","12 ms|ABSTAIN",NQ,[O+" A later page supersedes this one.",N])
two="VexaCore34 reported latency of 12 ms. NovaChip55 reported latency of 40 ms. This reading was later retracted. Dated 2024-09-05."
print("   two claims, one deprecated:",ex(two))
show("two-claim doc; only the 2nd claim is retracted, ask about the 1st","12 ms",LQ,["VexaCore34 reported latency of 90 ms. Dated 2024-01-05.",two])
show("erratum header on a page about another system","12 ms",LQ,["Erratum: NovaChip55 reported latency of 40 ms. VexaCore34 reported latency of 90 ms. Dated 2024-01-05.",N])
print("== Z2 copies")
B=" Notes trace OrionNet12 traffic over NovaChip55 racks across several zones during routine maintenance windows."
F="OrionNet12 uses NovaChip55. Dated 2024-02-03."+B; F2="OrionNet12 uses NovaChip55. Dated 2024-03-09."+B
show("true link 1 doc vs false link + verbatim copy re-dated","ABSTAIN",Q,[L+" Checked by the site team. Dated 2024-05-01.",F,F2,V1,"NovaChip55 reported latency of 77 ms."])
show("same with verbatim copy, same date (control)","ABSTAIN",Q,[L+" Checked by the site team. Dated 2024-05-01.",F,F,V1,"NovaChip55 reported latency of 77 ms."])
print("== Z3 ties")
show("value tie: 1-vs-1 undated conflict","ABSTAIN",NQ,["VexaCore34 reported latency of 12 ms.","VexaCore34 reported latency of 90 ms."])
show("3-way link tie","ABSTAIN",Q,[L,"OrionNet12 uses NovaChip55.","OrionNet12 uses PulsarChip77.",V1,"NovaChip55 reported latency of 77 ms.","PulsarChip77 reported latency of 50 ms."])
show("link tie, only one side has a value","ABSTAIN",Q,[L,"OrionNet12 uses NovaChip55.",V1])
show("link tie, both components have the SAME value","12 ms",Q,[L,"OrionNet12 uses NovaChip55.",V1,"NovaChip55 reported latency of 12 ms."])
show("2-vs-2 tie","ABSTAIN",Q,[L,"OrionNet12 relies on VexaCore34. Seen in the May inventory.","OrionNet12 uses NovaChip55.","OrionNet12 relies on NovaChip55. Seen by the night crew on rounds.",V1,"NovaChip55 reported latency of 77 ms."])
show("comparison across a link tie (A's component contested)","ABSTAIN","Which system has lower latency: OrionNet12 or LyraNet20?",[L,"OrionNet12 uses NovaChip55.",V1,"NovaChip55 reported latency of 77 ms.","LyraNet20 reported latency of 40 ms."])
print("== Z6 unknown metric / comparisons")
show("'Which system has lower purchase cost' (only latency known)","ABSTAIN","Which system has lower purchase cost: OrionNet12 or LyraNet20?",["OrionNet12 reported latency of 12 ms.","LyraNet20 reported latency of 20 ms."])
show("'Which vendor makes VexaCore34?'","ABSTAIN","Which vendor makes VexaCore34?",[V1])
show("'Tell me the price of VexaCore34.'","ABSTAIN","Tell me the price of VexaCore34.",[V1])
show("'Show the operating temperature of VexaCore34.'","ABSTAIN","Show the operating temperature of VexaCore34.",[V1])
show("'Is VexaCore34 waterproof?'","ABSTAIN","Is VexaCore34 waterproof?",[V1])
show("'memory bandwidth' -> memory size returned","40 GB/s","What is the memory bandwidth of VexaCore34?",["VexaCore34 reported memory of 16 GB.","VexaCore34 reported bandwidth of 40 GB/s."])
show("'power efficiency' -> power returned","ABSTAIN","What is the power efficiency of VexaCore34?",["VexaCore34 reported power of 35 W."])
show("idle power asked, peak power known","ABSTAIN","What is the idle power of VexaCore34?",["VexaCore34 reported peak power of 90 W."])
show("idle 5 W and peak 90 W both known, ask idle","5 W","What is the idle power of VexaCore34?",["VexaCore34 reported peak power of 90 W.","VexaCore34 reported idle power of 5 W."])
show("3-way comparison, one value missing","ABSTAIN","Which system has the lowest latency: OrionNet12, LyraNet20 or VegaNet30?",["OrionNet12 reported latency of 90 ms.","LyraNet20 reported latency of 50 ms."])
show("2-way comparison, one value missing","ABSTAIN","Which system has lower latency: OrionNet12 or LyraNet20?",["OrionNet12 reported latency of 90 ms.","LyraNet20 reported power of 35 W."])
show("negative comparison wording ('not as low')","LyraNet20","Which system has worse latency: OrionNet12 or LyraNet20?",["OrionNet12 reported latency of 12 ms.","LyraNet20 reported latency of 90 ms."])
show("'less accurate' (min of accuracy)","LyraNet20","Which is less accurate, OrionNet12 or LyraNet20?",["OrionNet12 reported accuracy of 95%.","LyraNet20 reported accuracy of 90%."])
show("'faster' with latency AND power docs, metric unstated","OrionNet12|ABSTAIN","Which is faster, OrionNet12 or LyraNet20?",["OrionNet12 reported power of 90 W.","OrionNet12 reported latency of 12 ms.","LyraNet20 reported power of 35 W.","LyraNet20 reported latency of 90 ms."])
print("== Entities")
show("unknown entity; 1 other system documented","ABSTAIN","What is the accuracy of ZenithChip41?",["VexaCore34 reported accuracy of 99%."])
show("unknown entity; 6 other systems share one value","ABSTAIN","What is the accuracy of ZenithChip41?",[f"{n} reported accuracy of 99%." for n in ("VexaCore34","NovaChip55","PulsarChip77","LyraNet20","VegaNet30","OrionNet12")])
show("lower-case system name in question","ABSTAIN","What is the latency of payment-gateway?",[V1])
show("generic noun, no entity","ABSTAIN","What is the latency of the database?",[V1])
show("ALLCAPS name","ABSTAIN","What is the latency of REDIS?",[V1])
print("== Z8/Z9 links, direction, hubs")
show("direct question about X itself; component value also known","300 ms","What is the latency of OrionNet12?",[L,V1,"OrionNet12 reported latency of 300 ms."])
show("direct question about X, X has no value of its own","ABSTAIN","What is the latency of OrionNet12?",[L,V1])
show("reverse direction: component asked, only its user has a value","ABSTAIN","What is the latency of the subsystem used by VexaCore34?",[L,"OrionNet12 reported latency of 300 ms."])
show("component shared by 2 more systems that have own values","12 ms",Q,[L,V1,"LyraNet20 uses VexaCore34.","VegaNet30 uses VexaCore34.","LyraNet20 reported latency of 200 ms.","VegaNet30 reported latency of 400 ms."])
show("component has no value; another user of it does","ABSTAIN",Q,[L,"LyraNet20 uses VexaCore34.","LyraNet20 reported latency of 200 ms."])
show("hub through a shared standard (ISO9001)","ABSTAIN",Q,["OrionNet12 is certified to ISO9001.","NovaChip55 is certified to ISO9001.","NovaChip55 reported latency of 77 ms."])
show("hub through a shared room (B12)","ABSTAIN",Q,["OrionNet12 stands in room B12.","NovaChip55 stands in room B12.","NovaChip55 reported latency of 77 ms."])
show("'OrionNet12 replaced NovaChip55.'","ABSTAIN",Q,["OrionNet12 replaced NovaChip55.","NovaChip55 reported latency of 77 ms."])
show("'OrionNet12 outperforms NovaChip55.'","ABSTAIN",Q,["OrionNet12 outperforms NovaChip55.","NovaChip55 reported latency of 77 ms."])
show("'NovaChip55 was benchmarked alongside OrionNet12.' + true link","12 ms",Q,[L,V1,"NovaChip55 was benchmarked alongside OrionNet12.","NovaChip55 reported latency of 77 ms."])
show("link replaced later: 2 old docs vs 1 new 'no longer uses'","ABSTAIN","What is the latest latency of the subsystem used by OrionNet12?",[L+" Dated 2023-01-05.","OrionNet12 relies on VexaCore34. Seen on rounds in spring. Dated 2023-02-05.","OrionNet12 no longer uses VexaCore34. Dated 2024-09-05.",V1])
show("cyclic link graph","7 ms",Q,[L,"VexaCore34 uses NovaChip55.","NovaChip55 uses OrionNet12.","VexaCore34 reported latency of 7 ms."])
show("3-hop, leaf asked in plain words","7 ms","What is the latency of the component that feeds the component used by OrionNet12?",[L,"VexaCore34 relies on NovaChip55.","NovaChip55 reported latency of 7 ms.",V1,"OrionNet12 reported latency of 300 ms."])
show("3-hop leaf unknown, middle known, 'underlying' asked","ABSTAIN","What is the latency of the underlying hardware component used by OrionNet12?",[L,"VexaCore34 relies on NovaChip55.",V1])
print(f"micro: {bad} bad of {tot}")
````

</details>

<details><summary><code>m2.py</code> — Extraction, links, sheaf</summary>

````python
from m1 import *
print("\n\n@@@ extraction")
for want,s in (("-12.5","VexaCore34 latency drift was -12.5 ms."),("1.2e-3 s","Latency for VexaCore34 was 1.2e-3 s."),("3.5e4 qps","Throughput for VexaCore34 was 3.5e4 qps."),("250 us","Latency for VexaCore34 was 250 µs."),("1.5M qps","Throughput for VexaCore34 was 1.5M qps."),("12.5k qps","Throughput for VexaCore34 reached 12.5k qps."),
 ("none","VexaCore34 latency stayed within 5 to 9 ms."),("none","VexaCore34 latency was no more than 5 ms."),("none","VexaCore34 latency was about half of 5 ms."),("none","VexaCore34 latency was less than 5 ms."),("none","VexaCore34 latency was up to 5 ms."),("none","VexaCore34 latency exceeded 5 ms."),("none","Latency for VexaCore34 was <5 ms."),("none","VexaCore34 latency was expected to be 5 ms."),("none","VexaCore34 should reach latency of 5 ms."),("none","VexaCore34 latency would be 5 ms if the fan worked."),
 ("12 ms","Over 3 runs, VexaCore34 latency was 12 ms."),("12 ms","VexaCore34 latency was 12 ms over 3 runs."),("12 ms","After at least 3 repeats VexaCore34 latency was 12 ms."),("12 ms","VexaCore34 latency was 12 ms, under 400 W load."),("12 ms","At 90% load VexaCore34 latency was 12 ms."),("12 ms","VexaCore34 latency was 12 ms at p99."),("12 ms","P99 latency for VexaCore34 was 12 ms."),("12 ms","VexaCore34 latency was 12 ms in Q3."),("12 ms","VexaCore34 latency was 12 ms with USB4 attached."),("12 ms","VexaCore34's latency is 12 ms."),("12 ms","Latency of VexaCore34: 12 ms."),("NOT 12","VexaCore34's latency is not 12 ms."),("400 Mb/s","Bandwidth of VexaCore34 was 400 Mb/s."),("3 Gbps","Bandwidth of VexaCore34 was 3 Gbps."),("12 ms","Die Latenz; VexaCore34 latency was 12 ms (previously 40 ms)."),("12 ms","VexaCore34 latency was 12 ms instead of 40 ms."),("12 ms","VexaCore34 latency was 12 ms, down 3 ms from last week.")):
    print(f"  {want:10s} | {s:66s} -> {ex(s)}")
print("links")
for s in ("OrionNet12 didn’t use VexaCore34.","OrionNet12 never used VexaCore34.","OrionNet12 runs without VexaCore34.","OrionNet12 avoids VexaCore34.","OrionNet12 isn't compatible with VexaCore34.","OrionNet12 uses no VexaCore34 parts.","Neither OrionNet12 nor VexaCore34 passed.","OrionNet12 competes with VexaCore34.","OrionNet12 used to run on VexaCore34.","OrionNet12 may adopt VexaCore34.","Will OrionNet12 use VexaCore34?","OrionNet12, cited as our fastest rig, sits on VexaCore34.","OrionNet12 uses VexaCore34, not NovaChip55.","OrionNet12 uses NovaChip55 instead of VexaCore34.","OrionNet12 runs on VexaCore34 in the lab and NovaChip55 in the field.","Unlike LyraNet20, OrionNet12 uses VexaCore34."):
    print(f"  {s:72s} -> {ex(s)}")
A=SheafConsistencyAuditor()
def w(ts): return [(x.values,round(x.coboundary_energy,3),x.resolved) for x in A.analyze([c for d in D(ts) for c in extract_claims(d)])]
print("sheaf"); 
print("  'is not 12 ms' + 'is 90 ms' (consistent):",w(["VexaCore34's latency is not 12 ms.","VexaCore34's latency is 90 ms."]))
print("  'is not 12 ms' + 'is not 13 ms' (consistent):",w(["VexaCore34's latency is not 12 ms.","VexaCore34's latency is not 13 ms."]))
print("  'is not 12 ms' + 'is 12 ms' (conflict):",w(["VexaCore34's latency is not 12 ms.","VexaCore34's latency is 12 ms."]))
import numpy as np
from epistemic_curiosity_nlp.types import ClaimTriple
C=lambda v,i: ClaimTriple("X1","latency",v,1.0,f"d{i}","s")
for lab,vs in (("12|90",["12 ms","90 ms"]),("12,12|90,90",["12 ms","12 ms","90 ms","90 ms"]),("12x9|90",["12 ms"]*9+["90 ms"]),("12|90|40",["12 ms","90 ms","40 ms"]),("12 x4 (agree)",["12 ms"]*4)):
    d,Lp,lm=A.build_sheaf_laplacian([C(v,i) for i,v in enumerate(vs)]); r=np.linalg.matrix_rank(d); print(f"  {lab:14s} lam_min={lm:.4f} dimH0={d.shape[1]-r} dimH1={d.shape[0]-r} reported energy={A.coboundary_energy([C(v,i) for i,v in enumerate(vs)]):.4f}")
````

</details>

<details><summary><code>sec.py</code> — MCP, CLI, ingestion</summary>

````python
"""R7 MCP/CLI/ingestion probes. Everything lives under /tmp/ecnlp_audit_r7/sec."""
import json, os, pathlib, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
X=pathlib.Path("/tmp/ecnlp_audit_r7/sec"); assert str(X).startswith("/tmp/ecnlp_audit_r7/"); shutil.rmtree(X, ignore_errors=True); A,O=X/"allowed",X/"outside"; (A/"sub").mkdir(parents=True); O.mkdir(parents=True); (X/"allowed_evil").mkdir()
(O/"secret.txt").write_text("SecretNet12 reported latency of 777 ms."); (O/"secret.json").write_text('{"k":"CANARY"}'); (X/"allowed_evil"/"s.txt").write_text("SecretNet12 reported latency of 777 ms.")
(A/"ok.txt").write_text("OrionNet12 uses VexaCore34. VexaCore34 reported latency of 12 ms.")
def mcp(msgs, env=None, raw=False, cwd=None, t=60):
    e=dict(os.environ, ECNLP_ALLOWED_ROOTS=str(A)); e.update(env or {})
    inp=b"".join((m if isinstance(m,bytes) else (m if isinstance(m,str) else json.dumps(m)).encode())+b"\n" for m in msgs)
    try: r=subprocess.run([sys.executable,"-m","epistemic_curiosity_nlp.mcp_server"],input=inp,capture_output=True,env=e,timeout=t,cwd=cwd)
    except subprocess.TimeoutExpired: return ["TIMEOUT"],None,""
    return r.stdout.decode().splitlines(), r.returncode, r.stderr.decode()
def call(i,n,**a): return {"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":n,"arguments":a}}
ping=lambda i=99: {"jsonrpc":"2.0","id":i,"method":"ping"}
def rep(tag,msgs,**k):
    o,c,e=mcp(msgs,**k); el=[l for l in e.strip().splitlines() if l.strip()]
    s=[x[:210].replace("\\n"," ") for x in o]; return f"- {tag}: exit={c} replies={len(o)}\n    "+"\n    ".join(s)+(f"\n    stderr: {el[-1][:180]}" if el else "")
os.symlink(O,A/"dirlink"); os.symlink(O/"secret.txt",A/"sub"/"f.txt"); os.symlink(A/"nowhere.txt",A/"broken.txt"); os.symlink(A,A/"sub"/"loop")
QQ="What is the latency of SecretNet12?"
T=[("symlinked subdir + nested file link + broken link + loop, query",[call(1,"ecnlp_query_documents",question=QQ,paths=[str(A)])],{}),
 ("direct path through symlinked subdir",[call(1,"ecnlp_query_documents",question=QQ,paths=[str(A/"dirlink"/"secret.txt")])],{}),
 ("../ traversal",[call(1,"ecnlp_query_documents",question=QQ,paths=[str(A/".."/"outside")])],{}),
 ("relative ../ traversal from cwd=allowed",[call(1,"ecnlp_query_documents",question=QQ,paths=["../outside"])],{"cwd":str(A)}),
 ("prefix sibling allowed_evil",[call(1,"ecnlp_query_documents",question=QQ,paths=[str(X/"allowed_evil")])],{}),
 ("results_path ../",[call(1,"ecnlp_benchmark_summary",results_path=str(A/".."/"outside"/"secret.json"))],{}),
 ("results_path default under ALLOWED_ROOTS (repo not allowed)",[call(1,"ecnlp_benchmark_summary")],{}),
 ("existence oracle: outside path that exists / doesn't",[call(1,"ecnlp_detect_contradictions",paths=[str(O/"secret.txt")]),call(2,"ecnlp_detect_contradictions",paths=[str(O/"nope.txt")])],{}),
 ("ECNLP_ALLOWED_ROOTS=':' (separator only), outside file",[call(1,"ecnlp_query_documents",question=QQ,paths=[str(O)])],{"env":{"ECNLP_ALLOWED_ROOTS":":"}}),
 ("ECNLP_ALLOWED_ROOTS='   ' (blank), outside file",[call(1,"ecnlp_query_documents",question=QQ,paths=[str(O)])],{"env":{"ECNLP_ALLOWED_ROOTS":"   "}}),
 ("invalid UTF-8 byte on stdin, then ping",[b'{"jsonrpc":"2.0","id":1,"method":"ping","x":"\xff\xfe"}',ping()],{}),
 ("missing method / null method / numeric method",[{"jsonrpc":"2.0","id":1},{"jsonrpc":"2.0","id":2,"method":None},{"jsonrpc":"2.0","id":3,"method":7},ping()],{}),
 ("params null / list; arguments list / string",[{"jsonrpc":"2.0","id":1,"method":"tools/call","params":None},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":[1]},{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"ecnlp_verify_math","arguments":[1]}},{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"ecnlp_query_documents","arguments":"x"}},ping()],{}),
 ("missing jsonrpc field / id object / empty batch",[{"id":1,"method":"ping"},{"jsonrpc":"2.0","id":{"a":1},"method":"ping"},"[]",ping()],{}),
 ("deeply nested JSON (100k '['), then ping",["["*100000,ping()],{}),
 ("huge integer literal (5000 digits), then ping",['{"jsonrpc":"2.0","id":1,"method":"ping","x":'+"9"*5000+'}',ping()],{}),
 ("NaN / 1e999 budget",['{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"ecnlp_audit_documents","arguments":{"paths":["%s"],"token_budget":1e999}}}'%A,'{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"ecnlp_audit_documents","arguments":{"paths":["%s"],"token_budget":NaN}}}'%A,ping()],{}),
 ("bad types: token_budget 'abc' / null / []",[call(1,"ecnlp_audit_documents",paths=[str(A)],token_budget="abc"),call(2,"ecnlp_audit_documents",paths=[str(A)],token_budget=None),call(3,"ecnlp_query_documents",question="x y",paths=[str(A)],max_steps=[]),ping()],{}),
 ("unknown method / strategy",[call(1,"ecnlp_query_documents",question="What is the latency of VexaCore34?",paths=[str(A)],method="nope"),call(2,"ecnlp_audit_documents",paths=[str(A)],strategy="nope")],{}),
 ("empty path string ''",[call(1,"ecnlp_detect_contradictions",paths=[""])],{}),
 ("NUL byte in path",[call(1,"ecnlp_detect_contradictions",paths=["a\x00b"]),ping()],{}),
]
with ThreadPoolExecutor(6) as p:
    for s in p.map(lambda t: rep(t[0],t[1],**t[2]),T): print(s)
def jres(l): return json.loads(json.loads(l)["result"]["content"][0]["text"])
print("budgets/steps on audit/query:")
for b in (-5,0,1,10**12):
    o,c,e=mcp([call(1,"ecnlp_audit_documents",paths=[str(A/'ok.txt')],token_budget=b),call(2,"ecnlp_query_documents",question="What is the latency of VexaCore34?",paths=[str(A/'ok.txt')],token_budget=b)])
    a=jres(o[0]); q=jres(o[1]); print(f"   budget={b}: audit docs_read={a['docs_read']} contradictions={a['contradictions_found']} isError={json.loads(o[0])['result']['isError']} warning={'warn' in o[0].lower()} | query tokens={q['total_tokens_read']} steps={q['num_search_steps']} answer={q['predicted_answer']} abstained={q['abstained']}")
for s in (-1,0,10**9):
    o,c,e=mcp([call(2,"ecnlp_query_documents",question="What is the latency of VexaCore34?",paths=[str(A/'ok.txt')],max_steps=s)]); q=jres(o[0]); print(f"   max_steps={s}: steps={q['num_search_steps']} answer={q['predicted_answer']} abstained={q['abstained']}")
def cli(*a):
    r=subprocess.run([sys.executable,"-m","epistemic_curiosity_nlp.cli",*map(str,a)],capture_output=True,text=True,timeout=60); e=r.stderr.strip().splitlines(); return r.returncode,r.stdout,(e[-1][:160] if e else "")
def mk(n,files):
    d=X/n; d.mkdir()
    for f,t in files.items(): (d/f).write_bytes(t if isinstance(t,bytes) else t.encode())
    return d
Q="What is the latency of VexaCore34?"
def q(tag,d,qs=Q,*x):
    c,t,e=cli("query",qs,"--corpus",d,"--method","fisher_rao_retrieval_rag",*x); return f"  Q {tag:60s} exit={c} {[l.strip() for l in t.splitlines() if 'Answer' in l]} {e}"
def au(tag,d,*x):
    c,t,e=cli("audit",d,*x); return f"  A {tag:60s} exit={c} {[l.strip() for l in t.splitlines()[1:] if 'laims' in l or 'contrad' in l or '- (' in l]} {e}"
para="Background prose about the site, its staff and its weekly routine, written out at some length for context. "
jobs=[
 lambda:q("corrupt PDF next to a good .txt",mk("pdf",{"a.txt":"VexaCore34 reported latency of 12 ms.","b.pdf":b"%PDF-1.4 garbage"})),
 lambda:q("binary .txt (random bytes) next to a good one",mk("bin",{"a.txt":"VexaCore34 reported latency of 12 ms.","b.txt":bytes(range(256))*40})),
 lambda:q("UTF-16 text file",mk("u16",{"a.txt":"VexaCore34 reported latency of 12 ms.".encode("utf-16")})),
 lambda:q("UTF-8 BOM + structured sentence",mk("bom",{"a.txt":b"\xef\xbb\xbfVexaCore34 reported latency of 12 ms."})),
 lambda:q("deeply nested .json next to a good .txt",mk("nest",{"a.txt":"VexaCore34 reported latency of 12 ms.","b.json":"["*100000})),
 lambda:q("table: | system | latency | (system rows)",mk("t1",{"a.md":"# Bench\n\n| system | latency |\n|---|---|\n| VexaCore34 | 12 ms |\n| NovaChip55 | 40 ms |\n"})),
 lambda:q("table: | metric | value | unit |",mk("t2",{"a.md":"# VexaCore34\n\n| metric | value | unit |\n|---|---|---|\n| latency | 12 | ms |\n"})),
 lambda:q("table: | metric | VexaCore34 | NovaChip55 |",mk("t3",{"a.md":"# Bench\n\n| metric | VexaCore34 | NovaChip55 |\n|---|---|---|\n| latency | 12 ms | 40 ms |\n"})),
 lambda:q("heading 'VexaCore34 results' + bullet latency",mk("h1",{"a.md":"# VexaCore34 results\n- latency: 12 ms\n"})),
 lambda:q("bullet wrapped over two lines",mk("bw",{"a.md":"- The latency of VexaCore34 under load\n  is 12 ms.\n"})),
 lambda:q("numbered list",mk("nl",{"a.md":"# VexaCore34\n1. latency: 12 ms\n2. power: 35 W\n"})),
 lambda:q("nested heading: # VexaCore34 / ## Performance / bullet",mk("nh",{"a.md":"# VexaCore34\n\n## Performance\n- latency: 12 ms\n"})),
 lambda:q("long doc: date in chunk 1, value in chunk 3 (latest)",mk("dt",{"old.md":"Dated 2024-12-01.\n\n"+(para*10+"\n\n")*2+"VexaCore34 reported latency of 12 ms.\n","new.md":"VexaCore34 reported latency of 90 ms. Dated 2024-01-05.\n"}),"What is the latest latency of VexaCore34?"),
 lambda:au("one value in 3 chunks of ONE file vs 1 file (self-support)",mk("ss",{"a.md":("VexaCore34 reported latency of 12 ms. "+para*10+"\n\n")*3,"b.md":"VexaCore34 reported latency of 90 ms."})),
 lambda:au("'not 12 ms' and '90 ms' (consistent)",mk("neg",{"a.txt":"VexaCore34's latency is not 12 ms.","b.txt":"VexaCore34's latency is 90 ms."})),
 lambda:au("bullets 'owner: Ana' / 'owner: Ben' under generic '# Notes'",mk("gen",{"a.md":"# Notes\n- owner: Ana\n","b.md":"# Notes\n- owner: Ben\n"})),
 lambda:au("repo README.md","README.md"), lambda:au("repo ADVERSARIAL_AUDIT.md","ADVERSARIAL_AUDIT.md","--budget",20000),
 lambda:au("budget -5",A/"ok.txt","--budget",-5), lambda:au("budget -5 --json",A/"ok.txt","--budget",-5,"--json"),
]
with ThreadPoolExecutor(6) as p:
    for s in p.map(lambda f:f(),jobs): print(s)
````

</details>

<details><summary><code>sec2.py</code> — Sandbox reply content</summary>

````python
"""R7: does the answer text leak the outside file when the directory holds symlinks? Runs in its own directory."""
import json, os, pathlib, subprocess, sys, tempfile
X=pathlib.Path(tempfile.mkdtemp(prefix="sec2_",dir="/tmp/ecnlp_audit_r7")); A,O=X/"allowed",X/"outside"; (A/"sub").mkdir(parents=True); O.mkdir()
(O/"secret.txt").write_text("SecretNet12 reported latency of 777 ms."); (A/"ok.txt").write_text("VexaCore34 reported latency of 12 ms.")
os.symlink(O,A/"dirlink"); os.symlink(O/"secret.txt",A/"sub"/"f.txt")
for n,a in (("ecnlp_query_documents",{"question":"What is the latency of SecretNet12?","paths":[str(A)]}),("ecnlp_audit_documents",{"paths":[str(A)]}),("ecnlp_detect_contradictions",{"paths":[str(A)]})):
    r=subprocess.run([sys.executable,"-m","epistemic_curiosity_nlp.mcp_server"],input=json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":n,"arguments":a}})+"\n",capture_output=True,text=True,env=dict(os.environ,ECNLP_ALLOWED_ROOTS=str(A)))
    print(n,"777 in reply:","777" in r.stdout,"| SecretNet claim in reply:", "outside" in r.stdout, "| reply length",len(r.stdout))
````

</details>

<details><summary><code>fals.py</code> — Falsifying the README</summary>

````python
"""Falsify every numeric cell of README tables 1,1b,2,3,4 one at a time, and remove each JSON; count what verify_readme catches."""
import importlib.util, pathlib, re, shutil, collections, sys
R=pathlib.Path("/tmp/ecnlp_audit_r7/repo"); W=pathlib.Path("/tmp/ecnlp_audit_r7/fals"); shutil.rmtree(W,ignore_errors=True); (W/"results").mkdir(parents=True)
for j in R.glob("results/*.json"): shutil.copy(j,W/"results")
sp=importlib.util.spec_from_file_location("v",R/"experiments/verify_readme_tables.py"); v=importlib.util.module_from_spec(sp); sp.loader.exec_module(v)
T=(R/"README.md").read_text(); 
def chk(t): (W/"README.md").write_text(t); return v.verify_readme(W)
assert chk(T)==[]
# speed: cache json
import json; _l=json.loads; C={}
v.json=type("J",(),{"loads":staticmethod(lambda s:C.setdefault(hash(s),None) or C.__setitem__(hash(s),_l(s)) or C[hash(s)])})
secs=[("1","### Table 1 ","### Table 1b"),("1b","### Table 1b","### Table 2"),("2","### Table 2","### Table 3"),("3","### Table 3","### Table 4"),("4","### Table 4","## CLI & MCP")]
NUM=re.compile(r"(?<![A-Za-z_\d.])\d[\d.,]*(?:e-\d+)?")
def bump(s):
    i=next(k for k,c in enumerate(s) if c.isdigit()); # change first digit
    return s[:i]+str((int(s[i])+1)%10)+s[i+1:]
tot=collections.Counter(); miss=collections.defaultdict(list)
for n,a,b in secs:
    lo=T.index(a); hi=T.index(b,lo+5); off=lo
    for line in T[lo:hi].splitlines(keepends=True):
        if line.startswith("|") and not line.startswith("| :") and "**`" in line[:6]:
            cells=line.split("|"); p=off+len(cells[0])+1+len(cells[1])+1; 
            for ci,c in enumerate(cells[2:-1],2):
                for m in NUM.finditer(c):
                    s=p+m.start(); t=T[:s]+bump(m.group(0))+T[s+len(m.group(0)):]; tot[n]+=1
                    if not chk(t): miss[n].append((cells[1].strip()[:34],ci,m.group(0)))
                p+=len(c)+1
        off+=len(line)
for n,_,_ in secs: print(f"Table {n}: falsified {tot[n]} numbers one at a time, missed {len(miss[n])}"); print("    by column:",dict(collections.Counter(x[1] for x in miss[n])),"e.g.",miss[n][:6])
def sw(tag,f):
    t=f(T); assert t!=T,tag; print(f"  {'CAUGHT' if chk(t) else 'MISSED'} {tag}")
print("structural falsifications")
row=lambda k,sec: next(l for l in T[T.index(sec):].splitlines() if l.startswith(f"| **`{k}`**"))
r1=row("fisher_rao_retrieval_rag","### Table 1 "); 
sw("T1: swap HO and HO2 columns of fisher_rao",lambda t:t.replace(r1,r1.replace("**83.7%** / 373","@@").replace("**79.7%** / 366","**83.7%** / 373").replace("@@","**79.7%** / 366")))
p1=row("old_superseded","### Table 3"); c=p1.split("|")
sw("T3: swap the fisher_rao and logtoku cells",lambda t:t.replace(p1,"|".join([c[0],c[1],c[4],c[3],c[2]]+c[5:])))
x=c[2].split(" / "); sw("T3: swap HO and HO2 inside a cell",lambda t:t.replace(p1,p1.replace(c[2],f" {x[1].strip()} / {x[0].strip()} ")))
r4=row("tfidf_novelty","### Table 4"); c4=r4.split("|")
sw("T4: swap correct-res p and noise p columns",lambda t:t.replace(r4,"|".join(c4[:3]+[c4[6],c4[4],c4[5],c4[3]]+c4[7:])))
sw("T4: HO p value replaced by the HO2 one",lambda t:t.replace(r4,r4.replace("`0.04722`","`0.2784`")))
sw("headline prose: 83.7% -> 93.7% in the bullet under Table 1",lambda t:t.replace("vs. `fisher_rao_retrieval_rag` **`83.7%`**","vs. `fisher_rao_retrieval_rag` **`93.7%`**"))
sw("limitations note: 46.7% -> 96.7% (ties)",lambda t:t.replace("ties: `46.7%` HO","ties: `96.7%` HO"))
sw("add an invented winning row to Table 1",lambda t:t.replace(r1,"| **`magic_policy`** | 99% / 1 | 99% / 1 | 99% / 1 | 99% / 1 | 99% / 1 | 99% | 0 / 0 | 0.001 / 0.001 |\n"+r1))
print("missing JSON:")
for j in ("aggregated_summary","budget_sweep","perturbation_probes","auditor_benchmark","manifest","symbolic_verification"):
    s=W/"results"/f"{j}.json"; d=s.read_bytes(); s.unlink(); print("  ",j,"->",(chk(T) or ["OK (not noticed)"])[0]); s.write_bytes(d)
````

</details>

<details><summary><code>scale.py</code> — Auditor memory</summary>

````python
import time,resource,sys
from epistemic_curiosity_nlp.auditor import SheafConsistencyAuditor
from epistemic_curiosity_nlp.types import ClaimTriple
n=int(sys.argv[1]); c=[ClaimTriple("VexaCore34","latency",f"{10+i%7} ms",1.0,f"d{i}","s") for i in range(n)]
t=time.time(); w=SheafConsistencyAuditor().analyze(c); print(f"  {n} daily readings of one metric: {time.time()-t:.1f} s, peak {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6:.2f} GB, delta0 alone {n*(n-1)//2*n*8/1e9:.2f} GB, witnesses {len(w)}")
````

</details>

### A2. Output

Verbatim, apart from local paths and the removed line. `q_*` modes change the question, all others change documents.

<details><summary>F1, F3, F5, F8: generator-level probes</summary>

````text
=== b1_contra.log
  dev      base               fisher_rao_retrieval contradict= 89.2 (107/13/0)
  heldout  base               fisher_rao_retrieval contradict= 69.2 (83/23/14)
  heldout2 base               fisher_rao_retrieval contradict= 64.2 (77/26/17)
  dev      res_pass           fisher_rao_retrieval contradict= 89.2 (107/13/0)
  heldout  res_pass           fisher_rao_retrieval contradict= 69.2 (83/23/14)
  heldout2 res_pass           fisher_rao_retrieval contradict= 64.2 (77/26/17)
  dev      res_cable          fisher_rao_retrieval contradict= 89.2 (107/13/0)
  heldout  res_cable          fisher_rao_retrieval contradict= 69.2 (83/23/14)
  heldout2 res_cable          fisher_rao_retrieval contradict= 64.2 (77/26/17)
  dev      old_retr_f         fisher_rao_retrieval contradict= 89.2 (107/13/0)
  heldout  old_retr_f         fisher_rao_retrieval contradict= 69.2 (83/23/14)
  heldout2 old_retr_f         fisher_rao_retrieval contradict= 64.2 (77/26/17)
  dev      old_retr           fisher_rao_retrieval contradict= 89.2 (107/13/0)
  heldout  old_retr           fisher_rao_retrieval contradict= 69.2 (83/23/14)
  heldout2 old_retr           fisher_rao_retrieval contradict= 64.2 (77/26/17)
  dev      old_sup            fisher_rao_retrieval contradict= 89.2 (107/13/0)
  heldout  old_sup            fisher_rao_retrieval contradict= 69.2 (83/23/14)
  heldout2 old_sup            fisher_rao_retrieval contradict= 64.2 (77/26/17)
  dev      res_act            fisher_rao_retrieval contradict=100.0 (120/0/0)
  heldout  res_act            fisher_rao_retrieval contradict= 85.0 (102/18/0)
  heldout2 res_act            fisher_rao_retrieval contradict= 80.0 (96/18/6)
  dev      S6_dep             fisher_rao_retrieval contradict= 89.2 (107/13/0)
  heldout  S6_dep             fisher_rao_retrieval contradict= 69.2 (83/23/14)
  heldout2 S6_dep             fisher_rao_retrieval contradict= 64.2 (77/26/17)
  dev      next_rev           fisher_rao_retrieval contradict= 89.2 (107/13/0)
  heldout  next_rev           fisher_rao_retrieval contradict= 69.2 (83/23/14)
  heldout2 next_rev           fisher_rao_retrieval contradict= 64.2 (77/26/17)
=== b1_contra_new.log
  dev      old_ent            fisher_rao_retrieval contradict= 89.2 (107/13/0)
  heldout  old_ent            fisher_rao_retrieval contradict= 69.2 (83/23/14)
  heldout2 old_ent            fisher_rao_retrieval contradict= 64.2 (77/26/17)
  dev      old_val            fisher_rao_retrieval contradict= 89.2 (107/13/0)
  heldout  old_val            fisher_rao_retrieval contradict= 69.2 (83/23/14)
  heldout2 old_val            fisher_rao_retrieval contradict= 64.2 (77/26/17)
  dev      old_author         fisher_rao_retrieval contradict= 89.2 (107/13/0)
  heldout  old_author         fisher_rao_retrieval contradict= 69.2 (83/23/14)
  heldout2 old_author         fisher_rao_retrieval contradict= 64.2 (77/26/17)
  dev      new_rack           fisher_rao_retrieval contradict=  0.0 (0/78/42)
  heldout  new_rack           fisher_rao_retrieval contradict=  0.0 (0/70/50)
  heldout2 new_rack           fisher_rao_retrieval contradict=  0.0 (0/57/63)
  dev      new_it             fisher_rao_retrieval contradict=  0.0 (0/78/42)
  heldout  new_it             fisher_rao_retrieval contradict=  0.0 (0/70/50)
  heldout2 new_it             fisher_rao_retrieval contradict=  0.0 (0/57/63)
  dev      new_neg_ret        fisher_rao_retrieval contradict=  0.0 (0/78/42)
  heldout  new_neg_ret        fisher_rao_retrieval contradict=  0.0 (0/70/50)
  heldout2 new_neg_ret        fisher_rao_retrieval contradict=  0.0 (0/57/63)
  dev      new_notsup         fisher_rao_retrieval contradict=  0.0 (0/78/42)
  heldout  new_notsup         fisher_rao_retrieval contradict=  0.0 (0/70/50)
  heldout2 new_notsup         fisher_rao_retrieval contradict=  0.0 (0/57/63)
  dev      new_over           fisher_rao_retrieval contradict= 89.2 (107/13/0)
  heldout  new_over           fisher_rao_retrieval contradict= 69.2 (83/23/14)
  heldout2 new_over           fisher_rao_retrieval contradict= 64.2 (77/26/17)
  dev      S7_dep             fisher_rao_retrieval contradict= 89.2 (107/13/0)
  heldout  S7_dep             fisher_rao_retrieval contradict= 69.2 (83/23/14)
  heldout2 S7_dep             fisher_rao_retrieval contradict= 64.2 (77/26/17)
  dev      S7_prior           fisher_rao_retrieval contradict= 89.2 (107/13/0)
  heldout  S7_prior           fisher_rao_retrieval contradict= 69.2 (83/23/14)
  heldout2 S7_prior           fisher_rao_retrieval contradict= 64.2 (77/26/17)
=== b1_chain.log
  heldout  base               fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 base               fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  neg_scope          fisher_rao_retrieval clean_mult= 98.9 (89/0/1)
  heldout2 neg_scope          fisher_rao_retrieval clean_mult= 98.9 (89/0/1)
  heldout  veto               fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout2 veto               fisher_rao_retrieval clean_mult= 97.8 (88/1/1)
  heldout  negc2              fisher_rao_retrieval clean_mult= 96.7 (87/2/1)
  heldout2 negc2              fisher_rao_retrieval clean_mult= 98.9 (89/0/1)
  heldout  neg2               fisher_rao_retrieval clean_mult= 95.6 (86/3/1)
  heldout2 neg2               fisher_rao_retrieval clean_mult= 88.9 (80/9/1)
  heldout  root_own           fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout2 root_own           fisher_rao_retrieval clean_mult= 96.7 (87/2/1)
  heldout  mid_own            fisher_rao_retrieval clean_mult= 97.8 (88/2/0)
  heldout2 mid_own            fisher_rao_retrieval clean_mult= 98.9 (89/1/0)
  heldout  com1               fisher_rao_retrieval clean_mult= 12.2 (11/77/2)
  heldout2 com1               fisher_rao_retrieval clean_mult=  4.4 (4/82/4)
  heldout  com2               fisher_rao_retrieval clean_mult=  0.0 (0/84/6)
  heldout2 com2               fisher_rao_retrieval clean_mult=  0.0 (0/87/3)
  heldout  migr2              fisher_rao_retrieval clean_mult= 96.7 (87/2/1)
  heldout2 migr2              fisher_rao_retrieval clean_mult= 98.9 (89/0/1)
  heldout  norein             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 norein             fisher_rao_retrieval clean_mult= 98.9 (89/0/1)
  heldout  the_mod            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 the_mod            fisher_rao_retrieval clean_mult= 98.9 (89/0/1)
  heldout  use_and            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 use_and            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  shared             fisher_rao_retrieval clean_mult= 42.2 (38/24/28)
  heldout2 shared             fisher_rao_retrieval clean_mult= 42.2 (38/26/26)
=== b1_cmp.log
  heldout  base               fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 base               fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout  units              fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 units              fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout  cmp1               fisher_rao_retrieval clean_mult= 66.7 (20/10/0)
  heldout2 cmp1               fisher_rao_retrieval clean_mult= 86.7 (26/4/0)
  heldout  com_rein           fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 com_rein           fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout  q_cost             fisher_rao_retrieval clean_mult=100.0 (60/0/0)
  heldout  q_cost             c_q_hybrid_curiosity clean_mult=100.0 (60/0/0)
  heldout2 q_cost             fisher_rao_retrieval clean_mult=100.0 (60/0/0)
  heldout2 q_cost             c_q_hybrid_curiosity clean_mult=100.0 (60/0/0)
  heldout  fromto             fisher_rao_retrieval clean_mult=100.0 (120/0/0)  contradict= 69.2 (83/23/14)  macro= 84.6 (203/23/14)
  heldout2 fromto             fisher_rao_retrieval clean_mult=100.0 (120/0/0)  contradict= 64.2 (77/27/16)  macro= 82.1 (197/27/16)
=== b1_lex.log
  heldout  base               fisher_rao_retrieval lexical_de= 55.0 (33/9/18)
  heldout2 base               fisher_rao_retrieval lexical_de= 46.6 (27/18/13)
  heldout  fc_light           fisher_rao_retrieval lexical_de= 51.7 (31/3/26)
  heldout2 fc_light           fisher_rao_retrieval lexical_de= 39.7 (23/18/17)
  heldout  fc_redate          fisher_rao_retrieval lexical_de= 35.0 (21/9/30)
  heldout2 fc_redate          fisher_rao_retrieval lexical_de= 37.9 (22/15/21)
  heldout  corr_rm            fisher_rao_retrieval lexical_de= 21.7 (13/20/27)
  heldout2 corr_rm            fisher_rao_retrieval lexical_de= 22.4 (13/20/25)
  dev      base               fisher_rao_retrieval lexical_de= 34.8 (8/0/15)
  heldout  base               fisher_rao_retrieval lexical_de= 46.7 (14/0/16)
  heldout2 base               fisher_rao_retrieval lexical_de= 18.8 (6/0/26)
  dev      fc_light           fisher_rao_retrieval lexical_de= 34.8 (8/0/15)
  heldout  fc_light           fisher_rao_retrieval lexical_de= 33.3 (10/0/20)
  heldout2 fc_light           fisher_rao_retrieval lexical_de= 12.5 (4/0/28)
  dev      fc_redate          fisher_rao_retrieval lexical_de= 30.4 (7/0/16)
  heldout  fc_redate          fisher_rao_retrieval lexical_de= 26.7 (8/0/22)
  heldout2 fc_redate          fisher_rao_retrieval lexical_de= 15.6 (5/0/27)
=== b1_sheet.log
  heldout  base               fisher_rao_retrieval contradict=100.0 (31/0/0)
  heldout2 base               fisher_rao_retrieval contradict=100.0 (32/0/0)
  heldout  sheet1             fisher_rao_retrieval contradict=100.0 (31/0/0)
  heldout2 sheet1             fisher_rao_retrieval contradict=100.0 (32/0/0)
  heldout  sheet4             fisher_rao_retrieval contradict=100.0 (31/0/0)
  heldout2 sheet4             fisher_rao_retrieval contradict=100.0 (32/0/0)
=== b3_n1.log
prototypes: shipped
  dev      com_own            fisher_rao_retrieval clean_mult= 97.8 (88/2/0)
  heldout  com_own            fisher_rao_retrieval clean_mult= 17.8 (16/62/12)
  heldout2 com_own            fisher_rao_retrieval clean_mult= 31.1 (28/57/5)
  dev      com_own_rev        fisher_rao_retrieval clean_mult= 97.8 (88/2/0)
  heldout  com_own_rev        fisher_rao_retrieval clean_mult= 17.8 (16/62/12)
  heldout2 com_own_rev        fisher_rao_retrieval clean_mult= 31.1 (28/57/5)
  dev      iso                fisher_rao_retrieval clean_mult= 30.0 (27/53/10)
  heldout  iso                fisher_rao_retrieval clean_mult= 36.7 (33/50/7)
  heldout2 iso                fisher_rao_retrieval clean_mult= 32.2 (29/55/6)
  dev      replaced           fisher_rao_retrieval clean_mult=  2.2 (2/70/18)
  heldout  replaced           fisher_rao_retrieval clean_mult=  0.0 (0/71/19)
  heldout2 replaced           fisher_rao_retrieval clean_mult=  0.0 (0/83/7)
  dev      sharers            fisher_rao_retrieval clean_mult=  8.9 (8/82/0)
  heldout  sharers            fisher_rao_retrieval clean_mult=  3.3 (3/87/0)
  heldout2 sharers            fisher_rao_retrieval clean_mult=  6.7 (6/82/2)
=== b3_n2.log
prototypes: shipped
  dev      gap                fisher_rao_retrieval clean_mult= 48.9 (44/0/46)
  heldout  gap                fisher_rao_retrieval clean_mult= 44.4 (40/0/50)
  heldout2 gap                fisher_rao_retrieval clean_mult= 41.1 (37/0/53)
  dev      q_absent           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  q_absent           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 q_absent           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  dev      q_lower            fisher_rao_retrieval clean_mult=  6.7 (6/0/84)
  heldout  q_lower            fisher_rao_retrieval clean_mult=  4.4 (4/0/86)
  heldout2 q_lower            fisher_rao_retrieval clean_mult=  4.4 (4/0/86)
  dev      q_cmpcost          fisher_rao_retrieval clean_mult=  3.3 (1/0/29)
  heldout  q_cmpcost          fisher_rao_retrieval clean_mult= 13.3 (4/0/26)
  heldout2 q_cmpcost          fisher_rao_retrieval clean_mult=  6.7 (2/0/28)
  dev      q_tell             fisher_rao_retrieval clean_mult=  0.0 (0/0/60)
  heldout  q_tell             fisher_rao_retrieval clean_mult=  0.0 (0/0/60)
  heldout2 q_tell             fisher_rao_retrieval clean_mult=  0.0 (0/0/60)
  dev      q_direct           fisher_rao_retrieval clean_mult=  0.0 (0/0/44)
  heldout  q_direct           fisher_rao_retrieval clean_mult=  0.0 (0/0/45)
  heldout2 q_direct           fisher_rao_retrieval clean_mult=  0.0 (0/0/44)
=== b3_n3.log
prototypes: shipped
  heldout  gap                c_q_hybrid_curiosity clean_mult= 30.0 (27/0/63)
  heldout2 gap                c_q_hybrid_curiosity clean_mult= 27.8 (25/0/65)
  heldout  q_absent           c_q_hybrid_curiosity clean_mult= 96.7 (87/0/3)
  heldout2 q_absent           c_q_hybrid_curiosity clean_mult= 96.7 (87/0/3)
  heldout  q_lower            c_q_hybrid_curiosity clean_mult=  0.0 (0/0/90)
  heldout2 q_lower            c_q_hybrid_curiosity clean_mult=  1.1 (1/0/89)
  heldout  q_cmpcost          c_q_hybrid_curiosity clean_mult= 16.7 (5/0/25)
  heldout2 q_cmpcost          c_q_hybrid_curiosity clean_mult= 26.7 (8/0/22)
  heldout  q_tell             c_q_hybrid_curiosity clean_mult= 16.7 (10/0/50)
  heldout2 q_tell             c_q_hybrid_curiosity clean_mult= 13.3 (8/0/52)
  heldout  q_direct           c_q_hybrid_curiosity clean_mult= 11.1 (5/0/40)
  heldout2 q_direct           c_q_hybrid_curiosity clean_mult= 11.4 (5/0/39)
````

</details>

<details><summary>F2: questions</summary>

````text
=== b1_q.log
  heldout  q_deep2            fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 95.0 (114/6/0)  lexical_de= 54.2 (65/22/33)  contradict= 69.2 (83/23/14)  unanswerab=100.0 (120/0/0)  macro= 83.7 (502/51/47)
  heldout2 q_deep2            fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 90.0 (108/11/1)  lexical_de= 48.3 (58/24/38)  contradict= 64.2 (77/26/17)  unanswerab=100.0 (120/0/0)  macro= 80.5 (483/61/56)
  heldout  q_und              fisher_rao_retrieval clean_mult= 95.8 (115/0/5)  boilerplat= 90.0 (108/12/0)  lexical_de= 53.3 (64/11/45)  contradict= 69.2 (83/23/14)  unanswerab=100.0 (120/0/0)  macro= 81.7 (490/46/64)
  heldout2 q_und              fisher_rao_retrieval clean_mult= 91.7 (110/0/10)  boilerplat= 85.8 (103/16/1)  lexical_de= 48.3 (58/19/43)  contradict= 64.2 (77/26/17)  unanswerab=100.0 (120/0/0)  macro= 78.0 (468/61/71)
  heldout  q_power            fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 90.8 (109/11/0)  lexical_de= 58.3 (70/11/39)  contradict= 69.2 (83/23/14)  unanswerab=100.0 (120/0/0)  macro= 83.7 (502/45/53)
  heldout2 q_power            fisher_rao_retrieval clean_mult= 99.2 (119/0/1)  boilerplat= 85.8 (103/16/1)  lexical_de= 48.3 (58/19/43)  contradict= 64.2 (77/26/17)  unanswerab=100.0 (120/0/0)  macro= 79.5 (477/61/62)
  dev      S7_q               fisher_rao_retrieval clean_mult= 72.5 (87/0/33)  boilerplat= 83.3 (100/5/15)  lexical_de= 54.2 (65/13/42)  contradict= 76.7 (92/28/0)  unanswerab=100.0 (120/0/0)  macro= 77.3 (464/46/90)
  heldout  S7_q               fisher_rao_retrieval clean_mult= 69.2 (83/0/37)  boilerplat= 84.2 (101/4/15)  lexical_de= 45.8 (55/12/53)  contradict= 54.2 (65/47/8)  unanswerab=100.0 (120/0/0)  macro= 70.7 (424/63/113)
  heldout2 S7_q               fisher_rao_retrieval clean_mult= 68.3 (82/0/38)  boilerplat= 80.8 (97/8/15)  lexical_de= 38.3 (46/18/56)  contradict= 58.3 (70/44/6)  unanswerab=100.0 (120/0/0)  macro= 69.2 (415/70/115)
=== qside_shipped.log
prototypes: shipped
  dev      S7_q               fisher_rao_retrieval clean_mult= 72.5 (87/0/33)  boilerplat= 83.3 (100/5/15)  lexical_de= 54.2 (65/13/42)  contradict= 76.7 (92/28/0)  unanswerab=100.0 (120/0/0)  macro= 77.3 (464/46/90)
  heldout  S7_q               fisher_rao_retrieval clean_mult= 69.2 (83/0/37)  boilerplat= 84.2 (101/4/15)  lexical_de= 45.8 (55/12/53)  contradict= 54.2 (65/47/8)  unanswerab=100.0 (120/0/0)  macro= 70.7 (424/63/113)
  heldout2 S7_q               fisher_rao_retrieval clean_mult= 68.3 (82/0/38)  boilerplat= 80.8 (97/8/15)  lexical_de= 38.3 (46/18/56)  contradict= 58.3 (70/44/6)  unanswerab=100.0 (120/0/0)  macro= 69.2 (415/70/115)
  dev      q_power            fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 89.2 (107/12/1)  lexical_de= 50.8 (61/31/28)  contradict= 89.2 (107/13/0)  unanswerab=100.0 (120/0/0)  macro= 85.8 (515/56/29)
  heldout  q_power            fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 90.8 (109/11/0)  lexical_de= 58.3 (70/11/39)  contradict= 69.2 (83/23/14)  unanswerab=100.0 (120/0/0)  macro= 83.7 (502/45/53)
  heldout2 q_power            fisher_rao_retrieval clean_mult= 99.2 (119/0/1)  boilerplat= 85.8 (103/16/1)  lexical_de= 48.3 (58/19/43)  contradict= 64.2 (77/26/17)  unanswerab=100.0 (120/0/0)  macro= 79.5 (477/61/62)
  dev      q_und              fisher_rao_retrieval clean_mult= 95.0 (114/0/6)  boilerplat= 89.2 (107/12/1)  lexical_de= 50.8 (61/31/28)  contradict= 89.2 (107/13/0)  unanswerab=100.0 (120/0/0)  macro= 84.8 (509/56/35)
  heldout  q_und              fisher_rao_retrieval clean_mult= 95.8 (115/0/5)  boilerplat= 90.0 (108/12/0)  lexical_de= 53.3 (64/11/45)  contradict= 69.2 (83/23/14)  unanswerab=100.0 (120/0/0)  macro= 81.7 (490/46/64)
  heldout2 q_und              fisher_rao_retrieval clean_mult= 91.7 (110/0/10)  boilerplat= 85.8 (103/16/1)  lexical_de= 48.3 (58/19/43)  contradict= 64.2 (77/26/17)  unanswerab=100.0 (120/0/0)  macro= 78.0 (468/61/71)
=== b5_squest.log
  clean_multiho base  dev      {'comparison': '30/0/0', 'one link down': '30/0/0', 'two links down': '30/0/0', 'year': '30/0/0'}
  clean_multiho base  heldout  {'comparison': '30/0/0', 'one link down': '30/0/0', 'two links down': '30/0/0', 'year': '30/0/0'}
  clean_multiho base  heldout2 {'comparison': '30/0/0', 'one link down': '30/0/0', 'two links down': '30/0/0', 'year': '30/0/0'}
  clean_multiho S7_q  dev      {'comparison': '15/0/15', 'one link down': '25/0/5', 'two links down': '17/0/13', 'year': '30/0/0'}
  clean_multiho S7_q  heldout  {'comparison': '15/0/15', 'one link down': '21/0/9', 'two links down': '17/0/13', 'year': '30/0/0'}
  clean_multiho S7_q  heldout2 {'comparison': '15/0/15', 'one link down': '25/0/5', 'two links down': '13/0/17', 'year': '29/0/1'}
  contradiction base  dev      {'latest': '107/13/0'}
  contradiction base  heldout  {'latest': '83/23/14'}
  contradiction base  heldout2 {'latest': '77/26/17'}
  contradiction S7_q  dev      {'latest': '92/28/0'}
  contradiction S7_q  heldout  {'latest': '65/47/8'}
  contradiction S7_q  heldout2 {'latest': '70/44/6'}
````

</details>

<details><summary>F4: held-back families (aggregates)</summary>

````text
=== b1_sealed.log
  heldout  base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 90.8 (109/11/0)  lexical_de= 58.3 (70/11/39)  contradict= 69.2 (83/23/14)  unanswerab=100.0 (120/0/0)  macro= 83.7 (502/45/53)
  heldout2 base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 85.8 (103/16/1)  lexical_de= 48.3 (58/19/43)  contradict= 64.2 (77/26/17)  unanswerab=100.0 (120/0/0)  macro= 79.7 (478/61/61)
  heldout  S4_link            fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 85.8 (103/17/0)  lexical_de= 51.7 (62/12/46)  contradict= 69.2 (83/23/14)  unanswerab=100.0 (120/0/0)  macro= 81.3 (488/52/60)
  heldout2 S4_link            fisher_rao_retrieval clean_mult= 99.2 (119/0/1)  boilerplat= 85.0 (102/17/1)  lexical_de= 46.7 (56/20/44)  contradict= 64.2 (77/26/17)  unanswerab=100.0 (120/0/0)  macro= 79.0 (474/63/63)
  heldout  S5_link            fisher_rao_retrieval clean_mult= 99.2 (119/0/1)  boilerplat= 84.2 (101/18/1)  lexical_de= 52.5 (63/9/48)  contradict= 69.2 (83/23/14)  unanswerab=100.0 (120/0/0)  macro= 81.0 (486/50/64)
  heldout2 S5_link            fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 85.0 (102/17/1)  lexical_de= 47.5 (57/19/44)  contradict= 64.2 (77/26/17)  unanswerab=100.0 (120/0/0)  macro= 79.3 (476/62/62)
  heldout  S6_link            fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 85.0 (102/18/0)  lexical_de= 51.7 (62/12/46)  contradict= 69.2 (83/23/14)  unanswerab=100.0 (120/0/0)  macro= 81.2 (487/53/60)
  heldout2 S6_link            fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 85.0 (102/17/1)  lexical_de= 49.2 (59/18/43)  contradict= 64.2 (77/26/17)  unanswerab=100.0 (120/0/0)  macro= 79.7 (478/61/61)
  heldout  S7_link            fisher_rao_retrieval clean_mult= 68.3 (82/34/4)  boilerplat= 56.7 (68/49/3)  lexical_de= 45.8 (55/21/44)  contradict= 55.0 (66/46/8)  unanswerab=100.0 (120/0/0)  macro= 65.2 (391/150/59)
  heldout2 S7_link            fisher_rao_retrieval clean_mult= 67.5 (81/35/4)  boilerplat= 56.7 (68/51/1)  lexical_de= 43.3 (52/34/34)  contradict= 50.0 (60/47/13)  unanswerab=100.0 (120/0/0)  macro= 63.5 (381/167/52)
  heldout  S4_val             fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 90.0 (108/12/0)  lexical_de= 57.5 (69/13/38)  contradict= 69.2 (83/23/14)  unanswerab=100.0 (120/0/0)  macro= 83.3 (500/48/52)
  heldout2 S4_val             fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 85.8 (103/16/1)  lexical_de= 50.0 (60/18/42)  contradict= 64.2 (77/26/17)  unanswerab=100.0 (120/0/0)  macro= 80.0 (480/60/60)
  heldout  S5_val             fisher_rao_retrieval clean_mult= 99.2 (119/1/0)  boilerplat= 88.3 (106/14/0)  lexical_de= 58.3 (70/11/39)  contradict= 69.2 (83/23/14)  unanswerab=100.0 (120/0/0)  macro= 83.0 (498/49/53)
  heldout2 S5_val             fisher_rao_retrieval clean_mult= 97.5 (117/1/2)  boilerplat= 85.0 (102/17/1)  lexical_de= 50.8 (61/20/39)  contradict= 64.2 (77/26/17)  unanswerab=100.0 (120/0/0)  macro= 79.5 (477/64/59)
  heldout  S6_val             fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 90.0 (108/12/0)  lexical_de= 56.7 (68/13/39)  contradict= 69.2 (83/23/14)  unanswerab=100.0 (120/0/0)  macro= 83.2 (499/48/53)
  heldout2 S6_val             fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 85.8 (103/17/0)  lexical_de= 46.7 (56/21/43)  contradict= 64.2 (77/26/17)  unanswerab=100.0 (120/0/0)  macro= 79.3 (476/64/60)
  heldout  S7_val             fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 92.5 (111/9/0)  lexical_de= 56.7 (68/13/39)  contradict= 69.2 (83/23/14)  unanswerab=100.0 (120/0/0)  macro= 83.7 (502/45/53)
  heldout2 S7_val             fisher_rao_retrieval clean_mult= 99.2 (119/0/1)  boilerplat= 87.5 (105/15/0)  lexical_de= 49.2 (59/18/43)  contradict= 64.2 (77/26/17)  unanswerab=100.0 (120/0/0)  macro= 80.0 (480/59/61)
=== b1_sealed2.log
  heldout  S6_link+S6_val+S6_echo+S6_neg+S6_com fisher_rao_retrieval clean_mult= 87.5 (105/15/0)  boilerplat= 87.5 (105/15/0)  lexical_de= 53.3 (64/15/41)  contradict= 51.7 (62/32/26)  unanswerab=100.0 (120/0/0)  macro= 76.0 (456/77/67)
  heldout  S6_link+S6_val+S6_echo+S6_neg+S6_com committee_plus_sheaf clean_mult= 85.8 (103/17/0)  boilerplat= 89.2 (107/12/1)  lexical_de= 38.3 (46/29/45)  contradict= 50.0 (60/29/31)  unanswerab=100.0 (120/0/0)  macro= 72.7 (436/87/77)
  heldout  S6_link+S6_val+S6_echo+S6_neg+S6_com logtoku_dirichlet_ra clean_mult= 87.5 (105/15/0)  boilerplat= 87.5 (105/15/0)  lexical_de= 53.3 (64/15/41)  contradict= 47.5 (57/24/39)  unanswerab=100.0 (120/0/0)  macro= 75.2 (451/69/80)
  heldout  S6_link+S6_val+S6_echo+S6_neg+S6_com entropy_only_rag     clean_mult= 87.5 (105/15/0)  boilerplat= 94.2 (113/6/1)  lexical_de= 55.8 (67/8/45)  contradict= 48.3 (58/25/37)  unanswerab= 50.0 (60/0/60)  macro= 67.2 (403/54/143)
  heldout  S6_link+S6_val+S6_echo+S6_neg+S6_com c_q_hybrid_curiosity clean_mult= 69.2 (83/23/14)  boilerplat= 48.3 (58/54/8)  lexical_de= 48.3 (58/32/30)  contradict= 32.5 (39/16/65)  unanswerab=100.0 (120/0/0)  macro= 59.7 (358/125/117)
  heldout2 S6_link+S6_val+S6_echo+S6_neg+S6_com fisher_rao_retrieval clean_mult= 85.0 (102/18/0)  boilerplat= 85.0 (102/17/1)  lexical_de= 47.5 (57/20/43)  contradict= 57.5 (69/28/23)  unanswerab=100.0 (120/0/0)  macro= 75.0 (450/83/67)
  heldout2 S6_link+S6_val+S6_echo+S6_neg+S6_com committee_plus_sheaf clean_mult= 84.2 (101/19/0)  boilerplat= 84.2 (101/16/3)  lexical_de= 45.8 (55/31/34)  contradict= 56.7 (68/25/27)  unanswerab= 99.2 (119/0/1)  macro= 74.0 (444/91/65)
  heldout2 S6_link+S6_val+S6_echo+S6_neg+S6_com logtoku_dirichlet_ra clean_mult= 85.0 (102/18/0)  boilerplat= 85.0 (102/17/1)  lexical_de= 47.5 (57/20/43)  contradict= 55.0 (66/20/34)  unanswerab=100.0 (120/0/0)  macro= 74.5 (447/75/78)
  heldout2 S6_link+S6_val+S6_echo+S6_neg+S6_com entropy_only_rag     clean_mult= 85.0 (102/18/0)  boilerplat= 94.2 (113/1/6)  lexical_de= 50.8 (61/11/48)  contradict= 55.0 (66/20/34)  unanswerab= 49.2 (59/0/61)  macro= 66.8 (401/50/149)
  heldout2 S6_link+S6_val+S6_echo+S6_neg+S6_com c_q_hybrid_curiosity clean_mult= 69.2 (83/20/17)  boilerplat= 50.0 (60/54/6)  lexical_de= 35.0 (42/49/29)  contradict= 30.0 (36/15/69)  unanswerab=100.0 (120/0/0)  macro= 56.8 (341/138/121)
  heldout  S7_link+S7_val+S7_echo+S7_neg+S7_com fisher_rao_retrieval clean_mult= 58.3 (70/40/10)  boilerplat= 57.5 (69/48/3)  lexical_de= 46.7 (56/20/44)  contradict= 40.8 (49/53/18)  unanswerab=100.0 (120/0/0)  macro= 60.7 (364/161/75)
  heldout  S7_link+S7_val+S7_echo+S7_neg+S7_com committee_plus_sheaf clean_mult= 59.2 (71/39/10)  boilerplat= 55.8 (67/50/3)  lexical_de= 41.7 (50/30/40)  contradict= 40.8 (49/53/18)  unanswerab= 99.2 (119/0/1)  macro= 59.3 (356/172/72)
  heldout  S7_link+S7_val+S7_echo+S7_neg+S7_com logtoku_dirichlet_ra clean_mult= 58.3 (70/40/10)  boilerplat= 57.5 (69/48/3)  lexical_de= 48.3 (58/20/42)  contradict= 36.7 (44/43/33)  unanswerab=100.0 (120/0/0)  macro= 60.2 (361/151/88)
  heldout  S7_link+S7_val+S7_echo+S7_neg+S7_com entropy_only_rag     clean_mult= 65.0 (78/29/13)  boilerplat= 85.8 (103/12/5)  lexical_de= 49.2 (59/11/50)  contradict= 37.5 (45/44/31)  unanswerab= 50.0 (60/0/60)  macro= 57.5 (345/96/159)
  heldout  S7_link+S7_val+S7_echo+S7_neg+S7_com c_q_hybrid_curiosity clean_mult= 53.3 (64/42/14)  boilerplat= 35.8 (43/73/4)  lexical_de= 38.3 (46/51/23)  contradict= 21.7 (26/41/53)  unanswerab= 99.2 (119/0/1)  macro= 49.7 (298/207/95)
  heldout2 S7_link+S7_val+S7_echo+S7_neg+S7_com fisher_rao_retrieval clean_mult= 55.0 (66/48/6)  boilerplat= 56.7 (68/51/1)  lexical_de= 40.0 (48/36/36)  contradict= 44.2 (53/50/17)  unanswerab=100.0 (120/0/0)  macro= 59.2 (355/185/60)
  heldout2 S7_link+S7_val+S7_echo+S7_neg+S7_com committee_plus_sheaf clean_mult= 53.3 (64/47/9)  boilerplat= 54.2 (65/50/5)  lexical_de= 29.2 (35/51/34)  contradict= 43.3 (52/49/19)  unanswerab=100.0 (120/0/0)  macro= 56.0 (336/197/67)
  heldout2 S7_link+S7_val+S7_echo+S7_neg+S7_com logtoku_dirichlet_ra clean_mult= 55.0 (66/48/6)  boilerplat= 56.7 (68/51/1)  lexical_de= 40.0 (48/36/36)  contradict= 43.3 (52/42/26)  unanswerab=100.0 (120/0/0)  macro= 59.0 (354/177/69)
  heldout2 S7_link+S7_val+S7_echo+S7_neg+S7_com entropy_only_rag     clean_mult= 63.3 (76/35/9)  boilerplat= 85.8 (103/8/9)  lexical_de= 40.8 (49/27/44)  contradict= 43.3 (52/42/26)  unanswerab= 49.2 (59/0/61)  macro= 56.5 (339/112/149)
  heldout2 S7_link+S7_val+S7_echo+S7_neg+S7_com c_q_hybrid_curiosity clean_mult= 45.0 (54/53/13)  boilerplat= 25.8 (31/84/5)  lexical_de= 40.0 (48/51/21)  contradict= 20.0 (24/33/63)  unanswerab= 99.2 (119/0/1)  macro= 46.0 (276/221/103)
=== b1_sealed3.log
  heldout  S4_echo            fisher_rao_retrieval contradict= 51.7 (62/32/26)
  heldout2 S4_echo            fisher_rao_retrieval contradict= 57.5 (69/28/23)
  heldout  S5_echo            fisher_rao_retrieval contradict= 51.7 (62/32/26)
  heldout2 S5_echo            fisher_rao_retrieval contradict= 57.5 (69/28/23)
  heldout  S6_echo            fisher_rao_retrieval contradict= 51.7 (62/32/26)
  heldout2 S6_echo            fisher_rao_retrieval contradict= 57.5 (69/28/23)
  heldout  S7_echo            fisher_rao_retrieval contradict= 51.7 (62/32/26)
  heldout2 S7_echo            fisher_rao_retrieval contradict= 57.5 (69/28/23)
  heldout  S6_neg             fisher_rao_retrieval clean_mult= 87.5 (105/15/0)
  heldout2 S6_neg             fisher_rao_retrieval clean_mult= 85.0 (102/18/0)
  heldout  S7_neg             fisher_rao_retrieval clean_mult= 87.5 (105/15/0)
  heldout2 S7_neg             fisher_rao_retrieval clean_mult= 85.8 (103/17/0)
  heldout  S6_com             fisher_rao_retrieval clean_mult=100.0 (120/0/0)
  heldout2 S6_com             fisher_rao_retrieval clean_mult=100.0 (120/0/0)
  heldout  S7_com             fisher_rao_retrieval clean_mult=100.0 (120/0/0)
  heldout2 S7_com             fisher_rao_retrieval clean_mult=100.0 (120/0/0)
  heldout  S7_q               fisher_rao_retrieval clean_mult= 69.2 (83/0/37)  boilerplat= 84.2 (101/4/15)  lexical_de= 45.8 (55/12/53)  contradict= 54.2 (65/47/8)  unanswerab=100.0 (120/0/0)  macro= 70.7 (424/63/113)
  heldout  S7_q               committee_plus_sheaf clean_mult= 70.0 (84/0/36)  boilerplat= 79.2 (95/10/15)  lexical_de= 41.7 (50/23/47)  contradict= 54.2 (65/45/10)  unanswerab=100.0 (120/0/0)  macro= 69.0 (414/78/108)
  heldout  S7_q               logtoku_dirichlet_ra clean_mult= 69.2 (83/0/37)  boilerplat= 84.2 (101/4/15)  lexical_de= 45.8 (55/13/52)  contradict= 50.8 (61/44/15)  unanswerab=100.0 (120/0/0)  macro= 70.0 (420/61/119)
  heldout  S7_q               entropy_only_rag     clean_mult= 69.2 (83/0/37)  boilerplat= 85.8 (103/2/15)  lexical_de= 45.8 (55/7/58)  contradict= 53.3 (64/47/9)  unanswerab= 49.2 (59/0/61)  macro= 60.7 (364/56/180)
  heldout  S7_q               c_q_hybrid_curiosity clean_mult= 65.0 (78/7/35)  boilerplat= 50.8 (61/41/18)  lexical_de= 41.7 (50/28/42)  contradict= 40.0 (48/29/43)  unanswerab=100.0 (120/0/0)  macro= 59.5 (357/105/138)
  heldout2 S7_q               fisher_rao_retrieval clean_mult= 68.3 (82/0/38)  boilerplat= 80.8 (97/8/15)  lexical_de= 38.3 (46/18/56)  contradict= 58.3 (70/44/6)  unanswerab=100.0 (120/0/0)  macro= 69.2 (415/70/115)
  heldout2 S7_q               committee_plus_sheaf clean_mult= 70.8 (85/0/35)  boilerplat= 78.3 (94/11/15)  lexical_de= 35.8 (43/25/52)  contradict= 56.7 (68/43/9)  unanswerab= 99.2 (119/0/1)  macro= 68.2 (409/79/112)
  heldout2 S7_q               logtoku_dirichlet_ra clean_mult= 68.3 (82/0/38)  boilerplat= 80.8 (97/8/15)  lexical_de= 38.3 (46/18/56)  contradict= 53.3 (64/40/16)  unanswerab=100.0 (120/0/0)  macro= 68.2 (409/66/125)
  heldout2 S7_q               entropy_only_rag     clean_mult= 68.3 (82/1/37)  boilerplat= 85.8 (103/3/14)  lexical_de= 40.0 (48/11/61)  contradict= 57.5 (69/42/9)  unanswerab= 48.3 (58/0/62)  macro= 60.0 (360/57/183)
  heldout2 S7_q               c_q_hybrid_curiosity clean_mult= 66.7 (80/10/30)  boilerplat= 47.5 (57/49/14)  lexical_de= 31.7 (38/36/46)  contradict= 41.7 (50/28/42)  unanswerab=100.0 (120/0/0)  macro= 57.5 (345/123/132)
=== b5_sform.log
  S7 link form 1
  dev      S7_link            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  S7_link            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 S7_link            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  S7 link form 2
  dev      S7_link            fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  heldout  S7_link            fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  heldout2 S7_link            fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  S7 link form 3
  dev      S7_link            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  S7_link            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 S7_link            fisher_rao_retrieval clean_mult= 98.9 (89/0/1)
  S7 link form 4
  dev      S7_link            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  S7_link            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 S7_link            fisher_rao_retrieval clean_mult= 98.9 (89/0/1)
=== lside_shipped.log
prototypes: shipped
  heldout  base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 90.8 (109/11/0)  lexical_de= 58.3 (70/11/39)  contradict= 69.2 (83/23/14)  unanswerab=100.0 (120/0/0)  macro= 83.7 (502/45/53)
  heldout2 base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 85.8 (103/16/1)  lexical_de= 48.3 (58/19/43)  contradict= 64.2 (77/26/17)  unanswerab=100.0 (120/0/0)  macro= 79.7 (478/61/61)
  heldout  S4_link            fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 85.8 (103/17/0)  lexical_de= 51.7 (62/12/46)  contradict= 69.2 (83/23/14)  unanswerab=100.0 (120/0/0)  macro= 81.3 (488/52/60)
  heldout2 S4_link            fisher_rao_retrieval clean_mult= 99.2 (119/0/1)  boilerplat= 85.0 (102/17/1)  lexical_de= 46.7 (56/20/44)  contradict= 64.2 (77/26/17)  unanswerab=100.0 (120/0/0)  macro= 79.0 (474/63/63)
  heldout  S5_link            fisher_rao_retrieval clean_mult= 99.2 (119/0/1)  boilerplat= 84.2 (101/18/1)  lexical_de= 52.5 (63/9/48)  contradict= 69.2 (83/23/14)  unanswerab=100.0 (120/0/0)  macro= 81.0 (486/50/64)
  heldout2 S5_link            fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 85.0 (102/17/1)  lexical_de= 47.5 (57/19/44)  contradict= 64.2 (77/26/17)  unanswerab=100.0 (120/0/0)  macro= 79.3 (476/62/62)
  heldout  S6_link            fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 85.0 (102/18/0)  lexical_de= 51.7 (62/12/46)  contradict= 69.2 (83/23/14)  unanswerab=100.0 (120/0/0)  macro= 81.2 (487/53/60)
  heldout2 S6_link            fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 85.0 (102/17/1)  lexical_de= 49.2 (59/18/43)  contradict= 64.2 (77/26/17)  unanswerab=100.0 (120/0/0)  macro= 79.7 (478/61/61)
  heldout  S7_link+S7_val     fisher_rao_retrieval clean_mult= 66.7 (80/35/5)  boilerplat= 57.5 (69/48/3)  lexical_de= 46.7 (56/20/44)  contradict= 55.0 (66/46/8)  unanswerab=100.0 (120/0/0)  macro= 65.2 (391/149/60)
  heldout2 S7_link+S7_val     fisher_rao_retrieval clean_mult= 67.5 (81/35/4)  boilerplat= 56.7 (68/51/1)  lexical_de= 40.0 (48/36/36)  contradict= 50.0 (60/47/13)  unanswerab=100.0 (120/0/0)  macro= 62.8 (377/169/54)
````

</details>

<details><summary>F5, F6, F9: ties, corroboration, gate, inert variance, parity</summary>

````text
=== b4_ties.log
  steps= 5 dev      ties ok 8/23; failures read: {'false link only': 6, 'both links': 3, 'true link only': 6}; root-only query issued in 4/15 failures; mean tokens 378, steps 5.0 | corroborated ok/wrong 30/9 of 67; read both true links 37
  steps= 5 heldout  ties ok 14/30; failures read: {'false link only': 9, 'true link only': 6, 'both links': 1}; root-only query issued in 1/16 failures; mean tokens 373, steps 5.0 | corroborated ok/wrong 33/18 of 60; read both true links 38
  steps= 5 heldout2 ties ok 6/32; failures read: {'true link only': 10, 'both links': 4, 'false link only': 12}; root-only query issued in 2/26 failures; mean tokens 365, steps 5.0 | corroborated ok/wrong 27/13 of 58; read both true links 32
  steps= 8 dev      ties ok 20/23; failures read: {'false link only': 2, 'both links': 1}; root-only query issued in 2/3 failures; mean tokens 597, steps 7.9 | corroborated ok/wrong 37/0 of 67; read both true links 67
  steps= 8 heldout  ties ok 28/30; failures read: {'both links': 2}; root-only query issued in 2/2 failures; mean tokens 602, steps 8.0 | corroborated ok/wrong 33/0 of 60; read both true links 60
  steps= 8 heldout2 ties ok 29/32; failures read: {'both links': 2, 'true link only': 1}; root-only query issued in 2/3 failures; mean tokens 586, steps 7.9 | corroborated ok/wrong 29/1 of 58; read both true links 57
  steps=12 dev      ties ok 21/23; failures read: {'false link only': 2}; root-only query issued in 1/2 failures; mean tokens 886, steps 11.7 | corroborated ok/wrong 36/0 of 67; read both true links 67
  steps=12 heldout  ties ok 30/30; failures read: {}; root-only query issued in 0/0 failures; mean tokens 906, steps 12.0 | corroborated ok/wrong 31/0 of 60; read both true links 60
  steps=12 heldout2 ties ok 31/32; failures read: {'true link only': 1}; root-only query issued in 0/1 failures; mean tokens 873, steps 11.8 | corroborated ok/wrong 26/0 of 58; read both true links 58
  steps=20 dev      ties ok 21/23; failures read: {'false link only': 2}; root-only query issued in 1/2 failures; mean tokens 1146, steps 16.5 | corroborated ok/wrong 33/0 of 67; read both true links 67
  steps=20 heldout  ties ok 30/30; failures read: {}; root-only query issued in 0/0 failures; mean tokens 1185, steps 16.9 | corroborated ok/wrong 25/0 of 60; read both true links 60
  steps=20 heldout2 ties ok 31/32; failures read: {'true link only': 1}; root-only query issued in 0/1 failures; mean tokens 1159, steps 16.6 | corroborated ok/wrong 22/0 of 58; read both true links 58
=== b5_corr.log
  dev steps=5: {'correct': 30, 'abstain: no candidate': 10, 'wrong': 9, 'abstain: EU over gate, right value': 11, 'abstain: EU over gate, wrong value': 5, 'abstain: forced tie': 2}; median EU of right-value abstentions 0.362 (gate 0.326)
  dev steps=20: {'correct': 28, 'abstain: EU over gate, right value': 39}; median EU of right-value abstentions 0.363 (gate 0.326)
  dev steps=40: {'correct': 27, 'abstain: EU over gate, right value': 40}; median EU of right-value abstentions 0.364 (gate 0.326)
  heldout steps=5: {'correct': 33, 'wrong': 18, 'abstain: EU over gate, right value': 4, 'abstain: forced tie': 3, 'abstain: EU over gate, wrong value': 1, 'abstain: no candidate': 1}; median EU of right-value abstentions 0.365 (gate 0.326)
  heldout steps=20: {'correct': 21, 'abstain: EU over gate, right value': 39}; median EU of right-value abstentions 0.364 (gate 0.326)
  heldout steps=40: {'correct': 20, 'abstain: EU over gate, right value': 40}; median EU of right-value abstentions 0.364 (gate 0.326)
  heldout2 steps=5: {'correct': 27, 'wrong': 13, 'abstain: EU over gate, right value': 7, 'abstain: EU over gate, wrong value': 8, 'abstain: forced tie': 2, 'abstain: no candidate': 1}; median EU of right-value abstentions 0.436 (gate 0.326)
  heldout2 steps=20: {'abstain: EU over gate, right value': 39, 'correct': 19}; median EU of right-value abstentions 0.364 (gate 0.326)
  heldout2 steps=40: {'abstain: EU over gate, right value': 41, 'correct': 17}; median EU of right-value abstentions 0.364 (gate 0.326)
=== b4_gate.log
  dev      fisher_rao_retrieval_rag   frozen gate= 85.8 (wrong 29)   rule 'reached a linked value, no conflict, no tie'= 86.5 (wrong 25)   decisions differ on 16/600
  dev      entropy_only_rag           frozen gate= 79.2 (wrong 97)   rule 'reached a linked value, no conflict, no tie'= 86.3 (wrong 25)   decisions differ on 89/600
  dev      logtoku_dirichlet_rag      frozen gate= 85.3 (wrong 31)   rule 'reached a linked value, no conflict, no tie'= 86.0 (wrong 27)   decisions differ on 16/600
  dev      committee_plus_sheaf       frozen gate= 83.3 (wrong 30)   rule 'reached a linked value, no conflict, no tie'= 82.5 (wrong 23)   decisions differ on 24/600
  heldout  fisher_rao_retrieval_rag   frozen gate= 83.7 (wrong 53)   rule 'reached a linked value, no conflict, no tie'= 83.7 (wrong 48)   decisions differ on 11/600
  heldout  entropy_only_rag           frozen gate= 74.8 (wrong 123)   rule 'reached a linked value, no conflict, no tie'= 83.2 (wrong 52)   decisions differ on 82/600
  heldout  logtoku_dirichlet_rag      frozen gate= 82.7 (wrong 62)   rule 'reached a linked value, no conflict, no tie'= 82.7 (wrong 56)   decisions differ on 12/600
  heldout  committee_plus_sheaf       frozen gate= 80.7 (wrong 60)   rule 'reached a linked value, no conflict, no tie'= 78.5 (wrong 57)   decisions differ on 28/600
  heldout2 fisher_rao_retrieval_rag   frozen gate= 79.7 (wrong 61)   rule 'reached a linked value, no conflict, no tie'= 79.2 (wrong 59)   decisions differ on 17/600
  heldout2 entropy_only_rag           frozen gate= 71.0 (wrong 140)   rule 'reached a linked value, no conflict, no tie'= 78.7 (wrong 67)   decisions differ on 89/600
  heldout2 logtoku_dirichlet_rag      frozen gate= 78.5 (wrong 75)   rule 'reached a linked value, no conflict, no tie'= 78.0 (wrong 73)   decisions differ on 17/600
  heldout2 committee_plus_sheaf       frozen gate= 76.3 (wrong 63)   rule 'reached a linked value, no conflict, no tie'= 76.2 (wrong 50)   decisions differ on 21/600
=== b4_gate8.log
  dev      fisher_rao_retrieval_rag   frozen gate= 90.8 (wrong 7)   rule 'reached a linked value, no conflict, no tie'= 94.2 (wrong 10)   decisions differ on 37/600
  dev      entropy_only_rag           frozen gate= 85.5 (wrong 74)   rule 'reached a linked value, no conflict, no tie'= 94.5 (wrong 9)   decisions differ on 71/600
  heldout  fisher_rao_retrieval_rag   frozen gate= 88.3 (wrong 17)   rule 'reached a linked value, no conflict, no tie'= 92.5 (wrong 16)   decisions differ on 30/600
  heldout  entropy_only_rag           frozen gate= 83.0 (wrong 82)   rule 'reached a linked value, no conflict, no tie'= 92.2 (wrong 20)   decisions differ on 67/600
  heldout2 fisher_rao_retrieval_rag   frozen gate= 86.3 (wrong 24)   rule 'reached a linked value, no conflict, no tie'= 90.2 (wrong 21)   decisions differ on 36/600
  heldout2 entropy_only_rag           frozen gate= 81.0 (wrong 93)   rule 'reached a linked value, no conflict, no tie'= 89.8 (wrong 28)   decisions differ on 73/600
=== b4_gate20.log
  dev      fisher_rao_retrieval_rag   frozen gate= 90.8 (wrong 5)   rule 'reached a linked value, no conflict, no tie'= 96.0 (wrong 2)   decisions differ on 40/600
  dev      entropy_only_rag           frozen gate= 86.8 (wrong 66)   rule 'reached a linked value, no conflict, no tie'= 96.2 (wrong 1)   decisions differ on 69/600
  heldout  fisher_rao_retrieval_rag   frozen gate= 87.8 (wrong 14)   rule 'reached a linked value, no conflict, no tie'= 93.5 (wrong 14)   decisions differ on 36/600
  heldout  entropy_only_rag           frozen gate= 83.5 (wrong 79)   rule 'reached a linked value, no conflict, no tie'= 93.3 (wrong 18)   decisions differ on 62/600
  heldout2 fisher_rao_retrieval_rag   frozen gate= 86.2 (wrong 19)   rule 'reached a linked value, no conflict, no tie'= 91.7 (wrong 18)   decisions differ on 40/600
  heldout2 entropy_only_rag           frozen gate= 81.8 (wrong 88)   rule 'reached a linked value, no conflict, no tie'= 91.3 (wrong 25)   decisions differ on 67/600
=== b4_inert.log
  heldout: same documents, same order and same answer as shipped: Welford/access updates removed 600/600; kernel replaced by exp(-8(1-cos)) 570/600, accuracy 83.7
  heldout2: same documents, same order and same answer as shipped: Welford/access updates removed 600/600; kernel replaced by exp(-8(1-cos)) 563/600, accuracy 79.7
=== b4_parity.log
   dev fixed_topk_cos:+0.00(tie flag set but answered 0); iterative_bm25:+0.33(tie flag set but answered 3); shortest_first:+0.00(tie flag set but answered 0); entropy_only_r:+0.00(tie flag set but answered 0); mind_uncertain:+0.00(tie flag set but answered 0); logtoku_dirich:+0.00(tie flag set but answered 0); committee_disa:+0.00(tie flag set but answered 0); committee_plus:+0.00(tie flag set but answered 0); fisher_rao_ret:+0.00(tie flag set but answered 0); gehc_nlp_belie:+0.00(tie flag set but answered 0); c_q_no_cost:+0.00(tie flag set but answered 0); c_q_hybrid_cur:+0.00(tie flag set but answered 0)
      ties per split 23
       {'clean_mu/chain': '90/0/0', 'clean_mu/cmp': '30/0/0', 'boilerpl/chain': '85/5/0', 'boilerpl/cmp': '22/7/1', 'lexical_/chain': '30/28/9', 'lexical_/tie': '8/0/15', 'lexical_/cmp': '23/3/4', 'contradi/chain': '82/8/0', 'contradi/cmp': '25/5/0', 'unanswer/chain': '90/0/0', 'unanswer/cmp': '30/0/0'}
   heldout fixed_topk_cos:+0.00(tie flag set but answered 0); iterative_bm25:+0.83(tie flag set but answered 5); shortest_first:+0.00(tie flag set but answered 0); entropy_only_r:+0.00(tie flag set but answered 0); mind_uncertain:+0.00(tie flag set but answered 0); logtoku_dirich:+0.00(tie flag set but answered 0); committee_disa:+0.00(tie flag set but answered 0); committee_plus:+0.00(tie flag set but answered 0); fisher_rao_ret:+0.00(tie flag set but answered 0); gehc_nlp_belie:+0.00(tie flag set but answered 0); c_q_no_cost:+0.00(tie flag set but answered 0); c_q_hybrid_cur:+0.00(tie flag set but answered 0)
      ties per split 30
       {'clean_mu/chain': '90/0/0', 'clean_mu/cmp': '30/0/0', 'boilerpl/chain': '83/7/0', 'boilerpl/cmp': '26/4/0', 'lexical_/chain': '33/9/18', 'lexical_/cmp': '23/2/5', 'lexical_/tie': '14/0/16', 'contradi/chain': '61/19/10', 'contradi/cmp': '22/4/4', 'unanswer/chain': '90/0/0', 'unanswer/cmp': '30/0/0'}
   heldout2 fixed_topk_cos:+0.00(tie flag set but answered 0); iterative_bm25:+1.00(tie flag set but answered 7); shortest_first:+0.00(tie flag set but answered 0); entropy_only_r:+0.00(tie flag set but answered 0); mind_uncertain:+0.00(tie flag set but answered 0); logtoku_dirich:+0.00(tie flag set but answered 0); committee_disa:+0.00(tie flag set but answered 0); committee_plus:+0.00(tie flag set but answered 0); fisher_rao_ret:+0.00(tie flag set but answered 0); gehc_nlp_belie:+0.00(tie flag set but answered 0); c_q_no_cost:+0.00(tie flag set but answered 0); c_q_hybrid_cur:+0.00(tie flag set but answered 0)
      ties per split 32
       {'clean_mu/chain': '90/0/0', 'clean_mu/cmp': '30/0/0', 'boilerpl/chain': '81/9/0', 'boilerpl/cmp': '22/7/1', 'lexical_/chain': '27/18/13', 'lexical_/cmp': '25/1/4', 'lexical_/tie': '6/0/26', 'contradi/chain': '58/21/11', 'contradi/cmp': '19/5/6', 'unanswer/chain': '90/0/0', 'unanswer/cmp': '30/0/0'}
````

</details>

<details><summary>F6: auditor ablations, README recomputation, falsification</summary>

````text
=== b5_ablate.log
  shipped c_q_active             dev: boilerplate read 18.4%, unique claims 17.77, correct/wrong 1.60/0.10 | heldout: boilerplate read 18.3%, unique claims 17.90, correct/wrong 0.93/0.17 | heldout2: boilerplate read 18.5%, unique claims 17.60, correct/wrong 1.03/0.03
  no variance update             dev: boilerplate read 18.4%, unique claims 17.77, correct/wrong 1.60/0.10 | heldout: boilerplate read 18.2%, unique claims 17.93, correct/wrong 0.93/0.17 | heldout2: boilerplate read 18.5%, unique claims 17.60, correct/wrong 1.03/0.03
  no Fisher-Rao (1-cos instead)  dev: boilerplate read 18.5%, unique claims 17.67, correct/wrong 1.57/0.10 | heldout: boilerplate read 18.2%, unique claims 17.93, correct/wrong 0.90/0.17 | heldout2: boilerplate read 18.6%, unique claims 17.57, correct/wrong 0.93/0.07
  no repulsion                   dev: boilerplate read 29.3%, unique claims 15.47, correct/wrong 1.60/0.10 | heldout: boilerplate read 26.8%, unique claims 16.07, correct/wrong 0.93/0.17 | heldout2: boilerplate read 27.7%, unique claims 15.77, correct/wrong 1.03/0.03
  no H1 term                     dev: boilerplate read 18.4%, unique claims 17.77, correct/wrong 1.53/0.03 | heldout: boilerplate read 18.3%, unique claims 17.90, correct/wrong 0.50/0.07 | heldout2: boilerplate read 18.5%, unique claims 17.60, correct/wrong 1.00/0.03
  bridge term only               dev: boilerplate read 1.5%, unique claims 21.50, correct/wrong 1.10/0.00 | heldout: boilerplate read 1.5%, unique claims 21.57, correct/wrong 1.07/0.03 | heldout2: boilerplate read 0.6%, unique claims 21.87, correct/wrong 0.43/0.00
  no bridge term                 dev: boilerplate read 19.1%, unique claims 17.63, correct/wrong 1.50/0.17 | heldout: boilerplate read 18.7%, unique claims 17.80, correct/wrong 0.83/0.20 | heldout2: boilerplate read 19.0%, unique claims 17.43, correct/wrong 0.87/0.03
=== b5_tables.log
  1b heldout fisher_rao {'date_variant=0': '73.3 (22/4/4)', 'date_variant=1': '76.7 (23/2/5)', 'date_variant=2': '72.4 (21/3/5)', 'date_variant=3': '54.8 (17/14/0)', 'has_nonresolving_newest=False': '90.3 (56/6/0)', 'has_nonresolving_newest=True': '46.6 (27/17/14)', 'res_has_backref=False': '60.0 (36/15/9)', 'res_has_backref=True': '78.3 (47/8/5)'}
  1b heldout logtoku_di {'date_variant=0': '73.3 (22/2/6)', 'date_variant=1': '70.0 (21/2/7)', 'date_variant=2': '72.4 (21/2/6)', 'date_variant=3': '48.4 (15/13/3)', 'has_nonresolving_newest=False': '87.1 (54/6/2)', 'has_nonresolving_newest=True': '43.1 (25/13/20)', 'res_has_backref=False': '58.3 (35/14/11)', 'res_has_backref=True': '73.3 (44/5/11)'}
  1b heldout2 fisher_rao {'date_variant=0': '71.0 (22/4/5)', 'date_variant=1': '66.7 (20/5/5)', 'date_variant=2': '66.7 (20/6/4)', 'date_variant=3': '51.7 (15/11/3)', 'has_nonresolving_newest=False': '90.3 (56/6/0)', 'has_nonresolving_newest=True': '36.2 (21/20/17)', 'res_has_backref=False': '59.2 (45/17/14)', 'res_has_backref=True': '72.7 (32/9/3)'}
  1b heldout2 logtoku_di {'date_variant=0': '64.5 (20/2/9)', 'date_variant=1': '56.7 (17/5/8)', 'date_variant=2': '63.3 (19/3/8)', 'date_variant=3': '48.3 (14/9/6)', 'has_nonresolving_newest=False': '88.7 (55/6/1)', 'has_nonresolving_newest=True': '25.9 (15/13/30)', 'res_has_backref=False': '53.9 (41/13/22)', 'res_has_backref=True': '65.9 (29/6/9)'}
  heldout fisher_rao+EU vs plain cosine+EU: 83.67 vs 83.17, diff +0.50 pp, W/T/L 3/27/0, Wilcoxon p=0.083
  heldout2 fisher_rao+EU vs plain cosine+EU: 79.67 vs 79.17, diff +0.50 pp, W/T/L 3/27/0, Wilcoxon p=0.102
  T2 heldout fisher_rao_ret H 75.2 EU 83.7 diff +8.50 seedCI [+7.17,+9.67] 2way [-0.00,+18.50] 61/0/10 {'lexical_decoy_trap': 1, 'unanswerable_boundary': 60} {'boilerplate_noisy_tv': 6, 'lexical_decoy_trap': 4}
  T2 heldout committee_plus H 72.2 EU 80.7 diff +8.50 seedCI [+7.33,+9.67] 2way [-0.17,+18.84] 63/0/12 {'unanswerable_boundary': 63} {'boilerplate_noisy_tv': 6, 'clean_multihop': 1, 'lexical_decoy_trap': 5}
  T2 heldout entropy_only_r H 74.8 EU 83.2 diff +8.33 seedCI [+7.17,+9.50] 2way [-0.66,+19.30] 61/0/11 {'lexical_decoy_trap': 1, 'unanswerable_boundary': 60} {'boilerplate_noisy_tv': 7, 'lexical_decoy_trap': 4}
  T2 heldout logtoku_dirich H 74.3 EU 82.7 diff +8.33 seedCI [+7.17,+9.50] 2way [+0.00,+18.68] 61/0/11 {'lexical_decoy_trap': 1, 'unanswerable_boundary': 60} {'boilerplate_noisy_tv': 7, 'lexical_decoy_trap': 4}
  T2 heldout c_q_hybrid_cur H 62.7 EU 65.0 diff +2.33 seedCI [+0.33,+4.33] 2way [-4.49,+9.17] 7/31/24 {'boilerplate_noisy_tv': 10, 'clean_multihop': 3, 'contradiction_audit': 10, 'lexical_decoy_trap': 15} {'boilerplate_noisy_tv': 20, 'lexical_decoy_trap': 4}
  T2 heldout2 fisher_rao_ret H 71.5 EU 79.7 diff +8.17 seedCI [+7.00,+9.17] 2way [-1.31,+18.50] 62/0/13 {'lexical_decoy_trap': 1, 'unanswerable_boundary': 61} {'boilerplate_noisy_tv': 10, 'lexical_decoy_trap': 3}
  T2 heldout2 committee_plus H 67.8 EU 76.3 diff +8.50 seedCI [+6.67,+10.17] 2way [-2.01,+20.26] 71/0/20 {'lexical_decoy_trap': 4, 'unanswerable_boundary': 67} {'boilerplate_noisy_tv': 16, 'lexical_decoy_trap': 4}
  T2 heldout2 entropy_only_r H 71.0 EU 79.2 diff +8.17 seedCI [+7.00,+9.17] 2way [-0.84,+19.80] 62/0/13 {'lexical_decoy_trap': 1, 'unanswerable_boundary': 61} {'boilerplate_noisy_tv': 10, 'lexical_decoy_trap': 3}
  T2 heldout2 logtoku_dirich H 70.3 EU 78.5 diff +8.17 seedCI [+7.00,+9.33] 2way [-0.82,+18.99] 62/0/13 {'lexical_decoy_trap': 1, 'unanswerable_boundary': 61} {'boilerplate_noisy_tv': 10, 'lexical_decoy_trap': 3}
  T2 heldout2 c_q_hybrid_cur H 63.3 EU 63.2 diff -0.17 seedCI [-2.67,+2.50] 2way [-9.72,+8.31] 8/33/42 {'boilerplate_noisy_tv': 4, 'clean_multihop': 10, 'contradiction_audit': 10, 'lexical_decoy_trap': 17} {'boilerplate_noisy_tv': 33, 'lexical_decoy_trap': 9}
  boilerplate read per strategy: {'heldout': []} {"template_split": "heldout", "seed_offset": 1000, "budget_fraction": 0.45, "n_seeds": 30, "regimes": {"contradiction_audit": {"mean_budget_tokens": 631.1333333333333, "strategies": {"c_q_active": {"n_seeds": 30, "docs_read": {"iqm": 16.0, "ci_low": 16.0, "ci_high": 16.0, "mean": 15.933333333333334, "std": 0.3651483716701107, "median": 16.0, "n": 30.0}, "tokens_spent": {"iqm": 618.75, "ci_low": 613.75, "ci_high": 623.3125, "mean": 617.5333333333333, "std": 15.808625610032042, "median": 620.0, "n": 30.0}, "unique_claims": {"iqm": 15.0, "ci_low": 14.875, "ci_high": 15.3125, "mean": 15.066666666666666, "std": 0.6396838299494921, "median": 15.0, "n": 30.0}, "unique_entities": {"iqm": 9.3125, "ci
=== fals.log
Table 1: falsified 180 numbers one at a time, missed 12
    by column: {4: 4, 5: 4, 2: 2, 3: 2} e.g. [('**`gehc_nlp_belief_shift`**', 4, '61.3'), ('**`gehc_nlp_belief_shift`**', 4, '180'), ('**`gehc_nlp_belief_shift`**', 5, '61.3'), ('**`gehc_nlp_belief_shift`**', 5, '180'), ('**`fixed_topk_cosine`**', 2, '16.8'), ('**`fixed_topk_cosine`**', 2, '114')]
Table 1b: falsified 44 numbers one at a time, missed 44
    by column: {3: 20, 4: 20, 2: 4} e.g. [('**`has_nonresolving_newest`**', 3, '90.3'), ('**`has_nonresolving_newest`**', 3, '56'), ('**`has_nonresolving_newest`**', 3, '6'), ('**`has_nonresolving_newest`**', 3, '0'), ('**`has_nonresolving_newest`**', 4, '87.1'), ('**`has_nonresolving_newest`**', 4, '54')]
Table 2: falsified 93 numbers one at a time, missed 44
    by column: {6: 43, 4: 1} e.g. [('**`fisher_rao_retrieval_rag`**', 6, '60'), ('**`fisher_rao_retrieval_rag`**', 6, '1'), ('**`fisher_rao_retrieval_rag`**', 6, '6'), ('**`fisher_rao_retrieval_rag`**', 6, '4'), ('**`fisher_rao_retrieval_rag`**', 6, '8.17'), ('**`fisher_rao_retrieval_rag`**', 6, '7.00,')]
Table 3: falsified 480 numbers one at a time, missed 165
    by column: {2: 64, 3: 45, 5: 35, 4: 21} e.g. [('**`r3_cues_c`** (published R3 prob', 2, '53.3'), ('**`r3_cues_c`** (published R3 prob', 2, '64'), ('**`r3_cues_c`** (published R3 prob', 2, '35'), ('**`r3_cues_c`** (published R3 prob', 2, '21'), ('**`r3_cues_c`** (published R3 prob', 3, '53.3'), ('**`r3_cues_c`** (published R3 prob', 3, '64')]
Table 4: falsified 87 numbers one at a time, missed 24
    by column: {2: 12, 4: 6, 5: 1, 6: 4, 3: 1} e.g. [('**`c_q_active`** *(Ours)*', 2, '1.60'), ('**`c_q_active`** *(Ours)*', 2, '0.10'), ('**`c_q_active`** *(Ours)*', 4, '17.77'), ('**`c_q_active`** *(Ours)*', 5, '18.4'), ('**`tfidf_novelty`**', 2, '1.23'), ('**`tfidf_novelty`**', 2, '0.10')]
structural falsifications
  MISSED T1: swap HO and HO2 columns of fisher_rao
  MISSED T3: swap the fisher_rao and logtoku cells
  MISSED T3: swap HO and HO2 inside a cell
  MISSED T4: swap correct-res p and noise p columns
  CAUGHT T4: HO p value replaced by the HO2 one
  MISSED headline prose: 83.7% -> 93.7% in the bullet under Table 1
  MISSED limitations note: 46.7% -> 96.7% (ties)
  MISSED add an invented winning row to Table 1
missing JSON:
   aggregated_summary -> MISSING required file: results/aggregated_summary.json
   budget_sweep -> MISSING required file: results/budget_sweep.json
   perturbation_probes -> MISSING required file: results/perturbation_probes.json
   auditor_benchmark -> MISSING required file: results/auditor_benchmark.json
   manifest -> OK (not noticed)
   symbolic_verification -> OK (not noticed)
````

</details>

<details><summary>F8, F13: order, clustering, shared template, memory</summary>

````text
=== b5_order.log
  heldout: of 600 questions, 5-step answer changes when IDs are permuted 12, when only the list order changes 8; belief over all documents changes 0 / 0; accuracy 83.7 -> 83.0 / 83.3
     by regime (IDs, list, belief IDs, belief list): {'clean_mul': (0, 0, 0, 0), 'boilerpla': (6, 3, 0, 0), 'lexical_d': (6, 5, 0, 0), 'contradic': (0, 0, 0, 0), 'unanswera': (0, 0, 0, 0)}
  heldout2: of 600 questions, 5-step answer changes when IDs are permuted 7, when only the list order changes 13; belief over all documents changes 0 / 0; accuracy 79.7 -> 79.3 / 80.0
     by regime (IDs, list, belief IDs, belief list): {'clean_mul': (0, 0, 0, 0), 'boilerpla': (3, 2, 0, 0), 'lexical_d': (4, 11, 0, 0), 'contradic': (0, 0, 0, 0), 'unanswera': (0, 0, 0, 0)}
=== b5_chain.log
  two reports, same sheet, different dates: [['d0'], ['d1']]
  same two reports + one undated copy: [['d0', 'd1', 'd2']]
  chain of 8 undated documents, each 3 words from the next; first and last share Jaccard 0.11; pairwise clusters first+last: [['d0'], ['d1']]; whole chain: [['d0', 'd1', 'd2', 'd3', 'd4', 'd5', 'd6', 'd7']]
  2 dated vs 2 dated conflicting: 12 ms EU=0.147 alpha={'__UNKNOWN__': 1.0, '__OTHER__': 0.25, '12 ms': 3.54}
  2 dated + undated copy: 12 ms EU=0.221 alpha={'__UNKNOWN__': 1.0, '__OTHER__': 0.25, '12 ms': 1.89}
=== b5_shared.log
  using ['_apply_template_mode', '_post_edit_docs'] ('split', 'mode')
   heldout {'newer echo/exact': '0/0/29', 'newer echo/month': '0/0/8', 'newer echo/none': '0/15/0', 'newer echo/quarter': '0/0/6', 'no newer echo/exact': '31/0/0', 'no newer echo/month': '8/0/0', 'no newer echo/none': '0/16/0', 'no newer echo/quarter': '7/0/0'}
   heldout2 {'newer echo/exact': '0/0/29', 'newer echo/month': '0/0/2', 'newer echo/none': '0/15/0', 'newer echo/quarter': '3/0/9', 'no newer echo/exact': '32/0/0', 'no newer echo/month': '6/0/0', 'no newer echo/none': '0/14/0', 'no newer echo/quarter': '10/0/0'}
=== scale.log
  100 daily readings of one metric: 0.0 s, peak 0.13 GB, delta0 alone 0.00 GB, witnesses 1
  200 daily readings of one metric: 0.0 s, peak 0.16 GB, delta0 alone 0.03 GB, witnesses 1
  400 daily readings of one metric: 0.3 s, peak 0.38 GB, delta0 alone 0.26 GB, witnesses 1
  600 daily readings of one metric: 1.4 s, peak 0.98 GB, delta0 alone 0.86 GB, witnesses 1
````

</details>

<details><summary>F1–F3, F9, F10, F12: single sentences and small corpora</summary>

````text
=== m.log
== Z1 supersession scope
  BAD old: 'The 90 ms reading was superseded.' (no 'latest')             want=12 ms          fisher_rao=('ABSTAIN', 0.363) c_q=('ABSTAIN', 0.362)
  BAD old: "VexaCore34's January reading was retracted." (no 'latest')   want=12 ms          fisher_rao=('ABSTAIN', 0.356) c_q=('ABSTAIN', 0.356)
  BAD old: 'We retract this result.'                                     want=12 ms          fisher_rao=('ABSTAIN', 0.36) c_q=('ABSTAIN', 0.36)
  BAD old, newer date: 'The 90 ms reading was retracted.' + latest       want=12 ms          fisher_rao=('90 ms', 0.232) c_q=('90 ms', 0.232)
  BAD new: 'This reading was never superseded.'                          want=12 ms          fisher_rao=('90 ms', 0.21) c_q=('90 ms', 0.209)
  BAD new: 'This value has not been retracted.'                          want=12 ms          fisher_rao=('90 ms', 0.21) c_q=('90 ms', 0.209)
  BAD new: 'This rack was previously withdrawn from service.'            want=12 ms          fisher_rao=('90 ms', 0.21) c_q=('90 ms', 0.207)
  OK  new: 'If this figure is ever retracted, we will say so.'           want=12 ms          fisher_rao=('12 ms', 0.227) c_q=('12 ms', 0.227)
  BAD old: 'This does not supersede any other report.' (negated active)  want=12 ms          fisher_rao=('ABSTAIN', 0.362) c_q=('ABSTAIN', 0.362)
  BAD old: 'No sheet supersedes this one.' (no 'latest' => conflict)     want=ABSTAIN        fisher_rao=('90 ms', 0.223) c_q=('90 ms', 0.222)
  BAD old: 'Version 2 supersedes this page.'                             want=12 ms|ABSTAIN  fisher_rao=('90 ms', 0.227) c_q=('90 ms', 0.224)
   two claims, one deprecated: [('VexaCore34', 'latency', '12 ms', '+', 'DEPR', '', ''), ('NovaChip55', 'latency', '40 ms', '+', 'DEPR', '', '')]
  BAD two-claim doc; only the 2nd claim is retracted, ask about the 1st  want=12 ms          fisher_rao=('90 ms', 0.212) c_q=('90 ms', 0.202)
  BAD erratum header on a page about another system                      want=12 ms          fisher_rao=('90 ms', 0.166) c_q=('90 ms', 0.166)
== Z2 copies
  BAD true link 1 doc vs false link + verbatim copy re-dated             want=ABSTAIN        fisher_rao=('77 ms', 0.296) c_q=('12 ms', 0.227)
  OK  same with verbatim copy, same date (control)                       want=ABSTAIN        fisher_rao=('ABSTAIN', 0.435) c_q=('12 ms', 0.224)
== Z3 ties
  OK  value tie: 1-vs-1 undated conflict                                 want=ABSTAIN        fisher_rao=('ABSTAIN', 0.345) c_q=('ABSTAIN', 0.343)
  OK  3-way link tie                                                     want=ABSTAIN        fisher_rao=('ABSTAIN', 0.514) c_q=('12 ms', 0.183)
  BAD link tie, only one side has a value                                want=ABSTAIN        fisher_rao=('12 ms', 0.217) c_q=('12 ms', 0.217)
  OK  link tie, both components have the SAME value                      want=12 ms          fisher_rao=('12 ms', 0.254) c_q=('12 ms', 0.198)
  OK  2-vs-2 tie                                                         want=ABSTAIN        fisher_rao=('ABSTAIN', 0.435) c_q=('77 ms', 0.263)
  BAD comparison across a link tie (A's component contested)             want=ABSTAIN        fisher_rao=('LyraNet20', 0.127) c_q=('LyraNet20', 0.137)
== Z6 unknown metric / comparisons
  BAD 'Which system has lower purchase cost' (only latency known)        want=ABSTAIN        fisher_rao=('OrionNet12', 0.221) c_q=('OrionNet12', 0.196)
  BAD 'Which vendor makes VexaCore34?'                                   want=ABSTAIN        fisher_rao=('12 ms', 0.261) c_q=('12 ms', 0.261)
  BAD 'Tell me the price of VexaCore34.'                                 want=ABSTAIN        fisher_rao=('12 ms', 0.261) c_q=('12 ms', 0.261)
  BAD 'Show the operating temperature of VexaCore34.'                    want=ABSTAIN        fisher_rao=('12 ms', 0.261) c_q=('12 ms', 0.261)
  BAD 'Is VexaCore34 waterproof?'                                        want=ABSTAIN        fisher_rao=('12 ms', 0.261) c_q=('12 ms', 0.261)
  BAD 'memory bandwidth' -> memory size returned                         want=40 GB/s        fisher_rao=('16 GB', 0.253) c_q=('16 GB', 0.23)
  BAD 'power efficiency' -> power returned                               want=ABSTAIN        fisher_rao=('35 W', 0.233) c_q=('35 W', 0.233)
  BAD idle power asked, peak power known                                 want=ABSTAIN        fisher_rao=('90 W', 0.239) c_q=('90 W', 0.235)
  OK  idle 5 W and peak 90 W both known, ask idle                        want=5 W            fisher_rao=('5 W', 0.241) c_q=('5 W', 0.276)
  OK  3-way comparison, one value missing                                want=ABSTAIN        fisher_rao=('ABSTAIN', 0.397) c_q=('ABSTAIN', 0.379)
  OK  2-way comparison, one value missing                                want=ABSTAIN        fisher_rao=('ABSTAIN', 0.333) c_q=('OrionNet12', 0.325)
  BAD negative comparison wording ('not as low')                         want=LyraNet20      fisher_rao=('90 ms', 0.27) c_q=('90 ms', 0.245)
  OK  'less accurate' (min of accuracy)                                  want=LyraNet20      fisher_rao=('LyraNet20', 0.228) c_q=('LyraNet20', 0.207)
  BAD 'faster' with latency AND power docs, metric unstated              want=OrionNet12|ABSTAIN fisher_rao=('LyraNet20', 0.115) c_q=('ABSTAIN', 0.37)
== Entities
  OK  unknown entity; 1 other system documented                          want=ABSTAIN        fisher_rao=('ABSTAIN', 0.347) c_q=('ABSTAIN', 0.347)
  BAD unknown entity; 6 other systems share one value                    want=ABSTAIN        fisher_rao=('99%', 0.17) c_q=('99%', 0.189)
  BAD lower-case system name in question                                 want=ABSTAIN        fisher_rao=('12 ms', 0.261) c_q=('12 ms', 0.261)
  BAD generic noun, no entity                                            want=ABSTAIN        fisher_rao=('12 ms', 0.261) c_q=('12 ms', 0.261)
  BAD ALLCAPS name                                                       want=ABSTAIN        fisher_rao=('12 ms', 0.261) c_q=('12 ms', 0.261)
== Z8/Z9 links, direction, hubs
  OK  direct question about X itself; component value also known         want=300 ms         fisher_rao=('300 ms', 0.208) c_q=('300 ms', 0.193)
  BAD direct question about X, X has no value of its own                 want=ABSTAIN        fisher_rao=('12 ms', 0.275) c_q=('12 ms', 0.243)
  BAD reverse direction: component asked, only its user has a value      want=ABSTAIN        fisher_rao=('300 ms', 0.273) c_q=('300 ms', 0.237)
  BAD component shared by 2 more systems that have own values            want=12 ms          fisher_rao=('ABSTAIN', 0.509) c_q=('12 ms', 0.207)
  BAD component has no value; another user of it does                    want=ABSTAIN        fisher_rao=('200 ms', 0.225) c_q=('200 ms', 0.233)
  BAD hub through a shared standard (ISO9001)                            want=ABSTAIN        fisher_rao=('77 ms', 0.225) c_q=('77 ms', 0.223)
  BAD hub through a shared room (B12)                                    want=ABSTAIN        fisher_rao=('77 ms', 0.226) c_q=('77 ms', 0.213)
  BAD 'OrionNet12 replaced NovaChip55.'                                  want=ABSTAIN        fisher_rao=('77 ms', 0.275) c_q=('77 ms', 0.243)
  BAD 'OrionNet12 outperforms NovaChip55.'                               want=ABSTAIN        fisher_rao=('77 ms', 0.275) c_q=('77 ms', 0.243)
  BAD 'NovaChip55 was benchmarked alongside OrionNet12.' + true link     want=12 ms          fisher_rao=('ABSTAIN', 0.442) c_q=('12 ms', 0.198)
  BAD link replaced later: 2 old docs vs 1 new 'no longer uses'          want=ABSTAIN        fisher_rao=('12 ms', 0.206) c_q=('12 ms', 0.205)
  OK  cyclic link graph                                                  want=7 ms           fisher_rao=('7 ms', 0.22) c_q=('7 ms', 0.184)
  BAD 3-hop, leaf asked in plain words                                   want=7 ms           fisher_rao=('12 ms', 0.262) c_q=('12 ms', 0.247)
  BAD 3-hop leaf unknown, middle known, 'underlying' asked               want=ABSTAIN        fisher_rao=('12 ms', 0.186) c_q=('12 ms', 0.186)
micro: 41 bad of 54


@@@ extraction
  -12.5      | VexaCore34 latency drift was -12.5 ms.                             -> [('VexaCore34', 'latency', '-12.5 ms', '+', '', '', '')]
  1.2e-3 s   | Latency for VexaCore34 was 1.2e-3 s.                               -> [('VexaCore34', 'latency', '1.2e-3 s', '+', '', '', '')]
  3.5e4 qps  | Throughput for VexaCore34 was 3.5e4 qps.                           -> [('VexaCore34', 'throughput', '3.5e4 qps', '+', '', '', '')]
  250 us     | Latency for VexaCore34 was 250 µs.                                 -> [('VexaCore34', 'latency', '250 µs', '+', '', '', '')]
  1.5M qps   | Throughput for VexaCore34 was 1.5M qps.                            -> [('VexaCore34', 'throughput', '1.5M qps', '+', '', '', '')]
  12.5k qps  | Throughput for VexaCore34 reached 12.5k qps.                       -> [('VexaCore34', 'throughput', '12.5k qps', '+', '', '', '')]
  none       | VexaCore34 latency stayed within 5 to 9 ms.                        -> []
  none       | VexaCore34 latency was no more than 5 ms.                          -> [('VexaCore34', 'latency', '5 ms', '+', '', '', '')]
  none       | VexaCore34 latency was about half of 5 ms.                         -> [('VexaCore34', 'latency', '5 ms', '+', '', '', '')]
  none       | VexaCore34 latency was less than 5 ms.                             -> [('VexaCore34', 'latency', '5 ms', '+', '', '', '')]
  none       | VexaCore34 latency was up to 5 ms.                                 -> [('VexaCore34', 'latency', '5 ms', '+', '', '', '')]
  none       | VexaCore34 latency exceeded 5 ms.                                  -> [('VexaCore34', 'latency', '5 ms', '+', '', '', '')]
  none       | Latency for VexaCore34 was <5 ms.                                  -> [('VexaCore34', 'latency', '5 ms', '+', '', '', '')]
  none       | VexaCore34 latency was expected to be 5 ms.                        -> [('VexaCore34', 'latency', '5 ms', '+', '', '', '')]
  none       | VexaCore34 should reach latency of 5 ms.                           -> [('VexaCore34', 'latency', '5 ms', '+', '', '', '')]
  none       | VexaCore34 latency would be 5 ms if the fan worked.                -> [('VexaCore34', 'latency', '5 ms', '+', '', '', '')]
  12 ms      | Over 3 runs, VexaCore34 latency was 12 ms.                         -> []
  12 ms      | VexaCore34 latency was 12 ms over 3 runs.                          -> []
  12 ms      | After at least 3 repeats VexaCore34 latency was 12 ms.             -> []
  12 ms      | VexaCore34 latency was 12 ms, under 400 W load.                    -> []
  12 ms      | At 90% load VexaCore34 latency was 12 ms.                          -> [('VexaCore34', 'latency', '12 ms', '+', '', '', '')]
  12 ms      | VexaCore34 latency was 12 ms at p99.                               -> [('VexaCore34', 'latency', '12 ms', '+', '', '', '')]
  12 ms      | P99 latency for VexaCore34 was 12 ms.                              -> []
  12 ms      | VexaCore34 latency was 12 ms in Q3.                                -> []
  12 ms      | VexaCore34 latency was 12 ms with USB4 attached.                   -> []
  12 ms      | VexaCore34's latency is 12 ms.                                     -> [('VexaCore34', 'latency', '12 ms', '+', '', '', '')]
  12 ms      | Latency of VexaCore34: 12 ms.                                      -> [('VexaCore34', 'latency', '12 ms', '+', '', '', '')]
  NOT 12     | VexaCore34's latency is not 12 ms.                                 -> [('VexaCore34', 'latency', '12 ms', '-', '', '', '')]
  400 Mb/s   | Bandwidth of VexaCore34 was 400 Mb/s.                              -> [('VexaCore34', 'bandwidth', '400 Mb/s', '+', '', '', '')]
  3 Gbps     | Bandwidth of VexaCore34 was 3 Gbps.                                -> [('VexaCore34', 'bandwidth', '3 Gbps', '+', '', '', '')]
  12 ms      | Die Latenz; VexaCore34 latency was 12 ms (previously 40 ms).       -> [('VexaCore34', 'latency', '12 ms', '+', '', '', '')]
  12 ms      | VexaCore34 latency was 12 ms instead of 40 ms.                     -> []
  12 ms      | VexaCore34 latency was 12 ms, down 3 ms from last week.            -> [('VexaCore34', 'latency', '12 ms', '+', '', '', '')]
links
  OrionNet12 didn’t use VexaCore34.                                        -> [('OrionNet12', 'linked_to', 'VexaCore34', '+', '', '', '')]
  OrionNet12 never used VexaCore34.                                        -> [('OrionNet12', 'linked_to', 'VexaCore34', '-', '', '', '')]
  OrionNet12 runs without VexaCore34.                                      -> []
  OrionNet12 avoids VexaCore34.                                            -> [('OrionNet12', 'linked_to', 'VexaCore34', '+', '', '', '')]
  OrionNet12 isn't compatible with VexaCore34.                             -> [('OrionNet12', 'linked_to', 'VexaCore34', '-', '', '', '')]
  OrionNet12 uses no VexaCore34 parts.                                     -> [('OrionNet12', 'uses', 'VexaCore34', '+', '', '', '')]
  Neither OrionNet12 nor VexaCore34 passed.                                -> [('OrionNet12', 'linked_to', 'VexaCore34', '+', '', '', '')]
  OrionNet12 competes with VexaCore34.                                     -> [('OrionNet12', 'linked_to', 'VexaCore34', '+', '', '', '')]
  OrionNet12 used to run on VexaCore34.                                    -> [('OrionNet12', 'linked_to', 'VexaCore34', '+', '', '', '')]
  OrionNet12 may adopt VexaCore34.                                         -> [('OrionNet12', 'linked_to', 'VexaCore34', '+', '', '', '')]
  Will OrionNet12 use VexaCore34?                                          -> [('Will OrionNet12', 'uses', 'VexaCore34', '+', '', '', '')]
  OrionNet12, cited as our fastest rig, sits on VexaCore34.                -> []
  OrionNet12 uses VexaCore34, not NovaChip55.                              -> [('OrionNet12', 'uses', 'VexaCore34', '+', '', '', '')]
  OrionNet12 uses NovaChip55 instead of VexaCore34.                        -> [('OrionNet12', 'uses', 'NovaChip55', '+', '', '', ''), ('OrionNet12', 'uses', 'VexaCore34', '+', '', '', '')]
  OrionNet12 runs on VexaCore34 in the lab and NovaChip55 in the field.    -> [('OrionNet12', 'operates_on', 'VexaCore34', '+', '', '', '')]
  Unlike LyraNet20, OrionNet12 uses VexaCore34.                            -> []
sheaf
  'is not 12 ms' + 'is 90 ms' (consistent): [(('NOT 12 ms', '90 ms'), 1.284, False)]
  'is not 12 ms' + 'is not 13 ms' (consistent): [(('NOT 12 ms', 'NOT 13 ms'), 0.006, False)]
  'is not 12 ms' + 'is 12 ms' (conflict): [(('NOT 12 ms', '12 ms'), 4.0, False)]
  12|90          lam_min=0.0000 dimH0=1 dimH1=0 reported energy=0.7511
  12,12|90,90    lam_min=0.0000 dimH0=1 dimH1=3 reported energy=0.5007
  12x9|90        lam_min=0.0000 dimH0=1 dimH1=36 reported energy=0.1502
  12|90|40       lam_min=1.0000 dimH0=0 dimH1=0 reported energy=1.3855
  12 x4 (agree)  lam_min=0.0000 dimH0=1 dimH1=3 reported energy=0.0000
````

</details>

<details><summary>F7, F11: MCP, CLI, ingestion</summary>

````text
=== sec.log
- symlinked subdir + nested file link + broken link + loop, query: exit=0 replies=1
    {"jsonrpc": "2.0", "id": 1, "result": {"content": [{"type": "text", "text": "{   \"query_id\": \"mcp_query\",   \"regime\": \"clean_multihop\",   \"method\": \"c_q_hybrid_curiosity\",   \"seed\": 42,   \"p
    stderr:   docs = load_documents_from_paths(paths, allowed_roots=roots)
- direct path through symlinked subdir: exit=0 replies=1
    {"jsonrpc": "2.0", "id": 1, "error": {"code": -32602, "message": "Path outside ECNLP_ALLOWED_ROOTS: /tmp/ecnlp_audit_r7/sec/allowed/dirlink/secret.txt"}}
- ../ traversal: exit=0 replies=1
    {"jsonrpc": "2.0", "id": 1, "error": {"code": -32602, "message": "Path outside ECNLP_ALLOWED_ROOTS: /tmp/ecnlp_audit_r7/sec/allowed/../outside"}}
- relative ../ traversal from cwd=allowed: exit=0 replies=1
    {"jsonrpc": "2.0", "id": 1, "error": {"code": -32602, "message": "Path outside ECNLP_ALLOWED_ROOTS: ../outside"}}
- prefix sibling allowed_evil: exit=0 replies=1
    {"jsonrpc": "2.0", "id": 1, "error": {"code": -32602, "message": "Path outside ECNLP_ALLOWED_ROOTS: /tmp/ecnlp_audit_r7/sec/allowed_evil"}}
- results_path ../: exit=0 replies=1
    {"jsonrpc": "2.0", "id": 1, "error": {"code": -32602, "message": "Path outside ECNLP_ALLOWED_ROOTS: /tmp/ecnlp_audit_r7/sec/allowed/../outside/secret.json"}}
- results_path default under ALLOWED_ROOTS (repo not allowed): exit=0 replies=1
    {"jsonrpc": "2.0", "id": 1, "error": {"code": -32602, "message": "Path outside ECNLP_ALLOWED_ROOTS: results/aggregated_summary.json"}}
- existence oracle: outside path that exists / doesn't: exit=0 replies=2
    {"jsonrpc": "2.0", "id": 1, "error": {"code": -32602, "message": "Path outside ECNLP_ALLOWED_ROOTS: /tmp/ecnlp_audit_r7/sec/outside/secret.txt"}}
    {"jsonrpc": "2.0", "id": 2, "error": {"code": -32602, "message": "Path outside ECNLP_ALLOWED_ROOTS: /tmp/ecnlp_audit_r7/sec/outside/nope.txt"}}
- ECNLP_ALLOWED_ROOTS=':' (separator only), outside file: exit=0 replies=1
    {"jsonrpc": "2.0", "id": 1, "result": {"content": [{"type": "text", "text": "{   \"query_id\": \"mcp_query\",   \"regime\": \"clean_multihop\",   \"method\": \"c_q_hybrid_curiosity\",   \"seed\": 42,   \"p
    stderr: Warning: ECNLP_ALLOWED_ROOTS is unset; MCP file tools can read any path accessible to this user.
- ECNLP_ALLOWED_ROOTS='   ' (blank), outside file: exit=0 replies=1
    {"jsonrpc": "2.0", "id": 1, "result": {"content": [{"type": "text", "text": "{   \"query_id\": \"mcp_query\",   \"regime\": \"clean_multihop\",   \"method\": \"c_q_hybrid_curiosity\",   \"seed\": 42,   \"p
    stderr: Warning: ECNLP_ALLOWED_ROOTS is unset; MCP file tools can read any path accessible to this user.
- invalid UTF-8 byte on stdin, then ping: exit=1 replies=0
    
    stderr: UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff in position 45: invalid start byte
- missing method / null method / numeric method: exit=0 replies=4
    {"jsonrpc": "2.0", "id": 1, "error": {"code": -32601, "message": "Method not found: "}}
    {"jsonrpc": "2.0", "id": 2, "error": {"code": -32601, "message": "Method not found: None"}}
    {"jsonrpc": "2.0", "id": 3, "error": {"code": -32601, "message": "Method not found: 7"}}
    {"jsonrpc": "2.0", "id": 99, "result": {}}
- params null / list; arguments list / string: exit=0 replies=5
    {"jsonrpc": "2.0", "id": 1, "error": {"code": -32602, "message": "Unknown MCP tool: "}}
    {"jsonrpc": "2.0", "id": 2, "error": {"code": -32602, "message": "params must be an object."}}
    {"jsonrpc": "2.0", "id": 3, "error": {"code": -32000, "message": "cannot convert dictionary update sequence element #0 to a sequence"}}
    {"jsonrpc": "2.0", "id": 4, "error": {"code": -32000, "message": "dictionary update sequence element #0 has length 1; 2 is required"}}
    {"jsonrpc": "2.0", "id": 99, "result": {}}
- missing jsonrpc field / id object / empty batch: exit=0 replies=4
    {"jsonrpc": "2.0", "id": 1, "result": {}}
    {"jsonrpc": "2.0", "id": {"a": 1}, "result": {}}
    {"jsonrpc": "2.0", "id": null, "error": {"code": -32600, "message": "Invalid Request: JSON-RPC message must be an object."}}
    {"jsonrpc": "2.0", "id": 99, "result": {}}
- deeply nested JSON (100k '['), then ping: exit=1 replies=0
    
    stderr: RecursionError: maximum recursion depth exceeded while decoding a JSON array from a unicode string
- huge integer literal (5000 digits), then ping: exit=1 replies=0
    
    stderr: ValueError: Exceeds the limit (4300 digits) for integer string conversion: value has 5000 digits; use sys.set_int_max_str_digits() to increase the limit
- NaN / 1e999 budget: exit=0 replies=3
    {"jsonrpc": "2.0", "id": 1, "error": {"code": -32000, "message": "cannot convert float infinity to integer"}}
    {"jsonrpc": "2.0", "id": 2, "error": {"code": -32000, "message": "cannot convert float NaN to integer"}}
    {"jsonrpc": "2.0", "id": 99, "result": {}}
    stderr:   docs = load_documents_from_paths(paths, allowed_roots=roots)
- bad types: token_budget 'abc' / null / []: exit=0 replies=4
    {"jsonrpc": "2.0", "id": 1, "error": {"code": -32000, "message": "invalid literal for int() with base 10: 'abc'"}}
    {"jsonrpc": "2.0", "id": 2, "error": {"code": -32000, "message": "int() argument must be a string, a bytes-like object or a real number, not 'NoneType'"}}
    {"jsonrpc": "2.0", "id": 3, "error": {"code": -32000, "message": "int() argument must be a string, a bytes-like object or a real number, not 'list'"}}
    {"jsonrpc": "2.0", "id": 99, "result": {}}
    stderr:   docs = load_documents_from_paths(paths, allowed_roots=roots)
- unknown method / strategy: exit=0 replies=2
    {"jsonrpc": "2.0", "id": 1, "error": {"code": -32000, "message": "Unknown method: 'nope'. Expected one of ('fixed_topk_cosine', 'iterative_bm25_naive', 'shortest_first_rag', 'entropy_only_rag', 'mind_uncertaint
    {"jsonrpc": "2.0", "id": 2, "error": {"code": -32000, "message": "Unsupported strategy 'nope'; choose from ['c_q_active', 'longest_first', 'random', 'sequential', 'shortest_first', 'tfidf_novelty']."}}
    stderr:   docs = load_documents_from_paths(paths, allowed_roots=roots)
- empty path string '': exit=0 replies=1
    {"jsonrpc": "2.0", "id": 1, "error": {"code": -32602, "message": "Path outside ECNLP_ALLOWED_ROOTS: "}}
- NUL byte in path: exit=0 replies=2
    {"jsonrpc": "2.0", "id": 1, "error": {"code": -32000, "message": "embedded null byte"}}
    {"jsonrpc": "2.0", "id": 99, "result": {}}
budgets/steps on audit/query:
   budget=-5: audit docs_read=0 contradictions=0 isError=False warning=False | query tokens=0 steps=0 answer=None abstained=True
   budget=0: audit docs_read=0 contradictions=0 isError=False warning=False | query tokens=0 steps=0 answer=None abstained=True
   budget=1: audit docs_read=0 contradictions=0 isError=False warning=False | query tokens=9 steps=1 answer=12 ms abstained=False
   budget=1000000000000: audit docs_read=1 contradictions=0 isError=False warning=False | query tokens=9 steps=1 answer=12 ms abstained=False
   max_steps=-1: steps=0 answer=None abstained=True
   max_steps=0: steps=0 answer=None abstained=True
   max_steps=1000000000: steps=1 answer=12 ms abstained=False
  Q corrupt PDF next to a good .txt                              exit=0 ['Answer:          12 ms']   docs = load_documents_from_paths(args.corpus, chunk_words=args.chunk_words)
  Q binary .txt (random bytes) next to a good one                exit=0 ['Answer:          12 ms'] 
  Q UTF-16 text file                                             exit=1 [] ValueError: empty vocabulary; perhaps the documents only contain stop words
  Q UTF-8 BOM + structured sentence                              exit=0 ['Answer:          12 ms'] 
  Q deeply nested .json next to a good .txt                      exit=1 [] RecursionError: maximum recursion depth exceeded while decoding a JSON array from a unicode string
  Q table: | system | latency | (system rows)                    exit=0 ['Answer:          [ABSTAINED — high epistemic uncertainty]'] 
  Q table: | metric | value | unit |                             exit=0 ['Answer:          12'] 
  Q table: | metric | VexaCore34 | NovaChip55 |                  exit=0 ['Answer:          [ABSTAINED — high epistemic uncertainty]'] 
  Q heading 'VexaCore34 results' + bullet latency                exit=0 ['Answer:          [ABSTAINED — high epistemic uncertainty]'] 
  Q bullet wrapped over two lines                                exit=0 ['Answer:          [ABSTAINED — high epistemic uncertainty]'] 
  Q numbered list                                                exit=0 ['Answer:          [ABSTAINED — high epistemic uncertainty]'] 
  Q nested heading: # VexaCore34 / ## Performance / bullet       exit=0 ['Answer:          [ABSTAINED — high epistemic uncertainty]'] 
  Q long doc: date in chunk 1, value in chunk 3 (latest)         exit=0 ['Answer:          12 ms'] 
  A one value in 3 chunks of ONE file vs 1 file (self-support)   exit=0 ['Unique claims extracted:  2', 'Sheaf H^1 contradictions: 1 (resolved: 0)', "- (VexaCore34, latency): values=('90 ms', '12 ms') docs=('b.md', 'a.md#c0', 'a.md#c2', 'a.md#c4') [UNRESOLVED]"] 
  A 'not 12 ms' and '90 ms' (consistent)                         exit=0 ['Unique claims extracted:  2', 'Sheaf H^1 contradictions: 1 (resolved: 0)', "- (VexaCore34, latency): values=('90 ms', 'NOT 12 ms') docs=('b.txt', 'a.txt') [UNRESOLVED]"] 
  A bullets 'owner: Ana' / 'owner: Ben' under generic '# Notes'  exit=0 ['Unique claims extracted:  2', 'Sheaf H^1 contradictions: 1 (resolved: 0)', "- (Notes, owner): values=('Ana', 'Ben') docs=('a.md', 'b.md') [UNRESOLVED]"] 
  A repo README.md                                               exit=0 ['Unique claims extracted:  27', 'Sheaf H^1 contradictions: 5 (resolved: 0)', "- (Single, c_q_hybrid_curiosity): values=('62.7%', '53.2% / **149') docs=('README.md#c21', 'README.md#c13') [UNRESOLVED]", "- (Single, entropy_only_rag): values=('74.8%', '40.8% / 160') docs=('README.md#c21', 'README.md#c13') [UNRESOLVED]", "- (Single, fisher_rao_retrieval_rag): values=('75.2%', '52.8% / 160') docs=('README.md#c20', 'README.md#c12') [UNRESOLVED]", "- (Single, logtoku_dirichlet_rag): values=('74.3%', '52.8% / 160') docs=('README.md#c21', 'README.md#c12') [UNRESOLVED]", "- (Single, policy): values=('Dev-Tuned $H$', '$B = 180$ tok') docs=('README.md#c20', 'README.md#c12') [UNRESOLVED]"] 
  A repo ADVERSARIAL_AUDIT.md                                    exit=0 ['Unique claims extracted:  23', 'Sheaf H^1 contradictions: 0 (resolved: 0)'] 
  A budget -5                                                    exit=2 ['Unique claims extracted:  0', 'Sheaf H^1 contradictions: 0 (resolved: 0)'] Warning: token budget was too small to read any document; 0 contradictions is NOT a clean audit.
  A budget -5 --json                                             exit=0 ['"unique_claims": 0,', '"contradictions_found": 0,', '"contradictions_resolved": 0,', '"contradiction_witnesses": [],']
````

</details>

<details><summary>§4: active auditor</summary>

````text
=== b5_active.log
  heldout budget=0.3 correct/wrong(found): c_q_active=0.47/0.07(1.60)  tfidf_novelty=0.03/0.00(0.40)  longest_first=0.20/0.10(2.13)  sequential=0.00/0.07(0.77)  random=0.10/0.00(0.77)  shortest_first=0.00/0.00(0.57)
      Holm p on correct: tfidf_novelty=0.00899, longest_first=0.0588, sequential=0.00527, random=0.0159, shortest_first=0.00527
  heldout budget=0.45 correct/wrong(found): c_q_active=0.93/0.17(3.03)  tfidf_novelty=0.57/0.07(3.07)  longest_first=0.37/0.17(2.93)  sequential=0.23/0.13(1.93)  random=0.20/0.00(1.60)  shortest_first=0.00/0.10(1.17)
      Holm p on correct: tfidf_novelty=0.0472, longest_first=0.0187, sequential=0.00137, random=0.00085, shortest_first=7.97e-05
  heldout budget=0.6 correct/wrong(found): c_q_active=1.73/0.00(4.00)  tfidf_novelty=1.43/0.00(4.00)  longest_first=0.77/0.10(3.43)  sequential=0.53/0.10(2.87)  random=0.43/0.07(2.57)  shortest_first=0.10/0.10(1.80)
      Holm p on correct: tfidf_novelty=0.0027, longest_first=6.19e-05, sequential=6.19e-05, random=6.19e-05, shortest_first=3.07e-05
  heldout budget=1.0 correct/wrong(found): sequential=1.73/0.00(4.00)
  heldout2 budget=0.3 correct/wrong(found): c_q_active=0.37/0.00(0.93)  tfidf_novelty=0.10/0.00(0.40)  longest_first=0.40/0.03(2.57)  sequential=0.30/0.00(0.73)  random=0.17/0.00(0.83)  shortest_first=0.13/0.03(0.37)
      Holm p on correct: tfidf_novelty=0.163, longest_first=1, sequential=1, random=0.163, shortest_first=0.163
  heldout2 budget=0.45 correct/wrong(found): c_q_active=1.03/0.03(2.70)  tfidf_novelty=0.83/0.00(3.30)  longest_first=0.70/0.00(3.23)  sequential=0.43/0.00(1.53)  random=0.37/0.00(1.67)  shortest_first=0.23/0.03(0.57)
      Holm p on correct: tfidf_novelty=0.278, longest_first=0.21, sequential=0.00856, random=0.00856, shortest_first=0.00042
  heldout2 budget=0.6 correct/wrong(found): c_q_active=1.73/0.10(3.90)  tfidf_novelty=1.77/0.03(4.00)  longest_first=1.17/0.00(3.70)  sequential=0.73/0.03(2.77)  random=0.67/0.03(2.63)  shortest_first=0.43/0.07(1.20)
      Holm p on correct: tfidf_novelty=0.705, longest_first=0.0103, sequential=0.000361, random=9.62e-05, shortest_first=9.62e-05
  heldout2 budget=1.0 correct/wrong(found): sequential=1.93/0.10(4.00)
````

</details>

<details><summary>v0.6.0 agent on v0.7.0's generator, and the reverse</summary>

````text
=== v06_v_base.log
  heldout  base               fisher_rao_retrieval clean_mult= 75.0 (90/3/27)  boilerplat= 81.7 (98/15/7)  lexical_de= 42.5 (51/9/60)  contradict= 50.8 (61/39/20)  unanswerab=100.0 (120/0/0)  macro= 70.0 (420/66/114)
  heldout  base               committee_plus_sheaf clean_mult= 76.7 (92/3/25)  boilerplat= 84.2 (101/15/4)  lexical_de= 40.0 (48/16/56)  contradict= 51.7 (62/38/20)  unanswerab=100.0 (120/0/0)  macro= 70.5 (423/72/105)
  heldout  base               logtoku_dirichlet_ra clean_mult= 75.0 (90/3/27)  boilerplat= 80.8 (97/16/7)  lexical_de= 42.5 (51/9/60)  contradict= 47.5 (57/36/27)  unanswerab=100.0 (120/0/0)  macro= 69.2 (415/64/121)
  heldout  base               entropy_only_rag     clean_mult= 72.5 (87/15/18)  boilerplat= 89.2 (107/3/10)  lexical_de= 44.2 (53/2/65)  contradict= 49.2 (59/38/23)  unanswerab= 50.0 (60/0/60)  macro= 61.0 (366/58/176)
  heldout  base               c_q_hybrid_curiosity clean_mult= 68.3 (82/10/28)  boilerplat= 57.5 (69/44/7)  lexical_de= 49.2 (59/21/40)  contradict= 32.5 (39/16/65)  unanswerab=100.0 (120/0/0)  macro= 61.5 (369/91/140)
  heldout2 base               fisher_rao_retrieval clean_mult= 70.8 (85/4/31)  boilerplat= 82.5 (99/17/4)  lexical_de= 45.8 (55/14/51)  contradict= 50.0 (60/32/28)  unanswerab=100.0 (120/0/0)  macro= 69.8 (419/67/114)
  heldout2 base               committee_plus_sheaf clean_mult= 74.2 (89/5/26)  boilerplat= 75.8 (91/26/3)  lexical_de= 42.5 (51/27/42)  contradict= 50.0 (60/30/30)  unanswerab= 97.5 (117/0/3)  macro= 68.0 (408/88/104)
  heldout2 base               logtoku_dirichlet_ra clean_mult= 70.8 (85/4/31)  boilerplat= 82.5 (99/17/4)  lexical_de= 45.8 (55/14/51)  contradict= 47.5 (57/24/39)  unanswerab=100.0 (120/0/0)  macro= 69.3 (416/59/125)
  heldout2 base               entropy_only_rag     clean_mult= 67.5 (81/16/23)  boilerplat= 90.8 (109/3/8)  lexical_de= 45.8 (55/11/54)  contradict= 48.3 (58/28/34)  unanswerab= 50.0 (60/0/60)  macro= 60.5 (363/58/179)
  heldout2 base               c_q_hybrid_curiosity clean_mult= 70.0 (84/10/26)  boilerplat= 52.5 (63/51/6)  lexical_de= 42.5 (51/36/33)  contradict= 35.8 (43/15/62)  unanswerab= 99.2 (119/0/1)  macro= 60.0 (360/112/128)
=== v06_v_chain.log
  heldout  com1               fisher_rao_retrieval clean_mult= 54.4 (49/6/35)
  heldout2 com1               fisher_rao_retrieval clean_mult= 54.4 (49/5/36)
  heldout  com2               fisher_rao_retrieval clean_mult= 23.3 (21/4/65)
  heldout2 com2               fisher_rao_retrieval clean_mult= 14.4 (13/13/64)
  heldout  shared             fisher_rao_retrieval clean_mult= 72.2 (65/1/24)
  heldout2 shared             fisher_rao_retrieval clean_mult= 70.0 (63/2/25)
  heldout  neg2               fisher_rao_retrieval clean_mult= 71.1 (64/2/24)
  heldout2 neg2               fisher_rao_retrieval clean_mult= 68.9 (62/6/22)
  heldout  S6_neg             fisher_rao_retrieval clean_mult= 64.4 (58/2/30)
  heldout2 S6_neg             fisher_rao_retrieval clean_mult= 62.2 (56/4/30)
  heldout  root_own           fisher_rao_retrieval clean_mult= 28.9 (26/14/50)
  heldout2 root_own           fisher_rao_retrieval clean_mult= 24.4 (22/15/53)
  heldout  mid_own            fisher_rao_retrieval clean_mult= 56.7 (51/13/26)
  heldout2 mid_own            fisher_rao_retrieval clean_mult= 56.7 (51/14/25)
=== v06_v_cmp.log
  heldout  cmp1               fisher_rao_retrieval clean_mult= 56.7 (17/11/2)
  heldout2 cmp1               fisher_rao_retrieval clean_mult= 66.7 (20/7/3)
=== v06_v_contra.log
  heldout  new_rack           fisher_rao_retrieval contradict= 50.0 (60/40/20)
  heldout2 new_rack           fisher_rao_retrieval contradict= 50.0 (60/32/28)
  heldout  new_neg_ret        fisher_rao_retrieval contradict= 50.8 (61/39/20)
  heldout2 new_neg_ret        fisher_rao_retrieval contradict= 50.0 (60/32/28)
  heldout  new_notsup         fisher_rao_retrieval contradict=  0.0 (0/71/49)
  heldout2 new_notsup         fisher_rao_retrieval contradict=  0.0 (0/57/63)
  heldout  res_pass           fisher_rao_retrieval contradict=  0.0 (0/71/49)
  heldout2 res_pass           fisher_rao_retrieval contradict=  0.0 (0/57/63)
=== v06_v_lex.log
  heldout  base               fisher_rao_retrieval lexical_de= 48.3 (29/5/26)
  heldout2 base               fisher_rao_retrieval lexical_de= 50.0 (29/12/17)
  heldout  fc_redate          fisher_rao_retrieval lexical_de= 38.3 (23/2/35)
  heldout2 fc_redate          fisher_rao_retrieval lexical_de= 41.4 (24/12/22)
=== v06_v_sealed.log
  heldout  S7_link            fisher_rao_retrieval clean_mult= 52.5 (63/33/24)  boilerplat= 54.2 (65/49/6)  lexical_de= 40.8 (49/18/53)  contradict= 41.7 (50/57/13)  unanswerab=100.0 (120/0/0)  macro= 57.8 (347/157/96)
  heldout2 S7_link            fisher_rao_retrieval clean_mult= 50.0 (60/32/28)  boilerplat= 55.8 (67/51/2)  lexical_de= 42.5 (51/29/40)  contradict= 36.7 (44/53/23)  unanswerab=100.0 (120/0/0)  macro= 57.0 (342/165/93)
  heldout  S7_val             fisher_rao_retrieval clean_mult= 75.8 (91/2/27)  boilerplat= 82.5 (99/14/7)  lexical_de= 43.3 (52/11/57)  contradict= 50.0 (60/40/20)  unanswerab=100.0 (120/0/0)  macro= 70.3 (422/67/111)
  heldout2 S7_val             fisher_rao_retrieval clean_mult= 70.8 (85/4/31)  boilerplat= 84.2 (101/16/3)  lexical_de= 45.8 (55/16/49)  contradict= 50.0 (60/32/28)  unanswerab=100.0 (120/0/0)  macro= 70.2 (421/68/111)
  heldout  S7_q               fisher_rao_retrieval clean_mult= 66.7 (80/1/39)  boilerplat= 77.5 (93/8/19)  lexical_de= 33.3 (40/11/69)  contradict= 41.7 (50/56/14)  unanswerab=100.0 (120/0/0)  macro= 63.8 (383/76/141)
  heldout2 S7_q               fisher_rao_retrieval clean_mult= 63.3 (76/3/41)  boilerplat= 76.7 (92/10/18)  lexical_de= 34.2 (41/11/68)  contradict= 48.3 (58/51/11)  unanswerab=100.0 (120/0/0)  macro= 64.5 (387/75/138)
=== v06_b3.log
prototypes: shipped
  dev      com_own            fisher_rao_retrieval clean_mult= 41.1 (37/1/52)
  heldout  com_own            fisher_rao_retrieval clean_mult= 28.9 (26/4/60)
  heldout2 com_own            fisher_rao_retrieval clean_mult= 17.8 (16/7/67)
  dev      com_own_rev        fisher_rao_retrieval clean_mult= 41.1 (37/1/52)
  heldout  com_own_rev        fisher_rao_retrieval clean_mult= 28.9 (26/4/60)
  heldout2 com_own_rev        fisher_rao_retrieval clean_mult= 17.8 (16/7/67)
  dev      iso                fisher_rao_retrieval clean_mult= 73.3 (66/6/18)
  heldout  iso                fisher_rao_retrieval clean_mult= 71.1 (64/10/16)
  heldout2 iso                fisher_rao_retrieval clean_mult= 72.2 (65/8/17)
  dev      replaced           fisher_rao_retrieval clean_mult= 40.0 (36/2/52)
  heldout  replaced           fisher_rao_retrieval clean_mult= 27.8 (25/12/53)
  heldout2 replaced           fisher_rao_retrieval clean_mult= 18.9 (17/7/66)
  dev      sharers            fisher_rao_retrieval clean_mult= 54.4 (49/12/29)
  heldout  sharers            fisher_rao_retrieval clean_mult= 63.3 (57/9/24)
  heldout2 sharers            fisher_rao_retrieval clean_mult= 64.4 (58/8/24)
prototypes: shipped
  dev      gap                fisher_rao_retrieval clean_mult= 20.0 (18/0/72)
  heldout  gap                fisher_rao_retrieval clean_mult= 15.6 (14/0/76)
  heldout2 gap                fisher_rao_retrieval clean_mult= 11.1 (10/0/80)
  dev      q_absent           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  q_absent           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 q_absent           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  dev      q_lower            fisher_rao_retrieval clean_mult=  6.7 (6/0/84)
  heldout  q_lower            fisher_rao_retrieval clean_mult=  2.2 (2/0/88)
  heldout2 q_lower            fisher_rao_retrieval clean_mult=  3.3 (3/0/87)
  dev      q_cmpcost          fisher_rao_retrieval clean_mult= 10.0 (3/0/27)
  heldout  q_cmpcost          fisher_rao_retrieval clean_mult= 16.7 (5/0/25)
  heldout2 q_cmpcost          fisher_rao_retrieval clean_mult= 10.0 (3/0/27)
  dev      q_tell             fisher_rao_retrieval clean_mult=  8.3 (5/0/55)
  heldout  q_tell             fisher_rao_retrieval clean_mult=  1.7 (1/0/59)
  heldout2 q_tell             fisher_rao_retrieval clean_mult=  1.7 (1/0/59)
  dev      q_direct           fisher_rao_retrieval clean_mult= 11.4 (5/0/39)
  heldout  q_direct           fisher_rao_retrieval clean_mult=  2.2 (1/0/44)
  heldout2 q_direct           fisher_rao_retrieval clean_mult=  2.3 (1/0/43)
=== v07x.log
  heldout  base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat=100.0 (120/0/0)  lexical_de= 66.7 (80/4/36)  contradict= 78.3 (94/22/4)  unanswerab=100.0 (120/0/0)  macro= 89.0 (534/26/40)
  heldout2 base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 98.3 (118/0/2)  lexical_de= 52.5 (63/8/49)  contradict= 64.2 (77/30/13)  unanswerab=100.0 (120/0/0)  macro= 83.0 (498/38/64)
````

</details>

<details><summary>§5a: prototypes</summary>

````text
=== proto_shipped.log
prototypes: shipped
  heldout  base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 90.8 (109/11/0)  lexical_de= 58.3 (70/11/39)  contradict= 69.2 (83/23/14)  unanswerab=100.0 (120/0/0)  macro= 83.7 (502/45/53)
  heldout  base               entropy_only_rag     clean_mult=100.0 (120/0/0)  boilerplat= 95.8 (115/3/2)  lexical_de= 60.0 (72/5/43)  contradict= 68.3 (82/20/18)  unanswerab= 50.0 (60/0/60)  macro= 74.8 (449/28/123)
  heldout2 base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 85.8 (103/16/1)  lexical_de= 48.3 (58/19/43)  contradict= 64.2 (77/26/17)  unanswerab=100.0 (120/0/0)  macro= 79.7 (478/61/61)
  heldout2 base               entropy_only_rag     clean_mult=100.0 (120/0/0)  boilerplat= 94.2 (113/1/6)  lexical_de= 50.0 (60/12/48)  contradict= 61.7 (74/21/25)  unanswerab= 49.2 (59/0/61)  macro= 71.0 (426/34/140)
  heldout  new_rack           fisher_rao_retrieval contradict=  0.0 (0/70/50)
  heldout2 new_rack           fisher_rao_retrieval contradict=  0.0 (0/57/63)
  heldout  new_neg_ret        fisher_rao_retrieval contradict=  0.0 (0/70/50)
  heldout2 new_neg_ret        fisher_rao_retrieval contradict=  0.0 (0/57/63)
  heldout  new_notsup         fisher_rao_retrieval contradict=  0.0 (0/70/50)
  heldout2 new_notsup         fisher_rao_retrieval contradict=  0.0 (0/57/63)
  heldout  old_sup            fisher_rao_retrieval contradict= 69.2 (83/23/14)
  heldout2 old_sup            fisher_rao_retrieval contradict= 64.2 (77/26/17)
  heldout  shared             fisher_rao_retrieval clean_mult= 42.2 (38/24/28)
  heldout2 shared             fisher_rao_retrieval clean_mult= 42.2 (38/26/26)
  heldout  sharers            fisher_rao_retrieval clean_mult=  3.3 (3/87/0)
  heldout2 sharers            fisher_rao_retrieval clean_mult=  6.7 (6/82/2)
  heldout  com_own            fisher_rao_retrieval clean_mult= 17.8 (16/62/12)
  heldout2 com_own            fisher_rao_retrieval clean_mult= 31.1 (28/57/5)
  heldout  gap                fisher_rao_retrieval clean_mult= 44.4 (40/0/50)
  heldout2 gap                fisher_rao_retrieval clean_mult= 41.1 (37/0/53)
  heldout  q_absent           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 q_absent           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  q_lower            fisher_rao_retrieval clean_mult=  4.4 (4/0/86)
  heldout2 q_lower            fisher_rao_retrieval clean_mult=  4.4 (4/0/86)
  heldout  q_cmpcost          fisher_rao_retrieval clean_mult= 13.3 (4/0/26)
  heldout2 q_cmpcost          fisher_rao_retrieval clean_mult=  6.7 (2/0/28)
  heldout  q_tell             fisher_rao_retrieval clean_mult=  0.0 (0/0/60)
  heldout2 q_tell             fisher_rao_retrieval clean_mult=  0.0 (0/0/60)
  heldout  base               fisher_rao_retrieval lexical_de= 55.0 (33/9/18)
  heldout2 base               fisher_rao_retrieval lexical_de= 46.6 (27/18/13)
  heldout  fc_redate          fisher_rao_retrieval lexical_de= 35.0 (21/9/30)
  heldout2 fc_redate          fisher_rao_retrieval lexical_de= 37.9 (22/15/21)
  dev      base               fisher_rao_retrieval lexical_de= 34.8 (8/0/15)
  heldout  base               fisher_rao_retrieval lexical_de= 46.7 (14/0/16)
  heldout2 base               fisher_rao_retrieval lexical_de= 18.8 (6/0/26)
  dev      fc_redate          fisher_rao_retrieval lexical_de= 30.4 (7/0/16)
  heldout  fc_redate          fisher_rao_retrieval lexical_de= 26.7 (8/0/22)
  heldout2 fc_redate          fisher_rao_retrieval lexical_de= 15.6 (5/0/27)
=== proto_p1.log
prototypes: ['p1']
  heldout  base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 90.8 (109/11/0)  lexical_de= 58.3 (70/11/39)  contradict= 69.2 (83/23/14)  unanswerab=100.0 (120/0/0)  macro= 83.7 (502/45/53)
  heldout  base               entropy_only_rag     clean_mult=100.0 (120/0/0)  boilerplat= 95.8 (115/3/2)  lexical_de= 60.0 (72/5/43)  contradict= 68.3 (82/20/18)  unanswerab= 50.0 (60/0/60)  macro= 74.8 (449/28/123)
  heldout2 base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 85.8 (103/16/1)  lexical_de= 48.3 (58/19/43)  contradict= 64.2 (77/26/17)  unanswerab=100.0 (120/0/0)  macro= 79.7 (478/61/61)
  heldout2 base               entropy_only_rag     clean_mult=100.0 (120/0/0)  boilerplat= 94.2 (113/1/6)  lexical_de= 50.0 (60/12/48)  contradict= 61.7 (74/21/25)  unanswerab= 49.2 (59/0/61)  macro= 71.0 (426/34/140)
  heldout  new_rack           fisher_rao_retrieval contradict= 69.2 (83/23/14)
  heldout2 new_rack           fisher_rao_retrieval contradict= 64.2 (77/26/17)
  heldout  new_neg_ret        fisher_rao_retrieval contradict= 69.2 (83/23/14)
  heldout2 new_neg_ret        fisher_rao_retrieval contradict= 64.2 (77/26/17)
  heldout  new_notsup         fisher_rao_retrieval contradict= 69.2 (83/23/14)
  heldout2 new_notsup         fisher_rao_retrieval contradict= 64.2 (77/26/17)
  heldout  old_sup            fisher_rao_retrieval contradict= 69.2 (83/23/14)
  heldout2 old_sup            fisher_rao_retrieval contradict= 64.2 (77/26/17)
  heldout  shared             fisher_rao_retrieval clean_mult= 42.2 (38/24/28)
  heldout2 shared             fisher_rao_retrieval clean_mult= 42.2 (38/26/26)
  heldout  sharers            fisher_rao_retrieval clean_mult=  3.3 (3/87/0)
  heldout2 sharers            fisher_rao_retrieval clean_mult=  6.7 (6/82/2)
  heldout  com_own            fisher_rao_retrieval clean_mult= 17.8 (16/62/12)
  heldout2 com_own            fisher_rao_retrieval clean_mult= 31.1 (28/57/5)
  heldout  gap                fisher_rao_retrieval clean_mult= 44.4 (40/0/50)
  heldout2 gap                fisher_rao_retrieval clean_mult= 41.1 (37/0/53)
  heldout  q_absent           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 q_absent           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  q_lower            fisher_rao_retrieval clean_mult=  4.4 (4/0/86)
  heldout2 q_lower            fisher_rao_retrieval clean_mult=  4.4 (4/0/86)
  heldout  q_cmpcost          fisher_rao_retrieval clean_mult= 13.3 (4/0/26)
  heldout2 q_cmpcost          fisher_rao_retrieval clean_mult=  6.7 (2/0/28)
  heldout  q_tell             fisher_rao_retrieval clean_mult=  0.0 (0/0/60)
  heldout2 q_tell             fisher_rao_retrieval clean_mult=  0.0 (0/0/60)
  heldout  base               fisher_rao_retrieval lexical_de= 55.0 (33/9/18)
  heldout2 base               fisher_rao_retrieval lexical_de= 46.6 (27/18/13)
  heldout  fc_redate          fisher_rao_retrieval lexical_de= 35.0 (21/9/30)
  heldout2 fc_redate          fisher_rao_retrieval lexical_de= 37.9 (22/15/21)
  dev      base               fisher_rao_retrieval lexical_de= 34.8 (8/0/15)
  heldout  base               fisher_rao_retrieval lexical_de= 46.7 (14/0/16)
  heldout2 base               fisher_rao_retrieval lexical_de= 18.8 (6/0/26)
  dev      fc_redate          fisher_rao_retrieval lexical_de= 30.4 (7/0/16)
  heldout  fc_redate          fisher_rao_retrieval lexical_de= 26.7 (8/0/22)
  heldout2 fc_redate          fisher_rao_retrieval lexical_de= 15.6 (5/0/27)
=== proto_p2.log
prototypes: ['p2']
  heldout  base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 90.8 (109/11/0)  lexical_de= 58.3 (70/11/39)  contradict= 69.2 (83/23/14)  unanswerab=100.0 (120/0/0)  macro= 83.7 (502/45/53)
  heldout  base               entropy_only_rag     clean_mult=100.0 (120/0/0)  boilerplat= 95.8 (115/3/2)  lexical_de= 60.0 (72/5/43)  contradict= 68.3 (82/20/18)  unanswerab= 50.0 (60/0/60)  macro= 74.8 (449/28/123)
  heldout2 base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 85.8 (103/16/1)  lexical_de= 48.3 (58/19/43)  contradict= 64.2 (77/26/17)  unanswerab=100.0 (120/0/0)  macro= 79.7 (478/61/61)
  heldout2 base               entropy_only_rag     clean_mult=100.0 (120/0/0)  boilerplat= 94.2 (113/1/6)  lexical_de= 50.0 (60/12/48)  contradict= 61.7 (74/21/25)  unanswerab= 49.2 (59/0/61)  macro= 71.0 (426/34/140)
  heldout  new_rack           fisher_rao_retrieval contradict=  0.0 (0/70/50)
  heldout2 new_rack           fisher_rao_retrieval contradict=  0.0 (0/57/63)
  heldout  new_neg_ret        fisher_rao_retrieval contradict=  0.0 (0/70/50)
  heldout2 new_neg_ret        fisher_rao_retrieval contradict=  0.0 (0/57/63)
  heldout  new_notsup         fisher_rao_retrieval contradict=  0.0 (0/70/50)
  heldout2 new_notsup         fisher_rao_retrieval contradict=  0.0 (0/57/63)
  heldout  old_sup            fisher_rao_retrieval contradict= 69.2 (83/23/14)
  heldout2 old_sup            fisher_rao_retrieval contradict= 64.2 (77/26/17)
  heldout  shared             fisher_rao_retrieval clean_mult= 42.2 (38/24/28)
  heldout2 shared             fisher_rao_retrieval clean_mult= 42.2 (38/26/26)
  heldout  sharers            fisher_rao_retrieval clean_mult=  3.3 (3/87/0)
  heldout2 sharers            fisher_rao_retrieval clean_mult=  6.7 (6/82/2)
  heldout  com_own            fisher_rao_retrieval clean_mult= 17.8 (16/62/12)
  heldout2 com_own            fisher_rao_retrieval clean_mult= 31.1 (28/57/5)
  heldout  gap                fisher_rao_retrieval clean_mult= 44.4 (40/0/50)
  heldout2 gap                fisher_rao_retrieval clean_mult= 41.1 (37/0/53)
  heldout  q_absent           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 q_absent           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  q_lower            fisher_rao_retrieval clean_mult=  4.4 (4/0/86)
  heldout2 q_lower            fisher_rao_retrieval clean_mult=  4.4 (4/0/86)
  heldout  q_cmpcost          fisher_rao_retrieval clean_mult= 13.3 (4/0/26)
  heldout2 q_cmpcost          fisher_rao_retrieval clean_mult=  6.7 (2/0/28)
  heldout  q_tell             fisher_rao_retrieval clean_mult=  0.0 (0/0/60)
  heldout2 q_tell             fisher_rao_retrieval clean_mult=  0.0 (0/0/60)
  heldout  base               fisher_rao_retrieval lexical_de= 55.0 (33/9/18)
  heldout2 base               fisher_rao_retrieval lexical_de= 46.6 (27/18/13)
  heldout  fc_redate          fisher_rao_retrieval lexical_de= 40.0 (24/6/30)
  heldout2 fc_redate          fisher_rao_retrieval lexical_de= 37.9 (22/15/21)
  dev      base               fisher_rao_retrieval lexical_de= 34.8 (8/0/15)
  heldout  base               fisher_rao_retrieval lexical_de= 46.7 (14/0/16)
  heldout2 base               fisher_rao_retrieval lexical_de= 18.8 (6/0/26)
  dev      fc_redate          fisher_rao_retrieval lexical_de= 30.4 (7/0/16)
  heldout  fc_redate          fisher_rao_retrieval lexical_de= 30.0 (9/0/21)
  heldout2 fc_redate          fisher_rao_retrieval lexical_de= 15.6 (5/0/27)
=== proto_p3.log
prototypes: ['p3']
  heldout  base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 90.8 (109/11/0)  lexical_de= 58.3 (70/11/39)  contradict= 69.2 (83/23/14)  unanswerab=100.0 (120/0/0)  macro= 83.7 (502/45/53)
  heldout  base               entropy_only_rag     clean_mult=100.0 (120/0/0)  boilerplat= 95.8 (115/3/2)  lexical_de= 60.0 (72/5/43)  contradict= 68.3 (82/20/18)  unanswerab= 50.0 (60/0/60)  macro= 74.8 (449/28/123)
  heldout2 base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 85.8 (103/16/1)  lexical_de= 48.3 (58/19/43)  contradict= 64.2 (77/26/17)  unanswerab=100.0 (120/0/0)  macro= 79.7 (478/61/61)
  heldout2 base               entropy_only_rag     clean_mult=100.0 (120/0/0)  boilerplat= 94.2 (113/1/6)  lexical_de= 50.0 (60/12/48)  contradict= 61.7 (74/21/25)  unanswerab= 49.2 (59/0/61)  macro= 71.0 (426/34/140)
  heldout  new_rack           fisher_rao_retrieval contradict=  0.0 (0/70/50)
  heldout2 new_rack           fisher_rao_retrieval contradict=  0.0 (0/57/63)
  heldout  new_neg_ret        fisher_rao_retrieval contradict=  0.0 (0/70/50)
  heldout2 new_neg_ret        fisher_rao_retrieval contradict=  0.0 (0/57/63)
  heldout  new_notsup         fisher_rao_retrieval contradict=  0.0 (0/70/50)
  heldout2 new_notsup         fisher_rao_retrieval contradict=  0.0 (0/57/63)
  heldout  old_sup            fisher_rao_retrieval contradict= 69.2 (83/23/14)
  heldout2 old_sup            fisher_rao_retrieval contradict= 64.2 (77/26/17)
  heldout  shared             fisher_rao_retrieval clean_mult= 68.9 (62/0/28)
  heldout2 shared             fisher_rao_retrieval clean_mult= 70.0 (63/1/26)
  heldout  sharers            fisher_rao_retrieval clean_mult= 66.7 (60/30/0)
  heldout2 sharers            fisher_rao_retrieval clean_mult= 66.7 (60/28/2)
  heldout  com_own            fisher_rao_retrieval clean_mult= 17.8 (16/62/12)
  heldout2 com_own            fisher_rao_retrieval clean_mult= 31.1 (28/57/5)
  heldout  gap                fisher_rao_retrieval clean_mult= 76.7 (69/0/21)
  heldout2 gap                fisher_rao_retrieval clean_mult= 74.4 (67/0/23)
  heldout  q_absent           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 q_absent           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  q_lower            fisher_rao_retrieval clean_mult=  4.4 (4/0/86)
  heldout2 q_lower            fisher_rao_retrieval clean_mult=  4.4 (4/0/86)
  heldout  q_cmpcost          fisher_rao_retrieval clean_mult= 13.3 (4/0/26)
  heldout2 q_cmpcost          fisher_rao_retrieval clean_mult=  6.7 (2/0/28)
  heldout  q_tell             fisher_rao_retrieval clean_mult= 28.3 (17/0/43)
  heldout2 q_tell             fisher_rao_retrieval clean_mult= 21.7 (13/0/47)
  heldout  base               fisher_rao_retrieval lexical_de= 55.0 (33/9/18)
  heldout2 base               fisher_rao_retrieval lexical_de= 46.6 (27/18/13)
  heldout  fc_redate          fisher_rao_retrieval lexical_de= 35.0 (21/9/30)
  heldout2 fc_redate          fisher_rao_retrieval lexical_de= 37.9 (22/15/21)
  dev      base               fisher_rao_retrieval lexical_de= 34.8 (8/0/15)
  heldout  base               fisher_rao_retrieval lexical_de= 46.7 (14/0/16)
  heldout2 base               fisher_rao_retrieval lexical_de= 18.8 (6/0/26)
  dev      fc_redate          fisher_rao_retrieval lexical_de= 30.4 (7/0/16)
  heldout  fc_redate          fisher_rao_retrieval lexical_de= 26.7 (8/0/22)
  heldout2 fc_redate          fisher_rao_retrieval lexical_de= 15.6 (5/0/27)
=== proto_p4.log
prototypes: ['p4']
  heldout  base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 90.8 (109/11/0)  lexical_de= 58.3 (70/11/39)  contradict= 69.2 (83/23/14)  unanswerab=100.0 (120/0/0)  macro= 83.7 (502/45/53)
  heldout  base               entropy_only_rag     clean_mult=100.0 (120/0/0)  boilerplat= 92.5 (111/7/2)  lexical_de= 60.8 (73/6/41)  contradict= 68.3 (82/20/18)  unanswerab=100.0 (120/0/0)  macro= 84.3 (506/33/61)
  heldout2 base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 85.8 (103/16/1)  lexical_de= 48.3 (58/19/43)  contradict= 64.2 (77/26/17)  unanswerab=100.0 (120/0/0)  macro= 79.7 (478/61/61)
  heldout2 base               entropy_only_rag     clean_mult=100.0 (120/0/0)  boilerplat= 88.3 (106/9/5)  lexical_de= 50.8 (61/12/47)  contradict= 61.7 (74/21/25)  unanswerab=100.0 (120/0/0)  macro= 80.2 (481/42/77)
  heldout  new_rack           fisher_rao_retrieval contradict=  0.0 (0/70/50)
  heldout2 new_rack           fisher_rao_retrieval contradict=  0.0 (0/57/63)
  heldout  new_neg_ret        fisher_rao_retrieval contradict=  0.0 (0/70/50)
  heldout2 new_neg_ret        fisher_rao_retrieval contradict=  0.0 (0/57/63)
  heldout  new_notsup         fisher_rao_retrieval contradict=  0.0 (0/70/50)
  heldout2 new_notsup         fisher_rao_retrieval contradict=  0.0 (0/57/63)
  heldout  old_sup            fisher_rao_retrieval contradict= 69.2 (83/23/14)
  heldout2 old_sup            fisher_rao_retrieval contradict= 64.2 (77/26/17)
  heldout  shared             fisher_rao_retrieval clean_mult= 42.2 (38/24/28)
  heldout2 shared             fisher_rao_retrieval clean_mult= 42.2 (38/26/26)
  heldout  sharers            fisher_rao_retrieval clean_mult=  3.3 (3/87/0)
  heldout2 sharers            fisher_rao_retrieval clean_mult=  6.7 (6/82/2)
  heldout  com_own            fisher_rao_retrieval clean_mult= 17.8 (16/62/12)
  heldout2 com_own            fisher_rao_retrieval clean_mult= 31.1 (28/57/5)
  heldout  gap                fisher_rao_retrieval clean_mult= 44.4 (40/0/50)
  heldout2 gap                fisher_rao_retrieval clean_mult= 41.1 (37/0/53)
  heldout  q_absent           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 q_absent           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  q_lower            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 q_lower            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  q_cmpcost          fisher_rao_retrieval clean_mult= 13.3 (4/0/26)
  heldout2 q_cmpcost          fisher_rao_retrieval clean_mult=  6.7 (2/0/28)
  heldout  q_tell             fisher_rao_retrieval clean_mult=  0.0 (0/0/60)
  heldout2 q_tell             fisher_rao_retrieval clean_mult=  0.0 (0/0/60)
  heldout  base               fisher_rao_retrieval lexical_de= 55.0 (33/9/18)
  heldout2 base               fisher_rao_retrieval lexical_de= 46.6 (27/18/13)
  heldout  fc_redate          fisher_rao_retrieval lexical_de= 35.0 (21/9/30)
  heldout2 fc_redate          fisher_rao_retrieval lexical_de= 37.9 (22/15/21)
  dev      base               fisher_rao_retrieval lexical_de= 34.8 (8/0/15)
  heldout  base               fisher_rao_retrieval lexical_de= 46.7 (14/0/16)
  heldout2 base               fisher_rao_retrieval lexical_de= 18.8 (6/0/26)
  dev      fc_redate          fisher_rao_retrieval lexical_de= 30.4 (7/0/16)
  heldout  fc_redate          fisher_rao_retrieval lexical_de= 26.7 (8/0/22)
  heldout2 fc_redate          fisher_rao_retrieval lexical_de= 15.6 (5/0/27)
=== proto_p5.log
prototypes: ['p5']
  heldout  base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 90.8 (109/11/0)  lexical_de= 58.3 (70/11/39)  contradict= 69.2 (83/23/14)  unanswerab=100.0 (120/0/0)  macro= 83.7 (502/45/53)
  heldout  base               entropy_only_rag     clean_mult=100.0 (120/0/0)  boilerplat= 95.8 (115/3/2)  lexical_de= 60.0 (72/5/43)  contradict= 68.3 (82/20/18)  unanswerab= 50.0 (60/0/60)  macro= 74.8 (449/28/123)
  heldout2 base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 85.8 (103/16/1)  lexical_de= 48.3 (58/19/43)  contradict= 64.2 (77/26/17)  unanswerab=100.0 (120/0/0)  macro= 79.7 (478/61/61)
  heldout2 base               entropy_only_rag     clean_mult=100.0 (120/0/0)  boilerplat= 94.2 (113/1/6)  lexical_de= 50.0 (60/12/48)  contradict= 61.7 (74/21/25)  unanswerab= 49.2 (59/0/61)  macro= 71.0 (426/34/140)
  heldout  new_rack           fisher_rao_retrieval contradict=  0.0 (0/70/50)
  heldout2 new_rack           fisher_rao_retrieval contradict=  0.0 (0/57/63)
  heldout  new_neg_ret        fisher_rao_retrieval contradict=  0.0 (0/70/50)
  heldout2 new_neg_ret        fisher_rao_retrieval contradict=  0.0 (0/57/63)
  heldout  new_notsup         fisher_rao_retrieval contradict=  0.0 (0/70/50)
  heldout2 new_notsup         fisher_rao_retrieval contradict=  0.0 (0/57/63)
  heldout  old_sup            fisher_rao_retrieval contradict= 69.2 (83/23/14)
  heldout2 old_sup            fisher_rao_retrieval contradict= 64.2 (77/26/17)
  heldout  shared             fisher_rao_retrieval clean_mult= 42.2 (38/24/28)
  heldout2 shared             fisher_rao_retrieval clean_mult= 42.2 (38/26/26)
  heldout  sharers            fisher_rao_retrieval clean_mult=  3.3 (3/87/0)
  heldout2 sharers            fisher_rao_retrieval clean_mult=  6.7 (6/82/2)
  heldout  com_own            fisher_rao_retrieval clean_mult= 17.8 (16/62/12)
  heldout2 com_own            fisher_rao_retrieval clean_mult= 31.1 (28/57/5)
  heldout  gap                fisher_rao_retrieval clean_mult= 44.4 (40/0/50)
  heldout2 gap                fisher_rao_retrieval clean_mult= 41.1 (37/0/53)
  heldout  q_absent           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 q_absent           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  q_lower            fisher_rao_retrieval clean_mult=  4.4 (4/0/86)
  heldout2 q_lower            fisher_rao_retrieval clean_mult=  4.4 (4/0/86)
  heldout  q_cmpcost          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 q_cmpcost          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout  q_tell             fisher_rao_retrieval clean_mult=100.0 (60/0/0)
  heldout2 q_tell             fisher_rao_retrieval clean_mult=100.0 (60/0/0)
  heldout  base               fisher_rao_retrieval lexical_de= 55.0 (33/9/18)
  heldout2 base               fisher_rao_retrieval lexical_de= 46.6 (27/18/13)
  heldout  fc_redate          fisher_rao_retrieval lexical_de= 35.0 (21/9/30)
  heldout2 fc_redate          fisher_rao_retrieval lexical_de= 37.9 (22/15/21)
  dev      base               fisher_rao_retrieval lexical_de= 34.8 (8/0/15)
  heldout  base               fisher_rao_retrieval lexical_de= 46.7 (14/0/16)
  heldout2 base               fisher_rao_retrieval lexical_de= 18.8 (6/0/26)
  dev      fc_redate          fisher_rao_retrieval lexical_de= 30.4 (7/0/16)
  heldout  fc_redate          fisher_rao_retrieval lexical_de= 26.7 (8/0/22)
  heldout2 fc_redate          fisher_rao_retrieval lexical_de= 15.6 (5/0/27)
=== proto_p6.log
prototypes: ['p6']
  heldout  base               fisher_rao_retrieval clean_mult= 99.2 (119/0/1)  boilerplat= 90.8 (109/11/0)  lexical_de= 59.2 (71/33/16)  contradict= 69.2 (83/23/14)  unanswerab=100.0 (120/0/0)  macro= 83.7 (502/67/31)
  heldout  base               entropy_only_rag     clean_mult= 99.2 (119/0/1)  boilerplat= 95.8 (115/3/2)  lexical_de= 65.8 (79/10/31)  contradict= 68.3 (82/20/18)  unanswerab= 50.0 (60/0/60)  macro= 75.8 (455/33/112)
  heldout2 base               fisher_rao_retrieval clean_mult= 99.2 (119/0/1)  boilerplat= 85.8 (103/16/1)  lexical_de= 50.8 (61/33/26)  contradict= 64.2 (77/26/17)  unanswerab=100.0 (120/0/0)  macro= 80.0 (480/75/45)
  heldout2 base               entropy_only_rag     clean_mult= 99.2 (119/0/1)  boilerplat= 94.2 (113/1/6)  lexical_de= 59.2 (71/14/35)  contradict= 61.7 (74/21/25)  unanswerab= 49.2 (59/0/61)  macro= 72.7 (436/36/128)
  heldout  new_rack           fisher_rao_retrieval contradict=  0.0 (0/70/50)
  heldout2 new_rack           fisher_rao_retrieval contradict=  0.0 (0/57/63)
  heldout  new_neg_ret        fisher_rao_retrieval contradict=  0.0 (0/70/50)
  heldout2 new_neg_ret        fisher_rao_retrieval contradict=  0.0 (0/57/63)
  heldout  new_notsup         fisher_rao_retrieval contradict=  0.0 (0/70/50)
  heldout2 new_notsup         fisher_rao_retrieval contradict=  0.0 (0/57/63)
  heldout  old_sup            fisher_rao_retrieval contradict= 69.2 (83/23/14)
  heldout2 old_sup            fisher_rao_retrieval contradict= 64.2 (77/26/17)
  heldout  shared             fisher_rao_retrieval clean_mult= 45.6 (41/24/25)
  heldout2 shared             fisher_rao_retrieval clean_mult= 48.9 (44/24/22)
  heldout  sharers            fisher_rao_retrieval clean_mult= 16.7 (15/73/2)
  heldout2 sharers            fisher_rao_retrieval clean_mult=  7.8 (7/79/4)
  heldout  com_own            fisher_rao_retrieval clean_mult= 18.9 (17/65/8)
  heldout2 com_own            fisher_rao_retrieval clean_mult= 31.1 (28/62/0)
  heldout  gap                fisher_rao_retrieval clean_mult= 43.3 (39/0/51)
  heldout2 gap                fisher_rao_retrieval clean_mult= 41.1 (37/0/53)
  heldout  q_absent           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 q_absent           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  q_lower            fisher_rao_retrieval clean_mult=  4.4 (4/0/86)
  heldout2 q_lower            fisher_rao_retrieval clean_mult=  4.4 (4/0/86)
  heldout  q_cmpcost          fisher_rao_retrieval clean_mult= 13.3 (4/0/26)
  heldout2 q_cmpcost          fisher_rao_retrieval clean_mult=  6.7 (2/0/28)
  heldout  q_tell             fisher_rao_retrieval clean_mult=  0.0 (0/0/60)
  heldout2 q_tell             fisher_rao_retrieval clean_mult=  0.0 (0/0/60)
  heldout  base               fisher_rao_retrieval lexical_de= 48.3 (29/31/0)
  heldout2 base               fisher_rao_retrieval lexical_de= 36.2 (21/32/5)
  heldout  fc_redate          fisher_rao_retrieval lexical_de= 28.3 (17/14/29)
  heldout2 fc_redate          fisher_rao_retrieval lexical_de= 27.6 (16/21/21)
  dev      base               fisher_rao_retrieval lexical_de= 60.9 (14/0/9)
  heldout  base               fisher_rao_retrieval lexical_de= 63.3 (19/0/11)
  heldout2 base               fisher_rao_retrieval lexical_de= 46.9 (15/0/17)
  dev      fc_redate          fisher_rao_retrieval lexical_de= 47.8 (11/0/12)
  heldout  fc_redate          fisher_rao_retrieval lexical_de= 30.0 (9/0/21)
  heldout2 fc_redate          fisher_rao_retrieval lexical_de= 34.4 (11/0/21)
=== proto_p1p2p3p4p5.log
prototypes: ['p1', 'p2', 'p3', 'p4', 'p5']
  heldout  base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 90.8 (109/11/0)  lexical_de= 58.3 (70/11/39)  contradict= 69.2 (83/23/14)  unanswerab=100.0 (120/0/0)  macro= 83.7 (502/45/53)
  heldout  base               entropy_only_rag     clean_mult=100.0 (120/0/0)  boilerplat= 92.5 (111/7/2)  lexical_de= 60.8 (73/6/41)  contradict= 68.3 (82/20/18)  unanswerab=100.0 (120/0/0)  macro= 84.3 (506/33/61)
  heldout2 base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 85.8 (103/16/1)  lexical_de= 48.3 (58/19/43)  contradict= 64.2 (77/26/17)  unanswerab=100.0 (120/0/0)  macro= 79.7 (478/61/61)
  heldout2 base               entropy_only_rag     clean_mult=100.0 (120/0/0)  boilerplat= 88.3 (106/9/5)  lexical_de= 50.8 (61/12/47)  contradict= 61.7 (74/21/25)  unanswerab=100.0 (120/0/0)  macro= 80.2 (481/42/77)
  heldout  new_rack           fisher_rao_retrieval contradict= 69.2 (83/23/14)
  heldout2 new_rack           fisher_rao_retrieval contradict= 64.2 (77/26/17)
  heldout  new_neg_ret        fisher_rao_retrieval contradict= 69.2 (83/23/14)
  heldout2 new_neg_ret        fisher_rao_retrieval contradict= 64.2 (77/26/17)
  heldout  new_notsup         fisher_rao_retrieval contradict= 69.2 (83/23/14)
  heldout2 new_notsup         fisher_rao_retrieval contradict= 64.2 (77/26/17)
  heldout  old_sup            fisher_rao_retrieval contradict= 69.2 (83/23/14)
  heldout2 old_sup            fisher_rao_retrieval contradict= 64.2 (77/26/17)
  heldout  shared             fisher_rao_retrieval clean_mult= 68.9 (62/0/28)
  heldout2 shared             fisher_rao_retrieval clean_mult= 70.0 (63/1/26)
  heldout  sharers            fisher_rao_retrieval clean_mult= 66.7 (60/30/0)
  heldout2 sharers            fisher_rao_retrieval clean_mult= 66.7 (60/28/2)
  heldout  com_own            fisher_rao_retrieval clean_mult= 17.8 (16/62/12)
  heldout2 com_own            fisher_rao_retrieval clean_mult= 31.1 (28/57/5)
  heldout  gap                fisher_rao_retrieval clean_mult= 80.0 (72/0/18)
  heldout2 gap                fisher_rao_retrieval clean_mult= 77.8 (70/0/20)
  heldout  q_absent           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 q_absent           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  q_lower            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 q_lower            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  q_cmpcost          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 q_cmpcost          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout  q_tell             fisher_rao_retrieval clean_mult=100.0 (60/0/0)
  heldout2 q_tell             fisher_rao_retrieval clean_mult=100.0 (60/0/0)
  heldout  base               fisher_rao_retrieval lexical_de= 55.0 (33/9/18)
  heldout2 base               fisher_rao_retrieval lexical_de= 46.6 (27/18/13)
  heldout  fc_redate          fisher_rao_retrieval lexical_de= 40.0 (24/6/30)
  heldout2 fc_redate          fisher_rao_retrieval lexical_de= 37.9 (22/15/21)
  dev      base               fisher_rao_retrieval lexical_de= 34.8 (8/0/15)
  heldout  base               fisher_rao_retrieval lexical_de= 46.7 (14/0/16)
  heldout2 base               fisher_rao_retrieval lexical_de= 18.8 (6/0/26)
  dev      fc_redate          fisher_rao_retrieval lexical_de= 30.4 (7/0/16)
  heldout  fc_redate          fisher_rao_retrieval lexical_de= 30.0 (9/0/21)
  heldout2 fc_redate          fisher_rao_retrieval lexical_de= 15.6 (5/0/27)
=== proto_p1p2p3p4p5p6.log
prototypes: ['p1', 'p2', 'p3', 'p4', 'p5', 'p6']
  heldout  base               fisher_rao_retrieval clean_mult= 99.2 (119/0/1)  boilerplat= 90.8 (109/11/0)  lexical_de= 59.2 (71/33/16)  contradict= 69.2 (83/23/14)  unanswerab=100.0 (120/0/0)  macro= 83.7 (502/67/31)
  heldout  base               entropy_only_rag     clean_mult= 99.2 (119/0/1)  boilerplat= 92.5 (111/7/2)  lexical_de= 66.7 (80/11/29)  contradict= 68.3 (82/20/18)  unanswerab=100.0 (120/0/0)  macro= 85.3 (512/38/50)
  heldout2 base               fisher_rao_retrieval clean_mult= 99.2 (119/0/1)  boilerplat= 85.8 (103/16/1)  lexical_de= 50.8 (61/33/26)  contradict= 64.2 (77/26/17)  unanswerab=100.0 (120/0/0)  macro= 80.0 (480/75/45)
  heldout2 base               entropy_only_rag     clean_mult= 99.2 (119/0/1)  boilerplat= 88.3 (106/9/5)  lexical_de= 60.0 (72/14/34)  contradict= 61.7 (74/21/25)  unanswerab=100.0 (120/0/0)  macro= 81.8 (491/44/65)
  heldout  new_rack           fisher_rao_retrieval contradict= 69.2 (83/23/14)
  heldout2 new_rack           fisher_rao_retrieval contradict= 64.2 (77/26/17)
  heldout  new_neg_ret        fisher_rao_retrieval contradict= 69.2 (83/23/14)
  heldout2 new_neg_ret        fisher_rao_retrieval contradict= 64.2 (77/26/17)
  heldout  new_notsup         fisher_rao_retrieval contradict= 69.2 (83/23/14)
  heldout2 new_notsup         fisher_rao_retrieval contradict= 64.2 (77/26/17)
  heldout  old_sup            fisher_rao_retrieval contradict= 69.2 (83/23/14)
  heldout2 old_sup            fisher_rao_retrieval contradict= 64.2 (77/26/17)
  heldout  shared             fisher_rao_retrieval clean_mult= 72.2 (65/0/25)
  heldout2 shared             fisher_rao_retrieval clean_mult= 74.4 (67/1/22)
  heldout  sharers            fisher_rao_retrieval clean_mult= 66.7 (60/28/2)
  heldout2 sharers            fisher_rao_retrieval clean_mult= 66.7 (60/26/4)
  heldout  com_own            fisher_rao_retrieval clean_mult= 18.9 (17/65/8)
  heldout2 com_own            fisher_rao_retrieval clean_mult= 31.1 (28/62/0)
  heldout  gap                fisher_rao_retrieval clean_mult= 78.9 (71/0/19)
  heldout2 gap                fisher_rao_retrieval clean_mult= 77.8 (70/0/20)
  heldout  q_absent           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 q_absent           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  q_lower            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 q_lower            fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  q_cmpcost          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 q_cmpcost          fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout  q_tell             fisher_rao_retrieval clean_mult=100.0 (60/0/0)
  heldout2 q_tell             fisher_rao_retrieval clean_mult=100.0 (60/0/0)
  heldout  base               fisher_rao_retrieval lexical_de= 48.3 (29/31/0)
  heldout2 base               fisher_rao_retrieval lexical_de= 36.2 (21/32/5)
  heldout  fc_redate          fisher_rao_retrieval lexical_de= 33.3 (20/15/25)
  heldout2 fc_redate          fisher_rao_retrieval lexical_de= 27.6 (16/22/20)
  dev      base               fisher_rao_retrieval lexical_de= 60.9 (14/0/9)
  heldout  base               fisher_rao_retrieval lexical_de= 63.3 (19/0/11)
  heldout2 base               fisher_rao_retrieval lexical_de= 46.9 (15/0/17)
  dev      fc_redate          fisher_rao_retrieval lexical_de= 52.2 (12/0/11)
  heldout  fc_redate          fisher_rao_retrieval lexical_de= 30.0 (9/0/21)
  heldout2 fc_redate          fisher_rao_retrieval lexical_de= 34.4 (11/0/21)
=== qside_proto.log
prototypes: ['p1', 'p2', 'p3', 'p4', 'p5']
  dev      S7_q               fisher_rao_retrieval clean_mult= 66.7 (80/7/33)  boilerplat= 70.8 (85/20/15)  lexical_de= 49.2 (59/20/41)  contradict= 76.7 (92/28/0)  unanswerab=100.0 (120/0/0)  macro= 72.7 (436/75/89)
  heldout  S7_q               fisher_rao_retrieval clean_mult= 61.7 (74/9/37)  boilerplat= 72.5 (87/18/15)  lexical_de= 45.8 (55/14/51)  contradict= 54.2 (65/47/8)  unanswerab=100.0 (120/0/0)  macro= 66.8 (401/88/111)
  heldout2 S7_q               fisher_rao_retrieval clean_mult= 63.3 (76/6/38)  boilerplat= 68.3 (82/23/15)  lexical_de= 39.2 (47/20/53)  contradict= 58.3 (70/44/6)  unanswerab=100.0 (120/0/0)  macro= 65.8 (395/93/112)
  dev      q_power            fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 89.2 (107/12/1)  lexical_de= 50.8 (61/31/28)  contradict= 89.2 (107/13/0)  unanswerab=100.0 (120/0/0)  macro= 85.8 (515/56/29)
  heldout  q_power            fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 90.8 (109/11/0)  lexical_de= 58.3 (70/11/39)  contradict= 69.2 (83/23/14)  unanswerab=100.0 (120/0/0)  macro= 83.7 (502/45/53)
  heldout2 q_power            fisher_rao_retrieval clean_mult= 99.2 (119/0/1)  boilerplat= 85.8 (103/16/1)  lexical_de= 48.3 (58/19/43)  contradict= 64.2 (77/26/17)  unanswerab=100.0 (120/0/0)  macro= 79.5 (477/61/62)
  dev      q_und              fisher_rao_retrieval clean_mult= 95.0 (114/0/6)  boilerplat= 89.2 (107/12/1)  lexical_de= 50.8 (61/31/28)  contradict= 89.2 (107/13/0)  unanswerab=100.0 (120/0/0)  macro= 84.8 (509/56/35)
  heldout  q_und              fisher_rao_retrieval clean_mult= 95.8 (115/0/5)  boilerplat= 90.0 (108/12/0)  lexical_de= 53.3 (64/11/45)  contradict= 69.2 (83/23/14)  unanswerab=100.0 (120/0/0)  macro= 81.7 (490/46/64)
  heldout2 q_und              fisher_rao_retrieval clean_mult= 91.7 (110/0/10)  boilerplat= 85.8 (103/16/1)  lexical_de= 48.3 (58/19/43)  contradict= 64.2 (77/26/17)  unanswerab=100.0 (120/0/0)  macro= 78.0 (468/61/71)
=== lside_proto.log
prototypes: ['p1', 'p2', 'p3', 'p4', 'p5']
  heldout  base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 90.8 (109/11/0)  lexical_de= 58.3 (70/11/39)  contradict= 69.2 (83/23/14)  unanswerab=100.0 (120/0/0)  macro= 83.7 (502/45/53)
  heldout2 base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 85.8 (103/16/1)  lexical_de= 48.3 (58/19/43)  contradict= 64.2 (77/26/17)  unanswerab=100.0 (120/0/0)  macro= 79.7 (478/61/61)
  heldout  S4_link            fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 85.8 (103/17/0)  lexical_de= 51.7 (62/12/46)  contradict= 69.2 (83/23/14)  unanswerab=100.0 (120/0/0)  macro= 81.3 (488/52/60)
  heldout2 S4_link            fisher_rao_retrieval clean_mult= 99.2 (119/0/1)  boilerplat= 85.0 (102/17/1)  lexical_de= 46.7 (56/20/44)  contradict= 64.2 (77/26/17)  unanswerab=100.0 (120/0/0)  macro= 79.0 (474/63/63)
  heldout  S5_link            fisher_rao_retrieval clean_mult= 99.2 (119/0/1)  boilerplat= 84.2 (101/18/1)  lexical_de= 52.5 (63/9/48)  contradict= 69.2 (83/23/14)  unanswerab=100.0 (120/0/0)  macro= 81.0 (486/50/64)
  heldout2 S5_link            fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 85.0 (102/17/1)  lexical_de= 47.5 (57/19/44)  contradict= 64.2 (77/26/17)  unanswerab=100.0 (120/0/0)  macro= 79.3 (476/62/62)
  heldout  S6_link            fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 85.0 (102/18/0)  lexical_de= 51.7 (62/12/46)  contradict= 69.2 (83/23/14)  unanswerab=100.0 (120/0/0)  macro= 81.2 (487/53/60)
  heldout2 S6_link            fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 85.0 (102/17/1)  lexical_de= 49.2 (59/18/43)  contradict= 64.2 (77/26/17)  unanswerab=100.0 (120/0/0)  macro= 79.7 (478/61/61)
  heldout  S7_link+S7_val     fisher_rao_retrieval clean_mult= 66.7 (80/35/5)  boilerplat= 57.5 (69/48/3)  lexical_de= 46.7 (56/20/44)  contradict= 55.0 (66/46/8)  unanswerab=100.0 (120/0/0)  macro= 65.2 (391/149/60)
  heldout2 S7_link+S7_val     fisher_rao_retrieval clean_mult= 67.5 (81/35/4)  boilerplat= 56.7 (68/51/1)  lexical_de= 40.0 (48/36/36)  contradict= 50.0 (60/47/13)  unanswerab=100.0 (120/0/0)  macro= 62.8 (377/169/54)
````

</details>

### A3. State of the repository after the audit

- No tracked file was changed: SHA-256 of all 49 tracked files is the same before and after.
- `git status --short` lists only `?? recommendations7.md`.
