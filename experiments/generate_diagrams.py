"""Generate 5 publication-grade diagnostic & architecture diagrams in diagrams/."""

from __future__ import annotations

import json
import pathlib
from typing import Any

import matplotlib
import matplotlib.patches as patches
import matplotlib.pyplot as plt
import numpy as np

matplotlib.use("Agg")

DARK_BG = "#0B1021"
PANEL_BG = "#111830"
GRID_COL = "#243055"
TEXT_COL = "#E5E7EB"
MUTED_COL = "#94A3B8"
CYAN = "#06B6D4"
VIOLET = "#8B5CF6"
AMBER = "#F59E0B"
EMERALD = "#10B981"
ROSE = "#F43F5E"
BLUE = "#3B82F6"

METHOD_LABELS: dict[str, str] = {
    "fixed_topk_cosine": "Fixed Top-K Cosine",
    "iterative_bm25_naive": "Iterative BM25/TF-IDF",
    "shortest_first_rag": "Shortest-First (Length Ctrl)",
    "entropy_only_rag": "Entropy-Only RAG",
    "mind_uncertainty_rag": "MIND Uncertainty RAG",
    "logtoku_dirichlet_rag": "LogTokU Dirichlet",
    "committee_disagreement_rag": "Committee Disagreement",
    "committee_plus_sheaf": "Committee + Sheaf (Abl.)",
    "fisher_rao_retrieval_rag": "Fisher-Rao Retrieval",
    "gehc_nlp_belief_shift": "GEHC-NLP Belief Shift",
    "c_q_no_cost": "C(q) No-Cost (Abl.)",
    "c_q_hybrid_curiosity": "C(q) Hybrid Curiosity",
}

REGIME_LABELS: dict[str, str] = {
    "clean_multihop": "Clean\nMulti-Hop",
    "boilerplate_noisy_tv": "Boilerplate\nNoisy TV",
    "lexical_decoy_trap": "Lexical\nDecoy Trap",
    "contradiction_audit": "Contradiction\nAudit (H^1)",
    "unanswerable_boundary": "Unanswerable\nBoundary",
}


def _style_ax(ax: plt.Axes) -> None:
    ax.set_facecolor(PANEL_BG)
    ax.tick_params(colors=TEXT_COL, labelsize=9)
    for spine in ax.spines.values():
        spine.set_color(GRID_COL)
    ax.xaxis.label.set_color(TEXT_COL)
    ax.yaxis.label.set_color(TEXT_COL)
    ax.title.set_color(TEXT_COL)


