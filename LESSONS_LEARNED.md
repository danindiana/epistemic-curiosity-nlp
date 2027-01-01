# Lessons Learned Across 46,445 Benchmark Trials & 21 Adversarial Audit Rounds

This document synthesizes what we empirically learned across **two repositories** and **twenty-one adversarial audit rounds** (8 rounds on the RL curiosity lab + 13 rounds on `epistemic-curiosity-nlp` through `v0.13.0`):

- **RL / Tabular + Neural Testbed (`artificial-curiosity`):** `2,165` trials across Noisy TV, Delayed Reward, Sparse Chain, and Contextual Bandit environments.
- **Document / Multi-Hop NLP Testbed (`epistemic-curiosity-nlp` `v0.13.0`):** `43,200` RAG episodes (`21,600` primary across Dev / Held-Out / Held-Out 2 + `21,600` matched-budget sweep episodes) and `1,080` Active Corpus Explorer trials, generated from a clean pre-registered Commit 2 (`358e1d8`, `git_dirty=False`, zero amends) with `5/5` SymPy proofs and `100/100` PyTest checks.

---

## 1. Core Empirical Findings Backed by Ablations

### Finding A: The Noisy-TV Failure Mode Transfers from RL to NLP — Online Repulsion & Contradiction-Seeking Drive `c_q_active`
- **In NLP (`boilerplate_noisy_tv`, 45% budget):** Naive `tfidf_novelty` locks onto high-IDF random hex/ticket IDs in boilerplate chatter (`48.4%–50.5%` noise, `10.87–11.33` unique claims).
- **What actually works (verified by Round-7/8 component ablations):**
  - **Online repulsion** from already-read noisy embeddings in `c_q_active` cuts boilerplate reads from `27.0%` (without repulsion on Held-Out) to **`18.5%` (Dev), `18.3%` (Held-Out), and `18.4%` (Held-Out 2)** (`17.70–17.90` unique claims, all $p_{\text{holm}} \le 6.41 \times 10^{-6}$).
  - **The contradiction-seeking term** drives Held-Out resolutions (dropping from `0.97` to `0.40` when removed in Round-8 ablation). In `v0.9.0`, `c_q_active` achieves **`0.97 / 0.10`** (Held-Out) and **`1.20 / 0.07`** (Held-Out 2) correct/wrong resolutions per instance — significantly beating `tfidf_novelty`, `sequential`, `random`, and `shortest_first` on Held-Out ($p_{\text{holm}} \le 0.0013$; vs. `longest_first` $p_{\text{holm}} = 0.0606$) and beating `sequential`, `random`, and `shortest_first` on Held-Out 2 ($p_{\text{holm}} = 0.0012$; vs. `tfidf_novelty` $p_{\text{holm}} = 0.0534$, `longest_first` $p_{\text{holm}} = 0.2513$).
  - **What does NOT drive the gain:** Online variance inflation has negligible effect on `c_q_active` (`18.3%` vs. `18.3%` boilerplate read when removed).

### Finding B: Explicit Structural Abstention & Zero Coin-Flip Guessing Drive Calibration, While Unseen-Wording Transfer Remains the True Generalization Bar
- Round-7/8 ablations (`F6`, `G4`) showed that apparent threshold-gate accuracy gaps in `v0.7.0` and `v0.8.0` came from unlinked guessing (`v0.7.0`) and coin-flip guessing on incomplete comparisons (`v0.8.0`: `8 right / 8 wrong` HO, `10 right / 9 wrong` HO2).
- In **`v0.13.0`**, dual-clustering copy robustness (`E1`/`E2`: substantive `>= 18`-shingle floor + all-member mutual overlap `>= 0.55` + strict-vs-loose abstention on disagreement) permanently fixes `v0.12.0`'s `K1` regression (`0` wrong at 15 steps on benchmark-scale `fw_redate`/`fw_tag`/`fw_trim`), cuts `fc_flip` wrong answers from `22/28 → 16/17`, and keeps `fisher_rao_retrieval_rag` #1 by Net $C-W$ on both held-out splits (**`89.8%` Dev / `88.5%` HO / `85.0%` HO2**, `Wrong All 21 / 23`, `Net C-W +510 / +487` vs. `entropy_only_rag` `+508 / +476`).
- **Critical transfer caveat (`J2`, `K2`, `L10`, `E1–E10`):** In-repo Held-Out / Held-Out 2 templates are visible to the implementer — indeed, `v0.10.0` and `v0.11.0` produced byte-identical in-repo archives while differing dramatically on unseen wording (`recommendations11.md` §2: `v0.11.0` lifted unseen `S10` negation-scope wrappers by `+19 pp` to `88.3 / 86.5%`, halved `S10` question wrong answers from `50/46 → 22/20`, and lifted `S10` all-reworded combined to `52.5 / 50.5%`, `Net +281 / +276`, while also introducing `L2` head-noun and `L3` exclusion-list blind spots). `v0.13.0` replaces exclusion lists with positive shape/kind rules (`E3–E5`), source-scoped authority (`E6`), and mechanism-based withdrawals (`E7`), pending external Round-12 verification.
- **Exact trajectory-matched equivalence & within-policy AURC advantage (Table 2):** On identical trajectories with zero comparison guessing, Dev-tuned EU, Dev-tuned total entropy $H$, and threshold-free **Rule-Only** achieve **identical accuracy (`+0.00 pp`, exact `[+0.00, +0.00]` on both Seed CI and 2-Way CI)** across all 5 Table-2 policies on both splits. The statistically verified contribution of Dirichlet EU is **within-policy selective-prediction risk-coverage ranking** on chain questions across all 5 Table-2 policies (`fisher_rao`: `0.159 vs 0.177`, $\Delta=+0.018$ `[+0.004, +0.035]`, tie-order-invariant, HO; `0.202 vs 0.215`, $\Delta=+0.013$ `[+0.002, +0.027]` HO2; note `fixed_topk_cosine` on HO2 is an exception at `0.825 vs 0.828` favoring $H$).
- **Inert Fisher–Rao variance updates in single-episode RAG:** Round-7 ablation proved that removing `record_access` changes `0/1,200` RAG episodes because already-read documents are excluded from subsequent searches, and replacing the Fisher–Rao kernel with cosine leaves accuracy essentially unchanged (`88.8%` vs. `89.0%` HO; `85.5%` vs. `85.2%` HO2; `fisher_rao` vs. `logtoku` $+0.50\text{ pp}$ $p_{\text{holm}}=0.766$ HO, $+0.50\text{ pp}$ $p_{\text{holm}}=0.75$ HO2).

