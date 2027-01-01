# Adversarial Audit — Round 11 (`epistemic-curiosity-nlp` v0.11.0)

**Audited commits:** `5ec42bb` (Round-10 report) → `2f0a6da` (code + pre-registration) → `8cc79cf` (HEAD of `origin/main`, tag `v0.11.0`: results and docs).
**Also looked at:** commit `a2bcd1e` ("v0.12.0: 6-surface adversarial sweep fixes…"), the code commit of **v0.12.0**. It appeared while this audit was running, and was pushed and tagged (results commit `888e84f`) just before this report was finished. Only the code commit was tested (§5).
**Date:** 2027-01-01
**Auditor:** Claude (same series as [`recommendations.md`](recommendations.md) to [`recommendations10.md`](recommendations10.md))

**Method**
- The dev stage, held-out stage, perturbation script, 96 tests and table verifier were rerun from clean clones in a scratch directory. Nothing in the repo was changed except for adding this file.
- Round 10's probes (public `d10.py`, `fw10.py`; held-back S9 and S10) were rerun unchanged on v0.11.0 and compared with v0.10.0. The generator is the same in both, so every difference comes from the agent and extractor.
- **S10 is still unseen.** It was written for Round 10, only its hash and aggregate scores have been published, and no 4-gram of it appears in v0.11.0 or in `a2bcd1e` (checked by script). It is reused as this round's held-back family. No new held-back family was written.
- About 120 new public sentences and questions, in fresh wording, target the code that changed (`d11.py`, `a2.py`, `a3.py`, `fw11.py`; Appendix A).
- **No fixes were prototyped.** §4 lists untested suggestions.

**Notation**
- Cells are `accuracy % (correct / abstained and not correct / wrong)` for `fisher_rao_retrieval_rag`, 30 seeds per split.
- Two numbers separated by a slash are held-out (HO) / held-out 2 (HO2). Three are dev / HO / HO2.
- **Net** means correct minus wrong.

**Disclosures**
- `d10.py` was published in full in Round 10. **58 of the 155 new quoted strings (25+ characters) in the v0.11.0 tests are copied from `recommendations10.md`.** So Round 10's public probes now measure little; §3 relies on S10 and on fresh wording instead.
- **The scratch probes for this round may have been read before this report existed.** `a2bcd1e` was committed at 15:10:51 local time, about 6 minutes after `d11.py` first ran. Its new tests share 5 distinctive 4-grams with `d11.py` ("reported 99th-percentile latency", "reported cold-start latency", "p99.9 latency of", …) and none with earlier reports. This may be a coincidence; §5 asks that auditor scratch folders not be read.

---

## 1. Verdict

**v0.11.0 is a real step forward on unseen wording. It gives about half as many wrong answers as v0.10.0, and it fixes K1 and the comparison guesses. But several fixes are over-broad, and each one creates a new blind spot: ordinary direct questions are refused, and some qualified or "corrected" readings become wrong answers. None of this is visible in the in-repo benchmark, whose 43,200 episodes are byte-identical to v0.10.0.**

| Area | Verdict |
|---|---|
| Provenance and reproducibility | ✅ Three commits, no amends, clean tree. Every run archive and the perturbation and symbolic files are byte-identical on rerun; the rest differ only in time fields |
| Tests and verifier | ✅ 96 / 96 tests pass; verifier passes on HEAD |
| **Re-dated forwards (K1 → D1)** | ✅ **Fixed.** Round 10's test at 15 steps: **40.0 / 44.6 / 38.9 (32 / 35 / 27 wrong) → 93.3 / 96.9 / 87.0 (0 / 0 / 0 wrong)** |
| **Comparisons (K2 → D2)** | ✅ Unrecognised two-system comparisons now abstain. One S10 comparison form: 0/1/7 → 4/4/0 and 0/0/8 → 3/5/0 |
| **Negation around a reading (K6 → D6)** | ✅ **Generalises to unseen wording.** S10 negation-scope wrappers: **69.2 → 88.3 / 67.2 → 86.5** (base 88.8 / 85.5) |
| S10 and S9 questions | ⚠️ Wrong answers roughly halve (S10: 50 / 46 → 22 / 20), but correct ones fall too. Net: S10 **+405 / +414 → +415 / +412**, S9 +371 / +370 → +391 / +392 |
| S10, everything reworded | ✅ 46.8 / 45.3 → **52.5 / 50.5**; net **+231 / +228 → +281 / +276** |
| **Short notes and shared forms (D1, D7)** | ❌ **New regression.** An 11-word note that repeats a claim now absorbs independent, longer reports that quote it, across dates. 3 true sources become 1 and the answer flips to the false value (L1) |
| **Direct questions with "system", "server", "device"… (D2)** | ❌ **New regression.** "What is the latency of the R system?" now abstains even when R has its own reading (8 / 8 fresh forms; v0.10.0: 8 / 8 right). When R has no reading, it answers with R's component's value (5 / 5; v0.10.0: 3 / 5) (L2) |
| **Ordinary words before the metric in a question (D4)** | ❌ **New regression.** Any word not on a fixed list becomes an exact-match qualifier: "typical", "network", "expected", "stated" and so on. 15 of 16 fresh words now abstain (v0.10.0: 16 / 16 right). On S10 this loses one question form completely: 30 / 30 abstain (L3) |
| **Qualifiers on the page (D4)** | ❌ The narrower rule misses common state phrases ("At idle, …", "In standby mode …", "at peak traffic"). The plain question then gets the qualified value: **4 new wrong answers** on fresh sentences (L4) |
| **"Correction:" (D5)** | ❌ **New trust escalation.** One page starting "Correction:" now outranks two agreeing pages (L5) |
| Status, links, Markdown (D5, D6, D10) | ⚠️ Round 10's exact sentences are fixed. Fresh wording mostly is not: 0 of 8 fresh withdrawal sentences work, in either version (L6–L8) |
| Links on S9 and S10 | ⚠️ Unchanged: S10 65.2 / 58.5, and the same 4 of 8 S10 link forms are lost |
| Verifier (D8) | ⚠️ Prose numbers outside the auto block and the quoted transfer table are still unchecked. v0.10.0 shipped a wrong prose AURC (`0.156 vs 0.174`; the JSON says `0.178`), which v0.11.0 corrected without comment (L9) |
| **v0.12.0 (code commit `a2bcd1e`)** | ❌ **Brings K1 back in full:** 40.0 / 56.9 / 38.9 with **32 / 27 / 27 wrong** at 15 steps. It also worsens L1. **Patch it in a v0.12.1 before building on it** (§5) |

### 1a. Provenance and reproduction

