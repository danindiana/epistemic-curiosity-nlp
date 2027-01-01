"""Run the pre-registered v0.3.0 5-regime adversarial NLP curiosity & active-auditor benchmark.

Implements Round-2 Action Plan Q2 & Q6 verifiable two-stage pre-registration:
  - Stage 1 (``--stage dev``):
      Run all 12 policies on DEV templates (seeds 0..N-1), apply ONE unified dev-tuning
      procedure to select each gated method's abstention threshold on its native score,
      and freeze contrasts, thresholds, command, and DEV archive SHA-256 into
      ``preregistration.json`` (to be committed BEFORE running ``--stage heldout``).
  - Stage 2 (``--stage heldout``):
      Refuse to run if source tree or ``preregistration.json`` is dirty (unless ``--allow-dirty``).
      Load frozen thresholds from ``preregistration.json``, run:
        1. 5/5 SymPy verification checks -> results/symbolic_verification.json
        2. DEV (seeds 0..N-1) and strictly disjoint HELDOUT (seeds 1000..1000+N-1)
           -> results/runs_dev.jsonl.gz, results/runs_heldout.jsonl.gz,
              results/aggregated_summary.json (with risk-coverage AURC, answered-only
              selective AUROC, and trajectory-matched EU-vs-H ablation)
        3. Matched token-budget sweep B in {200, 300, 450, 1200} on HELDOUT
           -> results/budget_sweep.json
        4. Active Corpus Explorer & Sheaf Auditor on DEV and HELDOUT (45% budget)
           -> results/auditor_benchmark.json
        5. Record code SHA, preregistration SHA-256, and timestamps in results/manifest.json.
"""

from __future__ import annotations

import argparse
import datetime
import gzip
import hashlib
import json
import os
import pathlib
import subprocess
import time
from dataclasses import asdict
from multiprocessing import Pool
from typing import Any

import numpy as np
from scipy import stats

from epistemic_curiosity_nlp.analysis import (
    adjust_pvalues,
    compute_eu_vs_h_ablation,
    iqm_bootstrap,
    summarize_benchmark,
)
from epistemic_curiosity_nlp.auditor import ActiveCorpusExplorer
from epistemic_curiosity_nlp.benchmark import (
    ABLATION_CONTRASTS,
    METHODS,
    PREREGISTERED_CONTRASTS,
    REGIMES,
    TemplateSplit,
    generate_benchmark_instance,
)
from epistemic_curiosity_nlp.rag_agent import run_rag_episode
from epistemic_curiosity_nlp.retrieval import HybridFisherRaoIndex
from epistemic_curiosity_nlp.symbolic_verify import run_all_symbolic_checks
from epistemic_curiosity_nlp.thresholds import (
    DEFAULT_PREREG_PATH,
    METHOD_GATE_SCORE,
    PolicyThresholds,
    default_policy_thresholds,
    load_preregistered_thresholds,
    tune_all_method_thresholds,
)

# Round-3 S6b: 4 genuinely distinct budgets (no duplicate plateau column!)
BUDGET_SWEEP_TOKENS: tuple[int, ...] = (180, 260, 350, 1200)


def _git_provenance(repo_dir: pathlib.Path) -> dict[str, Any]:
    try:
        sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo_dir, text=True).strip()
        status = subprocess.check_output(
            [
                "git",
                "status",
                "--porcelain",
                "--",
                "src/",
                "experiments/",
                "tests/",
                "pyproject.toml",
                "preregistration.json",
            ],
            cwd=repo_dir,
            text=True,
        ).strip()
        return {"git_sha": sha, "git_dirty": bool(status)}
    except Exception:
        return {"git_sha": "unknown", "git_dirty": True}


