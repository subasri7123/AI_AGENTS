# ==============================================================================
# Phase 7: Secure Tool Layer & Governance Tests
# ==============================================================================
import pytest
import asyncio
from pydantic import BaseModel
from fastapi.testclient import TestClient

from core.tools.base import BaseTool, RiskLevel, ToolResult
from core.tools.registry import ToolRegistry, tool_registry
from core.audit import (
    AuditLogger, 
    sanitize_value, 
    create_approval_request, 
    list_pending_approvals, 
    resolve_approval, 
    get_approval_request,
    audit_logger
)
from core.db.engine import init_pg_tables
from api.main import app

class FastMockInput(BaseModel):
    query: str

class SlowMockInput(BaseModel):
    duration: float

class MockFastTool(BaseTool):
    name = "mock_fast_tool"
    description = "Mock tool for instant testing"
    risk_level = RiskLevel.READ_ONLY
    input_model = FastMockInput

    async def execute(self, params: FastMockInput, context=None):
        return {"echo": params.query}

class MockSlowTool(BaseTool):
    name = "mock_slow_tool"
    description = "Mock tool simulating timeout"
    risk_level = RiskLevel.LOW_RISK
    input_model = SlowMockInput
    timeout_seconds = 0.2

    async def execute(self, params: SlowMockInput, context=None):
        await asyncio.sleep(params.duration)
        return {"slept": params.duration}

class MockDestructiveTool(BaseTool):
    name = "mock_destructive_tool"
    description = "Mock high-risk destructive tool"
    risk_level = RiskLevel.DESTRUCTIVE
    input_model = FastMockInput

    async def execute(self, params: FastMockInput, context=None):
        return {"wiped": params.query}

@pytest.mark.asyncio
async def test_tool_risk_levels_and_approval_default():
    await init_pg_tables()
    fast = MockFastTool()
    assert fast.risk_level == RiskLevel.READ_ONLY
    assert fast.requires_approval is False

    destructive = MockDestructiveTool()
    assert destructive.risk_level == RiskLevel.DESTRUCTIVE
    assert destructive.requires_approval is True

    schema = fast.to_schema()
    assert schema["name"] == "mock_fast_tool"
    assert "properties" in schema["parameters"]
    assert "query" in schema["parameters"]["properties"]

@pytest.mark.asyncio
async def test_tool_timeout_enforcement():
    slow = MockSlowTool()
    res = await slow.run({"duration": 0.6})
    assert res.success is False
    assert "timed out" in res.error

@pytest.mark.asyncio
async def test_secret_scrubbing():
    dirty_str = "My api key is sk-1234567890abcdef1234567890 and pass is password='SecretPassword123!'"
    clean_str = sanitize_value(dirty_str)
    assert "sk-1234567890abcdef1234567890" not in clean_str
    assert "***REDACTED***" in clean_str

    dirty_dict = {
        "user": "admin",
        "api_key": "AIzaSyD-1234567890abcdefghij-1234567890",
        "nested": {
            "password": "SuperSecretPassword!",
            "public_field": "visible_data"
        }
    }
    clean_dict = sanitize_value(dirty_dict)
    assert clean_dict["api_key"] == "***REDACTED***"
    assert clean_dict["nested"]["password"] == "***REDACTED***"
    assert clean_dict["nested"]["public_field"] == "visible_data"

@pytest.mark.asyncio
async def test_audit_logging_and_query():
    await init_pg_tables()
    log_res = await audit_logger.log(
        action="TEST_ACTION_PHASE7",
        user_id="test_user_7",
        resource_type="mock_component",
        resource_id="comp_42",
        agent="PersonalAgent",
        tool="mock_fast_tool",
        result="success",
        risk_level=1,
        correlation_id="corr-test-777",
        details={"status": "ok", "api_key": "sk-should-be-hidden-1234567890"}
    )
    assert log_res["id"] > 0
    assert log_res["action"] == "TEST_ACTION_PHASE7"
    assert log_res["details"]["api_key"] == "***REDACTED***"

    # Query back
    records = await audit_logger.query(user_id="test_user_7", action="TEST_ACTION_PHASE7")
    assert len(records) >= 1
    found = records[0]
    assert found["action"] == "TEST_ACTION_PHASE7"
    assert found["correlation_id"] == "corr-test-777"
    assert found["tool"] == "mock_fast_tool"

@pytest.mark.asyncio
async def test_approval_workflow_hitl():
    await init_pg_tables()
    reg = ToolRegistry()
    dest_tool = MockDestructiveTool()
    reg.register(dest_tool)

    # 1. Execution without approval should be blocked and generate approval request
    blocked = await reg.execute_with_approval("mock_destructive_tool", {"query": "drop_all_tables"}, user_id="test_user")
    assert blocked.success is False
    assert blocked.data is not None
    assert blocked.data["approval_required"] is True
    approval_id = blocked.data["approval_id"]
    assert approval_id > 0

    # 2. Check pending approvals list
    pending = await list_pending_approvals(user_id="test_user")
    assert any(p["id"] == approval_id for p in pending)

    # 3. Resolve approval
    resolved = await resolve_approval(approval_id, resolved_by="Gowtham", approved=True)
    assert resolved is True
    req = await get_approval_request(approval_id)
    assert req["status"] == "approved"
    assert req["resolved_by"] == "Gowtham"

    # 4. Now execute with approved flag in context
    passed = await reg.execute_with_approval("mock_destructive_tool", {"query": "drop_all_tables"}, user_id="test_user", context={"approved": True})
    assert passed.success is True
    assert passed.data["wiped"] == "drop_all_tables"

def test_api_tools_and_governance():
    client = TestClient(app)
    
    # 1. Tools endpoint
    r_tools = client.get("/api/tools")
    assert r_tools.status_code == 200
    data = r_tools.json()
    assert data["status"] == "success"
    assert data["count"] > 0
    names = [t["name"] for t in data["tools"]]
    assert "create_task" in names
    assert "delete_project" in names

    # 2. Audit logs endpoint
    r_audit = client.get("/api/audit/logs?limit=5")
    assert r_audit.status_code == 200
    assert "logs" in r_audit.json()

    # 3. Approvals endpoint
    r_approvals = client.get("/api/approvals/pending")
    assert r_approvals.status_code == 200
    assert "approvals" in r_approvals.json()
