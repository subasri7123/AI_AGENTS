# ==============================================================================
# Phase 26: Telegram Reliability, Reminder Lifecycle & Freshness Tests
# ==============================================================================
import pytest
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
from unittest.mock import AsyncMock, patch

from core.database import init_db, DB
from core.scheduler import agent_scheduler, parse_iso_to_utc
from bot.telegram_bot import telegram_service
from agents.personal_agent import PersonalAgent, parse_clock_time
from config import settings

@pytest.mark.asyncio
async def test_reminder_lifecycle_states():
    """Verify that reminders support the complete lifecycle state transitions."""
    init_db()
    
    # 1. CREATED
    now_utc = datetime.now(timezone.utc)
    rem = DB.add_reminder(title="Test Lifecycle Reminder", remind_time=now_utc.isoformat())
    rem_id = rem["id"]
    assert rem["status"] == "CREATED"
    assert rem["retry_count"] == 0

    # 2. PROCESSING
    DB.update_reminder_status(rem_id, status="PROCESSING")
    rows = DB.get_reminders()
    r = next(item for item in rows if item["id"] == rem_id)
    assert r["status"] == "PROCESSING"

    # 3. SENT
    DB.update_reminder_status(rem_id, status="SENT")
    rows = DB.get_reminders()
    r = next(item for item in rows if item["id"] == rem_id)
    assert r["status"] == "SENT"

    # 4. CONFIRMED with Telegram Message ID
    DB.mark_reminder_triggered(rem_id, telegram_message_id="999888")
    rows = DB.get_reminders()
    r = next(item for item in rows if item["id"] == rem_id)
    assert r["status"] == "CONFIRMED"
    assert r["is_triggered"] == 1
    assert r["telegram_message_id"] == "999888"

    # 5. RETRYING on Transient Failure
    DB.update_reminder_status(rem_id, status="RETRYING", error_message="Network Timeout", retry_count=1)
    rows = DB.get_reminders()
    r = next(item for item in rows if item["id"] == rem_id)
    assert r["status"] == "RETRYING"
    assert r["retry_count"] == 1
    assert "Network Timeout" in r["error_message"]

    # 6. DEAD_LETTER on Max Retries Exceeded
    DB.update_reminder_status(rem_id, status="DEAD_LETTER", error_message="Max retries 3 exceeded", retry_count=3)
    rows = DB.get_reminders()
    r = next(item for item in rows if item["id"] == rem_id)
    assert r["status"] == "DEAD_LETTER"
    assert r["retry_count"] == 3

    # Cleanup
    DB.delete_reminder(rem_id)

@pytest.mark.asyncio
async def test_telegram_send_notification_signatures():
    """Verify telegram_service.send_notification handles 1, 2 args, kwargs, and returns confirmation."""
    mock_sent_msg = AsyncMock()
    mock_sent_msg.message_id = 12345

    with patch.object(telegram_service, "app") as mock_app:
        mock_app.bot.send_message = AsyncMock(return_value=mock_sent_msg)
        telegram_service._running = True

        # Signature 1: 1 positional argument (text only)
        res1 = await telegram_service.send_notification("Test 1-arg message")
        assert res1["success"] is True
        assert res1["message_id"] == "12345"

        # Signature 2: 2 positional arguments (chat_id, text)
        res2 = await telegram_service.send_notification("6184217647", "Test 2-arg message")
        assert res2["success"] is True
        assert res2["chat_id"] == "6184217647"

        # Signature 3: kwargs
        res3 = await telegram_service.send_notification(text="Test kwarg message", chat_id="6184217647")
        assert res3["success"] is True
        assert res3["message_id"] == "12345"

def test_timezone_awareness_and_clock_parser():
    """Verify timezone normalization and clock time parsing."""
    user_tz = ZoneInfo("Asia/Kolkata")
    ref = datetime(2026, 9, 25, 14, 0, 0, tzinfo=user_tz)

    # 1. Parse clock time today
    t1 = parse_clock_time("5:30 pm", ref)
    assert t1.hour == 17
    assert t1.minute == 30
    assert t1.day == 25

    # 2. Parse past clock time -> schedules tomorrow
    t2 = parse_clock_time("10:00 am", ref)
    assert t2.hour == 10
    assert t2.day == 26

    # 3. ISO UTC parser
    iso_str = "2026-09-25T14:00:00+05:30"
    utc_dt = parse_iso_to_utc(iso_str)
    assert utc_dt.tzinfo == timezone.utc
    assert utc_dt.hour == 8
    assert utc_dt.minute == 30

@pytest.mark.asyncio
async def test_news_freshness_telemetry():
    """Verify news service freshness calculation."""
    from api.routes.news import get_latest_news
    res = await get_latest_news(limit=2)
    assert "last_updated_at" in res
    assert "is_stale" in res
    assert isinstance(res["is_stale"], bool)
