"""Command-line interface for Epistemic Curiosity NLP (`ecnlp`)."""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
from dataclasses import asdict

from epistemic_curiosity_nlp import __version__


def _cmd_verify(_args: argparse.Namespace) -> int:
    from epistemic_curiosity_nlp.symbolic_verify import run_all_symbolic_checks

    results = run_all_symbolic_checks()
    all_ok = True
    for r in results:
        status = "PASS" if r.passed else "FAIL"
        all_ok = all_ok and r.passed
        print(f"[{status}] {r.name} ({r.mechanism_id}): {r.summary}")
    return 0 if all_ok else 1


def _cmd_audit(args: argparse.Namespace) -> int:
    from epistemic_curiosity_nlp.auditor import ActiveCorpusExplorer, load_documents_from_paths

    try:
        docs = load_documents_from_paths(args.paths, chunk_words=args.chunk_words)
    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    if not docs:
        print("Error: no readable documents found in supplied paths.", file=sys.stderr)
        return 1
    if args.budget <= 0:
        print("Error: --budget must be a positive integer.", file=sys.stderr)
        return 2
    explorer = ActiveCorpusExplorer(docs, seed=args.seed)
    report = explorer.explore(token_budget=args.budget, strategy=args.strategy)
    if args.json:
        if report["docs_read"] == 0:
            report["error"] = "Token budget was too small to read any document; audit is incomplete."
        print(json.dumps(report, indent=2))
        if report["docs_read"] == 0:
            return 2
    else:
        print(f"=== Active Corpus Audit ({report['strategy']}) ===")
        print(f"  Total corpus chunks:      {len(docs)}")
        print(f"  Chunks actively read:     {report['docs_read']} ({report['tokens_spent']} tokens)")
        print(f"  Unique claims extracted:  {report['unique_claims']}")
        print(f"  Unique entities covered:  {report['unique_entities']}")
        print(f"  Sheaf H^1 contradictions: {report['contradictions_found']} (resolved: {report['contradictions_resolved']})")
        print(f"  Coboundary energy:        {report['coboundary_energy']:.4f}")
        if report["docs_read"] == 0:
            print(
                "  Warning: token budget was too small to read any document; 0 contradictions is NOT a clean audit.",
                file=sys.stderr,
            )
            return 2
        if report["unique_claims"] == 0:
            print(
                "  Note: 0 structured claims were extracted from the read chunks.",
                file=sys.stderr,
            )
        witnesses = report.get("contradiction_witnesses", [])
        if witnesses:
            print("\n  Detected Contradiction Witnesses:")
            for w in witnesses[:10]:
                res = f"resolved by {w['resolution_doc_id']}" if w["resolved"] else "UNRESOLVED"
                print(f"    - ({w['entity']}, {w['predicate']}): values={w['values']} docs={w['doc_ids']} [{res}]")
    return 0


def _cmd_query(args: argparse.Namespace) -> int:
    from epistemic_curiosity_nlp.auditor import load_documents_from_paths
    from epistemic_curiosity_nlp.benchmark import METHODS
    from epistemic_curiosity_nlp.rag_agent import run_rag_episode
    from epistemic_curiosity_nlp.types import QueryTask

    if args.method not in METHODS:
        print(f"Error: unknown method {args.method!r}. Expected one of: {', '.join(METHODS)}", file=sys.stderr)
        return 1
    try:
        docs = load_documents_from_paths(args.corpus, chunk_words=args.chunk_words)
    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    if not docs:
        print("Error: no readable documents found in --corpus.", file=sys.stderr)
        return 1
    task = QueryTask(
        query_id="cli_query",
        question=args.question,
        regime="clean_multihop",
        query_type="inference",
        required_doc_ids=(),
        gold_answer=None,
    )
    res = run_rag_episode(
        method=args.method,
        docs=docs,
        query=task,
        seed=args.seed,
        max_steps=args.max_steps,
        token_budget=args.budget,
    )
    if args.json:
        print(json.dumps(asdict(res), indent=2))
    else:
        print(f"=== Curiosity-Driven RAG ({args.method}) ===")
        print(f"  Question:        {args.question}")
        if res.abstained and res.total_tokens_read == 0:
            ans_str = "[ABSTAINED — 0 tokens read (budget too small for any document)]"
        elif res.abstained:
            ans_str = "[ABSTAINED — high epistemic uncertainty]"
        else:
            ans_str = str(res.predicted_answer)
        print(f"  Answer:          {ans_str}")
        print(f"  Search steps:    {res.num_search_steps} ({res.total_tokens_read} tokens read)")
        print(f"  Final EU / AU:   epistemic={res.final_epistemic:.4f} nats | aleatoric={res.final_aleatoric:.4f} nats")
        print(f"  Mean d_FR shift: {res.mean_belief_shift_fr:.4f} rad")
    return 0