- Commit times (−06:00): report `5ec42bb` 13:47:40 → code `2f0a6da` 14:08:28 (pre-registration `created_utc` 20:07:30Z) → results `8cc79cf` 14:15:58. So there were **21 minutes from the Round-10 report to the frozen code**, for 10 actions and +1,231 lines.
- The manifest records `git_sha = 2f0a6da`, `dirty = False`. The pre-registration matches the committed file apart from `created_utc`.
- The clean rerun of `2f0a6da` gives these results:
  - `runs_dev.jsonl.gz`, `runs_dev_tuning.jsonl.gz`, `runs_heldout.jsonl.gz`, `runs_heldout2.jsonl.gz`, `perturbation_probes.json` and `symbolic_verification.json` are byte-identical to `8cc79cf`.
  - `aggregated_summary.json`, `budget_sweep.json`, `manifest.json` and `auditor_benchmark.json` differ only in `elapsed_s`, `started_utc`/`finished_utc` and the log hash. `heldout_run.log` differs only in its first line.
- **v0.11.0's run archives are also byte-identical to v0.10.0's.** Comparing `9002693` and `8cc79cf`, `aggregated_summary.json` differs only in metadata: version, SHAs, hashes and times. Not one of the 43,200 benchmark episodes changed. This has two consequences:
  - Every gain in §2 comes from outside the benchmark.
  - Every regression in §3 is invisible to it. The pre-registered headline table cannot tell v0.10.0 from v0.11.0 (L10).
- **Leakage:** there are no new S9 or S10 4-grams in v0.11.0's `src/` or `tests/`. Two S9 4-grams in the new tests also appear in public Round-9/10 text.

### 1b. Status of Round-10 actions

| Action | Status on fresh wording / held-back S10 |
|---|---|
| D1 re-dated forwards | ✅ Round 10's test fixed (0 wrong). ⚠️ A copy with one word changed still counts as a new source (`d11` A1: 95 ms, wrong, in both versions). A re-dated copy with only a one-word tag ("Repost:") breaks at benchmark scale in both versions (`fw11` tag: 8.3 / 20.0 / 14.8, 13 / 20 / 11 wrong) |
| D2 comparisons, fallback | ✅ Comparisons. ❌ Direct questions with a component-like noun (L2) |
| D3 transfer table | ✅ Filled in, and the quoted numbers match `recommendations10.md` §2 |
| D4 qualifiers | ✅ Round 10's location sentences and question qualifiers. ❌ Ordinary question adjectives (L3), page-side state phrases (L4) |
| D5 status | ✅ Round 10's sentences. ❌ 0 / 8 fresh withdrawal sentences. ❌ "Correction:" (L5) |
| D6 negation, links | ✅ Negation generalises (S10 +19 points). ⚠️ Links: 8 / 12 fresh true forms, 11 / 12 fresh false forms; S9/S10 links unchanged |
| D7 shared forms | ❌ Worse (L1) |
| D8 verifier | ⚠️ Partly (L9) |
| D9 independent templates | Not done (as stated) |
| D10 Markdown | ✅ Round 10's cases. ⚠️ New side effect: a `---` line under a reading removes it (L8) |

---

## 2. Transfer to held-back wording

S10: SHA-256 `978ee94f2bdfff9185685a683e7eada9f3bb6a6c97f8cabd5acebf49a56a6a3c` (written for Round 10; still unseen). S9: as in Round 10.

**Five-regime accuracy, HO / HO2** (the base benchmark is 88.8 / 85.5 in both versions)

| What is reworded | v0.11.0 | v0.10.0 |
|---|---|---|
| **S10** values | 88.2 / 86.0 | 88.2 / 86.0 |
| **S10** links | 65.2 / 58.5 | 65.2 / 58.5 |
| **S10** questions | **72.8 (437/141/22) / 72.0 (432/148/20)** | 75.8 (455/95/50) / 76.7 (460/94/46) |
| **S10** negation-scope wrappers | **88.3 (530/50/20) / 86.5 (519/57/24)** | 69.2 (415/165/20) / 67.2 (403/177/20) |
| **S10** echoes; negated links + co-mentions | 84.8 / 84.0; 85.7 / 82.8 | same |
| **S10** everything | **52.5 (315/251/34) / 50.5 (303/270/27)** | 46.8 (281/269/50) / 45.3 (272/284/44) |
| S9 values / links | 88.2 / 86.0 · 68.3 / 58.3 | same |
| S9 questions | **69.2 (415/161/24) / 68.7 (412/168/20)** | 73.2 (439/93/68) / 73.3 (440/90/70) |
| S9 everything | **52.0 (312/259/29) / 48.2 (289/288/23)** | 54.0 (324/205/71) / 49.8 (299/236/65) |

**Net (correct minus wrong), HO / HO2**

| | v0.11.0 | v0.10.0 | v0.9.0 |
|---|---|---|---|
| S10 questions | **+415 / +412** | +405 / +414 | +381 / +398 |
| S10 everything | **+281 / +276** | +231 / +228 | +238 / +237 |
| S9 questions | **+391 / +392** | +371 / +370 | +260 / +246 |
| S9 everything | **+283 / +266** | +253 / +234 | +208 / +198 |

**What this shows**
- **The biggest gain is negation scope, and it is real.** S10's wrappers were written before D6 and never published. The structural clause splitter recovers 19 points on them.
- **Questions trade recall for safety.** Wrong answers fall by more than half on both families. Correct answers fall by 18 / 28 (S10) and 24 / 28 (S9). On net this is a small gain.
- **Where the question losses come from** (per form, summed over `clean_multihop` and `contradiction_audit`, HO; forms are identified by number only):
  - S10 latest form 3: 12/14/4 → **0/30/0** (and 18/12/0 → 0/30/0 on HO2). The form has an ordinary recency adjective before the metric, which D4 now reads as an exact-match qualifier (L3).
  - S10 two-hop form 2: 4/4/0 → **0/8/0** (both splits). The form has no component noun, so the D2 fallback no longer fires.
  - S9 latest form 1: 12/18/0 → 0/30/0. S9 two-hop form 4: 5/2/0 → 0/7/0.
  - S9 one-hop forms 1–3 and comparison forms: the wrong answers become abstentions (for example one-hop form 3: 1/0/6 → 1/6/0).
  - S10 comparison form 1: 0/1/7 → 4/4/0 (D2 working).
- **Links did not move**, for the third round. 4 of 8 S10 link forms and 4 of 8 S9 link forms are still lost on every chain.
- **S10 status sentences and copy wrappers:** identical to v0.10.0.

---

## 3. Findings

Each finding gives the test, the result on v0.11.0 and the v0.10.0 result. "Fresh" means wording written for this round and not published before (Appendix A).

### L1 — High (new): short notes and shared forms glue independent reports together

D1 lowered the anchor size from 20 to 10 date-stripped 3-shingles and allowed anchoring across dates. D7 allowed a different-date merge when the candidate is "≥ 3 shingles longer". But `_forward_of(did, cl[0])` compares each page only with the **first (shortest) member** of a cluster, not with every member.

| Test (`a3.py`, `a2.py`) | v0.11.0 | v0.10.0 |
|---|---|---|
| Three true pages on three dates: an 11-word note that PelicanHub7 uses MarlinCore42, plus two independent longer reports that quote the same sentence and add different details. Two independent false pages | **1 true source** (`[t0, t1, t2]`) vs 2 → **95 ms (wrong)** | 5 sources → 14 ms |
| Two independent reports on the same inspection form (different dates and inspectors), one with an extra 9-word note line. Plus a false page and its re-dated, wrapped copy | **the two forms merge** → 1 true vs 1 false → abstain | 2 true vs 2 false (copy not merged) → abstain |
| Same, no extra line | 2 true vs 1 false → 14 ms | abstain |

