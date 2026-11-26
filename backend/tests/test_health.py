from fastapi.testclient import TestClient
from app.main import app


def test_health_returns_standard_envelope():
    response = TestClient(app).get("/api/v1/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["data"]["status"] == "ok"
    assert payload["meta"] == {}


def test_unknown_observation_type_returns_error():
    response = TestClient(app).get("/api/v1/observations/invalid")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "resource_not_found"
