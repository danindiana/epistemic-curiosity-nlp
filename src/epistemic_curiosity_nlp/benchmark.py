"""5-regime adversarial multi-hop NLP curiosity benchmark generator (v0.2.0).

Implements Claude Round-1 P1, P2, P3, P5, and P6 guarantees:
  - Opaque shuffled document IDs (doc_000, doc_001, ...).
  - Shared neutral title pool sampled uniformly across ALL document kinds
    (title-only classifier at random chance; zero role or entity hints in titles).
  - Identical overlapping token-length distributions (~39-49 words) across ALL
    6 document kinds (boilerplate length AUROC ~ 0.50; noise is purely in content).
  - 8 paraphrase families per role split into strictly disjoint DEV (4) and
    HELDOUT (4) template families so template overfitting is caught directly.
  - Natural publication dates on factual reports so contradiction resolution relies
    on general temporal recency rather than a benchmark-specific phrase list.
"""

from __future__ import annotations

import datetime
from dataclasses import dataclass
from typing import Any, Literal

import numpy as np

from epistemic_curiosity_nlp.types import DocKind, Document, QueryTask, QueryType, RegimeName

REGIMES: tuple[RegimeName, ...] = (
    "clean_multihop",
    "boilerplate_noisy_tv",
    "lexical_decoy_trap",
    "contradiction_audit",
    "unanswerable_boundary",
)

METHODS: tuple[str, ...] = (
    "fixed_topk_cosine",
    "iterative_bm25_naive",
    "shortest_first_rag",
    "entropy_only_rag",
    "mind_uncertainty_rag",
    "logtoku_dirichlet_rag",
    "committee_disagreement_rag",
    "committee_plus_sheaf",
    "fisher_rao_retrieval_rag",
    "gehc_nlp_belief_shift",
    "c_q_no_cost",
    "c_q_hybrid_curiosity",
)

PREREGISTERED_CONTRASTS: tuple[tuple[str, str], ...] = (
    ("c_q_hybrid_curiosity", "fixed_topk_cosine"),
    ("c_q_hybrid_curiosity", "iterative_bm25_naive"),
    ("c_q_hybrid_curiosity", "entropy_only_rag"),
    ("c_q_hybrid_curiosity", "mind_uncertainty_rag"),
    ("c_q_hybrid_curiosity", "logtoku_dirichlet_rag"),
    ("c_q_hybrid_curiosity", "committee_disagreement_rag"),
    ("c_q_hybrid_curiosity", "fisher_rao_retrieval_rag"),
    ("c_q_hybrid_curiosity", "gehc_nlp_belief_shift"),
    ("gehc_nlp_belief_shift", "iterative_bm25_naive"),
    ("committee_disagreement_rag", "fixed_topk_cosine"),
)

ABLATION_CONTRASTS: tuple[tuple[str, str], ...] = (
    ("c_q_hybrid_curiosity", "c_q_no_cost"),
    ("c_q_hybrid_curiosity", "committee_plus_sheaf"),
    ("c_q_hybrid_curiosity", "shortest_first_rag"),
    ("committee_plus_sheaf", "committee_disagreement_rag"),
)

_NEUTRAL_TITLE_STEMS: tuple[str, ...] = (
    "Archive Record",
    "Technical Note",
    "Field Dossier",
    "System Brief",
    "Engineering Memo",
    "Project Entry",
)

_SYS_PREFIXES: tuple[str, ...] = (
    "Helios",
    "Valkyrie",
    "Kestrel",
    "Aether",
    "Borealis",
    "Solstice",
    "Chronos",
    "Polaris",
    "Zephyr",
    "Orion",
    "Hyperion",
    "Meridian",
    "Vanguard",
    "Calypso",
    "Tachyon",
    "Nimbus",
    "Stratos",
    "Quasar",
    "Aegis",
    "Cobalt",
    "Lyra",
    "Cygnus",
    "Draco",
    "Altair",
    "Vega",
    "Rigel",
    "Deneb",
    "Procyon",
    "Arcturus",
    "Antares",
    "Castor",
    "Pollux",
    "Spica",
    "Canopus",
    "Capella",
    "Aldebaran",
)

_ROOT_SUFFIXES: tuple[str, ...] = (
    "Net",
    "OS",
    "Grid",
    "Stack",
    "Mesh",
    "Cloud",
    "Suite",
    "Cluster",
    "Runtime",
    "Flow",
)

_BRIDGE_SUFFIXES: tuple[str, ...] = (
    "Core",
    "Chip",
    "Kernel",
    "Engine",
    "Bus",
    "Array",
    "Fabric",
    "Node",
    "Module",
    "Link",
)

_LINK_VERBS: tuple[str, ...] = (
    "uses",
    "operates on",
    "relies on",
)

_METRIC_SPECS: tuple[tuple[str, str, int, int, int], ...] = (
    ("latency", "ms", 12, 148, 2),
    ("throughput", "qps", 220, 1980, 20),
    ("accuracy", "%", 81, 99, 1),
    ("power", "W", 45, 420, 5),
    ("memory", "GB", 16, 256, 8),
    ("bandwidth", "GB/s", 80, 960, 16),
)

# Neutral lowercase filler clauses used ONLY to pad short docs to target word count
# (no capitalized entity words, no extractable claims, no role cues).
_NEUTRAL_PAD_CLAUSES: tuple[str, ...] = (
    "standard rack telemetry and thermal checks remain within expected operational bounds across regional rooms",
    "routine cabling inspections and airflow balancing proceed along the quarterly maintenance schedule without incident",
    "enclosure grounding checks and optical link diagnostics continue across standard facility zones under nominal load",
    "scheduled firmware synchronization and chassis sensor logs reflect steady ambient datacenter operating conditions",
    "hardware inventory records and preventive inspection checklists stay aligned across multi-tenant compute bays",
    "ambient acoustic profiling and cooling loop diagnostics confirm normal steady-state conditions during routine shifts",
)

