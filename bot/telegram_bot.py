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
        has_key = bool(settings.GEMINI_API_KEY)
        key_status = "Active ✅" if has_key else "Key Required ⚠️ (Use /setkey)"

        welcome_text = (
            f"👋 Hello {user_name}! Welcome to your **OmniAgent Operating System**.\n\n"
            f"🧠 **AI Engine**: `Google Gemini (gemini-2.0-flash)` [{key_status}]\n"
            f"🆔 **Your Chat ID**: `{chat_id}`\n\n"
            "**🛠️ Hardware & Engineering:**\n"
            "• `Fetch datasheet for ESP32`\n"
            "• `Log firmware: Configured I2C DMA buffers for INA219`\n"
            "• `Log pcb: Verified differential impedance on CAN bus`\n"
            "• `Show work status`\n\n"
            "**👤 Personal Management:**\n"
            "• 💰 `Spent 450 on lunch` | `Show finances`\n"
            "• 📈 `Log 5 hours productive focus` | `Log 1.5 hrs screen time`\n"
            "• 💧 `Drank 500ml water` | `Slept 7.5 hours`\n"
            "• 📋 `Add task: Complete handover document`\n"
            "• ☀️ `/briefing` | `/status` | `/setkey <api_key>`"
        )
        await update.message.reply_text(welcome_text, parse_mode="Markdown")

    async def status_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        has_key = bool(settings.GEMINI_API_KEY)
        status_text = (
            "📊 **OmniAgent System Telemetry**\n\n"
            f"• **Active AI Engine**: `Google Gemini`\n"
            f"• **Model**: `{settings.GEMINI_MODEL}`\n"
            f"• **API Key**: `{'Configured ✅' if has_key else 'Missing ⚠️ (Set with /setkey)'}`\n"
            f"• **Agents Online**: `Personal Lifecycle Agent`, `Work & Engineering Agent`\n"
            f"• **Instance**: AWS EC2 Cloud\n"
            "• **Status**: 🟢 24/7 Live"
        )
        await update.message.reply_text(status_text, parse_mode="Markdown")

    async def model_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        has_key = bool(settings.GEMINI_API_KEY)
        text = (
            "🤖 **AI Model Configuration**\n\n"
            f"• Provider: **Google Gemini**\n"
            f"• Model: `{settings.GEMINI_MODEL}`\n"
            f"• Key Status: `{'Configured ✅' if has_key else 'Missing ⚠️'}`\n\n"
            "To update your Gemini key at any time:\n"
            "`/setkey <your_gemini_api_key>`\n\n"
            "Get a free API key at: https://aistudio.google.com/app/apikey"
        )
        await update.message.reply_text(text, parse_mode="Markdown")

    async def setkey_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not context.args:
            await update.message.reply_text(
                "ℹ️ **How to configure your Gemini API Key**:\n\n"
                "Send: `/setkey <your_gemini_api_key>`\n\n"
                "Example:\n`/setkey AIzaSyD...`\n\n"
                "Get your free key in 30 seconds at:\nhttps://aistudio.google.com/app/apikey",
                parse_mode="Markdown"
            )
            return

        key = context.args[0].strip()
        if len(key) < 10:
            await update.message.reply_text("❌ The provided key seems too short. Please verify and retry.")
            return

        settings.GEMINI_API_KEY = key
        settings.DEFAULT_LLM_PROVIDER = "gemini"

        # Persist to .env file
        try:
            from api.main import update_env_file
            update_env_file("GEMINI_API_KEY", key)
            update_env_file("DEFAULT_LLM_PROVIDER", "gemini")
        except Exception as e:
            logger.warning(f"Failed to update .env: {e}")

        await update.message.reply_text(
            "✅ **Google Gemini Engine Activated!**\n\n"
            f"• Engine: **Google Gemini**\n"
            f"• Model: `{settings.GEMINI_MODEL}`\n\n"
            "You can now send any questions, engineering requests, or tasks!",
            parse_mode="Markdown"
        )

    async def briefing_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        res = await registry.dispatch("briefing", agent_id="personal_agent")
        await update.message.reply_text(res.get("response", "No briefing available."), parse_mode="Markdown")

    async def tasks_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        res = await registry.dispatch("list tasks", agent_id="personal_agent")
        await update.message.reply_text(res.get("response", "No tasks found."), parse_mode="Markdown")


    async def approve_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not context.args:
            await update.message.reply_text("Usage: ", parse_mode="Markdown")
            return
        req_id = context.args[0].strip()
        from core.approvals import approval_manager
        res = await approval_manager.approve(req_id)
        if res.get("success"):
            await update.message.reply_text(f"✅ Request `{req_id}` **APPROVED & EXECUTED**.", parse_mode="Markdown")
        else:
            await update.message.reply_text(f"❌ {res.get('message')}")

    async def reject_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not context.args:
            await update.message.reply_text("Usage: ", parse_mode="Markdown")
            return
        req_id = context.args[0].strip()
        from core.approvals import approval_manager
        res = approval_manager.reject(req_id)
        if res.get("success"):
            await update.message.reply_text(f"⛔ Request `{req_id}` **REJECTED & CANCELLED**.", parse_mode="Markdown")
        else:
            await update.message.reply_text(f"❌ {res.get('message')}")

    async def react_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not context.args:
            await update.message.reply_text("Usage: ", parse_mode="Markdown")
            return
        prompt = " ".join(context.args)
        from core.react_agent import react_agent
        res = await react_agent.execute_step(prompt, user_id=str(update.effective_chat.id))
        await update.message.reply_text(res.get("response", "Done."))

    async def work_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        res = await registry.dispatch("show work status", agent_id="work_agent")
        await update.message.reply_text(res.get("response", "No work projects found."), parse_mode="Markdown")

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not update.message or not update.message.text:
            return
            
        user_msg = update.message.text
        chat_id_str = str(update.effective_chat.id)
        
        # Security: Telegram User Whitelist Enforcement
        if settings.TELEGRAM_ALLOWED_CHAT_ID:
            if chat_id_str != str(settings.TELEGRAM_ALLOWED_CHAT_ID):
                logger.warning(f"Unauthorized Telegram access from chat_id {chat_id_str}")
                await update.message.reply_text("⛔ Unauthorized access. This OmniAgent system is restricted to its owner.")
                return
        else:
            # Auto-bind initial chat to owner
            settings.TELEGRAM_ALLOWED_CHAT_ID = chat_id_str
            try:
                from api.main import update_env_file
                update_env_file("TELEGRAM_ALLOWED_CHAT_ID", chat_id_str)
                logger.info(f"Auto-bound initial authorized Telegram Chat ID: {chat_id_str}")
            except Exception as e:
                logger.warning(f"Failed to auto-bind Telegram Chat ID: {e}")

        logger.info(f"Telegram incoming msg: {user_msg}")
        
        try:
            await update.effective_chat.send_action("typing")
        except Exception:
            pass
        
        # Dispatch to agent registry with Gemini backend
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
            self.app.add_handler(CommandHandler("status", self.status_command))
            self.app.add_handler(CommandHandler("model", self.model_command))
            self.app.add_handler(CommandHandler("setkey", self.setkey_command))
            self.app.add_handler(CommandHandler("briefing", self.briefing_command))
            self.app.add_handler(CommandHandler("tasks", self.tasks_command))
            self.app.add_handler(CommandHandler("work", self.work_command))
            self.app.add_handler(CommandHandler("approve", self.approve_command))
            self.app.add_handler(CommandHandler("reject", self.reject_command))
            self.app.add_handler(CommandHandler("react", self.react_command))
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
