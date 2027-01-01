# Adversarial Audit — Round 6 (`epistemic-curiosity-nlp` v0.6.0)

**Audited commits:** `76ad3f5` (generator) → `2e8a6f0` (code + pre-registration) → `a91031d` (HEAD, tag `v0.6.0`: results, diagrams, docs).
**Date:** 2026-12-31
**Auditor:** Claude (same series as [`recommendations.md`](recommendations.md) to [`recommendations5.md`](recommendations5.md))

**Method**
- All code, tests, generator, docs and result files were read.
- Both stages, the perturbation script and the test suite were rerun from clean clones in `/tmp`.
- New probes ran in-process with the frozen thresholds. Generator-level probes use 30 seeds per split.
- Key probes were also run on v0.5.0, to separate regressions from older defects. Those cells use v0.5.0's own generator, which differs from v0.6.0's, so small differences between versions mean little. The regressions reported here are large.
- Four suggested fixes were prototyped before being recommended (§5).

**Notation**
- Cells are `accuracy % (correct / abstained and not correct / wrong)`.
- Two numbers separated by a slash are held-out / held-out 2.
- Unless stated otherwise, the policy is `fisher_rao_retrieval_rag`.

**Disclosure: two of this round's worst regressions come from this auditor's own Round-5 advice.** W1a said "never add a claim with negative polarity", and W2a said to collapse near-duplicates "by shingle overlap". Both were implemented as suggested, and both break ordinary text (Y2, Y5). Test the suggestions in §5 on their failure side too.

---

## 1. Scorecard

| Area | Verdict |
|---|---|
| Provenance, reproducibility, commit order | ✅ **Clean.** All four archives and the probe JSON are byte-identical on rerun |
| Held-out data kept out of tests (W6) | ✅ **Confirmed by tracing**, not only by the repo's own source check |
| Transfer to unseen wording (S4, S5 and the new S6) | ✅ **Holds** for links and values: 80.7–87.3% macro, against 87.2 / 82.0 in-repo |
| Auditor metric (W5) | ✅ **Fixed.** Wrong resolutions fell from 0.47 / 0.30 to 0.07 / 0.13 per instance |
| README numbers against the JSON | ✅ 248 of 248 checked cells match |
| Supersession and retraction (W3) | ❌ **One direction fixed, the opposite one broken.** An ordinary sentence in the *new* report takes accuracy to **0.0%** on all splits |
| Near-duplicate collapse (W2a) | ❌ **Regression.** It deletes real contradictions. The answer then depends on document-ID order |
| 1-vs-1 ties abstain (W2b, W2c) | ❌ **Does not work.** 75 of 85 ties are answered wrongly; with every document read, 85 of 85 are answered |
| Threshold tuning and Table 2 | ❌ **Scored with the wrong answer key** for tie questions. Table 2's attribution is an artefact |
| Link precision (W1) | ⚠️ The published probes are fixed. New failures: negation scope, single-document veto, own-value confusion, planted "repeated names" label |
| Number parsing (W4) | ⚠️ Decimals and thousands are fixed. Ranges, ±, exponents, signs and mixed units are misread |
| MCP sandbox | ❌ `ECNLP_ALLOWED_ROOTS` can be bypassed in two ways. One malformed message stops the server |
| Use on real documents | ❌ Asked for a metric it doesn't know, the agent answers with a different metric (60 of 60 wrong) |

### 1a. Provenance and integrity

| Check | Result |
|---|---|
| Commit separation | `76ad3f5` changes only `benchmark.py` and adds `recommendations5.md`. `2e8a6f0` holds code, tests and pre-registration. `a91031d` changes only docs, diagrams and results |
| Order | Pre-registration 05:23:47Z → commit 05:24:14Z → run start 05:24:15Z → results commit 05:31:37Z |
| `preregistration.json` SHA-256 | `51773e53…f9e3`, equal to the manifest. Regenerated, it differs only in `created_utc` |
| `manifest.json` | `git_sha = 2e8a6f0…`, `git_dirty = false` |
| Archives | `runs_dev`, `runs_dev_tuning`, `runs_heldout`, `runs_heldout2` and `perturbation_probes.json` are byte-identical. The other JSON files differ only in time fields |
| `pytest` / `ruff check` / `symbolic_verify` | 62 of 62 passed / clean / 5 of 5 |
| `verify_readme_tables.py` | Passes, but checks very little (Y12) |
| Held-out use in tests | With `run_rag_episode`, `compute_belief_uncertainty_for_claims`, `extract_claims` and `ActiveCorpusExplorer` instrumented, no test called them on held-out text. (One test failed in that run only because it reads the source of a function the tracer had wrapped.) |

### 1b. Round-5 action items re-checked

| R5 | Claimed in v0.6.0 | Status | Evidence |
|---|---|---|---|
| **W1a** negated links | Never enter the graph | ⚠️ **Fixed for the probe, regression elsewhere** | R5 probe with two negated sentences: 21.1 / 12.2 → **100 / 100**. An unrelated negated clause on a *true* link: 100 / 100 → **0 / 0** (Y5) |
| **W1b** shared components, root crossing | Fixed | ✅ for shared components (82.2 / 72.2 → 100 / 100) | The same rule now returns a middle component's value (Y9) |
| **W1c** nearest value in comparisons | Fixed | ⚠️ | Co-mention probe: 6.7 / 3.3 → **80.0 / 86.7**, no wrong answers. That still misses the ≤ 5 pp bar in the docstring of `test_comention_does_not_change_answer`, which checks one example |
| **W1d** weak links | Body-reinforced links are strong | ⚠️ **New planted label** (Y10) | One more sentence repeating both names gives 45.6 / 45.6 with 40 / 37 wrong |
| **W1e** negative examples in the generator | Added on all splits | ✅ | But none of them repeats both names, which is the cue the agent uses |
| **W2a** collapse copies | Fixed | ❌ **Regression** (Y2) | Also misses light edits (Jaccard 0.45 and 0.36) |
| **W2b** independent document counts | AUROC 0.450 / 0.432 | ⚠️ | True for raw counts. For *distinct* documents, which the agent counts, all 185 answerable questions are 2 true vs 1 false |
| **W2c** ties exceed the threshold | "must push EU above threshold" | ❌ **False** (Y3) | EU is at most 0.315; the gate is 0.327 |
| **W3** direction of supersession | Fixed | ❌ **Inverted in the other direction** (Y1) | R5 probe: 32.5 / 51.7 → 78.3 / 64.2. New direction: 85.8 / 85.0 in v0.5.0 → **0 / 0** |
| **W4** numbers | Unified parser | ⚠️ (Y11) | 12.5, 1,250 and "from 40 to 12" now work. "From 1250 to 1900" stores nothing |
| **W5** correct-only auditor metric | Fixed | ✅ | §4 |
| **W6** no held-out evaluation in tests | Fixed | ✅ | §1a |
| **W7** pre-registered contrasts | Added | ✅ | But the two policies give the same candidate answer on 594 of 600 questions, so the contrast can't say much (Y4) |
| **W8** docs | Generated and verified | ⚠️ | Numbers are right. Three explanations are wrong, and the verifier is nearly blind (Y12) |
| **W9** energy, names, unit map, citations | Fixed | ✅ energy is 0 when nothing is flagged (90 of 90 corpora); ✅ README example answers | "Cites *every* rival" is still resolver-only: 195 of 360 resolvers, 0 of 894 others |
| **W10** hashes | Recorded | ✅ | Both match the auditor's files |

### 1c. New findings

| ID | Severity | Finding | Since |
|---|---|---|---|
| **Y1** | CRITICAL | "Superseded" or "retracted" anywhere in a document is applied to that document's own claim | passive "superseded": **v0.6.0**; "retracted": older |
| **Y2** | CRITICAL | Near-duplicate collapse deletes reports that differ only in the value or the system name | **v0.6.0** |
| **Y3** | HIGH | The tie rule can never trigger abstention at the default score; 75 of 85 ties are answered wrongly | **v0.6.0** |
| **Y4** | HIGH | Threshold tuning, Table 2 and the abstention AUROC treat ties as answerable | **v0.6.0** |
| **Y5** | HIGH | Any negation in the sentence negates the link, and one negated document vetoes all others | **v0.6.0** |
| **Y6** | HIGH | MCP sandbox bypass (two ways) and a one-message crash | older |
| **Y7** | HIGH | Unknown metric in the question → confident answer about another metric | older |
| **Y8** | HIGH | Comparisons ignore units | older |
| **Y9** | HIGH | A system's own value, or a middle component's, is returned as its component's value | older |
| **Y10** | HIGH | Link strength is a planted label; plain sentences such as "uses the X module" don't link | partly **v0.6.0** |
| **Y11** | MEDIUM | Ranges, tolerances, exponents, signs and bounds are stored as plain values | older |
| **Y12** | MEDIUM | Three README explanations are wrong; the table verifier misses most falsified cells | **v0.6.0** |
| **Y13** | MEDIUM | Ingestion loses facts silently or stops on one bad file | older |
| **Y14** | LOW | Smaller items | mixed |

---

## 2. Executive summary

v0.6.0 fixes the exact sentences that Round 5 published. It does so with rules that act on a **whole document** or a **whole sentence**, where the evidence concerns one **claim**. The next ordinary sentence breaks them, often completely:

| One added or changed sentence | v0.5.0 | v0.6.0 | Wrong in v0.6.0 |
|---|---|---|---|
| New report adds "The earlier figures have been superseded." | 85.8 / 85.0 | **0.0 / 0.0** | 35 / 44 |
| New report adds "The old rack cabling was superseded by fibre." | 85.8 / 85.0 | **0.0 / 0.0** | 35 / 44 |
| Old report says, after its value, "This reading was later retracted." | 0.0 / 0.0 | **0.0 / 0.0** | **119 / 120** of 120 |
| True link gains ", and the setup does not need manual tuning" | 100 / 100 | **0.0 / 0.0** | 0 (all abstain) |
| One document: "does not use Y in the visitor demo room" | 100 / 100 | **1.1 / 2.2** | 0 (abstain) |
| Dated reports written on one shared template | 100 / 100 | **71.0 / 87.5** | 9 of 31 / 4 of 32 |

- Dev fails too: 0.0% in each of the first four rows. These are not wording-transfer problems.
- The cause is in the shared belief code, not in one policy. All five policies tested score 0.0–1.7% on the first row. The CLI and MCP default, `c_q_hybrid_curiosity`, gives the most wrong answers there: 84 / 93.

**What held up**
- Wording transfer is real. S6, written for this round, gives 86.3 / 82.0 on links and 87.0 / 81.8 on values.
- The process is exemplary: clean commits, exact reproduction, no held-out leakage in tests.
- `c_q_active` has a genuine advantage on correct resolutions at a 45% budget on held-out.

**The headline comparison.** With ties scored correctly, plain cosine retrieval plus the EU gate reaches **87.8 / 81.3**, and fisher_rao reaches **87.8 / 82.2**. Fisher–Rao retrieval adds 0.0 / +0.9 pp.

---

## 3. Findings

### Y1 — Supersession and retraction are attached to the wrong claim (CRITICAL)

**Where:** `auditor.py:45` and `:738–745` (one passive match anywhere marks the whole document deprecated); `auditor.py:26`, `:731`, `:767`, `:776` and `:1101` ("retracted" or "erratum" in the first 160 characters or in the sentence makes the claims *authoritative*, and authoritative claims win outright).

**Why it happens**
- The code asks "does this document contain a passive *superseded*?" It never asks *what* was superseded.
- In practice the new report is at least as likely to say that the *old* figure was superseded.
- "Retracted" gives a claim maximum authority, which is the opposite of its meaning.

| Change (contradiction_audit, n = 120) | dev | held-out | held-out 2 |
|---|---|---|---|
| base | 94.2 (113/7/0) | 78.3 (94/21/5) | 64.2 (77/30/13) |
| resolver + "The earlier figures have been superseded." | **0.0 (0/75/45)** | **0.0 (0/85/35)** | **0.0 (0/76/44)** |
| resolver + "The old rack cabling was superseded by fibre." | **0.0 (0/75/45)** | **0.0 (0/85/35)** | **0.0 (0/76/44)** |
| older report: value, then "This reading was later retracted." | **0.0 (0/0/120)** | **0.0 (0/1/119)** | **0.0 (0/0/120)** |
| resolver + "This supersedes the earlier figures." (active, control) | 100 (120/0/0) | 94.2 (113/7/0) | 83.3 (100/16/4) |

Two-document example, "What is the latest latency of VexaCore34?":

```text
d0: VexaCore34 reported latency of 90 ms. Dated 2024-01-05.
d1: VexaCore34 reported latency of 12 ms. Dated 2024-09-05. The January figure has been superseded.
answer: 90 ms, EU 0.210      (correct: 12 ms)
```

"No erratum has been issued for this page." at the top of the old report also makes it win (90 ms, EU 0.176).

**Why the tests miss it:** `test_marked_superseded_never_wins` marks only the old report and the echo.

### Y2 — Near-duplicate collapse deletes real evidence (CRITICAL)

**Where:** `rag_agent.py:505–556`. `_doc_shingles` drops digits, so a changed value barely affects similarity. At `:555` *all claims* of the "duplicate" are removed before any contradiction check. The surviving document is the first in ID order.

Two weekly sheets, same text, 20 ms in January and 90 ms in November (Jaccard 0.897), "latest latency":

```text
newest sheet has the later ID        answer 20 ms   EU 0.221   conflicts seen: 0
same two sheets, IDs swapped         answer 90 ms   EU 0.221   conflicts seen: 0
"latest" removed from the question   answer 20 ms   EU 0.221   conflicts seen: 0   (should be an unresolved conflict)
without the shared boilerplate       answer 90 ms   EU 0.171
```

- The conflict disappears, and **renaming a file changes the answer**.
- One sheet per *system* on a shared template (Jaccard 0.963) makes a comparison impossible. A link sheet and a value sheet on one template lose the chain.
- **Generator level** (dated resolver, no echo, n = 31 / 32). Reports on one shared template: 100 / 100 in v0.5.0, **71.0 (22/0/9) / 87.5 (28/0/4)** in v0.6.0. Four different templates: 96.8 / 96.9.
- **Inside the benchmark**, 2,820 pairs of documents with *different* claims are at or above 0.70. Of 185 independent corroborating documents, 22 are discarded as copies.

**It also misses copies:**

| Edited copy of a link document | Jaccard | Counted as |
|---|---|---|
| one sentence added before and after | 0.45 | independent source |
| three words replaced | 0.36 | independent source |

Adding one wrapped copy of the false link takes corroborated questions from 65.0 / 48.3 to **45.0 / 25.9** (wrong: 21 → 31 and 25 → 37). That is the Round-5 defect again, with a lighter edit.

### Y3 — Genuine ties are still answered (HIGH)

**Where:** `rag_agent.py:993–1000`. The comment says a 1-vs-1 tie "must push EU above threshold!". It doesn't.

| Ties (gold: abstain) | dev | held-out | held-out 2 |
|---|---|---|---|
| Agent: abstains / answers wrongly | 2 / **21** | 5 / **25** | 3 / **29** |
| Every document read: abstains | **0 of 23** | **0 of 30** | **0 of 32** |
| Every document read: EU, mean (max) | 0.314 (0.315) | 0.314 (0.315) | 0.314 (0.315) |

- The gate is 0.32664. The tie flag is set in all 85 cases, and the discount constants (`0.95`, `3.4`, `0.85`) stop just below the gate.
- EU *falls* as retrieval scores rise (0.335 at score 0.05, 0.283 at 1.0). The more relevant the two conflicting documents are, the more confident the agent becomes.
- Ties are **45% and 40%** of all fisher_rao wrong answers (25 of 55, 29 of 72).
- The dev split shows this, and no test covers it.

### Y4 — Tuning and Table 2 use the wrong answer key (HIGH)

**Where:** `thresholds.py:136`; `analysis.py:257` and `:282` (Table 2); `:727` (abstention AUROC); `:745` (`n_wrong_answerable`). All define "unanswerable" as `regime == "unanswerable_boundary"`. v0.6.0 added 85 `gold_answer = None` questions in `lexical_decoy_trap`, and the episode scorer handles them correctly. The tuner counts every one as an error, *whatever the policy does*.

**Visible symptom:** the README reports fisher_rao at 87.2% in Table 1 and 86.3% in Table 2, for the same trajectories and the same gate.

**Effect on the frozen thresholds** (same rule, ties scored correctly):

| Policy | Threshold, frozen → corrected | Held-out | Held-out 2 |
|---|---|---|---|
| `entropy_only_rag` | 1.20469 → **0.97023** | 76.5 → **78.8** | 71.3 → **76.5** |
| `fisher_rao_retrieval_rag` | 0.32664 → 0.32369 | 87.2 → 87.8 | 82.0 → 82.2 |
| `logtoku_dirichlet_rag` | 0.32664 → 0.32369 | 86.7 → 87.3 | 81.0 → 81.2 |
| other seven | unchanged | — | — |

The baseline that the EU gate is compared with was the one hurt most.

**Effect on Table 2:**

| EU − H | Published | Corrected | Two-way CI, corrected |
|---|---|---|---|
| fisher_rao, held-out / held-out 2 | +10.00 / +9.50 | **+9.17 / +5.67** | [+2.3, +17.2] / [+1.5, +11.2] |
| entropy_only | +10.00 / +9.50 | **+9.00 / +4.83** | [+3.0, +16.3] / [+1.5, +9.9] |
| logtoku | +9.00 / +4.67 | +8.50 / +4.33 | [+2.7, +15.4] / [+1.2, +8.6] |
| committee_plus_sheaf | +10.17 / +10.67 | +10.17 / +11.00 | [+1.5, +20.7] / [+1.9, +22.3] |

- **The main conclusion survives:** the EU gate still beats total entropy, and the intervals exclude 0.
- **The explanation does not.** "All 60 EU wins catch wrong answers on `unanswerable_boundary`" becomes **0** for fisher_rao. Its held-out wins are 43 on `contradiction_audit`, 13 on `lexical_decoy_trap` and 2 on `boilerplate_noisy_tv`.
- AURC is unaffected.

**Why fisher_rao vs logtoku is not significant:** the two are almost the same policy. They give the same candidate answer on 594 of 600 questions on each split, and only 5 / 6 questions are scored differently (W/T/L over seeds 4/25/1 and 5/25/0). More seeds would measure a 0.5–1 pp effect better but wouldn't make it matter.

### Y5 — Negation has no scope, and one document can veto a link (HIGH)

**Where:** `auditor.py:96` and `:774` (any negation in the clause sets the polarity); `rag_agent.py:582` and `:598` (a negated edge is removed whatever other documents say).

| Probe (chain questions, n = 90) | dev | held-out | held-out 2 |
|---|---|---|---|
| true link + ", and the setup does not need manual tuning" | 0.0 (0/90/0) | 0.0 (0/90/0) | 0.0 (0/90/0) |
| extra document: "{system} does not use {component} in the visitor demo room." | 6.7 (6/84/0) | 1.1 (1/89/0) | 2.2 (2/88/0) |
| "{system} doesn't use {X}." + one more sentence naming both | 30.0 (27/22/41) | 46.7 (42/9/39) | 44.4 (40/15/35) |

- The first two are regressions: v0.5.0 scores 100 on both held-out splits.
- The veto ignores how many documents support the link. Three documents state it and one says "does not use VexaCore34 in the demo room": EU rises from 0.210 to 0.324, just under the gate. With one unrelated value also in the corpus, the agent abstains (0.383).
- The reverse failure also exists. Contractions, "do not", "has not" and "stopped using" are stored as **positive** links. "OrionNet12 doesn't use VexaCore34." plus VexaCore34's latency gives a confident answer.

### Y6 — The MCP sandbox can be bypassed (HIGH, security)

**Where:** `mcp_server.py:30–40`, `:173–183`, `:188`, `:248`; `auditor.py:1777`.

With `ECNLP_ALLOWED_ROOTS` set to one directory:

| Attempt | Result |
|---|---|
| `ecnlp_detect_contradictions` on an outside path | ✅ refused |
| `ecnlp_benchmark_summary` with `results_path` = any outside JSON file | ❌ **full contents returned** (test canary key read back) |
| Symlink inside the allowed directory to an outside file | ❌ **read and answered from** (777 ms). Only the top-level path is resolved. Symlinked directories are not followed |
| A JSON array or a bare number as one message | ❌ `AttributeError`, exit code 1. The next `ping` is never answered |

- The first bypass exposes any readable JSON file, including credentials, to whoever controls the tool arguments. A prompt-injected client is enough.
- JSON-RPC batches are arrays, so a client that batches requests triggers the crash without hostile intent.
- With the variable unset there is no restriction at all. The README describes it as optional but doesn't say that.

### Y7 — A question about an unknown metric gets another metric's value (HIGH)

**Where:** `rag_agent.py:358–360`: when the question contains none of seven known metric words, *every* non-link claim matches. The seven words are at `auditor.py:499`.

With one document, "VexaCore34 reported latency of 12 ms.":

```text
What is the cost of VexaCore34?                   -> 12 ms  (EU 0.261)
What is the operating temperature of VexaCore34?  -> 12 ms  (EU 0.261)
Who manufactures VexaCore34?                      -> 12 ms  (EU 0.261)
```

- **Generator level:** the metric is replaced by "purchase cost" and the right answer is to abstain. fisher_rao **0 of 60 and 0 of 60**; `c_q_hybrid_curiosity` 11 of 60 and 5 of 60.
- The benchmark asks only about the seven metrics, so "calibrated abstention 100%" on `unanswerable_boundary` says nothing about this.
- Related: "lowest" is not read as a comparison (the answer is a number), a three-way comparison drops the third system, "faster" always means *lower* even for throughput, and equal values name a winner.

### Y8 — Comparisons ignore units (HIGH)

**Where:** `rag_agent.py:366` and `:830`: the first number is taken and the unit is dropped. `_parse_numeric_value` in `auditor.py` already converts units but isn't used here.

- "800 us" vs "2 ms": the agent says 2 ms is lower (EU 0.179). "1.2 s" vs "90 ms": it says 1.2 s is lower (EU 0.178).
- **Generator level:** one of the two values is rewritten in an equivalent unit. Comparison questions go from 100 to **70.0 (21/0/9) / 60.0 (18/0/12)**, with no abstentions.
- Also, `Mb/s` (bits) and `MB/s` (bytes) become the same number (`auditor.py:200–201`).

### Y9 — The wrong system's value is returned (HIGH)

**Where:** `rag_agent.py:643` (the root itself counts as a place to find the answer, at depth 0) and `:651` (search stops at the first component that has the metric).

| Probe (chain questions, n = 90) | dev | held-out | held-out 2 |
|---|---|---|---|
| the system also has its own value for the metric | 51.1 (46/2/42) | **63.3 (57/0/33)** | **52.2 (47/0/43)** |
| the middle component of a 3-hop chain has its own value | 68.9 (62/0/28) | **67.8 (61/0/29)** | **66.7 (60/0/30)** |

- Question: "latency of the subsystem used by OrionNet12". Documents: OrionNet12 itself 300 ms, its component 12 ms. Answer: **300 ms, EU 0.208**.
- In real documentation almost every system has its own latency. The generator never states one for a root in a chain question.
- The probe for the middle component can affect only 30 of the 90 questions, and it breaks nearly all of them.
- If the system's own value has a resolved conflict, `:923` gives it priority over the component's (310 ms instead of 20 ms in a four-document case).

