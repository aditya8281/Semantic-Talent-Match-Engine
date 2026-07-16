import logging
from app.reranking.cross_encoder import CrossEncoderScorer

logger = logging.getLogger(__name__)


class ResumeRanker:
    """Rerank candidates using cross-encoder pairwise scoring."""

    def __init__(self, scorer: CrossEncoderScorer):
        self.scorer = scorer

    def rerank(self, job_description: str, candidates: list[dict], top_k: int = 10) -> list[dict]:
        """Score all (JD, resume) pairs, sort, return top_k."""
        if not candidates:
            return []

        pairs = [(job_description, c["cleaned_text"]) for c in candidates]
        scores = self.scorer.score_pairs(pairs)

        for c, s in zip(candidates, scores):
            c["score"] = s

        candidates.sort(key=lambda x: x["score"], reverse=True)

        for i, c in enumerate(candidates[:top_k]):
            c["rank"] = i + 1

        return candidates[:top_k]
