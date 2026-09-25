# ==============================================================================
# OmniAgent Durable Scheduler & Reminder Engine
# Enterprise Lifecycle: CREATED -> QUEUED -> PROCESSING -> SENT -> CONFIRMED / RETRYING / DEAD_LETTER
# ==============================================================================
import logging
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from typing import Optional, Dict, Any
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from core.database import DB
from config import settings
from core.redis_client import redis_client

logger = logging.getLogger("OmniAgent.Scheduler")

def parse_iso_to_utc(iso_str: str) -> datetime:
    """Parses an ISO timestamp string and converts it safely to UTC datetime."""
    try:
        clean = iso_str.strip().replace("Z", "+00:00")
        dt = datetime.fromisoformat(clean)
        if dt.tzinfo is None:
            # Assume user's local timezone if timezone is omitted
            user_tz_name = getattr(settings, "USER_TIMEZONE", "Asia/Kolkata")
            try:
                user_tz = ZoneInfo(user_tz_name)
            except Exception:
                user_tz = timezone.utc
            dt = dt.replace(tzinfo=user_tz).astimezone(timezone.utc)
        else:
            dt = dt.astimezone(timezone.utc)
        return dt
    except Exception as e:
        logger.warning(f"Could not parse timestamp '{iso_str}' with timezone: {e}. Defaulting to UTC.")
        return datetime.now(timezone.utc)

