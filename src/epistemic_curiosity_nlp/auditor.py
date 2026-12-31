"""Claim extraction, cellular-sheaf H^1 consistency auditing, active corpus exploration, and document loading."""

from __future__ import annotations

import hashlib
import json
import math
import pathlib
import re
from collections import defaultdict
from typing import Any

import numpy as np

from epistemic_curiosity_nlp.retrieval import HybridFisherRaoIndex
from epistemic_curiosity_nlp.types import ClaimTriple, ContradictionWitness, Document
from epistemic_curiosity_nlp.uncertainty import (
    cost_normalized_curiosity,
    diagonal_gaussian_fisher_rao_sq,
)

_AUTHORITATIVE_RE = re.compile(
    r"\b(?:authoritative\s+audit|official\s+erratum|supersedes\s+(?:prior|earlier|previous)|"
    r"verified\s+correction|confirmed\s+value|official\s+audit|authoritative\s+correction|"
    r"audit\s+resolution|officially\s+confirmed|final\s+verified|erratum\s+notice)\b",
    re.IGNORECASE,
)
_NEGATION_RE = re.compile(
    r"\b(?:does\s+not|did\s+not|is\s+not|was\s+not|are\s+not|were\s+not|cannot|never|"
    r"retracted|incorrect|false\s+claim|no\s+longer|not\s+true|refuted|invalidated)\b",
    re.IGNORECASE,
)
_SUPERSEDED_CLAUSE_RE = re.compile(
    r"(?:\(\s*(?:supersedes|replacing|rather\s+than|not|instead\s+of|retracting)[^)]*\)"
    r"|,\s*(?:not|rather\s+than|instead\s+of|superseding|retracting)\s+[^.;]+)",
    re.IGNORECASE,
)
_LEAD_PREFIX_RE = re.compile(
    r"^(?:(?:official\s+erratum|authoritative\s+audit(?:\s+resolution)?|verified\s+correction|"
    r"confirmed\s+value|erratum(?:\s+notice)?|audit\s+update|correction|note|update)\s*[:\-]\s*|"
    r"(?:an?\s+)?(?:official\s+erratum|authoritative\s+audit|verified\s+correction)\s+"
    r"(?:confirms|states|establishes|verifies|reports)\s+(?:that\s+)?|"
    r"according\s+to\s+[^,]{2,60},\s*)",
    re.IGNORECASE,
)
_AUDIT_TITLE_RE = re.compile(
    r"\b(?:erratum|audit|correction|verified|resolution|confirmed|update|supersedes)\b",
    re.IGNORECASE,
)
_STOP_WORDS: frozenset[str] = frozenset(
    {
        "the",
        "a",
        "an",
        "of",
        "in",
        "on",
        "at",
        "to",
        "for",
        "by",
        "with",
        "from",
        "and",
        "or",
        "is",
        "are",
        "was",
        "were",
        "be",
        "been",
        "that",
        "this",
        "it",
        "its",
        "as",
        "into",
        "about",
        "over",
        "under",
        "after",
        "before",
        "during",
        "not",
        "no",
    }
)
_NUMERIC_UNIT_RE = re.compile(
    r"^\s*([+-]?\d+(?:,\d{3})*(?:\.\d+)?)\s*([%a-zA-Z/_-]*)\s*$"
)
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\-\*#])|\n+")
_MD_HEADING_RE = re.compile(r"^#{1,6}\s+(.+)$")
_MD_BULLET_KV_RE = re.compile(
    r"^\s*[-*•]\s*\*{0,2}([A-Za-z][A-Za-z0-9 _/-]{1,48}?)\*{0,2}\s*[:=]\s*\*{0,2}(.+?)\*{0,2}\s*$"
)
_ENTITY_PAT = r"([A-Z][A-Za-z0-9_-]*(?:\s+(?:[A-Z][A-Za-z0-9_-]*|\d+(?:\.\d+)?|of|for|and|in)){0,5})"
_PRED_PAT = r"([a-zA-Z][a-zA-Z0-9 _/-]{1,36}?)"

