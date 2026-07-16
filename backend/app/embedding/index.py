import pickle  # noqa: S403 — safe: locally produced, contains only list[str] of resume IDs
import logging
from pathlib import Path

import numpy as np
import faiss

logger = logging.getLogger(__name__)


class FAISSIndex:
    """Disk-persisted FAISS index for resume embeddings."""

    def __init__(self):
        self._index: faiss.Index | None = None
        self._id_map: list[str] = []

    def build(self, embeddings: np.ndarray, ids: list[str]) -> int:
        """Build index from embeddings. Normalizes if not already normalized."""
        assert len(embeddings) == len(ids), "embeddings and ids must match"
        dim = embeddings.shape[1]
        self._index = faiss.IndexFlatIP(dim)
        # Ensure L2-normalized
        norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        normalized = embeddings / norms
        self._index.add(normalized)
        self._id_map = ids.copy()
        logger.info(f"Built FAISS index with {self._index.ntotal} vectors, dim={dim}")
        return self._index.ntotal

    def save(self, index_path: str, ids_path: str) -> None:
        """Save index binary and ID map to disk."""
        Path(index_path).parent.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self._index, index_path)
        with open(ids_path, "wb") as f:
            pickle.dump(self._id_map, f)
        logger.info(f"Saved FAISS index to {index_path}")

    def load(self, index_path: str, ids_path: str) -> bool:
        """Load index from disk. Returns True if loaded, False if files missing."""
        if not Path(index_path).exists() or not Path(ids_path).exists():
            logger.info("FAISS index files not found, need to build")
            return False
        self._index = faiss.read_index(index_path)
        with open(ids_path, "rb") as f:
            self._id_map = pickle.load(f)
        logger.info(f"Loaded FAISS index with {self._index.ntotal} vectors")
        return True

    def search(self, query_vec: np.ndarray, top_k: int) -> list[tuple[str, float]]:
        """Search index. Returns [(id, score)] sorted by score descending."""
        if self._index is None:
            raise RuntimeError("Index not loaded. Call load() or build() first.")
        # Ensure 2D
        if query_vec.ndim == 1:
            query_vec = query_vec.reshape(1, -1)
        scores, indices = self._index.search(query_vec, top_k)
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx == -1:
                continue
            results.append((self._id_map[idx], float(score)))
        return results

    def size(self) -> int:
        if self._index is None:
            return 0
        return self._index.ntotal
