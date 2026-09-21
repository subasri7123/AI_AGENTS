import sys
import asyncio
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from core.database import init_db, DB
from core.registry import registry
from agents.personal_agent import PersonalAgent

async def run_feature_tests():
    print("=== Testing New Life Modules & Agent Intention Dispatch ===")
    init_db()
    agent = PersonalAgent()
    registry.register(agent)

    # 1. Finances Test
    print("\n--- Testing Finances ---")
    res1 = await registry.dispatch("Add expense: 450 for team lunch")
    print(f"Agent response: {res1['response']}")
    res2 = await registry.dispatch("Add income: 65000 monthly salary")
    print(f"Agent response: {res2['response']}")
    summary = DB.get_finance_summary()
    print(f"Finance DB summary: Total Income = ₹{summary['total_income']}, Total Expense = ₹{summary['total_expense']}, Net = ₹{summary['net_savings']}")
    assert summary['total_income'] >= 65000, "Income test failed"
    assert summary['total_expense'] >= 450, "Expense test failed"

    # 2. Productivity Test
    print("\n--- Testing Productivity & Phone Usage ---")
    res3 = await registry.dispatch("Log 4.5 productive hours on firmware coding")
    print(f"Agent response: {res3['response']}")
    res4 = await registry.dispatch("Log 1.5 hours phone screen time")
    print(f"Agent response: {res4['response']}")
    prod_summary = DB.get_productivity_summary()
    print(f"Productivity DB summary: Focus = {prod_summary['total_productive_hours']} hrs, Screen = {prod_summary['total_screen_time_hours']} hrs, Ratio = {prod_summary['productivity_ratio_pct']}%")
    assert prod_summary['total_productive_hours'] >= 4.5, "Productivity test failed"

    # 3. Health Test
    print("\n--- Testing Health & Wellbeing ---")
    res5 = await registry.dispatch("Drank 500ml water")
    print(f"Agent response: {res5['response']}")
    res6 = await registry.dispatch("Log 45 mins workout in gym")
    print(f"Agent response: {res6['response']}")
    res7 = await registry.dispatch("Log 7.5 hours sleep")
    print(f"Agent response: {res7['response']}")
    health = DB.get_today_health()
    print(f"Health DB today: Water = {health['water_ml']} ml, Sleep = {health['sleep_hours']} hrs, Workout = {health['workout_minutes']} mins")
    assert health['water_ml'] >= 500, "Water test failed"
    assert health['workout_minutes'] >= 45, "Workout test failed"

    # 4. Upgraded Daily Briefing Test
    print("\n--- Testing Comprehensive Daily Briefing ---")
    res8 = await registry.dispatch("Give me my daily briefing")
    print(f"Briefing Output:\n{res8['response']}")
    assert "Finances" in res8['response'] and "Productivity" in res8['response'] and "Health" in res8['response']

    print("\n=== ALL NEW LIFE MODULE TESTS PASSED WITH 100% SUCCESS! ===")

if __name__ == "__main__":
    asyncio.run(run_feature_tests())