# Ordered structured claim extraction patterns: (regex, builder)
_STRUCTURED_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    # "The <pred> of <Entity> is/was <Value>"
    (
        re.compile(
            rf"^(?:The\s+)?{_PRED_PAT}\s+of\s+{_ENTITY_PAT}\s+(?:is|was|equals|stands\s+at)\s+([^.;]+)",
            re.IGNORECASE,
        ),
        "pred_of_subj",
    ),
    # "<Entity>'s <pred> is/was <Value>"
    (
        re.compile(
            rf"^{_ENTITY_PAT}'s\s+{_PRED_PAT}\s+(?:is|was|equals)\s+([^.;]+)",
        ),
        "subj_pred_val",
    ),
    # "<Entity> reported/measured/recorded/achieved/verified <pred> of <Value>"
    (
        re.compile(
            rf"^{_ENTITY_PAT}\s+(?:reported|measured|recorded|achieved|observed|demonstrated|verified|confirmed|established|has|had)\s+"
            rf"(?:an?\s+|the\s+)?{_PRED_PAT}\s+of\s+([^.;]+)",
        ),
        "subj_pred_val",
    ),
    # "<Entity> has <pred> =/: <Value>"
    (
        re.compile(
            rf"^{_ENTITY_PAT}\s+(?:has|had|sets)\s+{_PRED_PAT}\s*[:=]\s*([^.;]+)",
        ),
        "subj_pred_val",
    ),
    # "<Entity> is/was developed by <Value>"
    (
        re.compile(
            rf"^{_ENTITY_PAT}\s+(?:is|was|are|were)?\s*(?:not\s+)?developed\s+by\s+([^.;]+)",
        ),
        "fixed:developed_by",
    ),
    # "<Entity> is/was headquartered in <Value>"
    (
        re.compile(
            rf"^{_ENTITY_PAT}\s+(?:is|was|are|were)?\s*(?:not\s+)?headquartered\s+in\s+([^.;]+)",
        ),
        "fixed:headquartered_in",
    ),
    # "<Entity> is/was located/based in <Value>"
    (
        re.compile(
            rf"^{_ENTITY_PAT}\s+(?:is|was|are|were)?\s*(?:not\s+)?(?:located|based)\s+in\s+([^.;]+)",
        ),
        "fixed:located_in",
    ),
    # "<Entity> was/is founded by <Value>"
    (
        re.compile(
            rf"^{_ENTITY_PAT}\s+(?:is|was)?\s*(?:not\s+)?founded\s+by\s+([^.;]+)",
        ),
        "fixed:founded_by",
    ),
    # "<Entity> was/is founded in <Value>"
    (
        re.compile(
            rf"^{_ENTITY_PAT}\s+(?:is|was)?\s*(?:not\s+)?founded\s+in\s+([^.;]+)",
        ),
        "fixed:founded_in",
    ),
    # "<Entity> is/was led/directed by <Value>"
    (
        re.compile(
            rf"^{_ENTITY_PAT}\s+(?:is|was)?\s*(?:not\s+)?(?:led|directed)\s+by\s+([^.;]+)",
        ),
        "fixed:led_by",
    ),
    # "<Entity> operates/runs on <Value>"
    (
        re.compile(
            rf"^{_ENTITY_PAT}\s+(?:does\s+not\s+|did\s+not\s+)?(?:operates?|runs?)\s+on\s+([^.;]+)",
        ),
        "fixed:operates_on",
    ),
    # "<Entity> uses/utilizes <Value>"
    (
        re.compile(
            rf"^{_ENTITY_PAT}\s+(?:does\s+not\s+|did\s+not\s+)?(?:uses?|utilizes?)\s+([^.;]+)",
        ),
        "fixed:uses",
    ),
    # "<Entity> achieved <Value>"
    (
        re.compile(
            rf"^{_ENTITY_PAT}\s+(?:did\s+not\s+)?achieved?\s+([^.;]+)",
        ),
        "fixed:achieved",
    ),
    # "<Entity> requires/produces/depends on/connects to <Value>"
    (
        re.compile(
            rf"^{_ENTITY_PAT}\s+(?:does\s+not\s+)?(requires?|produces?|outputs?|costs?|contains?)\s+([^.;]+)",
        ),
        "verb_pred",
    ),
    (
        re.compile(
            rf"^{_ENTITY_PAT}\s+(?:does\s+not\s+)?(?:depends?\s+on|relies?\s+on)\s+([^.;]+)",
        ),
        "fixed:depends_on",
    ),
    (
        re.compile(
            rf"^{_ENTITY_PAT}\s+(?:does\s+not\s+)?connects?\s+to\s+([^.;]+)",
        ),
        "fixed:connects_to",
    ),
    # "<Entity> <pred>: <Value>" or "<Entity> <pred> = <Value>"
    (
        re.compile(
            rf"^{_ENTITY_PAT}\s+([a-z][a-z0-9_/-]{{1,28}})\s*[:=]\s*([^.;]+)",
        ),
        "subj_pred_val",
    ),
    # "<Entity> = <Value>" (e.g., "X = 42 ms")
    (
        re.compile(
            r"^([A-Za-z][A-Za-z0-9 _/-]{0,32}?)\s*=\s*([^.;]+)",
        ),
        "fixed:value",
    ),
]


def _normalize_subject(raw: str) -> str:
    cleaned = re.sub(r"^(?:the|an?)\s+", "", raw.strip(), flags=re.IGNORECASE)
    cleaned = re.sub(r"[\s]+", " ", cleaned).strip(" .,:;\"'()[]{}")
    return cleaned.lower()