def make_architecture_diagram(out_path: pathlib.Path) -> None:
    fig, ax = plt.subplots(figsize=(13.5, 6.8), dpi=200)
    fig.patch.set_facecolor(DARK_BG)
    ax.set_facecolor(DARK_BG)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 62)
    ax.axis("off")

    ax.text(
        50,
        58.5,
        "Epistemic Curiosity NLP — Unified Three-Subsystem Architecture",
        ha="center",
        va="center",
        fontsize=15,
        fontweight="bold",
        color=TEXT_COL,
    )
    ax.text(
        50,
        55.2,
        "PGIS-Grounded Multi-Hop RAG POMDP  |  Fisher-Rao + Sheaf H^1 Contradiction Auditor  |  5-Regime Adversarial Testbed  |  MCP Server",
        ha="center",
        va="center",
        fontsize=9.5,
        color=MUTED_COL,
    )

    def box(x: float, y: float, w: float, h: float, title: str, lines: list[str], edge: str) -> None:
        rect = patches.FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.6,rounding_size=1.4",
            linewidth=1.8,
            edgecolor=edge,
            facecolor=PANEL_BG,
        )
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h - 2.3, title, ha="center", va="top", fontsize=10.5, fontweight="bold", color=edge)
        body = "\n".join(lines)
        ax.text(x + 1.4, y + h - 5.4, body, ha="left", va="top", fontsize=8.3, color=TEXT_COL, linespacing=1.35)

    box(
        2,
        31,
        29,
        21,
        "1. Hybrid Fisher-Rao Index",
        [
            "• Sparse TF-IDF (1-2 grams) + Dense SVD",
            "• Per-doc diagonal Gaussian (mu_i, sigma_i^2)",
            "• O(d) Fisher-Rao metric + cold-start ramp:",
            "    s_eff = (1-alpha)s_cos + alpha*exp(-d_FR^2/T)",
            "• M=5 Committee views (QBC variance)",
            "• Text-only noise/boilerplate anomaly score",
        ],
        CYAN,
    )
    box(
        35.5,
        31,
        29,
        21,
        "2. Uncertainty & C(q) Policy",
        [
            "• LogTokU Dirichlet EU / AU split:",
            "    I(Y;P|alpha) = H(E[p]) - E[H(p)]",
            "• Simplex Fisher-Rao belief shift d_FR(p_t,p_{t-1})",
            "• GEHC-NLP distractor suppression shield",
            "• PGIS Cost-Normalized Policy:",
            "    C(q) = (a*I + b*G + g*P + d*F)/(eps + K)",
        ],
        VIOLET,
    )
    box(
        69,
        31,
        29,
        21,
        "3. Sheaf H^1 Contradiction Auditor",
        [
            "• Syntax-agnostic entity/measure & voice extractor",
            "• Cellular sheaf over (entity, predicate)",
            "• Coboundary energy E = ||delta^0 x||_2^2 > 0",
            "• Flags H^1 != 0 contradiction witnesses",
            "• Structural back-reference + soft date resolution",
            "• Title-free ActiveCorpusExplorer under budget",
        ],
        AMBER,
    )

    box(
        2,
        5,
        45,
        20,
        "4. Adversarial NLP Testbed (5 Regimes x 12 Policies)",
        [
            "• clean_multihop: 3 disjoint splits (DEV / HELDOUT / HELDOUT2)",
            "• boilerplate_noisy_tv: native lengths, zero doubled phrases",
            "• lexical_decoy_trap: independent-date false chains + corroboration",
            "• contradiction_audit: crossed factors + 50/50 backrefs + echoes",
            "• unanswerable_boundary: dev-tuned preregistration.json gates",
            "• Neutral titles, 4 informative budgets (180/260/350/1200)",
        ],
        EMERALD,
    )
    box(
        53,
        5,
        45,
        20,
        "5. SymPy Proofs, CLI (ecnlp) & Hermes MCP (ecnlp-mcp)",
        [
            "• 5/5 SymPy checks: diag Gaussian FR, Dirichlet EU/AU, C(q), Sheaf H^1, Simplex FR",
            "• Single-curl install.sh -> ecnlp & ecnlp-mcp binaries",
            "• Zero-dependency JSON-RPC 2.0 MCP stdio server for Hermes:",
            "    ecnlp_audit_documents | ecnlp_query_documents",
            "    ecnlp_detect_contradictions | ecnlp_verify_math",
            "• Pre-registered paired Wilcoxon + Holm-Bonferroni & BH-FDR",
        ],
        ROSE,
    )

    arrow_kw = dict(arrowstyle="-|>,head_width=0.45,head_length=0.7", lw=1.7, color=MUTED_COL)
    ax.annotate("", xy=(35.5, 41.5), xytext=(31.2, 41.5), arrowprops=arrow_kw)
    ax.annotate("", xy=(69.0, 41.5), xytext=(64.7, 41.5), arrowprops=arrow_kw)
    ax.annotate("", xy=(24.5, 31.0), xytext=(24.5, 25.4), arrowprops=arrow_kw)
    ax.annotate("", xy=(75.5, 25.4), xytext=(75.5, 31.0), arrowprops=arrow_kw)
    ax.annotate("", xy=(50.0, 30.8), xytext=(47.2, 25.4), arrowprops=arrow_kw)
    ax.annotate("", xy=(53.0, 15.0), xytext=(47.2, 15.0), arrowprops=arrow_kw)

    fig.tight_layout(pad=0.6)
    fig.savefig(out_path, facecolor=DARK_BG, dpi=200)
    plt.close(fig)


