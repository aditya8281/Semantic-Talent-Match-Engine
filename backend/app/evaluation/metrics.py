import math
import logging
from typing import Optional

logger = logging.getLogger(__name__)


def precision_at_k(relevant: set, retrieved: list[str], k: int) -> float:
    """Precision@K = |relevant ∩ top_k| / k"""
    top_k = retrieved[:k]
    if not top_k:
        return 0.0
    return len([r for r in top_k if r in relevant]) / k


def recall_at_k(relevant: set, retrieved: list[str], k: int, total_relevant: int) -> float:
    """Recall@K = |relevant ∩ top_k| / total_relevant"""
    if total_relevant == 0:
        return 0.0
    top_k = retrieved[:k]
    return len([r for r in top_k if r in relevant]) / total_relevant


def mean_reciprocal_rank(relevant: set, retrieved: list[str]) -> float:
    """MRR = 1 / rank_of_first_relevant_item"""
    for i, r in enumerate(retrieved):
        if r in relevant:
            return 1.0 / (i + 1)
    return 0.0


def dcg(relevance_scores: list[float], k: int) -> float:
    """Discounted Cumulative Gain at K"""
    scores = relevance_scores[:k]
    if not scores:
        return 0.0
    result = scores[0]
    for i in range(1, len(scores)):
        result += scores[i] / math.log2(i + 1)
    return result


def ndcg_at_k(relevant: set, retrieved: list[str], k: int) -> float:
    """NDCG@K — uses binary relevance (1 if in relevant set, 0 otherwise)"""
    relevance = [1.0 if r in relevant else 0.0 for r in retrieved[:k]]
    ideal = sorted(relevance, reverse=True)
    dcg_val = dcg(relevance, k)
    idcg_val = dcg(ideal, k)
    if idcg_val == 0:
        return 0.0
    return dcg_val / idcg_val


def evaluate_query(
    relevant_ids: set[str],
    retrieved: list[str],
    total_relevant: int,
    metrics_at: list[int] = None,
) -> dict:
    """Run all metrics for one query. Returns dict of metric→value."""
    if metrics_at is None:
        metrics_at = [5, 10]
    results = {}
    for k in metrics_at:
        results[f"precision_at_{k}"] = precision_at_k(relevant_ids, retrieved, k)
        results[f"recall_at_{k}"] = recall_at_k(relevant_ids, retrieved, k, total_relevant)
    results["mrr"] = mean_reciprocal_rank(relevant_ids, retrieved)
    for k in metrics_at:
        results[f"ndcg_at_{k}"] = ndcg_at_k(relevant_ids, retrieved, k)
    return results
