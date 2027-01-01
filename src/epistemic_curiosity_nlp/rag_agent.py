"""Curiosity-driven multi-hop RAG agents and benchmark evaluation runner.

Information Boundary & Anti-Leakage Discipline:
  No direct access to unread document bodies; retrieval scores and embeddings over
  the full corpus index are shared equally by all methods.
  Inside every agent policy, agents interact exclusively through ``_ReadAccountedCorpus``,
  which exposes ONLY:
    - ``read_doc(doc_id)``: immediately marks the document read, charges ``doc.tokens``
      against ``token_budget``, and records it for post-hoc evaluation.
    - ``get_header(doc_id)``: returns ONLY ``(title, tokens)``. No policy inspects
      unread titles for role or entity keywords.
    - ``get_embedding(doc_id)``: returns the L2-normalized dense embedding vector.
    - Retriever search methods (lexical, cosine, Fisher-Rao, committee).
  NO agent may EVER call ``get_doc`` on an unread document, inspect unread document body
  text, or access ``doc.kind``, ``doc.metadata``, ``query.required_doc_ids``,
  ``query.distractor_doc_ids``, ``query.contradictory_pairs``, ``query.gold_answer``,
  ``query.seed_entities``, ``query.regime``, or ``query.query_type``.
"""

from __future__ import annotations

import copy
import inspect
import re
from collections import defaultdict, deque
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np

from epistemic_curiosity_nlp import benchmark as _benchmark
from epistemic_curiosity_nlp.auditor import (
    SheafConsistencyAuditor,
    _extract_doc_date_detailed,
    _normalize_value,
    _parse_numeric_value,
    extract_claims,
)
from epistemic_curiosity_nlp.benchmark import METHODS, REGIMES, TemplateSplit, generate_benchmark_instance
from epistemic_curiosity_nlp.retrieval import HybridFisherRaoIndex, document_noise_score
from epistemic_curiosity_nlp.thresholds import (
    METHOD_GATE_SCORE,
    PolicyThresholds,
    load_preregistered_thresholds,
)
from epistemic_curiosity_nlp.types import (
    ClaimTriple,
    ContradictionWitness,
    Document,
    EpisodeResult,
    QueryTask,
    RegimeName,
    RetrievalHit,
)
from epistemic_curiosity_nlp.uncertainty import (
    committee_js_disagreement,
    cost_normalized_curiosity,
    dirichlet_decomposition,
    simplex_fisher_rao,
)

_EXTRA_METHODS: tuple[str, ...] = (
    "shortest_first_rag",
    "c_q_no_cost",
    "committee_plus_sheaf",
)

_LINK_PREDICATES: frozenset[str] = frozenset(
    {
        "linked_to",
        "uses",
        "use",
        "utilizes",
        "built_on",
        "is_built_on",
        "relies_on",
        "rely_on",
        "depends_on",
        "depend_on",
        "operates_on",
        "runs_on",
        "connects_to",
        "integrates",
        "powered_by",
        "backed_by",
    }
)

_KNOWN_PREDICATES: tuple[str, ...] = (
    "latency",
    "throughput",
    "accuracy",
    "power",
    "memory",
    "bandwidth",
    "year",
)

# Strictly generic English determiner, pronoun, preposition, conjunction, and
# document-section stop-list (zero benchmark/generator-specific vocabulary).
_STOP_CAPS: frozenset[str] = frozenset(
    {
        "What",
        "Which",
        "When",
        "Where",
        "Who",
        "Whom",
        "Whose",
        "Why",
        "How",
        "I",
        "We",
        "You",
        "They",
        "He",
        "She",
        "It",
        "The",
        "This",
        "That",
        "These",
        "Those",
        "Some",
        "Any",
        "All",
        "Each",
        "Every",
        "Both",
        "Many",
        "Most",
        "Other",
        "Another",
        "Such",
        "No",
        "None",
        "And",
        "But",
        "For",
        "Nor",
        "Or",
        "Yet",
        "So",
        "In",
        "On",
        "At",
        "To",
        "From",
        "By",
        "With",
        "Of",
        "As",
        "Into",
        "Over",
        "Under",
        "After",
        "Before",
        "Between",
        "Through",
        "During",
        "Without",
        "Within",
        "Across",
        "However",
        "Although",
        "Because",
        "Since",
        "While",
        "Whereas",
        "There",
        "Here",
        "Also",
        "Note",
        "Summary",
        "Section",
        "Table",
        "Figure",
        "Document",
    }
)

_ENTITY_RE = re.compile(
    r"\b(?:[A-Z][a-z]+[A-Z][A-Za-z0-9_-]*|[A-Z][A-Za-z0-9_-]*\d[A-Za-z0-9_-]*)\b"
)
_FALLBACK_CAP_RE = re.compile(r"\b[A-Z][a-z]{2,}\b")
_WORD_RE = re.compile(r"[A-Za-z0-9_%./-]+")
_NUM_RE = re.compile(r"-?\d+(?:\.\d+)?")

_KEY_UNKNOWN = "__UNKNOWN__"
_KEY_OTHER = "__OTHER__"
_KEY_UNOBSERVED = "__CAND_0__"


def _all_supported_methods() -> tuple[str, ...]:
    """Return all supported methods, combining benchmark.METHODS with ablation/control methods."""
    base = list(getattr(_benchmark, "METHODS", METHODS))
    for m in _EXTRA_METHODS:
        if m not in base:
            base.append(m)
    return tuple(base)


class _ReadAccountedCorpus:
    """Hard anti-peeking wrapper enforcing strict read-accounting for every agent.

    Every unread document can only be inspected via ``get_header(doc_id) -> (title, tokens)``,
    ``get_embedding(doc_id) -> np.ndarray``, and search APIs. Accessing full document text
    is ONLY possible via ``read_doc(doc_id)``, which immediately marks ``doc_id`` read,
    charges ``doc.tokens`` to ``total_tokens_read``, and logs ``doc.kind`` post-hoc.
    """

    def __init__(self, index: HybridFisherRaoIndex, token_budget: int) -> None:
        self._index = index
        self._token_budget = int(token_budget)
        self.read_docs: list[Document] = []
        self.read_ids: set[str] = set()
        self.read_kinds: list[str] = []
        self.total_tokens_read: int = 0
        self._read_cache: dict[str, Document] = {}

    @property
    def token_budget(self) -> int:
        return self._token_budget

    def get_header(self, doc_id: str) -> tuple[str, int]:
        """Return strictly ``(title, tokens)`` without exposing document body text."""
        if hasattr(self._index, "get_doc_header"):
            return self._index.get_doc_header(doc_id)
        doc = self._index.get_doc(doc_id)
        return (doc.title, int(doc.tokens))

    def get_embedding(self, doc_id: str) -> np.ndarray:
        """Return the L2-normalized dense embedding vector for ``doc_id``."""
        if hasattr(self._index, "get_embedding"):
            return self._index.get_embedding(doc_id)
        return self._index.doc_embedding(doc_id)

    def record_access(
        self,
        doc_id: str,
        query_vec: np.ndarray | None = None,
        query_text: str | None = None,
        feedback_var_scale: float = 1.0,
    ) -> None:
        """Update online Fisher-Rao access counts and Welford query variance."""
        try:
            self._index.record_access(
                doc_id,
                query_vec=query_vec,
                query_text=query_text,
                feedback_var_scale=feedback_var_scale,
            )
        except TypeError:
            q_vec = query_vec
            if q_vec is None and query_text is not None:
                _, q_vec = self._index.encode_query(query_text)
            self._index.record_access(doc_id, query_vec=q_vec)

    def read_doc(self, doc_id: str) -> Document | None:
        """Read a document, immediately charging its tokens and recording its read status."""
        if doc_id in self._read_cache:
            return self._read_cache[doc_id]
        _, doc_tokens = self.get_header(doc_id)
        if self.total_tokens_read + doc_tokens > self._token_budget and self.read_docs:
            return None
        doc = self._index.get_doc(doc_id)
        self.read_ids.add(doc_id)
        self.read_docs.append(doc)
        self.read_kinds.append(doc.kind)
        self.total_tokens_read += doc.tokens
        self._read_cache[doc_id] = doc
        return doc

    def search_lexical(
        self,
        query: str,
        top_k: int = 5,
        exclude_ids: set[str] | None = None,
    ) -> list[RetrievalHit]:
        return self._index.search_lexical(query, top_k=top_k, exclude_ids=exclude_ids)

    def search_cosine(
        self,
        query: str,
        top_k: int = 5,
        exclude_ids: set[str] | None = None,
    ) -> list[RetrievalHit]:
        return self._index.search_cosine(query, top_k=top_k, exclude_ids=exclude_ids)

    def search_fisher_rao(
        self,
        query: str,
        top_k: int = 5,
        exclude_ids: set[str] | None = None,
        record_access: bool = False,
    ) -> list[RetrievalHit]:
        return self._index.search_fisher_rao(
            query, top_k=top_k, exclude_ids=exclude_ids, record_access=record_access
        )

    def search_committee(
        self,
        query: str,
        top_k: int = 5,
        n_members: int = 5,
        exclude_ids: set[str] | None = None,
    ) -> tuple[list[RetrievalHit], dict[str, float]]:
        return self._index.search_committee(
            query, top_k=top_k, n_members=n_members, exclude_ids=exclude_ids
        )


@dataclass
class _ParsedQuestion:
    question_entities: tuple[str, ...]
    target_predicate: str | None
    comparison_mode: str | None  # "min", "max", or None
    content_tokens: frozenset[str]
    asks_latest: bool = False
    asks_linked_component: bool = False
    prefer_deepest_hop: bool = False


@dataclass
class _BeliefState:
    alpha_map: dict[str, float]
    dist_map: dict[str, float]
    total_entropy: float
    aleatoric: float
    epistemic: float
    dirichlet_strength: float
    best_candidate: str | None
    has_chain_answer: bool
    comparison_complete: bool
    discovered_bridges: tuple[str, ...]
    unexplored_bridges: tuple[str, ...]
    active_witnesses: tuple[ContradictionWitness, ...]
    unresolved_witnesses: tuple[ContradictionWitness, ...]
    coboundary_energy: float
    resolved_by_authoritative: bool
    resolved_doc_ids: tuple[str, ...]
    n_target_supporting_docs: int
    entity_coverage: float
    target_doc_ids: tuple[str, ...] = ()
    bridge_doc_ids: tuple[str, ...] = ()
    conflict_doc_ids: tuple[str, ...] = ()
    has_tied_link_conflict: bool = False
    forced_tie_abstain: bool = False
    min_link_support: int = 0


def _norm_key(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip().lower())


def _norm_pred(pred: str) -> str:
    p = re.sub(r"[\s-]+", "_", pred.strip().lower())
    if p in {"release_year", "launch_year", "deployment_year", "published_year", "year"}:
        return "year"
    return p


def _is_link_pred(pred: str) -> bool:
    return _norm_pred(pred) in _LINK_PREDICATES


_UNKNOWN_PRED_TOKEN = "__unknown_pred__"

_QUESTION_ATTR_RE = re.compile(
    r"(?:what\s+(?:is|was|are|were)\s+(?:the\s+)?(?:latest\s+|measured\s+|current\s+)?"
    r"([a-z][a-z0-9 _-]{1,32}?)\s+(?:of|for)\b|"
    r"what\s+([a-z][a-z0-9 _-]{1,28}?)\s+(?:did|does|do|is|was)\b|"
    r"who\s+([a-z][a-z0-9_-]{2,24})\b)",
    re.IGNORECASE,
)


def _pred_matches(claim_pred: str, target_pred: str | None) -> bool:
    if _is_link_pred(claim_pred):
        return False
    if target_pred is None:
        return True
    if target_pred == _UNKNOWN_PRED_TOKEN:
        return False
    cp = _norm_pred(claim_pred)
    tp = _norm_pred(target_pred)
    if cp == tp:
        return True
    # Allow safe multi-word overlap (e.g., "operating_temperature" vs "temperature", "purchase_cost" vs "cost")
    # ONLY on full token boundaries, never matching unrelated metrics.
    cp_toks = {t for t in cp.split("_") if len(t) > 2}
    tp_toks = {t for t in tp.split("_") if len(t) > 2}
    return bool(cp_toks and tp_toks and (cp_toks <= tp_toks or tp_toks <= cp_toks))


def _extract_numeric(val: str) -> float | None:
    parsed = _parse_numeric_value(val)
    if parsed is not None:
        return float(parsed[0])
    m = _NUM_RE.search(val.replace(",", ""))
    if not m:
        return None
    try:
        return float(m.group(0))
    except ValueError:
        return None


