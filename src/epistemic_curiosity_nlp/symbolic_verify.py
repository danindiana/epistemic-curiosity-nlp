"""Non-vacuous SymPy symbolic verifications for core information-geometric, epistemic, and sheaf identities."""

from __future__ import annotations

import sys
from dataclasses import dataclass
from typing import Any

import sympy as sp

from epistemic_curiosity_nlp.auditor import SheafConsistencyAuditor
from epistemic_curiosity_nlp.types import ClaimTriple


@dataclass(frozen=True)
class SymbolicCheckResult:
    """Result record for a single symbolic mathematical verification."""

    name: str
    passed: bool
    mechanism_id: str
    summary: str
    witness: dict[str, Any]


def verify_diagonal_gaussian_fisher_rao() -> SymbolicCheckResult:
    """Verify exact 1D/diagonal Gaussian Fisher-Rao axioms and local ``d_FR^2 / (2*D_KL) -> 1``."""
    mu1, mu2, a, b = sp.symbols("mu1 mu2 a b", real=True)
    s1, s2, t = sp.symbols("s1 s2 t", positive=True)

    arg = 1 + ((mu1 - mu2) ** 2 + 2 * (s1 - s2) ** 2) / (4 * s1 * s2)
    d_fr_sq = 2 * sp.acosh(arg) ** 2

    # 1. Exact symmetry
    swapped = d_fr_sq.subs([(mu1, mu2), (mu2, mu1), (s1, s2), (s2, s1)], simultaneous=True)
    sym_diff = sp.simplify(d_fr_sq - swapped)
    is_symmetric = sym_diff == 0

    # 2. Exact zero self-distance
    self_dist = sp.simplify(d_fr_sq.subs({mu2: mu1, s2: s1}))
    is_zero_self = self_dist == 0

    # 3. Exact inverse-variance monotonicity directly on d_fr_sq|_{s2=s1}:
    #    Let u = dmu_pos^2 / (4 * s1^2) > 0, so d_fr_sq = 2 * acosh(1 + u)^2.
    #    By chain rule: d(d_fr_sq)/ds1 = 4 * acosh(1 + u) * (1 / sqrt(u*(u+2))) * (du/ds1).
    dmu_pos = sp.Symbol("dmu_pos", positive=True)
    u_sym = sp.Symbol("u", positive=True)
    u_expr = dmu_pos**2 / (4 * s1**2)
    d_fr_sq_eq_s = d_fr_sq.subs({s2: s1, mu1: mu2 + dmu_pos})
    exact_ds1 = sp.simplify(sp.diff(d_fr_sq_eq_s, s1))
    du_ds1 = sp.simplify(sp.diff(u_expr, s1))
    df_du = sp.simplify(sp.diff(sp.acosh(1 + u_sym), u_sym))
    # Verify exact chain-rule factorization matches sp.diff(d_fr_sq_eq_s, s1) identically
    chain_ds1 = 4 * sp.acosh(1 + u_expr) * df_du.subs(u_sym, u_expr) * du_ds1
    factor_match = sp.simplify(exact_ds1 - chain_ds1) == 0
    # Each factor has definite sign for u > 0, s1 > 0, dmu_pos > 0:
    # acosh(1+u) = log(1 + u + sqrt(u*(u+2))) > 0 (since 1 + u + sqrt(...) > 1), df_du > 0, du_ds1 < 0.
    arg_gt_one = bool((u_sym + sp.sqrt(u_sym * (u_sym + 2))).is_positive)
    df_du_pos = bool(df_du.is_positive)
    du_ds1_neg = bool(du_ds1.is_negative)
    is_inv_var_decreasing = bool(factor_match and arg_gt_one and df_du_pos and du_ds1_neg)

    # 4. Exact local Taylor identity: d_FR^2 / (2 * D_KL) -> 1 as t -> 0 along arbitrary (a, b)
    s2_t = s1 + t * b
    x_t = ((t * a) ** 2 + 2 * (t * b) ** 2) / (4 * s1 * s2_t)
    d_fr_sq_t = 2 * sp.log(1 + x_t + sp.sqrt(x_t * (x_t + 2))) ** 2
    kl_t = sp.log(s2_t / s1) + (s1**2 + (t * a) ** 2) / (2 * s2_t**2) - sp.Rational(1, 2)

    fr_lead = sp.simplify(sp.series(d_fr_sq_t, t, 0, 3).removeO())
    two_kl_lead = sp.simplify(sp.series(2 * kl_t, t, 0, 3).removeO())
    ratio = sp.simplify(fr_lead / two_kl_lead)
    local_kl_match = ratio == 1

    passed = is_symmetric and is_zero_self and is_inv_var_decreasing and local_kl_match
    return SymbolicCheckResult(
        name="diagonal_gaussian_fisher_rao",
        passed=passed,
        mechanism_id="pgis:fisher_rao_diagonal_gaussian",
        summary=(
            "Proved exact symmetry, zero self-distance, strict inverse-variance monotonicity "
            "directly on d/ds1[d_FR^2|_{s2=s1}] < 0, and local Taylor identity d_FR^2 / (2*D_KL) -> 1."
        ),
        witness={
            "symmetry_diff": str(sym_diff),
            "self_distance": str(self_dist),
            "exact_d_fr_sq_ds1": str(exact_ds1),
            "du_ds1": str(du_ds1),
            "df_du": str(df_du),
            "fr_second_order": str(fr_lead),
            "two_kl_second_order": str(two_kl_lead),
            "local_ratio": str(ratio),
        },
    )


