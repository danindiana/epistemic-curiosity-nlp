# Adversarial Audit — Round 5 (`epistemic-curiosity-nlp` v0.5.0)

**Audited commits:**
- `eba1baf` changes the generator only: `sealed` renamed to `heldout2`, back-references and false-chain dates decorrelated, corroborating link documents added, contradiction factors crossed.
- `e035ba1` is the pre-registered code + `preregistration.json` commit. `results/manifest.json` records it with `git_dirty = false`.
- `a74da6b` is HEAD and tag `v0.5.0`. It contains the results, diagrams and docs.
- `src/`, `tests/`, `experiments/` and `preregistration.json` are identical between `e035ba1` and `a74da6b`.

**Date:** 2026-12-31
**Auditor:** Claude (same audit series: [`recommendations.md`](recommendations.md), [`recommendations2.md`](recommendations2.md), [`recommendations3.md`](recommendations3.md), [`recommendations4.md`](recommendations4.md))

**Scope:**
- Every Round-4 finding (U1–U6) and action item (V1–V7) was re-checked against v0.5.0.
- The replacement mechanisms were searched for new shortcuts and failures: undirected links, document-count corroboration, pairwise "Condorcet" resolution, multi-quantity extraction, and the `ActiveCorpusExplorer` metric.
- The claims in the README, `ADVERSARIAL_AUDIT.md`, `LESSONS_LEARNED.md` and the public v0.5.0 release notes were checked.

**Method:**
- Static reading of the code, generator, tests and docs.
- A full rerun of both stages, the published perturbation script and the test suite, from a clean clone at `e035ba1`.
- In-process experiments R5-0 to R5-8, all with the frozen pre-registered thresholds. Every added-document probe has a control that adds the same amount of unrelated text.
- **Two auditor-held wording families** (R5-8): the Round-4 family, whose hash is in `preregistration.json`, and a new Round-5 family. Their sentences are not in this file or in the repo. Only hashes and results are published (§7).
- The public script is in Appendix A and its verbatim output is in Appendix B.

---

## 0. Instructions for the implementing agent (e.g. Gemini)

This file is self-contained: you don't need any earlier conversation to act on it.

1. **Do not hand-edit anything under `results/`.** Keep the process: generator commit, then code + pre-registration commit, then clean run, then data/docs commit. It works and is verified (§1a, R5 reproduction).
2. **Run Appendix A first, from the repo root**, and confirm your output matches Appendix B. Keep the script outside the repo. R5-8 prints `skipped` for you: that is expected.
3. **Do not fix X1–X4 by listing the probe words.** "replaced", "alongside", "rack row", "superseded", "moved … from … to" are examples of whole classes. A fix that adds them to a regex will be reported as the same defect. The next round will use different wordings.
4. **Do not ask for, guess at or reconstruct the auditor-held wordings.**
5. **Measure precision as well as recall.** v0.5.0 was tested on whether true links and values are *found*. Nothing tests what the extractor does with sentences that are *not* links, or that contain a number that is *not* the answer. That is where it fails (X1, X4).
6. **Two of this round's defects come from remedies this auditor suggested in Round 4.** V1a proposed undirected links, and V3 proposed a second corroborating document. Both were implemented as suggested. Undirected links are too permissive without a relation check, and a corroborating document that exists only on the true side is a label. Treat the suggestions in §5 the same way: vary each cue independently of the truth, and test its failure side before you rely on it.
7. **If the fixes are out of scope, narrow the claims instead.** "Works when every two-entity sentence is a true dependency and every number is an integer without separators" is an acceptable, honest scope.

---

## 1. Status table

### 1a. Round-4 findings and action items re-checked

| R4 ID | Severity | Round-4 finding | v0.5.0 status | Evidence |
|---|---|---|---|---|
| **U1 / V1a** | CRITICAL | Link direction fitted through verb lists | ✅ **Fixed for unseen wording; replaced by a precision failure** (see **X1**) | `_ACTIVE_PROVIDER_VERB_RE` and `_LOCATIVE_PREFIX_RE` are gone. On the Round-4 auditor-held link wording, fisher_rao macro rises from 56.3 / 57.7% to **86.0 / 89.2%**. On a new auditor-held family it is **86.0 / 88.3%**. This is genuine transfer. But now *every* sentence with two entities is a link |
| **U1 / V1b** | CRITICAL | Values with a second quantity are lost | ⚠️ **Fixed for the tested form only** (see **X4**) | Auditor-held value wording: 62.2 / 64.7% → **86.8 / 89.3%** (Round-4 family), **86.7 / 90.0%** (new family). "Moved {metric} from A to B" gives **34.0 / 34.3%** macro with 346–347 wrong answers |
| **V1c, V1d** | process | Rename `sealed`; record an external hash | ✅ **Done** | The split is `heldout2`, and the hash `a4617ed6…` is in `preregistration.json` and matches the auditor's file. No text from the family was found in the repo (§7) |
| **U2 / V2** | CRITICAL | Back-reference is a planted label | ⚠️ **Mostly fixed** (see **X3**, **X7**) | P(cites a rival) is now about 50% for both roles, and contradiction accuracy fell honestly to 65.0 / 70.0%. What remains: "cites *every* rival value" is still resolver-only (190/360 resolvers, 0/894 others), and the supersession cue ignores direction |
| **U3 / V3** | HIGH | False chains separable by planted date order | ⚠️ **Date label removed; replaced by a document-count label** (see **X2**) | The agent no longer uses link dates. But the true link is stated in exactly 2 documents and the false link in exactly 1, in **270/270** queries |
| **U4 / V4** | MEDIUM | Ranking rests on 1–2 slots; factors confounded | ✅ **Fixed as a design issue**; the ranking is still thin (see **X6**) | All 32 (template × date × echo) cells appear. Two-way CIs are reported. The fisher_rao lead is now 4 questions in 600 |
| **U5 / V5** | LOW | Docs overstated | ⚠️ **Much better, new errors** (see **X8**, §4) | The Round-4 claims were retracted in the release notes. Three Table 4 cells don't match the JSON, and two table definitions mislead |
| **U6 / V6** | LOW | Tests can't fail on the defects | ⚠️ **Partly fixed** (see **X5b**, **X9**) | 51/51 pass. The regex test now covers the helper lists. V6c asked for ≥ 90% of baseline on the unchanged `cues_c` probe; the test requires 90% on dated items only and **70%** overall |
| **V7** | process | Keep the commit order and hashes | ✅ **Kept** | Pre-registration 04:52:11Z → commit `e035ba1` 04:52:31Z → run start 04:52:31.9Z → data commit. Byte-identical archives on rerun |

### 1b. New findings (Round 5)

| ID | Severity | Finding | Evidence | Status |
|---|---|---|---|---|
| **X1** | CRITICAL | **Any sentence naming two systems becomes a dependency link, in both directions, even when it is negated.** "X does not use Y", "X replaced Y", "X outperformed Y" and "X shares a rack row with Y" all create an edge. One such sentence between the two systems of a comparison question ("A shares a rack row with B") drops it from 100% to **6.7 / 3.3%**, with 28–29 of 30 answered wrong, and EU *falls*. Two negated sentences drop chain questions to **21.1 / 12.2%**. A second system that uses the same component drops them to **82.2 / 72.2%**; with directed links that probe stays at 100%. The same amount of unrelated text changes nothing | R5-3, `auditor.py:689–702`, `rag_agent.py:500–511,706` | Open |
| **X2** | HIGH | **Corroboration is a planted label, and the agent counts copies as independent sources.** The true link always has 2 documents and the false link always 1 (270/270). Remove the second document: **6.7 / 18.9%**. Keep it, but include the false-link document twice, *verbatim*: **30.0 / 33.3%**, with 47 and 42 wrong of 90. Move the duplicate to the false side: **6.7 / 3.3%**, 80 and 84 wrong | R5-1, R5-2, `benchmark.py:1010,1088,1177`, `rag_agent.py:506,529–537` | Open |
| **X3** | HIGH | **The supersession cue is read backwards.** Any "supersed…" in a document marks *that* document's claim as the superseding one. "This reading was later superseded", added to the older report, makes the stale value win: contradiction accuracy 65.0 → **32.5%** (19 → 62 wrong) on held-out and 89.2 → **54.2%** (0 → 44 wrong) on **dev**. Added to a copy-echo, it also switches off copy detection: dev 89.2 → **48.3%**, 0 → 55 wrong | R5-5, `auditor.py:724–731,758,1085–1089` | Open |
| **X4** | HIGH | **Ordinary numbers are silently misread.** "latency of 12.5 ms" is stored as `12`; "1,250 ms" as `250 ms`; "cut latency from 40 ms to 12 ms" as `40 ms`. If dev values have one decimal, dev contradiction accuracy goes 89.2 → **0.0%** (98 wrong). Every generated value is an integer without separators, so no test can see this | R5-4, `auditor.py:208–327,496,545–610` | Open |
| **X5** | MEDIUM | **(a) README Table 4's "Resolved H¹" counts wrong resolutions.** On held-out, **32%** of the contradictions `c_q_active` "resolves" are resolved to a wrong document, the highest count of any strategy (tied with `longest_first`). Counting only correct ones, its held-out-2 advantage over `tfidf_novelty` and `longest_first` disappears (p = 0.021 → **0.45**). **(b) The test suite runs the agents on the held-out evaluation seeds** before the pre-registration commit, with pass bars that refer to those results | R5-6, `run_benchmark.py:205–209`, `tests/…:891,987–1018,1122` | Open |
| **X6** | MEDIUM | **The "#1 policy" claim is 4 questions in 600 and was not pre-registered.** fisher_rao − logtoku = +0.67 pp on both splits. No pre-registered contrast compares them. The plain `entropy_only_rag` trajectory with the same EU gate is within **+0.17 / +0.67 pp** of fisher_rao. The EU gate explains the result, not Fisher–Rao retrieval | R5-7, `preregistration.json` | Open |
| **X7** | LOW | **Back-reference is still a one-way label when all documents are read.** A resolver cites *every* rival value in 190/360 cases; a non-resolver does in **0/894**, and never cites the correct value. `test_backref_not_label` checks only "cites any rival". If echoes also list the correct value: 65.0 → 60.0% and 70.0 → 60.0%, wrong 19 → 29 and 13 → 28 | R5-1, R5-5, `benchmark.py:742–753,836` | Open |
| **X8** | LOW | **Docs.** Table 4 has three wrong held-out cells. Table 1 "Wrong Ans" leaves out wrong answers to unanswerable questions (entropy_only: 50 shown, **110** actual). `fc_flip` is called invariant, but on held-out 2 it moves fisher_rao by **−6.7 pp**, past the test's own 5 pp limit. Table 3 macro counts add up to 720 for n = 600 | §4, R5-7 | Open |
| **X9** | LOW | **Code and test gaps.** `coboundary_energy` is above 0 on corpora with no contradictions (5/30 and 4/30). Names of several words are not followed as entities, so the README's own CLI example can abstain on a one-document corpus that states the answer. A conflict with no evidence either way is often still answered (X2) | R5-6, `auditor.py:1141–1152,1165`, `rag_agent.py:177–180,403` | Open |

---

## 2. Executive summary

**What held up:**
- **Wording transfer is real this time.** Both auditor-held families, unseen by the implementer, give fisher_rao 86.0–90.0% macro on links and values, which equals the published in-repo numbers. In Round 4 the same test gave 56–65%. The word-list problem that ran from Round 1 to Round 4 is fixed for links and plain values.
- **Reproduction is exact.** All archives, the aggregated numbers and `perturbation_probes.json` are identical on rerun. 51/51 tests pass.
- **The docs are far more honest.** Round-4 claims were retracted publicly, abstain and wrong counts are shown, and the copy-echo weakness is stated.
- **The crossed factors and two-way CIs work as described.**

**What did not hold up.** The benchmark and the agent now agree about what true evidence looks like, and neither contains the ordinary sentences that break that agreement:

| Round | Shortcut found | Where the generator planted it | Where the agent read it |
|---|---|---|---|
| 1 | title stems, phrase lists | titles, cue phrases | extractor / auditor |
| 2 | 90-day date gap | resolver dates | `_RECENCY_SUPERSEDE_DAYS` |
| 3 | held-out claim forms, cue words, "legacy" | held-out templates | patterns and cue regexes |
| 4 | direction verbs; back-reference; date order | held-out verbs; resolver-only values; false link older | verb list; rule 2; newest link wins |
| **5** | **two entities = link; 2 documents vs 1; integers only** | **no non-link sentence without a metric word; second document only on the true side; integer values** | **`linked_to` rule; `edge_docs` count; `[^.;]+` value capture** |

**Probe results** (fisher_rao_retrieval_rag, frozen thresholds, held-out / held-out 2):

| Probe (one change each) | Questions | Before | After | Wrong answers |
|---|---|---|---|---|
| Unrelated documents added (control) | chain, n=90 | 100 / 100 | 100 / 100 | 0 / 0 |
| Two systems mentioned together (R5-3) | comparison, n=30 | 100 / 100 | **6.7 / 3.3** | 28 / 29 |
| Two "does not use" sentences (R5-3) | chain | 100 / 100 | **21.1 / 12.2** | 36 / 57 |
| One "was benchmarked alongside" sentence (R5-3) | chain | 100 / 100 | **40.0 / 31.1** | 2 / 4 |
| Another system uses the same component (R5-3) | chain | 100 / 100 | **82.2 / 72.2** | 11 / 21 |
| False-link document duplicated verbatim (R5-2) | lexical decoy chain | 66.7 / 73.3 | **30.0 / 33.3** | 9→47 / 6→42 |
| Second true-link document removed (R5-2) | lexical decoy chain | 66.7 / 73.3 | **6.7 / 18.9** | 9→30 / 6→24 |
| Old report marked "later superseded" (R5-5) | contradiction, n=120 | 65.0 / 70.0 | **32.5 / 51.7** | 19→62 / 13→43 |
| Values stated as "from A to B" (R5-4) | macro, n=600 | 86.7 / 88.8 | **34.0 / 34.3** | 36→346 / 26→347 |
| Auditor-held link wording, Round-4 family (R5-8) | macro | 86.7 / 88.8 | **86.0 / 89.2** ✅ | 36 / 23 |
| Auditor-held value wording, new family (R5-8) | macro | 86.7 / 88.8 | **86.7 / 90.0** ✅ | 37 / 21 |

**Bottom line:**
- v0.5.0 fixed *recall* under new wording, and the sealed tests confirm it.
- It did so by accepting almost anything. The failures are now in *precision*: false links, false independence, and misread numbers.
- They matter more in practice than earlier findings, because most end in confident wrong answers rather than abstentions.

A three-document example shows two of them together (R5-4). The documents say that OrionNet12 uses VexaCore34, that its latency is 12.5 ms, and that an earlier 90 ms reading "was later superseded". The agent answers **90 ms** with EU 0.171, well under the 0.33 abstention threshold.