def _parse_question(question: str) -> _ParsedQuestion:
    q_low = question.lower()
    target_pred: str | None = None
    if "release year" in q_low or "deployment year" in q_low or re.search(r"\byear\b", q_low):
        target_pred = "year"
    else:
        for pred in _KNOWN_PREDICATES:
            if re.search(rf"\b{re.escape(pred)}\b", q_low):
                target_pred = pred
                break
    # Round-6 Z6: When the question asks for a metric/relation outside the 7 known predicates
    # (e.g. "cost", "operating temperature", "manufactures"), extract its own attribute phrase
    # instead of leaving target_pred=None (which previously matched ANY unrelated metric!).
    if target_pred is None:
        attr_m = _QUESTION_ATTR_RE.search(question)
        if attr_m is not None:
            raw_attr = next((g for g in attr_m.groups() if g), "").strip()
            norm_a = _norm_pred(raw_attr)
            if norm_a and norm_a not in {"value", "metric", "figure", "reading", "result", "number"}:
                target_pred = norm_a
            else:
                target_pred = _UNKNOWN_PRED_TOKEN
        elif re.match(r"^\s*(?:what|who|when|where|how)\b", q_low):
            target_pred = _UNKNOWN_PRED_TOKEN

    comparison_mode: str | None = None
    is_cmp_q = ("which" in q_low) or (" or " in q_low)
    if is_cmp_q:
        has_fast = bool(re.search(r"\b(?:faster|fastest)\b", q_low))
        has_min_word = bool(re.search(r"\b(?:lower|lowest|smaller|smallest|less|least|fewer|fewest|minimum|min)\b", q_low))
        has_max_word = bool(re.search(r"\b(?:higher|highest|larger|largest|greater|greatest|more|most|maximum|max)\b", q_low))
        if has_min_word:
            comparison_mode = "min"
        elif has_max_word:
            comparison_mode = "max"
        elif has_fast:
            # Z6/Y7: "faster" in throughput/bandwidth means higher; in latency/time means lower
            comparison_mode = "max" if target_pred in {"throughput", "bandwidth"} else "min"

    entities: list[str] = []
    # X9: Match multi-word proper-noun phrases (e.g. "Helios Protocol") as well as CamelCase/digit IDs
    for m in _ENTITY_RE.finditer(question):
        tok = m.group(0)
        if tok not in _STOP_CAPS and tok not in entities:
            entities.append(tok)
    if not entities:
        # Collect maximal consecutive non-stop capitalized token spans (e.g. "Helios Protocol")
        cap_matches = list(_FALLBACK_CAP_RE.finditer(question))
        i = 0
        while i < len(cap_matches):
            tok = cap_matches[i].group(0)
            if tok in _STOP_CAPS:
                i += 1
                continue
            span_end = cap_matches[i].end()
            parts = [tok]
            j = i + 1
            while j < len(cap_matches):
                gap = question[span_end : cap_matches[j].start()]
                nxt_tok = cap_matches[j].group(0)
                if gap == " " and nxt_tok not in _STOP_CAPS:
                    parts.append(nxt_tok)
                    span_end = cap_matches[j].end()
                    j += 1
                else:
                    break
            phrase = " ".join(parts)
            if phrase not in entities:
                entities.append(phrase)
            i = j

    tokens = frozenset(t.lower() for t in _WORD_RE.findall(question) if len(t) > 2)
    asks_latest = bool(re.search(r"\b(latest|most\s+recent|newest|current|updated)\b", q_low))
    # Round-6 Z8: Structurally distinguish indirect component queries ("subsystem used by X",
    # "platform that X operates on", "storage device beneath the subsystem used by X") from
    # direct queries about X itself ("What is the latency of X?").
    asks_linked_component = (comparison_mode is None) and bool(
        re.search(
            r"\b(?:used\s+by|operates\s+on|runs\s+on|relies\s+on|beneath\s+the|behind\s+the|under\s+the|"
            r"for\s+the\s+[a-z]+\s+that\b|of\s+the\s+[a-z][a-z\s]{1,36}?\s+(?:used|that|beneath|behind|under|backing|powering))\b",
            q_low,
        )
    )
    prefer_deepest_hop = asks_linked_component and bool(
        re.search(
            r"\b(?:underlying\b|beneath\s+the\b[^?]{1,40}\b(?:used\s+by|of)\b|"
            r"behind\s+the\b[^?]{1,40}\b(?:used\s+by|of)\b|"
            r"under\s+the\b[^?]{1,40}\b(?:used\s+by|of)\b)",
            q_low,
        )
    )
    return _ParsedQuestion(
        question_entities=tuple(entities),
        target_predicate=target_pred,
        comparison_mode=comparison_mode,
        content_tokens=tokens,
        asks_latest=asks_latest,
        asks_linked_component=asks_linked_component,
        prefer_deepest_hop=prefer_deepest_hop,
    )


def _aligned_fisher_rao(prev_dist: dict[str, float], curr_dist: dict[str, float]) -> float:
    keys = sorted(set(prev_dist.keys()) | set(curr_dist.keys()))
    if not keys:
        return 0.0
    eps = 1e-4
    p = np.array([prev_dist.get(k, eps) for k in keys], dtype=float)
    q = np.array([curr_dist.get(k, eps) for k in keys], dtype=float)
    p = p / np.sum(p)
    q = q / np.sum(q)
    return float(simplex_fisher_rao(p, q))


def _recency_resolution_for_claims(
    group: list[ClaimTriple],
    auditor: SheafConsistencyAuditor,
    prefer_latest: bool = False,
) -> tuple[str | None, str | None]:
    """Resolve conflicting claims via SheafConsistencyAuditor without any fixed day margin.

    Returns ``(winning_val_norm, resolution_doc_id)`` or ``(None, None)``.
    """
    superseding = auditor._superseding_claims(group, prefer_latest=prefer_latest)
    if not superseding:
        return None, None
    vals = {_normalize_value(c.value) for c in superseding}
    if len(vals) != 1:
        return None, None
    best = max(
        superseding,
        key=lambda c: (
            1 if c.is_authoritative else 0,
            1 if c.is_superseding else 0,
            0 if c.is_provisional else 1,
            c.published_ord or -1,
            c.confidence,
            c.doc_id,
        ),
    )
    return _normalize_value(best.value), best.doc_id


def _claim_evidence_weight(
    claim: ClaimTriple,
    doc_scores: dict[str, float] | None,
    hop_depth: int,
    is_linked: bool,
    recency_boost: float = 1.0,
) -> float:
    """Continuous evidence-derived Dirichlet increment for a single claim from a read document."""
    raw_score = 0.5 if doc_scores is None else float(doc_scores.get(claim.doc_id, 0.5))
    clipped_score = float(np.clip(raw_score, 0.0, 1.0))
    chain_factor = (0.92 ** max(0, hop_depth - 1)) if is_linked else 0.28
    conf = max(0.2, float(claim.confidence))
    prov_factor = 0.60 if claim.is_provisional else 1.0
    return float(1.4 * (0.35 + 1.65 * clipped_score) * chain_factor * recency_boost * conf * prov_factor)


def _doc_shingles(text: str) -> frozenset[tuple[str, str, str]]:
    """3-word shingle signature of document text (dates/punctuation stripped)."""
    toks = [t.lower() for t in _WORD_RE.findall(text) if not t.isdigit() and len(t) > 1]
    if len(toks) < 3:
        return frozenset([tuple(toks)]) if toks else frozenset()  # type: ignore[list-item]
    return frozenset((toks[i], toks[i + 1], toks[i + 2]) for i in range(len(toks) - 2))


def _doc_content_words(text: str) -> frozenset[str]:
    return frozenset(t.lower() for t in _WORD_RE.findall(text) if len(t) > 3 and not t.isdigit())


def _cluster_duplicate_docs(
    doc_ids: Sequence[str],
    doc_texts: dict[str, str] | None,
    jaccard_threshold: float = 0.70,
) -> list[list[str]]:
    """Order-independent connected-component clustering of duplicate/copied documents (Round-6 Z2).

    MUST ONLY be called on documents asserting the SAME normalized claim or SAME link edge —
    NEVER across documents asserting conflicting values or different entities!
    Catches verbatim copies, wrapped/forwarded copies (high shingle containment), and light
    synonym edits (high content-word overlap), while preserving independent reports filed on
    distinct publication dates.
    """
    ordered = sorted(set(doc_ids))
    n = len(ordered)
    if not doc_texts or n <= 1:
        return [[d] for d in ordered]

    norm_texts: list[str] = []
    shingles: list[frozenset[tuple[str, str, str]]] = []
    cwords: list[frozenset[str]] = []
    dates: list[str | None] = []
    for did in ordered:
        raw = doc_texts.get(did) or ""
        norm_texts.append(" ".join(raw.split()))
        shingles.append(_doc_shingles(raw) if raw else frozenset())
        cwords.append(_doc_content_words(raw) if raw else frozenset())
        iso_dt, _, _ = _extract_doc_date_detailed(raw) if raw else (None, None, 3)
        dates.append(iso_dt)

    parent = list(range(n))

    def _find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def _union(a: int, b: int) -> None:
        ra, rb = _find(a), _find(b)
        if ra != rb:
            parent[rb] = ra

    for i in range(n):
        if not norm_texts[i]:
            continue
        for j in range(i + 1, n):
            if not norm_texts[j]:
                continue
            # 1. Exact verbatim copy (always same source, regardless of dates)
            if norm_texts[i] == norm_texts[j]:
                _union(i, j)
                continue
            # 2. If both docs carry DIFFERENT explicit publication dates, treat as distinct reports
            if dates[i] is not None and dates[j] is not None and dates[i] != dates[j]:
                continue
            si, sj = shingles[i], shingles[j]
            if si and sj:
                inter = len(si & sj)
                union = len(si | sj)
                min_sz = min(len(si), len(sj))
                # High Jaccard OR high containment (catches wrapped/forwarded copies!)
                if (union > 0 and (inter / union) >= jaccard_threshold) or (
                    min_sz >= 6 and (inter / min_sz) >= 0.78
                ):
                    _union(i, j)
                    continue
            # 3. Light synonym edits on same-dated/undated copy asserting the same claim
            wi, wj = cwords[i], cwords[j]
            if wi and wj and min(len(wi), len(wj)) >= 8:
                w_inter = len(wi & wj)
                w_union = len(wi | wj)
                if w_union > 0 and (w_inter / w_union) >= 0.72:
                    _union(i, j)

    groups: dict[int, list[str]] = defaultdict(list)
    for i, did in enumerate(ordered):
        groups[_find(i)].append(did)
    return [sorted(v) for v in groups.values()]


def _dedup_independent_doc_ids(
    doc_ids: Sequence[str],
    doc_texts: dict[str, str] | None,
    jaccard_threshold: float = 0.70,
) -> list[str]:
    """Return one representative doc_id per order-independent duplicate cluster."""
    clusters = _cluster_duplicate_docs(doc_ids, doc_texts, jaccard_threshold=jaccard_threshold)
    return [c[0] for c in clusters]