def verify_dirichlet_epistemic_aleatoric() -> SymbolicCheckResult:
    """Verify exact Dirichlet epistemic vs. aleatoric decomposition and asymptotic separation."""
    a = sp.Symbol("a", positive=True)

    total_h = sp.log(2)
    aleatoric_h = sp.digamma(2 * a + 1) - sp.digamma(a + 1)
    epistemic_i = total_h - aleatoric_h

    aleatoric_a1 = sp.simplify(aleatoric_h.subs(a, 1))
    epistemic_a1 = sp.simplify(epistemic_i.subs(a, 1))
    finite_pos = bool(aleatoric_a1 == sp.Rational(1, 2) and float(epistemic_a1.evalf()) > 0.0)

    aleatoric_asymp = sp.simplify(sp.series(aleatoric_h, a, sp.oo, 2).removeO())
    epistemic_asymp = sp.simplify(sp.series(epistemic_i, a, sp.oo, 2).removeO())
    lim_aleatoric = sp.simplify(sp.limit(aleatoric_asymp, a, sp.oo))
    lim_epistemic = sp.simplify(sp.limit(epistemic_asymp, a, sp.oo))
    asymp_ok = bool(lim_aleatoric == sp.log(2) and lim_epistemic == 0)

    def _asym_decomp(a1: sp.Expr, a2: sp.Expr) -> tuple[sp.Expr, sp.Expr, sp.Expr]:
        a0 = a1 + a2
        p1, p2 = a1 / a0, a2 / a0
        tot = -(p1 * sp.log(p1) + p2 * sp.log(p2))
        alea = sp.digamma(a0 + 1) - (p1 * sp.digamma(a1 + 1) + p2 * sp.digamma(a2 + 1))
        return tot, alea, tot - alea

    tot_13, alea_13, epi_13 = _asym_decomp(sp.Integer(1), sp.Integer(3))
    _, alea_hi, epi_hi = _asym_decomp(sp.Integer(100), sp.Integer(300))
    asym_ok = bool(
        float(epi_13.evalf()) > float(epi_hi.evalf()) > 0.0
        and float(alea_hi.evalf()) > float(alea_13.evalf()) > 0.0
        and abs(float((tot_13 - alea_hi).evalf())) < 0.01
    )

    passed = finite_pos and asymp_ok and asym_ok
    return SymbolicCheckResult(
        name="dirichlet_epistemic_aleatoric",
        passed=passed,
        mechanism_id="pgis:dirichlet_epistemic_aleatoric_decomposition",
        summary=(
            "Proved I(Y; P | a, a) = log(2) - 1/2 > 0 at a=1, lim_{a->oo} I(Y; P) = 0 while "
            "lim_{a->oo} E[H(p)] = log(2) > 0, and verified asymmetric concentration witness."
        ),
        witness={
            "aleatoric_at_1": str(aleatoric_a1),
            "epistemic_at_1": str(epistemic_a1),
            "epistemic_at_1_float": round(float(epistemic_a1.evalf()), 6),
            "lim_aleatoric": str(lim_aleatoric),
            "lim_epistemic": str(lim_epistemic),
            "asym_1_3_epistemic": round(float(epi_13.evalf()), 6),
            "asym_100_300_epistemic": round(float(epi_hi.evalf()), 6),
            "asym_100_300_aleatoric": round(float(alea_hi.evalf()), 6),
        },
    )