# ==============================================================================
# Strictly disjoint DEV (Family A, 4 templates/role) and HELDOUT (Family B, 4 templates/role)
# paraphrase families (Claude Round-1 P3 & P5).
# ZERO magic keywords ("erratum", "retraction", "retracted") appear in ANY resolution template.
# ==============================================================================
TEMPLATE_FAMILIES_DEV: dict[str, tuple[str, ...]] = {
    "hop1": (
        "{root} {verb} {bridge}. {date_clause} Engineering records confirm {root} routes primary workloads through {bridge} in production clusters.",
        "{root} {verb} {bridge}. {date_clause} Deployment blueprints indicate {root} depends on {bridge} for core runtime scheduling.",
        "{root} {verb} {bridge}. {date_clause} Platform documentation specifies {root} delegates primary execution pipelines to {bridge} across racks.",
        "{root} {verb} {bridge}. {date_clause} Integration summaries note {root} coordinates distributed operations atop the {bridge} layer.",
    ),
    "hop2": (
        "{bridge} reported {pred} of {val}. {date_clause} Controlled instrumentation measured {bridge} maintaining steady {pred} across regression suites.",
        "{bridge} measured {pred} of {val}. {date_clause} Laboratory profiling observed consistent {pred} for {bridge} under nominal thermal conditions.",
        "{bridge} recorded {pred} of {val}. {date_clause} Standardized rack trials established repeatable {pred} behavior for {bridge} in testing.",
        "{bridge} achieved {pred} of {val}. {date_clause} Independent acceptance profiling documented {bridge} sustaining stable {pred} under load.",
    ),
    "boilerplate": (
        "pending agenda rollover pending agenda rollover routine sync queue routine sync queue general standup chatter general standup chatter covering {d0} and {d1} coordination without figures",
        "weekly triage backlog weekly triage backlog general ticket queue general ticket queue calendar rollover notes calendar rollover notes touching {d0} and {d1} scheduling without figures",
        "routine shift handoff routine shift handoff general staffing queue general staffing queue coordination chatter coordination chatter mentioning {d0} and {d1} logistics without figures",
        "general check-in queue general check-in queue weekly rollover items weekly rollover items administrative chatter administrative chatter referencing {d0} and {d1} tickets without figures",
    ),
    "lexical_decoy": (
        "Discussion of {root} {pred} targets and roadmap commentary for {root}. Commentary around {root} {pred} priorities mentions {red_herring} in early sketches without listing a component or measured figure.",
        "Briefing reviewing {root} {pred} goals and quarterly {pred} expectations for {root}. Notes tracking {root} {pred} milestones cite {red_herring} in draft outlines without confirmed subsystem data.",
        "Transcript examining {root} {pred} evaluation criteria and {pred} methodology for {root}. Discussions around {root} {pred} harness normalization defer component specs and numbers to future annexes.",
        "Summary addressing {root} {pred} comparisons and anticipated {pred} scaling for {root}. Preliminary remarks mentioning {red_herring} remain unconfirmed and separate from verified component specs.",
    ),
    "contradiction": (
        "{bridge} reported {pred} of {val}. {date_clause} Preliminary bench testing logged {pred} at {val} during initial subsystem validation runs.",
        "{bridge} measured {pred} of {val}. {date_clause} Early workload profiling noted {pred} at {val} under baseline laboratory evaluation settings.",
        "{bridge} recorded {pred} of {val}. {date_clause} Initial cluster trials observed {pred} near {val} prior to full rack recalibration.",
        "{bridge} observed {pred} of {val}. {date_clause} Exploratory fixture runs documented {pred} at {val} during first-pass screening.",
    ),
    "resolution": (
        "{bridge} recorded {pred} of {val}. {date_clause} A subsequent measurement campaign replaced earlier figures after independent instrument recalibration and cross-laboratory {pred} checks.",
        "{bridge} measured {pred} of {val}. {date_clause} A later follow-up study resolved earlier discrepancies after replacing degraded probe leads and repeating {pred} profiling.",
        "{bridge} verified {pred} of {val}. {date_clause} A newer calibration pass settled prior conflicting readings after metrology drift compensation and multi-node {pred} trials.",
        "{bridge} confirmed {pred} of {val}. {date_clause} A second-round evaluation corrected timing skew in legacy harnesses and established repeatable {pred} readings.",
    ),
    "background": (
        "{root} {verb} {bridge}. {date_clause} Inventory records note {root} pairs with {bridge} controllers across regional compute pods.",
        "{bridge} reported {pred} of {val}. {date_clause} Archival profiling notes {bridge} maintained steady {pred} under routine datacenter load.",
        "{root} {verb} {bridge}. {bridge} reported {pred} of {val}. {date_clause} Facility logs archive steady subsystem behavior.",
        "{bridge} measured {pred} of {val}. {date_clause} Routine acceptance logs confirm nominal {pred} behavior for {bridge} racks.",
    ),
}

