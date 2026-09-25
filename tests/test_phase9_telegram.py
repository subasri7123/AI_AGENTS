# ==============================================================================
# Phase 9: Telegram Workflow & Security Unit Tests
# ==============================================================================
import pytest
from bot.telegram_bot import TelegramService
from config import settings
from core.registry import registry
from core.database import DB
from core.audit import create_approval_request, resolve_approval, list_pending_approvals

@pytest.mark.asyncio
async def test_telegram_allowlist_authorization():
    svc = TelegramService()
    
    # Configure allowlist
    settings.ALLOWED_TELEGRAM_USER_IDS = [987654321]
    settings.TELEGRAM_ALLOWED_CHAT_ID = "987654321"

    # Authorized user
    assert svc.is_authorized(user_id=987654321, chat_id=987654321) is True

    # Unauthorized user
    assert svc.is_authorized(user_id=111222333, chat_id=111222333) is False

    # Reset
    settings.ALLOWED_TELEGRAM_USER_IDS = []
    settings.TELEGRAM_ALLOWED_CHAT_ID = ""

def test_telegram_context_history_buffer():
    svc = TelegramService()
    svc._record_history("chat_1", "user", "Hello OmniAgent")
    svc._record_history("chat_1", "assistant", "Hello! How can I assist your engineering today?")
    svc._record_history("chat_1", "user", "What is the board revision?")

    ctx = svc._get_history_context("chat_1")
    assert "User: Hello OmniAgent" in ctx
    assert "Assistant: Hello!" in ctx
    assert "User: What is the board revision?" in ctx

@pytest.mark.asyncio
async def test_telegram_agent_routing():
    # 1. Personal Task creation route
    res = await registry.dispatch("Add task: Calibrate vibration test rig")
    assert res.get("response") is not None
    assert "Calibrate vibration test rig" in res.get("response") or "task" in res.get("response").lower()

    # 2. Finance tracking route
    f_res = await registry.dispatch("Spent 450 for sensor cable harness")
    assert f_res.get("response") is not None
    assert "450" in f_res.get("response") or "recorded" in f_res.get("response").lower()

    # 3. Work project intelligence route
    w_res = await registry.dispatch("What MCU is Fault Analyser using?")
    assert w_res.get("response") is not None
    assert "ESP32" in w_res.get("response") or "Fault_Analyser" in w_res.get("response")

@pytest.mark.asyncio
async def test_telegram_interactive_approvals():
    # Create a pending approval
    req_id = await create_approval_request(
        user_id="telegram_user_1",
        action="DELETE_WORKSPACE",
        tool="delete_project",
        risk_level=3,
        params={"project_id": 999}
    )
    assert req_id > 0

    pending = await list_pending_approvals(user_id="telegram_user_1")
    assert any(p["id"] == req_id for p in pending)

    # Simulate callback approve click
    ok = await resolve_approval(req_id, resolved_by="Gowtham", approved=True)
    assert ok is True

    pending_after = await list_pending_approvals(user_id="telegram_user_1")
    assert not any(p["id"] == req_id for p in pending_after)