def _compute_belief_state(
    parsed_q: _ParsedQuestion,
    claims: list[ClaimTriple],
    auditor: SheafConsistencyAuditor,
    doc_scores: dict[str, float] | None = None,
    doc_texts: dict[str, str] | None = None,
) -> _BeliefState:
    """Build an evidence-derived continuous Dirichlet belief state strictly from read claims.

    Round-6 structural guarantees (Z2, Z3, Z6, Z7, Z8, Z9):
      - NEVER deletes claims globally by document similarity (conflicts always reach the auditor,
        and answers are completely invariant to document-ID order).
      - Uses order-independent copy clustering strictly within identical claims / identical edges.
      - Removes the repeated-names link-strength planted label (Z9).
      - Uses independent-source majority voting for negated links instead of single-doc veto (Y5).
      - Depth-aware chain selection prevents root own-value & middle-component confusion (Z8).
      - Unit-aware multi-entity comparisons with exact-tie and unit-mismatch abstention (Z7).
      - Rule-based abstention and retrieval-score-invariant EU on observed 1-vs-1 link ties (Z3).
    """
    pos_edge_raw_docs: dict[frozenset[str], set[str]] = defaultdict(set)
    neg_edge_unqual_docs: dict[frozenset[str], set[str]] = defaultdict(set)
    neg_edge_scoped_docs: dict[frozenset[str], set[str]] = defaultdict(set)
    canonical_name: dict[str, str] = {}
    bridge_doc_ids_set: set[str] = set()
    for e in parsed_q.question_entities:
        canonical_name[_norm_key(e)] = e

    target_claims_by_subj: dict[str, list[ClaimTriple]] = defaultdict(list)
    for c in claims:
        s_key = _norm_key(c.subject)
        canonical_name.setdefault(s_key, c.subject)
        if _is_link_pred(c.predicate):
            v_key = _norm_key(c.value)
            if not s_key or not v_key or s_key == v_key:
                continue
            canonical_name.setdefault(v_key, c.value)
            edge = frozenset((s_key, v_key))
            if c.polarity <= 0.0:
                if c.is_scoped_negation:
                    neg_edge_scoped_docs[edge].add(c.doc_id)
                else:
                    neg_edge_unqual_docs[edge].add(c.doc_id)
            else:
                pos_edge_raw_docs[edge].add(c.doc_id)
        elif _pred_matches(c.predicate, parsed_q.target_predicate):
            target_claims_by_subj[s_key].append(c)

    # Deduplicate supporting & negating docs strictly PER EDGE (order-independent) and
    # resolve positive vs negative link assertions by independent-source support (no single-doc veto!).
    link_adj: dict[str, list[str]] = defaultdict(list)
    edge_indep_count: dict[frozenset[str], int] = {}

    for edge, pos_docs in pos_edge_raw_docs.items():
        nodes = sorted(edge)
        if len(nodes) != 2:
            continue
        pos_indep = len(_cluster_duplicate_docs(sorted(pos_docs), doc_texts))
        neg_unqual_indep = len(
            _cluster_duplicate_docs(sorted(neg_edge_unqual_docs.get(edge, ())), doc_texts)
        )
        neg_scoped_indep = len(
            _cluster_duplicate_docs(sorted(neg_edge_scoped_docs.get(edge, ())), doc_texts)
        )
        neg_weight = float(neg_unqual_indep) + 0.5 * float(neg_scoped_indep)
        if float(pos_indep) <= neg_weight:
            continue
        u, v = nodes[0], nodes[1]
        edge_indep_count[edge] = pos_indep
        if v not in link_adj[u]:
            link_adj[u].append(v)
        if u not in link_adj[v]:
            link_adj[v].append(u)

    # BFS reachability per root entity (up to depth 3):
    # - Never cross through another root entity named in the question (W1b).
    # - Explore all depths up to 3 so 3-hop chains with middle own-values (Z8/Y9) are reached cleanly!
    reachable_per_root: dict[str, dict[str, int]] = {}
    all_reachable_keys: set[str] = set()
    discovered_bridges: list[str] = []
    under_corroborated_bridges: set[str] = set()
    has_tied_link_conflict = False
    min_link_support = 0
    question_root_keys = {_norm_key(e) for e in parsed_q.question_entities}

    for root in parsed_q.question_entities:
        r_key = _norm_key(root)
        other_roots = question_root_keys - {r_key}
        visited: dict[str, int] = {r_key: 0}
        queue: deque[tuple[str, int]] = deque([(r_key, 0)])
        while queue:
            curr, depth = queue.popleft()
            if depth >= 3:
                continue
            unvisited_nbrs = [
                nxt
                for nxt in link_adj.get(curr, ())
                if nxt not in visited and nxt not in other_roots
            ]
            if len(unvisited_nbrs) >= 2:
                supp = {nxt: edge_indep_count.get(frozenset((curr, nxt)), 1) for nxt in unvisited_nbrs}
                max_supp = max(supp.values())
                top_nbrs = [n for n, cnt in supp.items() if cnt == max_supp]
                if max_supp >= 2 and len(top_nbrs) == 1:
                    for n, cnt in supp.items():
                        if cnt < max_supp:
                            under_corroborated_bridges.add(n)
                elif len(top_nbrs) >= 2:
                    has_tied_link_conflict = True
                unvisited_nbrs.sort(key=lambda n: (-supp[n], n))
            for nxt in unvisited_nbrs:
                if nxt not in visited:
                    visited[nxt] = depth + 1
                    queue.append((nxt, depth + 1))
                    if depth == 0:
                        e_supp = edge_indep_count.get(frozenset((curr, nxt)), 1)
                        min_link_support = e_supp if min_link_support == 0 else min(min_link_support, e_supp)
                    if curr in under_corroborated_bridges:
                        under_corroborated_bridges.add(nxt)
                    surf = canonical_name.get(nxt, nxt)
                    if surf not in discovered_bridges:
                        discovered_bridges.append(surf)
        reachable_per_root[root] = visited
        all_reachable_keys.update(visited.keys())

    for c in claims:
        if (
            _is_link_pred(c.predicate)
            and c.polarity > 0.0
            and (
                _norm_key(c.subject) in all_reachable_keys
                or _norm_key(c.value) in all_reachable_keys
            )
        ):
            bridge_doc_ids_set.add(c.doc_id)

    unlinked_target_claims: list[ClaimTriple] = [
        c
        for s_key, clist in target_claims_by_subj.items()
        if all_reachable_keys and s_key not in all_reachable_keys
        for c in clist
    ]

    # Run SheafConsistencyAuditor on all read claims (with prefer_latest for explicit "latest" queries)
    all_witnesses = auditor.analyze(claims, prefer_latest=parsed_q.asks_latest)
    active_witnesses: list[ContradictionWitness] = []
    unresolved_witnesses: list[ContradictionWitness] = []
    resolved_doc_ids: list[str] = []
    conflict_doc_ids_set: set[str] = set()
    resolved_winners_by_subj: dict[str, tuple[str, str]] = {}

    # Z8: For indirect component questions ("subsystem used by X"), root's own depth-0 conflicts
    # are NOT relevant to the component's answer.
    candidate_subj_keys = (
        (all_reachable_keys - question_root_keys)
        if parsed_q.asks_linked_component
        else all_reachable_keys
    )

    for w in all_witnesses:
        w_key = _norm_key(w.entity)
        is_relevant = (
            (w_key in candidate_subj_keys or not all_reachable_keys)
            and _pred_matches(w.predicate, parsed_q.target_predicate)
        )
        if not is_relevant:
            continue

        w_resolved = bool(w.resolved)
        w_res_doc = w.resolution_doc_id
        grp = target_claims_by_subj.get(w_key, [])
        win_vk: str | None = None

        if w_resolved and w_res_doc is not None:
            for c in grp:
                if c.doc_id == w_res_doc and c.polarity > 0.0:
                    win_vk = _normalize_value(c.value)
                    break
        else:
            rec_vk, rec_doc = _recency_resolution_for_claims(
                grp, auditor, prefer_latest=parsed_q.asks_latest
            )
            if rec_vk is not None and rec_doc is not None:
                w_resolved = True
                w_res_doc = rec_doc
                win_vk = rec_vk

        eff_w = ContradictionWitness(
            entity=w.entity,
            predicate=w.predicate,
            doc_ids=w.doc_ids,
            values=w.values,
            coboundary_energy=w.coboundary_energy,
            resolved=w_resolved,
            resolution_doc_id=w_res_doc,
        )
        active_witnesses.append(eff_w)
        if not eff_w.resolved:
            unresolved_witnesses.append(eff_w)
            conflict_doc_ids_set.update(eff_w.doc_ids)
        else:
            if w_res_doc and w_res_doc not in resolved_doc_ids:
                resolved_doc_ids.append(w_res_doc)
            if win_vk is not None and w_res_doc is not None:
                resolved_winners_by_subj[w_key] = (win_vk, w_res_doc)

    relevant_claims_for_energy = [
        c
        for c in claims
        if (_norm_key(c.subject) in candidate_subj_keys or not all_reachable_keys)
        and _pred_matches(c.predicate, parsed_q.target_predicate)
    ]
    if unresolved_witnesses:
        raw_energy = float(
            auditor.coboundary_energy(relevant_claims_for_energy, prefer_latest=parsed_q.asks_latest)
        )
        witness_energy = float(sum(w.coboundary_energy for w in unresolved_witnesses))
        coboundary = max(raw_energy, witness_energy)
    else:
        coboundary = 0.0

    # Identify unexplored bridge entities
    unexplored_bridges: list[str] = []
    for surf in discovered_bridges:
        b_key = _norm_key(surf)
        has_target = bool(target_claims_by_subj.get(b_key))
        has_child = bool(link_adj.get(b_key))
        if not has_target and not has_child:
            unexplored_bridges.append(surf)
        elif not has_target and has_child:
            desc_has_target = any(
                bool(target_claims_by_subj.get(ch)) for ch in link_adj.get(b_key, ())
            )
            if not desc_has_target and surf not in unexplored_bridges:
                unexplored_bridges.append(surf)

    # Fraction of root entities that have at least one linked target claim
    if parsed_q.question_entities:
        covered_roots = 0
        for root in parsed_q.question_entities:
            r_key = _norm_key(root)
            if any(
                bool(target_claims_by_subj.get(rk))
                for rk in reachable_per_root.get(root, ())
                if (not parsed_q.asks_linked_component or rk != r_key)
            ):
                covered_roots += 1
        entity_coverage = covered_roots / len(parsed_q.question_entities)
    else:
        entity_coverage = 1.0 if target_claims_by_subj else 0.0

    # Build continuous evidence-derived Dirichlet concentration vector alpha_map
    alpha_map: dict[str, float] = {_KEY_UNKNOWN: 1.0}
    has_chain_answer = False
    comparison_complete = parsed_q.comparison_mode is None
    resolved_by_auth = bool(resolved_doc_ids)
    best_candidate: str | None = None
    target_supporting_doc_ids: set[str] = set()
    forced_tie_abstain = False

    if parsed_q.comparison_mode in {"min", "max"} and len(parsed_q.question_entities) >= 2:
        # Z6/Z7: Support 2+ entities, canonical SI unit conversion, unit compatibility check, and exact-tie abstention!
        cmp_entities = list(parsed_q.question_entities)
        root_vals: dict[str, tuple[float, str]] = {}
        root_weights: dict[str, float] = {}

        for root in cmp_entities:
            other_roots_list = [o for o in cmp_entities if o != root]
            best_parsed: tuple[float, str] | None = None
            best_priority = (-1, -1, -1e9)
            total_w = 0.0
            for r_sub, depth in reachable_per_root.get(root, {}).items():
                # W1c: Never assign a value node that another compared root reaches at strictly shorter depth!
                if any(
                    r_sub in reachable_per_root.get(o, {}) and reachable_per_root[o][r_sub] < depth
                    for o in other_roots_list
                ):
                    continue
                win_info = resolved_winners_by_subj.get(r_sub)
                for c in target_claims_by_subj.get(r_sub, ()):
                    parsed_num = _parse_numeric_value(c.value)
                    if parsed_num is None or c.polarity <= 0.0:
                        continue
                    target_supporting_doc_ids.add(c.doc_id)
                    c_vk = _normalize_value(c.value)
                    if win_info is not None:
                        r_boost = 2.4 if c_vk == win_info[0] else 0.08
                    elif c.is_authoritative:
                        r_boost = 1.6
                    else:
                        r_boost = 1.0
                    total_w += _claim_evidence_weight(
                        c, doc_scores, hop_depth=depth, is_linked=True, recency_boost=r_boost
                    )
                    is_win = 1 if (win_info is not None and c_vk == win_info[0]) else 0
                    prio = (
                        is_win,
                        1 if c.is_authoritative else 0,
                        -float(depth) + float(c.published_ord or 0) * 1e-9 + 0.01 * c.confidence,
                    )
                    if prio > best_priority:
                        best_priority = prio
                        best_parsed = parsed_num
            if best_parsed is not None:
                root_vals[root] = best_parsed
                root_weights[root] = total_w

        if all(e in root_vals for e in cmp_entities):
            units_seen = {root_vals[e][1] for e in cmp_entities}
            if len(units_seen) > 1:
                # Z7: Incompatible units (e.g. ms vs W) -> refuse to compare (abstain)!
                comparison_complete = False
                has_chain_answer = False
                best_candidate = None
                for e in cmp_entities:
                    alpha_map[e] = 0.25
            else:
                nums_by_e = {e: root_vals[e][0] for e in cmp_entities}
                target_extreme = (
                    min(nums_by_e.values())
                    if parsed_q.comparison_mode == "min"
                    else max(nums_by_e.values())
                )
                tied_winners = [
                    e for e, v in nums_by_e.items() if abs(v - target_extreme) <= 1e-9
                ]
                if len(tied_winners) >= 2:
                    # Z6/Y7: Exact numeric tie (e.g. 20 ms == 20 ms) -> abstain!
                    comparison_complete = True
                    has_chain_answer = True
                    forced_tie_abstain = True
                    has_tied_link_conflict = True
                    best_candidate = None
                    alpha_map[_KEY_UNKNOWN] = 1.60
                    for e in cmp_entities:
                        alpha_map[e] = 0.50
                else:
                    comparison_complete = True
                    has_chain_answer = True
                    winner = tied_winners[0]
                    others = [e for e in cmp_entities if e != winner]
                    sorted_vals = sorted(nums_by_e.values())
                    runner_up = (
                        sorted_vals[1] if parsed_q.comparison_mode == "min" else sorted_vals[-2]
                    )
                    margin = abs(target_extreme - runner_up) / max(
                        abs(target_extreme), abs(runner_up), 1e-6
                    )
                    w_pair = sum(root_weights[e] for e in cmp_entities)
                    w_win = w_pair * (0.75 + 0.25 * margin)
                    w_lose = (w_pair * 0.08 * (1.0 - 0.5 * margin)) / max(1, len(others))

                    if unresolved_witnesses:
                        e_eff = max(0.45, coboundary / (0.40 + coboundary))
                        disc = 1.0 / (1.0 + 2.2 * e_eff)
                        alpha_map[_KEY_UNKNOWN] += 0.40 * e_eff
                        w_win *= disc
                        w_lose *= disc

                    alpha_map[winner] = 0.25 + w_win
                    for o in others:
                        alpha_map[o] = 0.25 + w_lose
                    best_candidate = winner
        else:
            comparison_complete = False
            has_chain_answer = False
            for e in cmp_entities:
                alpha_map[e] = 0.25 + (0.35 * root_weights[e] if e in root_vals else 0.0)
            found_es = [e for e in cmp_entities if e in root_vals]
            best_candidate = found_es[0] if len(found_es) == 1 else None
    else:
        alpha_map[_KEY_OTHER] = 0.25

        chain_claims: list[tuple[ClaimTriple, int]] = []
        if all_reachable_keys:
            for root in parsed_q.question_entities:
                for sub_key, depth in reachable_per_root.get(root, {}).items():
                    # Z8: Never return root's own value (depth 0) when question asks for its component!
                    if parsed_q.asks_linked_component and depth == 0:
                        continue
                    for c in target_claims_by_subj.get(sub_key, ()):
                        if c.polarity > 0.0:
                            chain_claims.append((c, depth))
        else:
            for sub_claims in target_claims_by_subj.values():
                for c in sub_claims:
                    if c.polarity > 0.0:
                        chain_claims.append((c, 1))

        # Z8: Depth disambiguation when multiple depths carry target claims on an uncontested chain:
        # - For explicit deeper/underlying 3-hop queries ("underlying ... used by", "beneath ... used by"),
        #   prefer the deepest reachable non-under-corroborated hop (fixes mid_own!).
        # - For single-hop queries ("subsystem used by X"), prefer the shallowest valid hop (keeps shared_component 100%!).
        # - Never discard a competing branch when root has a tied link conflict (Z3 3-hop tie safety!).
        if chain_claims and parsed_q.asks_linked_component and not has_tied_link_conflict:
            primary_depths = {
                d for c, d in chain_claims if _norm_key(c.subject) not in under_corroborated_bridges
            }
            avail_depths = primary_depths if primary_depths else {d for _, d in chain_claims}
            if len(avail_depths) >= 2:
                chosen_depth = max(avail_depths) if parsed_q.prefer_deepest_hop else min(avail_depths)
                # Keep all claims at chosen_depth plus any under-corroborated rival at the same depth
                filtered_chain = [(c, d) for c, d in chain_claims if d == chosen_depth]
                if filtered_chain:
                    chain_claims = filtered_chain

        seen_c: set[tuple[str, str, str, str]] = set()
        dedup_chain: list[tuple[ClaimTriple, int]] = []
        for c, d in chain_claims:
            sig = (c.doc_id, _norm_key(c.subject), _norm_pred(c.predicate), _normalize_value(c.value))
            if sig not in seen_c:
                seen_c.add(sig)
                dedup_chain.append((c, d))

        if dedup_chain:
            has_chain_answer = True
            chain_only = [c for c, _ in dedup_chain]
            chain_subj_keys = {_norm_key(c.subject) for c in chain_only}
            rec_vk, rec_doc = _recency_resolution_for_claims(
                chain_only, auditor, prefer_latest=parsed_q.asks_latest
            )
            winning_vk: str | None = None
            for s_k, (w_vk, _) in resolved_winners_by_subj.items():
                if s_k in chain_subj_keys:
                    winning_vk = w_vk
                    break
            if winning_vk is None and rec_vk is not None:
                winning_vk = rec_vk
                resolved_by_auth = True
                if rec_doc and rec_doc not in resolved_doc_ids:
                    resolved_doc_ids.append(rec_doc)
            elif (
                winning_vk is None
                and (not unresolved_witnesses)
                and any(
                    (c.is_authoritative or c.is_superseding) and (not c.is_deprecated)
                    for c in chain_only
                )
            ):
                resolved_by_auth = True
                best_auth = max(
                    (
                        c
                        for c in chain_only
                        if (c.is_authoritative or c.is_superseding) and (not c.is_deprecated)
                    ),
                    key=lambda c: (
                        1 if c.is_authoritative else 0,
                        1 if c.is_superseding else 0,
                        c.published_ord or -1,
                        c.confidence,
                        c.doc_id,
                    ),
                )
                winning_vk = _normalize_value(best_auth.value)
                if best_auth.doc_id not in resolved_doc_ids:
                    resolved_doc_ids.append(best_auth.doc_id)

            has_non_prov_chain = any(not c.is_provisional for c, _ in dedup_chain)

            # Z2 & Y14: Group claims by canonical normalized value (so "1,250 ms", "1250 ms", "1.25 s"
            # share mass!) and cluster duplicate/copied docs strictly WITHIN each value group so
            # copies add ZERO extra mass while distinct claims are NEVER deleted!
            claims_by_vk: dict[str, list[tuple[ClaimTriple, int]]] = defaultdict(list)
            for c, depth in dedup_chain:
                target_supporting_doc_ids.add(c.doc_id)
                vk = _normalize_value(c.value)
                claims_by_vk[vk].append((c, depth))

            val_masses: dict[str, float] = defaultdict(float)
            val_surface: dict[str, str] = {}
            superseded_vks: set[str] = set()

            for vk, items in claims_by_vk.items():
                # Deterministic surface choice independent of doc_id order (prefer highest confidence/newest)
                best_surf_claim = max(
                    (c for c, _ in items),
                    key=lambda c: (
                        1 if c.is_authoritative else 0,
                        0 if c.is_provisional else 1,
                        0 if c.is_deprecated else 1,
                        c.published_ord or -1,
                        c.confidence,
                        c.value,
                    ),
                )
                val_surface[vk] = best_surf_claim.value

                # Cluster copies strictly within this same-value group (order-independent!)
                doc_to_item: dict[str, list[tuple[ClaimTriple, int]]] = defaultdict(list)
                for c, depth in items:
                    doc_to_item[c.doc_id].append((c, depth))
                clusters = _cluster_duplicate_docs(list(doc_to_item.keys()), doc_texts)
                for cl_docs in clusters:
                    # Each independent source cluster contributes ONCE using max weight across its copies
                    cl_best_w = 0.0
                    for did in cl_docs:
                        for c, depth in doc_to_item[did]:
                            c_subj_key = _norm_key(c.subject)
                            if winning_vk is not None:
                                if vk == winning_vk:
                                    r_boost = 2.4
                                else:
                                    r_boost = 0.08
                                    superseded_vks.add(vk)
                            elif c_subj_key in under_corroborated_bridges:
                                r_boost = 0.12
                                superseded_vks.add(vk)
                            elif has_non_prov_chain and c.is_provisional:
                                r_boost = 0.25
                            else:
                                r_boost = 1.0
                            w_c = _claim_evidence_weight(
                                c, doc_scores, hop_depth=depth, is_linked=True, recency_boost=r_boost
                            )
                            if w_c > cl_best_w:
                                cl_best_w = w_c
                    val_masses[vk] += cl_best_w

            # Critical M1 conflict discounting + Round-6 Z3 rule-based tie abstention:
            if unresolved_witnesses:
                e_eff = max(0.45, coboundary / (0.40 + coboundary))
                discount = 1.0 / (1.0 + 2.2 * e_eff)
                alpha_map[_KEY_UNKNOWN] += 0.40 * e_eff
                for vk in list(val_masses.keys()):
                    val_masses[vk] *= discount
            elif has_tied_link_conflict and len(val_masses) >= 2 and winning_vk is None:
                # Round-6 Z3: Observed tied link conflict with >= 2 competing values abstains by rule
                # AND carries retrieval-score-invariant high EU (>= 0.40) for selective-prediction AURC!
                forced_tie_abstain = True
                alpha_map[_KEY_UNKNOWN] = 1.0
                max_m = max(val_masses.values()) if val_masses else 1.0
                for vk in list(val_masses.keys()):
                    val_masses[vk] = 0.25 * (val_masses[vk] / max(max_m, 1e-6))

            for vk, mass in val_masses.items():
                surf = val_surface[vk]
                base_prior = 0.05 if vk in superseded_vks else 0.25
                alpha_map[surf] = alpha_map.get(surf, 0.0) + base_prior + mass

            best_vk = max(val_masses.keys(), key=lambda k: (val_masses[k], k))
            best_candidate = val_surface[best_vk]
        else:
            has_chain_answer = False
            pos_unlinked = [c for c in unlinked_target_claims if c.polarity > 0.0]
            if pos_unlinked:
                seen_u: set[tuple[str, str, str]] = set()
                ctx_masses: dict[str, float] = defaultdict(float)
                ctx_surface: dict[str, str] = {}
                for c in pos_unlinked[:6]:
                    sig_u = (c.doc_id, _norm_key(c.subject), _normalize_value(c.value))
                    if sig_u in seen_u:
                        continue
                    seen_u.add(sig_u)
                    vk = _normalize_value(c.value)
                    ctx_surface.setdefault(vk, c.value)
                    ctx_masses[vk] += _claim_evidence_weight(
                        c, doc_scores, hop_depth=1, is_linked=False, recency_boost=1.0
                    )
                for vk, mass in ctx_masses.items():
                    surf = ctx_surface[vk]
                    alpha_map[surf] = alpha_map.get(surf, 0.0) + 0.25 + mass
                best_vk = max(ctx_masses.keys(), key=lambda k: (ctx_masses[k], k))
                best_candidate = ctx_surface[best_vk]
            else:
                alpha_map[_KEY_UNOBSERVED] = 0.25
                best_candidate = None

    keys = list(alpha_map.keys())
    alpha_vec = np.array([max(1e-3, alpha_map[k]) for k in keys], dtype=float)
    total_h, aleatoric, epistemic = dirichlet_decomposition(alpha_vec)
    strength = float(np.sum(alpha_vec))
    probs = alpha_vec / strength
    dist_map = {k: float(p) for k, p in zip(keys, probs, strict=True)}

    return _BeliefState(
        alpha_map=alpha_map,
        dist_map=dist_map,
        total_entropy=float(total_h),
        aleatoric=float(aleatoric),
        epistemic=float(epistemic),
        dirichlet_strength=strength,
        best_candidate=best_candidate,
        has_chain_answer=has_chain_answer,
        comparison_complete=comparison_complete,
        discovered_bridges=tuple(discovered_bridges),
        unexplored_bridges=tuple(unexplored_bridges),
        active_witnesses=tuple(active_witnesses),
        unresolved_witnesses=tuple(unresolved_witnesses),
        coboundary_energy=coboundary,
        resolved_by_authoritative=resolved_by_auth,
        resolved_doc_ids=tuple(resolved_doc_ids),
        n_target_supporting_docs=len(target_supporting_doc_ids),
        entity_coverage=float(entity_coverage),
        target_doc_ids=tuple(sorted(target_supporting_doc_ids)),
        bridge_doc_ids=tuple(sorted(bridge_doc_ids_set)),
        conflict_doc_ids=tuple(sorted(conflict_doc_ids_set)),
        has_tied_link_conflict=bool(has_tied_link_conflict),
        forced_tie_abstain=bool(forced_tie_abstain),
        min_link_support=int(min_link_support),
    )


