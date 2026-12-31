"""Information-geometric uncertainty quantification, Dirichlet decomposition, and curiosity scoring."""

from __future__ import annotations

import numpy as np
from scipy.special import digamma

_EPS_PROB = 1e-12


def _normalize_simplex(p: np.ndarray) -> np.ndarray:
    """Safely project a nonnegative 1D vector onto the probability simplex."""
    arr = np.asarray(p, dtype=np.float64)
    if arr.ndim != 1 or arr.size == 0:
        raise ValueError("Simplex distribution must be a non-empty 1D array.")
    if not np.all(np.isfinite(arr)):
        raise ValueError("Simplex distribution contains non-finite values.")
    if np.any(arr < -1e-12):
        raise ValueError("Simplex distribution contains negative probabilities.")
    clipped = np.maximum(arr, 0.0)
    total = float(np.sum(clipped))
    if total <= 0.0:
        return np.full(arr.shape, 1.0 / arr.size, dtype=np.float64)
    return clipped / total


def _shannon_entropy(p: np.ndarray) -> float:
    """Shannon entropy H(p) in nats for a simplex vector p."""
    mask = p > 0.0
    if not np.any(mask):
        return 0.0
    pm = p[mask]
    return float(max(0.0, -np.sum(pm * np.log(pm))))


def dirichlet_decomposition(alpha: np.ndarray) -> tuple[float, float, float]:
    """Decompose Dirichlet predictive uncertainty into total, aleatoric, and epistemic MI (nats).

    Given Dirichlet concentration parameters ``alpha > 0`` of shape ``(K,)``:
      - ``total_entropy = H(E[p]) = -sum_k p_bar_k * log(p_bar_k)`` where ``p_bar = alpha / sum(alpha)``
      - ``aleatoric_entropy = E[H(p)] = digamma(alpha0 + 1) - sum_k (alpha_k / alpha0) * digamma(alpha_k + 1)``
      - ``epistemic_mi = max(0.0, total_entropy - aleatoric_entropy) = I(Y; P | alpha)``
    """
    arr = np.asarray(alpha, dtype=np.float64)
    if arr.ndim != 1 or arr.size == 0:
        raise ValueError("Dirichlet alpha must be a non-empty 1D array.")
    if not np.all(np.isfinite(arr)) or np.any(arr < 0.0) or float(np.sum(arr)) <= 0.0:
        raise ValueError("Dirichlet alpha must be finite, nonnegative, and have positive sum.")

    safe_alpha = np.maximum(arr, _EPS_PROB)
    alpha0 = float(np.sum(safe_alpha))
    p_bar = safe_alpha / alpha0

    total_entropy = _shannon_entropy(p_bar)
    aleatoric_raw = float(digamma(alpha0 + 1.0) - np.sum(p_bar * digamma(safe_alpha + 1.0)))
    aleatoric_entropy = max(0.0, aleatoric_raw)
    epistemic_mi = max(0.0, total_entropy - aleatoric_entropy)
    return total_entropy, aleatoric_entropy, epistemic_mi


def simplex_fisher_rao(p: np.ndarray, q: np.ndarray) -> float:
    """Exact Fisher-Rao geodesic distance on the probability simplex.

    Uses the numerically stable chord formula:
        ``d_FR(p, q) = 4 * arcsin(0.5 * ||sqrt(p) - sqrt(q)||_2)``
    which is identically equal to ``2 * arccos(sum_i sqrt(p_i * q_i))`` without
    precision loss near ``p == q``.
    """
    p_norm = _normalize_simplex(p)
    q_norm = _normalize_simplex(q)
    if p_norm.shape != q_norm.shape:
        raise ValueError(f"Shape mismatch on simplex: {p_norm.shape} vs {q_norm.shape}.")

    chord = float(np.linalg.norm(np.sqrt(p_norm) - np.sqrt(q_norm)))
    half_chord = float(np.clip(0.5 * chord, 0.0, 1.0))
    return float(4.0 * np.arcsin(half_chord))