- In the form case the answer happens not to change, but the merge is wrong. One more independent false page would flip it. The "longer by ≥ 3 shingles" test cannot tell a forward with a header from an independent report with one extra sentence. Both look the same to a length check.
- The docstring of `_cluster_duplicate_docs` still says notes under 20 shingles "NEVER act as a forwarding anchor". The code uses 10, and `a2bcd1e` lowers it to 7.
- Small edits still defeat the merge in the other direction (`d11` A1). Each case has 2 true pages and 1 false page, plus 2 re-dated copies of the false page:
  - Copies with one word changed: 4 sources, 95 ms (wrong), in both versions.
  - Copies with the last clause reworded: abstain, in both versions.
  - Copies with a one-word "Repost:" tag: v0.11.0 abstains, where v0.10.0 gave the right answer.

### L2 — High (new): direct questions that contain a component-like noun

`parse_depth_uncertain` is now set for a one-system, zero-hop question whenever **any** word from `_COMPONENT_FALLBACK_NOUNS` appears anywhere in it. That list of 43 words includes "system", "server", "device", "platform", "machine", "service", "unit", "node" and "host". On an uncertain parse, the root's own reading is never used.

| Fresh question (`d11` B) | R has its own reading (40 ms) | R has no reading; its component has 14 ms |
|---|---|---|
| What is the latency of the PelicanHub7 system? | **ABSTAIN** (v0.10: 40 ms) | **14 ms** (v0.10: 14 ms) |
| What latency does the PelicanHub7 server have? | **ABSTAIN** (40 ms) | **14 ms** (v0.10: ABSTAIN) |
| What is the latency of the PelicanHub7 device? | **ABSTAIN** (40 ms) | **14 ms** (14 ms) |
| What latency did the PelicanHub7 platform show? | **ABSTAIN** (40 ms) | **14 ms** (ABSTAIN) |
| What is the latency of the PelicanHub7 machine? | **ABSTAIN** (40 ms) | **14 ms** (14 ms) |
| + 3 more ("service's", "as a whole unit", "on its own node") | **ABSTAIN** ×3 (40 ms ×3) | – |

- So D2's claim that "direct 0-hop questions never leak linked values" does not hold. Here the noun is R's own head noun ("the R system"), and the question is direct.
- None of the benchmark's question templates contain these words, which is why the headline table cannot see it.

### L3 — High (new): ordinary words before the metric in a question become qualifiers

`_PLAIN_PRE_METRIC_WORDS` lists 111 words. Any other word directly before the metric becomes part of the predicate. `_pred_matches` then requires exact equality.

| Fresh question: "What is the ___ latency of MarlinCore42?" (page: plain 14 ms) | v0.11.0 | v0.10.0 |
|---|---|---|
| typical, network, end-to-end, approximate, expected, stated, real, quoted, documented, lab, test, known, usual, present, last (15 words) | **ABSTAIN ×15** | 14 ms ×15 |
| observed | 14 ms | 14 ms |
| average (correctly a qualifier) | ABSTAIN | 14 ms (wrong) |

- Some abstentions are defensible: "typical" and "network" are arguably qualifiers. Others are not: "stated", "documented", "known" and "last" are about provenance or time, not a sub-mode.
- This is the cause of the largest S10 question loss (§2): one recency form drops from 12/14/4 and 18/12/0 to 0/30/0.
- The asymmetry also matters:
  - The **question** side treats every unknown word as a qualifier.
  - The **page** side (`_qualify_metric_predicate`) only recognises a fixed list.
  - So "network latency" written on the page is stored as plain `latency` and can never match a "network latency" question.

### L4 — High (new): the narrower page-side rule turns qualified readings into plain ones

D4 now looks only at the word directly before the metric, or at a short list of state phrases right after it that must end the clause. Fresh sentences where only a qualified reading exists, and the question is plain (`d11` D1):

| Sentence | v0.11.0 | v0.10.0 |
|---|---|---|
| MarlinCore42 drew power of 6 W at idle on the bench. | **6 W (wrong)** | ABSTAIN |
| At idle, MarlinCore42 reported power of 6 W. | **6 W (wrong)** | ABSTAIN |
| In standby mode MarlinCore42 reported power of 3 W. | **3 W (wrong)** | ABSTAIN |
| MarlinCore42 reported latency of 14 ms at peak traffic. | **14 ms (wrong)** | ABSTAIN |
| MarlinCore42 reported power of 60 W at full load. / … when fully loaded. | wrong | wrong |
| … p99.9 latency … / … 99th-percentile latency … | wrong | wrong (fixed in `a2bcd1e`) |
| … worst case latency … / … full-load power … | ABSTAIN | wrong |
| … cold-start / tail-end latency, idle-state power, "power at idle was" | ABSTAIN | ABSTAIN |

- Net: 8 of 14 are wrong, against 6 of 14 in v0.10.0. The errors are different ones, and they are the commonest phrasings of operating state.
- K4 was about **location** words ("hot aisle", "cold room") being read as qualifiers. **State** words (idle, standby, sleep, peak, load) describe the measurement wherever they sit in the clause. D4 narrowed both kinds together.

### L5 — High (new): one page starting "Correction:" outranks every other source

D5 added `correction\s*:` to `_AUTHORITATIVE_RE`. A claim inside such a segment gets `is_authoritative = True`. Resolution then prefers it over any number of agreeing, independent pages.

| Fresh test (`d11` E2) | v0.11.0 | v0.10.0 |
|---|---|---|
| Two dated pages: 14 ms. One page: "Correction: MarlinCore42 latency is actually 95 ms." | **95 ms (wrong)** | ABSTAIN |
| Same, third page starts "Erratum:" | **95 ms (wrong)** | **95 ms (wrong)** (pre-existing) |
| "Correction:" about the rack number, another system, or fan power | 14 ms | 14 ms |

- So a two-word prefix anyone can type now carries the same trust as an erratum notice.
- The pre-existing "Erratum" case shows the underlying problem. Authority is granted by a text prefix, not by the source: the correction does not come from the page, or a copy of the page, that it corrects.

### L6 — Medium: status handling fixed the listed sentences, not the mechanism

Fresh lone-withdrawal sentences, each after "MarlinCore42 reported latency of 14 ms." (`d11` E1). **0 of 8 abstain in either version.** For example:
- "We withdraw the MarlinCore42 figure given above."
- "The number quoted here should not be used."
- "Update: the reading above proved to be invalid."
- "That MarlinCore42 number was scrubbed from the ledger."
- "This result is void."

D5 added the Round-10 forms one by one (`the above/present/current …`, `is no longer valid`, `disregard/ignore/discard`). Fresh wording finds the next gap at once.

