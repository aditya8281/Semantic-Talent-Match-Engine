import pytest
from unittest.mock import MagicMock

SAMPLE_CANDIDATES = [
    {"resume_id": "res_001", "cleaned_text": "python ml engineer", "score": 0.85},
    {"resume_id": "res_002", "cleaned_text": "web developer react", "score": 0.72},
    {"resume_id": "res_003", "cleaned_text": "data analyst sql", "score": 0.65},
]


def test_ranker_scores_and_orders():
    from app.reranking.cross_encoder import CrossEncoderScorer
    from app.reranking.ranker import ResumeRanker

    scorer = MagicMock(spec=CrossEncoderScorer)
    # Return scores that reverse the original order
    scorer.score_pairs.return_value = [0.7, 0.9, 0.5]

    ranker = ResumeRanker(scorer)
    results = ranker.rerank("test jd", SAMPLE_CANDIDATES, top_k=3)

    assert len(results) == 3
    assert results[0]["resume_id"] == "res_002"  # highest new score
    assert results[1]["resume_id"] == "res_001"
    assert results[2]["resume_id"] == "res_003"
    assert results[0]["rank"] == 1


def test_ranker_respects_top_k():
    from app.reranking.ranker import ResumeRanker

    scorer = MagicMock()
    scorer.score_pairs.return_value = [0.9, 0.8, 0.7]

    ranker = ResumeRanker(scorer)
    results = ranker.rerank("test", SAMPLE_CANDIDATES, top_k=2)

    assert len(results) == 2


def test_ranker_empty_candidates():
    from app.reranking.ranker import ResumeRanker

    scorer = MagicMock()
    ranker = ResumeRanker(scorer)
    results = ranker.rerank("test", [], top_k=10)

    assert results == []
