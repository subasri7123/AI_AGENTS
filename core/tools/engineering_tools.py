from typing import Dict, Any, Optional
from pydantic import BaseModel, Field
from core.tools.base import BaseTool, RiskLevel
from core.database import DB

# 1. Create Project Tool
class CreateProjectInput(BaseModel):
    name: str = Field(description="Name of the engineering project")
    description: str = Field(default="", description="Project details")
    mcu_chip: str = Field(default="ESP32", description="Target microcontroller")

class CreateProjectTool(BaseTool):
    name = "create_project"
    description = "Register a new hardware, PCB, or firmware workspace project"
    risk_level = RiskLevel.LOW_RISK
    input_model = CreateProjectInput

    async def execute(self, params: CreateProjectInput, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        proj = DB.add_work_project(name=params.name, description=params.description, mcu_chip=params.mcu_chip)
        return {"project_id": proj["id"], "name": proj["name"]}

# 2. Delete Project Tool (Destructive - Level 3)
class DeleteProjectInput(BaseModel):
    project_id: int = Field(description="ID of the project to delete")

class DeleteProjectTool(BaseTool):
    name = "delete_project"
    description = "Permanently delete an engineering project workspace"
    risk_level = RiskLevel.DESTRUCTIVE
    input_model = DeleteProjectInput

    async def execute(self, params: DeleteProjectInput, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        ok = DB.delete_work_project(params.project_id)
        return {"deleted": ok, "project_id": params.project_id}