---

## 3. Detailed findings

### X1 — Every two-entity sentence is an undirected link (CRITICAL)

**Where:**
- `auditor.py:689–702`: a clause of at most 20 words with exactly two entities and no metric word or measurement becomes `(e1, "linked_to", e2)`. Only bare "E1 and E2" coordination is excluded.
- `rag_agent.py:500–511`: every link claim is added to the graph in both directions. `c.polarity` is never checked, so a negated link counts the same as a stated one, and also counts as corroboration.
- `rag_agent.py:706`: for comparison questions, the value found at the greatest depth has priority.

**What is extracted (R5-4):**

| Sentence | Stored claim |
|---|---|
| OrionNet12 does not use VexaCore34. | `uses`, polarity −1 (polarity then ignored) |
| OrionNet12 replaced VexaCore34 last spring. | `linked_to`, polarity +1 |
| OrionNet12 was migrated away from VexaCore34. | `linked_to`, polarity +1 |

**Probes (R5-3, clean multi-hop).** Each adds one or two short documents with entity-free filler from the same split. Cells are accuracy (ok/abstain/wrong) for fisher_rao:

| Added text | held-out | held-out 2 |
|---|---|---|
| unrelated pair + its value (control) | 100.0 (90/0/0) | 100.0 (90/0/0) |
| another system uses the same component + that system's own value | 82.2 (74/5/11) | 72.2 (65/4/21) |
| "{root} does not use {X}." + X's value | 40.0 (36/52/2) | 31.1 (28/58/4) |
| the same + "{root} no longer runs on {X}." | 21.1 (19/35/36) | 12.2 (11/22/57) |
| "{root} was benchmarked alongside {X}." + X's value | 40.0 (36/52/2) | 31.1 (28/58/4) |
| "{root} replaced {X} last spring." + X's value | 47.8 (43/45/2) | 31.1 (28/58/4) |
| comparison: "{A} shares a rack row with {other}." (control) | 100.0 (30/0/0) | 100.0 (30/0/0) |
| comparison: "{A} shares a rack row with {B}." | **6.7 (2/0/28)** | **3.3 (1/0/29)** |

All four tested methods fail in the same way, because they share the belief code.

**Why comparisons invert.** With A and B joined, A reaches B's component at a greater depth than its own, and B reaches A's. The depth rule then gives each system the *other's* value. In a minimal four-document case the answer flips from the right system to the wrong one, and EU falls from 0.159 to 0.102. The agent becomes more confident.

**What is new in v0.5.0 and what is older (dev ablation).** All dev link forms have the root as subject, so links can be followed in one direction only, without changing anything else:

| dev, fisher_rao | undirected (v0.5.0) | directed (ablation) |
|---|---|---|
| shared component | 86.7 (78/9/3) | **100.0** (90/0/0) |
| comparison co-mention | 0.0 (0/0/30) | 46.7 (14/0/16) |
| two negated links | 30.0 (27/28/35) | 30.0 (27/28/35) |

- The shared-component failure comes entirely from undirected links.
- The comparison failure is made worse by them.
- Ignoring polarity, and treating any two-entity sentence as a link, are older. This auditor missed them in Round 4.

**Why the benchmark can't see it.** In the generator, no two systems share a component, no link is negated, and every decoy sentence that names two entities also contains a metric word or a speculative cue, which blocks the link rule: **1,762 of 1,762** such sentences across the three splits (scratch check). The rule's false-positive side is never exercised.

**What a fix looks like:** see W1.

### X2 — Corroboration is a label, and copies count as sources (HIGH)

**Where:**
- Generator: `benchmark.py:1010,1088,1177` add a second document for the true link, in `lexical_decoy_trap` only. The false link never gets one.
- Agent: `rag_agent.py:506` counts distinct `doc_id`s per link. At `:532`, the link with the most documents wins if it has at least 2, and the value behind the other link is scaled by 0.12.

**What's planted (R5-1):** in all three splits, every chain query has 2 documents for the true link and 1 for the false link: **270/270**. This is the Round-4 U3 pattern with "older" replaced by "fewer".
- The README describes the second document openly ("2-vs-1 corroboration"), so it is not hidden.
- But `test_false_chain_pairwise_features` tests date order, length and template index. It leaves out the document count, the one feature the agent uses.

**Probes (R5-2, n=90 chain queries, fisher_rao):**

| Change | held-out | held-out 2 |
|---|---|---|
| base | 66.7 (60/21/9) | 73.3 (66/18/6) |
| true-link document duplicated (3 vs 1) | 75.6 (68/13/9) | 83.3 (75/8/7) |
| second true document removed (1 vs 1) | 6.7 (6/54/30) | 18.9 (17/49/24) |
| false-link document duplicated verbatim (2 vs 2) | 30.0 (27/16/47) | 33.3 (30/18/42) |
| both of the above (1 vs 2 copies of one document) | 6.7 (6/4/80) | 3.3 (3/3/84) |

- A verbatim copy is treated as an independent source. Real corpora are full of copies: mirrors, re-exports, quoted tickets.
- **1 vs 1 has no right answer except abstaining.** The agent still answers wrongly 30 and 24 times. In 27 of those 54 cases it had read both links (scratch diagnostic), so the tie was detected and the uncertainty was still below the threshold.
- In the base run, all 15 wrong answers on these queries come from episodes where the agent read the false link and never found either true-link document. Stopping after one link source is the remaining retrieval problem.

### X3 — The supersession cue is read backwards (HIGH)

**Where:**
- `auditor.py:724–731`: `doc_has_supersession` is true if any sentence matches `supersed(e|es|ed|ing)`. It also turns off copy-echo detection.
- `auditor.py:758`: the document's claims are then `is_superseding`.
- `auditor.py:1085–1089`: this is worth +1.0 in the pairwise margin. 0.55 is enough to win.

"This supersedes the earlier figure" and "This figure was later superseded" are opposites. Marking the *old* document is at least as common in practice. The code treats both as "this document wins".

**Probes (R5-5, n=120, fisher_rao):**

| Change | dev | held-out | held-out 2 |
|---|---|---|---|
| base | 89.2 (107/13/0) | 65.0 (78/23/19) | 70.0 (84/23/13) |
| older report + "This reading was later superseded." | **54.2 (65/11/44)** | **32.5 (39/19/62)** | **51.7 (62/15/43)** |
| copy-echo + "That figure has since been superseded." | **48.3 (58/7/55)** | **46.7 (56/6/58)** | **51.7 (62/4/54)** |

- Dev fails too, with all its echo wordings known to the detector. This is not a wording-transfer problem.
- The published `res_prelim` probe tests only the active direction ("This supersedes the preliminary figures"), so it reports 0 wrong answers.
- **The abstention promise has an exception.** When the pairwise comparison finds no winner, `rag_agent.py:788` can still pick the document with the cue.

**What works:** without the word "latest" in the question, the agent makes 0 wrong answers on all three splits, and abstains more (47.5–67.5%). The recency rule really does depend on the question.

### X4 — Ordinary numbers are misread without warning (HIGH)

**Where:**
- `auditor.py:208–327`: the structured patterns capture the value with `[^.;]+`, which stops at a decimal point.
- `auditor.py:496`: `_MEASURE_WITH_UNIT_RE` has no thousands separator, so it matches the digits after the comma.
- `auditor.py:545–610`: for two quantities with the same unit, the one nearest the metric word wins. In "from A to B" that is the old value.

**Results (R5-4):**

| Sentence | Stored value |
|---|---|
| VexaCore34 reported latency of 12.5 ms. | `12` (no unit) |
| VexaCore34's accuracy was 94.5%. | `94` |
| Latency for VexaCore34 was 1,250 ms. | `250 ms` |
| VexaCore34 cut latency from 40 ms to 12 ms. | `40 ms` |
| VexaCore34 measured accuracy of 94%, up from 88%. | `94%, up from 88%` |
| OrionNet12 uses VexaCore34 for inference. | link to `VexaCore34 for inference`, not to VexaCore34 |

| Generator-level probe, fisher_rao | clean multi-hop | contradiction | macro |
|---|---|---|---|
| **dev**, every value +0.5 | 50.0 (60 wrong) | **0.0** (98 wrong) | 47.7 |
| held-out / held-out 2, every value +0.5 | 100 / 100 | 65.0 / 70.0 | 86.7 / 88.8 |
| held-out / held-out 2, "moved {metric} from A to B" | **25.0 / 25.0** | **0.0 / 0.0** | **34.0 / 34.3** |

- Decimals fail only through the "structured" patterns, which are the plainest English forms ("X reported latency of …"). The held-out forms go through the other extractor and are unaffected. **The simplest sentences are the ones that break.**
- The decimal defect is older than v0.5.0. Earlier rounds, including this auditor's, missed it because all generated values are integers.
- `test_multi_quantity_value_clause` uses "At 50% load" in all seven cases. The distractor has the metric's own unit in only one of them.

### X5 — Table 4's metric, and held-out data in the test suite (MEDIUM)

**(a) "Resolved H¹" does not check that the resolution is right.** `contradictions_resolved` counts witnesses with `resolved = True`. With part of the corpus read, a conflicting report that cites the other one wins by back-reference before the real resolver is read. R5-6, 45% budget, mean per instance:

| Strategy | held-out reported | correct | wrong | held-out 2 reported | correct | wrong |
|---|---|---|---|---|---|---|
| `c_q_active` | 1.47 | **1.00** | 0.47 (32%) | 2.13 | **1.83** | 0.30 (14%) |
| `tfidf_novelty` | 1.53 | **1.37** | 0.17 (11%) | 1.73 | 1.70 | 0.03 (2%) |
| `longest_first` | 1.53 | 1.07 | 0.47 (30%) | 1.70 | 1.63 | 0.07 (4%) |
| `sequential` | 0.97 | 0.63 | 0.33 (34%) | 1.40 | 1.20 | 0.20 (14%) |

| `c_q_active` vs | held-out 2, as published | held-out 2, correct only | held-out, as published | held-out, correct only |
|---|---|---|---|---|
| `tfidf_novelty` | +0.40, p = 0.021 | +0.13, **p = 0.45** | −0.07, p = 1 | −0.37, p = 0.11 |
| `longest_first` | +0.43, p = 0.021 | +0.20, **p = 0.45** | −0.07, p = 1 | −0.07, p = 0.78 |
| `sequential` | +0.73, p = 0.004 | +0.63, p = 0.008 | +0.50, p = 0.045 | +0.37, **p = 0.24** |
| `random` | +1.20, p < 0.001 | +1.03, p < 0.001 | +0.47, p = 0.038 | +0.30, **p = 0.22** |

- The noise-avoidance result (Table 4, boilerplate columns) is not affected and still stands.
- A full read resolves only 1.90 / 2.70 of 4 contradictions, all correctly. The explorer never uses dates, because it calls `analyze` with `prefer_latest=False`.

**(b) The test suite evaluates the agents on the held-out seeds before the freeze.**
- `tests/…:891,937,987,1023,1122` generate held-out instances with seeds 1000–1009, which are part of the evaluation range 1000–1029.
- Several pass bars compare against results on those seeds, for example `cues_hits >= 0.70 * base_hits and cues_wrong <= base_wrong + 4` (`:1016`).
- The suite has to pass before the pre-registration commit, so the implementer sees held-out behaviour first. The thresholds really are dev-tuned. Design choices can't be shown to be.
- No evidence was found that a choice was actually tuned this way. The protocol just can't rule it out.

### X6 — The headline ranking (MEDIUM)

Paired over seeds, from the published archives (R5-7):

| fisher_rao minus | held-out | held-out 2 |
|---|---|---|
| logtoku | +0.67 pp [+0.17, +1.33] | +0.67 pp [+0.00, +1.50] |
| committee_plus_sheaf | +0.67 pp [−1.00, +2.33] | +2.83 pp [+0.33, +5.17] |
| entropy_only trajectory **+ EU gate** | +0.17 pp [+0.00, +0.50] | +0.67 pp [+0.00, +1.50] |

- +0.67 pp is 520 vs 516 correct answers of 600.
- The ten pre-registered contrasts don't include fisher_rao vs logtoku. The ten were chosen around `c_q_hybrid_curiosity`, which finishes well behind.
- `entropy_only_rag` uses plain cosine retrieval. Give its trajectories the EU gate and it nearly matches fisher_rao. The supported conclusion is "the dev-tuned EU gate helps", not "Fisher–Rao retrieval helps".
- Swapping the dates of the two *true* link documents, which carries no information about the answer, moves committee_plus_sheaf by −7.5 pp on held-out (R5-2, `tt_flip`). Differences below 1 pp are smaller than this sensitivity to irrelevant text.
- For fisher_rao, the repo's own two-way CI for EU − H includes 0 on both splits. The README table shows this. The heading in `LESSONS_LEARNED.md` ("EU Beats Total Entropy") does not.

### X7 — Back-reference: what is left (LOW)

- Counts over the 90 generated contradiction corpora (R5-1): 190 of 360 resolvers cite every rival value; 0 of 894 other documents do. No other document ever cites the correct value.
- So once all documents are read, a back-reference can only help the resolver.
- The effect is modest: if echoes dated after the resolver also list its value, accuracy drops by 5 and 10 points, and wrong answers rise by 10 and 15.
- The appended sentences ("Parallel check:", "Earlier check:", "Sheet also notes") are identical in all three splits, so this part of the text is not split-disjoint. The agent does not use them.

### X8 — Docs (LOW)

See §4. The public release notes repeat the `fc_flip` wording, so correct it there too.

### X9 — Code and test gaps (LOW)