def make_heatmap(summary: dict[str, Any], out_path: pathlib.Path) -> None:
    regimes = list(REGIME_LABELS.keys())
    methods = list(METHOD_LABELS.keys())

    acc_mat = np.zeros((len(methods), len(regimes)))
    dist_mat = np.zeros((len(methods), len(regimes)))
    for i, m in enumerate(methods):
        for j, r in enumerate(regimes):
            cell = summary["by_regime_method"][r][m]
            acc_mat[i, j] = 100.0 * cell["calibrated_acc"]["mean"]
            dist_mat[i, j] = 100.0 * cell["distractor_rate"]["mean"]

    fig, axes = plt.subplots(1, 2, figsize=(14.5, 6.2), dpi=200)
    fig.patch.set_facecolor(DARK_BG)

    for ax, mat, title, cmap, vmax in (
        (axes[0], acc_mat, "Calibrated Accuracy (%) ↑  (EM on Answerable, Abstain on Null)", "viridis", 100.0),
        (axes[1], dist_mat, "Distractor Trap Rate (%) ↓  (Boilerplate + Lexical Decoys Read)", "magma_r", max(60.0, float(dist_mat.max()) + 5.0)),
    ):
        _style_ax(ax)
        im = ax.imshow(mat, cmap=cmap, vmin=0.0, vmax=vmax, aspect="auto")
        ax.set_xticks(range(len(regimes)))
        ax.set_xticklabels([REGIME_LABELS[r] for r in regimes], fontsize=8.8)
        ax.set_yticks(range(len(methods)))
        ax.set_yticklabels([METHOD_LABELS[m] for m in methods], fontsize=8.8)
        ax.set_title(title, fontsize=10.5, fontweight="bold", pad=10)
        for i in range(len(methods)):
            for j in range(len(regimes)):
                val = mat[i, j]
                txt_col = "#0B1021" if (cmap == "viridis" and val > 62) or (cmap == "magma_r" and val < vmax * 0.42) else TEXT_COL
                ax.text(j, i, f"{val:.1f}%", ha="center", va="center", fontsize=8.5, fontweight="bold", color=txt_col)
        cb = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
        cb.ax.tick_params(colors=TEXT_COL, labelsize=8)

    fig.suptitle(
        f"Held-Out Template Split Matrix — {summary['manifest']['splits']['heldout']['episodes']:,} Held-Out Episodes ({summary['manifest']['seeds_per_split']} Matched Seeds x 5 Regimes x {len(methods)} Policies)",
        color=TEXT_COL,
        fontsize=12.0,
        fontweight="bold",
        y=0.98,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(out_path, facecolor=DARK_BG, dpi=200)
    plt.close(fig)


def make_regime_bars_and_abstention(summary: dict[str, Any], out_path: pathlib.Path) -> None:
    methods = list(METHOD_LABELS.keys())

    fig, axes = plt.subplots(1, 2, figsize=(14.5, 5.8), dpi=200)
    fig.patch.set_facecolor(DARK_BG)

    # Left: Dev vs Held-Out vs Sealed Macro Calibrated Accuracy across all 12 policies
    ax = axes[0]
    _style_ax(ax)
    dev_means = [100.0 * summary["dev"]["overall_by_method"][m]["calibrated_acc"]["mean"] for m in methods]
    held_means = [100.0 * summary["heldout"]["overall_by_method"][m]["calibrated_acc"]["mean"] for m in methods]
    third_key = "heldout2" if "heldout2" in summary else ("sealed" if "sealed" in summary else None)
    y = np.arange(len(methods))
    if third_key is not None:
        third_means = [100.0 * summary[third_key]["overall_by_method"][m]["calibrated_acc"]["mean"] for m in methods]
        h_b = 0.26
        ax.barh(y - h_b, dev_means, height=h_b, color=VIOLET, alpha=0.85, label="Dev (Family A)")
        ax.barh(y, held_means, height=h_b, color=EMERALD, label="Held-Out (Family B)")
        bars = ax.barh(y + h_b, third_means, height=h_b, color=CYAN, label="Held-Out 2 (Family C)")
        label_vals = third_means
    else:
        h_b = 0.36
        ax.barh(y - h_b / 2, dev_means, height=h_b, color=VIOLET, alpha=0.82, label="Dev Templates (Family A)")
        bars = ax.barh(y + h_b / 2, held_means, height=h_b, color=EMERALD, label="Held-Out Templates (Family B)")
        label_vals = held_means
    ax.set_yticks(y)
    ax.set_yticklabels([METHOD_LABELS[m] for m in methods], fontsize=8.3)
    ax.invert_yaxis()
    ax.set_xlim(0, 112)
    ax.set_xlabel("5-Regime Macro Calibrated Accuracy (%)")
    ax.set_title("Dev vs. Held-Out vs. Held-Out 2 Generalization", fontweight="bold")
    ax.grid(axis="x", color=GRID_COL, linestyle="--", alpha=0.6)
    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.14),
        ncol=3 if third_key is not None else 2,
        facecolor=DARK_BG,
        edgecolor=GRID_COL,
        labelcolor=TEXT_COL,
        fontsize=8.0,
    )
    for bar, val in zip(bars, label_vals, strict=True):
        ax.text(min(106, val + 1.5), bar.get_y() + bar.get_height() / 2, f"{val:.1f}%", va="center", color=TEXT_COL, fontsize=7.5, fontweight="bold")

    # Right: Contradiction Recall (contradiction_audit) vs Calibrated Abstention (unanswerable_boundary)
    ax2 = axes[1]
    _style_ax(ax2)
    contr = [100.0 * summary["by_regime_method"]["contradiction_audit"][m]["contradiction_recall"]["mean"] for m in methods]
    abst = [100.0 * summary["by_regime_method"]["unanswerable_boundary"][m]["abstention_rate"]["mean"] for m in methods]
    h = 0.36
    ax2.barh(y - h / 2, contr, height=h, color=AMBER, label="Contradiction Recall (contradiction_audit)")
    ax2.barh(y + h / 2, abst, height=h, color=CYAN, label="Calibrated Abstention (unanswerable_boundary)")
    ax2.set_yticks(y)
    ax2.set_yticklabels(["" for _ in methods])
    ax2.invert_yaxis()
    ax2.set_xlim(0, 108)
    ax2.set_xlabel("Rate (%)")
    ax2.set_title("Sheaf Contradiction Resolution vs. Knowledge-Boundary Abstention", fontweight="bold")
    ax2.grid(axis="x", color=GRID_COL, linestyle="--", alpha=0.6)
    ax2.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.14),
        ncol=1,
        facecolor=DARK_BG,
        edgecolor=GRID_COL,
        labelcolor=TEXT_COL,
        fontsize=8.3,
    )

    fig.tight_layout(pad=1.0, rect=(0, 0.06, 1, 1))
    fig.savefig(out_path, facecolor=DARK_BG, dpi=200)
    plt.close(fig)


