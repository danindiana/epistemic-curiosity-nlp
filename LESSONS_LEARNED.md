# Lessons Learned Across 46,445 Benchmark Trials & 15 Adversarial Audit Rounds

This document synthesizes what we empirically learned across **two repositories** and **fifteen adversarial audit rounds** (8 rounds on the RL curiosity lab + 7 rounds on `epistemic-curiosity-nlp` through `v0.7.0`):

- **RL / Tabular + Neural Testbed (`artificial-curiosity`):** `2,165` trials across Noisy TV, Delayed Reward, Sparse Chain, and Contextual Bandit environments.
- **Document / Multi-Hop NLP Testbed (`epistemic-curiosity-nlp` `v0.7.0`):** `43,200` RAG episodes (`21,600` primary across Dev / Held-Out / Held-Out 2 + `21,600` matched-budget sweep episodes) and `1,080` Active Corpus Explorer trials, generated from a clean pre-registered Commit 2 (`git_dirty=False`) with `5/5` SymPy proofs and `74/74` PyTest checks.

---

## 1. Core Scientific Findings That Survived Six External Adversarial Audits

### Finding A: The Noisy-TV Failure Mode Transfers from RL to NLP — and Online Fisher-Rao + $C(q)$ Defeats It
- **In NLP (`boilerplate_noisy_tv`, 45% budget):** Naive `tfidf_novelty` locks onto high-IDF random hex/ticket IDs in boilerplate chatter (`48.0%–50.8%` noise, `10.83–11.43` unique claims).
- **What works:** Online variance inflation + repulsion from already-read noisy embeddings in **`c_q_active`** cuts boilerplate reads to **`18.4%` (Dev), `18.3%` (Held-Out), and `18.5%` (Held-Out 2)** (`17.60–17.90` unique claims, all $p_{\text{holm}} \le 6.81 \times 10^{-6}$).
- **Correct-only contradiction resolution (`W5`):** At 45% budget, `c_q_active` achieves **`0.93 / 0.17`** (Held-Out) and **`1.03 / 0.03`** (Held-Out 2) correct/wrong resolutions per instance — beating all 5 baselines significantly on Held-Out ($p_{\text{holm}} \le 0.0472$), while beating `sequential`, `random`, and `shortest_first` on Held-Out 2 ($p_{\text{holm}} \le 0.0086$) and remaining non-significantly ahead of `tfidf_novelty`/`longest_first` ($p_{\text{holm}} = 0.28 / 0.21$).

### Finding B: The Dev-Tuned Dirichlet Epistemic Uncertainty (EU) Gate Drives Most of the Calibrated-Accuracy Gain
- Swapping EU for total entropy $H$ on **identical** trajectories (`v0.7.0`, Table 2, using the single canonical `is_record_unanswerable` key including `lexical_decoy_trap` ties) yields consistent positive seed-cluster gains across **all four** top 2-doc/step policies on both Held-Out and Held-Out 2:
  - `fisher_rao_retrieval_rag`: **`+8.50 pp`** (`[+7.17, +9.67]`, HO) / **`+8.17 pp`** (`[+7.00, +9.17]`, HO2), catching `60` unanswerable + `1` decoy wrong answers while $H$ wins `10` (`6` boilerplate + `4` decoy).
  - `committee_plus_sheaf`: **`+8.50 pp`** (`[+7.33, +9.67]`, HO) / **`+8.50 pp`** (`[+6.67, +10.17]`, HO2).
  - `entropy_only_rag`: **`+8.33 pp`** (`[+7.17, +9.50]`, HO) / **`+8.17 pp`** (`[+7.00, +9.17]`, HO2).
  - `logtoku_dirichlet_rag`: **`+8.33 pp`** (`[+7.17, +9.50]`, HO) / **`+8.17 pp`** (`[+7.00, +9.33]`, HO2).