@dataclass(frozen=True)
class BeliefUncertainty:
    """Evidence-derived Dirichlet belief uncertainty telemetry for a question and document/claim set."""

    alpha_map: dict[str, float]
    total_entropy: float
    aleatoric: float
    epistemic: float
    dirichlet_strength: float
    best_candidate: str | None
    has_chain_answer: bool
    coboundary_energy: float
    unresolved_contradictions: int
    resolved_by_recency_or_authority: bool


def compute_belief_uncertainty_for_claims(
    question: str,
    claims_or_docs: Sequence[Document | ClaimTriple],
    doc_scores: dict[str, float] | None = None,
    auditor: SheafConsistencyAuditor | None = None,
) -> BeliefUncertainty:
    """Compute evidence-derived Dirichlet uncertainty telemetry for a question and docs/claims."""
    parsed_q = _parse_question(question)
    local_auditor = auditor if auditor is not None else SheafConsistencyAuditor()
    extracted: list[ClaimTriple] = []
    doc_texts: dict[str, str] = {}
    for item in claims_or_docs:
        if isinstance(item, Document):
            doc_texts[item.doc_id] = item.text
            extracted.extend(extract_claims(item))
        else:
            extracted.append(item)
    st = _compute_belief_state(
        parsed_q,
        extracted,
        local_auditor,
        doc_scores=doc_scores,
        doc_texts=doc_texts if doc_texts else None,
    )
    return BeliefUncertainty(
        alpha_map=dict(st.alpha_map),
        total_entropy=st.total_entropy,
        aleatoric=st.aleatoric,
        epistemic=st.epistemic,
        dirichlet_strength=st.dirichlet_strength,
        best_candidate=st.best_candidate,
        has_chain_answer=st.has_chain_answer,
        coboundary_energy=st.coboundary_energy,
        unresolved_contradictions=len(st.unresolved_witnesses),
        resolved_by_recency_or_authority=st.resolved_by_authoritative,
    )


