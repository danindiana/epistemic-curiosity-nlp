"""Claim extraction, cellular-sheaf H^1 consistency auditing, active corpus exploration, and document loading."""

from __future__ import annotations

import datetime
import hashlib
import json
import math
import pathlib
import re
import warnings
from collections import defaultdict
from dataclasses import asdict
from typing import Any

import numpy as np

from epistemic_curiosity_nlp.retrieval import HybridFisherRaoIndex, document_noise_score
from epistemic_curiosity_nlp.types import ClaimTriple, ContradictionWitness, Document
from epistemic_curiosity_nlp.uncertainty import (
    cost_normalized_curiosity,
    diagonal_gaussian_fisher_rao_sq,
)

# Explicit errata/retractions only (never matches ordinary resolution prose).
_AUTHORITATIVE_RE = re.compile(
    r"\b(?:erratum|retraction|retracted)\b",
    re.IGNORECASE,
)
# General epistemic-modality hedging / unverified-status detector (Round-2 Q1).
# Identifies preliminary, provisional, unverified, draft, or echoed figures so
# a later-dated archival echo does not override a calibrated measurement.
_PROVISIONAL_RE = re.compile(
    r"\b(?:preliminary|provisional|unverified|uncalibrated|tentative|draft|unconfirmed|"
    r"echo(?:es|ed|ing)?|repeat(?:s|ed|ing)?\s+(?:an?\s+)?(?:earlier|older|initial|legacy)|"
    r"exploratory|first-pass|legacy|retired|historical\s+staging)\b",
    re.IGNORECASE,
)
# General scientific reconciliation / supersession discourse detector (Round-2 Q1).
# Broad linguistic cues covering both recalibration and adjudication language without
# relying on a generator-matched fixed day margin.
_SUPERSESSION_RE = re.compile(
    r"\b(?:supersed(?:e[sd]?|ing)|reconcil(?:e[sd]?|ing|iation)|recalibrat(?:e[sd]?|ing|ion)|"
    r"adjudicat(?:e[sd]?|ing|ion)|settl(?:e[sd]?|ing)\s+(?:prior|earlier|the\s+prior)|"
    r"replac(?:e[sd]?|ing)\s+(?:earlier|prior|previous)|"
    r"correct(?:e[sd]?|ing|ion)\s+(?:earlier|prior|timing)|"
    r"re-measurement|definitive|final\s+acceptance|cross-site\s+verification|"
    r"multi-site\s+replication|erratum|retraction)\b",
    re.IGNORECASE,
)
_MONTH_MAP: dict[str, int] = {
    "jan": 1,
    "january": 1,
    "feb": 2,
    "february": 2,
    "mar": 3,
    "march": 3,
    "apr": 4,
    "april": 4,
    "may": 5,
    "jun": 6,
    "june": 6,
    "jul": 7,
    "july": 7,
    "aug": 8,
    "august": 8,
    "sep": 9,
    "sept": 9,
    "september": 9,
    "oct": 10,
    "october": 10,
    "nov": 11,
    "november": 11,
    "dec": 12,
    "december": 12,
}
_ISO_DATE_RE = re.compile(r"\b(\d{4})[-/](\d{1,2})[-/](\d{1,2})\b")
_MDY_DATE_RE = re.compile(
    r"\b(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
    r"\.?\s+(\d{1,2}),?\s+(\d{4})\b",
    re.IGNORECASE,
)
_DMY_DATE_RE = re.compile(
    r"\b(\d{1,2})\s+"
    r"(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
    r"\.?,?\s+(\d{4})\b",
    re.IGNORECASE,
)
_MY_DATE_RE = re.compile(
    r"\b(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
    r"\.?,?\s+(\d{4})\b",
    re.IGNORECASE,
)
_QUARTER_DATE_RE = re.compile(r"\bQ([1-4])\s+(\d{4})\b|\b(\d{4})\s+Q([1-4])\b", re.IGNORECASE)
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
    r"^(?:(?:official\s+erratum|erratum(?:\s+notice)?|retraction(?:\s+notice)?|"
    r"correction|note|update)\s*[:\-]\s*|"
    r"according\s+to\s+[^,]{2,60},\s*)",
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

# Canonical SI unit conversion table: (raw_unit_key -> (canonical_unit, multiplier))
# Case-sensitive overrides (e.g., MW vs mW) are checked before lowercasing.
_UNIT_CONVERSIONS_CASE: dict[str, tuple[str, float]] = {
    "MW": ("w", 1_000_000.0),
    "mW": ("w", 0.001),
    "kW": ("w", 1_000.0),
    "W": ("w", 1.0),
}
_UNIT_CONVERSIONS_LOWER: dict[str, tuple[str, float]] = {
    "%": ("%", 1.0),
    "percent": ("%", 1.0),
    "pct": ("%", 1.0),
    "us": ("ms", 0.001),
    "ms": ("ms", 1.0),
    "msec": ("ms", 1.0),
    "millisecond": ("ms", 1.0),
    "milliseconds": ("ms", 1.0),
    "s": ("ms", 1_000.0),
    "sec": ("ms", 1_000.0),
    "secs": ("ms", 1_000.0),
    "second": ("ms", 1_000.0),
    "seconds": ("ms", 1_000.0),
    "hz": ("hz", 1.0),
    "khz": ("hz", 1_000.0),
    "mhz": ("hz", 1_000_000.0),
    "ghz": ("hz", 1_000_000_000.0),
    "mm": ("m", 0.001),
    "cm": ("m", 0.01),
    "m": ("m", 1.0),
    "km": ("m", 1_000.0),
    "mg": ("g", 0.001),
    "g": ("g", 1.0),
    "kg": ("g", 1_000.0),
    "kw": ("w", 1_000.0),
    "w": ("w", 1.0),
}

