"""Hybrid Fisher-Rao, lexical, dense, and Query-by-Committee retrieval with text-only noise estimation."""

from __future__ import annotations

import math
import re
from collections import Counter

import numpy as np
from scipy import sparse
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer

from epistemic_curiosity_nlp.types import Document, RetrievalHit
from epistemic_curiosity_nlp.uncertainty import diagonal_gaussian_fisher_rao_sq

_WORD_RE = re.compile(r"[A-Za-z0-9_]+")
_HEX_OR_NOISE_TOKEN_RE = re.compile(
    r"^(?:[0-9a-f]{7,}|[a-z]{1,5}\d{3,}|\d{3,}[a-z]{1,5}|"
    r"[a-z0-9_-]*\d[a-z]+\d[a-z0-9_-]*|[bcdfghjklmnpqrstvwxyz]{5,}|"
    r"[bcdfghjklmnpqrstvwxyz]{3,})$",
    re.IGNORECASE,
)
_BOILERPLATE_PHRASES: tuple[str, ...] = (
    "all rights reserved",
    "terms of service",
    "privacy policy",
    "cookie policy",
    "do not reply",
    "auto-generated",
    "automatically generated",
    "for informational purposes only",
    "no warranty",
    "disclaimer",
    "lorem ipsum",
    "click here",
    "subscribe now",
    "unsubscribe",
    "copyright notice",
    "standard notice",
    "heartbeat",
    "status ok",
    "telemetry ping",
    "placeholder text",
    "boilerplate",
    "confidentiality notice",
    "intended recipient",
)
_COMMON_FUNCTION_WORDS: frozenset[str] = frozenset(
    {
        "the",
        "is",
        "are",
        "was",
        "were",
        "be",
        "been",
        "in",
        "of",
        "to",
        "and",
        "for",
        "by",
        "on",
        "with",
        "at",
        "from",
        "that",
        "as",
        "an",
        "a",
        "has",
        "have",
        "had",
        "it",
        "its",
        "or",
        "not",
        "which",
        "this",
        "these",
        "their",
        "also",
        "under",
        "over",
        "into",
        "between",
    }
)
_FACTUAL_VERBS_RE = re.compile(
    r"\b(?:uses|utilizes|operates|runs|developed|headquartered|located|based|"
    r"achieved|reported|measured|recorded|founded|led|directed|requires|produces|"
    r"outputs|contains|equals|confirmed|supersedes|erratum|audit|correction|"
    r"connects|depends|published|built|designed|costs|supports|implements)\b",
    re.IGNORECASE,
)
_NUMERIC_FACT_RE = re.compile(
    r"(?:\b\d+(?:\.\d+)?\s*(?:%|ms|s|hz|khz|mhz|ghz|kb|mb|gb|tb|km|m|kg|mw|kw|qubits?|tokens?|params?)\b"
    r"|\b(?:19|20)\d{2}\b|\$\s*\d+(?:\.\d+)?|[A-Za-z0-9_]+\s*=\s*[\d\.]+)",
    re.IGNORECASE,
)
_PROPER_ENTITY_RE = re.compile(r"\b[A-Z][a-zA-Z0-9]+(?:\s+[A-Z][a-zA-Z0-9]+)*\b")


