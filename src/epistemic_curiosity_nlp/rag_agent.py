"""Curiosity-driven multi-hop RAG agents and benchmark evaluation runner.

Strict Anti-Leakage Discipline:
  Inside every agent policy, ONLY ``query.question`` and the raw text/title/tokens
  of retrieved documents are inspected. Agents NEVER read ``doc.kind``, ``doc.metadata``,
  ``query.required_doc_ids``, ``query.distractor_doc_ids``, ``query.contradictory_pairs``,
  ``query.gold_answer``, ``query.seed_entities``, ``query.regime``, or ``query.query_type``.
  Those fields are accessed strictly post-hoc during scoring.
"""

from __future__ import annotations

import copy
import re
from collections import defaultdict, deque
from dataclasses import dataclass
from typing import Any

import numpy as np

from epistemic_curiosity_nlp.auditor import SheafConsistencyAuditor, extract_claims
from epistemic_curiosity_nlp.benchmark import METHODS, REGIMES, generate_benchmark_instance
from epistemic_curiosity_nlp.retrieval import HybridFisherRaoIndex, document_noise_score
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

_LINK_PREDICATES: frozenset[str] = frozenset(
    {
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

_STOP_CAPS: frozenset[str] = frozenset(
    {
        "What",
        "Which",
        "When",
        "Where",
        "Who",
        "Why",
        "How",
        "The",
        "This",
        "That",
        "These",
        "Those",
        "Official",
        "Audit",
        "Standard",
        "Independent",
        "Preliminary",
        "Engineering",
        "Architecture",
        "Deployment",
        "Platform",
        "System",
        "Subsystem",
        "Benchmark",
        "Notice",
        "Overview",
        "Executive",
        "Workshop",
        "Public",
        "Controlled",
        "Archival",
        "Production",
        "Infrastructure",
        "Laboratory",
        "Diagnostic",
        "Checksum",
        "Administrative",
        "Telemetry",
        "Release",
        "Component",
        "Integration",
        "Prospective",
        "Panelists",
        "Analysts",
        "Formal",
        "All",
    }
)

_ENTITY_RE = re.compile(
    r"\b(?:[A-Z][a-z]+[A-Z][A-Za-z0-9_-]*|[A-Z][A-Za-z0-9_-]*\d[A-Za-z0-9_-]*)\b"
)
_FALLBACK_CAP_RE = re.compile(r"\b[A-Z][a-z]{2,}\b")
_WORD_RE = re.compile(r"[A-Za-z0-9_%./-]+")
_NUM_RE = re.compile(r"-?\d+(?:\.\d+)?")

_KEY_NO_PATH = "__NO_PATH__"
_KEY_BRIDGE_PENDING = "__BRIDGE_PENDING__"


@dataclass
class _ParsedQuestion:
    question_entities: tuple[str, ...]
    target_predicate: str | None
    comparison_mode: str | None  # "min", "max", or None
    content_tokens: frozenset[str]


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


def _norm_key(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip().lower())


def _norm_pred(pred: str) -> str:
    p = re.sub(r"[\s-]+", "_", pred.strip().lower())
    if p in {"release_year", "launch_year", "deployment_year", "published_year", "year"}:
        return "year"
    return p


def _is_link_pred(pred: str) -> bool:
    return _norm_pred(pred) in _LINK_PREDICATES


def _pred_matches(claim_pred: str, target_pred: str | None) -> bool:
    if target_pred is None:
        return not _is_link_pred(claim_pred)
    cp = _norm_pred(claim_pred)
    tp = _norm_pred(target_pred)
    return cp == tp or tp in cp or cp in tp


def _extract_numeric(val: str) -> float | None:
    m = _NUM_RE.search(val)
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

    comparison_mode: str | None = None
    if re.search(r"\b(lower|smaller|less|fewer|faster|minimum|min)\b", q_low) and (
        "which" in q_low or " or " in q_low
    ):
        comparison_mode = "min"
    elif re.search(r"\b(higher|larger|greater|more|maximum|max)\b", q_low) and (
        "which" in q_low or " or " in q_low
    ):
        comparison_mode = "max"

    entities: list[str] = []
    for m in _ENTITY_RE.finditer(question):
        tok = m.group(0)
        if tok not in _STOP_CAPS and tok not in entities:
            entities.append(tok)
    if not entities:
        for m in _FALLBACK_CAP_RE.finditer(question):
            tok = m.group(0)
            if tok not in _STOP_CAPS and tok not in entities:
                entities.append(tok)

    tokens = frozenset(
        t.lower() for t in _WORD_RE.findall(question) if len(t) > 2
    )
    return _ParsedQuestion(
        question_entities=tuple(entities),
        target_predicate=target_pred,
        comparison_mode=comparison_mode,
        content_tokens=tokens,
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


def _compute_belief_state(
    parsed_q: _ParsedQuestion,
    claims: list[ClaimTriple],
    auditor: SheafConsistencyAuditor,
) -> _BeliefState:
    """Build a Dirichlet belief state over candidate answers strictly from read claims."""
    # Index link graph and canonical surface forms
    link_adj: dict[str, list[str]] = defaultdict(list)
    canonical_name: dict[str, str] = {}
    for e in parsed_q.question_entities:
        canonical_name[_norm_key(e)] = e

    for c in claims:
        s_key = _norm_key(c.subject)
        canonical_name.setdefault(s_key, c.subject)
        if _is_link_pred(c.predicate):
            v_key = _norm_key(c.value)
            canonical_name.setdefault(v_key, c.value)
            if v_key not in link_adj[s_key]:
                link_adj[s_key].append(v_key)

    # BFS reachability per root entity (up to depth 3)
    reachable_per_root: dict[str, dict[str, int]] = {}
    all_reachable_keys: set[str] = set()
    discovered_bridges: list[str] = []

    for root in parsed_q.question_entities:
        r_key = _norm_key(root)
        visited: dict[str, int] = {r_key: 0}
        queue: deque[tuple[str, int]] = deque([(r_key, 0)])
        while queue:
            curr, depth = queue.popleft()
            if depth >= 3:
                continue
            for nxt in link_adj.get(curr, ()):
                if nxt not in visited:
                    visited[nxt] = depth + 1
                    queue.append((nxt, depth + 1))
                    surf = canonical_name.get(nxt, nxt)
                    if surf not in discovered_bridges:
                        discovered_bridges.append(surf)
        reachable_per_root[root] = visited
        all_reachable_keys.update(visited.keys())

    # Run SheafConsistencyAuditor on all read claims
    all_witnesses = auditor.analyze(claims)
    active_witnesses: list[ContradictionWitness] = []
    unresolved_witnesses: list[ContradictionWitness] = []
    resolved_doc_ids: list[str] = []

    for w in all_witnesses:
        w_key = _norm_key(w.entity)
        is_relevant = (
            (w_key in all_reachable_keys or not all_reachable_keys)
            and _pred_matches(w.predicate, parsed_q.target_predicate)
        )
        if is_relevant:
            active_witnesses.append(w)
            if not w.resolved:
                unresolved_witnesses.append(w)
            elif w.resolution_doc_id and w.resolution_doc_id not in resolved_doc_ids:
                resolved_doc_ids.append(w.resolution_doc_id)

    relevant_claims_for_energy = [
        c
        for c in claims
        if (_norm_key(c.subject) in all_reachable_keys or not all_reachable_keys)
        and _pred_matches(c.predicate, parsed_q.target_predicate)
    ]
    coboundary = float(auditor.coboundary_energy(relevant_claims_for_energy))

    # Index target-predicate claims by subject key
    target_claims_by_subj: dict[str, list[ClaimTriple]] = defaultdict(list)
    unlinked_target_claims: list[ClaimTriple] = []
    for c in claims:
        if _is_link_pred(c.predicate):
            continue
        if _pred_matches(c.predicate, parsed_q.target_predicate):
            s_key = _norm_key(c.subject)
            target_claims_by_subj[s_key].append(c)
            if all_reachable_keys and s_key not in all_reachable_keys:
                unlinked_target_claims.append(c)

    # Identify unexplored bridge entities (reachable at depth >= 1 without target claim and no outgoing link)
    unexplored_bridges: list[str] = []
    for surf in discovered_bridges:
        b_key = _norm_key(surf)
        has_target = bool(target_claims_by_subj.get(b_key))
        has_child = bool(link_adj.get(b_key))
        if not has_target and not has_child:
            unexplored_bridges.append(surf)
        elif not has_target and has_child:
            # Deeper child might still be unexplored; check if any descendant has target
            desc_has_target = any(
                bool(target_claims_by_subj.get(ch)) for ch in link_adj.get(b_key, ())
            )
            if not desc_has_target and surf not in unexplored_bridges:
                unexplored_bridges.append(surf)

    # Build Dirichlet alpha vector
    alpha_map: dict[str, float] = {}
    has_chain_answer = False
    comparison_complete = parsed_q.comparison_mode is None
    resolved_by_auth = False
    best_candidate: str | None = None
    target_supporting_doc_ids: set[str] = set()

    if parsed_q.comparison_mode in {"min", "max"} and len(parsed_q.question_entities) >= 2:
        e1, e2 = parsed_q.question_entities[0], parsed_q.question_entities[1]
        root_vals: dict[str, float] = {}
        for root in (e1, e2):
            best_num: float | None = None
            best_priority = (-1, -1.0)
            for r_sub, depth in reachable_per_root.get(root, {}).items():
                for c in target_claims_by_subj.get(r_sub, ()):
                    num = _extract_numeric(c.value)
                    if num is None:
                        continue
                    target_supporting_doc_ids.add(c.doc_id)
                    prio = (1 if c.is_authoritative else 0, float(depth) + 0.1 * c.confidence)
                    if prio > best_priority:
                        best_priority = prio
                        best_num = num
            if best_num is not None:
                root_vals[root] = best_num

        if e1 in root_vals and e2 in root_vals:
            comparison_complete = True
            has_chain_answer = True
            v1, v2 = root_vals[e1], root_vals[e2]
            winner = (
                (e1 if v1 < v2 else e2)
                if parsed_q.comparison_mode == "min"
                else (e1 if v1 > v2 else e2)
            )
            loser = e2 if winner == e1 else e1
            alpha_map[_KEY_NO_PATH] = 0.25
            alpha_map[_KEY_BRIDGE_PENDING] = 0.25
            alpha_map[winner] = 6.8
            alpha_map[loser] = 0.35
            best_candidate = winner
        else:
            comparison_complete = False
            has_chain_answer = False
            found_any = len(root_vals) > 0 or bool(discovered_bridges)
            alpha_map[_KEY_NO_PATH] = 0.35 if found_any else 1.15
            alpha_map[_KEY_BRIDGE_PENDING] = 1.25 if found_any else 0.30
            alpha_map[e1] = 0.65 if e1 in root_vals else 0.35
            alpha_map[e2] = 0.65 if e2 in root_vals else 0.35
            best_candidate = e1 if e1 in root_vals else (e2 if e2 in root_vals else e1)
    else:
        # Standard inference / temporal / contradiction query
        chain_claims: list[tuple[ClaimTriple, int]] = []
        if all_reachable_keys:
            for root in parsed_q.question_entities:
                for sub_key, depth in reachable_per_root.get(root, {}).items():
                    for c in target_claims_by_subj.get(sub_key, ()):
                        chain_claims.append((c, depth))
        else:
            # Fallback if no capitalized entity was extracted from the question
            for sub_claims in target_claims_by_subj.values():
                for c in sub_claims:
                    chain_claims.append((c, 1))

        # Deduplicate claims by (doc_id, subject, predicate, value)
        seen_c: set[tuple[str, str, str, str]] = set()
        dedup_chain: list[tuple[ClaimTriple, int]] = []
        for c, d in chain_claims:
            sig = (c.doc_id, _norm_key(c.subject), _norm_pred(c.predicate), _norm_key(c.value))
            if sig not in seen_c:
                seen_c.add(sig)
                dedup_chain.append((c, d))

        if dedup_chain:
            has_chain_answer = True
            has_auth = any(c.is_authoritative for c, _ in dedup_chain)
            resolved_by_auth = has_auth
            val_masses: dict[str, float] = defaultdict(float)
            val_surface: dict[str, str] = {}
            for c, depth in dedup_chain:
                target_supporting_doc_ids.add(c.doc_id)
                vk = _norm_key(c.value)
                val_surface.setdefault(vk, c.value)
                if has_auth:
                    if c.is_authoritative:
                        val_masses[vk] += 8.5 * max(0.5, c.confidence)
                        if c.doc_id not in resolved_doc_ids:
                            resolved_doc_ids.append(c.doc_id)
                    else:
                        val_masses[vk] += 0.25 * max(0.2, c.confidence)
                else:
                    # Prefer deeper hop claims slightly when multiple exist
                    weight = (4.6 + 0.3 * depth) * max(0.5, c.confidence)
                    val_masses[vk] += weight

            alpha_map[_KEY_NO_PATH] = 0.25
            alpha_map[_KEY_BRIDGE_PENDING] = 0.25
            for vk, mass in val_masses.items():
                surf = val_surface[vk]
                alpha_map[surf] = alpha_map.get(surf, 0.0) + mass

            # Pick top answer value (tie-breaking deterministically by sorted value)
            best_vk = max(val_masses.keys(), key=lambda k: (val_masses[k], k))
            best_candidate = val_surface[best_vk]
        else:
            # No chain-grounded answer yet
            has_chain_answer = False
            if discovered_bridges:
                alpha_map[_KEY_NO_PATH] = 0.30
                alpha_map[_KEY_BRIDGE_PENDING] = 1.35
            else:
                alpha_map[_KEY_NO_PATH] = 1.15
                alpha_map[_KEY_BRIDGE_PENDING] = 0.25

            # Add weak contextual evidence from unlinked claims (models uncalibrated extractive guessing)
            if unlinked_target_claims:
                ctx_masses: dict[str, float] = defaultdict(float)
                ctx_surface: dict[str, str] = {}
                for c in unlinked_target_claims[:4]:
                    vk = _norm_key(c.value)
                    ctx_surface.setdefault(vk, c.value)
                    ctx_masses[vk] += 0.32
                for vk, mass in ctx_masses.items():
                    alpha_map[ctx_surface[vk]] = mass
                best_vk = max(ctx_masses.keys(), key=lambda k: (ctx_masses[k], k))
                best_candidate = ctx_surface[best_vk]
            else:
                # Minimal uniform placeholder mass for unknown answer space
                alpha_map["__CAND_A__"] = 0.25
                alpha_map["__CAND_B__"] = 0.25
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
    )


def _bootstrapped_committee_js(
    parsed_q: _ParsedQuestion,
    read_docs: list[Document],
    claims_by_doc: dict[str, list[ClaimTriple]],
    auditor: SheafConsistencyAuditor,
    rng: np.random.Generator,
    n_members: int = 5,
) -> float:
    if len(read_docs) < 2:
        return 0.35
    doc_ids = [d.doc_id for d in read_docs]
    member_maps: list[dict[str, float]] = []
    all_keys: set[str] = set()
    for _ in range(n_members):
        sampled_idx = rng.integers(0, len(doc_ids), size=len(doc_ids))
        sub_claims: list[ClaimTriple] = []
        for idx in sampled_idx:
            sub_claims.extend(claims_by_doc.get(doc_ids[int(idx)], ()))
        st = _compute_belief_state(parsed_q, sub_claims, auditor)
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


def _text_token_set(text: str) -> frozenset[str]:
    return frozenset(t.lower() for t in _WORD_RE.findall(text) if len(t) > 2)


def _jaccard_overlap(a: frozenset[str], b: frozenset[str]) -> float:
    if not a or not b:
        return 0.0
    return float(len(a & b) / len(a | b))


def _max_stale_overlap(doc_tokens: frozenset[str], stale_sets: list[frozenset[str]]) -> float:
    if not stale_sets:
        return 0.0
    return max(_jaccard_overlap(doc_tokens, s) for s in stale_sets)


def _extract_naive_expansion_terms(doc: Document, seen_terms: set[str]) -> list[str]:
    """Extract capitalized/rare tokens from a read doc without filtering noise."""
    candidates: list[str] = []
    for m in _ENTITY_RE.finditer(doc.text):
        tok = m.group(0)
        if tok not in _STOP_CAPS and tok not in seen_terms:
            candidates.append(tok)
    # Also pick rare-looking alphanumeric tokens (e.g., boilerplate jargon in Noisy-TV)
    for tok in _WORD_RE.findall(doc.text):
        if len(tok) >= 6 and tok.lower() not in seen_terms and tok not in candidates:
            candidates.append(tok)
        if len(candidates) >= 6:
            break
    return candidates[:4]


def _normalize_answer(text: str | None) -> str:
    if text is None:
        return ""
    s = text.strip().lower()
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
    targets = (gold, *aliases)
    for t in targets:
        t_norm = _normalize_answer(t)
        if p_norm == t_norm or p_compact == t_norm.replace(" ", ""):
            return True
    return False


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
    flagged_contradiction_docs: set[str],
    trace: list[dict[str, Any]],
) -> EpisodeResult:
    """Strictly post-hoc evaluation using ground-truth query & doc labels."""
    read_ids = {d.doc_id for d in read_docs}
    total_tokens = sum(d.tokens for d in read_docs)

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

    # Contradiction recall: fraction of contradictory_pairs where both sides OR authoritative resolution
    # were uncovered & flagged/resolved.
    res_doc_id = query.metadata.get("resolution_doc_id")
    if query.contradictory_pairs:
        recalled = 0
        for d1, d2 in query.contradictory_pairs:
            both_flagged = (
                d1 in read_ids
                and d2 in read_ids
                and (d1 in flagged_contradiction_docs or d2 in flagged_contradiction_docs)
            )
            resolved_found = (
                res_doc_id is not None
                and str(res_doc_id) in read_ids
                and (
                    str(res_doc_id) in flagged_contradiction_docs
                    or final_state.resolved_by_authoritative
                )
            )
            if both_flagged or resolved_found:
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
        trace=trace,
    )


