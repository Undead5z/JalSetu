import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.mark.parametrize("origin", ["http://localhost:5173", "http://127.0.0.1:5173"])
def test_allowed_development_origins_receive_matching_cors_header(origin: str):
    response = TestClient(app).get("/api/v1/regions", headers={"Origin": origin})
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origin


@pytest.mark.parametrize("origin", ["http://localhost:5173", "http://127.0.0.1:5173"])
def test_allowed_development_origins_receive_preflight_response(origin: str):
    response = TestClient(app).options("/api/v1/regions", headers={"Origin": origin, "Access-Control-Request-Method": "GET", "Access-Control-Request-Headers": "accept"})
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origin
    assert "GET" in response.headers["access-control-allow-methods"]


def test_untrusted_origin_is_not_granted_cors_access():
    response = TestClient(app).get("/api/v1/regions", headers={"Origin": "http://malicious.example"})
    assert response.status_code == 200
    assert "access-control-allow-origin" not in response.headers
