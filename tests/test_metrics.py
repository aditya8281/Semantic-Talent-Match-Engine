import pytest

from app.evaluation.metrics import (
    dcg,
    evaluate_query,
    mean_reciprocal_rank,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
)


# ── precision_at_k ──────────────────────────────────────────────────────

def test_precision_at_k_perfect():
    relevant = {"a", "b", "c"}
    retrieved = ["a", "b", "c", "d", "e"]
    assert precision_at_k(relevant, retrieved, 3) == pytest.approx(1.0)


def test_precision_at_k_half():
    relevant = {"a", "b"}
    retrieved = ["a", "x", "b", "y", "z"]
    assert precision_at_k(relevant, retrieved, 4) == pytest.approx(0.5)


def test_precision_at_k_zero():
    relevant = {"a", "b"}
    retrieved = ["x", "y", "z"]
    assert precision_at_k(relevant, retrieved, 3) == pytest.approx(0.0)


def test_precision_at_k_empty_retrieved():
    assert precision_at_k({"a"}, [], 5) == pytest.approx(0.0)


# ── recall_at_k ─────────────────────────────────────────────────────────

def test_recall_at_k_all():
    relevant = {"a", "b"}
    retrieved = ["a", "b", "c"]
    assert recall_at_k(relevant, retrieved, 2, 2) == pytest.approx(1.0)


def test_recall_at_k_partial():
    relevant = {"a", "b", "c", "d"}
    retrieved = ["a", "b", "x", "y"]
    assert recall_at_k(relevant, retrieved, 2, 4) == pytest.approx(0.5)


def test_recall_at_k_zero_total():
    assert recall_at_k(set(), ["a"], 3, 0) == pytest.approx(0.0)


# ── mrr ─────────────────────────────────────────────────────────────────

def test_mrr_first():
    relevant = {"b"}
    retrieved = ["a", "b", "c"]
    assert mean_reciprocal_rank(relevant, retrieved) == pytest.approx(0.5)


def test_mrr_no_match():
    assert mean_reciprocal_rank({"x"}, ["a", "b"]) == pytest.approx(0.0)


def test_mrr_first_rank():
    assert mean_reciprocal_rank({"a"}, ["a", "b"]) == pytest.approx(1.0)


# ── dcg ─────────────────────────────────────────────────────────────────

def test_dcg_single():
    assert dcg([1.0], 5) == pytest.approx(1.0)


def test_dcg_multiple():
    # dcg = 1.0 + 1.0/log2(2) + 0.0/log2(3) + 1.0/log2(4)
    result = dcg([1.0, 1.0, 0.0, 1.0], 4)
    expected = 1.0 + 1.0 + 0.0 + 1.0 / 2.0  # log2(4) = 2
    assert result == pytest.approx(expected)


def test_dcg_empty():
    assert dcg([], 3) == pytest.approx(0.0)


def test_dcg_respects_k():
    result = dcg([1.0, 0.0, 1.0], 1)
    assert result == pytest.approx(1.0)


# ── ndcg_at_k ───────────────────────────────────────────────────────────

def test_ndcg_perfect():
    assert ndcg_at_k({"a", "b"}, ["a", "b"], 2) == pytest.approx(1.0)


def test_ndcg_partial():
    # relevance = [1, 0], ideal sorted = [1, 0] (only 1 relevant total)
    # dcg = 1.0, idcg = 1.0, ndcg = 1.0
    result = ndcg_at_k({"a"}, ["a", "b"], 2)
    assert result == pytest.approx(1.0)


def test_ndcg_no_relevant():
    assert ndcg_at_k(set(), ["a", "b"], 2) == pytest.approx(0.0)


# ── evaluate_query ──────────────────────────────────────────────────────

def test_evaluate_query_returns_all_keys():
    result = evaluate_query({"a", "b"}, ["a", "b", "c"], 2)
    assert "precision_at_5" in result
    assert "recall_at_5" in result
    assert "mrr" in result
    assert "ndcg_at_5" in result


def test_evaluate_query_custom_ks():
    result = evaluate_query({"a"}, ["a", "b", "c"], 3, metrics_at=[1, 3])
    assert "precision_at_1" in result
    assert "precision_at_3" in result
    assert "ndcg_at_1" in result
    assert "ndcg_at_3" in result
    assert "mrr" in result


def test_evaluate_query_all_empty():
    result = evaluate_query(set(), [], 0)
    assert result["precision_at_5"] == pytest.approx(0.0)
    assert result["recall_at_5"] == pytest.approx(0.0)
    assert result["mrr"] == pytest.approx(0.0)
    assert result["ndcg_at_5"] == pytest.approx(0.0)
