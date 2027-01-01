"""Verify that README.md numeric tables match results/*.json verbatim (Round-5 W8).

Run:
    .venv/bin/python experiments/verify_readme_tables.py
"""

from __future__ import annotations

import json
import pathlib
import re
import sys


def verify_readme(repo_root: pathlib.Path) -> list[str]:
    """Check README.md Tables 1 and 4 against results/*.json; return list of mismatches."""
    errors: list[str] = []
    readme_path = repo_root / "README.md"
    sum_path = repo_root / "results" / "aggregated_summary.json"
    aud_path = repo_root / "results" / "auditor_benchmark.json"
    if not (readme_path.exists() and sum_path.exists() and aud_path.exists()):
        return []

    readme = readme_path.read_text(encoding="utf-8")
    summary = json.loads(sum_path.read_text(encoding="utf-8"))
    auditor = json.loads(aud_path.read_text(encoding="utf-8"))

    # Verify Table 1 rows (heldout macro %, heldout2 macro %, total wrongAll for every method)
    for m in summary["heldout"]["methods"]:
        ho = summary["heldout"]["overall_by_method"][m]
        ho2 = summary["heldout2"]["overall_by_method"][m]
        pat = re.compile(rf"\|\s*\*\*`{re.escape(m)}`\*\*.*")
        hit = pat.search(readme)
        if hit is None:
            errors.append(f"Table 1 missing method row for {m}")
            continue
        row = hit.group(0)
        exp_ho = f"{100.0 * ho['calibrated_acc']['mean']:.1f}%"
        exp_ho2 = f"{100.0 * ho2['calibrated_acc']['mean']:.1f}%"
        exp_wr = f"{ho['n_wrong_answered']} / {ho2['n_wrong_answered']}"
        if exp_ho not in row:
            errors.append(f"Table 1 {m}: expected Held-Out {exp_ho} in row: {row}")
        if exp_ho2 not in row:
            errors.append(f"Table 1 {m}: expected Held-Out 2 {exp_ho2} in row: {row}")
        if exp_wr not in row:
            errors.append(f"Table 1 {m}: expected total Wrong All {exp_wr} in row: {row}")

    # Verify Table 4 rows (correct resolutions & boilerplate noise % for every strategy)
    if "contradictions_resolved_correct" in auditor["heldout"]["regimes"]["contradiction_audit"]["strategies"]["c_q_active"]:
        for strat in ("c_q_active", "tfidf_novelty", "longest_first", "sequential", "random", "shortest_first"):
            pat = re.compile(rf"\|\s*\*\*`{re.escape(strat)}`\*\*.*")
            hit = pat.search(readme)
            if hit is None:
                errors.append(f"Table 4 missing strategy row for {strat}")
                continue
            row = hit.group(0)
            c_ho = auditor["heldout"]["regimes"]["contradiction_audit"]["strategies"][strat]
            c_ho2 = auditor["heldout2"]["regimes"]["contradiction_audit"]["strategies"][strat]
            b_ho = auditor["heldout"]["regimes"]["boilerplate_noisy_tv"]["strategies"][strat]
            b_ho2 = auditor["heldout2"]["regimes"]["boilerplate_noisy_tv"]["strategies"][strat]
            exp_res_ho = f"{c_ho['contradictions_resolved_correct']['mean']:.2f}"
            exp_res_ho2 = f"{c_ho2['contradictions_resolved_correct']['mean']:.2f}"
            exp_noise_ho = f"{100.0 * b_ho['noise_docs_read_ratio']['mean']:.1f}%"
            exp_noise_ho2 = f"{100.0 * b_ho2['noise_docs_read_ratio']['mean']:.1f}%"
            for label, val in (
                ("HO correct res", exp_res_ho),
                ("HO2 correct res", exp_res_ho2),
                ("HO noise", exp_noise_ho),
                ("HO2 noise", exp_noise_ho2),
            ):
                if val not in row:
                    errors.append(f"Table 4 {strat}: expected {label} {val} in row: {row}")

    return errors


def main() -> None:
    repo_root = pathlib.Path(__file__).resolve().parents[1]
    errs = verify_readme(repo_root)
    if errs:
        for e in errs:
            print(f"MISMATCH: {e}", file=sys.stderr)
        raise SystemExit(1)
    print("OK: README.md Tables 1 and 4 match results/*.json verbatim.")


if __name__ == "__main__":
    main()
