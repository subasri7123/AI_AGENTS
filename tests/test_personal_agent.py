import pytest
from core.registry import registry
from core.database import DB
from agents.personal_agent import PersonalAgent

@pytest.fixture
def agent():
    a = PersonalAgent()
    registry.register(a)
    return a

@pytest.mark.asyncio
async def test_add_expense_intent(agent):
    res = await agent.handle_message("Add expense: 350 for lunch on GPay")
    assert len(res["actions_taken"]) > 0
    assert "₹350.0" in res["response"] or "350" in res["response"]

    summary = DB.get_finance_summary()
    assert summary["total_expense"] == 350.0

@pytest.mark.asyncio
async def test_add_task_intent(agent):
    res = await agent.handle_message("Add task: Send PCB Gerber package to fab house")
    assert len(res["actions_taken"]) > 0
    tasks = DB.get_tasks()
    assert len(tasks) == 1
    assert "Gerber" in tasks[0]["title"]

@pytest.mark.asyncio
async def test_hydration_intent(agent):
    res = await agent.handle_message("Drank 500ml water")
    assert len(res["actions_taken"]) > 0
    health = DB.get_today_health()
    assert health["water_ml"] == 500

@pytest.mark.asyncio
async def test_daily_briefing(agent):
    res = await agent.handle_message("Give me my daily briefing")
    assert "Tasks" in res["response"]
    assert "Finances" in res["response"]
