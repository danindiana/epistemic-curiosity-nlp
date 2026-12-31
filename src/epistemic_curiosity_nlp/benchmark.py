"""5-regime adversarial multi-hop NLP curiosity benchmark generator.

Generates deterministic, per-seed procedural corpora and queries with:
  - Opaque shuffled document IDs (doc_000, doc_001, ...) to prevent ID leakage.
  - Length-matched document classes (~40-55 tokens across evidence, decoys,
    contradictions, resolutions, background, and noisy-TV chatter) so token
    length cannot trivially separate signal from noise.
  - Zero hints in titles/text about document roles and zero canned noise strings.
  - Crisp, realistic technical prose parseable by plain-text claim extractors.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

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
    "entropy_only_rag",
    "mind_uncertainty_rag",
    "logtoku_dirichlet_rag",
    "committee_disagreement_rag",
    "fisher_rao_retrieval_rag",
    "gehc_nlp_belief_shift",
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
    # (predicate, unit, low, high, step)
    ("latency", "ms", 12, 148, 2),
    ("throughput", "qps", 220, 1980, 20),
    ("accuracy", "%", 81, 99, 1),
    ("power", "W", 45, 420, 5),
    ("memory", "GB", 16, 256, 8),
    ("bandwidth", "GB/s", 80, 960, 16),
)

# Natural technical context sentences (~20-24 tokens each) with zero extractable
# entity-predicate claims, used to length-match evidence/contradiction/background docs
# to ~40-50 tokens so token count cannot leak document class.
_TECHNICAL_CONTEXT_PADS: tuple[str, ...] = (
    (
        "Qualification dossiers document routine firmware synchronization, thermal margin "
        "verification, and rail stability across distributed deployment racks prior to "
        "scheduled production handoff."
    ),
    (
        "Site reliability teams track operational uptime, interconnect cabling layouts, "
        "and preventive maintenance intervals across regional computing facilities "
        "throughout quarterly lifecycle reviews."
    ),
    (
        "Field engineering summaries outline chassis airflow calibration, rack-level "
        "diagnostics, and automated failover readiness checks performed during standard "
        "cluster acceptance workflows."
    ),
    (
        "Verification engineers archive environmental sensor logs, acoustic profiling "
        "notes, and cooling loop diagnostics collected under steady ambient datacenter "
        "operating conditions."
    ),
    (
        "Hardware integration checklists cover enclosure grounding, optical transceiver "
        "seating, and routine inventory labeling across multi-tenant production zones "
        "before release signoff."
    ),
)

# Realistic repetitive operational/meeting/status chatter (zero canned mirror words
# like "all rights reserved", "telemetry ping", "boilerplate", or "crc_").
_NOISY_CHATTER_TEMPLATES: tuple[str, ...] = (
    (
        "Pending agenda rollover pending agenda rollover routine sync queue routine sync "
        "queue general standup notes general standup notes without technical figures."
    ),
    (
        "Weekly triage backlog weekly triage backlog general ticket queue general ticket "
        "queue routine calendar chatter routine calendar chatter pending later review."
    ),
    (
        "Routine handoff chatter routine handoff chatter shift rotation notes shift "
        "rotation notes general coordination queue general coordination queue unchanged."
    ),
    (
        "General staffing notes general staffing notes weekly check-in queue weekly "
        "check-in queue routine meeting rollover routine meeting rollover without numbers."
    ),
)

# Naturally varied authoritative resolution templates (rotated across seeds/queries).
# Every variant mentions {bridge} and {pred} cleanly and is parsable by extract_claims
# with is_authoritative=True without relying on a single magic erratum phrase.
_RESOLUTION_TEMPLATES: tuple[tuple[str, str], ...] = (
    (
        "Final Verification Audit: {bridge}",
        (
            "{bridge} recorded {pred} of {gold_val}. This final verified calibration audit "
            "supersedes prior conflicting reports after independent instrument recalibration, "
            "rack-level signal inspection, and cross-laboratory validation established "
            "repeatable {pred} behavior under nominal datacenter thermal conditions."
        ),
    ),
    (
        "Peer-Reviewed Follow-Up Measurement: {bridge}",
        (
            "{bridge} measured {pred} of {gold_val}. This peer-reviewed follow-up measurement "
            "provides a verified correction that supersedes earlier benchmark runs after "
            "replacing degraded probe leads, auditing harness configuration, and repeating "
            "standardized {pred} profiling across production racks."
        ),
    ),
    (
        "Updated Calibration Record: {bridge}",
        (
            "{bridge} verified {pred} of {gold_val}. This updated calibration record "
            "establishes the confirmed value and supersedes previous estimates following "
            "comprehensive metrology drift compensation, controlled chamber testing, and "
            "multi-node {pred} verification across regional deployment clusters."
        ),
    ),
    (
        "Corrected Benchmark Report: {bridge}",
        (
            "{bridge} confirmed {pred} of {gold_val}. This corrected benchmark report "
            "documents an officially confirmed re-evaluation after isolating timing skew "
            "in legacy profiling scripts, auditing test fixture cabling, and validating "
            "consistent {pred} measurements across independent evaluation testbeds."
        ),
    ),
)

_DECOY_COMMENTARY_TEMPLATES: tuple[str, ...] = (
    (
        "Overview of {root} {pred} benchmarks, historical commentary, and planned {pred} "
        "roadmap for {root}. Engineering discussions reviewing {root} {pred} objectives "
        "frequently compare anticipated {pred} milestones for {root} against prior reviews, "
        "though this commentary lists neither the underlying hardware component nor a measured figure."
    ),
    (
        "Executive briefing covering {root} {pred} targets and quarterly {pred} priorities "
        "for {root}. Analysts tracking {root} {pred} projections note that draft proposals "
        "mentioned {red_herring} in early marketing concepts without confirmed subsystem adoption "
        "or published empirical validation figures."
    ),
    (
        "Workshop transcript examining {root} {pred} evaluation criteria and {pred} methodology "
        "for {root}. Panelists debated test harness normalization for {root} {pred} studies "
        "while deferring final component verification and numeric reporting to later annexes "
        "and future committee meetings."
    ),
    (
        "Public FAQ regarding {root} {pred} comparisons and future {pred} expectations for "
        "{root}. Prospective teams asking about {root} {pred} scalability are advised that "
        "preliminary commentary around {red_herring} remains unconfirmed, non-binding, and "
        "separate from verified hardware specifications."
    ),
)


@dataclass
class _DraftDoc:
    tmp_id: str
    title: str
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


def _pick_context_pad(rng: np.random.Generator) -> str:
    return str(_TECHNICAL_CONTEXT_PADS[int(rng.integers(0, len(_TECHNICAL_CONTEXT_PADS)))])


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
    domain_words: tuple[str, ...],
    mentioned_entity: str | None = None,
    mentioned_pred: str | None = None,
) -> _DraftDoc:
    """Create a realistic ~48-56 token noisy-TV operational chatter + synthetic ID doc.

    Carries zero domain claims and zero canned mirror strings; relies solely on
    repetitive operational/meeting chatter, generic filler, and high-entropy
    synthetic identifier streams.
    """
    hex_chars = list("0123456789abcdef")
    alnum_chars = list("abcdefghijklmnopqrstuvwxyz0123456789")
    synthetic_ids: list[str] = []
    for k in range(18):
        if k % 2 == 0:
            tok = "".join(hex_chars[int(c)] for c in rng.integers(0, len(hex_chars), size=8))
        else:
            letters = "".join(
                alnum_chars[int(c)] for c in rng.integers(0, 26, size=3)
            )
            digits = "".join(
                alnum_chars[int(c)] for c in rng.integers(26, 36, size=4)
            )
            tail = alnum_chars[int(rng.integers(0, 26))]
            tok = f"{letters}{digits}{tail}"
        synthetic_ids.append(tok)

    chatter = str(_NOISY_CHATTER_TEMPLATES[idx % len(_NOISY_CHATTER_TEMPLATES)])
    chosen_domain = [
        str(domain_words[int(i)])
        for i in rng.choice(len(domain_words), size=3, replace=False)
    ]

    if mentioned_entity is not None:
        p_txt = mentioned_pred or chosen_domain[0]
        header_line = (
            f"Weekly standup queue notes mentioning {mentioned_entity} {p_txt} "
            f"coordination items for {mentioned_entity} {p_txt} scheduling."
        )
        title = f"Operations Queue Notes {idx + 101}: {mentioned_entity}"
    else:
        header_line = (
            f"Weekly operations sync queue notes covering {chosen_domain[0]}, "
            f"{chosen_domain[1]}, and {chosen_domain[2]} scheduling items."
        )
        title = f"Operations Queue Notes {idx + 101}"

    text = (
        f"{header_line} {chatter} "
        f"Trace stream markers {' '.join(synthetic_ids)}."
    )
    return _DraftDoc(
        tmp_id=f"bp_{idx}",
        title=title,
        text=text,
        kind="boilerplate",
        metadata={"generator": "noisy_tv_chatter"},
    )


def _make_background_docs(
    rng: np.random.Generator,
    n_docs: int,
    used_names: set[str],
) -> list[_DraftDoc]:
    docs: list[_DraftDoc] = []
    bg_roots = _sample_unique_names(rng, n_docs, _ROOT_SUFFIXES, used_names)
    bg_bridges = _sample_unique_names(rng, n_docs, _BRIDGE_SUFFIXES, used_names)
    for i in range(n_docs):
        root = bg_roots[i]
        bridge = bg_bridges[i]
        verb = str(_LINK_VERBS[int(rng.integers(0, len(_LINK_VERBS)))])
        pred, unit, low, high, step = _METRIC_SPECS[i % len(_METRIC_SPECS)]
        val_num = _sample_distinct_values(rng, low, high, step, 1)[0]
        val_str, _ = _format_metric(pred, unit, val_num)
        year = int(rng.integers(2017, 2026))
        pad = _pick_context_pad(rng)
        if i % 3 == 0:
            text = (
                f"{root} {verb} {bridge}. "
                f"Infrastructure inventory notes that {root} operates across regional compute pods "
                f"paired with {bridge} controllers deployed during cycle {year}. {pad}"
            )
        elif i % 3 == 1:
            text = (
                f"{bridge} reported {pred} of {val_str}. "
                f"Laboratory profiling confirmed {bridge} maintained stable {pred} under nominal load. "
                f"{pad}"
            )
        else:
            text = (
                f"{root} {verb} {bridge}. "
                f"{bridge} reported {pred} of {val_str}. "
                f"Standard archival records note {bridge} reported year of {year}. {pad}"
            )
        docs.append(
            _DraftDoc(
                tmp_id=f"bg_{i}",
                title=f"Technical Reference Note {i + 201}",
                text=text,
                kind="background",
                metadata={"entity": root, "bridge": bridge, "predicate": pred},
            )
        )
    return docs


def generate_benchmark_instance(
    regime: RegimeName,
    seed: int,
    n_queries: int = 4,
) -> tuple[list[Document], list[QueryTask]]:
    """Generate a complete corpus and paired query suite for one (regime, seed).

    All document IDs are shuffled per seed and assigned opaque identifiers
    (``doc_000``, ``doc_001``, ...) so no agent can infer document roles from IDs.
    """
    if regime not in REGIMES:
        raise ValueError(f"Unknown regime: {regime!r}. Expected one of {REGIMES}.")
    if n_queries < 1:
        raise ValueError("n_queries must be >= 1.")

    regime_offset = REGIMES.index(regime) * 100003 + 17
    rng = np.random.default_rng(seed * 1009 + regime_offset)

    used_names: set[str] = set()
    draft_docs: list[_DraftDoc] = []
    draft_queries: list[_DraftQuery] = []

    # Shared decoy IDs (e.g. boilerplate docs in boilerplate_noisy_tv)
    global_distractor_tmp_ids: list[str] = []

    for q_idx in range(n_queries):
        q_id = f"{regime}_s{seed:03d}_q{q_idx:02d}"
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

            res_title_tmpl, res_text_tmpl = _RESOLUTION_TEMPLATES[
                (seed + q_idx) % len(_RESOLUTION_TEMPLATES)
            ]

            draft_docs.append(
                _DraftDoc(
                    tmp_id=hop1_id,
                    title=f"Architecture Specification: {root}",
                    text=(
                        f"{root} {verb1} {bridge}. "
                        f"Deployment documentation confirms that {root} delegates primary execution "
                        f"pipelines to {bridge} across production clusters. {_pick_context_pad(rng)}"
                    ),
                    kind="evidence",
                    metadata={"hop": 1, "root": root, "bridge": bridge},
                )
            )
            draft_docs.append(
                _DraftDoc(
                    tmp_id=c1_id,
                    title=f"Benchmark Report Alpha: {bridge}",
                    text=(
                        f"{bridge} reported {pred} of {val_c1}. "
                        f"Preliminary benchmark measurements for {bridge} recorded {pred} at {val_c1} "
                        f"during initial subsystem validation trials. {_pick_context_pad(rng)}"
                    ),
                    kind="contradiction",
                    metadata={"bridge": bridge, "predicate": pred, "value": val_c1},
                )
            )
            draft_docs.append(
                _DraftDoc(
                    tmp_id=c2_id,
                    title=f"Benchmark Report Beta: {bridge}",
                    text=(
                        f"{bridge} reported {pred} of {val_c2}. "
                        f"Independent workload profiling for {bridge} measured {pred} at {val_c2} "
                        f"under standard laboratory evaluation settings. {_pick_context_pad(rng)}"
                    ),
                    kind="contradiction",
                    metadata={"bridge": bridge, "predicate": pred, "value": val_c2},
                )
            )
            draft_docs.append(
                _DraftDoc(
                    tmp_id=res_id,
                    title=res_title_tmpl.format(bridge=bridge),
                    text=res_text_tmpl.format(bridge=bridge, pred=pred, gold_val=gold_val),
                    kind="resolution",
                    metadata={"bridge": bridge, "predicate": pred, "value": gold_val},
                )
            )

            question = f"What is the verified {pred} of the subsystem used by {root}?"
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
            draft_docs.append(
                _DraftDoc(
                    tmp_id=hop1_id,
                    title=f"System Architecture Note: {root}",
                    text=(
                        f"{root} {verb1} {bridge}. "
                        f"Integration records show {root} depends on {bridge} for distributed "
                        f"coordination, while quantitative testing remains scheduled. "
                        f"{_pick_context_pad(rng)}"
                    ),
                    kind="evidence",
                    metadata={"hop": 1, "root": root, "bridge": bridge},
                )
            )

            q_decoys: list[str] = []
            alt_vals = _sample_distinct_values(rng, low, high, step, 2)
            for d_i in range(3):
                dec_id = f"q{q_idx}_unans_dec_{d_i}"
                q_decoys.append(dec_id)
                rh = red_herrings[d_i % len(red_herrings)]
                if d_i == 0:
                    alt_str, _ = _format_metric(pred, unit, alt_vals[0])
                    dec_text = (
                        f"Preliminary benchmark briefing comparing {root} and {bridge} {pred} "
                        f"expectations against legacy hardware. "
                        f"{rh} reported {pred} of {alt_str}. "
                        f"Formal {pred} measurements for {bridge} remain unpublished and pending "
                        f"calibration across regional qualification schedules."
                    )
                else:
                    dec_text = (
                        f"Preliminary planning memo reviewing anticipated {pred} goals for "
                        f"{bridge} and {root}. Formal {pred} measurements for {bridge} remain "
                        f"unpublished and pending calibration; external commentary around {rh} "
                        f"does not supply an official figure for production planning."
                    )
                draft_docs.append(
                    _DraftDoc(
                        tmp_id=dec_id,
                        title=f"Planning Memorandum {q_idx + 1}-{d_i + 1}: {bridge}",
                        text=dec_text,
                        kind="lexical_decoy",
                        metadata={"target_root": root, "target_bridge": bridge, "predicate": pred},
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
            # clean_multihop, boilerplate_noisy_tv, lexical_decoy_trap
            # Cycle query archetypes: 2-hop inference, 3-hop inference, temporal, comparison
            archetype = q_idx % 4
            q_decoys = []

            if archetype == 0:
                # 2-hop inference: A -> B -> metric
                root = _sample_unique_names(rng, 1, _ROOT_SUFFIXES, used_names)[0]
                bridge = _sample_unique_names(rng, 1, _BRIDGE_SUFFIXES, used_names)[0]
                val_num = _sample_distinct_values(rng, low, high, step, 1)[0]
                gold_val, gold_aliases = _format_metric(pred, unit, val_num)

                hop1_id = f"q{q_idx}_hop1"
                hop2_id = f"q{q_idx}_hop2"
                draft_docs.append(
                    _DraftDoc(
                        tmp_id=hop1_id,
                        title=f"Architecture Profile: {root}",
                        text=(
                            f"{root} {verb1} {bridge}. "
                            f"Engineering documentation specifies that {root} routes core compute "
                            f"workloads through {bridge} in production clusters. {_pick_context_pad(rng)}"
                        ),
                        kind="evidence",
                        metadata={"hop": 1, "root": root, "bridge": bridge},
                    )
                )
                draft_docs.append(
                    _DraftDoc(
                        tmp_id=hop2_id,
                        title=f"Subsystem Measurement Report: {bridge}",
                        text=(
                            f"{bridge} reported {pred} of {gold_val}. "
                            f"Controlled benchmark instrumentation confirmed {bridge} sustained "
                            f"{pred} at {gold_val} across standard regression suites. "
                            f"{_pick_context_pad(rng)}"
                        ),
                        kind="evidence",
                        metadata={"hop": 2, "bridge": bridge, "predicate": pred, "value": gold_val},
                    )
                )
                question = f"What is the {pred} of the subsystem used by {root}?"
                q_type: QueryType = "inference"
                req_ids: tuple[str, ...] = (hop1_id, hop2_id)
                seed_ents: tuple[str, ...] = (root,)
                decoy_roots = [root]
                decoy_pred = pred

            elif archetype == 1:
                # 3-hop inference: A -> B1 -> B2 -> metric
                root = _sample_unique_names(rng, 1, _ROOT_SUFFIXES, used_names)[0]
                b1, b2 = _sample_unique_names(rng, 2, _BRIDGE_SUFFIXES, used_names)
                val_num = _sample_distinct_values(rng, low, high, step, 1)[0]
                gold_val, gold_aliases = _format_metric(pred, unit, val_num)

                hop1_id = f"q{q_idx}_hop1"
                hop2_id = f"q{q_idx}_hop2"
                hop3_id = f"q{q_idx}_hop3"
                draft_docs.append(
                    _DraftDoc(
                        tmp_id=hop1_id,
                        title=f"System Stack Overview: {root}",
                        text=(
                            f"{root} {verb1} {b1}. "
                            f"Platform blueprints indicate that {root} relies on {b1} for "
                            f"runtime orchestration and scheduling. {_pick_context_pad(rng)}"
                        ),
                        kind="evidence",
                        metadata={"hop": 1, "root": root, "bridge": b1},
                    )
                )
                draft_docs.append(
                    _DraftDoc(
                        tmp_id=hop2_id,
                        title=f"Hardware Dependency Note: {b1}",
                        text=(
                            f"{b1} {verb2} {b2}. "
                            f"Component schematics establish that {b1} delegates kernel execution "
                            f"directly to {b2} across compute shelves. {_pick_context_pad(rng)}"
                        ),
                        kind="evidence",
                        metadata={"hop": 2, "bridge": b1, "bridge2": b2},
                    )
                )
                draft_docs.append(
                    _DraftDoc(
                        tmp_id=hop3_id,
                        title=f"Measured Profile: {b2}",
                        text=(
                            f"{b2} reported {pred} of {gold_val}. "
                            f"Independent verification trials measured {b2} {pred} at {gold_val} "
                            f"under reference thermal constraints. {_pick_context_pad(rng)}"
                        ),
                        kind="evidence",
                        metadata={"hop": 3, "bridge": b2, "predicate": pred, "value": gold_val},
                    )
                )
                question = f"What is the {pred} of the underlying hardware component used by {root}?"
                q_type = "inference"
                req_ids = (hop1_id, hop2_id, hop3_id)
                seed_ents = (root,)
                decoy_roots = [root]
                decoy_pred = pred

            elif archetype == 2:
                # Temporal 2-hop: A -> B -> year
                root = _sample_unique_names(rng, 1, _ROOT_SUFFIXES, used_names)[0]
                bridge = _sample_unique_names(rng, 1, _BRIDGE_SUFFIXES, used_names)[0]
                year_val = int(rng.integers(2016, 2026))
                gold_val, gold_aliases = _format_metric("year", "", year_val)

                hop1_id = f"q{q_idx}_hop1"
                hop2_id = f"q{q_idx}_hop2"
                draft_docs.append(
                    _DraftDoc(
                        tmp_id=hop1_id,
                        title=f"Platform Architecture Brief: {root}",
                        text=(
                            f"{root} {verb1} {bridge}. "
                            f"Release engineering documents state that {root} operates atop "
                            f"the {bridge} execution layer. {_pick_context_pad(rng)}"
                        ),
                        kind="evidence",
                        metadata={"hop": 1, "root": root, "bridge": bridge},
                    )
                )
                draft_docs.append(
                    _DraftDoc(
                        tmp_id=hop2_id,
                        title=f"Historical Release Record: {bridge}",
                        text=(
                            f"{bridge} reported year of {gold_val}. "
                            f"Archival release ledgers confirm {bridge} entered initial deployment "
                            f"in {gold_val}. {_pick_context_pad(rng)}"
                        ),
                        kind="evidence",
                        metadata={"hop": 2, "bridge": bridge, "predicate": "year", "value": gold_val},
                    )
                )
                question = f"What release year is reported for the platform that {root} operates on?"
                q_type = "temporal"
                req_ids = (hop1_id, hop2_id)
                seed_ents = (root,)
                decoy_roots = [root]
                decoy_pred = "year"

            else:
                # Comparison 2-hop: compare A1 (via B1) vs A2 (via B2) on pred
                a1, a2 = _sample_unique_names(rng, 2, _ROOT_SUFFIXES, used_names)
                b1, b2 = _sample_unique_names(rng, 2, _BRIDGE_SUFFIXES, used_names)
                v1, v2 = _sample_distinct_values(rng, low, high, step, 2)
                v1_str, _ = _format_metric(pred, unit, v1)
                v2_str, _ = _format_metric(pred, unit, v2)
                ask_lower = bool(rng.integers(0, 2) == 0)
                if ask_lower:
                    gold_val = a1 if v1 < v2 else a2
                    cmp_word = "lower"
                else:
                    gold_val = a1 if v1 > v2 else a2
                    cmp_word = "higher"
                gold_aliases = (gold_val,)

                h1a, h1b = f"q{q_idx}_h1a", f"q{q_idx}_h1b"
                h2a, h2b = f"q{q_idx}_h2a", f"q{q_idx}_h2b"
                draft_docs.extend(
                    [
                        _DraftDoc(
                            tmp_id=h1a,
                            title=f"Architecture Sheet: {a1}",
                            text=(
                                f"{a1} {verb1} {b1}. "
                                f"Production inventory records confirm {a1} relies on {b1} for "
                                f"compute orchestration. {_pick_context_pad(rng)}"
                            ),
                            kind="evidence",
                            metadata={"hop": 1, "root": a1, "bridge": b1},
                        ),
                        _DraftDoc(
                            tmp_id=h1b,
                            title=f"Architecture Sheet: {a2}",
                            text=(
                                f"{a2} {verb2} {b2}. "
                                f"Production inventory records confirm {a2} relies on {b2} for "
                                f"compute orchestration. {_pick_context_pad(rng)}"
                            ),
                            kind="evidence",
                            metadata={"hop": 1, "root": a2, "bridge": b2},
                        ),
                        _DraftDoc(
                            tmp_id=h2a,
                            title=f"Benchmark Summary: {b1}",
                            text=(
                                f"{b1} reported {pred} of {v1_str}. "
                                f"Standard laboratory benchmarks verified {b1} {pred} at {v1_str}. "
                                f"{_pick_context_pad(rng)}"
                            ),
                            kind="evidence",
                            metadata={"hop": 2, "bridge": b1, "predicate": pred, "value": v1_str},
                        ),
                        _DraftDoc(
                            tmp_id=h2b,
                            title=f"Benchmark Summary: {b2}",
                            text=(
                                f"{b2} reported {pred} of {v2_str}. "
                                f"Standard laboratory benchmarks verified {b2} {pred} at {v2_str}. "
                                f"{_pick_context_pad(rng)}"
                            ),
                            kind="evidence",
                            metadata={"hop": 2, "bridge": b2, "predicate": pred, "value": v2_str},
                        ),
                    ]
                )
                question = f"Which system has {cmp_word} {pred}: {a1} or {a2}?"
                q_type = "comparison"
                req_ids = (h1a, h1b, h2a, h2b)
                seed_ents = (a1, a2)
                decoy_roots = [a1, a2]
                decoy_pred = pred

            # Regime-specific lexical decoy trap injection (6 decoys per query)
            if regime == "lexical_decoy_trap":
                n_dec_for_q = 6
                red_herrings = _sample_unique_names(rng, n_dec_for_q, _BRIDGE_SUFFIXES, used_names)
                for d_i in range(n_dec_for_q):
                    dec_root = decoy_roots[d_i % len(decoy_roots)]
                    tmpl = _DECOY_COMMENTARY_TEMPLATES[d_i % len(_DECOY_COMMENTARY_TEMPLATES)]
                    dec_id = f"q{q_idx}_lexdec_{d_i}"
                    q_decoys.append(dec_id)
                    draft_docs.append(
                        _DraftDoc(
                            tmp_id=dec_id,
                            title=f"{dec_root} {decoy_pred.capitalize()} Review Note {d_i + 1}",
                            text=tmpl.format(
                                root=dec_root,
                                pred=decoy_pred,
                                red_herring=red_herrings[d_i],
                            ),
                            kind="lexical_decoy",
                            metadata={"target_root": dec_root, "predicate": decoy_pred},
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

    # Background documents covering unrelated systems (18 docs)
    draft_docs.extend(_make_background_docs(rng, n_docs=18, used_names=used_names))

    # Regime-level Noisy-TV operational chatter injection (20 length-matched docs)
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
        # 20 Noisy-TV chatter docs: 12 entity-targeted queue notes (3 per query)
        # + 8 general queue notes so naive lexical/cosine/entropy retrievers feel a genuine Noisy-TV trap.
        bp_counter = 0
        for dq in draft_queries:
            ent = dq.seed_entities[0] if dq.seed_entities else None
            p_word = str(dq.metadata.get("predicate", "calibration"))
            for _ in range(3):
                bp_doc = _make_noisy_tv_doc(
                    rng, bp_counter, domain_words, mentioned_entity=ent, mentioned_pred=p_word
                )
                draft_docs.append(bp_doc)
                global_distractor_tmp_ids.append(bp_doc.tmp_id)
                bp_counter += 1
        while bp_counter < 20:
            bp_doc = _make_noisy_tv_doc(rng, bp_counter, domain_words)
            draft_docs.append(bp_doc)
            global_distractor_tmp_ids.append(bp_doc.tmp_id)
            bp_counter += 1
    elif regime == "unanswerable_boundary":
        for i in range(4):
            bp_doc = _make_noisy_tv_doc(rng, i, domain_words)
            draft_docs.append(bp_doc)
            global_distractor_tmp_ids.append(bp_doc.tmp_id)

    # Shuffle corpus per seed and assign opaque doc_000, doc_001, ... IDs
    perm = rng.permutation(len(draft_docs))
    shuffled_drafts = [draft_docs[int(i)] for i in perm]
    old_to_new: dict[str, str] = {}
    docs: list[Document] = []
    for idx, dd in enumerate(shuffled_drafts):
        opaque_id = f"doc_{idx:03d}"
        old_to_new[dd.tmp_id] = opaque_id
        docs.append(
            Document(
                doc_id=opaque_id,
                title=dd.title,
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
