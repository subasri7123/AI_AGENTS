import pytest
from fastapi.testclient import TestClient
from api.main import app

@pytest.fixture
def client():
    return TestClient(app)

def test_metrics_endpoint(client):
    res = client.get("/metrics")
    assert res.status_code == 200
    assert "text/plain" in res.headers["content-type"]
    text = res.text
    assert "omniagent_uptime_seconds" in text
    assert "omniagent_http_requests_total" in text

def test_correlation_id_and_process_time_headers(client):
    custom_cid = "test-correlation-trace-12345"
    res = client.get("/api/health", headers={"X-Correlation-ID": custom_cid})
    assert res.status_code == 200
    assert res.headers.get("X-Correlation-ID") == custom_cid
    assert "X-Process-Time" in res.headers
    assert res.headers["X-Process-Time"].endswith("ms")

def test_deep_health_endpoint(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] in ("healthy", "degraded")
    assert "subsystems" in data
    assert "database" in data["subsystems"]
    assert "job_queue" in data["subsystems"]
    assert "telegram_bot" in data["subsystems"]
    assert "uptime_seconds" in data