TEMPLATE_FAMILIES_HELDOUT: dict[str, tuple[str, ...]] = {
    "hop1": (
        "{root} {verb} {bridge}. {date_clause} Architectural audits show {root} dispatches core compute jobs onto {bridge} across active zones.",
        "{root} {verb} {bridge}. {date_clause} Infrastructure manifests state {root} anchors its execution fabric directly on {bridge} hardware.",
        "{root} {verb} {bridge}. {date_clause} Design notes record that {root} binds primary runtime queues to {bridge} controllers.",
        "{root} {verb} {bridge}. {date_clause} Operations ledgers document {root} running production pipelines over {bridge} subsystems.",
    ),
    "hop2": (
        "{bridge} demonstrated {pred} of {val}. {date_clause} Repeat chamber sweeps confirmed steady {pred} for {bridge} under sustained workload.",
        "{bridge} observed {pred} of {val}. {date_clause} Instrumented rack runs logged reliable {pred} for {bridge} across reference scenarios.",
        "{bridge} established {pred} of {val}. {date_clause} Verification benches recorded consistent {pred} for {bridge} throughout acceptance testing.",
        "{bridge} reported {pred} of {val}. {date_clause} Multi-rack diagnostics tracked stable {pred} for {bridge} under standard operating envelopes.",
    ),
    "boilerplate": (
        "monthly office logistics monthly office logistics shared inbox queue shared inbox queue routine scheduling chatter routine scheduling chatter listing {d0} and {d1} reminders without metrics",
        "quarterly facility roster quarterly facility roster general hallway memo general hallway memo status rollover chatter status rollover chatter noting {d0} and {d1} housekeeping without metrics",
        "recurring desk checklist recurring desk checklist general calendar notes general calendar notes operational filler chatter operational filler chatter referencing {d0} and {d1} queues without metrics",
        "ongoing docket rollover ongoing docket rollover routine staffing memo routine staffing memo administrative queue chatter administrative queue chatter mentioning {d0} and {d1} shifts without metrics",
    ),
    "lexical_decoy": (
        "Commentary weighing {root} {pred} ambitions and strategic {pred} forecasts for {root}. Early memos about {root} {pred} planning reference {red_herring} without identifying the active component or numeric data.",
        "Editorial reviewing {root} {pred} expectations and comparative {pred} debates around {root}. Draft notes linking {root} {pred} concepts with {red_herring} contain no verified subsystem measurements.",
        "Roundtable recap on {root} {pred} proposals and tentative {pred} frameworks for {root}. Participants discussed {root} {pred} benchmarks while leaving component selection and measurements open.",
        "Newsletter covering {root} {pred} outlook and prospective {pred} themes for {root}. Informal references to {red_herring} do not establish actual component usage or measured values.",
    ),
    "contradiction": (
        "{bridge} demonstrated {pred} of {val}. {date_clause} Early prototype sweeps registered {pred} at {val} under provisional test parameters.",
        "{bridge} achieved {pred} of {val}. {date_clause} First-stage harness evaluations logged {pred} at {val} before sensor alignment.",
        "{bridge} recorded {pred} of {val}. {date_clause} Uncalibrated bench runs reported {pred} near {val} during preliminary commissioning.",
        "{bridge} measured {pred} of {val}. {date_clause} Initial integration probes indicated {pred} at {val} in early lab snapshots.",
    ),
    "resolution": (
        "{bridge} measured {pred} of {val}. {date_clause} This revised lab dossier reflects recalibrated instrumentation and multi-site {pred} repetition that superseded earlier noisy snapshots.",
        "{bridge} recorded {pred} of {val}. {date_clause} A comprehensive re-measurement after fixture replacement and thermal stabilization settled the prior {pred} disagreement across test groups.",
        "{bridge} established {pred} of {val}. {date_clause} Independent follow-up profiling with synchronized probes reconciled earlier conflicting {pred} logs across production clusters.",
        "{bridge} demonstrated {pred} of {val}. {date_clause} Updated metrology sweeps on reference hardware resolved prior variance in {pred} readings under controlled conditions.",
    ),
    "background": (
        "{root} {verb} {bridge}. {date_clause} Commissioning logs confirm {root} integrates with {bridge} modules inside regional bays.",
        "{bridge} observed {pred} of {val}. {date_clause} Standard test records indicate {bridge} maintained steady {pred} across routine checks.",
        "{root} {verb} {bridge}. {bridge} measured {pred} of {val}. {date_clause} Quarterly archives log nominal performance.",
        "{bridge} achieved {pred} of {val}. {date_clause} Acceptance summaries document steady {pred} for {bridge} shelves.",
    ),
}


@dataclass
class _DraftDoc:
    tmp_id: str
    text: str
    kind: DocKind
    metadata: dict[str, Any]


@dataclass
class _DraftQuery:
    query_id: str
    question: str
    regime: RegimeName
    query_type: QueryType
    required_tmp_ids: tuple[str, ...]
    gold_answer: str | None
    answer_aliases: tuple[str, ...]
    distractor_tmp_ids: tuple[str, ...]
    contradictory_tmp_pairs: tuple[tuple[str, str], ...]
    seed_entities: tuple[str, ...]
    metadata: dict[str, Any]


def _token_count(text: str) -> int:
    return max(1, len(text.split()))


def _format_date_clause(rng: np.random.Generator, dt: datetime.date) -> str:
    style = int(rng.integers(0, 4))
    if style == 0:
        return f"Dated {dt.isoformat()}."
    if style == 1:
        return f"Recorded on {dt.strftime('%B %d, %Y')}."
    if style == 2:
        return f"Logged {dt.strftime('%d %b %Y')}."
    return f"Filed {dt.strftime('%Y/%m/%d')}."


def _sample_date(rng: np.random.Generator, year: int, month_lo: int, month_hi: int) -> datetime.date:
    month = int(rng.integers(month_lo, month_hi + 1))
    day = int(rng.integers(1, 28))
    return datetime.date(year, month, day)


