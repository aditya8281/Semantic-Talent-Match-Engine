import numpy as np
from unittest.mock import MagicMock, patch

SAMPLE_CANDIDATES = [
    {
        "resume_id": "res_001",
        "cleaned_text": (
            "Experienced machine learning engineer. Experience with Python, "
            "TensorFlow, and Docker. MS in Computer Science from MIT. "
            "Built ML pipelines for production."
        ),
        "score": 0.85,
    },
    {
        "resume_id": "res_002",
        "cleaned_text": (
            "Full-stack web developer. Experience with JavaScript, React, "
            "and Node.js. BS in CS. Built several web applications."
        ),
        "score": 0.72,
    },
    {
        "resume_id": "res_003",
        "cleaned_text": (
            "Data analyst with SQL and Excel. Worked on business reports "
            "and dashboards. B.Com degree."
        ),
        "score": 0.65,
    },
]


def _make_encoder():
    """Return a mock encoder that returns deterministic embeddings."""
    encoder = MagicMock()
    rng = np.random.RandomState(42)
    dim = 384
    # Pre-compute a lookup so same text always gets same vector
    _cache: dict[str, np.ndarray] = {}

    def encode_query(text: str):
        if text not in _cache:
            v = rng.randn(dim).astype(np.float32)
            v /= np.linalg.norm(v) + 1e-8
            _cache[text] = v
        return _cache[text].reshape(1, -1)

    encoder.encode_query = encode_query
    return encoder


def test_ranker_scores_and_orders():
    from app.reranking.ranker import ResumeRanker

    scorer = MagicMock()
    # CE scores influenced by text similarity: res_001 (ML) > res_003 > res_002
    scorer.score_pairs.return_value = [0.85, 0.55, 0.65]
    encoder = _make_encoder()

    ranker = ResumeRanker(scorer, encoder)
    results = ranker.rerank(
        "Senior machine learning engineer with Python and TensorFlow",
        SAMPLE_CANDIDATES,
        top_k=3,
    )

    assert len(results) == 3
    # res_001 should rank highest (ML text matches ML JD)
    assert results[0]["resume_id"] == "res_001"
    assert results[0]["rank"] == 1


def test_ranker_respects_top_k():
    from app.reranking.ranker import ResumeRanker

    scorer = MagicMock()
    scorer.score_pairs.return_value = [0.9, 0.8, 0.7]
    encoder = _make_encoder()

    ranker = ResumeRanker(scorer, encoder)
    results = ranker.rerank("test jd", SAMPLE_CANDIDATES, top_k=2)

    assert len(results) == 2


def test_ranker_empty_candidates():
    from app.reranking.ranker import ResumeRanker

    scorer = MagicMock()
    encoder = _make_encoder()

    ranker = ResumeRanker(scorer, encoder)
    results = ranker.rerank("test", [], top_k=10)

    assert results == []


def test_ranker_does_not_crash_without_encoder():
    """Ranker should handle missing encoder gracefully (word overlap fallback)."""
    from app.reranking.ranker import ResumeRanker

    scorer = MagicMock()
    ranker = ResumeRanker(scorer, encoder=None)
    results = ranker.rerank("test", SAMPLE_CANDIDATES, top_k=3)

    # Should still return results even with fallback scoring
    assert len(results) == 3
    assert results[0]["score"] >= 0.0