def _normalize_predicate(raw: str) -> str:
    cleaned = raw.strip().lower()
    cleaned = re.sub(r"^(?:a|an|the)\s+", "", cleaned)
    cleaned = re.sub(r"[^a-z0-9]+", "_", cleaned).strip("_")
    # Singularize common verb forms for consistent matching
    verb_map = {
        "require": "requires",
        "produce": "produces",
        "output": "outputs",
        "cost": "costs",
        "contain": "contains",
        "use": "uses",
    }
    return verb_map.get(cleaned, cleaned)


def _normalize_value(raw: str) -> str:
    cleaned = raw.strip().strip(" .,:;\"'")
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned.lower()


def _clean_value_surface(raw: str) -> str:
    val = _SUPERSEDED_CLAUSE_RE.sub("", raw).strip()
    val = val.strip(" .,:;\"'")
    return re.sub(r"\s+", " ", val)


def _clean_subject_surface(raw: str) -> str:
    subj = re.sub(r"^(?:the|an?)\s+", "", raw.strip(), flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", subj).strip(" .,:;\"'()[]{}")


def _extract_title_subject(title: str) -> str:
    cleaned = _LEAD_PREFIX_RE.sub("", title.strip())
    cleaned = re.sub(r"\s*[:\-\u2013\u2014|].*$", "", cleaned).strip()
    cleaned = _clean_subject_surface(cleaned)
    return cleaned or "Document"


def extract_claims(doc: Document) -> list[ClaimTriple]:
    """Extract structured factual ``ClaimTriple`` assertions strictly from ``doc.title`` and ``doc.text``.

    Never inspects ``doc.kind`` or ``doc.metadata``.
    """
    claims: list[ClaimTriple] = []
    seen_keys: set[tuple[str, str, str, int]] = set()

    doc_is_auth = bool(_AUTHORITATIVE_RE.search(doc.title))
    current_subject = _extract_title_subject(doc.title)
    text_has_auth_header = bool(_AUTHORITATIVE_RE.search(doc.text[:160]))

    raw_segments = _SENTENCE_SPLIT_RE.split(doc.text.strip()) if doc.text.strip() else []
    for raw_seg in raw_segments:
        seg = raw_seg.strip()
        if not seg:
            continue

        # Update active section subject on Markdown headings
        heading_match = _MD_HEADING_RE.match(seg)
        if heading_match:
            current_subject = _extract_title_subject(heading_match.group(1))
            continue

        seg_is_auth = doc_is_auth or text_has_auth_header or bool(_AUTHORITATIVE_RE.search(seg))

        # Separate any trailing negated/superseded parenthetical or clause
        main_clause = _SUPERSEDED_CLAUSE_RE.sub("", seg).strip()
        main_clause = _LEAD_PREFIX_RE.sub("", main_clause).strip()
        if not main_clause:
            continue

        is_negated = bool(_NEGATION_RE.search(main_clause))
        polarity = -1.0 if is_negated else 1.0
        is_authoritative = seg_is_auth and polarity > 0.0
        confidence = 1.5 if is_authoritative else 1.0

        # Check Markdown bullet key-value first: "- **Metric:** value"
        bullet_match = _MD_BULLET_KV_RE.match(main_clause)
        if bullet_match:
            pred_raw = bullet_match.group(1).strip()
            val_raw = _clean_value_surface(bullet_match.group(2))
            if pred_raw and val_raw:
                subj_surface = current_subject
                pred_norm = _normalize_predicate(pred_raw)
                key = (
                    _normalize_subject(subj_surface),
                    pred_norm,
                    _normalize_value(val_raw),
                    1 if polarity > 0 else -1,
                )
                if key[0] and key[1] and key[2] and key not in seen_keys:
                    seen_keys.add(key)
                    claims.append(
                        ClaimTriple(
                            subject=subj_surface,
                            predicate=pred_norm,
                            value=val_raw,
                            polarity=polarity,
                            doc_id=doc.doc_id,
                            span=seg[:240],
                            confidence=confidence,
                            is_authoritative=is_authoritative,
                        )
                    )
            continue

        # Try structured declarative patterns (stop on first high-specificity match per clause)
        for pattern, mode in _STRUCTURED_PATTERNS:
            match = pattern.match(main_clause)
            if not match:
                continue

            if mode == "pred_of_subj":
                pred_raw = match.group(1)
                subj_raw = match.group(2)
                val_raw = match.group(3)
            elif mode in {"subj_pred_val", "verb_pred"}:
                subj_raw = match.group(1)
                pred_raw = match.group(2)
                val_raw = match.group(3)
            elif mode.startswith("fixed:"):
                subj_raw = match.group(1)
                pred_raw = mode.split(":", 1)[1]
                val_raw = match.group(2)
            else:
                continue

            subj_surface = _clean_subject_surface(subj_raw)
            pred_norm = _normalize_predicate(pred_raw)
            val_surface = _clean_value_surface(val_raw)

            # Reject degenerate / noisy matches
            if not subj_surface or not pred_norm or not val_surface:
                continue
            if len(subj_surface.split()) > 8 or len(pred_norm) > 40 or len(val_surface) > 120:
                continue
            if _normalize_subject(subj_surface) in _STOP_WORDS:
                continue

            key = (
                _normalize_subject(subj_surface),
                pred_norm,
                _normalize_value(val_surface),
                1 if polarity > 0 else -1,
            )
            if key not in seen_keys:
                seen_keys.add(key)
                claims.append(
                    ClaimTriple(
                        subject=subj_surface,
                        predicate=pred_norm,
                        value=val_surface,
                        polarity=polarity,
                        doc_id=doc.doc_id,
                        span=seg[:240],
                        confidence=confidence,
                        is_authoritative=is_authoritative,
                    )
                )
            break

    return claims


