"""Tests for BM25 sparse retriever and RRF fusion."""

import pytest
from app.retrieval.bm25 import BM25Index, reciprocal_rank_fusion


SAMPLE_DOCS = [
    ("doc_001", "python machine learning data science neural networks"),
    ("doc_002", "react javascript frontend web development css"),
    ("doc_003", "aws cloud infrastructure devops docker kubernetes"),
    ("doc_004", "sql database postgresql data warehouse etl"),
    ("doc_005", "python django backend api rest postgresql"),
]


@pytest.fixture
def bm25():
    idx = BM25Index(k1=1.5, b=0.75)
    idx.build(SAMPLE_DOCS)
    return idx


class TestBM25Build:
    def test_build_sets_corpus_size(self, bm25):
        assert bm25.size() == 5
        assert bm25.is_built is True

    def test_build_empty(self):
        idx = BM25Index()
        idx.build([])
        assert idx.size() == 0
        assert idx.is_built is True

    def test_build_idf_non_empty(self, bm25):
        # After building, IDF should have entries for terms in corpus
        assert len(bm25._idf) > 10  # many unique terms across 5 docs


class TestBM25Search:
    def test_search_returns_relevant_docs(self, bm25):
        results = bm25.search("python")
        assert len(results) > 0
        # doc_005 and doc_001 both contain "python"
        top_id = results[0][0]
        assert top_id in ("doc_001", "doc_005")

    def test_search_returns_scores_descending(self, bm25):
        results = bm25.search("python django backend")
        assert len(results) >= 1
        scores = [s for _, s in results]
        assert all(scores[i] >= scores[i + 1] for i in range(len(scores) - 1))

    def test_search_empty_query(self, bm25):
        results = bm25.search("")
        assert results == []

    def test_search_no_match(self, bm25):
        results = bm25.search("xyznonexistentword")
        assert results == []

    def test_search_top_k_respected(self, bm25):
        results = bm25.search("python", top_k=2)
        assert len(results) <= 2

    def test_search_not_built_raises(self):
        idx = BM25Index()
        with pytest.raises(RuntimeError, match="not built"):
            idx.search("python")


class TestBM25Scoring:
    def test_term_frequency_matters(self):
        """Doc with more query term occurrences should score higher."""
        idx = BM25Index()
        idx.build([
            ("doc_a", "python python python java"),
            ("doc_b", "python java java java"),
        ])
        results = idx.search("python")
        assert results[0][0] == "doc_a"

    def test_bm25_plus_delta(self):
        """BM25+ delta should prevent zero-IDF terms from contributing zero."""
        idx = BM25Index(delta=0.5)
        idx.build([
            ("doc_a", "unique_word_a"),
            ("doc_b", "unique_word_b"),
        ])
        # Both docs have 1 unique term each, same IDF
        results = idx.search("unique_word_a")
        assert results[0][0] == "doc_a"
        assert results[0][1] > 0


class TestRRFusion:
    def test_basic_fusion(self):
        dense = [("doc_a", 0.9), ("doc_b", 0.8), ("doc_c", 0.3)]
        sparse = [("doc_b", 12.5), ("doc_c", 8.2), ("doc_d", 5.0)]
        fused = reciprocal_rank_fusion(dense, sparse, top_k=10, k=60)
        # doc_b appears high in both → should rank first
        assert fused[0][0] == "doc_b"
        assert len(fused) == 4  # doc_a, doc_b, doc_c, doc_d

    def test_fusion_respects_top_k(self):
        dense = [("doc_a", 0.9), ("doc_b", 0.8)]
        sparse = [("doc_c", 5.0)]
        fused = reciprocal_rank_fusion(dense, sparse, top_k=2, k=60)
        assert len(fused) == 2

    def test_fusion_empty_inputs(self):
        assert reciprocal_rank_fusion([], []) == []
        assert reciprocal_rank_fusion([("a", 0.5)], []) == [("a", pytest.approx(1.0 / 61, rel=0.1))]

    def test_fusion_order_agreement(self):
        """When both sources agree on order, fusion preserves it."""
        dense = [("a", 0.9), ("b", 0.8)]
        sparse = [("a", 10.0), ("b", 5.0)]
        fused = reciprocal_rank_fusion(dense, sparse, k=60)
        assert fused[0][0] == "a"
        assert fused[1][0] == "b"
