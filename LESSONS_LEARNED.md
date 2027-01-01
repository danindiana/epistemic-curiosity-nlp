# Lessons Learned Across 46,445 Benchmark Trials & 13 Adversarial Audit Rounds

This document synthesizes what we empirically learned across **two repositories** and **thirteen adversarial audit rounds** (8 rounds on the RL curiosity lab + 5 rounds on `epistemic-curiosity-nlp` through `v0.5.0`):

- **RL / Tabular + Neural Testbed (`artificial-curiosity`):** `2,165` trials across Noisy TV, Delayed Reward, Sparse Chain, and Contextual Bandit environments.
- **Document / Multi-Hop NLP Testbed (`epistemic-curiosity-nlp` `v0.5.0`):** `43,200` RAG episodes (`21,600` primary across Dev / Held-Out / Held-Out 2 + `21,600` matched-budget sweep episodes) and `1,080` Active Corpus Explorer trials, all generated from clean pre-registered commit `e035ba1` (`git_dirty=False`) with `5/5` SymPy proofs and `51/51` PyTest checks.

---

## 1. Core Scientific Findings That Held Up After Four External Adversarial Audits

### Finding A: The Noisy-TV Failure Mode Transfers Directly from RL to NLP — and Online Fisher-Rao + $C(q)$ Defeats It
- **In RL:** Raw prediction-error curiosity (ICM/RND) locks onto stochastic noise ("Noisy TV").
- **In NLP (`boilerplate_noisy_tv`):** Naive `tfidf_novelty` locks onto high-IDF random hex/ticket IDs in boilerplate chatter, wasting **`43.9%–50.3%`** of its token budget on noise (`10.93–12.13` unique claims).
- **What works:** Online variance inflation + repulsion from already-read noisy embeddings in **`c_q_active`** cuts boilerplate reads to **`18.4%` (Dev), `18.4%` (Held-Out), and `18.6%` (Held-Out 2)** (`17.50–17.80` unique claims, all $p_{\text{holm}} \le 7.66 \times 10^{-6}$ vs. all 5 baselines) — with neutral shared titles and matched document lengths (`length AUROC 0.45–0.49`).

### Finding B: Dirichlet Epistemic Uncertainty (EU) Beats Total Entropy ($H$) on Identical Trajectories — via Two Distinct Mechanisms
Swapping EU for $H$ on the exact same retrieval trajectories with identical DEV tuning (`v0.5.0`, Table 2) exposes **both** real mechanisms clearly:
1. **Preventing wrong answers on `unanswerable_boundary` (`fisher_rao`, `entropy_only`):** `+7.67 pp` (seed CI `[+6.50, +8.67]`, two-way seed × slot CI `[-1.49, +17.08]`), catching **60** unanswerable questions that $H$ answers wrongly (`H_overabst = 0`), at the cost of 14 EU over-abstentions on `lexical_decoy_trap`.
2. **Preventing $H$ over-abstention on answerable conflicts (`logtoku`, `committee_plus_sheaf`):** `+11.33 pp` (two-way CI `[+4.50, +19.24]`) and `+10.67 pp` (two-way CI `[+4.42, +18.32]`), recovering **68** answerable questions (`contradiction_audit`, `lexical_decoy_trap`, `boilerplate_noisy_tv`) where total entropy $H$ over-abstained (`H_right = 0–4`).

### Finding C: Cost-Normalized $C(q)$ Wins Under Tight Budgets; Deeper 2-Doc/Step Policies Win at High Budgets
- At **$B = 180$ tokens** (Held-Out), 1-doc/step **`c_q_no_cost` (`64.0%` @ `148` tok)** and **`c_q_hybrid_curiosity` (`63.0%` @ `148` tok)** outperform every 2-doc/step method (`57.7%–58.0%`).
- At **$B \in \{260, 350, 1200\}$**, 2-doc/step **`committee_*`** (`76.0% → 83.7% → 86.0%`) and **`fisher_rao_retrieval_rag`** (`74.7% → 83.2% → 86.7%`, Held-Out 2 **`88.8%`**, `AURC = 0.201 / 0.146`) lead.
- **Honest nulls:** Adding the cost term to `c_q_no_cost` (`c_q_hybrid_curiosity` vs `c_q_no_cost`: `-0.83 pp` held-out $p_{\text{holm}}=0.67$, `-2.67 pp` held-out 2 $p_{\text{holm}}=0.0035$) and adding explicit sheaf query boosting to committee (`committee_plus_sheaf` vs `committee_disagreement_rag`: `0.00 pp`, $p_{\text{holm}}=1.0$) do **not** improve macro calibrated accuracy at $B = 1200$.

---

## 2. Methodological Lessons from Five Adversarial Audit Rounds