- **Energy without contradictions.** `analyze` skips `linked_to` groups (`auditor.py:1165`), but `coboundary_energy` does not (`:1141–1152`). Full reads of `clean_multihop` give 0 contradictions and energy above 0 in 5/30 and 4/30 instances.
- **Names of several words.** `_ENTITY_RE` needs inner capitals or a digit. For "What latency did Helios Protocol achieve?" (the README's CLI example), the question is split into "Helios" and "Protocol", the value is found but not linked, and EU is 0.332 against a threshold of 0.33. The same document and question with "HeliosNet12" gives EU 0.221 and an answer (scratch check).
- **The regex test** skips 17 named patterns, and does not see inline regexes or the `_LINK_PREDICATES` and `_KNOWN_PREDICATES` lists.
- **The extractor imports the benchmark.** `_learn_dev_metric_unit_map` generates synthetic dev corpora the first time a user's document is parsed. The result is a fixed map of 7 metrics. Store it as data.

---

## 4. Claims table

| Where | Claim | Status |
|---|---|---|
| README:59, `ADVERSARIAL_AUDIT.md`:17 | Undirected links "traversed from the question root entity with zero verb lists" | ✅ True, and it transfers to unseen wording (R5-8). ⚠️ Not stated: any two-entity sentence is a link, including negated ones (X1) |
| README:59 | Multi-quantity clauses select the target measurement | ⚠️ True for "At 50% load, …". False for "from A to B" (34% macro) and for "1,250 ms" (X4) |
| README:60 | "Unseparated conflicts remain unresolved and trigger abstention" | ⚠️ Often true. Exceptions: 1-vs-1 link ties answered wrongly (30 and 24 of 90), and the fallback at `rag_agent.py:788` (X2, X3) |
| README:60, `ADVERSARIAL_AUDIT.md`:18 | Back-references decorrelated from role | ⚠️ True for "cites any rival". "Cites every rival" is still resolver-only (X7) |
| README:61 | "independent corroborating document" makes the true link identifiable | ⚠️ Accurate, and it is the defect: 2 vs 1 in 270/270, and verbatim copies count as independent (X2) |
| README:61,155, `ADVERSARIAL_AUDIT.md`:19, release notes | `fc_flip` is "invariant", "0.0 pp shift on Held-Out" | ⚠️ True on held-out. On held-out 2 the same table implies **−6.7 pp** (76.7 → 70.0) for fisher_rao and **−7.5 pp** for logtoku. Not mentioned |
| README Table 1, release notes | "Wrong Ans" | ❌ Counts answerable questions only, with no note. entropy_only 50 / 43 is really **110 / 104**; iterative_bm25 157 / 155 is **277 / 275**; fixed_topk 132 / 112 is **252 / 232**. Table 3 counts all questions, so the two tables disagree |
| README Table 3 | "(ok / abst / wrong)" | ⚠️ In the macro row, correct abstentions are counted as both ok and abstain (522 + 164 + 34 = 720 for n = 600) |
| README Table 4 | Held-out `longest_first` 1.40, `sequential` 1.07, `random` 0.90 | ❌ `auditor_benchmark.json` and the rerun give **1.53, 0.97, 1.00**. `longest_first` is above `c_q_active` (1.47), not below it |
| README:174 | "`c_q_active` beats all 5 baselines on Held-Out 2 (p ≤ 0.021)" | ❌ for correct resolutions: p = 0.45 against `tfidf_novelty` and `longest_first` (X5a) |
| README:174, `LESSONS_LEARNED.md`:12 | `c_q_active` halves boilerplate reading | ✅ Reproduced |
| README:107–108 | fisher_rao vs logtoku gap is +0.7 / +0.6 pp, caused by stopping depth | ✅ Accurate (+0.67 on both). ⚠️ "#1 RAG Policy" in the release notes needs "not pre-registered, 4 questions of 600" (X6) |
| `LESSONS_LEARNED.md`:17 | "EU Beats Total Entropy" | ⚠️ Supported for logtoku and committee. For fisher_rao and entropy_only the two-way CI includes 0 |
| README:126 and limitations note | Copy-echo detection misses unseen wording | ✅ Accurate and well stated. Both held-back echo families confirm it: 54.2 / 66.7% |
| README:86–88, `manifest.json` | Clean pre-registered commit; reproducible | ✅ Verified |
| README:192 | CLI example | ⚠️ Can abstain on a document that states the answer (X9) |
| README Table 1b, Table 2, `perturbation_probes.json` | Values shown | ✅ Match the JSON where checked |

---

## 5. Action plan (priority order, each with a regression test)

| # | Action | Files | Regression test |
|---|---|---|---|
| **W1** | **Make links precise** (X1). <br>(a) Never add a claim with negative polarity to the link graph. <br>(b) Keep undirected edges only as *candidates*. Prefer the direction that reaches a value without passing through a second consumer, and don't let a chain pass through another system named in the question. <br>(c) In comparisons, prefer the *nearest* value, not the deepest, and never use one that the other system reaches by a shorter path. <br>(d) Treat a two-entity sentence with no evidence of dependency as a weak link. It must not override a link supported by the surrounding document, and must not count as corroboration. <br>(e) Add to the generator, on **all** splits: negated links, co-mentions without a metric word, and shared components. Use different wordings per split. | `auditor.py:689–702`, `rag_agent.py:498–560,676–710`, `benchmark.py` | `test_comention_does_not_change_answer`: adding a neutral sentence that names both compared systems changes accuracy by ≤ 5 pp. `test_negated_link_ignored`. `test_shared_component`: a second consumer with its own value changes accuracy by ≤ 5 pp |
| **W2** | **Make corroboration mean independence** (X2). <br>(a) Collapse near-duplicate documents (for example by shingle overlap) before counting. <br>(b) Generator: draw the number of documents for the true and the false link independently (1–3 each), and include copies. Where nothing separates them, score abstention as correct. <br>(c) Check that a 1-vs-1 tie that was actually read gives EU above the tuned threshold. | `rag_agent.py:506,529–537,840–850`, `benchmark.py:1000–1190` | `test_duplicate_doc_adds_no_support`: a verbatim copy changes no belief state. `test_corroboration_not_label`: a classifier on document-count difference scores AUROC ≤ 0.65 |
| **W3** | **Give supersession a direction** (X3). Decide from grammar whether the document supersedes or *is* superseded (passive without "by this", or a past participle after the claim's own subject). If it can't be decided, give no credit. Never let the cue turn off copy detection. Remove the fallback at `rag_agent.py:788` when a conflict is unresolved. | `auditor.py:724–731,758,1085–1089`, `rag_agent.py:788` | `test_marked_superseded_never_wins`: marking the older report or the echo as superseded must not increase wrong answers on any split |
| **W4** | **Parse numbers correctly** (X4). Use one numeric parser for both extractors: decimals, thousands separators, ranges. Cut structured values at the end of the measurement. For two values with the same unit, store both, or none, unless the sentence says which is current. Put decimals, separators and before/after values in the generator. | `auditor.py:208–327,361–400,496,545–610` | `test_number_formats`: for every dev value form, `12.5`, `1,250` and `0.75` round-trip exactly. `test_from_to`: never returns the earlier value as the only claim |
| **W5** | **Fix the auditor metric** (X5a). Report correct, wrong and unresolved separately, and base the contrasts on correct resolutions. In the explorer, don't call a conflict resolved by back-reference alone while related documents are unread. | `run_benchmark.py:200–245`, `auditor.py:1413–1600` | `test_resolution_correctness_reported`: correct + wrong = resolved, with the resolver taken from generator metadata at evaluation time only |
| **W6** | **Keep held-out data out of the tests** (X5b). Run behavioural tests on dev, or on a separate smoke range (e.g. seeds 5000+) with separate templates. Leave only structural generator checks on held-out. | `tests/` | `test_no_heldout_eval_in_tests`: no agent call uses seeds 1000–1029 or 2000–2029 |
| **W7** | **Pre-register the comparison you headline** (X6). Add fisher_rao vs logtoku, and fisher_rao vs entropy_only + EU gate. Report sensitivity to irrelevant edits (`tt_flip`) next to the ranking. | `benchmark.py:61–80`, `analysis.py` | existing contrast tests, extended |
| **W8** | **Correct the docs and release notes** (X8, §4): the three Table 4 cells, the "Wrong Ans" definition, the Table 3 macro counts and `fc_flip` on held-out 2. Generate the tables from the JSON with a script. | README, `LESSONS_LEARNED.md`, release notes | `test_readme_tables_match_json` |
| **W9** | **Small fixes** (X7, X9): skip links in `coboundary_energy`; support names of several words; store the unit map as data; let non-resolvers cite the correct value where the dates allow it; test "cites every rival". | `auditor.py`, `rag_agent.py`, `benchmark.py`, `tests/` | energy = 0 whenever no contradiction is found; the README CLI example answers on a one-document corpus |
| **W10** | **Keep the process.** Add the Round-5 family's hash (§7) to the next `preregistration.json`, next to the Round-4 one. | — | existing tests |

**Expected effect:**
- W1e, W2b and W4 will lower the published numbers at first, because the benchmark will contain the sentences that break the agent. That is the point.
- If only W1a, W1c, W3 and W4 are done, most of the *wrong* answers above should become correct answers or abstentions with no benchmark change.

---

## 6. Appendix A — reproduction script (`audit_repro_r5.py`)

Save outside the repo, then from the repo root run `.venv/bin/python -I -B /path/to/audit_repro_r5.py`. Set `PROCS` to your core count. To run faster, start sections as separate processes, for example `… audit_repro_r5.py 3` and `… audit_repro_r5.py 0 1 2`. R5-8 runs only when `ECNLP_SEALED_R4` / `ECNLP_SEALED_R5` point at the auditor-held files.

```python
"""Round-5 adversarial audit reproduction for epistemic-curiosity-nlp v0.5.0 (code e035ba1).

Run from the repo root, with this file saved OUTSIDE the repo:
    .venv/bin/python -I -B /path/to/audit_repro_r5.py
Optional: ECNLP_SEALED_R4=/path/sealed_r4.py and ECNLP_SEALED_R5=/path/sealed_r5.py run R5-8
(auditor-held wordings; SHA-256 in section 7). PROCS sets the process count (default 24).
Arguments select sections, e.g. "... audit_repro_r5.py 0 3 5"; no argument runs all of them.
Nothing in the repo is modified: all perturbations are in-process monkeypatches or added/edited Document copies.
"""
import dataclasses, gzip, importlib.util, inspect, json, os, pathlib, re, sys
from collections import Counter, defaultdict
from multiprocessing import Pool

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"): os.environ[_v] = "1"  # one BLAS thread per worker
import numpy as np
from scipy import stats

from epistemic_curiosity_nlp import auditor as au
from epistemic_curiosity_nlp import benchmark as bm
from epistemic_curiosity_nlp import rag_agent as ra
from epistemic_curiosity_nlp.analysis import adjust_pvalues
from epistemic_curiosity_nlp.auditor import ActiveCorpusExplorer, SheafConsistencyAuditor, extract_claims
from epistemic_curiosity_nlp.thresholds import load_preregistered_thresholds, tune_single_threshold_on_dev
from epistemic_curiosity_nlp.types import Document

ROOT = pathlib.Path.cwd()
TH = load_preregistered_thresholds(ROOT / "preregistration.json")  # frozen, pre-registered thresholds
PROCS = int(os.environ.get("PROCS", "24"))
OFF = {"dev": 0, "heldout": 1000, "heldout2": 2000}
HO = ("heldout", "heldout2")
M = ("fisher_rao_retrieval_rag", "committee_plus_sheaf", "logtoku_dirichlet_rag", "entropy_only_rag")
REG = bm.REGIMES
ORIG = {s: dict(LINK=getattr(bm, f"LINK_FORMS_{s.upper()}"), VAL=getattr(bm, f"VALUE_FORMS_{s.upper()}"),
                FAM={k: tuple(v) for k, v in getattr(bm, f"TEMPLATE_FAMILIES_{s.upper()}").items()}) for s in OFF}
ORIG_FMT, ORIG_VC, ORIG_BELIEF = bm._format_metric, bm._format_value_claim, ra._compute_belief_state
au._learn_dev_metric_unit_map()  # learn the DEV unit map once, before any template is changed


def _load(env):
    if not os.environ.get(env): return None
    spec = importlib.util.spec_from_file_location(env.lower(), os.environ[env])
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod


S4, S5 = _load("ECNLP_SEALED_R4"), _load("ECNLP_SEALED_R5")

# Ablation: same belief code, but links followed only from subject to object (DEV link forms all have the root as subject).
_src = inspect.getsource(ORIG_BELIEF)
_cut = "            if s_key not in link_adj[v_key]:\n                link_adj[v_key].append(s_key)\n"
assert _src.count(_cut) == 1
_ns = dict(vars(ra)); exec("from __future__ import annotations\n" + _src.replace(_cut, ""), _ns)
DIRECTED_BELIEF = _ns["_compute_belief_state"]


# ------------------------------------------------------------------ harness
def _alt(val):
    """A different number with the same unit as `val` (25% higher; for years, 3 earlier)."""
    m = re.match(r"([\d.]+)(.*)", val); n = float(m.group(1))
    if not m.group(2).strip(): return str(int(n) - 3)
    a = n * 1.25 if m.group(2).strip() != "%" else n - 12
    return f"{int(round(a))}{m.group(2)}"


def _vc_alt(split, idx, bridge, pred, val):
    forms = getattr(bm, f"VALUE_FORMS_{split.upper()}")
    return forms[idx % len(forms)].format(bridge=bridge, pred=pred, val=val, alt=_alt(val))


def _fmt_decimal(pred, unit, val):
    if pred == "year": return ORIG_FMT(pred, unit, val)
    s = f"{val}.5%" if unit == "%" else f"{val}.5 {unit}"
    return s, (s.replace(" ", ""), f"{val}.5")


def setup(split, mode):
    U = split.upper(); o = ORIG[split]
    setattr(bm, f"LINK_FORMS_{U}", o["LINK"]); setattr(bm, f"VALUE_FORMS_{U}", o["VAL"])
    bm._format_metric, bm._format_value_claim, ra._compute_belief_state = ORIG_FMT, ORIG_VC, ORIG_BELIEF
    fam = dict(o["FAM"]); parts = mode.split("+")
    for p in parts:
        if p == "decimal": bm._format_metric = _fmt_decimal
        elif p == "directed": ra._compute_belief_state = DIRECTED_BELIEF
        elif p == "val_fromto":
            bm._format_value_claim = _vc_alt
            setattr(bm, f"VALUE_FORMS_{U}", ("{bridge} moved {pred} from {alt} to {val}.",) * 4)
        elif p == "S4_link": setattr(bm, f"LINK_FORMS_{U}", S4.LINK_D)
        elif p == "S4_val": setattr(bm, f"VALUE_FORMS_{U}", S4.VAL_D)
        elif p == "S4_echo": fam["non_resolving_echo"] = S4.ECHO_D
        elif p == "S5_link": setattr(bm, f"LINK_FORMS_{U}", S5.LINK_E)
        elif p == "S5_val": bm._format_value_claim = _vc_alt; setattr(bm, f"VALUE_FORMS_{U}", S5.VAL_E)
        elif p == "S5_echo": fam["non_resolving_echo"] = S5.ECHO_E
    d = getattr(bm, f"TEMPLATE_FAMILIES_{U}"); d.clear(); d.update(fam)


DATE_RE = re.compile(r"(Dated \d{4}-\d{2}-\d{2}\.|Recorded on [A-Z][a-z]+ \d{2}, \d{4}\.|Logged \d{2} [A-Z][a-z]{2} \d{4}\.|Filed \d{4}/\d{2}/\d{2}\.)")


def _with(doc, text): return dataclasses.replace(doc, text=text, tokens=len(text.split()))


def _value_entity(docs, q):
    """(bridge that carries the gold value, predicate, gold) for a non-comparison chain query."""
    for d in docs:
        if d.kind == "evidence" and d.metadata.get("value") == q.gold_answer and d.doc_id in q.required_doc_ids:
            return d.metadata["bridge"], d.metadata["predicate"], q.gold_answer
    return None


def perturb(split, seed, docs, qs, mode):
    parts = set(mode.split("+")); rng = np.random.default_rng(seed + 55); docs = list(docs); n = [0]
    bg = ORIG[split]["FAM"]["background"]

    def add(claim, kind="background"):  # claim + date + an entity-free background filler from the same split
        t = bm._clean_spaces(bg[int(rng.integers(0, 4))].format(claim=claim, date_clause=bm._format_date_clause(rng, bm._sample_date(rng, 2024, 1, 11))))
        docs.append(Document(f"doc_{900 + n[0]}", f"Archive Record {900 + n[0]}", t, len(t.split()), kind=kind)); n[0] += 1

    link = lambda a, b: bm._format_link_claim(split, int(rng.integers(0, 4)), a, b)
    val = lambda b, p, v: bm._format_value_claim(split, int(rng.integers(0, 4)), b, p, v)
    chain = [(q, *_value_entity(docs, q)) for q in qs if q.query_type in ("inference", "temporal") and _value_entity(docs, q)]
    for i, (q, b, pred, gold) in enumerate(chain):
        root, X, R2 = q.seed_entities[0], f"QuorvaCore{41 + i}", f"QuorvaNet{61 + i}"
        other = _alt(gold)
        if "ctrl_add" in parts: add(link(R2, X)); add(val(X, pred, other))                     # unrelated pair: control
        if "shared_bridge" in parts: add(link(R2, b)); add(val(R2, pred, other))               # a second consumer of the same component
        if "neg_link" in parts: add(f"{root} does not use {X}."); add(val(X, pred, other))
        if "neg_link2" in parts:
            add(f"{root} does not use {X}."); add(f"{root} no longer runs on {X}."); add(val(X, pred, other))
        if "comention" in parts: add(f"{root} was benchmarked alongside {X}."); add(val(X, pred, other))
        if "replaced" in parts: add(f"{root} replaced {X} last spring."); add(val(X, pred, other))
    for i, q in enumerate(q for q in qs if q.query_type == "comparison"):
        a, b = q.seed_entities
        if "cmp_ctrl" in parts: add(f"{a} shares a rack row with QuorvaNet{81 + i}.")
        if "cmp_mention" in parts: add(f"{a} shares a rack row with {b}.")
    # --- lexical-decoy corroboration probes
    fl = [d for d in docs if d.metadata.get("false_chain") and "wrong_value" not in d.metadata]
    if "corrob_removed" in parts or "corrob_moved" in parts: docs = [d for d in docs if not d.metadata.get("corroboration")]
    if "fc_dup" in parts or "corrob_moved" in parts:       # the false-link document is present twice, verbatim
        for d in fl:
            docs.append(dataclasses.replace(d, doc_id=f"doc_{900 + n[0]}", title=f"Archive Record {900 + n[0]}")); n[0] += 1
    if "true_dup" in parts:                                 # the true-link document is present a third time, verbatim
        for d in [d for d in docs if d.metadata.get("corroboration")]:
            docs.append(dataclasses.replace(d, doc_id=f"doc_{900 + n[0]}", title=f"Archive Record {900 + n[0]}")); n[0] += 1
    if "fc_flip" in parts or "tt_flip" in parts:            # swap one date: false<->true link, or true<->corroborating true link (control)
        t1 = {d.metadata["root"]: d for d in docs if d.metadata.get("hop") == 1 and not d.metadata.get("corroboration")}
        other = fl if "fc_flip" in parts else [d for d in docs if d.metadata.get("corroboration")]
        new = {}
        for d in other:
            t = t1.get(d.metadata.get("target_root") or d.metadata.get("root")); a, b = DATE_RE.search(d.text), DATE_RE.search(t.text) if t else None
            if a and b: new[d.doc_id] = _with(d, d.text.replace(a.group(0), b.group(0), 1)); new[t.doc_id] = _with(t, t.text.replace(b.group(0), a.group(0), 1))
        docs = [new.get(d.doc_id, d) for d in docs]
    # --- contradiction probes
    byb = defaultdict(dict)
    for d in docs:
        if d.kind == "resolution": byb[d.metadata["bridge"]]["gold"] = d.metadata["value"]
        elif d.kind == "contradiction" and not d.metadata.get("non_resolving"):
            byb[d.metadata["bridge"]].setdefault("c", []).append(d)
    oldest = {min(v["c"], key=lambda d: d.metadata["date"]).doc_id for v in byb.values() if v.get("c")}
    out = []
    for d in docs:
        if "old_superseded" in parts and d.doc_id in oldest: d = _with(d, d.text + " This reading was later superseded.")
        if d.metadata.get("non_resolving"):
            if "echo_superseded" in parts: d = _with(d, d.text + " That figure has since been superseded.")
            if "echo_cites_gold" in parts: d = _with(d, d.text + f" The same binder also lists {byb[d.metadata['bridge']]['gold']}.")
        out.append(d)
    if "no_latest" in parts: qs = [dataclasses.replace(q, question=q.question.replace("latest measured ", "")) for q in qs]
    return out, qs


def _rag_job(a):
    split, regime, seed, mode = a
    setup(split, mode)
    docs, qs = bm.generate_benchmark_instance(regime, seed, 4, template_split=split)
    docs, qs = perturb(split, seed, docs, qs, mode)
    idx = ra.HybridFisherRaoIndex(docs, seed=seed); out = []
    for m in M:
        for q in qs:
            idx.reset_online_state()
            r = ra.run_rag_episode(m, docs, q, seed, max_steps=5, token_budget=1200, index=idx, thresholds=TH)
            out.append((m, regime, q.query_type, int(r.calibrated_correct), int(r.abstained), int(r.wrong_answered)))
    return out


def rag(split, mode, regimes=REG, qt=None):
    o = OFF[split]
    with Pool(PROCS) as p:
        rows = [x for part in p.map(_rag_job, [(split, g, s, mode) for g in regimes for s in range(o, o + 30)]) for x in part]
    t = defaultdict(lambda: np.zeros(4, int))
    for m, g, k, c, ab, w in rows:
        if qt and k not in qt: continue
        for col in (g, "macro"): t[(m, col)] += (c, int(ab and not c), w, 1)
    return t


def line(split, mode, t, cols):
    for m in M:
        print(f"    {split:8s} {mode:22s} {m[:20]:20s} " + "  ".join(
            f"{c[:10]}={100 * t[(m, c)][0] / t[(m, c)][3]:5.1f} ({t[(m, c)][0]}/{t[(m, c)][1]}/{t[(m, c)][2]})" for c in cols))


CHAIN = ("inference", "temporal")


# ------------------------------------------------------------------ experiments
def r5_1_labels():
    print("\n=== R5-1  Is corroboration / back-reference still a label?  (30 seeds per split) ===")
    for s in OFF:
        setup(s, "base"); tr, fa, other = Counter(), Counter(), Counter(); j = Counter(); cited_gold = Counter()
        for seed in range(OFF[s], OFF[s] + 30):
            docs, qs = bm.generate_benchmark_instance("lexical_decoy_trap", seed, 4, template_split=s)
            for q in qs:
                if q.query_type == "comparison": continue
                r = q.seed_entities[0]
                tr[sum(d.kind == "evidence" and d.metadata.get("root") == r for d in docs)] += 1
                fa[sum(bool(d.metadata.get("false_chain")) and "wrong_value" not in d.metadata and d.metadata["target_root"] == r for d in docs)] += 1
            docs, _ = bm.generate_benchmark_instance("contradiction_audit", seed, 4, template_split=s)
            g = defaultdict(list)
            for d in docs:
                if d.kind in ("contradiction", "resolution"): g[d.metadata["bridge"]].append(d)
            for ds in g.values():
                gold = next(d.metadata["value"] for d in ds if d.kind == "resolution"); allv = {d.metadata["value"] for d in ds}
                for d in ds:
                    body = d.text.split(".", 1)[1]
                    cites = {v for v in allv - {d.metadata["value"]} if re.search(rf"(?<![\d.]){re.escape(v)}(?!\w)", body)}
                    role = "resolver" if d.kind == "resolution" else "non-resolver"
                    j[(role, "cites every rival" if cites == allv - {d.metadata["value"]} else "does not")] += 1
                    if role == "non-resolver": cited_gold[gold in cites] += 1
        print(f"  {s:8s} docs stating the TRUE root link per query: {dict(tr)} | docs stating the FALSE link: {dict(fa)}")
        print(f"  {s:8s} {dict(j)} | non-resolver cites the gold value: {dict(cited_gold)}")


def r5_2_corroboration():
    print("\n=== R5-2  Corroboration probes, lexical_decoy_trap chain queries (ok/abstain/wrong of 90) ===")
    for s in HO:
        for mode in ("base", "true_dup", "corrob_removed", "fc_dup", "corrob_moved"):
            line(s, mode, rag(s, mode, ("lexical_decoy_trap",), CHAIN), ("lexical_decoy_trap",))


    print("  Date-swap 'invariance', whole regime (n=120): fc_flip swaps false/true link dates; tt_flip swaps the dates of the two TRUE link documents (control)")
    for s in HO:
        for mode in ("base", "fc_flip", "tt_flip"): line(s, mode, rag(s, mode, ("lexical_decoy_trap",)), ("lexical_decoy_trap",))


def r5_3_links():
    print("\n=== R5-3  Undirected, polarity-blind links, clean_multihop (chain queries n=90; comparison queries n=30) ===")
    for s in HO:
        for mode in ("base", "ctrl_add", "shared_bridge", "neg_link", "neg_link2", "comention", "replaced"):
            line(s, mode, rag(s, mode, ("clean_multihop",), CHAIN), ("clean_multihop",))
        for mode in ("cmp_ctrl", "cmp_mention"):
            line(s, mode, rag(s, mode, ("clean_multihop",), ("comparison",)), ("clean_multihop",))
    print("  DEV ablation: same code with links followed subject->object only (all DEV link forms have the root as subject)")
    for mode in ("shared_bridge", "directed+shared_bridge", "neg_link2", "directed+neg_link2"):
        line("dev", mode, rag("dev", mode, ("clean_multihop",), CHAIN), ("clean_multihop",))
    for mode in ("cmp_mention", "directed+cmp_mention"):
        line("dev", mode, rag("dev", mode, ("clean_multihop",), ("comparison",)), ("clean_multihop",))
    T = ["OrionNet12 uses VexaCore34.", "LyraNet20 uses NovaChip55.", "VexaCore34 reported latency of 20 ms.", "NovaChip55 reported latency of 90 ms."]
    for extra in ([], ["OrionNet12 shares a rack row with LyraNet20."]):
        cl = [c for i, t in enumerate(T + extra) for c in extract_claims(Document(f"d{i}", "Archive Record 001", t, 9))]
        st = ORIG_BELIEF(ra._parse_question("Which system has lower latency: OrionNet12 or LyraNet20?"), cl, SheafConsistencyAuditor())
        print(f"    minimal comparison (true answer OrionNet12: 20 ms vs 90 ms), extra sentence {extra}: answer={st.best_candidate} EU={st.epistemic:.3f}")


def r5_4_values():
    print("\n=== R5-4  Value extraction: single sentences, then generator-level probes ===")
    for s in ("VexaCore34 reported latency of 12.5 ms.", "The latency of VexaCore34 is 12.5 ms.", "VexaCore34's accuracy was 94.5%.",
              "For VexaCore34, latency reached 12.5 ms.", "Latency for VexaCore34 was 1,250 ms.", "VexaCore34 cut latency from 40 ms to 12 ms.",
              "VexaCore34 measured accuracy of 94%, up from 88%.", "OrionNet12 uses VexaCore34 for inference.", "OrionNet12 does not use VexaCore34.",
              "OrionNet12 replaced VexaCore34 last spring.", "OrionNet12 was migrated away from VexaCore34."):
        print(f"    {s:52s} -> {[(c.subject, c.predicate, c.value, c.polarity) for c in extract_claims(Document('d', 'Archive Record 001', s, 9))]}")
    docs = [Document(f"d{i}", "Archive Record 001", t, 12) for i, t in enumerate((
        "OrionNet12 uses VexaCore34. Dated 2024-02-01.", "VexaCore34 reported latency of 12.5 ms. Dated 2024-03-01.",
        "VexaCore34 reported latency of 90 ms. Dated 2024-01-05. This reading was later superseded."))]
    u = ra.compute_belief_uncertainty_for_claims("What is the latency of the subsystem used by OrionNet12?", docs)
    print(f"    three-document corpus (current value 12.5 ms; 90 ms marked 'later superseded'): answer={u.best_candidate!r} EU={u.epistemic:.3f} (abstain threshold {TH.abstain_threshold_for(M[0])})")
    for s in OFF: line(s, "decimal", rag(s, "decimal", REG), ("clean_multihop", "contradiction_audit", "macro"))
    for s in HO: line(s, "val_fromto", rag(s, "val_fromto", REG), ("clean_multihop", "contradiction_audit", "macro"))


def r5_5_resolution():
    print("\n=== R5-5  Condorcet resolution probes, contradiction_audit (ok/abstain/wrong of 120) ===")
    for s in OFF:
        for mode in ("base", "old_superseded", "echo_superseded", "echo_cites_gold", "no_latest"):
            line(s, mode, rag(s, mode, ("contradiction_audit",)), ("contradiction_audit",))


def _aud_job(a):
    split, seed, strat, frac = a
    setup(split, "base"); docs, qs = bm.generate_benchmark_instance("contradiction_audit", seed, 4, template_split=split)
    kind = {d.doc_id: d.kind for d in docs}; tot = sum(d.tokens for d in docs)
    r = ActiveCorpusExplorer(docs, seed=seed).explore(token_budget=max(120, round(tot * frac)) + (10 if frac == 1 else 0), strategy=strat)
    ok = sum(w["resolved"] and kind[w["resolution_doc_id"]] == "resolution" for w in r["contradiction_witnesses"])
    return r["contradictions_resolved"], ok, len(r["contradiction_witnesses"])


def _energy_job(a):
    split, seed = a; setup(split, "base"); docs, _ = bm.generate_benchmark_instance("clean_multihop", seed, 4, template_split=split)
    r = ActiveCorpusExplorer(docs, seed=seed).explore(token_budget=10**9, strategy="sequential")
    return r["contradictions_found"], r["coboundary_energy"]


def r5_6_auditor():
    print("\n=== R5-6  README Table 4 'Resolved H1' counts wrong resolutions (mean per instance, 30 seeds) ===")
    for s in HO:
        X = {}
        for frac in (0.45, 1.0):
            for strat in (("c_q_active", "tfidf_novelty", "longest_first", "sequential", "random", "shortest_first") if frac < 1 else ("sequential",)):
                with Pool(PROCS) as p: x = np.array(p.map(_aud_job, [(s, k, strat, frac) for k in range(OFF[s], OFF[s] + 30)]))
                if frac < 1: X[strat] = x
                print(f"    {s:8s} budget={frac:4.2f} {strat:15s} reported resolved={x[:, 0].mean():.2f}  resolved to the true resolver={x[:, 1].mean():.2f}  "
                      f"resolved to a WRONG document={(x[:, 0] - x[:, 1]).mean():.2f} ({100 * (x[:, 0] - x[:, 1]).sum() / max(1, x[:, 0].sum()):.0f}%)  found={x[:, 2].mean():.2f}")
        B = [b for b in X if b != "c_q_active"]
        for col, tag in ((0, "as published"), (1, "true resolver only")):
            pv = [1.0 if np.allclose(X["c_q_active"][:, col], X[b][:, col]) else float(stats.wilcoxon(X["c_q_active"][:, col], X[b][:, col]).pvalue) for b in B]
            print(f"    {s:8s} c_q_active vs baselines, {tag:18s} (mean diff, Holm p): " + ", ".join(f"{b}={(X['c_q_active'][:, col] - X[b][:, col]).mean():+.2f} (p={q:.3g})" for b, q in zip(B, adjust_pvalues(pv)["holm"])))
        with Pool(PROCS) as p: e = np.array(p.map(_energy_job, [(s, k) for k in range(OFF[s], OFF[s] + 30)]))
        print(f"    {s:8s} clean_multihop full read: contradictions found={e[:, 0].sum():.0f}, mean coboundary_energy={e[:, 1].mean():.3f}, instances with energy>0: {(e[:, 1] > 1e-9).sum()}/30")


def r5_7_stats():
    print("\n=== R5-7  Published archives: does the ranking survive a paired test, and what does the gate explain? ===")
    R = ROOT / "results"; L = lambda s: [json.loads(x) for x in gzip.open(R / f"runs_{s}.jsonl.gz", "rt")]
    dev, rng = L("dev"), np.random.default_rng(0)
    th = {m: tune_single_threshold_on_dev([r for r in dev if r["method"] == m], "final_epistemic")[0] for m in M}
    A = {s: L(s) for s in HO}
    def vec(rs, m, eu):
        v = defaultdict(list)
        for r in rs:
            if r["method"] != m: continue
            if eu:
                ab = r["best_candidate"] is None or r["final_epistemic"] > th[m]
                ok = ab if r["regime"] == "unanswerable_boundary" else (not ab and r["candidate_matches_gold"])
            else: ok = r["calibrated_correct"]
            v[r["seed"]].append(float(ok))
        return np.array([np.mean(v[s]) for s in sorted(v)])
    for s in HO + ("both",):
        rs = A[s] if s != "both" else None
        get = lambda m, eu: vec(rs, m, eu) if rs is not None else np.concatenate([vec(A[x], m, eu) for x in HO])
        f = get(M[0], False)
        for m, eu, tag in ((M[2], False, "logtoku (as published)"), (M[1], False, "committee_plus_sheaf (as published)"), (M[3], True, "entropy_only + EU gate")):
            d = f - get(m, eu); b = d[rng.integers(0, len(d), (10000, len(d)))].mean(1)
            print(f"    {s:8s} fisher_rao - {tag:36s} = {100 * d.mean():+.2f} pp, seed-bootstrap 95% CI [{100 * np.quantile(b, .025):+.2f}, {100 * np.quantile(b, .975):+.2f}]")
    for s in HO:
        t = defaultdict(list)
        for r in A[s]: t[(r["method"], r["regime"])].append(r["calibrated_correct"])
        for m in M: print(f"    {s:8s} {m[:22]:22s} " + " ".join(f"{g[:12]}={100 * np.mean(t[(m, g)]):5.1f}" for g in REG))


    A2 = json.loads((R / "aggregated_summary.json").read_text()); P = json.loads((R / "perturbation_probes.json").read_text())["splits"]
    print("  README Table 1 'Wrong Ans' = answerable questions only; all wrong answers in brackets")
    for s in HO: print(f"    {s:8s} " + ", ".join(f"{m}={o['n_wrong_answerable']} [{o['n_wrong_answered']}]" for m, o in A2[s]["overall_by_method"].items() if o["n_wrong_answerable"] != o["n_wrong_answered"]))
    print("  README Table 3 fc_flip minus the published base accuracy (pp)")
    for s in HO: print(f"    {s:8s} " + ", ".join(f"{m[:18]}={100 * (P[s]['fc_flip'][m]['lexical_decoy_trap']['calibrated_acc'] - A2[s]['by_regime_method']['lexical_decoy_trap'][m]['calibrated_acc']['mean']):+.1f}" for m in M))
    c = P["heldout"]["val_multiquant"][M[0]]["macro"]; print(f"  README Table 3 val_multiquant macro, fisher_rao held-out: ok+abstain+wrong = {c['n_correct'] + c['n_abstained'] + c['n_wrong']} for n = {c['n']}")
    print("  pre-registered contrasts that involve both fisher_rao and logtoku:", [c for c in json.loads((ROOT / "preregistration.json").read_text())["preregistered_contrasts"] if M[0] in c and M[2] in c])


def r5_8_sealed():
    print("\n=== R5-8  Auditor-held wordings (frozen thresholds; hashes in section 7) ===")
    for S, k in ((S4, "S4"), (S5, "S5")):
        if S is None: print(f"    {k}: skipped (set ECNLP_SEALED_R{k[1]})"); continue
        for s in HO:
            for mode in (f"{k}_link", f"{k}_val"): line(s, mode, rag(s, mode), ("clean_multihop", "lexical_decoy_trap", "contradiction_audit", "macro"))
            line(s, f"{k}_echo", rag(s, f"{k}_echo", ("contradiction_audit",)), ("contradiction_audit",))


def r5_0_base():
    print("\n=== R5-0  Harness check: unmodified benchmark with this harness ===")
    for s in HO: line(s, "base", rag(s, "base"), REG + ("macro",))


if __name__ == "__main__":
    ALL = (r5_0_base, r5_1_labels, r5_2_corroboration, r5_3_links, r5_4_values, r5_5_resolution, r5_6_auditor, r5_7_stats, r5_8_sealed)
    for k in (map(int, sys.argv[1:]) if len(sys.argv) > 1 else range(len(ALL))): ALL[k]()
```

---

## 7. Appendix B — reproduction notes and verbatim output (2026-12-31, code `e035ba1`, CPU)

**Stage reproduction** (clean clone at `e035ba1`, in `/tmp`):
- `--stage dev`: about 12 s. The regenerated pre-registration is identical to the committed one except `created_utc`, including `dev_tuning_archive_sha256` 5c913cb7….
- `--stage heldout`: 2 min 32 s. `runs_heldout` 1f2c685e… and `runs_heldout2` e74ccc87… are byte-identical to the published archives. `aggregated_summary.json`, `auditor_benchmark.json`, `budget_sweep.json` and `manifest.json` differ only in time fields.
- `run_perturbation_probes.py`: `perturbation_probes.json` is byte-identical (7b8f0551…).
- `pytest`: 51 passed in 40 s.
- **Disclosure:** the auditor's first attempt at this rerun used a wrong directory name and ran inside the working repository instead of the clone. It was stopped. It had rewritten `preregistration.json` and five files in `results/`. All tracked files were then checked against HEAD by content hash and are identical (the pre-registration was restored from git; the rest regenerated byte for byte). Only file times changed. No result in this report comes from that run.

**Auditor-held families:**
- Round-4 family, `sealed_r4.py`: SHA-256 `a4617ed68d82d9cc3ef0cd9ac8f1300145fd728d260bd8704e5db6116d90c4f4`. This matches `preregistration.json`.
- Round-5 family, `sealed_r5.py`: SHA-256 `e2cbc3ff0d31939b546b4a3186f2f011bb839fa067e1b74ba60e72ad913aa7b0`. It has 4 link forms, 4 value forms (two of them with a second quantity) and 4 copy-echo templates. It was written after reading the v0.5.0 code, before any probe was run on it, and was not changed afterwards.
- Leak check: no 4-word sequence from either family appears in the repo's text files, apart from two common phrases that earlier audit reports had already published in other contexts.
- Limit of the seal: the Round-4 file was stored under the same user account as the implementer's work. No sign of access was found, but it can't be excluded. Keep future families on a separate account or machine.
- The Round-4 R4-7 echo test also removed back-references from the resolver, so its 25.8 / 50.0% can't be compared directly with the 54.2 / 66.7% here.

**Other notes:**
- **Harness check:** R5-0 reproduces the published macro accuracies exactly.
- **Counts:** cells are accuracy % (correct / abstained and not correct / wrong). Chain queries are `inference` and `temporal` questions.
- **Scratch-only checks**, mentioned in the text but not in the script: which link documents had been read in the wrong answers of X2, the count of blocked decoy sentences in X1, and the one-document "Helios Protocol" check of X9.
- The sections were run as six parallel processes (about 50 s in total). Their output is joined here in section order.

```text

=== R5-0  Harness check: unmodified benchmark with this harness ===
    heldout  base                   fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 98.3 (118/0/2)  lexical_de= 70.0 (84/21/15)  contradict= 65.0 (78/23/19)  unanswerab=100.0 (120/0/0)  macro= 86.7 (520/44/36)
    heldout  base                   committee_plus_sheaf clean_mult=100.0 (120/0/0)  boilerplat= 93.3 (112/6/2)  lexical_de= 71.7 (86/19/15)  contradict= 65.0 (78/23/19)  unanswerab=100.0 (120/0/0)  macro= 86.0 (516/48/36)
    heldout  base                   logtoku_dirichlet_ra clean_mult=100.0 (120/0/0)  boilerplat= 98.3 (118/0/2)  lexical_de= 70.8 (85/20/15)  contradict= 60.8 (73/16/31)  unanswerab=100.0 (120/0/0)  macro= 86.0 (516/36/48)
    heldout  base                   entropy_only_rag     clean_mult=100.0 (120/0/0)  boilerplat= 98.3 (118/0/2)  lexical_de= 82.5 (99/0/21)  contradict= 63.3 (76/17/27)  unanswerab= 50.0 (60/0/60)  macro= 78.8 (473/17/110)
    heldout2 base                   fisher_rao_retrieval clean_mult=100.0 (120/0/0)  boilerplat= 97.5 (117/0/3)  lexical_de= 76.7 (92/18/10)  contradict= 70.0 (84/23/13)  unanswerab=100.0 (120/0/0)  macro= 88.8 (533/41/26)
    heldout2 base                   committee_plus_sheaf clean_mult=100.0 (120/0/0)  boilerplat= 96.7 (116/1/3)  lexical_de= 64.2 (77/18/25)  contradict= 70.8 (85/23/12)  unanswerab= 98.3 (118/0/2)  macro= 86.0 (516/42/42)
    heldout2 base                   logtoku_dirichlet_ra clean_mult=100.0 (120/0/0)  boilerplat= 97.5 (117/0/3)  lexical_de= 77.5 (93/17/10)  contradict= 65.8 (79/16/25)  unanswerab=100.0 (120/0/0)  macro= 88.2 (529/33/38)
    heldout2 base                   entropy_only_rag     clean_mult=100.0 (120/0/0)  boilerplat= 97.5 (117/0/3)  lexical_de= 87.5 (105/0/15)  contradict= 68.3 (82/13/25)  unanswerab= 49.2 (59/0/61)  macro= 80.5 (483/13/104)

=== R5-1  Is corroboration / back-reference still a label?  (30 seeds per split) ===
  dev      docs stating the TRUE root link per query: {2: 90} | docs stating the FALSE link: {1: 90}
  dev      {('non-resolver', 'does not'): 298, ('resolver', 'does not'): 53, ('resolver', 'cites every rival'): 67} | non-resolver cites the gold value: {False: 298}
  heldout  docs stating the TRUE root link per query: {2: 90} | docs stating the FALSE link: {1: 90}
  heldout  {('resolver', 'does not'): 63, ('non-resolver', 'does not'): 298, ('resolver', 'cites every rival'): 57} | non-resolver cites the gold value: {False: 298}
  heldout2 docs stating the TRUE root link per query: {2: 90} | docs stating the FALSE link: {1: 90}
  heldout2 {('non-resolver', 'does not'): 298, ('resolver', 'cites every rival'): 66, ('resolver', 'does not'): 54} | non-resolver cites the gold value: {False: 298}

=== R5-2  Corroboration probes, lexical_decoy_trap chain queries (ok/abstain/wrong of 90) ===
    heldout  base                   fisher_rao_retrieval lexical_de= 66.7 (60/21/9)
    heldout  base                   committee_plus_sheaf lexical_de= 70.0 (63/16/11)
    heldout  base                   logtoku_dirichlet_ra lexical_de= 67.8 (61/20/9)
    heldout  base                   entropy_only_rag     lexical_de= 83.3 (75/0/15)
    heldout  true_dup               fisher_rao_retrieval lexical_de= 75.6 (68/13/9)
    heldout  true_dup               committee_plus_sheaf lexical_de= 74.4 (67/14/9)
    heldout  true_dup               logtoku_dirichlet_ra lexical_de= 75.6 (68/13/9)
    heldout  true_dup               entropy_only_rag     lexical_de= 84.4 (76/0/14)
    heldout  corrob_removed         fisher_rao_retrieval lexical_de=  6.7 (6/54/30)
    heldout  corrob_removed         committee_plus_sheaf lexical_de= 30.0 (27/28/35)
    heldout  corrob_removed         logtoku_dirichlet_ra lexical_de=  4.4 (4/54/32)
    heldout  corrob_removed         entropy_only_rag     lexical_de= 28.9 (26/11/53)
    heldout  fc_dup                 fisher_rao_retrieval lexical_de= 30.0 (27/16/47)
    heldout  fc_dup                 committee_plus_sheaf lexical_de= 38.9 (35/14/41)
    heldout  fc_dup                 logtoku_dirichlet_ra lexical_de= 30.0 (27/16/47)
    heldout  fc_dup                 entropy_only_rag     lexical_de= 40.0 (36/4/50)
    heldout  corrob_moved           fisher_rao_retrieval lexical_de=  6.7 (6/4/80)
    heldout  corrob_moved           committee_plus_sheaf lexical_de= 21.1 (19/9/62)
    heldout  corrob_moved           logtoku_dirichlet_ra lexical_de=  6.7 (6/4/80)
    heldout  corrob_moved           entropy_only_rag     lexical_de=  6.7 (6/0/84)
    heldout2 base                   fisher_rao_retrieval lexical_de= 73.3 (66/18/6)
    heldout2 base                   committee_plus_sheaf lexical_de= 68.9 (62/16/12)
    heldout2 base                   logtoku_dirichlet_ra lexical_de= 74.4 (67/17/6)
    heldout2 base                   entropy_only_rag     lexical_de= 87.8 (79/0/11)
    heldout2 true_dup               fisher_rao_retrieval lexical_de= 83.3 (75/8/7)
    heldout2 true_dup               committee_plus_sheaf lexical_de= 70.0 (63/17/10)
    heldout2 true_dup               logtoku_dirichlet_ra lexical_de= 83.3 (75/8/7)
    heldout2 true_dup               entropy_only_rag     lexical_de= 87.8 (79/1/10)
    heldout2 corrob_removed         fisher_rao_retrieval lexical_de= 18.9 (17/49/24)
    heldout2 corrob_removed         committee_plus_sheaf lexical_de= 37.8 (34/36/20)
    heldout2 corrob_removed         logtoku_dirichlet_ra lexical_de= 18.9 (17/49/24)
    heldout2 corrob_removed         entropy_only_rag     lexical_de= 43.3 (39/3/48)
    heldout2 fc_dup                 fisher_rao_retrieval lexical_de= 33.3 (30/18/42)
    heldout2 fc_dup                 committee_plus_sheaf lexical_de= 42.2 (38/18/34)
    heldout2 fc_dup                 logtoku_dirichlet_ra lexical_de= 33.3 (30/18/42)
    heldout2 fc_dup                 entropy_only_rag     lexical_de= 41.1 (37/3/50)
    heldout2 corrob_moved           fisher_rao_retrieval lexical_de=  3.3 (3/3/84)
    heldout2 corrob_moved           committee_plus_sheaf lexical_de= 25.6 (23/7/60)
    heldout2 corrob_moved           logtoku_dirichlet_ra lexical_de=  3.3 (3/3/84)
    heldout2 corrob_moved           entropy_only_rag     lexical_de=  3.3 (3/0/87)
  Date-swap 'invariance', whole regime (n=120): fc_flip swaps false/true link dates; tt_flip swaps the dates of the two TRUE link documents (control)
    heldout  base                   fisher_rao_retrieval lexical_de= 70.0 (84/21/15)
    heldout  base                   committee_plus_sheaf lexical_de= 71.7 (86/19/15)
    heldout  base                   logtoku_dirichlet_ra lexical_de= 70.8 (85/20/15)
    heldout  base                   entropy_only_rag     lexical_de= 82.5 (99/0/21)
    heldout  fc_flip                fisher_rao_retrieval lexical_de= 70.0 (84/23/13)
    heldout  fc_flip                committee_plus_sheaf lexical_de= 69.2 (83/18/19)
    heldout  fc_flip                logtoku_dirichlet_ra lexical_de= 70.0 (84/23/13)
    heldout  fc_flip                entropy_only_rag     lexical_de= 83.3 (100/0/20)
    heldout  tt_flip                fisher_rao_retrieval lexical_de= 70.0 (84/24/12)
    heldout  tt_flip                committee_plus_sheaf lexical_de= 64.2 (77/19/24)
    heldout  tt_flip                logtoku_dirichlet_ra lexical_de= 70.0 (84/24/12)
    heldout  tt_flip                entropy_only_rag     lexical_de= 85.0 (102/0/18)
    heldout2 base                   fisher_rao_retrieval lexical_de= 76.7 (92/18/10)
    heldout2 base                   committee_plus_sheaf lexical_de= 64.2 (77/18/25)
    heldout2 base                   logtoku_dirichlet_ra lexical_de= 77.5 (93/17/10)
    heldout2 base                   entropy_only_rag     lexical_de= 87.5 (105/0/15)
    heldout2 fc_flip                fisher_rao_retrieval lexical_de= 70.0 (84/25/11)
    heldout2 fc_flip                committee_plus_sheaf lexical_de= 61.7 (74/20/26)
    heldout2 fc_flip                logtoku_dirichlet_ra lexical_de= 70.0 (84/24/12)
    heldout2 fc_flip                entropy_only_rag     lexical_de= 85.8 (103/0/17)
    heldout2 tt_flip                fisher_rao_retrieval lexical_de= 76.7 (92/17/11)
    heldout2 tt_flip                committee_plus_sheaf lexical_de= 65.0 (78/21/21)
    heldout2 tt_flip                logtoku_dirichlet_ra lexical_de= 76.7 (92/17/11)
    heldout2 tt_flip                entropy_only_rag     lexical_de= 89.2 (107/0/13)

=== R5-3  Undirected, polarity-blind links, clean_multihop (chain queries n=90; comparison queries n=30) ===
    heldout  base                   fisher_rao_retrieval clean_mult=100.0 (90/0/0)
    heldout  base                   committee_plus_sheaf clean_mult=100.0 (90/0/0)
    heldout  base                   logtoku_dirichlet_ra clean_mult=100.0 (90/0/0)
    heldout  base                   entropy_only_rag     clean_mult=100.0 (90/0/0)
    heldout  ctrl_add               fisher_rao_retrieval clean_mult=100.0 (90/0/0)
    heldout  ctrl_add               committee_plus_sheaf clean_mult=100.0 (90/0/0)
    heldout  ctrl_add               logtoku_dirichlet_ra clean_mult=100.0 (90/0/0)
    heldout  ctrl_add               entropy_only_rag     clean_mult=100.0 (90/0/0)
    heldout  shared_bridge          fisher_rao_retrieval clean_mult= 82.2 (74/5/11)
    heldout  shared_bridge          committee_plus_sheaf clean_mult= 91.1 (82/1/7)
    heldout  shared_bridge          logtoku_dirichlet_ra clean_mult= 82.2 (74/5/11)
    heldout  shared_bridge          entropy_only_rag     clean_mult= 15.6 (14/70/6)
    heldout  neg_link               fisher_rao_retrieval clean_mult= 40.0 (36/52/2)
    heldout  neg_link               committee_plus_sheaf clean_mult= 52.2 (47/34/9)
    heldout  neg_link               logtoku_dirichlet_ra clean_mult= 40.0 (36/52/2)
    heldout  neg_link               entropy_only_rag     clean_mult= 67.8 (61/21/8)
    heldout  neg_link2              fisher_rao_retrieval clean_mult= 21.1 (19/35/36)
    heldout  neg_link2              committee_plus_sheaf clean_mult= 34.4 (31/17/42)
    heldout  neg_link2              logtoku_dirichlet_ra clean_mult= 18.9 (17/37/36)
    heldout  neg_link2              entropy_only_rag     clean_mult= 24.4 (22/2/66)
    heldout  comention              fisher_rao_retrieval clean_mult= 40.0 (36/52/2)
    heldout  comention              committee_plus_sheaf clean_mult= 53.3 (48/35/7)
    heldout  comention              logtoku_dirichlet_ra clean_mult= 40.0 (36/52/2)
    heldout  comention              entropy_only_rag     clean_mult= 67.8 (61/21/8)
    heldout  replaced               fisher_rao_retrieval clean_mult= 47.8 (43/45/2)
    heldout  replaced               committee_plus_sheaf clean_mult= 44.4 (40/43/7)
    heldout  replaced               logtoku_dirichlet_ra clean_mult= 45.6 (41/47/2)
    heldout  replaced               entropy_only_rag     clean_mult= 67.8 (61/21/8)
    heldout  cmp_ctrl               fisher_rao_retrieval clean_mult=100.0 (30/0/0)
    heldout  cmp_ctrl               committee_plus_sheaf clean_mult= 96.7 (29/1/0)
    heldout  cmp_ctrl               logtoku_dirichlet_ra clean_mult=100.0 (30/0/0)
    heldout  cmp_ctrl               entropy_only_rag     clean_mult=100.0 (30/0/0)
    heldout  cmp_mention            fisher_rao_retrieval clean_mult=  6.7 (2/0/28)
    heldout  cmp_mention            committee_plus_sheaf clean_mult= 10.0 (3/0/27)
    heldout  cmp_mention            logtoku_dirichlet_ra clean_mult=  6.7 (2/0/28)
    heldout  cmp_mention            entropy_only_rag     clean_mult=  6.7 (2/0/28)
    heldout2 base                   fisher_rao_retrieval clean_mult=100.0 (90/0/0)
    heldout2 base                   committee_plus_sheaf clean_mult=100.0 (90/0/0)
    heldout2 base                   logtoku_dirichlet_ra clean_mult=100.0 (90/0/0)
    heldout2 base                   entropy_only_rag     clean_mult=100.0 (90/0/0)
    heldout2 ctrl_add               fisher_rao_retrieval clean_mult=100.0 (90/0/0)
    heldout2 ctrl_add               committee_plus_sheaf clean_mult=100.0 (90/0/0)
    heldout2 ctrl_add               logtoku_dirichlet_ra clean_mult=100.0 (90/0/0)
    heldout2 ctrl_add               entropy_only_rag     clean_mult=100.0 (90/0/0)
    heldout2 shared_bridge          fisher_rao_retrieval clean_mult= 72.2 (65/4/21)
    heldout2 shared_bridge          committee_plus_sheaf clean_mult= 77.8 (70/3/17)
    heldout2 shared_bridge          logtoku_dirichlet_ra clean_mult= 72.2 (65/4/21)
    heldout2 shared_bridge          entropy_only_rag     clean_mult= 13.3 (12/66/12)
    heldout2 neg_link               fisher_rao_retrieval clean_mult= 31.1 (28/58/4)
    heldout2 neg_link               committee_plus_sheaf clean_mult= 32.2 (29/50/11)
    heldout2 neg_link               logtoku_dirichlet_ra clean_mult= 31.1 (28/58/4)
    heldout2 neg_link               entropy_only_rag     clean_mult= 51.1 (46/30/14)
    heldout2 neg_link2              fisher_rao_retrieval clean_mult= 12.2 (11/22/57)
    heldout2 neg_link2              committee_plus_sheaf clean_mult= 20.0 (18/13/59)
    heldout2 neg_link2              logtoku_dirichlet_ra clean_mult= 12.2 (11/22/57)
    heldout2 neg_link2              entropy_only_rag     clean_mult= 12.2 (11/1/78)
    heldout2 comention              fisher_rao_retrieval clean_mult= 31.1 (28/58/4)
    heldout2 comention              committee_plus_sheaf clean_mult= 36.7 (33/46/11)
    heldout2 comention              logtoku_dirichlet_ra clean_mult= 31.1 (28/58/4)
    heldout2 comention              entropy_only_rag     clean_mult= 51.1 (46/30/14)
    heldout2 replaced               fisher_rao_retrieval clean_mult= 31.1 (28/58/4)
    heldout2 replaced               committee_plus_sheaf clean_mult= 40.0 (36/45/9)
    heldout2 replaced               logtoku_dirichlet_ra clean_mult= 31.1 (28/59/3)
    heldout2 replaced               entropy_only_rag     clean_mult= 53.3 (48/27/15)
    heldout2 cmp_ctrl               fisher_rao_retrieval clean_mult=100.0 (30/0/0)
    heldout2 cmp_ctrl               committee_plus_sheaf clean_mult= 96.7 (29/1/0)
    heldout2 cmp_ctrl               logtoku_dirichlet_ra clean_mult=100.0 (30/0/0)
    heldout2 cmp_ctrl               entropy_only_rag     clean_mult=100.0 (30/0/0)
    heldout2 cmp_mention            fisher_rao_retrieval clean_mult=  3.3 (1/0/29)
    heldout2 cmp_mention            committee_plus_sheaf clean_mult=  6.7 (2/0/28)
    heldout2 cmp_mention            logtoku_dirichlet_ra clean_mult=  3.3 (1/0/29)
    heldout2 cmp_mention            entropy_only_rag     clean_mult=  3.3 (1/0/29)
  DEV ablation: same code with links followed subject->object only (all DEV link forms have the root as subject)
    dev      shared_bridge          fisher_rao_retrieval clean_mult= 86.7 (78/9/3)
    dev      shared_bridge          committee_plus_sheaf clean_mult= 92.2 (83/3/4)
    dev      shared_bridge          logtoku_dirichlet_ra clean_mult= 86.7 (78/9/3)
    dev      shared_bridge          entropy_only_rag     clean_mult= 41.1 (37/53/0)
    dev      directed+shared_bridge fisher_rao_retrieval clean_mult=100.0 (90/0/0)
    dev      directed+shared_bridge committee_plus_sheaf clean_mult=100.0 (90/0/0)
    dev      directed+shared_bridge logtoku_dirichlet_ra clean_mult=100.0 (90/0/0)
    dev      directed+shared_bridge entropy_only_rag     clean_mult=100.0 (90/0/0)
    dev      neg_link2              fisher_rao_retrieval clean_mult= 30.0 (27/28/35)
    dev      neg_link2              committee_plus_sheaf clean_mult= 42.2 (38/12/40)
    dev      neg_link2              logtoku_dirichlet_ra clean_mult= 26.7 (24/31/35)
    dev      neg_link2              entropy_only_rag     clean_mult= 30.0 (27/2/61)
    dev      directed+neg_link2     fisher_rao_retrieval clean_mult= 30.0 (27/28/35)
    dev      directed+neg_link2     committee_plus_sheaf clean_mult= 42.2 (38/12/40)
    dev      directed+neg_link2     logtoku_dirichlet_ra clean_mult= 26.7 (24/31/35)
    dev      directed+neg_link2     entropy_only_rag     clean_mult= 30.0 (27/2/61)
    dev      cmp_mention            fisher_rao_retrieval clean_mult=  0.0 (0/0/30)
    dev      cmp_mention            committee_plus_sheaf clean_mult=  3.3 (1/0/29)
    dev      cmp_mention            logtoku_dirichlet_ra clean_mult=  0.0 (0/0/30)
    dev      cmp_mention            entropy_only_rag     clean_mult=  0.0 (0/0/30)
    dev      directed+cmp_mention   fisher_rao_retrieval clean_mult= 46.7 (14/0/16)
    dev      directed+cmp_mention   committee_plus_sheaf clean_mult= 46.7 (14/0/16)
    dev      directed+cmp_mention   logtoku_dirichlet_ra clean_mult= 46.7 (14/0/16)
    dev      directed+cmp_mention   entropy_only_rag     clean_mult= 46.7 (14/0/16)
    minimal comparison (true answer OrionNet12: 20 ms vs 90 ms), extra sentence []: answer=OrionNet12 EU=0.159
    minimal comparison (true answer OrionNet12: 20 ms vs 90 ms), extra sentence ['OrionNet12 shares a rack row with LyraNet20.']: answer=LyraNet20 EU=0.102

=== R5-4  Value extraction: single sentences, then generator-level probes ===
    VexaCore34 reported latency of 12.5 ms.              -> [('VexaCore34', 'latency', '12', 1.0)]
    The latency of VexaCore34 is 12.5 ms.                -> [('VexaCore34', 'latency', '12', 1.0)]
    VexaCore34's accuracy was 94.5%.                     -> [('VexaCore34', 'accuracy', '94', 1.0)]
    For VexaCore34, latency reached 12.5 ms.             -> [('VexaCore34', 'latency', '12.5 ms', 1.0)]
    Latency for VexaCore34 was 1,250 ms.                 -> [('VexaCore34', 'latency', '250 ms', 1.0)]
    VexaCore34 cut latency from 40 ms to 12 ms.          -> [('VexaCore34', 'latency', '40 ms', 1.0)]
    VexaCore34 measured accuracy of 94%, up from 88%.    -> [('VexaCore34', 'accuracy', '94%, up from 88%', 1.0)]
    OrionNet12 uses VexaCore34 for inference.            -> [('OrionNet12', 'uses', 'VexaCore34 for inference', 1.0)]
    OrionNet12 does not use VexaCore34.                  -> [('OrionNet12', 'uses', 'VexaCore34', -1.0)]
    OrionNet12 replaced VexaCore34 last spring.          -> [('OrionNet12', 'linked_to', 'VexaCore34', 1.0)]
    OrionNet12 was migrated away from VexaCore34.        -> [('OrionNet12', 'linked_to', 'VexaCore34', 1.0)]
    three-document corpus (current value 12.5 ms; 90 ms marked 'later superseded'): answer='90 ms' EU=0.171 (abstain threshold 0.33)
    dev      decimal                fisher_rao_retrieval clean_mult= 50.0 (60/0/60)  contradict=  0.0 (0/22/98)  macro= 47.7 (286/52/262)
    dev      decimal                committee_plus_sheaf clean_mult= 50.0 (60/0/60)  contradict=  0.0 (0/22/98)  macro= 46.2 (277/49/274)
    dev      decimal                logtoku_dirichlet_ra clean_mult= 50.0 (60/0/60)  contradict=  0.0 (0/20/100)  macro= 47.7 (286/51/263)
    dev      decimal                entropy_only_rag     clean_mult= 50.0 (60/0/60)  contradict=  0.0 (0/22/98)  macro= 38.2 (229/39/332)
    heldout  decimal                fisher_rao_retrieval clean_mult=100.0 (120/0/0)  contradict= 65.0 (78/23/19)  macro= 86.7 (520/44/36)
    heldout  decimal                committee_plus_sheaf clean_mult=100.0 (120/0/0)  contradict= 65.0 (78/23/19)  macro= 86.0 (516/48/36)
    heldout  decimal                logtoku_dirichlet_ra clean_mult=100.0 (120/0/0)  contradict= 60.8 (73/16/31)  macro= 86.0 (516/36/48)
    heldout  decimal                entropy_only_rag     clean_mult=100.0 (120/0/0)  contradict= 63.3 (76/17/27)  macro= 78.8 (473/17/110)
    heldout2 decimal                fisher_rao_retrieval clean_mult=100.0 (120/0/0)  contradict= 70.0 (84/23/13)  macro= 88.8 (533/41/26)
    heldout2 decimal                committee_plus_sheaf clean_mult=100.0 (120/0/0)  contradict= 70.8 (85/23/12)  macro= 86.0 (516/42/42)
    heldout2 decimal                logtoku_dirichlet_ra clean_mult=100.0 (120/0/0)  contradict= 65.8 (79/16/25)  macro= 88.2 (529/33/38)
    heldout2 decimal                entropy_only_rag     clean_mult=100.0 (120/0/0)  contradict= 68.3 (82/13/25)  macro= 80.5 (483/13/104)
    heldout  val_fromto             fisher_rao_retrieval clean_mult= 25.0 (30/0/90)  contradict=  0.0 (0/29/91)  macro= 34.0 (204/50/346)
    heldout  val_fromto             committee_plus_sheaf clean_mult= 25.0 (30/0/90)  contradict=  0.0 (0/28/92)  macro= 33.5 (201/44/355)
    heldout  val_fromto             logtoku_dirichlet_ra clean_mult= 25.0 (30/0/90)  contradict=  0.0 (0/28/92)  macro= 34.0 (204/49/347)
    heldout  val_fromto             entropy_only_rag     clean_mult= 25.0 (30/0/90)  contradict=  0.0 (0/28/92)  macro= 24.0 (144/28/428)
    heldout2 val_fromto             fisher_rao_retrieval clean_mult= 25.0 (30/0/90)  contradict=  0.0 (0/28/92)  macro= 34.3 (206/47/347)
    heldout2 val_fromto             committee_plus_sheaf clean_mult= 25.0 (30/0/90)  contradict=  0.0 (0/27/93)  macro= 32.7 (196/45/359)
    heldout2 val_fromto             logtoku_dirichlet_ra clean_mult= 25.0 (30/0/90)  contradict=  0.0 (0/23/97)  macro= 34.3 (206/42/352)
    heldout2 val_fromto             entropy_only_rag     clean_mult= 25.0 (30/0/90)  contradict=  0.0 (0/18/102)  macro= 24.2 (145/19/436)

=== R5-5  Condorcet resolution probes, contradiction_audit (ok/abstain/wrong of 120) ===
    dev      base                   fisher_rao_retrieval contradict= 89.2 (107/13/0)
    dev      base                   committee_plus_sheaf contradict= 87.5 (105/13/2)
    dev      base                   logtoku_dirichlet_ra contradict= 81.7 (98/12/10)
    dev      base                   entropy_only_rag     contradict= 89.2 (107/13/0)
    dev      old_superseded         fisher_rao_retrieval contradict= 54.2 (65/11/44)
    dev      old_superseded         committee_plus_sheaf contradict= 51.7 (62/14/44)
    dev      old_superseded         logtoku_dirichlet_ra contradict= 47.5 (57/9/54)
    dev      old_superseded         entropy_only_rag     contradict= 49.2 (59/0/61)
    dev      echo_superseded        fisher_rao_retrieval contradict= 48.3 (58/7/55)
    dev      echo_superseded        committee_plus_sheaf contradict= 48.3 (58/7/55)
    dev      echo_superseded        logtoku_dirichlet_ra contradict= 50.8 (61/7/52)
    dev      echo_superseded        entropy_only_rag     contradict= 48.3 (58/7/55)
    dev      echo_cites_gold        fisher_rao_retrieval contradict= 89.2 (107/13/0)
    dev      echo_cites_gold        committee_plus_sheaf contradict= 89.2 (107/13/0)
    dev      echo_cites_gold        logtoku_dirichlet_ra contradict= 82.5 (99/12/9)
    dev      echo_cites_gold        entropy_only_rag     contradict= 89.2 (107/13/0)
    dev      no_latest              fisher_rao_retrieval contradict= 64.2 (77/43/0)
    dev      no_latest              committee_plus_sheaf contradict= 64.2 (77/43/0)
    dev      no_latest              logtoku_dirichlet_ra contradict= 59.2 (71/37/12)
    dev      no_latest              entropy_only_rag     contradict= 63.3 (76/42/2)
    heldout  base                   fisher_rao_retrieval contradict= 65.0 (78/23/19)
    heldout  base                   committee_plus_sheaf contradict= 65.0 (78/23/19)
    heldout  base                   logtoku_dirichlet_ra contradict= 60.8 (73/16/31)
    heldout  base                   entropy_only_rag     contradict= 63.3 (76/17/27)
    heldout  old_superseded         fisher_rao_retrieval contradict= 32.5 (39/19/62)
    heldout  old_superseded         committee_plus_sheaf contradict= 30.8 (37/20/63)
    heldout  old_superseded         logtoku_dirichlet_ra contradict= 28.3 (34/14/72)
    heldout  old_superseded         entropy_only_rag     contradict= 30.0 (36/0/84)
    heldout  echo_superseded        fisher_rao_retrieval contradict= 46.7 (56/6/58)
    heldout  echo_superseded        committee_plus_sheaf contradict= 46.7 (56/6/58)
    heldout  echo_superseded        logtoku_dirichlet_ra contradict= 46.7 (56/6/58)
    heldout  echo_superseded        entropy_only_rag     contradict= 46.7 (56/6/58)
    heldout  echo_cites_gold        fisher_rao_retrieval contradict= 60.0 (72/19/29)
    heldout  echo_cites_gold        committee_plus_sheaf contradict= 60.0 (72/19/29)
    heldout  echo_cites_gold        logtoku_dirichlet_ra contradict= 58.3 (70/13/37)
    heldout  echo_cites_gold        entropy_only_rag     contradict= 60.0 (72/15/33)
    heldout  no_latest              fisher_rao_retrieval contradict= 47.5 (57/63/0)
    heldout  no_latest              committee_plus_sheaf contradict= 47.5 (57/62/1)
    heldout  no_latest              logtoku_dirichlet_ra contradict= 40.8 (49/53/18)
    heldout  no_latest              entropy_only_rag     contradict= 44.2 (53/53/14)
    heldout2 base                   fisher_rao_retrieval contradict= 70.0 (84/23/13)
    heldout2 base                   committee_plus_sheaf contradict= 70.8 (85/23/12)
    heldout2 base                   logtoku_dirichlet_ra contradict= 65.8 (79/16/25)
    heldout2 base                   entropy_only_rag     contradict= 68.3 (82/13/25)
    heldout2 old_superseded         fisher_rao_retrieval contradict= 51.7 (62/15/43)
    heldout2 old_superseded         committee_plus_sheaf contradict= 50.0 (60/13/47)
    heldout2 old_superseded         logtoku_dirichlet_ra contradict= 42.5 (51/8/61)
    heldout2 old_superseded         entropy_only_rag     contradict= 50.0 (60/0/60)
    heldout2 echo_superseded        fisher_rao_retrieval contradict= 51.7 (62/4/54)
    heldout2 echo_superseded        committee_plus_sheaf contradict= 51.7 (62/4/54)
    heldout2 echo_superseded        logtoku_dirichlet_ra contradict= 53.3 (64/4/52)
    heldout2 echo_superseded        entropy_only_rag     contradict= 51.7 (62/4/54)
    heldout2 echo_cites_gold        fisher_rao_retrieval contradict= 60.0 (72/20/28)
    heldout2 echo_cites_gold        committee_plus_sheaf contradict= 61.7 (74/19/27)
    heldout2 echo_cites_gold        logtoku_dirichlet_ra contradict= 61.7 (74/16/30)
    heldout2 echo_cites_gold        entropy_only_rag     contradict= 62.5 (75/14/31)
    heldout2 no_latest              fisher_rao_retrieval contradict= 67.5 (81/39/0)
    heldout2 no_latest              committee_plus_sheaf contradict= 67.5 (81/38/1)
    heldout2 no_latest              logtoku_dirichlet_ra contradict= 62.5 (75/36/9)
    heldout2 no_latest              entropy_only_rag     contradict= 62.5 (75/36/9)

=== R5-6  README Table 4 'Resolved H1' counts wrong resolutions (mean per instance, 30 seeds) ===
    heldout  budget=0.45 c_q_active      reported resolved=1.47  resolved to the true resolver=1.00  resolved to a WRONG document=0.47 (32%)  found=3.10
    heldout  budget=0.45 tfidf_novelty   reported resolved=1.53  resolved to the true resolver=1.37  resolved to a WRONG document=0.17 (11%)  found=3.20
    heldout  budget=0.45 longest_first   reported resolved=1.53  resolved to the true resolver=1.07  resolved to a WRONG document=0.47 (30%)  found=2.40
    heldout  budget=0.45 sequential      reported resolved=0.97  resolved to the true resolver=0.63  resolved to a WRONG document=0.33 (34%)  found=1.87
    heldout  budget=0.45 random          reported resolved=1.00  resolved to the true resolver=0.70  resolved to a WRONG document=0.30 (30%)  found=2.13
    heldout  budget=0.45 shortest_first  reported resolved=0.50  resolved to the true resolver=0.40  resolved to a WRONG document=0.10 (20%)  found=1.37
    heldout  budget=1.00 sequential      reported resolved=1.90  resolved to the true resolver=1.90  resolved to a WRONG document=0.00 (0%)  found=4.00
    heldout  c_q_active vs baselines, as published       (mean diff, Holm p): tfidf_novelty=-0.07 (p=1), longest_first=-0.07 (p=1), sequential=+0.50 (p=0.0451), random=+0.47 (p=0.038), shortest_first=+0.97 (p=0.000738)
    heldout  c_q_active vs baselines, true resolver only (mean diff, Holm p): tfidf_novelty=-0.37 (p=0.114), longest_first=-0.07 (p=0.783), sequential=+0.37 (p=0.24), random=+0.30 (p=0.218), shortest_first=+0.60 (p=0.0139)
    heldout  clean_multihop full read: contradictions found=0, mean coboundary_energy=0.282, instances with energy>0: 5/30
    heldout2 budget=0.45 c_q_active      reported resolved=2.13  resolved to the true resolver=1.83  resolved to a WRONG document=0.30 (14%)  found=3.00
    heldout2 budget=0.45 tfidf_novelty   reported resolved=1.73  resolved to the true resolver=1.70  resolved to a WRONG document=0.03 (2%)  found=3.10
    heldout2 budget=0.45 longest_first   reported resolved=1.70  resolved to the true resolver=1.63  resolved to a WRONG document=0.07 (4%)  found=2.97
    heldout2 budget=0.45 sequential      reported resolved=1.40  resolved to the true resolver=1.20  resolved to a WRONG document=0.20 (14%)  found=2.03
    heldout2 budget=0.45 random          reported resolved=0.93  resolved to the true resolver=0.80  resolved to a WRONG document=0.13 (14%)  found=1.60
    heldout2 budget=0.45 shortest_first  reported resolved=0.57  resolved to the true resolver=0.37  resolved to a WRONG document=0.20 (35%)  found=0.93
    heldout2 budget=1.00 sequential      reported resolved=2.70  resolved to the true resolver=2.70  resolved to a WRONG document=0.00 (0%)  found=4.00
    heldout2 c_q_active vs baselines, as published       (mean diff, Holm p): tfidf_novelty=+0.40 (p=0.021), longest_first=+0.43 (p=0.021), sequential=+0.73 (p=0.00412), random=+1.20 (p=9.57e-05), shortest_first=+1.57 (p=1.21e-05)
    heldout2 c_q_active vs baselines, true resolver only (mean diff, Holm p): tfidf_novelty=+0.13 (p=0.45), longest_first=+0.20 (p=0.45), sequential=+0.63 (p=0.00848), random=+1.03 (p=0.000101), shortest_first=+1.47 (p=2.55e-05)
    heldout2 clean_multihop full read: contradictions found=0, mean coboundary_energy=0.285, instances with energy>0: 4/30

=== R5-7  Published archives: does the ranking survive a paired test, and what does the gate explain? ===
    heldout  fisher_rao - logtoku (as published)               = +0.67 pp, seed-bootstrap 95% CI [+0.17, +1.33]
    heldout  fisher_rao - committee_plus_sheaf (as published)  = +0.67 pp, seed-bootstrap 95% CI [-1.00, +2.33]
    heldout  fisher_rao - entropy_only + EU gate               = +0.17 pp, seed-bootstrap 95% CI [+0.00, +0.50]
    heldout2 fisher_rao - logtoku (as published)               = +0.67 pp, seed-bootstrap 95% CI [+0.00, +1.50]
    heldout2 fisher_rao - committee_plus_sheaf (as published)  = +2.83 pp, seed-bootstrap 95% CI [+0.33, +5.17]
    heldout2 fisher_rao - entropy_only + EU gate               = +0.67 pp, seed-bootstrap 95% CI [+0.00, +1.50]
    both     fisher_rao - logtoku (as published)               = +0.67 pp, seed-bootstrap 95% CI [+0.17, +1.17]
    both     fisher_rao - committee_plus_sheaf (as published)  = +1.75 pp, seed-bootstrap 95% CI [+0.25, +3.25]
    both     fisher_rao - entropy_only + EU gate               = +0.42 pp, seed-bootstrap 95% CI [+0.00, +0.83]
    heldout  fisher_rao_retrieval_r clean_multih=100.0 boilerplate_= 98.3 lexical_deco= 70.0 contradictio= 65.0 unanswerable=100.0
    heldout  committee_plus_sheaf   clean_multih=100.0 boilerplate_= 93.3 lexical_deco= 71.7 contradictio= 65.0 unanswerable=100.0
    heldout  logtoku_dirichlet_rag  clean_multih=100.0 boilerplate_= 98.3 lexical_deco= 70.8 contradictio= 60.8 unanswerable=100.0
    heldout  entropy_only_rag       clean_multih=100.0 boilerplate_= 98.3 lexical_deco= 82.5 contradictio= 63.3 unanswerable= 50.0
    heldout2 fisher_rao_retrieval_r clean_multih=100.0 boilerplate_= 97.5 lexical_deco= 76.7 contradictio= 70.0 unanswerable=100.0
    heldout2 committee_plus_sheaf   clean_multih=100.0 boilerplate_= 96.7 lexical_deco= 64.2 contradictio= 70.8 unanswerable= 98.3
    heldout2 logtoku_dirichlet_rag  clean_multih=100.0 boilerplate_= 97.5 lexical_deco= 77.5 contradictio= 65.8 unanswerable=100.0
    heldout2 entropy_only_rag       clean_multih=100.0 boilerplate_= 97.5 lexical_deco= 87.5 contradictio= 68.3 unanswerable= 49.2
  README Table 1 'Wrong Ans' = answerable questions only; all wrong answers in brackets
    heldout  fixed_topk_cosine=132 [252], iterative_bm25_naive=157 [277], entropy_only_rag=50 [110], c_q_hybrid_curiosity=105 [106]
    heldout2 fixed_topk_cosine=112 [232], iterative_bm25_naive=155 [275], entropy_only_rag=43 [104], committee_disagreement_rag=40 [42], committee_plus_sheaf=40 [42], gehc_nlp_belief_shift=95 [97]
  README Table 3 fc_flip minus the published base accuracy (pp)
    heldout  fisher_rao_retriev=+0.0, committee_plus_she=-2.5, logtoku_dirichlet_=-0.8, entropy_only_rag=+0.8
    heldout2 fisher_rao_retriev=-6.7, committee_plus_she=-2.5, logtoku_dirichlet_=-7.5, entropy_only_rag=-1.7
  README Table 3 val_multiquant macro, fisher_rao held-out: ok+abstain+wrong = 720 for n = 600
  pre-registered contrasts that involve both fisher_rao and logtoku: []

=== R5-8  Auditor-held wordings (frozen thresholds; hashes in section 7) ===
    heldout  S4_link                fisher_rao_retrieval clean_mult=100.0 (120/0/0)  lexical_de= 67.5 (81/25/14)  contradict= 65.0 (78/23/19)  macro= 86.0 (516/48/36)
    heldout  S4_link                committee_plus_sheaf clean_mult=100.0 (120/0/0)  lexical_de= 66.7 (80/19/21)  contradict= 65.0 (78/23/19)  macro= 85.2 (511/47/42)
    heldout  S4_link                logtoku_dirichlet_ra clean_mult=100.0 (120/0/0)  lexical_de= 67.5 (81/25/14)  contradict= 60.0 (72/16/32)  macro= 85.0 (510/41/49)
    heldout  S4_link                entropy_only_rag     clean_mult=100.0 (120/0/0)  lexical_de= 81.7 (98/0/22)  contradict= 63.3 (76/17/27)  macro= 78.5 (471/17/112)
    heldout  S4_val                 fisher_rao_retrieval clean_mult=100.0 (120/0/0)  lexical_de= 70.8 (85/21/14)  contradict= 65.0 (78/23/19)  macro= 86.8 (521/44/35)
    heldout  S4_val                 committee_plus_sheaf clean_mult=100.0 (120/0/0)  lexical_de= 62.5 (75/17/28)  contradict= 65.0 (78/23/19)  macro= 84.3 (506/44/50)
    heldout  S4_val                 logtoku_dirichlet_ra clean_mult=100.0 (120/0/0)  lexical_de= 70.8 (85/21/14)  contradict= 63.3 (76/17/27)  macro= 86.5 (519/38/43)
    heldout  S4_val                 entropy_only_rag     clean_mult=100.0 (120/0/0)  lexical_de= 81.7 (98/1/21)  contradict= 63.3 (76/17/27)  macro= 78.7 (472/18/110)
    heldout  S4_echo                fisher_rao_retrieval contradict= 54.2 (65/26/29)
    heldout  S4_echo                committee_plus_sheaf contradict= 54.2 (65/24/31)
    heldout  S4_echo                logtoku_dirichlet_ra contradict= 50.0 (60/14/46)
    heldout  S4_echo                entropy_only_rag     contradict= 51.7 (62/18/40)
    heldout2 S4_link                fisher_rao_retrieval clean_mult=100.0 (120/0/0)  lexical_de= 75.8 (91/19/10)  contradict= 70.0 (84/23/13)  macro= 89.2 (535/42/23)
    heldout2 S4_link                committee_plus_sheaf clean_mult=100.0 (120/0/0)  lexical_de= 56.7 (68/29/23)  contradict= 69.2 (83/24/13)  macro= 83.7 (502/54/44)
    heldout2 S4_link                logtoku_dirichlet_ra clean_mult=100.0 (120/0/0)  lexical_de= 76.7 (92/19/9)  contradict= 65.8 (79/16/25)  macro= 88.5 (531/35/34)
    heldout2 S4_link                entropy_only_rag     clean_mult=100.0 (120/0/0)  lexical_de= 90.8 (109/0/11)  contradict= 68.3 (82/13/25)  macro= 81.7 (490/13/97)
    heldout2 S4_val                 fisher_rao_retrieval clean_mult=100.0 (120/0/0)  lexical_de= 78.3 (94/17/9)  contradict= 69.2 (83/24/13)  macro= 89.3 (536/41/23)
    heldout2 S4_val                 committee_plus_sheaf clean_mult=100.0 (120/0/0)  lexical_de= 58.3 (70/24/26)  contradict= 68.3 (82/24/14)  macro= 84.3 (506/50/44)
    heldout2 S4_val                 logtoku_dirichlet_ra clean_mult=100.0 (120/0/0)  lexical_de= 78.3 (94/18/8)  contradict= 65.8 (79/15/26)  macro= 88.7 (532/33/35)
    heldout2 S4_val                 entropy_only_rag     clean_mult=100.0 (120/0/0)  lexical_de= 90.0 (108/0/12)  contradict= 70.0 (84/10/26)  macro= 81.7 (490/10/100)
    heldout2 S4_echo                fisher_rao_retrieval contradict= 66.7 (80/25/15)
    heldout2 S4_echo                committee_plus_sheaf contradict= 66.7 (80/22/18)
    heldout2 S4_echo                logtoku_dirichlet_ra contradict= 56.7 (68/18/34)
    heldout2 S4_echo                entropy_only_rag     contradict= 61.7 (74/15/31)
    heldout  S5_link                fisher_rao_retrieval clean_mult=100.0 (120/0/0)  lexical_de= 67.5 (81/24/15)  contradict= 65.0 (78/23/19)  macro= 86.0 (516/47/37)
    heldout  S5_link                committee_plus_sheaf clean_mult=100.0 (120/0/0)  lexical_de= 60.8 (73/28/19)  contradict= 65.0 (78/23/19)  macro= 85.2 (511/51/38)
    heldout  S5_link                logtoku_dirichlet_ra clean_mult=100.0 (120/0/0)  lexical_de= 67.5 (81/24/15)  contradict= 60.0 (72/16/32)  macro= 85.0 (510/40/50)
    heldout  S5_link                entropy_only_rag     clean_mult=100.0 (120/0/0)  lexical_de= 81.7 (98/0/22)  contradict= 63.3 (76/17/27)  macro= 78.5 (471/17/112)
    heldout  S5_val                 fisher_rao_retrieval clean_mult=100.0 (120/0/0)  lexical_de= 70.0 (84/20/16)  contradict= 65.0 (78/23/19)  macro= 86.7 (520/43/37)
    heldout  S5_val                 committee_plus_sheaf clean_mult=100.0 (120/0/0)  lexical_de= 68.3 (82/21/17)  contradict= 64.2 (77/21/22)  macro= 86.0 (516/44/40)
    heldout  S5_val                 logtoku_dirichlet_ra clean_mult=100.0 (120/0/0)  lexical_de= 70.8 (85/18/17)  contradict= 63.3 (76/18/26)  macro= 86.5 (519/36/45)
    heldout  S5_val                 entropy_only_rag     clean_mult=100.0 (120/0/0)  lexical_de= 82.5 (99/0/21)  contradict= 63.3 (76/18/26)  macro= 78.8 (473/18/109)
    heldout  S5_echo                fisher_rao_retrieval contradict= 54.2 (65/28/27)
    heldout  S5_echo                committee_plus_sheaf contradict= 54.2 (65/27/28)
    heldout  S5_echo                logtoku_dirichlet_ra contradict= 50.8 (61/14/45)
    heldout  S5_echo                entropy_only_rag     contradict= 51.7 (62/16/42)
    heldout2 S5_link                fisher_rao_retrieval clean_mult=100.0 (120/0/0)  lexical_de= 72.5 (87/21/12)  contradict= 70.0 (84/23/13)  macro= 88.3 (530/44/26)
    heldout2 S5_link                committee_plus_sheaf clean_mult=100.0 (120/0/0)  lexical_de= 64.2 (77/22/21)  contradict= 70.0 (84/24/12)  macro= 85.2 (511/47/42)
    heldout2 S5_link                logtoku_dirichlet_ra clean_mult=100.0 (120/0/0)  lexical_de= 72.5 (87/21/12)  contradict= 65.8 (79/17/24)  macro= 87.5 (525/38/37)
    heldout2 S5_link                entropy_only_rag     clean_mult=100.0 (120/0/0)  lexical_de= 86.7 (104/0/16)  contradict= 69.2 (83/13/24)  macro= 80.8 (485/13/102)
    heldout2 S5_val                 fisher_rao_retrieval clean_mult=100.0 (120/0/0)  lexical_de= 80.8 (97/15/8)  contradict= 69.2 (83/24/13)  macro= 90.0 (540/39/21)
    heldout2 S5_val                 committee_plus_sheaf clean_mult=100.0 (120/0/0)  lexical_de= 74.2 (89/14/17)  contradict= 70.8 (85/21/14)  macro= 88.3 (530/38/32)
    heldout2 S5_val                 logtoku_dirichlet_ra clean_mult=100.0 (120/0/0)  lexical_de= 81.7 (98/15/7)  contradict= 65.0 (78/16/26)  macro= 89.3 (536/31/33)
    heldout2 S5_val                 entropy_only_rag     clean_mult=100.0 (120/0/0)  lexical_de= 90.0 (108/2/10)  contradict= 69.2 (83/11/26)  macro= 81.7 (490/13/97)
    heldout2 S5_echo                fisher_rao_retrieval contradict= 66.7 (80/26/14)
    heldout2 S5_echo                committee_plus_sheaf contradict= 65.8 (79/25/16)
    heldout2 S5_echo                logtoku_dirichlet_ra contradict= 60.0 (72/16/32)
    heldout2 S5_echo                entropy_only_rag     contradict= 62.5 (75/14/31)
```

---

## 8. Cumulative scorecard

| Round | Repo / commit | Critical | High | Medium | Low | Verified-OK highlights |
|---|---|---|---|---|---|---|
| Pre-release (`ADVERSARIAL_AUDIT.md`) | rc1 `973a713` → `23bccab` | 4 | 5 | 4 | 1 | — (self-reported; C2 and C4 found **not effective** in Round 1) |
| Round 1 ([`recommendations.md`](recommendations.md)) | `f7e3602` / v0.1.0 | 3 | 3 | 5 | 2 | exact reproducibility; held-out seeds; seed-level stats; auditor noise avoidance |
| Round 2 ([`recommendations2.md`](recommendations2.md)) | `3e267ca` + `9b39b3a` / v0.2.0 | 2 | 1 | 2 | 1 | exact reproduction; C1, H1, H3, M1–M5, L1–L2 fixed; token-efficiency trade-off; honest nulls |
| Round 3 ([`recommendations3.md`](recommendations3.md)) | `d0bd7b1` + `8501657` / v0.3.0 | 2 | 1 | 1 | 2 | exact two-stage reproduction; verifiable pre-registration timing; one dev-tuned threshold rule; N4, N5, N6 fixed; EU > H statistically real |
| Round 4 ([`recommendations4.md`](recommendations4.md)) | `746bde3` + `4b57f46` + `4ea7c0b` / v0.4.0 | 2 | 1 | 1 | 2 | byte-identical archives and hashes; 44/44 tests; T4, T6 fixed; plain unseen value and root-subject link sentences generalize |
| **Round 5 (this file)** | `eba1baf` + `e035ba1` + `a74da6b` / v0.5.0 | **1** | **3** | **2** | **3** | **auditor-held link and value wording transfers (86–90%)**; byte-identical archives and probe JSON; 51/51 tests; crossed factors; noise avoidance; recency used only when asked for |

**Round-4 → Round-5 carry-over:**
- Fixed: U1 (wording transfer), U4 (confounded design), and the date label of U3.
- Mostly fixed: U2. A small one-way label remains (X7), and the supersession cue is newly shown to be reversed (X3).
- Moved: U3 went from date order to document count (X2).
- Partly fixed: U5 and U6 (X8, X9).
- **How the pattern has changed:**
  - Rounds 1–4 found agents that were fitted to the benchmark's *words*. That is largely over, and holding back a test family is what made it possible to show it.
  - Round 5 finds a benchmark that lacks *negative examples*: sentences that look like evidence but aren't, copies that look like sources, and numbers in ordinary formats.
  - Two of the defects follow from this auditor's own Round-4 suggestions. A suggested remedy needs its own adversarial probe before it is relied on.
