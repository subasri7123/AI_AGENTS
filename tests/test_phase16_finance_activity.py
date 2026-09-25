# ==============================================================================
# Phase 16: Finance & Activity Systems Test Suite
# ==============================================================================
import pytest
from datetime import datetime
from fastapi.testclient import TestClient
from core.db.engine import init_pg_tables
from core.database import DB
from core.tools.activity_tools import LogFoodTool, LogWorkoutTool, LogHabitTool, QueryActivityTool
from core.tools.registry import tool_registry
from core.tools.base import RiskLevel
from api.main import app

client = TestClient(app)

@pytest.mark.asyncio
async def test_finance_category_and_period_summaries():
    """Verifies spending aggregated by category and periods."""
    await init_pg_tables()
    today_str = datetime.now().strftime('%Y-%m-%d')

    # Add income and distinct categorized expenses
    DB.add_finance(trans_type="income", amount=2500.0, category="Consulting", description="Embedded consulting", trans_date=today_str)
    DB.add_finance(trans_type="expense", amount=150.0, category="PCB Fab", description="JLCPCB 4-layer prototype", trans_date=today_str)
    DB.add_finance(trans_type="expense", amount=85.0, category="PCB Fab", description="Stencil & shipping", trans_date=today_str)
    DB.add_finance(trans_type="expense", amount=45.0, category="Components", description="INA219 & passives", trans_date=today_str)

    # 1. Categories Breakdown
    cats = DB.get_spending_by_category()
    assert "PCB Fab" in cats
    assert cats["PCB Fab"] >= 235.0  # 150 + 85
    assert "Components" in cats
    assert cats["Components"] >= 45.0

    # 2. Period Summary (All, Week, Month)
    summary_all = DB.get_finance_summary(period="all")
    assert summary_all["mode"] == "CALCULATED"
    assert summary_all["total_income"] >= 2500.0
    assert summary_all["total_expense"] >= 280.0
    assert summary_all["net_savings"] == round(summary_all["total_income"] - summary_all["total_expense"], 2)

    summary_week = DB.get_finance_summary(period="week")
    assert summary_week["total_income"] >= 2500.0

@pytest.mark.asyncio
async def test_finance_balance_calculation():
    """Ensures calculated net balance is distinguished from recorded facts."""
    await init_pg_tables()

    bal = DB.get_balance()
    assert "balance" in bal
    assert bal["mode"] == "CALCULATED"
    assert bal["balance"] == round(bal["total_income"] - bal["total_expense"], 2)

@pytest.mark.asyncio
async def test_structured_activity_tools():
    """Tests logging and querying food, workouts, and habits."""
    await init_pg_tables()

    food_tool = LogFoodTool()
    workout_tool = LogWorkoutTool()
    habit_tool = LogHabitTool()
    query_tool = QueryActivityTool()

    # 1. Log food
    f_res = await food_tool.execute(title="Oatmeal & Protein Shake", amount=450.0, notes="Post-gym breakfast")
    assert f_res.success is True
    assert "food" in f_res.data["message"].lower()

    # 2. Log workout
    w_res = await workout_tool.execute(title="Strength Training: Push Day", duration_minutes=55.0, notes="Bench press & shoulder work")
    assert w_res.success is True
    assert "workout" in w_res.data["message"].lower()

    # 3. Log habit
    h_res = await habit_tool.execute(title="KiCad Schematic Routing Practice", amount=1.0, notes="Completed 2 modules")
    assert h_res.success is True
    assert "habit" in h_res.data["message"].lower()

    # 4. Query activities
    q_food = await query_tool.execute(activity_type="food")
    assert q_food.success is True
    assert any(a["title"] == "Oatmeal & Protein Shake" for a in q_food.data["activities"])

    q_all = await query_tool.execute()
    assert q_all.success is True
    assert q_all.data["count"] >= 3

def test_api_finance_and_activity_endpoints():
    """Tests HTTP endpoints for finance summaries and activities."""
    # 1. Finance summary
    res_sum = client.get("/api/finance/summary?period=all")
    assert res_sum.status_code == 200
    assert res_sum.json()["success"] is True
    assert res_sum.json()["mode"] == "CALCULATED"

    # 2. Categories
    res_cat = client.get("/api/finance/categories?period=all")
    assert res_cat.status_code == 200
    assert "categories" in res_cat.json()

    # 3. Balance
    res_bal = client.get("/api/finance/balance")
    assert res_bal.status_code == 200
    assert "balance" in res_bal.json()

    # 4. Post Activity
    post_act = client.post(
        "/api/activities",
        json={
            "activity_type": "workout",
            "title": "Evening Cycling",
            "amount": 40.0,
            "notes": "Paced 12 km"
        }
    )
    assert post_act.status_code == 200
    assert post_act.json()["success"] is True

    # 5. Get Activities
    get_act = client.get("/api/activities?type=workout")
    assert get_act.status_code == 200
    assert any(a["title"] == "Evening Cycling" for a in get_act.json()["activities"])
