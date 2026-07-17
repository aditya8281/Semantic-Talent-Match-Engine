"""
TextEncoder: wraps SentenceTransformer for text to embedding conversion.

Includes an LRU query cache so repeated JD comparisons (burst searches for
the same role) reuse the embedding instead of re-encoding.
"""

import logging
from collections import OrderedDict

import numpy as np
import torch
from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)

class TextEncoder:
    """Wraps SentenceTransformer for text to embedding conversion."""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model_name = model_name
        self._model: SentenceTransformer | None = None
        # Simple LRU cache for single queries (text_hash → embedding bytes)
        self._query_cache: OrderedDict[int, np.ndarray] = OrderedDict()
        self._query_cache_maxsize = 128  # ponytail: fixed-size LRU, upgrade to TTL or unbounded if burst exceeds 128 distinct JDs

    def load(self) -> None:
        """Load model into memory. Called explicitly during startup."""
        device = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info(f"Loading embedding model: {self.model_name} on {device}")
        self._model = SentenceTransformer(self.model_name, device=device)
        self._model.eval()
        logger.info(f"Embedding model loaded on {device}")

    @property
    def dim(self) -> int:
        return 384

    def encode(self, texts: list[str], batch_size: int = 64) -> np.ndarray:
        """Encode texts to L2-normalized float32 embeddings. Shape (N, 384)."""
        if self._model is None:
            raise RuntimeError("Model not loaded. Call load() first.")
        embeddings = self._model.encode(
            texts,
            batch_size=batch_size,
            show_progress_bar=True,
            normalize_embeddings=True,
            convert_to_numpy=True,
        )
        # Narrow from the overly-broad SentenceTransformer return type
        emb_arr: np.ndarray = embeddings  # type: ignore[assignment]
        return emb_arr.astype(np.float32)

    def encode_query(self, text: str) -> np.ndarray:
        """Encode a single query string. Returns shape (1, 384).

        Caches the last 128 distinct query texts so repeated searches for
        the same JD (e.g. multiple /analyze calls from /review) reuse
        their embedding instead of re-encoding.
        """
        key = hash(text)
        cached = self._query_cache.get(key)
        if cached is not None:
            self._query_cache.move_to_end(key)
            return cached

        emb = self.encode([text])
        if len(self._query_cache) >= self._query_cache_maxsize:
            self._query_cache.popitem(last=False)
        self._query_cache[key] = emb
        return emb