def _parse_numeric_value(val_norm: str) -> tuple[float, str] | None:
    match = _NUMERIC_UNIT_RE.match(val_norm)
    if not match:
        return None
    try:
        num = float(match.group(1).replace(",", ""))
    except ValueError:
        return None
    unit = match.group(2).strip().lower()
    return num, unit


def _hash_unit_vector(val_norm: str, dim: int = 8) -> np.ndarray:
    digest = hashlib.sha256(val_norm.encode("utf-8")).digest()
    raw = np.array([b - 127.5 for b in digest[:dim]], dtype=np.float64)
    norm = float(np.linalg.norm(raw))
    if norm <= 1e-12:
        out = np.zeros(dim, dtype=np.float64)
        out[0] = 1.0
        return out
    return raw / norm


def _fiber_vectors_for_group(group: list[ClaimTriple]) -> list[np.ndarray]:
    """Map claims sharing ``(subject_norm, predicate_norm)`` into a common cellular-sheaf fiber."""
    val_norms = [_normalize_value(c.value) for c in group]
    parsed = [_parse_numeric_value(v) for v in val_norms]

    # Use a 1D normalized numeric fiber when all values parse numerically with the same unit
    if all(p is not None for p in parsed):
        units = {p[1] for p in parsed if p is not None}
        if len(units) == 1:
            nums = [p[0] for p in parsed if p is not None]
            scale = max(max(abs(x) for x in nums), 1e-6)
            return [
                np.array([(nums[i] / scale) * (1.0 if group[i].polarity >= 0 else -1.0)], dtype=np.float64)
                for i in range(len(group))
            ]

    # Otherwise use hash-projected unit vectors with exact-value identity
    return [
        _hash_unit_vector(val_norms[i]) * (1.0 if group[i].polarity >= 0 else -1.0)
        for i in range(len(group))
    ]


def _group_coboundary_energy(group: list[ClaimTriple]) -> float:
    """Compute sum of squared coboundary edge mismatches across a claim group."""
    if len(group) <= 1:
        return 0.0

    fibers = _fiber_vectors_for_group(group)
    val_norms = [_normalize_value(c.value) for c in group]
    energy = 0.0
    n = len(group)
    for i in range(n):
        for j in range(i + 1, n):
            same_val = val_norms[i] == val_norms[j]
            same_pol = (group[i].polarity >= 0) == (group[j].polarity >= 0)
            if same_val and same_pol:
                continue
            diff = fibers[i] - fibers[j]
            sq = float(np.dot(diff, diff))
            # Guarantee strictly positive coboundary mismatch for distinct canonical claims
            if sq <= 1e-9:
                sq = 1.0
            energy += sq
    return float(energy)


