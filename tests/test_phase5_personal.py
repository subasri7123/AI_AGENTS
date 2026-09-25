# ==============================================================================
# Phase 5 Enhanced Personal Agent & Tools Unit Tests
# ==============================================================================
import pytest
from agents.personal_agent import PersonalAgent
from core.tools.personal_tools import (
    CreateReminderTool,
    CreateReminderInput,
    QueryFinanceTool,
    QueryFinanceInput,
    LogActivityTool,
    LogActivityInput,
    GenerateBriefingTool,
    GenerateBriefingInput
)
from core.memory import memory_manager

@pytest.mark.asyncio
async def test_create_reminder_tool():
    tool = CreateReminderTool()
    params = CreateReminderInput(title="Review KiCad Board Revision v4", remind_in_minutes=15)
    res = await tool.execute(params)
    assert res["status"] == "scheduled"
    assert "reminder_id" in res
    assert "remind_time" in res

@pytest.mark.asyncio
async def test_query_finance_tool():
    tool = QueryFinanceTool()
    params = QueryFinanceInput()
    res = await tool.execute(params)
    assert "total_income" in res
    assert "total_expense" in res
    assert "balance" in res
    assert res["status"] == "recorded"

@pytest.mark.asyncio
async def test_log_activity_tool():
    tool = LogActivityTool()
    params = LogActivityInput(activity_type="workout", title="Pushups and core training", amount=20)
    res = await tool.execute(params)
    assert res["type"] == "workout"
    assert "activity_id" in res

@pytest.mark.asyncio
async def test_generate_briefing_tool():
    tool = GenerateBriefingTool()
    params = GenerateBriefingInput(include_projects=True)
    res = await tool.execute(params)
    assert "pending_tasks_count" in res
    assert "active_reminders_count" in res
    assert "recorded_balance" in res

@pytest.mark.asyncio
async def test_personal_agent_memory_handling():
    agent = PersonalAgent()

    # 1. Explicit memory command
    res = await agent.handle_message("Remember that I prefer morning focus sessions from 9am to 12pm")
    assert "Stored in long-term memory" in res["response"]

    # 2. Context verification in search
    found = await memory_manager.semantic_search(query="morning focus", agent_type="personal")
    assert any("9am to 12pm" in m["content"] for m in found)

    # 3. Cleanup
    for m in found:
        if "9am to 12pm" in m["content"]:
            await memory_manager.delete(m["id"])