### Y10 — Link strength is a planted label, and plain links are missed (HIGH)

**Where:** `auditor.py:786` and `:934`; `rag_agent.py:584`.

**The label.** A link found by the free-form extractor is "strong" only if both names appear again in the document body. In the generator:

| Document role | Both names repeated in the body |
|---|---|
| true link and false-chain link | **1,630 of 1,630** |
| negated link, co-mention, shared component | **0 of 270** |

This is the Round 1–5 pattern again: the generator plants a perfect cue, and the agent reads it. Moving the cue breaks the result:

| Probe (chain, n = 90) | dev | held-out | held-out 2 |
|---|---|---|---|
| "was benchmarked alongside {X}." (R5 wording) | not run | 94.4 (85/0/5) | 95.6 (86/0/4) |
| the same + one sentence repeating both names | 30.0 (27/23/40) | **45.6 (41/9/40)** | **45.6 (41/12/37)** |
| true links without repeated names | not run | 85.6 (77/13/0) | 92.2 (83/7/0) |

In v0.5.0 the second row gave 7.8 / 0.0, but with 14 / 11 wrong. v0.6.0 is more accurate and gives about three times as many wrong answers.

**Missed links.** The structured patterns keep everything after the verb as the component's name:

| Sentence | Stored component | Chain accuracy |
|---|---|---|
| "{system} uses the {component} module." | `the VexaCore34 module` | **0.0 / 0.0** (29 / 30 wrong) |
| "{system} uses {component} and a spare fan." | `VexaCore34 and a spare fan` | **0.0 / 0.0** (28 / 29 wrong) |

Unseen verbs work better than "uses", because they reach the syntax-agnostic extractor.

**False contradictions.** "OrionNet12 uses VexaCore34." and "OrionNet12 uses NovaChip55." in two files are reported as an **unresolved H¹ contradiction**. Only `linked_to` is skipped (`auditor.py:1223–1236`), not `uses`, `relies_on` and the rest. The variant "uses A" plus "does not use B" is flagged twice in the repo's own clean dev corpora (seeds 25 and 26), where nothing conflicts.

### Y11 — Numbers that are still misread (MEDIUM)

**Where:** `auditor.py:503`, `:508`, `:867`.

| Text | Stored | Kind |
|---|---|---|
| latency drift was -12.5 ms | `12.5 ms` | sign lost |
| 10-15 ms | `15 ms` | range |
| 12 ± 3 ms | `3 ms` | tolerance taken as the value |
| 1.2e-3 s | `3 s` | off by 2,500× |
| 1 250 ms / 12,5 ms / 1.250,5 ms | `250 ms` / `5 ms` / `5 ms` | non-US formats |
| 1.5M qps | `1.5 M` | read as metres |
| under 5 ms; must keep latency below 5 ms; raised latency by 5 ms | `5 ms` | bound, target or change taken as a reading |
| latency ranges from 10 ms to 90 ms | `90 ms` | range read as a change |
| from 1250 qps to 1900 qps | nothing | `_FROM_TO_SPAN_RE` allows at most 3 digits without a comma |
| 250 µs; 12.5k qps; 3.5e4 qps; 2 minutes | nothing | safe, but lost |

The R5 from/to probe is much better than before (34.0 / 34.3 macro in v0.5.0). On the two regimes rerun it gives 69.2 / 65.0 (clean) and 65.0 / 56.7 (contradiction), and most failures are now abstentions, which fits the 3-digit limit.

### Y12 — Explanations and the table verifier (MEDIUM)

| Claim | Status |
|---|---|
| README:243: lexical_decoy_trap is low "because single-source early stopping still misses the 2nd corroborating link on ~30–40% of queries" | ❌ **No early stopping occurs.** All 240 questions use all 5 steps. Raising the cap to 20 gives 60.0 / 47.5 (from 57.5 / 47.5). Ties are 30 and 32 of the 120 questions and score 16.7 / 9.4 |
| README:137, :139: "All 60 EU wins catch wrong answers on `unanswerable_boundary`" | ❌ Artefact of Y4 |
| README:112: plain cosine + EU gate (86.3 / 80.7) is "within 0.9–1.3 pp of `fisher_rao`"; `LESSONS_LEARNED.md`:23 repeats the figures | ❌ Compares two different scorers. With one scorer the gap is 0.0 / 0.9 pp |
| README:113: fisher_rao has the "lowest wrong-answer count on Held-Out (55)" | ⚠️ `shortest_first_rag` has 9. True only among the accurate policies, and not on held-out 2 (72, against 65 for committee_plus_sheaf) |
| README:113: lowest AURC on both splits | ✅ But on held-out 2 by 0.001 (0.2169 vs 0.2179) |
| `ADVERSARIAL_AUDIT.md`:18: fixed, with "strengthened 1-vs-1 tie EU discounting" | ❌ Ties are still answered (Y3) |
| README:34: `ECNLP_VERSION=v0.6.0 curl … \| bash` pins a release | ❌ The variable is set for `curl`, not `bash`. The script sees `main` |
| README:61: raw document-count AUROC is at chance | ✅ With the limit in W2b above |

**What more steps do.** Going from 5 to 20 steps turns wrong answers into abstentions (50 → 28 and 57 → 35) but adds almost no correct ones. Ties stay wrong (23 and 29), because the gate can't catch them.

**The verifier.** `verify_readme_tables.py` was run on falsified copies of the README:

| Falsified | Verifier says |
|---|---|
| Table 1, B = 180 accuracy → 99.9% | OK |
| Table 1, AURC → 0.001 | OK |
| Table 2, EU gain → +55 pp | OK |
| A Table 3 cell → `12.3% (1/1/118)` | OK |
| Table 4, p-values → 0.0001 | OK |
| Headline → 11.1% with one results file missing | OK (`return []` at line 22) |

### Y13 — Ingestion (MEDIUM)

**Where:** `auditor.py:153`, `:458`, `:1058` and `:1237`, `:1679–1703`, `:1749`, `:1796`, `:1810`.

| Input | Result |
|---|---|
| A sentence wrapped over two lines, as in most `.txt` and `.md` files | Every line break ends a sentence, so the fact is **lost silently**. Unwrapped: 12 ms. Wrapped: abstains |
| A Markdown list longer than 180 words | Line breaks are removed when chunking and **all** items are lost. A short list works |
| Markdown tables | Ignored |
| Two conflicting values in **one** file | 0 contradictions. In two files: 1 |
| "Payment Gateway latency was 12 ms" / "…90 ms" in two files | 0 claims, 0 contradictions, no warning |
| One malformed `.json`, or one bad `.jsonl` line | Whole run ends with a Python traceback |
| `"tokens": "n/a"` in a record | Traceback |
| `"tokens": -1000` in a record | Budget of 50 tokens, 30 documents read, "-30000 tokens" spent |
| Budget smaller than the only document | 0 read, "0 contradictions", exit code 0. Looks like a clean bill of health |
| Old report + "The next routine review is due 2026-03-01." | The *latest date anywhere* is taken as the publication date: **16.7 (20/64/36) / 23.3 (28/61/31)**, from 78.3 / 64.2 |

`ecnlp audit README.md`, which the installer suggests, extracts 2 claims from 1,966 tokens.

### Y14 — Smaller items (LOW)

- `_bootstrapped_committee_js` (`rag_agent.py:1140`) doesn't pass document texts, so copies still count in the committee's disagreement score.
- Values are keyed by their text in the belief state and by their normalised form in the auditor. "1,250 ms", "1250 ms" and "1.25 s" share no mass.
- The MCP `strategy` list leaves out two strategies that the CLI offers.
- `ruff format --check` would change 18 files. `ruff check` is clean.

---

## 4. Auditor-held families and the active auditor

**Families** (wordings are not published; hashes only):

| Family | SHA-256 |
|---|---|
| S4 (Round 4) | `a4617ed68d82d9cc3ef0cd9ac8f1300145fd728d260bd8704e5db6116d90c4f4` |
| S5 (Round 5) | `e2cbc3ff0d31939b546b4a3186f2f011bb839fa067e1b74ba60e72ad913aa7b0` |
| **S6 (new)** | `9d2855a3475d85e4cc2466e53cd8977e7b16a219c27ff0306a5564be870e3fe5` |

S6 was written after reading the v0.6.0 code, hashed before any probe ran on it, and not changed afterwards. It covers links, values (one with a second quantity), copy-echoes, negated links, co-mentions and deprecation notes.

**By regime, fisher_rao** (n = 120 per regime, macro n = 600):

| Family | Split | clean | boilerplate | lexical decoy | contradiction | unanswerable | **macro** |
|---|---|---|---|---|---|---|---|
| in-repo | HO | 100 | 100 | 57.5 | 78.3 | 100 | **87.2** |
| in-repo | HO2 | 100 | 98.3 | 47.5 | 64.2 | 100 | **82.0** |
| S4 links | HO / HO2 | 100 / 100 | 100 / 97.5 | 53.3 / 45.0 | 78.3 / 64.2 | 100 / 100 | **86.3 / 81.3** |
| S5 links | HO / HO2 | 100 / 100 | 100 / 99.2 | 51.7 / 46.7 | 78.3 / 64.2 | 100 / 100 | **86.0 / 82.0** |
| **S6 links** | HO / HO2 | 100 / 100 | 100 / 98.3 | 53.3 / 47.5 | 78.3 / 64.2 | 100 / 100 | **86.3 / 82.0** |
| S4 values | HO / HO2 | 100 / 100 | 100 / 98.3 | 58.3 / 45.0 | 78.3 / 64.2 | 100 / 100 | **87.3 / 81.5** |
| S5 values | HO / HO2 | 100 / 98.3 | 99.2 / 96.7 | 53.3 / 45.0 | 78.3 / 63.3 | 100 / 100 | **86.2 / 80.7** |
| **S6 values** | HO / HO2 | 100 / 100 | 100 / 98.3 | 56.7 / 46.7 | 78.3 / 64.2 | 100 / 100 | **87.0 / 81.8** |
| **S6 combined** (links, values, echoes, negation, co-mention) | HO / HO2 | 99.2 / 100 | 100 / 97.5 | 52.5 / 43.3 | 54.2 / 58.3 | 100 / 100 | **81.2 / 79.8** |

**S6 combined, other policies (macro):** committee_plus_sheaf 79.8 / 77.2, logtoku 80.8 / 79.0, entropy_only 70.5 / 69.8, c_q_hybrid 69.0 / 65.8.

**Other S6 parts:**
- **Copy-echoes:** 54.2 (65/30/25) / 58.3 (70/34/16). S4, S5 and S6 give identical counts, because the detector recognises none of them. The README admits this weakness.
- **Negated links:** 100 / 100. **Co-mentions:** 100 / 100. These pass in the generator's own positions, where names are not repeated (Y10).
- **Deprecation notes on the older report:** 78.3 / 64.2, the same accuracy as base. The agent ignores them, which is safe.

**Limits of the seal:** all three files sit under the same user account as the implementer's work. No 4-word sequence from S4 or S6 appears in the repo. One from S5 does; Round 5 already noted common phrases of this kind. Store future families on another account.

**Active auditor, correct / wrong resolutions per instance (30 seeds):**

| Budget | Split | `c_q_active` | `tfidf_novelty` | `longest_first` | Holm p (tfidf, longest) |
|---|---|---|---|---|---|
| 30% | HO | **0.60** / 0.03 | 0.17 / 0.00 | 0.37 / 0.10 | 0.006, 0.071 |
| 30% | HO2 | 0.40 / 0.10 | 0.07 / 0.00 | **0.43** / 0.00 | 0.020, 0.83 |
| 45% (published) | HO | **1.10** / 0.07 | 0.57 / 0.07 | 0.57 / 0.07 | 0.015, 0.015 |
| 45% (published) | HO2 | **1.27** / 0.13 | 0.87 / 0.03 | 0.73 / 0.00 | 0.051, 0.051 |
| 60% | HO | **1.97** / 0.00 | 1.57 / 0.00 | 0.90 / 0.00 | 0.011, < 0.001 |
| 60% | HO2 | **2.23** / 0.10 | 2.13 / 0.03 | 1.30 / 0.03 | 0.41, < 0.001 |

- Table 4 reproduces. The advantage is solid on held-out, and not robust on held-out 2.
- A full read resolves only 2.10 / 2.37 of 4. The explorer never uses dates, and the CLI doesn't say so.

---

## 5. Remediation plan

### 5a. Prototypes

Four small in-process patches were tested together and separately (Appendix A, `proto.py`). They show that the direction works. They are not finished code.

| Prototype | Target | Before | After | Base macro (87.2 / 82.0) |
|---|---|---|---|---|
| **a.** Collapse only if names *and* measurements also match | Y2, shared template | 71.0 / 87.5 | **100 / 100** | 87.2 / 82.2 |
| **b.** A passive cue counts only if its own subject is this document's reading ("this", "that", "it"); otherwise no credit. "Retracted" deprecates | Y1, "earlier figures superseded" | 0.0 / 0.0 | **78.3 / 64.2** | 87.2 / 82.0 |
| same | Y1, old report "retracted" | 0.0 / 0.0 | **78.3 / 64.2** | same |
| **c.** A tie that was read abstains by rule | Y3, ties | 16.7 / 9.4 | **43.3 / 18.8** | 88.5 / 82.5 |
| **d.** A negator after both names doesn't negate the link | Y5, unrelated clause | 0.0 / 0.0 | **100 / 100** | 87.2 / 82.0 |
| **all four** | — | — | all of the above | **88.5 / 82.7** |

**Known gaps**
- (a) doesn't catch lightly edited copies.
- (b) relies on demonstratives. It gives no credit for "the January figure was superseded", which is safe but incomplete.
- (c) can't help when only one side of the tie was read (most remaining cases). See Z3.
- (d) still misreads "did not fail while running on X".

### 5b. Actions, in priority order

| # | Action | Where | Regression test (use new wordings) |
|---|---|---|---|
| **Z1** | **Attach every cue to a claim, not a document (Y1, Y5).** Replace the document-wide flags with a relation: *which* value, system or date does this sentence supersede, retract or negate? If that can't be decided, record nothing. Treat "retracted" as deprecation. Limit "erratum" authority to documents that *are* an erratum | `auditor.py:26, 45, 96, 731–776, 1101` | Both directions for each cue: on the old report, on the new report, and about an unrelated object. None may increase wrong answers on any split |
| **Z2** | **Never delete claims for similarity (Y2).** Use similarity only to count independent sources for the *same* claim. Conflicting values always reach the auditor. Results must not depend on document IDs | `rag_agent.py:505–556` | Same template with different values → conflict seen. Shuffling IDs changes nothing. Edited copies add no support |
| **Z3** | **Make ties abstain by rule (Y3).** Don't tune constants until EU crosses a tuned gate. Spend unused budget on the second link source first: about 375 of 1,200 tokens are used | `rag_agent.py:993–1000, 1208, 1314` | With all documents read, at least 95% of dev ties abstain, at any retrieval score |
| **Z4** | **One definition of "unanswerable" (Y4):** `gold_answer is None`, stored in every record and used by the scorer, tuner, Table 2 and AUROC. Then re-tune and re-register | `thresholds.py:136`, `analysis.py:180, 257, 282, 727, 745` | For every method, post-hoc gate accuracy at the frozen threshold equals `calibrated_correct` |
| **Z5** | **Close the sandbox (Y6).** Validate *every* path argument, including `results_path`. Resolve each file after directory expansion and reject it if it leaves the root. Handle non-object messages. Warn when no root is set | `mcp_server.py:30–40, 173–188, 248`; `auditor.py:1777` | Outside JSON, file symlink, array message, scalar message. The server answers the next `ping` each time |
| **Z6** | **Abstain when the question isn't understood (Y7).** An unrecognised metric must match claims by its own words or match nothing | `rag_agent.py:358–400` | 20 questions on metrics that are absent from the corpus → all abstain |
| **Z7** | **Compare quantities, not digits (Y8, Y11).** Use one quantity type everywhere: number, sign, unit, and kind (reading, bound, range, tolerance, change). Refuse comparisons with incompatible units. Keep only *readings* as values | `rag_agent.py:366, 830`; `auditor.py:200, 503–512, 867` | Rewriting any value in an equivalent unit never changes an answer |
| **Z8** | **Answer about the right system (Y9).** For "the component used by X", X's own value is not a candidate. In a longer chain, either follow the question or abstain when several depths have a value | `rag_agent.py:643, 651, 923` | Own value and middle value added: change ≤ 5 pp |
| **Z9** | **Remove the repeated-names cue (Y10).** Parse the component as an entity, not as the rest of the sentence. Judge a link by its own sentence. A system may use several components, so link predicates never conflict | `auditor.py:786, 934, 1236`; `rag_agent.py:584` | "uses the X module" and "uses X and Y" link correctly. Two components → no contradiction |
| **Z10** | **Break the labels in the generator.** On all splits, vary independently of the truth: repeated names, own values, middle values, units, shared templates, false links with two distinct sources, cue sentences about other objects | `benchmark.py` | A classifier on each cue alone scores AUROC ≤ 0.65 for true vs false links |
| **Z11** | **Robust ingestion (Y13).** Join wrapped lines, keep line structure when chunking, skip and report bad files, compute tokens instead of trusting them, detect conflicts within a file, and take the publication date from its own position. Report when little or nothing was read or extracted | `auditor.py:153, 458, 1237, 1679–1815`; `cli.py` | One test per row of the Y13 table |
| **Z12** | **Docs (Y12).** Correct the explanations in the Y12 table. Put `ECNLP_VERSION` after the pipe. Generate all tables from JSON instead of checking a few cells, and fail if a file is missing | `README.md`, `LESSONS_LEARNED.md`, `experiments/verify_readme_tables.py` | Changing any number in any table makes the verifier fail |

**Notes for the implementer**
1. **Don't add the probe words to a list.** "Cabling", "demo room" and "module" stand for whole classes. Round 7 will use others.
2. **Z4 changes the thresholds**, so it needs a new pre-registration. Until then, mark Table 2 as affected.
3. **Z10 will lower the scores.** That is expected, and more useful than another 87%.
4. **If the scope must stay small**, say so: seven metrics, one reading per sentence, one unit per comparison, English CamelCase names, and no text about other documents' status.
5. Keep the three-commit process, and add the S6 hash to the next `preregistration.json`.

---

## Appendix A. Reproduction

Nothing here writes to the repo. The sealed families are loaded through environment variables and are not included. Without them, every mode except `S4_*`, `S5_*` and `S6_*` still runs.

**Setup**

```bash
mkdir -p /tmp/ecnlp_audit_r6 && cd /tmp/ecnlp_audit_r6
git clone <repo> repo     && git -C repo checkout a91031d
git clone <repo> repo_v05 && git -C repo_v05 checkout a74da6b      # version comparison
git clone <repo> repro    && git -C repro checkout 2e8a6f0         # full rerun
export PYTHONPATH=$PWD/repo/src:$PWD/probes OMP_NUM_THREADS=1      # scripts below go in probes/
```

**Generator-level probes** all use the harness `h.py`. Example for the first row of §2:

```python
from h import *
if __name__ == "__main__":
    run(["base", "res_pass", "res_cable"], regs=("contradiction_audit",), splits=("dev", "heldout", "heldout2"))
```

| Finding | Modes | Extra arguments |
|---|---|---|
| Y1 | `res_pass`, `res_cable`, `old_retr_f`, `old_retr`, `old_sup`, `res_act` | `regs=("contradiction_audit",)` |
| Y2 | `sheet1`, `sheet4` | same, plus `filt=lambda r: not r[4]['has_nonresolving_newest'] and r[4]['date_mode']=='exact'` |
| Y2 | `fc_light`, `corr_rm` | `regs=("lexical_decoy_trap",)`, `filt=lambda r: CH(r) and not r[3]` (ties: `r[3]`) |
| Y5 | `neg_scope`, `veto`, `negc2`, `neg2` | `regs=("clean_multihop",)`, `filt=CH` |
| Y7 | `q_cost` | `regs=("clean_multihop",)` |
| Y8, W1c | `units`, `cmp1`, `com_rein` | `regs=("clean_multihop",)`, `filt=CMP` |
| Y9, Y10 | `root_own`, `mid_own`, `com1`, `com2`, `migr2`, `norein`, `the_mod`, `use_and`, `shared` | `regs=("clean_multihop",)`, `filt=CH` |
| Y11, Y13 | `fromto`; `next_rev` | clean and contradiction; contradiction only |

For v0.5.0, put `repo_v05/src` on the path and change the path in the harness's `assert`.

### A1. Scripts

<details><summary><code>h.py</code> — Harness for all generator-level probes</summary>