class SheafConsistencyAuditor:
    """Cellular-sheaf H^1 consistency auditor over structured document claims."""

    def _group_claims(self, claims: list[ClaimTriple]) -> dict[tuple[str, str], list[ClaimTriple]]:
        grouped: dict[tuple[str, str], list[ClaimTriple]] = defaultdict(list)
        for claim in claims:
            key = (_normalize_subject(claim.subject), _normalize_predicate(claim.predicate))
            if key[0] and key[1]:
                grouped[key].append(claim)
        return grouped

    def _non_superseded(self, group: list[ClaimTriple]) -> list[ClaimTriple]:
        auth_affirmative = [c for c in group if c.is_authoritative and c.polarity > 0.0]
        if auth_affirmative:
            return auth_affirmative
        return group

    def coboundary_energy(self, claims: list[ClaimTriple]) -> float:
        """Sum of squared coboundary edge mismatches across non-superseded claims sharing ``(subject, predicate)``."""
        grouped = self._group_claims(claims)
        total_energy = 0.0
        for group in grouped.values():
            active = self._non_superseded(group)
            total_energy += _group_coboundary_energy(active)
        return float(total_energy)

    def analyze(self, claims: list[ClaimTriple]) -> list[ContradictionWitness]:
        """Return all algebraically detected ``H^1`` contradiction witnesses across documents."""
        grouped = self._group_claims(claims)
        witnesses: list[ContradictionWitness] = []

        for (subj_norm, pred_norm), group in sorted(grouped.items()):
            if len(group) <= 1:
                continue

            # Check if there is any genuine value or polarity disagreement across claims
            full_energy = _group_coboundary_energy(group)
            if full_energy <= 1e-12:
                continue

            # Preserve distinct doc_ids and values in deterministic order
            doc_ids: list[str] = []
            seen_docs: set[str] = set()
            values: list[str] = []
            seen_vals: set[str] = set()
            for c in group:
                if c.doc_id not in seen_docs:
                    seen_docs.add(c.doc_id)
                    doc_ids.append(c.doc_id)
                val_label = c.value if c.polarity >= 0 else f"NOT {c.value}"
                val_key = val_label.lower()
                if val_key not in seen_vals:
                    seen_vals.add(val_key)
                    values.append(val_label)

            auth_claims = [c for c in group if c.is_authoritative and c.polarity > 0.0]
            resolved = False
            resolution_doc_id: str | None = None
            if auth_claims and _group_coboundary_energy(auth_claims) <= 1e-12:
                resolved = True
                best_auth = max(auth_claims, key=lambda c: (c.confidence, c.doc_id))
                resolution_doc_id = best_auth.doc_id

            # Use a clean display entity name from the highest-confidence claim
            best_surface = max(group, key=lambda c: (c.is_authoritative, c.confidence)).subject
            witnesses.append(
                ContradictionWitness(
                    entity=best_surface or subj_norm,
                    predicate=pred_norm,
                    doc_ids=tuple(doc_ids),
                    values=tuple(values),
                    coboundary_energy=float(full_energy),
                    resolved=resolved,
                    resolution_doc_id=resolution_doc_id,
                )
            )

        return witnesses

    def resolve_claims(self, claims: list[ClaimTriple]) -> dict[tuple[str, str], ClaimTriple]:
        """Return the winning affirmative claim per ``(subject_norm, predicate_norm)``."""
        grouped = self._group_claims(claims)
        resolved_map: dict[tuple[str, str], ClaimTriple] = {}

        for key, group in grouped.items():
            affirmative = [c for c in group if c.polarity > 0.0]
            if not affirmative:
                continue

            auth = [c for c in affirmative if c.is_authoritative]
            pool = auth if auth else affirmative

            support_by_val: dict[str, float] = defaultdict(float)
            best_by_val: dict[str, ClaimTriple] = {}
            for c in pool:
                v_norm = _normalize_value(c.value)
                support_by_val[v_norm] += float(c.confidence)
                prev = best_by_val.get(v_norm)
                if prev is None or (c.confidence, c.doc_id) > (prev.confidence, prev.doc_id):
                    best_by_val[v_norm] = c

            winning_val = max(
                support_by_val.keys(),
                key=lambda v: (support_by_val[v], best_by_val[v].confidence, best_by_val[v].doc_id),
            )
            resolved_map[key] = best_by_val[winning_val]

        return resolved_map


def _preview_tokens(doc: Document, max_words: int = 20) -> set[str]:
    """Lightweight title + short preview token set (never parsing full document claims)."""
    preview_words = doc.text.split()[:max_words]
    raw = f"{doc.title} {' '.join(preview_words)}".lower()
    tokens = re.findall(r"[a-z0-9_]{3,}", raw)
    return {tok for tok in tokens if tok not in _STOP_WORDS}