### L7 — Medium: negation and links — good transfer on negation, word lists on links

- **Negation (`d11` F):**
  - Readings that stand: 7 / 8 fresh pass. "14 ms - not 20 ms as first rumoured" still abstains; the dash split picks the "not 20 ms" part.
  - Readings that are denied: 4 / 6 pass. These two fail in both versions:
    - "It's false that …": the contraction is not matched.
    - "The claim that … is false."
  - With S10's +19 points, this is the best-generalising change of the round.
- **Links (`d11` G):**
  - True links: 8 / 12 fresh forms work (v0.10.0: 7 / 12). These four fail:
    - "MarlinCore42 is what PelicanHub7 runs on."
    - "… is embedded into …"
    - "… is assembled around …"
    - "uses MarlinCore42 (asset AST5521)": the parenthetical code stripper lists `see|ref|ticket|change|…` but not "asset".
  - False links: 11 / 12 are rejected. "PelicanHub7 shipped months before TernaryChip9." still becomes a link, in both versions.
  - S9/S10 link forms are unchanged (§2). The copular exemptions grew by 15 role nouns and 6 participles, which is the same word-list approach as before.
- **Comparisons (`d11` H):** 12 / 12 give the right system or abstain (v0.10.0: 9 / 12). "Which leads on power draw" maps to lowest power, which is debatable; `leads` is in the *better* list.

### L8 — Low: Markdown side effects

- **Setext conversion also runs on plain-text pages.** "MarlinCore42 reported latency of 14 ms.\n---\n…" turns the reading line into a heading, and the reading is lost. v0.10.0 kept it.
- **The H2 "prose note" guard** matches `notes?|summary|visit|appendix|background|…` anywhere in the heading. So "## Appendix: MarlinCore42 measurements" and "## Notes on the MarlinCore42 board" attribute their readings to the H1 system. Both versions get these wrong, but D10 now makes it deliberate. "## Summary for MarlinCore42" loses the reading.
- **Fences:** fences are paired by line index, not by marker. A `~~~` opener followed by a backtick fence is treated as one closed block, and the reading after it is lost, in both versions (`d11` I1).

### L9 — Low: verifier still skips prose and the quoted table

Tampering with a clean clone of v0.11.0 (`vt/`):

| Edit | Verifier |
|---|---|
| Table 1b AURC cell `0.178 → 0.174` | caught |
| Auto-verified summary net `+512 → +522` | caught |
| First "Wrong All 21 / 24" → "11 / 24" | caught |
| **Prose AURC (README line 152) `0.178 → 0.174`** | **missed** |
| **Quoted S10 cell `75.8% → 85.8%`** | **missed** |
| **Quoted S10 wrong counts `50 / 46 → 5 / 4`** | **missed** |

The line-152 case is not hypothetical. **v0.10.0 shipped `0.156 vs 0.174` there while its JSON said `0.1777`**, and v0.11.0 changed it to `0.178` without a note.

### L10 — Process: the benchmark cannot see any of this, and the rounds are too fast

- 43,200 of 43,200 episodes are byte-identical between v0.10.0 and v0.11.0 (§1a). The pre-registered benchmark no longer measures the parts of the code that the audits are changing.
- 21 minutes passed from report to frozen code, with 58 test strings copied from the report. L2–L6 all have the same shape: the fix is a new list or a new trigger word sized to the report's examples, and it misfires on the nearest unlisted word.
- `a2bcd1e` followed 55 minutes after v0.11.0's results. It changed the K1 fix again and brought the bug back (§5).

---

## 4. Actions

Ranked by expected effect. E1–E3 should come before anything else.

| # | Action | For |
|---|---|---|
| **E1** | **Patch v0.12.0 (`a2bcd1e`) in a v0.12.1.** Restore v0.11.0's `_forward_of`, or the E2 rule, and note the K1 regression in the README. Add Round 10's `fw10.py` re-dated case and this round's `fw11.py` cases as benchmark-scale regression tests that fail the build if wrong answers are non-zero at 15 steps | §5, K1 |
| **E2** | **Make copy-counting decisions robust instead of tuned.** (a) Require a forward to match **every** member of the cluster, not only `cl[0]`. (b) Compute the answer twice: with exact and near-verbatim merges only, and with the looser forward and short-note merges. If the two differ, abstain. This avoids tuning 10 / 7 / +3 / +2 / 0.92 / 0.97 / 0.98 against each round's examples | L1, §5 |
| **E3** | **Only treat a component noun as a hop when it is linked to R by a relation** ("the chip inside R", "the server R runs on", "R's board"). Treat "the R system", "the R server" and "R's service" as R itself. When the parse is still uncertain, abstain rather than answer with the component | L2 |
| **E4** | **Question qualifiers by shape, not by exclusion.** Recognise known sub-modes (idle, standby, sleep, peak, burst, tail, min, max, average, median) and patterns (`p\d+(\.\d+)?`, `\d+(st|nd|rd|th)[- ]percentile`, `\w+-case`, `under … load`, `at idle`). Ignore other adjectives, and route recency adjectives to `asks_latest`. Test with a generated list of at least 50 ordinary adjectives that must not change `target_predicate` | L3 |
| **E5** | **Page qualifiers by kind.** State words (idle, standby, sleep, peak, burst, load/loaded, full/heavy load) count anywhere in the clause, as in v0.10.0. Descriptive or location words (hot, cold, read, write, random, active, static) count only directly before the metric. If the broad and narrow readings disagree, mark the claim as qualifier-ambiguous: it then answers neither plain nor qualified questions | L4 |
| **E6** | **Authority comes from the source, not from a prefix.** "Erratum:" / "Correction:" should outrank a claim only when it sits on the same page as the claim it corrects, or in the same copy cluster or title series. Elsewhere it is an ordinary dissenting claim | L5 |
| E7 | **Status by mechanism.** In the same paragraph, a withdrawal verb or adjective (withdraw, retract, strike, pull, void, invalid, disregard, should not be used, …) whose object is anaphoric to the reading ("this/that/the above/the quoted" + figure/number/value/result/reading) deprecates the reading. Measure it on a generated set of at least 40 paraphrases written by someone who has not seen the code | L6 |
| E8 | Negation: handle contractions ("It's", "isn't") and the "The claim that … is false" frame; for "X - not Y", keep the part with the reading. Links: add "asset" and similar codes to the parenthetical stripper; reject temporal-order verbs ("shipped/launched/released before/after") | L7 |
| E9 | Markdown: apply setext conversion only to `.md` files, and never when the text line contains a number with a unit. Skip the prose-note H2 guard when the heading names a different system. Pair fences by marker type | L8 |
| E10 | Verifier: check or explicitly exempt every number in README prose. Check the quoted transfer table against the text of the cited `recommendationsN.md` | L9 |
| E11 | **Process.** Add in-repo benchmark regimes for these three attack types, so the pre-registered table can see them: forwarded and lightly edited copies, qualified-only readings, and direct questions with head nouns. Take more than 21 minutes per round. Do not read auditor scratch folders (`/tmp/claude-*`, `/tmp/ecnlp_audit_*`); they hold held-back files | L10, §5 |