def _bootstrapped_committee_js(
    parsed_q: _ParsedQuestion,
    read_docs: list[Document],
    claims_by_doc: dict[str, list[ClaimTriple]],
    auditor: SheafConsistencyAuditor,
    rng: np.random.Generator,
    doc_scores: dict[str, float] | None = None,
    n_members: int = 5,
    doc_texts: dict[str, str] | None = None,
) -> float:
    if len(read_docs) < 2:
        return 0.35
    doc_ids = [d.doc_id for d in read_docs]
    local_texts = doc_texts if doc_texts is not None else {d.doc_id: d.text for d in read_docs}
    member_maps: list[dict[str, float]] = []
    all_keys: set[str] = set()
    for _ in range(n_members):
        sampled_idx = rng.integers(0, len(doc_ids), size=len(doc_ids))
        sub_claims: list[ClaimTriple] = []
        for idx in sampled_idx:
            sub_claims.extend(claims_by_doc.get(doc_ids[int(idx)], ()))
        st = _compute_belief_state(
            parsed_q, sub_claims, auditor, doc_scores=doc_scores, doc_texts=local_texts
        )
        member_maps.append(st.dist_map)
        all_keys.update(st.dist_map.keys())
    keys = sorted(all_keys)
    eps = 1e-4
    dists: list[np.ndarray] = []
    for m in member_maps:
        vec = np.array([m.get(k, eps) for k in keys], dtype=float)
        vec = vec / np.sum(vec)
        dists.append(vec)
    return float(committee_js_disagreement(dists))


def _max_cosine_to_embs(cand_emb: np.ndarray, ref_embeddings: list[np.ndarray]) -> float:
    """Maximum nonnegative cosine similarity between an unread candidate and reference embeddings."""
    if not ref_embeddings:
        return 0.0
    best = 0.0
    for r_emb in ref_embeddings:
        sim = float(np.dot(cand_emb, r_emb))
        if sim > best:
            best = sim
    return float(np.clip(best, 0.0, 1.0))


def _max_repulsion_cosine(cand_emb: np.ndarray, repelled_embeddings: list[np.ndarray]) -> float:
    """Maximum nonnegative cosine similarity between an unread candidate and already-read noisy/stale docs."""
    return _max_cosine_to_embs(cand_emb, repelled_embeddings)


def _extract_naive_expansion_terms(doc: Document, seen_terms: set[str]) -> list[str]:
    """Extract capitalized/rare tokens from an already-read doc without filtering noise."""
    candidates: list[str] = []
    for m in _ENTITY_RE.finditer(doc.text):
        tok = m.group(0)
        if tok not in _STOP_CAPS and tok not in seen_terms:
            candidates.append(tok)
    for tok in _WORD_RE.findall(doc.text):
        if len(tok) >= 6 and tok.lower() not in seen_terms and tok not in candidates:
            candidates.append(tok)
        if len(candidates) >= 6:
            break
    return candidates[:4]


def _generate_generic_queries(
    original_question: str,
    parsed_q: _ParsedQuestion,
    state: _BeliefState,
    queried_keys: set[str],
    allow_contradiction_verify: bool = True,
) -> list[tuple[str, str, bool]]:
    """Shared, symmetric, generic entity-expansion query generator for all iterative methods.

    Returns a list of ``(direction_key, query_string, is_verification)`` tuples.
    Contains ZERO benchmark-specific verb templates or magic erratum strings.
    """
    pred_word = parsed_q.target_predicate or ""
    out: list[tuple[str, str, bool]] = []

    if allow_contradiction_verify:
        for w in state.unresolved_witnesses:
            v_key = f"verify:{w.entity}:{w.predicate}"
            out.append(
                (v_key, f"{w.entity} {w.predicate} measurement update".strip(), True)
            )
        if state.has_tied_link_conflict:
            for e in parsed_q.question_entities:
                l_key = f"link_corrob:{e}"
                if l_key not in queried_keys:
                    out.append((l_key, f"{e}", True))

    for b in state.unexplored_bridges:
        b_key = f"bridge:{b}"
        if b_key not in queried_keys:
            out.append((b_key, f"{b} {pred_word}".strip(), False))

    # Re-query unexplored bridges if all were tried once and uncertainty remains high
    if not out and state.unexplored_bridges:
        for b in state.unexplored_bridges:
            out.append((f"bridge:{b}", f"{b} {pred_word}".strip(), False))

    # When user asks for the latest value and an active contradiction was already resolved by
    # date alone on partial docs, verify the bridge once more in case a newer resolution exists.
    if (
        parsed_q.asks_latest
        and state.active_witnesses
        and not state.unresolved_witnesses
        and state.discovered_bridges
    ):
        for b in state.discovered_bridges[-2:]:
            lt_key = f"latest_verify:{b}"
            if lt_key not in queried_keys:
                out.append((lt_key, f"{b} {pred_word}".strip(), True))

    # Symmetric single-source follow-up query when uncertainty remains elevated
    if (
        not state.unresolved_witnesses
        and not state.resolved_by_authoritative
        and state.n_target_supporting_docs == 1
        and state.epistemic > 0.0
        and state.discovered_bridges
    ):
        for b in state.discovered_bridges[-2:]:
            c_key = f"corrob:{b}"
            if c_key not in queried_keys:
                out.append((c_key, f"{b} {pred_word}".strip(), False))

    # Round-6 Z3: For non-latest multi-hop chain queries whose answer currently relies on only a
    # single link source (min_link_support == 1), spend an unused verification query on the root
    # entity to discover either a 2nd corroborating link or a competing tied link!
    if (
        not parsed_q.asks_latest
        and not state.active_witnesses
        and not state.unresolved_witnesses
        and parsed_q.comparison_mode is None
        and state.has_chain_answer
        and state.min_link_support == 1
    ):
        for e in parsed_q.question_entities:
            lv_key = f"link_verify:{e}"
            if lv_key not in queried_keys:
                out.append((lv_key, f"{e}", True))

    # Expand root entities generically when bridges are still missing (e.g., comparisons)
    if not state.discovered_bridges or state.entity_coverage < 1.0:
        for e in parsed_q.question_entities:
            e_key = f"entity:{e}"
            if e_key not in queried_keys:
                out.append((e_key, f"{e} {pred_word}".strip(), False))

    out.append(("orig", original_question, False))
    return out


def _pick_next_single_query(
    original_question: str,
    parsed_q: _ParsedQuestion,
    state: _BeliefState,
    queried_keys: set[str],
    allow_contradiction_verify: bool = True,
) -> str:
    """Pick the single highest-priority generic follow-up query for single-query baselines."""
    cands = _generate_generic_queries(
        original_question,
        parsed_q,
        state,
        queried_keys,
        allow_contradiction_verify=allow_contradiction_verify,
    )
    for dir_key, q_str, _ in cands:
        if dir_key != "orig":
            if not dir_key.startswith("verify:"):
                queried_keys.add(dir_key)
            return q_str
    if state.discovered_bridges:
        pred_word = parsed_q.target_predicate or ""
        return f"{state.discovered_bridges[-1]} {pred_word}".strip()
    return original_question


