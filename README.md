<p align="center">
  <img src="assets/logo.png" alt="Epistemic Curiosity NLP Logo" width="420" />
</p>

<h1 align="center">Epistemic Curiosity NLP (v0.1.0)</h1>

<p align="center">
  <strong>Curiosity-Driven Multi-Hop RAG, Fisher-Rao + Cellular-Sheaf H¹ Contradiction Auditing, and a 5-Regime Adversarial NLP Curiosity Testbed — with CLI &amp; MCP Server</strong>
</p>

<p align="center">
  <a href="https://github.com/danindiana/epistemic-curiosity-nlp/releases/tag/v0.1.0"><img src="https://img.shields.io/badge/Release-v0.1.0-10B981?style=for-the-badge" alt="Release v0.1.0" /></a>
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11+" />
  <img src="https://img.shields.io/badge/SymPy-5%2F5%20Proofs%20Passing-06B6D4?style=for-the-badge" alt="5/5 SymPy Proofs" />
  <img src="https://img.shields.io/badge/PyTest-23%2F23%20Passing-8B5CF6?style=for-the-badge" alt="23/23 PyTests" />
  <img src="https://img.shields.io/badge/Benchmark-5%2C400%20RAG%20%2B%20360%20Audit%20Trials-EC4899?style=for-the-badge" alt="5,400 RAG + 360 Audit Trials" />
  <img src="https://img.shields.io/badge/MCP-Stdio%20Server%20Included-F59E0B?style=for-the-badge" alt="MCP Server Included" />
  <img src="https://img.shields.io/badge/License-MIT-64748B?style=for-the-badge" alt="MIT License" />
</p>

---

## Single-Command Install (`curl`)

Install both the **`ecnlp`** CLI and the **`ecnlp-mcp`** zero-dependency JSON-RPC MCP stdio server (ready for **Hermes** or any MCP client) in one command:

```bash
curl -fsSL https://raw.githubusercontent.com/danindiana/epistemic-curiosity-nlp/main/install.sh | bash
```

Pin a specific release tag:

```bash
ECNLP_VERSION=v0.1.0 curl -fsSL https://raw.githubusercontent.com/danindiana/epistemic-curiosity-nlp/main/install.sh | bash
```

Or install from source with optional PDF (`[pdf]`) and diagram plotting (`[plot]`) extras:

```bash
git clone https://github.com/danindiana/epistemic-curiosity-nlp.git
cd epistemic-curiosity-nlp
uv venv .venv --python 3.12
uv pip install --python .venv/bin/python -e ".[dev,pdf]"
```

---

## What Is Epistemic Curiosity NLP?

Most RAG pipelines retrieve a fixed Top-$K$ list of chunks by cosine similarity and blindly feed them to a generator. In real document collections, that breaks in four predictable ways:

1. **Multi-hop blind spots:** The answer lives 2–3 entity hops away in a document that never mentions the original query's subject.
2. **"Noisy Document" traps (the NLP Noisy TV):** Boilerplate prose, verbose logs, and synthetic jargon score high on naive novelty/TF-IDF rarity while carrying zero factual signal.
3. **Lexical decoy traps (*ReSeek* failure mode):** Keyword-stuffed overview documents match 80%+ of surface query terms while containing dead ends, causing iterative search loops to stall.
4. **Silent contradictions & knowledge boundaries:** Conflicting claims across reports go undetected, and when an answer is genuinely absent from the corpus, standard RAG hallucinates rather than abstaining.

**Epistemic Curiosity NLP** unifies **three tightly integrated subsystems** grounded in peer-reviewed information-geometry, uncertainty-quantification, and active-RAG literature (surveyed via the **PaperGraph Intelligence Service (PGIS)** knowledge graph) and hardened through a **full internal adversarial red-team audit** ([ADVERSARIAL_AUDIT.md](ADVERSARIAL_AUDIT.md)):

