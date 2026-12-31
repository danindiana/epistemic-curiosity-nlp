"""Run the complete pre-registered 5-regime adversarial NLP curiosity & active-auditor benchmark.

Executes:
  1. 5 SymPy symbolic verification checks -> results/symbolic_verification.json
  2. 5-regime x 9-method x N=30 paired-seed RAG benchmark (4 queries/seed = 5,400 episodes,
     1,350 seed-level matched cells) -> results/runs.jsonl.gz + results/aggregated_summary.json
  3. Active Corpus Explorer & Sheaf Contradiction Auditor benchmark (4 strategies x 30 seeds
     under tight token budgets on contradiction + boilerplate corpora) -> results/auditor_benchmark.json
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import pathlib
import subprocess
import time
from dataclasses import asdict
from typing import Any

import numpy as np
from scipy import stats

from epistemic_curiosity_nlp.analysis import adjust_pvalues, iqm_bootstrap, summarize_benchmark
from epistemic_curiosity_nlp.auditor import ActiveCorpusExplorer
from epistemic_curiosity_nlp.benchmark import METHODS, REGIMES, generate_benchmark_instance
from epistemic_curiosity_nlp.rag_agent import run_benchmark_suite
from epistemic_curiosity_nlp.symbolic_verify import run_all_symbolic_checks


def _git_provenance(repo_dir: pathlib.Path) -> dict[str, Any]:
    try:
        sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo_dir, text=True).strip()
        status = subprocess.check_output(
            ["git", "status", "--porcelain", "--", "src/", "experiments/", "tests/", "pyproject.toml"],
            cwd=repo_dir,
            text=True,
        ).strip()
        return {"git_sha": sha, "git_dirty": bool(status)}
    except Exception:
        return {"git_sha": "unknown", "git_dirty": True}


def run_auditor_benchmark(n_seeds: int = 30, budget_fraction: float = 0.45) -> dict[str, Any]:
    """Compare ActiveCorpusExplorer strategies across matched seeds under tight ~45% corpus budgets (H1)."""
    strategies = ("c_q_active", "sequential", "random", "longest_first", "shortest_first", "tfidf_novelty")
    regimes_audit = ("contradiction_audit", "boilerplate_noisy_tv")
    per_reg: dict[str, Any] = {}

    for regime in regimes_audit:
        by_strat: dict[str, list[dict[str, Any]]] = {s: [] for s in strategies}
        budgets_used: list[int] = []
        for seed in range(n_seeds):
            docs, _ = generate_benchmark_instance(regime, seed=seed, n_queries=4)
            corpus_tokens = sum(d.tokens for d in docs)
            # Tight fractional reading budget so every strategy must genuinely prioritize!
            budget = max(120, round(corpus_tokens * budget_fraction))
            budgets_used.append(budget)
            for strat in strategies:
                exp = ActiveCorpusExplorer(docs, seed=seed)
                rep = exp.explore(token_budget=budget, strategy=strat)
                rep["seed"] = seed
                rep["corpus_tokens"] = corpus_tokens
                by_strat[strat].append(rep)

        strat_summary: dict[str, Any] = {}
        for strat in strategies:
            rows = by_strat[strat]
            strat_summary[strat] = {
                "n_seeds": len(rows),
                "docs_read": iqm_bootstrap([float(r["docs_read"]) for r in rows]),
                "tokens_spent": iqm_bootstrap([float(r["tokens_spent"]) for r in rows]),
                "unique_claims": iqm_bootstrap([float(r["unique_claims"]) for r in rows]),
                "unique_entities": iqm_bootstrap([float(r["unique_entities"]) for r in rows]),
                "contradictions_found": iqm_bootstrap([float(r["contradictions_found"]) for r in rows]),
                "contradictions_resolved": iqm_bootstrap([float(r["contradictions_resolved"]) for r in rows]),
                "noise_docs_read_ratio": iqm_bootstrap([float(r["noise_docs_read_ratio"]) for r in rows]),
            }

        target_metric = "contradictions_resolved" if regime == "contradiction_audit" else "unique_claims"
        contrasts: list[dict[str, Any]] = []
        a_vals = np.array([float(r[target_metric]) for r in by_strat["c_q_active"]])
        a_noise = np.array([float(r["noise_docs_read_ratio"]) for r in by_strat["c_q_active"]])
        for base in ("sequential", "random", "longest_first", "shortest_first", "tfidf_novelty"):
            b_vals = np.array([float(r[target_metric]) for r in by_strat[base]])
            b_noise = np.array([float(r["noise_docs_read_ratio"]) for r in by_strat[base]])
            p_m = (
                1.0
                if np.allclose(a_vals, b_vals)
                else float(stats.wilcoxon(a_vals, b_vals, alternative="two-sided", zero_method="wilcox").pvalue)
            )
            p_n = (
                1.0
                if np.allclose(a_noise, b_noise)
                else float(stats.wilcoxon(a_noise, b_noise, alternative="two-sided", zero_method="wilcox").pvalue)
            )
            contrasts.append(
                {
                    "baseline": base,
                    "metric": target_metric,
                    "active_mean": float(np.mean(a_vals)),
                    "baseline_mean": float(np.mean(b_vals)),
                    "p_raw": p_m,
                    "noise_active_mean": float(np.mean(a_noise)),
                    "noise_baseline_mean": float(np.mean(b_noise)),
                    "noise_p_raw": p_n,
                }
            )
        adj_m = adjust_pvalues([c["p_raw"] for c in contrasts])
        adj_n = adjust_pvalues([c["noise_p_raw"] for c in contrasts])
        for c, ph, pbh, nph, npbh in zip(
            contrasts, adj_m["holm"], adj_m["bh_fdr"], adj_n["holm"], adj_n["bh_fdr"], strict=True
        ):
            c["p_holm"] = ph
            c["p_bh_fdr"] = pbh
            c["noise_p_holm"] = nph
            c["noise_p_bh_fdr"] = npbh
        per_reg[regime] = {
            "mean_budget_tokens": float(np.mean(budgets_used)),
            "strategies": strat_summary,
            "paired_wilcoxon_vs_c_q_active": contrasts,
        }
    return {"budget_fraction": budget_fraction, "n_seeds": n_seeds, "regimes": per_reg}


def main() -> None:
    parser = argparse.ArgumentParser(description="Run full Epistemic Curiosity NLP benchmark.")
    parser.add_argument("--results-dir", type=pathlib.Path, default=pathlib.Path("results"))
    parser.add_argument("--seeds", type=int, default=30)
    parser.add_argument("--queries-per-seed", type=int, default=4)
    parser.add_argument("--max-steps", type=int, default=5)
    parser.add_argument("--budget", type=int, default=1200)
    parser.add_argument("--auditor-budget-fraction", type=float, default=0.45)
    parser.add_argument("--allow-dirty", action="store_true")
    args = parser.parse_args()

    repo_dir = pathlib.Path(__file__).resolve().parents[1]
    git_meta = _git_provenance(repo_dir)
    if git_meta["git_dirty"] and not args.allow_dirty:
        raise RuntimeError("Refusing to run benchmark from dirty source tree; commit first or pass --allow-dirty.")

    args.results_dir.mkdir(parents=True, exist_ok=True)

    # 1. SymPy symbolic verification
    sym_checks = [asdict(c) for c in run_all_symbolic_checks()]
    if not all(c["passed"] for c in sym_checks):
        raise RuntimeError("One or more SymPy checks failed!")
    (args.results_dir / "symbolic_verification.json").write_text(json.dumps(sym_checks, indent=2), encoding="utf-8")

    # 2. Full 5-regime x 9-method x N=30 RAG benchmark
    t0 = time.perf_counter()
    episodes = run_benchmark_suite(
        regimes=REGIMES,
        methods=METHODS,
        n_seeds=args.seeds,
        n_queries_per_seed=args.queries_per_seed,
        max_steps=args.max_steps,
        token_budget=args.budget,
    )
    rag_s = time.perf_counter() - t0
    records = [asdict(ep) for ep in episodes]

    # Write compressed JSONL archive + SHA-256
    gz_path = args.results_dir / "runs.jsonl.gz"
    with gzip.open(gz_path, "wt", encoding="utf-8", compresslevel=9) as fh:
        for rec in records:
            compact = {k: v for k, v in rec.items() if k != "trace"}
            fh.write(json.dumps(compact) + "\n")
    sha256_gz = hashlib.sha256(gz_path.read_bytes()).hexdigest()

    summary = summarize_benchmark(records)
    summary["manifest"] = {
        "git": git_meta,
        "seeds": args.seeds,
        "queries_per_seed": args.queries_per_seed,
        "total_episodes": len(records),
        "max_steps": args.max_steps,
        "token_budget": args.budget,
        "elapsed_s": round(rag_s, 2),
        "archive_file": gz_path.name,
        "archive_bytes": gz_path.stat().st_size,
        "sha256_gz": sha256_gz,
    }
    (args.results_dir / "aggregated_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (args.results_dir / "manifest.json").write_text(json.dumps(summary["manifest"], indent=2), encoding="utf-8")

    # 3. Active Corpus Explorer & Sheaf Auditor benchmark
    t1 = time.perf_counter()
    auditor_res = run_auditor_benchmark(n_seeds=args.seeds, budget_fraction=args.auditor_budget_fraction)
    auditor_res["elapsed_s"] = round(time.perf_counter() - t1, 2)
    auditor_res["git"] = git_meta
    (args.results_dir / "auditor_benchmark.json").write_text(json.dumps(auditor_res, indent=2), encoding="utf-8")

    print(f"\n=== BENCHMARK COMPLETE in {rag_s + auditor_res['elapsed_s']:.1f}s ===")
    print(f"  Total RAG episodes: {len(records)} ({args.seeds} seeds x {len(REGIMES)} regimes x {len(METHODS)} methods x {args.queries_per_seed} queries)")
    print(f"  Archive SHA-256:    {sha256_gz}")
    for reg in REGIMES:
        print(f"\n[{reg}]")
        for m in METHODS:
            c = summary["by_regime_method"][reg][m]
            print(
                f"  {m:28s} | cal_acc={100*c['calibrated_acc']['mean']:5.1f}% "
                f"| EM={100*c['exact_match']['mean']:5.1f}% | F1={100*c['token_f1']['mean']:5.1f}% "
                f"| dist={100*c['distractor_rate']['mean']:5.1f}% | contr={100*c['contradiction_recall']['mean']:5.1f}% "
                f"| abs={100*c['abstention_rate']['mean']:5.1f}% | tok={c['total_tokens_read']['mean']:5.0f}"
            )


if __name__ == "__main__":
    main()
