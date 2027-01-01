# Lessons Learned Across 46,445 Benchmark Trials & 14 Adversarial Audit Rounds

This document synthesizes what we empirically learned across **two repositories** and **fourteen adversarial audit rounds** (8 rounds on the RL curiosity lab + 6 rounds on `epistemic-curiosity-nlp` through `v0.6.0`):

- **RL / Tabular + Neural Testbed (`artificial-curiosity`):** `2,165` trials across Noisy TV, Delayed Reward, Sparse Chain, and Contextual Bandit environments.
- **Document / Multi-Hop NLP Testbed (`epistemic-curiosity-nlp` `v0.6.0`):** `43,200` RAG episodes (`21,600` primary across Dev / Held-Out / Held-Out 2 + `21,600` matched-budget sweep episodes) and `1,080` Active Corpus Explorer trials, all generated from clean pre-registered commit `2e8a6f0` (`git_dirty=False`) with `5/5` SymPy proofs and `62/62` PyTest checks.

---

## 1. Core Scientific Findings That Survived Five External Adversarial Audits

### Finding A: The Noisy-TV Failure Mode Transfers from RL to NLP — and Online Fisher-Rao + $C(q)$ Defeats It
- **In NLP (`boilerplate_noisy_tv`, 45% budget):** Naive `tfidf_novelty` locks onto high-IDF random hex/ticket IDs in boilerplate chatter (`45.6%–50.8%` noise, `10.83–11.93` unique claims).
- **What works:** Online variance inflation + repulsion from already-read noisy embeddings in **`c_q_active`** cuts boilerplate reads to **`18.6%` (Dev), `18.5%` (Held-Out), and `18.6%` (Held-Out 2)** (`17.47–17.80` unique claims, all $p_{\text{holm}} \le 8.08 \times 10^{-6}$).
- **Correct-only contradiction resolution (`W5`):** After splitting resolved $H^1$ witnesses into correct vs. wrong post-hoc and preventing premature 2-doc back-reference resolution under partial reads, `c_q_active` cuts wrong resolutions to `0.00 / 0.07 / 0.13` per instance and beats all 5 baselines on Held-Out correct resolutions (`1.10` vs `0.20–0.57`, all $p_{\text{holm}} \le 0.0153$).

### Finding B: The Dev-Tuned Dirichlet Epistemic Uncertainty (EU) Gate — Not Retrieval Alone — Drives Calibrated Accuracy
- Swapping EU for total entropy $H$ on **identical** trajectories (`v0.6.0`, Table 2) yields statistically real gains on **all four** top 2-doc/step policies — surviving even conservative **two-way (seed × template-slot) bootstrap 95% CIs** on both Held-Out and Held-Out 2:
  - `fisher_rao_retrieval_rag`: **`+10.00 pp`** (2-way CI `[+2.21, +19.47]`, HO) / **`+9.50 pp`** (`[+1.35, +19.33]`, HO2), catching `60` unanswerable wrong answers.
  - `committee_plus_sheaf`: **`+10.17 pp`** (`[+2.02, +20.47]`) / **`+10.67 pp`** (`[+1.88, +21.60]`).
  - `entropy_only_rag`: **`+10.00 pp`** (`[+2.02, +20.63]`) / **`+9.50 pp`** (`[+0.98, +20.17]`).
  - `logtoku_dirichlet_rag`: **`+9.00 pp`** (`[+3.19, +15.83]`) / **`+4.67 pp`** (`[+1.67, +8.55]`), avoiding `54 / 28` $H$ over-abstentions.
- **Honest attribution (`X6 / W7`):** Plain cosine `entropy_only_rag` + EU gate reaches `86.3% / 80.7%`, nearly matching `fisher_rao` (`87.2% / 82.0%`). Pre-registered contrasts between `fisher_rao` and `logtoku` (`+0.50 pp` $p_{\text{holm}}=0.467$ HO; `+1.00 pp` $p_{\text{holm}}=0.250$ HO2) are **not statistically significant**, though `fisher_rao` achieves the lowest `AURC` (`0.133 / 0.217`).

### Finding C: Cost-Normalized $C(q)$ Wins at Tight Budgets ($B=180$); 2-Doc/Step Policies Win at $B \ge 260$
- At **$B = 180$ tokens**, 1-doc/step `c_q_no_cost` (**`65.2%`** @ `147` tok) and `c_q_hybrid_curiosity` (**`64.7%`** @ `147` tok) outperform all 2-doc/step policies (`60.2%–61.7%`).
- **Honest nulls:** `c_q_hybrid_curiosity` vs. `c_q_no_cost` (`+1.00 pp` HO $p_{\text{holm}}=0.513$; `-1.33 pp` HO2 $p_{\text{holm}}=0.275$) and `committee_plus_sheaf` vs. `committee_disagreement_rag` (`+0.17 pp` $p_{\text{holm}}=1.0$).

---

## 2. Methodological Lessons Across Six Audit Rounds

### Lesson 1: Recall Without Precision Breaks on Ordinary Negative Examples (`Round 5 X1–X4`)
Once Rounds 1–4 solved wording recall (confirmed at **`86–90%`** on two completely unseen auditor-held families `S4` and `S5`), Round 5 immediately exposed the mirror-image defect — **precision**:
- Accepting every 2-entity sentence as an undirected link broke on negated links (`"X does not use Y"`), shared components, and neutral comparison co-mentions (`100% → 6.7%`).
- Counting distinct `doc_id`s without shingle deduplication let verbatim copies spoof independent corroboration (`66.7% → 30.0%`).
- Matching `"supersed..."` without active-vs-passive grammar let `"This reading was later superseded"` invert resolution (`65.0% → 32.5%`).
- Using `[^.;]+` truncated `"12.5 ms"` to `"12"`, and omitting comma grouping turned `"1,250 ms"` into `"250 ms"`.

In `v0.6.0`, every one of those negative examples is now tested directly AND included natively in all three benchmark splits (`clean_multihop` holds `100.0%`; `old_superseded` jumped `32.5% → 78.3%`; `echo_superseded` jumped `46.7% → 90.0%` with `1` wrong answer).

### Lesson 2: Always Verify Evaluator Metrics Against Ground Truth & Programmatically Check Docs
- Counting `witness.resolved == True` without checking `doc.kind == "resolution"` hid a `32%` wrong-resolution rate in `v0.5.0` Table 4. Splitting `correct` vs. `wrong` exposed a real partial-corpus bug (2-doc back-reference resolving prematurely before the resolver was read); fixing it dropped wrong resolutions to `0.07` per instance and turned `c_q_active`'s Held-Out advantage into a statistically significant win on **correct-only** resolutions ($p_{\text{holm}} \le 0.0153$).
- Never hand-transcribe benchmark tables without an automated check: [`experiments/verify_readme_tables.py`](experiments/verify_readme_tables.py) now verifies README Tables 1 and 4 against `results/*.json` on every release.
- Never run agent behavioral tests on held-out evaluation seeds (`1000–1029`, `2000–2029`) before the freeze (`test_no_heldout_eval_in_tests`).