def _rag_seed_worker(args: tuple[Any, ...]) -> list[dict[str, Any]]:
    regime, seed, n_queries, max_steps, token_budget, template_split, methods, th_dict = args
    th = PolicyThresholds(**th_dict)
    docs, queries = generate_benchmark_instance(
        regime=regime,
        seed=seed,
        n_queries=n_queries,
        template_split=template_split,
    )
    base_index = HybridFisherRaoIndex(docs, seed=seed)
    rows: list[dict[str, Any]] = []
    for method in methods:
        for query in queries:
            base_index.reset_online_state()
            ep = run_rag_episode(
                method=method,
                docs=docs,
                query=query,
                seed=seed,
                max_steps=max_steps,
                token_budget=token_budget,
                index=base_index,
                thresholds=th,
            )
            compact = {k: v for k, v in asdict(ep).items() if k != "trace"}
            rows.append(compact)
    return rows


def _run_rag_parallel(
    pool: Pool,
    template_split: TemplateSplit,
    n_seeds: int,
    seed_offset: int,
    n_queries: int,
    max_steps: int,
    token_budget: int,
    methods: tuple[str, ...],
    thresholds: PolicyThresholds,
) -> list[dict[str, Any]]:
    th_dict = thresholds.to_dict()
    jobs = [
        (reg, seed, n_queries, max_steps, token_budget, template_split, methods, th_dict)
        for reg in REGIMES
        for seed in range(seed_offset, seed_offset + n_seeds)
    ]
    out: list[dict[str, Any]] = []
    for part in pool.map(_rag_seed_worker, jobs):
        out.extend(part)
    # Deterministic ordering matching sequential loop (regime, seed, method, query_id)
    reg_order = {r: i for i, r in enumerate(REGIMES)}
    meth_order = {m: i for i, m in enumerate(methods)}
    out.sort(key=lambda r: (reg_order[r["regime"]], int(r["seed"]), meth_order[r["method"]], r["query_id"]))
    return out


def _auditor_seed_worker(args: tuple[Any, ...]) -> tuple[str, int, int, dict[str, dict[str, Any]]]:
    regime, seed, budget_fraction, template_split, strategies = args
    docs, _ = generate_benchmark_instance(
        regime, seed=seed, n_queries=4, template_split=template_split
    )
    corpus_tokens = sum(d.tokens for d in docs)
    budget = max(120, round(corpus_tokens * budget_fraction))
    per_strat: dict[str, dict[str, Any]] = {}
    doc_kind_by_id = {d.doc_id: d.kind for d in docs}
    for strat in strategies:
        exp = ActiveCorpusExplorer(docs, seed=seed)
        rep = exp.explore(token_budget=budget, strategy=strat)
        # Round-5 W5: Evaluate resolution correctness STRICTLY post-hoc against doc.kind == 'resolution'
        witnesses = rep.get("contradiction_witnesses", [])
        n_res_correct = sum(
            1
            for w in witnesses
            if bool(w.get("resolved")) and doc_kind_by_id.get(str(w.get("resolution_doc_id"))) == "resolution"
        )
        n_res_wrong = sum(
            1
            for w in witnesses
            if bool(w.get("resolved")) and doc_kind_by_id.get(str(w.get("resolution_doc_id"))) != "resolution"
        )
        rep["contradictions_resolved_correct"] = n_res_correct
        rep["contradictions_resolved_wrong"] = n_res_wrong
        rep["seed"] = seed
        rep["corpus_tokens"] = corpus_tokens
        rep.pop("trace", None)
        per_strat[strat] = rep
    return regime, seed, budget, per_strat