def make_auditor_diagram(auditor_res: dict[str, Any], out_path: pathlib.Path) -> None:
    strategies = ["c_q_active", "tfidf_novelty", "shortest_first", "sequential", "random", "longest_first"]
    strat_labels = ["C(q)\nActive", "TF-IDF\nNovelty", "Shortest\nFirst", "Sequential", "Random", "Longest\nFirst"]
    colors = [EMERALD, CYAN, VIOLET, MUTED_COL, BLUE, ROSE]

    fig, axes = plt.subplots(1, 3, figsize=(15.2, 5.0), dpi=200)
    fig.patch.set_facecolor(DARK_BG)
    frac_pct = round(100 * float(auditor_res.get("budget_fraction", 0.45)))

    # Panel 1: Contradictions Resolved (contradiction_audit)
    ax = axes[0]
    _style_ax(ax)
    reg_c = auditor_res["regimes"]["contradiction_audit"]["strategies"]
    vals = [reg_c[s]["contradictions_resolved"]["mean"] for s in strategies]
    lo = [max(0.0, reg_c[s]["contradictions_resolved"]["mean"] - reg_c[s]["contradictions_resolved"]["ci_low"]) for s in strategies]
    hi = [max(0.0, reg_c[s]["contradictions_resolved"]["ci_high"] - reg_c[s]["contradictions_resolved"]["mean"]) for s in strategies]
    x = np.arange(len(strategies))
    ax.bar(x, vals, yerr=[lo, hi], color=colors, capsize=3, edgecolor=DARK_BG, error_kw={"ecolor": TEXT_COL})
    ax.set_xticks(x)
    ax.set_xticklabels(strat_labels, fontsize=8.0)
    ax.set_ylabel("Resolved H^1 Contradictions (Mean)")
    ax.set_title(f"Contradiction Resolution\n(contradiction_audit, {frac_pct}% budget)", fontweight="bold", fontsize=9.8)
    ax.grid(axis="y", color=GRID_COL, linestyle="--", alpha=0.6)

    # Panel 2: Unique Claims Extracted (boilerplate_noisy_tv)
    ax = axes[1]
    _style_ax(ax)
    reg_b = auditor_res["regimes"]["boilerplate_noisy_tv"]["strategies"]
    vals = [reg_b[s]["unique_claims"]["mean"] for s in strategies]
    lo = [max(0.0, reg_b[s]["unique_claims"]["mean"] - reg_b[s]["unique_claims"]["ci_low"]) for s in strategies]
    hi = [max(0.0, reg_b[s]["unique_claims"]["ci_high"] - reg_b[s]["unique_claims"]["mean"]) for s in strategies]
    ax.bar(x, vals, yerr=[lo, hi], color=colors, capsize=3, edgecolor=DARK_BG, error_kw={"ecolor": TEXT_COL})
    ax.set_xticks(x)
    ax.set_xticklabels(strat_labels, fontsize=8.0)
    ax.set_ylabel("Unique Factual Claims Read")
    ax.set_title(f"Factual Claim Yield Under Noise\n(boilerplate_noisy_tv, {frac_pct}% budget)", fontweight="bold", fontsize=9.8)
    ax.grid(axis="y", color=GRID_COL, linestyle="--", alpha=0.6)

    # Panel 3: Noise Document Ratio Read (boilerplate_noisy_tv)
    ax = axes[2]
    _style_ax(ax)
    vals = [100.0 * reg_b[s]["noise_docs_read_ratio"]["mean"] for s in strategies]
    lo = [max(0.0, 100.0 * (reg_b[s]["noise_docs_read_ratio"]["mean"] - reg_b[s]["noise_docs_read_ratio"]["ci_low"])) for s in strategies]
    hi = [max(0.0, 100.0 * (reg_b[s]["noise_docs_read_ratio"]["ci_high"] - reg_b[s]["noise_docs_read_ratio"]["mean"])) for s in strategies]
    ax.bar(x, vals, yerr=[lo, hi], color=colors, capsize=3, edgecolor=DARK_BG, error_kw={"ecolor": TEXT_COL})
    ax.set_xticks(x)
    ax.set_xticklabels(strat_labels, fontsize=8.0)
    ax.set_ylabel("Boilerplate Docs Read (%) ↓")
    ax.set_title(f"Boilerplate Distractor Exposure ↓\n(boilerplate_noisy_tv, {frac_pct}% budget)", fontweight="bold", fontsize=9.8)
    ax.grid(axis="y", color=GRID_COL, linestyle="--", alpha=0.6)

    fig.suptitle(
        f"Active Corpus Explorer & Sheaf Contradiction Auditor ({auditor_res['n_seeds']} Matched Seeds)",
        color=TEXT_COL,
        fontsize=12.2,
        fontweight="bold",
        y=0.98,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(out_path, facecolor=DARK_BG, dpi=200)
    plt.close(fig)


def make_symbolic_geometry_diagram(out_path: pathlib.Path) -> None:
    from epistemic_curiosity_nlp.uncertainty import diagonal_gaussian_fisher_rao_sq, dirichlet_decomposition

    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.7), dpi=200)
    fig.patch.set_facecolor(DARK_BG)

    # Panel 1: Dirichlet EU vs AU as alpha_0 increases under uniform ambiguity
    ax = axes[0]
    _style_ax(ax)
    a_vals = np.logspace(-0.5, 2.5, 80)
    tot, ale, epi = [], [], []
    for a in a_vals:
        h_t, h_a, h_e = dirichlet_decomposition(np.array([a, a, a, a], dtype=np.float64))
        tot.append(h_t)
        ale.append(h_a)
        epi.append(h_e)
    ax.semilogx(a_vals, tot, color=TEXT_COL, lw=2.0, linestyle="--", label="Total H(E[p]) = ln 4")
    ax.semilogx(a_vals, ale, color=AMBER, lw=2.2, label="Aleatoric E[H(p)]")
    ax.semilogx(a_vals, epi, color=CYAN, lw=2.4, label=r"Epistemic MI $I(Y;P\mid\alpha)$")
    ax.set_xlabel("Symmetric Dirichlet Concentration a (per class)")
    ax.set_ylabel("Uncertainty (nats)")
    ax.set_title("Dirichlet EU vs. AU Separation\n(EU → 0 while AU → ln 4)", fontweight="bold", fontsize=9.8)
    ax.grid(color=GRID_COL, linestyle="--", alpha=0.6)
    ax.legend(facecolor=DARK_BG, edgecolor=GRID_COL, labelcolor=TEXT_COL, fontsize=8)

    # Panel 2: Diagonal Gaussian Fisher-Rao vs Euclidean as variance changes
    ax = axes[1]
    _style_ax(ax)
    sigmas = np.linspace(0.25, 2.5, 80)
    fr_dists = [
        np.sqrt(diagonal_gaussian_fisher_rao_sq(np.array([0.0]), np.array([s**2]), np.array([1.0]), np.array([s**2]), eps=1e-9))
        for s in sigmas
    ]
    euc_dists = [1.0 for _ in sigmas]
    ax.plot(sigmas, fr_dists, color=VIOLET, lw=2.4, label=r"Fisher-Rao $d_{FR}(\mu=0, \mu=1; \sigma)$")
    ax.plot(sigmas, euc_dists, color=MUTED_COL, lw=1.8, linestyle="--", label=r"Unweighted Euclidean $|\Delta\mu|$")
    ax.set_xlabel(r"Dimension Uncertainty $\sigma$")
    ax.set_ylabel("Distance")
    ax.set_title("Inverse-Variance Fisher-Rao Weighting\n(Noisy Dimensions Automatically Downweighted)", fontweight="bold", fontsize=9.5)
    ax.grid(color=GRID_COL, linestyle="--", alpha=0.6)
    ax.legend(facecolor=DARK_BG, edgecolor=GRID_COL, labelcolor=TEXT_COL, fontsize=8)

    # Panel 3: Cellular Sheaf Coboundary Energy E = min ||delta^0 x||^2 vs twist angle theta
    ax = axes[2]
    _style_ax(ax)
    # 3-cycle with transitions (1, 1, cos(theta)): consistent at cos(theta)=+1, contradicted at -1
    thetas = np.linspace(0, np.pi, 80)
    energies = []
    for th in thetas:
        c = float(np.cos(th))
        delta0 = np.array([[1.0, -1.0, 0.0], [0.0, 1.0, -1.0], [-c, 0.0, 1.0]])
        # Smallest eigenvalue of delta0^T delta0 = min_{||x||=1} ||delta0 x||^2
        eigmin = float(np.linalg.eigvalsh(delta0.T @ delta0)[0])
        energies.append(max(0.0, eigmin))
    ax.plot(np.degrees(thetas), energies, color=ROSE, lw=2.4, label="min ||δ⁰x||² (unit norm)")
    ax.axvline(0.0, color=EMERALD, linestyle=":", lw=1.6, label="Consistent (0°, H¹=0)")
    ax.axvline(180.0, color=AMBER, linestyle=":", lw=1.6, label="Contradiction (180°, H¹≠0)")
    ax.set_xlabel("Claim Disagreement Angle θ (degrees)")
    ax.set_ylabel("Minimum Coboundary Energy")
    ax.set_title("Sheaf H¹ Contradiction Energy\n(Zero iff Consistent, >0 Under Contradiction)", fontweight="bold", fontsize=9.5)
    ax.grid(color=GRID_COL, linestyle="--", alpha=0.6)
    ax.legend(facecolor=DARK_BG, edgecolor=GRID_COL, labelcolor=TEXT_COL, fontsize=8)

    fig.suptitle("Symbolically Verified Mathematical Foundations (5/5 SymPy Checks)", color=TEXT_COL, fontsize=12, fontweight="bold", y=0.98)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(out_path, facecolor=DARK_BG, dpi=200)
    plt.close(fig)


