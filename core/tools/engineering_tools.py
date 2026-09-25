# ==============================================================================
# OmniAgent Hardware, Firmware, and PCB Engineering Tools
# ==============================================================================
from typing import Dict, Any, Optional, List
from pydantic import BaseModel, Field
from core.tools.base import BaseTool, RiskLevel
from core.database import DB
from core.db.engine import AsyncSessionLocal
from core.db.schema import ProjectDecision, ProjectRevision, ProjectComponent, WorkProject
from sqlalchemy import select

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

# 3. Project Detail Tool
class ProjectDetailInput(BaseModel):
    project_name: str = Field(description="Name of the engineering project (e.g. 'Fault_Analyser')")

class ProjectDetailTool(BaseTool):
    name = "get_project_detail"
    description = "Retrieve comprehensive hardware, MCU, PCB rev, and firmware context for a project"
    risk_level = RiskLevel.READ_ONLY
    input_model = ProjectDetailInput

    async def execute(self, params: ProjectDetailInput, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        proj = DB.get_work_project_by_name(params.project_name)
        if not proj:
            return {"status": "not_found", "message": f"Project '{params.project_name}' not found."}

        datasheets = DB.get_datasheets(project_name=params.project_name)
        logs = DB.get_work_logs(project_name=params.project_name)

        return {
            "status": "success",
            "project": proj,
            "datasheets_count": len(datasheets),
            "recent_logs_count": len(logs)
        }

# 4. Log Architectural Decision Tool
class LogDecisionInput(BaseModel):
    project_name: str = Field(description="Project name e.g. 'Fault_Analyser'")
    title: str = Field(description="Title of the engineering decision")
    rationale: str = Field(description="Reasoning and engineering justification")
    alternatives: Optional[str] = Field(default="", description="Evaluated alternative components or approaches")

class LogDecisionTool(BaseTool):
    name = "log_engineering_decision"
    description = "Record an architectural hardware or firmware decision with technical rationale"
    risk_level = RiskLevel.LOW_RISK
    input_model = LogDecisionInput

    async def execute(self, params: LogDecisionInput, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        async with AsyncSessionLocal() as session:
            dec = ProjectDecision(
                project_name=params.project_name,
                title=params.title,
                rationale=params.rationale,
                alternatives=params.alternatives or "",
                decided_by="Gowtham"
            )
            session.add(dec)
            await session.commit()
            await session.refresh(dec)

            # Also log to work_logs for unified visibility
            DB.add_work_log(
                project_name=params.project_name,
                log_type="milestone",
                title=f"Decision: {params.title}",
                details=f"Rationale: {params.rationale}"
            )

            return {
                "decision_id": dec.id,
                "project_name": dec.project_name,
                "title": dec.title,
                "status": "recorded"
            }

# 5. Project Timeline Tool
class ProjectTimelineInput(BaseModel):
    project_name: str = Field(description="Name of the project")

class ProjectTimelineTool(BaseTool):
    name = "get_project_timeline"
    description = "Inspect chronological history of PCB revisions, firmware releases, and milestones"
    risk_level = RiskLevel.READ_ONLY
    input_model = ProjectTimelineInput

    async def execute(self, params: ProjectTimelineInput, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        logs = DB.get_work_logs(project_name=params.project_name)
        return {
            "project_name": params.project_name,
            "timeline": logs
        }

# 6. Update Project Specs Tool
class UpdateProjectInput(BaseModel):
    project_id: int = Field(description="ID of the project")
    pcb_revision: Optional[str] = Field(default=None, description="Updated PCB hardware revision e.g. 'v4.1'")
    firmware_version: Optional[str] = Field(default=None, description="Updated firmware version e.g. 'v4.2.0'")
    status: Optional[str] = Field(default=None, description="Status e.g. 'active', 'in_progress', 'completed'")

class UpdateProjectTool(BaseTool):
    name = "update_project_specs"
    description = "Update PCB revision, firmware version, or status of an engineering project"
    risk_level = RiskLevel.LOW_RISK
    input_model = UpdateProjectInput

    async def execute(self, params: UpdateProjectInput, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        success = DB.update_work_project(
            project_id=params.project_id,
            pcb_revision=params.pcb_revision,
            firmware_version=params.firmware_version,
            status=params.status
        )
        return {"status": "success" if success else "not_found", "project_id": params.project_id}
