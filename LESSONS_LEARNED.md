# Lessons Learned: From RL Mazes to Adversarial Document & NLP Curiosity (`v0.2.0`)

This document synthesizes the empirical and methodological lessons learned across **17,285 benchmark trials** and **10 rounds of adversarial red-team auditing** spanning two linked testbeds:

- **RL Testbed (`epistemic-curiosity-lab`):** 2,165 single-GPU trials on `CurioMazeGPU` across 14 curiosity mechanisms, 4 adversarial noise traps, and 8 hostile-referee audit rounds.
- **NLP & Document Testbed (`epistemic-curiosity-nlp v0.2.0`):** 14,400 multi-hop RAG episodes (30 matched seeds × 5 regimes × 12 policies × 4 queries across strictly disjoint **Dev** and **Held-Out** template families) plus 720 active-corpus-auditor trials (30 seeds × 2 regimes × 6 strategies × 2 splits under a tight 45% token budget), hardened by both an internal pre-release audit and an external Round-1 adversarial audit ([ADVERSARIAL_AUDIT.md](ADVERSARIAL_AUDIT.md), [recommendations.md](recommendations.md)).

---

## 1. Hostile Audits Exposed Three Shortcuts That Masqueraded as a 94% Breakthrough

In `v0.1.0`, our flagship `c_q_hybrid_curiosity` scored `94.0%` macro calibrated accuracy, outperforming every baseline by `+8.2 pp` to `+25.5 pp`. An external Round-1 adversarial audit proved that **~18 percentage points of that apparent lead came from benchmark shortcuts**, not intrinsic superiority of the `C(q)` formula:

1. **Title leakage (`99.5%` predictable):** Per-kind title templates (`"Operational Queue Log"`, `"Audit Resolution"`, entity-bearing evidence titles) let `c_q_hybrid_curiosity` and `ActiveCorpusExplorer` read role and entity cues without opening unread bodies.
2. **Length asymmetry (`AUROC = 0.996`):** Boilerplate documents averaged `54–62` words while evidence documents averaged `28–45` words, giving `C(q)`'s `1/(K + \varepsilon)` cost denominator and `shortest_first` an artificial boilerplate detector.
3. **Phrase-list resolution matching:** `_AUTHORITATIVE_RE` matched verbatim phrases from the benchmark generator (`"verified correction"`, `"audit resolution"`), collapsing on paraphrased updates.
4. **Discretized Dirichlet belief table:** Hard-coded concentration constants made epistemic uncertainty behave like a 2-state switch instead of continuous evidence accumulation, and even caused conflicting claims to *lower* epistemic uncertainty.

**Lesson:** Whenever a multi-component policy leaps ahead of strong baselines on a synthetic testbed, run **negative-control probes** immediately: (a) train a metadata/title-only classifier, (b) compute token-length AUROC per document class, (c) evaluate on strictly disjoint held-out paraphrase templates, and (d) run ablations (`c_q_no_cost`, `shortest_first_rag`, `committee_plus_sheaf`).

---

## 2. Once Shortcuts Are Removed, an Honest Accuracy-vs.-Token Pareto Frontier Emerges

With neutral shared titles, exact overlapping `39–49`-word lengths across all 6 document kinds, general temporal-recency conflict resolution ($\ge 90$ days), continuous conflict-discounted Dirichlet beliefs, and strictly disjoint Held-Out templates (`3e267ca`, zero tuning on held-out):

- **Raw Calibrated Accuracy Leaders (2 docs/step, ~422–437 tokens/query):**
  - **`mind_uncertainty_rag`:** **86.5%** held-out (`86.5%` dev), `100.0%` on `clean_multihop`, `contradiction_audit`, and `unanswerable_boundary`, `0.991` abstention AUROC, `1.000` selective-error AUROC.
  - **`fisher_rao_retrieval_rag`:** **83.8%** held-out (`84.8%` dev), `421.8` tokens, `0.991` abstention AUROC.
  - **`logtoku_dirichlet_rag`:** **83.7%** held-out (`84.2%` dev), `437.1` tokens, `0.991` abstention AUROC.
- **Token-Efficiency Pareto Frontier (1 doc/step, ~194–207 tokens/query — less than HALF the tokens):**
  - **`c_q_no_cost`:** **77.3%** held-out at `207.2` tokens (**0.373% acc/token**, `36.0%` boilerplate distractor rate vs `46.8–52.5%` for 2-doc/step leaders).
  - **`c_q_hybrid_curiosity`:** **76.2%** held-out at `206.2` tokens (**0.370% acc/token**, `36.3%` boilerplate distractor rate).
  - **`gehc_nlp_belief_shift`:** **74.2%** held-out at `194.4` tokens (**0.382% acc/token**), recovering from `0.0%` → **`99.2%`** on `contradiction_audit` after fixing its premature stopping bug.
