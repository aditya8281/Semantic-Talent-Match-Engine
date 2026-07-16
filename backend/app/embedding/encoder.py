import logging
import numpy as np
from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)


class TextEncoder:
    """Wraps SentenceTransformer for text → embedding conversion."""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model_name = model_name
        self._model: SentenceTransformer | None = None

    def load(self) -> None:
        """Load model into memory. Called explicitly during startup."""
        logger.info(f"Loading embedding model: {self.model_name}")
        self._model = SentenceTransformer(self.model_name)
        self._model.eval()
        logger.info("Embedding model loaded")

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
        return embeddings.astype(np.float32)

    def encode_query(self, text: str) -> np.ndarray:
        """Encode a single query string. Returns shape (1, 384)."""
        return self.encode([text])
