"""Deterministic README table generator & exact-equality verifier (Round-7 A6).

Generates ALL FIVE benchmark tables (Tables 1, 1b, 2, 3, and 4) directly from
``results/*.json`` between explicit HTML markers ``<!-- AUTO:TABLE_*:START -->``
and ``<!-- AUTO:TABLE_*:END -->``.

In verification mode (default), regenerates every table in memory and asserts
EXACT character-for-character equality against README.md — catching 100% of
single-digit falsifications, column swaps, added/removed rows, and missing JSON files.

Usage:
    .venv/bin/python experiments/verify_readme_tables.py --write   # inject generated tables
    .venv/bin/python experiments/verify_readme_tables.py           # strict exact verification
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
from typing import Any

REQUIRED_JSON_FILES: tuple[str, ...] = (
    "results/aggregated_summary.json",
    "results/budget_sweep.json",
    "results/perturbation_probes.json",
    "results/auditor_benchmark.json",
    "results/manifest.json",
    "results/symbolic_verification.json",
)

TABLE_LABELS: dict[str, str] = {
    "r3_cues_c": "published R3 probe **unchanged**, `contradiction`",
    "res_noref": "0% resolver back-refs, `contradiction`",
    "contra_ref": "conflicting doc cites rival, `contradiction`",
    "echo_ref": "copy-echo cites rival, `contradiction`",
    "old_superseded": "passive `\"This reading was later superseded\"`, `contradiction`",
    "old_retracted": "passive `\"This reading was later retracted\"`, `contradiction`",
    "res_passive_prior": "`\"The earlier figures have been superseded\"` on resolver",
    "echo_superseded": "`\"That figure has since been superseded\"` on echo",
    "shared_template": "all docs share identical sheet prose (strips echo/ref cues)",
    "res_prelim": "`\"This supersedes the preliminary...\"`",
    "neg_scope": "unrelated negated clause on true links, `clean`",
    "fc_flip": "swap false/true link dates, `lexical_decoy`",
    "tt_flip": "*control: swap dates of 2 true link docs, `lexical_decoy`*",
    "true_legacy": "`\"Crews also retired legacy cabling...\"`, `clean`",
    "val_multiquant": "`\"At 50% load, ...\"`, 5-regime macro, $n=600$",
}

METHOD_TAGS: dict[str, str] = {
    "committee_plus_sheaf": " *(Abl.)*",
    "c_q_no_cost": " *(Abl.)*",
    "shortest_first_rag": " *(Ctrl)*",
}


def _fmt_p(p: float) -> str:
    if p < 1e-3:
        return f"`{p:.2e}`".replace("e-0", "e-")
    return f"`{p:.4f}`"


def render_all_tables(repo_root: pathlib.Path) -> dict[str, str]:
    """Deterministically render Tables 1, 1b, 2, 3, and 4 strictly from results/*.json."""
    summary: dict[str, Any] = json.loads((repo_root / "results/aggregated_summary.json").read_text(encoding="utf-8"))
    sweep: dict[str, Any] = json.loads((repo_root / "results/budget_sweep.json").read_text(encoding="utf-8"))
    probes: dict[str, Any] = json.loads((repo_root / "results/perturbation_probes.json").read_text(encoding="utf-8"))
    auditor: dict[str, Any] = json.loads((repo_root / "results/auditor_benchmark.json").read_text(encoding="utf-8"))

    # =========================================================================
    # Table 1: Matched-budget sweep + HO + HO2 + Dev + Wrong All + AURC
    # =========================================================================
    methods_sorted = sorted(
        summary["heldout"]["methods"],
        key=lambda m: (
            -summary["heldout"]["overall_by_method"][m]["calibrated_acc"]["mean"],
            -summary["heldout2"]["overall_by_method"][m]["calibrated_acc"]["mean"],
            m,
        ),
    )
    t1_lines = [
        "| Policy | $B = 180$ tok | $B = 260$ tok | $B = 350$ tok | $B = 1200$ (Held-Out) | **Held-Out 2 (Family C)** | Dev ($B=1200$) | Wrong All (HO / HO2) | Net $C-W$ (HO / HO2) | AURC (HO / HO2) ↓ |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for m in methods_sorted:
        ho = summary["heldout"]["overall_by_method"][m]
        ho2 = summary["heldout2"]["overall_by_method"][m]
        dv = summary["dev"]["overall_by_method"][m]
        b180 = sweep["budgets"]["180"][m]
        b260 = sweep["budgets"]["260"][m]
        b350 = sweep["budgets"]["350"][m]
        tag = METHOD_TAGS.get(m, "")
        ok_ho = round(ho["calibrated_acc"]["mean"] * 600)
        ok_ho2 = round(ho2["calibrated_acc"]["mean"] * 600)
        net_ho = ok_ho - int(ho["n_wrong_answered"])
        net_ho2 = ok_ho2 - int(ho2["n_wrong_answered"])
        t1_lines.append(
            f"| **`{m}`**{tag}"
            f" | {100.0 * b180['calibrated_acc_mean']:.1f}% / {round(b180['mean_tokens'])}"
            f" | {100.0 * b260['calibrated_acc_mean']:.1f}% / {round(b260['mean_tokens'])}"
            f" | {100.0 * b350['calibrated_acc_mean']:.1f}% / {round(b350['mean_tokens'])}"
            f" | {100.0 * ho['calibrated_acc']['mean']:.1f}% / {round(ho['total_tokens_read']['mean'])}"
            f" | {100.0 * ho2['calibrated_acc']['mean']:.1f}% / {round(ho2['total_tokens_read']['mean'])}"
            f" | {100.0 * dv['calibrated_acc']['mean']:.1f}%"
            f" | {ho['n_wrong_answered']} / {ho2['n_wrong_answered']}"
            f" | {net_ho:+d} / {net_ho2:+d}"
            f" | {ho['aurc_eu']:.3f} / {ho2['aurc_eu']:.3f} |"
        )

    # =========================================================================
    # Table 1b: Contradiction Audit per-factor breakdown (Held-Out)
    # =========================================================================
    fb = summary["heldout"]["contradiction_by_factor"]

    def _fcell(factor: str, lvl: str, meth: str) -> str:
        c = fb[factor][lvl][meth]
        return f"{100.0 * c['calibrated_acc']:.1f}% (`{c['n_correct']} / {c['n_abstained']} / {c['n_wrong']}`)"

    dv_fr = " / ".join(f"{100.0 * fb['date_variant'][str(i)]['fisher_rao_retrieval_rag']['calibrated_acc']:.1f}%" for i in range(4))
    dv_lt = " / ".join(f"{100.0 * fb['date_variant'][str(i)]['logtoku_dirichlet_rag']['calibrated_acc']:.1f}%" for i in range(4))
    t1b_lines = [
        "| Factor | Level | `fisher_rao` (ok / abst / wrong) | `logtoku` (ok / abst / wrong) |",
        "| :--- | :--- | :---: | :---: |",
        f"| **`has_nonresolving_newest`** | `False` (no newer echo) | {_fcell('has_nonresolving_newest', 'False', 'fisher_rao_retrieval_rag')} | {_fcell('has_nonresolving_newest', 'False', 'logtoku_dirichlet_rag')} |",
        f"| **`has_nonresolving_newest`** | `True` (newer echo present) | {_fcell('has_nonresolving_newest', 'True', 'fisher_rao_retrieval_rag')} | {_fcell('has_nonresolving_newest', 'True', 'logtoku_dirichlet_rag')} |",
        f"| **`res_has_backref`** | `True` (resolver cites rivals) | {_fcell('res_has_backref', 'True', 'fisher_rao_retrieval_rag')} | {_fcell('res_has_backref', 'True', 'logtoku_dirichlet_rag')} |",
        f"| **`res_has_backref`** | `False` (no rival numbers) | {_fcell('res_has_backref', 'False', 'fisher_rao_retrieval_rag')} | {_fcell('res_has_backref', 'False', 'logtoku_dirichlet_rag')} |",
        f"| **`date_variant`** | `0` (close) / `1` (wide) / `2` (coarse) / `3` (undated) | `{dv_fr}` | `{dv_lt}` |",
    ]

    # =========================================================================
    # Table 2: Trajectory-Matched EU vs H Ablation (HO & HO2)
    # =========================================================================
    ab_ho = summary["eu_vs_h_ablation"]
    ab_ho2 = summary["eu_vs_h_ablation_heldout2"]
    t2_lines = [
        "| Policy | Dev-Tuned $H$ (HO) | Dev-Tuned EU (HO) | Rule-Only (HO / HO2) | $\\Delta$ (EU - $H$) [Seed CI] / [2-Way CI] | Within-Policy AURC EU vs $H$ (HO / HO2) ↓ | $H$ wrong / $H$ over-abst / $H$ right | Exact Regime Attribution (HO / HO2 $\\Delta$) |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |",
    ]
    for m in (
        "fisher_rao_retrieval_rag",
        "committee_plus_sheaf",
        "entropy_only_rag",
        "logtoku_dirichlet_rag",
        "c_q_hybrid_curiosity",
    ):
        x = ab_ho[m]
        x2 = ab_ho2[m]
        eu_reg = ", ".join(f"`{k}`: {v}" for k, v in sorted(x["eu_right_by_regime"].items())) or "none"
        h_reg = ", ".join(f"`{k}`: {v}" for k, v in sorted(x["h_right_by_regime"].items())) or "none"
        a_eu = x.get("within_aurc_eu", summary["heldout"]["overall_by_method"][m]["aurc_eu"])
        a_h = x.get("within_aurc_h", a_eu)
        a_eu2 = x2.get("within_aurc_eu", summary["heldout2"]["overall_by_method"][m]["aurc_eu"])
        a_h2 = x2.get("within_aurc_h", a_eu2)
        t2_lines.append(
            f"| **`{m}`**"
            f" | {100.0 * x['heldout_acc_h']:.1f}%"
            f" | {100.0 * x['heldout_acc_eu']:.1f}%"
            f" | {100.0 * x.get('heldout_acc_rule_only', 0.0):.1f}% / {100.0 * x2.get('heldout_acc_rule_only', 0.0):.1f}%"
            f" | {100.0 * x['heldout_diff_eu_minus_h']:+.2f} pp `[{100.0 * x['diff_ci_low']:+.2f}, {100.0 * x['diff_ci_high']:+.2f}]` / `[{100.0 * x['diff_ci_low_two_way']:+.2f}, {100.0 * x['diff_ci_high_two_way']:+.2f}]`"
            f" | {a_eu:.3f} vs {a_h:.3f} / {a_eu2:.3f} vs {a_h2:.3f}"
            f" | `{x['eu_right_h_answers_wrong']} / {x['eu_right_h_over_abstains']} / {x['h_right_eu_wrong']}`"
            f" | EU wins: {eu_reg}; $H$ wins: {h_reg} (HO2: `{100.0 * x2['heldout_diff_eu_minus_h']:+.2f} pp`, seed `[{100.0 * x2['diff_ci_low']:+.2f}, {100.0 * x2['diff_ci_high']:+.2f}]`, 2-way `[{100.0 * x2['diff_ci_low_two_way']:+.2f}, {100.0 * x2['diff_ci_high_two_way']:+.2f}]`) |"
        )

    # =========================================================================
    # Table 3: Perturbation Stress Tests (all modes x 4 policies x 2 splits)
    # =========================================================================
    t3_lines = [
        "| Perturbation Probe (Regime) | `fisher_rao` (HO / HO2) | `committee_plus_sheaf` (HO / HO2) | `logtoku` (HO / HO2) | `entropy_only` (HO / HO2) |",
        "| :--- | :---: | :---: | :---: | :---: |",
    ]
    p_methods = (
        "fisher_rao_retrieval_rag",
        "committee_plus_sheaf",
        "logtoku_dirichlet_rag",
        "entropy_only_rag",
    )
    for mode in probes["splits"]["heldout"]:
        desc = TABLE_LABELS.get(mode, mode)
        cells: list[str] = []
        for m in p_methods:
            d1 = probes["splits"]["heldout"][mode][m]
            d2 = probes["splits"]["heldout2"][mode][m]
            c1 = d1.get("macro") or next(iter(d1.values()))
            c2 = d2.get("macro") or next(iter(d2.values()))
            cells.append(
                f"{100.0 * c1['calibrated_acc']:.1f}% `({c1['n_correct']}/{c1['n_abstained']}/{c1['n_wrong']})`"
                f" / {100.0 * c2['calibrated_acc']:.1f}% `({c2['n_correct']}/{c2['n_abstained']}/{c2['n_wrong']})`"
            )
        t3_lines.append(f"| **`{mode}`** ({desc}) | " + " | ".join(cells) + " |")

    # =========================================================================
    # Table 4: Active Corpus Explorer & Sheaf Contradiction Auditor
    # =========================================================================
    p_ho_c = {c["baseline"]: c["p_holm"] for c in auditor["heldout"]["regimes"]["contradiction_audit"]["paired_wilcoxon_vs_c_q_active"]}
    p_ho2_c = {c["baseline"]: c["p_holm"] for c in auditor["heldout2"]["regimes"]["contradiction_audit"]["paired_wilcoxon_vs_c_q_active"]}
    p_ho_b = {c["baseline"]: c["noise_p_holm"] for c in auditor["heldout"]["regimes"]["boilerplate_noisy_tv"]["paired_wilcoxon_vs_c_q_active"]}
    p_ho2_b = {c["baseline"]: c["noise_p_holm"] for c in auditor["heldout2"]["regimes"]["boilerplate_noisy_tv"]["paired_wilcoxon_vs_c_q_active"]}
    t4_lines = [
        "| Strategy | `contradiction_audit` Correct / Wrong $H^1$ (HO / HO2) ↑ | Correct-Res $p_{\\text{holm}}$ vs `c_q_active` (HO / HO2) | `boilerplate_noisy_tv` Unique Claims (HO / HO2) ↑ | `boilerplate_noisy_tv` Boilerplate Read (HO / HO2) ↓ | Noise $p_{\\text{holm}}$ (HO / HO2) |",
        "| :--- | :---: | :---: | :---: | :---: | :---: |",
    ]
    for st in ("c_q_active", "tfidf_novelty", "longest_first", "sequential", "random", "shortest_first"):
        c_ho = auditor["heldout"]["regimes"]["contradiction_audit"]["strategies"][st]
        c_ho2 = auditor["heldout2"]["regimes"]["contradiction_audit"]["strategies"][st]
        c_dv = auditor["dev"]["regimes"]["contradiction_audit"]["strategies"][st]
        b_ho = auditor["heldout"]["regimes"]["boilerplate_noisy_tv"]["strategies"][st]
        b_ho2 = auditor["heldout2"]["regimes"]["boilerplate_noisy_tv"]["strategies"][st]
        b_dv = auditor["dev"]["regimes"]["boilerplate_noisy_tv"]["strategies"][st]
        label = "**`c_q_active`** *(Ours)*" if st == "c_q_active" else f"**`{st}`**"
        p_c = "—" if st == "c_q_active" else f"{_fmt_p(p_ho_c[st])} / {_fmt_p(p_ho2_c[st])}"
        p_b = "—" if st == "c_q_active" else f"{_fmt_p(p_ho_b[st])} / {_fmt_p(p_ho2_b[st])}"
        t4_lines.append(
            f"| {label}"
            f" | {c_ho['contradictions_resolved_correct']['mean']:.2f} / {c_ho['contradictions_resolved_wrong']['mean']:.2f}"
            f" / {c_ho2['contradictions_resolved_correct']['mean']:.2f} / {c_ho2['contradictions_resolved_wrong']['mean']:.2f}"
            f" *(Dev: {c_dv['contradictions_resolved_correct']['mean']:.2f} / {c_dv['contradictions_resolved_wrong']['mean']:.2f})*"
            f" | {p_c}"
            f" | {b_ho['unique_claims']['mean']:.2f} / {b_ho2['unique_claims']['mean']:.2f} *(Dev: {b_dv['unique_claims']['mean']:.2f})*"
            f" | {100.0 * b_ho['noise_docs_read_ratio']['mean']:.1f}% / {100.0 * b_ho2['noise_docs_read_ratio']['mean']:.1f}% *(Dev: {100.0 * b_dv['noise_docs_read_ratio']['mean']:.1f}%)*"
            f" | {p_b} |"
        )

    return {
        "TABLE_1": "\n".join(t1_lines),
        "TABLE_1B": "\n".join(t1b_lines),
        "TABLE_2": "\n".join(t2_lines),
        "TABLE_3": "\n".join(t3_lines),
        "TABLE_4": "\n".join(t4_lines),
    }


def _replace_block(text: str, name: str, content: str) -> str:
    start = f"<!-- AUTO:{name}:START -->"
    end = f"<!-- AUTO:{name}:END -->"
    if start not in text or end not in text:
        raise ValueError(f"Missing markers {start} / {end} in README.md")
    i0 = text.index(start) + len(start)
    i1 = text.index(end, i0)
    return text[:i0] + "\n" + content + "\n" + text[i1:]


def verify_readme(repo_root: pathlib.Path) -> list[str]:
    """Check all required JSON files (including schema fields), reject duplicate/stray tables,
    and verify every AUTO table block matches regenerated output byte-for-byte (Round-8 B9).
    """
    errors: list[str] = []
    readme_path = repo_root / "README.md"
    if not readme_path.exists():
        return ["MISSING required file: README.md"]
    for rel in REQUIRED_JSON_FILES:
        if not (repo_root / rel).exists():
            errors.append(f"MISSING required file: {rel}")
    if errors:
        return errors

    # Round-8 B9: Validate non-empty manifest.json & symbolic_verification.json contents!
    manifest = json.loads((repo_root / "results/manifest.json").read_text(encoding="utf-8"))
    for req_k in ("protocol_version", "preregistration_sha256", "git", "total_episodes"):
        if not manifest.get(req_k):
            errors.append(f"INVALID results/manifest.json: missing or empty key {req_k!r}")
    sym = json.loads((repo_root / "results/symbolic_verification.json").read_text(encoding="utf-8"))
    if (
        not isinstance(sym, list)
        or len(sym) < 5
        or not all(isinstance(c, dict) and c.get("passed") is True for c in sym)
    ):
        errors.append("INVALID results/symbolic_verification.json: expected list of >= 5 passed checks.")
    if errors:
        return errors

    readme = readme_path.read_text(encoding="utf-8")
    expected = render_all_tables(repo_root)
    covered_spans: list[tuple[int, int]] = []
    for name, exp_block in expected.items():
        start = f"<!-- AUTO:{name}:START -->"
        end = f"<!-- AUTO:{name}:END -->"
        n_start = readme.count(start)
        n_end = readme.count(end)
        if n_start != 1 or n_end != 1:
            errors.append(f"INVALID markers for {name}: expected 1 start/end pair, found {n_start}/{n_end}.")
            continue
        i0 = readme.index(start) + len(start)
        i1 = readme.index(end, i0)
        covered_spans.append((readme.index(start), i1 + len(end)))
        actual = readme[i0:i1].strip("\n")
        if actual != exp_block:
            errors.append(f"MISMATCH in {name}: README block differs from JSON-generated table.")

    # Reject stray markdown table rows immediately adjacent to AUTO:TABLE_*:END markers
    for _, span_end in covered_spans:
        after = readme[span_end:].lstrip("\r\n")
        if after.startswith("|"):
            errors.append("STRAY Markdown table row found immediately outside an AUTO:TABLE block.")
    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate or strictly verify README.md tables from results/*.json.")
    parser.add_argument("--write", action="store_true", help="Regenerate all AUTO table blocks in README.md in place.")
    args = parser.parse_args()
    repo_root = pathlib.Path(__file__).resolve().parents[1]

    if args.write:
        readme_path = repo_root / "README.md"
        text = readme_path.read_text(encoding="utf-8")
        for name, block in render_all_tables(repo_root).items():
            text = _replace_block(text, name, block)
        readme_path.write_text(text, encoding="utf-8")
        print("Wrote all 5 AUTO table blocks (Tables 1, 1b, 2, 3, 4) in README.md from results/*.json.")
        return

    errs = verify_readme(repo_root)
    if errs:
        for e in errs:
            print(f"ERROR: {e}", file=sys.stderr)
        raise SystemExit(1)
    print("OK: README.md Tables 1, 1b, 2, 3, and 4 match results/*.json byte-for-byte.")


if __name__ == "__main__":
    main()
