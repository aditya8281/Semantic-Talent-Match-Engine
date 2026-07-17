"""
FAISS index with configurable index type.

Supports:
  - FlatIP:  brute-force inner-product search (exact, baseline).
  - IVFFlat: inverted-file with k-means centroids (≈10× faster, slight recall loss).
  - HNSW:    hierarchical navigable small-world graph (fast, high recall, more RAM).
"""

import json
import logging
from pathlib import Path

import numpy as np
import faiss

from app.config import settings

logger = logging.getLogger(__name__)


class FAISSIndex:
    """Disk-persisted FAISS index for resume embeddings."""

    def __init__(self):
        self._index: faiss.Index | None = None
        self._id_map: list[str] = []
        self._index_type: str = settings.faiss_index_type

    def build(self, embeddings: np.ndarray, ids: list[str]) -> int:
        """Build index from embeddings. Normalizes if not already normalized.

        Selects the index architecture from settings.faiss_index_type.
        """
        assert len(embeddings) == len(ids), "embeddings and ids must match"
        dim = embeddings.shape[1]

        # L2-normalize for inner-product search
        norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        normalized = embeddings / norms

        idx_type = settings.faiss_index_type

        if idx_type == "IVFFlat":
            nlist = min(settings.faiss_ivf_nlist, len(ids))
            self._index = self._build_ivf(normalized, dim, nlist)
        elif idx_type == "HNSW":
            self._index = self._build_hnsw(normalized, dim, settings.faiss_hnsw_m)
        else:
            # FlatIP default
            self._index = faiss.IndexFlatIP(dim)
            self._index.add(normalized)

        self._id_map = ids.copy()
        logger.info(
            f"Built FAISS {idx_type} index with {self._index.ntotal} vectors, dim={dim}"
        )
        return self._index.ntotal

    def _build_ivf(
        self, normalized: np.ndarray, dim: int, nlist: int
    ) -> faiss.Index:
        """Build IVF-Flat index with k-means centroids."""
        quantizer = faiss.IndexFlatIP(dim)
        index = faiss.IndexIVFFlat(
            quantizer, dim, nlist, faiss.METRIC_INNER_PRODUCT
        )
        index.train(normalized)
        index.add(normalized)
        index.nprobe = settings.faiss_ivf_nprobe
        logger.info(f"IVF index: nlist={nlist}, nprobe={index.nprobe}")
        return index

    def _build_hnsw(self, normalized: np.ndarray, dim: int, m: int) -> faiss.Index:
        """Build HNSW graph index."""
        index = faiss.IndexHNSWFlat(dim, m)
        index.hnsw.efConstruction = 40  # higher = better recall, slower build
        index.add(normalized)
        logger.info(f"HNSW index: M={m}, efConstruction={index.hnsw.efConstruction}")
        return index

    def save(self, index_path: str, ids_path: str) -> None:
        """Save index binary and ID map to disk."""
        Path(index_path).parent.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self._index, index_path)
        with open(ids_path, "w") as f:
            json.dump(self._id_map, f)
        logger.info(f"Saved FAISS index to {index_path}")

    def load(self, index_path: str, ids_path: str) -> bool:
        """Load index from disk. Returns True if loaded, False if files missing."""
        if not Path(index_path).exists() or not Path(ids_path).exists():
            logger.info("FAISS index files not found, need to build")
            return False
        flags = faiss.IO_FLAG_MMAP if settings.faiss_use_mmap else 0
        if flags:
            self._index = faiss.read_index(index_path, flags)
        else:
            self._index = faiss.read_index(index_path)
        with open(ids_path, "r") as f:
            self._id_map = json.load(f)
        logger.info(
            f"Loaded FAISS index ({settings.faiss_index_type}) "
            f"with {self._index.ntotal} vectors"
        )
        return True

    def search(self, query_vec: np.ndarray, top_k: int) -> list[tuple[str, float]]:
        """Search index. Returns [(id, score)] sorted by score descending."""
        if self._index is None:
            raise RuntimeError("Index not loaded. Call load() or build() first.")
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