def committee_js_disagreement(distributions: list[np.ndarray]) -> float:
    """Jensen-Shannon divergence ``H(mean_m p_m) - mean_m H(p_m)`` in nats (>= 0)."""
    if len(distributions) <= 1:
        return 0.0

    normalized = [_normalize_simplex(dist) for dist in distributions]
    dim = normalized[0].shape[0]
    for dist in normalized[1:]:
        if dist.shape[0] != dim:
            raise ValueError("All committee distributions must share the same dimension.")

    stacked = np.vstack(normalized)
    mean_dist = np.mean(stacked, axis=0)
    h_mean = _shannon_entropy(mean_dist)
    mean_h = float(np.mean([_shannon_entropy(row) for row in stacked]))
    return max(0.0, h_mean - mean_h)


def cost_normalized_curiosity(
    info_gain: float,
    capability_gain: float,
    progress: float,
    falsification: float,
    cost: float,
    alpha: float = 1.0,
    beta: float = 0.5,
    gamma: float = 0.5,
    delta: float = 1.0,
    epsilon: float = 1.0,
) -> float:
    """Exact PGIS cost-normalized multi-objective epistemic curiosity policy ``C(q)``.

    ``C(q) = (alpha*I + beta*G + gamma*P + delta*F) / (epsilon + max(0.0, cost))``
    """
    if epsilon <= 0.0:
        raise ValueError("Cost regularization floor epsilon must be strictly positive.")
    numerator = (
        alpha * float(info_gain)
        + beta * float(capability_gain)
        + gamma * float(progress)
        + delta * float(falsification)
    )
    denominator = float(epsilon) + max(0.0, float(cost))
    return float(numerator / denominator)


def diagonal_gaussian_fisher_rao_sq(
    mu1: np.ndarray,
    var1: np.ndarray,
    mu2: np.ndarray,
    var2: np.ndarray,
    eps: float = 1e-4,
) -> float:
    """Exact closed-form diagonal Gaussian Fisher-Rao squared distance in O(d) time.

    For each coordinate ``i``, computes the exact 1D univariate normal geodesic distance
    on the Poincare upper half-plane ``(mu, sqrt(2)*sigma)``:
        ``d_i = sqrt(2) * arccosh(1 + ((mu1_i - mu2_i)^2 + 2*(s1_i - s2_i)^2) / (4*s1_i*s2_i))``
    where ``s = sqrt(max(var, 0) + eps)``, and returns ``sum_i d_i^2``.
    """
    m1 = np.asarray(mu1, dtype=np.float64)
    v1 = np.asarray(var1, dtype=np.float64)
    m2 = np.asarray(mu2, dtype=np.float64)
    v2 = np.asarray(var2, dtype=np.float64)
    if not (m1.shape == v1.shape == m2.shape == v2.shape):
        raise ValueError("mu1, var1, mu2, and var2 must all have the same shape.")
    if eps <= 0.0:
        raise ValueError("Variance floor eps must be strictly positive.")

    s1 = np.sqrt(np.maximum(v1, 0.0) + eps)
    s2 = np.sqrt(np.maximum(v2, 0.0) + eps)
    x = ((m1 - m2) ** 2 + 2.0 * (s1 - s2) ** 2) / (4.0 * s1 * s2)
    x = np.maximum(x, 0.0)
    # Numerically exact form of arccosh(1 + x) without cancellation near x = 0.
    acosh_term = np.log1p(x + np.sqrt(x * (x + 2.0)))
    d_sq = 2.0 * (acosh_term**2)
    return float(np.sum(d_sq))


def inverse_variance_fisher_sq(
    mu1: np.ndarray,
    var1: np.ndarray,
    mu2: np.ndarray,
    var2: np.ndarray,
    eps: float = 1e-4,
) -> float:
    """Local quadratic inverse-variance Fisher-Rao approximation in O(d) time."""
    m1 = np.asarray(mu1, dtype=np.float64)
    v1 = np.asarray(var1, dtype=np.float64)
    m2 = np.asarray(mu2, dtype=np.float64)
    v2 = np.asarray(var2, dtype=np.float64)
    if not (m1.shape == v1.shape == m2.shape == v2.shape):
        raise ValueError("mu1, var1, mu2, and var2 must all have the same shape.")

    s1 = np.sqrt(np.maximum(v1, 0.0) + eps)
    s2 = np.sqrt(np.maximum(v2, 0.0) + eps)
    v_mid = 0.5 * (s1**2 + s2**2)
    return float(np.sum(((m1 - m2) ** 2 + 2.0 * (s1 - s2) ** 2) / v_mid))
