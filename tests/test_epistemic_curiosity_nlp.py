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
from epistemic_curiosity_nlp.types import ClaimTriple, Document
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

    # Perturb heldout contradiction_audit resolution dates across 5 seeds
    base_hits = 0
    close_hits = 0
    month_hits = 0
    nodate_hits = 0
    total = 0

    for seed in range(1000, 1005):
        docs, qs = generate_benchmark_instance("contradiction_audit", seed=seed, n_queries=4, template_split="heldout")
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
        template_split="heldout",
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
        assert any(c.subject == "HeliosNet12" and c.value == "OrionCore34" for c in claims), f"Missed link: {s}"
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
        template_split="heldout",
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
        template_split="heldout",
    )
    summary = summarize_benchmark([asdict(ep) for ep in episodes])
    assert "ablation_contrasts_overall" in summary
    gehc_acc = summary["by_regime_method"]["contradiction_audit"]["gehc_nlp_belief_shift"]["calibrated_acc"]["mean"]
    assert gehc_acc > 0.0, f"gehc_nlp_belief_shift still degenerate at {gehc_acc} on contradiction_audit!"


def test_extractor_not_fitted_to_heldout() -> None:
    """Round-3 S1: Zero _STRUCTURED_PATTERNS entries and zero _SUPERSESSION_RE / _PROVISIONAL_RE
    alternatives may match a heldout/sealed template while matching zero dev templates.
    Also verifies syntax-agnostic extraction works on dev, heldout, sealed, AND unseen Family-C forms.
    """
    import re

    from epistemic_curiosity_nlp import auditor as au
    from epistemic_curiosity_nlp import benchmark as bm

    ex = {"root": "OrionNet12", "bridge": "VexaCore34", "pred": "latency", "val": "12 ms"}
    dev_forms = [f.format(**ex).rstrip(".") for f in bm.LINK_FORMS_DEV + bm.VALUE_FORMS_DEV]
    held_sealed_forms = [
        f.format(**ex).rstrip(".")
        for f in bm.LINK_FORMS_HELDOUT + bm.VALUE_FORMS_HELDOUT + bm.LINK_FORMS_SEALED + bm.VALUE_FORMS_SEALED
    ]

    for pat, mode in au._STRUCTURED_PATTERNS:
        m_dev = sum(bool(pat.search(s)) for s in dev_forms)
        m_hs = sum(bool(pat.search(s)) for s in held_sealed_forms)
        assert not (m_dev == 0 and m_hs > 0), f"Pattern ({mode}) fitted to heldout/sealed only: {pat.pattern}"

    # Verify syntax-agnostic extractor handles unseen Family-C link and value sentences too!
    family_c_links = (
        "OrionNet12 is built on top of VexaCore34.",
        "VexaCore34 underpins OrionNet12.",
        "OrionNet12 sits on VexaCore34 for its core workloads.",
        "The OrionNet12 stack runs its jobs through VexaCore34.",
    )
    family_c_vals = (
        "VexaCore34 clocked a latency of 42 ms.",
        "A latency of 42 ms was logged for VexaCore34.",
        "VexaCore34 came out at 42 ms on latency.",
        "Testing put the latency of VexaCore34 at 42 ms.",
    )
    for i, s in enumerate(
        list(family_c_links)
        + [f.format(**ex) for f in bm.LINK_FORMS_SEALED]
    ):
        cl = extract_claims(Document(f"lc{i}", "Archive Record 001", s, 10))
        assert any(c.subject == "OrionNet12" and c.value == "VexaCore34" for c in cl), f"Missed unseen link: {s}"
    for i, s in enumerate(
        list(family_c_vals)
        + [f.format(**ex) for f in bm.VALUE_FORMS_SEALED]
    ):
        cl = extract_claims(Document(f"vc{i}", "Archive Record 002", s, 10))
        assert any(c.subject == "VexaCore34" and c.predicate == "latency" for c in cl), f"Missed unseen value: {s}"

    # Check cue regexes have zero heldout/sealed-only alternatives
    dev_all = " ".join(t for ts in bm.TEMPLATE_FAMILIES_DEV.values() for t in ts)
    hs_all = " ".join(
        t
        for fam in (bm.TEMPLATE_FAMILIES_HELDOUT, bm.TEMPLATE_FAMILIES_SEALED)
        for ts in fam.values()
        for t in ts
    )
    def _split_top_level_alts(pattern: str) -> list[str]:
        parts: list[str] = []
        buf: list[str] = []
        depth = 0
        for ch in pattern:
            if ch == "(":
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

    for rx_name, rx in (("_SUPERSESSION_RE", au._SUPERSESSION_RE), ("_PROVISIONAL_RE", au._PROVISIONAL_RE)):
        inner = rx.pattern.removeprefix(r"\b(?:").removesuffix(r")\b")
        for alt in _split_top_level_alts(inner):
            m_d = bool(re.search(alt, dev_all, re.I))
            m_h = bool(re.search(alt, hs_all, re.I))
            assert not ((not m_d) and m_h), f"{rx_name} alternative {alt!r} matches heldout/sealed only!"


