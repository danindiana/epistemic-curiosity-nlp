# Lessons Learned: From RL Mazes to Adversarial Document & NLP Curiosity

This document synthesizes the empirical and methodological lessons learned across **7,925 benchmark trials** and **9 rounds of adversarial red-team auditing** spanning two linked testbeds:

- **RL Testbed (`epistemic-curiosity-lab`):** 2,165 single-GPU trials on `CurioMazeGPU` across 14 curiosity mechanisms, 4 adversarial noise traps, and 8 hostile-referee audit rounds.
- **NLP & Document Testbed (`epistemic-curiosity-nlp`):** 5,400 multi-hop RAG episodes (30 matched seeds × 5 regimes × 9 policies × 4 queries) plus 360 active-corpus-auditor trials (30 seeds × 2 regimes × 6 strategies under a tight 45% token budget), hardened by a full pre-release red-team audit ([ADVERSARIAL_AUDIT.md](ADVERSARIAL_AUDIT.md)).

---

## 1. Distractor Immunity and Bold Exploration Are Two Separate Skills — Combining Them Wins

- **What RL showed:** In sparse-reward gridworlds with action-triggered Noisy TVs, our `GEHC` mechanism's state-dependent Fisher-Rao belief-shift genuinely suppressed distractor interaction (`4.1%` vs. `14.1%` plain PPO, Holm $p = 0.00055$; confirmed causally against a batch-shuffled control in reward-free CRN trials at `4.93%` vs. `20.93%`, Holm $p = 1.14 \times 10^{-5}$). **However**, that same conservatism hurt exploration breadth (`19–21%` coverage vs. `31.7%` random walk) and solve rate (`43–53%`). Meanwhile, **Ensemble Disagreement** explored boldly and solved `90–97%` despite poking the TV.
- **What NLP showed:** Carrying that exact division of labor into documents—combining **Committee Disagreement** (bold candidate generation) + **active Fisher-Rao retrieval & online learned noise repulsion** (distractor shield) + **Sheaf $H^1$ contradiction priority** + **Dirichlet epistemic abstention** inside PGIS's cost-normalized $C(q)$ policy (`c_q_hybrid_curiosity`)—outperformed every individual component alone:
  - **94.0% macro calibrated accuracy** across all 5 regimes (vs. `85.8%` `committee_disagreement_rag`, `82.5%` `fisher_rao_retrieval_rag`, `76.2%` `mind_uncertainty_rag`, `75.2%` `logtoku_dirichlet_rag`, `68.8%` `gehc_nlp_belief_shift`; all 8 pre-registered paired Wilcoxon contrasts Holm $p \le 5.67 \times 10^{-5}$).
  - **Lowest overall distractor rate (25.1%)** (all 8 contrasts Holm $p \le 1.45 \times 10^{-5}$) and **lowest iterative token cost (143 tokens/query)** vs. `377` for `committee_disagreement_rag` and `253` for `fisher_rao_retrieval_rag`.

---

## 2. Naive "Novelty" Falls Straight Into the Noisy-Document Trap

- **In RL:** Raw-observation novelty (`noveld_simhash`) collapsed under random static (`3–20%` solve, `67–80%` TV capture).
- **In NLP Document Auditing:** Under a tight 45% reading token budget on `boilerplate_noisy_tv`, naive **`tfidf_novelty`** fell into the exact text equivalent of the Noisy TV: it chased high-entropy boilerplate (**50.1% boilerplate docs read**, only `11.8` unique claims)—performing *worse* than reading documents at random (`37.7%` noise, `16.4` claims) or sequentially (`38.2%` noise, `16.6` claims).
- **Online repulsion without peeking:** Learning strictly online from *already-read* documents which embedding neighborhoods yield zero factual claims or high statistical noise (`c_q_active`, zero unread-text peeking) cut boilerplate exposure to **16.7%** (`23.6` claims, Holm $p = 4.49 \times 10^{-6}$ vs. `tfidf_novelty`, `random`, and `sequential`).

---

## 3. Single-Source Confidence Kills Contradiction Detection

