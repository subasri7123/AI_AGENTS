# ==============================================================================
# OmniAgent Personal & Life Operations Tools
# ==============================================================================
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field
from core.tools.base import BaseTool, RiskLevel
from core.database import DB

# 1. Create Task Tool
class CreateTaskInput(BaseModel):
    title: str = Field(description="Title of the task")
    category: str = Field(default="Personal", description="Task category")
    priority: str = Field(default="medium", description="Priority: low, medium, high")

class CreateTaskTool(BaseTool):
    name = "create_task"
    description = "Create a new personal or engineering deliverable task"
    risk_level = RiskLevel.LOW_RISK
    input_model = CreateTaskInput

    async def execute(self, params: CreateTaskInput, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        task = DB.add_task(title=params.title, category=params.category, priority=params.priority)
        return {"task_id": task["id"], "title": task["title"], "status": "created"}

# 2. Record Finance Tool
class RecordFinanceInput(BaseModel):
    trans_type: str = Field(description="'income' or 'expense'")
    amount: float = Field(gt=0, description="Amount in currency")
    category: str = Field(default="General", description="Expense or income category")
    description: str = Field(default="", description="Description of the transaction")

class RecordFinanceTool(BaseTool):
    name = "record_finance"
    description = "Record a financial inflow or outflow"
    risk_level = RiskLevel.LOW_RISK
    input_model = RecordFinanceInput

    async def execute(self, params: RecordFinanceInput, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        t = DB.add_finance(trans_type=params.trans_type, amount=params.amount, category=params.category, description=params.description)
        return {"transaction_id": t["id"], "amount": t["amount"], "type": t["type"]}

# 3. Log Hydration Tool
class LogHydrationInput(BaseModel):
    amount_ml: int = Field(gt=0, default=250, description="Milliliters of water consumed")

class LogHydrationTool(BaseTool):
    name = "log_hydration"
    description = "Log daily water consumption"
    risk_level = RiskLevel.LOW_RISK
    input_model = LogHydrationInput

    async def execute(self, params: LogHydrationInput, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        h = DB.add_water(params.amount_ml)
        return {"total_water_ml": h["water_ml"]}

# 4. Create Reminder Tool
class CreateReminderInput(BaseModel):
    title: str = Field(description="What to be reminded about")
    remind_in_minutes: Optional[int] = Field(default=30, description="Minutes from now to trigger the reminder")
    repeat: Optional[str] = Field(default="none", description="Repeat cadence: 'none', 'daily', 'weekly'")

class CreateReminderTool(BaseTool):
    name = "create_reminder"
    description = "Schedule a reliable, persistent reminder alert"
    risk_level = RiskLevel.LOW_RISK
    input_model = CreateReminderInput

    async def execute(self, params: CreateReminderInput, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        trigger_dt = datetime.now(timezone.utc) + timedelta(minutes=params.remind_in_minutes or 30)
        remind_time_iso = trigger_dt.isoformat()
        reminder = DB.add_reminder(title=params.title, remind_time=remind_time_iso, repeat=params.repeat or "none")
        return {
            "reminder_id": reminder["id"],
            "title": reminder["title"],
            "remind_time": reminder["remind_time"],
            "status": "scheduled"
        }

# 5. Query Finance Tool
class QueryFinanceInput(BaseModel):
    period: Optional[str] = Field(default="summary", description="Query scope: 'summary', 'recent'")

class QueryFinanceTool(BaseTool):
    name = "query_finance"
    description = "Query recorded financial summary, expenses, income, and balance"
    risk_level = RiskLevel.READ_ONLY
    input_model = QueryFinanceInput

    async def execute(self, params: QueryFinanceInput, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        summary = DB.get_finance_summary()
        return {
            "total_income": summary.get("total_income", 0.0),
            "total_expense": summary.get("total_expense", 0.0),
            "balance": summary.get("balance", 0.0),
            "status": "recorded"
        }

# 6. Log Activity Tool
class LogActivityInput(BaseModel):
    activity_type: str = Field(description="Activity type: 'workout', 'food', 'habit', 'focus'")
    title: str = Field(description="Summary of the activity")
    amount: Optional[float] = Field(default=0.0, description="Numerical metric e.g. minutes, calories, count")
    notes: Optional[str] = Field(default="", description="Additional context or observations")

class LogActivityTool(BaseTool):
    name = "log_activity"
    description = "Log personal physical activity, habit progress, food, or workout"
    risk_level = RiskLevel.LOW_RISK
    input_model = LogActivityInput

    async def execute(self, params: LogActivityInput, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        log = DB.add_activity(
            activity_type=params.activity_type,
            title=params.title,
            amount=params.amount or 0.0,
            notes=params.notes or ""
        )
        return {"activity_id": log["id"], "type": log["activity_type"], "title": log["title"]}

# 7. Generate Daily Briefing Tool
class GenerateBriefingInput(BaseModel):
    include_projects: Optional[bool] = Field(default=True, description="Whether to include active hardware projects")

class GenerateBriefingTool(BaseTool):
    name = "generate_briefing"
    description = "Synthesize an executive daily briefing across tasks, reminders, and finances"
    risk_level = RiskLevel.READ_ONLY
    input_model = GenerateBriefingInput

    async def execute(self, params: GenerateBriefingInput, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        tasks = DB.get_tasks(status="pending")
        reminders = DB.get_reminders(status="active")
        finances = DB.get_finance_summary()
        projects = DB.get_work_projects() if params.include_projects else []

        return {
            "pending_tasks_count": len(tasks),
            "active_reminders_count": len(reminders),
            "recorded_balance": finances.get("balance", 0.0),
            "active_projects_count": len(projects),
            "projects": [p.get("name") for p in projects[:3]]
        }
