# Lessons Learned: From RL Mazes to Adversarial Document & NLP Curiosity (`v0.3.0`)

This document synthesizes the empirical and methodological lessons learned across **38,885 benchmark trials** and **11 rounds of adversarial red-team auditing** spanning two linked testbeds:

- **RL Testbed (`epistemic-curiosity-lab`):** 2,165 single-GPU trials on `CurioMazeGPU` across 14 curiosity mechanisms, 4 adversarial noise traps, and 8 hostile-referee audit rounds.
- **NLP & Document Testbed (`epistemic-curiosity-nlp v0.3.0`):** 14,400 primary multi-hop RAG episodes (30 matched seeds × 5 regimes × 12 policies × 4 queries across Dev and strictly disjoint Held-Out claim-syntax families), 21,600 additional matched-budget sweep episodes (`B ∈ {200, 300, 450}`), and 720 active-corpus-auditor trials (30 seeds × 2 regimes × 6 strategies × 2 splits at a 45% token budget), hardened through 3 adversarial audit rounds ([ADVERSARIAL_AUDIT.md](ADVERSARIAL_AUDIT.md), [recommendations.md](recommendations.md), [recommendations2.md](recommendations2.md)).

---

## 1. Two Rounds of External Audits Proved Why Synthetic Benchmarks Need Perturbation Probes

- **Round 1 (`v0.1.0` → `v0.2.0`):** Stripping unique per-kind title stems (`720/720` boilerplate docs; neutralizing titles dropped `c_q_hybrid_curiosity` from `94.0%` → `75.8%` headers / `69.8%` everywhere), matching token lengths (`52–55` vs `31–43` tokens), replacing `_AUTHORITATIVE_RE` phrase-list matching (which dropped to `34.2%` on paraphrases), and fixing conflict EU (`0.145` vs `0.150` in `v0.1.0`) cut `c_q_hybrid_curiosity` from `94.0%` to `76.2%`.
- **Round 2 (`v0.2.0` → `v0.3.0`):** Even after Round 1, six perturbation probes (`R2-0` to `R2-5`) revealed that:
  1. Our 90-day date-gap rule had merely replaced phrase matching with a calendar lookup (resolutions were the only `2025` docs, `193–448` days after conflicts; moving them to `30–89` days newer or `"June 2025"` collapsed gated methods from `92.5–100%` to `0–5.8%`).
  2. Hand-set abstention thresholds decided the top ranking while zero wrong answers made `selective_error_auroc = 1.000` tautological; one dev-tuned gate lifted `entropy_only_rag` from `80.0%` to `94.7%` (H) / `95.3%` (EU).
  3. The `v0.2.0` held-out split varied only filler sentences (rewording the claim value sentence dropped all methods to `20.0%`), and shared padding clauses moved the old length leak into filler fraction (`AUROC = 1.000`).

**Methodological takeaway:** Fixing one shortcut often creates a subtler second-order shortcut unless every mechanism is permanently guarded by **perturbation tests** (close/coarse/missing dates, non-resolving newer echoes, disjoint claim syntax, filler-fraction AUROC, unified dev-tuned thresholds, and non-zero wrong-answer tests).

---

## 2. What Genuinely Survived All 11 Audit Rounds (Pre-Registered `v0.3.0`, Commit `d0bd7b1`)

Once all three rounds of leaks were removed — native grammatical `32–44`w prose with zero padding pool, neutral titles, disjoint Dev/Held-Out claim syntax, non-trivial contradiction gaps + non-resolving echoes, false-chain decoys producing real wrong answers (`11–206`), and unified dev-tuned thresholds frozen in [`preregistration.json`](preregistration.json) — **four robust, reproducible findings survived**:

