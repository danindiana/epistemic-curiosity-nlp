"""Core typed data structures shared across retrieval, uncertainty, auditing, and RAG benchmarks."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

RegimeName = Literal[
    "clean_multihop",
    "boilerplate_noisy_tv",
    "lexical_decoy_trap",
    "contradiction_audit",
    "unanswerable_boundary",
]

DocKind = Literal[
    "evidence",
    "boilerplate",
    "lexical_decoy",
    "contradiction",
    "resolution",
    "background",
]

QueryType = Literal[
    "inference",
    "comparison",
    "temporal",
    "contradiction",
    "null",
]

ActionKind = Literal["search", "read", "distill", "answer", "abstain"]


@dataclass(frozen=True)
class Document:
    """A single document or passage chunk inside a corpus."""

    doc_id: str
    title: str
    text: str
    tokens: int
    kind: DocKind = "background"
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ClaimTriple:
    """Structured factual assertion extracted from a document for sheaf consistency checking."""

    subject: str
    predicate: str
    value: str
    polarity: float  # +1.0 for affirmative, -1.0 for negated/contradicted, or numeric projection
    doc_id: str
    span: str
    confidence: float = 1.0
    is_authoritative: bool = False
    published_date: str | None = None  # ISO YYYY-MM-DD parsed from document prose (general recency)
    published_ord: int | None = None  # date.toordinal() for exact recency ordering without phrase lists
    date_granularity: int = 3  # 0=day, 1=month, 2=quarter, 3=none
    is_provisional: bool = False  # True if sentence indicates copied/unchecked echo without new test
    is_superseding: bool = False  # True if explicit active supersession/erratum claim
    is_deprecated: bool = False  # True if self-referential passive deprecation marks this claim obsolete (Z1)
    is_body_reinforced: bool = False  # Deprecated metadata flag; never used as link-strength label (Z9)
    is_scoped_negation: bool = False  # True if negative link is qualified by a trailing locative/contextual scope (Z1/Y5)
    is_directed_link: bool = False  # True if syntax determines directed dependency subject -> value (Round-7 A3)
    referenced_values: tuple[str, ...] = ()  # Non-asserted rival values mentioned in same doc (S2a)


@dataclass(frozen=True)
class QueryTask:
    """A single multi-hop QA, contradiction-audit, or abstention benchmark query."""

    query_id: str
    question: str
    regime: RegimeName
    query_type: QueryType
    required_doc_ids: tuple[str, ...]
    gold_answer: str | None  # None iff unanswerable (abstain expected)
    answer_aliases: tuple[str, ...] = ()
    distractor_doc_ids: tuple[str, ...] = ()
    contradictory_pairs: tuple[tuple[str, str], ...] = ()
    seed_entities: tuple[str, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class RetrievalHit:
    """Single document retrieved from the hybrid Fisher-Rao / lexical / dense index."""

    doc_id: str
    score: float
    cosine_score: float
    fisher_rao_dist: float
    access_count: int
    channel_scores: dict[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class UncertaintyEstimate:
    """Decomposed epistemic vs. aleatoric uncertainty & belief-shift telemetry."""

    total_entropy: float
    aleatoric: float
    epistemic: float
    committee_js: float
    fisher_rao_shift: float
    dirichlet_strength: float
    should_search: bool
    should_abstain: bool


@dataclass(frozen=True)
class ContradictionWitness:
    """An algebraically detected cellular-sheaf H^1 contradiction across documents."""

    entity: str
    predicate: str
    doc_ids: tuple[str, ...]
    values: tuple[str, ...]
    coboundary_energy: float
    resolved: bool
    resolution_doc_id: str | None = None


@dataclass(frozen=True)
class EpisodeResult:
    """Complete evaluation record for a single (regime, method, seed, query) episode."""

    query_id: str
    regime: RegimeName
    method: str
    seed: int
    predicted_answer: str | None
    abstained: bool
    exact_match: bool
    token_f1: float
    calibrated_correct: bool  # True if answerable & EM, OR unanswerable & abstained
    required_doc_recall: float
    distractor_rate: float
    boilerplate_rate: float
    decoy_rate: float
    contradiction_recall: float
    total_tokens_read: int
    num_search_steps: int
    mean_belief_shift_fr: float
    final_epistemic: float
    final_aleatoric: float
    final_total_entropy: float = 0.0
    final_committee_js: float = 0.0
    best_candidate: str | None = None
    candidate_matches_gold: bool = False
    wrong_answered: bool = False
    is_unanswerable: bool = False  # Canonical ground truth: gold_answer is None (Round-6 Z4)
    forced_tie_abstain: bool = False  # Rule-based abstention on observed tied link conflict (Round-6 Z3)
    has_unresolved_conflict: bool = False  # Rule-based abstention on open unresolved H^1 conflict (Round-7 A4)
    rule_only_answerable: bool = False  # Pure structural rule: linked value reached, cmp complete, no conflict/tie (Round-7 A4)
    query_metadata: dict[str, Any] = field(default_factory=dict)
    trace: list[dict[str, Any]] = field(default_factory=list)
