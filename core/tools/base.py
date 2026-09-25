# ==============================================================================
# OmniAgent Base Tool Architecture & Risk Governance
# ==============================================================================
import time
import asyncio
import logging
from abc import ABC, abstractmethod
from typing import Dict, Any, Type, Optional
from pydantic import BaseModel, ValidationError

logger = logging.getLogger("OmniAgent.Tools")

class RiskLevel:
    READ_ONLY = 0       # Level 0: Pure read / search
    LOW_RISK = 1        # Level 1: Non-destructive local modifications
    EXTERNAL = 2        # Level 2: External communication / repo push (requires approval)
    DESTRUCTIVE = 3     # Level 3: Destructive deletes / large impact (always requires approval)

class ToolResult(BaseModel):
    success: bool
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    execution_time_ms: float = 0.0

class BaseTool(ABC):
    name: str = "base_tool"
    description: str = "Abstract tool base class"
    risk_level: int = RiskLevel.LOW_RISK
    input_model: Type[BaseModel] = BaseModel
    timeout_seconds: float = 30.0
    max_retries: int = 2
    requires_approval: bool = False
    audit_enabled: bool = True

    def __init__(self):
        # By default, external and destructive operations require human approval
        if self.risk_level >= RiskLevel.EXTERNAL and not getattr(self, "_approval_overridden", False):
            self.requires_approval = True

    async def run(self, params: Dict[str, Any], context: Optional[Dict[str, Any]] = None) -> ToolResult:
        start_time = time.perf_counter()
        ctx = dict(context or {})
        user_id = ctx.get("user_id", "default_user")
        correlation_id = ctx.get("correlation_id", "")
        agent_name = ctx.get("agent_name", "system")

        # 1. Input parameter validation
        try:
            validated_input = self.input_model(**params)
        except ValidationError as e:
            elapsed = round((time.perf_counter() - start_time) * 1000, 2)
            err_msg = f"Input validation error for tool '{self.name}': {e.errors()}"
            if self.audit_enabled:
                await self._audit_log(user_id, agent_name, correlation_id, "failure", err_msg, {"params": params})
            return ToolResult(
                success=False,
                error=err_msg,
                execution_time_ms=elapsed
            )

        # 2. Execution with timeout enforcement
        try:
            result_data = await asyncio.wait_for(
                self.execute(validated_input, ctx),
                timeout=self.timeout_seconds
            )
            elapsed = round((time.perf_counter() - start_time) * 1000, 2)
            if self.audit_enabled:
                await self._audit_log(user_id, agent_name, correlation_id, "success", None, {"params": params, "result": result_data})
            return ToolResult(success=True, data=result_data, execution_time_ms=elapsed)
        except asyncio.TimeoutError:
            elapsed = round((time.perf_counter() - start_time) * 1000, 2)
            err_msg = f"Tool '{self.name}' timed out after {self.timeout_seconds}s"
            logger.error(err_msg)
            if self.audit_enabled:
                await self._audit_log(user_id, agent_name, correlation_id, "timeout", err_msg, {"params": params})
            return ToolResult(success=False, error=err_msg, execution_time_ms=elapsed)
        except Exception as e:
            elapsed = round((time.perf_counter() - start_time) * 1000, 2)
            err_msg = str(e)
            logger.error(f"Error executing tool '{self.name}': {err_msg}", exc_info=True)
            if self.audit_enabled:
                await self._audit_log(user_id, agent_name, correlation_id, "failure", err_msg, {"params": params})
            return ToolResult(success=False, error=err_msg, execution_time_ms=elapsed)

    async def _audit_log(
        self, 
        user_id: str, 
        agent: str, 
        correlation_id: str, 
        result: str, 
        error: Optional[str], 
        details: Any
    ):
        try:
            from core.audit import audit_logger
            await audit_logger.log(
                action=f"TOOL_EXEC_{self.name.upper()}",
                user_id=user_id,
                resource_type="tool",
                resource_id=self.name,
                agent=agent,
                tool=self.name,
                result=result,
                risk_level=self.risk_level,
                correlation_id=correlation_id,
                error=error,
                details=details if isinstance(details, dict) else {"raw": str(details)}
            )
        except Exception as ex:
            logger.warning(f"Audit log recording error for {self.name}: {ex}")

    @abstractmethod
    async def execute(self, params: BaseModel, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        pass

    def to_schema(self) -> Dict[str, Any]:
        """Generates Gemini / OpenAI compatible JSON tool declaration."""
        schema = self.input_model.model_json_schema()
        return {
            "name": self.name,
            "description": f"[{self.risk_level}] {self.description}",
            "parameters": {
                "type": "OBJECT",
                "properties": schema.get("properties", {}),
                "required": schema.get("required", [])
            }
        }