1. **Curiosity-Driven Multi-Hop RAG POMDP (`epistemic_curiosity_nlp.rag_agent`):** 9 retrieval and exploration policies sharing an exact, leak-proof read-accounting boundary (zero unread-text peeking, opaque shuffled IDs), including our flagship **`c_q_hybrid_curiosity`** synthesis combining Committee Disagreement candidate proposal, active diagonal-Gaussian Fisher-Rao retrieval, online learned noisy-neighborhood repulsion, cellular-sheaf $H^1$ contradiction prioritization, PGIS cost-normalized selection $C(q)$, and Dirichlet epistemic abstention.
2. **Active Corpus Explorer & Cellular-Sheaf $H^1$ Contradiction Auditor (`epistemic_curiosity_nlp.auditor`):** Given any local directory of `.md`, `.txt`, `.json`, `.jsonl`, `.py` (or `.pdf` with `[pdf]`) documents and a tight token reading budget, extracts structured factual claims, constructs an explicit **cellular-sheaf coboundary matrix $\delta^0$ and Sheaf Laplacian $L_{\mathcal{F}} = (\delta^0)^T \delta^0$**, flags algebraic $H^1(\mathcal{F}) \neq 0$ contradictions ($\lambda_{\min}(L_{\mathcal{F}}) > 0$), tracks authoritative resolutions, and actively decides *which unread document to read next* under $C(d)$.
3. **5-Regime Adversarial NLP Curiosity Testbed (`epistemic_curiosity_nlp.benchmark` + `analysis.py`):** Procedurally generates matched-seed corpora across 5 regimes (`clean_multihop`, `boilerplate_noisy_tv`, `lexical_decoy_trap`, `contradiction_audit`, `unanswerable_boundary`) and evaluates all 9 policies with rliable IQM bootstrap CIs, Wilson binomial CIs, abstention/selective-error AUROCs, and pre-registered paired Wilcoxon signed-rank tests with Holm-Bonferroni & BH-FDR corrections.

---

## System Architecture

![Epistemic Curiosity NLP Architecture](diagrams/architecture_nlp_curiosity.png)

---

## Mathematical Foundations (5/5 SymPy Proofs Verified)

Run `ecnlp verify` (or `python -m epistemic_curiosity_nlp.symbolic_verify`) to verify all five non-vacuous symbolic identities directly against the implemented math:

1. **Diagonal Gaussian Fisher-Rao Metric (`pgis:fisher_rao_diagonal_gaussian`):** Exact $\Theta(d)$ Poincaré upper-half-plane closed form $d_{\text{FR}}^2 = \sum_i 2\,\mathrm{arccosh}^2\left(1 + \frac{(\mu_{1,i}-\mu_{2,i})^2 + 2(\sigma_{1,i}-\sigma_{2,i})^2}{4\sigma_{1,i}\sigma_{2,i}}\right)$ — proved symmetric, zero on identical distributions, strictly decreasing in $\sigma_1$ via exact chain-rule differentiation on $d_{\text{FR}}^2|_{\sigma_2=\sigma_1}$, and matching $2 D_{\text{KL}}$ to second order (`ratio == 1`).
2. **Dirichlet Epistemic vs. Aleatoric Decomposition (`pgis:dirichlet_epistemic_aleatoric_decomposition`):** Exact mutual information $I(Y; P \mid \alpha) = H(\mathbb{E}[p]) - \mathbb{E}[H(p)]$ using digamma $\psi(\cdot)$ — proved strictly positive at finite concentration ($\ln 2 - \tfrac{1}{2}$ at $\alpha=(1,1)$) and vanishing to $0$ as $\alpha \to \infty$ even while aleatoric entropy persists at $\ln 2 > 0$.
3. **PGIS Cost-Normalized Curiosity Policy $C(q)$ (`pgis:epistemic_research_selection_policy_cq`):** For unit-bounded signals $I, G, P, F \in [0, 1]$ (enforced in runtime code) and cost $K \ge 0$, $\varepsilon > 0$, proved $0 \le C(q) = \tfrac{\alpha I + \beta G + \gamma P + \delta F}{\varepsilon + K} \le \tfrac{\alpha+\beta+\gamma+\delta}{\varepsilon}$ with $\partial C/\partial I > 0$, $\partial C/\partial F > 0$, and $\partial C/\partial K < 0$.
4. **Cellular-Sheaf $H^1$ Contradiction Obstruction (`pgis:cellular_sheaf_h1_consistency`):** Explicit 3-cycle coboundary operator $\delta^0$ and Sheaf Laplacian $L = (\delta^0)^T\delta^0$ — proved $\dim H^0 = 1$ and $\lambda_{\min} = 0$ on consistent $(+1,+1,+1)$ restrictions vs. trivial $\ker(\delta^0)$ and strictly positive $\lambda_{\min} > 0$ on twisted $(+1,+1,-1)$ contradictions, verified directly against `SheafConsistencyAuditor().coboundary_energy(...)`.
5. **Simplex Fisher-Rao Belief-Shift Identity (`pgis:simplex_fisher_rao_geodesic`):** Proved $4\arcsin(\tfrac{1}{2}\sqrt{2 - 2\,\text{BC}}) \equiv 2\arccos(\text{BC})$ for arbitrary dimension $K$ on $S_+^{K-1}$, plus a 3-category witness where KL divergence violates the triangle inequality while $d_{\text{FR}}$ obeys it.