def run_auditor_benchmark(
    pool: Pool,
    n_seeds: int = 30,
    budget_fraction: float = 0.45,
    template_split: TemplateSplit = "dev",
    seed_offset: int = 0,
) -> dict[str, Any]:
    """Compare ActiveCorpusExplorer strategies across matched seeds under tight ~45% corpus budgets."""
    strategies = ("c_q_active", "sequential", "random", "longest_first", "shortest_first", "tfidf_novelty")
    regimes_audit = ("contradiction_audit", "boilerplate_noisy_tv")
    jobs = [
        (reg, seed_offset + idx, budget_fraction, template_split, strategies)
        for reg in regimes_audit
        for idx in range(n_seeds)
    ]
    raw_parts = pool.map(_auditor_seed_worker, jobs)

    per_reg: dict[str, Any] = {}
    for regime in regimes_audit:
        reg_parts = sorted([p for p in raw_parts if p[0] == regime], key=lambda p: p[1])
        budgets_used = [p[2] for p in reg_parts]
        by_strat: dict[str, list[dict[str, Any]]] = {
            s: [p[3][s] for p in reg_parts] for s in strategies
        }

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
                "contradictions_resolved_correct": iqm_bootstrap(
                    [float(r["contradictions_resolved_correct"]) for r in rows]
                ),
                "contradictions_resolved_wrong": iqm_bootstrap(
                    [float(r["contradictions_resolved_wrong"]) for r in rows]
                ),
                "noise_docs_read_ratio": iqm_bootstrap([float(r["noise_docs_read_ratio"]) for r in rows]),
            }

        target_metric = (
            "contradictions_resolved_correct" if regime == "contradiction_audit" else "unique_claims"
        )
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


def _write_gz_records(path: pathlib.Path, records: list[dict[str, Any]]) -> tuple[int, str, str]:
    """Write deterministic gzipped JSONL (mtime=0, filename='') and return (bytes, sha256_gz, sha256_jsonl)."""
    payload_bytes = "".join(
        json.dumps({k: v for k, v in rec.items() if k != "trace"}) + "\n" for rec in records
    ).encode("utf-8")
    sha_jsonl = hashlib.sha256(payload_bytes).hexdigest()
    with (
        path.open("wb") as raw_fh,
        gzip.GzipFile(filename="", mode="wb", fileobj=raw_fh, compresslevel=9, mtime=0) as gz,
    ):
        gz.write(payload_bytes)
    gz_bytes = path.stat().st_size
    sha_gz = hashlib.sha256(path.read_bytes()).hexdigest()
    return gz_bytes, sha_gz, sha_jsonl


