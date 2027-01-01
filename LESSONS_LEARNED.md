# Lessons Learned: From RL Mazes to Adversarial Document & NLP Curiosity (`v0.4.0`)

This document synthesizes the empirical and methodological lessons learned across **46,445 benchmark trials** and **12 rounds of adversarial red-team auditing** spanning two linked testbeds:

- **RL Testbed (`epistemic-curiosity-lab`):** 2,165 single-GPU trials on `CurioMazeGPU` across 14 curiosity mechanisms, 4 adversarial noise traps, and 8 hostile-referee audit rounds.
- **NLP & Document Testbed (`epistemic-curiosity-nlp v0.4.0`):** 21,600 primary multi-hop RAG episodes (30 matched seeds × 5 regimes × 12 policies × 4 queries across **Dev**, **Held-Out**, and a **Sealed 3rd family** committed before code changes), 21,600 additional matched-budget sweep episodes (`B ∈ {180, 260, 350}`), and 1,080 active-corpus-auditor trials (30 seeds × 2 regimes × 6 strategies × 3 splits at a 45% token budget), hardened through 4 adversarial audit rounds ([ADVERSARIAL_AUDIT.md](ADVERSARIAL_AUDIT.md), [recommendations.md](recommendations.md), [recommendations2.md](recommendations2.md), [recommendations3.md](recommendations3.md)).

---

## 1. Three External Audits Taught One Overriding Lesson: Never Replace a Leak With Another Generator-Matched Rule

Across Rounds 1–3, external auditing exposed a recurring trap in synthetic NLP benchmarks:
- **Round 1 (`v0.1.0` → `v0.2.0`):** Neutralizing per-kind title stems (`720/720` boilerplate docs; neutralizing titles dropped `c_q_hybrid_curiosity` from `94.0%` → `75.8%` headers / `69.8%` everywhere), matching token lengths (`52–55` vs `31–43` tokens), removing `_AUTHORITATIVE_RE` phrase lists (`34.2%` on paraphrases), and fixing conflict EU (`0.145` vs `0.150`) stripped away ~18 pp of shortcut inflation.
- **Round 2 (`v0.2.0` → `v0.3.0`):** Perturbation probes proved the 90-day date-gap rule was a calendar lookup (`193–448`d resolution gap vs `2–21`d conflict gap), hand-set thresholds dominated rankings with zero wrong answers, held-out varied filler only, and shared padding clauses created a filler-fraction leak (`AUROC = 1.000`).
- **Round 3 (`v0.3.0` → `v0.4.0`):** Provenance audits proved `v0.3.0` had fitted 8 extractor patterns and 6 cue-regex alternatives directly to the held-out split (`R3-3`: removing them dropped all 12 methods to `20.0%`), and false-chain decoys were separable by `"legacy"`/`"retired"` keywords (`4/4` flagged vs `0/8` true hops).

**How `v0.4.0` broke the cycle permanently:**
1. Commit a **sealed 3rd family** (`746bde3`) *before* editing any extraction or agent code.
2. Replace per-template regexes with a **syntax-agnostic entity + metric/numeric-unit & English voice clause extractor** (`0/18` held-out/sealed-only patterns).
3. Replace document-level keyword cue lists with **vocabulary-free structural back-reference resolution** (`ClaimTriple.referenced_values`) + soft date prior.
4. Generate false-chain decoys from the **exact same `hop1`/`hop2` template pools and `2024` date distribution** as true evidence (raw-text BoW AUROC `0.553` held-out, `0.543` sealed).

---

## 2. What Genuinely Survived All 12 Audit Rounds (Pre-Registered `v0.4.0`, Commit `4b57f46`)

### 1. Active Diagonal-Gaussian Fisher-Rao Retrieval Is the #1 Overall RAG Policy Across All 3 Splits & All Unseen Perturbations
Once title, length, filler, date-gap, cue-vocabulary, and template-fitting leaks are all gone:
- **`fisher_rao_retrieval_rag`** leads **Dev (`91.0%`)**, **Held-Out (`93.7%`, `AURC = 0.051`, `17` wrong)**, and the **Sealed 3rd family (`93.0%`, `AURC = 0.046`, `13` wrong)** — and holds **`93.3%`** on unseen `link_c`, **`92.7%`** on unseen `val_c`, and **`100.0%`** on `cues_c`, `res_prelim`, and `true_legacy`!
- Comparing `fisher_rao_retrieval_rag` (`93.7%` held-out / `93.0%` sealed) directly against `logtoku_dirichlet_rag` (`88.7%` held-out / `83.0%` sealed) — which shares the **exact same Dirichlet EU gate and 2-doc/step retrieval cadence (`353–362` tokens)** and differs ONLY in active Fisher-Rao retrieval vs. static cosine retrieval — isolates a clean **`+5.0 pp` held-out / `+10.0 pp` sealed gain** and a **3×–5× reduction in wrong answers** (`17` vs `47` held-out; `13` vs `73` sealed) and **5×–8× lower AURC** (`0.051` vs `0.248`; `0.046` vs `0.372`).