![Symbolically Verified Mathematical Foundations](diagrams/symbolic_geometry_and_uncertainty.png)

---

## Pre-Registered 30-Seed Benchmark Results (`23bccab`, Zero Unread-Text Peeking)

All results below were generated from clean commit `23bccab` (`git_dirty = false`, archive [`results/runs.jsonl.gz`](results/runs.jsonl.gz), SHA-256 `b19287507d8a6660fd73ad9716054d632076e8a9a15492a629205f88e70b5fdf`) across **30 matched seeds × 5 regimes × 9 methods × 4 queries = 5,400 RAG episodes** plus **360 Active Corpus Explorer trials**.

> **Anti-peeking guarantee:** Every RAG policy interacts with the corpus strictly through `_ReadAccountedCorpus`, which charges `doc.tokens` and distractor metrics immediately on every `read_doc(doc_id)` call and never exposes unread `doc.text`. Document lengths are matched across evidence, decoys, and boilerplate (`~38–55` tokens), and all `doc_id`s are shuffled opaque strings (`doc_000..`).

### Table 1: 5-Regime Macro Summary & Regime-by-Regime Calibrated Accuracy ($N = 30$ Matched Seeds)

*(Calibrated Accuracy = Exact Match on answerable queries, Correct Abstention on `unanswerable_boundary`. All 9 policies use their own native uncertainty gates — zero deterministic graph-shortcut cheats.)*

| Policy | **5-Regime Macro Cal. Acc** (IQM) | Clean Multi-Hop | Boilerplate Noisy TV | Lexical Decoy Trap | Contradiction Audit ($H^1$) | Unanswerable Boundary | Avg Distractor ↓ | Avg Tokens ↓ | Abstention AUROC [95% CI] |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`c_q_hybrid_curiosity` (Ours)** | **94.0%** (`95.0%`) | **100.0%** | 99.2% (`15.1%` dist) | 70.8% (`59.2%` dist) | **100.0%** (`50%` contr) | **100.0%** | **25.1%** | **143** | 0.951 [0.942, 0.959] |
| **`committee_disagreement_rag`** | 85.8% (`87.2%`) | **100.0%** | 98.3% (`34.8%` dist) | 56.7% (`75.8%` dist) | **100.0%** (`100%` contr) | 74.2% | 34.9% | 377 | 0.939 [0.924, 0.952] |
| **`fisher_rao_retrieval_rag`** | 82.5% (`83.4%`) | **100.0%** | 87.5% (`40.0%` dist) | 25.0% (`84.7%` dist) | **100.0%** (`100%` contr) | **100.0%** | 36.6% | 253 | 0.925 [0.912, 0.937] |
| **`mind_uncertainty_rag`** | 76.2% (`75.0%`) | **100.0%** | **100.0%** (`39.1%` dist) | 55.0% (`69.0%` dist) | 25.8% (`0%` contr) | **100.0%** | 33.1% | 221 | **0.962** [0.957, 0.966] |
| **`logtoku_dirichlet_rag`** | 75.2% (`75.0%`) | **100.0%** | **100.0%** (`33.0%` dist) | 50.0% (`71.2%` dist) | 25.8% (`0%` contr) | **100.0%** | 32.4% | 223 | 0.957 [0.952, 0.963] |
| **`gehc_nlp_belief_shift`** | 68.8% (`70.0%`) | **100.0%** | 95.0% (`24.6%` dist) | 50.0% (`65.8%` dist) | 0.0% (`0%` contr) | 99.2% | 27.7% | 148 | 0.942 [0.935, 0.948] |
| **`entropy_only_rag`** | 68.5% (`69.1%`) | **100.0%** | **100.0%** (`33.0%` dist) | 50.0% (`71.2%` dist) | 25.8% (`0%` contr) | 66.7% | 32.4% | 223 | 0.957 [0.952, 0.963] |
| **`iterative_bm25_naive`** | 57.2% (`57.5%`) | **100.0%** | 78.3% (`42.5%` dist) | **80.8%** (`63.4%` dist) | 26.7% (`0%` contr) | 0.0% | 31.2% | 244 | 0.958 [0.947, 0.968] |
| **`fixed_topk_cosine`** | 36.7% (`36.2%`) | 76.7% | 20.0% (`66.7%` dist) | 11.7% (`91.7%` dist) | 75.0% (`91.7%` contr) | 0.0% | 51.7% | 118 | 0.457 [0.446, 0.470] |