def _cmd_benchmark(args: argparse.Namespace) -> int:
    from epistemic_curiosity_nlp.analysis import summarize_benchmark
    from epistemic_curiosity_nlp.benchmark import METHODS, REGIMES
    from epistemic_curiosity_nlp.rag_agent import run_benchmark_suite

    regimes = tuple(args.regimes.split(",")) if args.regimes else REGIMES
    methods = tuple(args.methods.split(",")) if args.methods else METHODS
    episodes = run_benchmark_suite(
        regimes=regimes,  # type: ignore[arg-type]
        methods=methods,
        n_seeds=args.seeds,
        n_queries_per_seed=args.queries_per_seed,
        max_steps=args.max_steps,
        token_budget=args.budget,
    )
    records = [asdict(ep) for ep in episodes]
    summary = summarize_benchmark(records)
    if args.out:
        out_path = pathlib.Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(f"Wrote aggregated benchmark summary ({len(records)} episodes) to {out_path}")
    else:
        print(json.dumps(summary, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="ecnlp",
        description="Epistemic Curiosity NLP — active document exploration, sheaf contradiction auditing, & adversarial RAG.",
    )
    parser.add_argument("--version", action="version", version=f"ecnlp {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_ver = sub.add_parser("verify", help="Run all 5 SymPy mathematical verification checks.")
    p_ver.set_defaults(func=_cmd_verify)

    p_aud = sub.add_parser("audit", help="Actively read and audit documents for sheaf H^1 contradictions.")
    p_aud.add_argument("paths", nargs="+", help="Files or directories to audit (.md, .txt, .json, .jsonl, .pdf).")
    p_aud.add_argument("--budget", type=int, default=2000, help="Reading token budget (default: 2000).")
    p_aud.add_argument(
        "--strategy",
        choices=["c_q_active", "sequential", "random", "longest_first", "shortest_first", "tfidf_novelty"],
        default="c_q_active",
    )
    p_aud.add_argument("--chunk-words", type=int, default=180)
    p_aud.add_argument("--seed", type=int, default=42)
    p_aud.add_argument("--json", action="store_true")
    p_aud.set_defaults(func=_cmd_audit)

    p_q = sub.add_parser("query", help="Run curiosity-driven multi-hop RAG over local documents.")
    p_q.add_argument("question", help="Natural-language query.")
    p_q.add_argument("--corpus", nargs="+", required=True, help="Files or directories forming the corpus.")
    p_q.add_argument("--method", default="fisher_rao_retrieval_rag")
    p_q.add_argument("--max-steps", type=int, default=5)
    p_q.add_argument("--budget", type=int, default=1200)
    p_q.add_argument("--chunk-words", type=int, default=180)
    p_q.add_argument("--seed", type=int, default=42)
    p_q.add_argument("--json", action="store_true")
    p_q.set_defaults(func=_cmd_query)

    p_b = sub.add_parser("benchmark", help="Run the 5-regime adversarial NLP curiosity benchmark.")
    p_b.add_argument("--seeds", type=int, default=10)
    p_b.add_argument("--queries-per-seed", type=int, default=4)
    p_b.add_argument("--max-steps", type=int, default=5)
    p_b.add_argument("--budget", type=int, default=1200)
    p_b.add_argument("--regimes", type=str, default="")
    p_b.add_argument("--methods", type=str, default="")
    p_b.add_argument("--out", type=str, default="")
    p_b.set_defaults(func=_cmd_benchmark)

    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