# Ordered structured claim extraction patterns: (regex, builder)
_STRUCTURED_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    # "The <pred> [figure|reading|value|measurement] for <Entity> came in at / stood at / reached / is / was <Value>"
    (
        re.compile(
            rf"^(?:The\s+)?{_PRED_PAT}\s+(?:figure|reading|value|measurement|metric)\s+(?:for|of)\s+"
            rf"{_ENTITY_PAT}\s+(?:came\s+in\s+at|stood\s+at|reached|averaged|is|was|equals)\s+([^.;]+)",
            re.IGNORECASE,
        ),
        "pred_of_subj",
    ),
    # "Observed/Measured/Recorded <pred> for <Entity> stood at / reached / came in at / is / was <Value>"
    (
        re.compile(
            rf"^(?:Observed|Measured|Recorded|Reported|Final)\s+{_PRED_PAT}\s+(?:for|of)\s+"
            rf"{_ENTITY_PAT}\s+(?:stood\s+at|reached|came\s+in\s+at|averaged|is|was|equals)\s+([^.;]+)",
            re.IGNORECASE,
        ),
        "pred_of_subj",
    ),
    # "For <Entity>, [observed/measured] <pred> reached / stood at / came in at / was / is <Value>"
    (
        re.compile(
            rf"^For\s+{_ENTITY_PAT},\s+(?:(?:observed|measured|recorded|reported|final)\s+)?"
            rf"{_PRED_PAT}\s+(?:reached|stood\s+at|came\s+in\s+at|averaged|is|was|equals)\s+([^.;]+)",
        ),
        "subj_pred_val",
    ),
    # "Benchmarks/Measurements/Trials placed <Entity> at <Value> for <pred>"
    (
        re.compile(
            rf"^(?:Benchmarks|Measurements|Trials|Tests|Profiling|Diagnostics)\s+placed\s+"
            rf"{_ENTITY_PAT}\s+at\s+([^.;]+?)\s+for\s+{_PRED_PAT}\s*$",
        ),
        "subj_val_pred",
    ),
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
    # Passive/reversed architectural link clauses (general English forms, Q3):
    # "<Bridge> serves as / acts as / forms the backbone/core/foundation for/of <Root>"
    (
        re.compile(
            rf"^{_ENTITY_PAT}\s+(?:serves?\s+as|acts?\s+as|forms?)\s+(?:the\s+)?"
            rf"(?:backbone|core|foundation|substrate|engine|subsystem)\s+(?:for|of)\s+{_ENTITY_PAT}\s*$",
        ),
        "rev_link:uses",
    ),
    # "Inside/Underneath/Beneath/Within <Root>, <Bridge> provides/supplies the [underlying/core] subsystem/layer"
    (
        re.compile(
            rf"^(?:Inside|Underneath|Beneath|Within)\s+{_ENTITY_PAT},\s+{_ENTITY_PAT}\s+"
            rf"(?:provides?|supplies?|forms?|handles?)\s+(?:the\s+)?(?:underlying\s+|core\s+|primary\s+)?"
            rf"(?:subsystem|layer|platform|component|engine|fabric)\s*$",
        ),
        "fixed:uses",
    ),
    # "<Root> is/was powered/backed/supported/driven by <Bridge>"
    (
        re.compile(
            rf"^{_ENTITY_PAT}\s+(?:is|was|are|were)\s+(?:not\s+)?(?:powered|backed|supported|driven)\s+by\s+([^.;]+)",
        ),
        "fixed:uses",
    ),
    # "<Root> delegates [core/primary/runtime] execution/workloads/scheduling to <Bridge>"
    (
        re.compile(
            rf"^{_ENTITY_PAT}\s+delegates?\s+(?:(?:core|primary|runtime)\s+)?"
            rf"(?:execution|workloads|scheduling|compute|processing)\s+to\s+([^.;]+)",
        ),
        "fixed:uses",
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
    verb_map = {
        "require": "requires",
        "produce": "produces",
        "output": "outputs",
        "cost": "costs",
        "contain": "contains",
        "use": "uses",
    }
    return verb_map.get(cleaned, cleaned)


def _format_canonical_float(val: float) -> str:
    if abs(val - round(val)) <= 1e-9:
        return str(round(val))
    return f"{val:.8g}"


def _parse_numeric_value(raw_val: str) -> tuple[float, str] | None:
    """Parse a numeric value + unit and canonicalize standard SI/percentage units."""
    stripped = raw_val.strip().strip(" .,:;\"'")
    match = _NUMERIC_UNIT_RE.match(stripped)
    if not match:
        return None
    try:
        num = float(match.group(1).replace(",", ""))
    except ValueError:
        return None
    unit_raw = match.group(2).strip()
    if unit_raw in _UNIT_CONVERSIONS_CASE:
        canon_unit, mult = _UNIT_CONVERSIONS_CASE[unit_raw]
        return num * mult, canon_unit
    unit_low = unit_raw.lower()
    if unit_low in _UNIT_CONVERSIONS_LOWER:
        canon_unit, mult = _UNIT_CONVERSIONS_LOWER[unit_low]
        return num * mult, canon_unit
    return num, unit_low


def _normalize_value(raw: str) -> str:
    """Canonicalize claim values including spacing and SI/percentage units."""
    cleaned = raw.strip().strip(" .,:;\"'")
    cleaned = re.sub(r"\s+", " ", cleaned)
    parsed = _parse_numeric_value(cleaned)
    if parsed is not None:
        num, unit = parsed
        num_str = _format_canonical_float(num)
        if not unit:
            return num_str
        if unit == "%":
            return f"{num_str}%"
        return f"{num_str} {unit}"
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


def _extract_doc_date_detailed(text: str) -> tuple[str | None, int | None, int]:
    """Extract the latest valid publication date (exact day, coarse month, or coarse quarter).

    Returns ``(iso_date, ordinal, granularity)`` where granularity is:
      0 = exact day, 1 = month-year ("June 2025"), 2 = quarter-year ("Q2 2025"), 3 = none.
    """
    exact_dates: list[datetime.date] = []
    for m in _ISO_DATE_RE.finditer(text):
        try:
            dt = datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            if 1900 <= dt.year <= 2100:
                exact_dates.append(dt)
        except ValueError:
            continue
    for m in _MDY_DATE_RE.finditer(text):
        month = _MONTH_MAP.get(m.group(1).lower())
        if month is None:
            continue
        try:
            dt = datetime.date(int(m.group(3)), month, int(m.group(2)))
            if 1900 <= dt.year <= 2100:
                exact_dates.append(dt)
        except ValueError:
            continue
    for m in _DMY_DATE_RE.finditer(text):
        month = _MONTH_MAP.get(m.group(2).lower())
        if month is None:
            continue
        try:
            dt = datetime.date(int(m.group(3)), month, int(m.group(1)))
            if 1900 <= dt.year <= 2100:
                exact_dates.append(dt)
        except ValueError:
            continue
    if exact_dates:
        best = max(exact_dates)
        return best.isoformat(), best.toordinal(), 0

    coarse_dates: list[tuple[datetime.date, int]] = []
    for m in _MY_DATE_RE.finditer(text):
        month = _MONTH_MAP.get(m.group(1).lower())
        if month is None:
            continue
        try:
            dt = datetime.date(int(m.group(2)), month, 15)
            if 1900 <= dt.year <= 2100:
                coarse_dates.append((dt, 1))
        except ValueError:
            continue
    for m in _QUARTER_DATE_RE.finditer(text):
        if m.group(1) and m.group(2):
            q_num, yr = int(m.group(1)), int(m.group(2))
        else:
            yr, q_num = int(m.group(3)), int(m.group(4))
        mid_month = (q_num - 1) * 3 + 2
        try:
            dt = datetime.date(yr, mid_month, 15)
            if 1900 <= dt.year <= 2100:
                coarse_dates.append((dt, 2))
        except ValueError:
            continue
    if coarse_dates:
        best_dt, gran = max(coarse_dates, key=lambda pair: (pair[0], -pair[1]))
        return best_dt.isoformat(), best_dt.toordinal(), gran
    return None, None, 3


def _extract_doc_date(text: str) -> tuple[str | None, int | None]:
    """Extract the latest valid publication date (exact or coarse) as ``(iso_date, ordinal)``."""
    iso, ordinal, _ = _extract_doc_date_detailed(text)
    return iso, ordinal


def extract_claims(doc: Document) -> list[ClaimTriple]:
    """Extract structured factual ``ClaimTriple`` assertions strictly from ``doc.title`` and ``doc.text``.

    Never inspects ``doc.kind`` or ``doc.metadata``.
    """
    claims: list[ClaimTriple] = []
    seen_keys: set[tuple[str, str, str, int]] = set()

    doc_date_iso, doc_date_ord, doc_date_gran = _extract_doc_date_detailed(doc.text)
    doc_is_auth = bool(_AUTHORITATIVE_RE.search(doc.title))
    doc_is_provisional = bool(_PROVISIONAL_RE.search(doc.text))
    doc_is_superseding = (not doc_is_provisional) and bool(_SUPERSESSION_RE.search(doc.text))
    current_subject = _extract_title_subject(doc.title)
    text_has_auth_header = bool(_AUTHORITATIVE_RE.search(doc.text[:160]))

    raw_segments = _SENTENCE_SPLIT_RE.split(doc.text.strip()) if doc.text.strip() else []
    for raw_seg in raw_segments:
        seg = raw_seg.strip()
        if not seg:
            continue

        heading_match = _MD_HEADING_RE.match(seg)
        if heading_match:
            current_subject = _extract_title_subject(heading_match.group(1))
            continue

        seg_is_auth = doc_is_auth or text_has_auth_header or bool(_AUTHORITATIVE_RE.search(seg))

        main_clause = _SUPERSEDED_CLAUSE_RE.sub("", seg).strip()
        main_clause = _LEAD_PREFIX_RE.sub("", main_clause).strip()
        if not main_clause:
            continue

        is_negated = bool(_NEGATION_RE.search(main_clause))
        polarity = -1.0 if is_negated else 1.0
        is_authoritative = seg_is_auth and polarity > 0.0
        is_provisional = doc_is_provisional and not is_authoritative
        is_superseding = (doc_is_superseding or is_authoritative) and polarity > 0.0
        confidence = 1.5 if is_authoritative else (0.75 if is_provisional else 1.0)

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
                            published_date=doc_date_iso,
                            published_ord=doc_date_ord,
                            date_granularity=doc_date_gran,
                            is_provisional=is_provisional,
                            is_superseding=is_superseding,
                        )
                    )
            continue

        clause_no_dot = main_clause.rstrip(" .")
        for pattern, mode in _STRUCTURED_PATTERNS:
            match = pattern.match(clause_no_dot) or pattern.match(main_clause)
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
            elif mode == "subj_val_pred":
                subj_raw = match.group(1)
                val_raw = match.group(2)
                pred_raw = match.group(3)
            elif mode.startswith("rev_link:"):
                val_raw = match.group(1)
                subj_raw = match.group(2)
                pred_raw = mode.split(":", 1)[1]
            elif mode.startswith("fixed:"):
                subj_raw = match.group(1)
                pred_raw = mode.split(":", 1)[1]
                val_raw = match.group(2)
            else:
                continue

            subj_surface = _clean_subject_surface(subj_raw)
            pred_norm = _normalize_predicate(pred_raw)
            val_surface = _clean_value_surface(val_raw)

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
                        published_date=doc_date_iso,
                        published_ord=doc_date_ord,
                        date_granularity=doc_date_gran,
                        is_provisional=is_provisional,
                        is_superseding=is_superseding,
                    )
                )
            break

    return claims


