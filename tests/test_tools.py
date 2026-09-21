import pytest
from core.tools.personal_tools import CreateTaskTool, RecordFinanceTool, LogHydrationTool
from core.tools.engineering_tools import CreateProjectTool, DeleteProjectTool
from core.tools.base import RiskLevel

@pytest.mark.asyncio
async def test_create_task_tool():
    tool = CreateTaskTool()
    assert tool.risk_level == RiskLevel.LOW_RISK
    
    res = await tool.run({"title": "Tune FreeRTOS timers", "priority": "high"})
    assert res.success is True
    assert res.data["title"] == "Tune FreeRTOS timers"

@pytest.mark.asyncio
async def test_tool_parameter_validation_error():
    tool = RecordFinanceTool()
    # Negative amount should fail Pydantic validation (gt=0)
    res = await tool.run({"trans_type": "expense", "amount": -50.0})
    assert res.success is False
    assert "Input validation error" in res.error

@pytest.mark.asyncio
async def test_destructive_tool_risk_level():
    tool = DeleteProjectTool()
    assert tool.risk_level == RiskLevel.DESTRUCTIVE