- **Honest two-way CI & attribution:** Because EU wins concentrate on `unanswerable_boundary` (`60–67` episodes) while $H$ wins `10–20` episodes on `boilerplate_noisy_tv` + `lexical_decoy_trap`, conservative two-way (seed × template-slot) 95% CIs straddle zero slightly (`[-0.00, +18.50]` HO / `[-1.31, +18.50]` HO2 for `fisher_rao`). Using the exact same canonical scorer, plain cosine `entropy_only_rag` + EU gate reaches **`83.2% / 79.2%`** vs. `fisher_rao_retrieval_rag` **`83.7% / 79.7%`** (`+0.5 pp` from Fisher-Rao retrieval). Pre-registered `fisher_rao` vs. `logtoku` and `committee_plus_sheaf` reach significance on Held-Out 2 ($p_{\text{holm}} = 0.0400$) and trend ahead on Held-Out ($p_{\text{holm}} = 0.0656$), with `fisher_rao` attaining the lowest `AURC` (`0.221 / 0.244`) and fewest wrong answers (`53 / 61`) among accurate policies.

### Finding C: Cost-Normalized $C(q)$ Edges Out 2-Doc/Step Policies at Tight Budgets ($B=180$); 2-Doc/Step Wins at $B \ge 260$
- At **$B = 180$ tokens**, 1-doc/step `c_q_no_cost` (**`54.2%`** @ `149` tok) leads all 12 policies, while 2-doc/step policies dominate from $B = 260$ upward (`fisher_rao` `67.5% → 78.5% → 83.7%`).
- **Honest nulls:** `c_q_hybrid_curiosity` vs. `c_q_no_cost` (`-1.00 pp` HO $p_{\text{holm}}=0.792$; `-0.17 pp` HO2 $p_{\text{holm}}=1.0$) and `committee_plus_sheaf` vs. `committee_disagreement_rag` (`+0.33 pp` HO $p_{\text{holm}}=0.792$; `+0.00 pp` HO2 $p_{\text{holm}}=1.0$).

---

## 2. Methodological Lessons Across Six External Audit Rounds

### Lesson 1: Never Attach Claim-Level Epistemic Evidence at the Document Level (`Round 6 Y1, Y2, Y5`)
Round 6 revealed a unified root cause behind the worst regressions in `v0.6.0`:
- **Whole-document deprecation (`Y1`):** Checking whether passive `"superseded"` appeared *anywhere* in a document caused a new resolver saying `"The earlier figures have been superseded"` to deprecate *itself* (`0.0% / 0.0%`). Scoping deprecation to self-referential clauses (`"This/That/It was later superseded/retracted"`) and removing `"retracted"` from authority cues restored both directions (`69.2% / 64.2%`).
- **Whole-document deduplication (`Y2`):** Collapsing documents by shingle similarity *before* grouping claims deleted real contradictions on shared-template reports and made results depend on `doc_id` ordering. Running order-independent connected-component clustering strictly *within* identical normalized claims preserves every conflict while still blocking verbatim and wrapped copies.
- **Whole-sentence negation & single-doc veto (`Y5`):** Scoping negation strictly before the target entity (`neg_scope`: `0.0% → 98.3% / 99.2%`) and voting over independent sources instead of letting one scoped exception veto all positive evidence prevented silent recall collapse.

### Lesson 2: One Canonical Ground-Truth Definition & Full-Table Automated Verification (`Round 6 Y4, Y12`)
- Adding `gold_answer = None` ties in `lexical_decoy_trap` while leaving `regime == "unanswerable_boundary"` in `thresholds.py` and `analysis.py` silently corrupted threshold tuning and Table 2's regime attribution. Storing `is_unanswerable` directly on every `EpisodeResult` and sharing `is_record_unanswerable(r)` everywhere enforces exact parity (`evaluate_posthoc_gate == mean(calibrated_correct)`).
- Partial README verifiers give false comfort: [`experiments/verify_readme_tables.py`](experiments/verify_readme_tables.py) now fails on any missing JSON and checks **every numeric cell** across Tables 1, 2, 3, and 4.

### Lesson 3: Treat Tooling, Sandbox Boundaries, and Real-World Prose as First-Class Audit Surfaces (`Round 6 Y6–Y13`)
- Security boundaries must cover **every** path argument (`results_path` included) and resolve every expanded file against `ECNLP_ALLOWED_ROOTS` so symlinks cannot escape.
- Real-world documents contain unknown metrics, mixed SI units (`Mb/s ≠ MB/s`), root/middle own-values, ranges/bounds/tolerances, hard-wrapped lines, long Markdown lists, tables, malformed JSON, and future review dates. Hardening each structurally — and removing the planted `is_body_reinforced` cue from both code and generator — makes the entire system trustworthy outside synthetic templates.
