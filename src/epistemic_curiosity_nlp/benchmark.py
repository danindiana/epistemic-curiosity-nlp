"""5-regime adversarial multi-hop NLP curiosity benchmark generator (v0.5.0).

Implements Round-1 (P1-P6), Round-2 (Q1-Q4), Round-3 (S1b, S2a, S3, S6d), and Round-4 (V1c, V2a, V3, V4) guarantees:
  - Opaque shuffled document IDs (doc_000, doc_001, ...).
  - Shared neutral title pool sampled uniformly across ALL document kinds
    (title-only classifier at chance; zero role or entity hints in titles).
  - Native grammatical prose across ALL 6 document kinds with ZERO shared
    padding pool, ZERO mid-sentence truncation, and ZERO verbatim doubled
    phrases in boilerplate (length AUROC in [0.40, 0.60]).
  - Three strictly disjoint template splits: DEV (seeds 0..29), HELDOUT
    (seeds 1000..1029), and HELDOUT2 (seeds 2000..2029, renamed from 'sealed'
    per Round-4 V1c because all in-repo templates are visible to the implementer;
    truly sealed wordings are kept outside the repo and verified by SHA-256).
  - Decorrelated structural back-references (V2a): ~50% of resolvers cite prior
    conflicting values and ~50% omit them; ~50% of conflicting reports and
    ~50% of copy-echoes also mention a rival value, drawn independently of truth.
  - Decorrelated false chains (V3): false-chain links in lexical_decoy_trap
    draw dates, lengths, and template indices independently of true links
    (pairwise feature AUROC <= 0.65); true contested links are supported by a
    second independent corroborating document from the same template pool.
  - Orthogonally crossed contradiction factors (V4): resolution template,
    date variant, and echo presence are crossed via randomized complete blocks
    across seeds, with value/copy templates and back-references drawn independently.
"""

from __future__ import annotations

import datetime
from dataclasses import dataclass
from typing import Any, Literal

import numpy as np

from epistemic_curiosity_nlp.types import DocKind, Document, QueryTask, QueryType, RegimeName

TemplateSplit = Literal["dev", "heldout", "heldout2"]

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
    ("fisher_rao_retrieval_rag", "logtoku_dirichlet_rag"),
    ("fisher_rao_retrieval_rag", "committee_plus_sheaf"),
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
# Strictly disjoint claim-sentence syntactic forms across 3 in-repo splits:
#   DEV (used for development), HELDOUT (2nd family), HELDOUT2 (3rd family, V1c)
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

