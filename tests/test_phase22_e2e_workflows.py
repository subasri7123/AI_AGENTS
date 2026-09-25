import pytest
import io
import json
from datetime import datetime, timezone
from fastapi.testclient import TestClient

from api.main import app
from core.db.engine import init_pg_tables, AsyncSessionLocal
from core.db.schema import WorkProject, Task, WorkLog
from core.registry import registry
from agents.personal_agent import PersonalAgent
from agents.work_agent import WorkAgent
from core.storage.file_manager import file_manager
from core.tools.email_tools import SendEmailTool
from core.tools.base import RiskLevel

client = TestClient(app)

@pytest.mark.asyncio
async def test_e2e_engineering_project_lifecycle():
    """
    Simulates complete engineering workflow:
    1. Register new project 'SatLink_Telemetry_V2'
    2. Upload project schematic/firmware file
    3. Query WorkAgent for design recommendations
    4. Log engineering work log entry
    """
    await init_pg_tables()
    import uuid; project_name = f"SatLink_Telemetry_{uuid.uuid4().hex[:6]}"

    # 1. Create project via DB
    async with AsyncSessionLocal() as session:
        proj = WorkProject(
            name=project_name,
            description="L-band satellite telemetry transmitter with STM32H7 and SX1262 transceiver",
            status="active"
        )
        session.add(proj)
        await session.commit()
        await session.refresh(proj)
        proj_id = proj.id

    assert proj_id is not None

    # 2. Upload firmware config file
    config_bytes = b'{"frequency_hz": 868000000, "tx_power_dbm": 22, "pa_boost": true}'
    file_meta = await file_manager.upload(
        file_bytes=config_bytes,
        filename="radio_config.json",
        user_id="gowtham",
        project_name=project_name
    )
    assert file_meta["id"] is not None
    assert file_meta["project_name"] == project_name

    # 3. WorkAgent query
    work_agent = registry.get_agent("work_agent") or WorkAgent()
    response = await work_agent.handle_message(
        "Review optimal decoupling and antenna impedance matching for SX1262 RF front-end."
    )
    assert response is not None
    assert "response" in response
    assert len(response["response"]) > 10

    # 4. Record work log entry
    async with AsyncSessionLocal() as session:
        log_entry = WorkLog(
            project_name=project_name,
            log_type="design_decision",
            title="Antenna matching network",
            details="Matched 50-ohm trace with 0.8mm prepreg and pi-network filter for SX1262 antenna port."
        )
        session.add(log_entry)
        await session.commit()

    # Verify project logs API
    logs_res = client.get(f"/api/work/logs?project_name={project_name}")
    assert logs_res.status_code == 200

@pytest.mark.asyncio
async def test_e2e_personal_ops_and_daily_briefing():
    """
    Simulates complete personal ops cycle:
    1. Create task 'Assemble prototype PCBs'
    2. Log water intake
    3. Log finance transaction
    4. Generate daily briefing
    """
    await init_pg_tables()

    # 1. Create task
    task_res = client.post("/api/tasks", json={
        "title": "Assemble prototype PCBs",
        "category": "engineering",
        "priority": "high"
    })
    assert task_res.status_code in (200, 201)

    # 2. Log water
    water_res = client.post("/api/health-tracker/water", json={"amount_ml": 500})
    assert water_res.status_code == 200

    # 3. Log finance expense
    fin_res = client.post("/api/finances", json={
        "amount": 145.50,
        "type": "expense",
        "category": "components",
        "description": "DigiKey components for prototype rev 1"
    })
    assert fin_res.status_code in (200, 201)

    # 4. Query PersonalAgent for daily briefing
    personal_agent = registry.get_agent("personal_agent") or PersonalAgent()
    briefing = await personal_agent.tool_get_daily_briefing()
    assert briefing is not None
    assert "briefing" in briefing and len(briefing["briefing"]) > 20

@pytest.mark.asyncio
async def test_e2e_hitl_approval_lifecycle():
    """
    Simulates full human-in-the-loop governance:
    1. Tool triggers high-risk action requiring approval (SendEmailTool)
    2. System intercepts and creates ApprovalRequest
    3. Pending approvals list reflects request
    4. User approves via API endpoint
    5. Action executes to completion
    """
    await init_pg_tables()

    send_tool = SendEmailTool()
    
    # 1. Trigger action without pre-approval
    unapproved = await send_tool.execute(
        to="assembly-lab@partner.org",
        subject="Release Gerber Package for Production Run",
        body="Attached are the production Gerbers for the flight computer.",
        approved=False,
        user_id="gowtham"
    )
    assert unapproved.data["status"] == "approval_required"
    approval_id = unapproved.data["approval_id"]
    assert approval_id is not None

    # 2. Verify pending in API
    pending_res = client.get("/api/approvals/pending")
    assert pending_res.status_code == 200
    pending_list = pending_res.json().get("pending", [])
    assert any(a["id"] == approval_id for a in pending_list)

    # 3. Approve via API
    approve_res = client.post(f"/api/approvals/{approval_id}/approve")
    assert approve_res.status_code == 200
    assert approve_res.json().get("success") is True

    # 4. Verify no longer pending
    subsequent = client.get("/api/approvals/pending")
    pending_after = subsequent.json().get("pending", [])
    assert not any(a["id"] == approval_id for a in pending_after)