class ActiveCorpusExplorer:
    """Budgeted active corpus explorer using PGIS cost-normalized curiosity ``C(d)``."""

    def __init__(self, docs: list[Document], seed: int = 42) -> None:
        self._docs: list[Document] = list(docs)
        self._seed = int(seed)
        self._index = HybridFisherRaoIndex(self._docs, seed=self._seed)
        self._auditor = SheafConsistencyAuditor()

        # Precompute strictly lightweight metadata (title/preview tokens, embedding, text-only noise, length)
        self._embeddings: list[np.ndarray] = [self._index.doc_embedding(d.doc_id) for d in self._docs]
        self._variances: list[np.ndarray] = [self._index.doc_variance(d.doc_id) for d in self._docs]
        self._noises: list[float] = [self._index.doc_noise(d.doc_id) for d in self._docs]
        self._preview_sets: list[set[str]] = [_preview_tokens(d) for d in self._docs]
        self._title_is_audit: list[bool] = [bool(_AUDIT_TITLE_RE.search(d.title)) for d in self._docs]

    def _score_candidate(
        self,
        idx: int,
        read_indices: list[int],
        entity_claim_counts: dict[str, int],
        bridge_terms: set[str],
        lp_history: list[tuple[np.ndarray, float]],
        unresolved_witnesses: list[ContradictionWitness],
    ) -> tuple[float, dict[str, float]]:
        doc = self._docs[idx]
        emb = self._embeddings[idx]
        var = self._variances[idx]
        noise = self._noises[idx]
        cleanliness = max(0.05, 1.0 - noise)
        preview = self._preview_sets[idx]

        # I(d): Fisher-Rao / cosine novelty relative to already-read docs, discounted by text noise
        if not read_indices:
            raw_novelty = 1.0
        else:
            min_fr_sq = min(
                diagonal_gaussian_fisher_rao_sq(emb, var, self._embeddings[r], self._variances[r])
                for r in read_indices
            )
            max_cos = max(float(np.dot(emb, self._embeddings[r])) for r in read_indices)
            fr_nov = 1.0 - math.exp(-min_fr_sq / 2.0)
            cos_nov = max(0.0, 1.0 - max(0.0, max_cos))
            raw_novelty = 0.55 * fr_nov + 0.45 * cos_nov
        info_gain = raw_novelty * (cleanliness**2)

        # G(d): Expected entity bridge coverage with under-explored or unresolved entities
        if not bridge_terms:
            cap_gain = 0.35 * cleanliness if preview else 0.0
        else:
            overlap = preview & bridge_terms
            if overlap:
                # Prioritize bridging entities that have few claims so far
                rarity_boost = sum(1.0 / (1.0 + entity_claim_counts.get(tok, 0)) for tok in overlap)
                cap_gain = min(1.0, rarity_boost / 2.0) * cleanliness
            else:
                cap_gain = 0.0

        # P(d): Smoothed learning progress (EMA of recent claim-discovery yield in embedding cluster)
        if not lp_history:
            progress = 0.5 * cleanliness
        else:
            weighted_sum = 0.0
            weight_total = 0.0
            decay = 0.80
            n_hist = len(lp_history)
            for step_i, (r_emb, yield_val) in enumerate(lp_history):
                sim = max(0.0, float(np.dot(emb, r_emb)))
                recency = decay ** (n_hist - 1 - step_i)
                w = (0.15 + sim) * recency
                weighted_sum += w * yield_val
                weight_total += w
            raw_prog = weighted_sum / weight_total if weight_total > 1e-12 else 0.5
            progress = min(1.0, raw_prog) * cleanliness

        # F(d): Falsification / contradiction priority for unresolved H^1 witnesses
        falsification = 0.0
        if unresolved_witnesses:
            best_f = 0.0
            for witness in unresolved_witnesses:
                ent_tokens = {
                    tok
                    for tok in re.findall(r"[a-z0-9_]{3,}", witness.entity.lower())
                    if tok not in _STOP_WORDS
                }
                pred_tokens = {
                    tok
                    for tok in re.findall(r"[a-z0-9_]{3,}", witness.predicate.lower())
                    if tok not in _STOP_WORDS
                }
                ent_hit = bool(preview & ent_tokens)
                pred_hit = bool(preview & pred_tokens)

                # Embedding similarity to witness documents
                witness_sim = 0.0
                for w_doc_id in witness.doc_ids:
                    if w_doc_id in self._index._id_to_idx:
                        w_idx = self._index._id_to_idx[w_doc_id]
                        witness_sim = max(witness_sim, max(0.0, float(np.dot(emb, self._embeddings[w_idx]))))

                cand_f = 0.0
                if ent_hit:
                    cand_f += 0.70
                if pred_hit:
                    cand_f += 0.25
                cand_f += 0.45 * witness_sim
                if self._title_is_audit[idx] and (ent_hit or witness_sim > 0.25):
                    cand_f += 0.85
                best_f = max(best_f, min(1.5, cand_f))
            falsification = best_f * cleanliness

        score = cost_normalized_curiosity(
            info_gain=info_gain,
            capability_gain=cap_gain,
            progress=progress,
            falsification=falsification,
            cost=float(max(1, doc.tokens)) / 100.0,
            alpha=1.0,
            beta=0.6,
            gamma=0.5,
            delta=1.8,
            epsilon=1.0,
        )
        return score, {
            "I": float(info_gain),
            "G": float(cap_gain),
            "P": float(progress),
            "F": float(falsification),
            "noise": float(noise),
            "score": float(score),
        }

    def explore(self, token_budget: int = 2000, strategy: str = "c_q_active") -> dict[str, Any]:
        """Explore the corpus under a fixed token budget using the specified strategy."""
        valid_strategies = {"c_q_active", "sequential", "random", "longest_first"}
        if strategy not in valid_strategies:
            raise ValueError(f"Unsupported strategy {strategy!r}; choose from {sorted(valid_strategies)}.")

        rng = np.random.default_rng(self._seed)
        unread: set[int] = set(range(len(self._docs)))
        read_indices: list[int] = []
        tokens_spent = 0

        collected_claims: list[ClaimTriple] = []
        unique_claim_keys: set[tuple[str, str, str, int]] = set()
        entity_claim_counts: dict[str, int] = defaultdict(int)
        bridge_terms: set[str] = set()
        lp_history: list[tuple[np.ndarray, float]] = []
        witnesses: list[ContradictionWitness] = []
        trace: list[dict[str, Any]] = []

        while unread:
            remaining = token_budget - tokens_spent
            affordable = sorted(i for i in unread if self._docs[i].tokens <= remaining)
            if not affordable:
                break

            chosen_meta: dict[str, float] = {}
            if strategy == "sequential":
                chosen_idx = affordable[0]
            elif strategy == "random":
                chosen_idx = int(affordable[int(rng.integers(0, len(affordable)))])
            elif strategy == "longest_first":
                chosen_idx = max(affordable, key=lambda i: (self._docs[i].tokens, -i))
            else:
                unresolved = [w for w in witnesses if not w.resolved]
                best_idx = affordable[0]
                best_score = -1e18
                for cand in affordable:
                    score, meta = self._score_candidate(
                        cand,
                        read_indices,
                        entity_claim_counts,
                        bridge_terms,
                        lp_history,
                        unresolved,
                    )
                    if score > best_score:
                        best_score = score
                        best_idx = cand
                        chosen_meta = meta
                chosen_idx = best_idx

            unread.remove(chosen_idx)
            read_indices.append(chosen_idx)
            doc = self._docs[chosen_idx]
            tokens_spent += doc.tokens

            # Read document and extract claims
            doc_claims = extract_claims(doc)
            prev_unique = len(unique_claim_keys)
            for c in doc_claims:
                collected_claims.append(c)
                s_norm = _normalize_subject(c.subject)
                p_norm = _normalize_predicate(c.predicate)
                v_norm = _normalize_value(c.value)
                unique_claim_keys.add((s_norm, p_norm, v_norm, 1 if c.polarity >= 0 else -1))
                for tok in re.findall(r"[a-z0-9_]{3,}", s_norm):
                    if tok not in _STOP_WORDS:
                        entity_claim_counts[tok] += 1
                        bridge_terms.add(tok)
                for tok in re.findall(r"[a-z0-9_]{3,}", v_norm):
                    if tok not in _STOP_WORDS:
                        bridge_terms.add(tok)

            new_unique_claims = len(unique_claim_keys) - prev_unique
            yield_rate = min(1.0, float(new_unique_claims) / max(1.0, float(doc.tokens) / 60.0))
            lp_history.append((self._embeddings[chosen_idx], yield_rate))

            witnesses = self._auditor.analyze(collected_claims)
            energy = self._auditor.coboundary_energy(collected_claims)

            trace.append(
                {
                    "step": len(read_indices),
                    "doc_id": doc.doc_id,
                    "tokens": doc.tokens,
                    "tokens_spent": tokens_spent,
                    "new_claims": new_unique_claims,
                    "total_unique_claims": len(unique_claim_keys),
                    "contradictions_found": len(witnesses),
                    "contradictions_resolved": sum(1 for w in witnesses if w.resolved),
                    "coboundary_energy": energy,
                    **chosen_meta,
                }
            )

        unique_entities = {_normalize_subject(c.subject) for c in collected_claims if _normalize_subject(c.subject)}
        final_energy = self._auditor.coboundary_energy(collected_claims)

        # Post-hoc evaluation metric only (never used during selection!)
        if read_indices:
            noise_reads = sum(
                1 for i in read_indices if self._docs[i].kind in {"boilerplate", "lexical_decoy"}
            )
            noise_ratio = float(noise_reads / len(read_indices))
        else:
            noise_ratio = 0.0

        return {
            "strategy": strategy,
            "docs_read": len(read_indices),
            "doc_ids_read": [self._docs[i].doc_id for i in read_indices],
            "tokens_spent": tokens_spent,
            "unique_claims": len(unique_claim_keys),
            "unique_entities": len(unique_entities),
            "contradictions_found": len(witnesses),
            "contradictions_resolved": sum(1 for w in witnesses if w.resolved),
            "coboundary_energy": float(final_energy),
            "noise_docs_read_ratio": noise_ratio,
            "trace": trace,
        }


