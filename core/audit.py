# ==============================================================================
# OmniAgent Structured Audit Logging & HITL Approval Engine
# ==============================================================================
import re
import json
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
from sqlalchemy import select, desc
from core.db.engine import AsyncSessionLocal, init_pg_tables
from core.db.schema import AuditRecord, ApprovalRequest

logger = logging.getLogger("OmniAgent.Audit")

# Patterns for sensitive token detection
SECRET_PATTERNS = [
    re.compile(r"sk-[a-zA-Z0-9_\-]{20,}"),                 # OpenAI / generic secret keys
    re.compile(r"AIza[0-9A-Za-z\-_]{35}"),                 # Google API Key
    re.compile(r"ghp_[a-zA-Z0-9]{36}"),                    # GitHub Personal Access Token
    re.compile(r"xox[baprs]-[0-9a-zA-Z]{10,48}"),          # Slack tokens
    re.compile(r"bearer\s+[a-zA-Z0-9\-\._~\+\/]+=*", re.I), # Bearer tokens
    re.compile(r"(?:password|passwd|secret|api_key|token)\s*[:=]\s*['\"]?([^'\"\s]{6,})['\"]?", re.I),
]

SENSITIVE_KEYS = {"password", "secret", "token", "api_key", "apikey", "auth", "credential", "private_key"}

def sanitize_value(val: Any) -> Any:
    """Recursively scrub secrets from strings, dictionaries, and lists."""
    if isinstance(val, str):
        cleaned = val
        for pat in SECRET_PATTERNS:
            cleaned = pat.sub("***REDACTED***", cleaned)
        return cleaned
    elif isinstance(val, dict):
        sanitized = {}
        for k, v in val.items():
            if any(s_key in k.lower() for s_key in SENSITIVE_KEYS):
                sanitized[k] = "***REDACTED***"
            else:
                sanitized[k] = sanitize_value(v)
        return sanitized
    elif isinstance(val, list):
        return [sanitize_value(item) for item in val]
    return val

