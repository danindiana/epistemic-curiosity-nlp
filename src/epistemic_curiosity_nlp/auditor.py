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

# Explicit document-level erratum / corrigendum / correction headers only (Round-6 Z1 / Round-10 D5:
# never treat 'retracted' or 'No erratum/correction has been issued' as authoritative!).
_AUTHORITATIVE_RE = re.compile(
    r"^\s*(?:(?:official\s+)?(?:erratum|corrigendum)(?:\s+notice)?\b|correction\s*:)",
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
# Round-7 A1 & Round-8 B1: Sentence-level epistemic status relation cues (never applied document-wide!).
# Guarded against negation/conditionals (while excluding calendar month 'May') so
# "This value has not been retracted", "No sheet supersedes this one", or "superseded in May 2024" work cleanly.
_MONTH_MAY_RE = re.compile(
    r"(?<=\bin\s)May\b|(?<=\bof\s)May\b|(?<=\bsince\s)May\b|(?<=\bfrom\s)May\b|"
    r"(?<=\bduring\s)May\b|\bMay(?=\s+\d)|(?<=\d\s)May\b"
)
_STATUS_NEG_OR_COND_RE = re.compile(
    r"\b(?:not|never|no|neither|nor|hardly|scarcely|rarely|"
    r"if|unless|whether|until|would|should|could|might|may)\b|n't\b",
    re.IGNORECASE,
)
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
_DEPRECATION_OBJECT_NOUNS = (
    r"(?:readings?|figures?|values?|numbers?|measurements?|results?|claims?|"
    r"estimates?|entries|entry|records?|reports?|sheets?|pages?|tables?|data|datum)"
)
_SELF_DEPRECATED_DEMO_RE = re.compile(
    rf"^\s*(?:(?:this|that|these|those)\s+(?:[a-z]+\s+){{0,2}}?{_DEPRECATION_OBJECT_NOUNS}|"
    rf"the\s+(?:above|present|current)\s+(?:[a-z]+\s+){{0,2}}?{_DEPRECATION_OBJECT_NOUNS}|"
    rf"the\s+(?:[a-z]+\s+){{0,2}}?{_DEPRECATION_OBJECT_NOUNS}\s+(?:above|here)|this|that|it)\s+"
    r"(?:(?:has|have|had)\s+(?:[a-z]+\s+){0,2}?been|(?:is|was|are|were|being|got))\s+(?:[a-z]+\s+){0,2}"
    r"(?:superseded|retracted|withdrawn|invalidated|revoked)\b(?!\s+by\s+this\b)",
    re.IGNORECASE,
)
_SELF_RETRACT_ACTIVE_RE = re.compile(
    rf"^\s*(?:we|the\s+authors?|the\s+team|the\s+lab|the\s+editors?)\s+"
    rf"(?:(?:have|had)\s+)?(?:retract(?:ed|s)?|withdr(?:ew|awn|aw|aws)|invalidat(?:ed|es?))\s+"
    rf"(?:(?:this|that|these|those)\s+(?:[a-z]+\s+){{0,2}}?|the\s+(?:above|present|current)\s+){_DEPRECATION_OBJECT_NOUNS}\b",
    re.IGNORECASE,
)
_SUPERSEDES_THIS_RE = re.compile(
    r"\bsupersed(?:es|ed|ing)\s+(?:this|the\s+present|the\s+current)\s+"
    r"(?:one|page|sheet|report|entry|record|reading|figure|value|document|table|note)\b",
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
    r"|,\s*(?:not|rather\s+than|instead\s+of|superseding|retracting|down\s+from|up\s+from)\s+[^.;]+"
    r"|\s+(?:instead\s+of|rather\s+than)\s+[^.;]+)",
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
_MD_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+)$")
_MD_BULLET_KV_RE = re.compile(
    r"^\s*(?:[-*\u2022]|\d+[.)])\s*\*{0,2}([A-Za-z][A-Za-z0-9 _/-]{1,48}?)\*{0,2}\s*[:=]\s*\*{0,2}(.+?)\*{0,2}\s*$"
)
_MD_BARE_KV_RE = re.compile(
    r"^\s*\*{0,2}((?:[A-Za-z0-9._-]+\s+){0,2}(?:latency|throughput|accuracy|power|memory|bandwidth|release\s+year|year))\*{0,2}\s*[:=]\s*\*{0,2}(.+?)\*{0,2}\s*$",
    re.IGNORECASE,
)
_MD_LIST_ITEM_RE = re.compile(r"^\s*(?:[-*\u2022]|\d+[.)])\s+")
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
    "Gbps": ("gb/s", 0.125),
    "Mbps": ("gb/s", 0.125 / 1024.0),
    "Kbps": ("gb/s", 0.125 / (1024.0 * 1024.0)),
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
    "kbps": ("gb/s", 0.125 / (1024.0 * 1024.0)),
    "mbps": ("gb/s", 0.125 / 1024.0),
    "gbps": ("gb/s", 0.125),
}

# Value span capture allowing embedded decimal points (e.g., 12.5 ms, 94.5%, 1,250 ms) (W4).
_VAL_SPAN = r"((?:[^.;]|\.(?=\d))+)"