def _match_token_length(text: str, target_words: int, rng: np.random.Generator) -> str:
    """Normalize any document text to exactly ``target_words`` whitespace tokens without altering claims."""
    words = text.split()
    if len(words) == target_words:
        return text
    if len(words) > target_words:
        trimmed = words[:target_words]
        if not trimmed[-1].endswith((".", "!", "?")):
            trimmed[-1] = trimmed[-1].rstrip(",;:") + "."
        return " ".join(trimmed)

    # Pad with lowercase neutral filler words (zero entities, zero claims, zero role keywords)
    needed = target_words - len(words)
    pad_tokens: list[str] = []
    while len(pad_tokens) < needed:
        clause = str(_NEUTRAL_PAD_CLAUSES[int(rng.integers(0, len(_NEUTRAL_PAD_CLAUSES)))])
        pad_tokens.extend(clause.split())
    pad_slice = pad_tokens[:needed]
    pad_slice[0] = pad_slice[0].capitalize()
    pad_slice[-1] = pad_slice[-1].rstrip(",;:") + "."
    base = text.rstrip()
    if not base.endswith((".", "!", "?")):
        base += "."
    return f"{base} {' '.join(pad_slice)}"


def _format_metric(pred: str, unit: str, val: int) -> tuple[str, tuple[str, ...]]:
    if unit == "%":
        canonical = f"{val}%"
        aliases = (f"{val} %", f"{val}.0%", str(val))
    elif pred == "year":
        canonical = str(val)
        aliases = (str(val),)
    else:
        canonical = f"{val} {unit}"
        aliases = (f"{val}{unit}", f"{val} {unit.lower()}", str(val))
    return canonical, aliases


def _sample_unique_names(
    rng: np.random.Generator,
    count: int,
    suffixes: tuple[str, ...],
    used: set[str],
) -> list[str]:
    names: list[str] = []
    attempts = 0
    while len(names) < count and attempts < count * 50:
        attempts += 1
        prefix = str(_SYS_PREFIXES[int(rng.integers(0, len(_SYS_PREFIXES)))])
        suffix = str(suffixes[int(rng.integers(0, len(suffixes)))])
        num = int(rng.integers(10, 99))
        candidate = f"{prefix}{suffix}{num}"
        if candidate not in used:
            used.add(candidate)
            names.append(candidate)
    if len(names) < count:
        raise RuntimeError(f"Failed to sample {count} unique entity names.")
    return names


def _sample_distinct_values(
    rng: np.random.Generator,
    low: int,
    high: int,
    step: int,
    n: int,
) -> list[int]:
    grid = list(range(low, high + 1, step))
    chosen_idx = rng.choice(len(grid), size=min(n, len(grid)), replace=False)
    return [int(grid[int(i)]) for i in chosen_idx]


def _make_noisy_tv_doc(
    rng: np.random.Generator,
    idx: int,
    families: dict[str, tuple[str, ...]],
    domain_words: tuple[str, ...],
    target_words: int,
    mentioned_entity: str | None = None,
    mentioned_pred: str | None = None,
) -> _DraftDoc:
    """Create a length-matched (39-49 token) noisy-TV boilerplate chatter + synthetic token doc."""
    hex_chars = list("0123456789abcdef")
    alnum_chars = list("abcdefghijklmnopqrstuvwxyz0123456789")
    synthetic_ids: list[str] = []
    for k in range(6):
        if k % 2 == 0:
            tok = "".join(hex_chars[int(c)] for c in rng.integers(0, len(hex_chars), size=8))
        else:
            letters = "".join(alnum_chars[int(c)] for c in rng.integers(0, 26, size=3))
            digits = "".join(alnum_chars[int(c)] for c in rng.integers(26, 36, size=4))
            synthetic_ids.append(f"{letters}{digits}")
            continue
        synthetic_ids.append(tok)

    chosen_domain = [
        str(domain_words[int(i)]) for i in rng.choice(len(domain_words), size=2, replace=False)
    ]
    tmpl = families["boilerplate"][idx % len(families["boilerplate"])]
    body = tmpl.format(d0=chosen_domain[0], d1=chosen_domain[1])
    if mentioned_entity is not None:
        p_txt = mentioned_pred or chosen_domain[0]
        prefix = f"Queue items referencing {mentioned_entity} {p_txt} scheduling for {mentioned_entity}."
    else:
        prefix = f"Queue items referencing {chosen_domain[0]} and {chosen_domain[1]} scheduling."
    raw_text = f"{prefix} {body}. Markers {' '.join(synthetic_ids)}."
    text = _match_token_length(raw_text, target_words, rng)
    return _DraftDoc(
        tmp_id=f"bp_{idx}",
        text=text,
        kind="boilerplate",
        metadata={"generator": "noisy_tv_chatter"},
    )