- **What the P6 Ablations Proved:**
  - `c_q_hybrid_curiosity` vs. `c_q_no_cost`: **`-1.17 pp` (`p_holm = 0.634`, null)** — cost normalization $1/(K + \varepsilon)$ does *not* improve accuracy when documents have uniform lengths.
  - `c_q_hybrid_curiosity` vs. `shortest_first_rag`: **`+46.67 pp` (`30/0/0`, `p_holm = 6.43e-6`)** — pure length selection (`29.5%`) fails completely under matched lengths.
  - `committee_plus_sheaf` vs. `committee_disagreement_rag`: **`-0.50 pp` (`p_holm = 0.965`, null)** — once all policies share symmetric generic query expansion and date-recency sheaf belief states, extra sheaf candidate reranking does not add accuracy over committee disagreement.

---

## 3. What Genuinely Survived Both RL & NLP Adversarial Audits

Even after stripping every shortcut, four core scientific findings survived intact on strictly held-out templates:

1. **Separating Epistemic Uncertainty from Total Entropy Matters Under Contradictions & Knowledge Boundaries:**
   - On held-out `contradiction_audit`, gating on raw total entropy (`entropy_only_rag`) drops to **`55.0%`** calibrated accuracy (`0.880` selective-error AUROC), whereas conflict-discounted Dirichlet epistemic decomposition (`mind`, `fisher_rao`, `logtoku`, `gehc`, `c_q`) reaches **`92.5–100.0%`** (`1.000` selective-error AUROC).
   - On held-out `unanswerable_boundary`, classical non-abstaining baselines (`fixed_topk_cosine`, `iterative_bm25_naive`) still hallucinate **100% of the time (`0.0%`)**, while every Dirichlet/epistemic-gated policy achieves **`100.0%` calibrated abstention** (`AUROC 0.848–0.991`).
2. **Online Learned Embedding Repulsion Suppresses Boilerplate Without Peeking:**
   - In the RAG testbed (`boilerplate_noisy_tv`), the repulsion-shielded policies (`c_q_no_cost` `36.0%`, `c_q_hybrid_curiosity` `36.3%`, `gehc` `40.3%`) read significantly fewer boilerplate traps than unshielded policies (`46.8–56.0%`) and 1-shot cosine (`83.1%`), strictly from *already-read* documents.
   - In the **Active Corpus Explorer** under a 45% token budget with neutral titles and matched lengths, **`c_q_active`** cuts boilerplate exposure by more than half vs. `random`, `sequential`, `shortest_first`, and `longest_first` (**`18.7%`** vs. **`39.9–43.0%`**, Holm $p = 8.33 \times 10^{-6}$) and resolves **~2× more $H^1$ contradictions** (**`2.47`** vs. **`1.00–1.40`**, Holm $p \le 8.81 \times 10^{-4}$).
3. **Honest Nuance on `tfidf_novelty` Under Length-Matched Boilerplate:**
   - In `v0.1.0`, `tfidf_novelty` suffered `50.1%` boilerplate exposure because boilerplate docs were longer and packed with unique synthetic hashes. Under length-matched (`39–49`w) boilerplate with repeated chatter phrases in `v0.2.0`, `tfidf_novelty` avoids repetitive boilerplate (`18.2%` noise, `20.50` claims, `2.37` resolved contradictions) and **ties `c_q_active` statistically** (`p_holm = 0.292` and `0.688`).
4. **General Temporal-Recency Resolution Generalizes Across Disjoint Paraphrases:**
   - Replacing brittle phrase lists with publication-date extraction and $\ge 90$-day temporal superseding inside `SheafConsistencyAuditor` transferred cleanly from Dev (Family A) to strictly disjoint Held-Out (Family B) templates with zero degradation (`0/8` resolution templates match `_AUTHORITATIVE_RE`).

---

## 4. Genuine Open Trade-Offs & Next Frontier

- **Lexical decoy recall vs. abstention (`lexical_decoy_trap`):** Greedy `iterative_bm25_naive` still leads raw decoy accuracy (**`78.3%`** held-out vs. `45.8%` `mind` and `27.5%` `c_q`), at the cost of **`0.0%` unanswerable abstention** and **`40.8%`** on contradictions. Bridging high-recall lexical escape from decoy traps *without* losing calibrated abstention remains an open algorithmic challenge.
- **Fixed-token horizon comparison:** Because 2-doc/step policies spent `~422–441` tokens while 1-doc/step policies spent `~194–207` tokens, the next benchmark iteration should sweep tight token budgets (`150`, `250`, `400`, `600` tokens) to trace the full accuracy-vs.-budget Pareto curve for every policy.
- **Open-world prose & live LLMs:** Connecting **`ecnlp-mcp`** into an agent runtime (such as **Hermes**) over real-world PDFs, scientific papers, and heterogeneous notes with a generative LLM is the essential next validation step beyond deterministic procedural corpora.
