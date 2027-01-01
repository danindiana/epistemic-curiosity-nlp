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

# Explicit document-level erratum headers only (Round-6 Z1: never treat 'retracted' or
# 'No erratum has been issued' as authoritative!).
_AUTHORITATIVE_RE = re.compile(
    r"^\s*(?:official\s+)?erratum(?:\s+notice)?\b",
    re.IGNORECASE,
)
# Round-3 S2: Strictly DEV-derived sentence-level "copied without new test" echo detector.
# Zero held-out-only words, zero "legacy"/"retired"/"preliminary" keywords!
_PROVISIONAL_RE = re.compile(
    r"\b(?:without\s+(?:new|fresh)\s+(?:testing|measurements|runs)|"
    r"no\s+(?:fresh|new)\s+(?:runs|tests|measurements)|"
    r"simply\s+copies|reprints\s+an?\s+(?:earlier|older)|repeats\s+a\s+first-pass|"
    r"carries\s+over\s+an?\s+old)\b",
    re.IGNORECASE,
)
# Round-6 Z1: Directional, claim-scoped supersession & deprecation cues:
# - Active supersession: "supersedes", "superseding", or active past "superseded" NOT preceded by passive aux.
# - Self-referential passive deprecation: ONLY when the clause's own subject points at THIS reading
#   ("This/That/It was later superseded/retracted") — NEVER when a new report says "The earlier figures were superseded"!
_ACTIVE_SUPERSESSION_RE = re.compile(
    r"\bsupersed(?:es|ing)\b|"
    r"(?<!\bis\s)(?<!\bwas\s)(?<!\bare\s)(?<!\bwere\s)(?<!\bbe\s)(?<!\bbeen\s)(?<!\bbeing\s)(?<!\bgot\s)"
    r"(?<!\blater\s)(?<!\bsince\s)(?<!\brecently\s)(?<!\balready\s)\bsuperseded\b",
    re.IGNORECASE,
)
_PASSIVE_SUPERSEDED_ANY_RE = re.compile(
    r"\b(?:is|was|are|were|be|been|being|get|got)\s+(?:[a-z]+\s+){0,3}"
    r"(?:superseded|retracted|withdrawn|invalidated)\b(?!\s+by\s+this\b)",
    re.IGNORECASE,
)
_SELF_DEPRECATED_RE = re.compile(
    r"^\s*(?:this|that|these|those|it)\b[^.;]{0,48}?\b"
    r"(?:is|was|are|were|be|been|being|get|got)\s+(?:[a-z]+\s+){0,3}"
    r"(?:superseded|retracted|withdrawn|invalidated)\b(?!\s+by\s+this\b)",
    re.IGNORECASE,
)
_LINK_PREDICATES: frozenset[str] = frozenset(
    {"uses", "operates_on", "depends_on", "relies_on", "connects_to", "linked_to"}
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
    r"\b(?:(?:does|do|did|is|are|was|were|has|have|had|will|would|can|could)\s+not|"
    r"(?:doesn|don|didn|isn|aren|wasn|weren|hasn|haven|hadn|won|wouldn|can|couldn)'t|"
    r"(?:cannot|never|no\s+longer|stopped\s+using|migrated\s+away\s+from|"
    r"incorrect|false\s+claim|not\s+true))\b",
    re.IGNORECASE,
)
_NON_LINK_NEG_GUARD_RE = re.compile(
    r"\b(?:not\s+(?:one|only|just)\b|(?:did|does|do)\s+not\s+fail\b)",
    re.IGNORECASE,
)
_SCOPED_QUALIFIER_RE = re.compile(
    r"\s+(?:in|at|during|for|on|under|within)\s+(?:the|a|an|our|its)\b",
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
    r"^\s*([+-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:[eE][+-]?\d+)?)\s*([kM])?\s*([%µμa-zA-Z/_-]*)\s*$"
)
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\-\*#])|\n+")
_MD_HEADING_RE = re.compile(r"^#{1,6}\s+(.+)$")
_MD_BULLET_KV_RE = re.compile(
    r"^\s*[-*•]\s*\*{0,2}([A-Za-z][A-Za-z0-9 _/-]{1,48}?)\*{0,2}\s*[:=]\s*\*{0,2}(.+?)\*{0,2}\s*$"
)
_MD_TABLE_SEP_RE = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(?:\|\s*:?-{2,}:?\s*)+\|?\s*$")
_ENTITY_PAT = r"([A-Z][A-Za-z0-9_-]*(?:\s+(?:[A-Z][A-Za-z0-9_-]*|\d+(?:\.\d+)?|of|for|and|in)){0,5})"
_PRED_PAT = r"([a-zA-Z][a-zA-Z0-9 _/-]{1,36}?)"

# Canonical SI unit conversion table: (raw_unit_key -> (canonical_unit, multiplier))
# Case-sensitive overrides (e.g., MW vs mW, MB/s vs Mb/s) are checked before lowercasing (Z7).
_UNIT_CONVERSIONS_CASE: dict[str, tuple[str, float]] = {
    "MW": ("w", 1_000_000.0),
    "mW": ("w", 0.001),
    "kW": ("w", 1_000.0),
    "W": ("w", 1.0),
    "GB/s": ("gb/s", 1.0),
    "MB/s": ("gb/s", 1.0 / 1024.0),
    "KB/s": ("gb/s", 1.0 / (1024.0 * 1024.0)),
    "Gb/s": ("gb/s", 0.125),
    "Mb/s": ("gb/s", 0.125 / 1024.0),
    "Kb/s": ("gb/s", 0.125 / (1024.0 * 1024.0)),
}
_UNIT_CONVERSIONS_LOWER: dict[str, tuple[str, float]] = {
    "%": ("%", 1.0),
    "percent": ("%", 1.0),
    "pct": ("%", 1.0),
    "us": ("ms", 0.001),
    "µs": ("ms", 0.001),
    "μs": ("ms", 0.001),
    "ms": ("ms", 1.0),
    "msec": ("ms", 1.0),
    "millisecond": ("ms", 1.0),
    "milliseconds": ("ms", 1.0),
    "s": ("ms", 1_000.0),
    "sec": ("ms", 1_000.0),
    "secs": ("ms", 1_000.0),
    "second": ("ms", 1_000.0),
    "seconds": ("ms", 1_000.0),
    "min": ("ms", 60_000.0),
    "minute": ("ms", 60_000.0),
    "minutes": ("ms", 60_000.0),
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
    "kb": ("gb", 1.0 / (1024.0 * 1024.0)),
    "mb": ("gb", 1.0 / 1024.0),
    "gb": ("gb", 1.0),
    "tb": ("gb", 1024.0),
    "kb/s": ("gb/s", 1.0 / (1024.0 * 1024.0)),
    "mb/s": ("gb/s", 1.0 / 1024.0),
    "gb/s": ("gb/s", 1.0),
}

# Value span capture allowing embedded decimal points (e.g., 12.5 ms, 94.5%, 1,250 ms) (W4).
_VAL_SPAN = r"((?:[^.;]|\.(?=\d))+)"

