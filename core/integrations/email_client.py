# ==============================================================================
# OmniAgent Email Integration Client (IMAP / SMTP / Classification / HITL)
# ==============================================================================
import os
import email
import imaplib
import smtplib
import asyncio
import logging
from email.message import EmailMessage as PyEmailMessage
from email.header import decode_header
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
from config import settings
from core.llm_adapter import LLMAdapter
from core.audit import audit_logger, create_approval_request

logger = logging.getLogger("OmniAgent.Email")

class EmailMessage(BaseModel):
    id: str
    sender: str
    to: str
    subject: str
    date: str
    body: str
    snippet: str

class EmailClassification(BaseModel):
    importance: str = Field(..., description="critical, important, normal, or low")
    category: str = Field(..., description="personal, work, notification, marketing, or spam")
    reason: str = Field(..., description="Brief rationale for the classification")

def decode_mime_words(s: Optional[str]) -> str:
    """Decodes MIME-encoded headers into clean Unicode text."""
    if not s:
        return ""
    decoded_fragments = decode_header(s)
    res = []
    for fragment, encoding in decoded_fragments:
        if isinstance(fragment, bytes):
            try:
                res.append(fragment.decode(encoding or "utf-8", errors="replace"))
            except Exception:
                res.append(fragment.decode("latin-1", errors="replace"))
        else:
            res.append(str(fragment))
    return "".join(res)

