import pytest
import numpy as np
from unittest.mock import Mock, MagicMock


@pytest.fixture
def mock_encoder():
    encoder = MagicMock()
    encoder.encode_query.return_value = np.random.RandomState(42).randn(1, 384).astype(np.float32)
    return encoder


@pytest.fixture
def mock_index():
    index = MagicMock()
    index.search.return_value = [("res_001", 0.85), ("res_002", 0.72)]
    index.size.return_value = 2
    return index


def test_retriever_returns_enriched_results(mock_encoder, mock_index, monkeypatch):
    from app.retrieval.retriever import ResumeRetriever

    # Mock the database
    mock_db = MagicMock()
    mock_db.execute.return_value.fetchall.return_value = [
        MagicMock(**{"__getitem__.side_effect": lambda k, row=i: {
            "id": f"res_00{row+1}",
            "category": "DATA SCIENCE" if row == 0 else "WEB DEVELOPER",
            "skills": "python, ml",
            "education": "MS",
            "experience": "5 years",
            "certifications": "",
            "cleaned_text": "python machine learning",
        }[k]}) for i in range(2)
    ]

    monkeypatch.setattr("app.retrieval.retriever.get_db", lambda: mock_db)

    retriever = ResumeRetriever(mock_encoder, mock_index)
    results = retriever.retrieve("Looking for a data scientist")

    assert len(results) == 2
    assert results[0]["resume_id"] == "res_001"
    assert results[0]["score"] == 0.85
    assert results[0]["category"] == "DATA SCIENCE"
    assert "skills" in results[0]


def test_retriever_returns_empty_on_empty_index(mock_encoder, monkeypatch):
    from app.retrieval.retriever import ResumeRetriever
    empty_index = MagicMock()
    empty_index.search.return_value = []

    mock_db = MagicMock()
    mock_db.execute.return_value.fetchall.return_value = []
    monkeypatch.setattr("app.retrieval.retriever.get_db", lambda: mock_db)

    retriever = ResumeRetriever(mock_encoder, empty_index)
    results = retriever.retrieve("test query")
    assert results == []
