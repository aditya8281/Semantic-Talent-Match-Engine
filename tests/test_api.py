import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture
def client():
    return TestClient(app)


def test_health_endpoint(client: TestClient):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "models_loaded" in data
    assert "index_size" in data


def test_search_endpoint_validation(client: TestClient):
    response = client.post("/search", json={"job_description": ""})
    assert response.status_code == 422  # Validation error


def test_search_endpoint_missing_field(client: TestClient):
    response = client.post("/search", json={})
    assert response.status_code == 422


def test_rank_endpoint_validation(client: TestClient):
    response = client.post("/rank", json={"job_description": "test", "resume_ids": []})
    assert response.status_code == 422


def test_explain_endpoint_missing_resume(client: TestClient):
    response = client.post("/explain", json={
        "job_description": "We are looking for a data scientist",
        "resume_id": "nonexistent",
        "score": 0.5,
    })
    assert response.status_code == 404
