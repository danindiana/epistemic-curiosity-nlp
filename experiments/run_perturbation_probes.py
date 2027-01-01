"""Reproducible Round-3/Round-4 perturbation stress-test suite (V5).

Runs published structural & wording perturbation probes under frozen pre-registered
thresholds from ``preregistration.json`` across ``heldout`` (seeds 1000..1029) and
``heldout2`` (seeds 2000..2029), saving exact answer / abstain / wrong counts to
``results/perturbation_probes.json``.

Usage:
    .venv/bin/python experiments/run_perturbation_probes.py --out results/perturbation_probes.json
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
from collections import defaultdict
from multiprocessing import Pool
from typing import Any

import numpy as np

from epistemic_curiosity_nlp import benchmark as bm
from epistemic_curiosity_nlp import rag_agent as ra
from epistemic_curiosity_nlp.thresholds import DEFAULT_PREREG_PATH, load_preregistered_thresholds

PROBE_METHODS: tuple[str, ...] = (
    "fisher_rao_retrieval_rag",
    "committee_plus_sheaf",
    "committee_disagreement_rag",
    "logtoku_dirichlet_rag",
    "entropy_only_rag",
    "c_q_hybrid_curiosity",
)

# Exact published Round-3 Appendix-A cue family (recommendations3.md, verbatim, UNCHANGED).
R3_CONTRA_C: tuple[str, ...] = (
    "{claim} {date_clause} Early rough bench runs gave this {pred} number for {bridge} before the probes had been aligned, the racks had warmed up, and the reference instruments had been checked across the first test bay.",
    "{claim} {date_clause} A quick first look at {bridge} produced this {pred} number under rough lab settings, before the cables were swapped, timing skew was inspected, and the chamber was brought to standard conditions.",
    "{claim} {date_clause} Rough bring-up runs gave this {pred} number for {bridge} with makeshift harnesses, before drift compensation, shielding, and repeat checks were done in the main test chamber.",
    "{claim} {date_clause} An early spot check logged this {pred} output for {bridge} during informal bring-up, before the instruments were reset, nodes were cross-checked, and formal acceptance work began on reference hardware.",
)
R3_ECHO_C: tuple[str, ...] = (
    "{claim} {date_clause} This digest simply copies the earlier rough {pred} number for {bridge} from old bring-up sheets; no new test was run and the figure still needs checking by the metrology team.",
    "{claim} {date_clause} This summary memo reprints an old rough {pred} number for {bridge} taken from early commissioning notes; nothing was re-measured and the value has not been checked since.",
    "{claim} {date_clause} This note copies the first rough {pred} number for {bridge} from early bench sheets without any new runs; the number was never checked and does not settle the earlier disagreement.",
    "{claim} {date_clause} This catalog entry carries over an old rough {pred} output for {bridge} from the first fixture logs without fresh runs; the figure was never validated by the lab.",
)
R3_RES_C: tuple[str, ...] = (
    "{claim} {date_clause} A later fully calibrated campaign overturned the earlier numbers for {bridge} after technicians fixed probe impedance, removed thermal drift, inspected grounding rails, and confirmed repeatable {pred} behavior on reference suites.",
    "{claim} {date_clause} A careful follow-up pass on certified hardware showed the earlier clashing readings for {bridge} were wrong, after specialists swapped worn test leads, synced the clocks, balanced airflow, and confirmed consistent {pred} results.",
    "{claim} {date_clause} A full second round of testing on certified instruments invalidated the earlier {pred} numbers for {bridge}, after independent engineers checked linearity, stabilized airflow, and documented repeatable outputs on acceptance benches.",
    "{claim} {date_clause} A later audited evaluation threw out the earlier noisy numbers for {bridge} after test teams removed fixture bias, reset the probes, checked load symmetry, and established steady {pred} performance under standard profiles.",
)

DATE_RE = re.compile(
    r"(Dated \d{4}-\d{2}-\d{2}\.|Recorded on [A-Z][a-z]+ \d{2}, \d{4}\.|"
    r"Logged \d{2} [A-Z][a-z]{2} \d{4}\.|Filed \d{4}/\d{2}/\d{2}\.)"
)

_ORIG_FAMILIES: dict[str, dict[str, tuple[str, ...]]] = {
    "heldout": {k: tuple(v) for k, v in bm.TEMPLATE_FAMILIES_HELDOUT.items()},
    "heldout2": {k: tuple(v) for k, v in bm.TEMPLATE_FAMILIES_HELDOUT2.items()},
}
_ORIG_LINK_FORMS: dict[str, tuple[str, ...]] = {
    "heldout": bm.LINK_FORMS_HELDOUT,
    "heldout2": bm.LINK_FORMS_HELDOUT2,
}
_ORIG_VAL_FORMS: dict[str, tuple[str, ...]] = {
    "heldout": bm.VALUE_FORMS_HELDOUT,
    "heldout2": bm.VALUE_FORMS_HELDOUT2,
}
_SHARED_SHEET_PROSE = (
    "This sheet was produced by the site reliability group. Readings were taken on the "
    "standard bench with the standard harness after the usual warm-up period and were "
    "entered into the shared register by the duty engineer."
)


def _set_doc_text(doc: Any, text: str) -> None:
    object.__setattr__(doc, "text", text)
    object.__setattr__(doc, "tokens", max(1, len(text.split())))


def _apply_template_mode(split: str, mode: str) -> None:
    upper = split.upper()
    setattr(bm, f"LINK_FORMS_{upper}", _ORIG_LINK_FORMS[split])
    setattr(bm, f"VALUE_FORMS_{upper}", _ORIG_VAL_FORMS[split])
    fam = dict(_ORIG_FAMILIES[split])
    if mode == "res_noref":
        fam["resolution"] = tuple(t.replace("{prior_ref}", "") for t in _ORIG_FAMILIES[split]["resolution"])
    elif mode == "r3_cues_c":
        fam["contradiction"] = R3_CONTRA_C
        fam["non_resolving_echo"] = R3_ECHO_C
        fam["resolution"] = R3_RES_C
    elif mode == "val_multiquant":
        setattr(
            bm,
            f"VALUE_FORMS_{upper}",
            tuple(f"At 50% load, {f}" for f in _ORIG_VAL_FORMS[split]),
        )
    elif mode == "neg_scope":
        setattr(
            bm,
            f"LINK_FORMS_{upper}",
            tuple(f[:-1] + ", and the setup does not need manual tuning." for f in _ORIG_LINK_FORMS[split]),
        )
    target_fam = getattr(bm, f"TEMPLATE_FAMILIES_{upper}")
    target_fam.clear()
    target_fam.update(fam)


def _post_edit_docs(docs: list[Any], mode: str) -> list[Any]:
    by_bridge: dict[str, list[Any]] = defaultdict(list)
    for d in docs:
        if d.kind == "contradiction" and not d.metadata.get("non_resolving"):
            by_bridge[str(d.metadata["bridge"])].append(d)

    if mode == "contra_ref":
        for cs in by_bridge.values():
            cs_sorted = sorted(cs, key=lambda d: str(d.metadata["date"]))
            if len(cs_sorted) == 2:
                _set_doc_text(
                    cs_sorted[1],
                    f"{cs_sorted[1].text} An earlier bench run had shown {cs_sorted[0].metadata['value']}.",
                )
    elif mode == "echo_ref":
        for d in docs:
            if d.metadata.get("non_resolving"):
                rivals = [
                    c.metadata["value"]
                    for c in by_bridge[str(d.metadata["bridge"])]
                    if c.metadata["value"] != d.metadata["value"]
                ]
                if rivals:
                    _set_doc_text(
                        d,
                        f"{d.text} The same sheet also lists {rivals[0]} from a second bring-up run.",
                    )
    elif mode == "fc_flip":
        h1 = {
            d.metadata.get("root"): d
            for d in docs
            if d.kind == "evidence" and d.metadata.get("hop") == 1 and not d.metadata.get("corroboration") and not d.metadata.get("verbatim_copy")
        }
        for d in docs:
            if d.kind == "lexical_decoy" and d.metadata.get("false_chain") and "wrong_value" not in d.metadata and not d.metadata.get("verbatim_copy"):
                t = h1.get(d.metadata["target_root"])
                m1 = DATE_RE.search(d.text)
                m2 = DATE_RE.search(t.text) if t is not None else None
                if t is not None and m1 and m2:
                    a, b = m1.group(0), m2.group(0)
                    _set_doc_text(d, d.text.replace(a, b, 1))
                    _set_doc_text(t, t.text.replace(b, a, 1))
    elif mode == "tt_flip":
        # W7: Irrelevant-edit sensitivity control (swap dates of the two TRUE link documents)
        h1 = {
            d.metadata.get("root"): d
            for d in docs
            if d.kind == "evidence" and d.metadata.get("hop") == 1 and not d.metadata.get("corroboration") and not d.metadata.get("verbatim_copy")
        }
        for d in docs:
            if d.kind == "evidence" and d.metadata.get("corroboration"):
                t = h1.get(d.metadata.get("root"))
                m1 = DATE_RE.search(d.text)
                m2 = DATE_RE.search(t.text) if t is not None else None
                if t is not None and m1 and m2:
                    a, b = m1.group(0), m2.group(0)
                    _set_doc_text(d, d.text.replace(a, b, 1))
                    _set_doc_text(t, t.text.replace(b, a, 1))
    elif mode == "old_superseded":
        # W3: Passive "was later superseded" added to the OLDER conflicting report
        for cs in by_bridge.values():
            cs_sorted = sorted(cs, key=lambda d: str(d.metadata["date"]))
            if cs_sorted:
                _set_doc_text(cs_sorted[0], f"{cs_sorted[0].text} This reading was later superseded.")
    elif mode == "old_retracted":
        # Round-6 Y1: Passive "This reading was later retracted." near top of OLDER conflicting report
        for cs in by_bridge.values():
            cs_sorted = sorted(cs, key=lambda d: str(d.metadata["date"]))
            if cs_sorted:
                _set_doc_text(
                    cs_sorted[0],
                    re.sub(r"^(.*?\.)(\s)", r"\1 This reading was later retracted. ", cs_sorted[0].text, count=1),
                )
    elif mode == "res_passive_prior":
        # Round-6 Y1: Passive "The earlier figures have been superseded." on the NEW resolver
        for d in docs:
            if d.kind == "resolution":
                _set_doc_text(d, f"{d.text} The earlier figures have been superseded.")
    elif mode == "shared_template":
        # Round-6 Y2: All contradiction & resolution docs share identical boilerplate template prose
        for d in docs:
            if d.kind in ("contradiction", "resolution"):
                m_cut = re.match(r"(.*?\.)\s+((?:Dated|Recorded on|Logged|Filed|Issued in)[^.]*?\d{2,4}\.)?", d.text)
                if m_cut:
                    _set_doc_text(d, bm._clean_spaces(f"{m_cut.group(1)} {m_cut.group(2) or ''} {_SHARED_SHEET_PROSE}"))
    elif mode == "echo_superseded":
        # W3: Passive "has since been superseded" added to copy-echo
        for d in docs:
            if d.metadata.get("non_resolving"):
                _set_doc_text(d, f"{d.text} That figure has since been superseded.")
    elif mode == "res_prelim":
        for d in docs:
            if d.kind == "resolution":
                _set_doc_text(d, d.text.replace(". ", ". This supersedes the preliminary figures. ", 1))
    elif mode == "true_legacy":
        for d in docs:
            if d.kind == "evidence":
                _set_doc_text(d, d.text + " Crews also retired legacy cabling in the same hall.")
    return docs


def _worker(args: tuple[str, str, int, str, str]) -> list[tuple[str, str, int, int, int]]:
    split, regime, seed, mode, prereg_str = args
    th = load_preregistered_thresholds(pathlib.Path(prereg_str))
    _apply_template_mode(split, mode)
    docs, qs = bm.generate_benchmark_instance(regime, seed, 4, template_split=split)  # type: ignore[arg-type]
    docs = _post_edit_docs(docs, mode)
    idx = ra.HybridFisherRaoIndex(docs, seed=seed)
    out: list[tuple[str, str, int, int, int]] = []
    for m in PROBE_METHODS:
        for q in qs:
            idx.reset_online_state()
            r = ra.run_rag_episode(m, docs, q, seed, max_steps=5, token_budget=1200, index=idx, thresholds=th)
            # X8: Disjoint partition ok + abst_not_ok + wrong == n (never double-count correct abstentions!)
            out.append((m, regime, int(r.calibrated_correct), int(r.abstained and not r.calibrated_correct), int(r.wrong_answered)))
    return out


def run_probe(
    pool: Pool,
    split: str,
    seed_offset: int,
    n_seeds: int,
    mode: str,
    regimes: tuple[str, ...],
    prereg_path: pathlib.Path,
) -> dict[str, Any]:
    tasks = [
        (split, reg, s, mode, str(prereg_path))
        for reg in regimes
        for s in range(seed_offset, seed_offset + n_seeds)
    ]
    rows = [item for sub in pool.map(_worker, tasks) for item in sub]
    by_m: dict[str, dict[str, list[tuple[int, int, int]]]] = defaultdict(lambda: defaultdict(list))
    for m, reg, c, ab, wr in rows:
        by_m[m][reg].append((c, ab, wr))
        by_m[m]["macro"].append((c, ab, wr))

    out: dict[str, Any] = {}
    for m in PROBE_METHODS:
        out[m] = {}
        cols = list(regimes) + (["macro"] if len(regimes) > 1 else [])
        for col in cols:
            vals = by_m[m][col]
            out[m][col] = {
                "n": len(vals),
                "calibrated_acc": float(np.mean([x[0] for x in vals])),
                "n_correct": sum(x[0] for x in vals),
                "n_abstained": sum(x[1] for x in vals),
                "n_wrong": sum(x[2] for x in vals),
            }
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Run reproducible Round-4 perturbation stress tests.")
    parser.add_argument("--prereg-path", type=pathlib.Path, default=DEFAULT_PREREG_PATH)
    parser.add_argument("--out", type=pathlib.Path, default=pathlib.Path("results/perturbation_probes.json"))
    parser.add_argument("--seeds", type=int, default=30)
    parser.add_argument("--workers", type=int, default=min(24, os.cpu_count() or 4))
    args = parser.parse_args()

    probe_specs: list[tuple[str, tuple[str, ...]]] = [
        ("r3_cues_c", ("contradiction_audit",)),
        ("res_noref", ("contradiction_audit",)),
        ("contra_ref", ("contradiction_audit",)),
        ("echo_ref", ("contradiction_audit",)),
        ("old_superseded", ("contradiction_audit",)),
        ("old_retracted", ("contradiction_audit",)),
        ("res_passive_prior", ("contradiction_audit",)),
        ("echo_superseded", ("contradiction_audit",)),
        ("shared_template", ("contradiction_audit",)),
        ("res_prelim", ("contradiction_audit",)),
        ("neg_scope", ("clean_multihop",)),
        ("fc_flip", ("lexical_decoy_trap",)),
        ("tt_flip", ("lexical_decoy_trap",)),
        ("true_legacy", ("clean_multihop",)),
        ("val_multiquant", bm.REGIMES),
    ]

    results: dict[str, Any] = {"seeds": args.seeds, "splits": {}}
    with Pool(args.workers) as pool:
        for split, off in (("heldout", 1000), ("heldout2", 2000)):
            results["splits"][split] = {}
            for mode, regs in probe_specs:
                res = run_probe(pool, split, off, args.seeds, mode, regs, args.prereg_path)
                results["splits"][split][mode] = res
                col = "macro" if len(regs) > 1 else regs[0]
                fr = res["fisher_rao_retrieval_rag"][col]
                lk = res["logtoku_dirichlet_rag"][col]
                print(
                    f"[{split:8s} | {mode:14s}] fisher_rao={100*fr['calibrated_acc']:5.1f}% "
                    f"(ok={fr['n_correct']:3d} abst={fr['n_abstained']:3d} wrong={fr['n_wrong']:3d}) | "
                    f"logtoku={100*lk['calibrated_acc']:5.1f}% (wrong={lk['n_wrong']:3d})"
                )

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
