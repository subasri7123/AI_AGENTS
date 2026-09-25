# ==============================================================================
# Phase 15: Email Automation & Approval Gates Test Suite
# ==============================================================================
import pytest
from core.db.engine import init_pg_tables
from core.integrations.email_client import email_client, EmailMessage
from core.tools.email_tools import CheckEmailTool, SummarizeEmailTool, DraftReplyTool, SendEmailTool
from core.tools.registry import tool_registry
from core.tools.base import RiskLevel

@pytest.mark.asyncio
async def test_email_unconfigured_graceful_handling():
    """When IMAP/SMTP not configured, tool gracefully notifies rather than crashing."""
    await init_pg_tables()

    tool = CheckEmailTool()
    res = await tool.execute(limit=5)
    assert res.success is True
    assert res.data["configured"] is False
    assert "not configured" in res.data["message"].lower()

@pytest.mark.asyncio
async def test_email_classification_intelligence():
    """Tests AI and heuristic email classification across categories and priorities."""
    await init_pg_tables()

    # 1. Marketing / Spam
    marketing_msg = EmailMessage(
        id="101",
        sender="deals@megastore.com",
        to="user@omniagent.local",
        subject="Exclusive 50% Black Friday Discount on Tools!",
        date="2026-09-25",
        body="Huge sale on screwdrivers! Unsubscribe here.",
        snippet="Huge sale on screwdrivers"
    )
    cls1 = await email_client.classify_email(marketing_msg)
    assert cls1.category == "marketing"
    assert cls1.importance == "low"

    # 2. Critical Alert
    alert_msg = EmailMessage(
        id="102",
        sender="noc@datacenter.net",
        to="admin@omniagent.local",
        subject="CRITICAL: Production Database Server Down",
        date="2026-09-25",
        body="Database cluster node 2 stopped responding to heartbeats. Urgent action required.",
        snippet="Database cluster node 2 stopped responding"
    )
    cls2 = await email_client.classify_email(alert_msg)
    assert cls2.category == "notification"
    assert cls2.importance == "critical"

    # 3. Work / Engineering
    work_msg = EmailMessage(
        id="103",
        sender="colleague@machintell.com",
        to="gowtham@omniagent.local",
        subject="Fault Analyser PCB Rev 4.1 Schematic Review",
        date="2026-09-25",
        body="Please check the INA219 current sensor routing and pull-up resistor values.",
        snippet="Please check the INA219 current sensor"
    )
    cls3 = await email_client.classify_email(work_msg)
    assert cls3.category == "work"
    assert cls3.importance == "important"

@pytest.mark.asyncio
async def test_email_summarization_and_draft_reply():
    """Tests AI summary extraction and context-aware reply drafting."""
    await init_pg_tables()

    msg = EmailMessage(
        id="201",
        sender="dr.smith@university.edu",
        to="engineer@omniagent.local",
        subject="Collaboration on Vibration Sensor Array",
        date="2026-09-25",
        body="Dear Gowtham,\nWe reviewed your fault analyser telemetry. Could we schedule a 15-minute sync this Friday?\nBest,\nDr. Smith",
        snippet="We reviewed your fault analyser telemetry."
    )

    # Summarize tool
    sum_tool = SummarizeEmailTool()
    sum_res = await sum_tool.execute(subject=msg.subject, body=msg.body, sender=msg.sender)
    assert sum_res.success is True
    assert len(sum_res.data["summary"]) > 10

    # Draft reply tool
    draft_tool = DraftReplyTool()
    draft_res = await draft_tool.execute(
        sender=msg.sender,
        subject=msg.subject,
        body=msg.body,
        instructions="Accept meeting on Friday at 3 PM"
    )
    assert draft_res.success is True
    assert "draft_body" in draft_res.data
    assert len(draft_res.data["draft_body"]) > 20
    assert "Re:" in draft_res.data["subject"]

@pytest.mark.asyncio
async def test_send_email_human_approval_gate():
    """Ensures SendEmailTool STRICTLY blocks unapproved transmissions and creates an approval request."""
    await init_pg_tables()

    send_tool = SendEmailTool()
    assert send_tool.risk_level == RiskLevel.EXTERNAL

    # 1. Unapproved send -> must NOT send, must return approval_required
    unapproved = await send_tool.execute(
        to="client@partner.com",
        subject="Project Status Update",
        body="All systems are operating nominally.",
        approved=False,
        user_id="lead_eng"
    )
    assert unapproved.success is True
    assert unapproved.data["status"] == "approval_required"
    assert "approval_id" in unapproved.data
    assert unapproved.data["approval_id"] is not None

@pytest.mark.asyncio
async def test_email_tools_registered_in_registry():
    """Verifies all email tools are properly cataloged in the centralized registry."""
    assert tool_registry.get("check_email") is not None
    assert tool_registry.get("summarize_email") is not None
    assert tool_registry.get("draft_reply") is not None
    assert tool_registry.get("send_email") is not None

    check_tool = tool_registry.get("check_email")
    assert check_tool.risk_level == RiskLevel.READ_ONLY

    send_tool = tool_registry.get("send_email")
    assert send_tool.risk_level == RiskLevel.EXTERNAL
