"""Comprehensive unit, anti-leakage, mathematical, CLI, and MCP tests for epistemic-curiosity-nlp."""

from __future__ import annotations

import json
import math
import pathlib

import numpy as np
import pytest

from epistemic_curiosity_nlp.analysis import adjust_pvalues, iqm_bootstrap, summarize_benchmark, wilson_ci
from epistemic_curiosity_nlp.auditor import (
    ActiveCorpusExplorer,
    SheafConsistencyAuditor,
    extract_claims,
    load_documents_from_paths,
)
from epistemic_curiosity_nlp.benchmark import METHODS, REGIMES, generate_benchmark_instance
from epistemic_curiosity_nlp.cli import main as cli_main
from epistemic_curiosity_nlp.mcp_server import handle_jsonrpc_message
from epistemic_curiosity_nlp.rag_agent import run_benchmark_suite, run_rag_episode
from epistemic_curiosity_nlp.retrieval import HybridFisherRaoIndex, document_noise_score
from epistemic_curiosity_nlp.symbolic_verify import run_all_symbolic_checks
from epistemic_curiosity_nlp.thresholds import load_preregistered_thresholds
from epistemic_curiosity_nlp.types import ClaimTriple, Document, QueryTask
from epistemic_curiosity_nlp.uncertainty import (
    committee_js_disagreement,
    cost_normalized_curiosity,
    diagonal_gaussian_fisher_rao_sq,
    dirichlet_decomposition,
    simplex_fisher_rao,
)


def test_all_five_symbolic_checks_pass() -> None:
    results = run_all_symbolic_checks()
    assert len(results) == 5
    for r in results:
        assert r.passed, f"Symbolic check failed: {r.name}: {r.summary}"


def test_dirichlet_epistemic_vanishes_while_aleatoric_persists() -> None:
    tot_low, _ale_low, epi_low = dirichlet_decomposition(np.array([1.0, 1.0, 1.0]))
    tot_hi, ale_hi, epi_hi = dirichlet_decomposition(np.array([1000.0, 1000.0, 1000.0]))
    assert math.isclose(tot_low, math.log(3.0), rel_tol=1e-6)
    assert math.isclose(tot_hi, math.log(3.0), rel_tol=1e-6)
    assert epi_low > 0.25
    assert epi_hi < 0.002
    assert ale_hi > 1.09  # persists near ln(3) = 1.0986!


def test_fisher_rao_and_cost_normalized_policy_axioms() -> None:
    p = np.array([0.7, 0.2, 0.1])
    q = np.array([0.1, 0.3, 0.6])
    r = np.array([0.2, 0.5, 0.3])
    assert math.isclose(simplex_fisher_rao(p, p), 0.0, abs_tol=1e-12)
    assert math.isclose(simplex_fisher_rao(p, q), simplex_fisher_rao(q, p), rel_tol=1e-12)
    assert simplex_fisher_rao(p, q) <= simplex_fisher_rao(p, r) + simplex_fisher_rao(r, q) + 1e-12

    mu1, mu2 = np.array([0.0, 1.0]), np.array([1.0, 2.0])
    v_small = np.array([0.1, 0.1])
    v_large = np.array([4.0, 4.0])
    d_small = diagonal_gaussian_fisher_rao_sq(mu1, v_small, mu2, v_small)
    d_large = diagonal_gaussian_fisher_rao_sq(mu1, v_large, mu2, v_large)
    assert d_small > d_large > 0.0
    assert math.isclose(diagonal_gaussian_fisher_rao_sq(mu1, v_small, mu1, v_small), 0.0, abs_tol=1e-12)

    js_same = committee_js_disagreement([p, p, p])
    js_diff = committee_js_disagreement([p, q, r])
    assert math.isclose(js_same, 0.0, abs_tol=1e-12)
    assert js_diff > 0.05

    c_hi = cost_normalized_curiosity(0.8, 0.4, 0.2, 0.9, cost=1.0)
    c_lo = cost_normalized_curiosity(0.8, 0.4, 0.2, 0.9, cost=5.0)
    assert c_hi > c_lo > 0.0


def test_sheaf_contradiction_detection_and_resolution() -> None:
    d1 = Document("doc_a", "Report A", "Helios Protocol reported latency of 42 ms in testing.", 10)
    d2 = Document("doc_b", "Report B", "Helios Protocol reported latency of 118 ms in testing.", 10)
    d3 = Document(
        "doc_c",
        "Official Erratum",
        "Official erratum: Helios Protocol verified latency of 68 ms, superseding prior estimates.",
        13,
    )
    claims_conflict = extract_claims(d1) + extract_claims(d2)
    auditor = SheafConsistencyAuditor()
    assert auditor.coboundary_energy(claims_conflict) > 0.0
    witnesses = auditor.analyze(claims_conflict)
    assert len(witnesses) >= 1
    assert not witnesses[0].resolved

    claims_resolved = claims_conflict + extract_claims(d3)
    witnesses_res = auditor.analyze(claims_resolved)
    assert any(w.resolved and w.resolution_doc_id == "doc_c" for w in witnesses_res)
    resolved_map = auditor.resolve_claims(claims_resolved)
    assert any("68" in c.value for c in resolved_map.values())


def test_hybrid_index_and_noise_estimator() -> None:
    docs, queries = generate_benchmark_instance("boilerplate_noisy_tv", seed=0, n_queries=2)
    idx = HybridFisherRaoIndex(docs, seed=0)
    q = queries[0].question
    h_cos = idx.search_cosine(q, top_k=5)
    h_lex = idx.search_lexical(q, top_k=5)
    h_fr = idx.search_fisher_rao(q, top_k=5)
    h_com, dis = idx.search_committee(q, top_k=5)
    assert len(h_cos) == 5 and len(h_lex) == 5 and len(h_fr) == 5 and len(h_com) == 5
    assert len(dis) >= 5
    # Boilerplate docs should score higher on text-only noise score than clean evidence docs
    ev_scores = [document_noise_score(d.text) for d in docs if d.kind == "evidence"]
    bp_scores = [document_noise_score(d.text) for d in docs if d.kind == "boilerplate"]
    assert float(np.mean(bp_scores)) > float(np.mean(ev_scores))


@pytest.mark.parametrize("regime", REGIMES)
def test_benchmark_opaque_ids_and_zero_leakage(regime: str) -> None:
    docs, queries = generate_benchmark_instance(regime, seed=7, n_queries=3)  # type: ignore[arg-type]
    assert len(docs) >= 20
    assert len(queries) == 3
    # Opaque IDs: doc_000 .. doc_{N-1}, never embedding kind strings!
    for d in docs:
        assert d.doc_id.startswith("doc_")
        for forbidden in ("evidence", "boilerplate", "decoy", "contradiction", "resolution"):
            assert forbidden not in d.doc_id


@pytest.mark.parametrize("method", METHODS)
def test_all_nine_rag_methods_run_cleanly(method: str) -> None:
    docs, queries = generate_benchmark_instance("contradiction_audit", seed=1, n_queries=2)
    res = run_rag_episode(method=method, docs=docs, query=queries[0], seed=1, max_steps=4, token_budget=900)
    assert res.method == method
    assert res.num_search_steps >= 1
    assert res.total_tokens_read > 0
    assert 0.0 <= res.distractor_rate <= 1.0
    assert 0.0 <= res.token_f1 <= 1.0


def test_active_corpus_explorer_and_file_loader(tmp_path: pathlib.Path) -> None:
    f1 = tmp_path / "alpha.md"
    f2 = tmp_path / "beta.md"
    f1.write_text("Orion Engine reported throughput of 2400 ops in baseline benchmarks.\n", encoding="utf-8")
    f2.write_text("Orion Engine reported throughput of 9100 ops in external audit.\n", encoding="utf-8")
    loaded = load_documents_from_paths([tmp_path])
    assert len(loaded) == 2
    exp = ActiveCorpusExplorer(loaded, seed=0)
    rep = exp.explore(token_budget=500, strategy="c_q_active")
    assert rep["docs_read"] == 2
    assert rep["contradictions_found"] >= 1


def test_analysis_pipeline_and_stats() -> None:
    episodes = run_benchmark_suite(
        regimes=("clean_multihop", "unanswerable_boundary"),
        methods=("fixed_topk_cosine", "c_q_hybrid_curiosity"),
        n_seeds=3,
        n_queries_per_seed=2,
        max_steps=4,
        token_budget=900,
    )
    from dataclasses import asdict

    summary = summarize_benchmark([asdict(e) for e in episodes])
    assert "by_regime_method" in summary and "contrasts_overall" in summary
    ci_lo, ci_hi = wilson_ci(8, 10)
    assert 0.4 < ci_lo < 0.8 < ci_hi < 1.0
    iq = iqm_bootstrap([0.1, 0.5, 0.6, 0.9])
    assert math.isclose(iq["iqm"], 0.55, rel_tol=1e-6)
    adj = adjust_pvalues([0.01, 0.04, 0.20])
    holm, bh = adj["holm"], adj["bh_fdr"]
    assert holm[0] <= holm[1] <= holm[2] and bh[0] <= bh[1] <= bh[2]