class AgentScheduler:
    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self.telegram_notifier = None

    def set_telegram_notifier(self, notifier_func):
        self.telegram_notifier = notifier_func

    def start(self):
        # 1. Start scheduler
        self.scheduler.add_job(
            self.check_reminders, 
            "interval", 
            seconds=15, 
            id="check_reminders", 
            replace_existing=True
        )
        self.scheduler.add_job(
            self.check_news_intelligence, 
            "interval", 
            hours=2, 
            id="check_news_intelligence", 
            replace_existing=True
        )
        self.scheduler.add_job(
            self.execute_system_backup,
            "cron",
            hour=3,
            minute=0,
            id="automated_system_backup",
            replace_existing=True
        )
        self.scheduler.add_job(
            self.send_daily_briefing,
            "cron",
            hour=7,
            minute=0,
            timezone=getattr(settings, "USER_TIMEZONE", "UTC"),
            id="daily_briefing",
            replace_existing=True
        )
        self.scheduler.start()
        
        # 2. Audit & recover pending reminders from persistent database
        pending = DB.get_reminders(status="active")
        logger.info(f"Background AgentScheduler started. Recovered {len(pending)} active/pending reminders from database.")

    def stop(self):
        if self.scheduler.running:
            self.scheduler.shutdown()
        logger.info("AgentScheduler stopped.")

    async def check_reminders(self):
        try:
            now_utc = datetime.now(timezone.utc)
            # Retrieve all active / queued / retrying reminders
            active_reminders = DB.get_reminders(status="active")
            
            for rem in active_reminders:
                remind_dt_utc = parse_iso_to_utc(rem["remind_time"])
                
                if remind_dt_utc <= now_utc:
                    rem_id = rem["id"]
                    
                    # 1. Idempotency lock check via Redis / memory to prevent race conditions
                    lock_key = f"lock:reminder:{rem_id}"
                    already_locked = await redis_client.get(lock_key)
                    if already_locked:
                        continue
                    await redis_client.set(lock_key, "1", expire_seconds=120)

                    # 2. State transition: PROCESSING
                    logger.info(f"Processing reminder #{rem_id}: '{rem['title']}' (scheduled: {rem['remind_time']})")
                    DB.update_reminder_status(rem_id, status="PROCESSING")
                    
                    # 3. Format message
                    user_tz_name = getattr(settings, "USER_TIMEZONE", "Asia/Kolkata")
                    try:
                        user_tz = ZoneInfo(user_tz_name)
                        local_time_str = remind_dt_utc.astimezone(user_tz).strftime("%I:%M %p, %d %b %Y")
                    except Exception:
                        local_time_str = rem["remind_time"]

                    msg = (
                        f"⏰ *Reminder Alert*\n\n"
                        f"📌 *{rem['title']}*\n\n"
                        f"_Scheduled for: {local_time_str} ({user_tz_name})_"
                    )
                    
                    # 4. Dispatch through Telegram Notifier
                    if self.telegram_notifier and settings.TELEGRAM_ALLOWED_CHAT_ID:
                        try:
                            # State transition: SENT
                            DB.update_reminder_status(rem_id, status="SENT")
                            
                            res = await self.telegram_notifier(
                                text=msg, 
                                chat_id=settings.TELEGRAM_ALLOWED_CHAT_ID
                            )
                            
                            msg_id = None
                            if isinstance(res, dict):
                                msg_id = res.get("message_id")
                            
                            # State transition: CONFIRMED
                            DB.mark_reminder_triggered(rem_id, telegram_message_id=msg_id)
                            DB.add_activity(
                                "reminder_confirmed", 
                                f"Reminder delivered: {rem['title']}", 
                                notes=f"Delivered via Telegram (msg_id: {msg_id})"
                            )
                            logger.info(f"✅ Reminder #{rem_id} CONFIRMED delivered to Telegram (msg_id: {msg_id})")

                        except Exception as e:
                            retry_count = rem.get("retry_count", 0) + 1
                            logger.error(f"Failed to send Telegram reminder #{rem_id} (attempt {retry_count}): {e}")
                            
                            if retry_count < 3:
                                # State transition: RETRYING
                                DB.update_reminder_status(
                                    rem_id, 
                                    status="RETRYING", 
                                    error_message=str(e), 
                                    retry_count=retry_count
                                )
                            else:
                                # State transition: DEAD_LETTER
                                DB.update_reminder_status(
                                    rem_id, 
                                    status="DEAD_LETTER", 
                                    error_message=f"Max retries exceeded: {e}", 
                                    retry_count=retry_count
                                )
                                DB.add_activity(
                                    "reminder_dead_letter", 
                                    f"FAILED REMINDER: {rem['title']}", 
                                    notes=f"Moved to Dead-Letter queue: {e}"
                                )
                                logger.critical(f"🚨 Reminder #{rem_id} transitioned to DEAD_LETTER: {e}")
                    else:
                        # No notifier configured; mark completed locally
                        logger.warning(f"Telegram notifier or chat ID not configured. Marking reminder #{rem_id} as CONFIRMED locally.")
                        DB.mark_reminder_triggered(rem_id)
                        DB.add_activity("reminder_triggered", f"Reminder alert: {rem['title']}", notes=f"Local trigger at {now_utc.isoformat()}")

        except Exception as e:
            logger.error(f"Error checking reminders in AgentScheduler: {e}", exc_info=True)

    async def check_news_intelligence(self):
        try:
            from core.integrations.news_service import news_service
            critical = await news_service.check_critical_alerts()
            if critical and self.telegram_notifier and settings.TELEGRAM_ALLOWED_CHAT_ID:
                for item in critical:
                    msg = (
                        f"🚨 *CRITICAL INTELLIGENCE ALERT*\n\n"
                        f"*{item['title']}*\n\n"
                        f"{item['summary']}\n"
                        f"🔗 [Read More]({item['url']})"
                    )
                    await self.telegram_notifier(
                        text=msg, 
                        chat_id=settings.TELEGRAM_ALLOWED_CHAT_ID
                    )
        except Exception as e:
            logger.warning(f"Error checking news intelligence in scheduler: {e}")

    async def send_daily_briefing(self):
        try:
            if not self.telegram_notifier or not settings.TELEGRAM_ALLOWED_CHAT_ID:
                return

            tasks = DB.get_tasks(status="pending")
            reminders = DB.get_reminders(status="active")
            
            user_tz = ZoneInfo(getattr(settings, "USER_TIMEZONE", "UTC"))
            now_local = datetime.now(user_tz)
            upcoming_today = 0
            for r in reminders:
                dt_utc = parse_iso_to_utc(r["remind_time"])
                dt_local = dt_utc.astimezone(user_tz)
                if dt_local.date() == now_local.date():
                    upcoming_today += 1
            
            news_text = ""
            try:
                from core.integrations.news_service import news_service
                critical = await news_service.check_critical_alerts()
                if critical:
                    news_text = f"\n🗞 *Critical News:* {len(critical)} updates"
            except:
                pass
            
            msg = (
                f"🌅 *Daily Briefing*\n\n"
                f"📋 Pending Tasks: {len(tasks)}\n"
                f"⏰ Upcoming Reminders Today: {upcoming_today}"
                f"{news_text}"
            )
            
            await self.telegram_notifier(
                text=msg,
                chat_id=settings.TELEGRAM_ALLOWED_CHAT_ID
            )
            logger.info("Sent daily briefing.")
        except Exception as e:
            logger.error(f"Failed to send daily briefing: {e}")

    async def execute_system_backup(self):
        try:
            from scripts.backup_system import run_backup
            manifest = run_backup()
            logger.info(f"Automated daily backup created: {manifest.get('archive_filename')}")
        except Exception as e:
            logger.error(f"Automated backup job failed: {e}")

agent_scheduler = AgentScheduler()
