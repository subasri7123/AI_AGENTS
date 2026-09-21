# ==============================================================================
# OmniAgent Centralized Human-in-the-Loop (HITL) Approval System
# ==============================================================================
import uuid
import logging
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from core.tools.base import RiskLevel, BaseTool

logger = logging.getLogger("OmniAgent.Approvals")

class ApprovalRequest:
    def __init__(
        self,
        tool: BaseTool,
        params: Dict[str, Any],
        reason: str = "",
        expected_result: str = ""
    ):
        self.id = str(uuid.uuid4())[:8]  # Short 8-char human-friendly ID
        self.tool = tool
        self.tool_name = tool.name
        self.risk_level = tool.risk_level
        self.params = params
        self.reason = reason or f"Execution of {tool.name}"
        self.expected_result = expected_result or "Modifies system state"
        self.status = "pending"  # 'pending', 'approved', 'rejected', 'executed'
        self.created_at = datetime.now(timezone.utc).isoformat()
        self.reviewed_at: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "tool_name": self.tool_name,
            "risk_level": self.risk_level,
            "params": self.params,
            "reason": self.reason,
            "expected_result": self.expected_result,
            "status": self.status,
            "created_at": self.created_at,
            "reviewed_at": self.reviewed_at
        }

class ApprovalManager:
    def __init__(self):
        self._pending: Dict[str, ApprovalRequest] = {}
        self._history: Dict[str, ApprovalRequest] = {}

    def needs_approval(self, risk_level: int) -> bool:
        """Determines whether an action requires explicit human confirmation."""
        return risk_level >= RiskLevel.DESTRUCTIVE  # Level 3 always requires confirmation

    def create_request(
        self,
        tool: BaseTool,
        params: Dict[str, Any],
        reason: str = "",
        expected_result: str = ""
    ) -> ApprovalRequest:
        req = ApprovalRequest(tool, params, reason, expected_result)
        self._pending[req.id] = req
        logger.warning(f"ACTION REQUIRES APPROVAL [{req.id}]: Tool '{tool.name}' (Risk Level {tool.risk_level})")
        return req

    def get_request(self, request_id: str) -> Optional[ApprovalRequest]:
        return self._pending.get(request_id) or self._history.get(request_id)

    def list_pending(self) -> List[Dict[str, Any]]:
        return [r.to_dict() for r in self._pending.values()]

    async def approve(self, request_id: str) -> Dict[str, Any]:
        req = self._pending.pop(request_id, None)
        if not req:
            return {"success": False, "message": f"Approval request {request_id} not found."}

        req.status = "approved"
        req.reviewed_at = datetime.now(timezone.utc).isoformat()
        self._history[req.id] = req

        # Execute approved tool
        logger.info(f"User APPROVED request {request_id}. Executing tool '{req.tool_name}'...")
        res = await req.tool.run(req.params)
        return {
            "success": True,
            "message": f"Request {request_id} approved and executed.",
            "tool_result": res.model_dump()
        }

    def reject(self, request_id: str) -> Dict[str, Any]:
        req = self._pending.pop(request_id, None)
        if not req:
            return {"success": False, "message": f"Approval request {request_id} not found."}

        req.status = "rejected"
        req.reviewed_at = datetime.now(timezone.utc).isoformat()
        self._history[req.id] = req
        logger.info(f"User REJECTED request {request_id}. Action cancelled.")
        return {"success": True, "message": f"Request {request_id} rejected. Action cancelled."}

approval_manager = ApprovalManager()
