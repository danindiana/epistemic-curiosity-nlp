"""Pre-registered policy threshold loader and unified dev-set threshold tuning (Round-2 Q2 & Q6).

All abstention and stopping gates in ``rag_agent.py`` read strictly from ``PolicyThresholds``
loaded from ``preregistration.json`` rather than hand-coded per-method float literals.
"""

from __future__ import annotations

import hashlib
import json
import pathlib
from dataclasses import asdict, dataclass, field
from typing import Any

import numpy as np

# Default location at repository root
DEFAULT_PREREG_PATH = pathlib.Path(__file__).resolve().parents[2] / "preregistration.json"

# Native uncertainty score used to gate each method under the unified dev-tuning protocol
METHOD_GATE_SCORE: dict[str, str] = {
    "fixed_topk_cosine": "none",
    "iterative_bm25_naive": "none",
    "shortest_first_rag": "final_epistemic",
    "entropy_only_rag": "final_total_entropy",
    "mind_uncertainty_rag": "final_total_entropy",
    "logtoku_dirichlet_rag": "final_epistemic",
    "committee_disagreement_rag": "final_epistemic",
    "committee_plus_sheaf": "final_epistemic",
    "fisher_rao_retrieval_rag": "final_epistemic",
    "gehc_nlp_belief_shift": "final_epistemic",
    "c_q_no_cost": "final_epistemic",
    "c_q_hybrid_curiosity": "final_epistemic",
}


@dataclass(frozen=True)
class PolicyThresholds:
    """Frozen stopping and abstention thresholds shared across all RAG policies."""

    # Per-method abstention threshold on each method's native uncertainty score
    abstain_thresholds: dict[str, float] = field(default_factory=dict)
    # Shared stopping thresholds (uniformly parameterized, zero per-method literals in rag_agent.py)
    stop_eu: float = 0.18
    stop_eu_resolved: float = 0.23
    stop_eu_corrob_max: float = 0.24
    stop_total_entropy: float = 0.72
    stop_mind_weighted_entropy: float = 0.55
    stop_committee_js: float = 0.08
    stop_committee_ret_disagree: float = 0.14
    stop_committee_eu: float = 0.19
    stop_fr_shift: float = 0.08
    stop_fr_eu: float = 0.22
    source_path: str | None = None
    prereg_sha256: str | None = None

    def abstain_threshold_for(self, method: str) -> float:
        """Return the frozen abstention threshold for ``method``."""
        if method in self.abstain_thresholds:
            return float(self.abstain_thresholds[method])
        score_key = METHOD_GATE_SCORE.get(method, "final_epistemic")
        if score_key == "final_total_entropy":
            return 1.05
        return 0.31

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d.pop("source_path", None)
        d.pop("prereg_sha256", None)
        return d


def default_policy_thresholds() -> PolicyThresholds:
    """Fallback uncalibrated thresholds used before dev tuning or when running outside the repo."""
    return PolicyThresholds(
        abstain_thresholds={
            "shortest_first_rag": 0.31,
            "entropy_only_rag": 1.05,
            "mind_uncertainty_rag": 1.05,
            "logtoku_dirichlet_rag": 0.31,
            "committee_disagreement_rag": 0.31,
            "committee_plus_sheaf": 0.31,
            "fisher_rao_retrieval_rag": 0.31,
            "gehc_nlp_belief_shift": 0.31,
            "c_q_no_cost": 0.31,
            "c_q_hybrid_curiosity": 0.31,
        }
    )


def load_preregistered_thresholds(path: pathlib.Path | None = None) -> PolicyThresholds:
    """Load frozen ``PolicyThresholds`` from ``preregistration.json``."""
    target = path if path is not None else DEFAULT_PREREG_PATH
    if not target.exists():
        return default_policy_thresholds()
    raw_bytes = target.read_bytes()
    sha = hashlib.sha256(raw_bytes).hexdigest()
    payload = json.loads(raw_bytes.decode("utf-8"))
    th = payload.get("thresholds", payload)
    base = default_policy_thresholds()
    merged_abstain = dict(base.abstain_thresholds)
    merged_abstain.update({k: float(v) for k, v in th.get("abstain_thresholds", {}).items()})
    return PolicyThresholds(
        abstain_thresholds=merged_abstain,
        stop_eu=float(th.get("stop_eu", base.stop_eu)),
        stop_eu_resolved=float(th.get("stop_eu_resolved", base.stop_eu_resolved)),
        stop_eu_corrob_max=float(th.get("stop_eu_corrob_max", base.stop_eu_corrob_max)),
        stop_total_entropy=float(th.get("stop_total_entropy", base.stop_total_entropy)),
        stop_mind_weighted_entropy=float(
            th.get("stop_mind_weighted_entropy", base.stop_mind_weighted_entropy)
        ),
        stop_committee_js=float(th.get("stop_committee_js", base.stop_committee_js)),
        stop_committee_ret_disagree=float(
            th.get("stop_committee_ret_disagree", base.stop_committee_ret_disagree)
        ),
        stop_committee_eu=float(th.get("stop_committee_eu", base.stop_committee_eu)),
        stop_fr_shift=float(th.get("stop_fr_shift", base.stop_fr_shift)),
        stop_fr_eu=float(th.get("stop_fr_eu", base.stop_fr_eu)),
        source_path=str(target),
        prereg_sha256=sha,
    )