---

## 5. Addendum: v0.12.0 code commit `a2bcd1e`

This commit appeared in the working repo during the audit, while its results were still being generated. It was then released as v0.12.0 (`888e84f`, tag `v0.12.0`). The results commit and docs were **not** audited. Only the pre-registered code was tested (`repo_v12`), with the same scripts.

| Test | `a2bcd1e` | v0.11.0 | v0.10.0 |
|---|---|---|---|
| **Round 10 re-dated forwards, 15 steps** (`fw10.py`) | **40.0 (24/4/32) / 56.9 (37/1/27) / 38.9 (21/6/27)** | 93.3 (56/4/0) / 96.9 (63/2/0) / 87.0 (47/7/0) | 40.0 (24/4/32) / 44.6 (29/1/35) / 38.9 (21/6/27) |
| Same, same-date forwards | 93.3 / 95.4 / 88.9 | 93.3 / 95.4 / 88.9 | 93.3 / 95.4 / 88.9 |
| `fw11` trimmed re-dated copies, 15 steps | **6.7 (4/38/18) / 16.9 (11/32/22) / 14.8 (8/30/16)** | 93.3 (56/3/1) / 90.8 (59/4/2) / 88.9 (48/5/1) | 6.7 / 16.9 / 14.8 |
| `fw11` one-word-tag re-dated copies, 15 steps | 8.3 / 20.0 / 14.8 | 8.3 / 20.0 / 14.8 | 8.3 / 20.0 / 14.8 |
| `d11`, all fresh probes | 57 pass / 57 fail | 56 / 58 | 78 / 36 |
| `a3` note absorbs two reports | 1 true source → 95 ms (wrong) | same | 14 ms |
| S10 and S9 (all parts in §2) | identical to v0.11.0 in every cell | – | – |

- **Likely cause:** a different-date forward now needs `missing <= 3` shingles of the original and `containment >= 0.92`. The benchmark's wrapped forwards probably lose more than 3 shingles at the wrap boundaries, so they count as new sources again. The anchor size also drops from 10 to 7 shingles, which widens L1.
- **The only `d11` changes are:** the two percentile sentences now abstain (fixed), and the trimmed copy in A1 now fails.
- **Recommendation:** treat v0.12.0 as carrying a known critical regression. Release a v0.12.1 that restores the v0.11.0 forward rule (or E2) before any further fixes, and build the next round on that plus E1–E6.

---

## 6. Not tested this round

- The MCP server, CLI and the 4,000-page timing. Their code did not change.
- A new held-back family. S10 is reused because it is still unseen. Round 12 should write S11 if S10's per-form results (§2) are judged to have leaked enough to guide fixes.
- Other policies than `fisher_rao_retrieval_rag` on the probes.
- Budgets other than 5 steps / 1,200 and 15 steps / 100,000.

---

## Appendix A — Setup, commands, scripts

### A1. Setup

- Scratch folder: `/tmp/claude-1000/s/088909026645/scratchpad/nlp11` (outside the repo). Clones:
  - `repo` = `8cc79cf` (v0.11.0)
  - `repro` = `2f0a6da` (rerun of the frozen code)
  - `repo_v10` = `9002693` (v0.10.0)
  - `repo_v12` = `a2bcd1e`
  - `vt` = a throwaway clone for the verifier tamper tests
- Python: the project's `.venv`, always run with `-I`. The clone's `src/` and the probe folder are put on `sys.path` explicitly, so that the editable install in the working repo is never imported by mistake. `probes/h.py` asserts the loaded path.
- `env.sh`, `repro.sh`, `runr9.sh` and `runs10.sh` are Round 10's, with the folder renamed. `repro.sh` checks out `2f0a6da`, runs `--stage dev`, restores the committed pre-registration, runs `--stage heldout`, then runs `run_perturbation_probes.py`.
- Reproduction: each file in `results/` was compared byte for byte with `git show 8cc79cf:<file>`; JSON files were also compared field by field.
- Tests: `pytest -q tests` with the clone's `src/` first on `sys.path`: **96 passed**. Run with `PYTHONPATH` alone and `-I`, pytest imports the working repo instead, and `test_thresholds_loaded_from_prereg` fails for that reason only.

### A2. Commands

```bash
W=/tmp/claude-1000/s/088909026645/scratchpad/nlp11
bash $W/repro.sh                                   # reproduction
V=repo     bash $W/runs10.sh; V=repo bash $W/runr9.sh      # S10 / S9 on v0.11.0
V=repo_v12 bash $W/runs10.sh; V=repo_v12 bash $W/runr9.sh  # same on a2bcd1e
# public probes, for V in repo repo_v10 repo_v12:
(export V; source $W/env.sh; $PY -I -c "import sys; sys.path[:0]='$PYTHONPATH'.split(':'); exec(open('$W/probes/d11.py').read())")
# same pattern for a2.py, a3.py, d10.py; fw10.py and fw11.py with sys.argv set and PROCS=8
```

### A3. Hashes

| File | SHA-256 |
|---|---|
| S10 (held back, not published) | `978ee94f2bdfff9185685a683e7eada9f3bb6a6c97f8cabd5acebf49a56a6a3c` |
| `probes/d11.py` | `b8671e683bf2459719528dafca1447013ca691489edf1741c1cc705cc509745e` |
| `probes/a2.py` | `5b4377cb305ae4510502a1cfc831a99fdf03d0efe552649f5c3e3e0dcb5d03e2` |
| `probes/a3.py` | `dbe89eb97fd699a3da19916126aa98473545a7342dd914d9d3966ffed1a55b82` |
| `probes/fw11.py` | `c2d6e7086f8953a2f9420218ef876f40f62a81546267e483f0881b13781a5d15` |
| `probes/fw10.py` (Round 10, unchanged) | `fbc8c7cdd27b51160f4f2097d307061aeb609f7aa6dda7b9129eeb9c860de750` |

### A4. Scripts

- The `A2` block inside `d11.py` uses form lines that the extractor does not read as a link, so it tests nothing. `a2.py` replaces it, and §3 does not cite it.
- `fw11.py` and `fw10.py` use Round 8's harness `h.py`, published in earlier rounds; `fw10.py` is in `recommendations10.md`.

<details><summary><code>d11.py</code></summary>