def test_resolution_survives_cue_rewording_and_res_prelim_and_true_legacy() -> None:
    """Round-3 S2: Verify Appendix-A perturbations cues_c, res_prelim, and true_legacy all hold."""
    import dataclasses

    from epistemic_curiosity_nlp import benchmark as bm

    # 1. res_prelim: adding "This supersedes the preliminary figures." must NOT veto resolution!
    aud = SheafConsistencyAuditor()
    for seed in range(1000, 1005):
        docs, qs = generate_benchmark_instance("contradiction_audit", seed=seed, n_queries=4, template_split="heldout")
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
        claims = [c for d in docs_prelim for c in extract_claims(d)]
        ws = aud.analyze(claims, prefer_latest=True)
        resolved_count = sum(1 for w in ws if w.resolved)
        assert resolved_count == 4, f"res_prelim vetoed resolution on seed {seed}: {resolved_count}/4"

    # 2. cues_c: rewording contradiction/echo/resolution cues while keeping dates/structure intact
    base_hits = 0
    cues_hits = 0
    for seed in range(1000, 1005):
        docs, qs = generate_benchmark_instance("contradiction_audit", seed=seed, n_queries=4, template_split="heldout")
        docs_c = []
        for d in docs:
            if d.kind == "resolution":
                first_dot = d.text.find(". ")
                # Keep claim + date + back-referenced conflicting values with fresh cue phrasing
                brefs = d.metadata.get("backref_values", [])
                bref_str = f"overturned the earlier {brefs[0]} and {brefs[1]} numbers" if len(brefs) >= 2 else "overturned earlier numbers"
                iso_d = d.metadata.get("date")
                dm = d.metadata.get("date_mode", "exact")
                d_clause = f"Dated {iso_d}." if dm == "exact" else ""
                new_t = f"{d.text[:first_dot + 1]} {d_clause} A later audited campaign {bref_str} for {d.metadata['bridge']} on reference hardware."
                docs_c.append(dataclasses.replace(d, text=" ".join(new_t.split()), tokens=len(new_t.split())))
            else:
                docs_c.append(d)
        for q in qs:
            base_hits += int(run_rag_episode("logtoku_dirichlet_rag", docs, q, seed).calibrated_correct)
            cues_hits += int(run_rag_episode("logtoku_dirichlet_rag", docs_c, q, seed).calibrated_correct)
    assert cues_hits >= 0.5 * base_hits, f"cues_c dropped below 50% of base: {cues_hits} vs {base_hits}"

    # 3. true_legacy: adding "Crews also retired legacy cabling in the same hall." to true hops >= 95%
    leg_hits = 0
    leg_total = 0
    for seed in range(1000, 1005):
        docs, qs = generate_benchmark_instance("clean_multihop", seed=seed, n_queries=4, template_split="heldout")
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

    # Also ensure bm import used cleanly
    assert "sealed" in ("dev", "heldout", "sealed") and hasattr(bm, "TEMPLATE_FAMILIES_SEALED")


def test_false_chain_not_keyword_separable() -> None:
    """Round-3 S3: Bag-of-words logistic regression on dev (true hop vs false-chain docs)
    must score held-out and sealed AUROC <= 0.65 (no keyword separability!).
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
    for split, seeds in (("heldout", range(1000, 1020)), ("sealed", range(2000, 2020))):
        x_te, y_te = _collect(split, seeds)
        auroc = float(roc_auc_score(y_te, clf.predict_proba(vec.transform(x_te))[:, 1]))
        assert auroc <= 0.65, f"False-chain decoys are keyword-separable on {split}: BoW AUROC={auroc:.3f}"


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
            template_split="heldout",
            seed_offset=1000,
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