def is_record_unanswerable(record: dict[str, Any]) -> bool:
    """Single canonical definition of unanswerable across scorer, tuner, Table 2, and AUROC (Round-6 Z4)."""
    if "is_unanswerable" in record and record["is_unanswerable"] is not None:
        return bool(record["is_unanswerable"])
    q_meta = record.get("query_metadata") or {}
    return bool(
        record.get("regime") == "unanswerable_boundary"
        or q_meta.get("unanswerable")
        or q_meta.get("is_link_tie")
    )


def record_abstains(record: dict[str, Any], score_key: str, threshold: float) -> bool:
    """Single canonical abstention predicate shared by scorer, tuner, Table 2, and bootstrap CIs (Round-8 B5)."""
    no_cand = record.get("best_candidate") is None
    forced_tie = bool(record.get("forced_tie_abstain", False))
    has_conflict = bool(record.get("has_unresolved_conflict", False))
    return bool(no_cand or forced_tie or has_conflict or (float(record[score_key]) > threshold))


def evaluate_posthoc_gate(
    records: list[dict[str, Any]],
    score_key: str,
    threshold: float,
) -> float:
    """Compute calibrated accuracy under the shared ``record_abstains`` predicate."""
    if not records:
        return 0.0
    hits = 0
    for r in records:
        abstain = record_abstains(r, score_key, threshold)
        is_unans = is_record_unanswerable(r)
        if is_unans:
            if abstain:
                hits += 1
        else:
            if (not abstain) and bool(r.get("candidate_matches_gold", False)):
                hits += 1
    return float(hits / len(records))


def tune_single_threshold_on_dev(
    dev_records: list[dict[str, Any]],
    score_key: str,
) -> tuple[float, float]:
    """Unified dev-set threshold optimizer: maximize dev calibrated accuracy (tie-break by midpoint).

    Returns ``(best_threshold, dev_calibrated_acc)``.
    """
    if not dev_records or score_key == "none":
        return (99.0, 0.0)

    raw_scores = sorted({round(float(r[score_key]), 5) for r in dev_records})
    # Evaluate midpoints between consecutive observed dev scores plus sentinel boundaries
    candidates: list[float] = [max(0.0, raw_scores[0] - 0.01)]
    for i in range(len(raw_scores) - 1):
        candidates.append(round(0.5 * (raw_scores[i] + raw_scores[i + 1]), 5))
    candidates.append(round(raw_scores[-1] + 0.01, 5))

    best_acc = -1.0
    best_ts: list[float] = []
    for t in candidates:
        acc = evaluate_posthoc_gate(dev_records, score_key, t)
        if acc > best_acc + 1e-12:
            best_acc = acc
            best_ts = [t]
        elif abs(acc - best_acc) <= 1e-12:
            best_ts.append(t)

    # Choose the median of the optimal plateau for maximum margin on held-out
    chosen_t = float(round(float(np.median(best_ts)), 5)) if best_ts else 0.31
    return chosen_t, float(best_acc)


def tune_all_method_thresholds(
    dev_records: list[dict[str, Any]],
    methods: tuple[str, ...],
) -> tuple[dict[str, float], dict[str, dict[str, float]]]:
    """Apply the identical dev-tuning rule to every gated method."""
    abstain_map: dict[str, float] = {}
    diagnostics: dict[str, dict[str, float]] = {}
    for m in methods:
        score_key = METHOD_GATE_SCORE.get(m, "none")
        if score_key == "none":
            continue
        m_recs = [r for r in dev_records if r["method"] == m]
        if not m_recs:
            continue
        t_opt, dev_acc = tune_single_threshold_on_dev(m_recs, score_key)
        abstain_map[m] = t_opt
        diagnostics[m] = {
            "score_key": score_key,  # type: ignore[dict-item]
            "tuned_threshold": t_opt,
            "dev_calibrated_acc": dev_acc,
        }
    return abstain_map, diagnostics