### Lesson 1: Shortcuts Move One Layer Down Until Both Generator and Agent Are Structural
Across Rounds 1–4, every time we patched an obvious shortcut in the extractor or agent, a subtler one survived one layer down:
- **Round 1:** Title keywords & length shortcuts → fixed via neutral shared titles & native matched lengths.
- **Round 2:** Hard-coded 90-day date margin → fixed via close/coarse/undated variants & unified DEV threshold pre-registration.
- **Round 3:** 8 held-out-only regex patterns, 6 held-out cue words, and `"legacy"` false-chain keywords → deleted in `v0.4.0`.
- **Round 4 (`U1–U3`):** Direction verb lists (`_ACTIVE_PROVIDER_VERB_RE` leaking held-out/sealed/probe verbs), resolver-only `{val_c1} and {val_c2}` back-references (12/12 vs 0/24), and planted 270/270 false-link date order → **all structurally removed in `v0.5.0`**:
  - Direction verb lists deleted completely → **undirected `linked_to` graph** traversed from the query root entity (`test_link_direction_not_list_based`).
  - Multi-quantity value clauses (`"At 50% load, ..."`) handled via **DEV-learned metric-to-unit mapping + comma-clause locality** (`val_multiquant` **`87.0% / 86.0%`** macro).
  - Back-references randomized ~50/50 across resolvers, contradictions, and echoes (`test_backref_not_label`) + **pairwise Condorcet weighted evidence** (`contra_ref` **`65.0% / 70.0%`**, identical to base; `res_prelim` **`0` wrong answers**).
  - False-chain dates sampled independently (`pairwise AUROC = 0.476 / 0.515 <= 0.65`) + 2nd independent corroborating link document (`fc_flip` **`70.0% / 70.0%`**, **0.0 pp** shift on Held-Out).

### Lesson 2: Commit Order Cannot Seal Templates from the Person Writing the Extractor
In `v0.4.0`, committing a 3rd template family (`746bde3`) 5 minutes before the extractor (`4b57f46`) did not prevent a sealed-only verb (`supplies`) from entering `_ACTIVE_PROVIDER_VERB_RE`. In `v0.5.0`, we:
1. Renamed the in-repo 3rd split honestly to `heldout2` (`V1c`).
2. Introspected **every** compiled `re.Pattern` in `auditor.py` and `rag_agent.py` against DEV vs. `heldout`/`heldout2` (`test_extractor_not_fitted_to_heldout`).
3. Recorded the external auditor-held sealed family's `SHA-256` (`a4617ed6…`) in `preregistration.json` (`V1d`) so truly unseen transfer is verified by an external party without ever exposing the wording to the implementer.

### Lesson 3: Report Honest Abstention & Remaining Failure Modes Instead of Inflating Accuracy
When planted labels are removed, accuracy drops to reflect genuine epistemic difficulty:
- On `contradiction_audit`, `fisher_rao` went from `100.0%` (`v0.4.0`, relying on 12/12 resolver-only back-references) to **`65.0%` Held-Out (`78 ok / 23 abst / 19 wrong`) / `70.0%` Held-Out 2 (`84 ok / 23 abst / 13 wrong`)** (`v0.5.0`).
- Breaking accuracy down by orthogonal generator factors shows exactly why: without a newer copy-echo (`has_nonresolving_newest=False`), `fisher_rao` gets **`90.3%` (`56 ok / 6 abst / 0 wrong`)**; with a newer copy-echo (`has_nonresolving_newest=True`), accuracy drops to **`37.9%` (`22 ok / 17 abst / 19 wrong`)** because DEV-only `_PROVISIONAL_RE` only recognizes 2/4 held-out and 1/4 held-out 2 echo phrasings.
- Similarly, running the **unchanged** Round-3 `r3_cues_c` probe via committed `experiments/run_perturbation_probes.py` yields **`50.8%` (`61 ok / 33 abst / 26 wrong`)** on Held-Out and **`58.3%` (`70 ok / 31 abst / 19 wrong`)** on Held-Out 2 — cutting wrong answers from `59 → 26` via calibrated abstention whenever both date and back-reference are stripped.

### Lesson 4: Never Publish a Table Without Committing the Exact Script That Generated It
In `v0.4.0`, README Table 3 reported `cues_c = 100%` from an uncommitted ad-hoc script that preserved back-referenced values, whereas the published Round-3 probe gave `50.8%`. In `v0.5.0`, [`experiments/run_perturbation_probes.py`](experiments/run_perturbation_probes.py) is committed in the pre-registration commit (`e035ba1`) and writes [`results/perturbation_probes.json`](results/perturbation_probes.json), making every stress-test number 100% reproducible.
