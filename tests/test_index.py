import tempfile
from pathlib import Path

import numpy as np
import pytest


def _make_embeddings(n: int = 3, dim: int = 384) -> np.ndarray:
    """Create L2-normalized random embeddings."""
    rng = np.random.RandomState(42)
    embs = rng.randn(n, dim).astype(np.float32)
    norms = np.linalg.norm(embs, axis=1, keepdims=True)
    return embs / norms


def test_index_build_returns_size():
    from app.embedding.index import FAISSIndex
    index = FAISSIndex()
    embs = _make_embeddings(3)
    ids = ["a", "b", "c"]
    size = index.build(embs, ids)
    assert size == 3
    assert index.size() == 3


def test_index_search_returns_results():
    from app.embedding.index import FAISSIndex
    index = FAISSIndex()
    embs = _make_embeddings(5)
    ids = [f"res_{i}" for i in range(5)]
    index.build(embs, ids)

    query = embs[0:1]  # query with first embedding (should match itself)
    results = index.search(query, top_k=3)

    assert len(results) == 3
    assert results[0][0] == "res_0"  # closest match is itself
    assert 0.0 < results[0][1] <= 1.0


def test_index_search_with_1d_query():
    from app.embedding.index import FAISSIndex
    index = FAISSIndex()
    embs = _make_embeddings(3)
    ids = ["a", "b", "c"]
    index.build(embs, ids)

    query = embs[0]  # 1D array
    results = index.search(query, top_k=2)
    assert len(results) == 2


def test_index_search_requires_build():
    from app.embedding.index import FAISSIndex
    index = FAISSIndex()
    with pytest.raises(RuntimeError, match="Index not loaded"):
        index.search(np.random.randn(1, 384).astype(np.float32), 5)


def test_index_size_zero_when_empty():
    from app.embedding.index import FAISSIndex
    index = FAISSIndex()
    assert index.size() == 0


def test_index_save_load_roundtrip():
    from app.embedding.index import FAISSIndex
    index = FAISSIndex()
    embs = _make_embeddings(4)
    ids = ["x", "y", "z", "w"]
    index.build(embs, ids)

    with tempfile.TemporaryDirectory() as tmp:
        idx_path = str(Path(tmp) / "test.index")
        ids_path = str(Path(tmp) / "test_ids.pkl")
        index.save(idx_path, ids_path)

        # New index loads from disk
        loaded = FAISSIndex()
        assert loaded.load(idx_path, ids_path) is True
        assert loaded.size() == 4

        query = embs[0:1]
        results = loaded.search(query, top_k=2)
        assert results[0][0] == "x"


def test_index_load_returns_false_when_missing():
    from app.embedding.index import FAISSIndex
    index = FAISSIndex()
    result = index.load("/nonexistent/index", "/nonexistent/ids")
    assert result is False
    assert index.size() == 0


def test_index_handles_zero_norm_embeddings():
    from app.embedding.index import FAISSIndex
    index = FAISSIndex()
    # One zero vector, one normal
    embs = np.zeros((2, 384), dtype=np.float32)
    embs[1] = np.random.RandomState(1).randn(384).astype(np.float32)
    embs[1] /= np.linalg.norm(embs[1])
    ids = ["zero", "normal"]
    size = index.build(embs, ids)
    assert size == 2
    # Searching with the normal vector should return both
    query = embs[1:2]
    results = index.search(query, top_k=2)
    assert len(results) == 2


def test_index_handles_top_k_larger_than_index():
    from app.embedding.index import FAISSIndex
    index = FAISSIndex()
    embs = _make_embeddings(3)
    ids = ["a", "b", "c"]
    index.build(embs, ids)

    query = embs[0:1]
    results = index.search(query, top_k=100)  # larger than index
    assert len(results) == 3  # only 3 exist
