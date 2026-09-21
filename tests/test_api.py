import pytest
from fastapi.testclient import TestClient
from api.main import app

@pytest.fixture
def client():
    return TestClient(app)

def test_health_endpoint(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert "active_agents" in data

def test_settings_telemetry(client):
    res = client.get("/api/settings")
    assert res.status_code == 200
    data = res.json()
    assert "default_llm_provider" in data

def test_path_traversal_blocked(client):
    # Attempt directory traversal outside data/projects
    res = client.get("/datasheets/../../etc/passwd")
    assert res.status_code in (404, 422)