def _hash_unit_vector(val_norm: str, dim: int = 8) -> np.ndarray:
    digest = hashlib.sha256(val_norm.encode("utf-8")).digest()
    raw = np.array([b - 127.5 for b in digest[:dim]], dtype=np.float64)
    norm = float(np.linalg.norm(raw))
    if norm <= 1e-12:
        out = np.zeros(dim, dtype=np.float64)
        out[0] = 1.0
        return out
    return raw / norm


def _distinct_doc_vertices(group: list[ClaimTriple]) -> list[ClaimTriple]:
    """Select one canonical representative claim per distinct document in deterministic order."""
    by_doc: dict[str, ClaimTriple] = {}
    for c in group:
        prev = by_doc.get(c.doc_id)
        if prev is None:
            by_doc[c.doc_id] = c
            continue
        cur_rank = (1 if c.is_authoritative else 0, 1 if c.polarity > 0 else 0, c.confidence)
        prev_rank = (1 if prev.is_authoritative else 0, 1 if prev.polarity > 0 else 0, prev.confidence)
        if cur_rank > prev_rank:
            by_doc[c.doc_id] = c
    return [by_doc[doc_id] for doc_id in sorted(by_doc.keys())]


def _fiber_vectors_for_vertices(vertices: list[ClaimTriple]) -> list[np.ndarray]:
    """Map document vertices sharing ``(subject_norm, predicate_norm)`` into a common sheaf fiber."""
    parsed = [_parse_numeric_value(c.value) for c in vertices]
    val_norms = [_normalize_value(c.value) for c in vertices]

    if all(p is not None for p in parsed):
        units = {p[1] for p in parsed if p is not None}
        if len(units) == 1:
            nums = [p[0] for p in parsed if p is not None]
            scale = max(max(abs(x) for x in nums), 1e-6)
            return [
                np.array(
                    [(nums[i] / scale) * (1.0 if vertices[i].polarity >= 0 else -1.0)],
                    dtype=np.float64,
                )
                for i in range(len(vertices))
            ]

    return [
        _hash_unit_vector(val_norms[i]) * (1.0 if vertices[i].polarity >= 0 else -1.0)
        for i in range(len(vertices))
    ]