### Honest Trade-Offs Exposed by the Benchmark

- **Macro accuracy & token efficiency (`c_q_hybrid_curiosity`):** Leads 5-regime macro calibrated accuracy (`94.0%` vs. next-best `85.8%`, all 8 pre-registered paired Wilcoxon contrasts $p_{\text{holm}} \le 5.67 \times 10^{-5}$), achieves the lowest overall distractor rate (`25.1%`, all 8 contrasts $p_{\text{holm}} \le 1.45 \times 10^{-5}$), cuts boilerplate exposure in half (`15.1%` vs. `33%–43%`) via strictly online learned embedding repulsion, and uses **2.6× fewer tokens than `committee_disagreement_rag`** (`143` vs. `377`).
- **Brute lexical recall vs. calibration (`lexical_decoy_trap`):** Greedy `iterative_bm25_naive` edges out `c_q_hybrid_curiosity` on raw decoy accuracy (`80.8%` vs. `70.8%`) by exhaustively expanding surface keywords — at **1.65× token cost** (`311` vs. `188` tok) and **0.0% abstention** on unanswerable queries.
- **Full contradiction audit vs. early resolution (`contradiction_audit`):** `committee_disagreement_rag` (`383` tok) and `fisher_rao_retrieval_rag` (`231` tok) achieve `100.0%` contradiction recall by reading both conflicting reports plus the verification update, whereas `c_q_hybrid_curiosity` achieves `100.0%` calibrated accuracy at `113` tok with `50.0%` contradiction recall (often landing directly on the authoritative update before encountering the second conflicting report). Single-source early-stoppers (`mind`, `logtoku`, `entropy_only`, `gehc`) stall at `0%–26.7%` because one plausible claim collapses single-source uncertainty prematurely.

![Adversarial NLP Curiosity Heatmap](diagrams/calibrated_accuracy_heatmap.png)

![Macro Calibrated Performance and Contradiction vs Abstention](diagrams/regime_bars_and_abstention.png)

---

### Table 2: Active Corpus Explorer & Sheaf Contradiction Auditor ($N = 30$ Matched Seeds, Tight 45% Token Budget)

Under a strict **45% corpus token budget** (zero unread-text peeking; online learned noise repulsion only):

| Strategy | `contradiction_audit` (594 tok) Resolved $H^1$ ↑ | `contradiction_audit` $p_{\text{holm}}$ vs `c_q_active` | `boilerplate_noisy_tv` (982 tok) Unique Claims ↑ | `boilerplate_noisy_tv` Boilerplate Read ↓ | Noise $p_{\text{holm}}$ vs `c_q_active` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`c_q_active` (Ours)** | **3.83 / 4.0** | — | 23.6 | **16.7%** | — |
| **`tfidf_novelty`** | 2.73 | `1.48e-5` | 11.8 | 50.1% *(Noisy TV trap!)* | `4.49e-6` |
| **`random`** | 1.23 | `3.75e-6` | 16.4 | 37.7% | `4.49e-6` |
| **`sequential`** | 0.97 | `3.75e-6` | 16.6 | 38.2% | `4.49e-6` |
| **`shortest_first`** | 0.10 *(collapses)* | `1.63e-6` | **32.0** *(length artifact)* | **0.0%** | `2.16e-7` |
| **`longest_first`** | 0.00 | `1.29e-6` | 0.0 | 100.0% | `2.16e-7` |

*(Honest scope note: naive `tfidf_novelty` falls directly into the boilerplate "Noisy TV" trap at `50.1%` noise read, whereas `c_q_active` cuts noise to `16.7%` and leads contradiction resolution at `3.83/4.0`. `shortest_first` beats `c_q_active` on `boilerplate_noisy_tv` solely due to residual length differences between ~38-token evidence and ~54-token boilerplate docs, while collapsing to `0.10/4.0` on `contradiction_audit`.)*

![Active Corpus Explorer and Sheaf Contradiction Auditor](diagrams/active_auditor_and_sheaf.png)

---

## CLI & MCP Server Usage (Hermes Integration)

### CLI (`ecnlp`)