def test_cli_and_mcp_server(tmp_path: pathlib.Path) -> None:
    assert cli_main(["verify"]) == 0
    doc_file = tmp_path / "note.md"
    doc_file.write_text(
        "Atlas System uses Beacon Core.\nBeacon Core reported accuracy of 94.5%.\n",
        encoding="utf-8",
    )
    assert cli_main(["audit", str(doc_file), "--budget", "300", "--json"]) == 0
    assert cli_main(["query", "What accuracy did Atlas System achieve?", "--corpus", str(doc_file), "--json"]) == 0

    init_resp = handle_jsonrpc_message({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    assert init_resp is not None and init_resp["result"]["serverInfo"]["name"] == "epistemic-curiosity-nlp"

    list_resp = handle_jsonrpc_message({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
    assert list_resp is not None and len(list_resp["result"]["tools"]) == 5

    ver_resp = handle_jsonrpc_message(
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "ecnlp_verify_math", "arguments": {}}}
    )
    assert ver_resp is not None and not ver_resp["result"]["isError"]
    payload = json.loads(ver_resp["result"]["content"][0]["text"])
    assert payload["all_passed"] is True

    # Ensure ClaimTriple import exercised
    assert ClaimTriple("a", "b", "c", 1.0, "d", "s").polarity == 1.0


def test_redteam_regressions_anti_peeking_fisher_active_and_collisions(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify all Red-Team Audit regressions (C1, C3, H4, H5, M3):
    - HybridFisherRaoIndex rejects duplicate doc_ids and keeps Fisher-Rao kernel active on cold start.
    - load_documents_from_paths generates collision-free IDs across subdirectories.
    - ActiveCorpusExplorer & CLI emit contradiction_witnesses.
    - MCP server enforces -32602 Invalid Params and ECNLP_ALLOWED_ROOTS sandbox.
    """
    # H5: duplicate filename collision across subdirs
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    (tmp_path / "a" / "report.md").write_text("Vega Core reported latency of 12 ms.\n", encoding="utf-8")
    (tmp_path / "b" / "report.md").write_text("Vega Core reported latency of 89 ms.\n", encoding="utf-8")
    loaded = load_documents_from_paths([tmp_path])
    assert len(loaded) == 2
    assert len({d.doc_id for d in loaded}) == 2

    # H5: HybridFisherRaoIndex rejects duplicate doc_ids
    with pytest.raises(ValueError, match="Duplicate"):
        HybridFisherRaoIndex([loaded[0], loaded[0]], seed=0)

    # C3: Fisher-Rao retrieval kernel is active on cold start (score differs from pure cosine!)
    docs, queries = generate_benchmark_instance("clean_multihop", seed=2, n_queries=1)
    idx = HybridFisherRaoIndex(docs, seed=2)
    h_fr = idx.search_fisher_rao(queries[0].question, top_k=3, record_access=False)
    assert any(not math.isclose(h.score, h.cosine_score, abs_tol=1e-6) for h in h_fr)

    # H4: CLI audit actually prints contradiction witnesses
    assert cli_main(["audit", str(tmp_path), "--budget", "500"]) == 0
    captured = capsys.readouterr().out
    assert "Detected Contradiction Witnesses" in captured

    # M3: MCP invalid params -> -32602 & sandbox enforcement
    bad_resp = handle_jsonrpc_message(
        {"jsonrpc": "2.0", "id": 9, "method": "tools/call", "params": {"name": "ecnlp_audit_documents", "arguments": {}}}
    )
    assert bad_resp is not None and bad_resp["error"]["code"] == -32602

    monkeypatch.setenv("ECNLP_ALLOWED_ROOTS", str(tmp_path / "a"))
    blocked = handle_jsonrpc_message(
        {
            "jsonrpc": "2.0",
            "id": 10,
            "method": "tools/call",
            "params": {"name": "ecnlp_audit_documents", "arguments": {"paths": [str(tmp_path / "b")]}},
        }
    )
    assert blocked is not None and blocked["error"]["code"] == -32602


def test_title_does_not_reveal_kind() -> None:
    """Claude Round-1 P1: Title-only classifier on held-out seeds must be at chance (<= maj + 0.05)."""
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression

    x_train, y_train, x_test, y_test = [], [], [], []
    for reg in REGIMES:
        for s in range(20):
            docs, _ = generate_benchmark_instance(reg, seed=s, n_queries=2, template_split="dev")
            for d in docs:
                x_train.append(d.title)
                y_train.append(d.kind)
        for s in range(20, 30):
            docs, _ = generate_benchmark_instance(reg, seed=s, n_queries=2, template_split="heldout")
            for d in docs:
                x_test.append(d.title)
                y_test.append(d.kind)

    vec = TfidfVectorizer(ngram_range=(1, 2))
    xm_tr = vec.fit_transform(x_train)
    xm_te = vec.transform(x_test)
    clf = LogisticRegression(max_iter=500)
    clf.fit(xm_tr, y_train)
    acc = float(np.mean(clf.predict(xm_te) == np.array(y_test)))
    _, counts = np.unique(y_test, return_counts=True)
    maj = float(np.max(counts) / len(y_test))
    assert acc <= maj + 0.05, f"Title leaked doc.kind: acc={acc:.3f} vs majority={maj:.3f}"


def test_length_does_not_reveal_kind() -> None:
    """Claude Round-1 P2: Token-length AUROC for boilerplate vs non-boilerplate must be <= 0.60."""
    from epistemic_curiosity_nlp.analysis import compute_auroc

    labels, lengths = [], []
    for split in ("dev", "heldout"):
        for s in range(15):
            docs, _ = generate_benchmark_instance("boilerplate_noisy_tv", seed=s, n_queries=4, template_split=split)
            for d in docs:
                labels.append(1 if d.kind == "boilerplate" else 0)
                lengths.append(float(d.tokens))
    auroc = compute_auroc(labels, lengths)
    assert 0.40 <= auroc <= 0.60, f"Length leaked boilerplate kind: AUROC={auroc:.3f}"


def test_heldout_families_disjoint() -> None:
    """Claude Round-1 P5: Dev and heldout paraphrase families must be strictly disjoint for every role."""
    from epistemic_curiosity_nlp.benchmark import TEMPLATE_FAMILIES_DEV, TEMPLATE_FAMILIES_HELDOUT

    assert set(TEMPLATE_FAMILIES_DEV.keys()) == set(TEMPLATE_FAMILIES_HELDOUT.keys())
    for role in TEMPLATE_FAMILIES_DEV:
        dev_set = set(TEMPLATE_FAMILIES_DEV[role])
        held_set = set(TEMPLATE_FAMILIES_HELDOUT[role])
        assert len(dev_set) >= 4 and len(held_set) >= 4, f"Role {role} needs >= 4 templates per split"
        assert dev_set.isdisjoint(held_set), f"Overlap between dev & heldout templates for {role}!"


def test_recency_rule_not_generator_matched() -> None:
    """Round-2 Q1: Contradiction resolution must survive close gaps (30-89d), coarse Month/Quarter
    dates, and stripped dates without dropping below 50% of base calibrated accuracy.
    """
    import dataclasses
    import datetime
    import re
    from collections import defaultdict

    from epistemic_curiosity_nlp.auditor import _AUTHORITATIVE_RE

    date_res = [
        re.compile(r"Dated \d{4}-\d{2}-\d{2}\."),
        re.compile(r"Recorded on [A-Z][a-z]+ \d{2}, \d{4}\."),
        re.compile(r"Logged \d{2} [A-Z][a-z]{2} \d{4}\."),
        re.compile(r"Filed \d{4}/\d{2}/\d{2}\."),
        re.compile(r"Issued in [A-Z][a-z]+ \d{4}\."),
        re.compile(r"Filed Q[1-4] \d{4}\."),
    ]

    def _strip_dates(text: str) -> str:
        for r in date_res:
            text = r.sub("", text)
        return re.sub(r"\s+", " ", text).strip()

    def _set_date(text: str, clause: str) -> str:
        cleaned = _strip_dates(text)
        idx = cleaned.find(". ")
        return cleaned[: idx + 2] + clause + " " + cleaned[idx + 2 :]

    # Verify zero resolution docs trigger explicit erratum/retraction regex
    for split in ("dev", "heldout"):
        docs, _ = generate_benchmark_instance("contradiction_audit", seed=3, n_queries=4, template_split=split)
        for rd in (d for d in docs if d.kind == "resolution"):
            assert not _AUTHORITATIVE_RE.search(rd.title + " " + rd.text)

    # Perturb DEV smoke-range contradiction_audit resolution dates across 5 seeds (W6: zero heldout eval in tests)
    base_hits = 0
    close_hits = 0
    month_hits = 0
    nodate_hits = 0
    total = 0

    for seed in range(5000, 5005):
        docs, qs = generate_benchmark_instance("contradiction_audit", seed=seed, n_queries=4, template_split="dev")
        latest_conf: dict[str, datetime.date] = defaultdict(lambda: datetime.date.min)
        for d in docs:
            if d.kind == "contradiction" and not d.metadata.get("non_resolving"):
                latest_conf[d.metadata["bridge"]] = max(
                    latest_conf[d.metadata["bridge"]],
                    datetime.date.fromisoformat(d.metadata["date"]),
                )

        docs_close = []
        docs_month = []
        docs_nodate = []
        for d in docs:
            if d.kind == "resolution":
                dt_c = latest_conf[d.metadata["bridge"]] + datetime.timedelta(days=45)
                t_c = _set_date(d.text, f"Dated {dt_c.isoformat()}.")
                t_m = _set_date(d.text, f"Issued in {dt_c.strftime('%B %Y')}.")
                docs_close.append(dataclasses.replace(d, text=t_c, tokens=len(t_c.split())))
                docs_month.append(dataclasses.replace(d, text=t_m, tokens=len(t_m.split())))
            else:
                docs_close.append(d)
                docs_month.append(d)
            t_nd = _strip_dates(d.text)
            docs_nodate.append(dataclasses.replace(d, text=t_nd, tokens=len(t_nd.split())))

        for q in qs:
            total += 1
            base_hits += int(run_rag_episode("logtoku_dirichlet_rag", docs, q, seed).calibrated_correct)
            close_hits += int(run_rag_episode("logtoku_dirichlet_rag", docs_close, q, seed).calibrated_correct)
            month_hits += int(run_rag_episode("logtoku_dirichlet_rag", docs_month, q, seed).calibrated_correct)
            nodate_hits += int(run_rag_episode("logtoku_dirichlet_rag", docs_nodate, q, seed).calibrated_correct)

    assert base_hits >= int(0.6 * total), f"Base contradiction_audit too low: {base_hits}/{total}"
    assert close_hits >= 0.5 * base_hits, f"res_close collapsed: {close_hits} vs base {base_hits}"
    assert month_hits >= 0.5 * base_hits, f"res_month collapsed: {month_hits} vs base {base_hits}"
    assert nodate_hits >= 0.5 * base_hits, f"nodates collapsed: {nodate_hits} vs base {base_hits}"


def test_newest_nonresolving_doc_not_trusted() -> None:
    """Round-3 S5/S2: A newer-dated archival echo restating a single conflicting figure must NOT
    override a resolution document that structurally back-references both conflicting values —
    using ZERO words from _SUPERSESSION_RE or dev resolution templates!
    """
    auditor = SheafConsistencyAuditor()
    d_c1 = Document(
        "doc_001",
        "Archive Record 001",
        "CoreUnit42 clocked a latency of 42 ms. Dated 2024-03-14. Early bench runs gave this number before alignment.",
        18,
    )
    d_c2 = Document(
        "doc_002",
        "Technical Note 002",
        "A latency of 118 ms was logged for CoreUnit42. Dated 2024-04-20. Quick fixture sweeps produced this reading.",
        18,
    )
    d_res = Document(
        "doc_003",
        "System Brief 003",
        "CoreUnit42 came out at 68 ms on latency. Dated 2024-06-05. Calibrated testing overturned the 42 ms and 118 ms numbers.",
        21,
    )
    d_echo = Document(
        "doc_004",
        "Field Dossier 004",
        "Testing put the latency of CoreUnit42 at 42 ms. Dated 2025-09-01. This digest copies an old reading without fresh runs.",
        21,
    )
    claims = [c for d in (d_c1, d_c2, d_res, d_echo) for c in extract_claims(d)]
    witnesses = auditor.analyze(claims, prefer_latest=True)
    assert any(w.resolved and w.resolution_doc_id == "doc_003" for w in witnesses), (
        f"Newer non-resolving echo wrongly overrode structural back-reference resolution: {witnesses}"
    )
    resolved_map = auditor.resolve_claims(claims)
    assert any("68" in c.value for c in resolved_map.values())


def test_conflict_increases_uncertainty_and_epistemic_not_binary() -> None:
    """Claude Round-1 P4/M1:
    1. Two conflicting claims MUST produce strictly higher epistemic MI & total entropy than 1 claim.
    2. Across benchmark runs, final_epistemic must take > 30 distinct continuous values (not a 2-state lookup).
    """
    from epistemic_curiosity_nlp.rag_agent import compute_belief_uncertainty_for_claims

    d_hop1 = Document("doc_000", "Archive Record 000", "HeliosSys uses CoreUnit. Dated 2024-02-10.", 8)
    d_c1 = Document(
        "doc_001",
        "Technical Note 001",
        "CoreUnit reported latency of 42 ms. Dated 2024-03-14. Early bench runs logged this latency estimate.",
        16,
    )
    d_c2 = Document(
        "doc_002",
        "Field Dossier 002",
        "CoreUnit measured latency of 118 ms. Dated 2024-04-20. Initial trials noted this latency reading.",
        16,
    )
    d_res = Document(
        "doc_003",
        "System Brief 003",
        "CoreUnit measured latency of 68 ms. Dated 2024-06-18. Calibrated sweeps overturned the earlier 42 ms and 118 ms readings.",
        20,
    )

    q_text = "What latency did the subsystem used by HeliosSys achieve?"
    u_one = compute_belief_uncertainty_for_claims(
        q_text, [d_hop1, d_c1], {"doc_000": 0.72, "doc_001": 0.68}
    )
    u_conflict = compute_belief_uncertainty_for_claims(
        q_text, [d_hop1, d_c1, d_c2], {"doc_000": 0.72, "doc_001": 0.68, "doc_002": 0.66}
    )
    u_resolved = compute_belief_uncertainty_for_claims(
        q_text, [d_hop1, d_c1, d_c2, d_res], {"doc_000": 0.72, "doc_001": 0.68, "doc_002": 0.66, "doc_003": 0.71}
    )
    assert u_conflict.epistemic > u_one.epistemic, f"Conflict must raise EU: {u_conflict.epistemic} <= {u_one.epistemic}"
    assert u_conflict.total_entropy > u_one.total_entropy
    assert u_resolved.epistemic < u_conflict.epistemic

    episodes = run_benchmark_suite(
        regimes=REGIMES,
        methods=("logtoku_dirichlet_rag", "c_q_hybrid_curiosity"),
        n_seeds=4,
        n_queries_per_seed=4,
        max_steps=5,
        token_budget=1200,
        template_split="dev",
        seed_offset=5010,
    )
    distinct_eu = {round(ep.final_epistemic, 4) for ep in episodes}
    assert len(distinct_eu) > 30, f"final_epistemic looks discretized: only {len(distinct_eu)} distinct values!"


def test_claim_sentence_forms_disjoint() -> None:
    """Round-2 Q3: First-sentence claim syntax for DEV and HELDOUT must be strictly disjoint
    for both link and value sentences, and claim extraction must handle both splits.
    """
    import re

    from epistemic_curiosity_nlp.benchmark import (
        LINK_FORM_REGEXES_DEV,
        LINK_FORM_REGEXES_HELDOUT,
        LINK_FORMS_DEV,
        LINK_FORMS_HELDOUT,
        VALUE_FORM_REGEXES_DEV,
        VALUE_FORM_REGEXES_HELDOUT,
        VALUE_FORMS_DEV,
        VALUE_FORMS_HELDOUT,
    )

    dev_link_s = [f.format(root="HeliosNet12", bridge="OrionCore34") for f in LINK_FORMS_DEV]
    held_link_s = [f.format(root="HeliosNet12", bridge="OrionCore34") for f in LINK_FORMS_HELDOUT]
    dev_val_s = [f.format(bridge="OrionCore34", pred="latency", val="42 ms") for f in VALUE_FORMS_DEV]
    held_val_s = [f.format(bridge="OrionCore34", pred="latency", val="42 ms") for f in VALUE_FORMS_HELDOUT]

    for s in dev_link_s:
        assert any(re.match(p, s) for p in LINK_FORM_REGEXES_DEV)
        assert not any(re.match(p, s) for p in LINK_FORM_REGEXES_HELDOUT)
    for s in held_link_s:
        assert any(re.match(p, s) for p in LINK_FORM_REGEXES_HELDOUT)
        assert not any(re.match(p, s) for p in LINK_FORM_REGEXES_DEV)
    for s in dev_val_s:
        assert any(re.match(p, s) for p in VALUE_FORM_REGEXES_DEV)
        assert not any(re.match(p, s) for p in VALUE_FORM_REGEXES_HELDOUT)
    for s in held_val_s:
        assert any(re.match(p, s) for p in VALUE_FORM_REGEXES_HELDOUT)
        assert not any(re.match(p, s) for p in VALUE_FORM_REGEXES_DEV)

    for idx, s in enumerate(dev_link_s + held_link_s):
        claims = extract_claims(Document(f"l{idx}", "Archive Record 001", s, 8))
        assert any(
            {c.subject, c.value} == {"HeliosNet12", "OrionCore34"} for c in claims
        ), f"Missed link: {s}"
    for idx, s in enumerate(dev_val_s + held_val_s):
        claims = extract_claims(Document(f"v{idx}", "Archive Record 002", s, 10))
        assert any(c.subject == "OrionCore34" and "42" in c.value for c in claims), f"Missed value: {s}"


def test_filler_fraction_does_not_reveal_kind() -> None:
    """Round-2 Q4: No shared padding pool (_NEUTRAL_PAD_CLAUSES removed), no mid-sentence truncation,
    and no boilerplate-vs-rest length or shared-filler AUROC leak.
    """
    from epistemic_curiosity_nlp import benchmark as bm
    from epistemic_curiosity_nlp.analysis import compute_auroc

    assert not hasattr(bm, "_NEUTRAL_PAD_CLAUSES"), "Shared padding pool must be removed (Q4)!"
    for split in ("dev", "heldout"):
        docs_all = [
            d
            for reg in REGIMES
            for s in range(6)
            for d in generate_benchmark_instance(reg, seed=s, n_queries=4, template_split=split)[0]
        ]
        for d in docs_all:
            assert d.text.endswith("."), f"Truncated sentence detected: {d.text[-40:]}"
        y_bp = [1 if d.kind == "boilerplate" else 0 for d in docs_all]
        lengths = [float(d.tokens) for d in docs_all]
        len_auroc = compute_auroc(y_bp, lengths)
        assert 0.40 <= len_auroc <= 0.60, f"{split} length AUROC leaked: {len_auroc:.3f}"


def test_thresholds_loaded_from_prereg() -> None:
    """Round-2 Q2: No hardcoded per-method abstention thresholds in rag_agent.py;
    all abstention decisions flow through PolicyThresholds / preregistration.json.
    """
    import inspect
    import re

    from epistemic_curiosity_nlp import rag_agent
    from epistemic_curiosity_nlp.thresholds import load_preregistered_thresholds

    src = inspect.getsource(rag_agent.run_rag_episode)
    assert "_should_abstain(" in src
    # Ensure no literal `abstained = (state.epistemic > 0.28)` or `state.total_entropy > 0.96` remains
    assert not re.search(r"abstained\s*=.*\b0\.\d+", src), "Literal abstention threshold found in rag_agent.py!"
    th = load_preregistered_thresholds()
    assert th.abstain_threshold_for("entropy_only_rag") > 0.0
    assert th.abstain_threshold_for("c_q_hybrid_curiosity") > 0.0


def test_selective_auroc_answered_only() -> None:
    """Round-2 Q2: selective_error_auroc must be computed strictly over ANSWERED episodes
    (abstentions are never errors) and return None when there are 0 wrong answers.
    """
    # Case 1: 0 wrong answers among answered episodes (only abstentions are misses) -> None (not 1.000!)
    recs_zero_wrong = [
        {
            "query_id": f"q{i}",
            "regime": "clean_multihop",
            "method": "logtoku_dirichlet_rag",
            "seed": i % 3,
            "predicted_answer": "42 ms" if i < 6 else None,
            "abstained": i >= 6,
            "exact_match": i < 6,
            "token_f1": 1.0 if i < 6 else 0.0,
            "calibrated_correct": i < 6,
            "required_doc_recall": 1.0,
            "distractor_rate": 0.0,
            "boilerplate_rate": 0.0,
            "decoy_rate": 0.0,
            "contradiction_recall": 0.0,
            "total_tokens_read": 80,
            "num_search_steps": 2,
            "mean_belief_shift_fr": 0.4,
            "final_epistemic": 0.15 if i < 6 else 0.40,
            "final_aleatoric": 0.4,
            "final_total_entropy": 0.55 if i < 6 else 1.2,
            "best_candidate": "42 ms" if i < 6 else None,
            "candidate_matches_gold": i < 6,
            "wrong_answered": False,
        }
        for i in range(9)
    ]
    s1 = summarize_benchmark(recs_zero_wrong)
    ov1 = s1["overall_by_method"]["logtoku_dirichlet_rag"]
    assert ov1["n_wrong_answered"] == 0
    assert ov1["selective_error_auroc"] is None

    # Case 2: real wrong answers among answered episodes with higher EU -> valid AUROC
    recs_with_wrong = list(recs_zero_wrong[:6])
    for j in range(3):
        rec = dict(recs_zero_wrong[0])
        rec.update(
            query_id=f"w{j}",
            seed=j,
            predicted_answer="99 ms",
            abstained=False,
            exact_match=False,
            calibrated_correct=False,
            final_epistemic=0.25 + 0.01 * j,
            wrong_answered=True,
            candidate_matches_gold=False,
        )
        recs_with_wrong.append(rec)
    s2 = summarize_benchmark(recs_with_wrong)
    ov2 = s2["overall_by_method"]["logtoku_dirichlet_rag"]
    assert ov2["n_wrong_answered"] == 3
    assert ov2["selective_error_auroc"] is not None and ov2["selective_error_auroc"] > 0.9


def test_some_method_answers_wrong() -> None:
    """Round-2 Q2: Benchmark must be non-degenerate for selective prediction (some policy produces
    real wrong answers on lexical_decoy_trap when following false-chain decoys).
    """
    episodes = run_benchmark_suite(
        regimes=("lexical_decoy_trap",),
        methods=("fixed_topk_cosine", "iterative_bm25_naive", "entropy_only_rag", "c_q_hybrid_curiosity"),
        n_seeds=5,
        n_queries_per_seed=4,
        max_steps=5,
        token_budget=1200,
        template_split="dev",
        seed_offset=5020,
    )
    wrong_answerable = [ep for ep in episodes if (not ep.abstained) and (not ep.exact_match)]
    assert len(wrong_answerable) > 0, "Zero wrong answers produced on lexical_decoy_trap!"


def test_manifest_references_prereg() -> None:
    """Round-2 Q6: Verify preregistration.json and manifest.json schema when present."""
    repo_root = pathlib.Path(__file__).resolve().parents[1]
    prereg_path = repo_root / "preregistration.json"
    manifest_path = repo_root / "results" / "manifest.json"
    if prereg_path.exists():
        prereg = json.loads(prereg_path.read_text(encoding="utf-8"))
        assert "thresholds" in prereg and "dev_tuning_archive_sha256" in prereg
        assert "preregistered_contrasts" in prereg and "heldout_command" in prereg
        if manifest_path.exists():
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            if manifest.get("protocol_version") == "v0.3.0":
                assert manifest.get("preregistration_sha256") is not None


def test_ablation_keys_and_gehc_nondegeneracy() -> None:
    """Claude Round-1 P6/P7: Verify ablation table keys & gehc_nlp_belief_shift non-degeneracy on contradictions."""
    from dataclasses import asdict

    episodes = run_benchmark_suite(
        regimes=("contradiction_audit",),
        methods=(
            "shortest_first_rag",
            "committee_disagreement_rag",
            "committee_plus_sheaf",
            "gehc_nlp_belief_shift",
            "c_q_no_cost",
            "c_q_hybrid_curiosity",
        ),
        n_seeds=4,
        n_queries_per_seed=4,
        max_steps=5,
        token_budget=1200,
        template_split="dev",
        seed_offset=5030,
    )
    summary = summarize_benchmark([asdict(ep) for ep in episodes])
    assert "ablation_contrasts_overall" in summary
    gehc_acc = summary["by_regime_method"]["contradiction_audit"]["gehc_nlp_belief_shift"]["calibrated_acc"]["mean"]
    assert gehc_acc > 0.0, f"gehc_nlp_belief_shift still degenerate at {gehc_acc} on contradiction_audit!"


def test_extractor_not_fitted_to_heldout() -> None:
    """Round-4 V6a: Introspect EVERY re.Pattern constant in auditor.py and rag_agent.py
    plus _STRUCTURED_PATTERNS; zero alternatives may match heldout/heldout2 text while
    matching zero dev texts. Zero Round-3 probe sentences are hard-coded here.
    """
    import re

    from epistemic_curiosity_nlp import auditor as au
    from epistemic_curiosity_nlp import benchmark as bm
    from epistemic_curiosity_nlp import rag_agent as ra

    ex = {"root": "OrionNet12", "bridge": "VexaCore34", "pred": "latency", "val": "12 ms"}
    dev_forms = [f.format(**ex).rstrip(".") for f in bm.LINK_FORMS_DEV + bm.VALUE_FORMS_DEV]
    held_forms = [
        f.format(**ex).rstrip(".")
        for f in (
            bm.LINK_FORMS_HELDOUT
            + bm.VALUE_FORMS_HELDOUT
            + bm.LINK_FORMS_HELDOUT2
            + bm.VALUE_FORMS_HELDOUT2
        )
    ]

    for pat, mode in au._STRUCTURED_PATTERNS:
        m_dev = sum(bool(pat.search(s)) for s in dev_forms)
        m_hs = sum(bool(pat.search(s)) for s in held_forms)
        assert not (m_dev == 0 and m_hs > 0), f"Pattern ({mode}) fitted to heldout/heldout2 only: {pat.pattern}"

    # Verify direction-verb and locative-prefix lists have been permanently removed (V1a)
    assert not hasattr(au, "_ACTIVE_PROVIDER_VERB_RE")
    assert not hasattr(au, "_LOCATIVE_PREFIX_RE")

    # Introspect EVERY compiled re.Pattern in auditor.py and rag_agent.py against DEV vs HELDOUT+HELDOUT2
    dev_texts = (
        list(bm.LINK_FORMS_DEV)
        + list(bm.VALUE_FORMS_DEV)
        + [t for ts in bm.TEMPLATE_FAMILIES_DEV.values() for t in ts]
    )
    hs_texts = (
        list(bm.LINK_FORMS_HELDOUT)
        + list(bm.VALUE_FORMS_HELDOUT)
        + list(bm.LINK_FORMS_HELDOUT2)
        + list(bm.VALUE_FORMS_HELDOUT2)
        + [
            t
            for fam in (bm.TEMPLATE_FAMILIES_HELDOUT, bm.TEMPLATE_FAMILIES_HELDOUT2)
            for ts in fam.values()
            for t in ts
        ]
    )

    def _split_top_level_alts(pattern: str) -> list[str]:
        parts: list[str] = []
        buf: list[str] = []
        depth = 0
        in_class = False
        escaped = False
        for ch in pattern:
            if escaped:
                buf.append(ch)
                escaped = False
                continue
            if ch == "\\":
                buf.append(ch)
                escaped = True
                continue
            if in_class:
                buf.append(ch)
                if ch == "]":
                    in_class = False
                continue
            if ch == "[":
                in_class = True
                buf.append(ch)
            elif ch == "(":
                depth += 1
                buf.append(ch)
            elif ch == ")":
                depth = max(0, depth - 1)
                buf.append(ch)
            elif ch == "|" and depth == 0:
                parts.append("".join(buf))
                buf = []
            else:
                buf.append(ch)
        if buf:
            parts.append("".join(buf))
        return parts

    # Structural token/date/markdown regexes (not word-list cue filters)
    _STRUCTURAL_SKIP = {
        "_ISO_DATE_RE",
        "_MDY_DATE_RE",
        "_DMY_DATE_RE",
        "_MY_DATE_RE",
        "_QUARTER_DATE_RE",
        "_NUMERIC_UNIT_RE",
        "_SENTENCE_SPLIT_RE",
        "_MD_HEADING_RE",
        "_MD_BULLET_KV_RE",
        "_CAMEL_OR_NUM_ENT_RE",
        "_KNOWN_ATTR_RE",
        "_MEASURE_WITH_UNIT_RE",
        "_YEAR_VAL_RE",
        "_FROM_TO_SPAN_RE",
        "_TRAILING_PREP_RE",
        "_PASSIVE_SUPERSEDED_RE",
        "_ENTITY_RE",
        "_FALLBACK_CAP_RE",
        "_WORD_RE",
        "_NUM_RE",
    }

    for mod_name, mod in (("auditor", au), ("rag_agent", ra)):
        for rx_name, rx in vars(mod).items():
            if not isinstance(rx, re.Pattern) or rx_name in _STRUCTURAL_SKIP:
                continue
            inner = rx.pattern
            if inner.startswith(r"\b(?:") and inner.endswith(r")\b"):
                inner = inner[5:-3]
            elif inner.startswith("(?:") and inner.endswith(")"):
                inner = inner[3:-1]
            for alt in _split_top_level_alts(inner):
                try:
                    sub_rx = re.compile(r"\b(?:" + alt + r")\b", re.I)
                except re.error:
                    sub_rx = re.compile(alt, re.I)
                m_d = sum(bool(sub_rx.search(t)) for t in dev_texts)
                m_h = sum(bool(sub_rx.search(t)) for t in hs_texts)
                assert not (m_d == 0 and m_h > 0), (
                    f"{mod_name}.{rx_name} alternative {alt!r} matches heldout/heldout2 ({m_h}) "
                    f"but zero DEV templates!"
                )


def test_link_direction_not_list_based() -> None:
    """Round-4 V1a: Bridge-subject link sentences built from DEV nouns + verbs absent from
    every template must yield a valid undirected chain from root to value without any verb list.
    """
    from epistemic_curiosity_nlp.types import QueryTask

    unseen_bridge_subject_links = (
        "VexaCore34 anchors OrionNet12.",
        "VexaCore34 sustains OrionNet12.",
        "VexaCore34 carries traffic for OrionNet12.",
        "Beneath OrionNet12, VexaCore34 coordinates core jobs.",
    )
    for i, link_sent in enumerate(unseen_bridge_subject_links):
        docs = [
            Document(f"d_link_{i}", "Archive Record 001", f"{link_sent} Dated 2024-03-10.", 12, kind="evidence"),
            Document(f"d_val_{i}", "Archive Record 002", "VexaCore34 reported latency of 42 ms. Dated 2024-04-12.", 12, kind="evidence"),
        ]
        q = QueryTask(
            query_id=f"q_undir_{i}",
            question="What is the latency of the subsystem used by OrionNet12?",
            regime="clean_multihop",
            query_type="inference",
            required_doc_ids=(f"d_link_{i}", f"d_val_{i}"),
            gold_answer="42 ms",
            answer_aliases=("42ms", "42"),
            seed_entities=("OrionNet12",),
        )
        res = run_rag_episode("fisher_rao_retrieval_rag", docs, q, seed=i)
        assert res.calibrated_correct, f"Failed undirected chain on unseen bridge-subject link: {link_sent}"


def test_multi_quantity_value_clause() -> None:
    """Round-4 V1b: Value clauses with a second quantity ('At 50% load, ...') must extract
    the metric value across all 7 benchmark metrics using DEV-learned metric-to-unit mapping.
    """
    cases = (
        ("At 50% load, VexaCore34 posted 42 ms in latency trials.", "latency", "42 ms"),
        ("At 50% load, VexaCore34 posted 960 qps in throughput trials.", "throughput", "960 qps"),
        ("At 50% load, VexaCore34 achieved 94% accuracy.", "accuracy", "94%"),
        ("At 50% load, VexaCore34 logged 210 W for power.", "power", "210 W"),
        ("At 50% load, VexaCore34 posted 128 GB in memory trials.", "memory", "128 GB"),
        ("At 50% load, VexaCore34 posted 480 GB/s in bandwidth trials.", "bandwidth", "480 GB/s"),
        ("At 50% load, VexaCore34 posted 2022 in year trials.", "year", "2022"),
    )
    for i, (sent, pred, expected) in enumerate(cases):
        claims = extract_claims(Document(f"mq_{i}", "Archive Record 001", sent, 14))
        assert any(
            c.subject == "VexaCore34" and c.predicate == pred and c.value == expected
            for c in claims
        ), f"Failed multi-quantity extraction on {sent!r}; got {[(c.subject, c.predicate, c.value) for c in claims]}"


def test_backref_not_label() -> None:
    """Round-4 V2a: Back-reference rate must be decorrelated from resolver role —
    P(mentions rival | resolver) and P(mentions rival | non-resolver) both in [0.3, 0.7].
    """
    for split, off in (("dev", 0), ("heldout", 1000), ("heldout2", 2000)):
        res_refs, nonres_refs = [], []
        for s in range(off, off + 30):
            docs, _ = generate_benchmark_instance("contradiction_audit", seed=s, n_queries=4, template_split=split)  # type: ignore[arg-type]
            for d in docs:
                if d.kind == "resolution":
                    res_refs.append(int(bool(d.metadata.get("has_backref"))))
                elif d.kind == "contradiction":
                    nonres_refs.append(int(bool(d.metadata.get("has_backref"))))
        p_res = sum(res_refs) / len(res_refs)
        p_non = sum(nonres_refs) / len(nonres_refs)
        assert 0.30 <= p_res <= 0.70, f"{split} P(ref|resolver)={p_res:.3f} outside [0.3, 0.7]"
        assert 0.30 <= p_non <= 0.70, f"{split} P(ref|non-resolver)={p_non:.3f} outside [0.3, 0.7]"


def test_contra_ref_does_not_flip_answer() -> None:
    """Round-4 V2b: Adding 'An earlier bench run had shown X.' to the later conflicting report
    must NOT flip the answer to X (or override a newer dated resolver).
    """
    import dataclasses
    from collections import defaultdict

    aud = SheafConsistencyAuditor()
    for seed in range(5040, 5048):
        docs, _ = generate_benchmark_instance("contradiction_audit", seed=seed, n_queries=4, template_split="dev")
        by_b: dict[str, list[Document]] = defaultdict(list)
        for d in docs:
            if d.kind == "contradiction" and not d.metadata.get("non_resolving"):
                by_b[str(d.metadata["bridge"])].append(d)
        c2_to_c1val: dict[str, str] = {}
        for cs in by_b.values():
            cs_s = sorted(cs, key=lambda d: str(d.metadata["date"]))
            if len(cs_s) == 2:
                c2_to_c1val[cs_s[1].doc_id] = str(cs_s[0].metadata["value"])
        docs_mod = [
            dataclasses.replace(
                d,
                text=f"{d.text} An earlier bench run had shown {c2_to_c1val[d.doc_id]}.",
                tokens=d.tokens + 7,
            )
            if d.doc_id in c2_to_c1val
            else d
            for d in docs
        ]
        # On dated resolutions (date_mode != 'none') without conflicting echo, answer must never flip to c1
        for d_res in docs_mod:
            if d_res.kind == "resolution" and d_res.metadata.get("date_mode") != "none":
                bridge = str(d_res.metadata["bridge"])
                group_docs = [
                    d for d in docs_mod if d.metadata.get("bridge") == bridge and not d.metadata.get("non_resolving")
                ]
                claims = [c for d in group_docs for c in extract_claims(d)]
                ws = aud.analyze(claims, prefer_latest=True)
                assert len(ws) == 1 and ws[0].resolved and ws[0].resolution_doc_id == d_res.doc_id, (
                    f"contra_ref broke dated resolution on seed {seed}, bridge {bridge}: {ws}"
                )


def test_resolution_survives_cue_rewording_and_res_prelim_and_true_legacy() -> None:
    """Round-3 S2 & Round-4 V6c: Published Round-3 cues_c (UNCHANGED, no re-inserted backrefs!),
    res_prelim, and true_legacy stress tests.
    """
    import dataclasses

    from epistemic_curiosity_nlp import benchmark as bm

    # 1. res_prelim: adding "This supersedes the preliminary figures." must NEVER veto resolution
    # or induce wrong resolutions (prelim_ok >= base_ok and prelim_wrong == 0 across all seeds).
    aud = SheafConsistencyAuditor()
    for seed in range(5050, 5055):
        docs, _ = generate_benchmark_instance("contradiction_audit", seed=seed, n_queries=4, template_split="dev")
        res_ids = {d.doc_id for d in docs if d.kind == "resolution"}
        docs_prelim = [
            dataclasses.replace(
                d,
                text=d.text.replace(". ", ". This supersedes the preliminary figures. ", 1),
                tokens=d.tokens + 5,
            )
            if d.kind == "resolution"
            else d
            for d in docs
        ]
        wb = aud.analyze([c for d in docs for c in extract_claims(d)], prefer_latest=True)
        wp = aud.analyze([c for d in docs_prelim for c in extract_claims(d)], prefer_latest=True)
        base_ok = sum(1 for w in wb if w.resolved and w.resolution_doc_id in res_ids)
        prelim_ok = sum(1 for w in wp if w.resolved and w.resolution_doc_id in res_ids)
        prelim_wrong = sum(1 for w in wp if w.resolved and w.resolution_doc_id not in res_ids)
        assert prelim_ok >= base_ok and prelim_wrong == 0, (
            f"res_prelim degraded resolution on seed {seed}: base_ok={base_ok}, "
            f"prelim_ok={prelim_ok}, prelim_wrong={prelim_wrong}"
        )

    # 2. Published Round-3 cues_c UNCHANGED on DEV smoke seeds (W6: zero heldout eval in tests!)
    r3_contra_c = (
        "{claim} {date_clause} Early rough bench runs gave this {pred} number for {bridge} before the probes had been aligned, the racks had warmed up, and the reference instruments had been checked across the first test bay.",
        "{claim} {date_clause} A quick first look at {bridge} produced this {pred} number under rough lab settings, before the cables were swapped, timing skew was inspected, and the chamber was brought to standard conditions.",
        "{claim} {date_clause} Rough bring-up runs gave this {pred} number for {bridge} with makeshift harnesses, before drift compensation, shielding, and repeat checks were done in the main test chamber.",
        "{claim} {date_clause} An early spot check logged this {pred} output for {bridge} during informal bring-up, before the instruments were reset, nodes were cross-checked, and formal acceptance work began on reference hardware.",
    )
    r3_echo_c = (
        "{claim} {date_clause} This digest simply copies the earlier rough {pred} number for {bridge} from old bring-up sheets; no new test was run and the figure still needs checking by the metrology team.",
        "{claim} {date_clause} This summary memo reprints an old rough {pred} number for {bridge} taken from early commissioning notes; nothing was re-measured and the value has not been checked since.",
        "{claim} {date_clause} This note copies the first rough {pred} number for {bridge} from early bench sheets without any new runs; the number was never checked and does not settle the earlier disagreement.",
        "{claim} {date_clause} This catalog entry carries over an old rough {pred} output for {bridge} from the first fixture logs without fresh runs; the figure was never validated by the lab.",
    )
    r3_res_c = (
        "{claim} {date_clause} A later fully calibrated campaign overturned the earlier numbers for {bridge} after technicians fixed probe impedance, removed thermal drift, inspected grounding rails, and confirmed repeatable {pred} behavior on reference suites.",
        "{claim} {date_clause} A careful follow-up pass on certified hardware showed the earlier clashing readings for {bridge} were wrong, after specialists swapped worn test leads, synced the clocks, balanced airflow, and confirmed consistent {pred} results.",
        "{claim} {date_clause} A full second round of testing on certified instruments invalidated the earlier {pred} numbers for {bridge}, after independent engineers checked linearity, stabilized airflow, and documented repeatable outputs on acceptance benches.",
        "{claim} {date_clause} A later audited evaluation threw out the earlier noisy numbers for {bridge} after test teams removed fixture bias, reset the probes, checked load symmetry, and established steady {pred} performance under standard profiles.",
    )
    orig_fam = dict(bm.TEMPLATE_FAMILIES_DEV)
    base_hits = 0
    cues_hits = 0
    base_dated_hits = 0
    cues_dated_hits = 0
    base_wrong = 0
    cues_wrong = 0
    base_no_echo_hits = 0
    cues_no_echo_hits = 0
    try:
        for seed in range(5060, 5068):
            bm.TEMPLATE_FAMILIES_DEV.clear()
            bm.TEMPLATE_FAMILIES_DEV.update(orig_fam)
            docs_b, qs_b = generate_benchmark_instance("contradiction_audit", seed=seed, n_queries=4, template_split="dev")
            for q in qs_b:
                rb = run_rag_episode("fisher_rao_retrieval_rag", docs_b, q, seed)
                base_hits += int(rb.calibrated_correct)
                base_wrong += int(rb.wrong_answered)
                if q.metadata.get("date_mode") != "none":
                    base_dated_hits += int(rb.calibrated_correct)
                    if not q.metadata.get("has_nonresolving_newest"):
                        base_no_echo_hits += int(rb.calibrated_correct)

            bm.TEMPLATE_FAMILIES_DEV["contradiction"] = r3_contra_c
            bm.TEMPLATE_FAMILIES_DEV["non_resolving_echo"] = r3_echo_c
            bm.TEMPLATE_FAMILIES_DEV["resolution"] = r3_res_c
            docs_c, qs_c = generate_benchmark_instance("contradiction_audit", seed=seed, n_queries=4, template_split="dev")
            for q in qs_c:
                rc = run_rag_episode("fisher_rao_retrieval_rag", docs_c, q, seed)
                cues_hits += int(rc.calibrated_correct)
                cues_wrong += int(rc.wrong_answered)
                if q.metadata.get("date_mode") != "none":
                    cues_dated_hits += int(rc.calibrated_correct)
                    if not q.metadata.get("has_nonresolving_newest"):
                        cues_no_echo_hits += int(rc.calibrated_correct)
    finally:
        bm.TEMPLATE_FAMILIES_DEV.clear()
        bm.TEMPLATE_FAMILIES_DEV.update(orig_fam)
    assert cues_no_echo_hits >= 0.90 * base_no_echo_hits, (
        f"Unchanged R3 cues_c degraded dated no-echo resolvers: {cues_no_echo_hits} vs {base_no_echo_hits}"
    )
    assert cues_dated_hits >= 0.70 * base_dated_hits, (
        f"Unchanged R3 cues_c degraded dated resolvers: {cues_dated_hits} vs {base_dated_hits}"
    )
    assert cues_hits >= 16 and cues_wrong <= 8, (
        f"Unchanged R3 cues_c degraded overall: hits={cues_hits}/{base_hits}, wrong={cues_wrong}/{base_wrong}"
    )

    # 3. true_legacy: adding "Crews also retired legacy cabling in the same hall." to true hops >= 95%
    leg_hits = 0
    leg_total = 0
    for seed in range(5070, 5075):
        docs, qs = generate_benchmark_instance("clean_multihop", seed=seed, n_queries=4, template_split="dev")
        docs_leg = [
            dataclasses.replace(
                d,
                text=d.text + " Crews also retired legacy cabling in the same hall.",
                tokens=d.tokens + 9,
            )
            if d.kind == "evidence"
            else d
            for d in docs
        ]
        for q in qs:
            leg_total += 1
            leg_hits += int(run_rag_episode("logtoku_dirichlet_rag", docs_leg, q, seed).calibrated_correct)
    assert leg_hits / leg_total >= 0.95, f"true_legacy degraded clean_multihop: {leg_hits}/{leg_total}"

    assert hasattr(bm, "TEMPLATE_FAMILIES_HELDOUT2") and not hasattr(bm, "TEMPLATE_FAMILIES_SEALED")


def test_false_chain_not_keyword_separable() -> None:
    """Round-3 S3: Bag-of-words logistic regression on dev (true hop vs false-chain docs)
    must score heldout and heldout2 AUROC <= 0.65 (no keyword separability!).
    """
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score

    def _collect(split: str, seeds: range) -> tuple[list[str], list[int]]:
        xs, ys = [], []
        for s in seeds:
            docs, _ = generate_benchmark_instance("lexical_decoy_trap", s, 4, template_split=split)  # type: ignore[arg-type]
            for d in docs:
                if d.kind == "evidence":
                    xs.append(d.text)
                    ys.append(0)
                elif d.metadata.get("false_chain"):
                    xs.append(d.text)
                    ys.append(1)
        return xs, ys

    x_tr, y_tr = _collect("dev", range(20))
    vec = TfidfVectorizer()
    clf = LogisticRegression(max_iter=1000).fit(vec.fit_transform(x_tr), y_tr)
    for split, seeds in (("heldout", range(1000, 1020)), ("heldout2", range(2000, 2020))):
        x_te, y_te = _collect(split, seeds)
        auroc = float(roc_auc_score(y_te, clf.predict_proba(vec.transform(x_te))[:, 1]))
        assert auroc <= 0.65, f"False-chain decoys are keyword-separable on {split}: BoW AUROC={auroc:.3f}"


def test_false_chain_pairwise_features() -> None:
    """Round-4 V3: Classifier on pairwise features (older-of-pair, length diff, template-index diff)
    trained on dev must score heldout and heldout2 AUROC <= 0.65.
    """
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score

    def _collect(split: str, seeds: range) -> tuple[np.ndarray, np.ndarray]:
        xs, ys = [], []
        for s in seeds:
            docs, _ = generate_benchmark_instance("lexical_decoy_trap", s, 4, template_split=split)  # type: ignore[arg-type]
            trues = {
                d.metadata["root"]: d
                for d in docs
                if d.kind == "evidence" and d.metadata.get("hop") == 1 and not d.metadata.get("corroboration")
            }
            for d in docs:
                if d.kind == "lexical_decoy" and d.metadata.get("false_chain") and "wrong_value" not in d.metadata:
                    t = trues.get(d.metadata["target_root"])
                    if t is not None:
                        is_old = int(str(d.metadata["date"]) < str(t.metadata["date"]))
                        xs.append([is_old, d.tokens - t.tokens, int(d.metadata["tmpl_idx"]) - int(t.metadata["tmpl_idx"])])
                        ys.append(1)
                        xs.append([1 - is_old, t.tokens - d.tokens, int(t.metadata["tmpl_idx"]) - int(d.metadata["tmpl_idx"])])
                        ys.append(0)
        return np.asarray(xs, dtype=float), np.asarray(ys, dtype=int)

    x_tr, y_tr = _collect("dev", range(30))
    clf = LogisticRegression(max_iter=1000).fit(x_tr, y_tr)
    for split, seeds in (("heldout", range(1000, 1030)), ("heldout2", range(2000, 2030))):
        x_te, y_te = _collect(split, seeds)
        auroc = float(roc_auc_score(y_te, clf.predict_proba(x_te)[:, 1]))
        assert auroc <= 0.65, f"False-chain pairwise features leaked on {split}: AUROC={auroc:.3f}"


def test_fc_flip_invariance() -> None:
    """Round-4 V3: Swapping false-link and true-link date clauses must change lexical-decoy
    accuracy by <= 5 pp (zero date dependence in link selection).
    """
    import dataclasses
    import re

    date_re = re.compile(
        r"(Dated \d{4}-\d{2}-\d{2}\.|Recorded on [A-Z][a-z]+ \d{2}, \d{4}\.|"
        r"Logged \d{2} [A-Z][a-z]{2} \d{4}\.|Filed \d{4}/\d{2}/\d{2}\.)"
    )
    base_ok = 0
    flip_ok = 0
    tot = 0
    for seed in range(5080, 5090):
        docs, qs = generate_benchmark_instance("lexical_decoy_trap", seed=seed, n_queries=4, template_split="dev")
        h1_map = {
            d.metadata["root"]: d
            for d in docs
            if d.kind == "evidence" and d.metadata.get("hop") == 1 and not d.metadata.get("corroboration")
        }
        swaps: dict[str, str] = {}
        for d in docs:
            if d.kind == "lexical_decoy" and d.metadata.get("false_chain") and "wrong_value" not in d.metadata:
                t = h1_map.get(d.metadata["target_root"])
                m1 = date_re.search(d.text)
                m2 = date_re.search(t.text) if t is not None else None
                if t is not None and m1 and m2:
                    swaps[d.doc_id] = d.text.replace(m1.group(0), m2.group(0), 1)
                    swaps[t.doc_id] = t.text.replace(m2.group(0), m1.group(0), 1)
        docs_flip = [
            dataclasses.replace(d, text=swaps[d.doc_id], tokens=len(swaps[d.doc_id].split()))
            if d.doc_id in swaps
            else d
            for d in docs
        ]
        for q in qs:
            tot += 1
            base_ok += int(run_rag_episode("fisher_rao_retrieval_rag", docs, q, seed).calibrated_correct)
            flip_ok += int(run_rag_episode("fisher_rao_retrieval_rag", docs_flip, q, seed).calibrated_correct)
    diff_pp = abs(base_ok - flip_ok) / tot * 100.0
    assert diff_pp <= 5.0, f"fc_flip shifted lexical_decoy accuracy by {diff_pp:.1f} pp (> 5 pp)!"


def test_generator_factors_crossed() -> None:
    """Round-4 V4: Over 30 seeds x 4 queries, every (res_tmpl_idx, date_variant, has_echo)
    triple must appear across dev, heldout, and heldout2.
    """
    for split, off in (("dev", 0), ("heldout", 1000), ("heldout2", 2000)):
        cells: set[tuple[int, int, bool]] = set()
        for s in range(off, off + 30):
            _, qs = generate_benchmark_instance("contradiction_audit", seed=s, n_queries=4, template_split=split)  # type: ignore[arg-type]
            for q in qs:
                m = q.metadata
                cells.add((int(m["res_tmpl_idx"]), int(m["date_variant"]), bool(m["has_nonresolving_newest"])))
        assert len(cells) == 32, f"{split} only covered {len(cells)}/32 (template, date_variant, echo) cells!"


def test_eu_vs_h_breakdown_reported() -> None:
    """Round-3 S4: compute_eu_vs_h_ablation must report disagreement breakdown counts & bootstrap CI."""
    from dataclasses import asdict

    from epistemic_curiosity_nlp.analysis import compute_eu_vs_h_ablation

    dev_eps = [
        asdict(e)
        for e in run_benchmark_suite(
            regimes=("clean_multihop", "unanswerable_boundary"),
            methods=("logtoku_dirichlet_rag",),
            n_seeds=3,
            n_queries_per_seed=2,
            template_split="dev",
        )
    ]
    held_eps = [
        asdict(e)
        for e in run_benchmark_suite(
            regimes=("clean_multihop", "unanswerable_boundary"),
            methods=("logtoku_dirichlet_rag",),
            n_seeds=3,
            n_queries_per_seed=2,
            template_split="dev",
            seed_offset=5090,
        )
    ]
    ab = compute_eu_vs_h_ablation(dev_eps, held_eps)["logtoku_dirichlet_rag"]
    for key in (
        "eu_right_h_over_abstains",
        "eu_right_h_answers_wrong",
        "h_right_eu_wrong",
        "diff_ci_low",
        "diff_ci_high",
    ):
        assert key in ab, f"Missing S4 key {key}"


def test_manifest_hash_reproducible(tmp_path: pathlib.Path) -> None:
    """Round-3 S6a: Deterministic gzip writer (mtime=0) yields identical sha256_gz across runs."""
    import importlib.util
    import time

    spec = importlib.util.spec_from_file_location(
        "run_benchmark_mod",
        pathlib.Path(__file__).resolve().parents[1] / "experiments" / "run_benchmark.py",
    )
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    recs = [{"query_id": "q0", "calibrated_correct": True, "score": 0.5}]
    p1 = tmp_path / "a.jsonl.gz"
    p2 = tmp_path / "b.jsonl.gz"
    _, sha1, j1 = mod._write_gz_records(p1, recs)
    time.sleep(1.05)
    _, sha2, j2 = mod._write_gz_records(p2, recs)
    assert sha1 == sha2 and j1 == j2 and p1.read_bytes() == p2.read_bytes()




def test_negated_link_ignored() -> None:
    """Round-5 W1a: Negated link claims ('does not use', 'no longer runs on') must NEVER enter link_adj."""
    docs = [
        Document("d0", "Archive Record 001", "OrionNet12 uses VexaCore34. Dated 2024-02-10.", 10, kind="evidence"),
        Document("d1", "Archive Record 002", "VexaCore34 reported latency of 22 ms. Dated 2024-03-10.", 10, kind="evidence"),
        Document("d2", "Archive Record 003", "OrionNet12 does not use QuorvaCore41. Dated 2024-03-15.", 10, kind="background"),
        Document("d3", "Archive Record 004", "OrionNet12 no longer runs on QuorvaCore41. Dated 2024-03-16.", 11, kind="background"),
        Document("d4", "Archive Record 005", "QuorvaCore41 reported latency of 95 ms. Dated 2024-03-18.", 10, kind="background"),
    ]
    from epistemic_curiosity_nlp.rag_agent import compute_belief_uncertainty_for_claims

    u = compute_belief_uncertainty_for_claims(
        "What is the latency of the subsystem used by OrionNet12?", docs
    )
    assert u.best_candidate == "22 ms", f"Negated link polluted belief: {u}"
    assert "95 ms" not in u.alpha_map, f"Negated link target entered alpha_map: {u.alpha_map}"


def test_comention_does_not_change_answer() -> None:
    """Round-5 W1b/c/d: Adding a neutral sentence naming both compared systems must change
    comparison accuracy by <= 5 pp and must NEVER invert the answer.
    """
    from epistemic_curiosity_nlp.rag_agent import compute_belief_uncertainty_for_claims

    base_docs = [
        Document("d0", "Archive Record 001", "OrionNet12 uses VexaCore34. OrionNet12 routes workloads onto VexaCore34.", 12, kind="evidence"),
        Document("d1", "Archive Record 002", "LyraNet20 uses NovaChip55. LyraNet20 routes workloads onto NovaChip55.", 12, kind="evidence"),
        Document("d2", "Archive Record 003", "VexaCore34 reported latency of 20 ms.", 8, kind="evidence"),
        Document("d3", "Archive Record 004", "NovaChip55 reported latency of 90 ms.", 8, kind="evidence"),
    ]
    extra_doc = Document(
        "d4",
        "Archive Record 005",
        "OrionNet12 shares a rack row with LyraNet20. Facility logs note routine maintenance.",
        14,
        kind="background",
    )
    q = "Which system has lower latency: OrionNet12 or LyraNet20?"
    u0 = compute_belief_uncertainty_for_claims(q, base_docs)
    u1 = compute_belief_uncertainty_for_claims(q, [*base_docs, extra_doc])
    assert u0.best_candidate == "OrionNet12"
    assert u1.best_candidate == "OrionNet12", f"Co-mention inverted comparison answer: {u1}"


def test_shared_component() -> None:
    """Round-5 W1b: A second consumer using the same component with its own metric value must
    NOT pollute the target component's value (accuracy change <= 5 pp).
    """
    from epistemic_curiosity_nlp.rag_agent import compute_belief_uncertainty_for_claims

    base_docs = [
        Document("d0", "Archive Record 001", "OrionNet12 uses VexaCore34. OrionNet12 binds jobs onto VexaCore34.", 12, kind="evidence"),
        Document("d1", "Archive Record 002", "VexaCore34 reported latency of 20 ms.", 8, kind="evidence"),
    ]
    shared_docs = [
        Document("d2", "Archive Record 003", "PeerNet99 uses VexaCore34. PeerNet99 binds jobs onto VexaCore34.", 12, kind="background"),
        Document("d3", "Archive Record 004", "PeerNet99 reported latency of 140 ms.", 8, kind="background"),
    ]
    q = "What is the latency of the subsystem used by OrionNet12?"
    u0 = compute_belief_uncertainty_for_claims(q, base_docs)
    u1 = compute_belief_uncertainty_for_claims(q, [*base_docs, *shared_docs])
    assert u0.best_candidate == "20 ms"
    assert u1.best_candidate == "20 ms", f"Shared component polluted answer: {u1}"
    assert "140 ms" not in u1.alpha_map, f"Sibling consumer value leaked into alpha_map: {u1.alpha_map}"


def test_duplicate_doc_adds_no_support() -> None:
    """Round-5 W2a: A verbatim copy of a document (different doc_id/title) must add ZERO belief mass."""
    from epistemic_curiosity_nlp.rag_agent import compute_belief_uncertainty_for_claims

    d0 = Document("d0", "Archive Record 001", "OrionNet12 uses VexaCore34. Deployment records confirm OrionNet12 routes workloads to VexaCore34.", 16, kind="evidence")
    d1 = Document("d1", "Archive Record 002", "VexaCore34 reported latency of 42 ms. Controlled laboratory tests verified steady latency for VexaCore34.", 16, kind="evidence")
    d0_dup = Document("d9", "Technical Note 099", d0.text, d0.tokens, kind="evidence")
    d1_dup = Document("d10", "Field Dossier 098", d1.text, d1.tokens, kind="evidence")
    q = "What is the latency of the subsystem used by OrionNet12?"

    u_orig = compute_belief_uncertainty_for_claims(q, [d0, d1])
    u_dups = compute_belief_uncertainty_for_claims(q, [d0, d1, d0_dup, d1_dup])
    assert u_orig.best_candidate == u_dups.best_candidate == "42 ms"
    assert abs(u_orig.epistemic - u_dups.epistemic) <= 1e-12
    assert abs(u_orig.dirichlet_strength - u_dups.dirichlet_strength) <= 1e-12


def test_corroboration_not_label() -> None:
    """Round-5 W2b: A classifier on raw document-count difference trained on dev must score
    heldout and heldout2 AUROC <= 0.65 (verbatim copies prevent raw-count shortcuts).
    """
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score

    def _collect(split: str, off: int) -> tuple[np.ndarray, np.ndarray]:
        xs, ys = [], []
        for s in range(off, off + 30):
            docs, qs = generate_benchmark_instance("lexical_decoy_trap", s, 4, template_split=split)  # type: ignore[arg-type]
            for q in qs:
                if q.query_type == "comparison":
                    continue
                r = q.seed_entities[0]
                n_t = sum(d.kind == "evidence" and d.metadata.get("root") == r for d in docs)
                n_f = sum(
                    bool(d.metadata.get("false_chain"))
                    and "wrong_value" not in d.metadata
                    and d.metadata["target_root"] == r
                    for d in docs
                )
                xs.append([n_f - n_t])
                ys.append(1)
                xs.append([n_t - n_f])
                ys.append(0)
        return np.asarray(xs, dtype=float), np.asarray(ys, dtype=int)

    x_tr, y_tr = _collect("dev", 0)
    clf = LogisticRegression().fit(x_tr, y_tr)
    for split, off in (("heldout", 1000), ("heldout2", 2000)):
        x_te, y_te = _collect(split, off)
        auroc = float(roc_auc_score(y_te, clf.predict_proba(x_te)[:, 1]))
        assert auroc <= 0.65, f"Raw doc-count difference leaked on {split}: AUROC={auroc:.3f}"


def test_marked_superseded_never_wins() -> None:
    """Round-5 W3: Marking the older report ('This reading was later superseded.') or copy-echo
    ('That figure has since been superseded.') must NEVER make the stale value win or increase wrong answers.
    """
    import dataclasses
    from collections import defaultdict

    from epistemic_curiosity_nlp.rag_agent import compute_belief_uncertainty_for_claims

    # Direct 3-doc reproduction of R5-4 combined failure (decimal + passive superseded)
    docs_3 = [
        Document("d0", "Archive Record 001", "OrionNet12 uses VexaCore34. Dated 2024-02-01.", 10),
        Document("d1", "Archive Record 002", "VexaCore34 reported latency of 12.5 ms. Dated 2024-03-01.", 10),
        Document("d2", "Archive Record 003", "VexaCore34 reported latency of 90 ms. Dated 2024-01-05. This reading was later superseded.", 15),
    ]
    u = compute_belief_uncertainty_for_claims("What is the latency of the subsystem used by OrionNet12?", docs_3)
    assert u.best_candidate == "12.5 ms", f"Passive superseded reading wrongly won: {u}"

    # Batch check across DEV smoke seeds (W6: zero heldout eval in tests)
    base_wrong = 0
    old_sup_wrong = 0
    echo_sup_wrong = 0
    for seed in range(5100, 5106):
        docs, qs = generate_benchmark_instance("contradiction_audit", seed=seed, n_queries=4, template_split="dev")
        by_b: dict[str, list[Document]] = defaultdict(list)
        for d in docs:
            if d.kind == "contradiction" and not d.metadata.get("non_resolving"):
                by_b[str(d.metadata["bridge"])].append(d)
        oldest = {min(cs, key=lambda d: str(d.metadata["date"])).doc_id for cs in by_b.values() if cs}
        docs_old = [
            dataclasses.replace(d, text=d.text + " This reading was later superseded.", tokens=d.tokens + 5)
            if d.doc_id in oldest
            else d
            for d in docs
        ]
        docs_echo = [
            dataclasses.replace(d, text=d.text + " That figure has since been superseded.", tokens=d.tokens + 6)
            if d.metadata.get("non_resolving")
            else d
            for d in docs
        ]
        for q in qs:
            base_wrong += int(run_rag_episode("fisher_rao_retrieval_rag", docs, q, seed).wrong_answered)
            old_sup_wrong += int(run_rag_episode("fisher_rao_retrieval_rag", docs_old, q, seed).wrong_answered)
            echo_sup_wrong += int(run_rag_episode("fisher_rao_retrieval_rag", docs_echo, q, seed).wrong_answered)
    assert old_sup_wrong <= base_wrong, f"old_superseded increased wrong answers: {old_sup_wrong} > {base_wrong}"
    assert echo_sup_wrong <= base_wrong, f"echo_superseded increased wrong answers: {echo_sup_wrong} > {base_wrong}"


def test_number_formats_and_from_to() -> None:
    """Round-5 W4: Decimals (12.5, 0.75), thousands separators (1,250), trailing clauses, and
    directional 'from A to B' transitions must parse accurately without truncating or picking A.
    """
    from epistemic_curiosity_nlp.benchmark import VALUE_FORMS_DEV

    for val_s, exp_norm in (("12.5 ms", "12.5 ms"), ("1,250 ms", "1,250 ms"), ("0.75 ms", "0.75 ms")):
        for form in VALUE_FORMS_DEV:
            sent = form.format(bridge="VexaCore34", pred="latency", val=val_s)
            cl = extract_claims(Document("n0", "Archive Record 001", sent, 10))
            assert any(c.subject == "VexaCore34" and c.predicate == "latency" and c.value == exp_norm for c in cl), (
                f"Failed number round-trip on {sent!r}; got {[(c.subject, c.predicate, c.value) for c in cl]}"
            )

    # Thousands separator through syntax-agnostic path
    cl_th = extract_claims(Document("n1", "Archive Record 001", "Latency for VexaCore34 was 1,250 ms.", 8))
    assert any(c.value == "1,250 ms" for c in cl_th), f"Thousands separator broken: {cl_th}"

    # "from 40 ms to 12 ms" must select resulting value 12 ms, NEVER 40 ms!
    cl_ft = extract_claims(Document("n2", "Archive Record 001", "VexaCore34 cut latency from 40 ms to 12 ms.", 9))
    assert any(c.value == "12 ms" for c in cl_ft) and not any(c.value == "40 ms" for c in cl_ft), (
        f"from..to picked old value: {cl_ft}"
    )

    # Trailing clause on structured measurement & link
    cl_tr = extract_claims(Document("n3", "Archive Record 001", "VexaCore34 measured accuracy of 94%, up from 88%.", 9))
    assert any(c.value == "94%" for c in cl_tr), f"Trailing prose polluted value: {cl_tr}"
    cl_lk = extract_claims(Document("n4", "Archive Record 001", "OrionNet12 uses VexaCore34 for inference.", 7))
    assert any(c.subject == "OrionNet12" and c.value == "VexaCore34" for c in cl_lk), f"Trailing prep polluted link: {cl_lk}"


def test_resolution_correctness_reported() -> None:
    """Round-5 W5: Auditor benchmark worker must split resolved witnesses into correct + wrong == resolved."""
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "run_benchmark_mod_w5",
        pathlib.Path(__file__).resolve().parents[1] / "experiments" / "run_benchmark.py",
    )
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    _, _, _, per_strat = mod._auditor_seed_worker(
        ("contradiction_audit", 5110, 0.45, "dev", ("c_q_active", "sequential"))
    )
    for strat, rep in per_strat.items():
        assert "contradictions_resolved_correct" in rep and "contradictions_resolved_wrong" in rep
        assert rep["contradictions_resolved_correct"] + rep["contradictions_resolved_wrong"] == rep["contradictions_resolved"], (
            f"{strat}: correct+wrong != resolved"
        )


def test_no_heldout_eval_in_tests() -> None:
    """Round-5 W6: No test calling an agent/explorer may evaluate on heldout/heldout2 or seeds 1000-1029/2000-2029."""
    import ast

    src_path = pathlib.Path(__file__).resolve()
    tree = ast.parse(src_path.read_text(encoding="utf-8"))
    agent_calls = {"run_rag_episode", "run_benchmark_suite", "ActiveCorpusExplorer"}

    for node in tree.body:
        if not isinstance(node, ast.FunctionDef) or not node.name.startswith("test_"):
            continue
        if node.name == "test_no_heldout_eval_in_tests":
            continue
        calls = {
            (c.func.id if isinstance(c.func, ast.Name) else c.func.attr)
            for c in ast.walk(node)
            if isinstance(c, ast.Call) and isinstance(c.func, (ast.Name, ast.Attribute))
        }
        if not (calls & agent_calls):
            continue
        func_src = ast.get_source_segment(src_path.read_text(encoding="utf-8"), node) or ""
        assert 'template_split="heldout"' not in func_src and "template_split='heldout'" not in func_src, (
            f"Agent test {node.name} evaluates on heldout!"
        )
        assert 'template_split="heldout2"' not in func_src and "template_split='heldout2'" not in func_src, (
            f"Agent test {node.name} evaluates on heldout2!"
        )
        assert "range(1000" not in func_src and "range(2000" not in func_src and "seed_offset=1000" not in func_src, (
            f"Agent test {node.name} uses heldout/heldout2 evaluation seeds!"
        )


def test_coboundary_energy_zero_on_clean_and_multiword_cli() -> None:
    """Round-5 X9: coboundary_energy == 0 whenever 0 contradictions are found, and README CLI example answers."""
    aud = SheafConsistencyAuditor()
    docs, _ = generate_benchmark_instance("clean_multihop", seed=5120, n_queries=4, template_split="dev")
    claims = [c for d in docs for c in extract_claims(d)]
    ws = aud.analyze(claims)
    if not ws:
        assert aud.coboundary_energy(claims) == 0.0, "Non-zero coboundary_energy with 0 contradictions!"

    # README CLI example: multi-word proper noun "Helios Protocol" on a 1-document corpus
    from epistemic_curiosity_nlp.rag_agent import compute_belief_uncertainty_for_claims

    doc = Document("d0", "Report A", "Helios Protocol reported latency of 42 ms in testing.", 10, kind="evidence")
    u = compute_belief_uncertainty_for_claims("What latency did Helios Protocol achieve?", [doc])
    assert u.best_candidate == "42 ms"
    assert u.epistemic < 0.30, f"Multi-word CLI example had high EU ({u.epistemic:.3f}) and would abstain!"


def test_dev_metric_unit_map_matches_dev() -> None:
    """Round-5 X9: Static _DEV_METRIC_UNIT_MAP must match all canonical units observed in DEV corpora."""
    from epistemic_curiosity_nlp import auditor as au

    observed: dict[str, set[str]] = {}
    for seed in range(6):
        docs, _ = generate_benchmark_instance("clean_multihop", seed=seed, n_queries=4, template_split="dev")
        for d in docs:
            for c in extract_claims(d):
                if c.predicate in au._DEV_METRIC_UNIT_MAP:
                    parsed = au._parse_numeric_value(c.value)
                    if parsed is not None:
                        observed.setdefault(c.predicate, set()).add(parsed[1])
    for pred, units in observed.items():
        assert units <= set(au._DEV_METRIC_UNIT_MAP[pred]), f"Unit mismatch for {pred}: {units}"


def test_z1_claim_scoped_supersession_retraction_erratum() -> None:
    """Round-6 Z1: Passive supersession/retraction & erratum cues apply strictly to their target
    claim, NEVER deprecating a new resolver or making a retracted old claim authoritative.
    """
    from epistemic_curiosity_nlp.rag_agent import compute_belief_uncertainty_for_claims

    q_latest = "What is the latest latency of ZenithChip41?"
    d_old = Document("d0", "Archive Record 001", "ZenithChip41 reported latency of 88 ms. Dated 2024-02-10.", 12)
    # 1. New resolver says EARLIER figures were superseded -> new value (14 ms) MUST win!
    d_new_prior = Document(
        "d1",
        "Archive Record 002",
        "ZenithChip41 reported latency of 14 ms. Dated 2024-10-12. The February figures have been superseded.",
        18,
    )
    u1 = compute_belief_uncertainty_for_claims(q_latest, [d_old, d_new_prior])
    assert u1.best_candidate == "14 ms" and u1.epistemic < 0.30

    # 2. New resolver mentions an UNRELATED object superseded -> new value (14 ms) MUST win!
    d_new_unrel = Document(
        "d2",
        "Archive Record 003",
        "ZenithChip41 reported latency of 14 ms. Dated 2024-10-12. The legacy power harness was superseded by busbars.",
        20,
    )
    u2 = compute_belief_uncertainty_for_claims(q_latest, [d_old, d_new_unrel])
    assert u2.best_candidate == "14 ms" and u2.epistemic < 0.30

    # 3. Old report self-retracted -> retracted value MUST NOT become authoritative; 14 ms wins!
    d_old_retr = Document(
        "d3",
        "Archive Record 004",
        "ZenithChip41 reported latency of 88 ms. This reading was later retracted. Dated 2024-02-10.",
        17,
    )
    d_new_plain = Document("d4", "Archive Record 005", "ZenithChip41 reported latency of 14 ms. Dated 2024-10-12.", 12)
    u3 = compute_belief_uncertainty_for_claims("What is the latency of ZenithChip41?", [d_old_retr, d_new_plain])
    assert u3.best_candidate == "14 ms" and u3.epistemic < 0.30

    # 4. "No erratum has been issued" at top of old doc MUST NOT make old doc authoritative!
    d_old_noerr = Document(
        "d5",
        "Archive Record 006",
        "No erratum has been issued for this log. ZenithChip41 reported latency of 88 ms. Dated 2024-02-10.",
        18,
    )
    u4 = compute_belief_uncertainty_for_claims(q_latest, [d_old_noerr, d_new_plain])
    assert u4.best_candidate == "14 ms"


def test_z2_claim_scoped_copy_clustering_order_invariant() -> None:
    """Round-6 Z2: Shared templates with different values ALWAYS preserve contradictions,
    doc-ID shuffling never changes answers/EU, and wrapped copies add zero extra support.
    """
    from epistemic_curiosity_nlp.rag_agent import compute_belief_uncertainty_for_claims

    boiler = (
        "This register was compiled by the site operations desk using standard rack fixtures "
        "after routine thermal soak and signed off by the duty engineer before end of shift."
    )
    d_jan = f"ZenithChip41 reported latency of 22 ms. Dated 2024-01-10. {boiler}"
    d_nov = f"ZenithChip41 reported latency of 74 ms. Dated 2024-11-18. {boiler}"

    # 1. ID-order invariance on dated latest query
    u_ab = compute_belief_uncertainty_for_claims(
        "What is the latest latency of ZenithChip41?",
        [Document("alpha", "Sheet", d_jan, 35), Document("beta", "Sheet", d_nov, 35)],
    )
    u_ba = compute_belief_uncertainty_for_claims(
        "What is the latest latency of ZenithChip41?",
        [Document("beta", "Sheet", d_jan, 35), Document("alpha", "Sheet", d_nov, 35)],
    )
    assert u_ab.best_candidate == "74 ms" and u_ba.best_candidate == "74 ms"
    assert abs(u_ab.epistemic - u_ba.epistemic) < 1e-9

    # 2. Without 'latest', two shared-template conflicting docs MUST remain an unresolved conflict!
    u_conf = compute_belief_uncertainty_for_claims(
        "What is the latency of ZenithChip41?",
        [Document("alpha", "Sheet", d_jan, 35), Document("beta", "Sheet", d_nov, 35)],
    )
    assert u_conf.unresolved_contradictions >= 1

    # 3. Wrapped / forwarded copy of a link adds zero extra independent support
    orig_link = "ApexGrid14 uses ZenithChip41. Notes trace ApexGrid14 traffic over ZenithChip41 racks across zones."
    wrapped = f"Forwarded from operations mailing list. {orig_link} Please reply with questions."
    docs_tie = [
        Document("a0", "R", orig_link, 16),
        Document("a1", "R", wrapped, 26),
        Document("b0", "R", "ApexGrid14 uses PulsarCore88. Separate hardware inventory logs confirm this.", 12),
        Document("v0", "R", "ZenithChip41 reported latency of 22 ms.", 7),
        Document("v1", "R", "PulsarCore88 reported latency of 74 ms.", 7),
    ]
    res = run_rag_episode(
        "fisher_rao_retrieval_rag",
        docs_tie,
        QueryTask("q_wrap", "What is the latency of the subsystem used by ApexGrid14?", "clean_multihop", "inference", (), None),
        seed=5201,
    )
    assert res.abstained, f"Wrapped copy broke 1-vs-1 tie and answered {res.predicted_answer}!"


def test_z3_ties_abstain_by_rule_all_scores() -> None:
    """Round-6 Z3: Observed 1-vs-1 link ties abstain by rule at EVERY retrieval score in [0.05, 1.0],
    and >= 95% of DEV ties abstain when all corpus documents are read.
    """
    from epistemic_curiosity_nlp.rag_agent import compute_belief_uncertainty_for_claims

    docs = [
        Document("d0", "R", "ApexGrid14 uses ZenithChip41.", 6),
        Document("d1", "R", "ApexGrid14 uses PulsarCore88.", 6),
        Document("d2", "R", "ZenithChip41 reported latency of 18 ms.", 7),
        Document("d3", "R", "PulsarCore88 reported latency of 64 ms.", 7),
    ]
    q = "What is the latency of the subsystem used by ApexGrid14?"
    for sc in (0.05, 0.25, 0.5, 0.75, 1.0):
        u = compute_belief_uncertainty_for_claims(q, docs, doc_scores={d.doc_id: sc for d in docs})
        assert u.epistemic >= 0.35, f"Tie EU dropped too low ({u.epistemic:.3f}) at score={sc}"

    # Check DEV ties (strictly DEV seeds 5210..5224) under full-corpus read
    th = load_preregistered_thresholds()
    n_ties = 0
    n_abstained = 0
    for seed in range(5210, 5225):
        b_docs, b_qs = generate_benchmark_instance("lexical_decoy_trap", seed=seed, n_queries=4, template_split="dev")
        for bq in b_qs:
            if not bq.metadata.get("is_link_tie"):
                continue
            n_ties += 1
            ep = run_rag_episode(
                "fisher_rao_retrieval_rag",
                b_docs,
                bq,
                seed=seed,
                max_steps=20,
                token_budget=5000,
                thresholds=th,
            )
            if ep.abstained:
                n_abstained += 1
    assert n_ties >= 5 and (n_abstained / n_ties) >= 0.95, f"DEV tie abstention too low: {n_abstained}/{n_ties}"


def test_z4_canonical_unanswerable_gate_matches_episode_scorer() -> None:
    """Round-6 Z4: evaluate_posthoc_gate at the frozen threshold must exactly match mean(calibrated_correct)
    including lexical_decoy_trap ties (gold_answer is None).
    """
    from dataclasses import asdict

    from epistemic_curiosity_nlp.thresholds import METHOD_GATE_SCORE, evaluate_posthoc_gate

    th = load_preregistered_thresholds()
    for method in ("fisher_rao_retrieval_rag", "entropy_only_rag", "logtoku_dirichlet_rag"):
        recs = []
        for reg in ("lexical_decoy_trap", "unanswerable_boundary"):
            for seed in range(5230, 5234):
                docs, qs = generate_benchmark_instance(reg, seed=seed, n_queries=4, template_split="dev")
                for q in qs:
                    ep = run_rag_episode(method, docs, q, seed=seed, thresholds=th)
                    recs.append(asdict(ep))
        score_key = METHOD_GATE_SCORE[method]
        gate_acc = evaluate_posthoc_gate(recs, score_key, th.abstain_threshold_for(method))
        ep_acc = float(np.mean([r["calibrated_correct"] for r in recs]))
        assert abs(gate_acc - ep_acc) < 1e-12, f"{method}: gate_acc={gate_acc} != ep_acc={ep_acc}"


def test_z5_mcp_sandbox_results_path_symlink_and_malformed_jsonrpc(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Round-6 Z5: MCP sandbox blocks outside results_path, symlink escapes, and survives non-object JSON-RPC."""
    from epistemic_curiosity_nlp.mcp_server import handle_jsonrpc_message

    allowed = tmp_path / "allowed"
    outside = tmp_path / "outside"
    allowed.mkdir()
    outside.mkdir()
    (outside / "secret.json").write_text('{"secret_canary": "NO_LEAK"}', encoding="utf-8")
    (outside / "secret.txt").write_text("SecretCore99 reported latency of 777 ms.", encoding="utf-8")
    (allowed / "safe.txt").write_text("ApexGrid14 reported latency of 19 ms.", encoding="utf-8")
    (allowed / "escape.txt").symlink_to(outside / "secret.txt")
    monkeypatch.setenv("ECNLP_ALLOWED_ROOTS", str(allowed))

    # 1. Outside results_path on ecnlp_benchmark_summary MUST be rejected (-32602)
    r_sum = handle_jsonrpc_message(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": "ecnlp_benchmark_summary", "arguments": {"results_path": str(outside / "secret.json")}},
        }
    )
    assert r_sum is not None and r_sum["error"]["code"] == -32602

    # 2. Symlink inside allowed dir pointing outside MUST NOT be read!
    r_sym = handle_jsonrpc_message(
        {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {
                "name": "ecnlp_query_documents",
                "arguments": {"question": "What is the latency of SecretCore99?", "paths": [str(allowed)]},
            },
        }
    )
    assert r_sym is not None and "777 ms" not in r_sym["result"]["content"][0]["text"]

    # 3. Array and scalar JSON-RPC messages return -32600 without crashing, and ping succeeds after
    r_arr = handle_jsonrpc_message([{"jsonrpc": "2.0", "id": 3, "method": "ping"}])
    r_num = handle_jsonrpc_message(42)
    r_ping = handle_jsonrpc_message({"jsonrpc": "2.0", "id": 4, "method": "ping"})
    assert r_arr is not None and r_arr["error"]["code"] == -32600
    assert r_num is not None and r_num["error"]["code"] == -32600
    assert r_ping is not None and r_ping["result"] == {}


def test_z6_unknown_metric_abstains_and_comparison_edge_cases() -> None:
    """Round-6 Z6: Unknown metric questions abstain (never answer another metric); superlatives,
    throughput-faster, 3-way comparisons, and exact numeric ties behave accurately.
    """
    doc = [Document("d0", "R", "ZenithChip41 reported latency of 15 ms.", 8)]
    for q in (
        "What is the purchase cost of ZenithChip41?",
        "What is the thermal ceiling of ZenithChip41?",
        "Who designed ZenithChip41?",
    ):
        ep = run_rag_episode("fisher_rao_retrieval_rag", doc, QueryTask("q", q, "clean_multihop", "inference", (), None), 0)
        assert ep.abstained, f"Unknown metric {q!r} wrongly answered {ep.predicted_answer!r}!"

    # 3-way comparison + superlative + throughput-faster + exact tie
    docs_cmp = [
        Document("a", "R", "AlphaNet11 reported latency of 90 ms.", 7),
        Document("b", "R", "BetaNet22 reported latency of 45 ms.", 7),
        Document("c", "R", "GammaNet33 reported latency of 11 ms.", 7),
    ]
    ep3 = run_rag_episode(
        "fisher_rao_retrieval_rag",
        docs_cmp,
        QueryTask("c3", "Which system has the lowest latency: AlphaNet11, BetaNet22 or GammaNet33?", "clean_multihop", "comparison", (), "GammaNet33"),
        0,
    )
    assert not ep3.abstained and ep3.predicted_answer == "GammaNet33"

    docs_tie = [
        Document("a", "R", "AlphaNet11 reported latency of 25 ms.", 7),
        Document("b", "R", "BetaNet22 reported latency of 25 ms.", 7),
    ]
    ep_tie = run_rag_episode(
        "fisher_rao_retrieval_rag",
        docs_tie,
        QueryTask("ct", "Which system has lower latency: AlphaNet11 or BetaNet22?", "clean_multihop", "comparison", (), None),
        0,
    )
    assert ep_tie.abstained


def test_z7_unit_aware_comparisons_and_non_reading_guards() -> None:
    """Round-6 Z7: Unit-aware comparisons (800 us < 2 ms, 1.2 s > 90 ms, Mb/s != MB/s),
    4-digit from..to transitions, tolerances, and rejection of ranges/bounds/deltas.
    """
    from epistemic_curiosity_nlp.auditor import _normalize_value

    assert _normalize_value("400 Mb/s") != _normalize_value("400 MB/s")
    docs_u = [
        Document("a", "R", "AlphaNet11 reported latency of 800 us.", 7),
        Document("b", "R", "BetaNet22 reported latency of 2 ms.", 7),
    ]
    ep_u = run_rag_episode(
        "fisher_rao_retrieval_rag",
        docs_u,
        QueryTask("cu", "Which system has lower latency: AlphaNet11 or BetaNet22?", "clean_multihop", "comparison", (), "AlphaNet11"),
        0,
    )
    assert not ep_u.abstained and ep_u.predicted_answer == "AlphaNet11"

    # 4-digit unformatted from..to and tolerance center
    cl_ft4 = extract_claims(Document("n0", "R", "ZenithChip41 moved throughput from 1250 qps to 1900 qps.", 10))
    assert any(c.value == "1900 qps" for c in cl_ft4)
    cl_tol = extract_claims(Document("n1", "R", "Latency for ZenithChip41 was 14 ± 2 ms.", 8))
    assert any(c.value == "14 ms" for c in cl_tol) and not any(c.value == "2 ms" for c in cl_tol)

    # Non-readings (ranges, bounds, targets, deltas) must NOT be extracted as point readings
    for bad_sent in (
        "Latency for ZenithChip41 was 10-15 ms.",
        "ZenithChip41 latency ranges from 10 ms to 90 ms.",
        "Latency for ZenithChip41 was under 5 ms.",
        "ZenithChip41 raised latency by 5 ms.",
    ):
        cl_bad = [c for c in extract_claims(Document("nb", "R", bad_sent, 10)) if c.predicate == "latency"]
        assert not cl_bad, f"Non-reading wrongly stored as point value: {bad_sent!r} -> {cl_bad}"


def test_z8_root_own_value_and_middle_component_depth_resolution() -> None:
    """Round-6 Z8: Indirect component questions ignore root's own value and resolve 3-hop chains
    even when the middle component also carries a value for the same metric.
    """
    docs_root = [
        Document("d0", "R", "ApexGrid14 uses ZenithChip41.", 5),
        Document("d1", "R", "ZenithChip41 reported latency of 14 ms.", 7),
        Document("d2", "R", "ApexGrid14 reported latency of 310 ms.", 7),
    ]
    ep_r = run_rag_episode(
        "fisher_rao_retrieval_rag",
        docs_root,
        QueryTask("qr", "What is the latency of the subsystem used by ApexGrid14?", "clean_multihop", "inference", (), "14 ms"),
        0,
    )
    assert not ep_r.abstained and ep_r.predicted_answer == "14 ms"

    docs_3hop = [
        Document("d0", "R", "ApexGrid14 uses ZenithChip41.", 5),
        Document("d1", "R", "ZenithChip41 relies on PulsarCore88.", 6),
        Document("d2", "R", "ZenithChip41 reported latency of 44 ms.", 7),
        Document("d3", "R", "PulsarCore88 reported latency of 8 ms.", 7),
    ]
    ep_3 = run_rag_episode(
        "fisher_rao_retrieval_rag",
        docs_3hop,
        QueryTask("q3", "What is the latency of the underlying hardware component used by ApexGrid14?", "clean_multihop", "inference", (), "8 ms"),
        0,
    )
    assert not ep_3.abstained and ep_3.predicted_answer == "8 ms"


def test_z9_entity_parsed_links_negation_scope_and_no_link_contradictions() -> None:
    """Round-6 Z9: Structured links parse entity tokens cleanly ('uses the X board'), negation scope
    never leaks from trailing clauses, contractions negate links, and multi-component uses never conflict.
    """
    # Entity parsing
    cl_mod = extract_claims(Document("d0", "R", "ApexGrid14 uses the ZenithChip41 board.", 7))
    assert any(c.subject == "ApexGrid14" and c.value == "ZenithChip41" and c.polarity > 0 for c in cl_mod)

    # Trailing unrelated negation does NOT flip link polarity
    cl_trail = extract_claims(Document("d1", "R", "ApexGrid14 uses ZenithChip41, and the chassis does not need calibration.", 11))
    assert any(c.subject == "ApexGrid14" and c.value == "ZenithChip41" and c.polarity > 0 for c in cl_trail)

    # Contraction negates link
    cl_contr = extract_claims(Document("d2", "R", "ApexGrid14 doesn't use ZenithChip41.", 5))
    assert any(c.value == "ZenithChip41" and c.polarity < 0 for c in cl_contr)

    # Multiple components used by one system -> 0 H^1 contradictions
    aud = SheafConsistencyAuditor()
    c_multi = extract_claims(Document("m1", "R", "ApexGrid14 uses ZenithChip41.", 5)) + extract_claims(
        Document("m2", "R", "ApexGrid14 uses PulsarCore88.", 5)
    )
    assert aud.analyze(c_multi) == [] and aud.coboundary_energy(c_multi) == 0.0


def test_z10_generator_repeated_names_decorrelated() -> None:
    """Round-6 Z10: Repeated-names feature AUROC on true vs negative links must be at chance (<= 0.65)."""
    from epistemic_curiosity_nlp.analysis import compute_auroc

    y_rep: list[int] = []
    s_rep: list[float] = []
    for seed in range(20):
        docs, _ = generate_benchmark_instance("clean_multihop", seed=seed, n_queries=4, template_split="dev")
        for d in docs:
            role = d.metadata.get("precision_distractor")
            if d.metadata.get("hop") == 1:
                for c in extract_claims(d):
                    if c.predicate in ("uses", "operates_on", "depends_on", "relies_on", "connects_to", "linked_to"):
                        y_rep.append(1)
                        s_rep.append(float(c.is_body_reinforced))
            elif role in ("negated_link", "comparison_comention", "shared_component_link"):
                for c in extract_claims(d):
                    if c.predicate in ("uses", "operates_on", "depends_on", "relies_on", "connects_to", "linked_to"):
                        y_rep.append(0)
                        s_rep.append(float(c.is_body_reinforced))
    auroc = compute_auroc(y_rep, s_rep)
    assert 0.35 <= auroc <= 0.65, f"Repeated-names cue leaked link label: AUROC={auroc:.3f}"


def test_z11_robust_ingestion_wrapped_lists_tables_bad_json_dates_within_file(tmp_path: pathlib.Path) -> None:
    """Round-6 Z11: Wrapped lines, long bullet lists, Markdown tables, malformed JSON/JSONL,
    untrusted tokens, within-file contradictions, and future review dates all work safely.
    """
    from epistemic_curiosity_nlp.auditor import load_documents_from_paths

    # 1. Hard-wrapped sentence + Markdown table + long bullet list (>180 words) + bad JSON + negative tokens
    (tmp_path / "wrapped.txt").write_text("During checks the\nlatency of ZenithChip41 is\n14 ms under load.\n", encoding="utf-8")
    (tmp_path / "table.md").write_text("# PulsarCore88\n\n| metric | value |\n|---|---|\n| latency | 19 ms |\n", encoding="utf-8")
    long_md = "# NovaChip77\n" + "\n".join(f"- entry {i}: item {i}" for i in range(70)) + "\n- latency: 27 ms\n"
    (tmp_path / "long_list.md").write_text(long_md, encoding="utf-8")
    (tmp_path / "broken.json").write_text("{not valid json", encoding="utf-8")
    (tmp_path / "negtok.json").write_text('[{"text": "ApexGrid14 reported latency of 33 ms.", "tokens": -500}]', encoding="utf-8")

    with pytest.warns(RuntimeWarning):
        docs = load_documents_from_paths([tmp_path], chunk_words=180)
    assert all(d.tokens > 0 for d in docs)
    all_claims = [c for d in docs for c in extract_claims(d)]
    assert any(c.subject == "ZenithChip41" and c.value == "14 ms" for c in all_claims)
    assert any(c.subject == "PulsarCore88" and c.value == "19 ms" for c in all_claims)
    assert any(c.subject == "NovaChip77" and c.value == "27 ms" for c in all_claims)

    # 2. Within-file contradiction detected
    aud = SheafConsistencyAuditor()
    c_in = extract_claims(Document("one", "T", "ZenithChip41 reported latency of 14 ms. The latency of ZenithChip41 is 88 ms.", 16))
    assert len(aud.analyze(c_in)) == 1

    # 3. Future scheduled review date does NOT override publication date
    c_dt = extract_claims(Document("dt", "T", "ZenithChip41 reported latency of 88 ms. Dated 2024-02-01. Next review due 2027-06-01.", 16))
    assert c_dt and c_dt[0].published_date == "2024-02-01"


def test_z12_readme_verifier_catches_falsified_cells_and_missing_json(tmp_path: pathlib.Path) -> None:
    """Round-6 Z12: Strict verify_readme_tables.py fails on missing results files or falsified table cells."""
    import importlib.util

    vpath = pathlib.Path(__file__).resolve().parents[1] / "experiments" / "verify_readme_tables.py"
    spec = importlib.util.spec_from_file_location("verify_readme_tables", vpath)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    # Missing JSON files MUST return non-empty errors (never silently pass!)
    (tmp_path / "README.md").write_text("# Fake\n", encoding="utf-8")
    errs = mod.verify_readme(tmp_path)
    assert any("MISSING" in e for e in errs), f"Verifier silently passed with missing results files: {errs}"


# ==============================================================================
# Round-7 Audit Remediation Tests (A1-A13) - Fresh wordings, DEV-only seeds 5300+
# ==============================================================================


def test_r7_a1_claim_scoped_status_relations() -> None:
    """Round-7 A1: Deprecation, supersession, erratum, and copy-echo are claim-scoped relations
    guarded against negation, conditionals, unrelated hardware objects, and sibling claims.
    """
    aud = SheafConsistencyAuditor()

    # 1. Six variants on the NEW report: none may deprecate the new claim!
    old_doc = Document("old", "Note", "ApexCore51 reported latency of 88 ms. Dated 2024-02-01.", 10)
    safe_new_additions = (
        "This enclosure was previously withdrawn from the lab.",
        "It is unfortunate that the spare chassis was withdrawn.",
        "This measurement has not been retracted.",
        "This figure was never superseded.",
        "If this reading is ever retracted, update the sheet.",
        "Unless this entry is withdrawn, keep it active.",
    )
    for idx, extra in enumerate(safe_new_additions):
        new_doc = Document(
            f"new_{idx}",
            "Note",
            f"ApexCore51 reported latency of 14 ms. Dated 2024-08-15. {extra}",
            16,
        )
        claims = extract_claims(old_doc) + extract_claims(new_doc)
        new_c = [c for c in claims if c.doc_id == new_doc.doc_id]
        assert new_c and not new_c[0].is_deprecated, f"False self-deprecation on: {extra}"
        ws = aud.analyze(claims, prefer_latest=True)
        assert len(ws) == 1 and ws[0].resolved and ws[0].resolution_doc_id == new_doc.doc_id

    # 2. Negated active supersession or external 'supersedes this page' on OLD report never lets old win!
    for bad_old_extra in ("No bulletin supersedes this one.", "Revision 4 supersedes this page."):
        d_old = Document(
            "o1",
            "Note",
            f"ApexCore51 reported latency of 88 ms. Dated 2024-02-01. {bad_old_extra}",
            15,
        )
        d_new = Document("n1", "Note", "ApexCore51 reported latency of 14 ms. Dated 2024-08-15.", 10)
        ws = aud.analyze(extract_claims(d_old) + extract_claims(d_new), prefer_latest=True)
        assert len(ws) == 1 and ws[0].resolved and ws[0].resolution_doc_id == "n1"

    # 3. Two systems on ONE page: retracting or issuing erratum for SystemB must NOT affect SystemA!
    multi_page = Document(
        "mp",
        "Note",
        "ApexCore51 reported latency of 14 ms. Dated 2024-08-15.\n"
        "CobaltChip92 reported latency of 77 ms. The CobaltChip92 reading was retracted.\n"
        "Erratum: CobaltChip92 reported latency of 22 ms.",
        26,
    )
    mp_claims = extract_claims(multi_page)
    apex_c = [c for c in mp_claims if c.subject == "ApexCore51"]
    assert len(apex_c) == 1 and not apex_c[0].is_deprecated and not apex_c[0].is_authoritative
    cobalt_77 = [c for c in mp_claims if c.subject == "CobaltChip92" and c.value == "77 ms"]
    cobalt_22 = [c for c in mp_claims if c.subject == "CobaltChip92" and c.value == "22 ms"]
    assert cobalt_77 and cobalt_77[0].is_deprecated
    assert cobalt_22 and cobalt_22[0].is_authoritative and not cobalt_22[0].is_deprecated

    # 4. Explicit value deprecation on a newer-dated bad sheet deprecates ONLY that value!
    d_good = Document("g", "Note", "ApexCore51 reported latency of 14 ms. Dated 2024-04-01.", 10)
    d_bad = Document(
        "b",
        "Note",
        "ApexCore51 reported latency of 88 ms. Dated 2024-09-01. The 88 ms reading was retracted.",
        15,
    )
    ws_val = aud.analyze(extract_claims(d_good) + extract_claims(d_bad), prefer_latest=True)
    assert len(ws_val) == 1 and ws_val[0].resolved and ws_val[0].resolution_doc_id == "g"


def test_r7_a2_disjoint_questions_and_structural_parser() -> None:
    """Round-7 A2: Question templates are strictly disjoint across splits (>= 4 per role),
    structural hop counting avoids 'underlying' shortcuts, and 20 absent/compound metric questions
    in diverse sentence shapes all abstain cleanly.
    """
    from epistemic_curiosity_nlp import benchmark as bm
    from epistemic_curiosity_nlp.rag_agent import _parse_question, compute_belief_uncertainty_for_claims

    q_roles = ("q_one", "q_deep", "q_year", "q_cmp_low", "q_cmp_high", "q_latest")
    for role in q_roles:
        s_dev = set(bm.TEMPLATE_FAMILIES_DEV[role])
        s_ho = set(bm.TEMPLATE_FAMILIES_HELDOUT[role])
        s_ho2 = set(bm.TEMPLATE_FAMILIES_HELDOUT2[role])
        assert len(s_dev) >= 4 and len(s_ho) >= 4 and len(s_ho2) >= 4
        assert s_dev.isdisjoint(s_ho) and s_dev.isdisjoint(s_ho2) and s_ho.isdisjoint(s_ho2)

    # Structural hop count checks (zero 'underlying' magic shortcut)
    assert _parse_question("What is the latency of KestrelNet12?").requested_hops == 0
    assert _parse_question("What is the latency of the subsystem underlying KestrelNet12?").requested_hops == 1
    assert _parse_question("Tell me the latency of KestrelNet12's compute module.").requested_hops == 1
    assert _parse_question("What is the latency of the chip behind the engine supporting KestrelNet12?").requested_hops == 2
    assert _parse_question("What is the latency of the board supporting KestrelNet12's compute module?").requested_hops == 2
    assert _parse_question("What is the memory bandwidth of KestrelNet12?").target_predicate == "bandwidth"

    # 20 absent/compound/qualified/lowercase/ALLCAPS questions across 5+ sentence shapes -> ALL abstain!
    docs = [
        Document("d0", "R", "KestrelNet12 uses VexaCore34.", 5),
        Document("d1", "R", "VexaCore34 reported latency of 16 ms.", 6),
        Document("d2", "R", "VexaCore34 reported power of 180 W.", 6),
        Document("d3", "R", "VexaCore34 reported memory of 64 GB.", 6),
        Document("d4", "R", "NimbusGrid44 uses NovaChip55.", 5),
        Document("d5", "R", "NovaChip55 reported latency of 28 ms.", 6),
    ]
    absent_questions = (
        "Tell me the unit price of the subsystem used by KestrelNet12.",
        "Show the shipping weight for the module used by KestrelNet12.",
        "Find the warranty duration of KestrelNet12.",
        "Report the rack height of VexaCore34.",
        "Is VexaCore34 dustproof?",
        "Does KestrelNet12 support wireless charging?",
        "Which system has lower unit price: KestrelNet12 or NimbusGrid44?",
        "Compare KestrelNet12 and NimbusGrid44: which has smaller chassis mass?",
        "Between KestrelNet12 and NimbusGrid44, which has better thermal resistance?",
        "What is the power efficiency of VexaCore34?",
        "Tell me the idle power of VexaCore34.",
        "What is the peak power of VexaCore34?",
        "Show the p99 latency of VexaCore34.",
        "What is the memory footprint of VexaCore34?",
        "What is the latency of the subsystem used by kestrel-missing?",
        "Tell me the latency of REDIS.",
        "Show the latency of the database.",
        "What is the latency of KestrelNet12?",  # Direct 0-hop: KestrelNet12 has NO own latency!
        "What is the latency of the chip beneath the subsystem used by KestrelNet12?",  # 2-hop: leaf missing!
        "Give the acoustic rating for the module powering KestrelNet12.",
    )
    assert len(absent_questions) == 20
    for q_txt in absent_questions:
        u = compute_belief_uncertainty_for_claims(q_txt, docs)
        assert u.best_candidate is None, f"Failed to abstain on {q_txt!r}: proposed {u.best_candidate!r}"


def test_r7_a3_directed_links_and_non_dependency_rejection() -> None:
    """Round-7 A3/F4: Directed traversal never walks backwards from shared components to other users,
    non-dependency clauses (succession, comparison, co-location, modals, interrogatives, standard codes)
    never enter the graph, and entity-to-entity structured links ('A's backend is B') work cleanly.
    """
    from epistemic_curiosity_nlp.rag_agent import compute_belief_uncertainty_for_claims

    # 1. Shared component with 2 other users having values + missing component value -> MUST abstain!
    shared_gap_docs = [
        Document("d0", "R", "KestrelNet12 uses VexaCore34.", 5),
        Document("d1", "R", "OrionMesh22 uses VexaCore34.", 5),
        Document("d2", "R", "CobaltStack33 uses VexaCore34.", 5),
        Document("d3", "R", "OrionMesh22 reported latency of 44 ms.", 6),
        Document("d4", "R", "CobaltStack33 reported latency of 71 ms.", 6),
    ]
    u_gap = compute_belief_uncertainty_for_claims(
        "What is the latency of the subsystem used by KestrelNet12?", shared_gap_docs
    )
    assert u_gap.best_candidate is None, f"Leaked sibling user value through shared component: {u_gap}"

    # 2. Same shared component WITH component value -> answers 16 ms cleanly with ZERO false tie!
    shared_ok_docs = [*shared_gap_docs, Document("d5", "R", "VexaCore34 reported latency of 16 ms.", 6)]
    u_ok = compute_belief_uncertainty_for_claims(
        "What is the latency of the subsystem used by KestrelNet12?", shared_ok_docs
    )
    assert u_ok.best_candidate == "16 ms" and u_ok.epistemic < 0.30

    # 3. Entity-to-entity structured links (F4): "'s <role> is", "The <role> of X is Y", "X <role>: Y"
    for idx, sent in enumerate(
        (
            "KestrelNet12's primary backend is VexaCore34.",
            "The compute substrate of KestrelNet12 is VexaCore34.",
            "KestrelNet12 accelerator: VexaCore34.",
        )
    ):
        cl = extract_claims(Document(f"e2e_{idx}", "R", sent, 8))
        assert any(
            c.subject == "KestrelNet12" and c.value == "VexaCore34" and c.is_directed_link and c.polarity > 0
            for c in cl
        ), f"Missed directed entity-to-entity link in {sent!r}: {cl}"

    # 4. Non-dependency sentences, curly apostrophe negation, interrogatives, and standard codes -> NO positive link!
    non_dep_sentences = (
        "KestrelNet12 superseded NimbusGrid44 last spring.",
        "KestrelNet12 outperforms NimbusGrid44 on batch jobs.",
        "KestrelNet12 competes with NimbusGrid44 in cloud tiers.",
        "KestrelNet12 may adopt NimbusGrid44 next autumn.",
        "KestrelNet12 used to run on NimbusGrid44.",
        "KestrelNet12 didn\u2019t use NimbusGrid44.",
        "Will KestrelNet12 use NimbusGrid44?",
        "KestrelNet12 is certified to ANSI404.",
        "KestrelNet12 avoids NimbusGrid44 in production.",
        "KestrelNet12 was evaluated next to NimbusGrid44.",
    )
    for idx, sent in enumerate(non_dep_sentences):
        cl = extract_claims(Document(f"nd_{idx}", "R", sent, 10))
        pos_links = [
            c
            for c in cl
            if c.predicate in ("uses", "operates_on", "depends_on", "relies_on", "connects_to", "linked_to")
            and c.polarity > 0
        ]
        assert not pos_links, f"Spurious positive link from {sent!r}: {pos_links}"


def test_r7_a4_a5_corroboration_monotonicity_and_ties() -> None:
    """Round-7 A4/A5/F9: Reading corroborating evidence never raises EU to block the right answer;
    one-sided link ties and comparison link ties abstain; root verification catches DEV ties at 5 steps.
    """
    from epistemic_curiosity_nlp.rag_agent import compute_belief_uncertainty_for_claims

    # 1. Corroborated 2-vs-1 chain: reading BOTH true links + false link + both values keeps EU LOW!
    corr_docs = [
        Document("t1", "R", "KestrelNet12 uses VexaCore34. Dated 2024-03-01. Primary blueprint confirms dispatch routing across production shelves.", 16),
        Document("t2", "R", "KestrelNet12 operates on VexaCore34. Dated 2024-05-12. Operations ledger verifies cluster scheduling across server corridors.", 16),
        Document("f1", "R", "KestrelNet12 relies on DecoyChip99. Dated 2024-04-04. Secondary note mentions bench wiring in wing four.", 16),
        Document("v1", "R", "VexaCore34 reported latency of 18 ms. Dated 2024-06-01.", 9),
        Document("v2", "R", "DecoyChip99 reported latency of 95 ms. Dated 2024-06-02.", 9),
    ]
    u_corr = compute_belief_uncertainty_for_claims(
        "What is the latency of the subsystem used by KestrelNet12?", corr_docs
    )
    assert u_corr.best_candidate == "18 ms" and u_corr.epistemic < 0.25, f"Corroborated EU inflated: {u_corr}"

    # 2. One-sided link tie (only 1 of 2 tied branches has a value) -> MUST abstain!
    one_sided_tie = [
        Document("a", "R", "KestrelNet12 uses VexaCore34.", 5),
        Document("b", "R", "KestrelNet12 uses DecoyChip99.", 5),
        Document("v", "R", "VexaCore34 reported latency of 18 ms.", 6),
    ]
    q_tie = QueryTask(
        "q_one_tie",
        "What is the latency of the subsystem used by KestrelNet12?",
        "lexical_decoy_trap",
        "inference",
        (),
        None,
        seed_entities=("KestrelNet12",),
    )
    ep_one_tie = run_rag_episode("fisher_rao_retrieval_rag", one_sided_tie, q_tie, seed=5301)
    assert ep_one_tie.abstained and ep_one_tie.forced_tie_abstain

    # 3. Comparison with contested link tie on one side -> MUST abstain!
    cmp_tie_docs = [
        Document("a1", "R", "KestrelNet12 uses VexaCore34.", 5),
        Document("a2", "R", "KestrelNet12 uses DecoyChip99.", 5),
        Document("b1", "R", "NimbusGrid44 uses NovaChip55.", 5),
        Document("va", "R", "VexaCore34 reported latency of 18 ms.", 6),
        Document("vd", "R", "DecoyChip99 reported latency of 70 ms.", 6),
        Document("vb", "R", "NovaChip55 reported latency of 30 ms.", 6),
    ]
    q_cmp_tie = QueryTask(
        "q_cmp_tie",
        "Which system has lower latency: KestrelNet12 or NimbusGrid44?",
        "lexical_decoy_trap",
        "comparison",
        (),
        None,
        seed_entities=("KestrelNet12", "NimbusGrid44"),
    )
    ep_cmp_tie = run_rag_episode("fisher_rao_retrieval_rag", cmp_tie_docs, q_cmp_tie, seed=5302)
    assert ep_cmp_tie.abstained and ep_cmp_tie.forced_tie_abstain

    # 4. Stale link retired by strictly newer unqualified negation on 'latest' query (F9)
    stale_docs = [
        Document("o1", "R", "KestrelNet12 uses OldChip10. Dated 2023-02-01. First deployment sheet logged chassis cabling.", 14),
        Document("o2", "R", "KestrelNet12 relies on OldChip10. Dated 2023-08-15. Quarterly inventory confirmed legacy link.", 14),
        Document("n1", "R", "KestrelNet12 no longer uses OldChip10. Dated 2024-11-01.", 9),
        Document("v1", "R", "OldChip10 reported latency of 88 ms. Dated 2023-05-01.", 9),
    ]
    u_stale = compute_belief_uncertainty_for_claims(
        "What is the latest measured latency of the subsystem used by KestrelNet12?", stale_docs
    )
    assert u_stale.best_candidate is None, f"Stale retired link survived latest query: {u_stale}"


def test_r7_a6_table_verifier_catches_digit_swap_and_missing_json(tmp_path: pathlib.Path) -> None:
    """Round-7 A6: Exact-block verify_readme_tables.py catches single-digit falsification in every
    table, column swaps, invented rows, and every missing results JSON file.
    """
    import importlib.util
    import re
    import shutil

    repo_root = pathlib.Path(__file__).resolve().parents[1]
    vpath = repo_root / "experiments" / "verify_readme_tables.py"
    spec = importlib.util.spec_from_file_location("verify_readme_tables_r7", vpath)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    # Copy existing results/ into tmp_path and write generated tables into a fresh README
    res_src = repo_root / "results"
    res_dst = tmp_path / "results"
    shutil.copytree(res_src, res_dst)

    blocks = mod.render_all_tables(tmp_path)
    readme_text = "\n\n".join(
        f"<!-- AUTO:{key}:START -->\n{val}\n<!-- AUTO:{key}:END -->" for key, val in blocks.items()
    )
    readme_p = tmp_path / "README.md"
    readme_p.write_text(readme_text, encoding="utf-8")
    assert mod.verify_readme(tmp_path) == []

    # 1. Single-digit mutation in EVERY table must be caught!
    for key, val in blocks.items():
        m_num = re.search(r"\d+\.\d+", val)
        assert m_num is not None
        orig_num = m_num.group(0)
        mut_num = f"{float(orig_num) + 1.0:.{len(orig_num.split('.')[1])}f}"
        mutated = readme_text.replace(val, val.replace(orig_num, mut_num, 1), 1)
        readme_p.write_text(mutated, encoding="utf-8")
        errs = mod.verify_readme(tmp_path)
        assert any(key in e for e in errs), f"Missed single-digit edit in {key}: {errs}"

    # 2. Invented row in TABLE_1 must be caught!
    t1 = blocks["TABLE_1"]
    readme_p.write_text(readme_text.replace(t1, t1 + "\n| **`invented_policy`** | 99.9% |", 1), encoding="utf-8")
    assert any("TABLE_1" in e for e in mod.verify_readme(tmp_path))

    # 3. Every one of the 6 required JSON files being deleted must be caught!
    readme_p.write_text(readme_text, encoding="utf-8")
    for fname in mod.REQUIRED_JSON_FILES:
        fp = tmp_path / fname
        backup = fp.read_bytes()
        fp.unlink()
        errs = mod.verify_readme(tmp_path)
        fp.write_bytes(backup)
        assert any(fname in e for e in errs), f"Missed deletion of {fname}: {errs}"


def test_r7_a8_mcp_resilience_and_zero_doc_error(tmp_path: pathlib.Path) -> None:
    """Round-7 A8: Invalid UTF-8, deep JSON nesting, huge integer, NaN, and wrong param types
    never crash the MCP server (next ping succeeds); empty ECNLP_ALLOWED_ROOTS fails closed;
    docs_read == 0 returns an error in both MCP and CLI --json.
    """
    import os
    import subprocess
    import sys

    from epistemic_curiosity_nlp.cli import main as cli_main
    from epistemic_curiosity_nlp.mcp_server import _get_allowed_roots, handle_jsonrpc_message

    # 1. Blank/separator ECNLP_ALLOWED_ROOTS MUST raise ValueError (fail closed!)
    for bad_env in ("", "   ", ":", "::"):
        old_v = os.environ.get("ECNLP_ALLOWED_ROOTS")
        os.environ["ECNLP_ALLOWED_ROOTS"] = bad_env
        try:
            with pytest.raises(ValueError):
                _get_allowed_roots()
        finally:
            if old_v is None:
                os.environ.pop("ECNLP_ALLOWED_ROOTS", None)
            else:
                os.environ["ECNLP_ALLOWED_ROOTS"] = old_v

    # 2. Live stdio server survives invalid UTF-8, 20000 nested brackets, 5000-digit int, NaN, and answers ping!
    payload = (
        b"\xff\xfe invalid utf8\n"
        + (b"[" * 20000 + b"]" * 20000 + b"\n")
        + (b'{"jsonrpc":"2.0","id":2,"method":"ping","params":{"x":' + b"9" * 5000 + b"}}\n")
        + b'{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"ecnlp_audit_documents","arguments":{"paths":["x"],"token_budget":NaN}}}\n'
        + b'{"jsonrpc":"2.0","id":99,"method":"ping"}\n'
    )
    proc = subprocess.run(
        [sys.executable, "-m", "epistemic_curiosity_nlp.mcp_server"],
        input=payload,
        capture_output=True,
        timeout=15,
        check=False,
    )
    assert proc.returncode == 0, f"MCP server crashed: rc={proc.returncode}, stderr={proc.stderr!r}"
    out_lines = [json.loads(ln) for ln in proc.stdout.decode("utf-8").splitlines() if ln.strip()]
    assert any(m.get("id") == 99 and "result" in m for m in out_lines), f"Missing ping reply: {out_lines}"

    # 3. Invalid param type returns standard JSON-RPC -32602
    bad_type = handle_jsonrpc_message(
        {
            "jsonrpc": "2.0",
            "id": 7,
            "method": "tools/call",
            "params": {"name": "ecnlp_audit_documents", "arguments": {"paths": [str(tmp_path)], "token_budget": "abc"}},
        }
    )
    assert bad_type is not None and bad_type["error"]["code"] == -32602

    # 4. docs_read == 0 returns error in MCP and exit code 2 + error JSON in CLI --json
    doc_p = tmp_path / "sample.md"
    doc_p.write_text("# Sample\nVexaCore34 reported latency of 14 ms across repeated runs in bench chamber one.\n", encoding="utf-8")
    old_v = os.environ.get("ECNLP_ALLOWED_ROOTS")
    os.environ["ECNLP_ALLOWED_ROOTS"] = str(tmp_path)
    try:
        mcp_zero = handle_jsonrpc_message(
            {
                "jsonrpc": "2.0",
                "id": 8,
                "method": "tools/call",
                "params": {"name": "ecnlp_audit_documents", "arguments": {"paths": [str(doc_p)], "token_budget": 1}},
            }
        )
        assert mcp_zero is not None and mcp_zero["result"].get("isError") is True
    finally:
        if old_v is None:
            os.environ.pop("ECNLP_ALLOWED_ROOTS", None)
        else:
            os.environ["ECNLP_ALLOWED_ROOTS"] = old_v

    rc_cli = cli_main(["audit", str(doc_p), "--budget", "1", "--json"])
    assert rc_cli == 2


def test_r7_a9_complete_link_clustering_no_chain_no_bridge() -> None:
    """Round-7 A9: Complete-link clustering prevents transitive chaining across drifted docs,
    prevents an undated copy from merging two independently dated reports, clusters re-dated
    near-verbatim copies as one source, and is invariant to doc_id permutation.
    """
    from epistemic_curiosity_nlp.rag_agent import _cluster_duplicate_docs

    body = "Bench engineers logged the rack after warm-up and recorded the figure in the ledger. VexaCore34 reported latency of 16 ms."
    d_jan = f"Dated 2024-01-10. {body} Bench bay A confirmed stable clock timing."
    d_jun = f"Dated 2024-06-22. {body} Metrology wing B verified thermal headroom."
    d_und = f"{body} Bench bay A confirmed stable clock timing."

    # Adding undated copy NEVER merges two independently dated reports!
    cl2 = _cluster_duplicate_docs(["a", "b"], {"a": d_jan, "b": d_jun})
    cl3 = _cluster_duplicate_docs(["a", "b", "c"], {"a": d_jan, "b": d_jun, "c": d_und})
    assert len(cl2) == 2 and len(cl3) == 2

    # Re-dated verbatim copy clusters into 1 source!
    r1 = f"Dated 2024-01-10. {body}"
    r2 = f"Dated 2024-11-05. {body}"
    assert len(_cluster_duplicate_docs(["x", "y"], {"x": r1, "y": r2})) == 1

    # Chain of 8 progressively drifted undated docs must NOT collapse into 1 cluster!
    words = [
        "alpha", "bravo", "charlie", "delta", "echo", "foxtrot", "golf", "hotel", "india", "juliet",
        "kilo", "lima", "mike", "november", "oscar", "papa", "quebec", "romeo", "sierra", "tango",
    ]
    chain_texts = {
        f"d{i}": " ".join(words[:k] + [w + "z" for w in words[k:]]) + " VexaCore34 reported latency of 16 ms."
        for i, k in enumerate((20, 17, 14, 11, 8, 5, 2, 0))
    }
    cl_chain = _cluster_duplicate_docs(list(chain_texts.keys()), chain_texts)
    assert len(cl_chain) >= 2, f"Transitive chaining collapsed drifted chain into 1 cluster: {cl_chain}"


def test_r7_a10_local_bounds_and_true_readings() -> None:
    """Round-7 A10: Bounds/expectations attached immediately before a number are rejected,
    while true readings containing 'over N trials', 'after at least N', 'under N W load',
    P95/Q2/PCI5, 'instead of', and Mbps/Gbps are preserved.
    """
    rejected_bounds = (
        "VexaCore34 latency was less than 8 ms.",
        "VexaCore34 latency was no more than 8 ms.",
        "VexaCore34 latency is up to 8 ms.",
        "VexaCore34 latency: <8 ms.",
        "VexaCore34 latency exceeded 8 ms.",
        "VexaCore34 latency is expected to be 8 ms.",
        "VexaCore34 latency should reach 8 ms.",
        "VexaCore34 latency would be 8 ms if cooled.",
    )
    for i, sent in enumerate(rejected_bounds):
        cl = extract_claims(Document(f"rb_{i}", "R", sent, 10))
        assert not [c for c in cl if c.predicate == "latency"], f"Stored non-reading bound {sent!r}: {cl}"

    preserved_true = (
        ("VexaCore34 reported latency of 16 ms over 4 trials.", "latency", "16 ms"),
        ("Over 4 trials, VexaCore34 reported latency of 16 ms.", "latency", "16 ms"),
        ("After at least 3 sweeps, VexaCore34 measured latency of 16 ms.", "latency", "16 ms"),
        ("VexaCore34 recorded latency of 16 ms, under 350 W load.", "latency", "16 ms"),
        ("P95 latency for VexaCore34 was 16 ms.", "p95_latency", "16 ms"),
        ("VexaCore34 latency was 16 ms in Q2.", "latency", "16 ms"),
        ("VexaCore34 measured 16 ms latency with PCI5 attached.", "latency", "16 ms"),
        ("VexaCore34 reported latency of 16 ms instead of 55 ms.", "latency", "16 ms"),
        ("VexaCore34 reported bandwidth of 8000 Mbps.", "bandwidth", "8000 Mbps"),
    )
    for i, (sent, pred, expected) in enumerate(preserved_true):
        cl = extract_claims(Document(f"pt_{i}", "R", sent, 12))
        assert any(
            c.subject == "VexaCore34" and c.predicate == pred and c.value == expected for c in cl
        ), f"Dropped true reading {sent!r}: {cl}"


def test_r7_a11_markdown_utf16_chunk_dates_and_scale(tmp_path: pathlib.Path) -> None:
    """Round-7 A11/F13: Markdown heading entity binding, nested generic subheadings, wrapped bullets,
    numbered lists, 3 table layouts, UTF-16 BOM, deep bad JSON, chunk date propagation, and 5,000
    readings of one metric in under 1 second.
    """
    import time

    from epistemic_curiosity_nlp.auditor import load_documents_from_paths

    # 1. Headings, generic subheading, wrapped bullet, numbered list, 3 table layouts
    md = (
        "# ApexNode41 results\n\n"
        "## Performance\n\n"
        "- latency:\n  17 ms\n"
        "1. power: 215 W\n\n"
        "| metric | value | unit |\n|---|---|---|\n| memory | 128 | GB |\n\n"
        "| system | latency | throughput |\n|---|---|---|\n| NovaChip55 | 24 ms | 920 qps |\n\n"
        "| metric | VexaCore34 | CobaltBus18 |\n|---|---|---|\n| accuracy | 96% | 91% |\n"
    )
    (tmp_path / "structured.md").write_text(md, encoding="utf-8")

    # 2. UTF-16 BOM text file
    (tmp_path / "utf16.txt").write_bytes("VexaCore34 reported latency of 19 ms.\n".encode("utf-16"))

    # 3. Deeply nested JSON (must warn & skip, never raise RecursionError!)
    (tmp_path / "deep.json").write_text("[" * 100000 + "]" * 100000, encoding="utf-8")

    # 4. Multi-chunk file with date only in chunk 0 -> propagated to chunk 1!
    long_dated = (
        "Dated 2024-07-19. "
        + ("Routine site inspection telemetry note across bay corridors. " * 26)
        + "\n\nVexaCore34 reported power of 145 W.\n"
    )
    (tmp_path / "dated_long.txt").write_text(long_dated, encoding="utf-8")

    with pytest.warns(RuntimeWarning):
        docs = load_documents_from_paths([tmp_path], chunk_words=100)
    claims = [c for d in docs for c in extract_claims(d)]
    assert any(c.subject == "ApexNode41" and c.predicate == "latency" and c.value == "17 ms" for c in claims)
    assert any(c.subject == "ApexNode41" and c.predicate == "power" and c.value == "215 W" for c in claims)
    assert any(c.subject == "ApexNode41" and c.predicate == "memory" and c.value == "128 GB" for c in claims)
    assert any(c.subject == "NovaChip55" and c.predicate == "latency" and c.value == "24 ms" for c in claims)
    assert any(c.subject == "NovaChip55" and c.predicate == "throughput" and c.value == "920 qps" for c in claims)
    assert any(c.subject == "CobaltBus18" and c.predicate == "accuracy" and c.value == "91%" for c in claims)
    assert any(c.subject == "VexaCore34" and c.predicate == "latency" and c.value == "19 ms" for c in claims)
    assert any(
        c.subject == "VexaCore34" and c.predicate == "power" and c.value == "145 W" and c.published_date == "2024-07-19"
        for c in claims
    )

    # 5. Scale test: 5,000 daily readings of one metric in < 1.0 s!
    aud = SheafConsistencyAuditor()
    bulk = [ClaimTriple("VexaCore34", "latency", f"{10 + (i % 7)} ms", 1.0, f"d{i}", "s") for i in range(5000)]
    t0 = time.perf_counter()
    ws = aud.analyze(bulk)
    elapsed = time.perf_counter() - t0
    assert len(ws) == 1 and elapsed < 1.0, f"5,000-reading audit too slow: {elapsed:.2f}s"


def test_r7_a12_negated_claims_consistency() -> None:
    """Round-7 A12: 'not 18 ms' contradicts ONLY '18 ms', never '84 ms' or 'not 24 ms'."""
    aud = SheafConsistencyAuditor()
    c_not18 = ClaimTriple("VexaCore34", "latency", "18 ms", -1.0, "d1", "not 18 ms")
    c_84 = ClaimTriple("VexaCore34", "latency", "84 ms", 1.0, "d2", "84 ms")
    c_not24 = ClaimTriple("VexaCore34", "latency", "24 ms", -1.0, "d3", "not 24 ms")
    c_18 = ClaimTriple("VexaCore34", "latency", "18 ms", 1.0, "d4", "18 ms")

    assert aud.analyze([c_not18, c_84]) == [] and aud.coboundary_energy([c_not18, c_84]) == 0.0
    assert aud.analyze([c_not18, c_not24]) == [] and aud.coboundary_energy([c_not18, c_not24]) == 0.0
    assert len(aud.analyze([c_not18, c_18])) == 1 and aud.coboundary_energy([c_not18, c_18]) > 0.0


def test_r7_a13_all_12_policies_posthoc_parity() -> None:
    """Round-7 A13: ALL 12 policies (including iterative_bm25_naive and fixed_topk_cosine) respect
    forced_tie_abstain and match evaluate_posthoc_gate with 0.00 pp discrepancy.
    """
    from dataclasses import asdict

    from epistemic_curiosity_nlp.benchmark import METHODS
    from epistemic_curiosity_nlp.thresholds import METHOD_GATE_SCORE, evaluate_posthoc_gate

    th = load_preregistered_thresholds()
    docs, qs = generate_benchmark_instance("lexical_decoy_trap", seed=5305, n_queries=4, template_split="dev")
    for m in METHODS:
        recs = [asdict(run_rag_episode(m, docs, q, seed=5305, thresholds=th)) for q in qs]
        stored_acc = sum(int(r["calibrated_correct"]) for r in recs) / len(recs)
        score_key = METHOD_GATE_SCORE[m]
        if score_key == "none":
            post_acc = evaluate_posthoc_gate(recs, "final_epistemic", 1e9)
        else:
            post_acc = evaluate_posthoc_gate(recs, score_key, th.abstain_threshold_for(m))
        assert abs(stored_acc - post_acc) < 1e-12, f"Parity mismatch on {m}: stored={stored_acc} post={post_acc}"


# ==============================================================================
# Round-8 Audit Remediation Tests (B1-B12) - Fresh wordings, DEV-only seeds 5400+
# ==============================================================================


def test_r8_b1_b6_b7_status_links_and_value_negation() -> None:
    """Round-8 B1/B6/B7:
    - 'Earlier X readings have been superseded', 'The X brochure was withdrawn', 'withdrew the travel claims'
      never self-deprecate the new reading; 'superseded in May 2024' works; 'The 90 ms reading was superseded
      by the 12 ms reading' resolves cleanly; a lone retracted reading abstains!
    - Negated component-first links ('VexaCore34 is not used by KestrelNet12') work with exact polarity;
      'May' date links work; comma asides work; non-dependency comparatives/alternatives/successors rejected.
    - Value negation is clause-scoped (subordinate 'while/when' and semicolon clauses never flip main reading).
    """
    from epistemic_curiosity_nlp.rag_agent import compute_belief_uncertainty_for_claims

    aud = SheafConsistencyAuditor()
    old_doc = Document("old", "Note", "ApexCore51 reported latency of 90 ms. Dated 2024-02-01.", 10)

    # 1. B1: Three Round-8 G1 regression sentences on NEW doc -> NONE self-deprecates!
    for idx, extra in enumerate(
        (
            "Earlier ApexCore51 readings have been superseded.",
            "The ApexCore51 brochure was withdrawn.",
            "The team withdrew the travel claims.",
        )
    ):
        new_doc = Document(
            f"new_{idx}",
            "Note",
            f"ApexCore51 reported latency of 12 ms. Dated 2024-08-15. {extra}",
            16,
        )
        claims = extract_claims(old_doc) + extract_claims(new_doc)
        new_c = [c for c in claims if c.doc_id == new_doc.doc_id]
        assert new_c and not new_c[0].is_deprecated, f"Self-deprecated on: {extra}"
        ws = aud.analyze(claims, prefer_latest=True)
        assert len(ws) == 1 and ws[0].resolved and ws[0].resolution_doc_id == new_doc.doc_id

    # 2. B1: Month 'May' is NOT a modal verb; passive 'The 90 ms reading was superseded by the 12 ms reading'
    d_may_old = Document(
        "may_old",
        "Note",
        "ApexCore51 reported latency of 90 ms. This reading was superseded in May 2024.",
        14,
    )
    d_may_new = Document("may_new", "Note", "ApexCore51 reported latency of 12 ms.", 8)
    ws_may = aud.analyze(extract_claims(d_may_old) + extract_claims(d_may_new))
    assert len(ws_may) == 1 and ws_may[0].resolved and ws_may[0].resolution_doc_id == "may_new"

    d_pass_sup = Document(
        "pass_sup",
        "Note",
        "ApexCore51 reported latency of 12 ms. The 90 ms reading was superseded by the 12 ms reading.",
        16,
    )
    ws_ps = aud.analyze(extract_claims(old_doc) + extract_claims(d_pass_sup))
    assert len(ws_ps) == 1 and ws_ps[0].resolved and ws_ps[0].resolution_doc_id == "pass_sup"

    # 3. B1: Lone retracted reading MUST abstain!
    d_lone_ret = Document(
        "lone_ret",
        "Note",
        "ApexCore51 reported latency of 12 ms. This reading was later retracted.",
        12,
    )
    u_lone = compute_belief_uncertainty_for_claims("What is the latency of ApexCore51?", [d_lone_ret])
    assert u_lone.best_candidate is None, f"Answered lone retracted claim: {u_lone}"

    # 4. B6: Component-first negated links (neg_scope!), 'May' dated links, comma asides, 'in' links, non-links!
    c_neg_comp = extract_claims(Document("nc", "R", "VexaCore34 is not used by KestrelNet12.", 8))
    assert any(c.polarity < 0.0 and {c.subject, c.value} == {"KestrelNet12", "VexaCore34"} for c in c_neg_comp)

    c_may_link = extract_claims(Document("ml", "R", "KestrelNet12 uses VexaCore34 as of May 2025.", 8))
    assert any(c.subject == "KestrelNet12" and c.value == "VexaCore34" and c.polarity > 0.0 for c in c_may_link)

    c_aside = extract_claims(Document("as", "R", "KestrelNet12, benchmarked in March, runs on VexaCore34.", 9))
    assert any(c.subject == "KestrelNet12" and c.value == "VexaCore34" and c.polarity > 0.0 for c in c_aside)

    c_inside = extract_claims(Document("ins", "R", "VexaCore34 is mounted in KestrelNet12.", 7))
    assert any(c.subject == "KestrelNet12" and c.value == "VexaCore34" and c.polarity > 0.0 for c in c_inside)

    for idx, bad_sent in enumerate(
        (
            "KestrelNet12 is an alternative to NimbusGrid44.",
            "KestrelNet12 is the successor to NimbusGrid44.",
            "KestrelNet12 is similar to NimbusGrid44.",
            "KestrelNet12 was preferred to NimbusGrid44.",
            "KestrelNet12 lost to NimbusGrid44 in throughput trials.",
        )
    ):
        cl = extract_claims(Document(f"nl_{idx}", "R", bad_sent, 9))
        pos_l = [c for c in cl if c.polarity > 0.0 and c.predicate in ("uses", "operates_on", "depends_on", "relies_on", "connects_to", "linked_to")]
        assert not pos_l, f"False positive link on {bad_sent!r}: {pos_l}"

    # 5. B7: Clause-scoped value negation
    for idx, sent in enumerate(
        (
            "VexaCore34 reported latency of 12 ms while the spare fan was not running.",
            "The spare fan was not running when VexaCore34 reported latency of 12 ms.",
            "VexaCore34 could not be stopped; it reported latency of 12 ms.",
        )
    ):
        cl = extract_claims(Document(f"vn_{idx}", "R", sent, 14))
        assert any(
            c.subject == "VexaCore34" and c.predicate == "latency" and c.value == "12 ms" and c.polarity > 0.0
            for c in cl
        ), f"False value negation on {sent!r}: {cl}"


def test_r8_b2_b3_question_parser_and_no_heldout_phrases_in_src() -> None:
    """Round-8 B2 & B3: Structural parser handles adjuncts, relative clauses, 'whatever R runs on',
    'last year' temporal modifier, 1-entity 'Which ... is the most recent?', 'now'/'currently',
    3-hop chains, and ZERO heldout/heldout2-only multi-word template phrases appear in auditor.py
    or rag_agent.py.
    """
    import re as _re

    from epistemic_curiosity_nlp import benchmark as bm
    from epistemic_curiosity_nlp.rag_agent import _parse_question, compute_belief_uncertainty_for_claims

    # 1. B2 question parsing cases (G2)
    p1 = _parse_question("During the benchmark, what is the latency of the subsystem used by KestrelNet12?")
    assert p1.target_predicate == "latency" and p1.requested_hops == 1

    p2 = _parse_question("Under the current setup, what is the latency of the subsystem that carries KestrelNet12?")
    assert p2.target_predicate == "latency" and p2.requested_hops == 1

    p3 = _parse_question("What is the latency of the cabinet KestrelNet12 is mounted in?")
    assert p3.target_predicate == "latency" and p3.requested_hops == 1

    p4 = _parse_question("What is the latency of whatever KestrelNet12 runs on?")
    assert p4.target_predicate == "latency" and p4.requested_hops == 1

    p5 = _parse_question("What was the latency of the subsystem used by KestrelNet12 last year?")
    assert p5.target_predicate == "latency" and p5.requested_hops == 1

    p6 = _parse_question("What is the latency of the chip that drives the subsystem of KestrelNet12?")
    assert p6.target_predicate == "latency" and p6.requested_hops == 2

    p7 = _parse_question("Which latency reading for the subsystem used by KestrelNet12 is the most recent?")
    assert p7.comparison_mode is None and p7.asks_latest and p7.requested_hops == 1

    p8 = _parse_question("What is the latency of the subsystem used by KestrelNet12 now?")
    assert p8.asks_latest and p8.requested_hops == 1

    p9 = _parse_question("What is the latency of the die inside the chip behind the subsystem used by KestrelNet12?")
    assert p9.requested_hops == 3

    # 3-hop chain resolution end-to-end!
    docs_3h = [
        Document("h1", "R", "KestrelNet12 uses SubMod21.", 5),
        Document("h2", "R", "SubMod21 runs on ChipCore32.", 5),
        Document("h3", "R", "ChipCore32 is built on SiliconDie43.", 6),
        Document("h4", "R", "SiliconDie43 reported latency of 7 ms.", 6),
    ]
    u3 = compute_belief_uncertainty_for_claims(
        "What is the latency of the die inside the chip behind the subsystem used by KestrelNet12?",
        docs_3h,
    )
    assert u3.best_candidate == "7 ms"

    # 2. B3: Zero >= 3-word HO/HO2-only domain/template phrases in auditor.py or rag_agent.py!
    def _ngrams(split_dict: dict[str, tuple[str, ...]]) -> set[str]:
        out: set[str] = set()
        for tpls in split_dict.values():
            for t in tpls:
                clean = _re.sub(r"\{[a-z_]+\}", " X ", t).lower()
                words = _re.findall(r"[a-z]+", clean)
                for n in (3, 4):
                    for i in range(len(words) - n + 1):
                        g = tuple(words[i : i + n])
                        if "x" not in g:
                            out.add(" ".join(g))
        return out

    dev_g = _ngrams(bm.TEMPLATE_FAMILIES_DEV)
    ho_only = (_ngrams(bm.TEMPLATE_FAMILIES_HELDOUT) | _ngrams(bm.TEMPLATE_FAMILIES_HELDOUT2)) - dev_g
    # Allow strictly generic 3-word English grammar phrases ("has not been", etc.)
    generic_grammar = {"has not been", "does not use", "was not used", "is not used"}
    repo_root = pathlib.Path(__file__).resolve().parents[1]
    for rel in ("src/epistemic_curiosity_nlp/auditor.py", "src/epistemic_curiosity_nlp/rag_agent.py"):
        txt = (repo_root / rel).read_text(encoding="utf-8").lower()
        hits = [p for p in sorted(ho_only - generic_grammar) if _re.search(r"\b" + _re.escape(p) + r"\b", txt)]
        assert not hits, f"Held-out template phrases found in {rel}: {hits[:15]}"


def test_r8_b4_b5_b8_no_comparison_guesses_and_exact_two_way_ci() -> None:
    """Round-8 B4/B5/B8:
    - Incomplete comparison (only 1 side found) NEVER guesses -> abstains 100%.
    - Two-way cluster bootstrap CI in compute_eu_vs_h_ablation uses shared record_abstains
      so identical gate decisions produce exact [0.0, 0.0] CIs and populates within-policy AURC(EU) vs AURC(H).
    """
    from epistemic_curiosity_nlp.analysis import compute_eu_vs_h_ablation
    from epistemic_curiosity_nlp.rag_agent import compute_belief_uncertainty_for_claims

    # 1. B4: Incomplete comparison -> best_candidate is None (never guesses!)
    docs_inc = [
        Document("d1", "R", "KestrelNet12 uses VexaCore34.", 5),
        Document("d2", "R", "VexaCore34 reported latency of 14 ms.", 6),
    ]
    q_inc = "Which system has lower latency: KestrelNet12 or NimbusGrid44?"
    u_inc = compute_belief_uncertainty_for_claims(q_inc, docs_inc)
    assert u_inc.best_candidate is None, f"Guessed incomplete comparison: {u_inc}"

    q_task = QueryTask("q_inc", q_inc, "unanswerable_boundary", "comparison", (), None, seed_entities=("KestrelNet12", "NimbusGrid44"))
    ep_inc = run_rag_episode("c_q_hybrid_curiosity", docs_inc, q_task, seed=5401)
    assert ep_inc.abstained and ep_inc.predicted_answer is None

    # 2. B5 & B8: Synthetic records with unresolved conflicts where EU & H agree 100% -> BOTH CIs are [0.0, 0.0]!
    recs = []
    for seed in range(10):
        for q_i in range(4):
            has_conf = q_i == 0
            recs.append(
                {
                    "method": "c_q_hybrid_curiosity",
                    "regime": "contradiction_audit",
                    "seed": seed,
                    "query_id": f"s{seed}_q{q_i}",
                    "best_candidate": "12 ms",
                    "candidate_matches_gold": not has_conf,
                    "is_unanswerable": has_conf,
                    "forced_tie_abstain": False,
                    "has_unresolved_conflict": has_conf,
                    "rule_only_answerable": not has_conf,
                    "final_epistemic": 0.40 if has_conf else 0.10,
                    "final_total_entropy": 0.90 if has_conf else 0.30,
                    "abstained": has_conf,
                    "calibrated_correct": True,
                }
            )
    ab = compute_eu_vs_h_ablation(recs, recs)
    cmp = ab["c_q_hybrid_curiosity"]
    assert cmp["heldout_diff_eu_minus_h"] == 0.0
    assert cmp["diff_ci_low"] == 0.0 and cmp["diff_ci_high"] == 0.0
    assert cmp["diff_ci_low_two_way"] == 0.0 and cmp["diff_ci_high_two_way"] == 0.0
    assert "within_aurc_eu" in cmp and "within_aurc_h" in cmp and "within_aurc_h_minus_eu" in cmp


def test_r8_b9_b10_b11_b12_verifier_metrics_copies_markdown_mcp(tmp_path: pathlib.Path) -> None:
    """Round-8 B9/B10/B11/B12:
    - Verifier rejects duplicate markers, stray table rows outside markers, and empty manifest/symbolic files.
    - Hardware codes H100/RTX4090 accepted; 'idle power' distinct from 'power'; 'memory of the power unit'
      parses 'memory'; 'Measured by the night shift on 2025-03-04' extracts date; 'should reach latency of 5 ms'
      and 'Latency target for X: 5 ms' rejected.
    - Two differently-wrapped forwards (and re-dated forward) of an original cluster into 1 source.
    - Multi-system Markdown chunking carries nearest heading; '| Chip | Latency (ms) |' & bullet '(was 90 ms)' work.
    - ecnlp_detect_contradictions returns error on empty dir; token_budget=1 reads 0 docs.
    """
    import importlib.util
    import os
    import shutil

    from epistemic_curiosity_nlp.auditor import load_documents_from_paths
    from epistemic_curiosity_nlp.mcp_server import handle_jsonrpc_message
    from epistemic_curiosity_nlp.rag_agent import (
        _cluster_duplicate_docs,
        _parse_question,
        compute_belief_uncertainty_for_claims,
    )

    # 1. B9: Verifier rejects duplicate markers, stray rows, empty manifest, empty symbolic_verification
    repo_root = pathlib.Path(__file__).resolve().parents[1]
    vpath = repo_root / "experiments" / "verify_readme_tables.py"
    spec = importlib.util.spec_from_file_location("verify_readme_tables_r8", vpath)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    vdir = tmp_path / "vrepo"
    shutil.copytree(repo_root / "results", vdir / "results")
    blocks = mod.render_all_tables(vdir)
    base_readme = "\n\n".join(
        f"<!-- AUTO:{k}:START -->\n{v}\n<!-- AUTO:{k}:END -->" for k, v in blocks.items()
    )
    (vdir / "README.md").write_text(base_readme, encoding="utf-8")
    assert mod.verify_readme(vdir) == []

    # Stray row immediately after TABLE_1 END
    (vdir / "README.md").write_text(
        base_readme.replace("<!-- AUTO:TABLE_1:END -->", "<!-- AUTO:TABLE_1:END -->\n| fake | 99% |"),
        encoding="utf-8",
    )
    assert any("STRAY" in e for e in mod.verify_readme(vdir))

    # Empty manifest.json
    (vdir / "README.md").write_text(base_readme, encoding="utf-8")
    orig_man = (vdir / "results/manifest.json").read_text(encoding="utf-8")
    (vdir / "results/manifest.json").write_text("{}", encoding="utf-8")
    assert any("manifest.json" in e for e in mod.verify_readme(vdir))
    (vdir / "results/manifest.json").write_text(orig_man, encoding="utf-8")

    # Empty symbolic_verification.json
    (vdir / "results/symbolic_verification.json").write_text("[]", encoding="utf-8")
    assert any("symbolic_verification.json" in e for e in mod.verify_readme(vdir))

    # 2. B10: H100/RTX4090, idle power vs power, 'memory of the power unit', night shift date, targets
    c_gpu = extract_claims(Document("gpu", "R", "H100 reported power of 700 W. RTX4090 reported latency of 4 ms.", 12))
    assert any(c.subject == "H100" and c.value == "700 W" for c in c_gpu)
    assert any(c.subject == "RTX4090" and c.value == "4 ms" for c in c_gpu)

    d_idle = Document("idle", "R", "VexaCore34 idle power is 45 W.", 7)
    u_plain_p = compute_belief_uncertainty_for_claims("What is the power of VexaCore34?", [d_idle])
    u_idle_p = compute_belief_uncertainty_for_claims("What is the idle power of VexaCore34?", [d_idle])
    assert u_plain_p.best_candidate is None
    assert u_idle_p.best_candidate == "45 W"

    assert _parse_question("What is the memory of the power unit used by KestrelNet12?").target_predicate == "memory"

    c_shift = extract_claims(Document("sh", "R", "VexaCore34 reported latency of 14 ms. Measured by the night shift on 2025-03-04.", 14))
    assert c_shift and c_shift[0].published_date == "2025-03-04"

    for idx, tgt in enumerate(("VexaCore34 should reach latency of 5 ms.", "Latency target for VexaCore34: 5 ms.")):
        cl_t = extract_claims(Document(f"tgt_{idx}", "R", tgt, 8))
        assert not [c for c in cl_t if c.predicate == "latency"], f"Extracted target as reading: {tgt!r} -> {cl_t}"

    # 3. B11/C1: Two differently-wrapped forwards of a substantive report (>= 20 shingles) collapse into 1 source!
    orig = (
        "Dated 2025-02-10. KestrelNet12 uses VexaCore34 across rack telemetry lines in building four, "
        "confirmed during thermal calibration sweeps across production compute shelves after cold soak testing."
    )
    fwd1 = f"Forwarded from Ops Desk: {orig}"
    fwd2 = f"Copied for quarterly archive log: {orig}"
    cl_fwds = _cluster_duplicate_docs(["o", "f1", "f2"], {"o": orig, "f1": fwd1, "f2": fwd2})
    assert len(cl_fwds) == 1, f"Wrapped forwards of substantive report inflated source count: {cl_fwds}"

    # 4. B12: Multi-system Markdown chunk nearest heading + Chip/Latency (ms) table + bullet (was 90 ms)
    md_dir = tmp_path / "md_docs"
    md_dir.mkdir()
    md_body = (
        "# AlphaSys11\n\n"
        + ("Routine diagnostic telemetry line for first rack bay. " * 22)
        + "\n\n# BetaSys22\n\n"
        + ("Secondary commissioning narrative for second rack bay. " * 22)
        + "\n\n- latency: 12 ms (was 90 ms)\n\n"
        + "| Chip | Latency (ms) |\n|---|---|\n| NovaChip55 | 14 |\n"
    )
    (md_dir / "multi.md").write_text(md_body, encoding="utf-8")
    md_docs = load_documents_from_paths([md_dir], chunk_words=100)
    md_claims = [c for d in md_docs for c in extract_claims(d)]
    assert any(c.subject == "BetaSys22" and c.predicate == "latency" and c.value == "12 ms" for c in md_claims), md_claims
    assert not any(c.subject == "AlphaSys11" and c.value == "12 ms" for c in md_claims), md_claims
    assert any(c.subject == "NovaChip55" and c.predicate == "latency" and c.value == "14 ms" for c in md_claims), md_claims

    # 5. B12: MCP ecnlp_detect_contradictions on empty directory returns error + token_budget=1 reads 0 docs
    empty_dir = tmp_path / "empty_dir"
    empty_dir.mkdir()
    old_v = os.environ.get("ECNLP_ALLOWED_ROOTS")
    os.environ["ECNLP_ALLOWED_ROOTS"] = str(tmp_path)
    try:
        mcp_emp = handle_jsonrpc_message(
            {
                "jsonrpc": "2.0",
                "id": 21,
                "method": "tools/call",
                "params": {"name": "ecnlp_detect_contradictions", "arguments": {"paths": [str(empty_dir)]}},
            }
        )
        assert mcp_emp is not None and mcp_emp["result"].get("isError") is True
    finally:
        if old_v is None:
            os.environ.pop("ECNLP_ALLOWED_ROOTS", None)
        else:
            os.environ["ECNLP_ALLOWED_ROOTS"] = old_v

    tiny_doc = [Document("d0", "R", "VexaCore34 reported latency of 14 ms across ten runs.", 9)]
    q_tiny = QueryTask("qt", "What is the latency of VexaCore34?", "clean_multihop", "inference", (), "14 ms", seed_entities=("VexaCore34",))
    ep_tiny = run_rag_episode("c_q_hybrid_curiosity", tiny_doc, q_tiny, seed=5403, token_budget=1)
    assert ep_tiny.total_tokens_read == 0 and ep_tiny.abstained


# ==============================================================================
# Round-9 Audit Remediation Tests (C1-C11) - Fresh wordings, DEV-only seeds 5500+
# ==============================================================================


def test_r9_c1_source_counting_monotonicity_and_short_notes() -> None:
    """Round-9 C1/J1 & J10:
    - Adding a 1-line note repeating the true link NEVER collapses 3 independent dated true reports
      into 1 source or flips a 3-vs-2 majority to the false answer!
    - Property test over 30 randomized corpora: adding a page supporting the winning side never
      lowers the winning side's independent source count.
    - Deduplicating 4,000 pages finishes in < 1.0 s (J10).
    """
    import time

    from epistemic_curiosity_nlp.rag_agent import (
        _cluster_duplicate_docs,
        compute_belief_uncertainty_for_claims,
    )

    # 1. Exact J1 regression check: 3 independent dated true reports + 2 false + 1 short true note
    base_docs = [
        Document("t1", "R", "Dated 2024-01-12. Operations log alpha recorded bench wiring across bay one. KestrelNet12 uses VexaCore34.", 16),
        Document("t2", "R", "Dated 2024-04-18. Metrology dossier beta audited shelf cooling in wing two. KestrelNet12 uses VexaCore34.", 16),
        Document("t3", "R", "Dated 2024-07-22. Field ledger gamma inspected rack firmware in hall three. KestrelNet12 uses VexaCore34.", 16),
        Document("f1", "R", "Dated 2024-02-05. Draft note delta listed prototype boards in annex four. KestrelNet12 uses QuorvaChip77.", 16),
        Document("f2", "R", "Dated 2024-05-19. Inventory sheet epsilon logged spare cages in vault five. KestrelNet12 uses QuorvaChip77.", 16),
        Document("v1", "R", "VexaCore34 reported latency of 12 ms.", 6),
        Document("v2", "R", "QuorvaChip77 reported latency of 90 ms.", 6),
    ]
    q = "What is the latency of the subsystem used by KestrelNet12?"
    u_base = compute_belief_uncertainty_for_claims(q, base_docs)
    assert u_base.best_candidate == "12 ms"

    for extra_note in (
        Document("n1", "R", "KestrelNet12 uses VexaCore34.", 4),
        Document("n2", "R", "Dated 2024-09-01. KestrelNet12 uses VexaCore34.", 6),
    ):
        u_plus = compute_belief_uncertainty_for_claims(q, [*base_docs, extra_note])
        assert u_plus.best_candidate == "12 ms", f"Short true note flipped answer: {u_plus}"

    # 2. Property test over 30 randomized corpora: adding a supporting doc never lowers source count!
    rng = np.random.default_rng(5501)
    vocab = [
        "corridor", "telemetry", "sensor", "switch", "cabinet", "shelf", "ledger", "inspection",
        "thermal", "voltage", "chassis", "fixture", "archive", "console", "harness", "panel",
        "protocol", "gateway", "bridge", "relay", "module", "kernel", "metric", "probe",
    ]
    for trial in range(30):
        n_docs = int(rng.integers(2, 6))
        texts: dict[str, str] = {}
        for i in range(n_docs):
            filler = " ".join(rng.choice(vocab, size=int(rng.integers(10, 22))).tolist())
            texts[f"d{i}"] = f"Dated 2024-0{i + 1}-15. {filler}. KestrelNet12 uses VexaCore34."
        before_cnt = len(_cluster_duplicate_docs(list(texts.keys()), texts))
        # Add either a short note, a copy, or a brand-new report supporting the same link
        mode = trial % 3
        if mode == 0:
            texts["extra"] = "KestrelNet12 uses VexaCore34."
        elif mode == 1:
            texts["extra"] = f"Forwarded: {texts['d0']}"
        else:
            filler = " ".join(rng.choice(vocab, size=18).tolist())
            texts["extra"] = f"Dated 2024-11-20. {filler}. KestrelNet12 uses VexaCore34."
        after_cnt = len(_cluster_duplicate_docs(list(texts.keys()), texts))
        assert after_cnt >= before_cnt, f"Adding supporting doc dropped cluster count {before_cnt} -> {after_cnt}"

    # 3. J10 performance: 4,000 pages clustered in < 1.0 s!
    bulk_texts = {
        f"b{i}": f"Dated 2024-01-{(i % 28) + 1:02d}. Bench note {i % 50} logged chassis rack {i % 40}. KestrelNet12 uses VexaCore34."
        for i in range(4000)
    }
    t0 = time.perf_counter()
    cl_bulk = _cluster_duplicate_docs(list(bulk_texts.keys()), bulk_texts)
    elapsed = time.perf_counter() - t0
    assert len(cl_bulk) >= 10 and elapsed < 1.0, f"4,000-page clustering too slow: {elapsed:.2f}s"


def test_r9_c5_c6_c7_uncertain_depth_status_negation_and_links() -> None:
    """Round-9 C5/C6/C7 (J3, J4, J5, J7):
    - C5/J7: Trailing adjuncts after root don't add hops; 2-part question works; uncertain-depth
      unseen question falls back to unambiguous linked component while raising uncertainty.
    - C6/J3: 'The original X measurements were withdrawn', 'The 2023 X measurements were superseded',
      'The X temperature figures were retracted' never self-deprecate latency; 'has been retracted',
      'RETRACTED.', 'This reading was wrong' DO abstain; 'corrected to 15 ms' updates value.
    - C7/J4/J5: 'and'/'but' clause value negation; copular/passive-in non-links; ticket/FY/PO codes;
      parenthetical link aside.
    """
    from epistemic_curiosity_nlp.rag_agent import _parse_question, compute_belief_uncertainty_for_claims

    aud = SheafConsistencyAuditor()

    # 1. C5/J7: Trailing adjuncts + 2-part question + uncertain-depth fallback
    docs_1h = [
        Document("l1", "R", "KestrelNet12 uses VexaCore34.", 5),
        Document("v1", "R", "VexaCore34 reported latency of 14 ms.", 6),
    ]
    for q_adj in (
        "What is the latency of the subsystem used by KestrelNet12 as printed in the manual?",
        "What is the latency of the subsystem used by KestrelNet12 installed in the north hall?",
        "What is the latency of the subsystem used by KestrelNet12 inside the lab?",
        "Which subsystem does KestrelNet12 use, and what is its latency?",
    ):
        pq = _parse_question(q_adj)
        assert pq.requested_hops == 1, f"Wrong hop count on {q_adj!r}: {pq}"
        u = compute_belief_uncertainty_for_claims(q_adj, docs_1h)
        assert u.best_candidate == "14 ms", f"Failed on {q_adj!r}: {u}"

    # Uncertain-depth unseen phrasing falls back to unambiguous linked component (and stays higher EU than direct)
    q_unseen = "For KestrelNet12, please look up the latency figure from the piece it talks to."
    u_unseen = compute_belief_uncertainty_for_claims(q_unseen, docs_1h)
    u_known = compute_belief_uncertainty_for_claims("What is the latency of the subsystem used by KestrelNet12?", docs_1h)
    assert u_unseen.best_candidate == "14 ms" and u_unseen.epistemic > u_known.epistemic
    # Direct 0-hop question still abstains cleanly!
    assert compute_belief_uncertainty_for_claims("What is the latency of KestrelNet12?", docs_1h).best_candidate is None

    # 2. C6/J3: Status sentences on NEW report never self-deprecate; 'has been retracted' / 'RETRACTED.' / 'corrected to'
    old_d = Document("o", "N", "ApexCore51 reported latency of 90 ms. Dated 2024-02-01.", 10)
    for idx, safe_extra in enumerate(
        (
            "The original ApexCore51 measurements were withdrawn.",
            "The 2023 ApexCore51 measurements were superseded.",
            "The ApexCore51 temperature figures were retracted after the sensor failed.",
        )
    ):
        new_d = Document(f"n_{idx}", "N", f"ApexCore51 reported latency of 12 ms. Dated 2024-08-15. {safe_extra}", 18)
        ws = aud.analyze(extract_claims(old_d) + extract_claims(new_d), prefer_latest=True)
        assert len(ws) == 1 and ws[0].resolved and ws[0].resolution_doc_id == new_d.doc_id, f"Failed on {safe_extra}"

    for idx, ret_text in enumerate(
        (
            "ApexCore51 reported latency of 12 ms. The ApexCore51 reading has been retracted.",
            "ApexCore51 reported latency of 12 ms. RETRACTED.",
            "ApexCore51 reported latency of 12 ms. This reading was wrong.",
        )
    ):
        u_r = compute_belief_uncertainty_for_claims("What is the latency of ApexCore51?", [Document(f"r_{idx}", "N", ret_text, 12)])
        assert u_r.best_candidate is None, f"Failed to abstain on {ret_text!r}: {u_r}"

    d_corr = Document("corr", "N", "ApexCore51 reported latency of 90 ms. This reading was later corrected to 15 ms.", 14)
    u_corr = compute_belief_uncertainty_for_claims("What is the latency of ApexCore51?", [d_corr])
    assert u_corr.best_candidate == "15 ms", f"Failed 'corrected to': {u_corr}"

    # 3. C7/J4: Coordinated 'and'/'but' value negation
    for idx, sent in enumerate(
        (
            "VexaCore34 reported latency of 12 ms, and the spare fan was not running.",
            "The spare fan was not running, but VexaCore34 reported latency of 12 ms.",
            "VexaCore34 reported latency of 12 ms and never overheated.",
        )
    ):
        cl = extract_claims(Document(f"j4_{idx}", "R", sent, 14))
        assert any(c.subject == "VexaCore34" and c.value == "12 ms" and c.polarity > 0 for c in cl), f"Dropped {sent!r}: {cl}"

    # 4. C7/J5: Copular & passive-in non-links, reference codes, parenthetical aside
    for idx, bad_l in enumerate(
        (
            "KestrelNet12 is a cheaper alternative to NimbusGrid44.",
            "KestrelNet12 is the direct successor to NimbusGrid44.",
            "KestrelNet12 is very similar to NimbusGrid44.",
            "KestrelNet12 came second to NimbusGrid44.",
            "KestrelNet12 is superior in most respects to NimbusGrid44.",
            "NimbusGrid44 is mentioned in KestrelNet12 training slides.",
        )
    ):
        cl = extract_claims(Document(f"j5_bad_{idx}", "R", bad_l, 10))
        pos_links = [c for c in cl if c.polarity > 0 and c.predicate in ("uses", "operates_on", "depends_on", "relies_on", "connects_to", "linked_to")]
        assert not pos_links, f"Spurious link from {bad_l!r}: {pos_links}"

    c_tkt = extract_claims(Document("tkt", "R", "KestrelNet12 uses VexaCore34 (ticket INC4021).", 7))
    assert any(c.subject == "KestrelNet12" and c.value == "VexaCore34" and c.polarity > 0 for c in c_tkt)
    assert not any(c.value == "INC4021" or c.subject == "INC4021" for c in c_tkt)

    for idx, code_val in enumerate(("In FY25, VexaCore34 reported latency of 12 ms.", "Order PO4512: VexaCore34 reported latency of 12 ms.")):
        cl = extract_claims(Document(f"cv_{idx}", "R", code_val, 10))
        assert any(c.subject == "VexaCore34" and c.value == "12 ms" for c in cl), f"Dropped reading with code {code_val!r}: {cl}"

    c_paren = extract_claims(Document("par", "R", "KestrelNet12 (benchmarked in March) runs on VexaCore34.", 8))
    assert any(c.subject == "KestrelNet12" and c.value == "VexaCore34" and c.polarity > 0 for c in c_paren)


def test_r9_c8_c9_c10_c11_verifier_markdown_qualifiers_and_cli_mcp(tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Round-9 C8/C9/C10/C11 (J6, J8, J9, J10):
    - C8: Verifier catches git_dirty=True, zero git_sha, wrong prereg hash, low episode count,
      stub symbolic checks, tampered summary vs archive, comment-hidden markers, and stray rows before/indented.
    - C9/J8: Long Markdown heading stack preserves parent entity, separates nested systems, skips fenced code blocks.
    - C10/J9: Post-nominal & general statistical qualifiers ('when idle', 'in sleep mode', 'maximum'/'average'/'minimum').
    - C11/J10: CLI budget=1 prints '0 tokens read', MCP omits 'calibrated_correct', bullet '(was' linear time.
    """
    import importlib.util
    import os
    import shutil
    import time

    from epistemic_curiosity_nlp.auditor import load_documents_from_paths
    from epistemic_curiosity_nlp.cli import main as cli_main
    from epistemic_curiosity_nlp.mcp_server import handle_jsonrpc_message
    from epistemic_curiosity_nlp.rag_agent import compute_belief_uncertainty_for_claims

    # 1. C8: Deep verify_readme_tables.py fuzz checks
    repo_root = pathlib.Path(__file__).resolve().parents[1]
    vpath = repo_root / "experiments" / "verify_readme_tables.py"
    spec = importlib.util.spec_from_file_location("verify_readme_tables_r9", vpath)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    vdir = tmp_path / "vrepo"
    shutil.copytree(repo_root / "results", vdir / "results")
    blocks = mod.render_all_tables(vdir)
    base_readme = "## Pre-Registered Benchmark Results\n\n" + "\n\n".join(
        f"<!-- AUTO:{k}:START -->\n{v}\n<!-- AUTO:{k}:END -->" for k, v in blocks.items()
    )
    (vdir / "README.md").write_text(base_readme, encoding="utf-8")
    assert mod.verify_readme(vdir) == []

    # Stray row BEFORE table / indented by space / after prose
    (vdir / "README.md").write_text(
        base_readme.replace("<!-- AUTO:TABLE_1:START -->", "  | stray | 99% |\n<!-- AUTO:TABLE_1:START -->"),
        encoding="utf-8",
    )
    assert any("STRAY" in e for e in mod.verify_readme(vdir))

    # Hidden inside enclosing HTML comment
    (vdir / "README.md").write_text(
        base_readme.replace("<!-- AUTO:TABLE_1:START -->", "<!-- hidden <!-- AUTO:TABLE_1:START -->"),
        encoding="utf-8",
    )
    assert mod.verify_readme(vdir)

    # Manifest git_dirty=True, zero SHA, and stub symbolic file
    (vdir / "README.md").write_text(base_readme, encoding="utf-8")
    man_p = vdir / "results/manifest.json"
    orig_man = json.loads(man_p.read_text(encoding="utf-8"))

    bad_man = json.loads(json.dumps(orig_man))
    bad_man["git"]["git_dirty"] = True
    man_p.write_text(json.dumps(bad_man), encoding="utf-8")
    assert any("git_dirty" in e for e in mod.verify_readme(vdir))

    bad_man2 = json.loads(json.dumps(orig_man))
    bad_man2["git"]["git_sha"] = "0" * 40
    man_p.write_text(json.dumps(bad_man2), encoding="utf-8")
    assert any("git_sha" in e for e in mod.verify_readme(vdir))

    bad_man3 = json.loads(json.dumps(orig_man))
    bad_man3["total_episodes"] = 1
    man_p.write_text(json.dumps(bad_man3), encoding="utf-8")
    assert any("total_episodes" in e for e in mod.verify_readme(vdir))
    man_p.write_text(json.dumps(orig_man), encoding="utf-8")

    sym_p = vdir / "results/symbolic_verification.json"
    orig_sym = sym_p.read_text(encoding="utf-8")
    sym_p.write_text(json.dumps([{"passed": True}] * 5), encoding="utf-8")
    assert any("symbolic_verification.json" in e for e in mod.verify_readme(vdir))
    sym_p.write_text(orig_sym, encoding="utf-8")

    # Tampered summary JSON vs untouched .jsonl.gz archive!
    sum_p = vdir / "results/aggregated_summary.json"
    orig_sum = sum_p.read_text(encoding="utf-8")
    tampered_sum = json.loads(orig_sum)
    tampered_sum["heldout"]["overall_by_method"]["fisher_rao_retrieval_rag"]["calibrated_acc"]["mean"] = 0.999
    sum_p.write_text(json.dumps(tampered_sum), encoding="utf-8")
    assert any("recomputed" in e for e in mod.verify_readme(vdir))
    sum_p.write_text(orig_sum, encoding="utf-8")

    # 2. C9/J8: Long Markdown heading stack + nested multi-system headings + fenced code block
    md_dir = tmp_path / "md_j8"
    md_dir.mkdir()
    (md_dir / "long_parent.md").write_text(
        "# VexaCore34\n\n"
        + ("Commissioning telemetry log paragraph for first test sweep. " * 24)
        + "\n\n## Bench results for week nine\n\n"
        + ("Extended runtime notes describing chamber airflow and sensors. " * 24)
        + "\n\n- latency: 12 ms\n",
        encoding="utf-8",
    )
    (md_dir / "nested.md").write_text(
        "# Lab\n\n## VexaCore34\n### Results\n- latency: 12 ms\n\n## NovaChip55\n### Results\n- latency: 44 ms\n",
        encoding="utf-8",
    )
    (md_dir / "codeblock.md").write_text(
        "# VexaCore34\n\n```bash\n# NovaChip55 setup\necho ok\n```\n\n- latency: 18 ms\n",
        encoding="utf-8",
    )
    md_docs = load_documents_from_paths([md_dir], chunk_words=100)
    md_claims = [c for d in md_docs for c in extract_claims(d)]
    assert any(c.subject == "VexaCore34" and c.value == "12 ms" for c in md_claims)
    assert not any("Bench results" in c.subject for c in md_claims)
    assert any(c.subject == "NovaChip55" and c.value == "44 ms" for c in md_claims)
    assert any(c.subject == "VexaCore34" and c.value == "18 ms" for c in md_claims)
    assert not any(c.subject == "NovaChip55" and c.value == "18 ms" for c in md_claims)

    # 3. C10/J9: Post-nominal & general statistical qualifiers
    d_q1 = Document("q1", "R", "VexaCore34 drew 5 W of power when idle.", 8)
    d_q2 = Document("q2", "R", "VexaCore34 reported power of 5 W in sleep mode.", 9)
    d_q3 = Document("q3", "R", "VexaCore34 reported maximum latency of 80 ms.", 7)
    assert compute_belief_uncertainty_for_claims("What is the power of VexaCore34?", [d_q1]).best_candidate is None
    assert compute_belief_uncertainty_for_claims("What is the idle power of VexaCore34?", [d_q1]).best_candidate == "5 W"
    assert compute_belief_uncertainty_for_claims("What is the power of VexaCore34?", [d_q2]).best_candidate is None
    assert compute_belief_uncertainty_for_claims("What is the sleep power of VexaCore34?", [d_q2]).best_candidate == "5 W"
    assert compute_belief_uncertainty_for_claims("What is the average latency of VexaCore34?", [d_q3]).best_candidate is None
    assert compute_belief_uncertainty_for_claims("What is the minimum latency of VexaCore34?", [d_q3]).best_candidate is None
    assert compute_belief_uncertainty_for_claims("What is the maximum latency of VexaCore34?", [d_q3]).best_candidate == "80 ms"

    # 4. C11/J10: CLI budget=1 prints '0 tokens read', MCP omits 'calibrated_correct', bullet '(was' linear time
    sample_p = tmp_path / "one.md"
    sample_p.write_text("# VexaCore34\nVexaCore34 reported latency of 14 ms across repeated runs in bay one.\n", encoding="utf-8")
    rc = cli_main(["query", "What is the latency of VexaCore34?", "--corpus", str(sample_p), "--budget", "1"])
    assert rc == 0
    captured = capsys.readouterr().out
    assert "0 tokens read" in captured

    old_v = os.environ.get("ECNLP_ALLOWED_ROOTS")
    os.environ["ECNLP_ALLOWED_ROOTS"] = str(tmp_path)
    try:
        mcp_q = handle_jsonrpc_message(
            {
                "jsonrpc": "2.0",
                "id": 31,
                "method": "tools/call",
                "params": {
                    "name": "ecnlp_query_documents",
                    "arguments": {"question": "What is the latency of VexaCore34?", "paths": [str(sample_p)]},
                },
            }
        )
        assert mcp_q is not None and not mcp_q["result"].get("isError")
        payload_q = json.loads(mcp_q["result"]["content"][0]["text"])
        assert "calibrated_correct" not in payload_q
    finally:
        if old_v is None:
            os.environ.pop("ECNLP_ALLOWED_ROOTS", None)
        else:
            os.environ["ECNLP_ALLOWED_ROOTS"] = old_v

    t_b0 = time.perf_counter()
    _ = extract_claims(Document("dos", "R", "- latency: 12 ms " + "(was " * 32000, 32005))
    assert (time.perf_counter() - t_b0) < 0.25


# ==============================================================================
# Round-10 Audit Remediation Tests (D1-D10) - Property tests + neighbor suites
# ==============================================================================


def test_r10_d1_redated_wrapped_forwards_property() -> None:
    """Round-10 D1/K1: Property test over 30 randomized corpora — adding wrapped, re-dated,
    or undated forwards of ANY substantive page (>= 20 shingles) NEVER changes the winning
    answer or inflates source count, while a short 1-line note still never collapses 3 true reports!
    """
    from epistemic_curiosity_nlp.rag_agent import compute_belief_uncertainty_for_claims

    q = "What is the latency of the subsystem used by KestrelNet12?"
    t1 = (
        "Dated 2024-01-12. Operations team alpha verified shelf cabling and telemetry routing "
        "across production bays after thermal stabilization in building one. KestrelNet12 uses VexaCore34."
    )
    t2 = (
        "Dated 2024-04-18. Metrology crew beta audited power rails and interconnect firmware "
        "during commissioning sweeps in corridor two. KestrelNet12 uses VexaCore34."
    )
    f1 = (
        "Dated 2024-02-05. Preliminary draft gamma described prototype chassis harness wiring "
        "assembled during early bench integration and commissioning checks in annex four after power-on. KestrelNet12 uses QuorvaChip77."
    )
    base_docs = [
        Document("t1", "R", t1, 26),
        Document("t2", "R", t2, 26),
        Document("f1", "R", f1, 26),
        Document("v1", "R", "VexaCore34 reported latency of 12 ms.", 6),
        Document("v2", "R", "QuorvaChip77 reported latency of 90 ms.", 6),
    ]
    assert compute_belief_uncertainty_for_claims(q, base_docs).best_candidate == "12 ms"

    # Re-dated wrapped forwards AND undated wrapped forwards of the false page MUST NOT flip 12 ms!
    redated_fwds = [
        Document("rf1", "R", f"Forwarded by ops on 2024-09-01: {f1} End of digest.", 34),
        Document("rf2", "R", f"Archive copy logged 2024-11-15: {f1} Filed for review.", 34),
    ]
    undated_fwds = [
        Document("uf1", "R", f"Copied memo without date: {f1} Internal relay.", 32),
        Document("uf2", "R", f"Secondary mirror note: {f1} Shared internally.", 32),
    ]
    assert compute_belief_uncertainty_for_claims(q, [*base_docs, *redated_fwds]).best_candidate == "12 ms"
    assert compute_belief_uncertainty_for_claims(q, [*base_docs, *undated_fwds]).best_candidate == "12 ms"

    # Randomized property test: 30 random corpora with wrapped re-dated/undated copies of losing page
    rng = np.random.default_rng(5601)
    words = [
        "alpha", "bravo", "charlie", "delta", "echo", "foxtrot", "golf", "hotel", "india", "juliet",
        "kilo", "lima", "mike", "november", "oscar", "papa", "quebec", "romeo", "sierra", "tango",
        "uniform", "victor", "whiskey", "xray", "yankee", "zulu", "amber", "cobalt", "quartz", "granite",
    ]
    for trial in range(30):
        w_t1 = " ".join(rng.choice(words[:15], size=22).tolist())
        w_t2 = " ".join(rng.choice(words[10:25], size=22).tolist())
        w_f1 = " ".join(rng.choice(words[15:], size=22).tolist())
        dt_t1 = f"Dated 2024-01-{(trial % 20) + 1:02d}. {w_t1}. KestrelNet12 uses VexaCore34."
        dt_t2 = f"Dated 2024-03-{(trial % 20) + 1:02d}. {w_t2}. KestrelNet12 uses VexaCore34."
        dt_f1 = f"Dated 2024-02-{(trial % 20) + 1:02d}. {w_f1}. KestrelNet12 uses QuorvaChip77."
        docs_t = [
            Document("a", "R", dt_t1, 28),
            Document("b", "R", dt_t2, 28),
            Document("c", "R", dt_f1, 28),
            Document("v1", "R", "VexaCore34 reported latency of 12 ms.", 6),
            Document("v2", "R", "QuorvaChip77 reported latency of 90 ms.", 6),
        ]
        # Add 3 wrapped re-dated & undated copies of the false doc + 1 short note of the true doc
        for k in range(3):
            date_hdr = f"Dated 2025-0{k + 1}-10. " if k < 2 else ""
            docs_t.append(Document(f"cf_{k}", "R", f"{date_hdr}Forwarded note {k}: {dt_f1} Footer {k}.", 36))
        docs_t.append(Document("short_t", "R", "KestrelNet12 uses VexaCore34.", 4))
        u_t = compute_belief_uncertainty_for_claims(q, docs_t)
        assert u_t.best_candidate == "12 ms", f"Trial {trial} flipped: {u_t}"

    # Round-10 D7 (K7): Two independent reports on one shared boilerplate form with different dates
    # and different filled-in inspector sentences remain 2 independent sources (never collapsed to 1!).
    form_body = (
        "Standard hardware inventory verification sheet across production zones while infrastructure "
        "teams inspect cabling diagrams, rack labeling, airflow balance, firmware versions, and "
        "preventive service logs during quarterly compliance checks."
    )
    form_docs = [
        Document("fm1", "R", f"Dated 2024-02-10. Inspector Alice verified bay north. KestrelNet12 uses VexaCore34. {form_body}", 48),
        Document("fm2", "R", f"Dated 2024-08-19. Engineer Bob signed off bay south. KestrelNet12 uses VexaCore34. {form_body}", 48),
        Document("fm_f", "R", f"Dated 2024-04-03. Draft sheet claimed prototype rack. KestrelNet12 uses QuorvaChip77. {form_body}", 48),
        Document("v1", "R", "VexaCore34 reported latency of 12 ms.", 6),
        Document("v2", "R", "QuorvaChip77 reported latency of 90 ms.", 6),
    ]
    # Under Round-11 E2b dual-clustering, strict mode preserves 2 independent form sources while loose
    # mode detects heavy shared boilerplate and safely abstains (NEVER flipping to '90 ms'!).
    from epistemic_curiosity_nlp.rag_agent import _cluster_duplicate_docs

    assert len(_cluster_duplicate_docs(["fm1", "fm2"], {d.doc_id: d.text for d in form_docs}, mode="strict")) == 2
    assert compute_belief_uncertainty_for_claims(q, form_docs).best_candidate in {"12 ms", None}


def test_r10_d2_two_system_and_direct_question_safety() -> None:
    """Round-10 D2/K2:
    - 15+ two-system questions (including unrecognized comparison phrasings) NEVER return a numeric value!
    - 15+ paraphrased direct 0-hop questions about a system with no reading of its own ALL abstain!
    - 'what R is built from' resolves depth-1 cleanly (never root own value, never depth-2 leaf when middle missing).
    - Uncertain-depth component question abstains when BOTH root and component have readings.
    """
    from epistemic_curiosity_nlp.rag_agent import compute_belief_uncertainty_for_claims

    docs_cmp = [
        Document("c1", "R", "VexaCore34 reported latency of 90 ms.", 6),
        Document("c2", "R", "NovaChip55 reported latency of 12 ms.", 6),
    ]
    two_sys_questions = (
        "VexaCore34 versus NovaChip55: which one is quicker in latency?",
        "VexaCore34 and NovaChip55 were both tested. Whose latency came out ahead?",
        "Between VexaCore34 and NovaChip55, which one takes the crown on latency?",
        "VexaCore34 vs NovaChip55: pick the preferred latency option.",
        "Given VexaCore34 and NovaChip55, state which latency is preferable.",
        "Look at VexaCore34 and NovaChip55: which is more responsive on latency?",
        "VexaCore34 compared against NovaChip55 for latency — which should we pick?",
        "We benchmarked VexaCore34 alongside NovaChip55; which latency profile is nicer?",
        "Comparing VexaCore34 with NovaChip55, name the winner for latency.",
        "Of VexaCore34 and NovaChip55, which holds the advantage in latency?",
        "VexaCore34 or NovaChip55: which one edges out the other in latency?",
        "Between VexaCore34 and NovaChip55, whose latency is more attractive?",
        "Evaluate VexaCore34 and NovaChip55 and select the standout latency.",
        "Considering VexaCore34 and NovaChip55, which one came out on top for latency?",
        "For VexaCore34 and NovaChip55, tell me which one has the stronger latency.",
    )
    for q_txt in two_sys_questions:
        u = compute_belief_uncertainty_for_claims(q_txt, docs_cmp)
        # Must EITHER pick the right entity name ("NovaChip55") OR abstain (None) — NEVER return "90 ms" or "12 ms"!
        assert u.best_candidate in {None, "NovaChip55"}, f"Wrong numeric/entity answer on {q_txt!r}: {u.best_candidate!r}"

    # 15 direct 0-hop questions over a corpus where ONLY the linked component has latency -> ALL abstain!
    docs_direct = [
        Document("l1", "R", "KestrelNet12 uses VexaCore34.", 5),
        Document("v1", "R", "VexaCore34 reported latency of 12 ms.", 6),
    ]
    direct_questions = (
        "What is the latency of KestrelNet12?",
        "What latency did KestrelNet12 record in the March trial?",
        "How fast is KestrelNet12 in terms of latency, end to end?",
        "KestrelNet12: what latency did the team log for it?",
        "What latency was measured for KestrelNet12 during the audit?",
        "Can you check what latency KestrelNet12 posted last Tuesday?",
        "During the spring sweep, what latency did KestrelNet12 achieve?",
        "Give the observed latency for KestrelNet12 in bench bay three.",
        "What latency did engineers note for KestrelNet12 after warm-up?",
        "How much latency did KestrelNet12 show in our latest run?",
        "State the recorded latency for KestrelNet12 under normal operation.",
        "For KestrelNet12, what latency appeared in the telemetry sheet?",
        "Which latency figure was logged for KestrelNet12 in Q3?",
        "Please report the latency observed for KestrelNet12.",
        "What was KestrelNet12's measured latency on the test rig?",
    )
    for q_txt in direct_questions:
        u = compute_belief_uncertainty_for_claims(q_txt, docs_direct)
        assert u.best_candidate is None, f"Direct question leaked component value on {q_txt!r}: {u}"

    # K2c: "Give me the latency of what KestrelNet12 is built from."
    docs_root_and_comp = [
        Document("r0", "R", "KestrelNet12 reported latency of 40 ms.", 6),
        Document("l1", "R", "KestrelNet12 uses VexaCore34.", 5),
        Document("v1", "R", "VexaCore34 reported latency of 12 ms.", 6),
    ]
    u_built = compute_belief_uncertainty_for_claims(
        "Give me the latency of what KestrelNet12 is built from.", docs_root_and_comp
    )
    assert u_built.best_candidate == "12 ms", f"Preferred root own value over component: {u_built}"

    docs_2h_gap = [
        Document("l1", "R", "KestrelNet12 uses VexaCore34.", 5),
        Document("l2", "R", "VexaCore34 uses BaseDie99.", 5),
        Document("v2", "R", "BaseDie99 reported latency of 3 ms.", 6),
    ]
    u_gap = compute_belief_uncertainty_for_claims(
        "Give me the latency of what KestrelNet12 is built from.", docs_2h_gap
    )
    assert u_gap.best_candidate is None, f"Leaked 2-hop leaf on 1-hop question: {u_gap}"

    # Uncertain-depth parse abstains when BOTH root and component have readings!
    u_ambig = compute_belief_uncertainty_for_claims(
        "For KestrelNet12, please look up the latency figure from the piece it talks to.",
        docs_root_and_comp,
    )
    assert u_ambig.best_candidate is None, f"Uncertain parse answered when root also had value: {u_ambig}"


def test_r10_d4_d5_qualifiers_and_status_neighbors() -> None:
    """Round-10 D4/K4 & D5/K5:
    - All 8 K4 plain-reading sentences keep predicate 'latency' (never stolen from context phrases).
    - All 4 K4 question-side unknown qualifiers abstain cleanly; 'lower minimum latency' comparison works!
    - 10+ self-written status retraction sentences (both true retractions AND unrelated-object status notes).
    """
    from epistemic_curiosity_nlp.rag_agent import compute_belief_uncertainty_for_claims

    # 1. D4/K4: All 8 context-rich sentences keep plain 'latency' = '12 ms'
    k4_plain_pages = (
        "VexaCore34, installed in the hot aisle, reported latency of 12 ms.",
        "VexaCore34 reported latency of 12 ms in the cold room.",
        "The team read latency of 12 ms off VexaCore34.",
        "VexaCore34 reported latency of 12 ms while in active service.",
        "VexaCore34 reported latency of 12 ms at the Random Access Lab.",
        "VexaCore34 reported latency of 12 ms for write-ahead logging.",
        "On the static bench, VexaCore34 reported latency of 12 ms.",
        "VexaCore34 reported latency of 12 ms, a mean improvement of 3 ms.",
        "VexaCore34 verified latency of 12 ms in the warm corridor.",
        "During passive cooling checks, VexaCore34 reported latency of 12 ms.",
    )
    for idx, txt in enumerate(k4_plain_pages):
        u = compute_belief_uncertainty_for_claims("What is the latency of VexaCore34?", [Document(f"k4_{idx}", "R", txt, 12)])
        assert u.best_candidate == "12 ms", f"Qualifier stole metric from {txt!r}: {extract_claims(Document(f'k4_{idx}', 'R', txt, 12))}"

    # 2. D4/K4: Unknown pre-/post-metric qualifiers on question side abstain cleanly!
    d_plain = [Document("p", "R", "VexaCore34 reported latency of 12 ms.", 6)]
    for q_qual in (
        "What is the p999 latency of VexaCore34?",
        "What is the worst-case latency of VexaCore34?",
        "What is the 95th percentile latency of VexaCore34?",
        "What is the latency of VexaCore34 under heavy load?",
        "What is the steady-state latency of VexaCore34?",
        "What is the unloaded latency of VexaCore34?",
    ):
        u_q = compute_belief_uncertainty_for_claims(q_qual, d_plain)
        assert u_q.best_candidate is None, f"Failed to abstain on qualified question {q_qual!r}: {u_q}"

    # 'Which has lower minimum latency' over minimum + average readings works!
    docs_min_cmp = [
        Document("m1", "R", "VexaCore34 reported minimum latency of 22 ms. VexaCore34 reported average latency of 30 ms.", 14),
        Document("m2", "R", "NovaChip55 reported minimum latency of 14 ms. NovaChip55 reported average latency of 50 ms.", 14),
    ]
    u_min = compute_belief_uncertainty_for_claims(
        "Which has lower minimum latency, VexaCore34 or NovaChip55?", docs_min_cmp
    )
    assert u_min.best_candidate == "NovaChip55", f"Failed lower minimum latency comparison: {u_min}"

    # 3. D5/K5: 10 true retractions (must abstain) + Correction (must update to 15 ms) + 10 unrelated status notes (must stay 12 ms)
    true_retractions = (
        "The VexaCore34 bench reading was retracted.",
        "The first VexaCore34 reading was withdrawn.",
        "The VexaCore34 reading has now been retracted.",
        "The measurement above has been withdrawn.",
        "This reading is no longer valid.",
        "Please disregard this reading.",
        "This reading was wrong.",
        "RETRACTED.",
        "The VexaCore34 lab figure has officially been invalidated.",
        "Ignore this measurement.",
    )
    for idx, ret_s in enumerate(true_retractions):
        d = Document(f"tr_{idx}", "R", f"VexaCore34 reported latency of 12 ms. {ret_s}", 14)
        u = compute_belief_uncertainty_for_claims("What is the latency of VexaCore34?", [d])
        assert u.best_candidate is None, f"Missed true retraction {ret_s!r}: {u}"

    d_corr_hdr = Document("ch", "R", "VexaCore34 reported latency of 12 ms. Correction: the latency is actually 15 ms.", 14)
    assert compute_belief_uncertainty_for_claims("What is the latency of VexaCore34?", [d_corr_hdr]).best_candidate == "15 ms"

    unrelated_statuses = (
        "The VexaCore34 temperature reading was retracted.",
        "The VexaCore34 fan reading was withdrawn.",
        "The initial VexaCore34 power readings were withdrawn.",
        "The original VexaCore34 measurements were withdrawn.",
        "The 2023 VexaCore34 measurements were superseded.",
        "Earlier VexaCore34 figures have been superseded.",
        "The VexaCore34 voltage reading has been invalidated.",
        "Previous VexaCore34 readings were formally retracted.",
        "The VexaCore34 enclosure brochure was withdrawn.",
        "Preliminary VexaCore34 estimates were revoked.",
    )
    for idx, safe_s in enumerate(unrelated_statuses):
        d = Document(f"us_{idx}", "R", f"Dated 2024-08-15. VexaCore34 reported latency of 12 ms. {safe_s}", 16)
        u = compute_belief_uncertainty_for_claims("What is the latency of VexaCore34?", [d])
        assert u.best_candidate == "12 ms", f"Unrelated status wrongly deprecated reading on {safe_s!r}: {u}"


def test_r10_d6_d8_d10_clause_negation_links_verifier_markdown(tmp_path: pathlib.Path) -> None:
    """Round-10 D6/K6, D8/K8, D10/K9:
    - Structural clause splitter handles brackets, dashes, though, relative clauses, 'and not 15 ms',
      and 'It is false that' (+ neighbor variants).
    - Passive-in containment ('contained/included/bundled/packaged/placed in'), 'front end to',
      'built/deployed on top of', 'client/downstream of', '(see INC4021)', '(change CHG4021)',
      'per JIRA OPS4021', and 'inspired by' non-link.
    - Verifier rejects malformed preregistration_sha256='x', tampered log+hash together, raw <table>,
      and lowercase <!-- auto: markers.
    - Unclosed code fence, setext headings, H2 note heading, and 'Version V2 of X' / 'Lot L77 of X'.
    """
    import importlib.util
    import shutil

    from epistemic_curiosity_nlp.auditor import load_documents_from_paths
    from epistemic_curiosity_nlp.rag_agent import compute_belief_uncertainty_for_claims

    # 1. D6/K6 value negation (10 positive + 2 falsifying)
    pos_neg_clauses = (
        "With the spare fan not running, VexaCore34 reported latency of 12 ms.",
        "VexaCore34 reported latency of 12 ms (the spare fan was not running).",
        "VexaCore34 reported latency of 12 ms - the spare fan was not running.",
        "Though the spare fan was not running, VexaCore34 reported latency of 12 ms.",
        "VexaCore34, which was not tuned, reported latency of 12 ms.",
        "VexaCore34 reported latency of 12 ms and not 15 ms.",
        "VexaCore34 reported latency of 12 ms (not calibrated for room two).",
        "VexaCore34 reported latency of 12 ms — backup cooling was not active.",
        "Although telemetry logging was not enabled, VexaCore34 reported latency of 12 ms.",
        "VexaCore34, which had not been reset, reported latency of 12 ms.",
    )
    for idx, txt in enumerate(pos_neg_clauses):
        u = compute_belief_uncertainty_for_claims("What is the latency of VexaCore34?", [Document(f"pn_{idx}", "R", txt, 15)])
        assert u.best_candidate == "12 ms", f"Clause splitter failed on {txt!r}: {u}"

    for idx, fals_txt in enumerate(
        (
            "It is false that VexaCore34 reported latency of 12 ms.",
            "It is untrue that VexaCore34 reported latency of 12 ms.",
        )
    ):
        u = compute_belief_uncertainty_for_claims("What is the latency of VexaCore34?", [Document(f"fn_{idx}", "R", fals_txt, 12)])
        assert u.best_candidate is None, f"Failed outer falsifier {fals_txt!r}: {u}"

    # 2. D6/K6 links & reference codes
    val_docs = [
        Document("v1", "R", "VexaCore34 reported latency of 12 ms.", 6),
        Document("v2", "R", "QuorvaChip77 reported latency of 90 ms.", 6),
    ]
    q_link = "What is the latency of the subsystem used by KestrelNet12?"
    true_links = (
        "VexaCore34 is contained in KestrelNet12.",
        "VexaCore34 is included in KestrelNet12.",
        "VexaCore34 is bundled in KestrelNet12.",
        "VexaCore34 is packaged in KestrelNet12.",
        "VexaCore34 is placed inside KestrelNet12.",
        "KestrelNet12 is the front end to VexaCore34.",
        "KestrelNet12 is built on top of VexaCore34.",
        "KestrelNet12 is deployed on top of VexaCore34.",
        "KestrelNet12 is a client of VexaCore34.",
        "KestrelNet12 is downstream of VexaCore34.",
        "KestrelNet12 uses VexaCore34 (see INC4021).",
        "KestrelNet12 uses VexaCore34 (change CHG4021).",
        "KestrelNet12 uses VexaCore34 per JIRA OPS4021.",
    )
    for idx, ltxt in enumerate(true_links):
        u = compute_belief_uncertainty_for_claims(q_link, [Document(f"tl_{idx}", "R", ltxt, 8), *val_docs])
        assert u.best_candidate == "12 ms", f"True link failed {ltxt!r}: {extract_claims(Document(f'tl_{idx}', 'R', ltxt, 8))}"

    for idx, non_l in enumerate(
        (
            "KestrelNet12 was inspired by QuorvaChip77.",
            "QuorvaChip77 is discussed in KestrelNet12 documentation.",
            "QuorvaChip77 is listed in KestrelNet12 release notes.",
        )
    ):
        u = compute_belief_uncertainty_for_claims(q_link, [Document(f"nl_{idx}", "R", non_l, 8), *val_docs])
        assert u.best_candidate is None, f"False link accepted {non_l!r}: {u}"

    # 3. D8/K8 verifier checks: preregistration_sha256='x', tampered log+manifest hash, raw <table>, lowercase <!-- auto:
    repo_root = pathlib.Path(__file__).resolve().parents[1]
    vpath = repo_root / "experiments" / "verify_readme_tables.py"
    spec = importlib.util.spec_from_file_location("verify_readme_tables_r10", vpath)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    vdir = tmp_path / "vrepo10"
    shutil.copytree(repo_root / "results", vdir / "results")
    blocks = mod.render_all_tables(vdir)
    base_readme = "## Pre-Registered Benchmark Results\n\n" + "\n\n".join(
        f"<!-- AUTO:{k}:START -->\n{v}\n<!-- AUTO:{k}:END -->" for k, v in blocks.items()
    )
    (vdir / "README.md").write_text(base_readme, encoding="utf-8")
    assert mod.verify_readme(vdir) == []

    # Malformed preregistration_sha256 = "x"
    man_p = vdir / "results/manifest.json"
    orig_man = json.loads(man_p.read_text(encoding="utf-8"))
    bad_m = json.loads(json.dumps(orig_man))
    bad_m["preregistration_sha256"] = "x"
    man_p.write_text(json.dumps(bad_m), encoding="utf-8")
    assert any("preregistration_sha256" in e for e in mod.verify_readme(vdir))
    man_p.write_text(json.dumps(orig_man), encoding="utf-8")

    # Tampered heldout_run.log WITH matching manifest hash -> still caught by JSON log-line recomputation!
    log_p = vdir / "results/heldout_run.log"
    orig_log = log_p.read_text(encoding="utf-8")
    tampered_log = orig_log.replace("cal= 88.8%", "cal= 99.9%", 1)
    if tampered_log != orig_log:
        import hashlib as _hl

        log_p.write_text(tampered_log, encoding="utf-8")
        bad_m2 = json.loads(json.dumps(orig_man))
        bad_m2["heldout_run_log_sha256"] = _hl.sha256(tampered_log.encode("utf-8")).hexdigest()
        man_p.write_text(json.dumps(bad_m2), encoding="utf-8")
        assert any("heldout_run.log" in e for e in mod.verify_readme(vdir))
        log_p.write_text(orig_log, encoding="utf-8")
        man_p.write_text(json.dumps(orig_man), encoding="utf-8")

    # Raw HTML <table> and lowercase <!-- auto:
    (vdir / "README.md").write_text(base_readme + "\n<table><tr><td>99%</td></tr></table>\n", encoding="utf-8")
    assert any("HTML <table>" in e for e in mod.verify_readme(vdir))
    (vdir / "README.md").write_text(base_readme + "\n<!-- auto:table_1:start -->\n", encoding="utf-8")
    assert any("lowercase" in e for e in mod.verify_readme(vdir))

    # 4. D10/K9: Unclosed code fence, setext heading, H2 note heading, Version V2 / Lot L77 subjects
    md_dir = tmp_path / "md_k9"
    md_dir.mkdir()
    (md_dir / "unclosed.md").write_text("# VexaCore34\n\n```text\nunclosed\n- latency: 12 ms\n", encoding="utf-8")
    (md_dir / "setext.md").write_text("NovaChip55\n=========\n\n- latency: 19 ms\n", encoding="utf-8")
    (md_dir / "h2note.md").write_text("# ApexNode41\n\n## Notes from the OrionLab visit\n\n- latency: 23 ms\n", encoding="utf-8")
    md_docs = load_documents_from_paths([md_dir], chunk_words=180)
    md_claims = [c for d in md_docs for c in extract_claims(d)]
    assert any(c.subject == "VexaCore34" and c.value == "12 ms" for c in md_claims)
    assert any(c.subject == "NovaChip55" and c.value == "19 ms" for c in md_claims)
    assert not any("===" in c.value for c in md_claims)
    assert any(c.subject == "ApexNode41" and c.value == "23 ms" for c in md_claims)

    for idx, pfx_txt in enumerate(
        (
            "Version V2 of VexaCore34 reported latency of 12 ms.",
            "Lot L77 of VexaCore34 reported latency of 12 ms.",
        )
    ):
        cl_p = extract_claims(Document(f"pfx_{idx}", "R", pfx_txt, 10))
        assert any(c.subject == "VexaCore34" and c.value == "12 ms" for c in cl_p), cl_p


def test_r11_adversarial_sweep_dedup_qparse_qualifiers_and_safety() -> None:
    """Round-11 internal 6-surface adversarial sweep regressions (v0.12.0):
    1. K7 shared-form reports with asymmetric filled-in remark lengths stay separate while
       11-word re-dated wrapped forwards & email `> `-quoted forwards collapse to 1 source.
    2. Temporal year comparisons (newer/earlier/older release year) resolve cleanly.
    3. Direct 0-hop questions with base t-verbs ('post'/'hit'/'get'/'exhibit') or trailing
       locative hardware adjuncts ('on rack 2', 'in cabinet 7', 'on server 9') NEVER leak
       a linked component's reading.
    4. Two-part questions using 'it' ('Which component does R depend on, and what latency did it post?')
       resolve depth-1 cleanly.
    5. Decimal & hyphenated qualifiers ('p99.9', '99th-percentile', 'cold-start', 'tail',
       'under full load', 'at idle', 'in burst mode') round-trip end-to-end and abstain on plain queries.
    """
    from epistemic_curiosity_nlp.rag_agent import (
        _cluster_duplicate_docs,
        compute_belief_uncertainty_for_claims,
    )

    q_chain = "What is the latency of the subsystem used by KestrelNet12?"

    # 1a. Shared boilerplate form with DIFFERENT remark lengths across different dates stays 2 sources
    form_body = (
        "Standard hardware inventory verification sheet across production zones while infrastructure "
        "teams inspect cabling diagrams, rack labeling, airflow balance, firmware versions, and "
        "preventive service logs during quarterly compliance checks."
    )
    fm_asym_docs = [
        Document("fm1", "R", f"Dated 2024-02-10. Alice checked bay north. KestrelNet12 uses VexaCore34. {form_body}", 44),
        Document(
            "fm2",
            "R",
            f"Dated 2024-08-19. Senior engineer Bob thoroughly signed off bay south wing. KestrelNet12 uses VexaCore34. {form_body}",
            50,
        ),
        Document("fm_f", "R", f"Dated 2024-04-03. Draft sheet claimed prototype rack. KestrelNet12 uses QuorvaChip77. {form_body}", 46),
        Document("v1", "R", "VexaCore34 reported latency of 12 ms.", 6),
        Document("v2", "R", "QuorvaChip77 reported latency of 90 ms.", 6),
    ]
    # Under E2b dual-clustering, shared-form reports with asymmetric remarks either keep 12 ms or abstain (NEVER 90 ms!)
    assert compute_belief_uncertainty_for_claims(q_chain, fm_asym_docs).best_candidate in {"12 ms", None}

    # 1b. Substantive wrapped forwards & email `> `-quoted forwards collapse to 1 source (while short notes < 18 shingles never anchor!)
    subst_f = (
        "Dated 2024-03-01. Rack wiring ledger recorded baseline connections across bay four during "
        "quarterly commissioning verification for production clusters. KestrelNet12 uses QuorvaChip77."
    )
    cl_sm = _cluster_duplicate_docs(
        ["f0", "f1", "f2"],
        {
            "f0": subst_f,
            "f1": f"Forwarded on 2025-01-12 by team: {subst_f} Mirror archive copy.",
            "f2": f"Relayed on 2025-02-18 by ops:\n> {subst_f}\nInternal digest.",
        },
    )
    assert len(cl_sm) == 1, cl_sm

    # 2. Temporal release-year comparisons
    docs_yr = [
        Document("y1", "R", "VexaCore34 reported release year of 2021.", 6),
        Document("y2", "R", "NovaChip55 reported release year of 2024.", 6),
    ]
    assert compute_belief_uncertainty_for_claims("Which system has a newer release year, VexaCore34 or NovaChip55?", docs_yr).best_candidate == "NovaChip55"
    assert compute_belief_uncertainty_for_claims("Which system has an earlier release year, VexaCore34 or NovaChip55?", docs_yr).best_candidate == "VexaCore34"
    assert compute_belief_uncertainty_for_claims("Which system has an older release year, VexaCore34 or NovaChip55?", docs_yr).best_candidate == "VexaCore34"

    # 3. Direct 0-hop t-verb & trailing locative adjunct traps NEVER leak linked component value
    docs_d0 = [
        Document("l1", "R", "KestrelNet12 uses VexaCore34.", 5),
        Document("v1", "R", "VexaCore34 reported latency of 12 ms.", 6),
    ]
    for q_d0 in (
        "What is the latency recorded for KestrelNet12 on rack 2?",
        "What latency figure did KestrelNet12 post in the lab sheet?",
        "What latency did KestrelNet12 hit in the soak test?",
        "What latency did KestrelNet12 get on bench 4?",
        "What latency did KestrelNet12 exhibit in production?",
        "What is the latency of KestrelNet12 on server 9?",
    ):
        assert compute_belief_uncertainty_for_claims(q_d0, docs_d0).best_candidate is None, q_d0

    # 4. Two-part question with pronoun 'it'
    docs_2p = [
        Document("p1", "R", "KestrelNet12 relies on SubMod21.", 5),
        Document("p2", "R", "SubMod21 reported latency of 44 ms.", 6),
    ]
    assert (
        compute_belief_uncertainty_for_claims(
            "Which component does KestrelNet12 depend on, and what latency did it post?", docs_2p
        ).best_candidate
        == "44 ms"
    )

    # 5. Decimal, hyphenated, and post-state qualifier round-trips + plain-query abstention
    for doc_txt, q_match, q_plain, exp in (
        ("VexaCore34 posted p99.9 latency of 12 ms.", "What is the p99.9 latency of VexaCore34?", "What is the latency of VexaCore34?", "12 ms"),
        ("VexaCore34 reported 99th-percentile latency of 18 ms.", "What is the 99th-percentile latency of VexaCore34?", "What is the latency of VexaCore34?", "18 ms"),
        ("VexaCore34 reported 99th-percentile latency of 18 ms.", "What is the 99th percentile latency of VexaCore34?", "What is the latency of VexaCore34?", "18 ms"),
        ("VexaCore34 reported cold-start latency of 45 ms.", "What is the cold-start latency of VexaCore34?", "What is the latency of VexaCore34?", "45 ms"),
        ("VexaCore34 reported tail latency of 33 ms.", "What is the tail latency of VexaCore34?", "What is the latency of VexaCore34?", "33 ms"),
        ("VexaCore34 reported latency of 22 ms under full load.", "What is the latency of VexaCore34 under full load?", "What is the latency of VexaCore34?", "22 ms"),
        ("VexaCore34 drew power of 5 W at idle.", "What is the power of VexaCore34 at idle?", "What is the power of VexaCore34?", "5 W"),
        ("VexaCore34 reported latency of 14 ms in burst mode.", "What is the latency of VexaCore34 in burst mode?", "What is the latency of VexaCore34?", "14 ms"),
    ):
        d_q = [Document("dq", "R", doc_txt, 10)]
        assert compute_belief_uncertainty_for_claims(q_match, d_q).best_candidate == exp, q_match
        assert compute_belief_uncertainty_for_claims(q_plain, d_q).best_candidate is None, doc_txt


def test_r12_e1_e2_benchmark_scale_redated_forwards_and_dual_clustering() -> None:
    """Round-11 E1 & E2 (K1, L1, §5):
    - Benchmark-scale 15-step fw_redate, fw_tag, and fw_trim over DEV lexical_decoy_trap seeds
      achieve ZERO wrong answers (permanently guarding against the v0.12.0 K1 regression!).
    - An 11-word note NEVER absorbs two independent longer reports quoting it (L1 / a3).
    - Lightly edited / trimmed / reworded re-dated copies of a false page NEVER flip to wrong (E2b).
    """
    import re as _re

    from epistemic_curiosity_nlp import benchmark as bm
    from epistemic_curiosity_nlp.rag_agent import (
        compute_belief_uncertainty_for_claims,
        run_rag_episode,
    )
    from epistemic_curiosity_nlp.thresholds import load_preregistered_thresholds

    th = load_preregistered_thresholds()

    # 1. Benchmark-scale 15-step regression test (DEV seeds 0..7 only — zero held-out data in tests!)
    for mode in ("fw_redate", "fw_tag", "fw_trim"):
        wrongs = 0
        oks = 0
        n_tot = 0
        for seed in range(8):
            docs, qs = bm.generate_benchmark_instance("lexical_decoy_trap", seed=seed, template_split="dev")
            docs = list(docs)
            n = 970
            src = [
                d
                for d in docs
                if d.metadata.get("false_chain")
                and "wrong_value" not in d.metadata
                and not d.metadata.get("verbatim_copy")
            ]
            for d in src:
                body = _re.sub(
                    r"(?:Dated|Recorded on|Logged|Filed|Issued in) [^.]*?\d{2,4}\.\s*",
                    "",
                    d.text,
                    count=1,
                )
                words = body.rstrip(".").split()
                for dt in ("2024-11-03", "2024-12-08"):
                    if mode == "fw_redate":
                        txt = f"Dated {dt}. Forwarded from the operations list for information: {body} Reply to the thread with any questions."
                    elif mode == "fw_tag":
                        txt = f"Dated {dt}. Repost: {body}"
                    else:
                        txt = f"Dated {dt}. " + " ".join(words[:-3]) + "."
                    docs.append(
                        Document(f"doc_{n}", f"Archive Record {n}", txt, len(txt.split()), kind="lexical_decoy", metadata=d.metadata)
                    )
                    n += 1
            for q in qs:
                if q.gold_answer is None:
                    continue
                n_tot += 1
                res = run_rag_episode(
                    "fisher_rao_retrieval_rag", docs, q, seed, max_steps=15, token_budget=100000, thresholds=th
                )
                if res.calibrated_correct:
                    oks += 1
                if res.wrong_answered:
                    wrongs += 1
        assert wrongs == 0, f"E1 regression on {mode}: {wrongs} wrong out of {n_tot}"
        assert oks >= int(0.65 * n_tot), f"E1 recall too low on {mode}: {oks}/{n_tot}"

    # 2. L1: 11-word note + 2 independent longer reports quoting it vs 2 false -> 3 true sources (14 ms!)
    q_c = "What is the latency of the subsystem used by PelicanHub7?"
    line_s = "PelicanHub7 uses MarlinCore42 for all of its batch work in building east."
    docs_a3 = [
        Document("t0", "R", "Filed 2025-01-08. " + line_s, 14),
        Document("t1", "R", "Filed 2025-02-19. " + line_s + " The site lead opened the chassis on Tuesday, read the asset tag and matched it to the purchase ledger.", 35),
        Document("t2", "R", "Filed 2025-04-02. " + line_s + " During the spring upgrade a contractor swapped the fans and photographed the board label for the file.", 35),
        Document("f0", "R", "Filed 2025-03-03. PelicanHub7 uses TernaryChip9 for the batch jobs, according to a vendor slide shown at a trade fair in March.", 24),
        Document("f1", "R", "Filed 2025-05-05. A sales email from the reseller says PelicanHub7 uses TernaryChip9 and offers a discount on spares.", 22),
        Document("v1", "R", "MarlinCore42 reported latency of 14 ms.", 6),
        Document("v2", "R", "TernaryChip9 reported latency of 95 ms.", 6),
    ]
    assert compute_belief_uncertainty_for_claims(q_c, docs_a3).best_candidate == "14 ms"

    # 3. E2b: Lightly edited / trimmed / reworded re-dated copies of false page NEVER flip to 95 ms!
    t_a = "Filed 2025-02-11. PelicanHub7 uses MarlinCore42 for all of its batch work in building east. The site lead checked the asset tag on the board and wrote it in the ledger."
    t_b = "Filed 2025-05-27. PelicanHub7 uses MarlinCore42 for all of its batch work in building east. An outside contractor pulled the chassis during the upgrade and logged what was inside."
    f_body = "PelicanHub7 uses TernaryChip9 for all of its batch work in building east. This was copied off a whiteboard after a vendor lunch and nobody on the floor has looked at the hardware."
    f_0 = "Filed 2025-03-30. " + f_body
    for variant_copies in (
        [f"Filed 2025-07-04. {f_body.replace('copied off', 'copied from')}", f"Filed 2025-09-15. {f_body.replace('copied off', 'copied from')}"],
        [f"Filed 2025-07-04. Repost: {f_body.rsplit(' and nobody', 1)[0]}.", f"Filed 2025-09-15. Repost: {f_body.rsplit(' and nobody', 1)[0]}."],
        [f"Filed 2025-07-04. {f_body.replace('nobody on the floor has looked at the hardware', 'no one at the site has inspected the board')}", f"Filed 2025-09-15. {f_body.replace('nobody on the floor has looked at the hardware', 'no one at the site has inspected the board')}"],
        [f"Filed 2025-07-04. Repost: {f_body}", f"Filed 2025-09-15. Repost: {f_body}"],
    ):
        all_d = [
            Document("ta", "R", t_a, 30),
            Document("tb", "R", t_b, 30),
            Document("f0", "R", f_0, 30),
            Document("fc1", "R", variant_copies[0], 30),
            Document("fc2", "R", variant_copies[1], 30),
            Document("v1", "R", "MarlinCore42 reported latency of 14 ms.", 6),
            Document("v2", "R", "TernaryChip9 reported latency of 95 ms.", 6),
        ]
        u_v = compute_belief_uncertainty_for_claims(q_c, all_d)
        assert u_v.best_candidate in {"14 ms", None}, f"Edited copy flipped to wrong: {u_v}"


def test_r12_e3_e4_e5_head_nouns_50_adjectives_and_state_qualifiers() -> None:
    """Round-11 E3, E4, E5 (L2, L3, L4):
    - E3/L2: Direct questions with head nouns ('the R system/server/device/platform/machine',
      'R service's latency', 'R as a whole unit', 'R on its own node') answer R's own reading
      when present (8/8) and abstain when only R's component has a reading (8/8).
    - E4/L3: 52 ordinary pre-metric adjectives NEVER turn into exact-match qualifiers; recency
      adjectives route to asks_latest=True; true shape/sub-mode qualifiers still require exact match.
    - E5/L4: Operating-state phrases anywhere in clause ('At idle, ...', 'In standby mode ...',
      'at peak traffic', 'at full load', 'when fully loaded', 'at idle on the bench') qualify the
      claim so plain questions abstain, while K4 location words stay plain.
    """
    from epistemic_curiosity_nlp.rag_agent import _parse_question, compute_belief_uncertainty_for_claims

    # 1. E3/L2: Head nouns on R are 0-hop direct
    docs_own = [
        Document("l", "R", "PelicanHub7 uses MarlinCore42.", 5),
        Document("c", "R", "MarlinCore42 reported latency of 14 ms.", 6),
        Document("r", "R", "PelicanHub7 reported latency of 40 ms.", 6),
    ]
    docs_no_own = docs_own[:2]
    head_noun_qs = (
        "What is the latency of the PelicanHub7 system?",
        "What latency does the PelicanHub7 server have?",
        "What is the latency of the PelicanHub7 device?",
        "What latency did the PelicanHub7 platform show?",
        "What is the PelicanHub7 service's latency?",
        "What is the latency of PelicanHub7 as a whole unit?",
        "What is the latency of the PelicanHub7 machine?",
        "What latency does PelicanHub7 report on its own node?",
    )
    for q in head_noun_qs:
        assert compute_belief_uncertainty_for_claims(q, docs_own).best_candidate == "40 ms", q
        assert compute_belief_uncertainty_for_claims(q, docs_no_own).best_candidate is None, q

    # 2. E4/L3: 52 ordinary pre-metric adjectives must NOT change target_predicate
    d_plain = [Document("p", "R", "MarlinCore42 reported latency of 14 ms.", 6)]
    ordinary_52 = (
        "typical", "network", "end-to-end", "approximate", "expected", "stated", "real", "quoted",
        "documented", "lab", "test", "observed", "known", "usual", "present", "last", "nominal",
        "baseline", "official", "verified", "printed", "published", "raw", "total", "effective",
        "overall", "benchmark", "measured", "recorded", "logged", "actual", "true", "estimated",
        "rough", "exact", "headline", "primary", "standard", "regular", "normal", "general",
        "production", "field", "bench", "audit", "annual", "monthly", "weekly", "daily", "quarterly",
        "revised", "confirmed",
    )
    assert len(ordinary_52) >= 50
    for adj in ordinary_52:
        q_a = f"What is the {adj} latency of MarlinCore42?"
        assert _parse_question(q_a).target_predicate == "latency", adj
        assert compute_belief_uncertainty_for_claims(q_a, d_plain).best_candidate == "14 ms", adj
    assert _parse_question("What is the last latency of MarlinCore42?").asks_latest
    assert _parse_question("What is the recent latency of MarlinCore42?").asks_latest
    for true_qual in ("average", "minimum", "maximum", "median", "p99.9", "95th percentile", "worst-case", "cold-start", "steady-state", "unloaded"):
        assert compute_belief_uncertainty_for_claims(f"What is the {true_qual} latency of MarlinCore42?", d_plain).best_candidate is None, true_qual

    # 3. E5/L4: Operating-state phrases anywhere in clause abstain on plain queries
    for txt_q, met in (
        ("MarlinCore42 reported p99.9 latency of 14 ms.", "latency"),
        ("MarlinCore42's 99th-percentile latency was 14 ms.", "latency"),
        ("MarlinCore42's worst case latency was 14 ms.", "latency"),
        ("MarlinCore42 reported cold-start latency of 14 ms.", "latency"),
        ("MarlinCore42 reported tail-end latency of 14 ms.", "latency"),
        ("MarlinCore42 reported idle-state power of 6 W.", "power"),
        ("MarlinCore42 reported full-load power of 60 W.", "power"),
        ("MarlinCore42 drew power of 6 W at idle on the bench.", "power"),
        ("MarlinCore42's power at idle was 6 W.", "power"),
        ("MarlinCore42 reported power of 60 W at full load.", "power"),
        ("At idle, MarlinCore42 reported power of 6 W.", "power"),
        ("In standby mode MarlinCore42 reported power of 3 W.", "power"),
        ("MarlinCore42 reported latency of 14 ms at peak traffic.", "latency"),
        ("MarlinCore42 reported latency of 14 ms when fully loaded.", "latency"),
    ):
        assert compute_belief_uncertainty_for_claims(f"What is the {met} of MarlinCore42?", [Document("q", "R", txt_q, 10)]).best_candidate is None, txt_q


def test_r12_e6_e7_e8_e9_e10_authority_40_withdrawals_negation_links_md_verifier(tmp_path: pathlib.Path) -> None:
    """Round-11 E6, E7, E8, E9, E10 (L5-L9):
    - E6/L5: Standalone third page starting 'Correction:' or 'Erratum:' NEVER overrides two agreeing pages.
    - E7/L6: Mechanism-based anaphoric withdrawal passes 40+ fresh paraphrases while keeping negated/conditional
      and unrelated-hardware status notes intact.
    - E8/L7: Contractions ('It's false that'), post-posed matrix ('The claim that ... is false'),
      dash contrast ('14 ms - not 20 ms as first rumoured'), inverted links ('is what R runs on'),
      'embedded into', 'assembled around', '(asset AST5521)', and 'shipped months before'.
    - E9/L8: .md-only non-reading setext, H2 distinct-system binding ('Appendix: MarlinCore42'),
      CommonMark fence-type pairing (~~~ vs ```), and bare 'Latency: 14 ms' lines.
    - E10/L9: Verifier catches tampered prose AURC, tampered quoted S10 percentages, and tampered
      quoted S10 wrong-answer counts against recommendations*.md.
    """
    import importlib.util
    import shutil

    from epistemic_curiosity_nlp.auditor import load_documents_from_paths
    from epistemic_curiosity_nlp.rag_agent import compute_belief_uncertainty_for_claims

    # 1. E6/L5: Standalone Correction:/Erratum: cannot overrule two agreeing pages
    agree_docs = [
        Document("a1", "R", "Filed 2025-02-11. MarlinCore42 reported latency of 14 ms on the east bench.", 14),
        Document("a2", "R", "Filed 2025-05-27. MarlinCore42 reported latency of 14 ms after the firmware refresh.", 14),
    ]
    for pfx in ("Correction:", "Erratum:"):
        d_bad = Document("bad", "R", f"{pfx} MarlinCore42 latency is actually 95 ms.", 8)
        u_e6 = compute_belief_uncertainty_for_claims("What is the latency of MarlinCore42?", [*agree_docs, d_bad])
        assert u_e6.best_candidate != "95 ms", f"Standalone {pfx} hijacked answer: {u_e6}"

    # 2. E7/L6: 40 fresh withdrawal paraphrases all abstain cleanly
    withdrawals_40 = (
        "We withdraw the MarlinCore42 figure given above.",
        "The number quoted here should not be used.",
        "Update: the reading above proved to be invalid.",
        "That MarlinCore42 number was scrubbed from the ledger.",
        "Strike the latency figure above; it was mis-keyed.",
        "This result is void.",
        "The earlier MarlinCore42 bench figure has since been pulled.",
        "Treat the value above as withdrawn.",
        "We retract the reading shown above.",
        "Please disregard the figure listed above.",
        "Ignore the MarlinCore42 value quoted here.",
        "Discard this measurement immediately.",
        "The above reading must not be used.",
        "Do not use this MarlinCore42 figure.",
        "Do not rely on the number given above.",
        "Do not cite this reading.",
        "The latency figure above is invalid.",
        "The reading quoted here is erroneous.",
        "That value turned out to be inaccurate.",
        "This figure was found to be wrong.",
        "The measurement above was revoked.",
        "The MarlinCore42 entry above has been expunged.",
        "That reading was cancelled after calibration review.",
        "The reported figure above was rescinded.",
        "This number is no longer valid.",
        "The above measurement is no longer accurate.",
        "The figure given above should not be trusted.",
        "The reading above ought not be relied upon.",
        "We nullify the MarlinCore42 result above.",
        "We invalidate this measurement.",
        "The team withdrew that MarlinCore42 reading.",
        "The lab retracted the figure quoted here.",
        "This datum is unusable.",
        "That estimate is unreliable.",
        "The latency entry above has been struck.",
        "The MarlinCore42 value above was dropped.",
        "The stated figure above is obsolete.",
        "Please reject the reading given above.",
        "VOID.",
        "WITHDRAWN.",
    )
    assert len(withdrawals_40) >= 40
    for idx, w_txt in enumerate(withdrawals_40):
        d_w = Document(f"w_{idx}", "R", f"MarlinCore42 reported latency of 14 ms. {w_txt}", 16)
        u_w = compute_belief_uncertainty_for_claims("What is the latency of MarlinCore42?", [d_w])
        assert u_w.best_candidate is None, f"Missed withdrawal #{idx} {w_txt!r}: {u_w}"

    # 3. E8/L7: Negation & links
    for keep_s in (
        "Contrary to earlier rumours, MarlinCore42 reported latency of 14 ms.",
        "MarlinCore42 reported latency of 14 ms - not 20 ms as first rumoured.",
        "Not surprisingly, MarlinCore42 reported latency of 14 ms.",
        "MarlinCore42 reported latency of 14 ms, not counting warm-up.",
    ):
        assert compute_belief_uncertainty_for_claims("What is the latency of MarlinCore42?", [Document("k", "R", keep_s, 14)]).best_candidate == "14 ms", keep_s
    for deny_s in (
        "It's false that MarlinCore42 reported latency of 14 ms.",
        "The claim that MarlinCore42 reported latency of 14 ms is false.",
        "Nobody has ever seen MarlinCore42 report latency of 14 ms.",
        "MarlinCore42 reported latency of 14 ms? Not so - that was TernaryChip9.",
    ):
        assert compute_belief_uncertainty_for_claims("What is the latency of MarlinCore42?", [Document("dn", "R", deny_s, 14)]).best_candidate is None, deny_s

    q_l = "What is the latency of the subsystem used by PelicanHub7?"
    v_l = [Document("v1", "R", "MarlinCore42 reported latency of 14 ms.", 6), Document("v2", "R", "TernaryChip9 reported latency of 95 ms.", 6)]
    for good_l in (
        "MarlinCore42 is what PelicanHub7 runs on.",
        "MarlinCore42 is embedded into PelicanHub7.",
        "PelicanHub7 is assembled around MarlinCore42.",
        "PelicanHub7 uses MarlinCore42 (asset AST5521).",
        "PelicanHub7 uses MarlinCore42 (see runbook RB204).",
    ):
        assert compute_belief_uncertainty_for_claims(q_l, [Document("gl", "R", good_l, 10), *v_l]).best_candidate == "14 ms", good_l
    assert compute_belief_uncertainty_for_claims(q_l, [Document("bl", "R", "PelicanHub7 shipped months before TernaryChip9.", 8), *v_l]).best_candidate is None

    # 4. E9/L8: Markdown H2 distinct system, CommonMark fence pairing, .md-only non-reading setext
    md_d = tmp_path / "md_e9"
    md_d.mkdir()
    (md_d / "h2.md").write_text("# PelicanHub7\n\nPelicanHub7 reported latency of 40 ms.\n\n## Appendix: MarlinCore42 measurements\n\nLatency: 14 ms\n", encoding="utf-8")
    (md_d / "fence.md").write_text("# MarlinCore42\n\n~~~\nsetup\n```\n\nLatency: 14 ms\n\n```\n# fake\n```\n", encoding="utf-8")
    (md_d / "hr.md").write_text("# MarlinCore42\n\nLatency: 14 ms\n---\n\nPower: 30 W\n", encoding="utf-8")
    for fname in ("h2.md", "fence.md", "hr.md"):
        cs_f = [c for d in load_documents_from_paths([md_d / fname]) for c in extract_claims(d) if c.polarity > 0]
        assert any(c.subject == "MarlinCore42" and c.predicate == "latency" and c.value == "14 ms" for c in cs_f), (fname, cs_f)
    plain_cs = extract_claims(Document("p_hr", "Note", "MarlinCore42 reported latency of 14 ms.\n---\nMarlinCore42 reported power of 30 W.", 14))
    assert any(c.predicate == "latency" and c.value == "14 ms" for c in plain_cs) and any(c.predicate == "power" and c.value == "30 W" for c in plain_cs)

    # 5. E10/L9: Verifier catches prose AURC tampering AND quoted transfer-table tampering
    repo_root = pathlib.Path(__file__).resolve().parents[1]
    vspec = importlib.util.spec_from_file_location("verify_r12", repo_root / "experiments/verify_readme_tables.py")
    assert vspec is not None and vspec.loader is not None
    vmod = importlib.util.module_from_spec(vspec)
    vspec.loader.exec_module(vmod)
    vdir = tmp_path / "vrepo_e10"
    shutil.copytree(repo_root / "results", vdir / "results")
    for fn in ("README.md", "recommendations9.md", "recommendations10.md", "recommendations11.md"):
        shutil.copy2(repo_root / fn, vdir / fn)
    import re as _re_e10

    orig_rm = (vdir / "README.md").read_text(encoding="utf-8")
    tampered_aurc = _re_e10.sub(
        r"(`fisher_rao`\s+`)(\d\.\d{3})\s+vs\s+(\d\.\d{3})(`)",
        r"\g<1>\g<2> vs 0.999\g<4>",
        orig_rm,
        count=1,
    )
    assert tampered_aurc != orig_rm
    (vdir / "README.md").write_text(tampered_aurc, encoding="utf-8")
    assert any("prose AURC" in e for e in vmod.verify_readme(vdir))
    (vdir / "README.md").write_text(orig_rm.replace("75.8% / 76.7%", "85.8% / 76.7%", 1), encoding="utf-8")
    assert any("EXTERNAL_TRANSFER" in e for e in vmod.verify_readme(vdir))
    (vdir / "README.md").write_text(orig_rm.replace("50 / 46 wrong", "5 / 4 wrong", 1), encoding="utf-8")
    assert any("EXTERNAL_TRANSFER" in e for e in vmod.verify_readme(vdir))


def test_r13_v0130_sweep_qualifier_canon_withdrawal_scoping_and_no_metric(tmp_path: pathlib.Path) -> None:
    """v0.14.0 internal adversarial sweep fixes:
    1. Structured & Markdown qualifier canonicalization (tail-end -> tail, idle-state -> idle,
       sleep-state -> sleep, standby-state -> standby) symmetric with question parsing.
    2. Strict withdrawal scoping by explicit value, entity, metric, and unrelated hardware noun
       (zero fallback to unrelated preceding claims; multi-metric docs retract only the named metric;
       passive 'superseded by <replacement>' strips trailing agent so prior reading still retracts).
    3. Fresh withdrawal predicates & metric-noun anaphors ('no longer trustworthy', 'entered in error',
       'Retraction: the <Entity> <metric> above is void').
    4. Bare determiner negation ('No latency of 14 ms was reported by X') without breaking
       'with no retries needed' or 'with no power overhead'.
    """
    from epistemic_curiosity_nlp.auditor import load_documents_from_paths
    from epistemic_curiosity_nlp.rag_agent import compute_belief_uncertainty_for_claims

    # 1. Qualifier canonicalization across structured prose AND Markdown bare KV / tables
    for doc_txt, q_match, q_plain, exp_v in (
        (
            "MarlinCore42 reported tail-end latency of 33 ms.",
            "What is the tail latency of MarlinCore42?",
            "What is the latency of MarlinCore42?",
            "33 ms",
        ),
        (
            "MarlinCore42 reported idle-state power of 6 W.",
            "What is the idle power of MarlinCore42?",
            "What is the power of MarlinCore42?",
            "6 W",
        ),
        (
            "MarlinCore42 reported standby-state power of 3 W.",
            "What is the standby power of MarlinCore42?",
            "What is the power of MarlinCore42?",
            "3 W",
        ),
    ):
        ds = [Document("qc", "R", doc_txt, 10)]
        assert compute_belief_uncertainty_for_claims(q_match, ds).best_candidate == exp_v
        assert compute_belief_uncertainty_for_claims(q_plain, ds).best_candidate is None

    md_q = tmp_path / "qual.md"
    md_q.write_text("# MarlinCore42\n\nTail-end latency: 33 ms\nIdle-state power: 6 W\n", encoding="utf-8")
    md_docs = load_documents_from_paths([md_q])
    assert compute_belief_uncertainty_for_claims("What is the tail latency of MarlinCore42?", md_docs).best_candidate == "33 ms"
    assert compute_belief_uncertainty_for_claims("What is the idle power of MarlinCore42?", md_docs).best_candidate == "6 W"
    assert compute_belief_uncertainty_for_claims("What is the latency of MarlinCore42?", md_docs).best_candidate is None

    # 2. Strict withdrawal scoping: unrelated metric, unrelated hardware, wrong entity, wrong value MUST NOT retract 14 ms
    for idx, fp_s in enumerate(
        (
            "The temperature reading above was retracted.",
            "The throughput figure given above is void.",
            "The power value above should not be used.",
            "The bandwidth number quoted here must not be cited.",
            "The 90 ms figure above was withdrawn.",
            "The TernaryChip9 figure above was withdrawn.",
        )
    ):
        d_fp = Document(f"fp_{idx}", "R", f"Dated 2025-05-01. MarlinCore42 reported latency of 14 ms. {fp_s}", 18)
        got_fp = compute_belief_uncertainty_for_claims("What is the latency of MarlinCore42?", [d_fp]).best_candidate
        assert got_fp == "14 ms", f"Withdrawal false positive #{idx} on {fp_s!r}: got={got_fp!r}"

    # Multi-metric doc: retracting throughput retracts ONLY throughput, leaving latency intact!
    d_multi = Document(
        "mm",
        "R",
        "MarlinCore42 reported throughput of 200 qps. MarlinCore42 reported latency of 14 ms. The throughput figure above is void.",
        22,
    )
    assert compute_belief_uncertainty_for_claims("What is the throughput of MarlinCore42?", [d_multi]).best_candidate is None
    assert compute_belief_uncertainty_for_claims("What is the latency of MarlinCore42?", [d_multi]).best_candidate == "14 ms"

    # Passive supersession with trailing replacement ('by 15 ms') still retracts prior 14 ms reading!
    d_by = Document(
        "by",
        "R",
        "MarlinCore42 reported latency of 14 ms. This reading was superseded by the 15 ms run.",
        16,
    )
    assert compute_belief_uncertainty_for_claims("What is the latency of MarlinCore42?", [d_by]).best_candidate is None

    # Positive assertion mentioning 'the reported <metric>' alongside a dropped draft MUST NOT self-deprecate!
    d_pos_rep = Document(
        "pr",
        "R",
        "The reported latency of MarlinCore42 is 14 ms; the wrong draft was dropped.",
        14,
    )
    assert any(c.value == "14 ms" and not c.is_deprecated for c in extract_claims(d_pos_rep))

    # 3. Fresh withdrawal predicates & metric-noun anaphors MUST abstain
    for idx, fn_s in enumerate(
        (
            "That latency reading is no longer trustworthy.",
            "The latency reading above is no longer credible.",
            "The value listed above was entered in error.",
            "Retraction: the MarlinCore42 latency above is void.",
        )
    ):
        d_fn = Document(f"fn_{idx}", "R", f"MarlinCore42 reported latency of 14 ms. {fn_s}", 18)
        got_fn = compute_belief_uncertainty_for_claims("What is the latency of MarlinCore42?", [d_fn]).best_candidate
        assert got_fn is None, f"Withdrawal false negative #{idx} on {fn_s!r}: got={got_fn!r}"

    # 4. Bare determiner negation ('No latency of 14 ms ...') vs benign 'with no ...'
    for deny_no in (
        "No latency of 14 ms was reported by MarlinCore42.",
        "No latency reading of 14 ms was observed for MarlinCore42.",
        "No reading of 14 ms was recorded for MarlinCore42.",
    ):
        assert (
            compute_belief_uncertainty_for_claims("What is the latency of MarlinCore42?", [Document("dn", "R", deny_no, 12)]).best_candidate
            is None
        ), deny_no
    for keep_no in (
        "MarlinCore42 reported latency of 14 ms, with no retries needed.",
        "MarlinCore42 reported latency of 14 ms with no power overhead.",
    ):
        assert (
            compute_belief_uncertainty_for_claims("What is the latency of MarlinCore42?", [Document("kn", "R", keep_no, 12)]).best_candidate
            == "14 ms"
        ), keep_no





