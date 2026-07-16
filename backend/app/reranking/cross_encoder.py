import logging
import numpy as np
from sentence_transformers import CrossEncoder

logger = logging.getLogger(__name__)


class CrossEncoderScorer:
    """Cross-encoder for pairwise relevance scoring."""

    def __init__(self, model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"):
        self.model_name = model_name
        self._model: CrossEncoder | None = None

    def load(self) -> None:
        logger.info(f"Loading cross-encoder: {self.model_name}")
        self._model = CrossEncoder(self.model_name)
        logger.info("Cross-encoder loaded")

    def score_pairs(self, pairs: list[tuple[str, str]]) -> list[float]:
        """Score (query, doc) pairs. Returns sigmoid-scaled scores in [0, 1]."""
        if self._model is None:
            raise RuntimeError("Model not loaded. Call load() first.")
        logits = self._model.predict(pairs, batch_size=32, show_progress_bar=False)
        # Clip to prevent exp overflow for extreme logits (rare in practice)
        scores = 1.0 / (1.0 + np.exp(-np.clip(logits, -500, 500)))
        return scores.tolist()