def verify_cost_normalized_curiosity_policy() -> SymbolicCheckResult:
    """Verify boundedness and partial-derivative monotonicity of PGIS ``C(q)``."""
    info_g, cap_g, prog, falsif, cost = sp.symbols("I G P F K", nonnegative=True)
    alpha, beta, gamma, delta, eps = sp.symbols("alpha beta gamma delta epsilon", positive=True)

    curiosity = (alpha * info_g + beta * cap_g + gamma * prog + delta * falsif) / (eps + cost)
    upper_bound = (alpha + beta + gamma + delta) / eps

    is_nonneg = bool(curiosity.is_nonnegative)

    u_i, u_g, u_p, u_f = sp.symbols("u_I u_G u_P u_F", nonnegative=True)
    c_bounded = curiosity.subs(
        {info_g: 1 - u_i, cap_g: 1 - u_g, prog: 1 - u_p, falsif: 1 - u_f}
    )
    slack_gap = sp.together(upper_bound - c_bounded)
    gap_num, gap_den = sp.fraction(slack_gap)
    gap_num_expanded = sp.expand(gap_num)
    is_upper_bounded = bool(gap_num_expanded.is_nonnegative and gap_den.is_positive)

    dc_di = sp.simplify(sp.diff(curiosity, info_g))
    dc_df = sp.simplify(sp.diff(curiosity, falsif))
    dc_dk = sp.simplify(sp.diff(curiosity, cost))

    info_pos = sp.Symbol("I_pos", positive=True)
    dc_dk_pos = sp.simplify(dc_dk.subs(info_g, info_pos))

    derivs_ok = bool(dc_di.is_positive and dc_df.is_positive and dc_dk_pos.is_negative)
    passed = is_nonneg and is_upper_bounded and derivs_ok

    return SymbolicCheckResult(
        name="cost_normalized_curiosity_policy",
        passed=passed,
        mechanism_id="pgis:epistemic_research_selection_policy_cq",
        summary=(
            "Proved 0 <= C(q) <= (alpha+beta+gamma+delta)/epsilon for unit-bounded signals "
            "and K >= 0, with dC/dI > 0, dC/dF > 0, and dC/dK < 0."
        ),
        witness={
            "upper_bound": str(upper_bound),
            "upper_gap_numerator": str(gap_num_expanded),
            "dC_dI": str(dc_di),
            "dC_dF": str(dc_df),
            "dC_dK": str(dc_dk),
        },
    )


