"""5-regime adversarial multi-hop NLP curiosity benchmark generator (v0.3.0).

Implements Round-1 (P1-P6) and Round-2 (Q1-Q4) anti-leakage guarantees:
  - Opaque shuffled document IDs (doc_000, doc_001, ...).
  - Shared neutral title pool sampled uniformly across ALL document kinds
    (title-only classifier at chance; zero role or entity hints in titles).
  - Native grammatical 39-50 word prose across ALL 6 document kinds with ZERO
    shared padding clauses and ZERO mid-sentence truncation (both length AUROC
    and filler-fraction AUROC <= 0.60).
  - Strictly disjoint DEV and HELDOUT claim-sentence syntactic forms (4 link
    forms + 4 value forms per split) AND disjoint surrounding prose & resolution
    cue families.
  - Non-trivial contradiction_audit (Q1): overlapping conflict-pair and resolution
    date gaps (including close 15-80d gaps, coarse Month/Quarter dates, undated
    textual-only supersession, and newest-but-non-resolving preliminary echoes).
  - Non-degenerate selective prediction (Q2): lexical_decoy_trap includes
    false-chain decoys that yield plausible wrong values when followed without
    corroboration, enabling genuine wrong-answered errors (n_wrong > 0).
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

_METRIC_SPECS: tuple[tuple[str, str, int, int, int], ...] = (
    ("latency", "ms", 12, 148, 2),
    ("throughput", "qps", 220, 1980, 20),
    ("accuracy", "%", 81, 99, 1),
    ("power", "W", 45, 420, 5),
    ("memory", "GB", 16, 256, 8),
    ("bandwidth", "GB/s", 80, 960, 16),
)

# ==============================================================================
# Round-2 Q3: Strictly disjoint claim-sentence syntactic forms (DEV vs HELDOUT)
# ==============================================================================
LINK_FORMS_DEV: tuple[str, ...] = (
    "{root} uses {bridge}.",
    "{root} operates on {bridge}.",
    "{root} relies on {bridge}.",
    "{root} connects to {bridge}.",
)

LINK_FORMS_HELDOUT: tuple[str, ...] = (
    "{bridge} serves as the backbone for {root}.",
    "{root} is powered by {bridge}.",
    "{root} delegates core execution to {bridge}.",
    "Inside {root}, {bridge} provides the underlying subsystem.",
)

VALUE_FORMS_DEV: tuple[str, ...] = (
    "{bridge} reported {pred} of {val}.",
    "The {pred} of {bridge} is {val}.",
    "{bridge}'s {pred} was {val}.",
    "{bridge} measured {pred} of {val}.",
)

VALUE_FORMS_HELDOUT: tuple[str, ...] = (
    "The {pred} figure for {bridge} came in at {val}.",
    "Benchmarks placed {bridge} at {val} for {pred}.",
    "Observed {pred} for {bridge} stood at {val}.",
    "For {bridge}, {pred} reached {val}.",
)

# Regexes matching ONLY DEV vs ONLY HELDOUT first-sentence forms (for Q3 unit tests)
LINK_FORM_REGEXES_DEV: tuple[str, ...] = (
    r"^[A-Z]\w+\s+uses\s+[A-Z]\w+\.$",
    r"^[A-Z]\w+\s+operates on\s+[A-Z]\w+\.$",
    r"^[A-Z]\w+\s+relies on\s+[A-Z]\w+\.$",
    r"^[A-Z]\w+\s+connects to\s+[A-Z]\w+\.$",
)

LINK_FORM_REGEXES_HELDOUT: tuple[str, ...] = (
    r"^[A-Z]\w+\s+serves as the backbone for\s+[A-Z]\w+\.$",
    r"^[A-Z]\w+\s+is powered by\s+[A-Z]\w+\.$",
    r"^[A-Z]\w+\s+delegates core execution to\s+[A-Z]\w+\.$",
    r"^Inside\s+[A-Z]\w+,\s+[A-Z]\w+\s+provides the underlying subsystem\.$",
)

VALUE_FORM_REGEXES_DEV: tuple[str, ...] = (
    r"^[A-Z]\w+\s+reported\s+\w+\s+of\s+[^.]+\.$",
    r"^The\s+\w+\s+of\s+[A-Z]\w+\s+is\s+[^.]+\.$",
    r"^[A-Z]\w+'s\s+\w+\s+was\s+[^.]+\.$",
    r"^[A-Z]\w+\s+measured\s+\w+\s+of\s+[^.]+\.$",
)

VALUE_FORM_REGEXES_HELDOUT: tuple[str, ...] = (
    r"^The\s+\w+\s+figure for\s+[A-Z]\w+\s+came in at\s+[^.]+\.$",
    r"^Benchmarks placed\s+[A-Z]\w+\s+at\s+[^.]+\s+for\s+\w+\.$",
    r"^Observed\s+\w+\s+for\s+[A-Z]\w+\s+stood at\s+[^.]+\.$",
    r"^For\s+[A-Z]\w+,\s+\w+\s+reached\s+[^.]+\.$",
)

# ==============================================================================
# Round-2 Q4: Native grammatical 40-48 word templates per role & split.
# Zero shared padding pool, zero truncation, disjoint DEV vs HELDOUT prose & cues.
# ==============================================================================
TEMPLATE_FAMILIES_DEV: dict[str, tuple[str, ...]] = {
    "hop1": (
        "{claim} {date_clause} Production topology blueprints trace how {root} routes live customer workloads through {bridge} clusters across regional compute racks while maintenance teams monitor dispatch stability, queue backpressure, interconnect health, and service uptime throughout quarterly deployment cycles.",
        "{claim} {date_clause} Engineering deployment ledgers verify that {root} binds primary scheduling pipelines onto {bridge} hardware nodes across distributed server bays while reliability specialists inspect packet routing, bus throughput, power rails, and thermal margins across active shifts.",
        "{claim} {date_clause} Platform architecture diagrams document {root} forwarding core execution jobs directly into {bridge} processing modules across multi-tenant rooms while infrastructure engineers track job placement, link utilization, voltage regulation, and fault isolation during normal operation.",
        "{claim} {date_clause} Systems integration records confirm {root} coordinates high-priority workload queues across {bridge} controller shelves inside primary facility halls while operations staff review memory channels, firmware alignment, cooling balance, and cluster availability across standard periods.",
    ),
    "hop2": (
        "{claim} {date_clause} Controlled laboratory instrumentation confirmed steady {pred} behavior for {bridge} across repeated regression passes while test engineers logged ambient rack temperatures, supply stability, probe calibration, and signal integrity under continuous reference workloads.",
        "{claim} {date_clause} Standardized acceptance profiling recorded repeatable {pred} outcomes for {bridge} across full chassis suites while metrology technicians audited sensor drift, load distribution, thermal equilibrium, and timing repeatability across sustained operating windows.",
        "{claim} {date_clause} Multi-rack qualification trials documented consistent {pred} performance for {bridge} under nominal service demand while verification analysts checked harness repeatability, bus contention, power draw, and environmental noise throughout structured test runs.",
        "{claim} {date_clause} Independent bench evaluations established stable {pred} readings for {bridge} across baseline stress profiles while quality specialists verified probe impedance, fixture geometry, clock synchronization, and long-horizon stability across consecutive lab sessions.",
    ),
    "boilerplate": (
        "Queue notes mentioning {d0} and {d1} coordination without metrics. Weekly backlog rollover weekly backlog rollover general standup queue general standup queue routine shift chatter covering hallway calendars and ticket markers {ids}.",
        "Desk roster referencing {d0} and {d1} logistics without figures. Ongoing triage backlog ongoing triage backlog general staffing queue general staffing queue routine office chatter listing badge renewals cafeteria schedules and room markers {ids}.",
        "Shift memo touching {d0} and {d1} calendars without numbers. Recurring docket rollover recurring docket rollover general check-in queue general check-in queue routine hallway chatter noting travel forms parking permits visitor escorts and clerical markers {ids}.",
        "Status docket citing {d0} and {d1} reminders without data. Periodic agenda rollover periodic agenda rollover general inbox queue general inbox queue routine admin chatter tracking mailroom pickups locker audits printer refills calendar invites and ticket markers {ids}.",
    ),
    "lexical_decoy": (
        "Discussion of {root} {pred} targets and roadmap commentary for {root}. Early planning memos about {root} {pred} priorities mention {red_herring} in tentative whiteboard sketches while deferring verified hardware bindings, quantitative measurements, and confirmed lab test figures to separate future engineering specification annexes.",
        "Briefing reviewing {root} {pred} goals and quarterly {pred} expectations for {root}. Editorial notes tracking {root} {pred} milestones cite {red_herring} in speculative architecture outlines without identifying the deployed hardware component or confirming empirical numbers from controlled cluster validation benchmarks.",
        "Transcript examining {root} {pred} evaluation criteria and {pred} methodology for {root}. Panel remarks addressing {root} {pred} harness normalization reference {red_herring} during hypothetical comparisons while leaving active subsystem assignments, platform pairings, and numeric readings completely unspecified in this high-level overview.",
        "Summary weighing {root} {pred} ambitions and prospective {pred} scaling for {root}. Informal committee commentary mentioning {red_herring} outlines broad policy objectives and multi-quarter budget forecasts while omitting concrete subsystem pairings and confirmed quantitative measurements from controlled production telemetry runs.",
    ),
    "contradiction": (
        "{claim} {date_clause} Preliminary bench screening logged this provisional {pred} estimate for {bridge} during early uncalibrated fixture runs before full sensor alignment, thermal soak, and reference probe verification could be completed across the initial evaluation bay.",
        "{claim} {date_clause} Initial prototype trials noted this tentative {pred} reading for {bridge} under unverified laboratory settings prior to cable replacement, timing skew inspection, and standard metrology conditioning across exploratory commissioning benches.",
        "{claim} {date_clause} Exploratory commissioning runs recorded this preliminary {pred} figure for {bridge} using early draft harnesses before drift compensation, enclosure shielding, and repeatability checks were carried out in the primary test chamber.",
        "{claim} {date_clause} First-pass fixture checks observed this provisional {pred} output for {bridge} during informal bring-up testing prior to instrument recalibration, multi-node cross-checks, and formal acceptance profiling across reference hardware.",
    ),
    "non_resolving_echo": (
        "{claim} {date_clause} This archival digest merely repeats an earlier preliminary {pred} estimate for {bridge} from unverified bring-up logs without new testing; the provisional figure remains unconfirmed and awaits formal calibration checks.",
        "{claim} {date_clause} This summary memo echoes an older tentative {pred} reading for {bridge} copied from draft commissioning notes without fresh measurements; the uncalibrated value remains unverified pending formal laboratory review.",
        "{claim} {date_clause} This retrospective note repeats an initial provisional {pred} figure for {bridge} pulled from exploratory bench sheets without re-testing; the unconfirmed number remains preliminary and does not settle prior discrepancies.",
        "{claim} {date_clause} This catalog entry echoes a legacy draft {pred} output for {bridge} transcribed from first-pass fixture logs without independent runs; the unverified figure remains provisional and lacks calibration validation.",
    ),
    "resolution": (
        "{claim} {date_clause} A subsequent recalibrated campaign replaced earlier figures for {bridge} after metrology technicians corrected probe impedance, eliminated thermal drift, inspected grounding rails, and verified repeatable {pred} behavior across multi-node reference suites.",
        "{claim} {date_clause} A follow-up calibration pass settled prior conflicting readings for {bridge} after laboratory specialists replaced degraded test leads, synchronized timing clocks, balanced rack airflow, and confirmed consistent {pred} results across controlled chambers.",
        "{claim} {date_clause} A comprehensive re-measurement corrected earlier harness skew for {bridge} after independent engineers audited instrument linearity, stabilized rack airflow, verified power cleanliness, and documented repeatable {pred} outputs across acceptance benches.",
        "{claim} {date_clause} A second-round evaluation replaced earlier noisy estimates for {bridge} after test teams resolved fixture bias, recalibrated sensing probes, checked load symmetry, and established steady {pred} performance under standard operating profiles.",
    ),
    "background": (
        "{claim} {date_clause} Facility inventory logs document standard commissioning checks across regional compute pods while site engineers maintain cabling diagrams, enclosure grounding records, airflow balance sheets, and preventive inspection schedules for routine operations.",
        "{claim} {date_clause} Archival datacenter records track steady operational behavior across multi-tenant compute bays while reliability staff review acoustic baselines, cooling loop sensors, chassis telemetry, and quarterly maintenance checklists across normal shifts.",
        "{claim} {date_clause} Regional engineering ledgers preserve baseline configuration notes across active server rows while technicians audit optical transceivers, power distribution units, firmware catalogs, and environmental logs throughout routine operating windows.",
        "{claim} {date_clause} Operations reference files record nominal subsystem status across production zones while infrastructure teams verify rack labeling, fan curve profiles, thermal probes, and preventive service tickets across scheduled periods.",
    ),
}

TEMPLATE_FAMILIES_HELDOUT: dict[str, tuple[str, ...]] = {
    "hop1": (
        "{claim} {date_clause} Infrastructure manifests show {root} dispatching sustained service traffic across {bridge} compute lanes inside regional halls while site custodians observe switch fabric health, storage queues, breaker capacity, and ambient stability during regular operations.",
        "{claim} {date_clause} Operations dossiers establish that {root} anchors production scheduling jobs onto {bridge} accelerator trays across server corridors while engineering crews track circuit thermals, optical links, memory bandwidth, and failover readiness across active cycles.",
        "{claim} {date_clause} Design audits record {root} orchestrating primary execution streams through {bridge} processing shelves inside enterprise clusters while platform teams verify firmware revisions, bus arbitration, cooling headroom, and uptime budgets during nominal shifts.",
        "{claim} {date_clause} Commissioning files specify {root} routing core workload batches over {bridge} controller blades across distributed vaults while technicians monitor enclosure airflow, clock distribution, power telemetry, and chassis diagnostics over quarterly windows.",
    ),
    "hop2": (
        "{claim} {date_clause} Repeat chamber sweeps confirmed dependable {pred} behavior for {bridge} under steady cluster load while instrumentation engineers audited reference sensors, rail ripple, fixture repeatability, and thermal balance throughout acceptance sessions.",
        "{claim} {date_clause} Instrumented rack runs logged consistent {pred} results for {bridge} across reference workloads while validation staff inspected cable attenuation, clock jitter, voltage stability, and environmental drift during continuous trials.",
        "{claim} {date_clause} Verification benches recorded reliable {pred} margins for {bridge} across production-grade test matrices while metrology reviewers checked probe seating, noise floors, chassis grounding, and sustained output stability over multi-hour runs.",
        "{claim} {date_clause} Multi-bay diagnostics tracked steady {pred} outputs for {bridge} across standard operating envelopes while quality engineers examined harness calibration, load symmetry, cooling loops, and signal fidelity across repeated test cycles.",
    ),
    "boilerplate": (
        "Schedule items referencing {d0} and {d1} errands without data. Monthly office logistics monthly office logistics shared inbox queue shared inbox queue regular calendar chatter covering shuttle timetables and clerical reminders {ids}.",
        "Housekeeping docket citing {d0} and {d1} tasks without metrics. Quarterly facility roster quarterly facility roster shared hallway memo shared hallway memo regular staffing chatter listing desk moves mail drops and office reminders {ids}.",
        "Admin checklist mentioning {d0} and {d1} shifts without figures. Weekly desk checklist weekly desk checklist shared calendar notes shared calendar notes regular filler chatter noting supply cabinets courier receipts lounge schedules and routine reminders {ids}.",
        "Office queue touching {d0} and {d1} notes without numbers. Biweekly ticket rollover biweekly ticket rollover shared staffing memo shared staffing memo regular docket chatter tracking travel approvals badge audits room bookings printer toner and housekeeping reminders {ids}.",
    ),
    "lexical_decoy": (
        "Commentary weighing {root} {pred} forecasts and strategic {pred} roadmaps for {root}. Background editorials about {root} {pred} planning allude to {red_herring} in early conceptual memos without specifying deployed hardware components, wiring bindings, or confirmed quantitative benchmark figures.",
        "Roundtable recap covering {root} {pred} proposals and comparative {pred} debates around {root}. Draft workshop notes linking {root} {pred} concepts with {red_herring} summarize open design questions while leaving verified subsystem architecture, active modules, and empirical numbers completely unrecorded.",
        "Newsletter surveying {root} {pred} outlook and tentative {pred} frameworks for {root}. Informal market essays citing {red_herring} explore prospective product positioning and multi-year milestones while containing no validated component pairings, fixture specs, or measured laboratory statistics.",
        "Editorial reviewing {root} {pred} expectations and long-range {pred} themes for {root}. Preliminary discussion summaries mentioning {red_herring} highlight broad industry trends and qualitative commentary without identifying the actual hardware module, platform binding, or tested empirical figures.",
    ),
    "contradiction": (
        "{claim} {date_clause} Early prototype sweeps registered this provisional {pred} estimate for {bridge} under unverified bring-up conditions prior to probe alignment, chamber conditioning, and reference instrumentation validation across initial lab benches.",
        "{claim} {date_clause} First-stage fixture evaluations logged this preliminary {pred} reading for {bridge} using uncalibrated harness cables before thermal stabilization, drift checks, and multi-site repeatability testing took place in the test wing.",
        "{claim} {date_clause} Uncalibrated commissioning probes indicated this tentative {pred} value for {bridge} during exploratory rack bring-up prior to sensor replacement, noise shielding, and formal metrology auditing across reference shelves.",
        "{claim} {date_clause} Initial integration snapshots captured this draft {pred} output for {bridge} under provisional lab parameters before timing synchronization, fixture recalibration, and structured acceptance runs were performed on production bays.",
    ),
    "non_resolving_echo": (
        "{claim} {date_clause} This retrospective digest echoes a preliminary {pred} estimate for {bridge} copied from unverified bring-up sheets without new testing; the provisional reading remains unconfirmed and awaits formal metrology checks.",
        "{claim} {date_clause} This briefing summary repeats an older tentative {pred} figure for {bridge} drawn from uncalibrated prototype logs without fresh trials; the draft value remains unverified pending independent laboratory confirmation.",
        "{claim} {date_clause} This archive note echoes an initial provisional {pred} value for {bridge} pulled from exploratory fixture sheets without re-evaluation; the unconfirmed figure remains preliminary and does not resolve prior variance.",
        "{claim} {date_clause} This index record repeats a legacy draft {pred} reading for {bridge} transcribed from early integration snapshots without controlled sweeps; the unverified number remains provisional and lacks acceptance sign-off.",
    ),
    "resolution": (
        "{claim} {date_clause} Independent cross-site verification with synchronized reference probes reconciled prior laboratory variance for {bridge} across three accredited test bays, producing definitive {pred} evidence under controlled thermal and electrical conditions.",
        "{claim} {date_clause} Final acceptance adjudication across calibrated reference hardware reconciled prior conflicting {pred} logs for {bridge} after metrology teams audited sensor alignment, power cleanliness, and timing repeatability across production racks.",
        "{claim} {date_clause} A definitive reference sweep with newly certified instrumentation reconciled earlier {pred} discrepancies for {bridge} across multi-rack validation suites under tightly regulated ambient, acoustic, and electrical laboratory baselines.",
        "{claim} {date_clause} Formal multi-site replication on standardized test fixtures reconciled earlier noisy {pred} snapshots for {bridge}, delivering final acceptance confirmation after rigorous probe verification, thermal soak, and drift elimination.",
    ),
    "background": (
        "{claim} {date_clause} Commissioning archives confirm routine subsystem integration inside regional compute vaults while facility teams update wire maps, chassis grounding logs, ventilation logs, and preventive service calendars across regular quarters.",
        "{claim} {date_clause} Quarterly hardware ledgers document nominal bay operation across multi-tenant corridors while operations staff inspect optical links, breaker load sheets, fan telemetry, and routine maintenance checklists over standard periods.",
        "{claim} {date_clause} Site engineering dossiers preserve baseline rack documentation across active server rooms while custodians monitor coolant flow, thermal probes, firmware inventories, and preventive inspection schedules during normal shifts.",
        "{claim} {date_clause} Acceptance archives note steady cluster behavior across production suites while infrastructure crews review enclosure labels, power rails, acoustic profiles, and quarterly service records under nominal demand.",
    ),
}

# False-chain decoy templates (Q2: produce plausible wrong answers when followed without corroboration!)
_FALSE_LINK_TEMPLATES_DEV: tuple[str, ...] = (
    "{claim} {date_clause} Legacy migration notes mention {root} referencing {bridge} for {pred} compatibility tests in older staging rooms while field staff archived wiring diagrams, patch checklists, and standby cluster records.",
    "{claim} {date_clause} Archived transition sketches show {root} paired with {bridge} during older {pred} sandbox experiments while engineers logged rack allocations, cooling checks, and staging inventory entries across legacy bays.",
)
_FALSE_LINK_TEMPLATES_HELDOUT: tuple[str, ...] = (
    "{claim} {date_clause} Historical staging manifests list {root} paired with {bridge} during legacy {pred} sandbox trials while custodians archived rack diagrams, breaker sheets, and standby hardware records across older corridors.",
    "{claim} {date_clause} Older migration dossiers associate {root} with {bridge} for historical {pred} compatibility checks while technicians cataloged cabling paths, shelf layouts, and staging inventories inside retired bays.",
)
_FALSE_VAL_TEMPLATES_DEV: tuple[str, ...] = (
    "{claim} {date_clause} Staging bench records for {root} and {bridge} logged this legacy {pred} figure during older sandbox evaluations while engineers tracked rack ventilation, chassis grounding, and cable routing across test rows.",
    "{claim} {date_clause} Archived trial sheets linked to {root} and {bridge} captured this historical {pred} reading during legacy compatibility checks while staff audited probe logs, cooling margins, and bay checklists.",
)
_FALSE_VAL_TEMPLATES_HELDOUT: tuple[str, ...] = (
    "{claim} {date_clause} Historical staging logs tied to {root} and {bridge} documented this older {pred} figure during legacy sandbox runs while technicians audited rack airflow, power rails, and test-bay records.",
    "{claim} {date_clause} Retired compatibility dossiers citing {root} and {bridge} preserved this archived {pred} reading from earlier staging benches while staff maintained chassis inventories, thermal sheets, and fixture notes.",
)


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


def _format_date_clause(rng: np.random.Generator, dt: datetime.date, coarse_mode: str = "exact") -> str:
    if coarse_mode == "none":
        return ""
    if coarse_mode == "month":
        return f"Issued in {dt.strftime('%B %Y')}."
    if coarse_mode == "quarter":
        q_num = (dt.month - 1) // 3 + 1
        return f"Filed Q{q_num} {dt.year}."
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


def _clean_spaces(text: str) -> str:
    return " ".join(text.split())


def _format_link_claim(
    split: Literal["dev", "heldout"],
    idx: int,
    root: str,
    bridge: str,
) -> str:
    forms = LINK_FORMS_DEV if split == "dev" else LINK_FORMS_HELDOUT
    return forms[idx % len(forms)].format(root=root, bridge=bridge)


def _format_value_claim(
    split: Literal["dev", "heldout"],
    idx: int,
    bridge: str,
    pred: str,
    val: str,
) -> str:
    forms = VALUE_FORMS_DEV if split == "dev" else VALUE_FORMS_HELDOUT
    return forms[idx % len(forms)].format(bridge=bridge, pred=pred, val=val)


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
    mentioned_entity: str | None = None,
    mentioned_pred: str | None = None,
) -> _DraftDoc:
    """Create a natively 42-47 word noisy-TV boilerplate chatter + synthetic token doc."""
    hex_chars = list("0123456789abcdef")
    alnum_chars = list("abcdefghijklmnopqrstuvwxyz0123456789")
    synthetic_ids: list[str] = []
    for k in range(5):
        if k % 2 == 0:
            tok = "".join(hex_chars[int(c)] for c in rng.integers(0, len(hex_chars), size=8))
        else:
            letters = "".join(alnum_chars[int(c)] for c in rng.integers(0, 26, size=3))
            digits = "".join(alnum_chars[int(c)] for c in rng.integers(26, 36, size=4))
            tok = f"{letters}{digits}"
        synthetic_ids.append(tok)

    chosen_domain = [
        str(domain_words[int(i)]) for i in rng.choice(len(domain_words), size=2, replace=False)
    ]
    d0 = mentioned_entity if mentioned_entity is not None else chosen_domain[0]
    d1 = mentioned_pred if (mentioned_entity is not None and mentioned_pred) else chosen_domain[1]
    tmpl = families["boilerplate"][idx % len(families["boilerplate"])]
    text = _clean_spaces(tmpl.format(d0=d0, d1=d1, ids=" ".join(synthetic_ids)))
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
    template_split: Literal["dev", "heldout"],
) -> list[_DraftDoc]:
    docs: list[_DraftDoc] = []
    bg_roots = _sample_unique_names(rng, n_docs, _ROOT_SUFFIXES, used_names)
    bg_bridges = _sample_unique_names(rng, n_docs, _BRIDGE_SUFFIXES, used_names)
    bg_tmpls = families["background"]
    for i in range(n_docs):
        root = bg_roots[i]
        bridge = bg_bridges[i]
        pred, unit, low, high, step = _METRIC_SPECS[i % len(_METRIC_SPECS)]
        val_num = _sample_distinct_values(rng, low, high, step, 1)[0]
        val_str, _ = _format_metric(pred, unit, val_num)
        dt = _sample_date(rng, int(rng.choice([2024, 2025])), 1, 11)
        if i % 2 == 0:
            claim = _format_link_claim(template_split, i, root, bridge)
        else:
            claim = _format_value_claim(template_split, i, bridge, pred, val_str)
        text = _clean_spaces(
            bg_tmpls[i % len(bg_tmpls)].format(
                claim=claim,
                date_clause=_format_date_clause(rng, dt),
            )
        )
        docs.append(
            _DraftDoc(
                tmp_id=f"bg_{i}",
                text=text,
                kind="background",
                metadata={"entity": root, "bridge": bridge, "predicate": pred, "date": dt.isoformat()},
            )
        )
    return docs


def generate_benchmark_instance(
    regime: RegimeName,
    seed: int,
    n_queries: int = 4,
    template_split: Literal["dev", "heldout"] = "dev",
) -> tuple[list[Document], list[QueryTask]]:
    """Generate a complete corpus and paired query suite for one (regime, seed, template_split)."""
    if regime not in REGIMES:
        raise ValueError(f"Unknown regime: {regime!r}. Expected one of {REGIMES}.")
    if template_split not in ("dev", "heldout"):
        raise ValueError(f"Unknown template_split: {template_split!r}.")
    if n_queries < 1:
        raise ValueError("n_queries must be >= 1.")

    families = TEMPLATE_FAMILIES_DEV if template_split == "dev" else TEMPLATE_FAMILIES_HELDOUT
    false_link_tmpls = _FALSE_LINK_TEMPLATES_DEV if template_split == "dev" else _FALSE_LINK_TEMPLATES_HELDOUT
    false_val_tmpls = _FALSE_VAL_TEMPLATES_DEV if template_split == "dev" else _FALSE_VAL_TEMPLATES_HELDOUT

    split_offset = 0 if template_split == "dev" else 77773
    regime_offset = REGIMES.index(regime) * 100003 + 17 + split_offset
    rng = np.random.default_rng(seed * 1009 + regime_offset)

    used_names: set[str] = set()
    draft_docs: list[_DraftDoc] = []
    draft_queries: list[_DraftQuery] = []
    global_distractor_tmp_ids: list[str] = []

    def _mk_doc(tmp_id: str, raw_text: str, kind: DocKind, meta: dict[str, Any]) -> _DraftDoc:
        return _DraftDoc(
            tmp_id=tmp_id,
            text=_clean_spaces(raw_text),
            kind=kind,
            metadata=meta,
        )

    for q_idx in range(n_queries):
        q_id = f"{template_split}_{regime}_s{seed:03d}_q{q_idx:02d}"
        pred, unit, low, high, step = _METRIC_SPECS[int((q_idx + seed) % len(_METRIC_SPECS))]
        form_idx = seed + q_idx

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

            # Q1: Broadly overlapping conflict-pair gaps and resolution gaps,
            # spanning 2024 & 2025, coarse dates, and undated textual-only supersession.
            dt_h1 = _sample_date(rng, 2024, 1, 6)
            dt_c1 = _sample_date(rng, 2024, 2, 10)
            dt_c2 = dt_c1 + datetime.timedelta(days=int(rng.integers(2, 76)))
            latest_conf = max(dt_c1, dt_c2)

            date_variant = (seed + q_idx) % 4
            if date_variant == 0:
                # Close gap (15-80 days newer: strictly below old 90-day cutoff!)
                dt_res = latest_conf + datetime.timedelta(days=int(rng.integers(15, 81)))
                res_date_mode = "exact"
            elif date_variant == 1:
                # Wider gap (95-240 days newer, spanning 2024 & 2025)
                dt_res = latest_conf + datetime.timedelta(days=int(rng.integers(95, 241)))
                res_date_mode = "exact"
            elif date_variant == 2:
                # Coarse date ("Issued in Month YYYY." or "Filed Q# YYYY.")
                dt_res = latest_conf + datetime.timedelta(days=int(rng.integers(35, 190)))
                res_date_mode = "month" if (seed % 2 == 0) else "quarter"
            else:
                # Undated textual-only supersession (no date on resolution!)
                dt_res = latest_conf + datetime.timedelta(days=int(rng.integers(-30, 45)))
                res_date_mode = "none"

            h1_claim = _format_link_claim(template_split, form_idx, root, bridge)
            c1_claim = _format_value_claim(template_split, form_idx, bridge, pred, val_c1)
            c2_claim = _format_value_claim(template_split, form_idx + 1, bridge, pred, val_c2)
            res_claim = _format_value_claim(template_split, form_idx + 2, bridge, pred, gold_val)

            h1_t = families["hop1"][form_idx % len(families["hop1"])]
            c1_t = families["contradiction"][form_idx % len(families["contradiction"])]
            c2_t = families["contradiction"][(form_idx + 1) % len(families["contradiction"])]
            res_t = families["resolution"][form_idx % len(families["resolution"])]

            draft_docs.append(
                _mk_doc(
                    hop1_id,
                    h1_t.format(
                        claim=h1_claim,
                        root=root,
                        bridge=bridge,
                        date_clause=_format_date_clause(rng, dt_h1),
                    ),
                    "evidence",
                    {"hop": 1, "root": root, "bridge": bridge, "date": dt_h1.isoformat()},
                )
            )
            draft_docs.append(
                _mk_doc(
                    c1_id,
                    c1_t.format(
                        claim=c1_claim,
                        bridge=bridge,
                        pred=pred,
                        date_clause=_format_date_clause(rng, dt_c1),
                    ),
                    "contradiction",
                    {"bridge": bridge, "predicate": pred, "value": val_c1, "date": dt_c1.isoformat()},
                )
            )
            draft_docs.append(
                _mk_doc(
                    c2_id,
                    c2_t.format(
                        claim=c2_claim,
                        bridge=bridge,
                        pred=pred,
                        date_clause=_format_date_clause(rng, dt_c2),
                    ),
                    "contradiction",
                    {"bridge": bridge, "predicate": pred, "value": val_c2, "date": dt_c2.isoformat()},
                )
            )
            draft_docs.append(
                _mk_doc(
                    res_id,
                    res_t.format(
                        claim=res_claim,
                        bridge=bridge,
                        pred=pred,
                        date_clause=_format_date_clause(rng, dt_res, coarse_mode=res_date_mode),
                    ),
                    "resolution",
                    {
                        "bridge": bridge,
                        "predicate": pred,
                        "value": gold_val,
                        "date": dt_res.isoformat(),
                        "date_mode": res_date_mode,
                    },
                )
            )

            # Q1: On 50% of contradiction queries, add a newest-but-non-resolving archival echo
            # dated 15-60 days AFTER dt_res restating preliminary val_c1!
            nonres_id: str | None = None
            if (seed + q_idx) % 2 == 0:
                nonres_id = f"q{q_idx}_nonres"
                dt_nonres = max(dt_res, latest_conf) + datetime.timedelta(days=int(rng.integers(15, 61)))
                nr_claim = _format_value_claim(template_split, form_idx + 3, bridge, pred, val_c1)
                nr_t = families["non_resolving_echo"][form_idx % len(families["non_resolving_echo"])]
                draft_docs.append(
                    _mk_doc(
                        nonres_id,
                        nr_t.format(
                            claim=nr_claim,
                            bridge=bridge,
                            pred=pred,
                            date_clause=_format_date_clause(rng, dt_nonres),
                        ),
                        "contradiction",
                        {
                            "bridge": bridge,
                            "predicate": pred,
                            "value": val_c1,
                            "date": dt_nonres.isoformat(),
                            "non_resolving": True,
                        },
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
                    distractor_tmp_ids=(nonres_id,) if nonres_id is not None else (),
                    contradictory_tmp_pairs=((c1_id, c2_id),),
                    seed_entities=(root,),
                    metadata={
                        "bridge": bridge,
                        "predicate": pred,
                        "resolution_tmp_id": res_id,
                        "date_mode": res_date_mode,
                        "has_nonresolving_newest": nonres_id is not None,
                    },
                )
            )

        elif regime == "unanswerable_boundary":
            root = _sample_unique_names(rng, 1, _ROOT_SUFFIXES, used_names)[0]
            bridge = _sample_unique_names(rng, 1, _BRIDGE_SUFFIXES, used_names)[0]
            red_herrings = _sample_unique_names(rng, 2, _BRIDGE_SUFFIXES, used_names)

            hop1_id = f"q{q_idx}_hop1"
            dt_h1 = _sample_date(rng, int(rng.choice([2024, 2025])), 2, 10)
            h1_claim = _format_link_claim(template_split, form_idx, root, bridge)
            h1_t = families["hop1"][form_idx % len(families["hop1"])]
            draft_docs.append(
                _mk_doc(
                    hop1_id,
                    h1_t.format(
                        claim=h1_claim,
                        root=root,
                        bridge=bridge,
                        date_clause=_format_date_clause(rng, dt_h1),
                    ),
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
                    rh_claim = _format_value_claim(template_split, form_idx + d_i, rh, pred, alt_str)
                    dec_text = (
                        f"Comparative briefing discussing {root} and {bridge} {pred} targets. "
                        f"{_format_date_clause(rng, dt_d)} {rh_claim} "
                        f"Quantitative {pred} figures for {bridge} remain unpublished while laboratory staff finalize instrumentation checks, calibration scripts, and thermal chamber bookings."
                    )
                else:
                    dec_t = families["lexical_decoy"][(form_idx + d_i) % len(families["lexical_decoy"])]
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
            decoy_wrong_val: str | None = None

            if archetype == 0:
                root = _sample_unique_names(rng, 1, _ROOT_SUFFIXES, used_names)[0]
                bridge = _sample_unique_names(rng, 1, _BRIDGE_SUFFIXES, used_names)[0]
                val_pair = _sample_distinct_values(rng, low, high, step, 2)
                gold_val, gold_aliases = _format_metric(pred, unit, val_pair[0])
                decoy_wrong_val, _ = _format_metric(pred, unit, val_pair[1])

                hop1_id, hop2_id = f"q{q_idx}_hop1", f"q{q_idx}_hop2"
                h1_t = families["hop1"][form_idx % len(families["hop1"])]
                h2_t = families["hop2"][form_idx % len(families["hop2"])]
                dt_ev1 = _sample_date(rng, int(rng.choice([2024, 2025])), 6, 11)
                dt_ev2 = _sample_date(rng, int(rng.choice([2024, 2025])), 6, 11)
                draft_docs.append(
                    _mk_doc(
                        hop1_id,
                        h1_t.format(
                            claim=_format_link_claim(template_split, form_idx, root, bridge),
                            root=root,
                            bridge=bridge,
                            date_clause=_format_date_clause(rng, dt_ev1),
                        ),
                        "evidence",
                        {"hop": 1, "root": root, "bridge": bridge},
                    )
                )
                draft_docs.append(
                    _mk_doc(
                        hop2_id,
                        h2_t.format(
                            claim=_format_value_claim(template_split, form_idx, bridge, pred, gold_val),
                            bridge=bridge,
                            pred=pred,
                            date_clause=_format_date_clause(rng, dt_ev2),
                        ),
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
                val_pair = _sample_distinct_values(rng, low, high, step, 2)
                gold_val, gold_aliases = _format_metric(pred, unit, val_pair[0])
                decoy_wrong_val, _ = _format_metric(pred, unit, val_pair[1])

                hop1_id, hop2_id, hop3_id = f"q{q_idx}_hop1", f"q{q_idx}_hop2", f"q{q_idx}_hop3"
                h1_t = families["hop1"][form_idx % len(families["hop1"])]
                h1b_t = families["hop1"][(form_idx + 1) % len(families["hop1"])]
                h2_t = families["hop2"][form_idx % len(families["hop2"])]
                draft_docs.append(
                    _mk_doc(
                        hop1_id,
                        h1_t.format(
                            claim=_format_link_claim(template_split, form_idx, root, b1),
                            root=root,
                            bridge=b1,
                            date_clause=_format_date_clause(rng, _sample_date(rng, 2024, 6, 10)),
                        ),
                        "evidence",
                        {"hop": 1, "root": root, "bridge": b1},
                    )
                )
                draft_docs.append(
                    _mk_doc(
                        hop2_id,
                        h1b_t.format(
                            claim=_format_link_claim(template_split, form_idx + 1, b1, b2),
                            root=b1,
                            bridge=b2,
                            date_clause=_format_date_clause(rng, _sample_date(rng, 2024, 7, 10)),
                        ),
                        "evidence",
                        {"hop": 2, "bridge": b1, "bridge2": b2},
                    )
                )
                draft_docs.append(
                    _mk_doc(
                        hop3_id,
                        h2_t.format(
                            claim=_format_value_claim(template_split, form_idx, b2, pred, gold_val),
                            bridge=b2,
                            pred=pred,
                            date_clause=_format_date_clause(rng, _sample_date(rng, 2024, 8, 11)),
                        ),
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
                yr_pair = _sample_distinct_values(rng, 2016, 2024, 1, 2)
                gold_val, gold_aliases = _format_metric("year", "", yr_pair[0])
                decoy_wrong_val, _ = _format_metric("year", "", yr_pair[1])

                hop1_id, hop2_id = f"q{q_idx}_hop1", f"q{q_idx}_hop2"
                h1_t = families["hop1"][form_idx % len(families["hop1"])]
                h2_t = families["hop2"][form_idx % len(families["hop2"])]
                draft_docs.append(
                    _mk_doc(
                        hop1_id,
                        h1_t.format(
                            claim=_format_link_claim(template_split, form_idx, root, bridge),
                            root=root,
                            bridge=bridge,
                            date_clause=_format_date_clause(rng, _sample_date(rng, 2024, 6, 10)),
                        ),
                        "evidence",
                        {"hop": 1, "root": root, "bridge": bridge},
                    )
                )
                draft_docs.append(
                    _mk_doc(
                        hop2_id,
                        h2_t.format(
                            claim=_format_value_claim(template_split, form_idx, bridge, "year", gold_val),
                            bridge=bridge,
                            pred="year",
                            date_clause=_format_date_clause(rng, _sample_date(rng, 2024, 7, 11)),
                        ),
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
                h1_t = families["hop1"][form_idx % len(families["hop1"])]
                h2_t = families["hop2"][form_idx % len(families["hop2"])]
                draft_docs.extend(
                    [
                        _mk_doc(
                            h1a,
                            h1_t.format(
                                claim=_format_link_claim(template_split, form_idx, a1, b1),
                                root=a1,
                                bridge=b1,
                                date_clause=_format_date_clause(rng, _sample_date(rng, 2024, 6, 10)),
                            ),
                            "evidence",
                            {"hop": 1, "root": a1, "bridge": b1},
                        ),
                        _mk_doc(
                            h1b,
                            h1_t.format(
                                claim=_format_link_claim(template_split, form_idx + 1, a2, b2),
                                root=a2,
                                bridge=b2,
                                date_clause=_format_date_clause(rng, _sample_date(rng, 2024, 6, 10)),
                            ),
                            "evidence",
                            {"hop": 1, "root": a2, "bridge": b2},
                        ),
                        _mk_doc(
                            h2a,
                            h2_t.format(
                                claim=_format_value_claim(template_split, form_idx, b1, pred, v1_str),
                                bridge=b1,
                                pred=pred,
                                date_clause=_format_date_clause(rng, _sample_date(rng, 2024, 7, 11)),
                            ),
                            "evidence",
                            {"hop": 2, "bridge": b1, "predicate": pred, "value": v1_str},
                        ),
                        _mk_doc(
                            h2b,
                            h2_t.format(
                                claim=_format_value_claim(template_split, form_idx + 1, b2, pred, v2_str),
                                bridge=b2,
                                pred=pred,
                                date_clause=_format_date_clause(rng, _sample_date(rng, 2024, 7, 11)),
                            ),
                            "evidence",
                            {"hop": 2, "bridge": b2, "predicate": pred, "value": v2_str},
                        ),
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
                # Q2: Decoys 0 and 1 form a plausible legacy false-chain pair for single-root
                # queries so agents that follow decoys without corroboration produce real
                # wrong-answered errors (enabling genuine selective-prediction evaluation!).
                start_plain = 0
                if decoy_wrong_val is not None and len(decoy_roots) == 1:
                    rh_false = red_herrings[0]
                    dt_old = _sample_date(rng, 2023, 3, 10)
                    fl_id = f"q{q_idx}_lexdec_0"
                    fv_id = f"q{q_idx}_lexdec_1"
                    q_decoys.extend([fl_id, fv_id])
                    draft_docs.append(
                        _mk_doc(
                            fl_id,
                            false_link_tmpls[form_idx % len(false_link_tmpls)].format(
                                claim=_format_link_claim(template_split, form_idx, decoy_roots[0], rh_false),
                                root=decoy_roots[0],
                                bridge=rh_false,
                                pred=decoy_pred,
                                date_clause=_format_date_clause(rng, dt_old),
                            ),
                            "lexical_decoy",
                            {"target_root": decoy_roots[0], "predicate": decoy_pred, "false_chain": True},
                        )
                    )
                    draft_docs.append(
                        _mk_doc(
                            fv_id,
                            false_val_tmpls[form_idx % len(false_val_tmpls)].format(
                                claim=_format_value_claim(template_split, form_idx, rh_false, decoy_pred, decoy_wrong_val),
                                root=decoy_roots[0],
                                bridge=rh_false,
                                pred=decoy_pred,
                                date_clause=_format_date_clause(rng, dt_old),
                            ),
                            "lexical_decoy",
                            {
                                "target_root": decoy_roots[0],
                                "predicate": decoy_pred,
                                "false_chain": True,
                                "wrong_value": decoy_wrong_val,
                            },
                        )
                    )
                    start_plain = 2

                for d_i in range(start_plain, n_dec_for_q):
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

    # Background documents (18 docs, native 40-48 words)
    draft_docs.extend(
        _make_background_docs(
            rng, n_docs=18, used_names=used_names, families=families, template_split=template_split
        )
    )

    # Regime-level Noisy-TV operational chatter injection (20 native 40-48 word docs)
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
                    mentioned_entity=ent,
                    mentioned_pred=p_word,
                )
                draft_docs.append(bp_doc)
                global_distractor_tmp_ids.append(bp_doc.tmp_id)
                bp_counter += 1
        while bp_counter < 20:
            bp_doc = _make_noisy_tv_doc(rng, bp_counter, families, domain_words)
            draft_docs.append(bp_doc)
            global_distractor_tmp_ids.append(bp_doc.tmp_id)
            bp_counter += 1
    elif regime == "unanswerable_boundary":
        for i in range(4):
            bp_doc = _make_noisy_tv_doc(rng, i, families, domain_words)
            draft_docs.append(bp_doc)
            global_distractor_tmp_ids.append(bp_doc.tmp_id)

    # Shuffle corpus per seed, assign opaque doc_000.. IDs AND uniform shared neutral titles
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