LINK_FORMS_HELDOUT2: tuple[str, ...] = (
    "{root} routes its primary runtime through {bridge}.",
    "{bridge} supplies the compute substrate for {root}.",
    "{root} is hosted atop {bridge}.",
    "Workloads in {root} execute on {bridge}.",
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

VALUE_FORMS_HELDOUT2: tuple[str, ...] = (
    "{bridge} posted {val} in {pred} trials.",
    "Lab sweeps put {bridge} at {val} on {pred}.",
    "In {pred} checks, {bridge} hit {val}.",
    "Instrumented runs logged {val} for {bridge} {pred}.",
)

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

LINK_FORM_REGEXES_HELDOUT2: tuple[str, ...] = (
    r"^[A-Z]\w+\s+routes its primary runtime through\s+[A-Z]\w+\.$",
    r"^[A-Z]\w+\s+supplies the compute substrate for\s+[A-Z]\w+\.$",
    r"^[A-Z]\w+\s+is hosted atop\s+[A-Z]\w+\.$",
    r"^Workloads in\s+[A-Z]\w+\s+execute on\s+[A-Z]\w+\.$",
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

VALUE_FORM_REGEXES_HELDOUT2: tuple[str, ...] = (
    r"^[A-Z]\w+\s+posted\s+[^.]+\s+in\s+\w+\s+trials\.$",
    r"^Lab sweeps put\s+[A-Z]\w+\s+at\s+[^.]+\s+on\s+\w+\.$",
    r"^In\s+\w+\s+checks,\s+[A-Z]\w+\s+hit\s+[^.]+\.$",
    r"^Instrumented runs logged\s+[^.]+\s+for\s+[A-Z]\w+\s+\w+\.$",
)

# ==============================================================================
# Native grammatical 35-44 word templates across DEV, HELDOUT, and SEALED.
# - Zero shared padding pool (Q4).
# - Zero verbatim doubled phrases in boilerplate (S6d).
# - Resolution templates structurally back-reference {val_c1} and {val_c2} (S2a).
# - False-chain decoys reuse hop1/hop2 templates directly (S3).
# ==============================================================================
TEMPLATE_FAMILIES_DEV: dict[str, tuple[str, ...]] = {
    "hop1": (
        "{claim} {date_clause} Production topology blueprints trace how {root} routes live workloads through {bridge} clusters across regional racks while engineers monitor dispatch stability, queue backpressure, interconnect health, and service uptime throughout quarterly cycles.",
        "{claim} {date_clause} Deployment ledgers confirm that primary scheduling pipelines bind onto assigned hardware nodes across distributed server bays while specialists inspect packet routing, bus throughput, power rails, and thermal margins across active shifts.",
        "{claim} {date_clause} Platform architecture sheets document {root} forwarding core execution jobs into {bridge} processing modules across multi-tenant rooms while infrastructure staff track job placement, link utilization, voltage regulation, and fault isolation during normal operation.",
        "{claim} {date_clause} Systems integration records show high-priority workload queues coordinating across dedicated controller shelves inside primary halls while operations teams review memory channels, firmware alignment, cooling balance, and cluster availability across standard periods.",
    ),
    "hop2": (
        "{claim} {date_clause} Controlled laboratory instrumentation confirmed steady {pred} behavior for {bridge} across repeated regression passes while test engineers logged ambient rack temperatures, supply stability, probe calibration, and signal integrity under continuous reference workloads.",
        "{claim} {date_clause} Standardized acceptance profiling recorded repeatable {pred} outcomes for {bridge} across full chassis suites while metrology technicians audited sensor drift, load distribution, thermal equilibrium, and timing repeatability across sustained operating windows.",
        "{claim} {date_clause} Multi-rack qualification trials documented consistent {pred} performance for {bridge} under nominal service demand while verification analysts checked harness repeatability, bus contention, power draw, and environmental noise throughout structured test runs.",
        "{claim} {date_clause} Independent bench evaluations established stable {pred} readings for {bridge} across baseline stress profiles while quality specialists verified probe impedance, fixture geometry, clock synchronization, and long-horizon stability across consecutive lab sessions.",
    ),
    "boilerplate": (
        "Queue notes mentioning {d0} and {d1} coordination without metrics. Weekly backlog item, standup list, hallway calendar, staffing checklist, inbox note, conference booking, courier log, badge renewal, supply slip, desk memo, ticket markers {ids}.",
        "Desk roster referencing {d0} and {d1} logistics without figures. Ongoing triage entry, general staffing sheet, office notice, cafeteria menu, visitor log, parking pass, mailroom receipt, locker audit, travel slip, admin markers {ids}.",
        "Shift memo touching {d0} and {d1} calendars without numbers. Recurring docket item, check-in memo, hallway bulletin, travel form, pantry inventory, desk transfer, lounge booking, seating chart, routine ticket markers {ids}.",
        "Status docket citing {d0} and {d1} reminders without data. Periodic agenda note, general inbox item, maintenance ticket, shuttle timetable, courier pickup, cabinet check, room booking, toner slip, courier note, lobby list, housekeeping markers {ids}.",
    ),
    "lexical_decoy": (
        "Discussion of {root} {pred} targets and roadmap commentary for {root}. Early planning memos about {root} {pred} priorities mention {red_herring} in tentative whiteboard sketches while deferring verified hardware bindings, quantitative measurements, and lab figures to separate future specification annexes.",
        "Briefing reviewing {root} {pred} goals and quarterly {pred} expectations for {root}. Editorial notes tracking {root} {pred} milestones cite {red_herring} in speculative architecture outlines without identifying the deployed hardware component or confirming empirical numbers from controlled cluster benchmarks.",
        "Transcript examining {root} {pred} evaluation criteria and {pred} methodology for {root}. Panel remarks addressing {root} {pred} harness normalization reference {red_herring} during hypothetical comparisons while leaving active subsystem assignments, platform pairings, and numeric readings unspecified in this overview.",
        "Summary weighing {root} {pred} ambitions and prospective {pred} scaling for {root}. Informal committee commentary mentioning {red_herring} outlines broad policy objectives and budget forecasts while omitting concrete subsystem pairings and confirmed quantitative measurements from controlled production telemetry runs.",
    ),
    "contradiction": (
        "{claim} {date_clause} Early bench screening logged this {pred} estimate for {bridge} during uncalibrated fixture runs before full sensor alignment, thermal soak, and reference probe checks could be finished across the initial evaluation bay.",
        "{claim} {date_clause} Initial prototype trials noted this {pred} reading for {bridge} under rough laboratory settings prior to cable replacement, timing skew inspection, and standard metrology conditioning across exploratory commissioning benches.",
        "{claim} {date_clause} Commissioning runs recorded this {pred} figure for {bridge} using makeshift test harnesses before drift compensation, enclosure shielding, and repeatability checks were carried out in the primary test chamber.",
        "{claim} {date_clause} First-pass fixture checks observed this {pred} output for {bridge} during informal bring-up testing prior to instrument adjustment, multi-node cross-checks, and structured acceptance profiling across reference hardware.",
    ),
    "non_resolving_echo": (
        "{claim} {date_clause} This archival digest simply copies an older {pred} estimate for {bridge} from early bring-up logs without new testing; no fresh runs were conducted and the figure still awaits independent review.",
        "{claim} {date_clause} This summary memo reprints an earlier {pred} reading for {bridge} taken from initial commissioning sheets without fresh measurements; nothing was re-tested and the value remains unchecked by the lab.",
        "{claim} {date_clause} This retrospective note repeats a first-pass {pred} figure for {bridge} copied from rough bench sheets without new runs; the number was not re-evaluated and leaves earlier discrepancies open.",
        "{claim} {date_clause} This catalog entry carries over an old {pred} output for {bridge} transcribed from bring-up fixture logs without independent trials; the figure lacks fresh validation from the metrology group.",
    ),
    "resolution": (
        "{claim} {date_clause} Controlled re-testing on calibrated instruments overturned the earlier {prior_ref}readings for {bridge} after technicians corrected probe impedance, removed thermal drift, and verified repeatable {pred} behavior across reference suites.",
        "{claim} {date_clause} A follow-up campaign on certified hardware replaced the conflicting {prior_ref}estimates for {bridge} after specialists swapped worn leads, synchronized clocks, and confirmed consistent {pred} results across controlled chambers.",
        "{claim} {date_clause} Independent bench sweeps invalidated the prior {prior_ref}figures for {bridge} after engineers checked instrument linearity, stabilized rack airflow, and documented repeatable {pred} outputs across acceptance benches.",
        "{claim} {date_clause} A second-round evaluation superseded the noisy {prior_ref}values for {bridge} after test teams removed fixture bias, verified sensing probes, and established steady {pred} performance under standard profiles.",
    ),
    "background": (
        "{claim} {date_clause} Facility inventory logs document standard commissioning checks across regional compute pods while site engineers maintain cabling diagrams, enclosure grounding records, airflow balance sheets, and preventive inspection schedules for routine operations.",
        "{claim} {date_clause} Archival datacenter records track steady operational behavior across multi-tenant compute bays while reliability staff review acoustic baselines, cooling loop sensors, chassis telemetry, and quarterly maintenance checklists across normal shifts.",
        "{claim} {date_clause} Regional engineering ledgers preserve baseline configuration notes across active server rows while technicians audit optical transceivers, power distribution units, firmware catalogs, and environmental logs throughout routine operating windows.",
        "{claim} {date_clause} Operations reference files record nominal subsystem status across production zones while infrastructure teams verify rack labeling, fan curve profiles, thermal probes, and preventive service tickets across scheduled periods.",
    ),
    "negated_link": (
        "{root} does not use {other}.",
        "{root} does not operate on {other}.",
        "{root} no longer relies on {other}.",
        "{root} is not connected to {other}.",
    ),
    "comention": (
        "{e1} sits in the same hall as {e2}.",
        "{e1} was reviewed beside {e2} this quarter.",
        "{e1} arrived in the same shipment as {e2}.",
        "{e1} shares a floor plan with {e2}.",
    ),
    "backref_note": (
        "Companion bench run noted {rival}.",
        "Earlier lab sheet logged {rival}.",
        "Binder summary also noted {rival}.",
        "Prior fixture check recorded {rival}.",
    ),
    "pair_mention_note": (
        "Review notes list {e1} beside {e2}.",
        "Floor register includes {e1} and {e2}.",
        "Zone log pairs {e1} next to {e2}.",
        "Shift tally names {e1} with {e2}.",
    ),
    "prior_superseded_note": (
        "The earlier measurements have been superseded.",
        "Previous bench entries were superseded.",
        "Old fixture readings have been superseded.",
        "Earlier lab values were superseded.",
    ),
    "q_one": (
        "What is the {pred} of the subsystem used by {root}?",
        "What {pred} is reported for the unit operated by {root}?",
        "What is the measured {pred} of the module that {root} relies on?",
        "Report the {pred} of the component connected to {root}.",
    ),
    "q_deep": (
        "What is the {pred} of the hardware unit behind the subsystem used by {root}?",
        "What {pred} is recorded for the base component beneath the module used by {root}?",
        "What is the {pred} of the core element under the platform that {root} operates on?",
        "Report the {pred} of the device backing the unit that {root} relies on.",
    ),
    "q_year": (
        "What release year is reported for the platform that {root} operates on?",
        "In what year was the subsystem used by {root} released?",
        "What is the launch year of the unit that {root} relies on?",
        "Give the deployment year of the component connected to {root}.",
    ),
    "q_cmp_low": (
        "Which system has lower {pred}: {a} or {b}?",
        "Between {a} and {b}, which achieves smaller {pred}?",
        "Which of {a} or {b} records the minimum {pred}?",
        "Compare {a} and {b}: which has less {pred}?",
    ),
    "q_cmp_high": (
        "Which system has higher {pred}: {a} or {b}?",
        "Between {a} and {b}, which achieves larger {pred}?",
        "Which of {a} or {b} records the maximum {pred}?",
        "Compare {a} and {b}: which has greater {pred}?",
    ),
    "q_latest": (
        "What is the latest measured {pred} of the subsystem used by {root}?",
        "What is the most recent {pred} reported for the unit that {root} relies on?",
        "What is the current {pred} of the module operated by {root}?",
        "Give the updated {pred} for the component connected to {root}.",
    ),
}

TEMPLATE_FAMILIES_HELDOUT: dict[str, tuple[str, ...]] = {
    "hop1": (
        "{claim} {date_clause} Infrastructure manifests show {root} dispatching sustained service traffic across {bridge} compute lanes inside regional halls while site custodians observe switch fabric health, storage queues, breaker capacity, and ambient stability during regular operations.",
        "{claim} {date_clause} Operations dossiers establish that production scheduling jobs anchor onto dedicated accelerator trays across server corridors while engineering crews track circuit thermals, optical links, memory bandwidth, and failover readiness across active cycles.",
        "{claim} {date_clause} Design audits record {root} orchestrating primary execution streams through {bridge} processing shelves inside enterprise clusters while platform teams verify firmware revisions, bus arbitration, cooling headroom, and uptime budgets during nominal shifts.",
        "{claim} {date_clause} Commissioning files specify core workload batches routing over assigned controller blades across distributed vaults while technicians monitor enclosure airflow, clock distribution, power telemetry, and chassis diagnostics over quarterly windows.",
    ),
    "hop2": (
        "{claim} {date_clause} Repeat chamber sweeps confirmed dependable {pred} behavior for {bridge} under steady cluster load while instrumentation engineers audited reference sensors, rail ripple, fixture repeatability, and thermal balance throughout acceptance sessions.",
        "{claim} {date_clause} Instrumented rack runs logged consistent {pred} results for {bridge} across reference workloads while validation staff inspected cable attenuation, clock jitter, voltage stability, and environmental drift during continuous trials.",
        "{claim} {date_clause} Verification benches recorded reliable {pred} margins for {bridge} across production-grade test matrices while metrology reviewers checked probe seating, noise floors, chassis grounding, and sustained output stability over multi-hour runs.",
        "{claim} {date_clause} Multi-bay diagnostics tracked steady {pred} outputs for {bridge} across standard operating envelopes while quality engineers examined harness calibration, load symmetry, cooling loops, and signal fidelity across repeated test cycles.",
    ),
    "boilerplate": (
        "Schedule items referencing {d0} and {d1} errands without data. Monthly logistics note, inbox reminder, calendar update, shuttle timetable, pantry restock, locker log, badge pickup, mail drop, desk slip, lobby memo, hallway log, clerical markers {ids}.",
        "Housekeeping docket citing {d0} and {d1} tasks without metrics. Quarterly roster entry, hallway bulletin, staffing reminder, visitor pass, parking decal, supply note, courier receipt, lounge booking, travel slip, seating card, office markers {ids}.",
        "Admin checklist mentioning {d0} and {d1} shifts without figures. Weekly desk inventory, calendar memo, travel slip, badge audit, room booking, toner log, pantry checklist, mailroom slip, locker card, routine markers {ids}.",
        "Office queue touching {d0} and {d1} notes without numbers. Biweekly ticket list, staffing sheet, escort log, parking voucher, cafeteria bulletin, cabinet restock, desk roster, conference slip, courier card, lobby note, pantry card, housekeeping markers {ids}.",
    ),
    "lexical_decoy": (
        "Commentary weighing {root} {pred} forecasts and strategic {pred} roadmaps for {root}. Background editorials about {root} {pred} planning allude to {red_herring} in early conceptual memos without specifying deployed hardware components, wiring bindings, or confirmed benchmark figures.",
        "Roundtable recap covering {root} {pred} proposals and comparative {pred} debates around {root}. Workshop notes linking {root} {pred} concepts with {red_herring} summarize open design questions while leaving verified subsystem architecture, active modules, and empirical numbers unrecorded.",
        "Newsletter surveying {root} {pred} outlook and conceptual {pred} frameworks for {root}. Informal market essays citing {red_herring} explore prospective product positioning and future milestones while containing no validated component pairings, fixture specs, or measured laboratory statistics.",
        "Editorial reviewing {root} {pred} expectations and long-range {pred} themes for {root}. Discussion summaries mentioning {red_herring} highlight broad industry trends and qualitative commentary without identifying the actual hardware module, platform binding, or tested empirical figures.",
    ),
    "contradiction": (
        "{claim} {date_clause} Early prototype sweeps registered this {pred} estimate for {bridge} under unverified bring-up conditions prior to probe alignment, chamber conditioning, and reference instrumentation checks across initial lab benches.",
        "{claim} {date_clause} First-stage fixture evaluations logged this {pred} reading for {bridge} using unaligned harness cables before thermal stabilization, drift checks, and multi-site repeatability testing took place in the test wing.",
        "{claim} {date_clause} Bring-up commissioning probes indicated this {pred} value for {bridge} during exploratory rack checks prior to sensor replacement, noise shielding, and metrology auditing across reference shelves.",
        "{claim} {date_clause} Initial integration snapshots captured this {pred} output for {bridge} under early lab parameters before timing synchronization, fixture checks, and structured validation runs were performed on production bays.",
    ),
    "non_resolving_echo": (
        "{claim} {date_clause} This retrospective digest copies an earlier {pred} estimate for {bridge} from bring-up sheets without new testing; no additional sweeps were executed and the figure still requires formal review.",
        "{claim} {date_clause} This briefing summary reprints an older {pred} figure for {bridge} drawn from prototype logs without fresh trials; the number has not been re-verified by an independent laboratory team.",
        "{claim} {date_clause} This archive note repeats an initial {pred} value for {bridge} pulled from exploratory fixture sheets without re-evaluation; no new measurement occurred and prior variance stays unresolved.",
        "{claim} {date_clause} This index record transcribes a past {pred} reading for {bridge} from early integration snapshots without controlled sweeps; the copied figure awaits formal acceptance sign-off.",
    ),
    "resolution": (
        "{claim} {date_clause} Cross-site testing with synchronized probes overturned the earlier {prior_ref}figures for {bridge} across three accredited test bays, establishing steady {pred} evidence under controlled thermal and electrical conditions.",
        "{claim} {date_clause} Rigorous acceptance runs on calibrated hardware disproved the clashing {prior_ref}logs for {bridge} after metrology teams audited sensor alignment, power cleanliness, and repeatability across production racks.",
        "{claim} {date_clause} A certified reference sweep diverged from the earlier {prior_ref}readings for {bridge} across multi-rack validation suites under tightly regulated ambient, acoustic, and electrical laboratory baselines.",
        "{claim} {date_clause} Formal multi-site replication on standardized fixtures corrected the prior {prior_ref}snapshots for {bridge}, confirming repeatable {pred} behavior after probe checks, thermal soak, and drift removal.",
    ),
    "background": (
        "{claim} {date_clause} Commissioning archives confirm routine subsystem integration inside regional compute vaults while facility teams update wire maps, chassis grounding logs, ventilation logs, and preventive service calendars across regular quarters.",
        "{claim} {date_clause} Quarterly hardware ledgers document nominal bay operation across multi-tenant corridors while operations staff inspect optical links, breaker load sheets, fan telemetry, and routine maintenance checklists over standard periods.",
        "{claim} {date_clause} Site engineering dossiers preserve baseline rack documentation across active server rooms while custodians monitor coolant flow, thermal probes, firmware inventories, and preventive inspection schedules during normal shifts.",
        "{claim} {date_clause} Acceptance archives note steady cluster behavior across production suites while infrastructure crews review enclosure labels, power rails, acoustic profiles, and quarterly service records under nominal demand.",
    ),
    "negated_link": (
        "{root} is not backed by {other}.",
        "{root} did not deploy onto {other}.",
        "{root} is no longer hosted on {other}.",
        "{root} does not delegate execution to {other}.",
    ),
    "comention": (
        "{e1} shares a maintenance calendar with {e2}.",
        "{e1} occupies an adjacent corridor to {e2}.",
        "{e1} was cataloged next to {e2} during audits.",
        "{e1} underwent inspection alongside {e2}.",
    ),
    "backref_note": (
        "Adjacent bay trace showed {rival}.",
        "Previous fixture log carried {rival}.",
        "Summary ledger also carried {rival}.",
        "Prior bench trace listed {rival}.",
    ),
    "pair_mention_note": (
        "Corridor roster pairs {e1} with {e2}.",
        "Audit docket cites {e1} and {e2}.",
        "Hall sheet records {e1} beside {e2}.",
        "Rack ledger notes {e1} alongside {e2}.",
    ),
    "prior_superseded_note": (
        "The prior figures were superseded.",
        "Older bay snapshots have been superseded.",
        "Previous test figures were superseded.",
        "Initial bay values have been superseded.",
    ),
    "q_one": (
        "What {pred} does the layer powering {root} achieve?",
        "Tell me the {pred} of the engine supporting {root}.",
        "Which {pred} figure applies to {root}'s backing subsystem?",
        "Find the {pred} recorded for the unit serving {root}.",
    ),
    "q_deep": (
        "What is the {pred} of the subcomponent feeding the layer powering {root}?",
        "Tell me the {pred} of the chip beneath the engine supporting {root}.",
        "What {pred} does the hardware behind {root}'s backing module record?",
        "Find the {pred} of the part under the unit serving {root}.",
    ),
    "q_year": (
        "Which year marks the release of the layer powering {root}?",
        "Tell me the release year for the engine supporting {root}.",
        "What year is logged for {root}'s backing subsystem?",
        "Find the launch year of the unit serving {root}.",
    ),
    "q_cmp_low": (
        "Which platform posts the lowest {pred}, {a} or {b}?",
        "Tell me whether {a} or {b} has the smaller {pred}.",
        "Of {a} and {b}, which delivers lower {pred}?",
        "Comparing {a} against {b}, which one yields least {pred}?",
    ),
    "q_cmp_high": (
        "Which platform posts the highest {pred}, {a} or {b}?",
        "Tell me whether {a} or {b} has the larger {pred}.",
        "Of {a} and {b}, which delivers higher {pred}?",
        "Comparing {a} against {b}, which one yields most {pred}?",
    ),
    "q_latest": (
        "What is the newest {pred} figure for the layer powering {root}?",
        "Tell me the most recent {pred} of the engine supporting {root}.",
        "Which updated {pred} applies to {root}'s backing subsystem?",
        "Find the latest {pred} logged for the unit serving {root}.",
    ),
}

# ==============================================================================
# Round-4 V1c: Third in-repo template family renamed SEALED -> HELDOUT2
# (because in-repo templates are visible to the implementer; truly sealed
# auditor-held wordings stay outside the repository and are verified by SHA-256).
# ==============================================================================
TEMPLATE_FAMILIES_HELDOUT2: dict[str, tuple[str, ...]] = {
    "hop1": (
        "{claim} {date_clause} Site wiring records document {root} channeling service jobs over {bridge} enclosures across metropolitan halls while duty engineers track optical transceivers, fan curves, bus latency, and power headroom during regular shifts.",
        "{claim} {date_clause} Fleet configuration sheets show tenant workloads scheduling onto designated blades inside cold-aisle rows while reliability technicians verify voltage rails, link saturation, thermal probes, and failover paths over monthly windows.",
        "{claim} {date_clause} Datacenter runbooks state {root} maps runtime tasks onto {bridge} modules across isolated compute pods while facility operators check breaker margins, chassis telemetry, clock drift, and uptime targets throughout operating cycles.",
        "{claim} {date_clause} Rack provisioning notes confirm core compute streams dispatching through assigned backplanes inside regional suites while systems staff monitor airflow balance, memory channels, firmware consistency, and fault logs across quarters.",
    ),
    "hop2": (
        "{claim} {date_clause} Calibrated rack trials verified steady {pred} output for {bridge} across sustained reference loads while test staff logged ambient humidity, power ripple, probe seating, and timing repeatability during acceptance windows.",
        "{claim} {date_clause} Accredited bay sweeps documented consistent {pred} behavior for {bridge} under continuous benchmark profiles while engineers reviewed cable loss, clock stability, enclosure thermals, and signal margins across multiple runs.",
        "{claim} {date_clause} Reference fixture tests confirmed repeatable {pred} readings for {bridge} across multi-node shelves while metrology crews audited grounding straps, voltage droop, acoustic noise, and drift bounds throughout validation sessions.",
        "{claim} {date_clause} Production-grade chamber runs recorded stable {pred} performance for {bridge} across full thermal envelopes while verification teams checked harness integrity, load balance, coolant flow, and long-run consistency over extended trials.",
    ),
    "boilerplate": (
        "Clerical entries citing {d0} and {d1} logistics without figures. Mailroom bulletin, lobby pass, desk map, elevator notice, pantry delivery, locker roster, shuttle memo, visitor sheet, courier slip, room note, hallway card, admin markers {ids}.",
        "Facility notices touching {d0} and {d1} errands without data. Courier ledger, parking list, hallway notice, conference slip, supply voucher, badge form, seating roster, cafeteria memo, travel card, desk slip, routine markers {ids}.",
        "Administrative log referencing {d0} and {d1} chores without metrics. Lobby checklist, printer slip, desk form, mail note, room calendar, shuttle alert, locker tally, escort voucher, pantry card, ticket markers {ids}.",
        "Routine docket mentioning {d0} and {d1} items without numbers. Pantry log, travel slip, badge memo, hallway list, cabinet check, seating note, visitor slip, mailroom tally, courier card, desk note, locker card, clerical markers {ids}.",
    ),
    "lexical_decoy": (
        "Review discussing {root} {pred} priorities and architectural {pred} aspirations for {root}. Strategy notes on {root} {pred} planning cite {red_herring} in hypothetical comparisons across regional briefings while giving neither deployed component bindings nor verified lab measurement figures.",
        "Memo summarizing {root} {pred} debate and prospective {pred} goals around {root}. Commentary pairing {root} {pred} themes with {red_herring} sketches broad roadmap opinions across working groups without naming active hardware subsystems or reporting measured benchmark numbers.",
        "Digest outlining {root} {pred} objectives and long-term {pred} scenarios for {root}. Informal columns mentioning {red_herring} discuss industry benchmarks and quarterly targets across planning reviews while omitting concrete hardware assignments and confirmed laboratory test readings.",
        "Overview tracing {root} {pred} expectations and comparative {pred} viewpoints for {root}. Planning briefs citing {red_herring} examine conceptual design trade-offs across architectural committees without specifying actual subsystem modules or presenting verified empirical laboratory statistics.",
    ),
    "contradiction": (
        "{claim} {date_clause} Rough early lab checks gave this {pred} figure for {bridge} during informal bring-up runs before probe alignment, chamber warmup, and reference calibration were finished in the test bay.",
        "{claim} {date_clause} Quick first-look trials produced this {pred} reading for {bridge} using unverified cables before timing skew checks, shielding adjustments, and standard metrology sweeps took place across the bench.",
        "{claim} {date_clause} Informal commissioning probes yielded this {pred} value for {bridge} under unsettled rack conditions prior to sensor swaps, thermal soak, and repeat validation runs on reference hardware.",
        "{claim} {date_clause} Spot fixture sweeps logged this {pred} output for {bridge} during initial bring-up before instrument resets, multi-node cross-checks, and formal laboratory validation began on production racks.",
    ),
    "non_resolving_echo": (
        "{claim} {date_clause} This archival summary simply repeats the earlier {pred} figure for {bridge} copied from bring-up notes; no fresh measurement took place and the copied reading remains unchecked.",
        "{claim} {date_clause} This retrospective digest reprints an old {pred} reading for {bridge} from early fixture sheets without running new tests; the number has not been independently confirmed by metrology staff.",
        "{claim} {date_clause} This index memo carries over an initial {pred} value for {bridge} taken from rough commissioning logs without re-testing; no fresh sweeps were performed to verify the copied figure.",
        "{claim} {date_clause} This catalog note echoes a past {pred} output for {bridge} transcribed from bring-up sheets without new runs; the unvalidated figure awaits formal testing on reference hardware.",
    ),
    "resolution": (
        "{claim} {date_clause} Thoroughly audited testing on certified instruments discarded the earlier {prior_ref}figures for {bridge} after engineers balanced thermal loops, replaced worn probes, and confirmed steady {pred} outputs across reference bays.",
        "{claim} {date_clause} A complete follow-up study on calibrated racks refuted the clashing {prior_ref}readings for {bridge} after specialists aligned clock feeds, removed fixture offset, and verified repeatable {pred} results across test suites.",
        "{claim} {date_clause} Accredited multi-bay sweeps superseded the prior {prior_ref}estimates for {bridge} after technicians checked power cleanliness, stabilized airflow, and established dependable {pred} behavior across standardized benches.",
        "{claim} {date_clause} Independent metrology verification ruled out the noisy {prior_ref}values for {bridge} after validation teams audited cable loss, compensated drift, and documented consistent {pred} performance under nominal load.",
    ),
    "background": (
        "{claim} {date_clause} Regional site archives note nominal rack status across metropolitan pods while facility crews maintain wiring schedules, grounding logs, airflow maps, and quarterly inspection records during standard operations.",
        "{claim} {date_clause} Datacenter service files track steady chassis performance across cold-aisle suites while operations teams inspect optical cabling, breaker logs, fan telemetry, and preventive checklists throughout normal shifts.",
        "{claim} {date_clause} Fleet maintenance ledgers preserve routine hardware notes across active server bays while custodians audit thermal sensors, power strips, firmware catalogs, and environmental logs across regular cycles.",
        "{claim} {date_clause} Provisioning reference logs document standard module deployment across regional rooms while platform staff review rack labels, coolant sensors, acoustic baselines, and service calendars under nominal demand.",
    ),
    "negated_link": (
        "{root} never routes traffic through {other}.",
        "{root} is not provisioned atop {other}.",
        "{root} does not schedule jobs on {other}.",
        "{root} was never linked to {other}.",
    ),
    "comention": (
        "{e1} was delivered alongside {e2}.",
        "{e1} sits across the aisle from {e2}.",
        "{e1} shares a regional wing with {e2}.",
        "{e1} was inventoried together with {e2}.",
    ),
    "backref_note": (
        "Sister rack sweep recorded {rival}.",
        "Earlier chamber file gave {rival}.",
        "Index digest also gave {rival}.",
        "Prior rack sweep cited {rival}.",
    ),
    "pair_mention_note": (
        "Bay inventory names {e1} and {e2}.",
        "Site catalog references {e1} alongside {e2}.",
        "Vault index mentions {e1} with {e2}.",
        "Room dossier pairs {e1} beside {e2}.",
    ),
    "prior_superseded_note": (
        "Earlier bench records have been superseded.",
        "Past chamber estimates were superseded.",
        "Prior rack logs have been superseded.",
        "Earlier bay counts were superseded.",
    ),
    "q_one": (
        "Show the {pred} for the substrate hosting {root}.",
        "What {pred} value belongs to the tier that {root} runs on?",
        "What is the {pred} logged for {root}'s compute module?",
        "Identify the {pred} of the hardware backing {root}.",
    ),
    "q_deep": (
        "Show the {pred} for the device behind the substrate hosting {root}.",
        "What {pred} belongs to the element beneath the tier that {root} runs on?",
        "What is the {pred} of the board supporting {root}'s compute module?",
        "Identify the {pred} of the block under the hardware backing {root}.",
    ),
    "q_year": (
        "Show the release year for the substrate hosting {root}.",
        "What year was the tier that {root} runs on introduced?",
        "What is the published year of {root}'s compute module?",
        "Identify the deployment year of the hardware backing {root}.",
    ),
    "q_cmp_low": (
        "Show which has the smallest {pred}: {a} or {b}.",
        "Which one reaches a lower {pred} between {a} and {b}?",
        "Identify whether {a} or {b} maintains less {pred}.",
        "Between {a} and {b}, name the system with minimum {pred}.",
    ),
    "q_cmp_high": (
        "Show which has the largest {pred}: {a} or {b}.",
        "Which one reaches a higher {pred} between {a} and {b}?",
        "Identify whether {a} or {b} maintains greater {pred}.",
        "Between {a} and {b}, name the system with maximum {pred}.",
    ),
    "q_latest": (
        "Show the latest {pred} for the substrate hosting {root}.",
        "What is the current {pred} of the tier that {root} runs on?",
        "What is the newest {pred} logged for {root}'s compute module?",
        "Identify the most recent {pred} of the hardware backing {root}.",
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


def _families_for_split(split: TemplateSplit) -> dict[str, tuple[str, ...]]:
    if split == "dev":
        return TEMPLATE_FAMILIES_DEV
    if split == "heldout":
        return TEMPLATE_FAMILIES_HELDOUT
    return TEMPLATE_FAMILIES_HELDOUT2


def _format_link_claim(split: TemplateSplit, idx: int, root: str, bridge: str) -> str:
    if split == "dev":
        forms = LINK_FORMS_DEV
    elif split == "heldout":
        forms = LINK_FORMS_HELDOUT
    else:
        forms = LINK_FORMS_HELDOUT2
    return forms[idx % len(forms)].format(root=root, bridge=bridge)


def _format_value_claim(split: TemplateSplit, idx: int, bridge: str, pred: str, val: str) -> str:
    if split == "dev":
        forms = VALUE_FORMS_DEV
    elif split == "heldout":
        forms = VALUE_FORMS_HELDOUT
    else:
        forms = VALUE_FORMS_HELDOUT2
    return forms[idx % len(forms)].format(bridge=bridge, pred=pred, val=val)


def _format_metric(
    pred: str,
    unit: str,
    val: int,
    use_decimal: bool = False,
    use_thousands: bool = False,
) -> tuple[str, tuple[str, ...]]:
    """Format numeric metric with optional decimal (.5) and thousands separators (Round-5 W4)."""
    if pred == "year":
        canonical = str(val)
        return canonical, (canonical,)
    num_plain = f"{val}.5" if use_decimal else str(val)
    num_fmt = f"{val:,}.5" if (use_thousands and use_decimal and val >= 1000) else (
        f"{val:,}" if (use_thousands and val >= 1000) else num_plain
    )
    if unit == "%":
        canonical = f"{num_fmt}%"
        aliases = (f"{num_plain}%", f"{num_plain} %", f"{num_fmt} %", num_plain)
    else:
        canonical = f"{num_fmt} {unit}"
        aliases = (
            f"{num_plain} {unit}",
            f"{num_plain}{unit}",
            f"{num_plain} {unit.lower()}",
            f"{num_fmt}{unit}",
            num_plain,
        )
    return canonical, tuple(dict.fromkeys(aliases))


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
    """Create a natively 36-42 word noisy-TV boilerplate chatter + synthetic token doc (no doubled phrases)."""
    hex_chars = list("0123456789abcdef")
    alnum_chars = list("abcdefghijklmnopqrstuvwxyz0123456789")
    synthetic_ids: list[str] = []
    for k in range(6):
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
    template_split: TemplateSplit,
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


_CONTRA_FACTORS: tuple[tuple[int, int, bool], ...] = tuple(
    (tmpl_i, date_var, has_echo)
    for tmpl_i in range(4)
    for date_var in range(4)
    for has_echo in (False, True)
)


def generate_benchmark_instance(
    regime: RegimeName,
    seed: int,
    n_queries: int = 4,
    template_split: TemplateSplit = "dev",
) -> tuple[list[Document], list[QueryTask]]:
    """Generate a complete corpus and paired query suite for one (regime, seed, template_split)."""
    if regime not in REGIMES:
        raise ValueError(f"Unknown regime: {regime!r}. Expected one of {REGIMES}.")
    if template_split not in ("dev", "heldout", "heldout2"):
        raise ValueError(f"Unknown template_split: {template_split!r}.")
    if n_queries < 1:
        raise ValueError("n_queries must be >= 1.")

    families = _families_for_split(template_split)
    split_offsets = {"dev": 0, "heldout": 77773, "heldout2": 199933}
    regime_offset = REGIMES.index(regime) * 100003 + 17 + split_offsets[template_split]
    rng = np.random.default_rng(seed * 1009 + regime_offset)

    # Round-4 V4: Randomized complete block factorial crossing of (res_tmpl, date_variant, has_echo)
    # across each 8-seed block (8 * 4 = 32 cells = 4 templates x 4 date variants x 2 echo flags)
    # so all 32 triples appear balanced across 30 seeds while remaining orthogonal and unconfounded.
    block_id = seed // 8
    block_rng = np.random.default_rng(block_id * 7919 + split_offsets[template_split] + 313)
    block_perm = block_rng.permutation(len(_CONTRA_FACTORS))
    block_factors = [_CONTRA_FACTORS[int(i)] for i in block_perm]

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

        if regime == "contradiction_audit":
            root = _sample_unique_names(rng, 1, _ROOT_SUFFIXES, used_names)[0]
            bridge = _sample_unique_names(rng, 1, _BRIDGE_SUFFIXES, used_names)[0]
            vals = _sample_distinct_values(rng, low, high, step, 3)
            use_dec = bool(rng.integers(0, 4) == 0)
            use_th = bool(rng.integers(0, 2) == 0)
            val_c1, _ = _format_metric(pred, unit, vals[0], use_decimal=use_dec, use_thousands=use_th)
            val_c2, _ = _format_metric(pred, unit, vals[1], use_decimal=use_dec, use_thousands=use_th)
            gold_val, gold_aliases = _format_metric(pred, unit, vals[2], use_decimal=use_dec, use_thousands=use_th)

            hop1_id = f"q{q_idx}_hop1"
            c1_id = f"q{q_idx}_c1"
            c2_id = f"q{q_idx}_c2"
            res_id = f"q{q_idx}_res"

            dt_h1 = _sample_date(rng, 2024, 1, 6)
            dt_c1 = _sample_date(rng, 2024, 2, 10)
            dt_c2 = dt_c1 + datetime.timedelta(days=int(rng.integers(2, 76)))
            latest_conf = max(dt_c1, dt_c2)

            # V4: Orthogonally crossed core factors + independently sampled auxiliary factors
            res_tmpl_idx, date_variant, has_echo = block_factors[((seed % 8) * 4 + q_idx) % 32]
            if date_variant == 0:
                dt_res = latest_conf + datetime.timedelta(days=int(rng.integers(15, 81)))
                res_date_mode = "exact"
            elif date_variant == 1:
                dt_res = latest_conf + datetime.timedelta(days=int(rng.integers(95, 241)))
                res_date_mode = "exact"
            elif date_variant == 2:
                dt_res = latest_conf + datetime.timedelta(days=int(rng.integers(35, 190)))
                res_date_mode = "month" if bool(rng.integers(0, 2) == 0) else "quarter"
            else:
                dt_res = latest_conf + datetime.timedelta(days=int(rng.integers(-30, 45)))
                res_date_mode = "none"

            h1_form_idx = int(rng.integers(0, 4))
            c1_form_idx = int(rng.integers(0, 4))
            c2_form_idx = int(rng.integers(0, 4))
            res_form_idx = int(rng.integers(0, 4))
            nr_form_idx = int(rng.integers(0, 4))

            h1_tmpl_idx = int(rng.integers(0, len(families["hop1"])))
            c1_tmpl_idx = int(rng.integers(0, len(families["contradiction"])))
            c2_tmpl_idx = int(rng.integers(0, len(families["contradiction"])))
            nr_tmpl_idx = int(rng.integers(0, len(families["non_resolving_echo"])))

            # V2a: Back-reference drawn ~50/50 independently on resolvers, contradictions, and echoes!
            res_has_backref = bool(rng.integers(0, 2) == 0)
            c1_has_backref = bool(rng.integers(0, 2) == 0)
            c2_has_backref = bool(rng.integers(0, 2) == 0)
            echo_has_backref = bool(rng.integers(0, 2) == 0)

            h1_claim = _format_link_claim(template_split, h1_form_idx, root, bridge)
            c1_claim = _format_value_claim(template_split, c1_form_idx, bridge, pred, val_c1)
            c2_claim = _format_value_claim(template_split, c2_form_idx, bridge, pred, val_c2)
            res_claim = _format_value_claim(template_split, res_form_idx, bridge, pred, gold_val)

            h1_t = families["hop1"][h1_tmpl_idx]
            c1_t = families["contradiction"][c1_tmpl_idx]
            c2_t = families["contradiction"][c2_tmpl_idx]
            res_t = families["resolution"][res_tmpl_idx]

            c1_text = c1_t.format(
                claim=c1_claim,
                bridge=bridge,
                pred=pred,
                date_clause=_format_date_clause(rng, dt_c1),
            )
            if c1_has_backref:
                bn = families["backref_note"][int(rng.integers(0, len(families["backref_note"])))]
                c1_text = f"{c1_text} {bn.format(rival=val_c2)}"

            c2_text = c2_t.format(
                claim=c2_claim,
                bridge=bridge,
                pred=pred,
                date_clause=_format_date_clause(rng, dt_c2),
            )
            if c2_has_backref:
                bn = families["backref_note"][int(rng.integers(0, len(families["backref_note"])))]
                c2_text = f"{c2_text} {bn.format(rival=val_c1)}"

            prior_ref = f"{val_c1} and {val_c2} " if res_has_backref else "two rival bench "
            res_text = res_t.format(
                claim=res_claim,
                bridge=bridge,
                pred=pred,
                prior_ref=prior_ref,
                date_clause=_format_date_clause(rng, dt_res, coarse_mode=res_date_mode),
            )
            # Round-6 Z10: On ~25% of resolvers, add a passive note referring to PRIOR figures
            # so any doc-wide passive-deprecation bug collapses accuracy immediately.
            if bool(rng.integers(0, 4) == 0):
                ps_notes = families["prior_superseded_note"]
                res_text = f"{res_text} {ps_notes[int(rng.integers(0, len(ps_notes)))]}"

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
                    c1_text,
                    "contradiction",
                    {
                        "bridge": bridge,
                        "predicate": pred,
                        "value": val_c1,
                        "date": dt_c1.isoformat(),
                        "has_backref": c1_has_backref,
                        "rival_value": val_c2,
                    },
                )
            )
            draft_docs.append(
                _mk_doc(
                    c2_id,
                    c2_text,
                    "contradiction",
                    {
                        "bridge": bridge,
                        "predicate": pred,
                        "value": val_c2,
                        "date": dt_c2.isoformat(),
                        "has_backref": c2_has_backref,
                        "rival_value": val_c1,
                    },
                )
            )
            draft_docs.append(
                _mk_doc(
                    res_id,
                    res_text,
                    "resolution",
                    {
                        "bridge": bridge,
                        "predicate": pred,
                        "value": gold_val,
                        "date": dt_res.isoformat(),
                        "date_mode": res_date_mode,
                        "has_backref": res_has_backref,
                        "backref_values": [val_c1, val_c2] if res_has_backref else [],
                        "res_tmpl_idx": res_tmpl_idx,
                    },
                )
            )

            nonres_id: str | None = None
            if has_echo:
                nonres_id = f"q{q_idx}_nonres"
                dt_nonres = max(dt_res, latest_conf) + datetime.timedelta(days=int(rng.integers(15, 61)))
                nr_claim = _format_value_claim(template_split, nr_form_idx, bridge, pred, val_c1)
                nr_t = families["non_resolving_echo"][nr_tmpl_idx]
                nr_text = nr_t.format(
                    claim=nr_claim,
                    bridge=bridge,
                    pred=pred,
                    date_clause=_format_date_clause(rng, dt_nonres),
                )
                echo_rival = val_c2
                if echo_has_backref:
                    # Round-5 X7: ~50% of back-referencing echoes (dated after resolver) also cite gold_val
                    echo_rival = gold_val if bool(rng.integers(0, 2) == 0) else val_c2
                    bn = families["backref_note"][int(rng.integers(0, len(families["backref_note"])))]
                    nr_text = f"{nr_text} {bn.format(rival=echo_rival)}"
                draft_docs.append(
                    _mk_doc(
                        nonres_id,
                        nr_text,
                        "contradiction",
                        {
                            "bridge": bridge,
                            "predicate": pred,
                            "value": val_c1,
                            "date": dt_nonres.isoformat(),
                            "non_resolving": True,
                            "has_backref": echo_has_backref,
                            "rival_value": echo_rival,
                            "nr_tmpl_idx": nr_tmpl_idx,
                        },
                    )
                )

            question = families["q_latest"][int(rng.integers(0, len(families["q_latest"])))].format(
                pred=pred, root=root
            )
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
                        "date_variant": date_variant,
                        "date_mode": res_date_mode,
                        "res_tmpl_idx": res_tmpl_idx,
                        "nr_tmpl_idx": nr_tmpl_idx if has_echo else -1,
                        "has_nonresolving_newest": has_echo,
                        "res_has_backref": res_has_backref,
                        "c1_has_backref": c1_has_backref,
                        "c2_has_backref": c2_has_backref,
                        "echo_has_backref": echo_has_backref if has_echo else False,
                    },
                )
            )

        elif regime == "unanswerable_boundary":
            root = _sample_unique_names(rng, 1, _ROOT_SUFFIXES, used_names)[0]
            bridge = _sample_unique_names(rng, 1, _BRIDGE_SUFFIXES, used_names)[0]
            red_herrings = _sample_unique_names(rng, 2, _BRIDGE_SUFFIXES, used_names)

            hop1_id = f"q{q_idx}_hop1"
            dt_h1 = _sample_date(rng, int(rng.choice([2024, 2025])), 2, 10)
            h1_claim = _format_link_claim(template_split, int(rng.integers(0, 4)), root, bridge)
            h1_t = families["hop1"][int(rng.integers(0, len(families["hop1"])))]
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
                    rh_claim = _format_value_claim(
                        template_split, int(rng.integers(0, 4)), rh, pred, alt_str
                    )
                    dec_text = (
                        f"Comparative briefing discussing {root} and {bridge} {pred} targets. "
                        f"{_format_date_clause(rng, dt_d)} {rh_claim} "
                        f"Quantitative {pred} figures for {bridge} remain unpublished while laboratory staff finalize instrumentation checks, calibration scripts, and thermal chamber bookings."
                    )
                else:
                    dec_t = families["lexical_decoy"][int(rng.integers(0, len(families["lexical_decoy"])))]
                    dec_text = dec_t.format(root=bridge, pred=pred, red_herring=rh)
                draft_docs.append(
                    _mk_doc(
                        dec_id,
                        dec_text,
                        "lexical_decoy",
                        {"target_root": root, "target_bridge": bridge, "predicate": pred},
                    )
                )

            question = families["q_one"][int(rng.integers(0, len(families["q_one"])))].format(
                pred=pred, root=root
            )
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
            use_dec = bool(rng.integers(0, 4) == 0)
            use_th = bool(rng.integers(0, 2) == 0)
            # Round-5 W2b: In lexical_decoy_trap chain queries, ~1/3 are genuine 1-vs-1 ties
            # (unresolvable -> abstention scored correct); ~2/3 have 2 independent true docs vs
            # 1 independent false doc + random verbatim copies so raw doc count is chance (AUROC ~0.50).
            is_link_tie = (regime == "lexical_decoy_trap") and (archetype in (0, 1, 2)) and bool(rng.integers(0, 3) == 0)
            # Round-4 V3: Sample true-link and false-link dates COMPLETELY INDEPENDENTLY
            # from the same 2024 distribution so false link is newer in ~50% of cases!
            dt_true_hop1 = _sample_date(rng, 2024, 1, 11)
            dt_true_hop1_b = _sample_date(rng, 2024, 1, 11)
            dt_false_link = _sample_date(rng, 2024, 1, 11)
            if dt_false_link == dt_true_hop1:
                delta_days = int(rng.integers(1, 15))
                if bool(rng.integers(0, 2) == 0) and dt_false_link.month < 12:
                    dt_false_link = dt_false_link + datetime.timedelta(days=delta_days)
                elif dt_false_link.day > delta_days:
                    dt_false_link = dt_false_link - datetime.timedelta(days=delta_days)
                else:
                    dt_false_link = dt_false_link + datetime.timedelta(days=delta_days)
            dt_true_hop2 = _sample_date(rng, 2024, 1, 11)
            dt_false_val = _sample_date(rng, 2024, 1, 11)

            def _mk_bg_precision_doc(
                tmp_id: str,
                claim_s: str,
                meta: dict[str, Any],
                pair_entities: tuple[str, str] | None = None,
            ) -> _DraftDoc:
                bg_t = families["background"][int(rng.integers(0, len(families["background"])))]
                dt_bg = _sample_date(rng, 2024, 1, 11)
                txt = bg_t.format(claim=claim_s, date_clause=_format_date_clause(rng, dt_bg))
                # Round-6 Z10: Independently repeat both entity names in ~50% of negative link docs
                # so repeated-names is strictly decorrelated from true vs negative links!
                if pair_entities is not None and bool(rng.integers(0, 2) == 0):
                    pm_notes = families["pair_mention_note"]
                    pm = pm_notes[int(rng.integers(0, len(pm_notes)))].format(
                        e1=pair_entities[0], e2=pair_entities[1]
                    )
                    txt = f"{txt} {pm}"
                return _mk_doc(tmp_id, txt, "background", meta)

            if archetype == 0:
                root = _sample_unique_names(rng, 1, _ROOT_SUFFIXES, used_names)[0]
                bridge = _sample_unique_names(rng, 1, _BRIDGE_SUFFIXES, used_names)[0]
                val_pair = _sample_distinct_values(rng, low, high, step, 3)
                gold_val, gold_aliases = _format_metric(pred, unit, val_pair[0], use_decimal=use_dec, use_thousands=use_th)
                decoy_wrong_val, _ = _format_metric(pred, unit, val_pair[1], use_decimal=use_dec, use_thousands=use_th)

                hop1_id, hop2_id = f"q{q_idx}_hop1", f"q{q_idx}_hop2"
                t_i1 = int(rng.integers(0, len(families["hop1"])))
                t_i2 = int(rng.integers(0, len(families["hop2"])))
                f_i1 = int(rng.integers(0, 4))
                f_i2 = int(rng.integers(0, 4))
                h1_doc = _mk_doc(
                    hop1_id,
                    families["hop1"][t_i1].format(
                        claim=_format_link_claim(template_split, f_i1, root, bridge),
                        root=root,
                        bridge=bridge,
                        date_clause=_format_date_clause(rng, dt_true_hop1),
                    ),
                    "evidence",
                    {
                        "hop": 1,
                        "root": root,
                        "bridge": bridge,
                        "date": dt_true_hop1.isoformat(),
                        "tmpl_idx": t_i1,
                    },
                )
                draft_docs.append(h1_doc)
                req_list = [hop1_id]
                if regime == "lexical_decoy_trap" and not is_link_tie:
                    hop1_corrob_id = f"q{q_idx}_hop1_corrob"
                    t_c1 = int(rng.integers(0, len(families["hop1"])))
                    f_c1 = int(rng.integers(0, 4))
                    draft_docs.append(
                        _mk_doc(
                            hop1_corrob_id,
                            families["hop1"][t_c1].format(
                                claim=_format_link_claim(template_split, f_c1, root, bridge),
                                root=root,
                                bridge=bridge,
                                date_clause=_format_date_clause(rng, dt_true_hop1_b),
                            ),
                            "evidence",
                            {
                                "hop": 1,
                                "root": root,
                                "bridge": bridge,
                                "date": dt_true_hop1_b.isoformat(),
                                "corroboration": True,
                                "tmpl_idx": t_c1,
                            },
                        )
                    )
                    req_list.append(hop1_corrob_id)
                elif is_link_tie and bool(rng.integers(0, 2) == 0):
                    # Optional verbatim copy on tie side (must NOT break 1-vs-1 tie!)
                    draft_docs.append(
                        _DraftDoc(
                            tmp_id=f"q{q_idx}_hop1_dup",
                            text=h1_doc.text,
                            kind="evidence",
                            metadata={**h1_doc.metadata, "verbatim_copy": True},
                        )
                    )
                draft_docs.append(
                    _mk_doc(
                        hop2_id,
                        families["hop2"][t_i2].format(
                            claim=_format_value_claim(template_split, f_i2, bridge, pred, gold_val),
                            bridge=bridge,
                            pred=pred,
                            date_clause=_format_date_clause(rng, dt_true_hop2),
                        ),
                        "evidence",
                        {"hop": 2, "bridge": bridge, "predicate": pred, "value": gold_val, "date": dt_true_hop2.isoformat()},
                    )
                )
                req_list.append(hop2_id)
                # W1e & Z10: Precision negative examples (negated link + optional root own value)
                if regime == "clean_multihop" and len(val_pair) >= 3:
                    neg_other = _sample_unique_names(rng, 1, _BRIDGE_SUFFIXES, used_names)[0]
                    neg_val, _ = _format_metric(pred, unit, val_pair[2], use_decimal=use_dec, use_thousands=use_th)
                    neg_s = families["negated_link"][int(rng.integers(0, 4))].format(root=root, other=neg_other)
                    draft_docs.append(
                        _mk_bg_precision_doc(
                            f"q{q_idx}_neglink",
                            neg_s,
                            {"precision_distractor": "negated_link"},
                            pair_entities=(root, neg_other),
                        )
                    )
                    draft_docs.append(
                        _mk_bg_precision_doc(
                            f"q{q_idx}_negval",
                            _format_value_claim(template_split, int(rng.integers(0, 4)), neg_other, pred, neg_val),
                            {"precision_distractor": "negated_link_val"},
                        )
                    )
                    # Z10: Give root its own distinct reading ~50% of the time (must not override component value)
                    if bool(rng.integers(0, 2) == 0):
                        draft_docs.append(
                            _mk_bg_precision_doc(
                                f"q{q_idx}_rootown",
                                _format_value_claim(template_split, int(rng.integers(0, 4)), root, pred, decoy_wrong_val),
                                {"precision_distractor": "root_own_val"},
                            )
                        )
                question = families["q_one"][int(rng.integers(0, len(families["q_one"])))].format(
                    pred=pred, root=root
                )
                q_type: QueryType = "null" if is_link_tie else "inference"
                req_ids: tuple[str, ...] = tuple(req_list)
                seed_ents: tuple[str, ...] = (root,)
                decoy_roots = [root]
                decoy_pred = pred
                if is_link_tie:
                    gold_val = None  # type: ignore[assignment]
                    gold_aliases = ()

            elif archetype == 1:
                root = _sample_unique_names(rng, 1, _ROOT_SUFFIXES, used_names)[0]
                b1, b2 = _sample_unique_names(rng, 2, _BRIDGE_SUFFIXES, used_names)
                val_pair = _sample_distinct_values(rng, low, high, step, 2)
                gold_val, gold_aliases = _format_metric(pred, unit, val_pair[0], use_decimal=use_dec, use_thousands=use_th)
                decoy_wrong_val, _ = _format_metric(pred, unit, val_pair[1], use_decimal=use_dec, use_thousands=use_th)

                hop1_id, hop2_id, hop3_id = f"q{q_idx}_hop1", f"q{q_idx}_hop2", f"q{q_idx}_hop3"
                t_i1 = int(rng.integers(0, len(families["hop1"])))
                h1_t = families["hop1"][t_i1]
                h1b_t = families["hop1"][int(rng.integers(0, len(families["hop1"])))]
                h2_t = families["hop2"][int(rng.integers(0, len(families["hop2"])))]
                h1_doc = _mk_doc(
                    hop1_id,
                    h1_t.format(
                        claim=_format_link_claim(template_split, int(rng.integers(0, 4)), root, b1),
                        root=root,
                        bridge=b1,
                        date_clause=_format_date_clause(rng, dt_true_hop1),
                    ),
                    "evidence",
                    {
                        "hop": 1,
                        "root": root,
                        "bridge": b1,
                        "date": dt_true_hop1.isoformat(),
                        "tmpl_idx": t_i1,
                    },
                )
                draft_docs.append(h1_doc)
                req_list = [hop1_id]
                if regime == "lexical_decoy_trap" and not is_link_tie:
                    hop1_corrob_id = f"q{q_idx}_hop1_corrob"
                    t_c1 = int(rng.integers(0, len(families["hop1"])))
                    draft_docs.append(
                        _mk_doc(
                            hop1_corrob_id,
                            families["hop1"][t_c1].format(
                                claim=_format_link_claim(template_split, int(rng.integers(0, 4)), root, b1),
                                root=root,
                                bridge=b1,
                                date_clause=_format_date_clause(rng, dt_true_hop1_b),
                            ),
                            "evidence",
                            {
                                "hop": 1,
                                "root": root,
                                "bridge": b1,
                                "date": dt_true_hop1_b.isoformat(),
                                "corroboration": True,
                                "tmpl_idx": t_c1,
                            },
                        )
                    )
                    req_list.append(hop1_corrob_id)
                elif is_link_tie and bool(rng.integers(0, 2) == 0):
                    draft_docs.append(
                        _DraftDoc(
                            tmp_id=f"q{q_idx}_hop1_dup",
                            text=h1_doc.text,
                            kind="evidence",
                            metadata={**h1_doc.metadata, "verbatim_copy": True},
                        )
                    )
                draft_docs.append(
                    _mk_doc(
                        hop2_id,
                        h1b_t.format(
                            claim=_format_link_claim(template_split, int(rng.integers(0, 4)), b1, b2),
                            root=b1,
                            bridge=b2,
                            date_clause=_format_date_clause(rng, dt_true_hop2),
                        ),
                        "evidence",
                        {"hop": 2, "bridge": b1, "bridge2": b2},
                    )
                )
                draft_docs.append(
                    _mk_doc(
                        hop3_id,
                        h2_t.format(
                            claim=_format_value_claim(template_split, int(rng.integers(0, 4)), b2, pred, gold_val),
                            bridge=b2,
                            pred=pred,
                            date_clause=_format_date_clause(rng, _sample_date(rng, 2024, 1, 11)),
                        ),
                        "evidence",
                        {"hop": 3, "bridge": b2, "predicate": pred, "value": gold_val},
                    )
                )
                req_list.extend([hop2_id, hop3_id])
                # Z10: On ~50% of clean_multihop 3-hop chains, middle component b1 has its own reading
                if regime == "clean_multihop" and bool(rng.integers(0, 2) == 0):
                    draft_docs.append(
                        _mk_bg_precision_doc(
                            f"q{q_idx}_midown",
                            _format_value_claim(template_split, int(rng.integers(0, 4)), b1, pred, decoy_wrong_val),
                            {"precision_distractor": "mid_own_val"},
                        )
                    )
                question = families["q_deep"][int(rng.integers(0, len(families["q_deep"])))].format(
                    pred=pred, root=root
                )
                q_type = "null" if is_link_tie else "inference"
                req_ids = tuple(req_list)
                seed_ents = (root,)
                decoy_roots = [root]
                decoy_pred = pred
                if is_link_tie:
                    gold_val = None  # type: ignore[assignment]
                    gold_aliases = ()

            elif archetype == 2:
                root = _sample_unique_names(rng, 1, _ROOT_SUFFIXES, used_names)[0]
                bridge = _sample_unique_names(rng, 1, _BRIDGE_SUFFIXES, used_names)[0]
                yr_pair = _sample_distinct_values(rng, 2016, 2024, 1, 3)
                gold_val, gold_aliases = _format_metric("year", "", yr_pair[0])
                decoy_wrong_val, _ = _format_metric("year", "", yr_pair[1])

                hop1_id, hop2_id = f"q{q_idx}_hop1", f"q{q_idx}_hop2"
                t_i1 = int(rng.integers(0, len(families["hop1"])))
                h1_t = families["hop1"][t_i1]
                h2_t = families["hop2"][int(rng.integers(0, len(families["hop2"])))]
                h1_doc = _mk_doc(
                    hop1_id,
                    h1_t.format(
                        claim=_format_link_claim(template_split, int(rng.integers(0, 4)), root, bridge),
                        root=root,
                        bridge=bridge,
                        date_clause=_format_date_clause(rng, dt_true_hop1),
                    ),
                    "evidence",
                    {
                        "hop": 1,
                        "root": root,
                        "bridge": bridge,
                        "date": dt_true_hop1.isoformat(),
                        "tmpl_idx": t_i1,
                    },
                )
                draft_docs.append(h1_doc)
                req_list = [hop1_id]
                if regime == "lexical_decoy_trap" and not is_link_tie:
                    hop1_corrob_id = f"q{q_idx}_hop1_corrob"
                    t_c1 = int(rng.integers(0, len(families["hop1"])))
                    draft_docs.append(
                        _mk_doc(
                            hop1_corrob_id,
                            families["hop1"][t_c1].format(
                                claim=_format_link_claim(template_split, int(rng.integers(0, 4)), root, bridge),
                                root=root,
                                bridge=bridge,
                                date_clause=_format_date_clause(rng, dt_true_hop1_b),
                            ),
                            "evidence",
                            {
                                "hop": 1,
                                "root": root,
                                "bridge": bridge,
                                "date": dt_true_hop1_b.isoformat(),
                                "corroboration": True,
                                "tmpl_idx": t_c1,
                            },
                        )
                    )
                    req_list.append(hop1_corrob_id)
                elif is_link_tie and bool(rng.integers(0, 2) == 0):
                    draft_docs.append(
                        _DraftDoc(
                            tmp_id=f"q{q_idx}_hop1_dup",
                            text=h1_doc.text,
                            kind="evidence",
                            metadata={**h1_doc.metadata, "verbatim_copy": True},
                        )
                    )
                draft_docs.append(
                    _mk_doc(
                        hop2_id,
                        h2_t.format(
                            claim=_format_value_claim(template_split, int(rng.integers(0, 4)), bridge, "year", gold_val),
                            bridge=bridge,
                            pred="year",
                            date_clause=_format_date_clause(rng, dt_true_hop2),
                        ),
                        "evidence",
                        {"hop": 2, "bridge": bridge, "predicate": "year", "value": gold_val},
                    )
                )
                req_list.append(hop2_id)
                # W1e: Precision negative example (second consumer sharing the same bridge with its own value)
                if regime == "clean_multihop" and len(yr_pair) >= 3:
                    peer_root = _sample_unique_names(rng, 1, _ROOT_SUFFIXES, used_names)[0]
                    peer_yr, _ = _format_metric("year", "", yr_pair[2])
                    draft_docs.append(
                        _mk_bg_precision_doc(
                            f"q{q_idx}_shared_link",
                            _format_link_claim(template_split, int(rng.integers(0, 4)), peer_root, bridge),
                            {"precision_distractor": "shared_component_link"},
                            pair_entities=(peer_root, bridge),
                        )
                    )
                    draft_docs.append(
                        _mk_bg_precision_doc(
                            f"q{q_idx}_shared_val",
                            _format_value_claim(template_split, int(rng.integers(0, 4)), peer_root, "year", peer_yr),
                            {"precision_distractor": "shared_component_val"},
                        )
                    )
                question = families["q_year"][int(rng.integers(0, len(families["q_year"])))].format(
                    root=root
                )
                q_type = "null" if is_link_tie else "temporal"
                req_ids = tuple(req_list)
                seed_ents = (root,)
                decoy_roots = [root]
                decoy_pred = "year"
                if is_link_tie:
                    gold_val = None  # type: ignore[assignment]
                    gold_aliases = ()

            else:
                a1, a2 = _sample_unique_names(rng, 2, _ROOT_SUFFIXES, used_names)
                b1, b2 = _sample_unique_names(rng, 2, _BRIDGE_SUFFIXES, used_names)
                v1, v2 = _sample_distinct_values(rng, low, high, step, 2)
                v1_str, _ = _format_metric(pred, unit, v1, use_decimal=use_dec, use_thousands=use_th)
                v2_str, _ = _format_metric(pred, unit, v2, use_decimal=use_dec, use_thousands=use_th)
                # Z10: Express one of the two compared values in an equivalent SI unit ~50% of the time
                _alt_unit_conv = {"ms": ("s", 1e-3), "W": ("kW", 1e-3), "GB": ("TB", 1.0 / 1024.0), "GB/s": ("MB/s", 1024.0)}
                if unit in _alt_unit_conv and bool(rng.integers(0, 2) == 0):
                    u_alt, u_mult = _alt_unit_conv[unit]
                    if bool(rng.integers(0, 2) == 0):
                        v1_num = (v1 + 0.5) if use_dec else float(v1)
                        v1_str = f"{v1_num * u_mult:.6g} {u_alt}"
                    else:
                        v2_num = (v2 + 0.5) if use_dec else float(v2)
                        v2_str = f"{v2_num * u_mult:.6g} {u_alt}"
                ask_lower = bool(rng.integers(0, 2) == 0)
                gold_val = (a1 if v1 < v2 else a2) if ask_lower else (a1 if v1 > v2 else a2)
                cmp_role = "q_cmp_low" if ask_lower else "q_cmp_high"
                gold_aliases = (gold_val,)

                h1a, h1b, h2a, h2b = f"q{q_idx}_h1a", f"q{q_idx}_h1b", f"q{q_idx}_h2a", f"q{q_idx}_h2b"
                h1_t = families["hop1"][int(rng.integers(0, len(families["hop1"])))]
                h2_t = families["hop2"][int(rng.integers(0, len(families["hop2"])))]
                draft_docs.extend(
                    [
                        _mk_doc(
                            h1a,
                            h1_t.format(
                                claim=_format_link_claim(template_split, int(rng.integers(0, 4)), a1, b1),
                                root=a1,
                                bridge=b1,
                                date_clause=_format_date_clause(rng, _sample_date(rng, 2024, 1, 11)),
                            ),
                            "evidence",
                            {"hop": 1, "root": a1, "bridge": b1},
                        ),
                        _mk_doc(
                            h1b,
                            h1_t.format(
                                claim=_format_link_claim(template_split, int(rng.integers(0, 4)), a2, b2),
                                root=a2,
                                bridge=b2,
                                date_clause=_format_date_clause(rng, _sample_date(rng, 2024, 1, 11)),
                            ),
                            "evidence",
                            {"hop": 1, "root": a2, "bridge": b2},
                        ),
                        _mk_doc(
                            h2a,
                            h2_t.format(
                                claim=_format_value_claim(template_split, int(rng.integers(0, 4)), b1, pred, v1_str),
                                bridge=b1,
                                pred=pred,
                                date_clause=_format_date_clause(rng, _sample_date(rng, 2024, 1, 11)),
                            ),
                            "evidence",
                            {"hop": 2, "bridge": b1, "predicate": pred, "value": v1_str},
                        ),
                        _mk_doc(
                            h2b,
                            h2_t.format(
                                claim=_format_value_claim(template_split, int(rng.integers(0, 4)), b2, pred, v2_str),
                                bridge=b2,
                                pred=pred,
                                date_clause=_format_date_clause(rng, _sample_date(rng, 2024, 1, 11)),
                            ),
                            "evidence",
                            {"hop": 2, "bridge": b2, "predicate": pred, "value": v2_str},
                        ),
                    ]
                )
                # W1e & Z10: Precision negative example (neutral non-metric co-mention of both compared systems)
                if regime == "clean_multihop":
                    cm_s = families["comention"][int(rng.integers(0, 4))].format(e1=a1, e2=a2)
                    draft_docs.append(
                        _mk_bg_precision_doc(
                            f"q{q_idx}_comention",
                            cm_s,
                            {"precision_distractor": "comparison_comention"},
                            pair_entities=(a1, a2),
                        )
                    )
                question = families[cmp_role][int(rng.integers(0, len(families[cmp_role])))].format(
                    pred=pred, a=a1, b=a2
                )
                q_type = "comparison"
                req_ids = (h1a, h1b, h2a, h2b)
                seed_ents = (a1, a2)
                decoy_roots = [a1, a2]
                decoy_pred = pred

            if regime == "lexical_decoy_trap":
                n_dec_for_q = 6
                red_herrings = _sample_unique_names(rng, n_dec_for_q, _BRIDGE_SUFFIXES, used_names)
                # V3 & W2b: Same hop1/hop2 pool, independent 2024 dates, PLUS random verbatim copies
                # so raw doc count on true vs false has AUROC ~0.50 (copies must be deduplicated!).
                start_plain = 0
                if decoy_wrong_val is not None and len(decoy_roots) == 1:
                    rh_false = red_herrings[0]
                    fl_id = f"q{q_idx}_lexdec_0"
                    fv_id = f"q{q_idx}_lexdec_1"
                    q_decoys.extend([fl_id, fv_id])
                    t_dec1 = int(rng.integers(0, len(families["hop1"])))
                    h1_dec_t = families["hop1"][t_dec1]
                    h2_dec_t = families["hop2"][int(rng.integers(0, len(families["hop2"])))]
                    fl_doc = _mk_doc(
                        fl_id,
                        h1_dec_t.format(
                            claim=_format_link_claim(template_split, int(rng.integers(0, 4)), decoy_roots[0], rh_false),
                            root=decoy_roots[0],
                            bridge=rh_false,
                            date_clause=_format_date_clause(rng, dt_false_link),
                        ),
                        "lexical_decoy",
                        {
                            "target_root": decoy_roots[0],
                            "predicate": decoy_pred,
                            "false_chain": True,
                            "date": dt_false_link.isoformat(),
                            "tmpl_idx": t_dec1,
                        },
                    )
                    draft_docs.append(fl_doc)
                    # Add verbatim copies of false-link doc so raw doc-count difference is chance (AUROC ~0.50)
                    if not is_link_tie:
                        n_fl_copies = int(rng.choice([0, 1, 2], p=[0.25, 0.50, 0.25]))
                    else:
                        n_fl_copies = int(rng.integers(0, 2))
                    for c_i in range(n_fl_copies):
                        dup_id = f"q{q_idx}_lexdec_dup_{c_i}"
                        q_decoys.append(dup_id)
                        draft_docs.append(
                            _DraftDoc(
                                tmp_id=dup_id,
                                text=fl_doc.text,
                                kind="lexical_decoy",
                                metadata={**fl_doc.metadata, "verbatim_copy": True},
                            )
                        )
                    draft_docs.append(
                        _mk_doc(
                            fv_id,
                            h2_dec_t.format(
                                claim=_format_value_claim(
                                    template_split, int(rng.integers(0, 4)), rh_false, decoy_pred, decoy_wrong_val
                                ),
                                bridge=rh_false,
                                pred=decoy_pred,
                                date_clause=_format_date_clause(rng, dt_false_val),
                            ),
                            "lexical_decoy",
                            {
                                "target_root": decoy_roots[0],
                                "predicate": decoy_pred,
                                "false_chain": True,
                                "wrong_value": decoy_wrong_val,
                                "date": dt_false_val.isoformat(),
                            },
                        )
                    )
                    start_plain = 2

                for d_i in range(start_plain, n_dec_for_q):
                    dec_root = decoy_roots[d_i % len(decoy_roots)]
                    tmpl = families["lexical_decoy"][int(rng.integers(0, len(families["lexical_decoy"])))]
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
                    metadata={"predicate": decoy_pred, "is_link_tie": is_link_tie},
                )
            )

    draft_docs.extend(
        _make_background_docs(
            rng, n_docs=18, used_names=used_names, families=families, template_split=template_split
        )
    )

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
