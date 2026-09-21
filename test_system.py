import sys
import asyncio
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from core.database import init_db, DB
from core.registry import registry
from agents.personal_agent import PersonalAgent

async def run_tests():
    print("=== 1. Testing Database Initialization ===")
    init_db()
    print("Database initialized successfully.")

    print("\n=== 2. Testing Agent Registration ===")
    agent = PersonalAgent()
    registry.register(agent)
    agents = registry.list_agents()
    print(f"Registered agents: {[a['name'] for a in agents]}")
    assert len(agents) >= 1, "Failed: No agents registered"

    print("\n=== 3. Testing Natural Language Intent: Add Task ===")
    res1 = await registry.dispatch("Add task: Finish firmware handover document high priority")
    print(f"Agent reply: {res1['response']}")
    assert len(res1["actions_taken"]) > 0, "Action not taken"
    tasks = DB.get_tasks()
    print(f"Tasks in DB: {len(tasks)} (Latest: '{tasks[0]['title']}', priority: {tasks[0]['priority']})")
    assert len(tasks) > 0, "Task was not saved to DB"

    print("\n=== 4. Testing Natural Language Intent: Set Reminder ===")
    res2 = await registry.dispatch("Remind me in 45 minutes to submit production files")
    print(f"Agent reply: {res2['response']}")
    assert len(res2["actions_taken"]) > 0, "Action not taken"
    reminders = DB.get_reminders()
    print(f"Reminders in DB: {len(reminders)} (Latest: '{reminders[0]['title']}' at {reminders[0]['remind_time']})")
    assert len(reminders) > 0, "Reminder was not saved to DB"

    print("\n=== 5. Testing Natural Language Intent: Save Note ===")
    res3 = await registry.dispatch("Note: AWS EC2 IP is 16.16.124.247 for OmniAgent Hub")
    print(f"Agent reply: {res3['response']}")
    assert len(res3["actions_taken"]) > 0, "Action not taken"
    notes = DB.get_notes()
    print(f"Notes in DB: {len(notes)} (Latest: '{notes[0]['title']}')")
    assert len(notes) > 0, "Note was not saved to DB"

    print("\n=== 6. Testing Daily Briefing Generation ===")
    res4 = await registry.dispatch("Give me my daily briefing")
    print(f"Briefing Output:\n{res4['response']}")
    assert "Briefing" in res4['response'] or "Tasks" in res4['response'], "Briefing format mismatch"

    print("\n=== ALL SYSTEM TESTS PASSED SUCCESSFULLY! ===")

if __name__ == "__main__":
    asyncio.run(run_tests())