def document_noise_score(text: str) -> float:
    """Estimate document noise/boilerplate/gibberish in ``[0, 1]`` strictly from text.

    Combines three text-only signals (never reading document labels or metadata):
      1. Repeated boilerplate phrase and n-gram/line redundancy ratio.
      2. Lexical entropy and hapax-legomena anomalies (extreme repetition OR
         unnaturally uniform synthetic gibberish / low function-word rate).
      3. Declarative/factual structure density (concrete relational, numeric, or
         entity statements vs. filler/disclaimer/log noise).
    """
    stripped = text.strip()
    if not stripped:
        return 1.0

    lower = stripped.lower()
    tokens = _WORD_RE.findall(lower)
    n_tokens = len(tokens)
    if n_tokens == 0:
        return 1.0

    # 1. Boilerplate phrases & n-gram / line repetition redundancy
    phrase_hits = sum(1 for phrase in _BOILERPLATE_PHRASES if phrase in lower)
    phrase_score = min(1.0, phrase_hits / 2.5)

    bigram_redundancy = 0.0
    if n_tokens >= 6:
        bigrams = [(tokens[i], tokens[i + 1]) for i in range(n_tokens - 1)]
        bigram_redundancy = 1.0 - (len(set(bigrams)) / len(bigrams))

    trigram_redundancy = 0.0
    if n_tokens >= 9:
        trigrams = [(tokens[i], tokens[i + 1], tokens[i + 2]) for i in range(n_tokens - 2)]
        trigram_redundancy = 1.0 - (len(set(trigrams)) / len(trigrams))

    lines = [ln.strip().lower() for ln in stripped.splitlines() if ln.strip()]
    line_redundancy = 0.0
    if len(lines) >= 3:
        line_redundancy = 1.0 - (len(set(lines)) / len(lines))

    redundancy_score = min(
        1.0,
        0.45 * phrase_score
        + 0.30 * max(bigram_redundancy, trigram_redundancy * 1.2)
        + 0.25 * line_redundancy,
    )

    # 2. Lexical entropy & hapax-legomena anomaly
    counts = Counter(tokens)
    n_unique = len(counts)
    ttr = n_unique / n_tokens
    probs = np.array(list(counts.values()), dtype=np.float64) / n_tokens
    ent = float(-np.sum(probs * np.log(probs)))
    max_ent = math.log(n_tokens) if n_tokens > 1 else 1.0
    norm_ent = ent / max_ent if max_ent > 0 else 0.0

    # Low-diversity repetition penalty (only meaningful on moderately long texts)
    low_diversity_penalty = 0.0
    if n_tokens >= 18:
        if ttr < 0.45:
            low_diversity_penalty = min(1.0, (0.45 - ttr) / 0.30)
        if norm_ent < 0.72:
            low_diversity_penalty = max(low_diversity_penalty, min(1.0, (0.72 - norm_ent) / 0.35))

    # Synthetic gibberish / random jargon noise penalty
    hapax_ratio = sum(1 for c in counts.values() if c == 1) / max(1, n_unique)
    func_ratio = sum(1 for tok in tokens if tok in _COMMON_FUNCTION_WORDS) / n_tokens
    gibberish_tok_ratio = sum(1 for tok in tokens if _HEX_OR_NOISE_TOKEN_RE.match(tok)) / n_tokens

    gibberish_penalty = 0.0
    if gibberish_tok_ratio > 0.12:
        gibberish_penalty += min(1.0, (gibberish_tok_ratio - 0.10) / 0.25)
    if n_tokens >= 15 and hapax_ratio > 0.88 and func_ratio < 0.08:
        gibberish_penalty += min(0.85, (hapax_ratio - 0.80) * 3.5 + (0.10 - func_ratio) * 5.0)
    elif n_tokens >= 12 and func_ratio < 0.05 and norm_ent > 0.94:
        gibberish_penalty += 0.65
    gibberish_penalty = min(1.0, gibberish_penalty)

    entropy_anomaly = max(low_diversity_penalty, gibberish_penalty)

    # 3. Declarative / factual structure density
    verb_hits = len(_FACTUAL_VERBS_RE.findall(stripped))
    numeric_hits = len(_NUMERIC_FACT_RE.findall(stripped))
    entity_hits = len(_PROPER_ENTITY_RE.findall(stripped))
    sentence_count = max(1, len(re.findall(r"[.!?\n]+", stripped)))

    # Normalize factual evidence density in [0, 1]
    factual_raw = (
        0.50 * min(1.0, verb_hits / max(1.0, sentence_count * 0.7))
        + 0.30 * min(1.0, numeric_hits / max(1.0, sentence_count * 0.5))
        + 0.20 * min(1.0, entity_hits / max(2.0, sentence_count * 1.5))
    )
    # Discount apparent factual hits if text is predominantly gibberish or boilerplate phrases
    factual_density = factual_raw * (1.0 - 0.65 * gibberish_penalty) * (1.0 - 0.5 * phrase_score)
    lack_of_substance = max(0.0, 1.0 - factual_density)

    # Combine smoothly: clear boilerplate/gibberish pushes high; clean factual text stays low
    raw_noise = (
        0.42 * redundancy_score
        + 0.38 * entropy_anomaly
        + 0.20 * lack_of_substance * (0.35 + 0.65 * max(redundancy_score, entropy_anomaly))
    )
    # Strong override when multiple explicit boilerplate phrases or severe gibberish appear
    if phrase_hits >= 2 or gibberish_penalty >= 0.70 or trigram_redundancy >= 0.45:
        raw_noise = max(raw_noise, 0.72 + 0.25 * max(phrase_score, gibberish_penalty, trigram_redundancy))

    return float(np.clip(raw_noise, 0.0, 1.0))