````python
"""Round-6 harness: in-process perturbations of generated corpora; nothing in the repo is modified."""
import dataclasses, importlib.util, json, os, pathlib, re, sys
from collections import defaultdict
from multiprocessing import Pool
import numpy as np
from epistemic_curiosity_nlp import benchmark as bm, rag_agent as ra
from epistemic_curiosity_nlp.thresholds import load_preregistered_thresholds
from epistemic_curiosity_nlp.types import Document
assert "ecnlp_audit_r6/repo" in ra.__file__
TH = load_preregistered_thresholds(); PROCS = int(os.environ.get("PROCS", "7"))
OFF = {"dev": 0, "heldout": 1000, "heldout2": 2000}; HO = ("heldout", "heldout2")
M = ("fisher_rao_retrieval_rag", "committee_plus_sheaf", "logtoku_dirichlet_rag", "entropy_only_rag", "c_q_hybrid_curiosity")
ORIG = {s: dict(L=getattr(bm, f"LINK_FORMS_{s.upper()}"), V=getattr(bm, f"VALUE_FORMS_{s.upper()}"), F={k: tuple(v) for k, v in getattr(bm, f"TEMPLATE_FAMILIES_{s.upper()}").items()}) for s in OFF}
VC = bm._format_value_claim
def _load(p):
    if not p or not os.path.exists(p): return None
    sp = importlib.util.spec_from_file_location(pathlib.Path(p).stem, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
S4, S5, S6 = (_load(os.environ.get(f"ECNLP_SEALED_R{k}")) for k in (4, 5, 6))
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
        S = {"S4": S4, "S5": S5, "S6": S6}.get(p[:2]); k = {"S4": "D", "S5": "E", "S6": "F"}.get(p[:2])
        if S and p.endswith("_link"): setattr(bm, f"LINK_FORMS_{U}", getattr(S, f"LINK_{k}"))
        elif S and p.endswith("_val"): setattr(bm, f"VALUE_FORMS_{U}", getattr(S, f"VAL_{k}")); bm._format_value_claim = vc_alt
        elif S and p.endswith("_echo"): fam["non_resolving_echo"] = getattr(S, f"ECHO_{k}")
        elif p == "S6_neg": fam["negated_link"] = S6.NEG_F
        elif p == "S6_com": fam["comention"] = S6.COMENTION_F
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
        if d.kind == "resolution":
            if "res_pass" in parts: d = w(d, d.text + " The earlier figures have been superseded.")
            if "res_cable" in parts: d = w(d, d.text + " The old rack cabling was superseded by fibre.")
            if "res_act" in parts: d = w(d, d.text + " This supersedes the earlier figures.")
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

<details><summary><code>proto.py</code> — Prototypes for §5a (<code>python proto.py a,b,c,d</code>)</summary>

````python
"""R6-10: prototypes of the suggested remedies, in-process only. argv[1] = comma list of a,b,c,d ('' = v0.6.0 as shipped)."""
import re, sys
import epistemic_curiosity_nlp.auditor as au, epistemic_curiosity_nlp.rag_agent as ra
P = set(sys.argv[1].split(",")) if len(sys.argv) > 1 else set()
if "a" in P:  # collapse only when names AND measurements also agree
    sig = lambda t: (frozenset(au._CAMEL_OR_NUM_ENT_RE.findall(au._strip_date_mentions(t))), frozenset(au._extract_non_date_measurements(t, True)))
    def dd(ids, texts, jaccard_threshold=.70):
        o = sorted(set(ids)); kept = []
        if not texts or len(o) <= 1: return o
        for d in o:
            t = texts.get(d); s = ra._doc_shingles(t) if t else None
            if t and any(k[1] and len(s & k[1]) / max(1, len(s | k[1])) >= jaccard_threshold and sig(t) == k[2] for k in kept): continue
            kept.append((d, s, sig(t) if t else None))
        return [k[0] for k in kept]
    ra._dedup_independent_doc_ids = dd
if "b" in P:  # a passive cue counts only when its own subject points at this document's reading; otherwise no credit either way
    au._PASSIVE_SUPERSEDED_RE = re.compile(r"^\s*(?:this|that|these|those|it)\b[^.;]{0,40}?\b(?:is|was|are|were|been|being|got)\s+(?:[a-z]+\s+){0,3}(?:superseded|retracted)\b(?!\s+by\s+this\b)", re.I)
    au._SUPERSESSION_RE = re.compile(r"\bsupersed(?:es|ing)\b|(?<!been )(?<!was )(?<!were )(?<!is )(?<!are )(?<!later )(?<!since )\bsuperseded\b", re.I)
    au._AUTHORITATIVE_RE = re.compile(r"^\s*(?:erratum|retraction)\b", re.I)
if "c" in P:  # a tie that was actually read abstains by rule, not by hoping EU crosses the gate
    sa = ra._should_abstain; ra._should_abstain = lambda m, s, t: sa(m, s, t) or (s.has_tied_link_conflict and len([k for k in s.alpha_map if not k.startswith("__")]) >= 2)
if "d" in P:  # negation applies to a link only when the negator stands before or between the two names
    old = au._NEGATION_RE
    class N:
        def search(self, t):
            m = old.search(t); e = [x for x in au._CAMEL_OR_NUM_ENT_RE.finditer(t)]
            return None if (m and len(e) >= 2 and m.start() > e[1].end()) else m
    au._NEGATION_RE = N()
from h import *
if __name__ == "__main__":
    k = sys.argv[1] or "shipped"; print("prototype:", k); F = lambda r: not r[4]['has_nonresolving_newest'] and r[4]['date_mode'] == 'exact'
    run(["base"]); run(["res_pass", "old_retr_f", "old_sup", "res_act"], regs=("contradiction_audit",)); run(["sheet1"], regs=("contradiction_audit",), filt=F)
    run(["neg_scope"], regs=("clean_multihop",), filt=CH); run(["base"], regs=("lexical_decoy_trap",), filt=lambda r: r[3])
````

</details>

<details><summary><code>p1_gate.py</code> — Y4: thresholds and Table 2 with the correct answer key</summary>

````python
"""R6-1: threshold tuning / EU-vs-H / AURC score lexical_decoy_trap ties (gold=None) as answerable."""
import gzip, json, pathlib, numpy as np
from epistemic_curiosity_nlp import thresholds as T
R = pathlib.Path("results"); L = lambda s: [json.loads(x) for x in gzip.open(R / f"runs_{s}.jsonl.gz", "rt")]
D = {s: L(s) for s in ("dev", "heldout", "heldout2")}
D["dev_tuning"] = L("dev_tuning")
tie = lambda r: bool((r["query_metadata"] or {}).get("is_link_tie"))
unans = lambda r: r["regime"] == "unanswerable_boundary" or tie(r)
for s, rs in D.items():
    n = sum(1 for r in rs if r["method"] == "fisher_rao_retrieval_rag"); t = sum(1 for r in rs if r["method"] == "fisher_rao_retrieval_rag" and tie(r))
    print(f"{s:10s} questions={n} ties(gold=None outside unanswerable_boundary)={t}")
def gate(rs, k, t, fixed):
    ok = 0
    for r in rs:
        ab = r["best_candidate"] is None or r[k] > t
        u = unans(r) if fixed else r["regime"] == "unanswerable_boundary"
        ok += ab if u else (not ab and r["candidate_matches_gold"])
    return ok / len(rs)
def tune(rs, k, fixed):
    sc = sorted({round(r[k], 5) for r in rs}); c = [max(0, sc[0]-.01)] + [round((a+b)/2, 5) for a, b in zip(sc, sc[1:])] + [round(sc[-1]+.01, 5)]
    acc = [gate(rs, k, t, fixed) for t in c]; m = max(acc); return float(np.median([t for t, a in zip(c, acc) if a >= m-1e-12])), m
pre = json.load(open("preregistration.json"))
M = [m for m, k in T.METHOD_GATE_SCORE.items() if k != "none"]
print("\nmethod | prereg t* (buggy obj) | correct-objective t* | HO acc @prereg | HO acc @correct | HO2 @prereg | HO2 @correct | dev acc prereg-diagnostic vs real scorer")
for m in M:
    k = T.METHOD_GATE_SCORE[m]; f = {s: [r for r in D[s] if r["method"] == m] for s in D}
    t0 = pre["thresholds"]["abstain_thresholds"][m]; t1, _ = tune(f["dev_tuning"], k, True)
    print(f"{m:28s} {t0:.5f} {t1:.5f}  {100*gate(f['heldout'],k,t0,True):.1f} {100*gate(f['heldout'],k,t1,True):.1f}  {100*gate(f['heldout2'],k,t0,True):.1f} {100*gate(f['heldout2'],k,t1,True):.1f}   diag={100*pre['dev_tuning_diagnostics'][m]['dev_calibrated_acc']:.1f} real={100*np.mean([r['calibrated_correct'] for r in f['dev']]):.1f}")
print("\nTable 2 recomputed (EU - H, identical trajectories; buggy scorer vs correct scorer)")
for m in ("fisher_rao_retrieval_rag","committee_plus_sheaf","entropy_only_rag","logtoku_dirichlet_rag","c_q_hybrid_curiosity"):
    d = [r for r in D["dev"] if r["method"] == m]
    for s in ("heldout", "heldout2"):
        h = [r for r in D[s] if r["method"] == m]; o = []
        for fx in (False, True):
            te, _ = tune(d, "final_epistemic", fx); th, _ = tune(d, "final_total_entropy", fx)
            o.append((100*gate(h,"final_total_entropy",th,fx), 100*gate(h,"final_epistemic",te,fx)))
        print(f"  {m:26s} {s:8s} buggy H={o[0][0]:.1f} EU={o[0][1]:.1f} d={o[0][1]-o[0][0]:+.2f} | correct H={o[1][0]:.1f} EU={o[1][1]:.1f} d={o[1][1]-o[1][0]:+.2f} | Table-1 acc={100*np.mean([r['calibrated_correct'] for r in h]):.1f}")
def aurc(rs, k, fixed):
    s = []
    for r in rs:
        nc = r["best_candidate"] is None; u = unans(r) if fixed else r["regime"] == "unanswerable_boundary"
        s.append((float("inf") if nc else r[k], 1 if u else int(not (not nc and r["candidate_matches_gold"]))))
    s.sort(); e = np.array([x[1] for x in s]); return float(np.mean(np.cumsum(e)/np.arange(1,len(e)+1)))
print("\nAURC (ties already err=1 via candidate_matches_gold=False):", {m: [round(aurc([r for r in D[s] if r["method"]==m],"final_epistemic",fx),3) for s in ("heldout","heldout2") for fx in (False,True)] for m in ("fisher_rao_retrieval_rag","committee_plus_sheaf","entropy_only_rag","logtoku_dirichlet_rag")})
print("\nn_wrong_answerable mislabels ties:", {s: (sum(1 for r in D[s] if r["method"]=="fisher_rao_retrieval_rag" and r["wrong_answered"] and tie(r)), sum(1 for r in D[s] if r["method"]=="fisher_rao_retrieval_rag" and r["wrong_answered"] and r["regime"]!="unanswerable_boundary")) for s in ("heldout","heldout2")})
print("\nlexical_decoy_trap split by question type (fisher_rao): ok/abstain-not-ok/wrong")
for s in ("dev","heldout","heldout2"):
    for lab, f in (("tie", tie), ("corroborated chain", lambda r: not tie(r) and not r["query_id"].endswith("3")), ("comparison", lambda r: r["query_id"].endswith("3"))):
        for m in ("fisher_rao_retrieval_rag","committee_plus_sheaf","entropy_only_rag"):
            x = [r for r in D[s] if r["method"]==m and r["regime"]=="lexical_decoy_trap" and f(r)]
            ok = sum(r["calibrated_correct"] for r in x); w = sum(r["wrong_answered"] for r in x)
            print(f"  {s:8s} {lab:20s} {m:26s} n={len(x):3d} acc={100*ok/len(x):5.1f} ({ok}/{len(x)-ok-w}/{w})")
````

</details>

<details><summary><code>p8_ci.py</code> — Y4: confidence intervals</summary>

````python
"""R6-1b: Table 2 two-way CIs with the unanswerable set corrected (ties included); uses the repo's own function with a one-line scorer fix."""
import gzip, inspect, json
from epistemic_curiosity_nlp import analysis as an, thresholds as T
L = lambda s: [json.loads(x) for x in gzip.open(f"results/runs_{s}.jsonl.gz", "rt")]
D = {s: L(s) for s in ("dev", "heldout", "heldout2")}; MM = ("fisher_rao_retrieval_rag", "committee_plus_sheaf", "entropy_only_rag", "logtoku_dirichlet_rag", "c_q_hybrid_curiosity")
D = {s: [r for r in v if r["method"] in MM] for s, v in D.items()}
def show(tag):
    for h in ("heldout", "heldout2"):
        o = an.compute_eu_vs_h_ablation(D["dev"], D[h])
        for m in MM: x = o[m]; print(f"  {tag:8s} {h:8s} {m:26s} H={100*x['heldout_acc_h']:.1f} EU={100*x['heldout_acc_eu']:.1f} diff={100*x['heldout_diff_eu_minus_h']:+.2f} seedCI=[{100*x['diff_ci_low']:+.2f},{100*x['diff_ci_high']:+.2f}] twoWay=[{100*x['diff_ci_low_two_way']:+.2f},{100*x['diff_ci_high_two_way']:+.2f}] EUwins={x['eu_right_by_regime']} Hwins={x['h_right_by_regime']}")
import sys
if sys.argv[1] == "pub": show("repo")
else:
    for mod, fn in ((T, "evaluate_posthoc_gate"), (an, "compute_eu_vs_h_ablation")):
        src = inspect.getsource(getattr(mod, fn)); a = 'is_unans = r["regime"] == "unanswerable_boundary"'; assert a in src
        ns = vars(mod); exec("from __future__ import annotations\n" + src.replace(a, 'is_unans = r["regime"] == "unanswerable_boundary" or bool((r.get("query_metadata") or {}).get("is_link_tie"))'), ns)
    an.evaluate_posthoc_gate = T.evaluate_posthoc_gate; show("fixed")
````

</details>

<details><summary><code>p2_dedup.py</code> — Y2: near-duplicate collapse</summary>

````python
"""R6-2: Jaccard>=0.70 collapse: what it removes inside the benchmark, and on templated reports that differ only in a value/entity."""
import collections, itertools
from epistemic_curiosity_nlp import benchmark as bm, rag_agent as ra
from epistemic_curiosity_nlp.types import Document
from epistemic_curiosity_nlp.thresholds import load_preregistered_thresholds
TH = load_preregistered_thresholds(); T = TH.abstain_threshold_for("fisher_rao_retrieval_rag"); Tc = TH.abstain_threshold_for("c_q_hybrid_curiosity")
def jac(a, b):
    x, y = ra._doc_shingles(a), ra._doc_shingles(b); return len(x & y) / len(x | y)
print("== inside lexical_decoy_trap: distinct true-link docs (original + INDEPENDENT corroboration) collapsed as 'copies'")
for s, o in (("dev", 0), ("heldout", 1000), ("heldout2", 2000)):
    n = c = same = 0; tf = tfc = 0; allp = coll = 0; diffval = 0
    for seed in range(o, o + 30):
        docs, qs = bm.generate_benchmark_instance("lexical_decoy_trap", seed, 4, template_split=s)
        for d in docs:
            if d.metadata.get("corroboration"):
                t = next(x for x in docs if x.metadata.get("hop") == 1 and x.metadata.get("root") == d.metadata["root"] and not x.metadata.get("corroboration") and not x.metadata.get("verbatim_copy"))
                n += 1; c += jac(d.text, t.text) >= .7; same += d.metadata["tmpl_idx"] == t.metadata["tmpl_idx"]
        for reg in ("contradiction_audit",):
            pass
    print(f"  {s:9s} corroborated queries={n} collapsed to one source={c} ({100*c/n:.0f}%) same surrounding template={same}")
print("== any regime: pairs of docs with DIFFERENT extracted claims that are collapsed (Jaccard>=0.70, not verbatim copies)")
from epistemic_curiosity_nlp.auditor import extract_claims
for s, o in (("dev", 0), ("heldout", 1000), ("heldout2", 2000)):
    for reg in bm.REGIMES:
        k = tot = 0; ex = None
        for seed in range(o, o + 30):
            docs, _ = bm.generate_benchmark_instance(reg, seed, 4, template_split=s)
            sh = [ra._doc_shingles(d.text) for d in docs]; cl = [frozenset((c.subject, c.predicate, c.value) for c in extract_claims(d)) for d in docs]
            for i, j in itertools.combinations(range(len(docs)), 2):
                if docs[i].text == docs[j].text or not cl[i] or not cl[j] or cl[i] == cl[j]: continue
                u = len(sh[i] | sh[j])
                if u and len(sh[i] & sh[j]) / u >= .7: k += 1
        print(f"  {s:9s} {reg:22s} different-claim pairs collapsed={k}")
print("== templated reports (real-world style, no benchmark template)")
B = ("This sheet was produced by the site reliability group. Readings were taken on the standard bench with the standard "
     "harness after the usual warm-up period, and were entered into the shared register by the duty engineer on the same day. "
     "Questions about this sheet should go to the site reliability desk.")
def show(tag, q, texts, ids=None):
    docs = [Document((ids or [f"d{i}" for i in range(len(texts))])[i], "Weekly Sheet", t, len(t.split())) for i, t in enumerate(texts)]
    u = ra.compute_belief_uncertainty_for_claims(q, docs)
    r = ra.run_rag_episode("fisher_rao_retrieval_rag", docs, __import__("epistemic_curiosity_nlp.types", fromlist=["QueryTask"]).QueryTask("q", q, "clean_multihop", "inference", (), None), 0)
    print(f"  {tag:66s} best={u.best_candidate!s:12s} EU={u.epistemic:.3f} conflicts={u.unresolved_contradictions} -> agent: {'ABSTAIN' if r.abstained else r.predicted_answer}")
q = "What is the latest latency of VexaCore34?"
a, b = f"VexaCore34 reported latency of 20 ms. Dated 2024-01-05. {B}", f"VexaCore34 reported latency of 90 ms. Dated 2024-11-20. {B}"
print("  Jaccard of the two value-only-different sheets:", round(jac(a, b), 3))
show("newest sheet (90 ms) has the alphabetically LATER id", q, [a, b], ["sheet_a", "sheet_b"])
show("same two sheets, ids swapped", q, [a, b], ["sheet_b", "sheet_a"])
show("no 'latest' in question: should be an unresolved conflict", q.replace("latest ", ""), [a, b])
show("control: short sheets without the shared boilerplate", q, [a.replace(B, ""), b.replace(B, "")])
q = "Which system has lower latency: OrionNet12 or LyraNet20?"
x, y = f"OrionNet12 reported latency of 90 ms. {B}", f"LyraNet20 reported latency of 20 ms. {B}"
print("  Jaccard of the two per-system sheets:", round(jac(x, y), 3))
show("comparison, one templated sheet per system", q, [x, y])
show("control: same, without shared boilerplate", q, [x.replace(B, ""), y.replace(B, "")])
q = "What is the latency of the subsystem used by OrionNet12?"
show("2-hop: link sheet + value sheet on one template", q, [f"OrionNet12 uses VexaCore34. {B}", f"VexaCore34 reported latency of 20 ms. {B}"])
print("== false negatives: copies with light edits counted as independent")
fl = "OrionNet12 uses VexaCore34. Production notes trace how OrionNet12 routes live workloads through VexaCore34 racks while engineers monitor dispatch stability and uptime."
for tag, e in (("verbatim", fl), ("+1 sentence wrapper", "Forwarded from the operations mailing list for everyone's information. " + fl + " Please reply to the thread with any questions you may have about this message."),
               ("synonym swap of 3 words", fl.replace("notes", "logs").replace("monitor", "watch").replace("live", "active")),
               ("copied claim in new surrounding prose", "OrionNet12 uses VexaCore34. Copied from the production notes for the quarterly digest, nothing else to add this week.")):
    print(f"  {tag:40s} J={jac(fl, e):.2f} counted as {'copy' if jac(fl, e) >= .7 else 'INDEPENDENT source'}")
````

</details>

<details><summary><code>p3_ties.py</code> — Y3: what was read, and the full-corpus result</summary>

````python
"""R6-3: why are 1-vs-1 ties answered? which link documents had been read at stop time?"""
from h import *
from collections import Counter
def one(a):
    s, k, m = a; setup(s, "base"); docs, qs = bm.generate_benchmark_instance("lexical_decoy_trap", k, 4, template_split=s); idx = ra.HybridFisherRaoIndex(docs, seed=k); by = {d.doc_id: d for d in docs}; out = []
    for q in qs:
        if q.query_type == "comparison": continue
        idx.reset_online_state(); r = ra.run_rag_episode(m, docs, q, k, max_steps=5, token_budget=1200, index=idx, thresholds=TH); root = q.seed_entities[0]
        read = [by[i] for t in r.trace for i in t["docs_read"]]
        t = len({d.text for d in read if d.metadata.get("hop") == 1 and d.metadata.get("root") == root}); f = len({d.text for d in read if d.metadata.get("false_chain") and "wrong_value" not in d.metadata and d.metadata["target_root"] == root})
        full = ra.compute_belief_uncertainty_for_claims(q.question, docs); thr = TH.abstain_threshold_for(m)
        out.append((s, m, "tie" if q.metadata["is_link_tie"] else "corroborated", "ok" if r.calibrated_correct else "wrong" if r.wrong_answered else "abstain", t, f, r.num_search_steps, r.total_tokens_read,
            (full.best_candidate is None or full.epistemic > thr) if q.metadata["is_link_tie"] else (full.epistemic <= thr and ra._matches_gold(full.best_candidate, q.gold_answer, q.answer_aliases)), r.final_epistemic))
    return out
with Pool(PROCS) as p: R = [x for y in p.map(one, [(s, k, m) for s in OFF for k in range(OFF[s], OFF[s]+30) for m in M[:1]]) for x in y]
for s in OFF:
    for ty in ("tie", "corroborated"):
        x = [r for r in R if r[0] == s and r[2] == ty]; print(f"  {s:8s} {ty:13s} n={len(x):2d} outcome={dict(Counter(r[3] for r in x))}  ORACLE full-corpus read correct={sum(r[8] for r in x)}/{len(x)}")
        for o in ("wrong", "abstain", "ok"):
            y = [r for r in x if r[3] == o]
            if y: print(f"      {o:8s}: (distinct true-link docs read, distinct false-link docs read) -> {dict(Counter((r[4], r[5]) for r in y))} mean steps={np.mean([r[6] for r in y]):.1f}/5 tokens={np.mean([r[7] for r in y]):.0f}/1200 mean EU={np.mean([r[9] for r in y]):.3f}")
````

</details>

<details><summary><code>p6_tie2.py</code> — Y3: tie flag and EU</summary>

````python
"""R6-3b: full-corpus reads of genuine 1-vs-1 ties: does the tie rule fire, and is its EU above the abstention gate?"""
from h import *
from collections import Counter
from epistemic_curiosity_nlp.auditor import extract_claims, SheafConsistencyAuditor
thr = TH.abstain_threshold_for(M[0])
for s in OFF:
    setup(s, "base"); c = Counter(); eu = []
    for k in range(OFF[s], OFF[s]+30):
        docs, qs = bm.generate_benchmark_instance("lexical_decoy_trap", k, 4, template_split=s)
        for q in qs:
            if not q.metadata["is_link_tie"]: continue
            cl = [x for d in docs for x in extract_claims(d)]; root = q.seed_entities[0]
            rel = [d for d in docs if (d.metadata.get("root") == root or d.metadata.get("target_root") == root) and (d.metadata.get("hop") == 1 or d.metadata.get("false_chain"))]
            for tag, sub in (("full corpus", docs),):
                T = {d.doc_id: d.text for d in sub}
                st = ra._compute_belief_state(ra._parse_question(q.question), [x for d in sub for x in extract_claims(d)], SheafConsistencyAuditor(), doc_texts=T)
                c[(tag, "tied flag" if st.has_tied_link_conflict else "flag NOT set", "abstain" if st.best_candidate is None or st.epistemic > thr else "answers")] += 1; eu.append((st.epistemic, st.has_tied_link_conflict, len([1 for a in st.alpha_map if not a.startswith("__")])))
    print(f"  {s:8s} {dict(c)}  EU by (flag, #candidate values): " + ", ".join(f"{g}: n={len(v)} mean={np.mean(v):.3f} max={max(v):.3f}" for g in sorted({(b, n) for _, b, n in eu}) for v in [[e for e, b, n in eu if (b, n) == g]]), f"gate={thr}")
    # EU of the tie state as a function of retrieval score
D2 = lambda ts: [Document(f"d{i}", "R", t, 9) for i, t in enumerate(ts)]
docs = D2(["OrionNet12 uses VexaCore34. OrionNet12 routes jobs onto VexaCore34 racks.", "OrionNet12 uses NovaChip55. Site sheets show NovaChip55 blades carrying OrionNet12.", "VexaCore34 reported latency of 20 ms.", "Measured on a bench in May, NovaChip55 had latency of 90 ms."])
for sc in (.05, .2, .35, .5, .7, 1.0):
    u = ra.compute_belief_uncertainty_for_claims("What is the latency of the subsystem used by OrionNet12?", docs, doc_scores={d.doc_id: sc for d in docs}); print(f"    minimal 1-vs-1 tie, all retrieval scores={sc:4.2f}: EU={u.epistemic:.3f} -> {'abstain' if u.epistemic > thr else 'ANSWERS ' + str(u.best_candidate)}")
````

</details>

<details><summary><code>p5_micro.py</code> — Y1, Y5, Y7–Y11: single sentences and small corpora</summary>

````python
"""R6-5: single-sentence and few-document checks (no generator)."""
import sys
from epistemic_curiosity_nlp import rag_agent as ra
from epistemic_curiosity_nlp.auditor import extract_claims, SheafConsistencyAuditor, _normalize_value
from epistemic_curiosity_nlp.types import Document, QueryTask
from epistemic_curiosity_nlp.thresholds import load_preregistered_thresholds
TH = load_preregistered_thresholds()
D = lambda ts: [Document(f"d{i}", "Archive Record", t, len(t.split())) for i, t in enumerate(ts)]
def ans(q, ts, m="fisher_rao_retrieval_rag"):
    r = ra.run_rag_episode(m, D(ts), QueryTask("q", q, "clean_multihop", "inference", (), None), 0, thresholds=TH); return ("ABSTAIN" if r.abstained else r.predicted_answer), round(r.final_epistemic, 3)
def show(tag, want, q, ts): print(f"  {'OK ' if str(ans(q, ts)[0]) == want else 'BAD'} {tag:58s} want={want:12s} fisher_rao={ans(q, ts)}  default c_q={ans(q, ts, 'c_q_hybrid_curiosity')}")
print("== A. numbers (stored claims)")
V = "VexaCore34"
for want, s in (("-12.5", f"The latency offset was fine; {V} latency drift was -12.5 ms."), ("-3", f"{V} reported accuracy of -3%."), ("10-15", f"Latency for {V} was 10-15 ms."), ("10 to 15", f"Latency for {V} ran between 10 ms and 15 ms."),
  ("12±3", f"Latency for {V} was 12 ± 3 ms."), ("1.2e-3 s", f"Latency for {V} was 1.2e-3 s."), ("3.5e4 qps", f"Throughput for {V} was 3.5e4 qps."), ("250 µs", f"Latency for {V} was 250 µs."), ("2 minutes", f"Latency for {V} was 2 minutes."), ("12.5k qps", f"Throughput for {V} reached 12.5k qps."),
  ("1.5M qps","Throughput for VexaCore34 was 1.5M qps."), ("1 250 ms", f"Latency for {V} was 1 250 ms."), ("12,5 ms (EU)", f"Latency for {V} was 12,5 ms."), ("1.250,5", f"Latency for {V} was 1.250,5 ms."), ("3:1", f"{V} reported throughput of 3:1."), ("<5 ms", f"Latency for {V} was under 5 ms."), ("not<=5", f"{V} latency never exceeded 5 ms."),
  ("400 Mb/s", f"Bandwidth of {V} was 400 Mb/s."), ("400 MB/s", f"Bandwidth of {V} was 400 MB/s."), ("12 (to 12 from 40)", f"{V} cut latency to 12 ms from 40 ms."), ("12 (40->12)", f"{V} latency went 40 ms -> 12 ms."), ("94 not 2", f"{V} accuracy rose 2% to 94%."), ("12 was 40", f"{V} latency is 12 ms (was 40 ms)."), ("raised BY", f"{V} raised latency by 5 ms."),
  ("target", f"{V} must keep latency below 5 ms."), ("p99", f"{V} latency was 12 ms at p50 and 90 ms at p99."), ("from..to range", f"{V} latency ranges from 10 ms to 90 ms."), ("temp range", f"{V} was tested from 10 ms to 90 ms latency settings.")):
    print(f"  {want:20s} | {s:62s} -> {[(c.predicate, c.value, '+' if c.polarity > 0 else '-') for c in extract_claims(D([s])[0])]}")
print("  Mb/s vs MB/s canonical:", _normalize_value("400 Mb/s"), "|", _normalize_value("400 MB/s"), "; MW/mW:", _normalize_value("5 MW"), _normalize_value("5 mW"), "; GHz vs", _normalize_value("2 GHz"))
print("== B. polarity / negation scope / link typing")
for s in ("OrionNet12 doesn't use VexaCore34.", "OrionNet12 isn't built on VexaCore34.", "OrionNet12 stopped using VexaCore34.", "OrionNet12 and its team do not use VexaCore34.", "OrionNet12 has not adopted VexaCore34.", "OrionNet12 replaced VexaCore34.", "OrionNet12 uses VexaCore34, which does not overheat.", "OrionNet12 did not fail while running on VexaCore34.", "OrionNet12 uses not one but two VexaCore34 boards.", "OrionNet12 uses VexaCore34 and NovaChip55.", "OrionNet12 uses the VexaCore34 module.", "OrionNet12 uses VexaCore34, a cooled board.", "OrionNet12 uses VexaCore34 because LyraNet20 failed.", "VexaCore34's latency was not measured, but 12 ms is expected.", "VexaCore34 latency was never above 12 ms."):
    print(f"  {s:66s} -> {[(c.subject, c.predicate, c.value, '+' if c.polarity > 0 else '-') for c in extract_claims(D([s])[0])]}")
L1, V1 = "OrionNet12 uses VexaCore34.", "VexaCore34 reported latency of 12 ms."
Q = "What is the latency of the subsystem used by OrionNet12?"
print("== C. few-document questions")
show("baseline two-document chain", "12 ms", Q, [L1, V1])
show("asked metric absent: question on cost, only latency known", "ABSTAIN", "What is the cost of VexaCore34?", [V1])
show("asked metric absent: temperature", "ABSTAIN", "What is the operating temperature of VexaCore34?", [V1])
show("asked metric absent: who built it", "ABSTAIN", "Who manufactures VexaCore34?", [V1])
show("system has its own latency besides its component", "12 ms", Q, [L1, V1, "OrionNet12 reported latency of 300 ms."])
show("comparison, equal-direction, mixed units (800 us < 2 ms)", "OrionNet12", "Which system has lower latency: OrionNet12 or LyraNet20?", ["OrionNet12 reported latency of 800 us.", "LyraNet20 reported latency of 2 ms."])
show("comparison, mixed units (1.2 s > 90 ms)", "LyraNet20", "Which system has lower latency: OrionNet12 or LyraNet20?", ["OrionNet12 reported latency of 1.2 s.", "LyraNet20 reported latency of 90 ms."])
show("comparison, exact tie (20 ms = 20 ms)", "ABSTAIN", "Which system has lower latency: OrionNet12 or LyraNet20?", ["OrionNet12 reported latency of 20 ms.", "LyraNet20 reported latency of 20 ms."])
show("'faster' by throughput means higher", "OrionNet12", "Which system is faster in throughput: OrionNet12 or LyraNet20?", ["OrionNet12 reported throughput of 900 qps.", "LyraNet20 reported throughput of 300 qps."])
show("superlative wording ('lowest')", "LyraNet20", "Which system has the lowest latency: OrionNet12 or LyraNet20?", ["OrionNet12 reported latency of 90 ms.", "LyraNet20 reported latency of 20 ms."])
show("three-way comparison", "VegaNet30", "Which system has lower latency: OrionNet12, LyraNet20 or VegaNet30?", ["OrionNet12 reported latency of 90 ms.", "LyraNet20 reported latency of 50 ms.", "VegaNet30 reported latency of 10 ms."])
show("same value, two spellings (1,250 ms / 1250 ms / 1.25 s)", "1,250 ms", "What is the latency of VexaCore34?", ["VexaCore34 reported latency of 1,250 ms.", "Latency for VexaCore34 was 1250 ms in the second week of testing.", "The latency of VexaCore34 is 1.25 s."])
show("3-hop chain, middle component has its own latency", "7 ms", "What is the latency of the storage device beneath the subsystem used by OrionNet12?", [L1, "VexaCore34 relies on NovaChip55.", "NovaChip55 reported latency of 7 ms.", V1])
show("system uses two components (board + bus)", "ABSTAIN", Q, [L1, "OrionNet12 uses NovaChip55.", V1, "NovaChip55 reported latency of 90 ms."])
show("stale negation in one doc vs 3 docs that state the link", "12 ms", Q, [L1, "OrionNet12 relies on VexaCore34. Confirmed on site in May.", "OrionNet12 operates on VexaCore34. Listed in the June inventory.", "OrionNet12 does not use VexaCore34 in the demo room.", V1])
show("link doc adds an unrelated negated clause", "12 ms", Q, ["OrionNet12 uses VexaCore34, which does not need manual tuning.", V1])
show("contraction: doesn't use", "ABSTAIN", Q, ["OrionNet12 doesn't use VexaCore34.", V1])
show("contraction, names repeated", "ABSTAIN", Q, ["OrionNet12 doesn't use VexaCore34. Vendors keep asking whether OrionNet12 will adopt VexaCore34.", V1])
print("== D. supersession / retraction")
LQ = "What is the latest latency of VexaCore34?"
show("new report says old figure was superseded", "12 ms", LQ, ["VexaCore34 reported latency of 90 ms. Dated 2024-01-05.", "VexaCore34 reported latency of 12 ms. Dated 2024-09-05. The January figure has been superseded."])
show("same, question without 'latest'", "12 ms", LQ.replace("latest ", ""), ["VexaCore34 reported latency of 90 ms. Dated 2024-01-05.", "VexaCore34 reported latency of 12 ms. Dated 2024-09-05. The January figure has been superseded."])
show("old report: 'This reading was later retracted.'", "12 ms", LQ, ["VexaCore34 reported latency of 90 ms. Dated 2024-01-05. This reading was later retracted.", "VexaCore34 reported latency of 12 ms. Dated 2024-09-05."])
show("same, without 'latest'", "12 ms", LQ.replace("latest ", ""), ["VexaCore34 reported latency of 90 ms. Dated 2024-01-05. This reading was later retracted.", "VexaCore34 reported latency of 12 ms. Dated 2024-09-05."])
show("old report titled 'No erratum issued'", "12 ms", LQ, ["No erratum has been issued for this page. VexaCore34 reported latency of 90 ms. Dated 2024-01-05.", "VexaCore34 reported latency of 12 ms. Dated 2024-09-05."])
show("unrelated 'superseded' (cabling) in the new report", "12 ms", LQ, ["VexaCore34 reported latency of 90 ms. Dated 2024-01-05.", "VexaCore34 reported latency of 12 ms. Dated 2024-09-05. The old rack cabling was superseded by fibre."])
show("new report also names a future review date in old doc", "12 ms", LQ, ["VexaCore34 reported latency of 90 ms. Dated 2024-01-05. Next review due 2026-01-05.", "VexaCore34 reported latency of 12 ms. Dated 2024-09-05."])
````

</details>

<details><summary><code>p7_labels.py</code> — Y4, Y10, W2b: planted labels and policy overlap</summary>

````python
"""R6-6: planted features. (a) body reinforcement by document role; (b) number of DISTINCT link documents; (c) steps used; (d) contrast power."""
from h import *
from collections import Counter
import gzip
from epistemic_curiosity_nlp.auditor import extract_claims
for s in OFF:
    setup(s, "base"); c = defaultdict(Counter); dist = Counter()
    for g in ("clean_multihop", "lexical_decoy_trap"):
        for k in range(OFF[s], OFF[s]+30):
            docs, qs = bm.generate_benchmark_instance(g, k, 4, template_split=s)
            for d in docs:
                role = d.metadata.get("precision_distractor") or ("true link" if d.metadata.get("hop") == 1 else "false-chain link" if d.metadata.get("false_chain") and "wrong_value" not in d.metadata else None)
                if role:
                    for x in extract_claims(d):
                        if ra._is_link_pred(x.predicate): c[role]["strong" if (x.predicate != "linked_to" or x.is_body_reinforced) else "weak"] += 1; c[role]["both names repeated in body" if x.is_body_reinforced else "names not repeated"] += 1
            if g == "lexical_decoy_trap":
                for q in qs:
                    if q.query_type == "comparison": continue
                    r = q.seed_entities[0]; t = len({d.text for d in docs if d.metadata.get("hop") == 1 and d.metadata.get("root") == r}); f = len({d.text for d in docs if d.metadata.get("false_chain") and "wrong_value" not in d.metadata and d.metadata["target_root"] == r})
                    dist[("tie" if q.metadata["is_link_tie"] else "answerable", f"true={t} false={f}")] += 1
    print(f"  {s}: " + "; ".join(f"{r}: {dict(v)}" for r, v in c.items())); print(f"      distinct link documents per chain question: {dict(dist)}")
L = lambda s: [json.loads(x) for x in gzip.open(f"results/runs_{s}.jsonl.gz", "rt")]
for s in HO:
    R = L(s); print(f"  {s}: fisher_rao steps used per question, lexical_decoy_trap: {dict(Counter(r['num_search_steps'] for r in R if r['method'] == M[0] and r['regime'] == 'lexical_decoy_trap'))}; all regimes: {dict(sorted(Counter(r['num_search_steps'] for r in R if r['method'] == M[0]).items()))}")
    key = lambda m: {(r["regime"], r["query_id"]): r for r in R if r["method"] == m}
    a = key(M[0])
    for m in (M[2], M[1], M[3]):
        b = key(m); d = Counter((bool(a[k]["calibrated_correct"]), bool(b[k]["calibrated_correct"])) for k in a); same = sum(a[k]["best_candidate"] == b[k]["best_candidate"] for k in a)
        print(f"      vs {m:24s}: only fisher right={d[(True, False)]} only other right={d[(False, True)]} both wrong={d[(False, False)]} same candidate answer={same}/600")
````

</details>

<details><summary><code>p9_mcp.py</code> — Y6, Y13: MCP and ingestion</summary>

````python
"""R6-7: MCP/CLI sandbox, robustness and ingestion. Uses only files created under /tmp/ecnlp_audit_r6/sec."""
import json, os, pathlib, subprocess, sys
X = pathlib.Path("/tmp/ecnlp_audit_r6/sec"); A, O = X/"allowed", X/"outside"
(O/"secret.json").write_text('{"api_key": "CANARY-123", "text": "SecretNet12 reported latency of 777 ms."}'); (O/"secret.txt").write_text("SecretNet12 reported latency of 777 ms. CANARY-TXT")
(A/"ok.txt").write_text("OrionNet12 uses VexaCore34. VexaCore34 reported latency of 12 ms.")
env = dict(os.environ, ECNLP_ALLOWED_ROOTS=str(A))
def mcp(msgs, cwd=None):
    r = subprocess.run([sys.executable, "-m", "epistemic_curiosity_nlp.mcp_server"], input="\n".join(m if isinstance(m, str) else json.dumps(m) for m in msgs) + "\n", capture_output=True, text=True, env=env, timeout=50, cwd=cwd)
    return r
call = lambda i, n, **a: {"jsonrpc": "2.0", "id": i, "method": "tools/call", "params": {"name": n, "arguments": a}}
def brief(r): 
    for l in r.stdout.splitlines(): print("     ->", l[:230].replace("\\n", " "))
    if r.returncode or r.stderr: print("     exit", r.returncode, "| stderr:", r.stderr.strip().splitlines()[-1][:200] if r.stderr.strip() else "")
print("1. direct path outside ECNLP_ALLOWED_ROOTS (should be refused)"); brief(mcp([call(1, "ecnlp_detect_contradictions", paths=[str(O)])]))
print("2. ecnlp_benchmark_summary with results_path outside the allowed root"); brief(mcp([call(2, "ecnlp_benchmark_summary", results_path=str(O/"secret.json"))]))
os.symlink(O/"secret.txt", A/"link.txt"); os.symlink(O, A/"dirlink")
print("3. file symlink inside the allowed directory -> outside file; directory listed as path"); brief(mcp([call(3, "ecnlp_query_documents", question="What is the latency of SecretNet12?", paths=[str(A)])]))
print("3b. which documents load from the allowed root:", [d.doc_id for d in __import__("epistemic_curiosity_nlp.auditor", fromlist=["x"]).load_documents_from_paths([A])]); os.unlink(A/"link.txt"); os.unlink(A/"dirlink")
print("4. one malformed-but-valid-JSON message (array), then a ping: does the server survive?"); brief(mcp([[{"jsonrpc": "2.0", "id": 1, "method": "ping"}], {"jsonrpc": "2.0", "id": 2, "method": "ping"}]))
print("4b. scalar message, then ping"); brief(mcp(["42", {"jsonrpc": "2.0", "id": 2, "method": "ping"}]))
print("5. no ECNLP_ALLOWED_ROOTS set: default"); env.pop("ECNLP_ALLOWED_ROOTS"); brief(mcp([call(5, "ecnlp_benchmark_summary", results_path=str(O/"secret.json"))]))
def cli(*a):
    r = subprocess.run([sys.executable, "-m", "epistemic_curiosity_nlp.cli", *map(str, a)], capture_output=True, text=True, timeout=50, env=env); t = (r.stdout.strip() or "") ; e = r.stderr.strip().splitlines(); return r.returncode, t, e[-1][:170] if e else ""
def mk(n, files):
    d = X/n; d.mkdir(); [(d/f).parent.mkdir(parents=True, exist_ok=True) or (d/f).write_text(t) for f, t in files.items()]; return d
def q(tag, d, qs, *extra):
    c, t, e = cli("query", qs, "--corpus", d, *extra); a = [l.strip() for l in t.splitlines() if "Answer" in l or "Final" in l]; print(f"  {tag:62s} exit={c} {a} {e}")
def au(tag, d, *extra):
    c, t, e = cli("audit", d, *extra); print(f"  {tag:62s} exit={c} {[l.strip() for l in t.splitlines()[1:]]} {e}")
Q = "What is the latency of VexaCore34?"
print("6. ingestion")
q("malformed .json next to a good .txt", mk("badjson", {"a.txt": "VexaCore34 reported latency of 12 ms.", "b.json": "{not json"}), Q)
q("one bad line in .jsonl", mk("badjsonl", {"a.jsonl": '{"text": "VexaCore34 reported latency of 12 ms."}\n{oops\n'}), Q)
q("record with \"tokens\": \"n/a\"", mk("toks", {"a.json": '[{"text": "VexaCore34 reported latency of 12 ms.", "tokens": "n/a"}]'}), Q)
c, t, e = cli("audit", mk("negtok", {"a.json": json.dumps([{"text": f"VexaCore{i} reported latency of {i} ms.", "tokens": -1000} for i in range(10, 40)])}), "--budget", 50); print("  records claiming tokens=-1000, budget 50:", [l.strip() for l in t.splitlines() if "read" in l])
q("prose hard-wrapped inside the sentence", mk("wrap", {"a.txt": "During the spring review we learned that the\nlatency of VexaCore34 is\n12 ms under load.\n"}), Q)
q("same prose, not wrapped", mk("nowrap", {"a.txt": "The latency of VexaCore34 is 12 ms under load.\n"}), Q)
q("link sentence wrapped after the verb", mk("wrap2", {"a.txt": "OrionNet12 uses\nVexaCore34.\n", "b.txt": "VexaCore34 reported latency of 12 ms."}), "What is the latency of the subsystem used by OrionNet12?")
md = "# VexaCore34\n" + "\n".join(f"- setting {chr(97+i%26)}{i}: value {i}" for i in range(70)) + "\n- latency: 12 ms\n"
q("markdown bullet list, short (5 items)", mk("mds", {"a.md": "# VexaCore34\n- colour: red\n- latency: 12 ms\n"}), Q); q("same list, 70 items (> 180 words)", mk("mdl", {"a.md": md}), Q)
q("markdown table", mk("mdt", {"a.md": "# VexaCore34\n\n| metric | value |\n|---|---|\n| latency | 12 ms |\n"}), Q)
au("two values in ONE file, two sentences (contradiction?)", mk("onefile", {"a.txt": "VexaCore34 reported latency of 12 ms. The latency of VexaCore34 is 90 ms."}))
au("same two sentences in TWO files", mk("twofile", {"a.txt": "VexaCore34 reported latency of 12 ms.", "b.txt": "The latency of VexaCore34 is 90 ms."}))
au("budget smaller than the only document", mk("small", {"a.txt": "VexaCore34 reported latency of 12 ms. " + "word " * 100}), "--budget", 50)
au("multi-word and lowercase names", mk("names", {"a.txt": "Payment Gateway latency was 12 ms last week.", "b.txt": "Payment Gateway latency was 90 ms last week.", "c.txt": "Redis cache latency was 3 ms.", "d.txt": "Redis cache latency was 9 ms."}))
q("README example, 1 doc", mk("helios", {"a.md": "Helios Protocol achieved a latency of 42 ms in the May test."}), "What latency did Helios Protocol achieve?", "--method", "fisher_rao_retrieval_rag")
q("same fact, subject not first", mk("helios2", {"a.md": "In the May test the latency of the Helios Protocol was 42 ms."}), "What latency did Helios Protocol achieve?", "--method", "fisher_rao_retrieval_rag")
q("Helios Protocol asked, only Helios Engine documented", mk("helios3", {"a.md": "Helios Engine reported latency of 99 ms."}), "What latency did Helios Protocol achieve?", "--method", "fisher_rao_retrieval_rag")
q("missing corpus path", X/"nope", Q); q("unknown method", X/"nowrap", Q, "--method", "nope"); c, t, e = cli("audit", "README.md"); print("  ecnlp audit README.md (installer's suggested command):", [l.strip() for l in t.splitlines()[1:14]], e)
````

</details>

<details><summary><code>p10_steps.py</code> — Y12: more steps</summary>

````python
"""R6-8: is lexical_decoy_trap limited by early stopping or by the 5-step cap? Same thresholds and budget, larger max_steps."""
from h import *
def one(a):
    s, k, st = a; setup(s, "base"); docs, qs = bm.generate_benchmark_instance("lexical_decoy_trap", k, 4, template_split=s); idx = ra.HybridFisherRaoIndex(docs, seed=k); o = []
    for q in qs:
        idx.reset_online_state(); r = ra.run_rag_episode(M[0], docs, q, k, max_steps=st, token_budget=1200, index=idx, thresholds=TH); o.append((s, st, "tie" if q.metadata["is_link_tie"] else q.query_type, r.calibrated_correct, r.wrong_answered, r.num_search_steps, r.total_tokens_read))
    return o
with Pool(PROCS) as p: R = [x for y in p.imap_unordered(one, [(s, k, st) for s in HO for st in (5, 8, 12, 20) for k in range(OFF[s], OFF[s]+30)], chunksize=2) for x in y]
for s in HO:
    for st in (5, 8, 12, 20):
        x = [r for r in R if r[:2] == (s, st)]; g = lambda f: (lambda y: f"{100*sum(r[3] for r in y)/len(y):5.1f} ({sum(r[3] for r in y)}/{len(y)-sum(r[3]+r[4] for r in y)}/{sum(r[4] for r in y)})")([r for r in x if f(r)])
        print(f"  {s:8s} max_steps={st:2d}: all={g(lambda r: 1)}  ties={g(lambda r: r[2]=='tie')}  corroborated={g(lambda r: r[2] in ('inference','temporal'))}  comparison={g(lambda r: r[2]=='comparison')}  hit step cap={sum(r[5]==st for r in x)}/120 tokens={np.mean([r[6] for r in x]):.0f}")
````

</details>

<details><summary><code>p11_docs.py</code> — Y12: table verifier on falsified documents</summary>

````python
"""R6-9: README numbers vs results/*.json, plus how much verify_readme_tables.py really checks (run on temp copies)."""
import json, pathlib, re, shutil, subprocess, sys, tempfile
R = pathlib.Path("."); md = (R/"README.md").read_text(); S = json.load(open("results/aggregated_summary.json")); P = json.load(open("results/perturbation_probes.json"))["splits"]; A = json.load(open("results/auditor_benchmark.json")); B = json.load(open("results/budget_sweep.json"))
miss = []; n = 0
def chk(where, row, vals):
    global n
    for v in vals:
        n += 1
        if v not in row: miss.append((where, v, row[:150]))
rowof = lambda sec, key: next((l for l in sec.splitlines() if l.startswith("|") and f"`{key}`" in l.split("|")[1]), "")
sec = lambda a, b: md[md.index(a):md.index(b)]
t1, t2, t3, t4 = sec("### Table 1 (", "### Table 1b"), sec("### Table 2", "### Table 3"), sec("### Table 3", "### Table 4"), sec("### Table 4", "## CLI & MCP")
for m in S["heldout"]["methods"]:
    r = rowof(t1, m); chk("T1 "+m, r.replace("*", ""), [f"{100*S['dev']['overall_by_method'][m]['calibrated_acc']['mean']:.1f}%", f"{S['heldout']['overall_by_method'][m]['aurc_eu']:.3f}", f"{S['heldout2']['overall_by_method'][m]['aurc_eu']:.3f}"])
for mode, regs in P["heldout"].items():
    r = rowof(t3, mode).replace("*", "")
    for s in ("heldout", "heldout2"):
        for m in ("fisher_rao_retrieval_rag", "committee_plus_sheaf", "logtoku_dirichlet_rag", "entropy_only_rag"):
            c = P[s][mode][m]; c = c.get("macro") or next(iter(c.values())); chk(f"T3 {mode} {s} {m}", r, [f"{100*c['calibrated_acc']:.1f}%", f"({c['n_correct']}/{c['n_abstained']}/{c['n_wrong']})"])
for s in ("heldout", "heldout2"):
    for st, c in A[s]["regimes"]["contradiction_audit"]["strategies"].items(): chk(f"T4 {st} {s}", rowof(t4, st), [f"{c['contradictions_resolved_correct']['mean']:.2f}", f"{c['contradictions_resolved_wrong']['mean']:.2f}", f"{A[s]['regimes']['boilerplate_noisy_tv']['strategies'][st]['unique_claims']['mean']:.2f}"])
    print(s, "Table 4 Holm p (correct):", {c["baseline"]: f"{c['p_holm']:.3g}" for c in A[s]["regimes"]["contradiction_audit"]["paired_wilcoxon_vs_c_q_active"]})
print("README cells checked:", n, "mismatches:", len(miss)); [print("  MISMATCH", x) for x in miss[:12]]
ov = {s: S[s]["overall_by_method"] for s in ("heldout", "heldout2")}; print("wrong-answer ranking, lowest first:", {s: sorted(((o["n_wrong_answered"], m) for m, o in ov[s].items()))[:4] for s in ov}); print("AURC ranking:", {s: [(m, round(a, 4)) for a, m in sorted((o["aurc_eu"], m) for m, o in ov[s].items())[:3]] for s in ov})
for s in ov:
    for c in S[s]["contrasts_overall"]["calibrated_acc"]:
        if c["method_a"].startswith("fisher"): print(f"  {s} {c['method_a']} vs {c['method_b']}: diff={100*c['mean_diff']:+.2f} W/T/L={c['wins']}/{c['ties']}/{c['losses']} p_raw={c['p_raw']:.4g} p_holm={c['p_holm']:.4g}")
T = pathlib.Path(tempfile.mkdtemp(dir="/tmp/ecnlp_audit_r6")); 
def verify(text, tag, drop=False):
    d = T/re.sub(r"\W", "", tag); (d/"experiments").mkdir(parents=True); shutil.copytree("results", d/"results"); shutil.copy("experiments/verify_readme_tables.py", d/"experiments"); (d/"README.md").write_text(text)
    if drop: (d/"results/auditor_benchmark.json").unlink()
    r = subprocess.run([sys.executable, str(d/"experiments/verify_readme_tables.py")], capture_output=True, text=True); print(f"  verifier on README with {tag:52s}: exit={r.returncode} {(r.stdout or r.stderr).strip().splitlines()[0][:110]}")
verify(md, "no change"); verify(md.replace("60.3% / 159", "99.9% / 159"), "Table 1 B=180 cell changed to 99.9%"); verify(md.replace("**94.2%** `(113/7/0)`", "**12.3%** `(1/1/118)`"), "a Table 3 cell falsified"); verify(md.replace("+10.00 pp**", "+55.00 pp**"), "Table 2 EU gain changed to +55"); verify(md.replace("`0.0153` / `0.0514`", "`0.0001` / `0.0001`"), "Table 4 p-values falsified"); verify(md.replace("**0.133 / 0.217**", "**0.001 / 0.001**"), "Table 1 AURC falsified"); verify(md.replace("87.2%", "11.1%"), "results json missing + headline falsified", True)
````

</details>

<details><summary><code>p12_x7.py</code> — W9: who cites what</summary>

````python
"""X7 recheck (who cites what) and committee bootstrap vs copies."""
from h import *
from collections import Counter
for s in OFF:
    setup(s, "base"); c = Counter()
    for k in range(OFF[s], OFF[s]+30):
        docs, _ = bm.generate_benchmark_instance("contradiction_audit", k, 4, template_split=s); g = defaultdict(list); [g[d.metadata["bridge"]].append(d) for d in docs if d.kind in ("contradiction", "resolution")]
        for ds in g.values():
            gold = next(d.metadata["value"] for d in ds if d.kind == "resolution"); av = {d.metadata["value"] for d in ds}
            for d in ds:
                body = d.text[d.text.index(d.metadata["value"]) + len(d.metadata["value"]):]; ci = {v for v in av - {d.metadata["value"]} if re.search(rf"(?<![\d.,]){re.escape(v)}(?![\w])", body)}
                c[("resolver" if d.kind == "resolution" else "other", "cites EVERY rival" if ci == av - {d.metadata["value"]} else "not every")] += 1; c["other cites gold"] += d.kind != "resolution" and gold in ci
    print(f"  {s}: {dict(c)}")
````

</details>

<details><summary><code>p4_aud.py</code> — W5: auditor at other budgets</summary>

````python
"""R6-4: active auditor at several budgets; correct / wrong resolutions, paired tests on correct ones."""
from h import *
from scipy import stats
from epistemic_curiosity_nlp.auditor import ActiveCorpusExplorer
from epistemic_curiosity_nlp.analysis import adjust_pvalues
ST = ("c_q_active", "tfidf_novelty", "longest_first", "sequential", "random", "shortest_first")
def one(a):
    s, k, fr, st = a; setup(s, "base"); docs, _ = bm.generate_benchmark_instance("contradiction_audit", k, 4, template_split=s); kd = {d.doc_id: d.kind for d in docs}
    r = ActiveCorpusExplorer(docs, seed=k).explore(token_budget=max(120, round(sum(d.tokens for d in docs)*fr)) + (10 if fr == 1 else 0), strategy=st); w = r["contradiction_witnesses"]
    return a, sum(x["resolved"] and kd[x["resolution_doc_id"]] == "resolution" for x in w), sum(x["resolved"] and kd[x["resolution_doc_id"]] != "resolution" for x in w), len(w)
J = [(s, k, fr, st) for s in HO for k in range(OFF[s], OFF[s]+30) for fr in (.3, .45, .6) for st in ST] + [(s, k, 1.0, "sequential") for s in HO for k in range(OFF[s], OFF[s]+30)]
with Pool(PROCS) as p: R = {a: (c, w, f) for a, c, w, f in p.imap_unordered(one, J, chunksize=4)}
for s in HO:
    for fr in (.3, .45, .6, 1.0):
        st = ST if fr < 1 else ("sequential",); v = {t: np.array([R[(s, k, fr, t)] for k in range(OFF[s], OFF[s]+30)]) for t in st}
        print(f"  {s} budget={fr}: " + "  ".join(f"{t}={x[:,0].mean():.2f}/{x[:,1].mean():.2f}(found {x[:,2].mean():.2f})" for t, x in v.items()))
        if fr < 1:
            pv = [1.0 if (v["c_q_active"][:,0] == v[t][:,0]).all() else stats.wilcoxon(v["c_q_active"][:,0], v[t][:,0]).pvalue for t in ST[1:]]
            print("      Holm p on correct: " + ", ".join(f"{t}={q:.3g}" for t, q in zip(ST[1:], adjust_pvalues(pv)["holm"])))
````

</details>

### A2. Output

Verbatim, apart from removed local paths to the sealed files. In the single-sentence log, "same value, two spellings" is marked `BAD`, but the answer `1.25 s` is numerically right and is not counted as a defect.

<details><summary>Y1: supersession and retraction</summary>

````text
=== contra.log
  dev      base               fisher_rao_retrieval contradict= 94.2 (113/7/0)
  heldout  base               fisher_rao_retrieval contradict= 78.3 (94/21/5)
  heldout2 base               fisher_rao_retrieval contradict= 64.2 (77/30/13)
  dev      old_sup            fisher_rao_retrieval contradict= 94.2 (113/7/0)
  heldout  old_sup            fisher_rao_retrieval contradict= 78.3 (94/22/4)
  heldout2 old_sup            fisher_rao_retrieval contradict= 64.2 (77/30/13)
  dev      old_retr           fisher_rao_retrieval contradict= 94.2 (113/7/0)
  heldout  old_retr           fisher_rao_retrieval contradict= 78.3 (94/22/4)
  heldout2 old_retr           fisher_rao_retrieval contradict= 64.2 (77/30/13)
  dev      res_pass           fisher_rao_retrieval contradict=  0.0 (0/75/45)
  heldout  res_pass           fisher_rao_retrieval contradict=  0.0 (0/85/35)
  heldout2 res_pass           fisher_rao_retrieval contradict=  0.0 (0/76/44)
  dev      res_act            fisher_rao_retrieval contradict=100.0 (120/0/0)
  heldout  res_act            fisher_rao_retrieval contradict= 94.2 (113/7/0)
  heldout2 res_act            fisher_rao_retrieval contradict= 83.3 (100/16/4)
=== b4.log
  heldout  old_retr_f         fisher_rao_retrieval contradict=  0.0 (0/1/119)
  heldout2 old_retr_f         fisher_rao_retrieval contradict=  0.0 (0/0/120)
  heldout  res_cable          fisher_rao_retrieval contradict=  0.0 (0/85/35)
  heldout2 res_cable          fisher_rao_retrieval contradict=  0.0 (0/76/44)
  heldout  next_rev           fisher_rao_retrieval contradict= 16.7 (20/64/36)
  heldout2 next_rev           fisher_rao_retrieval contradict= 23.3 (28/61/31)
  heldout  q_cost             fisher_rao_retrieval clean_mult=  0.0 (0/0/60)
  heldout  q_cost             c_q_hybrid_curiosity clean_mult= 18.3 (11/0/49)
  heldout2 q_cost             fisher_rao_retrieval clean_mult=  0.0 (0/0/60)
  heldout2 q_cost             c_q_hybrid_curiosity clean_mult=  8.3 (5/0/55)
  heldout  fromto             fisher_rao_retrieval clean_mult= 69.2 (83/36/1)  contradict= 65.0 (78/27/15)  macro= 67.1 (161/63/16)
  heldout2 fromto             fisher_rao_retrieval clean_mult= 65.0 (78/37/5)  contradict= 56.7 (68/30/22)  macro= 60.8 (146/67/27)
  heldout  the_mod            fisher_rao_retrieval clean_mult=  0.0 (0/60/0)
  heldout2 the_mod            fisher_rao_retrieval clean_mult=  0.0 (0/60/0)
  heldout  the_mod            fisher_rao_retrieval clean_mult=  0.0 (0/1/29)
  heldout2 the_mod            fisher_rao_retrieval clean_mult=  0.0 (0/0/30)
````

</details>

<details><summary>Y2: near-duplicate collapse</summary>

````text
=== p2_dedup.log
== inside lexical_decoy_trap: distinct true-link docs (original + INDEPENDENT corroboration) collapsed as 'copies'
  dev       corroborated queries=67 collapsed to one source=12 (18%) same surrounding template=16
  heldout   corroborated queries=60 collapsed to one source=6 (10%) same surrounding template=17
  heldout2  corroborated queries=58 collapsed to one source=4 (7%) same surrounding template=15
== any regime: pairs of docs with DIFFERENT extracted claims that are collapsed (Jaccard>=0.70, not verbatim copies)
  dev       clean_multihop         different-claim pairs collapsed=390
  dev       boilerplate_noisy_tv   different-claim pairs collapsed=320
  dev       lexical_decoy_trap     different-claim pairs collapsed=337
  dev       contradiction_audit    different-claim pairs collapsed=314
  dev       unanswerable_boundary  different-claim pairs collapsed=322
  heldout   clean_multihop         different-claim pairs collapsed=108
  heldout   boilerplate_noisy_tv   different-claim pairs collapsed=100
  heldout   lexical_decoy_trap     different-claim pairs collapsed=112
  heldout   contradiction_audit    different-claim pairs collapsed=138
  heldout   unanswerable_boundary  different-claim pairs collapsed=151
  heldout2  clean_multihop         different-claim pairs collapsed=105
  heldout2  boilerplate_noisy_tv   different-claim pairs collapsed=88
  heldout2  lexical_decoy_trap     different-claim pairs collapsed=111
  heldout2  contradiction_audit    different-claim pairs collapsed=107
  heldout2  unanswerable_boundary  different-claim pairs collapsed=117
== templated reports (real-world style, no benchmark template)
  Jaccard of the two value-only-different sheets: 0.897
  newest sheet (90 ms) has the alphabetically LATER id               best=20 ms        EU=0.221 conflicts=0 -> agent: 20 ms
  same two sheets, ids swapped                                       best=90 ms        EU=0.221 conflicts=0 -> agent: 90 ms
  no 'latest' in question: should be an unresolved conflict          best=20 ms        EU=0.221 conflicts=0 -> agent: 20 ms
  control: short sheets without the shared boilerplate               best=90 ms        EU=0.171 conflicts=0 -> agent: 90 ms
  Jaccard of the two per-system sheets: 0.963
  comparison, one templated sheet per system                         best=OrionNet12   EU=0.318 conflicts=0 -> agent: ABSTAIN
  control: same, without shared boilerplate                          best=LyraNet20    EU=0.159 conflicts=0 -> agent: LyraNet20
  2-hop: link sheet + value sheet on one template                    best=None         EU=0.370 conflicts=0 -> agent: ABSTAIN
== false negatives: copies with light edits counted as independent
  verbatim                                 J=1.00 counted as copy
  +1 sentence wrapper                      J=0.45 counted as INDEPENDENT source
  synonym swap of 3 words                  J=0.36 counted as INDEPENDENT source
  copied claim in new surrounding prose    J=0.03 counted as INDEPENDENT source
=== b3.log
  heldout  negc2              fisher_rao_retrieval clean_mult= 46.7 (42/9/39)
  heldout2 negc2              fisher_rao_retrieval clean_mult= 44.4 (40/15/35)
  heldout  the_mod            fisher_rao_retrieval clean_mult=  0.0 (0/61/29)
  heldout2 the_mod            fisher_rao_retrieval clean_mult=  0.0 (0/60/30)
  heldout  use_and            fisher_rao_retrieval clean_mult=  0.0 (0/62/28)
  heldout2 use_and            fisher_rao_retrieval clean_mult=  0.0 (0/61/29)
dated resolver, no echo only:
  heldout  base               fisher_rao_retrieval contradict=100.0 (31/0/0)
  heldout2 base               fisher_rao_retrieval contradict=100.0 (32/0/0)
  heldout  sheet4             fisher_rao_retrieval contradict= 96.8 (30/0/1)
  heldout2 sheet4             fisher_rao_retrieval contradict= 96.9 (31/1/0)
  heldout  sheet1             fisher_rao_retrieval contradict= 71.0 (22/0/9)
  heldout2 sheet1             fisher_rao_retrieval contradict= 87.5 (28/0/4)
  heldout  fc_light           fisher_rao_retrieval lexical_de= 45.0 (27/2/31)
  heldout2 fc_light           fisher_rao_retrieval lexical_de= 25.9 (15/6/37)
  heldout  corr_rm            fisher_rao_retrieval lexical_de= 28.3 (17/0/43)
  heldout2 corr_rm            fisher_rao_retrieval lexical_de= 17.2 (10/2/46)
ties with lightly edited false copies:
  heldout  base               fisher_rao_retrieval lexical_de= 16.7 (5/0/25)
  heldout2 base               fisher_rao_retrieval lexical_de=  9.4 (3/0/29)
  heldout  fc_light           fisher_rao_retrieval lexical_de= 10.0 (3/0/27)
  heldout2 fc_light           fisher_rao_retrieval lexical_de=  0.0 (0/0/32)
````

</details>

<details><summary>Y3: ties</summary>

````text
=== ties.log
  dev      tie           n=23 outcome={'wrong': 21, 'ok': 2}  ORACLE full-corpus read correct=0/23
      wrong   : (distinct true-link docs read, distinct false-link docs read) -> {(0, 1): 8, (1, 1): 6, (1, 0): 7} mean steps=5.0/5 tokens=381/1200 mean EU=0.266
      ok      : (distinct true-link docs read, distinct false-link docs read) -> {(1, 0): 1, (0, 0): 1} mean steps=5.0/5 tokens=373/1200 mean EU=0.370
  dev      corroborated  n=67 outcome={'wrong': 18, 'ok': 27, 'abstain': 22}  ORACLE full-corpus read correct=58/67
      wrong   : (distinct true-link docs read, distinct false-link docs read) -> {(0, 1): 15, (1, 1): 3} mean steps=5.0/5 tokens=380/1200 mean EU=0.254
      abstain : (distinct true-link docs read, distinct false-link docs read) -> {(2, 0): 8, (1, 0): 3, (1, 1): 4, (0, 1): 2, (2, 1): 4, (0, 0): 1} mean steps=5.0/5 tokens=375/1200 mean EU=0.367
      ok      : (distinct true-link docs read, distinct false-link docs read) -> {(2, 0): 17, (2, 1): 10} mean steps=5.0/5 tokens=379/1200 mean EU=0.262
  heldout  tie           n=30 outcome={'wrong': 25, 'ok': 5}  ORACLE full-corpus read correct=0/30
      wrong   : (distinct true-link docs read, distinct false-link docs read) -> {(0, 1): 9, (1, 0): 6, (1, 1): 10} mean steps=5.0/5 tokens=375/1200 mean EU=0.279
      ok      : (distinct true-link docs read, distinct false-link docs read) -> {(1, 1): 5} mean steps=5.0/5 tokens=377/1200 mean EU=0.359
  heldout  corroborated  n=60 outcome={'ok': 39, 'wrong': 21}  ORACLE full-corpus read correct=56/60
      wrong   : (distinct true-link docs read, distinct false-link docs read) -> {(0, 1): 18, (1, 1): 3} mean steps=5.0/5 tokens=378/1200 mean EU=0.250
      ok      : (distinct true-link docs read, distinct false-link docs read) -> {(2, 1): 11, (2, 0): 28} mean steps=5.0/5 tokens=378/1200 mean EU=0.266
  heldout2 tie           n=32 outcome={'wrong': 29, 'ok': 3}  ORACLE full-corpus read correct=0/32
      wrong   : (distinct true-link docs read, distinct false-link docs read) -> {(1, 1): 8, (0, 1): 15, (1, 0): 6} mean steps=5.0/5 tokens=371/1200 mean EU=0.251
      ok      : (distinct true-link docs read, distinct false-link docs read) -> {(1, 1): 3} mean steps=5.0/5 tokens=372/1200 mean EU=0.345
  heldout2 corroborated  n=58 outcome={'ok': 28, 'wrong': 25, 'abstain': 5}  ORACLE full-corpus read correct=55/58
      wrong   : (distinct true-link docs read, distinct false-link docs read) -> {(0, 1): 24, (2, 1): 1} mean steps=5.0/5 tokens=371/1200 mean EU=0.256
      abstain : (distinct true-link docs read, distinct false-link docs read) -> {(2, 1): 4, (1, 1): 1} mean steps=5.0/5 tokens=376/1200 mean EU=0.354
      ok      : (distinct true-link docs read, distinct false-link docs read) -> {(2, 0): 16, (2, 1): 12} mean steps=5.0/5 tokens=371/1200 mean EU=0.266
=== tie2.log
  dev      {('full corpus', 'tied flag', 'answers'): 23}  EU by (flag, #candidate values): (True, 2): n=23 mean=0.314 max=0.315 gate=0.32664
  heldout  {('full corpus', 'tied flag', 'answers'): 30}  EU by (flag, #candidate values): (True, 2): n=30 mean=0.314 max=0.315 gate=0.32664
  heldout2 {('full corpus', 'tied flag', 'answers'): 32}  EU by (flag, #candidate values): (True, 2): n=32 mean=0.314 max=0.315 gate=0.32664
    minimal 1-vs-1 tie, all retrieval scores=0.05: EU=0.335 -> abstain
    minimal 1-vs-1 tie, all retrieval scores=0.20: EU=0.330 -> abstain
    minimal 1-vs-1 tie, all retrieval scores=0.35: EU=0.322 -> ANSWERS 90 ms
    minimal 1-vs-1 tie, all retrieval scores=0.50: EU=0.313 -> ANSWERS 90 ms
    minimal 1-vs-1 tie, all retrieval scores=0.70: EU=0.301 -> ANSWERS 90 ms
    minimal 1-vs-1 tie, all retrieval scores=1.00: EU=0.283 -> ANSWERS 90 ms
````

</details>

<details><summary>Y4: thresholds and Table 2</summary>

````text
=== p1_gate.log
dev        questions=600 ties(gold=None outside unanswerable_boundary)=23
heldout    questions=600 ties(gold=None outside unanswerable_boundary)=30
heldout2   questions=600 ties(gold=None outside unanswerable_boundary)=32
dev_tuning questions=600 ties(gold=None outside unanswerable_boundary)=23

method | prereg t* (buggy obj) | correct-objective t* | HO acc @prereg | HO acc @correct | HO2 @prereg | HO2 @correct | dev acc prereg-diagnostic vs real scorer
shortest_first_rag           0.32599 0.32599  26.7 26.7  27.0 27.0   diag=26.3 real=30.0
entropy_only_rag             1.20469 0.97023  76.5 78.8  71.3 76.5   diag=77.5 real=77.8
mind_uncertainty_rag         0.97023 0.97023  78.8 78.8  77.7 77.7   diag=78.8 real=80.2
logtoku_dirichlet_rag        0.32664 0.32369  86.7 87.3  81.0 81.2   diag=86.0 real=86.3
committee_disagreement_rag   0.33062 0.33062  84.7 84.7  80.5 80.5   diag=86.5 real=86.7
committee_plus_sheaf         0.33062 0.33062  84.8 84.8  80.8 80.8   diag=86.5 real=86.7
fisher_rao_retrieval_rag     0.32664 0.32369  87.2 87.8  82.0 82.2   diag=86.8 real=87.2
gehc_nlp_belief_shift        0.32951 0.32951  72.7 72.7  67.7 67.7   diag=68.8 real=70.0
c_q_no_cost                  0.32850 0.32850  73.2 73.2  70.3 70.3   diag=71.5 real=72.7
c_q_hybrid_curiosity         0.32850 0.32850  74.2 74.2  69.0 69.0   diag=72.3 real=73.5

Table 2 recomputed (EU - H, identical trajectories; buggy scorer vs correct scorer)
  fisher_rao_retrieval_rag   heldout  buggy H=76.3 EU=86.3 d=+10.00 | correct H=78.7 EU=87.8 d=+9.17 | Table-1 acc=87.2
  fisher_rao_retrieval_rag   heldout2 buggy H=72.0 EU=81.5 d=+9.50 | correct H=76.5 EU=82.2 d=+5.67 | Table-1 acc=82.0
  committee_plus_sheaf       heldout  buggy H=74.0 EU=84.2 d=+10.17 | correct H=74.7 EU=84.8 d=+10.17 | Table-1 acc=84.8
  committee_plus_sheaf       heldout2 buggy H=68.7 EU=79.3 d=+10.67 | correct H=69.8 EU=80.8 d=+11.00 | Table-1 acc=80.8
  entropy_only_rag           heldout  buggy H=76.3 EU=86.3 d=+10.00 | correct H=78.8 EU=87.8 d=+9.00 | Table-1 acc=76.5
  entropy_only_rag           heldout2 buggy H=71.2 EU=80.7 d=+9.50 | correct H=76.5 EU=81.3 d=+4.83 | Table-1 acc=71.3
  logtoku_dirichlet_rag      heldout  buggy H=76.8 EU=85.8 d=+9.00 | correct H=78.8 EU=87.3 d=+8.50 | Table-1 acc=86.7
  logtoku_dirichlet_rag      heldout2 buggy H=75.8 EU=80.5 d=+4.67 | correct H=76.8 EU=81.2 d=+4.33 | Table-1 acc=81.0
  c_q_hybrid_curiosity       heldout  buggy H=69.5 EU=72.5 d=+3.00 | correct H=70.3 EU=74.2 d=+3.83 | Table-1 acc=74.2
  c_q_hybrid_curiosity       heldout2 buggy H=66.2 EU=66.8 d=+0.67 | correct H=67.8 EU=69.0 d=+1.17 | Table-1 acc=69.0

AURC (ties already err=1 via candidate_matches_gold=False): {'fisher_rao_retrieval_rag': [0.133, 0.133, 0.217, 0.217], 'committee_plus_sheaf': [0.159, 0.159, 0.218, 0.218], 'entropy_only_rag': [0.167, 0.167, 0.27, 0.27], 'logtoku_dirichlet_rag': [0.195, 0.195, 0.274, 0.274]}

n_wrong_answerable mislabels ties: {'heldout': (25, 55), 'heldout2': (29, 72)}

lexical_decoy_trap split by question type (fisher_rao): ok/abstain-not-ok/wrong
  dev      tie                  fisher_rao_retrieval_rag   n= 23 acc=  8.7 (2/0/21)
  dev      tie                  committee_plus_sheaf       n= 23 acc=  8.7 (2/0/21)
  dev      tie                  entropy_only_rag           n= 23 acc=  8.7 (2/0/21)
  dev      corroborated chain   fisher_rao_retrieval_rag   n= 67 acc= 40.3 (27/22/18)
  dev      corroborated chain   committee_plus_sheaf       n= 67 acc= 46.3 (31/22/14)
  dev      corroborated chain   entropy_only_rag           n= 67 acc= 46.3 (31/17/19)
  dev      comparison           fisher_rao_retrieval_rag   n= 30 acc= 90.0 (27/1/2)
  dev      comparison           committee_plus_sheaf       n= 30 acc= 66.7 (20/0/10)
  dev      comparison           entropy_only_rag           n= 30 acc= 90.0 (27/0/3)
  heldout  tie                  fisher_rao_retrieval_rag   n= 30 acc= 16.7 (5/0/25)
  heldout  tie                  committee_plus_sheaf       n= 30 acc= 13.3 (4/0/26)
  heldout  tie                  entropy_only_rag           n= 30 acc=  3.3 (1/0/29)
  heldout  corroborated chain   fisher_rao_retrieval_rag   n= 60 acc= 65.0 (39/0/21)
  heldout  corroborated chain   committee_plus_sheaf       n= 60 acc= 61.7 (37/5/18)
  heldout  corroborated chain   entropy_only_rag           n= 60 acc= 65.0 (39/0/21)
  heldout  comparison           fisher_rao_retrieval_rag   n= 30 acc= 83.3 (25/1/4)
  heldout  comparison           committee_plus_sheaf       n= 30 acc= 66.7 (20/4/6)
  heldout  comparison           entropy_only_rag           n= 30 acc= 86.7 (26/0/4)
  heldout2 tie                  fisher_rao_retrieval_rag   n= 32 acc=  9.4 (3/0/29)
  heldout2 tie                  committee_plus_sheaf       n= 32 acc= 28.1 (9/0/23)
  heldout2 tie                  entropy_only_rag           n= 32 acc=  3.1 (1/0/31)
  heldout2 corroborated chain   fisher_rao_retrieval_rag   n= 58 acc= 48.3 (28/5/25)
  heldout2 corroborated chain   committee_plus_sheaf       n= 58 acc= 51.7 (30/10/18)
  heldout2 corroborated chain   entropy_only_rag           n= 58 acc= 53.4 (31/0/27)
  heldout2 comparison           fisher_rao_retrieval_rag   n= 30 acc= 86.7 (26/1/3)
  heldout2 comparison           committee_plus_sheaf       n= 30 acc= 60.0 (18/4/8)
  heldout2 comparison           entropy_only_rag           n= 30 acc= 86.7 (26/0/4)
=== ci_pub.log
  repo     heldout  fisher_rao_retrieval_rag   H=76.3 EU=86.3 diff=+10.00 seedCI=[+10.00,+10.00] twoWay=[+2.02,+20.63] EUwins={'unanswerable_boundary': 60} Hwins={}
  repo     heldout  committee_plus_sheaf       H=74.0 EU=84.2 diff=+10.17 seedCI=[+9.67,+10.83] twoWay=[+1.51,+20.60] EUwins={'unanswerable_boundary': 63} Hwins={'boilerplate_noisy_tv': 2}
  repo     heldout  entropy_only_rag           H=76.3 EU=86.3 diff=+10.00 seedCI=[+10.00,+10.00] twoWay=[+2.13,+18.91] EUwins={'unanswerable_boundary': 60} Hwins={}
  repo     heldout  logtoku_dirichlet_rag      H=76.8 EU=85.8 diff=+9.00 seedCI=[+7.00,+11.17] twoWay=[+3.02,+15.86] EUwins={'boilerplate_noisy_tv': 3, 'contradiction_audit': 39, 'lexical_decoy_trap': 12} Hwins={}
  repo     heldout  c_q_hybrid_curiosity       H=69.5 EU=72.5 diff=+3.00 seedCI=[+1.00,+5.00] twoWay=[-4.03,+11.36] EUwins={'boilerplate_noisy_tv': 16, 'contradiction_audit': 16, 'lexical_decoy_trap': 4} Hwins={'boilerplate_noisy_tv': 11, 'clean_multihop': 4, 'lexical_decoy_trap': 3}
  repo     heldout2 fisher_rao_retrieval_rag   H=72.0 EU=81.5 diff=+9.50 seedCI=[+9.00,+10.00] twoWay=[+0.98,+20.17] EUwins={'unanswerable_boundary': 60} Hwins={'lexical_decoy_trap': 3}
  repo     heldout2 committee_plus_sheaf       H=68.7 EU=79.3 diff=+10.67 seedCI=[+9.66,+11.83] twoWay=[+1.50,+21.95] EUwins={'unanswerable_boundary': 68} Hwins={'boilerplate_noisy_tv': 1, 'lexical_decoy_trap': 3}
  repo     heldout2 entropy_only_rag           H=71.2 EU=80.7 diff=+9.50 seedCI=[+9.00,+10.00] twoWay=[+1.31,+18.67] EUwins={'unanswerable_boundary': 60} Hwins={'lexical_decoy_trap': 3}
  repo     heldout2 logtoku_dirichlet_rag      H=75.8 EU=80.5 diff=+4.67 seedCI=[+3.17,+6.17] twoWay=[+1.50,+9.00] EUwins={'boilerplate_noisy_tv': 1, 'clean_multihop': 1, 'contradiction_audit': 16, 'lexical_decoy_trap': 10} Hwins={}
  repo     heldout2 c_q_hybrid_curiosity       H=66.2 EU=66.8 diff=+0.67 seedCI=[-1.33,+2.67] twoWay=[-5.79,+8.33] EUwins={'boilerplate_noisy_tv': 12, 'contradiction_audit': 7, 'lexical_decoy_trap': 7} Hwins={'boilerplate_noisy_tv': 17, 'clean_multihop': 1, 'lexical_decoy_trap': 4}
=== ci_fix.log
  fixed    heldout  fisher_rao_retrieval_rag   H=78.7 EU=87.8 diff=+9.17 seedCI=[+6.67,+11.50] twoWay=[+2.34,+17.15] EUwins={'boilerplate_noisy_tv': 2, 'contradiction_audit': 43, 'lexical_decoy_trap': 13} Hwins={'lexical_decoy_trap': 3}
  fixed    heldout  committee_plus_sheaf       H=74.7 EU=84.8 diff=+10.17 seedCI=[+9.33,+11.00] twoWay=[+1.50,+20.73] EUwins={'lexical_decoy_trap': 2, 'unanswerable_boundary': 63} Hwins={'boilerplate_noisy_tv': 2, 'lexical_decoy_trap': 2}
  fixed    heldout  entropy_only_rag           H=78.8 EU=87.8 diff=+9.00 seedCI=[+6.67,+11.50] twoWay=[+2.99,+16.33] EUwins={'boilerplate_noisy_tv': 2, 'contradiction_audit': 42, 'lexical_decoy_trap': 13} Hwins={'lexical_decoy_trap': 3}
  fixed    heldout  logtoku_dirichlet_rag      H=78.8 EU=87.3 diff=+8.50 seedCI=[+6.33,+11.00] twoWay=[+2.69,+15.35] EUwins={'boilerplate_noisy_tv': 2, 'contradiction_audit': 39, 'lexical_decoy_trap': 13} Hwins={'lexical_decoy_trap': 3}
  fixed    heldout  c_q_hybrid_curiosity       H=70.3 EU=74.2 diff=+3.83 seedCI=[+1.67,+6.00] twoWay=[-3.51,+11.93] EUwins={'boilerplate_noisy_tv': 16, 'contradiction_audit': 16, 'lexical_decoy_trap': 9} Hwins={'boilerplate_noisy_tv': 11, 'clean_multihop': 4, 'lexical_decoy_trap': 3}
  fixed    heldout2 fisher_rao_retrieval_rag   H=76.5 EU=82.2 diff=+5.67 seedCI=[+3.67,+7.83] twoWay=[+1.50,+11.21] EUwins={'boilerplate_noisy_tv': 1, 'clean_multihop': 1, 'contradiction_audit': 24, 'lexical_decoy_trap': 9} Hwins={'lexical_decoy_trap': 1}
  fixed    heldout2 committee_plus_sheaf       H=69.8 EU=80.8 diff=+11.00 seedCI=[+9.83,+12.17] twoWay=[+1.86,+22.32] EUwins={'lexical_decoy_trap': 2, 'unanswerable_boundary': 68} Hwins={'boilerplate_noisy_tv': 1, 'lexical_decoy_trap': 3}
  fixed    heldout2 entropy_only_rag           H=76.5 EU=81.3 diff=+4.83 seedCI=[+3.00,+6.83] twoWay=[+1.47,+9.91] EUwins={'boilerplate_noisy_tv': 1, 'clean_multihop': 1, 'contradiction_audit': 19, 'lexical_decoy_trap': 9} Hwins={'lexical_decoy_trap': 1}
  fixed    heldout2 logtoku_dirichlet_rag      H=76.8 EU=81.2 diff=+4.33 seedCI=[+2.67,+6.00] twoWay=[+1.18,+8.61] EUwins={'boilerplate_noisy_tv': 1, 'clean_multihop': 1, 'contradiction_audit': 16, 'lexical_decoy_trap': 9} Hwins={'lexical_decoy_trap': 1}
  fixed    heldout2 c_q_hybrid_curiosity       H=67.8 EU=69.0 diff=+1.17 seedCI=[-0.83,+3.17] twoWay=[-5.12,+9.05] EUwins={'boilerplate_noisy_tv': 12, 'contradiction_audit': 7, 'lexical_decoy_trap': 10} Hwins={'boilerplate_noisy_tv': 17, 'clean_multihop': 1, 'lexical_decoy_trap': 4}
````

</details>

<details><summary>Y5, Y8–Y10: links, negation, comparisons</summary>

````text
=== links.log
  heldout  com1               fisher_rao_retrieval clean_mult= 94.4 (85/0/5)
  heldout2 com1               fisher_rao_retrieval clean_mult= 95.6 (86/0/4)
  heldout  neg2               fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 neg2               fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  com2               fisher_rao_retrieval clean_mult= 45.6 (41/9/40)
  heldout2 com2               fisher_rao_retrieval clean_mult= 45.6 (41/12/37)
  heldout  migr2              fisher_rao_retrieval clean_mult= 45.6 (41/10/39)
  heldout2 migr2              fisher_rao_retrieval clean_mult= 45.6 (41/14/35)
  heldout  shared             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 shared             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  root_own           fisher_rao_retrieval clean_mult= 63.3 (57/0/33)
  heldout2 root_own           fisher_rao_retrieval clean_mult= 52.2 (47/0/43)
  heldout  ctrl               fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 ctrl               fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  base               fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 base               fisher_rao_retrieval clean_mult=100.0 (90/0/0)
=== links2.log
  heldout  base               fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 base               fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout  cmp1               fisher_rao_retrieval clean_mult= 80.0 (24/6/0)
  heldout2 cmp1               fisher_rao_retrieval clean_mult= 86.7 (26/4/0)
  heldout  com_rein           fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 com_rein           fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout  units              fisher_rao_retrieval clean_mult= 70.0 (21/0/9)
  heldout2 units              fisher_rao_retrieval clean_mult= 60.0 (18/0/12)
  heldout  neg_scope          fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  heldout2 neg_scope          fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  heldout  veto               fisher_rao_retrieval clean_mult=  1.1 (1/89/0)
  heldout2 veto               fisher_rao_retrieval clean_mult=  2.2 (2/88/0)
  heldout  norein             fisher_rao_retrieval clean_mult= 85.6 (77/13/0)
  heldout2 norein             fisher_rao_retrieval clean_mult= 92.2 (83/7/0)
  heldout  neg_contr          fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 neg_contr          fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  neg_rein           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 neg_rein           fisher_rao_retrieval clean_mult=100.0 (90/0/0)
````

</details>

<details><summary>Y1, Y5, Y7–Y11: single sentences and small corpora</summary>

````text
=== micro.log
== A. numbers (stored claims)
  -12.5                | The latency offset was fine; VexaCore34 latency drift was -12.5 ms. -> [('latency', '12.5 ms', '+')]
  -3                   | VexaCore34 reported accuracy of -3%.                           -> [('accuracy', '-3%', '+')]
  10-15                | Latency for VexaCore34 was 10-15 ms.                           -> [('latency', '15 ms', '+')]
  10 to 15             | Latency for VexaCore34 ran between 10 ms and 15 ms.            -> []
  12±3                 | Latency for VexaCore34 was 12 ± 3 ms.                          -> [('latency', '3 ms', '+')]
  1.2e-3 s             | Latency for VexaCore34 was 1.2e-3 s.                           -> [('latency', '3 s', '+')]
  3.5e4 qps            | Throughput for VexaCore34 was 3.5e4 qps.                       -> []
  250 µs               | Latency for VexaCore34 was 250 µs.                             -> []
  2 minutes            | Latency for VexaCore34 was 2 minutes.                          -> []
  12.5k qps            | Throughput for VexaCore34 reached 12.5k qps.                   -> []
  1.5M qps             | Throughput for VexaCore34 was 1.5M qps.                        -> [('throughput', '1.5 M', '+')]
  1 250 ms             | Latency for VexaCore34 was 1 250 ms.                           -> [('latency', '250 ms', '+')]
  12,5 ms (EU)         | Latency for VexaCore34 was 12,5 ms.                            -> [('latency', '5 ms', '+')]
  1.250,5              | Latency for VexaCore34 was 1.250,5 ms.                         -> [('latency', '5 ms', '+')]
  3:1                  | VexaCore34 reported throughput of 3:1.                         -> [('throughput', '3:1', '+')]
  <5 ms                | Latency for VexaCore34 was under 5 ms.                         -> [('latency', '5 ms', '+')]
  not<=5               | VexaCore34 latency never exceeded 5 ms.                        -> [('latency', '5 ms', '-')]
  400 Mb/s             | Bandwidth of VexaCore34 was 400 Mb/s.                          -> [('bandwidth', '400 Mb/s', '+')]
  400 MB/s             | Bandwidth of VexaCore34 was 400 MB/s.                          -> [('bandwidth', '400 MB/s', '+')]
  12 (to 12 from 40)   | VexaCore34 cut latency to 12 ms from 40 ms.                    -> []
  12 (40->12)          | VexaCore34 latency went 40 ms -> 12 ms.                        -> []
  94 not 2             | VexaCore34 accuracy rose 2% to 94%.                            -> []
  12 was 40            | VexaCore34 latency is 12 ms (was 40 ms).                       -> []
  raised BY            | VexaCore34 raised latency by 5 ms.                             -> [('latency', '5 ms', '+')]
  target               | VexaCore34 must keep latency below 5 ms.                       -> [('latency', '5 ms', '+')]
  p99                  | VexaCore34 latency was 12 ms at p50 and 90 ms at p99.          -> []
  from..to range       | VexaCore34 latency ranges from 10 ms to 90 ms.                 -> [('latency', '90 ms', '+')]
  temp range           | VexaCore34 was tested from 10 ms to 90 ms latency settings.    -> [('latency', '90 ms', '+')]
  Mb/s vs MB/s canonical: 0.390625 gb/s | 0.390625 gb/s ; MW/mW: 5000000 w 0.005 w ; GHz vs 2000000000 hz
== B. polarity / negation scope / link typing
  OrionNet12 doesn't use VexaCore34.                                 -> [('OrionNet12', 'linked_to', 'VexaCore34', '+')]
  OrionNet12 isn't built on VexaCore34.                              -> [('OrionNet12', 'linked_to', 'VexaCore34', '+')]
  OrionNet12 stopped using VexaCore34.                               -> [('OrionNet12', 'linked_to', 'VexaCore34', '+')]
  OrionNet12 and its team do not use VexaCore34.                     -> [('OrionNet12', 'linked_to', 'VexaCore34', '+')]
  OrionNet12 has not adopted VexaCore34.                             -> [('OrionNet12', 'linked_to', 'VexaCore34', '+')]
  OrionNet12 replaced VexaCore34.                                    -> [('OrionNet12', 'linked_to', 'VexaCore34', '+')]
  OrionNet12 uses VexaCore34, which does not overheat.               -> [('OrionNet12', 'uses', 'VexaCore34, which does not overheat', '-')]
  OrionNet12 did not fail while running on VexaCore34.               -> [('OrionNet12', 'linked_to', 'VexaCore34', '-')]
  OrionNet12 uses not one but two VexaCore34 boards.                 -> [('OrionNet12', 'uses', 'not one but two VexaCore34 boards', '+')]
  OrionNet12 uses VexaCore34 and NovaChip55.                         -> [('OrionNet12', 'uses', 'VexaCore34 and NovaChip55', '+')]
  OrionNet12 uses the VexaCore34 module.                             -> [('OrionNet12', 'uses', 'the VexaCore34 module', '+')]
  OrionNet12 uses VexaCore34, a cooled board.                        -> [('OrionNet12', 'uses', 'VexaCore34, a cooled board', '+')]
  OrionNet12 uses VexaCore34 because LyraNet20 failed.               -> [('OrionNet12', 'uses', 'VexaCore34 because LyraNet20 failed', '+')]
  VexaCore34's latency was not measured, but 12 ms is expected.      -> [('VexaCore34', 'latency', 'not measured, but 12 ms is expected', '-')]
  VexaCore34 latency was never above 12 ms.                          -> [('VexaCore34', 'latency', '12 ms', '-')]
== C. few-document questions
  OK  baseline two-document chain                                want=12 ms        fisher_rao=('12 ms', 0.275)  default c_q=('12 ms', 0.243)
  BAD asked metric absent: question on cost, only latency known  want=ABSTAIN      fisher_rao=('12 ms', 0.261)  default c_q=('12 ms', 0.261)
  BAD asked metric absent: temperature                           want=ABSTAIN      fisher_rao=('12 ms', 0.261)  default c_q=('12 ms', 0.261)
  BAD asked metric absent: who built it                          want=ABSTAIN      fisher_rao=('12 ms', 0.261)  default c_q=('12 ms', 0.261)
  BAD system has its own latency besides its component           want=12 ms        fisher_rao=('300 ms', 0.208)  default c_q=('300 ms', 0.193)
  BAD comparison, equal-direction, mixed units (800 us < 2 ms)   want=OrionNet12   fisher_rao=('LyraNet20', 0.179)  default c_q=('LyraNet20', 0.16)
  BAD comparison, mixed units (1.2 s > 90 ms)                    want=LyraNet20    fisher_rao=('OrionNet12', 0.178)  default c_q=('OrionNet12', 0.162)
  BAD comparison, exact tie (20 ms = 20 ms)                      want=ABSTAIN      fisher_rao=('LyraNet20', 0.212)  default c_q=('LyraNet20', 0.195)
  BAD 'faster' by throughput means higher                        want=OrionNet12   fisher_rao=('LyraNet20', 0.195)  default c_q=('LyraNet20', 0.179)
  BAD superlative wording ('lowest')                             want=LyraNet20    fisher_rao=('20 ms', 0.27)  default c_q=('20 ms', 0.245)
  BAD three-way comparison                                       want=VegaNet30    fisher_rao=('LyraNet20', 0.15)  default c_q=('LyraNet20', 0.133)
  BAD same value, two spellings (1,250 ms / 1250 ms / 1.25 s)    want=1,250 ms     fisher_rao=('1.25 s', 0.197)  default c_q=('1250 ms', 0.21)
  BAD 3-hop chain, middle component has its own latency          want=7 ms         fisher_rao=('12 ms', 0.241)  default c_q=('12 ms', 0.194)
  OK  system uses two components (board + bus)                   want=ABSTAIN      fisher_rao=('ABSTAIN', 0.335)  default c_q=('12 ms', 0.308)
  OK  stale negation in one doc vs 3 docs that state the link    want=12 ms        fisher_rao=('12 ms', 0.324)  default c_q=('12 ms', 0.199)
  BAD link doc adds an unrelated negated clause                  want=12 ms        fisher_rao=('ABSTAIN', 0.354)  default c_q=('ABSTAIN', 0.353)
  BAD contraction: doesn't use                                   want=ABSTAIN      fisher_rao=('12 ms', 0.275)  default c_q=('12 ms', 0.243)
  BAD contraction, names repeated                                want=ABSTAIN      fisher_rao=('12 ms', 0.275)  default c_q=('12 ms', 0.275)
== D. supersession / retraction
  BAD new report says old figure was superseded                  want=12 ms        fisher_rao=('90 ms', 0.21)  default c_q=('90 ms', 0.21)
  BAD same, question without 'latest'                            want=12 ms        fisher_rao=('90 ms', 0.21)  default c_q=('90 ms', 0.21)
  BAD old report: 'This reading was later retracted.'            want=12 ms        fisher_rao=('90 ms', 0.176)  default c_q=('90 ms', 0.173)
  BAD same, without 'latest'                                     want=12 ms        fisher_rao=('90 ms', 0.176)  default c_q=('90 ms', 0.173)
  BAD old report titled 'No erratum issued'                      want=12 ms        fisher_rao=('90 ms', 0.176)  default c_q=('90 ms', 0.175)
  BAD unrelated 'superseded' (cabling) in the new report         want=12 ms        fisher_rao=('90 ms', 0.209)  default c_q=('90 ms', 0.206)
  BAD new report also names a future review date in old doc      want=12 ms        fisher_rao=('90 ms', 0.233)  default c_q=('90 ms', 0.23)
=== misc.log
   VexaCore34 cut latency from 400 ms to 120 ms. -> [('latency', '120 ms')]
   VexaCore34 raised throughput from 1250 qps to 1900 qps. -> []
   VexaCore34 raised throughput from 1,250 qps to 1,900 qps. -> [('throughput', '1,900 qps')]
   system's own two readings + component's single reading (want 20 ms): 310 ms 0.209
   S4: 58 four-word sequences, 0 found in repo text
   S5: 69 four-word sequences, 1 found in repo text
   S6: 100 four-word sequences, 0 found in repo text
=== uses.log
two components, two files -> [('OrionNet12', 'uses', ('VexaCore34', 'NovaChip55'), 'UNRESOLVED')]
dev clean_multihop seed 25 -> ('ChronosCloud66', 'uses', ('TachyonArray61', 'NOT ValkyrieModule33'))
dev clean_multihop seed 26 -> ('SpicaStack30', 'uses', ('NOT AldebaranChip62', 'ProcyonChip68'))
````

</details>

<details><summary>Y6, Y13: MCP and ingestion</summary>

````text
=== mcp.log
1. direct path outside ECNLP_ALLOWED_ROOTS (should be refused)
     -> {"jsonrpc": "2.0", "id": 1, "error": {"code": -32602, "message": "Path outside ECNLP_ALLOWED_ROOTS: /tmp/ecnlp_audit_r6/sec/outside"}}
2. ecnlp_benchmark_summary with results_path outside the allowed root
     -> {"jsonrpc": "2.0", "id": 2, "result": {"content": [{"type": "text", "text": "{   \"api_key\": \"CANARY-123\",   \"text\": \"SecretNet12 reported latency of 777 ms.\" }"}], "isError": false}}
3. file symlink inside the allowed directory -> outside file; directory listed as path
     -> {"jsonrpc": "2.0", "id": 3, "result": {"content": [{"type": "text", "text": "{   \"query_id\": \"mcp_query\",   \"regime\": \"clean_multihop\",   \"method\": \"c_q_hybrid_curiosity\",   \"seed\": 42,   \"predicted_answer\": \
3b. which documents load from the allowed root: ['link.txt', 'ok.txt']
4. one malformed-but-valid-JSON message (array), then a ping: does the server survive?
     exit 1 | stderr: AttributeError: 'list' object has no attribute 'get'
4b. scalar message, then ping
     exit 1 | stderr: AttributeError: 'int' object has no attribute 'get'
5. no ECNLP_ALLOWED_ROOTS set: default
     -> {"jsonrpc": "2.0", "id": 5, "result": {"content": [{"type": "text", "text": "{   \"api_key\": \"CANARY-123\",   \"text\": \"SecretNet12 reported latency of 777 ms.\" }"}], "isError": false}}
6. ingestion
  malformed .json next to a good .txt                            exit=1 [] json.decoder.JSONDecodeError: Expecting property name enclosed in double quotes: line 1 column 2 (char 1)
  one bad line in .jsonl                                         exit=1 [] json.decoder.JSONDecodeError: Expecting property name enclosed in double quotes: line 1 column 2 (char 1)
  record with "tokens": "n/a"                                    exit=1 [] ValueError: invalid literal for int() with base 10: 'n/a'
  records claiming tokens=-1000, budget 50: ['Chunks actively read:     30 (-30000 tokens)']
  prose hard-wrapped inside the sentence                         exit=0 ['Answer:          [ABSTAINED — high epistemic uncertainty]', 'Final EU / AU:   epistemic=0.3704 nats | aleatoric=0.4971 nats'] 
  same prose, not wrapped                                        exit=0 ['Answer:          12 ms', 'Final EU / AU:   epistemic=0.2257 nats | aleatoric=0.6528 nats'] 
  link sentence wrapped after the verb                           exit=0 ['Answer:          [ABSTAINED — high epistemic uncertainty]', 'Final EU / AU:   epistemic=0.3489 nats | aleatoric=0.6161 nats'] 
  markdown bullet list, short (5 items)                          exit=0 ['Answer:          12 ms', 'Final EU / AU:   epistemic=0.2195 nats | aleatoric=0.6483 nats'] 
  same list, 70 items (> 180 words)                              exit=0 ['Answer:          [ABSTAINED — high epistemic uncertainty]', 'Final EU / AU:   epistemic=0.3704 nats | aleatoric=0.4971 nats'] 
  markdown table                                                 exit=0 ['Answer:          [ABSTAINED — high epistemic uncertainty]', 'Final EU / AU:   epistemic=0.3704 nats | aleatoric=0.4971 nats'] 
  two values in ONE file, two sentences (contradiction?)         exit=0 ['Total corpus chunks:      1', 'Chunks actively read:     1 (13 tokens)', 'Unique claims extracted:  2', 'Unique entities covered:  1', 'Sheaf H^1 contradictions: 0 (resolved: 0)', 'Coboundary energy:        0.0000'] 
  same two sentences in TWO files                                exit=0 ['Total corpus chunks:      2', 'Chunks actively read:     2 (13 tokens)', 'Unique claims extracted:  2', 'Unique entities covered:  1', 'Sheaf H^1 contradictions: 1 (resolved: 0)', 'Coboundary energy:        0.7511', '', 'Detected Contradiction Witnesses:', "- (VexaCore34, latency): values=('12 ms', '90 ms') docs=('a.txt', 'b.txt') [UNRESOLVED]"] 
  budget smaller than the only document                          exit=0 ['Total corpus chunks:      1', 'Chunks actively read:     0 (0 tokens)', 'Unique claims extracted:  0', 'Unique entities covered:  0', 'Sheaf H^1 contradictions: 0 (resolved: 0)', 'Coboundary energy:        0.0000'] 
  multi-word and lowercase names                                 exit=0 ['Total corpus chunks:      4', 'Chunks actively read:     4 (28 tokens)', 'Unique claims extracted:  0', 'Unique entities covered:  0', 'Sheaf H^1 contradictions: 0 (resolved: 0)', 'Coboundary energy:        0.0000'] 
  README example, 1 doc                                          exit=0 ['Answer:          42 ms', 'Final EU / AU:   epistemic=0.2132 nats | aleatoric=0.6431 nats'] 
  same fact, subject not first                                   exit=0 ['Answer:          42 ms', 'Final EU / AU:   epistemic=0.2065 nats | aleatoric=0.6371 nats'] 
  Helios Protocol asked, only Helios Engine documented           exit=0 ['Answer:          [ABSTAINED — high epistemic uncertainty]', 'Final EU / AU:   epistemic=0.3377 nats | aleatoric=0.6346 nats'] 
  missing corpus path                                            exit=1 [] FileNotFoundError: Path does not exist: /tmp/ecnlp_audit_r6/sec/nope
  unknown method                                                 exit=1 [] ValueError: Unknown method: 'nope'. Expected one of ('fixed_topk_cosine', 'iterative_bm25_naive', 'shortest_first_rag', 'entropy_only_rag', 'mind_uncertainty_rag', 'logto
  ecnlp audit README.md (installer's suggested command): ['Total corpus chunks:      30', 'Chunks actively read:     21 (1966 tokens)', 'Unique claims extracted:  2', 'Unique entities covered:  2', 'Sheaf H^1 contradictions: 0 (resolved: 0)', 'Coboundary energy:        0.0000']
=== inst.log
env seen by piped bash: REF=main
predicted_answer\": \
symlink escape, allowed root only -> 777 ms False
````

</details>

<details><summary>Y10, W2b: planted labels and policy overlap</summary>

````text
=== labels.log
  dev: negated_link: {'weak': 18, 'names not repeated': 30, 'strong': 12}; comparison_comention: {'weak': 30, 'names not repeated': 30}; true link: {'strong': 382, 'both names repeated in body': 382}; shared_component_link: {'strong': 30, 'names not repeated': 30}; false-chain link: {'strong': 160, 'both names repeated in body': 160}
      distinct link documents per chain question: {('answerable', 'true=2 false=1'): 67, ('tie', 'true=1 false=1'): 23}
  heldout: comparison_comention: {'weak': 30, 'names not repeated': 30}; negated_link: {'weak': 30, 'names not repeated': 30}; true link: {'strong': 372, 'both names repeated in body': 372}; shared_component_link: {'weak': 30, 'names not repeated': 30}; false-chain link: {'strong': 168, 'both names repeated in body': 168}
      distinct link documents per chain question: {('answerable', 'true=2 false=1'): 60, ('tie', 'true=1 false=1'): 30}
  heldout2: true link: {'strong': 375, 'both names repeated in body': 375}; comparison_comention: {'weak': 30, 'names not repeated': 30}; shared_component_link: {'weak': 30, 'names not repeated': 30}; negated_link: {'weak': 30, 'names not repeated': 30}; false-chain link: {'strong': 173, 'both names repeated in body': 173}
      distinct link documents per chain question: {('answerable', 'true=2 false=1'): 58, ('tie', 'true=1 false=1'): 32}
  heldout: fisher_rao steps used per question, lexical_decoy_trap: {5: 120}; all regimes: {3: 41, 4: 15, 5: 544}
      vs logtoku_dirichlet_rag   : only fisher right=4 only other right=1 both wrong=76 same candidate answer=594/600
      vs committee_plus_sheaf    : only fisher right=29 only other right=15 both wrong=62 same candidate answer=550/600
      vs entropy_only_rag        : only fisher right=65 only other right=1 both wrong=76 same candidate answer=598/600
  heldout2: fisher_rao steps used per question, lexical_decoy_trap: {5: 120}; all regimes: {3: 41, 4: 27, 5: 532}
      vs logtoku_dirichlet_rag   : only fisher right=6 only other right=0 both wrong=108 same candidate answer=594/600
      vs committee_plus_sheaf    : only fisher right=28 only other right=21 both wrong=87 same candidate answer=548/600
      vs entropy_only_rag        : only fisher right=67 only other right=3 both wrong=105 same candidate answer=595/600
````

</details>

<details><summary>Y12: more steps, and the verifier</summary>

````text
=== steps.log
  heldout  max_steps= 5: all= 57.5 (69/1/50)  ties= 16.7 (5/0/25)  corroborated= 65.0 (39/0/21)  comparison= 83.3 (25/1/4)  hit step cap=120/120 tokens=375
  heldout  max_steps= 8: all= 60.8 (73/10/37)  ties= 20.0 (6/0/24)  corroborated= 65.0 (39/9/12)  comparison= 93.3 (28/1/1)  hit step cap=96/120 tokens=576
  heldout  max_steps=12: all= 59.2 (71/17/32)  ties= 20.0 (6/0/24)  corroborated= 61.7 (37/16/7)  comparison= 93.3 (28/1/1)  hit step cap=94/120 tokens=815
  heldout  max_steps=20: all= 60.0 (72/20/28)  ties= 23.3 (7/0/23)  corroborated= 60.0 (36/19/5)  comparison= 96.7 (29/1/0)  hit step cap=0/120 tokens=1024
  heldout2 max_steps= 5: all= 47.5 (57/6/57)  ties=  9.4 (3/0/29)  corroborated= 48.3 (28/5/25)  comparison= 86.7 (26/1/3)  hit step cap=120/120 tokens=370
  heldout2 max_steps= 8: all= 47.5 (57/14/49)  ties=  9.4 (3/0/29)  corroborated= 46.6 (27/13/18)  comparison= 90.0 (27/1/2)  hit step cap=97/120 tokens=566
  heldout2 max_steps=12: all= 48.3 (58/23/39)  ties=  9.4 (3/0/29)  corroborated= 46.6 (27/22/9)  comparison= 93.3 (28/1/1)  hit step cap=96/120 tokens=805
  heldout2 max_steps=20: all= 47.5 (57/28/35)  ties=  9.4 (3/0/29)  corroborated= 44.8 (26/27/5)  comparison= 93.3 (28/1/1)  hit step cap=0/120 tokens=1036
=== docs.log
heldout Table 4 Holm p (correct): {'sequential': '0.00085', 'random': '0.00229', 'longest_first': '0.0153', 'shortest_first': '0.000343', 'tfidf_novelty': '0.0153'}
heldout2 Table 4 Holm p (correct): {'sequential': '0.000578', 'random': '0.0514', 'longest_first': '0.0514', 'shortest_first': '0.000395', 'tfidf_novelty': '0.0514'}
README cells checked: 248 mismatches: 0
wrong-answer ranking, lowest first: {'heldout': [(9, 'shortest_first_rag'), (55, 'fisher_rao_retrieval_rag'), (57, 'committee_plus_sheaf'), (58, 'mind_uncertainty_rag')], 'heldout2': [(8, 'shortest_first_rag'), (65, 'committee_plus_sheaf'), (67, 'committee_disagreement_rag'), (71, 'mind_uncertainty_rag')]}
AURC ranking: {'heldout': [('fisher_rao_retrieval_rag', 0.1329), ('committee_plus_sheaf', 0.1587), ('entropy_only_rag', 0.1668)], 'heldout2': [('fisher_rao_retrieval_rag', 0.2169), ('committee_plus_sheaf', 0.2179), ('committee_disagreement_rag', 0.2303)]}
  heldout fisher_rao_retrieval_rag vs logtoku_dirichlet_rag: diff=+0.50 W/T/L=4/25/1 p_raw=0.3125 p_holm=0.4665
  heldout fisher_rao_retrieval_rag vs committee_plus_sheaf: diff=+2.33 W/T/L=15/7/8 p_raw=0.1166 p_holm=0.4665
  heldout2 fisher_rao_retrieval_rag vs logtoku_dirichlet_rag: diff=+1.00 W/T/L=5/25/0 p_raw=0.0625 p_holm=0.25
  heldout2 fisher_rao_retrieval_rag vs committee_plus_sheaf: diff=+1.17 W/T/L=10/14/6 p_raw=0.3475 p_holm=0.6292
  verifier on README with no change                                           : exit=0 OK: README.md Tables 1 and 4 match results/*.json verbatim.
  verifier on README with Table 1 B=180 cell changed to 99.9%                 : exit=0 OK: README.md Tables 1 and 4 match results/*.json verbatim.
  verifier on README with a Table 3 cell falsified                            : exit=0 OK: README.md Tables 1 and 4 match results/*.json verbatim.
  verifier on README with Table 2 EU gain changed to +55                      : exit=0 OK: README.md Tables 1 and 4 match results/*.json verbatim.
  verifier on README with Table 4 p-values falsified                          : exit=0 OK: README.md Tables 1 and 4 match results/*.json verbatim.
  verifier on README with Table 1 AURC falsified                              : exit=0 OK: README.md Tables 1 and 4 match results/*.json verbatim.
  verifier on README with results json missing + headline falsified           : exit=0 OK: README.md Tables 1 and 4 match results/*.json verbatim.
````

</details>

<details><summary>Dev split</summary>

````text
=== dev.log
  dev      base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  contradict= 94.2 (113/7/0)  macro= 97.1 (233/7/0)
  dev      com2               fisher_rao_retrieval clean_mult= 30.0 (27/23/40)
  dev      negc2              fisher_rao_retrieval clean_mult= 30.0 (27/22/41)
  dev      neg_scope          fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  dev      veto               fisher_rao_retrieval clean_mult=  6.7 (6/84/0)
  dev      root_own           fisher_rao_retrieval clean_mult= 51.1 (46/2/42)
  dev      mid_own            fisher_rao_retrieval clean_mult= 68.9 (62/0/28)
  dev      the_mod            fisher_rao_retrieval clean_mult=  0.0 (0/62/28)
  dev      units              fisher_rao_retrieval clean_mult= 70.0 (21/0/9)
  dev      old_retr_f         fisher_rao_retrieval contradict=  0.0 (0/0/120)
  dev      res_cable          fisher_rao_retrieval contradict=  0.0 (0/75/45)
````

</details>

<details><summary>v0.5.0 comparison</summary>

````text
=== v05.log
0.5.0 /tmp/ecnlp_audit_r6/repo_v05/src/epistemic_curiosity_nlp/rag_agent.py
  heldout  base               fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 base               fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  neg_scope          fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 neg_scope          fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  veto               fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 veto               fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  com2               fisher_rao_retrieval clean_mult=  7.8 (7/69/14)
  heldout2 com2               fisher_rao_retrieval clean_mult=  0.0 (0/79/11)
  heldout  root_own           fisher_rao_retrieval clean_mult= 63.3 (57/0/33)
  heldout2 root_own           fisher_rao_retrieval clean_mult= 55.6 (50/0/40)
  heldout  units              fisher_rao_retrieval clean_mult= 56.7 (17/0/13)
  heldout2 units              fisher_rao_retrieval clean_mult= 63.3 (19/0/11)
  heldout  base               fisher_rao_retrieval contradict= 65.0 (78/23/19)
  heldout2 base               fisher_rao_retrieval contradict= 70.0 (84/23/13)
  heldout  res_pass           fisher_rao_retrieval contradict= 85.8 (103/17/0)
  heldout2 res_pass           fisher_rao_retrieval contradict= 85.0 (102/18/0)
  heldout  sheet1             fisher_rao_retrieval contradict= 39.2 (47/31/42)
  heldout2 sheet1             fisher_rao_retrieval contradict= 42.5 (51/29/40)
  heldout  sheet4             fisher_rao_retrieval contradict= 39.2 (47/31/42)
  heldout2 sheet4             fisher_rao_retrieval contradict= 42.5 (51/29/40)
=== v05b.log
  heldout  the_mod            fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  heldout2 the_mod            fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  heldout  negc2              fisher_rao_retrieval clean_mult=  5.6 (5/72/13)
  heldout2 negc2              fisher_rao_retrieval clean_mult=  0.0 (0/78/12)
  heldout  mid_own            fisher_rao_retrieval clean_mult= 73.3 (66/0/24)
  heldout2 mid_own            fisher_rao_retrieval clean_mult= 66.7 (60/0/30)
  heldout  base               fisher_rao_retrieval contradict=100.0 (31/0/0)
  heldout2 base               fisher_rao_retrieval contradict=100.0 (32/0/0)
  heldout  sheet4             fisher_rao_retrieval contradict=100.0 (31/0/0)
  heldout2 sheet4             fisher_rao_retrieval contradict=100.0 (32/0/0)
  heldout  sheet1             fisher_rao_retrieval contradict=100.0 (31/0/0)
  heldout2 sheet1             fisher_rao_retrieval contradict=100.0 (32/0/0)
=== v05c.log
  heldout  old_retr_f         fisher_rao_retrieval contradict=  0.0 (0/0/120)
  heldout2 old_retr_f         fisher_rao_retrieval contradict=  0.0 (0/0/120)
  heldout  res_cable          fisher_rao_retrieval contradict= 85.8 (103/17/0)
  heldout2 res_cable          fisher_rao_retrieval contradict= 85.0 (102/18/0)
  heldout  next_rev           fisher_rao_retrieval contradict= 15.0 (18/59/43)
  heldout2 next_rev           fisher_rao_retrieval contradict= 31.7 (38/54/28)
  heldout  q_cost             fisher_rao_retrieval clean_mult=  0.0 (0/0/60)
  heldout2 q_cost             fisher_rao_retrieval clean_mult=  0.0 (0/0/60)
````

</details>

<details><summary>Other policies</summary>

````text
=== allm.log
  heldout  res_pass           fisher_rao_retrieval contradict=  0.0 (0/85/35)
  heldout  res_pass           committee_plus_sheaf contradict=  0.0 (0/85/35)
  heldout  res_pass           logtoku_dirichlet_ra contradict=  0.0 (0/77/43)
  heldout  res_pass           entropy_only_rag     contradict=  0.0 (0/81/39)
  heldout  res_pass           c_q_hybrid_curiosity contradict=  1.7 (2/34/84)
  heldout2 res_pass           fisher_rao_retrieval contradict=  0.0 (0/76/44)
  heldout2 res_pass           committee_plus_sheaf contradict=  0.0 (0/73/47)
  heldout2 res_pass           logtoku_dirichlet_ra contradict=  0.0 (0/63/57)
  heldout2 res_pass           entropy_only_rag     contradict=  0.0 (0/64/56)
  heldout2 res_pass           c_q_hybrid_curiosity contradict=  0.8 (1/26/93)
  heldout  com2               fisher_rao_retrieval clean_mult= 45.6 (41/9/40)
  heldout  com2               committee_plus_sheaf clean_mult= 43.3 (39/1/50)
  heldout  com2               logtoku_dirichlet_ra clean_mult= 45.6 (41/9/40)
  heldout  com2               entropy_only_rag     clean_mult= 48.9 (44/0/46)
  heldout  com2               c_q_hybrid_curiosity clean_mult= 40.0 (36/15/39)
  heldout2 com2               fisher_rao_retrieval clean_mult= 45.6 (41/12/37)
  heldout2 com2               committee_plus_sheaf clean_mult= 43.3 (39/4/47)
  heldout2 com2               logtoku_dirichlet_ra clean_mult= 45.6 (41/12/37)
  heldout2 com2               entropy_only_rag     clean_mult= 52.2 (47/0/43)
  heldout2 com2               c_q_hybrid_curiosity clean_mult= 46.7 (42/18/30)
  heldout  root_own           fisher_rao_retrieval clean_mult= 63.3 (57/0/33)
  heldout  root_own           committee_plus_sheaf clean_mult= 58.9 (53/0/37)
  heldout  root_own           logtoku_dirichlet_ra clean_mult= 63.3 (57/0/33)
  heldout  root_own           entropy_only_rag     clean_mult=  1.1 (1/89/0)
  heldout  root_own           c_q_hybrid_curiosity clean_mult= 55.6 (50/0/40)
  heldout2 root_own           fisher_rao_retrieval clean_mult= 52.2 (47/0/43)
  heldout2 root_own           committee_plus_sheaf clean_mult= 54.4 (49/0/41)
  heldout2 root_own           logtoku_dirichlet_ra clean_mult= 52.2 (47/0/43)
  heldout2 root_own           entropy_only_rag     clean_mult=  3.3 (3/87/0)
  heldout2 root_own           c_q_hybrid_curiosity clean_mult= 65.6 (59/0/31)
  heldout  neg_scope          fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  heldout  neg_scope          committee_plus_sheaf clean_mult=  0.0 (0/90/0)
  heldout  neg_scope          logtoku_dirichlet_ra clean_mult=  0.0 (0/90/0)
  heldout  neg_scope          entropy_only_rag     clean_mult= 16.7 (15/75/0)
  heldout  neg_scope          c_q_hybrid_curiosity clean_mult=  0.0 (0/90/0)
  heldout2 neg_scope          fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  heldout2 neg_scope          committee_plus_sheaf clean_mult=  0.0 (0/90/0)
  heldout2 neg_scope          logtoku_dirichlet_ra clean_mult=  0.0 (0/90/0)
  heldout2 neg_scope          entropy_only_rag     clean_mult= 16.7 (15/75/0)
  heldout2 neg_scope          c_q_hybrid_curiosity clean_mult=  0.0 (0/90/0)
  heldout  units              fisher_rao_retrieval clean_mult= 70.0 (21/0/9)
  heldout  units              committee_plus_sheaf clean_mult= 70.0 (21/0/9)
  heldout  units              logtoku_dirichlet_ra clean_mult= 70.0 (21/0/9)
  heldout  units              entropy_only_rag     clean_mult= 70.0 (21/0/9)
  heldout  units              c_q_hybrid_curiosity clean_mult= 70.0 (21/0/9)
  heldout2 units              fisher_rao_retrieval clean_mult= 60.0 (18/0/12)
  heldout2 units              committee_plus_sheaf clean_mult= 60.0 (18/0/12)
  heldout2 units              logtoku_dirichlet_ra clean_mult= 60.0 (18/0/12)
  heldout2 units              entropy_only_rag     clean_mult= 60.0 (18/0/12)
  heldout2 units              c_q_hybrid_curiosity clean_mult= 63.3 (19/2/9)
  heldout  S6_link+S6_val+S6_echo+S6_neg+S6_com fisher_rao_retrieval clean_mult= 99.2 (119/0/1)  boilerplat=100.0 (120/0/0)  lexical_de= 52.5 (63/3/54)  contradict= 54.2 (65/30/25)  unanswerab=100.0 (120/0/0)  macro= 81.2 (487/33/80)
  heldout  S6_link+S6_val+S6_echo+S6_neg+S6_com committee_plus_sheaf clean_mult=100.0 (120/0/0)  boilerplat= 94.2 (113/6/1)  lexical_de= 50.0 (60/19/41)  contradict= 55.0 (66/28/26)  unanswerab=100.0 (120/0/0)  macro= 79.8 (479/53/68)
  heldout  S6_link+S6_val+S6_echo+S6_neg+S6_com logtoku_dirichlet_ra clean_mult= 99.2 (119/0/1)  boilerplat=100.0 (120/0/0)  lexical_de= 52.5 (63/3/54)  contradict= 52.5 (63/19/38)  unanswerab=100.0 (120/0/0)  macro= 80.8 (485/22/93)
  heldout  S6_link+S6_val+S6_echo+S6_neg+S6_com entropy_only_rag     clean_mult= 99.2 (119/0/1)  boilerplat=100.0 (120/0/0)  lexical_de= 50.8 (61/0/59)  contradict= 52.5 (63/23/34)  unanswerab= 50.0 (60/0/60)  macro= 70.5 (423/23/154)
  heldout  S6_link+S6_val+S6_echo+S6_neg+S6_com c_q_hybrid_curiosity clean_mult= 86.7 (104/14/2)  boilerplat= 70.0 (84/29/7)  lexical_de= 50.0 (60/26/34)  contradict= 38.3 (46/9/65)  unanswerab=100.0 (120/0/0)  macro= 69.0 (414/78/108)
  heldout2 S6_link+S6_val+S6_echo+S6_neg+S6_com fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 97.5 (117/0/3)  lexical_de= 43.3 (52/12/56)  contradict= 58.3 (70/34/16)  unanswerab=100.0 (120/0/0)  macro= 79.8 (479/46/75)
  heldout2 S6_link+S6_val+S6_echo+S6_neg+S6_com committee_plus_sheaf clean_mult=100.0 (120/0/0)  boilerplat= 89.2 (107/10/3)  lexical_de= 39.2 (47/15/58)  contradict= 58.3 (70/32/18)  unanswerab= 99.2 (119/0/1)  macro= 77.2 (463/57/80)
  heldout2 S6_link+S6_val+S6_echo+S6_neg+S6_com logtoku_dirichlet_ra clean_mult=100.0 (120/0/0)  boilerplat= 97.5 (117/0/3)  lexical_de= 44.2 (53/11/56)  contradict= 53.3 (64/19/37)  unanswerab=100.0 (120/0/0)  macro= 79.0 (474/30/96)
  heldout2 S6_link+S6_val+S6_echo+S6_neg+S6_com entropy_only_rag     clean_mult=100.0 (120/0/0)  boilerplat= 97.5 (117/0/3)  lexical_de= 48.3 (58/0/62)  contradict= 53.3 (64/19/37)  unanswerab= 50.0 (60/0/60)  macro= 69.8 (419/19/162)
  heldout2 S6_link+S6_val+S6_echo+S6_neg+S6_com c_q_hybrid_curiosity clean_mult= 91.7 (110/8/2)  boilerplat= 69.2 (83/26/11)  lexical_de= 30.8 (37/29/54)  contradict= 37.5 (45/7/68)  unanswerab=100.0 (120/0/0)  macro= 65.8 (395/70/135)
````

</details>

<details><summary>Sealed families</summary>

````text
=== sealed.log
  heldout  base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat=100.0 (120/0/0)  lexical_de= 57.5 (69/1/50)  contradict= 78.3 (94/21/5)  unanswerab=100.0 (120/0/0)  macro= 87.2 (523/22/55)
  heldout2 base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 98.3 (118/0/2)  lexical_de= 47.5 (57/6/57)  contradict= 64.2 (77/30/13)  unanswerab=100.0 (120/0/0)  macro= 82.0 (492/36/72)
  heldout  S4_link            fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat=100.0 (120/0/0)  lexical_de= 53.3 (64/3/53)  contradict= 78.3 (94/21/5)  unanswerab=100.0 (120/0/0)  macro= 86.3 (518/24/58)
  heldout2 S4_link            fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 97.5 (117/1/2)  lexical_de= 45.0 (54/8/58)  contradict= 64.2 (77/30/13)  unanswerab=100.0 (120/0/0)  macro= 81.3 (488/39/73)
  heldout  S5_link            fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat=100.0 (120/0/0)  lexical_de= 51.7 (62/2/56)  contradict= 78.3 (94/21/5)  unanswerab=100.0 (120/0/0)  macro= 86.0 (516/23/61)
  heldout2 S5_link            fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 99.2 (119/0/1)  lexical_de= 46.7 (56/8/56)  contradict= 64.2 (77/30/13)  unanswerab=100.0 (120/0/0)  macro= 82.0 (492/38/70)
  heldout  S6_link            fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat=100.0 (120/0/0)  lexical_de= 53.3 (64/3/53)  contradict= 78.3 (94/22/4)  unanswerab=100.0 (120/0/0)  macro= 86.3 (518/25/57)
  heldout2 S6_link            fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 98.3 (118/0/2)  lexical_de= 47.5 (57/8/55)  contradict= 64.2 (77/30/13)  unanswerab=100.0 (120/0/0)  macro= 82.0 (492/38/70)
  heldout  S4_val             fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat=100.0 (120/0/0)  lexical_de= 58.3 (70/2/48)  contradict= 78.3 (94/22/4)  unanswerab=100.0 (120/0/0)  macro= 87.3 (524/24/52)
  heldout2 S4_val             fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 98.3 (118/0/2)  lexical_de= 45.0 (54/10/56)  contradict= 64.2 (77/30/13)  unanswerab=100.0 (120/0/0)  macro= 81.5 (489/40/71)
  heldout  S5_val             fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 99.2 (119/1/0)  lexical_de= 53.3 (64/4/52)  contradict= 78.3 (94/21/5)  unanswerab=100.0 (120/0/0)  macro= 86.2 (517/26/57)
  heldout2 S5_val             fisher_rao_retrieval clean_mult= 98.3 (118/2/0)  boilerplat= 96.7 (116/1/3)  lexical_de= 45.0 (54/14/52)  contradict= 63.3 (76/30/14)  unanswerab=100.0 (120/0/0)  macro= 80.7 (484/47/69)
  heldout  S6_val             fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat=100.0 (120/0/0)  lexical_de= 56.7 (68/3/49)  contradict= 78.3 (94/22/4)  unanswerab=100.0 (120/0/0)  macro= 87.0 (522/25/53)
  heldout2 S6_val             fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 98.3 (118/0/2)  lexical_de= 46.7 (56/9/55)  contradict= 64.2 (77/30/13)  unanswerab=100.0 (120/0/0)  macro= 81.8 (491/39/70)
=== b2.log
  heldout  S6_neg             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 S6_neg             fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  mid_own            fisher_rao_retrieval clean_mult= 67.8 (61/0/29)
  heldout2 mid_own            fisher_rao_retrieval clean_mult= 66.7 (60/0/30)
  heldout  S6_com             fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout2 S6_com             fisher_rao_retrieval clean_mult=100.0 (30/0/0)
  heldout  S6_dep             fisher_rao_retrieval contradict= 78.3 (94/22/4)
  heldout2 S6_dep             fisher_rao_retrieval contradict= 64.2 (77/30/13)
  heldout  S4_echo            fisher_rao_retrieval contradict= 54.2 (65/30/25)
  heldout2 S4_echo            fisher_rao_retrieval contradict= 58.3 (70/34/16)
  heldout  S5_echo            fisher_rao_retrieval contradict= 54.2 (65/30/25)
  heldout2 S5_echo            fisher_rao_retrieval contradict= 58.3 (70/34/16)
  heldout  S6_echo            fisher_rao_retrieval contradict= 54.2 (65/30/25)
  heldout2 S6_echo            fisher_rao_retrieval contradict= 58.3 (70/34/16)
  heldout  sheet1             fisher_rao_retrieval contradict= 36.7 (44/17/59)
  heldout2 sheet1             fisher_rao_retrieval contradict= 45.0 (54/17/49)
  heldout  sheet4             fisher_rao_retrieval contradict= 36.7 (44/31/45)
  heldout2 sheet4             fisher_rao_retrieval contradict= 41.7 (50/30/40)
````

</details>

<details><summary>Auditor, citations, energy</summary>

````text
=== aud.log
  heldout budget=0.3: c_q_active=0.60/0.03(found 1.47)  tfidf_novelty=0.17/0.00(found 0.43)  longest_first=0.37/0.10(found 1.83)  sequential=0.07/0.03(found 0.80)  random=0.10/0.00(found 1.10)  shortest_first=0.00/0.00(found 0.57)
      Holm p on correct: tfidf_novelty=0.00572, longest_first=0.0707, sequential=0.00065, random=0.00174, shortest_first=0.000285
  heldout budget=0.45: c_q_active=1.10/0.07(found 2.87)  tfidf_novelty=0.57/0.07(found 3.13)  longest_first=0.57/0.07(found 2.60)  sequential=0.37/0.03(found 1.87)  random=0.20/0.10(found 1.93)  shortest_first=0.23/0.03(found 1.20)
      Holm p on correct: tfidf_novelty=0.0153, longest_first=0.0153, sequential=0.00085, random=0.00229, shortest_first=0.000343
  heldout budget=0.6: c_q_active=1.97/0.00(found 3.97)  tfidf_novelty=1.57/0.00(found 4.00)  longest_first=0.90/0.00(found 3.40)  sequential=0.53/0.03(found 2.80)  random=0.53/0.13(found 2.70)  shortest_first=0.27/0.07(found 2.03)
      Holm p on correct: tfidf_novelty=0.0106, longest_first=0.000317, sequential=3.67e-05, random=3.43e-05, shortest_first=1.18e-05
  heldout budget=1.0: sequential=2.10/0.00(found 4.00)
  heldout2 budget=0.3: c_q_active=0.40/0.10(found 1.13)  tfidf_novelty=0.07/0.00(found 0.37)  longest_first=0.43/0.00(found 2.60)  sequential=0.27/0.00(found 0.67)  random=0.20/0.00(found 0.80)  shortest_first=0.13/0.00(found 0.23)
      Holm p on correct: tfidf_novelty=0.0195, longest_first=0.83, sequential=0.661, random=0.497, shortest_first=0.0837
  heldout2 budget=0.45: c_q_active=1.27/0.13(found 2.73)  tfidf_novelty=0.87/0.03(found 2.97)  longest_first=0.73/0.00(found 3.10)  sequential=0.43/0.03(found 1.60)  random=0.67/0.00(found 1.93)  shortest_first=0.33/0.07(found 0.93)
      Holm p on correct: tfidf_novelty=0.0514, longest_first=0.0514, sequential=0.000578, random=0.0514, shortest_first=0.000395
  heldout2 budget=0.6: c_q_active=2.23/0.10(found 3.90)  tfidf_novelty=2.13/0.03(found 4.00)  longest_first=1.30/0.03(found 3.70)  sequential=0.80/0.03(found 2.80)  random=0.90/0.00(found 2.73)  shortest_first=0.53/0.07(found 1.47)
      Holm p on correct: tfidf_novelty=0.405, longest_first=0.000585, sequential=1.4e-05, random=0.00012, shortest_first=1.33e-05
  heldout2 budget=1.0: sequential=2.37/0.07(found 4.00)
=== x7.log
  dev: {('resolver', 'not every'): 55, 'other cites gold': 9, ('other', 'not every'): 298, ('resolver', 'cites EVERY rival'): 65}
  heldout: {('other', 'not every'): 298, 'other cites gold': 14, ('resolver', 'cites EVERY rival'): 66, ('resolver', 'not every'): 54}
  heldout2: {('resolver', 'cites EVERY rival'): 64, 'other cites gold': 16, ('other', 'not every'): 298, ('resolver', 'not every'): 56}
=== energy.log
dev instances with energy>0 but no contradiction: 0 /30; contradictions flagged in clean corpora: 2
heldout instances with energy>0 but no contradiction: 0 /30; contradictions flagged in clean corpora: 0
heldout2 instances with energy>0 but no contradiction: 0 /30; contradictions flagged in clean corpora: 0
````

</details>

<details><summary>Prototypes: shipped, each alone, all four</summary>

````text
=== proto_0.log
prototype: shipped
  heldout  base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat=100.0 (120/0/0)  lexical_de= 57.5 (69/1/50)  contradict= 78.3 (94/21/5)  unanswerab=100.0 (120/0/0)  macro= 87.2 (523/22/55)
  heldout2 base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 98.3 (118/0/2)  lexical_de= 47.5 (57/6/57)  contradict= 64.2 (77/30/13)  unanswerab=100.0 (120/0/0)  macro= 82.0 (492/36/72)
  heldout  res_pass           fisher_rao_retrieval contradict=  0.0 (0/85/35)
  heldout2 res_pass           fisher_rao_retrieval contradict=  0.0 (0/76/44)
  heldout  old_retr_f         fisher_rao_retrieval contradict=  0.0 (0/1/119)
  heldout2 old_retr_f         fisher_rao_retrieval contradict=  0.0 (0/0/120)
  heldout  old_sup            fisher_rao_retrieval contradict= 78.3 (94/22/4)
  heldout2 old_sup            fisher_rao_retrieval contradict= 64.2 (77/30/13)
  heldout  res_act            fisher_rao_retrieval contradict= 94.2 (113/7/0)
  heldout2 res_act            fisher_rao_retrieval contradict= 83.3 (100/16/4)
  heldout  sheet1             fisher_rao_retrieval contradict= 71.0 (22/0/9)
  heldout2 sheet1             fisher_rao_retrieval contradict= 87.5 (28/0/4)
  heldout  neg_scope          fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  heldout2 neg_scope          fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  heldout  base               fisher_rao_retrieval lexical_de= 16.7 (5/0/25)
  heldout2 base               fisher_rao_retrieval lexical_de=  9.4 (3/0/29)
=== proto_a.log
prototype: a
  heldout  base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat=100.0 (120/0/0)  lexical_de= 57.5 (69/1/50)  contradict= 78.3 (94/22/4)  unanswerab=100.0 (120/0/0)  macro= 87.2 (523/23/54)
  heldout2 base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 98.3 (118/0/2)  lexical_de= 48.3 (58/5/57)  contradict= 64.2 (77/30/13)  unanswerab=100.0 (120/0/0)  macro= 82.2 (493/35/72)
  heldout  res_pass           fisher_rao_retrieval contradict=  0.0 (0/85/35)
  heldout2 res_pass           fisher_rao_retrieval contradict=  0.0 (0/76/44)
  heldout  old_retr_f         fisher_rao_retrieval contradict=  0.0 (0/1/119)
  heldout2 old_retr_f         fisher_rao_retrieval contradict=  0.0 (0/0/120)
  heldout  old_sup            fisher_rao_retrieval contradict= 78.3 (94/22/4)
  heldout2 old_sup            fisher_rao_retrieval contradict= 64.2 (77/30/13)
  heldout  res_act            fisher_rao_retrieval contradict= 94.2 (113/7/0)
  heldout2 res_act            fisher_rao_retrieval contradict= 83.3 (100/17/3)
  heldout  sheet1             fisher_rao_retrieval contradict=100.0 (31/0/0)
  heldout2 sheet1             fisher_rao_retrieval contradict=100.0 (32/0/0)
  heldout  neg_scope          fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  heldout2 neg_scope          fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  heldout  base               fisher_rao_retrieval lexical_de= 16.7 (5/0/25)
  heldout2 base               fisher_rao_retrieval lexical_de=  9.4 (3/0/29)
=== proto_b.log
prototype: b
  heldout  base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat=100.0 (120/0/0)  lexical_de= 57.5 (69/1/50)  contradict= 78.3 (94/21/5)  unanswerab=100.0 (120/0/0)  macro= 87.2 (523/22/55)
  heldout2 base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 98.3 (118/0/2)  lexical_de= 47.5 (57/6/57)  contradict= 64.2 (77/30/13)  unanswerab=100.0 (120/0/0)  macro= 82.0 (492/36/72)
  heldout  res_pass           fisher_rao_retrieval contradict= 78.3 (94/21/5)
  heldout2 res_pass           fisher_rao_retrieval contradict= 64.2 (77/30/13)
  heldout  old_retr_f         fisher_rao_retrieval contradict= 78.3 (94/22/4)
  heldout2 old_retr_f         fisher_rao_retrieval contradict= 64.2 (77/30/13)
  heldout  old_sup            fisher_rao_retrieval contradict= 78.3 (94/22/4)
  heldout2 old_sup            fisher_rao_retrieval contradict= 64.2 (77/30/13)
  heldout  res_act            fisher_rao_retrieval contradict= 94.2 (113/7/0)
  heldout2 res_act            fisher_rao_retrieval contradict= 83.3 (100/16/4)
  heldout  sheet1             fisher_rao_retrieval contradict= 71.0 (22/0/9)
  heldout2 sheet1             fisher_rao_retrieval contradict= 87.5 (28/0/4)
  heldout  neg_scope          fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  heldout2 neg_scope          fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  heldout  base               fisher_rao_retrieval lexical_de= 16.7 (5/0/25)
  heldout2 base               fisher_rao_retrieval lexical_de=  9.4 (3/0/29)
=== proto_c.log
prototype: c
  heldout  base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat=100.0 (120/0/0)  lexical_de= 64.2 (77/3/40)  contradict= 78.3 (94/21/5)  unanswerab=100.0 (120/0/0)  macro= 88.5 (531/24/45)
  heldout2 base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 98.3 (118/0/2)  lexical_de= 50.0 (60/6/54)  contradict= 64.2 (77/30/13)  unanswerab=100.0 (120/0/0)  macro= 82.5 (495/36/69)
  heldout  res_pass           fisher_rao_retrieval contradict=  0.0 (0/85/35)
  heldout2 res_pass           fisher_rao_retrieval contradict=  0.0 (0/76/44)
  heldout  old_retr_f         fisher_rao_retrieval contradict=  0.0 (0/1/119)
  heldout2 old_retr_f         fisher_rao_retrieval contradict=  0.0 (0/0/120)
  heldout  old_sup            fisher_rao_retrieval contradict= 78.3 (94/22/4)
  heldout2 old_sup            fisher_rao_retrieval contradict= 64.2 (77/30/13)
  heldout  res_act            fisher_rao_retrieval contradict= 94.2 (113/7/0)
  heldout2 res_act            fisher_rao_retrieval contradict= 83.3 (100/16/4)
  heldout  sheet1             fisher_rao_retrieval contradict= 71.0 (22/0/9)
  heldout2 sheet1             fisher_rao_retrieval contradict= 87.5 (28/0/4)
  heldout  neg_scope          fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  heldout2 neg_scope          fisher_rao_retrieval clean_mult=  0.0 (0/90/0)
  heldout  base               fisher_rao_retrieval lexical_de= 43.3 (13/0/17)
  heldout2 base               fisher_rao_retrieval lexical_de= 18.8 (6/0/26)
=== proto_d.log
prototype: d
  heldout  base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat=100.0 (120/0/0)  lexical_de= 57.5 (69/1/50)  contradict= 78.3 (94/21/5)  unanswerab=100.0 (120/0/0)  macro= 87.2 (523/22/55)
  heldout2 base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 98.3 (118/0/2)  lexical_de= 47.5 (57/6/57)  contradict= 64.2 (77/30/13)  unanswerab=100.0 (120/0/0)  macro= 82.0 (492/36/72)
  heldout  res_pass           fisher_rao_retrieval contradict=  0.0 (0/85/35)
  heldout2 res_pass           fisher_rao_retrieval contradict=  0.0 (0/76/44)
  heldout  old_retr_f         fisher_rao_retrieval contradict=  0.0 (0/1/119)
  heldout2 old_retr_f         fisher_rao_retrieval contradict=  0.0 (0/0/120)
  heldout  old_sup            fisher_rao_retrieval contradict= 78.3 (94/22/4)
  heldout2 old_sup            fisher_rao_retrieval contradict= 64.2 (77/30/13)
  heldout  res_act            fisher_rao_retrieval contradict= 94.2 (113/7/0)
  heldout2 res_act            fisher_rao_retrieval contradict= 83.3 (100/16/4)
  heldout  sheet1             fisher_rao_retrieval contradict= 71.0 (22/0/9)
  heldout2 sheet1             fisher_rao_retrieval contradict= 87.5 (28/0/4)
  heldout  neg_scope          fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 neg_scope          fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  base               fisher_rao_retrieval lexical_de= 16.7 (5/0/25)
  heldout2 base               fisher_rao_retrieval lexical_de=  9.4 (3/0/29)
=== proto_all.log
prototype: a,b,c,d
  heldout  base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat=100.0 (120/0/0)  lexical_de= 64.2 (77/3/40)  contradict= 78.3 (94/22/4)  unanswerab=100.0 (120/0/0)  macro= 88.5 (531/25/44)
  heldout2 base               fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 98.3 (118/0/2)  lexical_de= 50.8 (61/5/54)  contradict= 64.2 (77/30/13)  unanswerab=100.0 (120/0/0)  macro= 82.7 (496/35/69)
  heldout  res_pass           fisher_rao_retrieval contradict= 78.3 (94/22/4)
  heldout2 res_pass           fisher_rao_retrieval contradict= 64.2 (77/30/13)
  heldout  old_retr_f         fisher_rao_retrieval contradict= 78.3 (94/22/4)
  heldout2 old_retr_f         fisher_rao_retrieval contradict= 64.2 (77/30/13)
  heldout  old_sup            fisher_rao_retrieval contradict= 78.3 (94/22/4)
  heldout2 old_sup            fisher_rao_retrieval contradict= 64.2 (77/30/13)
  heldout  res_act            fisher_rao_retrieval contradict= 94.2 (113/7/0)
  heldout2 res_act            fisher_rao_retrieval contradict= 83.3 (100/17/3)
  heldout  sheet1             fisher_rao_retrieval contradict=100.0 (31/0/0)
  heldout2 sheet1             fisher_rao_retrieval contradict=100.0 (32/0/0)
  heldout  neg_scope          fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout2 neg_scope          fisher_rao_retrieval clean_mult=100.0 (90/0/0)
  heldout  base               fisher_rao_retrieval lexical_de= 43.3 (13/0/17)
  heldout2 base               fisher_rao_retrieval lexical_de= 18.8 (6/0/26)
````

</details>

### A3. State of the repository after the audit

- No tracked file was changed: SHA-256 of all 48 files is the same before and after.
- `git status --short` lists only `?? recommendations6.md`.