### 2. Dirichlet Epistemic MI (`EU`) Genuinely Outperforms Total Entropy (`H`) — And Now We Know Exactly Why
Under unified dev-tuned thresholds on identical trajectories with non-keyword-separable false chains:
- On all five top 2-doc/step policies (`fisher_rao`, `committee_plus_sheaf`, `committee_disagreement`, `logtoku`, `entropy_only`), **`EU` beats `H` by `+7.33` to `+8.83 pp`** on Held-Out (`+5.50` to `+9.33 pp` on Sealed, all 95% bootstrap CIs strictly above `0`) **by catching `60–64` wrong answers (`62–69` on Sealed) that `H` answers wrongly (`H_overabst = 0`)**.
- On `mind_uncertainty_rag` (`+14.83 pp`) and the 1-doc/step policies (`gehc` `+2.67 pp`, `c_q_no_cost` `+2.17 pp`, `c_q_hybrid_curiosity` `+1.17 pp` n.s.), the gain instead comes from avoiding `H` over-abstention (`25–89` cases, `H_wrong = 0`).

### 3. Matched-Budget Pareto Trade-Off (`B ∈ {180, 260, 350, 1200}` Tokens)
- At an ultra-tight **`B = 180` token budget**, 1-doc/step **`c_q_no_cost` (`61.5%` @ `146` tok)** and **`c_q_hybrid_curiosity` (`60.7%` @ `147` tok)** lead all 12 policies (ahead of `committee_*` `58.3%` and `fisher_rao` `56.7%`).
- From **`B = 260` tokens upward**, **`fisher_rao_retrieval_rag`** (`85.0%` → `91.0%` → `93.7%`) and **`committee_plus_sheaf` / `committee_disagreement_rag`** (`81.8%` → `87.5%` → `89.8%`) overtake the 1-doc/step policies cleanly.

### 4. Active Corpus Auditing (`c_q_active`) Robustly Defeats the Document Noisy-TV Trap Across All 3 Splits
With neutral titles, native non-doubled lengths, and zero padding pool under a 45% reading budget on `boilerplate_noisy_tv`:
- **`c_q_active`** holds boilerplate exposure to **`18.8%` (Dev) / `18.4%` (Held-Out) / `18.9%` (Sealed)** and extracts **`17.47 / 17.80 / 17.37` unique claims**, decisively beating `tfidf_novelty` (**`49.8% / 45.7% / 47.2%` noise**, `11.03 / 11.87 / 11.53` claims) and `random`/`sequential`/`shortest_first`/`longest_first` (`37.0–44.3%` noise; all Holm $p \le 8.02 \times 10^{-6}$ across all 3 splits).
- On `contradiction_audit`, `c_q_active` beats all 5 baselines on Held-Out (`2.93` vs `0.97–2.17`, Holm $p \le 4.78 \times 10^{-4}$), and beats `sequential`/`random`/`shortest_first` on Sealed (`2.33` vs `0.33–1.30`, Holm $p \le 4.3 \times 10^{-4}$) while tying `tfidf_novelty` (`2.13`) and `longest_first` (`2.60`, $p = 0.315$).

### 5. Persistent Null Results
- **Cost normalization (`1/(K + \varepsilon)`)** under native uniform document lengths remains non-significant (`c_q_hybrid_curiosity` vs `c_q_no_cost`: `-0.83 pp`, $p_{\text{holm}} = 0.25$).
- **Sheaf reranking over symmetric committee retrieval** remains non-significant (`committee_plus_sheaf` vs `committee_disagreement_rag`: `+0.67 pp`, $p_{\text{holm}} = 0.25$).

---

## 3. Next Frontier: Live Open-World Corpora & Generative LLMs

With four rounds of adversarial auditing closed on deterministic multi-hop corpora, the right next evaluation step is running **`ecnlp-mcp`** inside a live agent runtime (e.g., **Hermes**) over messy real-world PDFs, scientific papers, and heterogeneous notes paired with a generative LLM reader.