def verify_sheaf_h1_contradiction_witness() -> SymbolicCheckResult:
    """Verify symbolic 3-cycle cellular sheaf ``H^1`` obstruction AND live ``SheafConsistencyAuditor`` alignment."""
    # 1. Symbolic 3-cycle cellular sheaf
    delta0_consistent = sp.Matrix(
        [
            [-1, 1, 0],
            [0, -1, 1],
            [1, 0, -1],
        ]
    )
    ker_consistent = delta0_consistent.nullspace()
    lap_consistent = delta0_consistent.T * delta0_consistent
    eigs_consistent = sorted(lap_consistent.eigenvals().keys())
    consistent_ok = bool(len(ker_consistent) == 1 and eigs_consistent[0] == 0)

    delta0_twisted = sp.Matrix(
        [
            [-1, 1, 0],
            [0, -1, 1],
            [1, 0, 1],
        ]
    )
    ker_twisted = delta0_twisted.nullspace()
    lap_twisted = delta0_twisted.T * delta0_twisted
    eigs_twisted = sorted(lap_twisted.eigenvals().keys())

    x1, x2 = sp.symbols("x1 x2", real=True)
    vec = sp.Matrix([1, x1, x2])
    energy_expr = sp.expand((delta0_twisted * vec).dot(delta0_twisted * vec))
    sol = sp.solve([sp.diff(energy_expr, x1), sp.diff(energy_expr, x2)], [x1, x2])
    min_pinned_energy = sp.simplify(energy_expr.subs(sol))

    twisted_ok = bool(
        len(ker_twisted) == 0
        and eigs_twisted[0] > 0
        and min_pinned_energy > 0
    )

    # 2. Live SheafConsistencyAuditor alignment (unit-normalized consistent vs. 2-doc & 3-doc contradictions)
    auditor = SheafConsistencyAuditor()
    consistent_claims = [
        ClaimTriple("KestrelCore18", "latency", "1000 ms", 1.0, "doc_a", "KestrelCore18 latency 1000 ms"),
        ClaimTriple("KestrelCore18", "latency", "1 s", 1.0, "doc_b", "KestrelCore18 latency 1 s"),
        ClaimTriple("KestrelCore18", "accuracy", "100 %", 1.0, "doc_a", "KestrelCore18 accuracy 100 %"),
        ClaimTriple("KestrelCore18", "accuracy", "100%", 1.0, "doc_b", "KestrelCore18 accuracy 100%"),
    ]
    contradictory_2doc = [
        ClaimTriple("KestrelCore18", "latency", "42 ms", 1.0, "doc_a", "KestrelCore18 latency 42 ms"),
        ClaimTriple("KestrelCore18", "latency", "98 ms", 1.0, "doc_b", "KestrelCore18 latency 98 ms"),
    ]
    contradictory_3doc = [
        ClaimTriple("KestrelCore18", "latency", "42 ms", 1.0, "doc_a", "KestrelCore18 latency 42 ms"),
        ClaimTriple("KestrelCore18", "latency", "64 ms", 1.0, "doc_b", "KestrelCore18 latency 64 ms"),
        ClaimTriple("KestrelCore18", "latency", "98 ms", 1.0, "doc_c", "KestrelCore18 latency 98 ms"),
    ]

    e_consistent = auditor.coboundary_energy(consistent_claims)
    e_contra_2 = auditor.coboundary_energy(contradictory_2doc)
    e_contra_3 = auditor.coboundary_energy(contradictory_3doc)
    _, _, lam_min_3 = auditor.build_sheaf_laplacian(contradictory_3doc)
    auditor_ok = bool(
        e_consistent == 0.0
        and e_contra_2 > 0.0
        and e_contra_3 > 0.0
        and lam_min_3 > 0.0
    )

    passed = consistent_ok and twisted_ok and auditor_ok
    return SymbolicCheckResult(
        name="sheaf_h1_contradiction_witness",
        passed=passed,
        mechanism_id="pgis:cellular_sheaf_h1_consistency",
        summary=(
            "Proved 3-cycle cellular sheaf H^1 obstruction (lam_min > 0 on twisted Laplacian) and "
            "verified SheafConsistencyAuditor().coboundary_energy returns 0.0 on unit-equivalent "
            "consistent claims and > 0.0 on 2-doc and 3-doc contradictions."
        ),
        witness={
            "consistent_ker_dim": len(ker_consistent),
            "consistent_laplacian_eigs": [str(e) for e in eigs_consistent],
            "twisted_ker_dim": len(ker_twisted),
            "twisted_laplacian_eigs": [str(e) for e in eigs_twisted],
            "twisted_min_unit_energy": str(eigs_twisted[0]),
            "twisted_min_pinned_x0_1_energy": str(min_pinned_energy),
            "twisted_optimal_x1_x2": {str(k): str(v) for k, v in sol.items()},
            "auditor_consistent_energy": e_consistent,
            "auditor_2doc_contradiction_energy": round(e_contra_2, 6),
            "auditor_3doc_contradiction_energy": round(e_contra_3, 6),
            "auditor_3doc_laplacian_lam_min": round(lam_min_3, 6),
        },
    )


