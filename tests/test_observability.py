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
    assert data["status"] in ("healthy", "degraded", "critical"), f"Unexpected status: {data['status']}"
    assert "subsystems" in data
    subs = data["subsystems"]
    assert "database" in subs, f"Missing 'database' key in subsystems: {list(subs.keys())}"
    # Accept either legacy or new key names for backward compat
    assert "scheduler" in subs or "job_queue" in subs, f"Missing scheduler/job_queue in subsystems: {list(subs.keys())}"
    assert "telegram" in subs or "telegram_bot" in subs, f"Missing telegram in subsystems: {list(subs.keys())}"
    # uptime_seconds is nested in api subsystem
    assert "api" in subs or "uptime_seconds" in data, f"Missing api subsystem: {list(subs.keys())}"
