"""Statistical aggregation, rliable IQM bootstrap CIs, AUROC, and paired contrasts."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import asdict, is_dataclass
from typing import Any

import numpy as np
from scipy import stats

from epistemic_curiosity_nlp.benchmark import METHODS, PREREGISTERED_CONTRASTS, REGIMES
from epistemic_curiosity_nlp.types import EpisodeResult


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
    std_val = float(np.std(arr, ddof=1)) if n > 1 else 0.0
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
        }

    vals_a = np.array([seed_map_a[s] for s in common_seeds], dtype=float)
    vals_b = np.array([seed_map_b[s] for s in common_seeds], dtype=float)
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
    w_lo, w_hi = wilson_ci(cal_k, cal_n)

    summary: dict[str, Any] = {
        "n_seeds": len(seeds),
        "n_episodes": cal_n,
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
    """Aggregate benchmark episodes with seed-level independence and pre-registered contrasts."""
    norm = _normalize_records(records)
    present_regimes = [r for r in REGIMES if any(e["regime"] == r for e in norm)]
    present_methods = [m for m in METHODS if any(e["method"] == m for e in norm)]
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
    m_all_episodes: dict[str, list[dict[str, Any]]] = defaultdict(list)

    for e in norm:
        reg = str(e["regime"])
        meth = str(e["method"])
        s = int(e["seed"])
        rm_seed_buckets[(reg, meth)][s].append(e)
        m_seed_buckets[meth][s].append(e)
        m_all_episodes[meth].append(e)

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
        # Pooled abstention AUROC: positive class = unanswerable_boundary, score = final_epistemic
        eps = m_all_episodes[meth]
        y_unans = [1 if e["regime"] == "unanswerable_boundary" else 0 for e in eps]
        eu_scores = [float(e["final_epistemic"]) for e in eps]
        ov_summary["abstention_auroc"] = compute_auroc(y_unans, eu_scores)
        overall_by_method[meth] = ov_summary
        overall_seed_means[meth] = s_means

    # Pre-registered paired Wilcoxon contrasts (overall & per regime) on calibrated_acc and distractor_rate
    active_contrasts = [
        (a, b)
        for a, b in PREREGISTERED_CONTRASTS
        if a in present_methods and b in present_methods
    ]

    contrasts_overall: dict[str, list[dict[str, Any]]] = {}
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
        contrasts_overall[out_name] = _apply_contrast_adjustments(raw_list)

    contrasts_by_regime: dict[str, dict[str, list[dict[str, Any]]]] = {}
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
            contrasts_by_regime[reg][out_name] = _apply_contrast_adjustments(raw_list)

    return {
        "regimes": present_regimes,
        "methods": present_methods,
        "n_seeds": len(all_seeds),
        "n_episodes": len(norm),
        "by_regime_method": by_regime_method,
        "overall_by_method": overall_by_method,
        "contrasts_overall": contrasts_overall,
        "contrasts_by_regime": contrasts_by_regime,
    }
