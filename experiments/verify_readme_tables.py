"""Strict full-table verifier ensuring README.md Tables 1-4 match results/*.json verbatim (Round-6 Z12).

Fails loudly if any required results JSON is missing OR if any numeric cell across
Table 1 (budget sweep + HO/HO2/Dev + wrongAll + AURC), Table 2 (EU vs H + CIs + counts),
Table 3 (all perturbation probes x 4 policies x 2 splits), or Table 4 (auditor resolutions,
Holm p-values, unique claims, boilerplate noise %, noise Holm p-values) disagrees with JSON.

Run:
    .venv/bin/python experiments/verify_readme_tables.py
"""

from __future__ import annotations

import json
import pathlib
import re
import sys
from typing import Any


def _strip_md(text: str) -> str:
    return text.replace("*", "").replace("`", "")


def _section(md: str, start_marker: str, end_marker: str) -> str:
    if start_marker not in md:
        return ""
    sub = md[md.index(start_marker) :]
    if end_marker in sub:
        sub = sub[: sub.index(end_marker)]
    return sub


def _find_row(section: str, key: str) -> str | None:
    pat = re.compile(rf"^\|\s*\*\*`{re.escape(key)}`\*\*.*$", re.MULTILINE)
    m = pat.search(section)
    return m.group(0) if m is not None else None


def _fmt_p(p: float) -> tuple[str, ...]:
    """Return acceptable formatted strings matching a p-value in README tables."""
    cands = [f"{p:.4f}", f"{p:.3g}", f"{p:.2e}", f"{p:.3f}"]
    # Also accept compact scientific notation like 6.43e-6 (without leading zero in exponent)
    sci = f"{p:.2e}".replace("e-0", "e-").replace("e+0", "e+")
    cands.append(sci)
    if p < 1e-4:
        cands.append("< 0.0001")
    return tuple(dict.fromkeys(cands))