def run_rag_episode(
    method: str,
    docs: list[Document],
    query: QueryTask,
    seed: int,
    max_steps: int = 5,
    token_budget: int = 1200,
    index: HybridFisherRaoIndex | None = None,
) -> EpisodeResult:
    """Run a single multi-hop RAG episode under strict anti-leakage guarantees.

    If a prebuilt ``index`` is supplied, it is deep-copied internally so that
    online Fisher-Rao access counts and variance statistics never leak across
    episodes or methods.
    """
    if method not in METHODS:
        raise ValueError(f"Unknown method: {method!r}. Expected one of {METHODS}.")

    # Isolated index per episode (zero cross-method state leakage)
    local_index = (
        copy.deepcopy(index)
        if index is not None
        else HybridFisherRaoIndex(docs, seed=seed)
    )
    rng = np.random.default_rng(seed * 7919 + METHODS.index(method) * 97 + 13)
    auditor = SheafConsistencyAuditor()

    # Parse ONLY the natural-language question string (no gold/metadata access!)
    parsed_q = _parse_question(query.question)

    read_docs: list[Document] = []
    read_ids: set[str] = set()
    claims_by_doc: dict[str, list[ClaimTriple]] = {}
    all_claims: list[ClaimTriple] = []
    tokens_read = 0
    num_search_steps = 0
    belief_shifts: list[float] = []
    flagged_contradiction_docs: set[str] = set()
    trace: list[dict[str, Any]] = []

    # Distractor shield state (used by GEHC & C(q))
    zero_shift_token_sets: list[frozenset[str]] = []
    direction_progress_ema: dict[str, float] = defaultdict(lambda: 0.35)
    queried_bridges: set[str] = set()
    naive_seen_terms: set[str] = set(parsed_q.content_tokens)

    state = _compute_belief_state(parsed_q, all_claims, auditor)
    prev_dist = dict(state.dist_map)

    def _read_selected(doc_ids_to_read: list[str], record_fr_access: bool = False) -> tuple[list[Document], float]:
        nonlocal tokens_read, state, prev_dist
        newly_read: list[Document] = []
        for did in doc_ids_to_read:
            if did in read_ids:
                continue
            doc = local_index.get_doc(did)
            if tokens_read + doc.tokens > token_budget and read_docs:
                continue
            read_ids.add(did)
            read_docs.append(doc)
            tokens_read += doc.tokens
            if record_fr_access:
                local_index.record_access(did)
            doc_claims = extract_claims(doc)
            claims_by_doc[did] = doc_claims
            all_claims.extend(doc_claims)
            newly_read.append(doc)
        if not newly_read:
            return newly_read, 0.0
        state = _compute_belief_state(parsed_q, all_claims, auditor)
        fr_shift = _aligned_fisher_rao(prev_dist, state.dist_map)
        prev_dist = dict(state.dist_map)
        belief_shifts.append(fr_shift)
        return newly_read, fr_shift

    def _build_bridge_query(default_q: str) -> str:
        pred_word = parsed_q.target_predicate or ""
        for b in state.unexplored_bridges:
            if b not in queried_bridges:
                queried_bridges.add(b)
                return f"{b} {pred_word} reported measured".strip()
        # For comparisons, check if one root entity still lacks a bridge
        if parsed_q.comparison_mode and len(parsed_q.question_entities) >= 2:
            for e in parsed_q.question_entities:
                if e not in queried_bridges:
                    queried_bridges.add(e)
                    return f"{e} uses built on relies on {pred_word}".strip()
        return default_q

    # =========================================================================
    # Method 1: fixed_topk_cosine (1-shot dense cosine top-3)
    # =========================================================================
    if method == "fixed_topk_cosine":
        num_search_steps = 1
        hits = local_index.search_cosine(query.question, top_k=3)
        chosen = [h.doc_id for h in hits]
        _, fr_shift = _read_selected(chosen, record_fr_access=False)
        trace.append(
            {
                "step": 1,
                "query": query.question,
                "docs_read": chosen,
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
            read_docs,
            state.best_candidate,
            abstained,
            num_search_steps,
            belief_shifts,
            state,
            flagged_contradiction_docs,
            trace,
        )

    # =========================================================================
    # Method 2: iterative_bm25_naive (greedy lexical expansion, no noise/EU gate)
    # =========================================================================
    if method == "iterative_bm25_naive":
        cur_query = query.question
        for step in range(1, max_steps + 1):
            if tokens_read >= token_budget:
                break
            num_search_steps += 1
            hits = local_index.search_lexical(cur_query, top_k=2, exclude_ids=read_ids)
            if not hits:
                break
            chosen = [h.doc_id for h in hits]
            newly, fr_shift = _read_selected(chosen, record_fr_access=False)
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
            # Naive lexical expansion from newly read docs (vulnerable to boilerplate & red herrings)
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
            read_docs,
            state.best_candidate,
            abstained,
            num_search_steps,
            belief_shifts,
            state,
            flagged_contradiction_docs,
            trace,
        )

    # =========================================================================
    # Method 3: entropy_only_rag (total entropy H gating, conflates AU & EU)
    # =========================================================================
    if method == "entropy_only_rag":
        cur_query = query.question
        for step in range(1, max_steps + 1):
            if tokens_read >= token_budget:
                break
            if step > 1 and state.total_entropy <= 0.55 and state.comparison_complete:
                break
            num_search_steps += 1
            hits = local_index.search_cosine(cur_query, top_k=2, exclude_ids=read_ids)
            if not hits:
                break
            chosen = [h.doc_id for h in hits]
            newly, fr_shift = _read_selected(chosen, record_fr_access=False)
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
            cur_query = _build_bridge_query(query.question)

        abstained = state.best_candidate is None
        return _evaluate_episode(
            method,
            query,
            seed,
            read_docs,
            state.best_candidate,
            abstained,
            num_search_steps,
            belief_shifts,
            state,
            flagged_contradiction_docs,
            trace,
        )

    # =========================================================================
    # Method 4: mind_uncertainty_rag (entropy + maxAttn query-overlap + consistency)
    # =========================================================================
    if method == "mind_uncertainty_rag":
        cur_query = query.question
        for step in range(1, max_steps + 1):
            if tokens_read >= token_budget:
                break
            if step > 1 and state.has_chain_answer and state.comparison_complete:
                # MIND stops once entity-consistent uncertainty drops below dynamic threshold
                max_attn_support = 0.85 if state.has_chain_answer else 0.15
                eff_unc = state.total_entropy * (1.0 - 0.30 * max_attn_support)
                if eff_unc <= 0.45:
                    break
            num_search_steps += 1
            hits = local_index.search_cosine(cur_query, top_k=5, exclude_ids=read_ids)
            if not hits:
                break
            # Rerank by query-entity / bridge overlap ("maxAttn" influence proxy)
            active_ents = {e.lower() for e in (*parsed_q.question_entities, *state.discovered_bridges)}
            scored_hits: list[tuple[float, RetrievalHit]] = []
            for h in hits:
                doc = local_index.get_doc(h.doc_id)
                toks = _text_token_set(doc.title + " " + doc.text[:220])
                ent_attn = sum(1.0 for e in active_ents if e in toks) / max(1, len(active_ents))
                q_attn = _jaccard_overlap(toks, parsed_q.content_tokens)
                mind_score = 0.55 * h.score + 0.30 * ent_attn + 0.15 * q_attn
                scored_hits.append((mind_score, h))
            scored_hits.sort(key=lambda x: x[0], reverse=True)
            chosen = [h.doc_id for _, h in scored_hits[:2]]
            newly, fr_shift = _read_selected(chosen, record_fr_access=False)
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
            cur_query = _build_bridge_query(query.question)

        # MIND abstains only when zero chain evidence AND high total entropy
        abstained = (not state.has_chain_answer) and (state.total_entropy > 1.05)
        return _evaluate_episode(
            method,
            query,
            seed,
            read_docs,
            state.best_candidate,
            abstained,
            num_search_steps,
            belief_shifts,
            state,
            flagged_contradiction_docs,
            trace,
        )

    # =========================================================================
    # Method 5: logtoku_dirichlet_rag (Dirichlet EU-only gating + calibrated abstention)
    # =========================================================================
    if method == "logtoku_dirichlet_rag":
        cur_query = query.question
        for step in range(1, max_steps + 1):
            if tokens_read >= token_budget:
                break
            if step > 1 and state.epistemic <= 0.22 and state.comparison_complete:
                break
            num_search_steps += 1
            hits = local_index.search_cosine(cur_query, top_k=2, exclude_ids=read_ids)
            if not hits:
                break
            chosen = [h.doc_id for h in hits]
            newly, fr_shift = _read_selected(chosen, record_fr_access=False)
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
            cur_query = _build_bridge_query(query.question)

        # Calibrated Dirichlet EU abstention
        abstained = (
            state.epistemic > 0.26
            or not state.has_chain_answer
            or not state.comparison_complete
            or state.best_candidate is None
        )
        return _evaluate_episode(
            method,
            query,
            seed,
            read_docs,
            state.best_candidate,
            abstained,
            num_search_steps,
            belief_shifts,
            state,
            flagged_contradiction_docs,
            trace,
        )

    # =========================================================================
    # Method 6: committee_disagreement_rag (M=5 ensemble retriever + belief JS)
    # =========================================================================
    if method == "committee_disagreement_rag":
        cur_query = query.question
        for step in range(1, max_steps + 1):
            if tokens_read >= token_budget:
                break
            comm_js = _bootstrapped_committee_js(
                parsed_q, read_docs, claims_by_doc, auditor, rng, n_members=5
            )
            if step > 1 and state.has_chain_answer and state.comparison_complete and comm_js < 0.05:
                break
            num_search_steps += 1
            hits, doc_disagree = local_index.search_committee(
                cur_query, top_k=6, n_members=5, exclude_ids=read_ids
            )
            if not hits:
                break
            scored = [
                (0.55 * h.score + 0.45 * doc_disagree.get(h.doc_id, 0.0), h)
                for h in hits
            ]
            scored.sort(key=lambda x: x[0], reverse=True)
            chosen = [h.doc_id for _, h in scored[:2]]
            newly, fr_shift = _read_selected(chosen, record_fr_access=False)
            trace.append(
                {
                    "step": step,
                    "query": cur_query,
                    "docs_read": [d.doc_id for d in newly],
                    "committee_js": comm_js,
                    "fr_shift": fr_shift,
                }
            )
            if not newly:
                break
            cur_query = _build_bridge_query(query.question)

        abstained = state.best_candidate is None
        return _evaluate_episode(
            method,
            query,
            seed,
            read_docs,
            state.best_candidate,
            abstained,
            num_search_steps,
            belief_shifts,
            state,
            flagged_contradiction_docs,
            trace,
        )

    # =========================================================================
    # Method 7: fisher_rao_retrieval_rag (Fisher-Rao access ramp + FR belief stop)
    # =========================================================================
    if method == "fisher_rao_retrieval_rag":
        cur_query = query.question
        last_fr = 1.0
        for step in range(1, max_steps + 1):
            if tokens_read >= token_budget:
                break
            if (
                step > 1
                and state.has_chain_answer
                and state.comparison_complete
                and last_fr < 0.08
            ):
                break
            num_search_steps += 1
            hits = local_index.search_fisher_rao(
                cur_query, top_k=2, exclude_ids=read_ids, record_access=True
            )
            if not hits:
                break
            chosen = [h.doc_id for h in hits]
            newly, fr_shift = _read_selected(chosen, record_fr_access=False)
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
            cur_query = _build_bridge_query(query.question)

        abstained = state.best_candidate is None
        return _evaluate_episode(
            method,
            query,
            seed,
            read_docs,
            state.best_candidate,
            abstained,
            num_search_steps,
            belief_shifts,
            state,
            flagged_contradiction_docs,
            trace,
        )

    # =========================================================================
    # Method 8: gehc_nlp_belief_shift (Belief-shift + signed LP distractor shield)
    # =========================================================================
    if method == "gehc_nlp_belief_shift":
        for step in range(1, max_steps + 1):
            if tokens_read >= token_budget:
                break
            if step > 1 and state.has_chain_answer and state.comparison_complete:
                break

            # Candidate query directions: bridge-focused + structural + original
            cand_queries: list[tuple[str, str]] = []
            pred_word = parsed_q.target_predicate or ""
            for b in state.unexplored_bridges:
                cand_queries.append((f"bridge:{b}", f"{b} {pred_word} reported measured".strip()))
            if not state.discovered_bridges or not state.comparison_complete:
                for e in parsed_q.question_entities:
                    cand_queries.append(
                        (f"struct:{e}", f"{e} uses operates on relies on architecture")
                    )
            cand_queries.append(("orig", query.question))

            # Retrieve & score candidates with GEHC belief-shift distractor shield
            ranked_candidates: dict[str, tuple[float, str, str]] = {}
            prev_h = state.total_entropy

            for dir_key, q_str in cand_queries[:5]:
                hits = local_index.search_fisher_rao(
                    q_str, top_k=5, exclude_ids=read_ids, record_access=False
                )
                lp_ema = direction_progress_ema[dir_key]
                for h in hits:
                    doc = local_index.get_doc(h.doc_id)
                    noise = document_noise_score(doc.text)
                    d_toks = _text_token_set(doc.text)
                    stale = _max_stale_overlap(d_toks, zero_shift_token_sets)
                    dir_bonus = 0.45 if dir_key.startswith(("bridge:", "struct:")) else 0.0
                    gehc_score = (
                        (h.score + dir_bonus + 0.35 * lp_ema)
                        * (1.0 - 0.85 * noise)
                        * (1.0 - 0.75 * stale)
                    )
                    if h.doc_id not in ranked_candidates or gehc_score > ranked_candidates[h.doc_id][0]:
                        ranked_candidates[h.doc_id] = (gehc_score, dir_key, q_str)

            if not ranked_candidates:
                break
            ordered = sorted(ranked_candidates.items(), key=lambda kv: kv[1][0], reverse=True)
            k_pick = 2 if (parsed_q.comparison_mode is not None and not state.comparison_complete) else 1
            chosen_ids = [did for did, _ in ordered[:k_pick]]
            best_dir_key = ordered[0][1][1]
            best_q_str = ordered[0][1][2]

            num_search_steps += 1
            newly, fr_shift = _read_selected(chosen_ids, record_fr_access=True)
            if not newly:
                break
            signed_lp = prev_h - state.total_entropy
            direction_progress_ema[best_dir_key] = (
                0.5 * direction_progress_ema[best_dir_key] + 0.5 * (fr_shift + 0.3 * signed_lp)
            )
            if fr_shift < 0.02:
                for nd in newly:
                    zero_shift_token_sets.append(_text_token_set(nd.text))
            trace.append(
                {
                    "step": step,
                    "query": best_q_str,
                    "docs_read": [nd.doc_id for nd in newly],
                    "fr_shift": fr_shift,
                    "signed_lp": signed_lp,
                    "epistemic": state.epistemic,
                }
            )

        abstained = (not state.has_chain_answer) and (state.epistemic > 0.32)
        return _evaluate_episode(
            method,
            query,
            seed,
            read_docs,
            state.best_candidate,
            abstained,
            num_search_steps,
            belief_shifts,
            state,
            flagged_contradiction_docs,
            trace,
        )

    # =========================================================================
    # Method 9: c_q_hybrid_curiosity (Full PGIS C(q) + Fisher-Rao + Sheaf H^1 + Dirichlet EU)
    # =========================================================================
    for step in range(1, max_steps + 1):
        if tokens_read >= token_budget:
            break

        # Record any active contradictions detected by the sheaf auditor
        for w in state.active_witnesses:
            flagged_contradiction_docs.update(w.doc_ids)
            if w.resolution_doc_id:
                flagged_contradiction_docs.add(w.resolution_doc_id)
        for rdid in state.resolved_doc_ids:
            flagged_contradiction_docs.add(rdid)

        # Stopping gate: low epistemic uncertainty AND no unresolved H^1 contradiction AND complete chain
        # If answer rests on only 1 uncorroborated non-authoritative source, allow a single
        # corroboration/erratum probe (which stops immediately if no high-relevance doc mentions the bridge).
        has_unresolved = len(state.unresolved_witnesses) > 0
        needs_corroboration = (
            state.has_chain_answer
            and state.comparison_complete
            and not has_unresolved
            and not state.resolved_by_authoritative
            and state.n_target_supporting_docs == 1
            and parsed_q.comparison_mode is None
            and len(state.discovered_bridges) > 0
        )
        if (
            step > 1
            and state.has_chain_answer
            and state.comparison_complete
            and not has_unresolved
            and not needs_corroboration
            and state.epistemic <= 0.22
        ):
            break

        # Generate structured candidate queries:
        # 1) Sheaf H^1 falsification / erratum queries when unresolved contradictions exist
        # 2) Corroboration / audit probe when only 1 unverified source backs the answer
        # 3) Bridge-entity target-metric queries
        # 4) Structural hop-1 queries for root entities lacking bridges
        # 5) Original question
        cand_queries: list[tuple[str, str, bool]] = []  # (dir_key, query_str, is_falsification)
        pred_word = parsed_q.target_predicate or ""

        for w in state.unresolved_witnesses:
            cand_queries.append(
                (
                    f"falsify:{w.entity}:{w.predicate}",
                    f"official erratum audit resolution {w.entity} {w.predicate} superseding",
                    True,
                )
            )
        if needs_corroboration:
            for b in state.discovered_bridges[-2:]:
                cand_queries.append(
                    (
                        f"corrob:{b}",
                        f"official erratum {b} {pred_word} benchmark audit superseding".strip(),
                        True,
                    )
                )
        for b in state.unexplored_bridges:
            cand_queries.append(
                (f"bridge:{b}", f"{b} {pred_word} reported recorded measured".strip(), False)
            )
        if not state.discovered_bridges or not state.comparison_complete:
            for e in parsed_q.question_entities:
                cand_queries.append(
                    (f"struct:{e}", f"{e} uses operates on relies on subsystem", False)
                )
        if not needs_corroboration:
            cand_queries.append(("orig", query.question, False))

        # Score candidate documents using PGIS cost_normalized_curiosity(I, G, P, F, K)
        ranked_cq: dict[str, tuple[float, str, str]] = {}
        prev_h = state.total_entropy
        bridge_keys_low = {b.lower() for b in state.discovered_bridges}

        for dir_key, q_str, is_falsify in cand_queries[:5]:
            fr_hits = local_index.search_fisher_rao(
                q_str, top_k=5, exclude_ids=read_ids, record_access=False
            )
            comm_hits, doc_disagree = local_index.search_committee(
                q_str, top_k=5, n_members=5, exclude_ids=read_ids
            )
            # Merge unique candidate hits by doc_id
            merged_hits: dict[str, RetrievalHit] = {h.doc_id: h for h in fr_hits}
            for h in comm_hits:
                if h.doc_id not in merged_hits or h.score > merged_hits[h.doc_id].score:
                    merged_hits[h.doc_id] = h

            lp_ema = direction_progress_ema[dir_key]
            for h in merged_hits.values():
                doc = local_index.get_doc(h.doc_id)
                if tokens_read + doc.tokens > token_budget and read_docs:
                    continue
                low_txt = (doc.title + " " + doc.text).lower()
                # During corroboration-only probe, strictly require mention of the active bridge entity
                if needs_corroboration and not any(bk in low_txt for bk in bridge_keys_low):
                    continue

                noise = document_noise_score(doc.text)
                d_toks = _text_token_set(doc.text)
                stale = _max_stale_overlap(d_toks, zero_shift_token_sets)
                shield = (1.0 - 0.88 * noise) * (1.0 - 0.72 * stale)

                info_gain = max(
                    0.0,
                    (h.score + 0.35 * doc_disagree.get(h.doc_id, 0.0) + 0.25 * state.epistemic)
                    * shield,
                )
                cap_gain = (
                    (0.75 if dir_key.startswith(("bridge:", "struct:")) else 0.15) * shield
                )
                progress = max(0.0, lp_ema) * shield
                if is_falsify:
                    audit_cue = 1.0 if any(
                        kw in low_txt for kw in ("erratum", "authoritative", "superseding", "audit")
                    ) else 0.35
                    energy_scale = min(2.0, max(0.75, state.coboundary_energy)) if has_unresolved else 0.65
                    falsification = 1.8 * energy_scale * audit_cue * shield
                else:
                    falsification = 0.0

                cost = max(0.25, doc.tokens / 80.0)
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
                    epsilon=0.8,
                )
                if h.doc_id not in ranked_cq or cq > ranked_cq[h.doc_id][0]:
                    ranked_cq[h.doc_id] = (cq, dir_key, q_str)

        if not ranked_cq:
            break
        ordered_cq = sorted(ranked_cq.items(), key=lambda kv: kv[1][0], reverse=True)
        best_cq = ordered_cq[0][1][0]
        if best_cq < 0.03:
            break

        k_pick = 2 if (parsed_q.comparison_mode is not None and not state.comparison_complete) else 1
        chosen_ids = [did for did, _ in ordered_cq[:k_pick]]
        best_dir_key = ordered_cq[0][1][1]
        best_q_str = ordered_cq[0][1][2]

        num_search_steps += 1
        newly, fr_shift = _read_selected(chosen_ids, record_fr_access=True)
        if not newly:
            break

        # Update sheaf flags after reading
        for w in state.active_witnesses:
            flagged_contradiction_docs.update(w.doc_ids)
            if w.resolution_doc_id:
                flagged_contradiction_docs.add(w.resolution_doc_id)
        for rdid in state.resolved_doc_ids:
            flagged_contradiction_docs.add(rdid)

        signed_lp = prev_h - state.total_entropy
        direction_progress_ema[best_dir_key] = (
            0.5 * direction_progress_ema[best_dir_key] + 0.5 * (fr_shift + 0.25 * signed_lp)
        )
        if fr_shift < 0.02 and not state.unresolved_witnesses:
            for nd in newly:
                zero_shift_token_sets.append(_text_token_set(nd.text))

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
            }
        )

        # If a single conflict doc was found, check once more for contradictions/errata
        # even if epistemic dropped slightly after first answer doc
        if (
            state.has_chain_answer
            and state.comparison_complete
            and not state.unresolved_witnesses
            and state.resolved_by_authoritative
            and state.epistemic <= 0.22
        ):
            break

    # Calibrated abstention gate via Dirichlet epistemic uncertainty + chain completeness
    abstained = (
        state.epistemic > 0.26
        or not state.has_chain_answer
        or not state.comparison_complete
        or state.best_candidate is None
    )
    return _evaluate_episode(
        method,
        query,
        seed,
        read_docs,
        state.best_candidate,
        abstained,
        num_search_steps,
        belief_shifts,
        state,
        flagged_contradiction_docs,
        trace,
    )


def run_benchmark_suite(
    regimes: tuple[RegimeName, ...] = REGIMES,
    methods: tuple[str, ...] = METHODS,
    n_seeds: int = 30,
    n_queries_per_seed: int = 4,
    max_steps: int = 5,
    token_budget: int = 1200,
) -> list[EpisodeResult]:
    """Run the full (regime x seed x method x query) benchmark with isolated indices."""
    results: list[EpisodeResult] = []
    for regime in regimes:
        for seed in range(n_seeds):
            docs, queries = generate_benchmark_instance(
                regime=regime,
                seed=seed,
                n_queries=n_queries_per_seed,
            )
            # Fit vectorizer/SVD once per (regime, seed), then deep-copy inside run_rag_episode
            # so every method & episode gets 100% isolated mutable access/variance state.
            base_index = HybridFisherRaoIndex(docs, seed=seed)
            for method in methods:
                for query in queries:
                    res = run_rag_episode(
                        method=method,
                        docs=docs,
                        query=query,
                        seed=seed,
                        max_steps=max_steps,
                        token_budget=token_budget,
                        index=base_index,
                    )
                    results.append(res)
    return results
