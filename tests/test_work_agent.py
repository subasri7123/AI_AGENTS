import pytest
from core.registry import registry
from core.database import DB
from agents.work_agent import WorkAgent

@pytest.fixture
def agent():
    w = WorkAgent()
    registry.register(w)
    return w

@pytest.mark.asyncio
async def test_create_work_project(agent):
    res = await agent.handle_message("Create project ANC_V2 with MCU STM32G4 PCB rev 2.0")
    assert "ANC_V2" in res["response"]
    projs = DB.get_work_projects()
    assert any(p["name"] == "ANC_V2" for p in projs)

@pytest.mark.asyncio
async def test_log_firmware_milestone(agent):
    DB.add_work_project(name="Fault_Analyser", mcu_chip="ESP32")
    res = await agent.handle_message("Log firmware: FreeRTOS task queues tuned to prevent stack overflow")
    assert "FIRMWARE" in res["response"]
    logs = DB.get_work_logs(project_name="Fault_Analyser")
    assert len(logs) >= 1
    assert "FreeRTOS" in logs[0]["title"]
