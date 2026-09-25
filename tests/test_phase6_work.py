# ==============================================================================
# Phase 6 Enhanced Work / Engineering Agent Unit Tests
# ==============================================================================
import pytest
from agents.work_agent import WorkAgent
from core.tools.engineering_tools import (
    ProjectDetailTool,
    ProjectDetailInput,
    LogDecisionTool,
    LogDecisionInput,
    ProjectTimelineTool,
    ProjectTimelineInput,
    UpdateProjectTool,
    UpdateProjectInput
)
from core.memory import memory_manager
from core.database import DB

@pytest.mark.asyncio
async def test_project_detail_tool():
    if not DB.get_project_by_name("Fault_Analyser"):
        DB.add_work_project(name="Fault_Analyser", description="Industrial Fault Analyser", mcu_chip="ESP32-WROOM-32")

    tool = ProjectDetailTool()
    params = ProjectDetailInput(project_name="Fault_Analyser")
    res = await tool.execute(params)
    assert res["status"] == "success"
    assert res["project"]["name"] == "Fault_Analyser"
    assert "mcu_chip" in res["project"]

@pytest.mark.asyncio
async def test_log_decision_tool():
    tool = LogDecisionTool()
    params = LogDecisionInput(
        project_name="Fault_Analyser",
        title="Selected IIS3DWB Wideband Accelerometer",
        rationale="Superior 6kHz flat bandwidth required for high-frequency industrial motor bearing fault detection",
        alternatives="ADXL345, MPU6050 (both lack required bandwidth)"
    )
    res = await tool.execute(params)
    assert res["status"] == "recorded"
    assert res["decision_id"] is not None
    assert "IIS3DWB" in res["title"]

@pytest.mark.asyncio
async def test_project_timeline_tool():
    tool = ProjectTimelineTool()
    params = ProjectTimelineInput(project_name="Fault_Analyser")
    res = await tool.execute(params)
    assert "timeline" in res
    assert isinstance(res["timeline"], list)

@pytest.mark.asyncio
async def test_update_project_specs_tool():
    tool = UpdateProjectTool()
    projects = DB.get_work_projects()
    if not projects:
        proj = DB.add_work_project(name="Fault_Analyser", description="Industrial Fault Analyser", mcu_chip="ESP32-WROOM-32")
        pid = proj["id"]
    else:
        pid = projects[0]["id"]

    params = UpdateProjectInput(
        project_id=pid,
        pcb_revision="v4.2-Astra",
        firmware_version="v4.2.1-prod"
    )
    res = await tool.execute(params)
    assert res["status"] == "success"

    # Verify updated
    updated = DB.get_work_project_by_id(pid)
    assert updated["pcb_revision"] == "v4.2-Astra"
    assert updated["firmware_version"] == "v4.2.1-prod"
    updated = DB.get_work_project_by_id(pid)
    assert updated["pcb_revision"] == "v4.2-Astra"
    assert updated["firmware_version"] == "v4.2.1-prod"

@pytest.mark.asyncio
async def test_work_agent_memory_handling():
    agent = WorkAgent()

    # 1. Explicit memory command
    res = await agent.handle_message("Remember that for the Fault Analyser we route high-speed SPI traces with 50-ohm controlled impedance")
    assert "Stored in long-term memory" in res["response"]

    # 2. Context verification in search
    found = await memory_manager.semantic_search(
        query="SPI controlled impedance",
        agent_type="work",
        project_name="Fault_Analyser"
    )
    assert any("50-ohm" in m["content"] for m in found)

    # 3. Cleanup
    for m in found:
        if "50-ohm" in m["content"]:
            await memory_manager.delete(m["id"])