def _l2_normalize_rows(mat: np.ndarray) -> np.ndarray:
    """Safely L2-normalize each row of a 2D array."""
    norms = np.linalg.norm(mat, axis=1, keepdims=True)
    safe = np.where(norms > 1e-12, norms, 1.0)
    return mat / safe


def _l2_normalize_vec(vec: np.ndarray) -> np.ndarray:
    """Safely L2-normalize a 1D vector."""
    norm = float(np.linalg.norm(vec))
    if norm <= 1e-12:
        return np.zeros_like(vec, dtype=np.float64)
    return vec / norm


class HybridFisherRaoIndex:
    """Hybrid TF-IDF + dense SVD + Diagonal Fisher-Rao + Query-by-Committee document index."""

    def __init__(
        self,
        docs: list[Document],
        n_components: int = 32,
        temp: float = 1.0,
        ramp_n: int = 10,
        seed: int = 42,
    ) -> None:
        self._docs: list[Document] = list(docs)
        self._doc_by_id: dict[str, Document] = {d.doc_id: d for d in self._docs}
        self._id_to_idx: dict[str, int] = {d.doc_id: i for i, d in enumerate(self._docs)}
        self._n_components = int(n_components)
        self._temp = max(1e-6, float(temp))
        self._ramp_n = max(1, int(ramp_n))
        self._seed = int(seed)

        n_docs = len(self._docs)
        self.access_counts: np.ndarray = np.zeros(n_docs, dtype=int)
        self._noise_scores: np.ndarray = np.array(
            [document_noise_score(d.text) for d in self._docs],
            dtype=np.float64,
        )

        if n_docs == 0:
            self._vectorizer: TfidfVectorizer | None = None
            self._tfidf_matrix = sparse.csr_matrix((0, 0), dtype=np.float64)
            self._svd: TruncatedSVD | None = None
            self._doc_embeddings = np.zeros((0, 2), dtype=np.float64)
            self._base_vars = np.zeros((0, 2), dtype=np.float64)
            self._doc_vars = np.zeros((0, 2), dtype=np.float64)
            self._welford_n = np.zeros(0, dtype=int)
            self._welford_mean = np.zeros((0, 2), dtype=np.float64)
            self._welford_m2 = np.zeros((0, 2), dtype=np.float64)
            self._committee_views: list[dict[str, np.ndarray | float]] = []
            return

        corpus_texts = [f"{d.title} {d.text}".strip() for d in self._docs]
        self._vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=4096,
            sublinear_tf=True,
            stop_words="english",
        )
        try:
            tfidf = self._vectorizer.fit_transform(corpus_texts)
        except ValueError:
            self._vectorizer = TfidfVectorizer(
                ngram_range=(1, 2),
                max_features=4096,
                sublinear_tf=True,
                stop_words=None,
            )
            tfidf = self._vectorizer.fit_transform(corpus_texts)

        self._tfidf_matrix = tfidf.tocsr().astype(np.float64)
        n_feats = self._tfidf_matrix.shape[1]

        # Deterministic dense SVD embedding
        max_rank = min(n_docs - 1, n_feats - 1)
        if max_rank >= 2:
            target_k = min(self._n_components, max(2, max_rank))
            target_k = min(target_k, max_rank)
            self._svd = TruncatedSVD(n_components=target_k, random_state=self._seed)
            dense_raw = self._svd.fit_transform(self._tfidf_matrix)
            self._doc_embeddings = _l2_normalize_rows(np.asarray(dense_raw, dtype=np.float64))
        else:
            self._svd = None
            dense_raw = self._tfidf_matrix.toarray().astype(np.float64)
            if dense_raw.shape[1] == 0:
                dense_raw = np.ones((n_docs, 2), dtype=np.float64)
            self._doc_embeddings = _l2_normalize_rows(dense_raw)

        emb_dim = self._doc_embeddings.shape[1]

        # Per-document diagonal variance initialized strictly from text-derived noise & local dispersion
        # Baseline is 0.25; higher text noise inflates variance smoothly.
        doc_spread = np.std(self._doc_embeddings, axis=1, keepdims=True)
        noise_col = self._noise_scores[:, None]
        self._base_vars = 0.25 * (1.0 + 3.0 * noise_col + 0.15 * doc_spread) * np.ones(
            (n_docs, emb_dim), dtype=np.float64
        )
        self._doc_vars = self._base_vars.copy()

        # Welford online statistics for query context variance tracking
        self._welford_n = np.zeros(n_docs, dtype=int)
        self._welford_mean = np.zeros((n_docs, emb_dim), dtype=np.float64)
        self._welford_m2 = np.zeros((n_docs, emb_dim), dtype=np.float64)

        # Pre-build M=5 deterministic feature-subsampled committee views
        self._committee_views = self._build_committee_views(n_members=5)

    def _build_committee_views(self, n_members: int) -> list[dict[str, np.ndarray | float]]:
        rng = np.random.default_rng(self._seed + 1009)
        n_feats = self._tfidf_matrix.shape[1]
        emb_dim = self._doc_embeddings.shape[1]
        lex_weights = np.linspace(0.85, 0.15, num=max(1, n_members))

        views: list[dict[str, np.ndarray | float]] = []
        for m in range(n_members):
            if n_feats > 1:
                lex_mask = (rng.random(n_feats) < 0.70).astype(np.float64)
                if not np.any(lex_mask):
                    lex_mask[m % n_feats] = 1.0
            else:
                lex_mask = np.ones(n_feats, dtype=np.float64)

            if emb_dim > 1:
                dense_mask = (rng.random(emb_dim) < 0.72).astype(np.float64)
                if not np.any(dense_mask):
                    dense_mask[m % emb_dim] = 1.0
            else:
                dense_mask = np.ones(emb_dim, dtype=np.float64)

            # Precompute row norms under the masked views for fast cosine evaluation
            masked_tfidf = self._tfidf_matrix.multiply(lex_mask)
            lex_norms = np.asarray(np.sqrt(masked_tfidf.multiply(masked_tfidf).sum(axis=1))).ravel()
            lex_norms = np.where(lex_norms > 1e-12, lex_norms, 1.0)

            masked_dense = self._doc_embeddings * dense_mask[None, :]
            dense_norms = np.linalg.norm(masked_dense, axis=1)
            dense_norms = np.where(dense_norms > 1e-12, dense_norms, 1.0)

            views.append(
                {
                    "lex_mask": lex_mask,
                    "lex_norms": lex_norms,
                    "dense_mask": dense_mask,
                    "dense_norms": dense_norms,
                    "lex_weight": float(lex_weights[m]),
                }
            )
        return views

    def encode_query(self, query: str) -> tuple[sparse.csr_matrix, np.ndarray]:
        """Encode a query string into ``(tfidf_row, dense_unit_vec)``."""
        if self._vectorizer is None or len(self._docs) == 0:
            return sparse.csr_matrix((1, 0), dtype=np.float64), np.zeros(2, dtype=np.float64)

        q_tfidf = self._vectorizer.transform([query]).tocsr().astype(np.float64)
        if self._svd is not None:
            q_dense = self._svd.transform(q_tfidf)[0].astype(np.float64)
        else:
            q_dense = q_tfidf.toarray()[0].astype(np.float64)
            if q_dense.size == 0:
                q_dense = np.ones(2, dtype=np.float64)
        return q_tfidf, _l2_normalize_vec(q_dense)

    def _lexical_scores(self, q_tfidf: sparse.csr_matrix) -> np.ndarray:
        if len(self._docs) == 0:
            return np.zeros(0, dtype=np.float64)
        scores = np.asarray(self._tfidf_matrix.dot(q_tfidf.T).toarray()).ravel()
        return np.clip(scores, 0.0, 1.0)

    def _dense_cosine_scores(self, q_dense: np.ndarray) -> np.ndarray:
        if len(self._docs) == 0:
            return np.zeros(0, dtype=np.float64)
        if float(np.linalg.norm(q_dense)) <= 1e-12:
            return np.zeros(len(self._docs), dtype=np.float64)
        scores = self._doc_embeddings @ q_dense
        return np.clip(scores, -1.0, 1.0)

    def _fisher_rao_sq_all(self, q_dense: np.ndarray) -> np.ndarray:
        n_docs = len(self._docs)
        if n_docs == 0:
            return np.zeros(0, dtype=np.float64)
        q_var = np.full(q_dense.shape, 0.25, dtype=np.float64)
        out = np.empty(n_docs, dtype=np.float64)
        for i in range(n_docs):
            out[i] = diagonal_gaussian_fisher_rao_sq(
                q_dense,
                q_var,
                self._doc_embeddings[i],
                self._doc_vars[i],
            )
        return out

    def _allowed_indices(self, exclude_ids: set[str] | None) -> list[int]:
        if not exclude_ids:
            return list(range(len(self._docs)))
        return [i for i, doc in enumerate(self._docs) if doc.doc_id not in exclude_ids]

    def search_lexical(
        self,
        query: str,
        top_k: int = 5,
        exclude_ids: set[str] | None = None,
    ) -> list[RetrievalHit]:
        """Pure TF-IDF cosine retrieval."""
        if not self._docs or top_k <= 0:
            return []
        q_tfidf, q_dense = self.encode_query(query)
        lex_scores = self._lexical_scores(q_tfidf)
        dense_scores = self._dense_cosine_scores(q_dense)
        fr_sq = self._fisher_rao_sq_all(q_dense)

        candidates = self._allowed_indices(exclude_ids)
        candidates.sort(key=lambda i: (-float(lex_scores[i]), -float(dense_scores[i]), self._docs[i].doc_id))

        hits: list[RetrievalHit] = []
        for idx in candidates[:top_k]:
            hits.append(
                RetrievalHit(
                    doc_id=self._docs[idx].doc_id,
                    score=float(lex_scores[idx]),
                    cosine_score=float(dense_scores[idx]),
                    fisher_rao_dist=float(math.sqrt(max(0.0, float(fr_sq[idx])))),
                    access_count=int(self.access_counts[idx]),
                    channel_scores={
                        "lexical": float(lex_scores[idx]),
                        "dense_cosine": float(dense_scores[idx]),
                        "fisher_rao_sq": float(fr_sq[idx]),
                        "noise": float(self._noise_scores[idx]),
                    },
                )
            )
        return hits

    def search_cosine(
        self,
        query: str,
        top_k: int = 5,
        exclude_ids: set[str] | None = None,
    ) -> list[RetrievalHit]:
        """Hybrid dense + lexical cosine retrieval baseline."""
        if not self._docs or top_k <= 0:
            return []
        q_tfidf, q_dense = self.encode_query(query)
        lex_scores = self._lexical_scores(q_tfidf)
        dense_scores = self._dense_cosine_scores(q_dense)
        hybrid_cos = 0.50 * lex_scores + 0.50 * np.maximum(0.0, dense_scores)
        fr_sq = self._fisher_rao_sq_all(q_dense)

        candidates = self._allowed_indices(exclude_ids)
        candidates.sort(key=lambda i: (-float(hybrid_cos[i]), -float(lex_scores[i]), self._docs[i].doc_id))

        hits: list[RetrievalHit] = []
        for idx in candidates[:top_k]:
            hits.append(
                RetrievalHit(
                    doc_id=self._docs[idx].doc_id,
                    score=float(hybrid_cos[idx]),
                    cosine_score=float(hybrid_cos[idx]),
                    fisher_rao_dist=float(math.sqrt(max(0.0, float(fr_sq[idx])))),
                    access_count=int(self.access_counts[idx]),
                    channel_scores={
                        "lexical": float(lex_scores[idx]),
                        "dense_cosine": float(dense_scores[idx]),
                        "hybrid_cosine": float(hybrid_cos[idx]),
                        "fisher_rao_sq": float(fr_sq[idx]),
                        "noise": float(self._noise_scores[idx]),
                    },
                )
            )
        return hits

    def search_fisher_rao(
        self,
        query: str,
        top_k: int = 5,
        exclude_ids: set[str] | None = None,
        record_access: bool = True,
    ) -> list[RetrievalHit]:
        """Information-geometric Fisher-Rao retrieval with graduated cold-start ramp.

        Uses ``alpha_i = min(1.0, access_i / ramp_n)`` to blend cosine similarity with the
        Fisher-Rao kernel ``exp(-d_fr_sq / temp)``, plus mild inverse-variance downweighting
        when a document's text noise or accessed query variance is elevated.
        """
        if not self._docs or top_k <= 0:
            return []
        q_tfidf, q_dense = self.encode_query(query)
        lex_scores = self._lexical_scores(q_tfidf)
        dense_scores = self._dense_cosine_scores(q_dense)
        s_cos = 0.50 * lex_scores + 0.50 * np.maximum(0.0, dense_scores)
        fr_sq = self._fisher_rao_sq_all(q_dense)

        alpha_ramp = np.minimum(1.0, self.access_counts.astype(np.float64) / float(self._ramp_n))
        fr_kernel = np.exp(-fr_sq / self._temp)
        # Mild inverse-variance downweighting for noisy or contextually incoherent docs
        mean_var = np.mean(self._doc_vars, axis=1)
        excess_var = np.maximum(0.0, mean_var - 0.25)
        inv_var_weight = 1.0 / (1.0 + 0.55 * excess_var)
        s_eff = ((1.0 - alpha_ramp) * s_cos + alpha_ramp * fr_kernel) * inv_var_weight

        candidates = self._allowed_indices(exclude_ids)
        candidates.sort(key=lambda i: (-float(s_eff[i]), -float(s_cos[i]), self._docs[i].doc_id))

        hits: list[RetrievalHit] = []
        selected_indices = candidates[:top_k]
        for idx in selected_indices:
            doc_id = self._docs[idx].doc_id
            hits.append(
                RetrievalHit(
                    doc_id=doc_id,
                    score=float(s_eff[idx]),
                    cosine_score=float(s_cos[idx]),
                    fisher_rao_dist=float(math.sqrt(max(0.0, float(fr_sq[idx])))),
                    access_count=int(self.access_counts[idx]),
                    channel_scores={
                        "lexical": float(lex_scores[idx]),
                        "dense_cosine": float(dense_scores[idx]),
                        "fisher_rao_sq": float(fr_sq[idx]),
                        "fisher_rao_kernel": float(fr_kernel[idx]),
                        "ramp_alpha": float(alpha_ramp[idx]),
                        "inv_var_weight": float(inv_var_weight[idx]),
                        "noise": float(self._noise_scores[idx]),
                    },
                )
            )

        if record_access:
            for idx in selected_indices:
                self.record_access(self._docs[idx].doc_id, q_dense)

        return hits

    def search_committee(
        self,
        query: str,
        top_k: int = 5,
        n_members: int = 5,
        exclude_ids: set[str] | None = None,
    ) -> tuple[list[RetrievalHit], dict[str, float]]:
        """Query-by-Committee retrieval across deterministic feature-subsampled views.

        Returns ``(top_k_hits, disagreement_std_by_doc_id)`` where ``disagreement_std_by_doc_id``
        contains the cross-member standard deviation for every non-excluded candidate document.
        """
        if not self._docs or top_k <= 0:
            return [], {}

        m_count = max(1, int(n_members))
        views = (
            self._committee_views[:m_count]
            if m_count <= len(self._committee_views)
            else self._build_committee_views(m_count)
        )

        q_tfidf, q_dense = self.encode_query(query)
        lex_full = self._lexical_scores(q_tfidf)
        dense_full = self._dense_cosine_scores(q_dense)
        fr_sq = self._fisher_rao_sq_all(q_dense)

        n_docs = len(self._docs)
        member_scores = np.zeros((m_count, n_docs), dtype=np.float64)

        for m, view in enumerate(views):
            lex_mask = np.asarray(view["lex_mask"], dtype=np.float64)
            lex_norms = np.asarray(view["lex_norms"], dtype=np.float64)
            dense_mask = np.asarray(view["dense_mask"], dtype=np.float64)
            dense_norms = np.asarray(view["dense_norms"], dtype=np.float64)
            w_lex = float(view["lex_weight"])

            q_lex_masked = q_tfidf.multiply(lex_mask)
            q_lex_norm = float(math.sqrt(float(q_lex_masked.multiply(q_lex_masked).sum())))
            if q_lex_norm > 1e-12:
                raw_lex = np.asarray(self._tfidf_matrix.dot(q_lex_masked.T).toarray()).ravel()
                s_lex_m = np.clip(raw_lex / (lex_norms * q_lex_norm), 0.0, 1.0)
            else:
                s_lex_m = np.zeros(n_docs, dtype=np.float64)

            q_dense_masked = q_dense * dense_mask
            q_dense_norm = float(np.linalg.norm(q_dense_masked))
            if q_dense_norm > 1e-12:
                raw_dense = self._doc_embeddings @ q_dense_masked
                s_dense_m = np.clip(raw_dense / (dense_norms * q_dense_norm), 0.0, 1.0)
            else:
                s_dense_m = np.zeros(n_docs, dtype=np.float64)

            member_scores[m] = w_lex * s_lex_m + (1.0 - w_lex) * s_dense_m

        mean_scores = np.mean(member_scores, axis=0)
        std_scores = np.std(member_scores, axis=0)

        candidates = self._allowed_indices(exclude_ids)
        disagreement_map = {self._docs[i].doc_id: float(std_scores[i]) for i in candidates}
        candidates.sort(key=lambda i: (-float(mean_scores[i]), -float(lex_full[i]), self._docs[i].doc_id))

        hits: list[RetrievalHit] = []
        for idx in candidates[:top_k]:
            s_cos = 0.50 * float(lex_full[idx]) + 0.50 * max(0.0, float(dense_full[idx]))
            hits.append(
                RetrievalHit(
                    doc_id=self._docs[idx].doc_id,
                    score=float(mean_scores[idx]),
                    cosine_score=s_cos,
                    fisher_rao_dist=float(math.sqrt(max(0.0, float(fr_sq[idx])))),
                    access_count=int(self.access_counts[idx]),
                    channel_scores={
                        "committee_mean": float(mean_scores[idx]),
                        "committee_std": float(std_scores[idx]),
                        "lexical": float(lex_full[idx]),
                        "dense_cosine": float(dense_full[idx]),
                        "noise": float(self._noise_scores[idx]),
                    },
                )
            )
        return hits, disagreement_map

    def record_access(self, doc_id: str, query_vec: np.ndarray | None = None) -> None:
        """Increment document access count and perform Welford online variance update."""
        idx = self._id_to_idx.get(doc_id)
        if idx is None:
            raise KeyError(f"Unknown doc_id: {doc_id}")

        self.access_counts[idx] += 1
        if query_vec is None:
            return

        q = _l2_normalize_vec(np.asarray(query_vec, dtype=np.float64))
        if q.shape != self._doc_embeddings[idx].shape:
            raise ValueError(
                f"query_vec shape {q.shape} does not match embedding shape {self._doc_embeddings[idx].shape}."
            )

        n = int(self._welford_n[idx]) + 1
        self._welford_n[idx] = n
        if n == 1:
            self._welford_mean[idx] = q.copy()
            self._welford_m2[idx] = 0.0
        else:
            delta = q - self._welford_mean[idx]
            self._welford_mean[idx] += delta / float(n)
            delta2 = q - self._welford_mean[idx]
            self._welford_m2[idx] += delta * delta2
            sample_var = self._welford_m2[idx] / float(n - 1)
            # Scale unit-sphere coordinate variance by dimension so incoherent queries meaningfully
            # inflate per-dimension variance relative to the 0.25 baseline.
            dim_scale = float(min(self._doc_embeddings.shape[1], 16))
            self._doc_vars[idx] = self._base_vars[idx] + sample_var * dim_scale

    def get_doc(self, doc_id: str) -> Document:
        """Return a document by its ID."""
        return self._doc_by_id[doc_id]

    def all_docs(self) -> list[Document]:
        """Return a shallow copy of all indexed documents."""
        return list(self._docs)

    def doc_embedding(self, doc_id: str) -> np.ndarray:
        """Return a copy of the L2-normalized dense embedding for ``doc_id``."""
        idx = self._id_to_idx[doc_id]
        return self._doc_embeddings[idx].copy()

    def doc_variance(self, doc_id: str) -> np.ndarray:
        """Return a copy of the current diagonal variance vector for ``doc_id``."""
        idx = self._id_to_idx[doc_id]
        return self._doc_vars[idx].copy()

    def doc_noise(self, doc_id: str) -> float:
        """Return the text-only noise estimate for ``doc_id``."""
        idx = self._id_to_idx[doc_id]
        return float(self._noise_scores[idx])