def make_budget_pareto_diagram(summary: dict[str, Any], out_path: pathlib.Path) -> None:
    """Plot Matched-Budget Accuracy vs. Tokens Pareto curves and Trajectory-Matched EU vs H Ablation."""
    sweep = summary.get("budget_sweep_heldout", {})
    eu_h = summary.get("eu_vs_h_ablation", {})
    if not sweep or not eu_h:
        return

    fig, axes = plt.subplots(1, 2, figsize=(14.8, 5.8), dpi=200)
    fig.patch.set_facecolor(DARK_BG)

    ax = axes[0]
    _style_ax(ax)
    budgets = sorted(sweep.keys(), key=lambda k: int(k))
    focus_methods = [
        ("mind_uncertainty_rag", EMERALD, "o"),
        ("fisher_rao_retrieval_rag", CYAN, "s"),
        ("logtoku_dirichlet_rag", BLUE, "^"),
        ("entropy_only_rag", VIOLET, "D"),
        ("c_q_no_cost", AMBER, "P"),
        ("c_q_hybrid_curiosity", ROSE, "*"),
        ("gehc_nlp_belief_shift", "#F97316", "v"),
        ("iterative_bm25_naive", MUTED_COL, "x"),
    ]
    for m, col, mk in focus_methods:
        if m not in sweep[budgets[0]]:
            continue
        xs = [float(sweep[b][m]["mean_tokens"]) for b in budgets]
        ys = [100.0 * float(sweep[b][m]["calibrated_acc_mean"]) for b in budgets]
        ax.plot(xs, ys, marker=mk, lw=2.1, markersize=6.5, color=col, label=METHOD_LABELS[m])

    ax.set_xlabel("Mean Tokens Read per Query")
    ax.set_ylabel("Held-Out Macro Calibrated Accuracy (%)")
    b_str = ", ".join(budgets)
    ax.set_title(f"Matched-Budget Pareto Curves (B = {b_str})", fontweight="bold")
    ax.grid(color=GRID_COL, linestyle="--", alpha=0.6)
    ax.legend(facecolor=DARK_BG, edgecolor=GRID_COL, labelcolor=TEXT_COL, fontsize=7.8, loc="lower right")

    ax2 = axes[1]
    _style_ax(ax2)
    ab_methods = [
        m
        for m in (
            "fisher_rao_retrieval_rag",
            "entropy_only_rag",
            "logtoku_dirichlet_rag",
            "committee_plus_sheaf",
            "c_q_hybrid_curiosity",
        )
        if m in eu_h
    ]
    y = np.arange(len(ab_methods))
    h_aurc = [float(eu_h[m]["within_aurc_h"]) for m in ab_methods]
    eu_aurc = [float(eu_h[m]["within_aurc_eu"]) for m in ab_methods]
    bar_h = 0.36
    ax2.barh(y - bar_h / 2, h_aurc, height=bar_h, color=VIOLET, alpha=0.85, label="Total Entropy (H) Ranking AURC ↓")
    ax2.barh(y + bar_h / 2, eu_aurc, height=bar_h, color=CYAN, label="Dirichlet Epistemic (EU) Ranking AURC ↓")
    for idx, (hv, ev) in enumerate(zip(h_aurc, eu_aurc, strict=True)):
        delta = hv - ev
        ax2.text(
            max(hv, ev) + 0.008,
            idx,
            f"Δ={delta:+.3f}",
            va="center",
            color=EMERALD if delta > 0 else ROSE,
            fontsize=8.0,
            fontweight="bold",
        )
    ax2.set_yticks(y)
    ax2.set_yticklabels([METHOD_LABELS[m] for m in ab_methods], fontsize=8.3)
    ax2.invert_yaxis()
    ax2.set_xlim(0, max(h_aurc + eu_aurc) * 1.28)
    ax2.set_xlabel("Within-Policy Selective-Prediction AURC (Lower is Better ↓)")
    ax2.set_title("Within-Policy AURC: Dirichlet EU vs. Total Entropy (Identical Trajectories)", fontweight="bold")
    ax2.grid(axis="x", color=GRID_COL, linestyle="--", alpha=0.6)
    ax2.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.14),
        ncol=1,
        facecolor=DARK_BG,
        edgecolor=GRID_COL,
        labelcolor=TEXT_COL,
        fontsize=8.2,
    )

    fig.tight_layout(pad=1.0, rect=(0, 0.06, 1, 1))
    fig.savefig(out_path, facecolor=DARK_BG, dpi=200)
    plt.close(fig)


def main() -> None:
    root = pathlib.Path(__file__).resolve().parents[1]
    res_dir = root / "results"
    diag_dir = root / "diagrams"
    diag_dir.mkdir(parents=True, exist_ok=True)

    summary = json.loads((res_dir / "aggregated_summary.json").read_text(encoding="utf-8"))
    auditor_res = json.loads((res_dir / "auditor_benchmark.json").read_text(encoding="utf-8"))

    make_architecture_diagram(diag_dir / "architecture_nlp_curiosity.png")
    make_heatmap(summary, diag_dir / "calibrated_accuracy_heatmap.png")
    make_regime_bars_and_abstention(summary, diag_dir / "regime_bars_and_abstention.png")
    make_auditor_diagram(auditor_res, diag_dir / "active_auditor_and_sheaf.png")
    make_symbolic_geometry_diagram(diag_dir / "symbolic_geometry_and_uncertainty.png")
    make_budget_pareto_diagram(summary, diag_dir / "budget_pareto_and_ablation.png")
    print("Generated 6 diagrams in", diag_dir)


if __name__ == "__main__":
    main()