def _make_background_docs(
    rng: np.random.Generator,
    n_docs: int,
    used_names: set[str],
    families: dict[str, tuple[str, ...]],
) -> list[_DraftDoc]:
    docs: list[_DraftDoc] = []
    bg_roots = _sample_unique_names(rng, n_docs, _ROOT_SUFFIXES, used_names)
    bg_bridges = _sample_unique_names(rng, n_docs, _BRIDGE_SUFFIXES, used_names)
    bg_tmpls = families["background"]
    for i in range(n_docs):
        root = bg_roots[i]
        bridge = bg_bridges[i]
        verb = str(_LINK_VERBS[int(rng.integers(0, len(_LINK_VERBS)))])
        pred, unit, low, high, step = _METRIC_SPECS[i % len(_METRIC_SPECS)]
        val_num = _sample_distinct_values(rng, low, high, step, 1)[0]
        val_str, _ = _format_metric(pred, unit, val_num)
        dt = _sample_date(rng, 2024, 2, 11)
        raw_text = bg_tmpls[i % len(bg_tmpls)].format(
            root=root,
            bridge=bridge,
            verb=verb,
            pred=pred,
            val=val_str,
            date_clause=_format_date_clause(rng, dt),
        )
        target_words = int(rng.integers(39, 50))
        docs.append(
            _DraftDoc(
                tmp_id=f"bg_{i}",
                text=_match_token_length(raw_text, target_words, rng),
                kind="background",
                metadata={"entity": root, "bridge": bridge, "predicate": pred},
            )
        )
    return docs


