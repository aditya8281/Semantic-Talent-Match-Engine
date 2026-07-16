from types import SimpleNamespace

import numpy as np
import pytest


def test_encoder_encode_output_shape():
    """Test without loading real model — verify interface contract."""
    from app.embedding.encoder import TextEncoder
    encoder = TextEncoder("test-model")

    # Mock the encode to return fake embeddings
    def mock_encode(texts, batch_size=64, show_progress_bar=True, normalize_embeddings=True, convert_to_numpy=True):
        return np.random.RandomState(42).randn(len(texts), 384).astype(np.float32)
    encoder._model = SimpleNamespace(encode=mock_encode)

    result = encoder.encode(["hello world", "test query"])
    assert isinstance(result, np.ndarray)
    assert result.shape == (2, 384)
    assert result.dtype == np.float32


def test_encoder_encode_query_returns_2d():
    from app.embedding.encoder import TextEncoder
    encoder = TextEncoder("test-model")

    def mock_encode(texts, batch_size=64, show_progress_bar=True, normalize_embeddings=True, convert_to_numpy=True):
        return np.random.RandomState(42).randn(len(texts), 384).astype(np.float32)
    encoder._model = SimpleNamespace(encode=mock_encode)

    result = encoder.encode_query("single query")
    assert result.shape == (1, 384)


def test_encoder_requires_load():
    from app.embedding.encoder import TextEncoder
    encoder = TextEncoder()
    with pytest.raises(RuntimeError, match="Model not loaded"):
        encoder.encode(["test"])