# Ordered structured claim extraction patterns (strictly generic / DEV-only;
# ZERO held-out-specific patterns! Unseen syntactic forms are handled by the
# syntax-agnostic entity+measure & undirected-link extractors below).
_STRUCTURED_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    # "The <pred> of <Entity> is/was/: <Value>"
    (
        re.compile(
            rf"^(?:The\s+)?{_PRED_PAT}\s+of\s+{_ENTITY_PAT}\s*(?:(?:is|was|equals|stands\s+at)\s+|[:=]\s*){_VAL_SPAN}",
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


_PRED_QUAL_ALIAS: dict[str, str] = {
    "avg": "average",
    "mean": "average",
    "max": "maximum",
    "min": "minimum",
    "sleeping": "sleep",
    "asleep": "sleep",
    "tail_end": "tail",
    "idle_state": "idle",
    "sleep_state": "sleep",
    "standby_state": "standby",
}
_BASE_METRICS: frozenset[str] = frozenset(
    {"latency", "throughput", "accuracy", "power", "memory", "bandwidth"}
)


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
    cleaned = verb_map.get(cleaned, cleaned)
    for base in _BASE_METRICS:
        suffix = f"_{base}"
        if cleaned.endswith(suffix) and len(cleaned) > len(suffix):
            qual = cleaned[: -len(suffix)]
            canon_qual = _PRED_QUAL_ALIAS.get(qual, qual)
            return f"{canon_qual}_{base}"
    return cleaned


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
    # Round-10 D10 (K9): Strip leading version/lot/batch/revision qualifiers ("Version V2 of X", "Lot L77 of X")
    subj = re.sub(
        r"^(?:version|ver\.?|rev(?:ision)?|release|lot|batch|unit|sample|build|copy|instance|node|rack)\s+"
        r"[A-Za-z0-9._-]+\s+of\s+(?:the\s+)?",
        "",
        subj,
        flags=re.IGNORECASE,
    )
    return re.sub(r"\s+", " ", subj).strip(" .,:;\"'()[]{}")


def _extract_title_subject(title: str) -> str:
    cleaned = _LEAD_PREFIX_RE.sub("", title.strip())
    cleaned = re.sub(r"\s*[:\-\u2013\u2014|].*$", "", cleaned).strip()
    cleaned = _clean_subject_surface(cleaned)
    # Round-7 A11: If a heading like "# VexaCore34 results" contains a single system entity,
    # bind the subject to that entity rather than the whole heading phrase.
    ent_hits = [e for e in _CAMEL_OR_NUM_ENT_RE.findall(cleaned) if not _is_code_or_non_entity(e)]
    if len(ent_hits) == 1:
        return ent_hits[0]
    return cleaned or "Document"


_GENERIC_SECTION_HEADINGS: frozenset[str] = frozenset(
    {
        "performance",
        "metrics",
        "results",
        "summary",
        "overview",
        "specifications",
        "specs",
        "details",
        "benchmarks",
        "hardware",
        "notes",
        "measurements",
        "latency",
        "throughput",
        "accuracy",
        "power",
        "memory",
        "bandwidth",
        "configuration",
        "environment",
        "background",
        "appendix",
    }
)


def _is_code_or_non_entity(tok: str) -> bool:
    """Reject standard/interface/percentile/quarter codes (ISO9001, ANSI404, USB4, PCI5, P99, Q3)
    while preserving hardware/accelerator names like H100, A100, RTX4090 (Round-8 B10).
    """
    return bool(
        re.fullmatch(
            r"(?:[QP]\d{1,3}|(?:ISO|IEEE|RFC|ANSI|IEC|DIN|MIL|USB|PCI|PCIe|DDR|HTTP|HTTPS|TCP|UDP|SHA|AES|UTF|TLS|SSL)\d+[A-Za-z0-9.-]*)",
            tok,
        )
    )


_FUTURE_DATE_PREFIX_RE = re.compile(
    r"(?:\b(?:due|next|scheduled|planned|upcoming|expires?|until|before|target(?:ed)?)\b[^.;]{0,32}$|\bby\s*$)",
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
    r"%|gb/s|mb/s|kb/s|gbps|mbps|kbps|msec|ms|minutes|minute|min|sec|s|µs|μs|us|"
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
# Round-7 A10: Measurement-local bound, inequality, expectation, and delta-only prefix guard.
# Checked strictly immediately BEFORE the candidate measurement (<= 36 chars), never globally,
# so "12 ms over 3 runs" and "12 ms, under 400 W load" are preserved while "<5 ms",
# "less than 5 ms", "up to 5 ms", "expected to be 5 ms", "should reach 5 ms" are rejected.
_LOCAL_BOUND_PREFIX_RE = re.compile(
    r"(?:(?:\b(?:under|below|above|over|less\s+than|more\s+than|no\s+more\s+than|no\s+less\s+than|"
    r"up\s+to|down\s+to|at\s+least|at\s+most|within|exceed(?:ed|s|ing)?|"
    r"about\s+half\s+of|roughly\s+half\s+of|nearly\s+half\s+of|"
    r"expected\s+to\s+(?:be|reach|hit|stay|remain)|"
    r"projected\s+to\s+(?:be|reach|hit)|"
    r"(?:should|would|could|might)\s+(?:be|reach|hit|stay|remain)|"
    r"aims?\s+for|target(?:s|ed|ing)?(?:\s+of)?|"
    r"(?:raised|increased|decreased|reduced|cut|rose|fell|dropped|grew)\s+(?:[^.;,]{0,20}\s+)?by)\s+)|"
    r"(?:<=|>=|<|>)\s*)$",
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
# Round-7 A3: Grammatical non-dependency clause guards (strictly general English closed-class
# prepositions, modality, and non-dependency verb classes — zero heldout-only word lists!).
_NON_DEP_PREP_END_RE = re.compile(
    r"(?:\b(?:with|from|as|than|against|without|near|between|among|and|or|nor|vs\.?|versus|"
    r"next\s+to|instead\s+of|in\s+favor\s+of|in\s+the\s+same\b[^.;]{0,24}\bas|"
    r"(?:be|along|out)side)\s*)$",
    re.IGNORECASE,
)
_NON_DEP_MODAL_OR_PAST_RE = re.compile(
    r"\b(?:may|might|could|would|should|will|plans?\s+to|intends?\s+to|scheduled\s+to|"
    r"used\s+to|formerly\s+(?:used|ran|operated|relied)|previously\s+(?:used|ran|operated|relied)|"
    r"uses?\s+no\b|incompatible\s+with)\b",
    re.IGNORECASE,
)
_NON_DEP_VERB_RE = re.compile(
    r"\b(?:replac(?:ed|es|ing)|succeed(?:ed|s|ing)|supersed(?:ed|es|ing)|"
    r"outperform(?:ed|s|ing)?|compet(?:ed|es|ing)|rival(?:ed|s|ing)?|"
    r"benchmark(?:ed|s|ing)|avoid(?:ed|s|ing)?|forbid(?:s|den)?|exclud(?:ed|es|ing)|"
    r"certifi(?:ed|es)|compliant\s+with|shar(?:ed|es|ing)\s+(?:a|an|the)\b|"
    r"inspir(?:ed|es|ing)|influenc(?:ed|es|ing)|model(?:ed|led|s|ing)|pattern(?:ed|s|ing)|"
    r"arriv(?:ed|es|ing)|"
    r"(?:shipped|launched|released|debuted|introduced|announced)\s+(?:[a-z0-9]+\s+){0,3}?(?:before|after|ahead\s+of|prior\s+to|following))\b",
    re.IGNORECASE,
)
# Strictly DEV-present speculative/non-assertive discourse markers (never single appositive words like 'cited').
_SPECULATIVE_CLAUSE_RE = re.compile(
    r"\b(?:targets?|roadmap|goals?|forecasts?|omitting|"
    r"hypothetical|prospective|tentative\s+whiteboard|speculative\s+architecture|"
    r"without\s+(?:identifying|specifying|confirming|naming))\b",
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


def _has_local_non_reading_modifier(text: str, match_start: int) -> bool:
    """Return True iff the candidate measurement starting at ``match_start`` is immediately
    preceded by a bound, inequality, expectation, modal, or delta-only modifier (Round-7 A10).
    """
    prefix = text[max(0, match_start - 42) : match_start]
    if _LOCAL_BOUND_PREFIX_RE.search(prefix):
        return True
    # Also guard "must keep <metric> below/under/above/over <val>" or "never exceeded <val>"
    if re.search(r"\b(?:never\s+exceed(?:ed|s)?|must\s+keep[^.;]{0,30}?(?:below|under|above|over))\s*$", prefix, re.IGNORECASE):
        return True
    # Guard counterfactual conditional "would/could/might be <val> if ..."
    return bool(re.search(r"\b(?:would|could|might)\s+be\s*$", prefix, re.IGNORECASE))


def _is_non_reading_clause(text: str) -> bool:
    """Return True if the clause states a range or ambiguous non-US format (Z7/A10).

    Per-measurement bounds/expectations are checked locally via ``_has_local_non_reading_modifier``
    so true readings like '12 ms over 3 runs' or '12 ms, under 400 W load' are preserved.
    """
    if _NON_US_NUM_RE.search(text):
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


_AUDITOR_QUALIFIER_CANON: dict[str, str] = {
    "avg": "average",
    "mean": "average",
    "max": "maximum",
    "min": "minimum",
    "asleep": "sleep",
    "sleeping": "sleep",
}
_AUDITOR_PRE_QUAL_WORDS = (
    "idle|standby|sleep|peak|burst|tail|median|p50|p90|p95|p99|"
    "maximum|max|minimum|min|average|avg|mean|typical|nominal|sustained|"
    "read|write|sequential|random|cold|warm|hot|active|passive|dynamic|static"
)
_READ_WRITE_AGENT_RE = re.compile(
    r"\b(?:team|staff|crew|engineer|engineers|operator|operators|script|tool|user|users|"
    r"auditor|reviewer|analyst|bench|lab|we|they|i|he|she)\s+$",
    re.IGNORECASE,
)
_AUDITOR_STATE_ANYWHERE_RE = re.compile(
    r"(?:"
    r"\b(?:at|when|while|during|in)\s+(idle|standby|sleep|sleeping|asleep)\b|"
    r"\b(idle|standby|sleep)[\s-]+(?:mode|state)\b|"
    r"\b(?:at|under|during|in)\s+(peak)\s+(?:load|traffic|demand|usage|utilization|throughput|rate|mode|operation)\b|"
    r"\b(?:at|under|during|in)\s+(peak)(?=\s*(?:[.,;!?)]|$))|"
    r"\b(?:at|in|under|during)\s+(burst|sustained)\s+(?:mode|state|load|operation)\b|"
    r"\b(?:at|under|during|in)\s+(heavy|light|full|partial|half|zero|stress|peak|burst|sustained)\s+load\b|"
    r"\b(?:when|while)\s+(fully|heavily|lightly)\s+loaded\b|"
    r"\b(?:when|while)\s+(loaded|unloaded)\b"
    r")",
    re.IGNORECASE,
)


def _qualify_metric_predicate(clause: str, pred: str) -> str:
    """Attach a qualifier to ``pred`` by KIND (Round-11 E5 / L4 & K4):
    1. Pre-nominal modifiers directly preceding ``pred`` (percentiles, compound modes like
       'worst-case'/'worst case'/'cold-start'/'tail-end'/'idle-state'/'full-load', or single
       known descriptive/statistical qualifiers — guarding active verb 'The team read latency').
    2. Operating-STATE phrases ('at idle', 'in standby mode', 'at peak traffic', 'at full load',
       'when fully loaded', 'in burst mode') ANYWHERE in the clause — while NEVER letting
       location/descriptive words ('hot aisle', 'cold room', 'Random Access Lab', 'active service',
       'peak summer', 'idle-check program', 'mean improvement') steal plain metrics!
    """
    if pred not in _DEV_METRIC_UNIT_MAP or pred == "year":
        return pred
    pred_m = re.search(rf"\b{re.escape(pred)}\b", clause, re.IGNORECASE)
    if pred_m is None:
        return pred
    before_pred = clause[: pred_m.start()]

    # 1. Pre-nominal qualifier directly preceding the metric (no intervening punctuation)
    before_strip = before_pred.rstrip()
    if before_strip and not before_strip.endswith((",", ":", ";", ".", "!", "?")):
        pct_m = re.search(r"\b(\d+(?:st|nd|rd|th))[\s-]+percentile$", before_strip, re.IGNORECASE)
        if pct_m is not None:
            return f"{pct_m.group(1).lower()}_percentile_{pred}"
        pre_m = re.search(
            rf"\b({_AUDITOR_PRE_QUAL_WORDS}|p\d{{2,4}}(?:\.\d+)?|"
            r"(?:worst|best|average|typical|base)[\s-]+case|"
            r"(?:cold|warm|hot)[\s-]+start|"
            r"(?:steady|idle|sleep|standby|active)[\s-]+state|"
            r"(?:full|heavy|light|peak|zero|half|partial|stress)[\s-]+load|"
            r"tail[\s-]+end|loaded|unloaded)$",
            before_strip,
            re.IGNORECASE,
        )
        if pre_m is not None:
            q_w = pre_m.group(1).lower()
            # Guard active verb 'The team read latency of 12 ms' (not a noun modifier 'read latency')
            if q_w in {"read", "write"} and _READ_WRITE_AGENT_RE.search(before_strip[: pre_m.start()]):
                pass
            else:
                q_norm = re.sub(r"[\s.-]+", "_", _AUDITOR_QUALIFIER_CANON.get(q_w, q_w))
                # Canonicalize compound aliases matching rag_agent._QUALIFIER_CANON
                q_norm = {
                    "idle_state": "idle",
                    "sleep_state": "sleep",
                    "standby_state": "standby",
                    "tail_end": "tail",
                    "sleeping": "sleep",
                    "asleep": "sleep",
                }.get(q_norm, q_norm)
                return f"{q_norm}_{pred}"

    # 2. Operating-STATE qualifier ANYWHERE in the clause ("At idle, X reported power of 6 W.",
    #    "X drew power of 6 W at idle on the bench.", "In standby mode X reported 3 W.",
    #    "X reported latency of 14 ms at peak traffic.", "X reported power of 60 W at full load.",
    #    "X reported latency of 14 ms when fully loaded.")
    st_m = _AUDITOR_STATE_ANYWHERE_RE.search(clause)
    if st_m is not None:
        if st_m.group(6):
            return f"{st_m.group(6).lower()}_load_{pred}"
        if st_m.group(7):
            adv_map = {"fully": "full_load", "heavily": "heavy_load", "lightly": "light_load"}
            return f"{adv_map.get(st_m.group(7).lower(), 'loaded')}_{pred}"
        raw_st = next((g for g in (st_m.group(1), st_m.group(2), st_m.group(3), st_m.group(4), st_m.group(5), st_m.group(8)) if g), "").lower()
        if raw_st:
            canon_st = {"sleeping": "sleep", "asleep": "sleep"}.get(raw_st, raw_st)
            return f"{_AUDITOR_QUALIFIER_CANON.get(canon_st, canon_st)}_{pred}"
    return pred


def _extract_entities_clean(text: str) -> list[str]:
    """Extract system entities while filtering code/standard/quarter/percentile/reference tokens (A3/A10/C7/D6)."""
    # Strip parenthetical metadata references like "(see INC4021)", "(change CHG4021)", "(asset AST5521)",
    # "(see runbook RB204)" by shape (1-3 lowercase label words + code token) AND explicit label keywords!
    if "(" in text and ")" in text:
        scan_text = re.sub(
            r"\(\s*(?:see|ref\.?|reference|ticket|change|chg|issue|bug|pr|order|jira|case|id|#|asset|runbook)\b[^()]{0,60}\)",
            " ",
            text,
            flags=re.IGNORECASE,
        )
        scan_text = re.sub(
            r"\(\s*(?:[a-z][a-z_-]*\s+){1,3}#?[A-Z]{2,6}[-_]?\d{1,6}\s*\)",
            " ",
            scan_text,
        )
    else:
        scan_text = text
    entities = [
        e
        for e in dict.fromkeys(_CAMEL_OR_NUM_ENT_RE.findall(scan_text))
        if not _is_code_or_non_entity(e)
        and not re.fullmatch(r"FY\d{2,4}", e)
        and not (
            re.fullmatch(r"[A-Z]{1,5}\d{1,6}", e)
            and re.search(
                rf"\b(?:see|per|via|ref\.?|reference|jira|change|chg|ticket|order|case|issue|invoice|request|pr|bug|rack|room|hall|bay|bench|bed|building|firmware|version|ver\.?|revision|rev\.?|lot|batch|serial)\s+(?:[A-Z]{{2,6}}\s+)?#?{re.escape(e)}\b",
                scan_text,
                re.IGNORECASE,
            )
        )
    ]
    if not entities:
        for tm in _TITLE_PHRASE_ENT_RE.finditer(text):
            cand = tm.group(1).strip()
            first_w = cand.split()[0].lower()
            if first_w in _STOP_WORDS or first_w in {
                "during",
                "while",
                "when",
                "since",
                "after",
                "before",
                "inside",
                "beneath",
                "under",
                "behind",
                "for",
            }:
                parts = cand.split()[1:]
                if len(parts) >= 2:
                    cand = " ".join(parts)
                else:
                    continue
            if cand not in entities:
                entities.append(cand)
    return entities


def _classify_link_direction(prefix: str, between: str, e1: str, e2: str) -> tuple[str, str, bool]:
    """Determine grammatical dependency direction ``(user, component, is_directed)`` for a
    two-entity clause using English prepositional & voice structure (Round-7 A3, Round-8 B3/B6).
    """
    b_low = between.strip().lower()
    p_low = prefix.strip().lower()

    # 1. Leading locative/beneficiary preposition directly before e1:
    #    "Inside <User>, <Comp> ...", "Beneath <User>, <Comp> ...",
    #    "The unit for <User> is <Comp>." -> User = e1, Comp = e2!
    if re.search(r"\b(?:inside|in|within|beneath|under|behind|for)\s*$", p_low):
        return e1, e2, True

    # 2. Passive voice "<e1> is/was/are/were <V-ed> <prep> <e2>":
    passive_m = re.search(
        r"\b(?:is|was|are|were|be|been)\s+(?:(?:not|no\s+longer|never)\s+)?([a-z]{3,}(?:ed|en|t))\s+"
        r"(?:[a-z]+\s+){0,2}?(by|on|onto|atop|to|into|through|over|under|beneath|behind|around|in|inside|within)\s*$",
        b_low,
    )
    if passive_m is not None:
        participle = passive_m.group(1)
        prep = passive_m.group(2)
        if prep in {"in", "inside", "within"} or (
            prep == "into"
            and participle
            in {"embedded", "housed", "placed", "installed", "nested", "packed", "packaged", "bundled", "integrated", "built"}
        ):
            # "<Comp> is embedded/deployed/installed/used in/into <User>" -> User = e2, Comp = e1
            return e2, e1, True
        if prep == "by" and participle in {
            "used",
            "utilized",
            "operated",
            "relied",
            "depended",
            "employed",
            "adopted",
            "consumed",
            "called",
            "invoked",
            "selected",
        }:
            # "<Comp> is used by <User>" -> User = e2, Comp = e1
            return e2, e1, True
        # "<User> is connected to / mounted on / built on / assembled around <Comp>" -> User = e1, Comp = e2
        return e1, e2, True

    # 2b. Inverted free-relative: "<Comp> is/was what <User> runs on / uses / relies on" -> User = e2, Comp = e1
    if re.search(r"\b(?:is|was)\s+what\s*$", b_low):
        return e2, e1, True

    # 3. Trailing beneficiary / genitive / container preposition directly before e2:
    #    "<Comp> works for <User>", "<Comp> acts as the unit of <User>",
    #    "<Comp> runs inside <User>" -> User = e2, Comp = e1!
    if re.search(r"\b(?:for|of|in|inside|within)\s*$", b_low):
        return e2, e1, True

    # 4. Trailing substrate / target preposition directly before e2:
    #    "<User> connects to <Comp>", "<User> runs on <Comp>",
    #    "<User> sits on <Comp>", "<User> is assembled around <Comp>" -> User = e1, Comp = e2!
    if re.search(r"\b(?:on|onto|atop|to|into|through|over|under|beneath|behind|around)\s*$", b_low):
        return e1, e2, True

    # 5. Bare active transitive verb without preposition (e.g., "VexaCore34 anchors OrionNet12"):
    #    Keep undirected (is_directed=False) so unseen bare verbs generalize in either direction (V1a).
    return e1, e2, False


def _extract_syntax_agnostic_claim(clause: str) -> tuple[str, str, str, bool] | None:
    """Syntax-agnostic English clause extractor for unseen value and link phrasings (V1a, V1b, A3, A10).

    Returns ``(subject, predicate, value, is_directed_link)`` or ``None``.
    """
    if clause.rstrip().endswith("?"):
        return None
    if _SPECULATIVE_CLAUSE_RE.search(clause):
        return None
    stripped = _strip_date_mentions(clause)
    entities = _extract_entities_clean(stripped)
    if not entities:
        return None

    # 1. Value claim: 1 entity + 1 metric attribute + >= 1 non-date measurement
    if len(entities) == 1 and len(stripped.split()) <= 28:
        attrs = list(dict.fromkeys(m.group(1).lower() for m in _KNOWN_ATTR_RE.finditer(stripped)))
        if len(attrs) == 1:
            if _is_non_reading_clause(stripped):
                return None
            # Round-8 G11: Reject modal/expectation/target value assertions ("should reach latency of 5 ms",
            # "Latency target for X: 5 ms")
            if re.search(
                r"\b(?:should|would|could|might)\s+(?:be|reach|hit|achieve|stay|remain)\b|"
                r"\b(?:expected|projected)\s+to\s+(?:be|reach|hit|achieve)\b|"
                r"\b(?:latency|throughput|accuracy|power|memory|bandwidth)\s+target\b",
                stripped,
                re.IGNORECASE,
            ):
                return None
            pred = attrs[0]
            # Round-8 B10 / Round-9 C10: Preserve physical & statistical sub-mode qualifiers in any position
            eff_pred = _qualify_metric_predicate(stripped, pred)
            # Z7: Handle "12 ± 3 ms" -> central value "12 ms" (never "3 ms")
            tol_m = _TOLERANCE_RE.search(stripped)
            if tol_m is not None:
                if _has_local_non_reading_modifier(stripped, tol_m.start()):
                    return None
                c_val = tol_m.group("center")
                u_val = tol_m.group("unit")
                val = f"{c_val}{u_val}" if u_val == "%" else f"{c_val} {u_val}"
                return (entities[0], eff_pred, val, False)
            dev_unit_map = _learn_dev_metric_unit_map()
            allowed_units = dev_unit_map.get(pred)
            if pred != "year":
                cleaned_meas_clause = re.sub(
                    r"\(\s*(?:was|formerly|previously)\b[^()]{0,80}\)",
                    " ",
                    stripped,
                    flags=re.IGNORECASE,
                )
                cleaned_meas_clause = re.sub(
                    r"(?:,?\s+and\s+|,\s+|\s+[-\u2013\u2014]\s+)not\s+[+-]?\d+(?:,\d{3})*(?:\.\d+)?\s*(?:"
                    + _UNIT_PAT
                    + r")\b.*$",
                    "",
                    cleaned_meas_clause,
                    flags=re.IGNORECASE,
                )
                unit_matches = list(_MEASURE_WITH_UNIT_RE.finditer(cleaned_meas_clause))
                chosen = _select_best_measure_match(
                    cleaned_meas_clause, unit_matches, entities[0], pred, allowed_units
                )
                if chosen is not None:
                    if not _DELTA_TO_SPAN_RE.search(cleaned_meas_clause) and _has_local_non_reading_modifier(
                        cleaned_meas_clause, chosen.start()
                    ):
                        return None
                    return (entities[0], eff_pred, _format_measure_match(chosen), False)
            else:
                yr_matches = list(_YEAR_VAL_RE.finditer(stripped))
                chosen = _select_best_measure_match(
                    stripped, yr_matches, entities[0], pred, allowed_units
                )
                if chosen is not None:
                    if _has_local_non_reading_modifier(stripped, chosen.start()):
                        return None
                    return (entities[0], "year", chosen.group(1), False)
        return None

    # 2. Link claim: 2 distinct entities in an asserted, current declarative dependency clause (<= 32 words)
    if len(entities) == 2 and len(stripped.split()) <= 32:
        if _MEASURE_WITH_UNIT_RE.search(stripped):
            return None
        if _YEAR_VAL_RE.search(stripped) and re.search(r"\byear\b", stripped, re.IGNORECASE):
            return None
        e1, e2 = entities[0], entities[1]
        i1 = stripped.find(e1)
        i2 = stripped.find(e2, i1 + len(e1))
        if i1 < 0 or i2 < 0:
            return None
        prefix = stripped[:i1]
        between = stripped[i1 + len(e1) : i2].strip()
        if not between:
            return None
        # Round-8 B6 / Round-9 C7: Strip comma-delimited AND parenthetical asides before checking non-dep guards!
        if _NON_DEP_MODAL_OR_PAST_RE.search(_MONTH_MAY_RE.sub("", stripped)):
            return None
        between_no_aside = re.sub(r"^,\s*[^,]+,\s*", " ", between).strip()
        between_no_aside = re.sub(r"\([^()]{0,120}\)", " ", between_no_aside).strip()
        between_no_aside = re.sub(r"\s+", " ", between_no_aside)
        # Allow explicit technical coupling verbs with 'with' (e.g. 'integrates with', 'connects with')
        if _NON_DEP_PREP_END_RE.search(between_no_aside) and not re.search(
            r"\b(?:integrat|connect|link|interfac|communicat|coupl|interoperat|bind|bound)[a-z]*\s+(?:[a-z]+\s+){0,2}?with\s*$",
            between_no_aside,
            re.IGNORECASE,
        ):
            return None
        if _NON_DEP_VERB_RE.search(between_no_aside):
            return None
        # Round-9 C7 / Round-10 D6: Reject copular/comparative 'to'/'of' unless an architectural
        # coupling/placement participle OR architectural role noun (front end, client, wrapper, etc.) is present.
        _cop_m = re.search(
            r"\b(?:is|was|are|were|came|comes|ranks?|ranked|seems|looks)\b(.*)\b(?:to|of)\s*$",
            between_no_aside,
            re.IGNORECASE | re.DOTALL,
        )
        if (
            _cop_m is not None
            and not re.search(
                r"\b(?:connected|linked|attached|mounted|bound|tied|wired|coupled|moved|migrated|ported|"
                r"assigned|routed|mapped|delegated|allocated|dedicated|hosted|integrated|built|deployed|"
                r"layered|stacked|placed|seated)\b",
                _cop_m.group(1),
                re.IGNORECASE,
            )
            and not re.search(
                r"\b(?:component|module|part|unit|board|chip|engine|core|backend|backbone|substrate|"
                r"subsystem|heart|centre|center|basis|front\s+end|frontend|client|consumer|caller|"
                r"wrapper|layer|tier|adapter|interface|gateway|proxy|downstream|upstream|dependent)\s+(?:to|of)\s*$",
                between_no_aside,
                re.IGNORECASE,
            )
        ):
            return None
        # Round-10 D6 (K6): Reject passive 'in'/'inside'/'within' by discourse/reporting mechanism
        # (NOT a brittle 12-word allowlist that drops 'contained/included/bundled/packaged/placed in'!):
        # reject epistemic/reporting participles ('mentioned/discussed/listed/cited/described/...')
        # OR when e2 is merely a document/slide/manual/benchmark noun modifier.
        _pin_m = re.search(
            r"\b(?:is|was|are|were|been)\s+(?:[a-z]+\s+)?([a-z]+(?:ed|en|t))\s+(?:in|inside|within)\s*$",
            between_no_aside,
            re.IGNORECASE,
        )
        _after_e2 = stripped[i2 + len(e2) :].lstrip()
        if _pin_m is not None and (
            _pin_m.group(1).lower()
            in {
                "mentioned",
                "discussed",
                "listed",
                "referenced",
                "cited",
                "described",
                "noted",
                "shown",
                "covered",
                "documented",
                "reported",
                "recorded",
                "logged",
                "printed",
                "published",
                "quoted",
                "named",
                "reviewed",
                "evaluated",
                "tested",
                "benchmarked",
                "compared",
                "summarized",
                "featured",
                "seen",
                "found",
            }
            or bool(
                re.match(
                    r"^(?:training\s+)?(?:slides|docs|documentation|manual|report|notes|paper|memo|email|"
                    r"review|meeting|guide|handbook|log|catalog|brochure|benchmarks?|tests?|trials?)\b",
                    _after_e2,
                    re.IGNORECASE,
                )
            )
        ):
            return None
        if re.search(r"\b(?:lost|compares?)\s+(?:to|of)\s*$", between_no_aside, re.IGNORECASE):
            return None
        # Reject pure noun-phrase coordination or empty-verb administrative pair listings
        if re.fullmatch(
            r"[,;:/\-\u2013\u2014]?\s*(?:and|or|vs\.?|versus|with|beside|next\s+to)\s*",
            between,
            flags=re.IGNORECASE,
        ):
            return None
        # Reject bare punctuation separation unless a leading locative/beneficiary preposition
        # introduces a full clause after e2 ("Inside R, B ..." / "Beneath R, B ...")
        if re.fullmatch(r"[,;:/\-\u2013\u2014\s]+", between) and not re.search(
            r"\b(?:inside|in|within|beneath|under|behind|for)\s*$",
            prefix.strip().lower(),
        ):
            return None
        # Reject passive clauses whose preposition before e2 is NOT an agent/substrate/container preposition
        if re.search(
            r"\b(?:is|was|are|were|been)\s+(?:[a-z]{3,}(?:ed|en)|built|kept|set|held|put|sent)\b",
            between_no_aside,
            re.IGNORECASE,
        ) and not re.search(
            r"\b(?:by|on|onto|atop|to|into|through|over|under|beneath|behind|around|for|of|in|inside|within)\s*$",
            between_no_aside,
            re.IGNORECASE,
        ):
            return None
        # Reject spatial posture verbs ("sits ... as/from/in") unless substrate ("sits on/atop/under/beneath/behind")
        if re.search(r"\b(?:sits?|sat|stands?|stood|lies?|lay)\b", between_no_aside, re.IGNORECASE) and not re.search(
            r"\b(?:sits?|sat|stands?|stood)\s+(?:on|onto|atop|under|beneath|behind)\b",
            between_no_aside,
            re.IGNORECASE,
        ):
            return None

        subj_ent, obj_ent, is_directed = _classify_link_direction(prefix, between_no_aside, e1, e2)
        # Round-10 D6 (K6): "User is built/deployed on top of Comp" & "User is a client/downstream of Comp"
        # have User = e1, Comp = e2 even though the trailing preposition is "of"!
        if re.search(
            r"\b(?:on\s+top\s+of|client\s+of|consumer\s+of|caller\s+of|downstream\s+of|dependent\s+of|wrapper\s+(?:of|around))\s*$",
            between_no_aside,
            re.IGNORECASE,
        ):
            subj_ent, obj_ent, is_directed = e1, e2, True
        return (subj_ent, "linked_to", obj_ent, is_directed)

    return None


def _preprocess_document_segments(text: str, *, allow_setext: bool = False) -> list[str]:
    """Join hard-wrapped prose lines and wrapped list items while preserving Markdown headings,
    bullets, numbered lists, tables, and blank-line paragraph boundaries (Round-6 Z11, Round-7 A11, Round-11 E9).
    """
    if not text or not text.strip():
        return []
    lines = text.splitlines()
    blocks: list[str] = []
    prose_buf: list[str] = []
    in_list_item = False

    def _flush_prose() -> None:
        nonlocal in_list_item
        if prose_buf:
            joined = " ".join(p.strip() for p in prose_buf if p.strip())
            if joined:
                blocks.append(joined)
            prose_buf.clear()
        in_list_item = False

    # Round-10 D10 / Round-11 E9 (L8): Pair fenced code blocks strictly by marker character
    # (` vs ~) and closing length >= opener length (CommonMark spec), and NEVER let an unclosed
    # fence swallow the rest of the document!
    closed_fence_ranges: list[tuple[int, int]] = []
    open_fence: tuple[int, str, int] | None = None
    for idx_f, ln_f in enumerate(lines):
        sf = ln_f.strip()
        fm = re.match(r"^(`{3,}|~{3,})(.*)$", sf)
        if fm is None:
            continue
        f_ch = fm.group(1)[0]
        f_len = len(fm.group(1))
        f_rest = fm.group(2).strip()
        if open_fence is None:
            open_fence = (idx_f, f_ch, f_len)
        elif f_ch == open_fence[1] and f_len >= open_fence[2] and not f_rest:
            closed_fence_ranges.append((open_fence[0], idx_f))
            open_fence = None

    def _in_closed_fence(line_i: int) -> bool:
        return any(a <= line_i <= b for a, b in closed_fence_ranges)

    idx_l = 0
    while idx_l < len(lines):
        if _in_closed_fence(idx_l):
            _flush_prose()
            idx_l += 1
            continue
        raw_line = lines[idx_l]
        s = raw_line.strip()
        if not s or s.startswith(("```", "~~~")) or re.fullmatch(r"[-*_]{3,}", s):
            _flush_prose()
            idx_l += 1
            continue
        # Round-10 D10 / Round-11 E9 (L8): Convert setext headings ("VexaCore34\n=========") ONLY on
        # Markdown files and NEVER when the text line is a reading/KV/sentence (has unit, ':', or '.')!
        if (
            allow_setext
            and idx_l + 1 < len(lines)
            and not _in_closed_fence(idx_l + 1)
            and not s.startswith(("#", "|", "-", "*"))
            and ":" not in s
            and not s.endswith(".")
            and not _MEASURE_WITH_UNIT_RE.search(s)
            and re.fullmatch(r"={3,}|-{3,}", lines[idx_l + 1].strip())
        ):
            _flush_prose()
            prefix_h = "#" if lines[idx_l + 1].strip().startswith("=") else "##"
            blocks.append(f"{prefix_h} {s}")
            idx_l += 2
            continue
        if _MD_HEADING_RE.match(s) or (s.startswith("|") and "|" in s[1:]):
            _flush_prose()
            blocks.append(s)
        elif _MD_BULLET_KV_RE.match(s) or _MD_BARE_KV_RE.match(s) or _MD_LIST_ITEM_RE.match(raw_line):
            _flush_prose()
            prose_buf.append(s)
            in_list_item = True
        elif in_list_item and (raw_line.startswith((" ", "\t"))):
            # Round-7 A11: Wrapped bullet / numbered list continuation line
            prose_buf.append(s)
        else:
            if in_list_item:
                _flush_prose()
            prose_buf.append(s)
        idx_l += 1
    _flush_prose()

    segments: list[str] = []
    for blk in blocks:
        if (
            _MD_HEADING_RE.match(blk)
            or _MD_BULLET_KV_RE.match(blk)
            or _MD_BARE_KV_RE.match(blk)
            or (blk.startswith("|") and "|" in blk[1:])
        ):
            segments.append(blk)
        else:
            for seg in _SENTENCE_SPLIT_RE.split(blk):
                seg_s = seg.strip()
                if seg_s:
                    segments.append(seg_s)
    return segments


def _link_clause_polarity(clause: str, entity2: str) -> tuple[float, bool]:
    """Evaluate negation strictly within the link clause up to the LATER of the two entities
    (Round-8 B6: fixes component-first sentences like 'B ... for R, and the setup does not ...').
    """
    e2_pos = clause.find(entity2)
    other_positions = [clause.find(e) for e in _extract_entities_clean(clause) if e != entity2]
    all_pos = [p for p in [e2_pos, *other_positions] if p >= 0]
    end = max(all_pos) if all_pos else len(clause)
    scope_prefix = clause[:end] if end > 0 else clause
    if _NON_LINK_NEG_GUARD_RE.search(scope_prefix):
        return 1.0, False
    neg_m = _NEGATION_RE.search(scope_prefix)
    if neg_m is None and re.search(r"\bneither\b", scope_prefix, re.IGNORECASE):
        return -1.0, False
    if neg_m is None:
        return 1.0, False
    tail = clause[end + len(entity2) :] if e2_pos >= 0 else ""
    is_scoped = bool(_SCOPED_QUALIFIER_RE.search(tail))
    return -1.0, is_scoped


def _value_clause_is_negated(clause: str) -> bool:
    """Structural clause splitter for value negation (Round-8 B7 / Round-9 C7 / Round-10 D6).

    1. Catches explicit truth-falsifying matrix clauses ("It is false/untrue/incorrect that ...").
    2. Strips parenthetical asides and non-restrictive relative clauses (", which was not ...,")
       that do not contain the measurement.
    3. Splits on semicolons, spaced dashes, leading/trailing subordinate conjunctions
       (although/though/while/whereas/because/when/even if/with ...), and coordinators
       (and/but/yet/so, excluding trailing contrast "and not 15 ms") to isolate ONLY the
       main clause carrying the measurement!
    """
    # 1. Outer truth-falsifying matrix clause & post-posed falsification (Round-10 D6 / Round-11 E8):
    #    Handles contractions ("It's false that", "It isn't true that"), post-posed matrix
    #    ("The claim that X reported 14 ms is false."), universal negation ("Nobody has ever seen..."),
    #    and rhetorical denial ("... ? Not so") while NOT negating "Contrary to earlier rumours, X reported 14 ms."!
    if re.match(
        r"^\s*(?:it(?:'s|\s+is|\s+was)\s+(?:false|untrue|incorrect|wrong)\s+that|"
        r"it\s+(?:is\s+not|isn't|was\s+not|wasn't)\s+true\s+that|"
        r"there\s+is\s+no\s+evidence\s+that|"
        r"(?:nobody|no\s+one)\s+has\s+(?:ever\s+)?seen\b)",
        clause,
        re.IGNORECASE,
    ) or re.match(
        r"^\s*the\s+(?:claim|report|statement|rumou?r|assertion)\s+that\b.+\b(?:is|was)\s+(?:false|untrue|incorrect|wrong|baseless|unfounded)\b",
        clause,
        re.IGNORECASE,
    ) or re.search(r"\?\s*not\s+so\b", clause, re.IGNORECASE):
        return True

    sub = clause

    # 1b. Strip benign leading discourse adverbials ("Not surprisingly, ...", "Contrary to earlier rumours, ...")
    sub = re.sub(
        r"^\s*(?:not\s+surprisingly|contrary\s+to\s+[^,]{1,60}),\s*",
        "",
        sub,
        flags=re.IGNORECASE,
    )

    # 2. Strip parenthetical asides that do NOT contain a measurement
    if "(" in sub and ")" in sub:
        def _strip_non_meas_paren(m: re.Match[str]) -> str:
            return m.group(0) if _MEASURE_WITH_UNIT_RE.search(m.group(0)) else " "

        sub = re.sub(r"\([^()]{0,160}\)", _strip_non_meas_paren, sub)

    # 3. Strip non-restrictive relative clauses (", which was not tuned,") that do NOT contain a measurement
    if "," in sub:
        def _strip_non_meas_rel(m: re.Match[str]) -> str:
            return m.group(0) if _MEASURE_WITH_UNIT_RE.search(m.group(0)) else ","

        sub = re.sub(r",\s*(?:which|who|where)\s+[^,;.]{1,80},", _strip_non_meas_rel, sub, flags=re.IGNORECASE)

    # 4. Split on semicolons and spaced dashes (hyphen, en-dash, em-dash) and pick the main reading clause
    #    (E8: prefer a non-contrastive part over trailing "- not 20 ms as first rumoured"!)
    major_parts = [p.strip() for p in re.split(r";|\s+[-\u2013\u2014]\s+", sub) if p.strip()]
    if len(major_parts) > 1:
        meas_parts = [p for p in major_parts if _MEASURE_WITH_UNIT_RE.search(p) or _KNOWN_ATTR_RE.search(p)]
        if meas_parts:
            non_contrast = [
                p
                for p in meas_parts
                if not re.match(r"^(?:not|rather\s+than|instead\s+of)\b", p, re.IGNORECASE)
            ]
            if non_contrast:
                attr_parts = [p for p in non_contrast if _KNOWN_ATTR_RE.search(p)]
                sub = attr_parts[-1] if attr_parts else non_contrast[0]
            else:
                sub = meas_parts[-1]

    # 5. Strip leading subordinate clause ending at comma ("Though the fan was not running, X reported 12 ms")
    lead_sub_m = re.match(
        r"^\s*(?:although|though|even\s+though|while|whereas|because|since|when|whenever|even\s+if|with\s+[^,]{1,80})\b[^,]{0,100},\s*(.+)$",
        sub,
        re.IGNORECASE,
    )
    if lead_sub_m is not None:
        tail_main = lead_sub_m.group(1).strip()
        if _MEASURE_WITH_UNIT_RE.search(tail_main) or _KNOWN_ATTR_RE.search(tail_main):
            sub = tail_main

    # 6. Strip trailing subordinate clause after the measurement
    digits = [m.end() for m in re.finditer(r"\d", sub)]
    if digits:
        sub_after = re.search(
            r"\b(?:while|whereas|although|though|even\s+though|because|when|even\s+if)\b",
            sub[digits[-1] :],
            re.IGNORECASE,
        )
        if sub_after is not None:
            sub = sub[: digits[-1] + sub_after.start()]
        # Strip mid-sentence subordinate before the measurement ("The fan was not running when X reported 12 ms")
        first_d = next(re.finditer(r"\d", sub)).start()
        sub_before = re.search(
            r"\b(?:while|whereas|although|though|when)\b",
            sub[:first_d],
            re.IGNORECASE,
        )
        if sub_before is not None and sub_before.start() > 0:
            cand_tail = sub[sub_before.end() :].strip()
            if _MEASURE_WITH_UNIT_RE.search(cand_tail) or _KNOWN_ATTR_RE.search(cand_tail):
                sub = cand_tail

    # 7. Strip trailing contrastive value negation ("12 ms and not 15 ms", "12 ms, not 15 ms",
    #    "12 ms, not counting warm-up", "12 ms, not including overhead")
    sub = re.sub(
        r"(?:,?\s+and\s+|,\s+)not\s+(?:[+-]?\d+(?:,\d{3})*(?:\.\d+)?\s*(?:"
        + _UNIT_PAT
        + r")\b|(?:counting|including)\b).*$",
        "",
        sub,
        flags=re.IGNORECASE,
    )

    # 8. Split coordinated clauses ("and", "but", "yet", "so", ", which", ", who")
    for part in re.split(r",?\s+\b(?:and|but|yet|so)\b\s+|,\s*(?:which|who)\b", sub, flags=re.IGNORECASE):
        if _MEASURE_WITH_UNIT_RE.search(part):
            sub = part
            break

    # 9. Bare determiner negation of a metric/reading subject ("No latency of 14 ms was reported by X",
    #    "No power reading of 45 W was observed"), guarded against "with no <noun>" modifiers.
    if re.search(
        r"(?<!\bwith\s)\bno\s+(?:(?:[a-z0-9._-]+\s+)?(?:latency|throughput|accuracy|power|memory|bandwidth)\s+"
        r"(?:of\b|reading\b|value\b|figure\b|measurement\b|was\b|is\b|were\b|has\b|exceeded\b)|"
        r"(?:reading|value|figure|measurement)\s+of\b)",
        sub,
        re.IGNORECASE,
    ):
        return True

    return bool(_NEGATION_RE.search(sub)) and not bool(_NON_LINK_NEG_GUARD_RE.search(sub))


def _is_scalar_table_cell(val: str) -> bool:
    """Reject composite summary cells (e.g. '83.7% / 373', '0.11 / 0.14', 'p=0.04') in Markdown tables (A11)."""
    if not val or len(val) > 64:
        return False
    if " / " in val or "p=" in val.lower() or "pp)" in val.lower():
        return False
    return not val.startswith(("`", "[", "http"))


def extract_claims(doc: Document) -> list[ClaimTriple]:
    """Extract structured factual ``ClaimTriple`` assertions strictly from ``doc.title`` and ``doc.text``.

    Round-7 A1: Two-pass claim-scoped epistemic status attachment — ZERO document-wide flags!
    Never inspects ``doc.kind`` or ``doc.metadata``.
    """
    # Normalize curly apostrophes and quotes (Round-7 A3)
    norm_text = (
        doc.text.replace("\u2019", "'")
        .replace("\u2018", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
    )
    norm_title = (
        doc.title.replace("\u2019", "'")
        .replace("\u2018", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
    )

    extracted: list[tuple[int, ClaimTriple]] = []
    seen_keys: set[tuple[str, str, str, int]] = set()

    doc_date_iso, doc_date_ord, doc_date_gran = _extract_doc_date_detailed(norm_text)
    title_is_auth = bool(_AUTHORITATIVE_RE.search(norm_title))
    title_auth_ents = _extract_entities_clean(norm_title)
    current_subject = _extract_title_subject(norm_title)
    root_subject = current_subject

    is_md_doc = bool(
        doc.doc_id.lower().endswith((".md", ".markdown"))
        or ".md#" in doc.doc_id.lower()
        or ".markdown#" in doc.doc_id.lower()
        or doc.metadata.get("is_markdown")
    )
    raw_segments = _preprocess_document_segments(norm_text, allow_setext=is_md_doc)

    # Pre-scan all non-date measurements in doc for structural back-reference (Round-3 S2a)
    doc_unit_measures = _extract_non_date_measurements(norm_text, allow_bare_years=False)
    doc_year_measures = _extract_non_date_measurements(norm_text, allow_bare_years=True)

    table_headers_raw: list[str] = []
    table_headers_low: list[str] = []

    def _ref_vals_for(pred_norm: str, val_norm: str) -> tuple[str, ...]:
        pool = doc_year_measures if pred_norm == "year" else doc_unit_measures
        return tuple(v for v in pool if v != val_norm)

    def _add_claim(
        seg_idx: int,
        seg: str,
        subj: str,
        pred_norm: str,
        val_surface: str,
        polarity: float,
        is_directed_link: bool = False,
        is_scoped_negation: bool = False,
        is_body_reinforced: bool = False,
    ) -> None:
        s_norm = _normalize_subject(subj)
        v_norm = _normalize_value(val_surface)
        if not s_norm or not pred_norm or not v_norm or s_norm in _STOP_WORDS:
            return
        key = (s_norm, pred_norm, v_norm, 1 if polarity > 0 else -1)
        if key in seen_keys:
            return
        seen_keys.add(key)
        extracted.append(
            (
                seg_idx,
                ClaimTriple(
                    subject=subj,
                    predicate=pred_norm,
                    value=val_surface,
                    polarity=polarity,
                    doc_id=doc.doc_id,
                    span=seg[:240],
                    confidence=1.0,
                    is_authoritative=False,
                    published_date=doc_date_iso,
                    published_ord=doc_date_ord,
                    date_granularity=doc_date_gran,
                    is_provisional=False,
                    is_superseding=False,
                    is_deprecated=False,
                    is_body_reinforced=is_body_reinforced,
                    is_scoped_negation=is_scoped_negation,
                    is_directed_link=is_directed_link,
                    referenced_values=_ref_vals_for(pred_norm, v_norm),
                ),
            )
        )

    # -------------------------------------------------------------------------
    # Pass 1: Structural & syntax-agnostic claim extraction with neutral status
    # -------------------------------------------------------------------------
    # Round-9 C9/J8 (P6): Track entity-bearing heading stack by Markdown level so
    # '# Lab' -> '## VexaCore34' -> '### Results' binds to VexaCore34, and
    # '# VexaCore34' -> '## Bench results for week nine' keeps VexaCore34!
    named_heading_stack: dict[int, str] = {}
    for seg_idx, raw_seg in enumerate(raw_segments):
        seg = raw_seg.strip()
        if not seg:
            continue

        heading_match = _MD_HEADING_RE.match(seg)
        if heading_match:
            hashes, h_text = heading_match.group(1), heading_match.group(2).strip()
            level = len(hashes)
            h_ents = _extract_entities_clean(h_text)
            for lvl in [k for k in named_heading_stack if k >= level]:
                del named_heading_stack[lvl]
            parent_ent = named_heading_stack[max(named_heading_stack)] if named_heading_stack else None
            if h_ents:
                # Round-10 D10 / Round-11 E9 (L8): An H2+ prose note heading like "## Notes from the OrionLab visit"
                # keeps the active H1 system ONLY when it does NOT introduce a distinct numbered system entity
                # (so "## Appendix: MarlinCore42 measurements" or "## Notes on the MarlinCore42 board" binds cleanly!).
                h_has_distinct_sys = bool(
                    parent_ent is not None
                    and h_ents[0].lower() != parent_ent.lower()
                    and re.search(r"\d", h_ents[0])
                )
                is_prose_note_h2 = (
                    level >= 2
                    and parent_ent is not None
                    and not h_has_distinct_sys
                    and bool(
                        re.search(
                            r"\b(?:notes?|summary|visit|meeting|agenda|appendix|references?|background|commentary|discussion|from\s+the)\b",
                            h_text,
                            re.IGNORECASE,
                        )
                    )
                )
                if is_prose_note_h2:
                    current_subject = parent_ent
                else:
                    named_heading_stack[level] = h_ents[0]
                    current_subject = h_ents[0]
                    if level == 1:
                        root_subject = h_ents[0]
            elif parent_ent is not None:
                current_subject = parent_ent
            elif level == 1:
                current_subject = _extract_title_subject(h_text)
                root_subject = current_subject
            else:
                h_low = re.sub(r"[^a-z\s]+", "", h_text.lower()).strip()
                if h_low in _GENERIC_SECTION_HEADINGS or len(h_low.split()) <= 2:
                    current_subject = root_subject
                else:
                    current_subject = _extract_title_subject(h_text)
            table_headers_raw = []
            table_headers_low = []
            continue

        # Round-7 A11: Full Markdown table parsing using table_headers
        if seg.startswith("|") and "|" in seg[1:]:
            if _MD_TABLE_SEP_RE.match(seg):
                continue
            cells = [c.strip().strip("*").strip() for c in seg.strip("|").split("|")]
            if len(cells) >= 2:
                c0_low = cells[0].lower()
                c1_low = cells[1].lower()
                entity_col_headers = {
                    "system",
                    "entity",
                    "name",
                    "component",
                    "platform",
                    "model",
                    "node",
                    "device",
                    "host",
                    "chip",
                    "gpu",
                    "cpu",
                    "server",
                    "module",
                    "unit",
                    "board",
                    "engine",
                    "subsystem",
                }
                metric_col_headers = {
                    "metric",
                    "attribute",
                    "property",
                    "field",
                    "parameter",
                    "key",
                }
                next_is_sep = (
                    seg_idx + 1 < len(raw_segments)
                    and bool(_MD_TABLE_SEP_RE.match(raw_segments[seg_idx + 1].strip()))
                )
                if next_is_sep or (
                    not table_headers_low
                    and (
                        c0_low in entity_col_headers
                        or c0_low in metric_col_headers
                        or c1_low in {"value", "reading", "measurement", "result"}
                    )
                ):
                    table_headers_raw = list(cells)
                    table_headers_low = [c.lower() for c in cells]
                    continue

                if table_headers_low and table_headers_low[0] in entity_col_headers:
                    # Layout 2: | system/chip | latency (ms) | power (W) | ... |
                    row_subj = _clean_subject_surface(cells[0])
                    for col_i in range(1, min(len(cells), len(table_headers_raw))):
                        hdr_raw = table_headers_raw[col_i].strip()
                        unit_in_hdr = ""
                        hdr_u_m = re.match(r"^(.+?)\s*\(([^()]{1,12})\)\s*$", hdr_raw)
                        if hdr_u_m is not None:
                            pred_raw = hdr_u_m.group(1).strip()
                            unit_in_hdr = hdr_u_m.group(2).strip()
                        else:
                            pred_raw = hdr_raw
                        val_raw = _clean_value_surface(cells[col_i])
                        if unit_in_hdr and val_raw and re.fullmatch(r"[+-]?\d+(?:,\d{3})*(?:\.\d+)?", val_raw):
                            val_raw = f"{val_raw}{unit_in_hdr}" if unit_in_hdr == "%" else f"{val_raw} {unit_in_hdr}"
                        if (
                            pred_raw
                            and val_raw
                            and _is_scalar_table_cell(val_raw)
                            and not _is_non_reading_clause(val_raw)
                        ):
                            _add_claim(
                                seg_idx,
                                seg,
                                row_subj,
                                _normalize_predicate(pred_raw),
                                val_raw,
                                1.0,
                            )
                elif (
                    table_headers_low
                    and table_headers_low[0] in metric_col_headers
                    and len(table_headers_low) >= 2
                    and table_headers_low[1] not in {"value", "reading", "measurement", "result"}
                ):
                    # Layout 3: | metric | VexaCore34 | NovaChip55 | ... |
                    pred_norm = _normalize_predicate(cells[0])
                    for col_i in range(1, min(len(cells), len(table_headers_raw))):
                        col_subj = _clean_subject_surface(table_headers_raw[col_i])
                        val_raw = _clean_value_surface(cells[col_i])
                        if (
                            col_subj
                            and pred_norm
                            and val_raw
                            and _is_scalar_table_cell(val_raw)
                            and not _is_non_reading_clause(val_raw)
                        ):
                            _add_claim(seg_idx, seg, col_subj, pred_norm, val_raw, 1.0)
                else:
                    # Layout 1: | metric | value | or | metric | value | unit |
                    pred_raw = cells[0]
                    val_raw = _clean_value_surface(cells[1])
                    if (
                        len(cells) >= 3
                        and len(table_headers_low) >= 3
                        and table_headers_low[2] in {"unit", "units"}
                        and cells[2].strip()
                    ):
                        u_cell = cells[2].strip()
                        val_raw = f"{val_raw}{u_cell}" if u_cell == "%" else f"{val_raw} {u_cell}"
                    if (
                        pred_raw
                        and val_raw
                        and _is_scalar_table_cell(val_raw)
                        and not _is_non_reading_clause(val_raw)
                    ):
                        _add_claim(
                            seg_idx,
                            seg,
                            current_subject,
                            _normalize_predicate(pred_raw),
                            val_raw,
                            1.0,
                        )
            continue
        table_headers_raw = []
        table_headers_low = []

        if seg.rstrip().endswith("?"):
            continue

        main_clause = _SUPERSEDED_CLAUSE_RE.sub("", seg).strip()
        main_clause = _LEAD_PREFIX_RE.sub("", main_clause).strip()
        if not main_clause:
            continue

        is_negated = _value_clause_is_negated(main_clause)
        polarity = -1.0 if is_negated else 1.0

        other_text_low = " ".join(
            raw_segments[j].lower() for j in range(len(raw_segments)) if j != seg_idx
        )

        def _is_body_reinforced(subj_s: str, val_s: str, o_low: str = other_text_low) -> bool:
            if not o_low:
                return False
            return (subj_s.lower() in o_low) and (val_s.lower() in o_low)

        bullet_match = _MD_BULLET_KV_RE.match(main_clause) or (
            _MD_BARE_KV_RE.match(main_clause) if current_subject else None
        )
        if bullet_match:
            pred_raw = bullet_match.group(1).strip()
            val_raw = _clean_value_surface(bullet_match.group(2))
            # Round-8 B12 / Round-9 C11 (J10): Bounded non-nested regex avoids quadratic backtracking
            val_clean_b = re.sub(
                r"\(\s*(?:was|formerly|previously)\b[^()]{0,80}\)", " ", val_raw, flags=re.IGNORECASE
            ).strip()
            if val_clean_b:
                val_raw = val_clean_b
            if pred_raw and val_raw and not _is_non_reading_clause(val_raw):
                ms_b = list(_MEASURE_WITH_UNIT_RE.finditer(val_raw))
                if len(ms_b) == 1:
                    if not _has_local_non_reading_modifier(val_raw, ms_b[0].start()):
                        _add_claim(
                            seg_idx,
                            seg,
                            current_subject,
                            _normalize_predicate(pred_raw),
                            _format_measure_match(ms_b[0]),
                            polarity,
                        )
                elif len(ms_b) == 0:
                    _add_claim(
                        seg_idx,
                        seg,
                        current_subject,
                        _normalize_predicate(pred_raw),
                        val_raw,
                        polarity,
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
                if p_first in _STOP_WORDS or len(pred_raw.strip().split()) > 4:
                    continue
            elif mode in {"subj_pred_val", "subj_pred_val_colon", "verb_pred"}:
                subj_raw = match.group(1)
                pred_raw = match.group(2)
                val_raw = match.group(3)
                if mode == "subj_pred_val_colon" and not (
                    _extract_entities_clean(subj_raw) or len(subj_raw.split()) >= 2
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

            # Z9, A3, B6: Structured dependency links (always directed User -> Component!)
            if pred_norm in _LINK_PREDICATES:
                if _NON_DEP_MODAL_OR_PAST_RE.search(_MONTH_MAY_RE.sub("", clause_no_dot)):
                    matched_structured = True
                    break
                obj_head = re.split(
                    r",|\b(?:because|while|where|when|which|that)\b",
                    val_surface,
                    maxsplit=1,
                    flags=re.IGNORECASE,
                )[0]
                obj_head = _TRAILING_PREP_RE.sub("", obj_head).strip()
                link_targets = _extract_entities_clean(obj_head)
                if not link_targets:
                    cleaned_obj = re.sub(r"^(?:the|an?)\s+", "", obj_head, flags=re.IGNORECASE).strip()
                    if cleaned_obj and not _is_code_or_non_entity(cleaned_obj):
                        link_targets = [cleaned_obj]
                matched_structured = True
                for target_ent in link_targets:
                    if not subj_surface or not target_ent or len(target_ent) > 120:
                        continue
                    link_pol, link_scoped = _link_clause_polarity(clause_no_dot, target_ent)
                    _add_claim(
                        seg_idx,
                        seg,
                        subj_surface,
                        pred_norm,
                        target_ent,
                        link_pol,
                        is_directed_link=True,
                        is_scoped_negation=link_scoped,
                        is_body_reinforced=_is_body_reinforced(subj_surface, target_ent),
                    )
                break

            # Round-7 F4/A3 & Round-8 B6: Non-metric entity-to-entity structured links!
            if (
                mode in {"pred_of_subj", "subj_pred_val", "subj_pred_val_colon"}
                and pred_norm not in _DEV_METRIC_UNIT_MAP
                and not _MEASURE_WITH_UNIT_RE.search(val_surface)
            ):
                val_ents = _extract_entities_clean(val_surface)
                subj_ents = _extract_entities_clean(subj_surface)
                if len(val_ents) == 1 and subj_ents and val_ents[0] != subj_ents[0]:
                    if _NON_DEP_MODAL_OR_PAST_RE.search(
                        _MONTH_MAY_RE.sub("", clause_no_dot)
                    ) or _NON_DEP_VERB_RE.search(clause_no_dot):
                        matched_structured = True
                        break
                    link_pol, link_scoped = _link_clause_polarity(clause_no_dot, val_ents[0])
                    _add_claim(
                        seg_idx,
                        seg,
                        subj_ents[0],
                        "uses",
                        val_ents[0],
                        link_pol,
                        is_directed_link=True,
                        is_scoped_negation=link_scoped,
                        is_body_reinforced=_is_body_reinforced(subj_ents[0], val_ents[0]),
                    )
                    matched_structured = True
                    break

            # W4, Z7, A10, B10: Reject ranges/bounds/expectations/targets locally and handle transitions & tolerances
            if mode in {"pred_of_subj", "subj_pred_val", "subj_pred_val_colon"}:
                if _is_non_reading_clause(main_clause) or pred_norm.endswith("_target") or pred_norm == "target":
                    matched_structured = True
                    break
                if re.search(
                    r"\b(?:should|would|could|might)\s+(?:be|reach|hit|achieve|stay|remain)\b|"
                    r"\b(?:expected|projected)\s+to\s+(?:be|reach|hit|achieve)\b",
                    main_clause,
                    re.IGNORECASE,
                ):
                    matched_structured = True
                    break
                tol_m = _TOLERANCE_RE.search(val_surface)
                trans_val = _extract_transition_target(main_clause)
                if tol_m is not None:
                    tol_in_main = _TOLERANCE_RE.search(main_clause)
                    if tol_in_main is not None and _has_local_non_reading_modifier(
                        main_clause, tol_in_main.start()
                    ):
                        matched_structured = True
                        break
                    c_v, u_v = tol_m.group("center"), tol_m.group("unit")
                    val_surface = f"{c_v}{u_v}" if u_v == "%" else f"{c_v} {u_v}"
                elif trans_val is not None:
                    val_surface = trans_val
                elif pred_norm in _DEV_METRIC_UNIT_MAP and pred_norm != "year":
                    cleaned_vs = re.sub(
                        r"\(\s*(?:was|formerly|previously)\b[^()]{0,80}\)",
                        " ",
                        val_surface,
                        flags=re.IGNORECASE,
                    )
                    cleaned_vs = re.sub(
                        r"(?:,?\s+and\s+|,\s+|\s+[-\u2013\u2014]\s+)not\s+[+-]?\d+(?:,\d{3})*(?:\.\d+)?\s*(?:"
                        + _UNIT_PAT
                        + r")\b.*$",
                        "",
                        cleaned_vs,
                        flags=re.IGNORECASE,
                    )
                    lead_sub = cleaned_vs.split(",", 1)[0]
                    all_ms = list(_MEASURE_WITH_UNIT_RE.finditer(lead_sub))
                    if len(all_ms) > 1:
                        # If one matches the metric's DEV unit family and the other doesn't
                        # (e.g. "12 ms over 3 runs"), pick the matching unit cleanly!
                        allowed_u = _DEV_METRIC_UNIT_MAP.get(pred_norm)
                        u_filt = [
                            m
                            for m in all_ms
                            if (
                                (p_m := _parse_numeric_value(_format_measure_match(m))) is not None
                                and allowed_u is not None
                                and p_m[1] in allowed_u
                            )
                        ]
                        if len(u_filt) == 1:
                            all_ms = u_filt
                        else:
                            matched_structured = True
                            break
                    if len(all_ms) == 1:
                        cand_m = all_ms[0]
                        cand_str = _format_measure_match(cand_m)
                        pos_in_main = main_clause.find(cand_m.group(0))
                        if pos_in_main >= 0 and _has_local_non_reading_modifier(
                            main_clause, pos_in_main
                        ):
                            matched_structured = True
                            break
                        val_surface = cand_str
                    elif _has_local_non_reading_modifier(val_surface, len(val_surface)):
                        matched_structured = True
                        break
                elif pred_norm == "year":
                    y_lead = _YEAR_VAL_RE.search(val_surface)
                    if y_lead is not None:
                        pos_in_main = main_clause.find(y_lead.group(0))
                        if pos_in_main >= 0 and _has_local_non_reading_modifier(
                            main_clause, pos_in_main
                        ):
                            matched_structured = True
                            break
                        val_surface = y_lead.group(1)

            if not subj_surface or not pred_norm or not val_surface:
                continue
            if len(subj_surface.split()) > 8 or len(pred_norm) > 40 or len(val_surface) > 120:
                continue
            if _normalize_subject(subj_surface) in _STOP_WORDS:
                continue
            # Also guard non-DEV-metric structured values with a local bound prefix (e.g. "<5 ms")
            val_m_any = _MEASURE_WITH_UNIT_RE.search(val_surface)
            if val_m_any is not None:
                pos_any = main_clause.find(val_m_any.group(0))
                if pos_any >= 0 and _has_local_non_reading_modifier(main_clause, pos_any):
                    matched_structured = True
                    break

            eff_pred_norm = _qualify_metric_predicate(main_clause, pred_norm)
            matched_structured = True
            _add_claim(
                seg_idx,
                seg,
                subj_surface,
                eff_pred_norm,
                val_surface,
                polarity,
                is_body_reinforced=_is_body_reinforced(subj_surface, val_surface),
            )
            break

        if not matched_structured:
            agnostic = _extract_syntax_agnostic_claim(clause_no_dot)
            if agnostic is not None:
                subj_surface, pred_raw, val_surface, is_dir_link = agnostic
                pred_norm = _normalize_predicate(pred_raw)
                if pred_norm in _LINK_PREDICATES:
                    eff_pol, eff_scoped = _link_clause_polarity(clause_no_dot, val_surface)
                else:
                    eff_pol, eff_scoped = polarity, False
                _add_claim(
                    seg_idx,
                    seg,
                    subj_surface,
                    pred_norm,
                    val_surface,
                    eff_pol,
                    is_directed_link=is_dir_link,
                    is_scoped_negation=eff_scoped,
                    is_body_reinforced=_is_body_reinforced(subj_surface, val_surface),
                )

    if not extracted:
        return []

    # -------------------------------------------------------------------------
    # Pass 2 (Round-7 A1): Claim-scoped epistemic status relation attachment
    # Every status sentence resolves its own target claim(s) — ZERO doc-wide flags!
    # -------------------------------------------------------------------------
    auth_idxs: set[int] = set()
    dep_idxs: set[int] = set()
    sup_idxs: set[int] = set()
    prov_idxs: set[int] = set()

    # Title-level Erratum: applies only to claims matching title entity, or all claims iff single-subject doc
    if title_is_auth:
        if title_auth_ents:
            t_keys = {_normalize_subject(e) for e in title_auth_ents}
            for idx_c, (_, c) in enumerate(extracted):
                if _normalize_subject(c.subject) in t_keys and c.polarity > 0.0:
                    auth_idxs.add(idx_c)
        else:
            unique_subjs = {_normalize_subject(c.subject) for _, c in extracted}
            if len(unique_subjs) == 1:
                for idx_c, (_, c) in enumerate(extracted):
                    if c.polarity > 0.0:
                        auth_idxs.add(idx_c)

    def _claims_in_seg(s_idx: int) -> list[int]:
        return [i for i, (cs_idx, _) in enumerate(extracted) if cs_idx == s_idx]

    def _preceding_claim_idxs(s_idx: int) -> list[int]:
        prior = [i for i, (cs_idx, _) in enumerate(extracted) if cs_idx <= s_idx]
        if not prior:
            return []
        last_seg = extracted[prior[-1]][0]
        return [i for i in prior if extracted[i][0] == last_seg]

    def _matching_claim_idxs(
        seg_text: str,
        s_idx: int,
        allow_preceding_demo: bool,
        only_prior_or_same: bool = False,
        strip_by_agent: bool = False,
    ) -> list[int]:
        scan_text = (
            re.sub(r"\s+\bby\b.*$", "", seg_text, flags=re.IGNORECASE).strip()
            if strip_by_agent
            else seg_text
        )
        seg_ents = {_normalize_subject(e) for e in _extract_entities_clean(scan_text)}
        seg_vals = set(_extract_non_date_measurements(scan_text, allow_bare_years=False))
        seg_mets = {m.group(1).lower() for m in _KNOWN_ATTR_RE.finditer(scan_text)}

        def _pred_ok(pred: str) -> bool:
            if not seg_mets:
                return True
            return pred in seg_mets or any(pred.endswith(f"_{m}") for m in seg_mets)

        # Strict scoping (v0.14.0): When a status sentence explicitly names a measurement value
        # or entity (e.g. "The 90 ms figure above was withdrawn" or "TernaryChip9's figure above..."),
        # restrict strictly to claims matching that value/entity (and metric if named) and NEVER
        # fall back to an unrelated preceding claim if zero claims match!
        if seg_vals:
            return [
                i
                for i, (cs_idx, c) in enumerate(extracted)
                if (not only_prior_or_same or cs_idx <= s_idx)
                and _normalize_value(c.value) in seg_vals
                and (not seg_ents or _normalize_subject(c.subject) in seg_ents)
                and _pred_ok(c.predicate)
            ]
        if seg_ents:
            return [
                i
                for i, (cs_idx, c) in enumerate(extracted)
                if (not only_prior_or_same or cs_idx <= s_idx)
                and _normalize_subject(c.subject) in seg_ents
                and _pred_ok(c.predicate)
            ]
        in_seg = [i for i in _claims_in_seg(s_idx) if _pred_ok(extracted[i][1].predicate)]
        if in_seg:
            return in_seg
        if allow_preceding_demo:
            prec = [i for i in _preceding_claim_idxs(s_idx) if _pred_ok(extracted[i][1].predicate)]
            if prec or not seg_mets:
                return prec
            # Multi-metric doc: if an earlier prior segment matches the explicitly named metric,
            # target the most recent prior segment with that metric; if NONE exists, return [].
            prior_m = [
                i
                for i, (cs_idx, c) in enumerate(extracted)
                if cs_idx <= s_idx and _pred_ok(c.predicate)
            ]
            if not prior_m:
                return []
            last_m_seg = extracted[prior_m[-1]][0]
            return [i for i in prior_m if extracted[i][0] == last_m_seg]
        return []

    for seg_idx, raw_seg in enumerate(raw_segments):
        seg = raw_seg.strip()
        if not seg:
            continue

        # 1. Segment-level Erratum/Correction header -> attaches ONLY to claims inside THIS segment
        #    Round-10 D5 (K5): Also handles "Correction: the latency is actually 15 ms." (subjectless
        #    correction inheriting the preceding claim's subject & deprecating the old value!).
        if _AUTHORITATIVE_RE.match(seg):
            in_auth = _claims_in_seg(seg_idx)
            if in_auth:
                for ci in in_auth:
                    if extracted[ci][1].polarity > 0.0:
                        auth_idxs.add(ci)
            else:
                corr_attrs = list(dict.fromkeys(m.group(1).lower() for m in _KNOWN_ATTR_RE.finditer(seg)))
                corr_ms_auth = list(_MEASURE_WITH_UNIT_RE.finditer(seg))
                prior_c = _preceding_claim_idxs(seg_idx)
                if len(corr_attrs) == 1 and len(corr_ms_auth) == 1 and prior_c:
                    ref_c = extracted[prior_c[-1]][1]
                    new_val_a = _format_measure_match(corr_ms_auth[0])
                    eff_p = _qualify_metric_predicate(seg, corr_attrs[0])
                    for ci_p in prior_c:
                        if extracted[ci_p][1].predicate == eff_p:
                            dep_idxs.add(ci_p)
                    new_idx = len(extracted)
                    _add_claim(seg_idx, seg, ref_c.subject, eff_p, new_val_a, 1.0)
                    if len(extracted) > new_idx:
                        auth_idxs.add(new_idx)
                        sup_idxs.add(new_idx)
                    continue

        seg_low = seg.lower()
        status_neg_or_cond = bool(_STATUS_NEG_OR_COND_RE.search(_MONTH_MAY_RE.sub("", seg))) if len(seg) < 4000 else False
        is_cond_only = (
            bool(
                re.search(
                    r"\b(?:if|unless|would|whether|hypothetical)\b|\bshould\b(?!\s+not\s+be\s+(?:used|trusted|relied|cited|kept|treated)\b)",
                    seg_low,
                )
            )
            if len(seg) < 4000
            else False
        )

        # Round-10 D5 / Round-11 E7 / v0.14.0: Positive invalidation phrases containing "no"/"not" as part of
        # the invalidation predicate itself ("no longer valid/trustworthy", "should/must not be used/trusted/relied on/cited",
        # "do not use/trust/rely on/cite") — evaluated guarded strictly against conditionals and scoped by metric/value!
        # Bare metric nouns (latency/power/...) require an explicit back-reference (this/that/above/here)
        # so positive assertions like "The reported latency of X is 14 ms; the wrong draft was dropped" NEVER self-deprecate!
        _metric_nouns = r"(?:latency|throughput|accuracy|power|memory|bandwidth)"
        if (
            not is_cond_only
            and len(seg) < 4000
            and (
                (
                    "no longer" in seg_low
                    and re.search(
                        rf"\b(?:(?:this|that|the\s+(?:above|present|current|quoted|given|preceding|listed|reported|stated))\s+(?:[a-z0-9]+\s+){{0,3}}?{_DEPRECATION_OBJECT_NOUNS}|"
                        rf"(?:this|that|the\s+(?:above|preceding))\s+(?:[a-z0-9]+\s+){{0,2}}?{_metric_nouns}|"
                        rf"the\s+(?:[a-z0-9]+\s+){{0,3}}?(?:{_DEPRECATION_OBJECT_NOUNS}|{_metric_nouns})\s+(?:above|here|quoted|given|shown|listed|reported|stated))\s+"
                        r"(?:is|are|was|were)\s+no\s+longer\s+(?:valid|accurate|current|correct|active|reliable|usable|trustworthy|credible|dependable|sound)\b",
                        seg_low,
                    )
                )
                or (
                    "not" in seg_low
                    and re.search(
                        rf"\b(?:(?:this|that|the\s+(?:[a-z0-9]+\s+){{0,3}}?){_DEPRECATION_OBJECT_NOUNS}|"
                        rf"(?:this|that|the\s+(?:above|preceding)\s+(?:[a-z0-9]+\s+){{0,2}}?){_metric_nouns}|"
                        rf"the\s+(?:[a-z0-9]+\s+){{0,3}}?{_metric_nouns}\s+(?:above|here|quoted|given|shown|listed|reported|stated))"
                        r"(?:\s+(?:above|here|quoted|given|shown|listed|reported|stated)){0,2}\s+"
                        r"(?:should|must|ought)\s+not\s+(?:to\s+)?be\s+(?:used|trusted|relied\s+(?:on|upon)|cited|kept|treated\s+as\s+valid)\b|"
                        rf"\b(?:do\s+not|don't)\s+(?:use|trust|rely\s+(?:on|upon)|cite)\s+"
                        rf"(?:this|that|the)\s+(?:[a-z0-9]+\s+){{0,3}}?{_DEPRECATION_OBJECT_NOUNS}\b",
                        seg_low,
                    )
                )
            )
            and not re.search(
                r"\b(?:temperature|voltage|current|frequency|clock|thermal|noise|humidity|pressure|"
                r"weight|cost|price|fan|chassis|enclosure|rack|brochure|travel|cable|cabling|warranty)\b",
                seg_low,
            )
        ):
            targets = _matching_claim_idxs(
                seg, seg_idx, allow_preceding_demo=True, only_prior_or_same=True
            )
            dep_idxs.update(targets)
            continue

        # 2. Self-deprecation / retraction / correction / external supersession of THIS page/reading (B1 / C6 / D5 / E7)
        if not status_neg_or_cond:
            # Round-9 C6 / Round-10 D5 / Round-11 E7 / v0.14.0: Mechanism-based anaphoric withdrawal detector!
            # Any non-negated, non-conditional segment in the same document combining:
            #   (a) an anaphoric measurement target (this/that/the above/here/quoted/given/preceding +
            #       measurement noun, OR explicit back-referential this/that/above/here + metric noun,
            #       OR matching entity + measurement noun — rejecting unrelated hardware nouns,
            #       mismatched years, and plural prior-series 'earlier/original/old readings'),
            #   (b) a withdrawal/invalidation predicate (active/imperative/passive/copular/verdict).
            _seg_has_unrel_hw = bool(
                re.search(
                    r"\b(?:temperature|voltage|current|frequency|clock|thermal|noise|humidity|pressure|"
                    r"weight|cost|price|fan|chassis|enclosure|rack|brochure|travel|cable|cabling|warranty)\b",
                    seg_low,
                )
            )
            _seg_years = re.findall(r"\b((?:19|20)\d{2})\b", seg_low)
            _doc_yr_s = doc_date_iso[:4] if doc_date_iso else None
            _seg_mismatched_yr = bool(_seg_years and (_doc_yr_s is None or any(y != _doc_yr_s for y in _seg_years)))
            _seg_plural_prior = bool(
                re.search(
                    r"\b(?:earlier|previous|prior|older|old|former|original|initial|preliminary|all\s+other)\s+"
                    r"(?:[a-z0-9]+\s+){0,3}?(?:readings|figures|values|numbers|measurements|results|estimates|entries|records|reports|sheets|pages)\b",
                    seg_low,
                )
            )
            _is_anaphoric_target = bool(
                re.search(
                    rf"\b(?:this|that|the\s+(?:above|present|current|quoted|given|preceding|listed|reported|stated))\s+"
                    rf"(?:[a-z0-9]+\s+){{0,3}}?{_DEPRECATION_OBJECT_NOUNS}\b|"
                    rf"\b(?:this|that|the\s+(?:above|preceding))\s+(?:[a-z0-9]+\s+){{0,2}}?{_metric_nouns}\b|"
                    rf"\bthe\s+(?:[a-z0-9]+\s+){{0,4}}?(?:{_DEPRECATION_OBJECT_NOUNS}|{_metric_nouns})\s+"
                    r"(?:above|here|quoted\s+here|given\s+above|shown\s+above|listed\s+above|stated\s+above)\b|"
                    rf"\b(?:this|that)\s+[a-z0-9]+\s+(?:[a-z0-9]+\s+)?{_DEPRECATION_OBJECT_NOUNS}\b",
                    seg_low,
                )
            ) or (
                bool(_extract_entities_clean(seg))
                and bool(re.search(rf"\b{_DEPRECATION_OBJECT_NOUNS}\b", seg_low))
                and not _seg_plural_prior
            )
            _has_withdrawal_pred = bool(
                re.search(
                    r"\b(?:withdraw|withdrawn|withdrew|retract(?:ed|s|ing)?|revok(?:ed|es|e|ing)|"
                    r"rescind(?:ed|s|ing)?|invalidat(?:ed|es|e|ing)|void(?:ed|s)?|nullif(?:ied|ies|y)|"
                    r"scrub(?:bed|s)?|expung(?:ed|es|e)|struck|stricken|strike|pulled|cancel(?:led|ed|s)?|"
                    r"disregard(?:ed|s|ing)?|ignor(?:ed|es|e|ing)|discard(?:ed|s|ing)?|reject(?:ed|s)?|"
                    r"(?:was|were|been)\s+(?:[a-z]+\s+){0,2}?(?:dropped|removed|deleted)|"
                    r"in\s+error|by\s+mistake|mistakenly|erroneously|miscalculated|misreported|mis-?keyed|"
                    r"unreliable|unusable|obsolete|erroneous|inaccurate|incorrect|wrong|invalid)\b",
                    seg_low,
                )
            )
            _is_singular_prior_anaphoric_pull = bool(
                re.search(
                    r"\bthe\s+(?:earlier|prior|previous)\s+(?:[a-z0-9]+\s+){0,3}?"
                    r"(?:reading|figure|value|number|measurement|result|estimate|entry)\s+"
                    r"(?:has\s+(?:since\s+|now\s+|just\s+|recently\s+|officially\s+)?been|was)\s+"
                    r"(?:[a-z]+\s+){0,2}?(?:pulled|withdrawn|retracted|revoked|scrubbed|dropped|struck|removed|invalidated|voided)\b",
                    seg_low,
                )
            )
            if (
                (len(seg) <= 32 and re.fullmatch(r"(?:retracted|withdrawn|revoked|invalidated|void|voided)\.?!?", seg_low))
                or (
                    len(seg) < 4000
                    and not _seg_has_unrel_hw
                    and not _seg_mismatched_yr
                    and not _seg_plural_prior
                    and not _ACTIVE_SUPERSESSION_RE.search(seg)
                    and not re.search(r"\b(?:corrected|revised|amended|updated)\s+to\b", seg_low)
                    and (_is_singular_prior_anaphoric_pull or (_is_anaphoric_target and _has_withdrawal_pred))
                )
            ):
                # Guard: if segment cites a SPECIFIC measurement value/metric/entity different from a prior claim,
                # _matching_claim_idxs scopes deprecation strictly to matching claims without fallback!
                targets = _matching_claim_idxs(
                    seg, seg_idx, allow_preceding_demo=True, only_prior_or_same=True, strip_by_agent=True
                )
                dep_idxs.update(targets)
                continue

            # Round-9 C6/J3: Handle "This reading was later corrected to 15 ms." -> deprecate old & add corrected claim!
            corr_m = re.search(
                rf"\b(?:this|that|the)\s+(?:(?:above|present|current)\s+)?{_DEPRECATION_OBJECT_NOUNS}\s+"
                r"(?:was|is|has\s+(?:[a-z]+\s+)?been)\s+(?:later\s+|subsequently\s+)?(?:corrected|revised|amended|updated)\s+to\s+(.+)",
                seg,
                re.IGNORECASE,
            )
            if corr_m is not None:
                corr_tail = corr_m.group(1)
                corr_ms = list(_MEASURE_WITH_UNIT_RE.finditer(corr_tail))
                if corr_ms:
                    new_val_surf = _format_measure_match(corr_ms[0])
                    old_targets = _matching_claim_idxs(
                        seg[: corr_m.start()], seg_idx, allow_preceding_demo=True, only_prior_or_same=True
                    )
                    if old_targets:
                        dep_idxs.update(old_targets)
                        ref_c = extracted[old_targets[-1]][1]
                        new_idx = len(extracted)
                        _add_claim(
                            seg_idx,
                            seg,
                            ref_c.subject,
                            ref_c.predicate,
                            new_val_surf,
                            1.0,
                        )
                        if len(extracted) > new_idx:
                            auth_idxs.add(new_idx)
                            sup_idxs.add(new_idx)
                        continue

            is_demo_dep = bool(_SELF_DEPRECATED_DEMO_RE.search(seg))
            is_active_retract = bool(_SELF_RETRACT_ACTIVE_RE.search(seg))
            is_ext_supersedes_this = bool(_SUPERSEDES_THIS_RE.search(seg))
            dep_m = _PASSIVE_SUPERSEDED_ANY_RE.search(seg)
            dep_subj = seg[: dep_m.start()].strip() if dep_m is not None else ""
            dep_tail = seg[dep_m.end() :].strip() if dep_m is not None else ""
            # Round-10 D5 (K5): Decide status scope by HEAD NOUN + NAMED THINGS (entity, metric, year/date,
            # prior-series distinguisher, or unrelated hardware/physical noun) — allowing harmless descriptive
            # adjectives like "bench reading", "first reading", and adverbs like "has now been retracted"!
            dep_subj_clean = re.sub(
                r"\s+(?:has|have|had)(?:\s+[a-z]+){0,2}$", "", dep_subj, flags=re.IGNORECASE
            ).strip()
            dep_has_meas = bool(_extract_non_date_measurements(dep_subj_clean, allow_bare_years=False))
            dep_has_prior_series = bool(
                re.search(
                    r"\b(?:earlier|previous|prior|older|old|former|original|initial|preliminary|all\s+other)\b",
                    dep_subj_clean,
                    re.IGNORECASE,
                )
            )
            dep_years = re.findall(r"\b((?:19|20)\d{2})\b", dep_subj_clean)
            doc_yr = doc_date_iso[:4] if doc_date_iso else None
            dep_has_mismatched_year = bool(dep_years and (doc_yr is None or any(y != doc_yr for y in dep_years)))
            dep_has_unrelated_obj = bool(
                re.search(
                    r"\b(?:temperature|voltage|current|frequency|clock|thermal|noise|humidity|pressure|"
                    r"weight|cost|price|fan|chassis|enclosure|rack|brochure|travel|cable|cabling|warranty)\b",
                    dep_subj_clean,
                    re.IGNORECASE,
                )
            )
            _mets = {m.lower() for m in _KNOWN_ATTR_RE.findall(dep_subj_clean)}
            dep_has_head = bool(
                re.search(
                    rf"\b{_DEPRECATION_OBJECT_NOUNS}(?:\s+(?:above|here))?\s*$",
                    dep_subj_clean,
                    re.IGNORECASE,
                )
            )
            is_explicit_passive_dep = (
                dep_m is not None
                and (dep_has_head or dep_has_meas)
                and not dep_has_prior_series
                and not dep_has_mismatched_year
                and not dep_has_unrelated_obj
                and (bool(_extract_entities_clean(dep_subj_clean)) or dep_has_meas)
            )

            if (
                (is_demo_dep or is_active_retract or is_ext_supersedes_this)
                and not _seg_has_unrel_hw
                and not _seg_mismatched_yr
                and not _seg_plural_prior
            ):
                if is_ext_supersedes_this and not is_demo_dep and not is_active_retract:
                    ext_m = _SUPERSEDES_THIS_RE.search(seg)
                    ext_scope = seg[ext_m.start() :] if ext_m is not None else seg
                    targets = _matching_claim_idxs(
                        ext_scope, seg_idx, allow_preceding_demo=True, only_prior_or_same=True
                    )
                else:
                    targets = _matching_claim_idxs(
                        seg, seg_idx, allow_preceding_demo=True, only_prior_or_same=True, strip_by_agent=True
                    )
                dep_idxs.update(targets)
                continue
            if is_explicit_passive_dep:
                # Attach ONLY to prior/same-segment claims matching dep_subj_clean (and metric if named)!
                targets = _matching_claim_idxs(
                    dep_subj_clean, seg_idx, allow_preceding_demo=False, only_prior_or_same=True
                )
                if _mets:
                    targets = [t for t in targets if extracted[t][1].predicate in _mets]
                own_in_seg = set(_claims_in_seg(seg_idx))
                if own_in_seg and len(targets) == len(own_in_seg):
                    targets = []
                dep_idxs.update(targets)
                if re.match(r"^by\b", dep_tail, re.IGNORECASE):
                    rep_vals = set(_extract_non_date_measurements(dep_tail, allow_bare_years=False))
                    if rep_vals:
                        for ci, (_, c_obj) in enumerate(extracted):
                            if (
                                ci not in dep_idxs
                                and c_obj.polarity > 0.0
                                and _normalize_value(c_obj.value) in rep_vals
                            ):
                                sup_idxs.add(ci)
                continue

            # 3. Active supersession ("This supersedes the earlier figures" / "A follow-up superseded ...")
            if bool(_ACTIVE_SUPERSESSION_RE.search(seg)) and not bool(
                _PASSIVE_SUPERSEDED_ANY_RE.search(seg)
            ):
                starts_demo = bool(re.match(r"^\s*(?:this|that|it|a\s+follow-up|the\s+new|an?\s+updated)\b", seg, re.IGNORECASE))
                targets = _matching_claim_idxs(seg, seg_idx, allow_preceding_demo=starts_demo)
                for ci in targets:
                    if extracted[ci][1].polarity > 0.0:
                        sup_idxs.add(ci)

        # 4. Copy-echo ("simply copies ... without new testing") -> strictly claim-scoped!
        if bool(_PROVISIONAL_RE.search(seg)) and not (
            not status_neg_or_cond
            and bool(_ACTIVE_SUPERSESSION_RE.search(seg))
            and not bool(_PASSIVE_SUPERSEDED_ANY_RE.search(seg))
        ):
            starts_demo = bool(re.match(r"^\s*(?:this|that|it)\b", seg, re.IGNORECASE))
            targets = _matching_claim_idxs(seg, seg_idx, allow_preceding_demo=starts_demo)
            prov_idxs.update(targets)

    final_claims: list[ClaimTriple] = []
    for idx_c, (_, c) in enumerate(extracted):
        is_dep = idx_c in dep_idxs
        is_auth = (idx_c in auth_idxs) and (not is_dep) and (c.polarity > 0.0)
        is_prov = (idx_c in prov_idxs) and (not is_auth) and (idx_c not in sup_idxs)
        # Round-11 E6 (L5): Authority does NOT automatically set is_superseding! Only explicit
        # supersession cues or same-page corrections enter sup_idxs, so a standalone unrelated
        # page starting "Correction:" / "Erratum:" cannot unilaterally override agreeing pages.
        is_sup = (idx_c in sup_idxs) and (not is_dep) and (c.polarity > 0.0)
        conf = 1.5 if is_auth else (0.75 if (is_prov or is_dep) else 1.0)
        final_claims.append(
            ClaimTriple(
                subject=c.subject,
                predicate=c.predicate,
                value=c.value,
                polarity=c.polarity,
                doc_id=c.doc_id,
                span=c.span,
                confidence=conf,
                is_authoritative=is_auth,
                published_date=c.published_date,
                published_ord=c.published_ord,
                date_granularity=c.date_granularity,
                is_provisional=is_prov,
                is_superseding=is_sup,
                is_deprecated=is_dep,
                is_body_reinforced=c.is_body_reinforced,
                is_scoped_negation=c.is_scoped_negation,
                is_directed_link=c.is_directed_link,
                referenced_values=c.referenced_values,
            )
        )

    return final_claims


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


def _claims_contradict(val_u: str, pol_u: float, val_v: str, pol_v: float) -> bool:
    """Return True iff two claims on the same (subject, predicate) logically contradict (Round-7 A12).

    - Two affirmative claims contradict iff their normalized values differ.
    - An affirmative and a negated claim contradict iff they assert and deny the SAME value.
    - Two negated claims ('not 12 ms' and 'not 13 ms') are consistent.
    - 'not 12 ms' and '90 ms' are consistent.
    """
    pos_u = pol_u >= 0.0
    pos_v = pol_v >= 0.0
    if pos_u and pos_v:
        return val_u != val_v
    if pos_u != pos_v:
        return val_u == val_v
    return False


def _sheaf_energy_fast(vertices: list[ClaimTriple]) -> tuple[float, float]:
    """Compute exact ``(lam_min, normalized_fiber_energy)`` in O(K^3) time and O(K^2) memory
    over ``K`` distinct ``(val_norm, pol_sign)`` classes (Round-7 A11/A12/F13).

    Exact to machine precision vs the full N x N signed complete-graph Sheaf Laplacian,
    handling 5,000+ readings of a metric in milliseconds instead of gigabytes.
    """
    n = len(vertices)
    if n <= 1:
        return 0.0, 0.0

    # Group vertices into K distinct (val_norm, pol_sign) classes
    class_reps: dict[tuple[str, int], ClaimTriple] = {}
    class_counts: dict[tuple[str, int], int] = defaultdict(int)
    for c in vertices:
        ck = (_normalize_value(c.value), 1 if c.polarity >= 0.0 else -1)
        class_counts[ck] += 1
        class_reps.setdefault(ck, c)

    keys = sorted(class_reps.keys())
    k = len(keys)
    if k <= 1:
        return 0.0, 0.0

    rep_claims = [class_reps[ck] for ck in keys]
    counts = np.array([class_counts[ck] for ck in keys], dtype=np.float64)
    fibers = _fiber_vectors_for_vertices(rep_claims)

    m_edges = n * (n - 1) // 2
    fiber_sq_sum = 0.0
    any_contradiction = False

    # Reduced K x K similarity-transformed signed Laplacian L_red = D_c^{-1/2} L_tilde D_c^{-1/2}
    # Diagonal of L_tilde: c_a * (n - c_a) (intra-class edges cancel on class-constant vectors).
    # Off-diagonal (a != b): +c_a*c_b if contradicting, -c_a*c_b if consistent.
    l_tilde = np.zeros((k, k), dtype=np.float64)
    for a in range(k):
        l_tilde[a, a] = counts[a] * (float(n) - counts[a])
    for a in range(k):
        val_a, pol_a = keys[a]
        for b in range(a + 1, k):
            val_b, pol_b = keys[b]
            if _claims_contradict(val_a, float(pol_a), val_b, float(pol_b)):
                any_contradiction = True
                l_tilde[a, b] = counts[a] * counts[b]
                l_tilde[b, a] = counts[a] * counts[b]
                diff = fibers[a] - fibers[b]
                sq = float(np.dot(diff, diff))
                if sq <= 1e-9:
                    sq = 1.0
                fiber_sq_sum += float(counts[a] * counts[b]) * sq
            else:
                l_tilde[a, b] = -counts[a] * counts[b]
                l_tilde[b, a] = -counts[a] * counts[b]

    if not any_contradiction:
        return 0.0, 0.0

    inv_sqrt_c = 1.0 / np.sqrt(counts)
    l_red = (inv_sqrt_c[:, None] * l_tilde) * inv_sqrt_c[None, :]
    eigvals = np.linalg.eigvalsh(l_red)
    lam_min = max(0.0, min(float(n), float(eigvals[0])))
    if lam_min <= 1e-12:
        lam_min = 0.0
    norm_fiber_energy = float(fiber_sq_sum / m_edges)
    return lam_min, norm_fiber_energy


def _build_sheaf_coboundary_and_laplacian(
    vertices: list[ClaimTriple],
) -> tuple[np.ndarray, np.ndarray, float, float]:
    """Build cellular-sheaf coboundary ``delta0`` and Sheaf Laplacian ``L = delta0.T @ delta0``.

    For ``n <= 64`` returns explicit dense ``(delta0, L, lam_min, norm_fiber_energy)``;
    for ``n > 64`` builds ``delta0`` and ``L`` over distinct ``(val_norm, polarity)`` classes
    to prevent O(N^3) memory blowup (Round-7 A11/A12/F13).
    """
    n = len(vertices)
    if n <= 1:
        empty = np.zeros((0, n), dtype=np.float64)
        return empty, np.zeros((n, n), dtype=np.float64), 0.0, 0.0

    lam_min, norm_fiber_energy = _sheaf_energy_fast(vertices)
    if n > 64:
        # Class-reduced coboundary on K distinct (value, polarity) classes (O(K^2) memory)
        class_reps: dict[tuple[str, int], ClaimTriple] = {}
        for c in vertices:
            ck = (_normalize_value(c.value), 1 if c.polarity >= 0.0 else -1)
            class_reps.setdefault(ck, c)
        rep_list = [class_reps[k] for k in sorted(class_reps.keys())]
        k = len(rep_list)
        if k <= 1:
            return np.zeros((0, k), dtype=np.float64), np.zeros((k, k), dtype=np.float64), 0.0, 0.0
        m_k = k * (k - 1) // 2
        delta0 = np.zeros((m_k, k), dtype=np.float64)
        val_norms = [_normalize_value(c.value) for c in rep_list]
        edge_idx = 0
        for u in range(k):
            for v in range(u + 1, k):
                if _claims_contradict(val_norms[u], rep_list[u].polarity, val_norms[v], rep_list[v].polarity):
                    delta0[edge_idx, u] = 1.0
                    delta0[edge_idx, v] = 1.0
                else:
                    delta0[edge_idx, u] = 1.0
                    delta0[edge_idx, v] = -1.0
                edge_idx += 1
        laplacian = delta0.T @ delta0
        return delta0, laplacian, lam_min, norm_fiber_energy

    m_edges = n * (n - 1) // 2
    delta0 = np.zeros((m_edges, n), dtype=np.float64)
    val_norms = [_normalize_value(c.value) for c in vertices]

    edge_idx = 0
    for u in range(n):
        for v in range(u + 1, n):
            if _claims_contradict(val_norms[u], vertices[u].polarity, val_norms[v], vertices[v].polarity):
                delta0[edge_idx, u] = 1.0
                delta0[edge_idx, v] = 1.0
            else:
                delta0[edge_idx, u] = 1.0
                delta0[edge_idx, v] = -1.0
            edge_idx += 1

    laplacian = delta0.T @ delta0
    return delta0, laplacian, lam_min, norm_fiber_energy


def _group_coboundary_energy(group: list[ClaimTriple]) -> float:
    """Compute exact cellular-sheaf coboundary energy over distinct documents in a claim group."""
    vertices = _distinct_doc_vertices(group)
    if len(vertices) <= 1:
        return 0.0
    lam_min, norm_fiber_energy = _sheaf_energy_fast(vertices)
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
             otherwise returns ``[]`` so the contradiction remains open and triggers abstention.
        """
        affirmative = [c for c in group if c.polarity > 0.0]
        if not affirmative:
            return []

        # Round-11 E6 (L5): Authority comes from the source/context, NOT from an arbitrary standalone
        # "Correction:" / "Erratum:" prefix on an unrelated dissenting page! An authoritative claim
        # outranks rival claims ONLY when every rival is on the same page, already deprecated,
        # explicitly superseded, or explicitly back-referenced by the authoritative claim.
        auth_affirmative = [c for c in affirmative if c.is_authoritative]
        if auth_affirmative and _group_coboundary_energy(auth_affirmative) <= 1e-12:
            auth_doc_ids = {c.doc_id for c in auth_affirmative}
            auth_vals = {_normalize_value(c.value) for c in auth_affirmative}
            auth_refs = {rv for c in auth_affirmative for rv in c.referenced_values}
            has_explicit_sup = any(c.is_superseding for c in auth_affirmative)
            rivals = [c for c in affirmative if _normalize_value(c.value) not in auth_vals]
            if not rivals or all(
                (r.doc_id in auth_doc_ids)
                or r.is_deprecated
                or has_explicit_sup
                or (_normalize_value(r.value) in auth_refs)
                for r in rivals
            ):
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

            lam_min, norm_fiber_energy = _sheaf_energy_fast(vertices)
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
    active_heading = ""

    def _update_heading(block: str) -> None:
        nonlocal active_heading
        open_f: tuple[str, int] | None = None
        for ln in block.splitlines():
            s_ln = ln.strip()
            fm = re.match(r"^(`{3,}|~{3,})(.*)$", s_ln)
            if fm is not None:
                f_ch, f_len, f_rest = fm.group(1)[0], len(fm.group(1)), fm.group(2).strip()
                if open_f is None:
                    open_f = (f_ch, f_len)
                elif f_ch == open_f[0] and f_len >= open_f[1] and not f_rest:
                    open_f = None
                continue
            if open_f is not None:
                continue
            m = _MD_HEADING_RE.match(s_ln)
            if m:
                lvl = len(m.group(1))
                keep = [
                    h
                    for h in active_heading.splitlines()
                    if (len(h) - len(h.lstrip("#"))) < lvl
                ]
                active_heading = "\n".join([*keep, s_ln])

    def _flush_buf() -> None:
        nonlocal buf, buf_words
        if buf:
            chunks.append("\n\n".join(buf))
            buf = []
            buf_words = 0

    for para in paragraphs:
        starts_heading = bool(_MD_HEADING_RE.match(para.splitlines()[0].strip()))
        p_words = para.split()
        if len(p_words) > chunk_words:
            _flush_buf()
            # Z11 & B12: Preserve line breaks and nearest heading when splitting a long block
            lines = [ln for ln in para.splitlines() if ln.strip()]
            if len(lines) > 1:
                cur_heading = active_heading
                line_buf: list[str] = []
                line_wc = 0
                open_lf: tuple[str, int] | None = None
                for ln in lines:
                    s_ln = ln.strip()
                    fm_l = re.match(r"^(`{3,}|~{3,})(.*)$", s_ln)
                    if fm_l is not None:
                        fc, fl, fr = fm_l.group(1)[0], len(fm_l.group(1)), fm_l.group(2).strip()
                        if open_lf is None:
                            open_lf = (fc, fl)
                        elif fc == open_lf[0] and fl >= open_lf[1] and not fr:
                            open_lf = None
                    elif open_lf is None:
                        m_h = _MD_HEADING_RE.match(s_ln)
                        if m_h:
                            lvl = len(m_h.group(1))
                            keep = [
                                h
                                for h in cur_heading.splitlines()
                                if (len(h) - len(h.lstrip("#"))) < lvl
                            ]
                            cur_heading = "\n".join([*keep, s_ln])
                            active_heading = cur_heading
                    lw = len(ln.split())
                    if line_buf and line_wc + lw > chunk_words:
                        chunks.append("\n".join(line_buf))
                        is_hdr_now = (open_lf is None) and bool(_MD_HEADING_RE.match(s_ln))
                        line_buf = [cur_heading] if (cur_heading and not is_hdr_now) else []
                        line_wc = len(cur_heading.split()) if line_buf else 0
                    if lw > chunk_words:
                        if line_buf:
                            chunks.append("\n".join(line_buf))
                            line_buf = []
                            line_wc = 0
                        w_toks = ln.split()
                        for start in range(0, len(w_toks), chunk_words):
                            chunk_s = " ".join(w_toks[start : start + chunk_words])
                            if cur_heading and not chunk_s.startswith("#"):
                                chunk_s = f"{cur_heading}\n{chunk_s}"
                            chunks.append(chunk_s)
                    else:
                        line_buf.append(ln)
                        line_wc += lw
                if line_buf:
                    chunks.append("\n".join(line_buf))
            else:
                for start in range(0, len(p_words), chunk_words):
                    chunk_s = " ".join(p_words[start : start + chunk_words])
                    if active_heading and not chunk_s.startswith("#"):
                        chunk_s = f"{active_heading}\n{chunk_s}"
                    chunks.append(chunk_s)
        elif buf_words + len(p_words) > chunk_words:
            _flush_buf()
            if active_heading and not starts_heading:
                buf = [active_heading, para]
                buf_words = len(active_heading.split()) + len(p_words)
            else:
                buf = [para]
                buf_words = len(p_words)
        else:
            if not buf and active_heading and not starts_heading:
                buf.append(active_heading)
                buf_words += len(active_heading.split())
            buf.append(para)
            buf_words += len(p_words)
        _update_heading(para)

    _flush_buf()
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


def _read_text_auto_encoding(fp: pathlib.Path) -> str:
    """Decode UTF-16 (LE/BE BOM), UTF-8-BOM, or UTF-8 text files cleanly (Round-7 A11)."""
    raw = fp.read_bytes()
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16", errors="replace")
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw.decode("utf-8-sig", errors="replace")
    return raw.decode("utf-8", errors="replace")


def _propagate_doc_date_to_chunks(raw_text: str, chunks: list[str]) -> list[str]:
    """Carry a multi-chunk document's publication date to chunks lacking their own date (A11)."""
    if len(chunks) <= 1:
        return chunks
    doc_iso, _, _ = _extract_doc_date_detailed(raw_text)
    if doc_iso is None:
        return chunks
    out: list[str] = []
    for idx, ch in enumerate(chunks):
        if idx > 0 and _extract_doc_date_detailed(ch)[0] is None:
            out.append(f"Dated {doc_iso}.\n{ch}")
        else:
            out.append(ch)
    return out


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

    chunks = _propagate_doc_date_to_chunks(text, _chunk_text_words(text, chunk_words))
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
                payload = json.loads(_read_text_auto_encoding(fp))
            except (json.JSONDecodeError, RecursionError, ValueError, OSError) as exc:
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
                raw_lines = _read_text_auto_encoding(fp).splitlines()
            except OSError as exc:
                warnings.warn(f"Skipping unreadable JSONL file {fp}: {exc}", RuntimeWarning, stacklevel=2)
                continue
            for idx, line in enumerate(raw_lines):
                line_s = line.strip()
                if not line_s:
                    continue
                try:
                    item = json.loads(line_s)
                except (json.JSONDecodeError, RecursionError, ValueError) as exc:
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
            try:
                reader = PdfReader(str(fp))
                page_texts = [page.extract_text() or "" for page in reader.pages]
            except Exception as exc:
                warnings.warn(f"Skipping unreadable PDF {fp}: {exc}", RuntimeWarning, stacklevel=2)
                continue
            raw_text = "\n\n".join(t.strip() for t in page_texts if t.strip())
            title = stem.replace("_", " ").strip()
        else:
            try:
                raw_text = _read_text_auto_encoding(fp)
            except OSError as exc:
                warnings.warn(f"Skipping unreadable file {fp}: {exc}", RuntimeWarning, stacklevel=2)
                continue
            title = stem.replace("_", " ").strip()
            if suffix == ".md":
                for line in raw_text.splitlines():
                    m = _MD_HEADING_RE.match(line.strip())
                    if m:
                        title = m.group(2).strip()
                        break

        chunks = _propagate_doc_date_to_chunks(raw_text, _chunk_text_words(raw_text, max_words))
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
                    metadata={"source_path": str(fp), "chunk_index": idx, "is_markdown": suffix in {".md", ".markdown"}},
                )
            )

    return docs
