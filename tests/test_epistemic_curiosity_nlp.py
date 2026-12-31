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


def test_resolution_paraphrase_robustness() -> None:
    """Claude Round-1 P3: Held-out resolution docs resolve conflicts via date recency without magic phrases."""
    from epistemic_curiosity_nlp.auditor import _AUTHORITATIVE_RE

    auditor = SheafConsistencyAuditor()
    for split in ("dev", "heldout"):
        docs, qs = generate_benchmark_instance("contradiction_audit", seed=3, n_queries=4, template_split=split)
        by_id = {d.doc_id: d for d in docs}
        res_docs = [d for d in docs if d.kind == "resolution"]
        assert len(res_docs) >= 4
        for rd in res_docs:
            assert not _AUTHORITATIVE_RE.search(rd.title + " " + rd.text), f"Resolution leaked magic regex: {rd.text}"
        for q in qs:
            req_claims = [c for did in q.required_doc_ids for c in extract_claims(by_id[did])]
            # Also include both conflicting docs from contradictory_pairs
            for c1, c2 in q.contradictory_pairs:
                req_claims.extend(extract_claims(by_id[c1]))
                req_claims.extend(extract_claims(by_id[c2]))
            witnesses = auditor.analyze(req_claims)
            assert any(w.resolved for w in witnesses), f"Date-recency resolution failed on {split} {q.query_id}"


def test_conflict_increases_uncertainty_and_epistemic_not_binary() -> None:
    """Claude Round-1 P4/M1:
    1. Two conflicting claims MUST produce strictly higher epistemic MI & total entropy than 1 claim.
    2. Across benchmark runs, final_epistemic must take > 30 distinct continuous values (not a 2-state lookup).
    """
    from epistemic_curiosity_nlp.rag_agent import compute_belief_uncertainty_for_claims

    d_hop1 = Document("doc_000", "Archive Record 000", "HeliosSys uses CoreUnit. Dated 2024-02-10.", 8)
    d_c1 = Document("doc_001", "Technical Note 001", "CoreUnit reported latency of 42 ms. Dated 2024-03-14.", 10)
    d_c2 = Document("doc_002", "Field Dossier 002", "CoreUnit reported latency of 118 ms. Dated 2024-04-20.", 10)
    d_res = Document("doc_003", "System Brief 003", "CoreUnit measured latency of 68 ms. Dated 2025-02-18.", 10)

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


