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
import gzip
import hashlib
import json
import pathlib
import re
import sys
from collections import defaultdict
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

    # =========================================================================
    # Prose Stats Block (Round-9 C8: exact-verified key prose numbers!)
    # =========================================================================
    fr_ho = summary["heldout"]["overall_by_method"]["fisher_rao_retrieval_rag"]
    fr_ho2 = summary["heldout2"]["overall_by_method"]["fisher_rao_retrieval_rag"]
    fr_dv = summary["dev"]["overall_by_method"]["fisher_rao_retrieval_rag"]
    en_ho = summary["heldout"]["overall_by_method"]["entropy_only_rag"]
    en_ho2 = summary["heldout2"]["overall_by_method"]["entropy_only_rag"]
    fr_net_ho = round(fr_ho["calibrated_acc"]["mean"] * 600) - int(fr_ho["n_wrong_answered"])
    fr_net_ho2 = round(fr_ho2["calibrated_acc"]["mean"] * 600) - int(fr_ho2["n_wrong_answered"])
    en_net_ho = round(en_ho["calibrated_acc"]["mean"] * 600) - int(en_ho["n_wrong_answered"])
    en_net_ho2 = round(en_ho2["calibrated_acc"]["mean"] * 600) - int(en_ho2["n_wrong_answered"])
    reg_parts = []
    for reg in ("clean_multihop", "boilerplate_noisy_tv", "lexical_decoy_trap", "contradiction_audit", "unanswerable_boundary"):
        rv_dv = 100.0 * summary["dev"]["by_regime_method"][reg]["fisher_rao_retrieval_rag"]["calibrated_acc"]["mean"]
        rv_ho = 100.0 * summary["heldout"]["by_regime_method"][reg]["fisher_rao_retrieval_rag"]["calibrated_acc"]["mean"]
        rv_ho2 = 100.0 * summary["heldout2"]["by_regime_method"][reg]["fisher_rao_retrieval_rag"]["calibrated_acc"]["mean"]
        reg_parts.append(f"`{reg}` `{rv_dv:.1f}% / {rv_ho:.1f}% / {rv_ho2:.1f}%`")
    ab_fr_ho = summary["eu_vs_h_ablation"]["fisher_rao_retrieval_rag"]
    ab_fr_ho2 = summary["eu_vs_h_ablation_heldout2"]["fisher_rao_retrieval_rag"]
    prose_block = (
        f"*(Auto-verified from `results/*.json`: `fisher_rao_retrieval_rag` reaches "
        f"`{100.0 * fr_dv['calibrated_acc']['mean']:.1f}%` Dev / "
        f"`{100.0 * fr_ho['calibrated_acc']['mean']:.1f}%` HO / "
        f"`{100.0 * fr_ho2['calibrated_acc']['mean']:.1f}%` HO2, "
        f"Wrong All `{fr_ho['n_wrong_answered']} / {fr_ho2['n_wrong_answered']}`, "
        f"Net $C-W$ `{fr_net_ho:+d} / {fr_net_ho2:+d}` vs `entropy_only_rag` `{en_net_ho:+d} / {en_net_ho2:+d}`, "
        f"within-policy AURC(EU vs $H$) `{ab_fr_ho['within_aurc_eu']:.3f} vs {ab_fr_ho['within_aurc_h']:.3f}` HO "
        f"(`{ab_fr_ho['within_aurc_h_minus_eu']:+.3f}` `[{ab_fr_ho['within_aurc_ci_low']:+.3f}, {ab_fr_ho['within_aurc_ci_high']:+.3f}]`) "
        f"and `{ab_fr_ho2['within_aurc_eu']:.3f} vs {ab_fr_ho2['within_aurc_h']:.3f}` HO2 "
        f"(`{ab_fr_ho2['within_aurc_h_minus_eu']:+.3f}` `[{ab_fr_ho2['within_aurc_ci_low']:+.3f}, {ab_fr_ho2['within_aurc_ci_high']:+.3f}]`). "
        f"Per-regime `fisher_rao_retrieval_rag` [DEV/HO/HO2]: " + ", ".join(reg_parts) + ".)*"
    )

    return {
        "PROSE_SUMMARY": prose_block,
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


def _check_archive_recomputation(
    repo_root: pathlib.Path,
    manifest: dict[str, Any],
    summary: dict[str, Any],
    errors: list[str],
) -> None:
    """Recompute calibrated accuracy and wrong-answer counts directly from .jsonl.gz archives
    and verify archive SHA-256 hashes against manifest.json (Round-9 C8/J6).
    """
    splits_meta = manifest.get("splits")
    if not isinstance(splits_meta, dict) or not {"dev", "heldout", "heldout2"} <= set(splits_meta.keys()):
        errors.append("INVALID results/manifest.json: missing dev/heldout/heldout2 split metadata.")
        return

    for sp in ("dev", "heldout", "heldout2"):
        sp_meta = splits_meta[sp]
        arch_name = sp_meta.get("archive_file", f"runs_{sp}.jsonl.gz")
        arch_path = repo_root / "results" / arch_name
        if not arch_path.exists():
            errors.append(f"MISSING archive referenced by manifest: results/{arch_name}")
            continue
        actual_sha = hashlib.sha256(arch_path.read_bytes()).hexdigest()
        if sp_meta.get("sha256_gz") and actual_sha != sp_meta["sha256_gz"]:
            errors.append(f"MISMATCH archive SHA-256 for {arch_name}: manifest={sp_meta['sha256_gz'][:12]} actual={actual_sha[:12]}")
            continue
        by_meth_cal: dict[str, list[int]] = defaultdict(list)
        by_meth_wrong: dict[str, int] = defaultdict(int)
        n_rows = 0
        with gzip.open(arch_path, "rt", encoding="utf-8") as fh:
            for line in fh:
                if not line.strip():
                    continue
                rec = json.loads(line)
                m = str(rec["method"])
                by_meth_cal[m].append(int(bool(rec["calibrated_correct"])))
                by_meth_wrong[m] += int(bool(rec["wrong_answered"]))
                n_rows += 1
        if sp_meta.get("episodes") and n_rows != int(sp_meta["episodes"]):
            errors.append(f"MISMATCH episode count in {arch_name}: manifest={sp_meta['episodes']} actual={n_rows}")
        ov = summary.get(sp, {}).get("overall_by_method", {})
        for m, vals in by_meth_cal.items():
            if m not in ov:
                errors.append(f"MISMATCH summary missing method {m!r} in split {sp}")
                continue
            recomp_acc = sum(vals) / len(vals)
            rep_acc = float(ov[m]["calibrated_acc"]["mean"])
            if abs(recomp_acc - rep_acc) > 1e-9:
                errors.append(
                    f"MISMATCH recomputed accuracy for {sp}/{m}: archive={recomp_acc:.6f} summary={rep_acc:.6f}"
                )
            if int(by_meth_wrong[m]) != int(ov[m]["n_wrong_answered"]):
                errors.append(
                    f"MISMATCH recomputed wrong count for {sp}/{m}: archive={by_meth_wrong[m]} summary={ov[m]['n_wrong_answered']}"
                )


def verify_readme(repo_root: pathlib.Path) -> list[str]:
    """Deeply verify results/*.json, archive recomputation, manifest/prereg/log hashes,
    symbolic check schemas, comment/stray-row tampering, and exact AUTO block equality (Round-9 C8).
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

    # 1. Deep manifest.json validation (C8/J6)
    manifest = json.loads((repo_root / "results/manifest.json").read_text(encoding="utf-8"))
    if not isinstance(manifest, dict):
        return ["INVALID results/manifest.json: expected JSON object."]
    for req_k in ("protocol_version", "preregistration_sha256", "git", "total_episodes"):
        if not manifest.get(req_k):
            errors.append(f"INVALID results/manifest.json: missing or empty key {req_k!r}")
    git_info = manifest.get("git")
    if not isinstance(git_info, dict):
        errors.append("INVALID results/manifest.json: 'git' must be an object.")
    else:
        if git_info.get("git_dirty") is not False:
            errors.append(f"INVALID results/manifest.json: git_dirty must be False (got {git_info.get('git_dirty')!r}).")
        sha = str(git_info.get("git_sha", ""))
        if not re.fullmatch(r"[0-9a-f]{40}", sha) or set(sha) <= {"0"}:
            errors.append(f"INVALID results/manifest.json: invalid or zero git_sha {sha!r}.")
    if int(manifest.get("total_episodes", 0)) < 21600:
        errors.append(f"INVALID results/manifest.json: total_episodes={manifest.get('total_episodes')} < 21600.")

    # Verify version matches pyproject.toml when present
    pyproj_p = repo_root / "pyproject.toml"
    if pyproj_p.exists():
        vm = re.search(r'^version\s*=\s*"([^"]+)"', pyproj_p.read_text(encoding="utf-8"), re.MULTILINE)
        if vm is not None and manifest.get("protocol_version") != f"v{vm.group(1)}":
            errors.append(
                f"MISMATCH protocol_version: manifest={manifest.get('protocol_version')!r} pyproject=v{vm.group(1)}"
            )

    # Validate preregistration_sha256 format (64-char non-zero hex) AND file match when present (Round-10 D8/K8)
    p_sha = str(manifest.get("preregistration_sha256", ""))
    if not re.fullmatch(r"[0-9a-f]{64}", p_sha) or set(p_sha) <= {"0"}:
        errors.append(f"INVALID results/manifest.json: malformed preregistration_sha256 {p_sha!r}.")
    prereg_p = repo_root / "preregistration.json"
    if prereg_p.exists():
        actual_prereg_sha = hashlib.sha256(prereg_p.read_bytes()).hexdigest()
        if p_sha != actual_prereg_sha:
            errors.append(
                f"MISMATCH preregistration_sha256: manifest={p_sha[:12]} actual={actual_prereg_sha[:12]}"
            )

    summary = json.loads((repo_root / "results/aggregated_summary.json").read_text(encoding="utf-8"))

    # Verify results/heldout_run.log hash, banner, AND recomputed method summary lines against JSON (C2/C8/D8)
    log_sha_exp = manifest.get("heldout_run_log_sha256")
    log_path = repo_root / "results/heldout_run.log"
    if log_sha_exp:
        if not log_path.exists():
            errors.append("MISSING results/heldout_run.log referenced by manifest.")
        else:
            log_bytes = log_path.read_bytes()
            actual_log_sha = hashlib.sha256(log_bytes).hexdigest()
            if actual_log_sha != log_sha_exp:
                errors.append(
                    f"MISMATCH results/heldout_run.log SHA-256: manifest={str(log_sha_exp)[:12]} actual={actual_log_sha[:12]}"
                )
            log_txt = log_bytes.decode("utf-8", errors="replace")
            if str(manifest.get("protocol_version", "")).upper() not in log_txt:
                errors.append("MISMATCH results/heldout_run.log missing current protocol_version banner.")
            if isinstance(git_info, dict) and str(git_info.get("git_sha", "")) not in log_txt:
                errors.append("MISMATCH results/heldout_run.log missing current git_sha.")
            # Round-10 D8 (K8): Recompute expected method summary lines directly from aggregated_summary.json
            # for ALL methods across dev/heldout/heldout2 so editing any log number + manifest hash is caught!
            for sp_name in ("dev", "heldout", "heldout2"):
                ov = summary.get(sp_name, {}).get("overall_by_method", {})
                for m_name, m_c in ov.items():
                    exp_frag = (
                        f"  {m_name:28s} | cal={100*m_c['calibrated_acc']['mean']:5.1f}% "
                        f"| wrongAll={m_c['n_wrong_answered']:3d} (ans={m_c['n_wrong_answerable']:3d})"
                    )
                    if exp_frag not in log_txt:
                        errors.append(
                            f"MISMATCH results/heldout_run.log summary line for {sp_name}/{m_name} differs from JSON."
                        )

    # 2. Deep symbolic_verification.json validation (C8/J6)
    sym = json.loads((repo_root / "results/symbolic_verification.json").read_text(encoding="utf-8"))
    if (
        not isinstance(sym, list)
        or len(sym) < 5
        or len({c.get("name") for c in sym if isinstance(c, dict) and c.get("name")}) < 5
        or not all(
            isinstance(c, dict)
            and c.get("passed") is True
            and bool(c.get("name"))
            and bool(c.get("mechanism_id"))
            and bool(c.get("summary"))
            and isinstance(c.get("witness"), dict)
            and len(c["witness"]) > 0
            for c in sym
        )
    ):
        errors.append("INVALID results/symbolic_verification.json: expected >= 5 distinct full SymPy check records with passed=True and non-empty witness.")

    _check_archive_recomputation(repo_root, manifest, summary, errors)
    if errors:
        return errors

    # 3. Verify all AUTO blocks + reject hidden comments and ANY stray table row outside AUTO blocks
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
        s_idx = readme.index(start)
        e_idx = readme.index(end)
        if e_idx <= s_idx:
            errors.append(f"INVALID markers for {name}: END appears before START.")
            continue
        # Reject an AUTO block hidden inside an enclosing HTML comment (`<!-- ... <!-- AUTO:`)
        prefix_before = readme[:s_idx]
        if prefix_before.rfind("<!--") > prefix_before.rfind("-->"):
            errors.append(f"INVALID markers for {name}: AUTO block is nested inside an HTML comment.")
            continue
        i0 = s_idx + len(start)
        covered_spans.append((s_idx, e_idx + len(end)))
        actual = readme[i0:e_idx].strip("\n")
        if actual != exp_block:
            errors.append(f"MISMATCH in {name}: README block differs from JSON-generated output.")

    # Reject ANY Markdown table row outside AUTO blocks inside the Results region
    # (spanning from the earliest AUTO block or '## Pre-Registered' to the latest AUTO block + next heading)
    if covered_spans:
        res_start = readme.find("## Pre-Registered")
        region_lo = res_start if res_start >= 0 else min(a for a, _ in covered_spans)
        region_hi = max(b for _, b in covered_spans)
        # Extend region_hi to the next top-level '## ' heading after the last AUTO block (or EOF)
        nxt_h2 = readme.find("\n## ", region_hi)
        region_hi = nxt_h2 if nxt_h2 >= 0 else len(readme)
        # Mask covered AUTO spans AND explicitly marked EXTERNAL_TRANSFER_TABLE span
        ext_s = readme.find("<!-- EXTERNAL_TRANSFER:START -->")
        ext_e = readme.find("<!-- EXTERNAL_TRANSFER:END -->")
        mask_spans = list(covered_spans)
        if ext_s >= 0 and ext_e > ext_s:
            mask_spans.append((ext_s, ext_e + len("<!-- EXTERNAL_TRANSFER:END -->")))
        mask_spans.sort()
        cursor = region_lo
        unverified_parts: list[str] = []
        for a, b in mask_spans:
            if b <= region_lo or a >= region_hi:
                continue
            if a > cursor:
                unverified_parts.append(readme[cursor:a])
            cursor = max(cursor, b)
        if cursor < region_hi:
            unverified_parts.append(readme[cursor:region_hi])
        for chunk in unverified_parts:
            if re.search(r"<!--\s*auto:", chunk):
                errors.append("INVALID lowercase '<!-- auto:' marker found in results section.")
            if re.search(r"<\s*table\b", chunk, re.IGNORECASE):
                errors.append("STRAY raw HTML <table> found outside AUTO blocks in results section.")
            for ln in chunk.splitlines():
                if ln.lstrip().startswith("|"):
                    errors.append(f"STRAY Markdown table row found outside AUTO blocks in results section: {ln[:60]!r}")
                    break
            # Round-11 E10 (L9): Verify prose within-policy AURC pairs (`0.XXX vs 0.YYY`) and
            # `Wrong All X / Y` citations in Results prose directly against aggregated_summary.json!
            fr_ho_t2 = summary.get("eu_vs_h_ablation", {}).get("fisher_rao_retrieval_rag", {})
            fr_h2_t2 = summary.get("eu_vs_h_ablation_heldout2", {}).get("fisher_rao_retrieval_rag", {})
            valid_aurc_pairs: set[tuple[str, str]] = set()
            for t2_d in (fr_ho_t2, fr_h2_t2):
                if "within_aurc_eu" in t2_d and "within_aurc_h" in t2_d:
                    valid_aurc_pairs.add(
                        (f"{float(t2_d['within_aurc_eu']):.3f}", f"{float(t2_d['within_aurc_h']):.3f}")
                    )
            for am in re.finditer(r"`?(\d\.\d{3})\s+vs\s+(\d\.\d{3})`?", chunk):
                # Exempt explicitly noted fixed_topk_cosine exception (`0.825 vs 0.828`)
                ctx_before = chunk[max(0, am.start() - 60) : am.start()].lower()
                if "fixed_topk" in ctx_before:
                    continue
                if valid_aurc_pairs and (am.group(1), am.group(2)) not in valid_aurc_pairs:
                    errors.append(
                        f"MISMATCH prose AURC pair '{am.group(1)} vs {am.group(2)}' differs from JSON {sorted(valid_aurc_pairs)}."
                    )
            fr_ho_w = summary.get("heldout", {}).get("overall_by_method", {}).get("fisher_rao_retrieval_rag", {}).get("n_wrong_answered")
            fr_h2_w = summary.get("heldout2", {}).get("overall_by_method", {}).get("fisher_rao_retrieval_rag", {}).get("n_wrong_answered")
            if fr_ho_w is not None and fr_h2_w is not None:
                for wm in re.finditer(r"Wrong\s+All\s+(\d+)\s*/\s*(\d+)", chunk):
                    if int(wm.group(1)) != int(fr_ho_w) or int(wm.group(2)) != int(fr_h2_w):
                        errors.append(
                            f"MISMATCH prose 'Wrong All {wm.group(1)} / {wm.group(2)}' differs from JSON ({fr_ho_w} / {fr_h2_w})."
                        )

        # Round-11 E10 (L9): Verify quoted External Transfer table cells against cited recommendations*.md!
        if ext_s >= 0 and ext_e > ext_s:
            ext_block = readme[ext_s:ext_e]
            rec_texts = [
                p.read_text(encoding="utf-8", errors="replace")
                for p in sorted(repo_root.glob("recommendations*.md"))
            ]
            if rec_texts:
                rec_blob = "\n".join(rec_texts)
                for row_ln in ext_block.splitlines():
                    if not row_ln.lstrip().startswith("|") or ":---" in row_ln or "Evaluation Family" in row_ln:
                        continue
                    cells = [c.strip() for c in row_ln.strip().strip("|").split("|")]
                    if len(cells) < 3:
                        continue
                    # Column 1 (Current in-repo row) checked against JSON; Columns 2+ checked against recommendations*.md
                    if "In-repo templates" in cells[0]:
                        ho_m = summary.get("heldout", {}).get("overall_by_method", {}).get("fisher_rao_retrieval_rag", {})
                        h2_m = summary.get("heldout2", {}).get("overall_by_method", {}).get("fisher_rao_retrieval_rag", {})
                        if ho_m and h2_m:
                            exp_in = f"{100 * float(ho_m['calibrated_acc']['mean']):.1f}% / {100 * float(h2_m['calibrated_acc']['mean']):.1f}%"
                            if exp_in not in cells[1]:
                                errors.append(f"MISMATCH EXTERNAL_TRANSFER current in-repo cell {cells[1]!r} != {exp_in!r}.")
                        continue
                    for q_cell in cells[2:]:
                        pct_pairs = list(re.finditer(r"(\d{2}\.\d)%\s*/\s*(\d{2}\.\d)%", q_cell))
                        wrong_pairs = list(re.finditer(r"(\d+)\s*/\s*(\d+)\s*wrong", q_cell))
                        for pm in pct_pairs:
                            p1, p2 = pm.group(1), pm.group(2)
                            matched_lines = [
                                rln
                                for rln in rec_blob.splitlines()
                                if re.search(rf"\b{re.escape(p1)}\b[^\n]{{0,35}}\b{re.escape(p2)}\b", rln)
                            ]
                            if not matched_lines:
                                errors.append(
                                    f"MISMATCH EXTERNAL_TRANSFER quoted pair '{p1}% / {p2}%' not found in recommendations*.md."
                                )
                            elif wrong_pairs:
                                w1, w2 = wrong_pairs[0].group(1), wrong_pairs[0].group(2)
                                if not any(
                                    (
                                        re.search(rf"/{re.escape(w1)}\)[^\n]{{0,45}}/{re.escape(w2)}\)", rln)
                                        or re.search(rf"\b{re.escape(w1)}\s*/\s*{re.escape(w2)}\b", rln)
                                        or re.search(rf"\b{re.escape(w1)}\s+wrong[^\n]{{0,30}}\b{re.escape(w2)}\s+wrong", rln)
                                    )
                                    for rln in matched_lines
                                ):
                                    errors.append(
                                        f"MISMATCH EXTERNAL_TRANSFER quoted wrong counts '{w1} / {w2} wrong' do not match '{p1}% / {p2}%' line in recommendations*.md."
                                    )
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