def _build_sheaf_coboundary_and_laplacian(
    vertices: list[ClaimTriple],
) -> tuple[np.ndarray, np.ndarray, float, float]:
    """Build explicit cellular-sheaf coboundary ``delta0`` and Sheaf Laplacian ``L = delta0.T @ delta0``.

    Returns ``(delta0, laplacian, lam_min, normalized_fiber_energy)`` over the complete
    document co-assertion graph on ``n = len(vertices)`` distinct documents:
      - Agreeing edge ``(u, v)`` carries restriction map ``(1, -1)``.
      - Contradicting edge ``(u, v)`` carries twisted restriction map ``(1, +1)``.
    """
    n = len(vertices)
    if n <= 1:
        empty = np.zeros((0, n), dtype=np.float64)
        return empty, np.zeros((n, n), dtype=np.float64), 0.0, 0.0

    m_edges = n * (n - 1) // 2
    delta0 = np.zeros((m_edges, n), dtype=np.float64)
    val_norms = [_normalize_value(c.value) for c in vertices]
    fibers = _fiber_vectors_for_vertices(vertices)

    edge_idx = 0
    fiber_sq_sum = 0.0
    for u in range(n):
        for v in range(u + 1, n):
            same_val = val_norms[u] == val_norms[v]
            same_pol = (vertices[u].polarity >= 0) == (vertices[v].polarity >= 0)
            if same_val and same_pol:
                delta0[edge_idx, u] = 1.0
                delta0[edge_idx, v] = -1.0
            else:
                delta0[edge_idx, u] = 1.0
                delta0[edge_idx, v] = 1.0
                diff = fibers[u] - fibers[v]
                sq = float(np.dot(diff, diff))
                if sq <= 1e-9:
                    sq = 1.0
                fiber_sq_sum += sq
            edge_idx += 1

    laplacian = delta0.T @ delta0
    eigvals = np.linalg.eigvalsh(laplacian)
    lam_min = max(0.0, float(eigvals[0]))
    norm_fiber_energy = float(fiber_sq_sum / m_edges)
    return delta0, laplacian, lam_min, norm_fiber_energy


def _group_coboundary_energy(group: list[ClaimTriple]) -> float:
    """Compute exact cellular-sheaf coboundary energy over distinct documents in a claim group."""
    vertices = _distinct_doc_vertices(group)
    if len(vertices) <= 1:
        return 0.0
    _, _, lam_min, norm_fiber_energy = _build_sheaf_coboundary_and_laplacian(vertices)
    if lam_min <= 1e-12 and norm_fiber_energy <= 1e-12:
        return 0.0
    return float(lam_min + norm_fiber_energy)