- On `contradiction_audit`, once a single-source iterative RAG policy (`mind_uncertainty_rag`, `logtoku_dirichlet_rag`, `entropy_only_rag`, `gehc_nlp_belief_shift`, `iterative_bm25_naive`) reads *one* plausible document containing a candidate answer, its single-source uncertainty collapses and it stops early—yielding **0.0%–26.7% calibrated accuracy** and **0.0% contradiction recall**.
- Only policies driven by **multi-view disagreement or explicit cellular-sheaf $H^1$ coboundary energy** (`committee_disagreement_rag`, `fisher_rao_retrieval_rag`, `c_q_hybrid_curiosity`) reached **100.0% calibrated accuracy**.
- In the **Active Corpus Explorer** under a 45% budget, `c_q_active` resolved **3.83 / 4.0** $H^1$ contradictions, decisively beating `tfidf_novelty` (`2.73`), `random` (`1.23`), `sequential` (`0.97`), `shortest_first` (`0.10`), and `longest_first` (`0.00`) (all Holm $p \le 1.48 \times 10^{-5}$).

---

## 4. Separating Epistemic vs. Aleatoric Uncertainty Stops Unanswerable Hallucinations

- On `unanswerable_boundary` (where the final-hop evidence document is absent from the corpus while topically related decoys remain), non-abstaining classical baselines (`fixed_topk_cosine`, `iterative_bm25_naive`) hallucinated **100% of the time** (`0.0%` calibrated accuracy).
- Gating on raw total predictive entropy (`entropy_only_rag`) conflated ambiguity with missing knowledge, reaching only **66.7%** calibrated abstention.
- Explicit **Dirichlet epistemic mutual-information decomposition** (`logtoku_dirichlet_rag`, `mind_uncertainty_rag`, `fisher_rao_retrieval_rag`, `c_q_hybrid_curiosity`) achieved **100.0% calibrated abstention** (`AUROC 0.925–0.962`), with `c_q_hybrid_curiosity` cutting wasted unanswerable-search tokens in half (**179** vs. **374** tokens).

---

## 5. Real Trade-Offs & Why Adversarial Audits Were Essential

### Genuine Trade-Offs That Remain
- **Brute lexical recall vs. calibration on `lexical_decoy_trap`:** Greedy `iterative_bm25_naive` still beat `c_q_hybrid_curiosity` on raw decoy accuracy (**80.8%** vs. **70.8%**), at **1.65× the token cost** (`311` vs. `188` tokens) and **0.0% abstention** on unanswerable queries.
- **Full contradiction recall vs. early authoritative resolution:** On `contradiction_audit`, `c_q_hybrid_curiosity` reached `100.0%` answer accuracy at `113` tokens with `50.0%` contradiction recall (often landing on the authoritative resolution doc before reading the second conflicting report), whereas `committee_disagreement_rag` (`383` tok) and `fisher_rao_retrieval_rag` (`231` tok) achieved `100.0%` contradiction recall at 2–3.4× the reading cost.
- **Length-heuristic artifact on `boilerplate_noisy_tv`:** Even after padding evidence docs to ~38–45 tokens, boilerplate docs averaged ~54 tokens—allowing a trivial `shortest_first` heuristic to score `0%` noise (`32.0` claims) on `boilerplate_noisy_tv`, while collapsing completely to `0.10 / 4.0` resolved contradictions on `contradiction_audit`.

### Methodological Lesson: Hostile Audits Prevent Self-Deception
Across both projects, adversarial red-teaming consistently exposed subtle bugs that masqueraded as breakthroughs:
- **In `epistemic-curiosity-nlp` (`v0.1.0-rc1` → `v0.1.0`):** Unread-text peeking produced an artificial `100.0%` accuracy / `0.0%` boilerplate ceiling (dropping to an honest, scientifically meaningful `94.0%` / `15.1%` once `_ReadAccountedCorpus` was enforced); a cold-start `alpha_ramp == 0` zeroed out the Fisher-Rao kernel; and pairwise SHA-256 hash distances were initially standing in for a real cellular-sheaf Laplacian $L_{\mathcal{F}} = (\delta^0)^T \delta^0$.
- **In `epistemic-curiosity-lab` (`v1` → `v2.5`):** Eight audit rounds caught a `0.71×` Fisher-Rao factor, white-noise autoencoding leaks, a CUDA RNG `fork_rng` leak, zero-filled TV-reward telemetry bias, and an initialization-seed artifact that initially looked like shared-trunk value interference.

### Next Frontier
Our 5,400 NLP episodes use deterministic procedural corpora and an extractive claim-chain synthesizer so every retrieval, uncertainty, and sheaf mechanism can be isolated reproducibly without API variance. The logical next validation step is connecting **`ecnlp-mcp`** into an agent runtime (such as **Hermes**) over messy real-world PDFs, reports, and notes paired with a live generative LLM to test how these exact curiosity dynamics hold up on open-world prose.
