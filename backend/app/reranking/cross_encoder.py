import logging
import numpy as np
import torch
from sentence_transformers import CrossEncoder

from app.config import settings

logger = logging.getLogger(__name__)


class CrossEncoderScorer:
    """Cross-encoder for pairwise relevance scoring."""

    def __init__(self, model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"):
        self.model_name = model_name
        self._model: CrossEncoder | None = None

    def load(self) -> None:
        device = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info(f"Loading cross-encoder: {self.model_name} on {device}")
        self._model = CrossEncoder(self.model_name, device=device)
        logger.info(f"Cross-encoder loaded on {device}")

    def score_pairs(self, pairs: list[tuple[str, str]]) -> list[float]:
        """Score (query, doc) pairs. Returns sigmoid-scaled scores in [0, 1]."""
        if self._model is None:
            raise RuntimeError("Model not loaded. Call load() first.")
        logits = self._model.predict(
            pairs, batch_size=settings.ce_batch_size, show_progress_bar=False
        )
        # Clip to prevent exp overflow for extreme logits (rare in practice)
        scores = 1.0 / (1.0 + np.exp(-np.clip(logits, -50, 50)))  # ponytail: assumes logits rarely exceed ±50; re-evaluate ceiling if model changes
        return scores.tolist()