### Finding C: Budget Crossover & Honest Nulls
- At **$B = 180$ tokens**, 1-doc/step policies (`gehc_nlp_belief_shift` **`54.5%`** @ `145` tok, `c_q_no_cost` `51.8%` @ `147` tok, `c_q_hybrid_curiosity` `51.3%` @ `148` tok) beat all 2-doc/step policies (`46.8%–47.5%` @ `160` tok), while 2-doc/step policies dominate from $B \ge 260$ upward.
- **Honest nulls:** `c_q_hybrid_curiosity` vs. `c_q_no_cost` (`+0.33 pp` HO $p_{\text{holm}}=0.6564$; `+0.17 pp` HO2 $p_{\text{holm}}=0.8473$), and `committee_plus_sheaf` trails `committee_disagreement_rag` (`-1.50 pp` HO $p_{\text{holm}}=0.0137$; `-2.00 pp` HO2 $p_{\text{holm}}=0.0137$).

---

## 2. Methodological Lessons Across Ten External Audit Rounds

### Lesson 1: Make Epistemic Status, Link Direction, and Bounds Local Relations — Never Document-Wide Flags (`Round 6–7`)
- **Claim-scoped status (`A1`):** Any document-wide flag (`doc_is_deprecated`, `doc_has_supersession`, `doc_is_copy_echo`, `text_has_auth_header`) inevitably leaks onto unrelated claims or breaks on ordinary sentences (`"This rack was previously withdrawn"`, `"This value has not been retracted"`). Two-pass relation attachment scoped to matching entity/value/prior-segment claims with negation/conditional guards closes this class of bug cleanly.
- **Directed links (`A3`):** Undirected links cannot represent shared components without walking backwards to sibling users (`3.3% / 6.7%` with 2+ sharers, `50/90` wrong when component values are missing). Using English prepositional/voice grammar to direct `user -> component` links fixes multi-user graphs at arbitrary hop depth without brittle verb lists.
- **Local modifiers (`A10`):** Global clause regexes for `"over"` / `"under"` / `"at least"` drop valid readings like `"12 ms over 3 runs"` or `"12 ms, under 400 W load"`; attaching bound/expectation guards locally to the prefix immediately preceding the candidate measurement separates true readings from bounds cleanly.

### Lesson 2: Hold Out Question Wording and Verify Tables by Exact Regeneration (`Round 7 A2, A6`)
- Sharing five question templates across Dev, Held-Out, and Held-Out 2 masked a brittle question parser until Round-7 paraphrased probes doubled wrong answers. Making all 6 question roles strictly disjoint across all 3 splits (`dd82016`) turns question generalization into a first-class measured invariant.
- Substring table verifiers (`expected not in row`) fail silently whenever duplicate numbers appear in a row (`289/884` falsified cells missed in `v0.7.0`). Generating every table deterministically from `results/*.json` into `<!-- AUTO:TABLE_*:START/END -->` blocks and verifying exact byte equality closes the gap completely.

### Lesson 3: Separate Theoretical Identities from Empirical Causal Attribution (`Round 7 A7, A11, A12`)
- Proving a mathematical identity symbolically (e.g., $\lambda_{\min} > 0$ on a twisted 3-cycle sheaf, or Fisher–Rao inverse-variance monotonicity) does **not** prove that term caused an empirical benchmark gain. Every causal claim requires a component-removal ablation (`record_access` removal, repulsion removal, rule-only vs. EU gate, 2-value pairwise fiber vs. 3-cycle $H^1$ obstruction), and scaling to real workloads requires exact $O(K^2)$ class-reduced computation rather than $O(N^3)$ dense matrices.

### Lesson 4: Property Tests & Self-Written Neighbor Suites Prevent Report-Example Overfitting (`Round 10 D1–D10`)
- Rapid patches written directly against an audit report's examples (`v0.10.0`: 8 minutes from report to pre-registration) routinely introduce regressions on nearby phrasings (`K1` re-dated wrapped forwards, `K2` two-system comparisons & direct-question leakage, `K4` whole-clause qualifier stealing, `K6` `[a-z]+side` blocking `"placed inside"`). Pairing every mechanism fix with randomized property tests and `10–15` self-written neighbor variations immediately caught edge cases (such as `"what latency appeared in the telemetry sheet?"` and `"KestrelNet12's measured latency"`) *before* Commit 2 freeze.
