"""Statistical aggregation, rliable IQM bootstrap CIs, AUROC, and paired contrasts."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Sequence
from dataclasses import asdict, is_dataclass
from typing import Any

import numpy as np
from scipy import stats

from epistemic_curiosity_nlp import benchmark as _benchmark
from epistemic_curiosity_nlp.benchmark import METHODS, PREREGISTERED_CONTRASTS, REGIMES
from epistemic_curiosity_nlp.thresholds import (
    METHOD_GATE_SCORE,
    evaluate_posthoc_gate,
    is_record_unanswerable,
    record_abstains,
    tune_single_threshold_on_dev,
)
from epistemic_curiosity_nlp.types import EpisodeResult

_DEFAULT_ABLATION_CONTRASTS: tuple[tuple[str, str], ...] = (
    ("c_q_hybrid_curiosity", "c_q_no_cost"),
    ("c_q_hybrid_curiosity", "shortest_first_rag"),
    ("committee_plus_sheaf", "committee_disagreement_rag"),
    ("c_q_hybrid_curiosity", "committee_plus_sheaf"),
)


def _get_ablation_contrasts() -> tuple[tuple[str, str], ...]:
    """Read ABLATION_CONTRASTS from benchmark.py with safe fallback."""
    return tuple(getattr(_benchmark, "ABLATION_CONTRASTS", _DEFAULT_ABLATION_CONTRASTS))


def _clamp_std(val: float) -> float:
    """Clamp floating-point noise standard deviations (< 1e-15) strictly to 0.0."""
    return 0.0 if val < 1e-15 else float(val)


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    """Exact Wilson score confidence interval for binomial proportion k / n."""
    if n <= 0:
        return (0.0, 0.0)
    p = k / n
    z2 = z * z
    denom = 1.0 + z2 / n
    center = (p + z2 / (2.0 * n)) / denom
    half = (z * np.sqrt((p * (1.0 - p) + z2 / (4.0 * n)) / n)) / denom
    return (float(max(0.0, center - half)), float(min(1.0, center + half)))


def _iqm_1d(arr: np.ndarray) -> float:
    n = arr.size
    if n == 0:
        return 0.0
    if n < 4:
        return float(np.mean(arr))
    s = np.sort(arr)
    lo = int(np.floor(0.25 * n))
    hi = int(np.ceil(0.75 * n))
    if hi <= lo:
        return float(np.mean(s))
    return float(np.mean(s[lo:hi]))


def iqm_bootstrap(
    values: Sequence[float] | np.ndarray,
    n_boot: int = 2000,
    seed: int = 42,
    ci: float = 0.95,
) -> dict[str, float]:
    """Compute rliable Interquartile Mean (IQM) and percentile bootstrap CI."""
    arr = np.asarray(values, dtype=float)
    n = int(arr.size)
    if n == 0:
        return {
            "iqm": 0.0,
            "ci_low": 0.0,
            "ci_high": 0.0,
            "mean": 0.0,
            "std": 0.0,
            "median": 0.0,
            "n": 0.0,
        }

    point_iqm = _iqm_1d(arr)
    mean_val = float(np.mean(arr))
    std_val = _clamp_std(float(np.std(arr, ddof=1))) if n > 1 else 0.0
    med_val = float(np.median(arr))

    if n == 1:
        return {
            "iqm": point_iqm,
            "ci_low": point_iqm,
            "ci_high": point_iqm,
            "mean": mean_val,
            "std": 0.0,
            "median": med_val,
            "n": 1.0,
        }

    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_boot, n))
    samples = arr[idx]
    if n < 4:
        boot_stats = np.mean(samples, axis=1)
    else:
        samples.sort(axis=1)
        lo = int(np.floor(0.25 * n))
        hi = int(np.ceil(0.75 * n))
        boot_stats = np.mean(samples[:, lo:hi], axis=1)

    alpha = (1.0 - ci) / 2.0
    ci_low = float(np.quantile(boot_stats, alpha))
    ci_high = float(np.quantile(boot_stats, 1.0 - alpha))
    return {
        "iqm": point_iqm,
        "ci_low": ci_low,
        "ci_high": ci_high,
        "mean": mean_val,
        "std": std_val,
        "median": med_val,
        "n": float(n),
    }


def adjust_pvalues(pvals: Sequence[float]) -> dict[str, list[float]]:
    """Compute Holm-Bonferroni and Benjamini-Hochberg FDR adjusted p-values."""
    raw = [float(min(1.0, max(0.0, p))) for p in pvals]
    m = len(raw)
    if m == 0:
        return {"raw": [], "holm": [], "bh_fdr": []}

    order = np.argsort(raw)

    # Holm-Bonferroni step-down
    holm = np.zeros(m, dtype=float)
    running_max = 0.0
    for rank, idx in enumerate(order):
        adj = raw[int(idx)] * (m - rank)
        running_max = max(running_max, adj)
        holm[int(idx)] = min(1.0, running_max)

    # Benjamini-Hochberg FDR step-up
    bh = np.zeros(m, dtype=float)
    running_min = 1.0
    for rev_pos in range(m - 1, -1, -1):
        idx = int(order[rev_pos])
        rank_1 = rev_pos + 1
        adj = raw[idx] * (m / rank_1)
        running_min = min(running_min, adj)
        bh[idx] = min(1.0, running_min)

    return {
        "raw": raw,
        "holm": [float(x) for x in holm],
        "bh_fdr": [float(x) for x in bh],
    }


def compute_risk_coverage_aurc(
    records: Sequence[dict[str, Any]],
    score_key: str = "final_epistemic",
) -> dict[str, Any]:
    """Compute exact Risk-Coverage curve and AURC (Area Under Risk-Coverage) for selective prediction.

    Orders episodes by ascending uncertainty ``score_key`` (treating ``best_candidate is None`` as
    +inf uncertainty), computes cumulative error rate over answered episodes at every rank k=1..N,
    and returns AURC plus 5-point risk at coverages {0.2, 0.4, 0.6, 0.8, 1.0}.
    """
    n = len(records)
    if n == 0:
        return {"aurc": 0.0, "risk_at_coverage": {}}

    scored: list[tuple[float, int]] = []
    for r in records:
        no_cand = r.get("best_candidate") is None
        forced_tie = bool(r.get("forced_tie_abstain", False))
        has_conflict = bool(r.get("has_unresolved_conflict", False))
        unc = float("inf") if (no_cand or forced_tie or has_conflict) else float(r.get(score_key, r.get("final_epistemic", 0.0)))
        # Error if answered: on unanswerable answering is always an error; on answerable error iff not gold
        if is_record_unanswerable(r):
            err = 1
        else:
            ok = bool(r.get("candidate_matches_gold", r.get("exact_match", False)))
            err = 0 if (not no_cand and ok) else 1
        scored.append((unc, err))

    scored.sort(key=lambda pair: (pair[0], pair[1]))
    errs = np.array([e for _, e in scored], dtype=float)
    cum_err = np.cumsum(errs)
    ranks = np.arange(1, n + 1, dtype=float)
    cum_risk = cum_err / ranks
    aurc = float(np.mean(cum_risk))

    risk_at_cov: dict[str, float] = {}
    for cov in (0.2, 0.4, 0.6, 0.8, 1.0):
        idx = max(0, min(n - 1, int(np.ceil(cov * n)) - 1))
        risk_at_cov[f"{cov:.1f}"] = float(cum_risk[idx])

    return {"aurc": aurc, "risk_at_coverage": risk_at_cov}


def compute_eu_vs_h_ablation(
    dev_records: Sequence[dict[str, Any] | EpisodeResult],
    heldout_records: Sequence[dict[str, Any] | EpisodeResult],
) -> dict[str, dict[str, Any]]:
    """Round-2 Q2 & Round-3 S4: Swap EU for total entropy H on IDENTICAL trajectories with unified
    dev tuning, reporting exact disagreement breakdown (over-abstain / catch-error / H-right) and
    seed-cluster bootstrap 95% CIs.
    """
    dev_norm = _normalize_records(dev_records)
    held_norm = _normalize_records(heldout_records)
    methods = [m for m in METHODS if any(r["method"] == m for r in held_norm)]
    rng = np.random.default_rng(0)
    out: dict[str, dict[str, Any]] = {}
    for m in methods:
        d_m = [r for r in dev_norm if r["method"] == m]
        h_m = [r for r in held_norm if r["method"] == m]
        if not d_m or not h_m:
            continue
        t_h, dev_acc_h = tune_single_threshold_on_dev(d_m, "final_total_entropy")
        t_eu, dev_acc_eu = tune_single_threshold_on_dev(d_m, "final_epistemic")
        held_acc_h = evaluate_posthoc_gate(h_m, "final_total_entropy", t_h)
        held_acc_eu = evaluate_posthoc_gate(h_m, "final_epistemic", t_eu)

        # Seed-cluster bootstrap 95% CI on (EU - H)
        per_seed: dict[int, list[dict[str, Any]]] = defaultdict(list)
        for r in h_m:
            per_seed[int(r["seed"])].append(r)
        seeds = sorted(per_seed.keys())
        seed_diffs = np.array(
            [
                evaluate_posthoc_gate(per_seed[s], "final_epistemic", t_eu)
                - evaluate_posthoc_gate(per_seed[s], "final_total_entropy", t_h)
                for s in seeds
            ],
            dtype=float,
        )
        if seeds:
            idx = rng.integers(0, len(seeds), size=(2000, len(seeds)))
            boot_means = np.mean(seed_diffs[idx], axis=1)
            ci_lo = float(np.quantile(boot_means, 0.025))
            ci_hi = float(np.quantile(boot_means, 0.975))
        else:
            ci_lo, ci_hi = 0.0, 0.0

        # Exact disagreement breakdown (Round-3 S4 / Round-4 U5 per-regime attribution)
        eu_right_h_over_abstains = 0
        eu_right_h_answers_wrong = 0
        h_right_eu_wrong = 0
        eu_right_by_regime: dict[str, int] = defaultdict(int)
        h_right_by_regime: dict[str, int] = defaultdict(int)
        slot_diffs: dict[tuple[str, int], list[float]] = defaultdict(list)
        for r in h_m:
            ab_h = record_abstains(r, "final_total_entropy", t_h)
            ab_eu = record_abstains(r, "final_epistemic", t_eu)
            is_unans = is_record_unanswerable(r)
            ok_h = ab_h if is_unans else ((not ab_h) and bool(r.get("candidate_matches_gold", False)))
            ok_eu = ab_eu if is_unans else ((not ab_eu) and bool(r.get("candidate_matches_gold", False)))
            q_meta = r.get("query_metadata") or {}
            slot_id = int(q_meta.get("res_tmpl_idx", int(str(r.get("query_id", "0"))[-1]) if str(r.get("query_id", "")).endswith(tuple("0123456789")) else 0))
            slot_diffs[(str(r["regime"]), slot_id)].append(float(int(ok_eu) - int(ok_h)))
            if ok_eu != ok_h:
                if ok_eu and ab_h:
                    eu_right_h_over_abstains += 1
                    eu_right_by_regime[str(r["regime"])] += 1
                elif ok_eu:
                    eu_right_h_answers_wrong += 1
                    eu_right_by_regime[str(r["regime"])] += 1
                else:
                    h_right_eu_wrong += 1
                    h_right_by_regime[str(r["regime"])] += 1

        # Round-4 V4 & Round-8 B5: Two-way bootstrap CI using the EXACT SAME shared record_abstains rule!
        slot_keys = sorted(slot_diffs.keys())
        if seeds and slot_keys:
            by_seed_slot: dict[tuple[int, tuple[str, int]], list[float]] = defaultdict(list)
            for r in h_m:
                ab_h = record_abstains(r, "final_total_entropy", t_h)
                ab_eu = record_abstains(r, "final_epistemic", t_eu)
                is_unans = is_record_unanswerable(r)
                ok_h = ab_h if is_unans else ((not ab_h) and bool(r.get("candidate_matches_gold", False)))
                ok_eu = ab_eu if is_unans else ((not ab_eu) and bool(r.get("candidate_matches_gold", False)))
                q_meta = r.get("query_metadata") or {}
                slot_id = int(q_meta.get("res_tmpl_idx", int(str(r.get("query_id", "0"))[-1]) if str(r.get("query_id", "")).endswith(tuple("0123456789")) else 0))
                by_seed_slot[(int(r["seed"]), (str(r["regime"]), slot_id))].append(
                    float(int(ok_eu) - int(ok_h))
                )
            two_way_boots = np.empty(1000, dtype=float)
            n_s = len(seeds)
            n_sl = len(slot_keys)
            for b in range(1000):
                ds = rng.integers(0, n_s, size=n_s)
                dsl = rng.integers(0, n_sl, size=n_sl)
                s_weights = np.bincount(ds, minlength=n_s)
                sl_weights = np.bincount(dsl, minlength=n_sl)
                num = 0.0
                den = 0.0
                for si, sw in enumerate(s_weights):
                    if sw == 0:
                        continue
                    s_val = seeds[si]
                    for sli, slw in enumerate(sl_weights):
                        if slw == 0:
                            continue
                        vals = by_seed_slot.get((s_val, slot_keys[sli]))
                        if vals:
                            w = float(sw * slw)
                            num += w * float(sum(vals))
                            den += w * float(len(vals))
                two_way_boots[b] = (num / den) if den > 0.0 else 0.0
            ci_lo_2w = float(np.quantile(two_way_boots, 0.025))
            ci_hi_2w = float(np.quantile(two_way_boots, 0.975))
        else:
            ci_lo_2w, ci_hi_2w = ci_lo, ci_hi

        # Round-7 A4: Pure threshold-free structural rule-only baseline on IDENTICAL trajectories
        rule_correct = 0
        for r in h_m:
            is_unans = is_record_unanswerable(r)
            can_ans = bool(r.get("rule_only_answerable", False))
            if is_unans:
                rule_correct += int(not can_ans)
            else:
                rule_correct += int(can_ans and bool(r.get("candidate_matches_gold", False)))
        held_acc_rule = float(rule_correct / len(h_m)) if h_m else 0.0

        # Round-8 B8: Within-policy AURC(EU) vs AURC(H) with seed-cluster bootstrap CI
        aurc_eu_within = compute_risk_coverage_aurc(h_m, "final_epistemic")["aurc"]
        aurc_h_within = compute_risk_coverage_aurc(h_m, "final_total_entropy")["aurc"]
        if seeds:
            aurc_boots = np.empty(500, dtype=float)
            for b in range(500):
                b_recs = [r for si in rng.integers(0, len(seeds), size=len(seeds)) for r in per_seed[seeds[int(si)]]]
                aurc_boots[b] = (
                    compute_risk_coverage_aurc(b_recs, "final_total_entropy")["aurc"]
                    - compute_risk_coverage_aurc(b_recs, "final_epistemic")["aurc"]
                )
            aurc_ci_lo = float(np.quantile(aurc_boots, 0.025))
            aurc_ci_hi = float(np.quantile(aurc_boots, 0.975))
        else:
            aurc_ci_lo, aurc_ci_hi = 0.0, 0.0

        out[m] = {
            "dev_threshold_h": t_h,
            "dev_acc_h": dev_acc_h,
            "heldout_acc_h": held_acc_h,
            "dev_threshold_eu": t_eu,
            "dev_acc_eu": dev_acc_eu,
            "heldout_acc_eu": held_acc_eu,
            "heldout_acc_rule_only": held_acc_rule,
            "heldout_diff_eu_minus_h": float(held_acc_eu - held_acc_h),
            "heldout_diff_eu_minus_rule": float(held_acc_eu - held_acc_rule),
            "within_aurc_eu": float(aurc_eu_within),
            "within_aurc_h": float(aurc_h_within),
            "within_aurc_h_minus_eu": float(aurc_h_within - aurc_eu_within),
            "within_aurc_ci_low": aurc_ci_lo,
            "within_aurc_ci_high": aurc_ci_hi,
            "diff_ci_low": ci_lo,
            "diff_ci_high": ci_hi,
            "diff_ci_low_two_way": ci_lo_2w,
            "diff_ci_high_two_way": ci_hi_2w,
            "eu_right_h_over_abstains": eu_right_h_over_abstains,
            "eu_right_h_answers_wrong": eu_right_h_answers_wrong,
            "h_right_eu_wrong": h_right_eu_wrong,
            "eu_right_by_regime": dict(sorted(eu_right_by_regime.items())),
            "h_right_by_regime": dict(sorted(h_right_by_regime.items())),
        }
    return out


def compute_auroc(labels: Sequence[int], scores: Sequence[float]) -> float:
    """Exact rank-based AUROC (Mann-Whitney U) handling ties cleanly."""
    y = np.asarray(labels, dtype=int)
    s = np.asarray(scores, dtype=float)
    n_pos = int(np.sum(y == 1))
    n_neg = int(np.sum(y == 0))
    if n_pos == 0 or n_neg == 0:
        return 0.5
    ranks = stats.rankdata(s, method="average")
    pos_rank_sum = float(np.sum(ranks[y == 1]))
    u_stat = pos_rank_sum - n_pos * (n_pos + 1) / 2.0
    return float(u_stat / (n_pos * n_neg))


def _seed_bootstrap_auroc(
    seed_to_records: dict[int, list[dict[str, Any]]],
    label_fn: Callable[[dict[str, Any]], int],
    score_fn: Callable[[dict[str, Any]], float],
    filter_fn: Callable[[dict[str, Any]], bool] | None = None,
    n_boot: int = 2000,
    seed: int = 42,
    ci: float = 0.95,
) -> tuple[float, float, float]:
    """Compute pooled AUROC and seed-level cluster bootstrap 95% CI."""
    seeds = sorted(seed_to_records.keys())
    per_seed_y: list[np.ndarray] = []
    per_seed_s: list[np.ndarray] = []
    all_y: list[int] = []
    all_s: list[float] = []

    for s in seeds:
        eps = seed_to_records[s]
        if filter_fn is not None:
            eps = [e for e in eps if filter_fn(e)]
        ys = [int(label_fn(e)) for e in eps]
        ss = [float(score_fn(e)) for e in eps]
        per_seed_y.append(np.asarray(ys, dtype=int))
        per_seed_s.append(np.asarray(ss, dtype=float))
        all_y.extend(ys)
        all_s.extend(ss)

    point = compute_auroc(all_y, all_s)
    n_seeds = len(seeds)
    if n_seeds <= 1 or not all_y:
        return (point, point, point)

    rng = np.random.default_rng(seed)
    boot_vals = np.empty(n_boot, dtype=float)
    for b in range(n_boot):
        drawn = rng.integers(0, n_seeds, size=n_seeds)
        y_parts = [per_seed_y[int(i)] for i in drawn if per_seed_y[int(i)].size > 0]
        s_parts = [per_seed_s[int(i)] for i in drawn if per_seed_s[int(i)].size > 0]
        if not y_parts:
            boot_vals[b] = 0.5
        else:
            boot_vals[b] = compute_auroc(np.concatenate(y_parts), np.concatenate(s_parts))

    alpha = (1.0 - ci) / 2.0
    lo = float(np.quantile(boot_vals, alpha))
    hi = float(np.quantile(boot_vals, 1.0 - alpha))
    return (point, lo, hi)


def _paired_wilcoxon_contrast(
    method_a: str,
    method_b: str,
    seed_map_a: dict[int, float],
    seed_map_b: dict[int, float],
    metric_name: str,
) -> dict[str, Any]:
    common_seeds = sorted(set(seed_map_a.keys()) & set(seed_map_b.keys()))
    if not common_seeds:
        return {
            "method_a": method_a,
            "method_b": method_b,
            "metric": metric_name,
            "n_seeds": 0,
            "mean_a": 0.0,
            "mean_b": 0.0,
            "mean_diff": 0.0,
            "median_diff": 0.0,
            "iqm_diff": 0.0,
            "wins": 0,
            "ties": 0,
            "losses": 0,
            "wilcoxon_stat": 0.0,
            "rank_biserial_r": 0.0,
            "p_raw": 1.0,
            "zero_variance_deterministic": True,
        }

    vals_a = np.array([seed_map_a[s] for s in common_seeds], dtype=float)
    vals_b = np.array([seed_map_b[s] for s in common_seeds], dtype=float)
    std_a = _clamp_std(float(np.std(vals_a, ddof=1))) if vals_a.size > 1 else 0.0
    std_b = _clamp_std(float(np.std(vals_b, ddof=1))) if vals_b.size > 1 else 0.0
    zero_var_det = bool(std_a == 0.0 and std_b == 0.0)

    diffs = vals_a - vals_b
    tol = 1e-12
    wins = int(np.sum(diffs > tol))
    losses = int(np.sum(diffs < -tol))
    ties = int(diffs.size - wins - losses)
    nonzero = diffs[np.abs(diffs) > tol]

    if nonzero.size == 0:
        stat_val = 0.0
        p_raw = 1.0
        r_rb = 0.0
    else:
        res = stats.wilcoxon(nonzero, zero_method="wilcox", alternative="two-sided")
        stat_val = float(res.statistic)
        p_raw = float(res.pvalue)
        # Rank-biserial correlation from signed ranks of nonzero differences
        abs_ranks = stats.rankdata(np.abs(nonzero), method="average")
        w_pos = float(np.sum(abs_ranks[nonzero > 0]))
        w_neg = float(np.sum(abs_ranks[nonzero < 0]))
        r_rb = float((w_pos - w_neg) / (w_pos + w_neg)) if (w_pos + w_neg) > 0 else 0.0

    return {
        "method_a": method_a,
        "method_b": method_b,
        "metric": metric_name,
        "n_seeds": len(common_seeds),
        "mean_a": float(np.mean(vals_a)),
        "mean_b": float(np.mean(vals_b)),
        "mean_diff": float(np.mean(diffs)),
        "median_diff": float(np.median(diffs)),
        "iqm_diff": _iqm_1d(diffs),
        "wins": wins,
        "ties": ties,
        "losses": losses,
        "wilcoxon_stat": stat_val,
        "rank_biserial_r": r_rb,
        "p_raw": p_raw,
        "zero_variance_deterministic": zero_var_det,
    }


def _apply_contrast_adjustments(contrasts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    adj = adjust_pvalues([c["p_raw"] for c in contrasts])
    out: list[dict[str, Any]] = []
    for c, p_holm, p_bh in zip(contrasts, adj["holm"], adj["bh_fdr"], strict=True):
        entry = dict(c)
        entry["p_holm"] = p_holm
        entry["p_bh_fdr"] = p_bh
        out.append(entry)
    return out


def _apply_family_adjustments(entries: list[dict[str, Any]]) -> None:
    """Attach family-wide Holm-Bonferroni & BH-FDR p-values in place across a full table."""
    if not entries:
        return
    adj = adjust_pvalues([c["p_raw"] for c in entries])
    for entry, p_holm_fam, p_bh_fam in zip(entries, adj["holm"], adj["bh_fdr"], strict=True):
        entry["p_holm_family"] = p_holm_fam
        entry["p_bh_fdr_family"] = p_bh_fam


def _build_contrast_tables(
    contrast_pairs: Sequence[tuple[str, str]],
    present_methods: Sequence[str],
    present_regimes: Sequence[str],
    overall_seed_means: dict[str, dict[str, dict[int, float]]],
    rm_seed_means: dict[tuple[str, str], dict[str, dict[int, float]]],
) -> tuple[dict[str, list[dict[str, Any]]], dict[str, dict[str, list[dict[str, Any]]]]]:
    """Compute overall and per-regime paired Wilcoxon contrast tables with family adjustments."""
    active_contrasts = [
        (a, b) for a, b in contrast_pairs if a in present_methods and b in present_methods
    ]

    contrasts_overall: dict[str, list[dict[str, Any]]] = {}
    overall_family_entries: list[dict[str, Any]] = []
    for metric_key, out_name in (
        ("calibrated_correct", "calibrated_acc"),
        ("distractor_rate", "distractor_rate"),
    ):
        raw_list = [
            _paired_wilcoxon_contrast(
                a,
                b,
                overall_seed_means[a][metric_key],
                overall_seed_means[b][metric_key],
                out_name,
            )
            for a, b in active_contrasts
        ]
        adjusted_list = _apply_contrast_adjustments(raw_list)
        contrasts_overall[out_name] = adjusted_list
        overall_family_entries.extend(adjusted_list)
    _apply_family_adjustments(overall_family_entries)

    contrasts_by_regime: dict[str, dict[str, list[dict[str, Any]]]] = {}
    regime_family_entries: list[dict[str, Any]] = []
    for reg in present_regimes:
        contrasts_by_regime[reg] = {}
        for metric_key, out_name in (
            ("calibrated_correct", "calibrated_acc"),
            ("distractor_rate", "distractor_rate"),
        ):
            raw_list = [
                _paired_wilcoxon_contrast(
                    a,
                    b,
                    rm_seed_means.get((reg, a), {}).get(metric_key, {}),
                    rm_seed_means.get((reg, b), {}).get(metric_key, {}),
                    out_name,
                )
                for a, b in active_contrasts
                if (reg, a) in rm_seed_means and (reg, b) in rm_seed_means
            ]
            adjusted_list = _apply_contrast_adjustments(raw_list)
            contrasts_by_regime[reg][out_name] = adjusted_list
            regime_family_entries.extend(adjusted_list)
    _apply_family_adjustments(regime_family_entries)

    return contrasts_overall, contrasts_by_regime


def _normalize_records(records: Sequence[dict[str, Any] | EpisodeResult]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for r in records:
        if isinstance(r, dict):
            out.append(r)
        elif is_dataclass(r):
            out.append(asdict(r))
        else:
            raise TypeError(f"Unsupported record type: {type(r)!r}")
    return out


_SCALAR_METRICS: tuple[str, ...] = (
    "calibrated_correct",
    "exact_match",
    "token_f1",
    "required_doc_recall",
    "distractor_rate",
    "boilerplate_rate",
    "decoy_rate",
    "contradiction_recall",
    "abstained",
    "total_tokens_read",
    "num_search_steps",
    "mean_belief_shift_fr",
    "final_epistemic",
    "final_aleatoric",
)


def _aggregate_seed_bucket(
    seed_to_records: dict[int, list[dict[str, Any]]],
    seed_for_boot: int = 42,
) -> tuple[dict[str, Any], dict[str, dict[int, float]]]:
    """Aggregate episodes first at the seed level, then compute IQM/CIs over seeds."""
    seeds = sorted(seed_to_records.keys())
    seed_means: dict[str, dict[int, float]] = {m: {} for m in _SCALAR_METRICS}
    all_eps: list[dict[str, Any]] = []

    for s in seeds:
        eps = seed_to_records[s]
        all_eps.extend(eps)
        for m in _SCALAR_METRICS:
            seed_means[m][s] = float(np.mean([float(e[m]) for e in eps]))

    cal_seed_vals = [seed_means["calibrated_correct"][s] for s in seeds]
    cal_boot = iqm_bootstrap(cal_seed_vals, n_boot=2000, seed=seed_for_boot)
    cal_k = sum(1 for e in all_eps if bool(e["calibrated_correct"]))
    cal_n = len(all_eps)
    n_abstained = sum(1 for e in all_eps if bool(e["abstained"]))
    n_answered = cal_n - n_abstained
    n_wrong_answered = sum(
        1 for e in all_eps if (not bool(e["abstained"])) and (not bool(e["calibrated_correct"]))
    )
    n_correct_answered = sum(
        1 for e in all_eps if (not bool(e["abstained"])) and bool(e["calibrated_correct"])
    )
    w_lo, w_hi = wilson_ci(cal_k, cal_n)

    summary: dict[str, Any] = {
        "n_seeds": len(seeds),
        "n_episodes": cal_n,
        "n_answered": n_answered,
        "n_correct_answered": n_correct_answered,
        "n_abstained": n_abstained,
        "n_wrong_answered": n_wrong_answered,
        "calibrated_acc": {
            "mean": cal_boot["mean"],
            "std": cal_boot["std"],
            "iqm": cal_boot["iqm"],
            "iqm_ci_low": cal_boot["ci_low"],
            "iqm_ci_high": cal_boot["ci_high"],
            "wilson_ci_low": w_lo,
            "wilson_ci_high": w_hi,
            "episode_k": cal_k,
            "episode_n": cal_n,
        },
    }

    rename = {
        "exact_match": "exact_match",
        "token_f1": "token_f1",
        "required_doc_recall": "required_doc_recall",
        "distractor_rate": "distractor_rate",
        "boilerplate_rate": "boilerplate_rate",
        "decoy_rate": "decoy_rate",
        "contradiction_recall": "contradiction_recall",
        "abstained": "abstention_rate",
        "total_tokens_read": "total_tokens_read",
        "num_search_steps": "num_search_steps",
        "mean_belief_shift_fr": "mean_belief_shift_fr",
        "final_epistemic": "final_epistemic",
        "final_aleatoric": "final_aleatoric",
    }

    for src_key, dst_key in rename.items():
        vals = [seed_means[src_key][s] for s in seeds]
        boot = iqm_bootstrap(vals, n_boot=2000, seed=seed_for_boot + 7)
        summary[dst_key] = {
            "mean": boot["mean"],
            "std": boot["std"],
            "iqm": boot["iqm"],
            "iqm_ci_low": boot["ci_low"],
            "iqm_ci_high": boot["ci_high"],
        }

    return summary, seed_means


def summarize_benchmark(
    records: Sequence[dict[str, Any] | EpisodeResult],
) -> dict[str, Any]:
    """Aggregate benchmark episodes with seed-level independence, pre-registered and ablation contrasts."""
    norm = _normalize_records(records)
    known_methods = tuple(getattr(_benchmark, "METHODS", METHODS))
    present_regimes = [r for r in REGIMES if any(e["regime"] == r for e in norm)]
    present_methods = [m for m in known_methods if any(e["method"] == m for e in norm)]
    for e in norm:
        if e["regime"] not in present_regimes:
            present_regimes.append(e["regime"])
        if e["method"] not in present_methods:
            present_methods.append(e["method"])

    all_seeds = sorted({int(e["seed"]) for e in norm})

    # Bucket episodes by (regime, method, seed)
    rm_seed_buckets: dict[tuple[str, str], dict[int, list[dict[str, Any]]]] = defaultdict(
        lambda: defaultdict(list)
    )
    m_seed_buckets: dict[str, dict[int, list[dict[str, Any]]]] = defaultdict(
        lambda: defaultdict(list)
    )

    for e in norm:
        reg = str(e["regime"])
        meth = str(e["method"])
        s = int(e["seed"])
        rm_seed_buckets[(reg, meth)][s].append(e)
        m_seed_buckets[meth][s].append(e)

    by_regime_method: dict[str, dict[str, Any]] = {}
    rm_seed_means: dict[tuple[str, str], dict[str, dict[int, float]]] = {}

    for reg in present_regimes:
        by_regime_method[reg] = {}
        for meth in present_methods:
            bucket = rm_seed_buckets.get((reg, meth))
            if not bucket:
                continue
            cell_summary, s_means = _aggregate_seed_bucket(bucket)
            by_regime_method[reg][meth] = cell_summary
            rm_seed_means[(reg, meth)] = s_means

    # Overall cross-regime summary per method (equal-weight across regimes per matched seed)
    overall_by_method: dict[str, Any] = {}
    overall_seed_means: dict[str, dict[str, dict[int, float]]] = {}

    for meth in present_methods:
        bucket = m_seed_buckets.get(meth)
        if not bucket:
            continue
        ov_summary, s_means = _aggregate_seed_bucket(bucket)

        # Abstention AUROC + seed-level bootstrap 95% CI (using each method's native gate score)
        gate_score_key = METHOD_GATE_SCORE.get(meth, "final_epistemic")
        if gate_score_key == "none":
            gate_score_key = "final_epistemic"
        ab_auroc, ab_lo, ab_hi = _seed_bootstrap_auroc(
            bucket,
            label_fn=lambda e: 1 if is_record_unanswerable(e) else 0,
            score_fn=lambda e, k=gate_score_key: float(e.get(k, e["final_epistemic"])),
            filter_fn=None,
            n_boot=2000,
            seed=101,
        )
        ov_summary["abstention_auroc"] = ab_auroc
        ov_summary["abstention_auroc_ci_low"] = ab_lo
        ov_summary["abstention_auroc_ci_high"] = ab_hi

        # Round-2 Q2 & Round-6 Z4: Selective error AUROC STRICTLY over ANSWERED episodes.
        # Abstentions are NEVER counted as errors; returns None when undefined (0 wrong or 0 right).
        all_meth_eps = [e for eps in bucket.values() for e in eps]
        answered_eps = [e for e in all_meth_eps if not bool(e["abstained"])]
        wrong_answered = [e for e in answered_eps if not bool(e["calibrated_correct"])]
        wrong_answerable = [
            e
            for e in answered_eps
            if (not is_record_unanswerable(e)) and not bool(e["exact_match"])
        ]
        ov_summary["n_answered"] = len(answered_eps)
        ov_summary["n_wrong_answered"] = len(wrong_answered)
        ov_summary["n_wrong_answerable"] = len(wrong_answerable)
        ov_summary["answered_error_rate"] = (
            float(len(wrong_answered) / len(answered_eps)) if answered_eps else 0.0
        )

        if answered_eps and 0 < len(wrong_answered) < len(answered_eps):
            sel_auroc, sel_lo, sel_hi = _seed_bootstrap_auroc(
                bucket,
                label_fn=lambda e: 1 if not bool(e["calibrated_correct"]) else 0,
                score_fn=lambda e, k=gate_score_key: float(e.get(k, e["final_epistemic"])),
                filter_fn=lambda e: not bool(e["abstained"]),
                n_boot=2000,
                seed=202,
            )
            ov_summary["selective_error_auroc"] = sel_auroc
            ov_summary["selective_error_auroc_ci_low"] = sel_lo
            ov_summary["selective_error_auroc_ci_high"] = sel_hi
        else:
            ov_summary["selective_error_auroc"] = None
            ov_summary["selective_error_auroc_ci_low"] = None
            ov_summary["selective_error_auroc_ci_high"] = None

        # Round-2 Q2: Risk-Coverage curves and AURC (both EU and total entropy H)
        ov_summary["risk_coverage_eu"] = compute_risk_coverage_aurc(all_meth_eps, "final_epistemic")
        ov_summary["risk_coverage_h"] = compute_risk_coverage_aurc(
            all_meth_eps, "final_total_entropy"
        )
        ov_summary["aurc_eu"] = ov_summary["risk_coverage_eu"]["aurc"]
        ov_summary["aurc_h"] = ov_summary["risk_coverage_h"]["aurc"]

        overall_by_method[meth] = ov_summary
        overall_seed_means[meth] = s_means

    prereg_pairs = tuple(getattr(_benchmark, "PREREGISTERED_CONTRASTS", PREREGISTERED_CONTRASTS))
    contrasts_overall, contrasts_by_regime = _build_contrast_tables(
        prereg_pairs,
        present_methods,
        present_regimes,
        overall_seed_means,
        rm_seed_means,
    )

    ablation_pairs = _get_ablation_contrasts()
    ablation_contrasts_overall, ablation_contrasts_by_regime = _build_contrast_tables(
        ablation_pairs,
        present_methods,
        present_regimes,
        overall_seed_means,
        rm_seed_means,
    )

    # Round-4 V2c & V4: Per-factor-level breakdown on contradiction_audit (answer/abstain/wrong)
    contradiction_by_factor: dict[str, dict[str, dict[str, dict[str, Any]]]] = {}
    contra_eps = [e for e in norm if e["regime"] == "contradiction_audit"]
    if contra_eps:
        for factor_key in ("date_variant", "has_nonresolving_newest", "res_has_backref", "res_tmpl_idx"):
            factor_map: dict[str, dict[str, dict[str, Any]]] = {}
            levels = sorted(
                {
                    str((e.get("query_metadata") or {}).get(factor_key))
                    for e in contra_eps
                    if (e.get("query_metadata") or {}).get(factor_key) is not None
                }
            )
            if not levels:
                continue
            for lvl in levels:
                factor_map[lvl] = {}
                for meth in present_methods:
                    sub = [
                        e
                        for e in contra_eps
                        if e["method"] == meth
                        and str((e.get("query_metadata") or {}).get(factor_key)) == lvl
                    ]
                    if not sub:
                        continue
                    n_sub = len(sub)
                    n_ok = sum(1 for e in sub if bool(e["calibrated_correct"]))
                    n_ab = sum(1 for e in sub if bool(e["abstained"]))
                    n_wr = sum(
                        1
                        for e in sub
                        if (not bool(e["abstained"])) and (not bool(e["calibrated_correct"]))
                    )
                    factor_map[lvl][meth] = {
                        "n": n_sub,
                        "calibrated_acc": float(n_ok / n_sub),
                        "n_correct": n_ok,
                        "n_abstained": n_ab,
                        "n_wrong": n_wr,
                    }
            contradiction_by_factor[factor_key] = factor_map

    return {
        "regimes": present_regimes,
        "methods": present_methods,
        "n_seeds": len(all_seeds),
        "n_episodes": len(norm),
        "by_regime_method": by_regime_method,
        "overall_by_method": overall_by_method,
        "contrasts_overall": contrasts_overall,
        "contrasts_by_regime": contrasts_by_regime,
        "ablation_contrasts_overall": ablation_contrasts_overall,
        "ablation_contrasts_by_regime": ablation_contrasts_by_regime,
        "contradiction_by_factor": contradiction_by_factor,
    }