class SheafConsistencyAuditor:
    """Cellular-sheaf H^1 consistency auditor over structured document claims."""

    def _group_claims(self, claims: list[ClaimTriple]) -> dict[tuple[str, str], list[ClaimTriple]]:
        grouped: dict[tuple[str, str], list[ClaimTriple]] = defaultdict(list)
        for claim in claims:
            key = (_normalize_subject(claim.subject), _normalize_predicate(claim.predicate))
            if key[0] and key[1]:
                grouped[key].append(claim)
        return grouped

    def _superseding_claims(
        self,
        group: list[ClaimTriple],
        prefer_latest: bool = False,
    ) -> list[ClaimTriple]:
        """Return superseding affirmative claims via authority, non-provisional supersession, or recency.

        Zero fixed day-margin constants (Round-2 Q1):
          1. Explicit ``is_authoritative`` erratum/retraction claims win if internally consistent.
          2. Non-provisional claims carrying general supersession/reconciliation cues win over
             provisional or non-superseding conflicting reports (works with close dates, coarse
             dates, or no dates at all, and rejects newer-but-provisional echoes!).
          3. Non-provisional final claims win over provisional/unverified conflicting claims.
          4. When ``prefer_latest=True`` (explicit "latest"/"most recent" queries), among equally
             non-provisional dated conflicting claims, the strictly newest dated value wins with
             no fixed day margin.
        """
        affirmative = [c for c in group if c.polarity > 0.0]
        if not affirmative:
            return []

        auth_affirmative = [c for c in affirmative if c.is_authoritative]
        if auth_affirmative and _group_coboundary_energy(auth_affirmative) <= 1e-12:
            return auth_affirmative

        distinct_vals = {_normalize_value(c.value) for c in affirmative}
        if len(distinct_vals) <= 1:
            return []

        non_prov = [c for c in affirmative if not c.is_provisional]
        if non_prov:
            sup_non_prov = [c for c in non_prov if c.is_superseding]
            if sup_non_prov and _group_coboundary_energy(sup_non_prov) <= 1e-12:
                return sup_non_prov
            # If all rival claims are provisional and non-provisional claims agree, they resolve!
            if len(non_prov) < len(affirmative) and _group_coboundary_energy(non_prov) <= 1e-12:
                return non_prov
            pool = non_prov
        else:
            pool = affirmative

        if not prefer_latest:
            return []

        # Explicit "latest" query: strictly newest dated claim among non-provisional pool (no day margin)
        dated = [c for c in pool if c.published_ord is not None]
        if len(dated) < 2:
            return []
        max_ord_by_val: dict[str, int] = {}
        for c in dated:
            vk = _normalize_value(c.value)
            ord_val = int(c.published_ord)  # type: ignore[arg-type]
            if vk not in max_ord_by_val or ord_val > max_ord_by_val[vk]:
                max_ord_by_val[vk] = ord_val
        if len(max_ord_by_val) <= 1:
            return []
        ordered_vals = sorted(max_ord_by_val.items(), key=lambda kv: kv[1], reverse=True)
        newest_val, newest_ord = ordered_vals[0]
        second_ord = ordered_vals[1][1]
        if newest_ord > second_ord:
            return [
                c
                for c in dated
                if _normalize_value(c.value) == newest_val
                and c.published_ord is not None
                and c.published_ord > second_ord
            ]
        return []

    def _non_superseded(
        self,
        group: list[ClaimTriple],
        prefer_latest: bool = False,
    ) -> list[ClaimTriple]:
        superseding = self._superseding_claims(group, prefer_latest=prefer_latest)
        if superseding:
            return superseding
        return group

    def build_sheaf_laplacian(
        self,
        group: list[ClaimTriple],
    ) -> tuple[np.ndarray, np.ndarray, float]:
        """Construct ``(delta0, L_F, lam_min)`` for a single ``(subject, predicate)`` claim group."""
        vertices = _distinct_doc_vertices(group)
        delta0, laplacian, lam_min, _ = _build_sheaf_coboundary_and_laplacian(vertices)
        return delta0, laplacian, lam_min

    def coboundary_energy(
        self,
        claims: list[ClaimTriple],
        prefer_latest: bool = False,
    ) -> float:
        """Sum of cellular-sheaf coboundary energies across non-superseded claim groups."""
        grouped = self._group_claims(claims)
        total_energy = 0.0
        for group in grouped.values():
            active = self._non_superseded(group, prefer_latest=prefer_latest)
            total_energy += _group_coboundary_energy(active)
        return float(total_energy)

    def analyze(
        self,
        claims: list[ClaimTriple],
        prefer_latest: bool = False,
    ) -> list[ContradictionWitness]:
        """Return all algebraically detected ``H^1`` contradiction witnesses across distinct documents."""
        grouped = self._group_claims(claims)
        witnesses: list[ContradictionWitness] = []

        for (subj_norm, pred_norm), group in sorted(grouped.items()):
            vertices = _distinct_doc_vertices(group)
            if len(vertices) <= 1:
                continue

            _, _, lam_min, norm_fiber_energy = _build_sheaf_coboundary_and_laplacian(vertices)
            full_energy = float(lam_min + norm_fiber_energy)
            if full_energy <= 1e-12:
                continue

            doc_ids: list[str] = []
            seen_docs: set[str] = set()
            values: list[str] = []
            seen_vals: set[str] = set()
            for c in group:
                if c.doc_id not in seen_docs:
                    seen_docs.add(c.doc_id)
                    doc_ids.append(c.doc_id)
                val_label = c.value if c.polarity >= 0 else f"NOT {c.value}"
                val_key = _normalize_value(c.value) + ("+" if c.polarity >= 0 else "-")
                if val_key not in seen_vals:
                    seen_vals.add(val_key)
                    values.append(val_label)

            superseding = self._superseding_claims(group, prefer_latest=prefer_latest)
            resolved = False
            resolution_doc_id: str | None = None
            if superseding and _group_coboundary_energy(superseding) <= 1e-12:
                resolved = True
                best_sup = max(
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
                resolution_doc_id = best_sup.doc_id

            best_surface = max(
                group,
                key=lambda c: (c.is_authoritative, c.is_superseding, c.published_ord or -1, c.confidence),
            ).subject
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

            superseding = self._superseding_claims(group)
            pool = superseding if superseding else affirmative

            support_by_val: dict[str, float] = defaultdict(float)
            best_by_val: dict[str, ClaimTriple] = {}
            for c in pool:
                v_norm = _normalize_value(c.value)
                support_by_val[v_norm] += float(c.confidence)
                prev = best_by_val.get(v_norm)
                if prev is None or (c.published_ord or -1, c.confidence, c.doc_id) > (
                    prev.published_ord or -1,
                    prev.confidence,
                    prev.doc_id,
                ):
                    best_by_val[v_norm] = c

            winning_val = max(
                support_by_val.keys(),
                key=lambda v: (
                    support_by_val[v],
                    best_by_val[v].published_ord or -1,
                    best_by_val[v].confidence,
                    best_by_val[v].doc_id,
                ),
            )
            resolved_map[key] = best_by_val[winning_val]

        return resolved_map


class ActiveCorpusExplorer:
    """Budgeted active corpus explorer using PGIS cost-normalized curiosity ``C(d)``.

    No direct access to unread document bodies and zero title keyword shortcuts:
    selection uses strictly token counts, shared corpus embeddings/TF-IDF index,
    and online feedback learned from already-read documents.
    """

    def __init__(self, docs: list[Document], seed: int = 42) -> None:
        self._docs: list[Document] = list(docs)
        self._doc_ids: list[str] = [d.doc_id for d in self._docs]
        self._seed = int(seed)
        self._index = HybridFisherRaoIndex(self._docs, seed=self._seed)
        self._auditor = SheafConsistencyAuditor()

        # Strictly unread-safe metadata ONLY: token length header and shared SVD embedding
        self._headers: list[tuple[str, int]] = [
            self._index.get_doc_header(did) for did in self._doc_ids
        ]
        self._embeddings: list[np.ndarray] = [
            self._index.get_embedding(did) for did in self._doc_ids
        ]

    def _score_candidate(
        self,
        idx: int,
        read_indices: list[int],
        bridge_query_sims: np.ndarray | None,
        bridge_doc_vecs: list[np.ndarray],
        lp_history: list[tuple[np.ndarray, float]],
        repelled_vecs: list[np.ndarray],
        unresolved_witnesses: list[ContradictionWitness],
        witness_query_sims: list[np.ndarray],
    ) -> tuple[float, dict[str, float]]:
        doc_id = self._doc_ids[idx]
        _, tokens = self._headers[idx]
        emb = self._embeddings[idx]
        var = self._index.doc_variance(doc_id)

        # Online learned noise avoidance strictly from already-read repelled embeddings
        if repelled_vecs:
            max_repel_sim = max(0.0, *(float(np.dot(emb, rv)) for rv in repelled_vecs))
            repel_factor = max(0.05, 1.0 - 0.90 * (max_repel_sim**1.5))
        else:
            repel_factor = 1.0

        # Online variance-inflation discount (learned strictly from prior reads, uniform 0.25 initially)
        mean_var = float(np.mean(var))
        online_var_factor = 1.0 / (1.0 + 0.45 * max(0.0, mean_var - 0.25))
        trust_factor = float(np.clip(repel_factor * online_var_factor, 0.05, 1.0))

        # I(d) in [0, 1]: Fisher-Rao / cosine novelty relative to already-read docs, online-discounted
        if not read_indices:
            raw_novelty = 1.0
        else:
            min_fr_sq = min(
                diagonal_gaussian_fisher_rao_sq(
                    emb,
                    var,
                    self._embeddings[r],
                    self._index.doc_variance(self._doc_ids[r]),
                )
                for r in read_indices
            )
            max_cos = max(float(np.dot(emb, self._embeddings[r])) for r in read_indices)
            fr_nov = 1.0 - math.exp(-min_fr_sq / 2.0)
            cos_nov = max(0.0, 1.0 - max(0.0, max_cos))
            raw_novelty = 0.55 * fr_nov + 0.45 * cos_nov
        info_gain = float(np.clip(raw_novelty * trust_factor, 0.0, 1.0))

        # G(d) in [0, 1]: Title-free embedding & shared-index alignment with already-read bridge docs
        if bridge_query_sims is None and not bridge_doc_vecs:
            raw_cap = 0.35
        else:
            lex_bridge = (
                float(np.clip(bridge_query_sims[idx], 0.0, 1.0))
                if bridge_query_sims is not None
                else 0.0
            )
            emb_bridge = (
                max(0.0, *(float(np.dot(emb, bv)) for bv in bridge_doc_vecs))
                if bridge_doc_vecs
                else 0.0
            )
            raw_cap = min(1.0, 0.65 * lex_bridge + 0.35 * emb_bridge)
        cap_gain = float(np.clip(raw_cap * trust_factor, 0.0, 1.0))

        # P(d) in [0, 1]: EMA of recent claim-discovery progress in d's embedding neighborhood
        if not lp_history:
            raw_prog = 0.5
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
        progress = float(np.clip(raw_prog * trust_factor, 0.0, 1.0))

        # F(d) in [0, 1]: Title-free shared-index & embedding proximity to unresolved H^1 witnesses
        falsification = 0.0
        if unresolved_witnesses:
            best_f = 0.0
            for w_pos, witness in enumerate(unresolved_witnesses):
                witness_sim = 0.0
                for w_doc_id in witness.doc_ids:
                    if w_doc_id in self._index._id_to_idx:
                        w_idx = self._index._id_to_idx[w_doc_id]
                        witness_sim = max(
                            witness_sim,
                            max(0.0, float(np.dot(emb, self._embeddings[w_idx]))),
                        )
                q_sim = (
                    float(np.clip(witness_query_sims[w_pos][idx], 0.0, 1.0))
                    if w_pos < len(witness_query_sims)
                    else 0.0
                )
                cand_f = min(1.0, 0.60 * q_sim + 0.40 * witness_sim)
                best_f = max(best_f, cand_f)
            falsification = float(np.clip(best_f * trust_factor, 0.0, 1.0))

        score = cost_normalized_curiosity(
            info_gain=info_gain,
            capability_gain=cap_gain,
            progress=progress,
            falsification=falsification,
            cost=float(max(1, tokens)) / 100.0,
            alpha=1.0,
            beta=0.6,
            gamma=0.5,
            delta=1.8,
            epsilon=1.0,
        )
        return score, {
            "I": info_gain,
            "G": cap_gain,
            "P": progress,
            "F": falsification,
            "repel_factor": float(repel_factor),
            "score": float(score),
        }

    def explore(self, token_budget: int = 2000, strategy: str = "c_q_active") -> dict[str, Any]:
        """Explore the corpus under a fixed token budget using the specified strategy."""
        valid_strategies = {
            "c_q_active",
            "sequential",
            "random",
            "longest_first",
            "shortest_first",
            "tfidf_novelty",
        }
        if strategy not in valid_strategies:
            raise ValueError(
                f"Unsupported strategy {strategy!r}; choose from {sorted(valid_strategies)}."
            )

        # Ensure zero online state leakage across repeated calls to explore()
        self._index.reset_online_state()

        rng = np.random.default_rng(self._seed)
        unread: set[int] = set(range(len(self._docs)))
        read_indices: list[int] = []
        tokens_spent = 0

        collected_claims: list[ClaimTriple] = []
        unique_claim_keys: set[tuple[str, str, str, int]] = set()
        entity_claim_counts: dict[str, int] = defaultdict(int)
        bridge_terms: set[str] = set()
        bridge_doc_vecs: list[np.ndarray] = []
        lp_history: list[tuple[np.ndarray, float]] = []
        repelled_vecs: list[np.ndarray] = []
        witnesses: list[ContradictionWitness] = []
        trace: list[dict[str, Any]] = []

        while unread:
            remaining = token_budget - tokens_spent
            affordable = sorted(i for i in unread if self._headers[i][1] <= remaining)
            if not affordable:
                break

            chosen_meta: dict[str, float] = {}
            if strategy == "sequential":
                chosen_idx = affordable[0]
            elif strategy == "random":
                chosen_idx = int(affordable[int(rng.integers(0, len(affordable)))])
            elif strategy == "longest_first":
                chosen_idx = max(affordable, key=lambda i: (self._headers[i][1], -i))
            elif strategy == "shortest_first":
                chosen_idx = min(affordable, key=lambda i: (self._headers[i][1], i))
            elif strategy == "tfidf_novelty":
                if not read_indices:
                    chosen_idx = affordable[0]
                    chosen_meta = {"tfidf_novelty": 1.0}
                else:
                    tfidf_mat = self._index._tfidf_matrix
                    read_sub = tfidf_mat[read_indices]
                    best_idx = affordable[0]
                    best_nov = -1.0
                    for cand in affordable:
                        sims = np.asarray(tfidf_mat[cand].dot(read_sub.T).toarray()).ravel()
                        max_sim = float(np.max(sims)) if sims.size else 0.0
                        nov = max(0.0, 1.0 - max_sim)
                        if nov > best_nov:
                            best_nov = nov
                            best_idx = cand
                    chosen_idx = best_idx
                    chosen_meta = {"tfidf_novelty": float(best_nov)}
            else:
                unresolved = [w for w in witnesses if not w.resolved]
                bridge_query_sims: np.ndarray | None = None
                if bridge_terms:
                    rare_terms = sorted(
                        bridge_terms,
                        key=lambda t: (entity_claim_counts.get(t, 0), t),
                    )[:12]
                    q_tfidf, _ = self._index.encode_query(" ".join(rare_terms))
                    bridge_query_sims = np.asarray(
                        self._index._tfidf_matrix.dot(q_tfidf.T).toarray()
                    ).ravel()
                witness_query_sims: list[np.ndarray] = []
                for w in unresolved:
                    wq_tfidf, _ = self._index.encode_query(f"{w.entity} {w.predicate}")
                    w_sims = np.asarray(
                        self._index._tfidf_matrix.dot(wq_tfidf.T).toarray()
                    ).ravel()
                    witness_query_sims.append(w_sims)

                best_idx = affordable[0]
                best_score = -1e18
                for cand in affordable:
                    score, meta = self._score_candidate(
                        cand,
                        read_indices,
                        bridge_query_sims,
                        bridge_doc_vecs,
                        lp_history,
                        repelled_vecs,
                        unresolved,
                        witness_query_sims,
                    )
                    if score > best_score:
                        best_score = score
                        best_idx = cand
                        chosen_meta = meta
                chosen_idx = best_idx

            unread.remove(chosen_idx)
            read_indices.append(chosen_idx)
            doc = self._index.get_doc(self._doc_ids[chosen_idx])
            tokens_spent += doc.tokens

            # Read document now (only after selection!) and observe claims + text noise
            doc_claims = extract_claims(doc)
            obs_noise = document_noise_score(doc.text)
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

            if len(doc_claims) == 0 or obs_noise > 0.55:
                repelled_vecs.append(self._embeddings[chosen_idx])
                self._index.record_access(
                    doc.doc_id,
                    query_vec=self._embeddings[chosen_idx],
                    feedback_var_scale=2.5,
                )
            else:
                bridge_doc_vecs.append(self._embeddings[chosen_idx])
                self._index.record_access(
                    doc.doc_id,
                    query_vec=self._embeddings[chosen_idx],
                    feedback_var_scale=1.0,
                )

            witnesses = self._auditor.analyze(collected_claims)
            energy = self._auditor.coboundary_energy(collected_claims)
            trace.append(
                {
                    "step": len(read_indices),
                    "doc_id": doc.doc_id,
                    "tokens": doc.tokens,
                    "tokens_spent": tokens_spent,
                    "new_claims": new_unique_claims,
                    "observed_noise": float(obs_noise),
                    "total_unique_claims": len(unique_claim_keys),
                    "contradictions_found": len(witnesses),
                    "contradictions_resolved": sum(1 for w in witnesses if w.resolved),
                    "coboundary_energy": energy,
                    **chosen_meta,
                }
            )

        unique_entities = {
            _normalize_subject(c.subject)
            for c in collected_claims
            if _normalize_subject(c.subject)
        }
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
            "doc_ids_read": [self._doc_ids[i] for i in read_indices],
            "tokens_spent": tokens_spent,
            "unique_claims": len(unique_claim_keys),
            "unique_entities": len(unique_entities),
            "contradictions_found": len(witnesses),
            "contradictions_resolved": sum(1 for w in witnesses if w.resolved),
            "coboundary_energy": float(final_energy),
            "contradiction_witnesses": [asdict(w) for w in witnesses],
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


def _unique_doc_id(candidate: str, seen_ids: set[str]) -> str:
    """Guarantee collision-free doc_id across all loaded files and chunks."""
    if candidate not in seen_ids:
        seen_ids.add(candidate)
        return candidate
    suffix = 2
    while f"{candidate}#{suffix}" in seen_ids:
        suffix += 1
    unique = f"{candidate}#{suffix}"
    seen_ids.add(unique)
    return unique


def _doc_from_record(
    rec: dict[str, Any],
    fallback_id: str,
    chunk_words: int,
    seen_ids: set[str],
) -> list[Document]:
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
        raw_cid = base_id if len(chunks) == 1 else f"{base_id}#c{idx}"
        cid = _unique_doc_id(raw_cid, seen_ids)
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
    file_entries: list[tuple[pathlib.Path, str]] = []
    multiple_roots = len(paths) > 1

    for raw_path in paths:
        p = pathlib.Path(raw_path)
        if not p.exists():
            raise FileNotFoundError(f"Path does not exist: {p}")
        if p.is_dir():
            for child in sorted(p.rglob("*")):
                if child.is_file() and child.suffix.lower() in supported:
                    rel = child.relative_to(p).as_posix()
                    rel_id = f"{p.name}/{rel}" if multiple_roots else rel
                    file_entries.append((child, rel_id))
        elif p.is_file():
            rel_id = f"{p.parent.name}/{p.name}" if multiple_roots and p.parent.name else p.name
            file_entries.append((p, rel_id))

    docs: list[Document] = []
    seen_ids: set[str] = set()
    max_words = max(20, int(chunk_words))

    for fp, rel_id in file_entries:
        suffix = fp.suffix.lower()
        stem = fp.stem
        rel_stem = str(pathlib.PurePosixPath(rel_id).with_suffix(""))

        if suffix == ".json":
            payload = json.loads(fp.read_text(encoding="utf-8", errors="replace"))
            if isinstance(payload, list):
                for idx, item in enumerate(payload):
                    if isinstance(item, dict):
                        docs.extend(_doc_from_record(item, f"{rel_stem}_{idx}", max_words, seen_ids))
            elif isinstance(payload, dict):
                docs.extend(_doc_from_record(payload, rel_stem, max_words, seen_ids))
            continue

        if suffix == ".jsonl":
            for idx, line in enumerate(fp.read_text(encoding="utf-8", errors="replace").splitlines()):
                line_s = line.strip()
                if not line_s:
                    continue
                item = json.loads(line_s)
                if isinstance(item, dict):
                    docs.extend(_doc_from_record(item, f"{rel_stem}_{idx}", max_words, seen_ids))
            continue

        if suffix == ".pdf":
            try:
                from pypdf import PdfReader  # type: ignore[import-not-found]
            except ImportError:
                warnings.warn(
                    f"Skipping PDF {fp}: install epistemic-curiosity-nlp[pdf] to enable PDF extraction.",
                    RuntimeWarning,
                    stacklevel=2,
                )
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
            raw_doc_id = f"{rel_id}#c{idx}" if len(chunks) > 1 else rel_id
            doc_id = _unique_doc_id(raw_doc_id, seen_ids)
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