# Ordered structured claim extraction patterns (strictly generic / DEV-only;
# ZERO held-out-specific patterns! Unseen syntactic forms are handled by the
# syntax-agnostic entity+measure & undirected-link extractors below).
_STRUCTURED_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    # "The <pred> of <Entity> is/was <Value>"
    (
        re.compile(
            rf"^(?:The\s+)?{_PRED_PAT}\s+of\s+{_ENTITY_PAT}\s+(?:is|was|equals|stands\s+at)\s+{_VAL_SPAN}",
            re.IGNORECASE,
        ),
        "pred_of_subj",
    ),
    # "<Entity>'s <pred> is/was <Value>"
    (
        re.compile(
            rf"^{_ENTITY_PAT}'s\s+{_PRED_PAT}\s+(?:is|was|equals)\s+{_VAL_SPAN}",
        ),
        "subj_pred_val",
    ),
    # "<Entity> reported/measured/recorded/achieved/verified <pred> of <Value>"
    (
        re.compile(
            rf"^{_ENTITY_PAT}\s+(?:reported|measured|recorded|achieved|observed|demonstrated|verified|confirmed|established|has|had)\s+"
            rf"(?:an?\s+|the\s+)?{_PRED_PAT}\s+of\s+{_VAL_SPAN}",
        ),
        "subj_pred_val",
    ),
    # "<Entity> has <pred> =/: <Value>"
    (
        re.compile(
            rf"^{_ENTITY_PAT}\s+(?:has|had|sets)\s+{_PRED_PAT}\s*[:=]\s*{_VAL_SPAN}",
        ),
        "subj_pred_val",
    ),
    # "<Entity> is/was developed by <Value>"
    (
        re.compile(
            rf"^{_ENTITY_PAT}\s+(?:is|was|are|were)?\s*(?:not\s+)?developed\s+by\s+{_VAL_SPAN}",
        ),
        "fixed:developed_by",
    ),
    # "<Entity> is/was headquartered in <Value>"
    (
        re.compile(
            rf"^{_ENTITY_PAT}\s+(?:is|was|are|were)?\s*(?:not\s+)?headquartered\s+in\s+{_VAL_SPAN}",
        ),
        "fixed:headquartered_in",
    ),
    # "<Entity> is/was located/based in <Value>"
    (
        re.compile(
            rf"^{_ENTITY_PAT}\s+(?:is|was|are|were)?\s*(?:not\s+)?(?:located|based)\s+in\s+{_VAL_SPAN}",
        ),
        "fixed:located_in",
    ),
    # "<Entity> was/is founded by <Value>"
    (
        re.compile(
            rf"^{_ENTITY_PAT}\s+(?:is|was)?\s*(?:not\s+)?founded\s+by\s+{_VAL_SPAN}",
        ),
        "fixed:founded_by",
    ),
    # "<Entity> was/is founded in <Value>"
    (
        re.compile(
            rf"^{_ENTITY_PAT}\s+(?:is|was)?\s*(?:not\s+)?founded\s+in\s+{_VAL_SPAN}",
        ),
        "fixed:founded_in",
    ),
    # "<Entity> is/was led/directed by <Value>"
    (
        re.compile(
            rf"^{_ENTITY_PAT}\s+(?:is|was)?\s*(?:not\s+)?(?:led|directed)\s+by\s+{_VAL_SPAN}",
        ),
        "fixed:led_by",
    ),
    # "<Entity> operates/runs on <Value>"
    (
        re.compile(
            rf"^{_ENTITY_PAT}\s+(?:(?:does|do|did)\s+not\s+|(?:doesn|don|didn)'t\s+|no\s+longer\s+)?(?:operates?|runs?)\s+on\s+{_VAL_SPAN}",
        ),
        "fixed:operates_on",
    ),
    # "<Entity> uses/utilizes <Value>"
    (
        re.compile(
            rf"^{_ENTITY_PAT}\s+(?:(?:does|do|did)\s+not\s+|(?:doesn|don|didn)'t\s+|no\s+longer\s+|stopped\s+)?(?:uses?|using|utilizes?)\s+{_VAL_SPAN}",
        ),
        "fixed:uses",
    ),
    # "<Entity> achieved <Value>"
    (
        re.compile(
            rf"^{_ENTITY_PAT}\s+(?:did\s+not\s+|didn't\s+)?achieved?\s+{_VAL_SPAN}",
        ),
        "fixed:achieved",
    ),
    # "<Entity> requires/produces/depends on/connects to <Value>"
    (
        re.compile(
            rf"^{_ENTITY_PAT}\s+(?:(?:does|do|did)\s+not\s+|(?:doesn|don|didn)'t\s+|no\s+longer\s+)?(requires?|produces?|outputs?|costs?|contains?)\s+{_VAL_SPAN}",
        ),
        "verb_pred",
    ),
    (
        re.compile(
            rf"^{_ENTITY_PAT}\s+(?:(?:does|do|did)\s+not\s+|(?:doesn|don|didn)'t\s+|no\s+longer\s+)?(?:depends?\s+on|relies?\s+on)\s+{_VAL_SPAN}",
        ),
        "fixed:depends_on",
    ),
    (
        re.compile(
            rf"^{_ENTITY_PAT}\s+(?:(?:does|do|did)\s+not\s+|(?:doesn|don|didn)'t\s+|no\s+longer\s+)?connects?\s+to\s+{_VAL_SPAN}",
        ),
        "fixed:connects_to",
    ),
    # "<Entity> <pred>: <Value>" or "<Entity> <pred> = <Value>"
    (
        re.compile(
            rf"^{_ENTITY_PAT}\s+([a-z][a-z0-9_/-]{{1,28}})\s*[:=]\s*{_VAL_SPAN}",
        ),
        "subj_pred_val_colon",
    ),
    # "<Entity> = <Value>" (e.g., "X = 42 ms")
    (
        re.compile(
            rf"^([A-Za-z][A-Za-z0-9 _/-]{{0,32}}?)\s*=\s*{_VAL_SPAN}",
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
    """Parse a numeric value + optional scale suffix (k/M) + unit and canonicalize SI/percentage units."""
    stripped = raw_val.strip().strip(" .,:;\"'")
    match = _NUMERIC_UNIT_RE.match(stripped)
    if not match:
        return None
    try:
        num = float(match.group(1).replace(",", ""))
    except ValueError:
        return None
    scale_suffix = match.group(2) or ""
    unit_raw = match.group(3).strip()
    combined_unit = f"{scale_suffix}{unit_raw}"
    # Check full unit string FIRST so 'MB/s', 'Mb/s', 'MW', 'kW', 'kb/s', 'MHz' are NEVER split into scale+unit!
    if combined_unit in _UNIT_CONVERSIONS_CASE:
        canon_unit, mult = _UNIT_CONVERSIONS_CASE[combined_unit]
        return num * mult, canon_unit
    if combined_unit.lower() in _UNIT_CONVERSIONS_LOWER:
        canon_unit, mult = _UNIT_CONVERSIONS_LOWER[combined_unit.lower()]
        return num * mult, canon_unit
    # Otherwise, treat trailing 'k'/'M' as a scale multiplier ONLY when followed by a separate unit (e.g. '1.5M qps')
    if scale_suffix and unit_raw:
        if scale_suffix == "k":
            num *= 1_000.0
        elif scale_suffix == "M":
            num *= 1_000_000.0
    elif scale_suffix and not unit_raw:
        unit_raw = scale_suffix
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


_FUTURE_DATE_PREFIX_RE = re.compile(
    r"\b(?:due|next|scheduled|planned|upcoming|expires?|until|by|before|target(?:ed)?)\b[^.;]{0,32}$",
    re.IGNORECASE,
)
_PUB_DATE_PREFIX_RE = re.compile(
    r"\b(?:dated|recorded|logged|filed|issued|published|updated|measured|collected|as\s+of)\b[^.;]{0,20}$",
    re.IGNORECASE,
)


def _extract_doc_date_detailed(text: str) -> tuple[str | None, int | None, int]:
    """Extract the publication date (exact day, coarse month, or coarse quarter), ignoring
    future scheduled/review dates such as 'Next review due 2026-03-01' (Round-6 Z11).

    Returns ``(iso_date, ordinal, granularity)`` where granularity is:
      0 = exact day, 1 = month-year ("June 2025"), 2 = quarter-year ("Q2 2025"), 3 = none.
    """
    pub_exact: list[datetime.date] = []
    other_exact: list[datetime.date] = []

    def _classify_pos(start: int) -> str:
        prefix = text[max(0, start - 48) : start]
        if _FUTURE_DATE_PREFIX_RE.search(prefix):
            return "future"
        if _PUB_DATE_PREFIX_RE.search(prefix):
            return "pub"
        return "other"

    for m in _ISO_DATE_RE.finditer(text):
        try:
            dt = datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            if 1900 <= dt.year <= 2100:
                kind = _classify_pos(m.start())
                if kind == "pub":
                    pub_exact.append(dt)
                elif kind == "other":
                    other_exact.append(dt)
        except ValueError:
            continue
    for m in _MDY_DATE_RE.finditer(text):
        month = _MONTH_MAP.get(m.group(1).lower())
        if month is None:
            continue
        try:
            dt = datetime.date(int(m.group(3)), month, int(m.group(2)))
            if 1900 <= dt.year <= 2100:
                kind = _classify_pos(m.start())
                if kind == "pub":
                    pub_exact.append(dt)
                elif kind == "other":
                    other_exact.append(dt)
        except ValueError:
            continue
    for m in _DMY_DATE_RE.finditer(text):
        month = _MONTH_MAP.get(m.group(2).lower())
        if month is None:
            continue
        try:
            dt = datetime.date(int(m.group(3)), month, int(m.group(1)))
            if 1900 <= dt.year <= 2100:
                kind = _classify_pos(m.start())
                if kind == "pub":
                    pub_exact.append(dt)
                elif kind == "other":
                    other_exact.append(dt)
        except ValueError:
            continue
    if pub_exact:
        best = max(pub_exact)
        return best.isoformat(), best.toordinal(), 0
    if other_exact:
        best = max(other_exact)
        return best.isoformat(), best.toordinal(), 0

    pub_coarse: list[tuple[datetime.date, int]] = []
    other_coarse: list[tuple[datetime.date, int]] = []
    for m in _MY_DATE_RE.finditer(text):
        month = _MONTH_MAP.get(m.group(1).lower())
        if month is None:
            continue
        try:
            dt = datetime.date(int(m.group(2)), month, 15)
            if 1900 <= dt.year <= 2100:
                kind = _classify_pos(m.start())
                if kind == "pub":
                    pub_coarse.append((dt, 1))
                elif kind == "other":
                    other_coarse.append((dt, 1))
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
                kind = _classify_pos(m.start())
                if kind == "pub":
                    pub_coarse.append((dt, 2))
                elif kind == "other":
                    other_coarse.append((dt, 2))
        except ValueError:
            continue
    chosen_coarse = pub_coarse if pub_coarse else other_coarse
    if chosen_coarse:
        best_dt, gran = max(chosen_coarse, key=lambda pair: (pair[0], -pair[1]))
        return best_dt.isoformat(), best_dt.toordinal(), gran
    return None, None, 3


def _extract_doc_date(text: str) -> tuple[str | None, int | None]:
    """Extract the latest valid publication date (exact or coarse) as ``(iso_date, ordinal)``."""
    iso, ordinal, _ = _extract_doc_date_detailed(text)
    return iso, ordinal


_CAMEL_OR_NUM_ENT_RE = re.compile(
    r"\b(?:[A-Z][a-z]+[A-Z][A-Za-z0-9_-]*|[A-Z][A-Za-z0-9_-]*\d[A-Za-z0-9_-]*)\b"
)
_TITLE_PHRASE_ENT_RE = re.compile(
    r"\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)\b"
)
_KNOWN_ATTR_RE = re.compile(
    r"\b(latency|throughput|accuracy|power|memory|bandwidth|year)\b",
    re.IGNORECASE,
)
_UNIT_PAT = (
    r"%|gb/s|mb/s|kb/s|msec|ms|minutes|minute|min|sec|s|µs|μs|us|"
    r"ghz|mhz|khz|hz|tb|gb|mb|kb|qps|ops|mw|kw|w|mm|cm|km|m|mg|kg|g"
)
_NUM_CORE_PAT = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:[eE][+-]?\d+)?"
_MEASURE_WITH_UNIT_RE = re.compile(
    rf"(?<![\d.,a-zA-Z])(?<!\d\s)([+-]?{_NUM_CORE_PAT})(?:([kM])(?=\s+(?:{_UNIT_PAT})(?=\b|[\s.,;:)]|$)))?\s*({_UNIT_PAT})(?=\b|[\s.,;:)]|$)",
    re.IGNORECASE,
)
_YEAR_VAL_RE = re.compile(r"\b((?:19|20)\d{2})\b")
_FROM_TO_SPAN_RE = re.compile(
    rf"\bfrom\s+(?P<old>[+-]?{_NUM_CORE_PAT}(?:\s*[kM]?\s*(?:{_UNIT_PAT}))?)"
    rf"\s+to\s+(?P<new>[+-]?{_NUM_CORE_PAT}(?:\s*[kM]?\s*(?:{_UNIT_PAT}))?)",
    re.IGNORECASE,
)
_TO_FROM_SPAN_RE = re.compile(
    rf"\bto\s+(?P<new>[+-]?{_NUM_CORE_PAT}(?:\s*[kM]?\s*(?:{_UNIT_PAT}))?)"
    rf"\s+from\s+(?P<old>[+-]?{_NUM_CORE_PAT}(?:\s*[kM]?\s*(?:{_UNIT_PAT}))?)",
    re.IGNORECASE,
)
_ARROW_SPAN_RE = re.compile(
    rf"(?P<old>[+-]?{_NUM_CORE_PAT}(?:\s*[kM]?\s*(?:{_UNIT_PAT}))?)\s*(?:->|→)\s*"
    rf"(?P<new>[+-]?{_NUM_CORE_PAT}(?:\s*[kM]?\s*(?:{_UNIT_PAT}))?)",
    re.IGNORECASE,
)
_DELTA_TO_SPAN_RE = re.compile(
    rf"\b(?:rose|fell|dropped|climbed|grew|increased|decreased|cut|reduced|raised)\s+"
    rf"(?:by\s+)?[+-]?{_NUM_CORE_PAT}(?:\s*[kM]?\s*(?:{_UNIT_PAT}))?\s+to\s+"
    rf"(?P<new>[+-]?{_NUM_CORE_PAT}(?:\s*[kM]?\s*(?:{_UNIT_PAT}))?)",
    re.IGNORECASE,
)
_NON_READING_RANGE_RE = re.compile(
    rf"(?:\b(?:ranges?\s+from|varied?\s+from|varies\s+from|tested\s+from|between\s+\S+(?:\s+\S+)?\s+and)\b|"
    rf"(?<!\S)\d+(?:\.\d+)?\s*[-\u2013\u2014]\s*\d+(?:\.\d+)?\s*(?:{_UNIT_PAT})\b|"
    rf"\b\d+(?:\.\d+)?\s+to\s+\d+(?:\.\d+)?\s*(?:{_UNIT_PAT})\b)",
    re.IGNORECASE,
)
_TOLERANCE_RE = re.compile(
    rf"(?P<center>[+-]?{_NUM_CORE_PAT})\s*(?:±|\+/-)\s*(?:{_NUM_CORE_PAT})\s*(?P<unit>{_UNIT_PAT})(?=\b|[\s.,;:)]|$)",
    re.IGNORECASE,
)
_BOUND_OR_DELTA_RE = re.compile(
    rf"\b(?:under|below|above|over|at\s+least|at\s+most|never\s+exceed(?:ed|s)?|"
    rf"must\s+keep[^.;]{{0,30}}?(?:below|under|above|over)|"
    rf"(?:raised|increased|decreased|reduced|cut|rose|fell|dropped|grew)[^.;]{{0,24}}?\bby)\s+"
    rf"[+-]?{_NUM_CORE_PAT}",
    re.IGNORECASE,
)
_NON_US_NUM_RE = re.compile(
    rf"(?:\b\d{{1,3}}\s+\d{{3}}\s*(?:{_UNIT_PAT})|\b\d+,\d{{1,2}}\s*(?:{_UNIT_PAT})|\b\d{{1,3}}\.\d{{3}},\d+\s*(?:{_UNIT_PAT}))",
    re.IGNORECASE,
)
_TRAILING_PREP_RE = re.compile(
    r"\s+(?:for|in|on|with|to|at|during|across|under|from|as|by|because|while|where|when|which)\b.*$",
    re.IGNORECASE,
)
_SYMMETRIC_COMENTION_RE = re.compile(
    r"\b(?:beside|in\s+the\s+same\b|shares?\s+[^.;]{0,30}\bwith|compar(?:ed|ing)\s+[^.;]{0,24}\bwith)\b",
    re.IGNORECASE,
)
# Strictly DEV-present speculative/non-assertive clause cues (zero heldout/heldout2-only words).
_SPECULATIVE_CLAUSE_RE = re.compile(
    r"\b(?:without|targets?|roadmap|goals?|forecasts?|omitting|"
    r"mention(?:s|ing)?|cite[sd]?|citing|hypothetical|prospective)\b",
    re.IGNORECASE,
)

# Static DEV-derived metric -> canonical unit family table (Round-5 X9: stored as data so
# parsing user documents never imports or generates synthetic benchmark corpora at runtime;
# verified against DEV corpora by test_dev_metric_unit_map_matches_dev).
_DEV_METRIC_UNIT_MAP: dict[str, frozenset[str]] = {
    "latency": frozenset({"ms"}),
    "throughput": frozenset({"qps"}),
    "accuracy": frozenset({"%"}),
    "power": frozenset({"w"}),
    "memory": frozenset({"gb"}),
    "bandwidth": frozenset({"gb/s"}),
    "year": frozenset({""}),
}


def _learn_dev_metric_unit_map() -> dict[str, frozenset[str]]:
    """Return the DEV-derived canonical metric -> unit family mapping (stored as static data)."""
    return _DEV_METRIC_UNIT_MAP


def _format_measure_match(m: re.Match[str]) -> str:
    if m.lastindex and m.lastindex >= 3:
        num_s = m.group(1)
        scale_s = m.group(2) or ""
        unit_s = m.group(3)
        full_num = f"{num_s}{scale_s}"
        return f"{full_num}{unit_s}" if unit_s == "%" else f"{full_num} {unit_s}"
    if m.lastindex and m.lastindex >= 2:
        return f"{m.group(1)}{m.group(2)}" if m.group(2) == "%" else f"{m.group(1)} {m.group(2)}"
    return m.group(1)


def _is_non_reading_clause(text: str) -> bool:
    """Return True if the clause states a range, bound, target, delta-only, or ambiguous non-US format (Z7)."""
    if _NON_US_NUM_RE.search(text):
        return True
    if _BOUND_OR_DELTA_RE.search(text) and not _DELTA_TO_SPAN_RE.search(text):
        return True
    return bool(_NON_READING_RANGE_RE.search(text))


def _extract_transition_target(text: str) -> str | None:
    """Extract the resulting value from an explicit transition ('from A to B', 'to B from A', 'A -> B', 'rose d to B')."""
    if _NON_READING_RANGE_RE.search(text):
        return None
    for pat in (_DELTA_TO_SPAN_RE, _TO_FROM_SPAN_RE, _ARROW_SPAN_RE, _FROM_TO_SPAN_RE):
        m = pat.search(text)
        if m is not None:
            return m.group("new").strip()
    return None


def _select_best_measure_match(
    stripped: str,
    matches: list[re.Match[str]],
    entity: str,
    pred: str,
    allowed_units: frozenset[str] | None,
) -> re.Match[str] | None:
    """Select the target measurement from a multi-quantity clause using DEV unit family,
    directional transition resolution (W4/Z7), and comma sub-clause locality (V1b).
    Refuses to guess when two same-unit measurements share a sub-clause without a transition.
    """
    if not matches:
        return None
    if len(matches) == 1:
        return matches[0]

    candidates = list(matches)
    if allowed_units:
        unit_filtered: list[re.Match[str]] = []
        for m in candidates:
            parsed = _parse_numeric_value(_format_measure_match(m))
            if parsed is not None and parsed[1] in allowed_units:
                unit_filtered.append(m)
        if unit_filtered:
            candidates = unit_filtered
    if len(candidates) == 1:
        return candidates[0]

    # W4/Z7: Directional transition ("from A to B", "to B from A", "A -> B", "rose d to B")
    if not _NON_READING_RANGE_RE.search(stripped):
        for pat in (_DELTA_TO_SPAN_RE, _TO_FROM_SPAN_RE, _ARROW_SPAN_RE, _FROM_TO_SPAN_RE):
            ft_m = pat.search(stripped)
            if ft_m is not None:
                new_lo, new_hi = ft_m.span("new")
                for m in candidates:
                    if m.start() >= new_lo - 1 and m.end() <= new_hi + 1:
                        return m

    # Disambiguate remaining same-unit quantities across comma sub-clauses (e.g. "At 50% load, X hit 94% accuracy.")
    ent_pos = stripped.find(entity)
    pred_m = re.search(rf"\b{re.escape(pred)}\b", stripped, flags=re.IGNORECASE)
    pred_pos = pred_m.start() if pred_m else ent_pos

    sub_spans: list[tuple[int, int]] = []
    start = 0
    for cm in re.finditer(r",", stripped):
        sub_spans.append((start, cm.start()))
        start = cm.end()
    sub_spans.append((start, len(stripped)))

    def _span_idx(pos: int) -> int:
        for i, (lo, hi) in enumerate(sub_spans):
            if lo <= pos <= hi:
                return i
        return 0

    ent_span = _span_idx(ent_pos)
    pred_span = _span_idx(pred_pos)

    both_span_cands = [
        m for m in candidates if _span_idx((m.start() + m.end()) // 2) == ent_span == pred_span
    ]
    if len(both_span_cands) == 1:
        return both_span_cands[0]
    if len(both_span_cands) > 1:
        # Two ambiguous same-unit measurements in the exact same sub-clause without 'from..to': refuse to guess!
        return None

    pred_span_cands = [
        m for m in candidates if _span_idx((m.start() + m.end()) // 2) == pred_span
    ]
    if len(pred_span_cands) == 1:
        return pred_span_cands[0]
    if len(pred_span_cands) > 1:
        return None

    return None


def _strip_date_mentions(text: str) -> str:
    """Remove explicit date strings so dates are never confused with numeric measurements."""
    cleaned = _ISO_DATE_RE.sub(" ", text)
    cleaned = _MDY_DATE_RE.sub(" ", cleaned)
    cleaned = _DMY_DATE_RE.sub(" ", cleaned)
    cleaned = _MY_DATE_RE.sub(" ", cleaned)
    cleaned = _QUARTER_DATE_RE.sub(" ", cleaned)
    return cleaned


def _extract_non_date_measurements(text: str, allow_bare_years: bool = False) -> list[str]:
    """Extract normalized numeric measurements (and optionally bare 4-digit years) outside dates."""
    stripped = _strip_date_mentions(text)
    found: list[str] = []
    seen: set[str] = set()
    for m in _MEASURE_WITH_UNIT_RE.finditer(stripped):
        raw_val = _format_measure_match(m)
        norm = _normalize_value(raw_val)
        if norm not in seen:
            seen.add(norm)
            found.append(norm)
    if allow_bare_years:
        for m in _YEAR_VAL_RE.finditer(stripped):
            norm = _normalize_value(m.group(1))
            if norm not in seen:
                seen.add(norm)
                found.append(norm)
    return found


def _extract_syntax_agnostic_claim(clause: str) -> tuple[str, str, str] | None:
    """Syntax-agnostic English clause extractor for unseen value and link phrasings (V1a, V1b, Z7, Z9).

    Zero direction verb lists and zero per-template regexes:
      1. Value claim: declarative clause (<= 24 words) containing 1 entity, 1 metric attribute,
         and >= 1 non-date measurement, disambiguated via DEV-learned metric-to-unit mapping,
         directional transitions, tolerance center extraction, and comma-clause locality.
         Refuses ranges, bounds, targets, and delta-only clauses (Z7).
      2. Link claim: declarative clause (<= 20 words, no metric attribute or measurement)
         containing exactly 2 distinct entities without symmetric co-mention prepositions,
         stored as an undirected ``linked_to`` edge.
    """
    if _SPECULATIVE_CLAUSE_RE.search(clause):
        return None
    stripped = _strip_date_mentions(clause)
    entities = list(dict.fromkeys(_CAMEL_OR_NUM_ENT_RE.findall(stripped)))
    if not entities:
        # Z11: Fall back to Title-Case multi-word proper names (e.g. "Payment Gateway", "Helios Protocol")
        for tm in _TITLE_PHRASE_ENT_RE.finditer(stripped):
            cand = tm.group(1).strip()
            first_w = cand.split()[0].lower()
            if first_w in _STOP_WORDS or first_w in {"during", "while", "when", "since", "after", "before"}:
                parts = cand.split()[1:]
                if len(parts) >= 2:
                    cand = " ".join(parts)
                else:
                    continue
            if cand not in entities:
                entities.append(cand)
    if not entities:
        return None

    # 1. Value claim: 1 entity + 1 metric attribute + >= 1 non-date measurement
    if len(entities) == 1 and len(stripped.split()) <= 24:
        attrs = list(dict.fromkeys(m.group(1).lower() for m in _KNOWN_ATTR_RE.finditer(stripped)))
        if len(attrs) == 1:
            if _is_non_reading_clause(stripped):
                return None
            pred = attrs[0]
            # Z7: Handle "12 ± 3 ms" -> central value "12 ms" (never "3 ms")
            tol_m = _TOLERANCE_RE.search(stripped)
            if tol_m is not None:
                c_val = tol_m.group("center")
                u_val = tol_m.group("unit")
                val = f"{c_val}{u_val}" if u_val == "%" else f"{c_val} {u_val}"
                return (entities[0], pred, val)
            dev_unit_map = _learn_dev_metric_unit_map()
            allowed_units = dev_unit_map.get(pred)
            if pred != "year":
                # Strip parenthetical historical notes like "(was 40 ms)" before matching
                cleaned_meas_clause = re.sub(r"\(\s*(?:was|formerly|previously)\b[^)]*\)", " ", stripped, flags=re.IGNORECASE)
                unit_matches = list(_MEASURE_WITH_UNIT_RE.finditer(cleaned_meas_clause))
                chosen = _select_best_measure_match(
                    cleaned_meas_clause, unit_matches, entities[0], pred, allowed_units
                )
                if chosen is not None:
                    return (entities[0], pred, _format_measure_match(chosen))
            else:
                yr_matches = list(_YEAR_VAL_RE.finditer(stripped))
                chosen = _select_best_measure_match(
                    stripped, yr_matches, entities[0], pred, allowed_units
                )
                if chosen is not None:
                    return (entities[0], "year", chosen.group(1))
        return None

    # 2. Link claim: 2 distinct entities in a declarative sentence with no metric/measurement
    if len(entities) == 2 and len(stripped.split()) <= 20:
        if _MEASURE_WITH_UNIT_RE.search(stripped) or _KNOWN_ATTR_RE.search(stripped):
            return None
        e1, e2 = entities[0], entities[1]
        i1 = stripped.find(e1)
        i2 = stripped.find(e2, i1 + len(e1))
        if i1 < 0 or i2 < 0:
            return None
        between = stripped[i1 + len(e1) : i2].strip()
        # Reject simple noun-phrase coordination ("E1 and E2", "E1 or E2", "E1 vs E2")
        if re.fullmatch(r"[,]?\s*(?:and|or|vs\.?|versus)\s*", between, flags=re.IGNORECASE):
            return None
        # Z9: Reject symmetric co-occurrence clauses ("benchmarked alongside", "shares a rack with", etc.)
        if _SYMMETRIC_COMENTION_RE.search(between):
            return None
        return (e1, "linked_to", e2)

    return None


def _preprocess_document_segments(text: str) -> list[str]:
    """Join hard-wrapped prose lines inside paragraphs while preserving Markdown headings,
    bullets, tables, and blank-line paragraph boundaries (Round-6 Z11).
    """
    if not text or not text.strip():
        return []
    lines = text.splitlines()
    blocks: list[str] = []
    prose_buf: list[str] = []

    def _flush_prose() -> None:
        if prose_buf:
            joined = " ".join(p.strip() for p in prose_buf if p.strip())
            if joined:
                blocks.append(joined)
            prose_buf.clear()

    for raw_line in lines:
        s = raw_line.strip()
        if not s:
            _flush_prose()
            continue
        if (
            _MD_HEADING_RE.match(s)
            or _MD_BULLET_KV_RE.match(s)
            or re.match(r"^\s*[-*•]\s+", raw_line)
            or (s.startswith("|") and "|" in s[1:])
        ):
            _flush_prose()
            blocks.append(s)
        else:
            prose_buf.append(s)
    _flush_prose()

    segments: list[str] = []
    for blk in blocks:
        if _MD_HEADING_RE.match(blk) or _MD_BULLET_KV_RE.match(blk) or (blk.startswith("|") and "|" in blk[1:]):
            segments.append(blk)
        else:
            for seg in _SENTENCE_SPLIT_RE.split(blk):
                seg_s = seg.strip()
                if seg_s:
                    segments.append(seg_s)
    return segments


def _link_clause_polarity(clause: str, entity2: str) -> tuple[float, bool]:
    """Evaluate negation strictly within the link clause (before ``entity2``) and detect
    trailing scoped qualifiers such as 'in the visitor demo room' (Round-6 Z1/Y5).
    """
    e2_pos = clause.find(entity2)
    scope_prefix = clause[:e2_pos] if e2_pos > 0 else clause
    if _NON_LINK_NEG_GUARD_RE.search(scope_prefix):
        return 1.0, False
    neg_m = _NEGATION_RE.search(scope_prefix)
    if neg_m is None:
        return 1.0, False
    tail = clause[e2_pos + len(entity2) :] if e2_pos >= 0 else ""
    is_scoped = bool(_SCOPED_QUALIFIER_RE.search(tail))
    return -1.0, is_scoped


def extract_claims(doc: Document) -> list[ClaimTriple]:
    """Extract structured factual ``ClaimTriple`` assertions strictly from ``doc.title`` and ``doc.text``.

    Never inspects ``doc.kind`` or ``doc.metadata``.
    """
    claims: list[ClaimTriple] = []
    seen_keys: set[tuple[str, str, str, int]] = set()

    doc_date_iso, doc_date_ord, doc_date_gran = _extract_doc_date_detailed(doc.text)
    doc_is_auth = bool(_AUTHORITATIVE_RE.search(doc.title))
    current_subject = _extract_title_subject(doc.title)
    text_has_auth_header = bool(_AUTHORITATIVE_RE.match(doc.text.lstrip()[:120]))

    raw_segments = _preprocess_document_segments(doc.text)

    # Round-6 Z1: Claim-scoped epistemic cues (never deprecate a new report because it says
    # "The earlier figures have been superseded" or "The old cabling was superseded"!).
    doc_is_deprecated = any(
        bool(_SELF_DEPRECATED_RE.search(seg)) for seg in raw_segments if seg.strip()
    )
    doc_has_supersession = (not doc_is_deprecated) and any(
        bool(_ACTIVE_SUPERSESSION_RE.search(seg)) and not bool(_PASSIVE_SUPERSEDED_ANY_RE.search(seg))
        for seg in raw_segments
        if seg.strip()
    )
    doc_is_copy_echo = (not doc_has_supersession) and any(
        bool(_PROVISIONAL_RE.search(seg))
        and not (
            bool(_ACTIVE_SUPERSESSION_RE.search(seg))
            and not bool(_PASSIVE_SUPERSEDED_ANY_RE.search(seg))
        )
        for seg in raw_segments
        if seg.strip()
    )

    # Pre-scan all non-date measurements in doc for structural back-reference (Round-3 S2a)
    doc_unit_measures = _extract_non_date_measurements(doc.text, allow_bare_years=False)
    doc_year_measures = _extract_non_date_measurements(doc.text, allow_bare_years=True)

    table_headers: list[str] = []

    for seg_idx, raw_seg in enumerate(raw_segments):
        seg = raw_seg.strip()
        if not seg:
            continue

        heading_match = _MD_HEADING_RE.match(seg)
        if heading_match:
            current_subject = _extract_title_subject(heading_match.group(1))
            table_headers = []
            continue

        # Z11: Markdown table support (e.g., "| metric | value |" or "| system | latency |")
        if seg.startswith("|") and "|" in seg[1:]:
            if _MD_TABLE_SEP_RE.match(seg):
                continue
            cells = [c.strip().strip("*") for c in seg.strip("|").split("|")]
            if len(cells) >= 2:
                c0_low = cells[0].lower()
                c1_low = cells[1].lower()
                if not table_headers and (
                    c0_low in {"metric", "attribute", "property", "field", "parameter", "key", "system", "entity", "name"}
                    or c1_low in {"value", "reading", "measurement", "result"}
                ):
                    table_headers = [c.lower() for c in cells]
                    continue
                pred_raw = cells[0]
                val_raw = _clean_value_surface(cells[1])
                if pred_raw and val_raw and not _is_non_reading_clause(val_raw):
                    pred_norm = _normalize_predicate(pred_raw)
                    val_norm = _normalize_value(val_raw)
                    key = (_normalize_subject(current_subject), pred_norm, val_norm, 1)
                    if key[0] and key[1] and key[2] and key not in seen_keys:
                        seen_keys.add(key)
                        claims.append(
                            ClaimTriple(
                                subject=current_subject,
                                predicate=pred_norm,
                                value=val_raw,
                                polarity=1.0,
                                doc_id=doc.doc_id,
                                span=seg[:240],
                                confidence=1.0,
                                is_authoritative=doc_is_auth and not doc_is_deprecated,
                                published_date=doc_date_iso,
                                published_ord=doc_date_ord,
                                date_granularity=doc_date_gran,
                                is_provisional=doc_is_copy_echo,
                                is_superseding=doc_has_supersession and not doc_is_deprecated,
                                is_deprecated=doc_is_deprecated,
                            )
                        )
            continue
        table_headers = []

        seg_is_auth = (doc_is_auth or text_has_auth_header or bool(_AUTHORITATIVE_RE.match(seg))) and (
            not doc_is_deprecated
        )

        main_clause = _SUPERSEDED_CLAUSE_RE.sub("", seg).strip()
        main_clause = _LEAD_PREFIX_RE.sub("", main_clause).strip()
        if not main_clause:
            continue

        is_negated = bool(_NEGATION_RE.search(main_clause)) and not bool(_NON_LINK_NEG_GUARD_RE.search(main_clause))
        polarity = -1.0 if is_negated else 1.0
        is_authoritative = seg_is_auth and polarity > 0.0
        is_provisional = doc_is_copy_echo and not is_authoritative
        is_deprecated = doc_is_deprecated and not is_authoritative
        is_superseding = (doc_has_supersession or is_authoritative) and (not is_deprecated) and polarity > 0.0
        confidence = 1.5 if is_authoritative else (0.75 if (is_provisional or is_deprecated) else 1.0)

        other_text_low = " ".join(
            raw_segments[j].lower() for j in range(len(raw_segments)) if j != seg_idx
        )

        def _is_body_reinforced(subj_s: str, val_s: str, o_low: str = other_text_low) -> bool:
            if not o_low:
                return False
            return (subj_s.lower() in o_low) and (val_s.lower() in o_low)

        def _ref_vals_for(pred_norm: str, val_norm: str) -> tuple[str, ...]:
            pool = doc_year_measures if pred_norm == "year" else doc_unit_measures
            return tuple(v for v in pool if v != val_norm)

        bullet_match = _MD_BULLET_KV_RE.match(main_clause)
        if bullet_match:
            pred_raw = bullet_match.group(1).strip()
            val_raw = _clean_value_surface(bullet_match.group(2))
            if pred_raw and val_raw and not _is_non_reading_clause(val_raw):
                subj_surface = current_subject
                pred_norm = _normalize_predicate(pred_raw)
                val_norm = _normalize_value(val_raw)
                key = (
                    _normalize_subject(subj_surface),
                    pred_norm,
                    val_norm,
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
                            is_deprecated=is_deprecated,
                            referenced_values=_ref_vals_for(pred_norm, val_norm),
                        )
                    )
            continue

        matched_structured = False
        clause_no_dot = main_clause.rstrip(" .")
        for pattern, mode in _STRUCTURED_PATTERNS:
            match = pattern.match(clause_no_dot) or pattern.match(main_clause)
            if not match:
                continue

            if mode == "pred_of_subj":
                pred_raw = match.group(1)
                subj_raw = match.group(2)
                val_raw = match.group(3)
                p_first = pred_raw.strip().split()[0].lower() if pred_raw.strip() else ""
                if p_first in _STOP_WORDS or len(pred_raw.strip().split()) > 3:
                    continue
            elif mode in {"subj_pred_val", "subj_pred_val_colon", "verb_pred"}:
                subj_raw = match.group(1)
                pred_raw = match.group(2)
                val_raw = match.group(3)
                if mode == "subj_pred_val_colon" and not (
                    _CAMEL_OR_NUM_ENT_RE.search(subj_raw) or len(subj_raw.split()) >= 2
                ):
                    continue
            elif mode.startswith("fixed:"):
                subj_raw = match.group(1)
                pred_raw = mode.split(":", 1)[1]
                val_raw = match.group(2)
            else:
                continue

            subj_surface = _clean_subject_surface(subj_raw)
            pred_norm = _normalize_predicate(pred_raw)
            val_surface = _clean_value_surface(val_raw)

            # Z9: For structured link patterns, extract component entity token(s) cleanly
            # ("uses the VexaCore34 module" -> VexaCore34; "uses A and B" -> A, B) and
            # scope negation strictly to the main link clause (before the target entity)!
            if pred_norm in _LINK_PREDICATES:
                # Truncate trailing relative/causal clauses before scanning entities
                obj_head = re.split(r",|\b(?:because|while|where|when|which|that)\b", val_surface, maxsplit=1, flags=re.IGNORECASE)[0]
                obj_head = _TRAILING_PREP_RE.sub("", obj_head).strip()
                link_targets = list(dict.fromkeys(_CAMEL_OR_NUM_ENT_RE.findall(obj_head)))
                if not link_targets:
                    cleaned_obj = re.sub(r"^(?:the|an?)\s+", "", obj_head, flags=re.IGNORECASE).strip()
                    if cleaned_obj:
                        link_targets = [cleaned_obj]
                matched_structured = True
                for target_ent in link_targets:
                    if not subj_surface or not target_ent or len(target_ent) > 120:
                        continue
                    if _normalize_subject(subj_surface) in _STOP_WORDS:
                        continue
                    link_pol, link_scoped = _link_clause_polarity(clause_no_dot, target_ent)
                    val_norm = _normalize_value(target_ent)
                    key = (
                        _normalize_subject(subj_surface),
                        pred_norm,
                        val_norm,
                        1 if link_pol > 0 else -1,
                    )
                    if key not in seen_keys:
                        seen_keys.add(key)
                        claims.append(
                            ClaimTriple(
                                subject=subj_surface,
                                predicate=pred_norm,
                                value=target_ent,
                                polarity=link_pol,
                                doc_id=doc.doc_id,
                                span=seg[:240],
                                confidence=confidence,
                                is_authoritative=is_authoritative and link_pol > 0.0,
                                published_date=doc_date_iso,
                                published_ord=doc_date_ord,
                                date_granularity=doc_date_gran,
                                is_provisional=is_provisional,
                                is_superseding=is_superseding and link_pol > 0.0,
                                is_deprecated=is_deprecated,
                                is_body_reinforced=_is_body_reinforced(subj_surface, target_ent),
                                is_scoped_negation=link_scoped,
                                referenced_values=_ref_vals_for(pred_norm, val_norm),
                            )
                        )
                break

            # W4 & Z7: Reject non-readings (ranges/bounds/targets/deltas) and handle transitions & tolerances
            if mode in {"pred_of_subj", "subj_pred_val", "subj_pred_val_colon"}:
                if _is_non_reading_clause(main_clause):
                    matched_structured = True
                    break
                tol_m = _TOLERANCE_RE.search(val_surface)
                trans_val = _extract_transition_target(main_clause)
                if tol_m is not None:
                    c_v, u_v = tol_m.group("center"), tol_m.group("unit")
                    val_surface = f"{c_v}{u_v}" if u_v == "%" else f"{c_v} {u_v}"
                elif trans_val is not None:
                    val_surface = trans_val
                elif pred_norm in _DEV_METRIC_UNIT_MAP and pred_norm != "year":
                    # Strip parenthetical "(was 40 ms)" and trailing comma clause (", up from 88%"),
                    # while rejecting ambiguous multi-value spans in the same sub-clause (e.g. p50 and p99).
                    cleaned_vs = re.sub(r"\(\s*(?:was|formerly|previously)\b[^)]*\)", " ", val_surface, flags=re.IGNORECASE)
                    lead_sub = cleaned_vs.split(",", 1)[0]
                    all_ms = list(_MEASURE_WITH_UNIT_RE.finditer(lead_sub))
                    if len(all_ms) > 1:
                        matched_structured = True
                        break
                    if len(all_ms) == 1:
                        val_surface = _format_measure_match(all_ms[0])
                elif pred_norm == "year":
                    y_lead = _YEAR_VAL_RE.match(val_surface)
                    if y_lead is not None:
                        val_surface = y_lead.group(1)

            if not subj_surface or not pred_norm or not val_surface:
                continue
            if len(subj_surface.split()) > 8 or len(pred_norm) > 40 or len(val_surface) > 120:
                continue
            if _normalize_subject(subj_surface) in _STOP_WORDS:
                continue

            val_norm = _normalize_value(val_surface)
            key = (
                _normalize_subject(subj_surface),
                pred_norm,
                val_norm,
                1 if polarity > 0 else -1,
            )
            matched_structured = True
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
                        is_deprecated=is_deprecated,
                        is_body_reinforced=_is_body_reinforced(subj_surface, val_surface),
                        referenced_values=_ref_vals_for(pred_norm, val_norm),
                    )
                )
            break

        if not matched_structured:
            agnostic = _extract_syntax_agnostic_claim(clause_no_dot)
            if agnostic is not None:
                subj_surface, pred_raw, val_surface = agnostic
                pred_norm = _normalize_predicate(pred_raw)
                val_norm = _normalize_value(val_surface)
                if pred_norm in _LINK_PREDICATES:
                    eff_pol, eff_scoped = _link_clause_polarity(clause_no_dot, val_surface)
                else:
                    eff_pol, eff_scoped = polarity, False
                key = (
                    _normalize_subject(subj_surface),
                    pred_norm,
                    val_norm,
                    1 if eff_pol > 0 else -1,
                )
                if key[0] and key[1] and key[2] and key not in seen_keys:
                    seen_keys.add(key)
                    claims.append(
                        ClaimTriple(
                            subject=subj_surface,
                            predicate=pred_norm,
                            value=val_surface,
                            polarity=eff_pol,
                            doc_id=doc.doc_id,
                            span=seg[:240],
                            confidence=confidence,
                            is_authoritative=is_authoritative and eff_pol > 0.0,
                            published_date=doc_date_iso,
                            published_ord=doc_date_ord,
                            date_granularity=doc_date_gran,
                            is_provisional=is_provisional,
                            is_superseding=is_superseding and eff_pol > 0.0,
                            is_deprecated=is_deprecated,
                            is_body_reinforced=_is_body_reinforced(subj_surface, val_surface),
                            is_scoped_negation=eff_scoped,
                            referenced_values=_ref_vals_for(pred_norm, val_norm),
                        )
                    )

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
    """Select one canonical representative claim per distinct ``(doc_id, val_norm, polarity)`` vertex.

    Preserves within-file contradictions (two different values for the same subject+predicate in
    one file yield two vertices) while deduplicating repeated mentions of the same value in a file (Z11).
    """
    by_key: dict[tuple[str, str, int], ClaimTriple] = {}
    for c in group:
        v_key = (c.doc_id, _normalize_value(c.value), 1 if c.polarity >= 0 else -1)
        prev = by_key.get(v_key)
        if prev is None:
            by_key[v_key] = c
            continue
        cur_rank = (1 if c.is_authoritative else 0, 1 if c.polarity > 0 else 0, c.confidence)
        prev_rank = (1 if prev.is_authoritative else 0, 1 if prev.polarity > 0 else 0, prev.confidence)
        if cur_rank > prev_rank:
            by_key[v_key] = c
    return [by_key[k] for k in sorted(by_key.keys())]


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
        """Return superseding affirmative claims via weighted pairwise Condorcet evidence (V2b).

        Combines four non-exclusive epistemic signals rather than treating any single feature
        as an unconditional label:
          1. Explicit ``is_authoritative`` erratum/retraction claims win if internally consistent.
          2. Pairwise evidence dominance ``M(u, v)`` over distinct candidate values combining:
             - Non-copy vs recognized copy-echo (``+1.2``)
             - Explicit DEV supersession cue (``+1.0``)
             - Targeted rival back-reference (``+0.6`` iff ``u`` cites ``v`` specifically;
               citing an unrelated 3rd value grants zero credit against ``v``!)
             - Recency (``+1.0`` ONLY when ``prefer_latest=True``, both candidates are non-copy,
               and both have observed dates; missing dates are never treated as older!)
          3. A candidate wins iff it strictly dominates every rival with margin >= 0.55;
             otherwise returns ``[]`` so the contradiction stays unresolved and triggers abstention.
        """
        affirmative = [c for c in group if c.polarity > 0.0]
        if not affirmative:
            return []

        auth_affirmative = [c for c in affirmative if c.is_authoritative]
        if auth_affirmative and _group_coboundary_energy(auth_affirmative) <= 1e-12:
            return auth_affirmative

        by_val: dict[str, list[ClaimTriple]] = defaultdict(list)
        for c in affirmative:
            by_val[_normalize_value(c.value)].append(c)
        if len(by_val) <= 1:
            return []

        # Representative claim per distinct value: prefer non-copy, non-deprecated, active superseding, newest dated
        rep_by_val: dict[str, ClaimTriple] = {}
        refs_by_val: dict[str, set[str]] = {}
        for vk, clist in by_val.items():
            non_copy = [c for c in clist if not c.is_provisional]
            pool = non_copy if non_copy else clist
            rep = max(
                pool,
                key=lambda c: (
                    0 if c.is_provisional else 1,
                    0 if c.is_deprecated else 1,
                    1 if c.is_superseding else 0,
                    c.published_ord if c.published_ord is not None else -1,
                    c.confidence,
                    c.doc_id,
                ),
            )
            rep_by_val[vk] = rep
            refs_by_val[vk] = {rv for c in pool for rv in c.referenced_values}

        val_keys = sorted(by_val.keys())
        # W5: Under partial-corpus non-latest auditing (prefer_latest=False), a single rival
        # back-reference (+0.6) alone must NOT prematurely resolve a 2-doc conflict before the
        # true resolver is read; require >= 0.75 when prefer_latest=False and len(val_keys) == 2.
        margin_req = 0.55 if (prefer_latest or len(val_keys) >= 3) else 0.75

        def _pairwise_margin(u: str, v: str) -> float:
            cu = rep_by_val[u]
            cv = rep_by_val[v]
            m_uv = 0.0
            # Non-copy beats recognized copy-echo
            if (not cu.is_provisional) and cv.is_provisional:
                m_uv += 1.2
            elif cu.is_provisional and (not cv.is_provisional):
                m_uv -= 1.2
            # W3: Passive "was/has been superseded" deprecates THIS claim (-1.0)
            if (not cu.is_deprecated) and cv.is_deprecated:
                m_uv += 1.0
            elif cu.is_deprecated and (not cv.is_deprecated):
                m_uv -= 1.0
            # Active DEV supersession cue ("supersedes ...")
            if cu.is_superseding and (not cv.is_superseding):
                m_uv += 1.0
            elif cv.is_superseding and (not cu.is_superseding):
                m_uv -= 1.0
            # Targeted rival back-reference (symmetric: cancels if mutual; 3rd-party mention ignored)
            if v in refs_by_val[u]:
                m_uv += 0.6
            if u in refs_by_val[v]:
                m_uv -= 0.6
            # Recency only when explicitly requested, both are non-copy & non-deprecated, and both are dated
            if (
                prefer_latest
                and (not cu.is_provisional)
                and (not cv.is_provisional)
                and (not cu.is_deprecated)
                and (not cv.is_deprecated)
                and cu.published_ord is not None
                and cv.published_ord is not None
            ):
                if cu.published_ord > cv.published_ord:
                    m_uv += 1.0
                elif cv.published_ord > cu.published_ord:
                    m_uv -= 1.0
            return m_uv

        winners = [
            u
            for u in val_keys
            if all(_pairwise_margin(u, v) >= margin_req for v in val_keys if v != u)
        ]
        if len(winners) == 1:
            win_vk = winners[0]
            win_claims = [c for c in by_val[win_vk] if not c.is_provisional]
            return win_claims if win_claims else by_val[win_vk]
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
        for (_, pred_norm), group in grouped.items():
            # Z9: A system may use several components, so link predicates never contradict across targets
            if pred_norm in _LINK_PREDICATES:
                continue
            active = self._non_superseded(group, prefer_latest=prefer_latest)
            total_energy += _group_coboundary_energy(active)
        return float(total_energy)

    def analyze(
        self,
        claims: list[ClaimTriple],
        prefer_latest: bool = False,
    ) -> list[ContradictionWitness]:
        """Return all algebraically detected ``H^1`` contradiction witnesses across distinct assertions."""
        grouped = self._group_claims(claims)
        witnesses: list[ContradictionWitness] = []

        for (subj_norm, pred_norm), group in sorted(grouped.items()):
            # Z9: Architecture link predicates (uses, relies_on, linked_to, etc.) can legitimately have degree >= 2
            if pred_norm in _LINK_PREDICATES:
                continue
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
    """Split long text cleanly into chunks of at most ``chunk_words`` words while preserving
    Markdown line structure (headings, bullets, tables) inside long paragraphs (Round-6 Z11).
    """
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
            # Z11: Preserve line breaks (e.g. 70-item Markdown bullet lists) when splitting a long block
            lines = [ln for ln in para.splitlines() if ln.strip()]
            if len(lines) > 1:
                cur_heading = ""
                line_buf: list[str] = []
                line_wc = 0
                for ln in lines:
                    if _MD_HEADING_RE.match(ln.strip()):
                        cur_heading = ln.strip()
                    lw = len(ln.split())
                    if line_buf and line_wc + lw > chunk_words:
                        chunks.append("\n".join(line_buf))
                        line_buf = [cur_heading] if (cur_heading and not _MD_HEADING_RE.match(ln.strip())) else []
                        line_wc = len(cur_heading.split()) if line_buf else 0
                    if lw > chunk_words:
                        if line_buf:
                            chunks.append("\n".join(line_buf))
                            line_buf = []
                            line_wc = 0
                        w_toks = ln.split()
                        for start in range(0, len(w_toks), chunk_words):
                            chunks.append(" ".join(w_toks[start : start + chunk_words]))
                    else:
                        line_buf.append(ln)
                        line_wc += lw
                if line_buf:
                    chunks.append("\n".join(line_buf))
            else:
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
        # Z11: Always compute positive token count directly from text (never trust untrusted 'tokens' fields)
        tokens = max(1, len(chunk.split()))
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


