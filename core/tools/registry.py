# ==============================================================================
# OmniAgent Tool Registry & Management
# ==============================================================================
import logging
from typing import Dict, List, Optional, Any
from core.tools.base import BaseTool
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

    async def execute(self, name: str, params: Dict[str, Any], context: Optional[Dict[str, Any]] = None):
        tool = self.get(name)
        if not tool:
            raise ValueError(f"Tool {name} not found in registry.")
        return await tool.run(params, context)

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