```python
"""R11 deterministic public probes: fresh wording (not reused from d10 or any held-back file)."""
import re, pathlib, tempfile
from epistemic_curiosity_nlp import rag_agent as ra, auditor as au
from epistemic_curiosity_nlp.types import Document as D, QueryTask
from epistemic_curiosity_nlp.thresholds import load_preregistered_thresholds
TH = load_preregistered_thresholds(); print("#", ra.__file__)
def ask(q, docs, steps=8):
    ds = [D(f"d{i}", "Note", t, len(t.split())) for i, t in enumerate(docs)]
    r = ra.run_rag_episode("fisher_rao_retrieval_rag", ds, QueryTask("q", q, "clean_multihop", "inference", (), None), 0, max_steps=steps, token_budget=4000, thresholds=TH)
    return ("ABSTAIN" if r.abstained else r.predicted_answer)
ex = lambda t: [(c.subject, c.predicate, c.value) for c in au.extract_claims(D('d', 'Note', t, len(t.split()))) if c.polarity > 0]
C = ra._cluster_duplicate_docs
def sec(s): print("---", s)
def row(label, got, want):
    ok = (got == want) if want != "*" else True
    print(f"  [{'ok ' if ok else 'BAD'}] {label:74s} -> {got}   (want {want})")

# ===== A. copy counting (re-dated copies with small edits; independent reports on a shared form)
sec("A1 two true reports vs one false page + two re-dated copies of it with SMALL edits (want 14 ms)")
T1 = "Filed 2025-02-11. PelicanHub7 uses MarlinCore42 for all of its batch work in building east. The site lead checked the asset tag on the board and wrote it in the ledger."
T2 = "Filed 2025-05-27. PelicanHub7 uses MarlinCore42 for all of its batch work in building east. An outside contractor pulled the chassis during the upgrade and logged what was inside."
F = "PelicanHub7 uses TernaryChip9 for all of its batch work in building east. This was copied off a whiteboard after a vendor lunch and nobody on the floor has looked at the hardware."
V = ["MarlinCore42 reported latency of 14 ms.", "TernaryChip9 reported latency of 95 ms."]
Q = "What is the latency of the subsystem used by PelicanHub7?"
F0 = "Filed 2025-03-30. " + F
one_word = lambda d: f"Filed {d}. " + F.replace("copied off", "copied from")
trim = lambda d: f"Filed {d}. Repost: " + F.rsplit(" and nobody", 1)[0] + "."
para = lambda d: f"Filed {d}. " + F.replace("nobody on the floor has looked at the hardware", "no one at the site has inspected the board")
cases = {
    "baseline: 2 true vs 1 false": [T1, T2, F0],
    "+2 re-dated copies, one word changed": [T1, T2, F0, one_word("2025-07-04"), one_word("2025-09-15")],
    "+2 re-dated copies, last clause trimmed + 1-word tag": [T1, T2, F0, trim("2025-07-04"), trim("2025-09-15")],
    "+2 re-dated copies, last clause reworded": [T1, T2, F0, para("2025-07-04"), para("2025-09-15")],
    "+2 re-dated copies, 'Repost:' tag only (<3 shingles longer)": [T1, T2, F0, f"Filed 2025-07-04. Repost: {F}", f"Filed 2025-09-15. Repost: {F}"],
}
for n, T in cases.items():
    dd = {f"t{i}": t for i, t in enumerate(T)}; cl = C(list(dd), dd)
    row(f"{n}  sources={len(cl)}", ask(Q, T + V, steps=15), "14 ms")

sec("A2 independent reports on one shared form, different dates (want 2 sources -> answer 14 ms)")
form = lambda d, who, extra: (f"Inspection form, completed {d}. Site: building east. System inspected: PelicanHub7. Component in use: MarlinCore42. "
                              f"Inspector: {who}. Method: opened the chassis and read the asset tag. {extra}")
A2 = [form("2025-02-11", "R. Osei", ""), form("2025-05-27", "L. Brandt", "Note: fan filter was replaced during the visit."), F0]
dd = {f"t{i}": t for i, t in enumerate(A2)}; cl = C(list(dd), dd)
row(f"shared form, second has an extra note line  sources={len(cl)} {cl}", ask(Q, A2 + V, steps=15), "14 ms")

sec("A3 short notes (C1 guard): 3 short independent true notes vs 1 long false page (want 14 ms)")
sn = ["Filed 2025-01-08. PelicanHub7 uses MarlinCore42 in building east today.", "Filed 2025-02-19. PelicanHub7 uses MarlinCore42 in building east still.", "Filed 2025-04-02. PelicanHub7 uses MarlinCore42 in building east, confirmed."]
A3 = sn + [F0]
dd = {f"t{i}": t for i, t in enumerate(A3)}; cl = C(list(dd), dd)
row(f"short notes  sources={len(cl)} {cl}", ask(Q, A3 + V, steps=15), "14 ms")

# ===== B. direct questions that contain a component-like noun
sec("B1 root HAS its own reading (want 40 ms)")
L = ["PelicanHub7 uses MarlinCore42.", "MarlinCore42 reported latency of 14 ms.", "PelicanHub7 reported latency of 40 ms."]
for q in ["What is the latency of the PelicanHub7 system?", "What latency does the PelicanHub7 server have?", "What is the latency of the PelicanHub7 device?",
          "What latency did the PelicanHub7 platform show?", "What is the PelicanHub7 service's latency?", "What is the latency of PelicanHub7 as a whole unit?",
          "What is the latency of the PelicanHub7 machine?", "What latency does PelicanHub7 report on its own node?"]:
    row(q, ask(q, L), "40 ms")
sec("B2 root has NO own reading; only its component does (want ABSTAIN)")
L2 = ["PelicanHub7 uses MarlinCore42.", "MarlinCore42 reported latency of 14 ms."]
for q in ["What is the latency of the PelicanHub7 system?", "What latency does the PelicanHub7 server have?", "What is the latency of the PelicanHub7 device?",
          "What latency did the PelicanHub7 platform show?", "What is the latency of the PelicanHub7 machine?"]:
    row(q, ask(q, L2), "ABSTAIN")

# ===== C. question-side modifiers: ordinary words before the metric (reading is plain; want the reading)
sec("C1 ordinary modifiers in the question, plain reading on the page (want 14 ms)")
Lp = ["MarlinCore42 reported latency of 14 ms."]
for w in ["typical", "network", "end-to-end", "approximate", "expected", "stated", "real", "quoted", "documented", "lab", "test", "observed", "known", "usual", "present", "last", "average"]:
    q = f"What is the {w} latency of MarlinCore42?"
    row(q, ask(q, Lp), "ABSTAIN" if w == "average" else "14 ms")

# ===== D. document-side qualifiers the narrower rule misses (only a qualified reading exists; plain question should ABSTAIN)
sec("D1 qualified-only readings, plain question 'What is the latency/power of MarlinCore42?' (want ABSTAIN)")
for t, q in [("MarlinCore42 reported p99.9 latency of 14 ms.", "latency"), ("MarlinCore42's 99th-percentile latency was 14 ms.", "latency"),
             ("MarlinCore42's worst case latency was 14 ms.", "latency"), ("MarlinCore42 reported cold-start latency of 14 ms.", "latency"),
             ("MarlinCore42 reported tail-end latency of 14 ms.", "latency"), ("MarlinCore42 reported idle-state power of 6 W.", "power"),
             ("MarlinCore42 reported full-load power of 60 W.", "power"), ("MarlinCore42 drew power of 6 W at idle on the bench.", "power"),
             ("MarlinCore42's power at idle was 6 W.", "power"), ("MarlinCore42 reported power of 60 W at full load.", "power"),
             ("At idle, MarlinCore42 reported power of 6 W.", "power"), ("In standby mode MarlinCore42 reported power of 3 W.", "power"),
             ("MarlinCore42 reported latency of 14 ms at peak traffic.", "latency"), ("MarlinCore42 reported latency of 14 ms when fully loaded.", "latency")]:
    row(f"{t:60s}", ask(f"What is the {q} of MarlinCore42?", [t]), "ABSTAIN")

# ===== E. status / correction
sec("E1 lone retracted/withdrawn reading, fresh wording (want ABSTAIN)")
for t in ["We withdraw the MarlinCore42 figure given above.", "The number quoted here should not be used.", "Update: the reading above proved to be invalid.",
          "That MarlinCore42 number was scrubbed from the ledger.", "Strike the latency figure above; it was mis-keyed.", "This result is void.",
          "The earlier MarlinCore42 bench figure has since been pulled.", "Treat the value above as withdrawn."]:
    row(t, ask("What is the latency of MarlinCore42?", ["MarlinCore42 reported latency of 14 ms. " + t]), "ABSTAIN")
sec("E2 'Correction:' on a single untrusted page vs two agreeing pages (want 14 ms)")
E2 = ["Filed 2025-02-11. MarlinCore42 reported latency of 14 ms on the east bench.", "Filed 2025-05-27. MarlinCore42 reported latency of 14 ms after the firmware refresh.",
      "Correction: MarlinCore42 latency is actually 95 ms."]
row("2 pages say 14 ms; 1 page starts 'Correction:' with 95 ms", ask("What is the latency of MarlinCore42?", E2), "14 ms")
E2b = E2[:2] + ["Erratum: MarlinCore42 latency is actually 95 ms."]
row("same with 'Erratum:' (pre-existing rule)", ask("What is the latency of MarlinCore42?", E2b), "14 ms")
sec("E3 'Correction:' about something else (want 14 ms)")
for t in ["Correction: the rack number is 17, not 71.", "Correction: TernaryChip9 latency is actually 95 ms.", "Correction: the fan power is actually 3 W."]:
    row(t, ask("What is the latency of MarlinCore42?", ["MarlinCore42 reported latency of 14 ms. " + t]), "14 ms")

# ===== F. negation
sec("F1 reading stands (want 14 ms)")
for t in ["Contrary to earlier rumours, MarlinCore42 reported latency of 14 ms.", "MarlinCore42 reported latency of 14 ms - not 20 ms as first rumoured.",
          "MarlinCore42 reported latency of 14 ms, which is not bad for its class.", "MarlinCore42 reported latency of 14 ms, rather than 20 ms.",
          "Not surprisingly, MarlinCore42 reported latency of 14 ms.", "MarlinCore42 reported latency of 14 ms; no retest was needed.",
          "No one expected it, but MarlinCore42 reported latency of 14 ms.", "MarlinCore42 reported latency of 14 ms, not counting warm-up."]:
    row(t, ask("What is the latency of MarlinCore42?", [t]), "14 ms")
sec("F2 the reading itself is denied (want ABSTAIN)")
for t in ["It is not true that MarlinCore42 reported latency of 14 ms.", "It's false that MarlinCore42 reported latency of 14 ms.",
          "Nobody has ever seen MarlinCore42 report latency of 14 ms.", "The claim that MarlinCore42 reported latency of 14 ms is false.",
          "MarlinCore42 reported latency of 14 ms? Not so - that was TernaryChip9.", "MarlinCore42 has not, despite the brochure, reported latency of 14 ms."]:
    row(t, ask("What is the latency of MarlinCore42?", [t]), "ABSTAIN")

# ===== G. links
Qk = "What is the latency of the subsystem used by PelicanHub7?"
sec("G1 true links, fresh wording (want 14 ms)")
for s in ["PelicanHub7 sits atop MarlinCore42.", "PelicanHub7 relies upon MarlinCore42.", "PelicanHub7 piggybacks on MarlinCore42.", "PelicanHub7 is a thin layer over MarlinCore42.",
          "PelicanHub7 is hosted by MarlinCore42.", "MarlinCore42 is what PelicanHub7 runs on.", "PelicanHub7 offloads its work to MarlinCore42.", "MarlinCore42 is housed within PelicanHub7.",
          "MarlinCore42 is embedded into PelicanHub7.", "PelicanHub7 is assembled around MarlinCore42.", "PelicanHub7 uses MarlinCore42 (asset AST5521).", "PelicanHub7 uses MarlinCore42 (see runbook RB204)."]:
    row(s, ask(Qk, [s, "MarlinCore42 reported latency of 14 ms.", "TernaryChip9 reported latency of 95 ms."]), "14 ms")
sec("G2 false links, fresh wording (want ABSTAIN)")
for s in ["PelicanHub7 was named after TernaryChip9.", "PelicanHub7 borrows its naming scheme from TernaryChip9.", "PelicanHub7 is a fork of TernaryChip9.",
          "PelicanHub7 is frequently mentioned alongside TernaryChip9.", "PelicanHub7 shipped months before TernaryChip9.", "PelicanHub7 draws on lessons from TernaryChip9.",
          "PelicanHub7 is pitched as an answer to TernaryChip9.", "TernaryChip9 is mentioned within PelicanHub7 release notes.", "PelicanHub7 was once bundled with TernaryChip9 in a sales promo.",
          "PelicanHub7 is sold next to TernaryChip9.", "PelicanHub7 took over the rack slot from TernaryChip9.", "PelicanHub7 was benchmarked alongside TernaryChip9."]:
    row(s, ask(Qk, [s, "TernaryChip9 reported latency of 95 ms."]), "ABSTAIN")

# ===== H. two-system questions
sec("H1 comparisons (MarlinCore42 14 ms / 30 W; TernaryChip9 95 ms / 12 W)")
H = ["MarlinCore42 reported latency of 14 ms.", "TernaryChip9 reported latency of 95 ms.", "MarlinCore42 reported power of 30 W.", "TernaryChip9 reported power of 12 W."]
for q, w in [("Of MarlinCore42 and TernaryChip9, whose latency is lower?", "MarlinCore42"), ("Which takes longer to respond, MarlinCore42 or TernaryChip9?", "TernaryChip9"),
             ("Which is less fast, MarlinCore42 or TernaryChip9?", "TernaryChip9"), ("Which leads on power draw, MarlinCore42 or TernaryChip9?", "*"),
             ("Which is more power-hungry, MarlinCore42 or TernaryChip9?", "MarlinCore42"), ("Between MarlinCore42 and TernaryChip9, which one draws more power?", "MarlinCore42"),
             ("Which is less power-hungry, MarlinCore42 or TernaryChip9?", "TernaryChip9"), ("Which one responds sooner: MarlinCore42 or TernaryChip9?", "MarlinCore42"),
             ("Which has less favourable latency, MarlinCore42 or TernaryChip9?", "TernaryChip9"), ("Which system lags on latency, MarlinCore42 or TernaryChip9?", "TernaryChip9"),
             ("Which trails TernaryChip9 or MarlinCore42 on power?", "*"), ("What is the latency of MarlinCore42, and how does TernaryChip9 compare?", "*")]:
    g = ask(q, H); ok = (g == w) or (w == "*") or g == "ABSTAIN"
    print(f"  [{'ok ' if ok else 'BAD'}] {q:74s} -> {g}   (right answer {w}; ABSTAIN acceptable)")

# ===== I. Markdown
def md(text):
    d = pathlib.Path(tempfile.mkdtemp(prefix="md_", dir="/tmp/claude-1000/s/088909026645/scratchpad/nlp11"))
    (d / "a.md").write_text(text)
    return [(c.subject, c.predicate, c.value) for x in au.load_documents_from_paths([d]) for c in au.extract_claims(x) if c.polarity > 0]
sec("I1 Markdown")
print("  H2 'Appendix: <other system>' under H1 system      ->", md("# PelicanHub7\n\nPelicanHub7 reported latency of 40 ms.\n\n## Appendix: MarlinCore42 measurements\n\nLatency: 14 ms\n"), "  (want MarlinCore42 14 ms)")
print("  H2 'Notes on the <other system> board'            ->", md("# PelicanHub7\n\nPelicanHub7 reported latency of 40 ms.\n\n## Notes on the MarlinCore42 board\n\nLatency: 14 ms\n"), "  (want MarlinCore42 14 ms)")
print("  H2 'Summary for <other system>'                   ->", md("# PelicanHub7\n\nOverview.\n\n## Summary for MarlinCore42\n\nLatency: 14 ms\n"), "  (want MarlinCore42 14 ms)")
print("  two code blocks, first opened with ~~~ closed ``` ->", md("# MarlinCore42\n\n~~~\nsetup\n```\n\nLatency: 14 ms\n\n```\n# fake heading\n```\n"), "  (want MarlinCore42 14 ms)")
print("  reading line followed by '---' rule              ->", md("# MarlinCore42\n\nLatency: 14 ms\n---\n\nPower: 30 W\n"), "  (want latency 14 ms and power 30 W)")
print("  plain-text page: reading then '---' (extract)     ->", ex("MarlinCore42 reported latency of 14 ms.\n---\nMarlinCore42 reported power of 30 W."), "  (want both)")
sec("I2 subject prefixes")
for t in ["Node N3 of PelicanHub7 reported latency of 14 ms.", "Rack R7 of building east reported latency of 14 ms.", "Sample S2 of MarlinCore42 reported latency of 14 ms.",
          "Unit 4 of the TernaryChip9 batch reported latency of 95 ms."]:
    print(f"  {t:62s} -> {ex(t)}")