def _chunk_text_words(text: str, chunk_words: int) -> list[str]:
    """Split long text cleanly into chunks of at most ``chunk_words`` words."""
    stripped = text.strip()
    if not stripped:
        return []
    words = stripped.split()
    if len(words) <= chunk_words:
        return [stripped]

    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", stripped) if p.strip()]
    chunks: list[str] = []
    buf: list[str] = []
    buf_words = 0

    for para in paragraphs:
        p_words = para.split()
        if len(p_words) > chunk_words:
            if buf:
                chunks.append("\n\n".join(buf))
                buf = []
                buf_words = 0
            for start in range(0, len(p_words), chunk_words):
                chunks.append(" ".join(p_words[start : start + chunk_words]))
        elif buf_words + len(p_words) > chunk_words:
            chunks.append("\n\n".join(buf))
            buf = [para]
            buf_words = len(p_words)
        else:
            buf.append(para)
            buf_words += len(p_words)

    if buf:
        chunks.append("\n\n".join(buf))
    return chunks


def _doc_from_record(rec: dict[str, Any], fallback_id: str, chunk_words: int) -> list[Document]:
    title = str(rec.get("title") or fallback_id)
    text = str(rec.get("text") or rec.get("content") or rec.get("body") or "")
    base_id = str(rec.get("doc_id") or rec.get("id") or fallback_id)
    raw_kind = str(rec.get("kind", "background"))
    valid_kinds = {"evidence", "boilerplate", "lexical_decoy", "contradiction", "resolution", "background"}
    kind = raw_kind if raw_kind in valid_kinds else "background"
    metadata = dict(rec.get("metadata", {})) if isinstance(rec.get("metadata"), dict) else {}

    chunks = _chunk_text_words(text, chunk_words)
    if not chunks:
        return []
    out: list[Document] = []
    for idx, chunk in enumerate(chunks):
        cid = base_id if len(chunks) == 1 else f"{base_id}#c{idx}"
        tokens = int(rec["tokens"]) if (len(chunks) == 1 and "tokens" in rec) else max(1, len(chunk.split()))
        out.append(
            Document(
                doc_id=cid,
                title=title,
                text=chunk,
                tokens=tokens,
                kind=kind,  # type: ignore[arg-type]
                metadata=metadata,
            )
        )
    return out