def verify_simplex_fisher_rao_and_triangle() -> SymbolicCheckResult:
    """Verify general-dimension chord/arccos simplex Fisher-Rao identity and KL triangle-inequality witness."""
    # 1. General-K identity on S_+^{K-1}: for ANY p, q on the K-simplex,
    #    ||sqrt(p) - sqrt(q)||_2^2 = 2 - 2*BC with BC = sum_i sqrt(p_i*q_i) in (0, 1).
    #    Write BC = cos(theta) for theta in (0, pi/2) (bijectively covering all BC in (0, 1)):
    #    then (2 - 2*cos(theta))/4 == sin(theta/2)^2 identically, so
    #    4*asin(0.5*sqrt(2 - 2*BC)) == 4*asin(sin(theta/2)) == 2*theta == 2*acos(BC).
    theta = sp.Symbol("theta", positive=True)
    bc = sp.cos(theta)
    half_chord_sq = (2 - 2 * bc) / 4
    trig_half_angle_diff = sp.trigsimp(half_chord_sq - sp.sin(theta / 2) ** 2)
    # Also verify exact cosine identity cos(fr_chord / 2) == bc on bc in (0, 1) via u = sqrt((1-bc)/2)
    u = sp.Symbol("u", positive=True)
    # u = sin(theta/2) in (0, 1/sqrt(2)) => bc = 1 - 2*u^2 => cos(2*asin(u)) == 1 - 2*u^2 == bc
    cos_double_asin_diff = sp.simplify(sp.expand_trig(sp.cos(2 * sp.asin(u))) - (1 - 2 * u**2))
    identity_ok = bool(trig_half_angle_diff == 0 and cos_double_asin_diff == 0)

    # 2. Explicit 3-category triangle-inequality witness: KL violates, d_FR obeys
    p_pts = [sp.Rational(1, 10), sp.Rational(8, 10), sp.Rational(1, 10)]
    q_pts = [sp.Rational(4, 10), sp.Rational(4, 10), sp.Rational(2, 10)]
    r_pts = [sp.Rational(8, 10), sp.Rational(1, 10), sp.Rational(1, 10)]

    def _fr_chord(p: list[sp.Rational], q: list[sp.Rational]) -> sp.Expr:
        sq_dist = sum((sp.sqrt(pi) - sp.sqrt(qi)) ** 2 for pi, qi in zip(p, q, strict=True))
        return 4 * sp.asin(sp.sqrt(sq_dist) / 2)

    def _fr_arccos(p: list[sp.Rational], q: list[sp.Rational]) -> sp.Expr:
        bc_val = sum(sp.sqrt(pi * qi) for pi, qi in zip(p, q, strict=True))
        return 2 * sp.acos(bc_val)

    def _kl(p: list[sp.Rational], q: list[sp.Rational]) -> sp.Expr:
        return sum(pi * sp.log(pi / qi) for pi, qi in zip(p, q, strict=True))

    kl_pr = float(_kl(p_pts, r_pts).evalf(30))
    kl_pq = float(_kl(p_pts, q_pts).evalf(30))
    kl_qr = float(_kl(q_pts, r_pts).evalf(30))
    kl_violates = kl_pr > (kl_pq + kl_qr)

    fr_pr = float(_fr_chord(p_pts, r_pts).evalf(30))
    fr_pq = float(_fr_chord(p_pts, q_pts).evalf(30))
    fr_qr = float(_fr_chord(q_pts, r_pts).evalf(30))
    fr_obeys = fr_pr <= (fr_pq + fr_qr)

    witness_formula_gap = abs(fr_pr - float(_fr_arccos(p_pts, r_pts).evalf(30)))

    passed = identity_ok and kl_violates and fr_obeys and (witness_formula_gap < 1e-25)
    return SymbolicCheckResult(
        name="simplex_fisher_rao_and_triangle",
        passed=passed,
        mechanism_id="pgis:simplex_fisher_rao_geodesic",
        summary=(
            "Proved 4*asin(0.5*sqrt(2 - 2*bc)) == 2*acos(bc) for all bc in (0, 1) (valid for "
            "arbitrary dimension K on S_+^{K-1}) and exhibited a 3-category KL triangle-inequality witness."
        ),
        witness={
            "half_angle_chord_diff": str(trig_half_angle_diff),
            "cos_2asin_minus_bc": str(cos_double_asin_diff),
            "kl_PR": round(kl_pr, 6),
            "kl_PQ_plus_QR": round(kl_pq + kl_qr, 6),
            "kl_violation_margin": round(kl_pr - (kl_pq + kl_qr), 6),
            "fr_PR": round(fr_pr, 6),
            "fr_PQ_plus_QR": round(fr_pq + fr_qr, 6),
            "fr_slack_margin": round((fr_pq + fr_qr) - fr_pr, 6),
        },
    )


def run_all_symbolic_checks() -> list[SymbolicCheckResult]:
    """Run all 5 non-vacuous SymPy symbolic verifications and return their results."""
    return [
        verify_diagonal_gaussian_fisher_rao(),
        verify_dirichlet_epistemic_aleatoric(),
        verify_cost_normalized_curiosity_policy(),
        verify_sheaf_h1_contradiction_witness(),
        verify_simplex_fisher_rao_and_triangle(),
    ]


def main() -> int:
    results = run_all_symbolic_checks()
    all_passed = True
    for res in results:
        status = "PASS" if res.passed else "FAIL"
        print(f"[{status}] {res.name} ({res.mechanism_id}): {res.summary}")
        if not res.passed:
            all_passed = False
    passed_count = sum(1 for r in results if r.passed)
    print(f"Summary: {passed_count}/{len(results)} symbolic checks passed.")
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