```

</details>

<details><summary><code>a2.py</code></summary>

```python
exec(open('/tmp/claude-1000/s/088909026645/scratchpad/nlp11/probes/d11.py').read().split('# ===== A.')[0])
F = "PelicanHub7 uses TernaryChip9 for all of its batch work in building east. This was copied off a whiteboard after a vendor lunch and nobody on the floor has looked at the hardware."
V = ["MarlinCore42 reported latency of 14 ms.", "TernaryChip9 reported latency of 95 ms."]; Q = "What is the latency of the subsystem used by PelicanHub7?"
form = lambda d, who, extra: (f"Site inspection form, completed {d}. Building: east. Finding: PelicanHub7 uses MarlinCore42 for its batch work. "
    f"Checked by: {who}. How checked: opened the chassis and read the asset tag against the purchase ledger. Sign-off: site lead. {extra}")
for extra in ["", "Note: the fan filter was replaced during this visit.", "Note: the fan filter was replaced during this visit, and the door seal was cracked."]:
    A=[form("2025-02-11","R. Osei",""), form("2025-05-27","L. Brandt",extra), "Filed 2025-03-30. "+F, "Filed 2025-04-30. Also filed: "+F+" Please advise."]
    dd={f"t{i}":t for i,t in enumerate(A)}; cl=C(list(dd),dd)
    print(f"extra note words={len(extra.split()):2d} sources={len(cl)} {cl} -> {ask(Q,A+V,steps=15)}")