class EmailClient:
    """
    Production email client supporting IMAP retrieval, intelligent LLM classification,
    summarization, reply drafting, and strictly approval-gated SMTP sending.
    """

    def __init__(self):
        self.imap_host = settings.IMAP_HOST
        self.imap_port = settings.IMAP_PORT
        self.smtp_host = settings.SMTP_HOST
        self.smtp_port = settings.SMTP_PORT
        self.username = settings.EMAIL_USERNAME
        self.password = settings.EMAIL_PASSWORD

    def is_configured(self) -> bool:
        """Returns True if essential email credentials are provided."""
        return bool(self.imap_host and self.username and self.password)

    async def fetch_new_emails(self, limit: int = 10, folder: str = "INBOX") -> List[EmailMessage]:
        """Fetches recent emails via IMAP."""
        if not self.is_configured():
            logger.info("Email integration not configured (IMAP_HOST/EMAIL_USERNAME empty).")
            return []

        def _fetch_sync():
            messages = []
            mail = None
            try:
                mail = imaplib.IMAP4_SSL(self.imap_host, self.imap_port)
                mail.login(self.username, self.password)
                mail.select(folder, readonly=True)

                status, data = mail.search(None, "ALL")
                if status != "OK" or not data or not data[0]:
                    return []

                msg_ids = data[0].split()
                # Most recent first
                recent_ids = msg_ids[-limit:]
                recent_ids.reverse()

                for m_id in recent_ids:
                    res, msg_data = mail.fetch(m_id, "(RFC822)")
                    if res != "OK":
                        continue
                    raw_email = msg_data[0][1]
                    parsed = email.message_from_bytes(raw_email)

                    subject = decode_mime_words(parsed.get("Subject", "(No Subject)"))
                    sender = decode_mime_words(parsed.get("From", "(Unknown Sender)"))
                    to = decode_mime_words(parsed.get("To", ""))
                    date_str = parsed.get("Date", "")

                    # Extract body text
                    body = ""
                    if parsed.is_multipart():
                        for part in parsed.walk():
                            if part.get_content_type() == "text/plain":
                                try:
                                    body = part.get_payload(decode=True).decode("utf-8", errors="replace")
                                    break
                                except Exception:
                                    pass
                    else:
                        try:
                            body = parsed.get_payload(decode=True).decode("utf-8", errors="replace")
                        except Exception:
                            body = str(parsed.get_payload())

                    snippet = body.strip()[:180].replace("\n", " ")
                    messages.append(EmailMessage(
                        id=m_id.decode("utf-8", errors="replace"),
                        sender=sender,
                        to=to,
                        subject=subject,
                        date=date_str,
                        body=body.strip(),
                        snippet=snippet
                    ))
            except Exception as e:
                logger.error(f"IMAP fetch error: {e}")
            finally:
                if mail:
                    try:
                        mail.logout()
                    except Exception:
                        pass
            return messages

        return await asyncio.to_thread(_fetch_sync)

    async def classify_email(self, msg: EmailMessage) -> EmailClassification:
        """Classifies email importance and category using LLM with deterministic fallbacks."""
        # 1. Deterministic fast heuristic pre-check
        subj_lower = msg.subject.lower()
        sender_lower = msg.sender.lower()
        body_lower = msg.body[:500].lower()

        if any(w in subj_lower or w in sender_lower for w in ["unsubscribe", "newsletter", "sale", "discount", "promo", "black friday"]):
            return EmailClassification(importance="low", category="marketing", reason="Promotional newsletter keywords detected")
        if any(w in subj_lower for w in ["security alert", "critical", "urgent", "action required", "server down"]):
            return EmailClassification(importance="critical", category="notification", reason="Urgent security or infrastructure alert keywords")
        if any(w in subj_lower or w in body_lower for w in ["schematic", "pcb", "gerber", "firmware", "datasheet", "pull request", "commit"]):
            return EmailClassification(importance="important", category="work", reason="Hardware/firmware engineering content detected")

        # 2. LLM reasoning
        prompt = (
            f"Analyze the following incoming email and classify its importance and category.\n\n"
            f"FROM: {msg.sender}\n"
            f"SUBJECT: {msg.subject}\n"
            f"CONTENT PREVIEW:\n{msg.body[:800]}\n\n"
            f"Respond with JSON adhering to this exact schema:\n"
            f"{{\"importance\": \"critical\"|\"important\"|\"normal\"|\"low\", "
            f"\"category\": \"personal\"|\"work\"|\"notification\"|\"marketing\"|\"spam\", "
            f"\"reason\": \"brief explanation\"}}"
        )

        try:
            res = await LLMAdapter.generate_response(
                prompt=prompt,
                system_instruction="You are an executive email triage assistant. Output only raw JSON."
            )
            text = res if isinstance(res, str) else res.get("text", "")
            # Simple parse
            import json, re
            match = re.search(r"\{.*\}", text, re.DOTALL)
            if match:
                data = json.loads(match.group(0))
                return EmailClassification(
                    importance=data.get("importance", "normal").lower(),
                    category=data.get("category", "personal").lower(),
                    reason=data.get("reason", "Classified by AI triage engine")
                )
        except Exception as e:
            logger.debug(f"LLM email classification fallback triggered: {e}")

        return EmailClassification(importance="normal", category="personal", reason="Standard incoming correspondence")

    async def summarize_email(self, msg: EmailMessage) -> str:
        """Generates an executive summary of the email."""
        if not msg.body:
            return f"Email from {msg.sender} with subject '{msg.subject}' has no text content."

        prompt = (
            f"Provide a concise 2-sentence executive summary and any explicit action items from this email:\n\n"
            f"FROM: {msg.sender}\n"
            f"SUBJECT: {msg.subject}\n"
            f"BODY:\n{msg.body[:2500]}"
        )
        try:
            res = await LLMAdapter.generate_response(
                prompt=prompt,
                system_instruction="You are an engineering chief of staff. Provide concise, bullet-pointed email summaries."
            )
            text = res if isinstance(res, str) else res.get("text", "")
            return text.strip()
        except Exception as e:
            logger.warning(f"Summarize email LLM failed: {e}. Using deterministic snippet.")
            return f"Summary of '{msg.subject}' from {msg.sender}: {msg.snippet}"

    async def draft_reply(self, msg: EmailMessage, instructions: Optional[str] = None) -> str:
        """Generates a professional email reply draft."""
        prompt = (
            f"Draft a clear, professional reply to the following email:\n\n"
            f"ORIGINAL SENDER: {msg.sender}\n"
            f"ORIGINAL SUBJECT: {msg.subject}\n"
            f"ORIGINAL CONTENT:\n{msg.body[:1500]}\n\n"
            f"SPECIAL INSTRUCTIONS: {instructions or 'Acknowledge receipt and address main inquiries professionally.'}\n\n"
            f"DRAFT REPLY:"
        )
        try:
            res = await LLMAdapter.generate_response(
                prompt=prompt,
                system_instruction="You are a professional engineering communicator. Draft courteous, concise email responses."
            )
            text = res if isinstance(res, str) else res.get("text", "")
            return text.strip()
        except Exception as e:
            return f"Hi,\n\nThank you for reaching out regarding '{msg.subject}'. I have received your message and will review it promptly.\n\nBest regards,\nOmniAgent Operator"

    async def send_email(
        self,
        to: str,
        subject: str,
        body: str,
        approved: bool = False,
        user_id: str = "user"
    ) -> Dict[str, Any]:
        """
        Sends an email via SMTP. MANDATORY Level 2 EXTERNAL approval gate.
        """
        if not self.is_configured() or not self.smtp_host:
            # When offline / unconfigured, allow testing flow but report configuration state
            if not approved:
                appr_id = await create_approval_request(
                    user_id=user_id,
                    action="email.send",
                    tool="SendEmailTool",
                    risk_level=2,  # Level 2: EXTERNAL
                    params={"to": to, "subject": subject, "body_preview": body[:120]}
                )
                return {
                    "status": "approval_required",
                    "approval_id": appr_id,
                    "message": f"Sending email to '{to}' requires human approval (Risk: EXTERNAL)"
                }
            
            # If approved but SMTP credentials are blank, return clear error
            if not self.smtp_host or not self.username:
                raise ValueError("Email integration not configured (SMTP_HOST/EMAIL_USERNAME empty)")

        # 1. Approval Gate Enforcement
        if not approved:
            appr_id = await create_approval_request(
                user_id=user_id,
                action="email.send",
                tool="SendEmailTool",
                risk_level=2,  # Level 2: EXTERNAL
                params={"to": to, "subject": subject, "body_preview": body[:120]}
            )
            return {
                "status": "approval_required",
                "approval_id": appr_id,
                "message": f"Sending email to '{to}' requires human approval (Risk: EXTERNAL)"
            }

        # 2. Approved Execution via SMTP
        def _send_sync():
            msg = PyEmailMessage()
            msg.set_content(body)
            msg["Subject"] = subject
            msg["From"] = self.username
            msg["To"] = to

            if self.smtp_port == 465:
                with smtplib.SMTP_SSL(self.smtp_host, self.smtp_port) as server:
                    server.login(self.username, self.password)
                    server.send_message(msg)
            else:
                with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                    server.starttls()
                    server.login(self.username, self.password)
                    server.send_message(msg)

        await asyncio.to_thread(_send_sync)

        # 3. Audit Log
        await audit_logger.log(
            action="email.send",
            user_id=user_id,
            resource_type="email",
            resource_id=to,
            tool="EmailClient",
            result="success",
            risk_level=2,
            details={"to": to, "subject": subject, "body_length": len(body)}
        )

        logger.info(f"Email sent successfully to {to} with subject '{subject}'")
        return {"status": "sent", "to": to, "subject": subject}

email_client = EmailClient()