class AuditLogger:
    """Enterprise structured audit logging writing to PostgreSQL with correlation IDs."""

    async def log(
        self,
        action: str,
        user_id: str = "default_user",
        resource_type: str = "",
        resource_id: str = "",
        agent: str = "",
        tool: str = "",
        result: str = "success",
        risk_level: int = 0,
        correlation_id: str = "",
        error: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Record an immutable audit record in the database."""
        # Sanitize details & error string
        clean_details = sanitize_value(details) if details else {}
        clean_error = sanitize_value(error) if error else ""
        details_str = json.dumps(clean_details) if clean_details else "{}"

        audit_entry = {
            "action": action,
            "user_id": user_id,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "agent": agent,
            "tool": tool,
            "result": result,
            "risk_level": risk_level,
            "correlation_id": correlation_id,
            "error": clean_error,
            "details": clean_details,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

        # Log structured log to system logger
        log_level = logging.WARNING if result in ("failure", "timeout", "rejected") else logging.INFO
        logger.log(
            log_level,
            f"[AUDIT] {action} | tool={tool} | user={user_id} | risk={risk_level} | res={result} | corr={correlation_id}"
        )

        # Persist to database
        try:
            async with AsyncSessionLocal() as session:
                rec = AuditRecord(
                    action=action,
                    user_id=user_id,
                    resource_type=resource_type,
                    resource_id=str(resource_id),
                    agent=agent,
                    tool=tool,
                    result=result,
                    risk_level=risk_level,
                    correlation_id=correlation_id,
                    error=clean_error,
                    details_json=details_str
                )
                session.add(rec)
                await session.commit()
                await session.refresh(rec)
                audit_entry["id"] = rec.id
        except Exception as e:
            logger.error(f"Failed to persist audit log to DB: {e}")
            audit_entry["id"] = -1

        return audit_entry

    async def query(
        self,
        user_id: Optional[str] = None,
        action: Optional[str] = None,
        tool: Optional[str] = None,
        since: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Query recent audit records with filters."""
        try:
            async with AsyncSessionLocal() as session:
                stmt = select(AuditRecord).order_by(desc(AuditRecord.id)).limit(limit)
                if user_id:
                    stmt = stmt.where(AuditRecord.user_id == user_id)
                if action:
                    stmt = stmt.where(AuditRecord.action == action)
                if tool:
                    stmt = stmt.where(AuditRecord.tool == tool)
                if since:
                    stmt = stmt.where(AuditRecord.created_at >= since)

                result = await session.execute(stmt)
                records = result.scalars().all()
                
                output = []
                for r in records:
                    try:
                        d = json.loads(r.details_json) if r.details_json else {}
                    except Exception:
                        d = {}
                    output.append({
                        "id": r.id,
                        "action": r.action,
                        "user_id": r.user_id,
                        "resource_type": r.resource_type,
                        "resource_id": r.resource_id,
                        "agent": r.agent,
                        "tool": r.tool,
                        "result": r.result,
                        "risk_level": r.risk_level,
                        "correlation_id": r.correlation_id,
                        "error": r.error,
                        "details": d,
                        "created_at": r.created_at
                    })
                return output
        except Exception as e:
            logger.error(f"Error querying audit records: {e}")
            return []

# Human-in-the-Loop (HITL) Approval Helper Functions
async def create_approval_request(
    user_id: str,
    action: str,
    tool: str,
    risk_level: int,
    params: Dict[str, Any],
    correlation_id: str = ""
) -> int:
    """Create a persistent human approval request."""
    clean_params = sanitize_value(params)
    params_str = json.dumps(clean_params)
    
    async with AsyncSessionLocal() as session:
        req = ApprovalRequest(
            user_id=user_id,
            action=action,
            tool=tool,
            risk_level=risk_level,
            params_json=params_str,
            status="pending",
            correlation_id=correlation_id
        )
        session.add(req)
        await session.commit()
        await session.refresh(req)
        logger.info(f"Created approval request #{req.id} for action '{action}' (Risk {risk_level})")
        return req.id

async def list_pending_approvals(user_id: Optional[str] = None) -> List[Dict[str, Any]]:
    """List pending approval requests."""
    async with AsyncSessionLocal() as session:
        stmt = select(ApprovalRequest).where(ApprovalRequest.status == "pending").order_by(desc(ApprovalRequest.id))
        if user_id:
            stmt = stmt.where(ApprovalRequest.user_id == user_id)
        result = await session.execute(stmt)
        requests = result.scalars().all()
        output = []
        for r in requests:
            try:
                p = json.loads(r.params_json) if r.params_json else {}
            except Exception:
                p = {}
            output.append({
                "id": r.id,
                "user_id": r.user_id,
                "action": r.action,
                "tool": r.tool,
                "risk_level": r.risk_level,
                "params": p,
                "status": r.status,
                "correlation_id": r.correlation_id,
                "requested_at": r.requested_at
            })
        return output

async def resolve_approval(approval_id: int, resolved_by: str = "user", approved: bool = True) -> bool:
    """Resolve (approve or reject) a pending approval request."""
    async with AsyncSessionLocal() as session:
        stmt = select(ApprovalRequest).where(ApprovalRequest.id == approval_id)
        result = await session.execute(stmt)
        req = result.scalar_one_or_none()
        if not req:
            return False
        
        req.status = "approved" if approved else "rejected"
        req.resolved_by = resolved_by
        req.resolved_at = datetime.now(timezone.utc).isoformat()
        await session.commit()
        logger.info(f"Approval request #{approval_id} marked as {req.status} by {resolved_by}")
        return True

async def get_approval_request(approval_id: int) -> Optional[Dict[str, Any]]:
    """Get a single approval request by ID."""
    async with AsyncSessionLocal() as session:
        stmt = select(ApprovalRequest).where(ApprovalRequest.id == approval_id)
        result = await session.execute(stmt)
        req = result.scalar_one_or_none()
        if not req:
            return None
        try:
            p = json.loads(req.params_json) if req.params_json else {}
        except Exception:
            p = {}
        return {
            "id": req.id,
            "user_id": req.user_id,
            "action": req.action,
            "tool": req.tool,
            "risk_level": req.risk_level,
            "params": p,
            "status": req.status,
            "correlation_id": req.correlation_id,
            "requested_at": req.requested_at,
            "resolved_at": req.resolved_at,
            "resolved_by": req.resolved_by
        }

audit_logger = AuditLogger()
