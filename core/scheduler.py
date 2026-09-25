# ==============================================================================
# OmniAgent Durable Scheduler & Reminder Engine
# Recovers pending jobs across restarts with idempotency & retry safeguards
# ==============================================================================
import logging
from datetime import datetime, timezone
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from core.database import DB
from config import settings
from core.redis_client import redis_client

logger = logging.getLogger("OmniAgent.Scheduler")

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
            now_iso = datetime.now().isoformat()
            active_reminders = DB.get_reminders(status="active")
            for rem in active_reminders:
                if rem["remind_time"] <= now_iso:
                    # Idempotency lock check via Redis / memory to prevent duplicate triggers
                    lock_key = f"lock:reminder:{rem['id']}"
                    already_locked = await redis_client.get(lock_key)
                    if already_locked:
                        continue
                    await redis_client.set(lock_key, "1", expire_seconds=300)

                    logger.info(f"Triggering reminder #{rem['id']}: {rem['title']}")
                    DB.mark_reminder_triggered(rem["id"])
                    
                    # Log activity
                    DB.add_activity("reminder_triggered", f"Reminder alert: {rem['title']}", notes=f"Triggered at {now_iso}")
                    
                    # Send telegram alert if available
                    if self.telegram_notifier and settings.TELEGRAM_ALLOWED_CHAT_ID:
                        msg = f"⏰ *Reminder Alert*\n\n{rem['title']}\n\n_Scheduled for: {rem['remind_time']}_"
                        try:
                            await self.telegram_notifier(settings.TELEGRAM_ALLOWED_CHAT_ID, msg)
                        except Exception as e:
                            logger.error(f"Failed to send Telegram reminder: {e}")
        except Exception as e:
            logger.error(f"Error checking reminders: {e}")


    async def check_news_intelligence(self):
        try:
            from core.integrations.news_service import news_service
            critical = await news_service.check_critical_alerts()
            if critical and self.telegram_notifier:
                for item in critical:
                    msg = (
                        f"🚨 *CRITICAL INTELLIGENCE ALERT*\n\n"
                        f"*{item['title']}*\n\n"
                        f"{item['summary']}\n"
                        f"🔗 [Read More]({item['url']})"
                    )
                    await self.telegram_notifier(msg)
        except Exception as e:
            logger.warning(f"Error checking news intelligence in scheduler: {e}")

    async def execute_system_backup(self):
        try:
            from scripts.backup_system import run_backup
            manifest = run_backup()
            logger.info(f"Automated daily backup created: {manifest.get('archive_filename')}")
        except Exception as e:
            logger.error(f"Automated backup job failed: {e}")

agent_scheduler = AgentScheduler()
