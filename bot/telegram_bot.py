import logging
import asyncio
from typing import Optional
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from config import settings
from core.registry import registry
from core.scheduler import agent_scheduler

logger = logging.getLogger("OmniAgent.Telegram")

class TelegramService:
    def __init__(self):
        self.app: Optional[Application] = None
        self._running = False

    async def send_notification(self, chat_id: str, text: str):
        if self.app and self._running:
            try:
                await self.app.bot.send_message(chat_id=chat_id, text=text, parse_mode="Markdown")
            except Exception as e:
                try:
                    await self.app.bot.send_message(chat_id=chat_id, text=text)
                except Exception as ex:
                    logger.error(f"Error sending telegram message: {ex}")

    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        chat_id = update.effective_chat.id
        user_name = update.effective_user.first_name
        welcome_text = (
            f"👋 Hello {user_name}! I am your OmniAgent Personal & Work AI Assistant.\n\n"
            f"Your Chat ID is: `{chat_id}`\n\n"
            "I am connected to your server 24/7. You can message me anytime for:\n\n"
            "🛠️ **Work & Engineering**:\n"
            "• `Fetch datasheet for ESP32`\n"
            "• `Log firmware: FreeRTOS ADC sampling completed`\n"
            "• `Log pcb: Verified 3.3V power rails`\n"
            "• `Show work status`\n\n"
            "👤 **Personal Management**:\n"
            "• 💰 `Spent 450 on lunch` | `Show my finances`\n"
            "• 📈 `Log 4 hours productive work` | `Log 1.5 hrs screen time`\n"
            "• 💧 `Drank 500ml water` | `Log 45 min workout`\n"
            "• 📋 `Add task: Complete handover document`\n"
            "• ⏰ `Remind me in 30 minutes to call client`\n"
            "• ☀️ `/briefing`"
        )
        await update.message.reply_text(welcome_text, parse_mode="Markdown")

    async def briefing_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        res = await registry.dispatch("briefing", agent_id="personal_agent")
        await update.message.reply_text(res.get("response", "No briefing available."), parse_mode="Markdown")

    async def tasks_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        res = await registry.dispatch("list tasks", agent_id="personal_agent")
        await update.message.reply_text(res.get("response", "No tasks found."), parse_mode="Markdown")

    async def work_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        res = await registry.dispatch("show work status", agent_id="work_agent")
        await update.message.reply_text(res.get("response", "No work projects found."), parse_mode="Markdown")

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not update.message or not update.message.text:
            return
            
        user_msg = update.message.text
        logger.info(f"Telegram incoming msg: {user_msg}")
        
        try:
            await update.effective_chat.send_action("typing")
        except Exception:
            pass
        
        # Dispatch with smart auto-routing (Work vs Personal)
        result = await registry.dispatch(user_msg)
        reply = result.get("response", "Done.")
        
        try:
            await update.message.reply_text(reply, parse_mode="Markdown")
        except Exception:
            await update.message.reply_text(reply)

    async def start(self):
        token = settings.TELEGRAM_BOT_TOKEN.strip()
        if not token:
            logger.info("Telegram Bot token not provided. Bot service is standing by.")
            self._running = False
            return

        try:
            builder = Application.builder().token(token)
            self.app = builder.build()

            self.app.add_handler(CommandHandler("start", self.start_command))
            self.app.add_handler(CommandHandler("help", self.start_command))
            self.app.add_handler(CommandHandler("briefing", self.briefing_command))
            self.app.add_handler(CommandHandler("tasks", self.tasks_command))
            self.app.add_handler(CommandHandler("work", self.work_command))
            self.app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))

            await self.app.initialize()
            await self.app.start()
            await self.app.updater.start_polling(drop_pending_updates=True)
            self._running = True
            
            agent_scheduler.set_telegram_notifier(self.send_notification)
            logger.info("Telegram Bot service is running and actively polling!")
        except Exception as e:
            logger.error(f"Failed to start Telegram Bot: {e}")
            self._running = False

    async def stop(self):
        if self.app and self._running:
            try:
                await self.app.updater.stop()
                await self.app.stop()
                await self.app.shutdown()
            except Exception as e:
                logger.error(f"Error stopping Telegram Bot: {e}")
            self._running = False
            logger.info("Telegram Bot stopped.")

    async def restart(self):
        await self.stop()
        await self.start()

telegram_service = TelegramService()