### 1. Dirichlet Epistemic MI (`EU`) Beats Total Entropy (`H`) on Identical Trajectories Under Unified Dev Tuning
When false-chain decoys and ambiguous conflicts produce genuine wrong answers (`11–89` per gated method on held-out), swapping the abstention gate from dev-tuned total entropy $H$ to dev-tuned Dirichlet epistemic MI (`EU`) on the **exact same trajectories** improves held-out calibrated accuracy for **all 9 iterative uncertainty policies**:
- `entropy_only_rag`, `logtoku_dirichlet_rag`, `fisher_rao_retrieval_rag`: `83.8%` ($H$) → **`87.3%` (`EU`, `+3.50 pp`)**
- `mind_uncertainty_rag`: `83.5%` ($H$) → **`85.7%` (`EU`, `+2.17 pp`)**
- `committee_disagreement_rag` / `committee_plus_sheaf`: `82.7%` / `82.3%` ($H$) → **`88.2%` / `88.0%` (`EU`, `+5.50` / `+5.67 pp`)**
- `gehc_nlp_belief_shift`: `63.8%` ($H$) → **`70.7%` (`EU`, `+6.83 pp`)**
- `c_q_no_cost` / `c_q_hybrid_curiosity`: `69.2%` / `69.3%` ($H$) → **`77.2%` / `74.8%` (`EU`, `+8.00` / `+5.50 pp`)**

### 2. A Genuine Matched-Budget Pareto Trade-Off Governs RAG Policy Choice
- **Tight token budget (`B = 200` tokens):** 1-doc/step **`c_q_no_cost`** ties for #1 at **`73.2%` calibrated accuracy while reading only `159` tokens**, matching `fisher_rao_retrieval_rag` (`73.2%` at `189` tok) and beating `logtoku_dirichlet_rag` (`73.0%` at `188` tok), `committee_disagreement_rag` (`72.2%` at `185` tok), `entropy_only_rag` (`69.7%` at `189` tok), and `mind_uncertainty_rag` (`68.5%` at `185` tok) at ~16% lower token cost.
- **Generous token budgets (`B = 450–1200` tokens):** 2-doc/step **`committee_disagreement_rag` (`88.2%`, `AURC = 0.056`, `373` tok)**, **`logtoku_dirichlet_rag` (`87.3%`, `AURC = 0.061`, `373` tok)**, and **`fisher_rao_retrieval_rag` (`87.3%`, `AURC = 0.061`, `358` tok)** lead raw accuracy and selective-prediction risk by `10–13 pp` over the 1-doc/step policies (`74.8–77.2%` at `178–179` tok).

### 3. Active Corpus Auditing (`c_q_active`) Suppresses Noisy-TV Boilerplate and Resolves More Contradictions
Removing the artificial `v0.2.0` shared padding pool revealed the genuine Noisy-TV failure of naive `tfidf_novelty` under neutral titles and native lengths (`45%` reading budget):
- On held-out `boilerplate_noisy_tv` (`844` tok): **`c_q_active`** read **`18.4%` boilerplate** (`17.73` unique claims) vs. `tfidf_novelty` (`32.9%` noise, `14.60` claims; dev `41.5%` noise, `12.87` claims) and `random`/`sequential`/`shortest_first`/`longest_first` (`38.4–43.6%` noise, `12.60–13.03` claims; all Holm $p \le 6.05 \times 10^{-6}$).
- On held-out `contradiction_audit` (`620` tok, with close/coarse/undated resolutions and newest-but-non-resolving echoes): **`c_q_active`** resolved **`3.73 / 4.0`** contradictions vs. `tfidf_novelty` (`3.20`, Holm $p = 6.47 \times 10^{-4}$) and `random`/`sequential`/`shortest_first`/`longest_first` (`1.03–1.47`, Holm $p = 6.07 \times 10^{-6}$).

### 4. Two Clean Null Results Worth Preserving
- **Cost normalization (`1/(K + \varepsilon)`) under uniform document lengths:** `c_q_hybrid_curiosity` (`74.8%`) does not improve over `c_q_no_cost` (`77.2%`, `p_holm = 0.094`) when document lengths are naturally matched (`32–44` words).
- **Sheaf reranking over symmetric committee retrieval:** `committee_plus_sheaf` (`88.0%`) ties `committee_disagreement_rag` (`88.2%`, `p_holm = 1.0`) once all policies share symmetric generic query expansion and the Sheaf belief state.

---

## 3. Next Frontier: Beyond Procedural Corpora

All 36,000 RAG episodes and 720 active-auditor trials use procedural corpora and a deterministic rule-based claim extractor so every geometric, sheaf, and uncertainty mechanism can be isolated reproducibly without LLM API nondeterminism. The next meaningful validation step is deploying **`ecnlp-mcp`** inside a live agent runtime (e.g., **Hermes**) on real-world PDFs, scientific papers, and heterogeneous notes paired with a generative LLM.