```bash
# 1. Verify all 5 SymPy mathematical proofs
ecnlp verify

# 2. Actively audit a folder of Markdown/text/JSON/PDF documents for H^1 contradictions
ecnlp audit ./docs --budget 2000 --strategy c_q_active

# 3. Run curiosity-driven multi-hop RAG over local documents with EU/AU & abstention
ecnlp query "What latency did Helios Protocol achieve?" --corpus ./docs --method c_q_hybrid_curiosity

# 4. Run the 5-regime adversarial benchmark
ecnlp benchmark --seeds 10 --out results/custom_summary.json
```

### MCP Server (`ecnlp-mcp`) for Hermes / Claude / MCP Clients

Register `ecnlp-mcp` in `~/.hermes/config.yaml` (or any stdio MCP host) to give your agent native access to all 5 tools (`ecnlp_audit_documents`, `ecnlp_query_documents`, `ecnlp_detect_contradictions`, `ecnlp_verify_math`, `ecnlp_benchmark_summary`):

```yaml
mcp_servers:
  epistemic_curiosity_nlp:
    command: ecnlp-mcp
    args: []
    env:
      # Optional: restrict file reads to approved directories (colon-separated)
      ECNLP_ALLOWED_ROOTS: /path/to/your/documents
    enabled: true
```

---

## Adversarial Red-Team Audit & Lessons Learned

- **Empirical & Methodological Synthesis ([LESSONS_LEARNED.md](LESSONS_LEARNED.md)):** Full cross-testbed synthesis of what our 7,925 trials (2,165 RL + 5,400 RAG + 360 active-auditor) and 9 adversarial audit rounds revealed about combining committee exploration, Fisher-Rao distractor shielding, sheaf $H^1$ contradiction detection, and Dirichlet abstention.
- **Pre-Release Red-Team Audit ([ADVERSARIAL_AUDIT.md](ADVERSARIAL_AUDIT.md)):** Before releasing `v0.1.0`, an independent red-team audit inspected every module, proof, baseline, and test. It flagged **4 Critical** and **5 High** flaws in `v0.1.0-rc1` (unread-text peeking, hardcoded benchmark query templates, a cold-start `alpha_ramp == 0` dead Fisher-Rao kernel, crippled non-abstaining baselines, pairwise hash distances instead of a real sheaf Laplacian, over-generous auditor budget, missing CLI witness output, and filename collisions). **Every Critical, High, and Medium finding was fixed and regression-tested (`23/23` tests) before cutting `v0.1.0`.**

---

## Literature Grounding (via PGIS Knowledge Graph)

- **MultiHop-RAG** (`arXiv:2401.15391`): Inference, Comparison, Temporal, and Null multi-hop query taxonomy.
- **MIND** (*Memory-Aware and Uncertainty-Guided Retrieval for Multi-Hop QA*, `arXiv:2503.23095`): Entropy + attention-influence dynamic retrieval trigger & entity filtering.
- **LogTokU** (*Logits-Induced Token Uncertainty*, `arXiv:2502.00290v5`): Single-pass Dirichlet decomposition of aleatoric vs. epistemic uncertainty.
- **R-Search** (`arXiv:2506.04185`): Search-vs-Reason POMDP formulation for multi-hop document reasoning.
- **SLM-V3 Fisher-Rao & Sheaf Memory** (`arXiv:2603.14588`): $\Theta(d)$ variance-weighted diagonal Gaussian Fisher-Rao geometric retrieval with cold-start ramp and cellular-sheaf $H^1$ contradiction detection.
- **ReSeek** (`arXiv:2510.00568`): Failure analysis of iterative search agents under consistently irrelevant/decoy retrieval.
- **Efficient Exploration for LLMs** (`arXiv:2402.00396`): Epistemic Neural Networks for active exploration in language models.
- **PGIS Canonical Mechanisms**: `Bayesian Surprise / VIME`, `Geodesic Belief Surprise (Fisher-Rao)`, `Learning Progress / Gamma-Progress`, and `Epistemic Research-Selection Policy C(q)`.

---

*Research scope note: All 5,400 RAG episodes and 360 active-auditor trials come from procedurally generated, deterministic multi-hop technical corpora with an extractive claim-chain synthesizer (no LLM API calls required). While designed to isolate retrieval, distractor suppression, sheaf contradiction detection, and epistemic abstention cleanly, transferring these findings to noisy open-world prose with generative LLMs requires additional end-to-end validation.*
