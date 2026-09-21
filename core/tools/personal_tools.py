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
