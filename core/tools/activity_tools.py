# ==============================================================================
# OmniAgent Structured Activity & Wellness Tools
# ==============================================================================
import time
from typing import Dict, Any, Optional
from core.tools.base import BaseTool, RiskLevel, ToolResult
from core.database import DB

class LogFoodTool(BaseTool):
    name = "log_food"
    description = "Logs a food or meal entry, estimated calories/macros, and notes."
    risk_level = RiskLevel.LOW_RISK

    async def execute(self, title: str, amount: float = 0.0, notes: str = "", **kwargs) -> ToolResult:
        start = time.perf_counter()
        try:
            rec = DB.add_activity(activity_type="food", title=title, amount=amount, notes=notes)
            return ToolResult(
                success=True,
                data={
                    "message": f"Logged food: {title} ({amount} cal)",
                    "activity": rec
                },
                execution_time_ms=round((time.perf_counter() - start) * 1000, 2)
            )
        except Exception as e:
            return ToolResult(
                success=False,
                error=str(e),
                execution_time_ms=round((time.perf_counter() - start) * 1000, 2)
            )

class LogWorkoutTool(BaseTool):
    name = "log_workout"
    description = "Logs exercise, workout type, duration in minutes, and training notes."
    risk_level = RiskLevel.LOW_RISK

    async def execute(self, title: str, duration_minutes: float = 0.0, notes: str = "", **kwargs) -> ToolResult:
        start = time.perf_counter()
        try:
            rec = DB.add_activity(activity_type="workout", title=title, amount=duration_minutes, notes=notes)
            return ToolResult(
                success=True,
                data={
                    "message": f"Logged workout: {title} ({duration_minutes} min)",
                    "activity": rec
                },
                execution_time_ms=round((time.perf_counter() - start) * 1000, 2)
            )
        except Exception as e:
            return ToolResult(
                success=False,
                error=str(e),
                execution_time_ms=round((time.perf_counter() - start) * 1000, 2)
            )

class LogHabitTool(BaseTool):
    name = "log_habit"
    description = "Records daily habit completion (e.g., reading, meditation, coding, posture)."
    risk_level = RiskLevel.LOW_RISK

    async def execute(self, title: str, amount: float = 1.0, notes: str = "", **kwargs) -> ToolResult:
        start = time.perf_counter()
        try:
            rec = DB.add_activity(activity_type="habit", title=title, amount=amount, notes=notes)
            return ToolResult(
                success=True,
                data={
                    "message": f"Logged habit: {title}",
                    "activity": rec
                },
                execution_time_ms=round((time.perf_counter() - start) * 1000, 2)
            )
        except Exception as e:
            return ToolResult(
                success=False,
                error=str(e),
                execution_time_ms=round((time.perf_counter() - start) * 1000, 2)
            )

class QueryActivityTool(BaseTool):
    name = "query_activity"
    description = "Retrieves structured activity history filtered by activity_type and date."
    risk_level = RiskLevel.READ_ONLY

    async def execute(
        self,
        activity_type: Optional[str] = None,
        date: Optional[str] = None,
        limit: int = 20,
        **kwargs
    ) -> ToolResult:
        start = time.perf_counter()
        try:
            activities = DB.get_activities(activity_type=activity_type, date_str=date, limit=limit)
            return ToolResult(
                success=True,
                data={
                    "count": len(activities),
                    "activities": activities
                },
                execution_time_ms=round((time.perf_counter() - start) * 1000, 2)
            )
        except Exception as e:
            return ToolResult(
                success=False,
                error=str(e),
                execution_time_ms=round((time.perf_counter() - start) * 1000, 2)
            )