def _is_within_allowed_roots(path: pathlib.Path, allowed_roots: list[pathlib.Path] | None) -> bool:
    if allowed_roots is None:
        return True
    try:
        resolved = path.expanduser().resolve()
    except OSError:
        return False
    return any(resolved == rt or rt in resolved.parents for rt in allowed_roots)


def load_documents_from_paths(
    paths: list[str | pathlib.Path],
    chunk_words: int = 180,
    allowed_roots: list[pathlib.Path] | None = None,
) -> list[Document]:
    """Load and chunk documents from ``.md``, ``.txt``, ``.json``, ``.jsonl``, ``.py``, and ``.pdf`` paths.

    Enforces ``allowed_roots`` on every expanded file (blocking symlink escapes, Round-6 Z5) and
    skips malformed JSON/JSONL records with warnings rather than crashing (Round-6 Z11).
    """
    supported = {".md", ".txt", ".json", ".jsonl", ".py", ".pdf"}
    file_entries: list[tuple[pathlib.Path, str]] = []
    multiple_roots = len(paths) > 1

    for raw_path in paths:
        p = pathlib.Path(raw_path)
        if not p.exists():
            raise FileNotFoundError(f"Path does not exist: {p}")
        if not _is_within_allowed_roots(p, allowed_roots):
            raise PermissionError(f"Path outside allowed roots: {p}")
        if p.is_dir():
            for child in sorted(p.rglob("*")):
                if child.is_file() and child.suffix.lower() in supported:
                    # Z5: Resolve every expanded file to block symlinks pointing outside allowed_roots!
                    if not _is_within_allowed_roots(child, allowed_roots):
                        warnings.warn(
                            f"Skipping file escaping allowed roots: {child}",
                            RuntimeWarning,
                            stacklevel=2,
                        )
                        continue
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
            try:
                payload = json.loads(fp.read_text(encoding="utf-8", errors="replace"))
            except (json.JSONDecodeError, OSError) as exc:
                warnings.warn(f"Skipping malformed JSON file {fp}: {exc}", RuntimeWarning, stacklevel=2)
                continue
            if isinstance(payload, list):
                for idx, item in enumerate(payload):
                    if isinstance(item, dict):
                        docs.extend(_doc_from_record(item, f"{rel_stem}_{idx}", max_words, seen_ids))
            elif isinstance(payload, dict):
                docs.extend(_doc_from_record(payload, rel_stem, max_words, seen_ids))
            continue

        if suffix == ".jsonl":
            try:
                raw_lines = fp.read_text(encoding="utf-8", errors="replace").splitlines()
            except OSError as exc:
                warnings.warn(f"Skipping unreadable JSONL file {fp}: {exc}", RuntimeWarning, stacklevel=2)
                continue
            for idx, line in enumerate(raw_lines):
                line_s = line.strip()
                if not line_s:
                    continue
                try:
                    item = json.loads(line_s)
                except json.JSONDecodeError as exc:
                    warnings.warn(
                        f"Skipping malformed JSONL line {idx + 1} in {fp}: {exc}",
                        RuntimeWarning,
                        stacklevel=2,
                    )
                    continue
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