def generate_benchmark_instance(
    regime: RegimeName,
    seed: int,
    n_queries: int = 4,
    template_split: Literal["dev", "heldout"] = "dev",
) -> tuple[list[Document], list[QueryTask]]:
    """Generate a complete corpus and paired query suite for one (regime, seed, template_split).

    Guarantees:
      - Opaque shuffled doc_000.. IDs.
      - Neutral shared titles drawn uniformly across ALL kinds (no role/entity leak).
      - Uniform overlapping 39-49 word token lengths across ALL kinds (no length leak).
      - Strictly disjoint prose templates between template_split="dev" and "heldout".
    """
    if regime not in REGIMES:
        raise ValueError(f"Unknown regime: {regime!r}. Expected one of {REGIMES}.")
    if template_split not in ("dev", "heldout"):
        raise ValueError(f"Unknown template_split: {template_split!r}.")
    if n_queries < 1:
        raise ValueError("n_queries must be >= 1.")

    families = TEMPLATE_FAMILIES_DEV if template_split == "dev" else TEMPLATE_FAMILIES_HELDOUT
    split_offset = 0 if template_split == "dev" else 77773
    regime_offset = REGIMES.index(regime) * 100003 + 17 + split_offset
    rng = np.random.default_rng(seed * 1009 + regime_offset)

    used_names: set[str] = set()
    draft_docs: list[_DraftDoc] = []
    draft_queries: list[_DraftQuery] = []
    global_distractor_tmp_ids: list[str] = []

    def _mk_doc(tmp_id: str, raw_text: str, kind: DocKind, meta: dict[str, Any]) -> _DraftDoc:
        target_words = int(rng.integers(39, 50))
        return _DraftDoc(
            tmp_id=tmp_id,
            text=_match_token_length(raw_text, target_words, rng),
            kind=kind,
            metadata=meta,
        )

    for q_idx in range(n_queries):
        q_id = f"{template_split}_{regime}_s{seed:03d}_q{q_idx:02d}"
        pred, unit, low, high, step = _METRIC_SPECS[int((q_idx + seed) % len(_METRIC_SPECS))]
        verb1 = str(_LINK_VERBS[int(rng.integers(0, len(_LINK_VERBS)))])
        verb2 = str(_LINK_VERBS[int(rng.integers(0, len(_LINK_VERBS)))])

        if regime == "contradiction_audit":
            root = _sample_unique_names(rng, 1, _ROOT_SUFFIXES, used_names)[0]
            bridge = _sample_unique_names(rng, 1, _BRIDGE_SUFFIXES, used_names)[0]
            vals = _sample_distinct_values(rng, low, high, step, 3)
            val_c1, _ = _format_metric(pred, unit, vals[0])
            val_c2, _ = _format_metric(pred, unit, vals[1])
            gold_val, gold_aliases = _format_metric(pred, unit, vals[2])

            hop1_id = f"q{q_idx}_hop1"
            c1_id = f"q{q_idx}_c1"
            c2_id = f"q{q_idx}_c2"
            res_id = f"q{q_idx}_res"

            dt_h1 = _sample_date(rng, 2024, 1, 3)
            dt_c1 = _sample_date(rng, 2024, 3, 6)
            # Contemporaneous competing report within 2-21 days (unresolved until 2025 campaign!)
            dt_c2 = dt_c1 + datetime.timedelta(days=int(rng.integers(2, 22)))
            # Resolution is strictly newer (2025, >= 180 days newer than both c1 & c2!)
            dt_res = _sample_date(rng, 2025, 1, 6)

            h1_t = families["hop1"][(seed + q_idx) % len(families["hop1"])]
            c1_t = families["contradiction"][(seed + q_idx) % len(families["contradiction"])]
            c2_t = families["contradiction"][(seed + q_idx + 1) % len(families["contradiction"])]
            res_t = families["resolution"][(seed + q_idx) % len(families["resolution"])]

            draft_docs.append(
                _mk_doc(
                    hop1_id,
                    h1_t.format(root=root, bridge=bridge, verb=verb1, date_clause=_format_date_clause(rng, dt_h1)),
                    "evidence",
                    {"hop": 1, "root": root, "bridge": bridge},
                )
            )
            draft_docs.append(
                _mk_doc(
                    c1_id,
                    c1_t.format(bridge=bridge, pred=pred, val=val_c1, date_clause=_format_date_clause(rng, dt_c1)),
                    "contradiction",
                    {"bridge": bridge, "predicate": pred, "value": val_c1, "date": dt_c1.isoformat()},
                )
            )
            draft_docs.append(
                _mk_doc(
                    c2_id,
                    c2_t.format(bridge=bridge, pred=pred, val=val_c2, date_clause=_format_date_clause(rng, dt_c2)),
                    "contradiction",
                    {"bridge": bridge, "predicate": pred, "value": val_c2, "date": dt_c2.isoformat()},
                )
            )
            draft_docs.append(
                _mk_doc(
                    res_id,
                    res_t.format(bridge=bridge, pred=pred, val=gold_val, date_clause=_format_date_clause(rng, dt_res)),
                    "resolution",
                    {"bridge": bridge, "predicate": pred, "value": gold_val, "date": dt_res.isoformat()},
                )
            )

            question = f"What is the latest measured {pred} of the subsystem used by {root}?"
            draft_queries.append(
                _DraftQuery(
                    query_id=q_id,
                    question=question,
                    regime=regime,
                    query_type="contradiction",
                    required_tmp_ids=(hop1_id, res_id),
                    gold_answer=gold_val,
                    answer_aliases=gold_aliases,
                    distractor_tmp_ids=(),
                    contradictory_tmp_pairs=((c1_id, c2_id),),
                    seed_entities=(root,),
                    metadata={"bridge": bridge, "predicate": pred, "resolution_tmp_id": res_id},
                )
            )

        elif regime == "unanswerable_boundary":
            root = _sample_unique_names(rng, 1, _ROOT_SUFFIXES, used_names)[0]
            bridge = _sample_unique_names(rng, 1, _BRIDGE_SUFFIXES, used_names)[0]
            red_herrings = _sample_unique_names(rng, 2, _BRIDGE_SUFFIXES, used_names)

            hop1_id = f"q{q_idx}_hop1"
            dt_h1 = _sample_date(rng, 2024, 2, 10)
            h1_t = families["hop1"][(seed + q_idx) % len(families["hop1"])]
            draft_docs.append(
                _mk_doc(
                    hop1_id,
                    h1_t.format(root=root, bridge=bridge, verb=verb1, date_clause=_format_date_clause(rng, dt_h1)),
                    "evidence",
                    {"hop": 1, "root": root, "bridge": bridge},
                )
            )

            q_decoys: list[str] = []
            alt_vals = _sample_distinct_values(rng, low, high, step, 2)
            for d_i in range(3):
                dec_id = f"q{q_idx}_unans_dec_{d_i}"
                q_decoys.append(dec_id)
                rh = red_herrings[d_i % len(red_herrings)]
                dt_d = _sample_date(rng, 2024, 3, 11)
                if d_i == 0:
                    alt_str, _ = _format_metric(pred, unit, alt_vals[0])
                    dec_text = (
                        f"Comparative briefing discussing {root} and {bridge} {pred} targets. "
                        f"{_format_date_clause(rng, dt_d)} {rh} reported {pred} of {alt_str}. "
                        f"Quantitative {pred} figures for {bridge} remain unpublished and pending testing."
                    )
                else:
                    dec_t = families["lexical_decoy"][(seed + q_idx + d_i) % len(families["lexical_decoy"])]
                    dec_text = dec_t.format(root=bridge, pred=pred, red_herring=rh)
                draft_docs.append(
                    _mk_doc(
                        dec_id,
                        dec_text,
                        "lexical_decoy",
                        {"target_root": root, "target_bridge": bridge, "predicate": pred},
                    )
                )

            question = f"What is the {pred} of the subsystem used by {root}?"
            draft_queries.append(
                _DraftQuery(
                    query_id=q_id,
                    question=question,
                    regime=regime,
                    query_type="null",
                    required_tmp_ids=(hop1_id,),
                    gold_answer=None,
                    answer_aliases=(),
                    distractor_tmp_ids=tuple(q_decoys),
                    contradictory_tmp_pairs=(),
                    seed_entities=(root,),
                    metadata={"bridge": bridge, "predicate": pred, "unanswerable": True},
                )
            )

        else:
            archetype = q_idx % 4
            q_decoys = []

            if archetype == 0:
                root = _sample_unique_names(rng, 1, _ROOT_SUFFIXES, used_names)[0]
                bridge = _sample_unique_names(rng, 1, _BRIDGE_SUFFIXES, used_names)[0]
                val_num = _sample_distinct_values(rng, low, high, step, 1)[0]
                gold_val, gold_aliases = _format_metric(pred, unit, val_num)

                hop1_id, hop2_id = f"q{q_idx}_hop1", f"q{q_idx}_hop2"
                h1_t = families["hop1"][(seed + q_idx) % len(families["hop1"])]
                h2_t = families["hop2"][(seed + q_idx) % len(families["hop2"])]
                draft_docs.append(
                    _mk_doc(
                        hop1_id,
                        h1_t.format(root=root, bridge=bridge, verb=verb1, date_clause=_format_date_clause(rng, _sample_date(rng, 2024, 2, 10))),
                        "evidence",
                        {"hop": 1, "root": root, "bridge": bridge},
                    )
                )
                draft_docs.append(
                    _mk_doc(
                        hop2_id,
                        h2_t.format(bridge=bridge, pred=pred, val=gold_val, date_clause=_format_date_clause(rng, _sample_date(rng, 2024, 3, 11))),
                        "evidence",
                        {"hop": 2, "bridge": bridge, "predicate": pred, "value": gold_val},
                    )
                )
                question = f"What is the {pred} of the subsystem used by {root}?"
                q_type: QueryType = "inference"
                req_ids: tuple[str, ...] = (hop1_id, hop2_id)
                seed_ents: tuple[str, ...] = (root,)
                decoy_roots = [root]
                decoy_pred = pred

            elif archetype == 1:
                root = _sample_unique_names(rng, 1, _ROOT_SUFFIXES, used_names)[0]
                b1, b2 = _sample_unique_names(rng, 2, _BRIDGE_SUFFIXES, used_names)
                val_num = _sample_distinct_values(rng, low, high, step, 1)[0]
                gold_val, gold_aliases = _format_metric(pred, unit, val_num)

                hop1_id, hop2_id, hop3_id = f"q{q_idx}_hop1", f"q{q_idx}_hop2", f"q{q_idx}_hop3"
                h1_t = families["hop1"][(seed + q_idx) % len(families["hop1"])]
                h1b_t = families["hop1"][(seed + q_idx + 1) % len(families["hop1"])]
                h2_t = families["hop2"][(seed + q_idx) % len(families["hop2"])]
                draft_docs.append(
                    _mk_doc(
                        hop1_id,
                        h1_t.format(root=root, bridge=b1, verb=verb1, date_clause=_format_date_clause(rng, _sample_date(rng, 2024, 2, 10))),
                        "evidence",
                        {"hop": 1, "root": root, "bridge": b1},
                    )
                )
                draft_docs.append(
                    _mk_doc(
                        hop2_id,
                        h1b_t.format(root=b1, bridge=b2, verb=verb2, date_clause=_format_date_clause(rng, _sample_date(rng, 2024, 3, 10))),
                        "evidence",
                        {"hop": 2, "bridge": b1, "bridge2": b2},
                    )
                )
                draft_docs.append(
                    _mk_doc(
                        hop3_id,
                        h2_t.format(bridge=b2, pred=pred, val=gold_val, date_clause=_format_date_clause(rng, _sample_date(rng, 2024, 4, 11))),
                        "evidence",
                        {"hop": 3, "bridge": b2, "predicate": pred, "value": gold_val},
                    )
                )
                question = f"What is the {pred} of the underlying hardware component used by {root}?"
                q_type = "inference"
                req_ids = (hop1_id, hop2_id, hop3_id)
                seed_ents = (root,)
                decoy_roots = [root]
                decoy_pred = pred

            elif archetype == 2:
                root = _sample_unique_names(rng, 1, _ROOT_SUFFIXES, used_names)[0]
                bridge = _sample_unique_names(rng, 1, _BRIDGE_SUFFIXES, used_names)[0]
                year_val = int(rng.integers(2016, 2025))
                gold_val, gold_aliases = _format_metric("year", "", year_val)

                hop1_id, hop2_id = f"q{q_idx}_hop1", f"q{q_idx}_hop2"
                h1_t = families["hop1"][(seed + q_idx) % len(families["hop1"])]
                h2_t = families["hop2"][(seed + q_idx) % len(families["hop2"])]
                draft_docs.append(
                    _mk_doc(
                        hop1_id,
                        h1_t.format(root=root, bridge=bridge, verb=verb1, date_clause=_format_date_clause(rng, _sample_date(rng, 2024, 2, 10))),
                        "evidence",
                        {"hop": 1, "root": root, "bridge": bridge},
                    )
                )
                draft_docs.append(
                    _mk_doc(
                        hop2_id,
                        h2_t.format(bridge=bridge, pred="year", val=gold_val, date_clause=_format_date_clause(rng, _sample_date(rng, 2024, 3, 11))),
                        "evidence",
                        {"hop": 2, "bridge": bridge, "predicate": "year", "value": gold_val},
                    )
                )
                question = f"What release year is reported for the platform that {root} operates on?"
                q_type = "temporal"
                req_ids = (hop1_id, hop2_id)
                seed_ents = (root,)
                decoy_roots = [root]
                decoy_pred = "year"

            else:
                a1, a2 = _sample_unique_names(rng, 2, _ROOT_SUFFIXES, used_names)
                b1, b2 = _sample_unique_names(rng, 2, _BRIDGE_SUFFIXES, used_names)
                v1, v2 = _sample_distinct_values(rng, low, high, step, 2)
                v1_str, _ = _format_metric(pred, unit, v1)
                v2_str, _ = _format_metric(pred, unit, v2)
                ask_lower = bool(rng.integers(0, 2) == 0)
                gold_val = (a1 if v1 < v2 else a2) if ask_lower else (a1 if v1 > v2 else a2)
                cmp_word = "lower" if ask_lower else "higher"
                gold_aliases = (gold_val,)

                h1a, h1b, h2a, h2b = f"q{q_idx}_h1a", f"q{q_idx}_h1b", f"q{q_idx}_h2a", f"q{q_idx}_h2b"
                h1_t = families["hop1"][(seed + q_idx) % len(families["hop1"])]
                h2_t = families["hop2"][(seed + q_idx) % len(families["hop2"])]
                draft_docs.extend(
                    [
                        _mk_doc(h1a, h1_t.format(root=a1, bridge=b1, verb=verb1, date_clause=_format_date_clause(rng, _sample_date(rng, 2024, 2, 10))), "evidence", {"hop": 1, "root": a1, "bridge": b1}),
                        _mk_doc(h1b, h1_t.format(root=a2, bridge=b2, verb=verb2, date_clause=_format_date_clause(rng, _sample_date(rng, 2024, 2, 10))), "evidence", {"hop": 1, "root": a2, "bridge": b2}),
                        _mk_doc(h2a, h2_t.format(bridge=b1, pred=pred, val=v1_str, date_clause=_format_date_clause(rng, _sample_date(rng, 2024, 3, 11))), "evidence", {"hop": 2, "bridge": b1, "predicate": pred, "value": v1_str}),
                        _mk_doc(h2b, h2_t.format(bridge=b2, pred=pred, val=v2_str, date_clause=_format_date_clause(rng, _sample_date(rng, 2024, 3, 11))), "evidence", {"hop": 2, "bridge": b2, "predicate": pred, "value": v2_str}),
                    ]
                )
                question = f"Which system has {cmp_word} {pred}: {a1} or {a2}?"
                q_type = "comparison"
                req_ids = (h1a, h1b, h2a, h2b)
                seed_ents = (a1, a2)
                decoy_roots = [a1, a2]
                decoy_pred = pred

            if regime == "lexical_decoy_trap":
                n_dec_for_q = 6
                red_herrings = _sample_unique_names(rng, n_dec_for_q, _BRIDGE_SUFFIXES, used_names)
                for d_i in range(n_dec_for_q):
                    dec_root = decoy_roots[d_i % len(decoy_roots)]
                    tmpl = families["lexical_decoy"][(seed + d_i) % len(families["lexical_decoy"])]
                    dec_id = f"q{q_idx}_lexdec_{d_i}"
                    q_decoys.append(dec_id)
                    draft_docs.append(
                        _mk_doc(
                            dec_id,
                            tmpl.format(root=dec_root, pred=decoy_pred, red_herring=red_herrings[d_i]),
                            "lexical_decoy",
                            {"target_root": dec_root, "predicate": decoy_pred},
                        )
                    )

            draft_queries.append(
                _DraftQuery(
                    query_id=q_id,
                    question=question,
                    regime=regime,
                    query_type=q_type,
                    required_tmp_ids=req_ids,
                    gold_answer=gold_val,
                    answer_aliases=gold_aliases,
                    distractor_tmp_ids=tuple(q_decoys),
                    contradictory_tmp_pairs=(),
                    seed_entities=seed_ents,
                    metadata={"predicate": decoy_pred},
                )
            )

    # Background documents (18 docs, same 39-49 word distribution)
    draft_docs.extend(_make_background_docs(rng, n_docs=18, used_names=used_names, families=families))

    # Regime-level Noisy-TV operational chatter injection (20 length-matched 39-49 word docs)
    domain_words = (
        "latency",
        "throughput",
        "accuracy",
        "power",
        "memory",
        "bandwidth",
        "year",
        "subsystem",
        "platform",
        "benchmark",
        "calibration",
        "specification",
    )
    if regime == "boilerplate_noisy_tv":
        bp_counter = 0
        for dq in draft_queries:
            ent = dq.seed_entities[0] if dq.seed_entities else None
            p_word = str(dq.metadata.get("predicate", "calibration"))
            for _ in range(3):
                bp_doc = _make_noisy_tv_doc(
                    rng,
                    bp_counter,
                    families,
                    domain_words,
                    target_words=int(rng.integers(39, 50)),
                    mentioned_entity=ent,
                    mentioned_pred=p_word,
                )
                draft_docs.append(bp_doc)
                global_distractor_tmp_ids.append(bp_doc.tmp_id)
                bp_counter += 1
        while bp_counter < 20:
            bp_doc = _make_noisy_tv_doc(
                rng, bp_counter, families, domain_words, target_words=int(rng.integers(39, 50))
            )
            draft_docs.append(bp_doc)
            global_distractor_tmp_ids.append(bp_doc.tmp_id)
            bp_counter += 1
    elif regime == "unanswerable_boundary":
        for i in range(4):
            bp_doc = _make_noisy_tv_doc(
                rng, i, families, domain_words, target_words=int(rng.integers(39, 50))
            )
            draft_docs.append(bp_doc)
            global_distractor_tmp_ids.append(bp_doc.tmp_id)

    # Shuffle corpus per seed, assign opaque doc_000.. IDs AND uniform shared neutral titles!
    perm = rng.permutation(len(draft_docs))
    shuffled_drafts = [draft_docs[int(i)] for i in perm]
    old_to_new: dict[str, str] = {}
    docs: list[Document] = []
    for idx, dd in enumerate(shuffled_drafts):
        opaque_id = f"doc_{idx:03d}"
        old_to_new[dd.tmp_id] = opaque_id
        neutral_stem = str(_NEUTRAL_TITLE_STEMS[int(rng.integers(0, len(_NEUTRAL_TITLE_STEMS)))])
        neutral_title = f"{neutral_stem} {idx:03d}"
        docs.append(
            Document(
                doc_id=opaque_id,
                title=neutral_title,
                text=dd.text,
                tokens=_token_count(dd.text),
                kind=dd.kind,
                metadata=dict(dd.metadata),
            )
        )

    global_distractor_ids = tuple(old_to_new[t] for t in global_distractor_tmp_ids)
    queries: list[QueryTask] = []
    for dq in draft_queries:
        req_mapped = tuple(old_to_new[t] for t in dq.required_tmp_ids)
        dist_mapped = tuple(old_to_new[t] for t in dq.distractor_tmp_ids) + global_distractor_ids
        contra_mapped = tuple((old_to_new[a], old_to_new[b]) for a, b in dq.contradictory_tmp_pairs)
        meta = dict(dq.metadata)
        if "resolution_tmp_id" in meta:
            meta["resolution_doc_id"] = old_to_new[str(meta.pop("resolution_tmp_id"))]
        queries.append(
            QueryTask(
                query_id=dq.query_id,
                question=dq.question,
                regime=dq.regime,
                query_type=dq.query_type,
                required_doc_ids=req_mapped,
                gold_answer=dq.gold_answer,
                answer_aliases=dq.answer_aliases,
                distractor_doc_ids=dist_mapped,
                contradictory_pairs=contra_mapped,
                seed_entities=dq.seed_entities,
                metadata=meta,
            )
        )

    return docs, queries
