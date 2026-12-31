"""Run the pre-registered v0.2.0 5-regime adversarial NLP curiosity & active-auditor benchmark.

Implements Claude Round-1 Action Plan P5 (held-out template-family split):
  1. 5 SymPy symbolic verification checks -> results/symbolic_verification.json
  2. DEV template split (Family A, seeds 0..N-1) AND strictly disjoint HELDOUT template split
     (Family B, seeds 1000..1000+N-1) across 5 regimes x 12 policies (9 core + 3 P6 controls/ablations)
     -> results/runs_dev.jsonl.gz, results/runs_heldout.jsonl.gz, results/aggregated_summary.json
  3. Active Corpus Explorer & Sheaf Contradiction Auditor on BOTH dev and heldout template splits
     under a tight 45% corpus token budget -> results/auditor_benchmark.json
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
from typing import Any, Literal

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


def run_auditor_benchmark(
    n_seeds: int = 30,
    budget_fraction: float = 0.45,
    template_split: Literal["dev", "heldout"] = "dev",
    seed_offset: int = 0,
) -> dict[str, Any]:
    """Compare ActiveCorpusExplorer strategies across matched seeds under tight ~45% corpus budgets."""
    strategies = ("c_q_active", "sequential", "random", "longest_first", "shortest_first", "tfidf_novelty")
    regimes_audit = ("contradiction_audit", "boilerplate_noisy_tv")
    per_reg: dict[str, Any] = {}

    for regime in regimes_audit:
        by_strat: dict[str, list[dict[str, Any]]] = {s: [] for s in strategies}
        budgets_used: list[int] = []
        for idx in range(n_seeds):
            seed = seed_offset + idx
            docs, _ = generate_benchmark_instance(
                regime, seed=seed, n_queries=4, template_split=template_split
            )
            corpus_tokens = sum(d.tokens for d in docs)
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
    return {
        "template_split": template_split,
        "seed_offset": seed_offset,
        "budget_fraction": budget_fraction,
        "n_seeds": n_seeds,
        "regimes": per_reg,
    }


def _write_gz_records(path: pathlib.Path, records: list[dict[str, Any]]) -> tuple[int, str]:
    with gzip.open(path, "wt", encoding="utf-8", compresslevel=9) as fh:
        for rec in records:
            compact = {k: v for k, v in rec.items() if k != "trace"}
            fh.write(json.dumps(compact) + "\n")
    return path.stat().st_size, hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run v0.2.0 dev + heldout Epistemic Curiosity NLP benchmark.")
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

    # 2. Run BOTH dev (Family A, seeds 0..N-1) and heldout (Family B, seeds 1000..1000+N-1)
    t0 = time.perf_counter()
    split_summaries: dict[str, Any] = {}
    archive_meta: dict[str, Any] = {}

    for split_name, offset in (("dev", 0), ("heldout", 1000)):
        t_s = time.perf_counter()
        episodes = run_benchmark_suite(
            regimes=REGIMES,
            methods=METHODS,
            n_seeds=args.seeds,
            n_queries_per_seed=args.queries_per_seed,
            max_steps=args.max_steps,
            token_budget=args.budget,
            template_split=split_name,  # type: ignore[arg-type]
            seed_offset=offset,
        )
        dt_s = time.perf_counter() - t_s
        records = [asdict(ep) for ep in episodes]
        gz_path = args.results_dir / f"runs_{split_name}.jsonl.gz"
        gz_bytes, sha = _write_gz_records(gz_path, records)
        split_summaries[split_name] = summarize_benchmark(records)
        archive_meta[split_name] = {
            "archive_file": gz_path.name,
            "archive_bytes": gz_bytes,
            "sha256_gz": sha,
            "episodes": len(records),
            "seed_offset": offset,
            "elapsed_s": round(dt_s, 2),
        }

    total_rag_s = time.perf_counter() - t0
    # Top-level summary exposes heldout as primary + both dev & heldout explicitly side-by-side!
    manifest = {
        "git": git_meta,
        "seeds_per_split": args.seeds,
        "queries_per_seed": args.queries_per_seed,
        "methods": list(METHODS),
        "regimes": list(REGIMES),
        "total_episodes": sum(v["episodes"] for v in archive_meta.values()),
        "max_steps": args.max_steps,
        "token_budget": args.budget,
        "elapsed_s": round(total_rag_s, 2),
        "splits": archive_meta,
    }
    summary = {
        "manifest": manifest,
        "dev": split_summaries["dev"],
        "heldout": split_summaries["heldout"],
        # Primary backward-compatible view points to the strictly held-out template split!
        "by_regime_method": split_summaries["heldout"]["by_regime_method"],
        "overall_by_method": split_summaries["heldout"]["overall_by_method"],
        "contrasts_overall": split_summaries["heldout"]["contrasts_overall"],
        "contrasts_by_regime": split_summaries["heldout"]["contrasts_by_regime"],
        "ablation_contrasts_overall": split_summaries["heldout"].get("ablation_contrasts_overall", {}),
    }
    (args.results_dir / "aggregated_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (args.results_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    # 3. Active Corpus Explorer & Sheaf Auditor on BOTH dev and heldout template splits
    t1 = time.perf_counter()
    auditor_dev = run_auditor_benchmark(
        n_seeds=args.seeds, budget_fraction=args.auditor_budget_fraction, template_split="dev", seed_offset=0
    )
    auditor_held = run_auditor_benchmark(
        n_seeds=args.seeds,
        budget_fraction=args.auditor_budget_fraction,
        template_split="heldout",
        seed_offset=1000,
    )
    auditor_out = {
        "git": git_meta,
        "budget_fraction": args.auditor_budget_fraction,
        "n_seeds": args.seeds,
        "elapsed_s": round(time.perf_counter() - t1, 2),
        "dev": auditor_dev,
        "heldout": auditor_held,
        "regimes": auditor_held["regimes"],
    }
    (args.results_dir / "auditor_benchmark.json").write_text(json.dumps(auditor_out, indent=2), encoding="utf-8")

    print(f"\n=== V0.2.0 BENCHMARK COMPLETE in {total_rag_s + auditor_out['elapsed_s']:.1f}s ===")
    print(f"  Total RAG episodes: {manifest['total_episodes']} (dev + heldout template splits)")
    for sp_name in ("dev", "heldout"):
        print(f"\n================ {sp_name.upper()} SPLIT (5-Regime Macro) ================")
        ov = split_summaries[sp_name]["overall_by_method"]
        for m in METHODS:
            c = ov[m]
            print(
                f"  {m:28s} | cal_acc={100*c['calibrated_acc']['mean']:5.1f}% "
                f"| dist={100*c['distractor_rate']['mean']:5.1f}% "
                f"| tok={c['total_tokens_read']['mean']:5.1f} "
                f"| abs_auroc={c['abstention_auroc']:.3f}"
            )


if __name__ == "__main__":
    main()
