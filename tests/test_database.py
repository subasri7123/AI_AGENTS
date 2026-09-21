import pytest
from core.database import DB

def test_tasks_crud():
    task = DB.add_task(title="Review Traveo PCB schematics", category="Work", priority="high")
    assert task["id"] is not None
    assert task["title"] == "Review Traveo PCB schematics"
    assert task["priority"] == "high"
    assert task["status"] == "pending"

    # List tasks
    pending = DB.get_tasks(status="pending")
    assert len(pending) == 1

    # Update status
    ok = DB.update_task_status(task["id"], "completed")
    assert ok is True
    completed = DB.get_tasks(status="completed")
    assert len(completed) == 1

    # Delete task
    del_ok = DB.delete_task(task["id"])
    assert del_ok is True
    assert len(DB.get_tasks()) == 0

def test_finances_and_summary():
    # Add income and expense
    DB.add_finance(trans_type="income", amount=50000.0, category="Salary", description="Client Retainer")
    DB.add_finance(trans_type="expense", amount=1200.0, category="Components", description="INA219 sensors")
    DB.add_finance(trans_type="expense", amount=800.0, category="Food", description="Team lunch")

    summary = DB.get_finance_summary()
    assert summary["total_income"] == 50000.0
    assert summary["total_expense"] == 2000.0
    assert summary["net_savings"] == 48000.0

    txs = DB.get_finances()
    assert len(txs) == 3

def test_health_and_hydration():
    today = DB.get_today_health()
    assert today["water_ml"] == 0

    # Add water
    updated = DB.add_water(500)
    assert updated["water_ml"] == 500

    # Log sleep and workout
    DB.update_health(sleep_hours=7.5, workout_minutes=45, workout_type="Running")
    refreshed = DB.get_today_health()
    assert refreshed["water_ml"] == 500
    assert refreshed["sleep_hours"] == 7.5
    assert refreshed["workout_minutes"] == 45

def test_work_projects_and_logs():
    proj = DB.add_work_project(name="Fault_Analyser", description="MachIntell hardware", mcu_chip="ESP32")
    assert proj["name"] == "Fault_Analyser"

    log = DB.add_work_log(project_name="Fault_Analyser", log_type="firmware", title="I2C driver initialized")
    assert log["id"] is not None
    assert log["project_name"] == "Fault_Analyser"

    logs = DB.get_work_logs(project_name="Fault_Analyser")
    assert len(logs) == 1
