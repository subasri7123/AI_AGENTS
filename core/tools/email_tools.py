# ==============================================================================
# OmniAgent Email Governance Tools
# ==============================================================================
import time
from typing import Dict, Any, Optional
from core.tools.base import BaseTool, RiskLevel, ToolResult
from core.integrations.email_client import email_client, EmailMessage

class CheckEmailTool(BaseTool):
    name = "check_email"
    description = "Fetches recent incoming emails and their AI classification/summaries."
    risk_level = RiskLevel.READ_ONLY

    async def execute(self, limit: int = 5, **kwargs) -> ToolResult:
        start = time.perf_counter()
        try:
            if not email_client.is_configured():
                return ToolResult(
                    success=True,
                    data={"configured": False, "message": "Email integration not configured (IMAP_HOST/EMAIL_USERNAME empty)", "emails": []},
                    execution_time_ms=round((time.perf_counter() - start) * 1000, 2)
                )

            messages = await email_client.fetch_new_emails(limit=limit)
            results = []
            for msg in messages:
                cls_info = await email_client.classify_email(msg)
                results.append({
                    "id": msg.id,
                    "sender": msg.sender,
                    "subject": msg.subject,
                    "date": msg.date,
                    "snippet": msg.snippet,
                    "importance": cls_info.importance,
                    "category": cls_info.category
                })

            return ToolResult(
                success=True,
                data={"configured": True, "count": len(results), "emails": results},
                execution_time_ms=round((time.perf_counter() - start) * 1000, 2)
            )
        except Exception as e:
            return ToolResult(
                success=False,
                error=str(e),
                execution_time_ms=round((time.perf_counter() - start) * 1000, 2)
            )

class SummarizeEmailTool(BaseTool):
    name = "summarize_email"
    description = "Provides an executive summary and highlights action items from an email."
    risk_level = RiskLevel.READ_ONLY

    async def execute(self, subject: str, body: str, sender: str = "Unknown", **kwargs) -> ToolResult:
        start = time.perf_counter()
        try:
            msg = EmailMessage(
                id="preview",
                sender=sender,
                to="me",
                subject=subject,
                date="",
                body=body,
                snippet=body[:100]
            )
            summary = await email_client.summarize_email(msg)
            cls_info = await email_client.classify_email(msg)
            return ToolResult(
                success=True,
                data={
                    "subject": subject,
                    "summary": summary,
                    "classification": cls_info.model_dump()
                },
                execution_time_ms=round((time.perf_counter() - start) * 1000, 2)
            )
        except Exception as e:
            return ToolResult(
                success=False,
                error=str(e),
                execution_time_ms=round((time.perf_counter() - start) * 1000, 2)
            )

class DraftReplyTool(BaseTool):
    name = "draft_reply"
    description = "Drafts a professional response to an email."
    risk_level = RiskLevel.LOW_RISK

    async def execute(self, sender: str, subject: str, body: str, instructions: Optional[str] = None, **kwargs) -> ToolResult:
        start = time.perf_counter()
        try:
            msg = EmailMessage(
                id="draft_target",
                sender=sender,
                to="me",
                subject=subject,
                date="",
                body=body,
                snippet=body[:100]
            )
            draft = await email_client.draft_reply(msg, instructions=instructions)
            return ToolResult(
                success=True,
                data={
                    "reply_to": sender,
                    "subject": f"Re: {subject.lstrip('Re: ')}",
                    "draft_body": draft
                },
                execution_time_ms=round((time.perf_counter() - start) * 1000, 2)
            )
        except Exception as e:
            return ToolResult(
                success=False,
                error=str(e),
                execution_time_ms=round((time.perf_counter() - start) * 1000, 2)
            )

class SendEmailTool(BaseTool):
    name = "send_email"
    description = "Sends an email to a recipient. MANDATORY Human Approval Required (Risk: EXTERNAL)."
    risk_level = RiskLevel.EXTERNAL

    async def execute(self, to: str, subject: str, body: str, approved: bool = False, user_id: str = "user", **kwargs) -> ToolResult:
        start = time.perf_counter()
        try:
            res = await email_client.send_email(
                to=to,
                subject=subject,
                body=body,
                approved=approved,
                user_id=user_id
            )
            return ToolResult(
                success=True,
                data=res,
                execution_time_ms=round((time.perf_counter() - start) * 1000, 2)
            )
        except Exception as e:
            return ToolResult(
                success=False,
                error=str(e),
                execution_time_ms=round((time.perf_counter() - start) * 1000, 2)
            )
