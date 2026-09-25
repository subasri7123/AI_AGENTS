# ==============================================================================
# OmniAgent Tool Registry & Governance Management
# ==============================================================================
import logging
from typing import Dict, List, Optional, Any
from core.tools.base import BaseTool, RiskLevel, ToolResult
from core.tools.personal_tools import (
    CreateTaskTool, 
    RecordFinanceTool, 
    LogHydrationTool,
    CreateReminderTool,
    QueryFinanceTool,
    LogActivityTool,
    GenerateBriefingTool
)
from core.tools.engineering_tools import (
    CreateProjectTool, 
    DeleteProjectTool,
    ProjectDetailTool,
    LogDecisionTool,
    ProjectTimelineTool,
    UpdateProjectTool
)
from core.tools.datasheet_tools import (
    SearchDatasheetTool,
    FetchDatasheetTool,
    DeliverDatasheetTool
)


logger = logging.getLogger("OmniAgent.Tools.Registry")

class ToolRegistry:
    def __init__(self):
        self._tools: Dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> None:
        self._tools[tool.name] = tool
        logger.debug(f"Registered tool: {tool.name} (Risk Level {tool.risk_level})")

    def get(self, name: str) -> Optional[BaseTool]:
        return self._tools.get(name)

    def list_tools(self) -> List[BaseTool]:
        return list(self._tools.values())

    def get_schemas(self) -> List[Dict[str, Any]]:
        return [tool.to_schema() for tool in self._tools.values()]

    def get_tool_schemas(self) -> List[Dict[str, Any]]:
        """Alias per Master Spec section 30 for LLM function calling."""
        return self.get_schemas()

    async def execute(self, name: str, params: Dict[str, Any], context: Optional[Dict[str, Any]] = None) -> ToolResult:
        tool = self.get(name)
        if not tool:
            return ToolResult(success=False, error=f"Tool '{name}' not found in registry.")
        return await tool.run(params, context)

    async def execute_with_approval(
        self,
        name: str,
        params: Dict[str, Any],
        user_id: str = "default_user",
        context: Optional[Dict[str, Any]] = None
    ) -> ToolResult:
        """Execute a tool while enforcing Human-in-the-Loop approval for External & Destructive operations."""
        tool = self.get(name)
        if not tool:
            return ToolResult(success=False, error=f"Tool '{name}' not found in registry.")

        ctx = dict(context or {})
        ctx["user_id"] = user_id
        is_approved = ctx.get("approved", False) is True

        # Check if Human Approval is required (Risk Level 2 or 3)
        if (tool.requires_approval or tool.risk_level >= RiskLevel.EXTERNAL) and not is_approved:
            from core.audit import create_approval_request, audit_logger
            correlation_id = ctx.get("correlation_id", "")
            approval_id = await create_approval_request(
                user_id=user_id,
                action=f"EXECUTE_{tool.name.upper()}",
                tool=tool.name,
                risk_level=tool.risk_level,
                params=params,
                correlation_id=correlation_id
            )
            # Log approval hold event
            await audit_logger.log(
                action=f"APPROVAL_REQUIRED_{tool.name.upper()}",
                user_id=user_id,
                resource_type="tool",
                resource_id=tool.name,
                agent=ctx.get("agent_name", "system"),
                tool=tool.name,
                result="approval_required",
                risk_level=tool.risk_level,
                correlation_id=correlation_id,
                details={"approval_id": approval_id, "params": params}
            )
            return ToolResult(
                success=False,
                data={
                    "approval_required": True,
                    "approval_id": approval_id,
                    "risk_level": tool.risk_level,
                    "tool": tool.name
                },
                error=f"Action requires approval (Risk Level {tool.risk_level}). Approval request #{approval_id} registered."
            )

        return await tool.run(params, ctx)

# Default global instance initialized with core tools
tool_registry = ToolRegistry()
tool_registry.register(CreateTaskTool())
tool_registry.register(RecordFinanceTool())
tool_registry.register(LogHydrationTool())
tool_registry.register(CreateReminderTool())
tool_registry.register(QueryFinanceTool())
tool_registry.register(LogActivityTool())
tool_registry.register(GenerateBriefingTool())
tool_registry.register(CreateProjectTool())
tool_registry.register(DeleteProjectTool())
tool_registry.register(ProjectDetailTool())
tool_registry.register(LogDecisionTool())
tool_registry.register(ProjectTimelineTool())
tool_registry.register(UpdateProjectTool())
tool_registry.register(SearchDatasheetTool())
tool_registry.register(FetchDatasheetTool())
tool_registry.register(DeliverDatasheetTool())


from core.tools.email_tools import CheckEmailTool, SummarizeEmailTool, DraftReplyTool, SendEmailTool
tool_registry.register(CheckEmailTool())
tool_registry.register(SummarizeEmailTool())
tool_registry.register(DraftReplyTool())
tool_registry.register(SendEmailTool())

from core.tools.activity_tools import LogFoodTool, LogWorkoutTool, LogHabitTool, QueryActivityTool
tool_registry.register(LogFoodTool())
tool_registry.register(LogWorkoutTool())
tool_registry.register(LogHabitTool())
tool_registry.register(QueryActivityTool())