def load_documents_from_paths(
    paths: list[str | pathlib.Path],
    chunk_words: int = 180,
) -> list[Document]:
    """Load and chunk documents from ``.md``, ``.txt``, ``.json``, ``.jsonl``, ``.py``, and ``.pdf`` paths."""
    supported = {".md", ".txt", ".json", ".jsonl", ".py", ".pdf"}
    file_paths: list[pathlib.Path] = []
    for raw_path in paths:
        p = pathlib.Path(raw_path)
        if not p.exists():
            raise FileNotFoundError(f"Path does not exist: {p}")
        if p.is_dir():
            for child in sorted(p.rglob("*")):
                if child.is_file() and child.suffix.lower() in supported:
                    file_paths.append(child)
        elif p.is_file():
            file_paths.append(p)

    docs: list[Document] = []
    max_words = max(20, int(chunk_words))

    for fp in file_paths:
        suffix = fp.suffix.lower()
        stem = fp.stem

        if suffix == ".json":
            payload = json.loads(fp.read_text(encoding="utf-8", errors="replace"))
            if isinstance(payload, list):
                for idx, item in enumerate(payload):
                    if isinstance(item, dict):
                        docs.extend(_doc_from_record(item, f"{stem}_{idx}", max_words))
            elif isinstance(payload, dict):
                docs.extend(_doc_from_record(payload, stem, max_words))
            continue

        if suffix == ".jsonl":
            for idx, line in enumerate(fp.read_text(encoding="utf-8", errors="replace").splitlines()):
                line_s = line.strip()
                if not line_s:
                    continue
                item = json.loads(line_s)
                if isinstance(item, dict):
                    docs.extend(_doc_from_record(item, f"{stem}_{idx}", max_words))
            continue

        if suffix == ".pdf":
            try:
                from pypdf import PdfReader  # type: ignore[import-not-found]
            except ImportError:
                continue
            reader = PdfReader(str(fp))
            page_texts = [page.extract_text() or "" for page in reader.pages]
            raw_text = "\n\n".join(t.strip() for t in page_texts if t.strip())
            title = stem.replace("_", " ").strip()
        else:
            raw_text = fp.read_text(encoding="utf-8", errors="replace")
            title = stem.replace("_", " ").strip()
            if suffix == ".md":
                for line in raw_text.splitlines():
                    m = _MD_HEADING_RE.match(line.strip())
                    if m:
                        title = m.group(1).strip()
                        break

        chunks = _chunk_text_words(raw_text, max_words)
        for idx, chunk in enumerate(chunks):
            doc_id = f"{fp.name}#c{idx}" if len(chunks) > 1 else fp.name
            docs.append(
                Document(
                    doc_id=doc_id,
                    title=title,
                    text=chunk,
                    tokens=max(1, len(chunk.split())),
                    kind="background",
                    metadata={"source_path": str(fp), "chunk_index": idx},
                )
            )

    return docs