def verify_readme(repo_root: pathlib.Path) -> list[str]:
    """Verify every numeric cell of README.md Tables 1, 2, 3, and 4 against results/*.json."""
    errors: list[str] = []
    readme_path = repo_root / "README.md"
    sum_path = repo_root / "results" / "aggregated_summary.json"
    sweep_path = repo_root / "results" / "budget_sweep.json"
    probe_path = repo_root / "results" / "perturbation_probes.json"
    aud_path = repo_root / "results" / "auditor_benchmark.json"

    for label, p in (
        ("README.md", readme_path),
        ("results/aggregated_summary.json", sum_path),
        ("results/budget_sweep.json", sweep_path),
        ("results/perturbation_probes.json", probe_path),
        ("results/auditor_benchmark.json", aud_path),
    ):
        if not p.exists():
            errors.append(f"MISSING required file: {label}")
    if errors:
        return errors

    readme = readme_path.read_text(encoding="utf-8")
    summary: dict[str, Any] = json.loads(sum_path.read_text(encoding="utf-8"))
    sweep: dict[str, Any] = json.loads(sweep_path.read_text(encoding="utf-8"))
    probes: dict[str, Any] = json.loads(probe_path.read_text(encoding="utf-8"))
    auditor: dict[str, Any] = json.loads(aud_path.read_text(encoding="utf-8"))

    # =========================================================================
    # Table 1: Budget sweep (180, 260, 350, 1200 HO), HO2, Dev, Wrong All, AURC
    # =========================================================================
    t1 = _section(readme, "### Table 1", "### Table 1b")
    if not t1:
        errors.append("Table 1 section missing from README.md")
    else:
        for m in summary["heldout"]["methods"]:
            raw_row = _find_row(t1, m)
            if raw_row is None:
                errors.append(f"Table 1 missing method row for {m}")
                continue
            row = _strip_md(raw_row)
            ho = summary["heldout"]["overall_by_method"][m]
            ho2 = summary["heldout2"]["overall_by_method"][m]
            dev = summary["dev"]["overall_by_method"][m]

            # Check budget sweep columns B=180, 260, 350
            for b_key in ("180", "260", "350"):
                b_cell = sweep["budgets"][b_key][m]
                exp_b = f"{100.0 * b_cell['calibrated_acc_mean']:.1f}% / {round(b_cell['mean_tokens'])}"
                if exp_b not in row:
                    errors.append(f"Table 1 {m} B={b_key}: expected {exp_b!r} in row: {row}")

            # Check B=1200 HO, HO2, Dev, Wrong All, AURC
            exp_checks = [
                ("HO B=1200", f"{100.0 * ho['calibrated_acc']['mean']:.1f}% / {round(ho['total_tokens_read']['mean'])}"),
                ("HO2", f"{100.0 * ho2['calibrated_acc']['mean']:.1f}% / {round(ho2['total_tokens_read']['mean'])}"),
                ("Dev", f"{100.0 * dev['calibrated_acc']['mean']:.1f}%"),
                ("Wrong All", f"{ho['n_wrong_answered']} / {ho2['n_wrong_answered']}"),
                ("AURC", f"{ho['aurc_eu']:.3f} / {ho2['aurc_eu']:.3f}"),
            ]
            for label, exp in exp_checks:
                if exp not in row:
                    errors.append(f"Table 1 {m} {label}: expected {exp!r} in row: {row}")

    # =========================================================================
    # Table 2: Trajectory-Matched EU vs H Ablation (H, EU, diff, CIs, counts)
    # =========================================================================
    t2 = _section(readme, "### Table 2", "### Table 3")
    if not t2:
        errors.append("Table 2 section missing from README.md")
    else:
        ab_ho = summary["eu_vs_h_ablation"]
        for m in (
            "fisher_rao_retrieval_rag",
            "committee_plus_sheaf",
            "entropy_only_rag",
            "logtoku_dirichlet_rag",
            "c_q_hybrid_curiosity",
        ):
            raw_row = _find_row(t2, m)
            if raw_row is None:
                errors.append(f"Table 2 missing method row for {m}")
                continue
            row = _strip_md(raw_row)
            x = ab_ho[m]
            exp_checks = [
                ("H acc", f"{100.0 * x['heldout_acc_h']:.1f}%"),
                ("EU acc", f"{100.0 * x['heldout_acc_eu']:.1f}%"),
                ("diff", f"{100.0 * x['heldout_diff_eu_minus_h']:+.2f} pp"),
                ("seed CI", f"[{100.0 * x['diff_ci_low']:+.2f}, {100.0 * x['diff_ci_high']:+.2f}]"),
                ("2-way CI", f"[{100.0 * x['diff_ci_low_two_way']:+.2f}, {100.0 * x['diff_ci_high_two_way']:+.2f}]"),
                (
                    "counts",
                    f"{x['eu_right_h_answers_wrong']} / {x['eu_right_h_over_abstains']} / {x['h_right_eu_wrong']}",
                ),
            ]
            for label, exp in exp_checks:
                if exp not in row:
                    errors.append(f"Table 2 {m} {label}: expected {exp!r} in row: {row}")

    # =========================================================================
    # Table 3: All Perturbation Probes x 4 Policies x 2 Splits (disjoint counts)
    # =========================================================================
    t3 = _section(readme, "### Table 3", "### Table 4")
    if not t3:
        errors.append("Table 3 section missing from README.md")
    else:
        probe_methods = (
            "fisher_rao_retrieval_rag",
            "committee_plus_sheaf",
            "logtoku_dirichlet_rag",
            "entropy_only_rag",
        )
        for mode in probes["splits"]["heldout"]:
            raw_row = _find_row(t3, mode)
            if raw_row is None:
                errors.append(f"Table 3 missing probe row for {mode}")
                continue
            row = _strip_md(raw_row)
            for m in probe_methods:
                ho_d = probes["splits"]["heldout"][mode][m]
                ho2_d = probes["splits"]["heldout2"][mode][m]
                c1 = ho_d.get("macro") or next(iter(ho_d.values()))
                c2 = ho2_d.get("macro") or next(iter(ho2_d.values()))
                for sp, c in (("HO", c1), ("HO2", c2)):
                    exp_acc = f"{100.0 * c['calibrated_acc']:.1f}%"
                    exp_cnt = f"({c['n_correct']}/{c['n_abstained']}/{c['n_wrong']})"
                    if exp_acc not in row or exp_cnt not in row:
                        errors.append(
                            f"Table 3 {mode} {m} {sp}: expected {exp_acc} {exp_cnt} in row: {row}"
                        )

    # =========================================================================
    # Table 4: Active Corpus Explorer (correct/wrong res, Holm p, claims, noise, noise p)
    # =========================================================================
    t4 = _section(readme, "### Table 4", "## CLI & MCP")
    if not t4:
        errors.append("Table 4 section missing from README.md")
    else:
        p_ho_c = {
            c["baseline"]: c["p_holm"]
            for c in auditor["heldout"]["regimes"]["contradiction_audit"]["paired_wilcoxon_vs_c_q_active"]
        }
        p_ho2_c = {
            c["baseline"]: c["p_holm"]
            for c in auditor["heldout2"]["regimes"]["contradiction_audit"]["paired_wilcoxon_vs_c_q_active"]
        }
        p_ho_b = {
            c["baseline"]: c["noise_p_holm"]
            for c in auditor["heldout"]["regimes"]["boilerplate_noisy_tv"]["paired_wilcoxon_vs_c_q_active"]
        }
        p_ho2_b = {
            c["baseline"]: c["noise_p_holm"]
            for c in auditor["heldout2"]["regimes"]["boilerplate_noisy_tv"]["paired_wilcoxon_vs_c_q_active"]
        }
        for strat in ("c_q_active", "tfidf_novelty", "longest_first", "sequential", "random", "shortest_first"):
            raw_row = _find_row(t4, strat)
            if raw_row is None:
                errors.append(f"Table 4 missing strategy row for {strat}")
                continue
            row = _strip_md(raw_row)
            c_ho = auditor["heldout"]["regimes"]["contradiction_audit"]["strategies"][strat]
            c_ho2 = auditor["heldout2"]["regimes"]["contradiction_audit"]["strategies"][strat]
            b_ho = auditor["heldout"]["regimes"]["boilerplate_noisy_tv"]["strategies"][strat]
            b_ho2 = auditor["heldout2"]["regimes"]["boilerplate_noisy_tv"]["strategies"][strat]
            exp_checks = [
                ("HO res", f"{c_ho['contradictions_resolved_correct']['mean']:.2f} / {c_ho['contradictions_resolved_wrong']['mean']:.2f}"),
                ("HO2 res", f"{c_ho2['contradictions_resolved_correct']['mean']:.2f} / {c_ho2['contradictions_resolved_wrong']['mean']:.2f}"),
                ("Unique claims", f"{b_ho['unique_claims']['mean']:.2f} / {b_ho2['unique_claims']['mean']:.2f}"),
                ("Noise %", f"{100.0 * b_ho['noise_docs_read_ratio']['mean']:.1f}% / {100.0 * b_ho2['noise_docs_read_ratio']['mean']:.1f}%"),
            ]
            for label, exp in exp_checks:
                if exp not in row:
                    errors.append(f"Table 4 {strat} {label}: expected {exp!r} in row: {row}")
            if strat != "c_q_active":
                for label, pval in (
                    ("HO res p", p_ho_c[strat]),
                    ("HO2 res p", p_ho2_c[strat]),
                    ("HO noise p", p_ho_b[strat]),
                    ("HO2 noise p", p_ho2_b[strat]),
                ):
                    if not any(tok in row for tok in _fmt_p(pval)):
                        errors.append(
                            f"Table 4 {strat} {label}: expected one of {_fmt_p(pval)} in row: {row}"
                        )

    return errors


def main() -> None:
    repo_root = pathlib.Path(__file__).resolve().parents[1]
    errs = verify_readme(repo_root)
    if errs:
        for e in errs:
            print(f"MISMATCH: {e}", file=sys.stderr)
        raise SystemExit(1)
    print("OK: README.md Tables 1, 2, 3, and 4 match results/*.json verbatim.")


if __name__ == "__main__":
    main()