def main() -> None:
    parser = argparse.ArgumentParser(description="Run v0.5.0 pre-registered Dev + Held-Out + HeldOut2 NLP benchmark.")
    parser.add_argument("--stage", choices=("dev", "heldout"), default="heldout")
    parser.add_argument("--results-dir", type=pathlib.Path, default=pathlib.Path("results"))
    parser.add_argument("--prereg-path", type=pathlib.Path, default=DEFAULT_PREREG_PATH)
    parser.add_argument("--seeds", type=int, default=30)
    parser.add_argument("--queries-per-seed", type=int, default=4)
    parser.add_argument("--max-steps", type=int, default=5)
    parser.add_argument("--budget", type=int, default=1200)
    parser.add_argument("--auditor-budget-fraction", type=float, default=0.45)
    parser.add_argument("--workers", type=int, default=min(16, os.cpu_count() or 4))
    parser.add_argument("--allow-dirty", action="store_true")
    args = parser.parse_args()

    repo_dir = pathlib.Path(__file__).resolve().parents[1]
    args.results_dir.mkdir(parents=True, exist_ok=True)
    started_utc = datetime.datetime.now(datetime.UTC).isoformat()

    # =========================================================================
    # Stage 1: DEV tuning & writing preregistration.json (NEVER touches heldout!)
    # =========================================================================
    if args.stage == "dev":
        t0 = time.perf_counter()
        base_th = default_policy_thresholds()
        with Pool(args.workers) as pool:
            dev_records = _run_rag_parallel(
                pool,
                template_split="dev",
                n_seeds=args.seeds,
                seed_offset=0,
                n_queries=args.queries_per_seed,
                max_steps=args.max_steps,
                token_budget=args.budget,
                methods=METHODS,
                thresholds=base_th,
            )
        gz_path = args.results_dir / "runs_dev_tuning.jsonl.gz"
        gz_bytes, dev_sha, dev_jsonl_sha = _write_gz_records(gz_path, dev_records)
        abstain_map, diag = tune_all_method_thresholds(dev_records, METHODS)

        frozen_th = PolicyThresholds(abstain_thresholds=abstain_map)
        prereg_payload = {
            "protocol_version": "v0.14.0",
            "created_utc": started_utc,
            "external_sealed_family_sha256": "a4617ed68d82d9cc3ef0cd9ac8f1300145fd728d260bd8704e5db6116d90c4f4",
            "external_sealed_r5_sha256": "e2cbc3ff0d31939b546b4a3186f2f011bb839fa067e1b74ba60e72ad913aa7b0",
            "external_sealed_r6_sha256": "9d2855a3475d85e4cc2466e53cd8977e7b16a219c27ff0306a5564be870e3fe5",
            "external_sealed_r7_sha256": "bcc01e30d4aed7db68f40b3e1f76867d01fbba837ed67a6799365c95815c9e11",
            "external_sealed_r8_sha256": "0b55d8c116753d5feb99d34ed97a14ea211398d54388c95fa2e6b033b8780d6d",
            "external_sealed_r9_sha256": "2054fcb67af6c80b55b613f558a0faef39748f3c756f4a169f223a5e193aba6c",
            "external_sealed_r10_sha256": "978ee94f2bdfff9185685a683e7eada9f3bb6a6c97f8cabd5acebf49a56a6a3c",
            "tuning_procedure": (
                "Single unified dev-split optimizer applied identically to every gated policy: "
                "on DEV seeds 0..N-1 (budget=1200), choose the median of the threshold plateau on "
                "each method's native uncertainty score (METHOD_GATE_SCORE) maximizing dev calibrated "
                "accuracy when abstaining iff best_candidate is None or score > t. Frozen before heldout and heldout2."
            ),
            "dev_tuning_archive": gz_path.name,
            "dev_tuning_archive_bytes": gz_bytes,
            "dev_tuning_archive_sha256": dev_sha,
            "dev_tuning_jsonl_sha256": dev_jsonl_sha,
            "seeds_per_split": args.seeds,
            "queries_per_seed": args.queries_per_seed,
            "max_steps": args.max_steps,
            "default_token_budget": args.budget,
            "budget_sweep_tokens": list(BUDGET_SWEEP_TOKENS),
            "auditor_budget_fraction": args.auditor_budget_fraction,
            "method_gate_scores": dict(METHOD_GATE_SCORE),
            "preregistered_contrasts": [list(p) for p in PREREGISTERED_CONTRASTS],
            "ablation_contrasts": [list(p) for p in ABLATION_CONTRASTS],
            "thresholds": frozen_th.to_dict(),
            "dev_tuning_diagnostics": diag,
            "heldout_command": (
                f".venv/bin/python experiments/run_benchmark.py --stage heldout "
                f"--results-dir results --seeds {args.seeds} --queries-per-seed {args.queries_per_seed} "
                f"--max-steps {args.max_steps} --budget {args.budget} "
                f"--auditor-budget-fraction {args.auditor_budget_fraction}"
            ),
        }
        args.prereg_path.write_text(json.dumps(prereg_payload, indent=2) + "\n", encoding="utf-8")
        dt = time.perf_counter() - t0
        print(f"=== STAGE 1 (DEV TUNING) COMPLETE in {dt:.1f}s ===")
        print(f"  Wrote {args.prereg_path} (dev archive SHA-256: {dev_sha})")
        for m, info in diag.items():
            print(f"  {m:28s} | score={info['score_key']:20s} | t*={info['tuned_threshold']:.5f} | dev_cal={100*info['dev_calibrated_acc']:5.1f}%")
        return

    # =========================================================================
    # Stage 2: Clean pre-registered HELDOUT evaluation + budget sweep + auditor
    # =========================================================================
    git_meta = _git_provenance(repo_dir)
    if git_meta["git_dirty"] and not args.allow_dirty:
        raise RuntimeError(
            "Refusing to run heldout benchmark from dirty source/preregistration tree; "
            "commit code + preregistration.json first or pass --allow-dirty."
        )
    if not args.prereg_path.exists():
        raise RuntimeError(f"Missing {args.prereg_path}; run --stage dev and commit preregistration.json first.")

    frozen_th = load_preregistered_thresholds(args.prereg_path)

    # 1. SymPy symbolic verification
    sym_checks = [asdict(c) for c in run_all_symbolic_checks()]
    if not all(c["passed"] for c in sym_checks):
        raise RuntimeError("One or more SymPy checks failed!")
    (args.results_dir / "symbolic_verification.json").write_text(json.dumps(sym_checks, indent=2), encoding="utf-8")

    t0 = time.perf_counter()
    split_records: dict[str, list[dict[str, Any]]] = {}
    split_summaries: dict[str, Any] = {}
    archive_meta: dict[str, Any] = {}
    budget_sweep: dict[str, Any] = {}

    with Pool(args.workers) as pool:
        # 2. Run DEV, HELDOUT, AND HELDOUT2 (renamed from sealed, V1c) with exact frozen prereg thresholds
        for split_name, offset in (("dev", 0), ("heldout", 1000), ("heldout2", 2000)):
            t_s = time.perf_counter()
            records = _run_rag_parallel(
                pool,
                template_split=split_name,  # type: ignore[arg-type]
                n_seeds=args.seeds,
                seed_offset=offset,
                n_queries=args.queries_per_seed,
                max_steps=args.max_steps,
                token_budget=args.budget,
                methods=METHODS,
                thresholds=frozen_th,
            )
            dt_s = time.perf_counter() - t_s
            gz_path = args.results_dir / f"runs_{split_name}.jsonl.gz"
            gz_bytes, sha_gz, sha_jsonl = _write_gz_records(gz_path, records)
            split_records[split_name] = records
            split_summaries[split_name] = summarize_benchmark(records)
            archive_meta[split_name] = {
                "archive_file": gz_path.name,
                "archive_bytes": gz_bytes,
                "sha256_gz": sha_gz,
                "sha256_jsonl": sha_jsonl,
                "episodes": len(records),
                "seed_offset": offset,
                "elapsed_s": round(dt_s, 2),
            }

        # 3. Trajectory-matched EU-vs-H ablation on BOTH heldout and heldout2 (Q2, S4, V4)
        eu_vs_h = compute_eu_vs_h_ablation(split_records["dev"], split_records["heldout"])
        eu_vs_h_heldout2 = compute_eu_vs_h_ablation(split_records["dev"], split_records["heldout2"])

        # 4. Matched-budget sweep on HELDOUT (B in {180, 260, 350, 1200}) (Q2 & S6b)
        for b_tok in BUDGET_SWEEP_TOKENS:
            if b_tok == args.budget:
                b_sum = split_summaries["heldout"]
            else:
                b_recs = _run_rag_parallel(
                    pool,
                    template_split="heldout",
                    n_seeds=args.seeds,
                    seed_offset=1000,
                    n_queries=args.queries_per_seed,
                    max_steps=args.max_steps,
                    token_budget=b_tok,
                    methods=METHODS,
                    thresholds=frozen_th,
                )
                b_sum = summarize_benchmark(b_recs)
            budget_sweep[str(b_tok)] = {
                m: {
                    "calibrated_acc_mean": b_sum["overall_by_method"][m]["calibrated_acc"]["mean"],
                    "calibrated_acc_iqm": b_sum["overall_by_method"][m]["calibrated_acc"]["iqm"],
                    "mean_tokens": b_sum["overall_by_method"][m]["total_tokens_read"]["mean"],
                    "distractor_rate": b_sum["overall_by_method"][m]["distractor_rate"]["mean"],
                    "n_wrong_answered": b_sum["overall_by_method"][m]["n_wrong_answered"],
                    "n_wrong_answerable": b_sum["overall_by_method"][m]["n_wrong_answerable"],
                    "aurc_eu": b_sum["overall_by_method"][m]["aurc_eu"],
                    "aurc_h": b_sum["overall_by_method"][m]["aurc_h"],
                }
                for m in METHODS
            }

        # 5. Active Corpus Explorer & Sheaf Auditor on DEV, HELDOUT, and SEALED
        t1 = time.perf_counter()
        auditor_dev = run_auditor_benchmark(
            pool,
            n_seeds=args.seeds,
            budget_fraction=args.auditor_budget_fraction,
            template_split="dev",
            seed_offset=0,
        )
        auditor_held = run_auditor_benchmark(
            pool,
            n_seeds=args.seeds,
            budget_fraction=args.auditor_budget_fraction,
            template_split="heldout",
            seed_offset=1000,
        )
        auditor_heldout2 = run_auditor_benchmark(
            pool,
            n_seeds=args.seeds,
            budget_fraction=args.auditor_budget_fraction,
            template_split="heldout2",
            seed_offset=2000,
        )
        auditor_elapsed = round(time.perf_counter() - t1, 2)

    finished_utc = datetime.datetime.now(datetime.UTC).isoformat()
    total_elapsed = round(time.perf_counter() - t0, 2)
    total_episodes = sum(v["episodes"] for v in archive_meta.values())

    # Round-9 C2: Build and write results/heldout_run.log directly from this run, then hash it in manifest.json!
    log_lines: list[str] = [
        f"=== V0.14.0 BENCHMARK COMPLETE in {total_elapsed:.1f}s ({started_utc} -> {finished_utc}) ===",
        f"  Git SHA: {git_meta['git_sha']} (dirty={git_meta['git_dirty']}) | Prereg SHA-256: {frozen_th.prereg_sha256}",
        f"  Total primary RAG episodes: {total_episodes} (dev + heldout + heldout2, + 3 matched-budget sweeps)",
    ]
    for sp_name in ("dev", "heldout", "heldout2"):
        log_lines.append(f"\n================ {sp_name.upper()} SPLIT (B={args.budget}, 5-Regime Macro) ================")
        ov = split_summaries[sp_name]["overall_by_method"]
        for m in METHODS:
            c = ov[m]
            sel_s = "  None" if c["selective_error_auroc"] is None else f"{c['selective_error_auroc']:6.3f}"
            log_lines.append(
                f"  {m:28s} | cal={100*c['calibrated_acc']['mean']:5.1f}% "
                f"| wrongAll={c['n_wrong_answered']:3d} (ans={c['n_wrong_answerable']:3d}) "
                f"| tok={c['total_tokens_read']['mean']:5.1f} "
                f"| aurc_eu={c['aurc_eu']:.3f} "
                f"| selAUROC={sel_s}"
            )

    log_lines.append("\n================ HELDOUT MATCHED-BUDGET SWEEP (Calibrated Acc % / Mean Tokens) ================")
    hdr = f"  {'method':28s}" + "".join(f"{'B=' + str(b):>15s}" for b in BUDGET_SWEEP_TOKENS)
    log_lines.append(hdr)
    for m in METHODS:
        row = f"  {m:28s}"
        for b in BUDGET_SWEEP_TOKENS:
            cell = budget_sweep[str(b)][m]
            row += f"{100*cell['calibrated_acc_mean']:7.1f}%/{cell['mean_tokens']:<5.0f} "
        log_lines.append(row)

    for ab_label, ab_dict in (("HELDOUT", eu_vs_h), ("HELDOUT2", eu_vs_h_heldout2)):
        log_lines.append(f"\n================ TRAJECTORY-MATCHED EU vs TOTAL ENTROPY H ABLATION ({ab_label}) ================")
        for m, ab in ab_dict.items():
            log_lines.append(
                f"  {m:28s} | H={100*ab['heldout_acc_h']:5.1f}% | EU={100*ab['heldout_acc_eu']:5.1f}% "
                f"| EU-H={100*ab['heldout_diff_eu_minus_h']:+5.2f} pp [{100*ab['diff_ci_low']:+.2f},{100*ab['diff_ci_high']:+.2f}] "
                f"| withinAURC EU={ab['within_aurc_eu']:.3f} H={ab['within_aurc_h']:.3f} "
                f"| H_overabst={ab['eu_right_h_over_abstains']:2d} H_wrong={ab['eu_right_h_answers_wrong']:2d} H_right={ab['h_right_eu_wrong']:2d}"
            )

    log_text = "\n".join(log_lines) + "\n"
    log_path = args.results_dir / "heldout_run.log"
    log_path.write_text(log_text, encoding="utf-8")
    log_sha256 = hashlib.sha256(log_path.read_bytes()).hexdigest()

    manifest = {
        "protocol_version": "v0.14.0",
        "started_utc": started_utc,
        "finished_utc": finished_utc,
        "git": git_meta,
        "preregistration_file": args.prereg_path.name,
        "preregistration_sha256": frozen_th.prereg_sha256,
        "heldout_run_log": "results/heldout_run.log",
        "heldout_run_log_sha256": log_sha256,
        "external_sealed_family_sha256": "a4617ed68d82d9cc3ef0cd9ac8f1300145fd728d260bd8704e5db6116d90c4f4",
        "external_sealed_r5_sha256": "e2cbc3ff0d31939b546b4a3186f2f011bb839fa067e1b74ba60e72ad913aa7b0",
        "external_sealed_r6_sha256": "9d2855a3475d85e4cc2466e53cd8977e7b16a219c27ff0306a5564be870e3fe5",
        "external_sealed_r7_sha256": "bcc01e30d4aed7db68f40b3e1f76867d01fbba837ed67a6799365c95815c9e11",
        "external_sealed_r8_sha256": "0b55d8c116753d5feb99d34ed97a14ea211398d54388c95fa2e6b033b8780d6d",
        "external_sealed_r9_sha256": "2054fcb67af6c80b55b613f558a0faef39748f3c756f4a169f223a5e193aba6c",
        "external_sealed_r10_sha256": "978ee94f2bdfff9185685a683e7eada9f3bb6a6c97f8cabd5acebf49a56a6a3c",
        "seeds_per_split": args.seeds,
        "queries_per_seed": args.queries_per_seed,
        "methods": list(METHODS),
        "regimes": list(REGIMES),
        "total_episodes": total_episodes,
        "max_steps": args.max_steps,
        "token_budget": args.budget,
        "budget_sweep_tokens": list(BUDGET_SWEEP_TOKENS),
        "elapsed_s": total_elapsed,
        "splits": archive_meta,
    }
    summary = {
        "manifest": manifest,
        "dev": split_summaries["dev"],
        "heldout": split_summaries["heldout"],
        "heldout2": split_summaries["heldout2"],
        "eu_vs_h_ablation": eu_vs_h,
        "eu_vs_h_ablation_heldout2": eu_vs_h_heldout2,
        "budget_sweep_heldout": budget_sweep,
        "by_regime_method": split_summaries["heldout"]["by_regime_method"],
        "overall_by_method": split_summaries["heldout"]["overall_by_method"],
        "contrasts_overall": split_summaries["heldout"]["contrasts_overall"],
        "contrasts_by_regime": split_summaries["heldout"]["contrasts_by_regime"],
        "ablation_contrasts_overall": split_summaries["heldout"].get("ablation_contrasts_overall", {}),
    }
    (args.results_dir / "aggregated_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (args.results_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (args.results_dir / "budget_sweep.json").write_text(
        json.dumps({"manifest": manifest, "budgets": budget_sweep}, indent=2), encoding="utf-8"
    )

    auditor_out = {
        "git": git_meta,
        "preregistration_sha256": frozen_th.prereg_sha256,
        "budget_fraction": args.auditor_budget_fraction,
        "n_seeds": args.seeds,
        "elapsed_s": auditor_elapsed,
        "dev": auditor_dev,
        "heldout": auditor_held,
        "heldout2": auditor_heldout2,
        "regimes": auditor_held["regimes"],
    }
    (args.results_dir / "auditor_benchmark.json").write_text(json.dumps(auditor_out, indent=2), encoding="utf-8")

    print("\n" + log_text, end="")


if __name__ == "__main__":
    main()
