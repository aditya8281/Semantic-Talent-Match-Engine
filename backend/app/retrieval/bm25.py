"""
BM25 sparse retriever for hybrid search.

Pure-Python implementation — no external dependencies.
Supports BM25+ (BM25 with tunable k1 and b parameters).

Uses an inverted index for O(K) candidate collection per query
instead of O(N) full-corpus scan.

Used alongside the dense FAISS index for reciprocal-rank-fusion (RRF) hybrid search.
"""

import math
import re
import logging
from collections import Counter

logger = logging.getLogger(__name__)


class BM25Index:
    """BM25+ sparse retrieval index built over a corpus of documents.

    Uses an inverted index (term → postings list) so search only visits
    documents that contain at least one query term.  For each candidate doc,
    per-term frequencies are read from the inverted index, avoiding a
    re-count from the raw token list.
    """

    def __init__(self, k1: float = 1.5, b: float = 0.75, delta: float = 0.5):
        """
        Args:
            k1: Term frequency saturation parameter (1.2–2.0 typical).
            b: Length normalization parameter (0.0–1.0, 0.75 typical).
            delta: BM25+ delta for term frequency normalization (prevents zero IDF penalty).
        """
        self.k1 = k1
        self.b = b
        self.delta = delta
        self._corpus_size = 0
        self._avg_doc_len = 0.0
        self._doc_lens: list[int] = []
        self._doc_ids: list[str] = []
        self._tokenized_docs: list[list[str]] = []
        self._idf: dict[str, float] = {}
        # Inverted index: term → [(doc_idx, term_frequency), ...]
        self._inverted: dict[str, list[tuple[int, int]]] = {}
        self._built = False

    @property
    def is_built(self) -> bool:
        """Whether the index has been built with documents."""
        return self._built

    def size(self) -> int:
        """Number of documents in the index."""
        return self._corpus_size

    @staticmethod
    def _tokenize(text: str) -> list[str]:
        """Tokenize text into lowercase terms (letters, digits, +, #, .)."""
        text = text.lower()
        return re.findall(r"[a-z0-9+#.]+", text)

    def build(self, docs: list[tuple[str, str]]) -> None:
        """
        Build BM25 index from (doc_id, text) pairs.

        Args:
            docs: List of (id, text) tuples.
        """
        self._corpus_size = len(docs)
        self._doc_ids = [d[0] for d in docs]
        self._tokenized_docs = [self._tokenize(d[1]) for d in docs]
        self._doc_lens = [len(t) for t in self._tokenized_docs]
        self._idf = {}
        self._inverted = {}

        # Term frequency across corpus (doc freq)
        df: Counter = Counter()

        for doc_idx, tokens in enumerate(self._tokenized_docs):
            tfs = Counter(tokens)
            # Populate inverted index
            for term, tf in tfs.items():
                self._inverted.setdefault(term, []).append((doc_idx, tf))
            # Collect unique term doc-freq
            df.update(tfs.keys())

        self._avg_doc_len = sum(self._doc_lens) / max(len(self._doc_lens), 1)

        # Compute IDF for each term
        for term, doc_freq in df.items():
            # BM25+ IDF: log(1 + (N - df + 0.5) / (df + 0.5))
            numerator = self._corpus_size - doc_freq + 0.5
            denominator = doc_freq + 0.5
            self._idf[term] = math.log(1.0 + numerator / max(denominator, 0.5))

        self._built = True
        logger.info(
            f"BM25 index built: {self._corpus_size} docs, "
            f"{len(self._idf)} unique terms, avg_len={self._avg_doc_len:.1f}, "
            f"inverted terms={len(self._inverted)}"
        )

    def search(self, query: str, top_k: int = 100) -> list[tuple[str, float]]:
        """
        Search BM25 index. Returns [(doc_id, score)] sorted descending.

        Only scores documents that contain at least one query term
        (collected from the inverted index).

        Args:
            query: Search query text.
            top_k: Max results to return.
        """
        if not self._built:
            raise RuntimeError("BM25 index not built. Call build() first.")

        query_terms = self._tokenize(query)
        if not query_terms:
            return []

        # Collect candidate docs + their per-query-term frequencies
        candidates: dict[int, dict[str, int]] = {}
        for qterm in set(query_terms):
            for doc_idx, tf in self._inverted.get(qterm, ()):
                tfs = candidates.get(doc_idx)
                if tfs is None:
                    candidates[doc_idx] = {qterm: tf}
                else:
                    tfs[qterm] = tf

        scores: list[tuple[str, float]] = []
        for doc_idx, term_tfs in candidates.items():
            score = self._score_doc(doc_idx, query_terms, term_tfs)
            if score > 0:
                scores.append((self._doc_ids[doc_idx], score))

        scores.sort(key=lambda x: x[1], reverse=True)
        return scores[:top_k]

    def _score_doc(
        self,
        doc_idx: int,
        query_terms: list[str],
        term_tfs: dict[str, int],
    ) -> float:
        """Score a single document against query terms using BM25+.

        Term frequencies are passed in from the inverted index,
        avoiding a re-count from the raw token list.
        """
        doc_len = self._doc_lens[doc_idx]
        if doc_len == 0:
            return 0.0

        score = 0.0
        for term in set(query_terms):
            tf = term_tfs.get(term, 0)
            if tf == 0:
                continue
            idf = self._idf.get(term, 0.0)
            if idf == 0.0:
                continue

            # BM25+ scoring formula
            numerator = tf * (self.k1 + 1.0)
            denominator = self.k1 * (1.0 - self.b + self.b * doc_len / self._avg_doc_len) + tf
            score += idf * (numerator / denominator + self.delta)

        return score


def reciprocal_rank_fusion(
    dense_results: list[tuple[str, float]],
    sparse_results: list[tuple[str, float]],
    top_k: int = 100,
    k: int = 60,
) -> list[tuple[str, float]]:
    """
    Reciprocal Rank Fusion (RRF) for hybrid search.

    Combines dense and sparse result lists by reciprocal rank.

    Args:
        dense_results: [(id, score)] from dense retriever, sorted desc.
        sparse_results: [(id, score)] from sparse retriever, sorted desc.
        top_k: Max fused results.
        k: RRF constant (typical range 30–100, default 60).

    Returns:
        [(id, rrf_score)] sorted by RRF score descending.
    """
    rrf_scores: dict[str, float] = {}

    for rank, (doc_id, _) in enumerate(dense_results):
        rrf = 1.0 / (k + rank + 1)
        rrf_scores[doc_id] = rrf_scores.get(doc_id, 0.0) + rrf

    for rank, (doc_id, _) in enumerate(sparse_results):
        rrf = 1.0 / (k + rank + 1)
        rrf_scores[doc_id] = rrf_scores.get(doc_id, 0.0) + rrf

    sorted_results = sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True)
    return sorted_results[:top_k]