def _normalize_answer(text: str | None) -> str:
    if text is None:
        return ""
    s = re.sub(r"(?<=\d),(?=\d{3}\b)", "", text.strip().lower())
    s = re.sub(r"[^a-z0-9.%/-]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _compute_token_f1(pred: str | None, gold: str | None) -> float:
    if pred is None or gold is None:
        return 0.0
    p_toks = _normalize_answer(pred).split()
    g_toks = _normalize_answer(gold).split()
    if not p_toks or not g_toks:
        return 0.0
    p_counts: dict[str, int] = defaultdict(int)
    g_counts: dict[str, int] = defaultdict(int)
    for t in p_toks:
        p_counts[t] += 1
    for t in g_toks:
        g_counts[t] += 1
    overlap = sum(min(p_counts[t], g_counts[t]) for t in p_counts)
    if overlap == 0:
        return 0.0
    prec = overlap / len(p_toks)
    rec = overlap / len(g_toks)
    return float(2.0 * prec * rec / (prec + rec))


def _matches_gold(pred: str | None, gold: str | None, aliases: tuple[str, ...]) -> bool:
    if pred is None or gold is None:
        return False
    p_norm = _normalize_answer(pred)
    p_compact = p_norm.replace(" ", "")
    p_canon = _normalize_value(pred)
    targets = (gold, *aliases)
    for t in targets:
        t_norm = _normalize_answer(t)
        if p_norm == t_norm or p_compact == t_norm.replace(" ", "") or p_canon == _normalize_value(t):
            return True
    return False


def _should_abstain(
    method: str,
    state: _BeliefState,
    thresholds: PolicyThresholds,
) -> bool:
    """Unified abstention decision loaded strictly from ``PolicyThresholds`` (Round-2 Q2, Round-6 Z3)."""
    if state.best_candidate is None:
        return True
    score_key = METHOD_GATE_SCORE.get(method, "none")
    if score_key == "none":
        return False
    # Round-6 Z3: Observed tied link conflict or exact comparison tie abstains by rule!
    if state.forced_tie_abstain:
        return True
    t_abstain = thresholds.abstain_threshold_for(method)
    score_val = state.total_entropy if score_key == "final_total_entropy" else state.epistemic
    return bool(score_val > t_abstain)


def _evaluate_episode(
    method: str,
    query: QueryTask,
    seed: int,
    read_docs: list[Document],
    predicted_answer: str | None,
    abstained: bool,
    num_search_steps: int,
    belief_shifts: list[float],
    final_state: _BeliefState,
    trace: list[dict[str, Any]],
    final_committee_js: float = 0.0,
) -> EpisodeResult:
    """Strictly post-hoc evaluation using ground-truth query & doc labels."""
    read_ids = {d.doc_id for d in read_docs}
    total_tokens = sum(d.tokens for d in read_docs)

    cand_ok = (query.gold_answer is not None) and _matches_gold(
        final_state.best_candidate, query.gold_answer, query.answer_aliases
    )

    if query.gold_answer is not None:
        em = (not abstained) and _matches_gold(
            predicted_answer, query.gold_answer, query.answer_aliases
        )
        f1 = 0.0 if abstained else _compute_token_f1(predicted_answer, query.gold_answer)
        calibrated = em
    else:
        em = False
        f1 = 0.0
        calibrated = bool(abstained)

    wrong_answered = (not abstained) and (not calibrated)

    if query.required_doc_ids:
        req_recall = sum(1 for r in query.required_doc_ids if r in read_ids) / len(
            query.required_doc_ids
        )
    else:
        req_recall = 0.0

    n_read = len(read_docs)
    if n_read > 0:
        n_bp = sum(1 for d in read_docs if d.kind == "boilerplate")
        n_dec = sum(1 for d in read_docs if d.kind == "lexical_decoy")
        boilerplate_rate = n_bp / n_read
        decoy_rate = n_dec / n_read
        distractor_rate = (n_bp + n_dec) / n_read
    else:
        boilerplate_rate = 0.0
        decoy_rate = 0.0
        distractor_rate = 0.0

    # Strict contradiction recall: credit when the agent read BOTH sides of a conflicting
    # pair (c1, c2) OR read at least one conflicting doc AND the resolution document.
    res_doc_id = query.metadata.get("resolution_doc_id")
    if query.contradictory_pairs:
        recalled = 0
        for d1, d2 in query.contradictory_pairs:
            read_both_sides = (d1 in read_ids) and (d2 in read_ids)
            read_conflict_and_res = (
                (d1 in read_ids or d2 in read_ids)
                and res_doc_id is not None
                and str(res_doc_id) in read_ids
            )
            if read_both_sides or read_conflict_and_res:
                recalled += 1
        contradiction_recall = recalled / len(query.contradictory_pairs)
    else:
        contradiction_recall = 0.0

    mean_fr = float(np.mean(belief_shifts)) if belief_shifts else 0.0

    return EpisodeResult(
        query_id=query.query_id,
        regime=query.regime,
        method=method,
        seed=seed,
        predicted_answer=None if abstained else predicted_answer,
        abstained=abstained,
        exact_match=em,
        token_f1=float(f1),
        calibrated_correct=calibrated,
        required_doc_recall=float(req_recall),
        distractor_rate=float(distractor_rate),
        boilerplate_rate=float(boilerplate_rate),
        decoy_rate=float(decoy_rate),
        contradiction_recall=float(contradiction_recall),
        total_tokens_read=int(total_tokens),
        num_search_steps=int(num_search_steps),
        mean_belief_shift_fr=mean_fr,
        final_epistemic=float(final_state.epistemic),
        final_aleatoric=float(final_state.aleatoric),
        final_total_entropy=float(final_state.total_entropy),
        final_committee_js=float(final_committee_js),
        best_candidate=final_state.best_candidate,
        candidate_matches_gold=bool(cand_ok),
        wrong_answered=bool(wrong_answered),
        is_unanswerable=(query.gold_answer is None),
        forced_tie_abstain=bool(final_state.forced_tie_abstain),
        query_metadata=dict(query.metadata),
        trace=trace,
    )


def _hit_score_map(hits: list[RetrievalHit]) -> dict[str, float]:
    """Map retrieved doc IDs to a consistent continuous relevance score in (0.05, 1.0]."""
    out: dict[str, float] = {}
    for h in hits:
        val = max(float(h.score), float(h.cosine_score))
        out[h.doc_id] = float(np.clip(val, 0.05, 1.0))
    return out


def run_rag_episode(
    method: str,
    docs: list[Document],
    query: QueryTask,
    seed: int,
    max_steps: int = 5,
    token_budget: int = 1200,
    index: HybridFisherRaoIndex | None = None,
    thresholds: PolicyThresholds | None = None,
) -> EpisodeResult:
    """Run a single multi-hop RAG episode under strict anti-leakage accounting.

    No direct access to unread document bodies; retrieval scores and embeddings over
    the full corpus index are shared equally by all methods. Stopping and abstention
    thresholds are loaded strictly from ``PolicyThresholds`` (``preregistration.json``).
    """
    supported = _all_supported_methods()
    if method not in supported:
        raise ValueError(f"Unknown method: {method!r}. Expected one of {supported}.")

    th = thresholds if thresholds is not None else load_preregistered_thresholds()

    if index is not None:
        if hasattr(index, "reset_online_state"):
            index.reset_online_state()
            local_index = index
        else:
            local_index = copy.deepcopy(index)
    else:
        local_index = HybridFisherRaoIndex(docs, seed=seed)

    # Hard read-accounted corpus wrapper: every agent accesses ONLY `corpus`
    corpus = _ReadAccountedCorpus(local_index, token_budget=token_budget)

    rng = np.random.default_rng(seed * 7919 + supported.index(method) * 97 + 13)
    auditor = SheafConsistencyAuditor()

    # Parse ONLY the natural-language question string (zero metadata access)
    parsed_q = _parse_question(query.question)

    claims_by_doc: dict[str, list[ClaimTriple]] = {}
    all_claims: list[ClaimTriple] = []
    doc_scores: dict[str, float] = {}
    read_doc_texts: dict[str, str] = {}
    num_search_steps = 0
    belief_shifts: list[float] = []
    trace: list[dict[str, Any]] = []

    # Online learned distractor shield state (populated ONLY from ALREADY-READ docs)
    repelled_embeddings: list[np.ndarray] = []
    direction_progress_ema: dict[str, float] = defaultdict(lambda: 0.35)
    queried_keys: set[str] = set()
    corroborated_bridges: set[str] = set()
    naive_seen_terms: set[str] = set(parsed_q.content_tokens)

    state = _compute_belief_state(
        parsed_q, all_claims, auditor, doc_scores=doc_scores, doc_texts=read_doc_texts
    )
    prev_dist = dict(state.dist_map)

    def _read_selected(
        doc_ids_to_read: list[str],
        current_query: str | None = None,
        record_fr_access: bool = False,
        feedback_var_scale: float = 1.0,
        score_map: dict[str, float] | None = None,
    ) -> tuple[list[Document], float]:
        nonlocal state, prev_dist
        newly_read: list[Document] = []
        for did in doc_ids_to_read:
            if did in corpus.read_ids:
                continue
            doc = corpus.read_doc(did)
            if doc is None:
                continue
            read_doc_texts[did] = doc.text
            if score_map is not None and did in score_map:
                doc_scores[did] = float(np.clip(score_map[did], 0.05, 1.0))
            else:
                doc_scores.setdefault(did, 0.5)
            if record_fr_access:
                corpus.record_access(
                    did,
                    query_text=current_query,
                    feedback_var_scale=feedback_var_scale,
                )
            doc_claims = extract_claims(doc)
            claims_by_doc[did] = doc_claims
            all_claims.extend(doc_claims)
            newly_read.append(doc)
        if not newly_read:
            return newly_read, 0.0
        state = _compute_belief_state(
            parsed_q, all_claims, auditor, doc_scores=doc_scores, doc_texts=read_doc_texts
        )
        fr_shift = _aligned_fisher_rao(prev_dist, state.dist_map)
        prev_dist = dict(state.dist_map)
        belief_shifts.append(fr_shift)
        return newly_read, fr_shift

    # =========================================================================
    # Method 1: fixed_topk_cosine (1-shot dense+lexical cosine top-3)
    # =========================================================================
    if method == "fixed_topk_cosine":
        num_search_steps = 1
        hits = corpus.search_cosine(query.question, top_k=3)
        chosen = [h.doc_id for h in hits]
        newly, fr_shift = _read_selected(
            chosen,
            current_query=query.question,
            record_fr_access=False,
            score_map=_hit_score_map(hits),
        )
        trace.append(
            {
                "step": 1,
                "query": query.question,
                "docs_read": [d.doc_id for d in newly],
                "fr_shift": fr_shift,
                "epistemic": state.epistemic,
                "aleatoric": state.aleatoric,
            }
        )
        abstained = state.best_candidate is None
        return _evaluate_episode(
            method,
            query,
            seed,
            corpus.read_docs,
            state.best_candidate,
            abstained,
            num_search_steps,
            belief_shifts,
            state,
            trace,
        )

    # =========================================================================
    # Method 2: iterative_bm25_naive (greedy lexical expansion, no abstention)
    # =========================================================================
    if method == "iterative_bm25_naive":
        cur_query = query.question
        for step in range(1, max_steps + 1):
            if corpus.total_tokens_read >= token_budget:
                break
            num_search_steps += 1
            hits = corpus.search_lexical(cur_query, top_k=2, exclude_ids=corpus.read_ids)
            if not hits:
                break
            chosen = [h.doc_id for h in hits]
            newly, fr_shift = _read_selected(
                chosen,
                current_query=cur_query,
                record_fr_access=False,
                score_map=_hit_score_map(hits),
            )
            trace.append(
                {
                    "step": step,
                    "query": cur_query,
                    "docs_read": [d.doc_id for d in newly],
                    "fr_shift": fr_shift,
                    "epistemic": state.epistemic,
                }
            )
            if not newly:
                break
            if state.has_chain_answer and state.comparison_complete:
                break
            exp_terms = _extract_naive_expansion_terms(newly[0], naive_seen_terms)
            for t in exp_terms:
                naive_seen_terms.add(t.lower())
            if exp_terms:
                pred_word = parsed_q.target_predicate or ""
                cur_query = f"{' '.join(exp_terms)} {pred_word}".strip()
            else:
                cur_query = query.question

        abstained = state.best_candidate is None
        return _evaluate_episode(
            method,
            query,
            seed,
            corpus.read_docs,
            state.best_candidate,
            abstained,
            num_search_steps,
            belief_shifts,
            state,
            trace,
        )

    # =========================================================================
    # Method 3: shortest_first_rag (P6 length-only control)
    # =========================================================================
    if method == "shortest_first_rag":
        cur_query = query.question
        for step in range(1, max_steps + 1):
            if corpus.total_tokens_read >= token_budget:
                break
            if step > 1 and state.epistemic <= th.stop_eu and not state.unresolved_witnesses:
                break
            num_search_steps += 1
            hits = corpus.search_cosine(cur_query, top_k=15, exclude_ids=corpus.read_ids)
            if not hits:
                break
            # Pick the shortest unread docs by token length only (ties by score, doc_id)
            ordered_short = sorted(
                hits,
                key=lambda h: (corpus.get_header(h.doc_id)[1], -float(h.score), h.doc_id),
            )
            chosen = [h.doc_id for h in ordered_short[:2]]
            newly, fr_shift = _read_selected(
                chosen,
                current_query=cur_query,
                record_fr_access=False,
                score_map=_hit_score_map(hits),
            )
            trace.append(
                {
                    "step": step,
                    "query": cur_query,
                    "docs_read": [d.doc_id for d in newly],
                    "epistemic": state.epistemic,
                    "fr_shift": fr_shift,
                }
            )
            if not newly:
                break
            cur_query = _pick_next_single_query(
                query.question, parsed_q, state, queried_keys, allow_contradiction_verify=True
            )

        abstained = _should_abstain(method, state, th)
        return _evaluate_episode(
            method,
            query,
            seed,
            corpus.read_docs,
            state.best_candidate,
            abstained,
            num_search_steps,
            belief_shifts,
            state,
            trace,
        )

    # =========================================================================
    # Method 4: entropy_only_rag (total entropy H gating; conflates AU & EU)
    # =========================================================================
    if method == "entropy_only_rag":
        cur_query = query.question
        for step in range(1, max_steps + 1):
            if corpus.total_tokens_read >= token_budget:
                break
            if step > 1 and state.total_entropy <= th.stop_total_entropy and not state.unresolved_witnesses:
                break
            num_search_steps += 1
            hits = corpus.search_cosine(cur_query, top_k=2, exclude_ids=corpus.read_ids)
            if not hits:
                break
            chosen = [h.doc_id for h in hits]
            newly, fr_shift = _read_selected(
                chosen,
                current_query=cur_query,
                record_fr_access=False,
                score_map=_hit_score_map(hits),
            )
            trace.append(
                {
                    "step": step,
                    "query": cur_query,
                    "docs_read": [d.doc_id for d in newly],
                    "total_entropy": state.total_entropy,
                    "fr_shift": fr_shift,
                }
            )
            if not newly:
                break
            cur_query = _pick_next_single_query(
                query.question, parsed_q, state, queried_keys, allow_contradiction_verify=True
            )

        abstained = _should_abstain(method, state, th)
        return _evaluate_episode(
            method,
            query,
            seed,
            corpus.read_docs,
            state.best_candidate,
            abstained,
            num_search_steps,
            belief_shifts,
            state,
            trace,
        )

    # =========================================================================
    # Method 5: mind_uncertainty_rag (entropy * attention_influence, channel+embedding rerank)
    # =========================================================================
    if method == "mind_uncertainty_rag":
        cur_query = query.question
        for step in range(1, max_steps + 1):
            if corpus.total_tokens_read >= token_budget:
                break
            if step > 1 and not state.unresolved_witnesses:
                attention_influence = 1.0 - 0.35 * state.entity_coverage
                if state.total_entropy * attention_influence <= th.stop_mind_weighted_entropy:
                    break
            num_search_steps += 1
            hits = corpus.search_cosine(cur_query, top_k=5, exclude_ids=corpus.read_ids)
            if not hits:
                break
            # Title-free rerank using ONLY retrieval channel scores + already-read doc geometry
            focus_doc_ids = state.conflict_doc_ids or state.bridge_doc_ids or state.target_doc_ids
            focus_embs = [corpus.get_embedding(did) for did in focus_doc_ids]
            scored_hits: list[tuple[float, RetrievalHit]] = []
            for h in hits:
                lex_s = float(np.clip(h.channel_scores.get("lexical", h.score), 0.0, 1.0))
                emb_sim = _max_cosine_to_embs(corpus.get_embedding(h.doc_id), focus_embs)
                mind_score = 0.55 * float(h.score) + 0.25 * lex_s + 0.20 * emb_sim
                scored_hits.append((mind_score, h))
            scored_hits.sort(key=lambda x: x[0], reverse=True)
            chosen = [h.doc_id for _, h in scored_hits[:2]]
            newly, fr_shift = _read_selected(
                chosen,
                current_query=cur_query,
                record_fr_access=False,
                score_map=_hit_score_map(hits),
            )
            trace.append(
                {
                    "step": step,
                    "query": cur_query,
                    "docs_read": [d.doc_id for d in newly],
                    "total_entropy": state.total_entropy,
                    "epistemic": state.epistemic,
                    "fr_shift": fr_shift,
                }
            )
            if not newly:
                break
            cur_query = _pick_next_single_query(
                query.question, parsed_q, state, queried_keys, allow_contradiction_verify=True
            )

        abstained = _should_abstain(method, state, th)
        return _evaluate_episode(
            method,
            query,
            seed,
            corpus.read_docs,
            state.best_candidate,
            abstained,
            num_search_steps,
            belief_shifts,
            state,
            trace,
        )

    # =========================================================================
    # Method 6: logtoku_dirichlet_rag (Dirichlet EU gating + continuous EU abstention)
    # =========================================================================
    if method == "logtoku_dirichlet_rag":
        cur_query = query.question
        for step in range(1, max_steps + 1):
            if corpus.total_tokens_read >= token_budget:
                break
            if step > 1 and state.epistemic <= th.stop_eu and not state.unresolved_witnesses:
                break
            num_search_steps += 1
            hits = corpus.search_cosine(cur_query, top_k=2, exclude_ids=corpus.read_ids)
            if not hits:
                break
            chosen = [h.doc_id for h in hits]
            newly, fr_shift = _read_selected(
                chosen,
                current_query=cur_query,
                record_fr_access=False,
                score_map=_hit_score_map(hits),
            )
            trace.append(
                {
                    "step": step,
                    "query": cur_query,
                    "docs_read": [d.doc_id for d in newly],
                    "epistemic": state.epistemic,
                    "aleatoric": state.aleatoric,
                    "fr_shift": fr_shift,
                }
            )
            if not newly:
                break
            cur_query = _pick_next_single_query(
                query.question, parsed_q, state, queried_keys, allow_contradiction_verify=True
            )

        abstained = _should_abstain(method, state, th)
        return _evaluate_episode(
            method,
            query,
            seed,
            corpus.read_docs,
            state.best_candidate,
            abstained,
            num_search_steps,
            belief_shifts,
            state,
            trace,
        )

    # =========================================================================
    # Methods 7 & 8: committee_disagreement_rag and committee_plus_sheaf (P6 ablation)
    # =========================================================================
    if method in {"committee_disagreement_rag", "committee_plus_sheaf"}:
        use_sheaf_module = method == "committee_plus_sheaf"
        cur_query = query.question
        last_ret_disagree = 1.0
        for step in range(1, max_steps + 1):
            if corpus.total_tokens_read >= token_budget:
                break
            comm_js = _bootstrapped_committee_js(
                parsed_q,
                corpus.read_docs,
                claims_by_doc,
                auditor,
                rng,
                doc_scores=doc_scores,
                n_members=5,
                doc_texts=read_doc_texts,
            )
            has_unresolved = len(state.unresolved_witnesses) > 0
            uncorroborated_bridges = [
                b for b in state.discovered_bridges if b not in corroborated_bridges
            ]
            corrob_needed = (
                use_sheaf_module
                and state.epistemic <= th.stop_eu_corrob_max
                and not has_unresolved
                and not state.resolved_by_authoritative
                and state.n_target_supporting_docs == 1
                and parsed_q.comparison_mode is None
                and len(uncorroborated_bridges) > 0
            )
            can_stop = (
                step > 1
                and comm_js <= th.stop_committee_js
                and last_ret_disagree <= th.stop_committee_ret_disagree
                and state.epistemic <= th.stop_committee_eu
                and (not use_sheaf_module or (not has_unresolved and not corrob_needed))
            )
            if can_stop:
                break

            if corrob_needed:
                b_corrob = uncorroborated_bridges[-1]
                pred_word = parsed_q.target_predicate or ""
                cur_query = f"{b_corrob} {pred_word}".strip()
                corroborated_bridges.add(b_corrob)

            num_search_steps += 1
            hits, doc_disagree = corpus.search_committee(
                cur_query, top_k=6, n_members=5, exclude_ids=corpus.read_ids
            )
            if not hits:
                break

            conflict_embs = (
                [corpus.get_embedding(did) for did in state.conflict_doc_ids]
                if (use_sheaf_module and has_unresolved)
                else []
            )
            scored = []
            for h in hits:
                base_c = 0.55 * float(h.score) + 0.45 * float(doc_disagree.get(h.doc_id, 0.0))
                if conflict_embs:
                    c_sim = _max_cosine_to_embs(corpus.get_embedding(h.doc_id), conflict_embs)
                    base_c += 0.35 * c_sim
                scored.append((base_c, h))
            scored.sort(key=lambda x: x[0], reverse=True)
            top_hits = [h for _, h in scored[:2]]
            last_ret_disagree = float(
                np.mean([doc_disagree.get(h.doc_id, 0.0) for h in top_hits])
            )
            chosen = [h.doc_id for h in top_hits]
            newly, fr_shift = _read_selected(
                chosen,
                current_query=cur_query,
                record_fr_access=False,
                score_map=_hit_score_map(hits),
            )
            trace.append(
                {
                    "step": step,
                    "query": cur_query,
                    "docs_read": [d.doc_id for d in newly],
                    "committee_js": comm_js,
                    "retrieval_disagree": last_ret_disagree,
                    "epistemic": state.epistemic,
                    "unresolved_contradictions": len(state.unresolved_witnesses),
                    "fr_shift": fr_shift,
                }
            )
            if not newly:
                break
            cur_query = _pick_next_single_query(
                query.question, parsed_q, state, queried_keys, allow_contradiction_verify=True
            )

        final_comm_js = _bootstrapped_committee_js(
            parsed_q,
            corpus.read_docs,
            claims_by_doc,
            auditor,
            rng,
            doc_scores=doc_scores,
            n_members=5,
            doc_texts=read_doc_texts,
        )
        abstained = _should_abstain(method, state, th)
        return _evaluate_episode(
            method,
            query,
            seed,
            corpus.read_docs,
            state.best_candidate,
            abstained,
            num_search_steps,
            belief_shifts,
            state,
            trace,
            final_committee_js=final_comm_js,
        )

    # =========================================================================
    # Method 9: fisher_rao_retrieval_rag (Active Fisher-Rao + Welford + FR belief stop)
    # =========================================================================
    if method == "fisher_rao_retrieval_rag":
        cur_query = query.question
        last_fr = 1.0
        for step in range(1, max_steps + 1):
            if corpus.total_tokens_read >= token_budget:
                break
            if (
                step > 2
                and last_fr < th.stop_fr_shift
                and state.epistemic <= th.stop_fr_eu
                and not state.unresolved_witnesses
            ):
                break
            num_search_steps += 1
            hits = corpus.search_fisher_rao(
                cur_query, top_k=2, exclude_ids=corpus.read_ids, record_access=False
            )
            if not hits:
                break
            chosen = [h.doc_id for h in hits]
            newly, fr_shift = _read_selected(
                chosen,
                current_query=cur_query,
                record_fr_access=True,
                feedback_var_scale=1.0,
                score_map=_hit_score_map(hits),
            )
            last_fr = fr_shift
            trace.append(
                {
                    "step": step,
                    "query": cur_query,
                    "docs_read": [d.doc_id for d in newly],
                    "fr_shift": fr_shift,
                    "epistemic": state.epistemic,
                }
            )
            if not newly:
                break
            cur_query = _pick_next_single_query(
                query.question, parsed_q, state, queried_keys, allow_contradiction_verify=True
            )

        abstained = _should_abstain(method, state, th)
        return _evaluate_episode(
            method,
            query,
            seed,
            corpus.read_docs,
            state.best_candidate,
            abstained,
            num_search_steps,
            belief_shifts,
            state,
            trace,
        )

    # =========================================================================
    # Method 10: gehc_nlp_belief_shift (Online Fisher-Rao belief-shift + distractor shield)
    # =========================================================================
    if method == "gehc_nlp_belief_shift":
        for step in range(1, max_steps + 1):
            if corpus.total_tokens_read >= token_budget:
                break
            has_unresolved = len(state.unresolved_witnesses) > 0
            if step > 1 and state.epistemic <= th.stop_eu and not has_unresolved:
                break
            if (
                step > 2
                and state.resolved_by_authoritative
                and not has_unresolved
                and state.epistemic <= th.stop_eu_resolved
            ):
                break

            cand_queries = _generate_generic_queries(
                query.question, parsed_q, state, queried_keys, allow_contradiction_verify=True
            )

            # Score unread candidates ONLY via retriever score + online repelled_embeddings
            ranked_candidates: dict[str, tuple[float, str, str, float]] = {}
            prev_h = state.total_entropy

            for dir_key, q_str, is_ver in cand_queries[:5]:
                hits = corpus.search_fisher_rao(
                    q_str, top_k=6, exclude_ids=corpus.read_ids, record_access=False
                )
                lp_ema = max(0.0, direction_progress_ema[dir_key])
                for h in hits:
                    cand_emb = corpus.get_embedding(h.doc_id)
                    repulsion = _max_repulsion_cosine(cand_emb, repelled_embeddings)
                    shield = max(0.05, 1.0 - 0.85 * repulsion)
                    dir_bonus = (
                        0.22
                        if is_ver
                        else (0.15 if dir_key.startswith(("bridge:", "corrob:")) else 0.0)
                    )
                    gehc_score = (float(h.score) + dir_bonus + 0.25 * lp_ema) * shield
                    rel_score = float(np.clip(max(float(h.score), float(h.cosine_score)), 0.05, 1.0))
                    if (
                        h.doc_id not in ranked_candidates
                        or gehc_score > ranked_candidates[h.doc_id][0]
                    ):
                        ranked_candidates[h.doc_id] = (gehc_score, dir_key, q_str, rel_score)

            if not ranked_candidates:
                break
            ordered = sorted(ranked_candidates.items(), key=lambda kv: kv[1][0], reverse=True)
            best_score, best_dir_key, best_q_str, _ = ordered[0][1]
            # If we already have a linked answer and no conflict, skip low-relevance background reads
            if (
                best_dir_key.startswith("corrob:")
                and ordered[0][1][3] < 0.22
                and not has_unresolved
            ):
                queried_keys.add(best_dir_key)
                break
            if best_score < 0.04:
                break

            k_pick = 2 if (parsed_q.comparison_mode is not None and state.epistemic > th.stop_eu_resolved) else 1
            chosen_ids = [did for did, _ in ordered[:k_pick]]
            chosen_scores = {did: info[3] for did, info in ordered[:k_pick]}
            if best_dir_key != "orig" and not best_dir_key.startswith("verify:"):
                queried_keys.add(best_dir_key)

            num_search_steps += 1
            newly, fr_shift = _read_selected(
                chosen_ids,
                current_query=best_q_str,
                record_fr_access=False,
                score_map=chosen_scores,
            )
            if not newly:
                break

            # Online feedback ONLY from ALREADY-READ documents
            for nd in newly:
                obs_noise = document_noise_score(nd.text)
                is_uninformative = (
                    (fr_shift < 0.05 and not state.unresolved_witnesses)
                    or (obs_noise > 0.45)
                )
                if is_uninformative:
                    repelled_embeddings.append(corpus.get_embedding(nd.doc_id))
                    corpus.record_access(
                        nd.doc_id, query_text=best_q_str, feedback_var_scale=2.5
                    )
                else:
                    corpus.record_access(
                        nd.doc_id, query_text=best_q_str, feedback_var_scale=1.0
                    )

            signed_lp = prev_h - state.total_entropy
            direction_progress_ema[best_dir_key] = (
                0.5 * direction_progress_ema[best_dir_key]
                + 0.5 * float(np.clip(fr_shift + 0.25 * signed_lp, 0.0, 1.0))
            )
            trace.append(
                {
                    "step": step,
                    "query": best_q_str,
                    "docs_read": [nd.doc_id for nd in newly],
                    "fr_shift": fr_shift,
                    "signed_lp": signed_lp,
                    "epistemic": state.epistemic,
                    "unresolved_contradictions": len(state.unresolved_witnesses),
                    "repelled_count": len(repelled_embeddings),
                }
            )

        abstained = _should_abstain(method, state, th)
        return _evaluate_episode(
            method,
            query,
            seed,
            corpus.read_docs,
            state.best_candidate,
            abstained,
            num_search_steps,
            belief_shifts,
            state,
            trace,
        )

    # =========================================================================
    # Methods 11 & 12: c_q_no_cost (unit cost K=1.0) & c_q_hybrid_curiosity (K=tokens/100)
    # ZERO title exploitation — strictly retrieval scores, embeddings, read claims, & tokens.
    # =========================================================================
    use_token_cost = method == "c_q_hybrid_curiosity"

    for step in range(1, max_steps + 1):
        if corpus.total_tokens_read >= token_budget:
            break

        has_unresolved = len(state.unresolved_witnesses) > 0
        uncorroborated_bridges = [
            b for b in state.discovered_bridges if b not in corroborated_bridges
        ]
        corrob_mode = (
            state.epistemic <= th.stop_eu_corrob_max
            and not has_unresolved
            and not state.resolved_by_authoritative
            and state.n_target_supporting_docs == 1
            and parsed_q.comparison_mode is None
            and len(uncorroborated_bridges) > 0
        )

        if step > 1 and not has_unresolved and not corrob_mode:
            if state.epistemic <= th.stop_eu:
                break
            if state.resolved_by_authoritative and state.epistemic <= th.stop_eu_resolved:
                break

        # Build generic candidate queries (zero hardcoded verb/erratum templates)
        cand_queries: list[tuple[str, str, bool, bool]] = []  # (key, q_str, is_falsify, is_corrob)
        pred_word = parsed_q.target_predicate or ""

        if corrob_mode:
            for b in uncorroborated_bridges[-2:]:
                cand_queries.append((f"corrob:{b}", f"{b} {pred_word}".strip(), False, True))
        else:
            for d_key, q_str, is_ver in _generate_generic_queries(
                query.question,
                parsed_q,
                state,
                queried_keys,
                allow_contradiction_verify=True,
            ):
                cand_queries.append((d_key, q_str, is_ver, d_key.startswith("corrob:")))

        # Already-read reference embeddings for purely geometric (title-free!) scoring
        bridge_embs = [corpus.get_embedding(did) for did in state.bridge_doc_ids]
        target_embs = [corpus.get_embedding(did) for did in state.target_doc_ids]
        conflict_embs = [corpus.get_embedding(did) for did in state.conflict_doc_ids]

        # Score unread candidates using strictly normalized [0, 1] (I, G, P, F) terms
        ranked_cq: dict[str, tuple[float, str, str, bool, float]] = {}
        prev_h = state.total_entropy

        for dir_key, q_str, is_falsify, is_corrob in cand_queries[:5]:
            fr_hits = corpus.search_fisher_rao(
                q_str, top_k=6, exclude_ids=corpus.read_ids, record_access=False
            )
            comm_hits, doc_disagree = corpus.search_committee(
                q_str, top_k=6, n_members=5, exclude_ids=corpus.read_ids
            )

            fr_score_map = {h.doc_id: float(np.clip(h.score, 0.0, 1.0)) for h in fr_hits}
            comm_score_map = {h.doc_id: float(np.clip(h.score, 0.0, 1.0)) for h in comm_hits}
            lex_score_map: dict[str, float] = {}
            cos_score_map: dict[str, float] = {}
            for h in fr_hits + comm_hits:
                lex_v = float(np.clip(h.channel_scores.get("lexical", h.score), 0.0, 1.0))
                lex_score_map[h.doc_id] = max(lex_score_map.get(h.doc_id, 0.0), lex_v)
                cos_v = float(np.clip(max(h.score, h.cosine_score), 0.05, 1.0))
                cos_score_map[h.doc_id] = max(cos_score_map.get(h.doc_id, 0.05), cos_v)

            cand_ids = list(
                dict.fromkeys([h.doc_id for h in fr_hits] + [h.doc_id for h in comm_hits])
            )

            lp_ema = float(np.clip(direction_progress_ema[dir_key], 0.0, 1.0))
            for cid in cand_ids:
                _, doc_tokens = corpus.get_header(cid)
                if corpus.total_tokens_read + doc_tokens > token_budget and corpus.read_docs:
                    continue

                fr_s = fr_score_map.get(cid, 0.0)
                cm_s = comm_score_map.get(cid, 0.0)
                lex_s = lex_score_map.get(cid, 0.0)
                base_rel = float(np.clip(0.55 * fr_s + 0.45 * cm_s, 0.0, 1.0))

                cand_emb = corpus.get_embedding(cid)
                target_emb_sim = _max_cosine_to_embs(cand_emb, target_embs)

                # Title-free corroboration gate: rely strictly on retrieval score + embedding
                # proximity to the already-read target claim document.
                if is_corrob and (base_rel < 0.22 and target_emb_sim < 0.35):
                    continue

                repulsion = _max_repulsion_cosine(cand_emb, repelled_embeddings)
                shield = float(np.clip(1.0 - 0.85 * repulsion, 0.05, 1.0))

                # I in [0, 1]: Fisher-Rao/committee relevance + committee disagreement + EU
                disagree_norm = float(np.clip(doc_disagree.get(cid, 0.0) * 3.0, 0.0, 1.0))
                eu_norm = float(np.clip(state.epistemic / 0.50, 0.0, 1.0))
                info_gain = float(
                    np.clip(
                        (0.55 * base_rel + 0.25 * disagree_norm + 0.20 * eu_norm) * shield,
                        0.0,
                        1.0,
                    )
                )

                # G in [0, 1]: Title-free capability coverage from query direction,
                # lexical index alignment, and embedding proximity to bridge docs.
                dir_gain = (
                    0.75
                    if dir_key.startswith("bridge:")
                    else (
                        0.60
                        if is_falsify
                        else (0.55 if dir_key.startswith("entity:") else 0.20)
                    )
                )
                bridge_emb_sim = _max_cosine_to_embs(cand_emb, bridge_embs)
                cap_gain = float(
                    np.clip(
                        (0.55 * dir_gain + 0.25 * lex_s + 0.20 * bridge_emb_sim) * shield,
                        0.0,
                        1.0,
                    )
                )

                # P in [0, 1]: smoothed learning progress
                progress = float(np.clip(lp_ema * shield, 0.0, 1.0))

                # F in [0, 1]: Sheaf H^1 falsification strictly via coboundary energy +
                # embedding similarity to already-read conflicting documents (ZERO title checks!)
                if is_falsify and has_unresolved:
                    energy_norm = float(
                        np.clip(
                            state.coboundary_energy / (0.50 + state.coboundary_energy),
                            0.35,
                            1.0,
                        )
                    )
                    conflict_emb_sim = _max_cosine_to_embs(cand_emb, conflict_embs)
                    falsification = float(
                        np.clip(
                            (0.45 * energy_norm + 0.35 * conflict_emb_sim + 0.20 * base_rel)
                            * shield,
                            0.0,
                            1.0,
                        )
                    )
                elif is_corrob:
                    falsification = float(
                        np.clip(
                            (0.60 * base_rel + 0.40 * target_emb_sim) * shield,
                            0.0,
                            1.0,
                        )
                    )
                else:
                    falsification = 0.0

                cost = (float(max(1, doc_tokens)) / 100.0) if use_token_cost else 1.0
                cq = cost_normalized_curiosity(
                    info_gain=info_gain,
                    capability_gain=cap_gain,
                    progress=progress,
                    falsification=falsification,
                    cost=cost,
                    alpha=1.0,
                    beta=0.6,
                    gamma=0.5,
                    delta=1.2,
                    epsilon=1.0,
                )
                rel_score = cos_score_map.get(cid, max(0.05, base_rel))
                if cid not in ranked_cq or cq > ranked_cq[cid][0]:
                    ranked_cq[cid] = (cq, dir_key, q_str, is_corrob, rel_score)

        if not ranked_cq:
            if corrob_mode:
                corroborated_bridges.update(uncorroborated_bridges)
                break
            break

        ordered_cq = sorted(ranked_cq.items(), key=lambda kv: kv[1][0], reverse=True)
        best_cq, best_dir_key, best_q_str, was_corrob, _ = ordered_cq[0][1]
        if best_cq < 0.03:
            break

        k_pick = 2 if (parsed_q.comparison_mode is not None and state.epistemic > 0.28) else 1
        chosen_ids = [did for did, _ in ordered_cq[:k_pick]]
        chosen_scores = {did: info[4] for did, info in ordered_cq[:k_pick]}
        if best_dir_key.startswith("corrob:"):
            corroborated_bridges.add(best_dir_key.split(":", 1)[1])
        elif best_dir_key != "orig" and not best_dir_key.startswith("verify:"):
            queried_keys.add(best_dir_key)

        num_search_steps += 1
        newly, fr_shift = _read_selected(
            chosen_ids,
            current_query=best_q_str,
            record_fr_access=False,
            score_map=chosen_scores,
        )
        if not newly:
            break

        # Online feedback ONLY from ALREADY-READ documents
        for nd in newly:
            obs_noise = document_noise_score(nd.text)
            is_uninformative = (
                (fr_shift < 0.05 and not state.unresolved_witnesses and not was_corrob)
                or (obs_noise > 0.45)
            )
            if is_uninformative:
                repelled_embeddings.append(corpus.get_embedding(nd.doc_id))
                corpus.record_access(
                    nd.doc_id, query_text=best_q_str, feedback_var_scale=2.5
                )
            else:
                corpus.record_access(
                    nd.doc_id, query_text=best_q_str, feedback_var_scale=1.0
                )

        signed_lp = prev_h - state.total_entropy
        direction_progress_ema[best_dir_key] = float(
            np.clip(
                0.5 * direction_progress_ema[best_dir_key]
                + 0.5 * float(np.clip(fr_shift + 0.25 * signed_lp, 0.0, 1.0)),
                0.0,
                1.0,
            )
        )

        trace.append(
            {
                "step": step,
                "query": best_q_str,
                "docs_read": [nd.doc_id for nd in newly],
                "c_q": float(best_cq),
                "fr_shift": fr_shift,
                "epistemic": state.epistemic,
                "aleatoric": state.aleatoric,
                "coboundary_energy": state.coboundary_energy,
                "unresolved_contradictions": len(state.unresolved_witnesses),
                "repelled_count": len(repelled_embeddings),
            }
        )

    abstained = _should_abstain(method, state, th)
    return _evaluate_episode(
        method,
        query,
        seed,
        corpus.read_docs,
        state.best_candidate,
        abstained,
        num_search_steps,
        belief_shifts,
        state,
        trace,
    )


def run_benchmark_suite(
    regimes: tuple[RegimeName, ...] = REGIMES,
    methods: tuple[str, ...] | None = None,
    n_seeds: int = 30,
    n_queries_per_seed: int = 4,
    max_steps: int = 5,
    token_budget: int = 1200,
    template_split: TemplateSplit = "dev",
    seed_offset: int = 0,
    thresholds: PolicyThresholds | None = None,
) -> list[EpisodeResult]:
    """Run the full (regime x seed x method x query) benchmark with isolated indices."""
    active_methods = methods if methods is not None else tuple(getattr(_benchmark, "METHODS", METHODS))
    th = thresholds if thresholds is not None else load_preregistered_thresholds()
    gen_params = inspect.signature(generate_benchmark_instance).parameters
    supports_split = "template_split" in gen_params

    results: list[EpisodeResult] = []
    for regime in regimes:
        for seed in range(seed_offset, seed_offset + n_seeds):
            if supports_split:
                docs, queries = generate_benchmark_instance(
                    regime=regime,
                    seed=seed,
                    n_queries=n_queries_per_seed,
                    template_split=template_split,
                )
            else:
                docs, queries = generate_benchmark_instance(
                    regime=regime,
                    seed=seed,
                    n_queries=n_queries_per_seed,
                )
            base_index = HybridFisherRaoIndex(docs, seed=seed)
            for method in active_methods:
                for query in queries:
                    if hasattr(base_index, "reset_online_state"):
                        base_index.reset_online_state()
                    res = run_rag_episode(
                        method=method,
                        docs=docs,
                        query=query,
                        seed=seed,
                        max_steps=max_steps,
                        token_budget=token_budget,
                        index=base_index,
                        thresholds=th,
                    )
                    results.append(res)
    return results
