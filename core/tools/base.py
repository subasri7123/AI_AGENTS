# ==============================================================================
# OmniAgent Base Tool Architecture & Risk Governance
# ==============================================================================
import uuid
import time
import logging
from abc import ABC, abstractmethod
from typing import Dict, Any, Type, Optional
from pydantic import BaseModel, ValidationError

logger = logging.getLogger("OmniAgent.Tools")

class RiskLevel:
    READ_ONLY = 0       # Level 0: Pure read / search
    LOW_RISK = 1        # Level 1: Non-destructive local modifications
    EXTERNAL = 2        # Level 2: External communication / repo push
    DESTRUCTIVE = 3     # Level 3: Destructive deletes / large financial impact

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

    async def run(self, params: Dict[str, Any], context: Optional[Dict[str, Any]] = None) -> ToolResult:
        start_time = time.perf_counter()
        
        # 1. Input parameter validation
        try:
            validated_input = self.input_model(**params)
        except ValidationError as e:
            return ToolResult(
                success=False,
                error=f"Input validation error for tool '{self.name}': {e.errors()}",
                execution_time_ms=round((time.perf_counter() - start_time) * 1000, 2)
            )

        # 2. Execution
        try:
            result_data = await self.execute(validated_input, context)
            elapsed = round((time.perf_counter() - start_time) * 1000, 2)
            return ToolResult(success=True, data=result_data, execution_time_ms=elapsed)
        except Exception as e:
            logger.error(f"Error executing tool '{self.name}': {e}", exc_info=True)
            elapsed = round((time.perf_counter() - start_time) * 1000, 2)
            return ToolResult(success=False, error=str(e), execution_time_ms=elapsed)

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