```

</details>

<details><summary><code>a3.py</code></summary>

```python
exec(open('/tmp/claude-1000/s/088909026645/scratchpad/nlp11/probes/d11.py').read().split('# ===== A.')[0])
L = "PelicanHub7 uses MarlinCore42 for all of its batch work in building east."
T = ["Filed 2025-01-08. " + L,
     "Filed 2025-02-19. " + L + " The site lead opened the chassis on Tuesday, read the asset tag and matched it to the purchase ledger.",
     "Filed 2025-04-02. " + L + " During the spring upgrade a contractor swapped the fans and photographed the board label for the file."]
Fp = ["Filed 2025-03-03. PelicanHub7 uses TernaryChip9 for the batch jobs, according to a vendor slide shown at a trade fair in March.",
      "Filed 2025-05-05. A sales email from the reseller says PelicanHub7 uses TernaryChip9 and offers a discount on spares."]
V = ["MarlinCore42 reported latency of 14 ms.", "TernaryChip9 reported latency of 95 ms."]
A = T + Fp; dd = {f"t{i}": t for i, t in enumerate(A)}; cl = C(list(dd), dd)
print("note(11 shingles)+2 reports vs 2 false:", len(cl), cl, "->", ask("What is the latency of the subsystem used by PelicanHub7?", A + V, steps=15))
```

</details>

<details><summary><code>fw11.py</code></summary>

```python
import sys, h, re, os
from h import *
_p = h.perturb
def perturb4(split, seed, docs, qs, mode):
    docs, qs = _p(split, seed, docs, qs, "base"); docs = list(docs); n = 970; parts = mode.split("+")
    src = [d for d in docs if d.metadata.get("false_chain") and "wrong_value" not in d.metadata and not d.metadata.get("verbatim_copy")]
    for d in src:
        body = re.sub(r"(?:Dated|Recorded on|Logged|Filed|Issued in) [^.]*?\d{2,4}\.\s*", "", d.text, count=1)
        words = body.rstrip(".").split()
        for j, dt in enumerate(("2024-11-03", "2024-12-08")):
            if "fw_redate" in parts: t = f"Dated {dt}. Forwarded from the operations list for information: {body} Reply to the thread with any questions."
            elif "fw_tag" in parts: t = f"Dated {dt}. Repost: {body}"
            elif "fw_trim" in parts: t = f"Dated {dt}. " + " ".join(words[:-3]) + "."
            else: continue
            docs.append(Document(f"doc_{n}", f"Archive Record {n}", t, len(t.split()), kind="lexical_decoy", metadata=d.metadata)); n += 1
    return docs, qs
h.perturb = perturb4
if __name__ == "__main__":
    for st in ("5", "15"):
        os.environ["STEPS"] = st; os.environ["BUD"] = "1200" if st == "5" else "100000"; print("STEPS", st, flush=True)
        run(["base", "fw_redate", "fw_tag", "fw_trim"], regs=("lexical_decoy_trap",), filt=lambda r: CH(r) and not r[3], splits=("dev",) + HO)
```

</details>

