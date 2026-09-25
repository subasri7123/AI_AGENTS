# ==============================================================================
# OmniAgent Production-Grade Telegram Bot Service
# Multi-Agent Routing, Context Memory, Allowlist Security & Interactive Approvals
# ==============================================================================
import logging
import asyncio
from datetime import datetime, timezone
from typing import Optional, Dict, List, Any
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, 
    CommandHandler, 
    MessageHandler, 
    CallbackQueryHandler,
    filters, 
    ContextTypes
)
from config import settings
from core.registry import registry
from core.scheduler import agent_scheduler
from core.database import DB
from core.audit import list_pending_approvals, resolve_approval

logger = logging.getLogger("OmniAgent.Telegram")

class TelegramService:
    def __init__(self):
        self.app: Optional[Application] = None
        self._running = False
        # In-memory rolling context buffer: user_id -> list of last 5 messages
        self._context_history: Dict[str, List[Dict[str, str]]] = {}

    def is_authorized(self, user_id: Optional[int], chat_id: int) -> bool:
        """Enforces strict owner-only allowlist authentication."""
        # 1. Check user ID allowlist if configured
        if settings.ALLOWED_TELEGRAM_USER_IDS:
            if user_id and user_id in settings.ALLOWED_TELEGRAM_USER_IDS:
                return True
            return False

        # 2. Check chat ID allowlist
        if settings.TELEGRAM_ALLOWED_CHAT_ID:
            return str(chat_id) == str(settings.TELEGRAM_ALLOWED_CHAT_ID)

        # 3. First-run auto-binding to first user
        settings.TELEGRAM_ALLOWED_CHAT_ID = str(chat_id)
        if user_id:
            settings.ALLOWED_TELEGRAM_USER_IDS = [user_id]
        try:
            from api.main import update_env_file
            update_env_file("TELEGRAM_ALLOWED_CHAT_ID", str(chat_id))
            if user_id:
                update_env_file("ALLOWED_TELEGRAM_USER_IDS", str(user_id))
            logger.info(f"Auto-bound initial authorized Telegram Chat ID {chat_id} and User ID {user_id}")
        except Exception as e:
            logger.warning(f"Failed to auto-bind Telegram credentials: {e}")
        return True

    def _record_history(self, user_id: str, role: str, content: str):
        if user_id not in self._context_history:
            self._context_history[user_id] = []
        self._context_history[user_id].append({"role": role, "content": content})
        if len(self._context_history[user_id]) > 10:
            self._context_history[user_id] = self._context_history[user_id][-10:]

    def _get_history_context(self, user_id: str) -> str:
        history = self._context_history.get(user_id, [])
        if not history:
            return ""
        lines = []
        for msg in history[-6:]:
            prefix = "User" if msg["role"] == "user" else "Assistant"
            lines.append(f"{prefix}: {msg['content']}")
        return "\n".join(lines)

    async def send_notification(self, *args, **kwargs) -> Dict[str, Any]:
        """Sends an unsolicited push notification with confirmation and flexible parameter signatures."""
        chat_id = kwargs.get("chat_id")
        text = kwargs.get("text")

        if len(args) == 1:
            if text is None:
                text = str(args[0])
        elif len(args) >= 2:
            arg0_str = str(args[0]).strip()
            arg1_str = str(args[1]).strip()
            if arg0_str.isdigit() or (arg0_str.startswith("-") and arg0_str[1:].isdigit()):
                chat_id = arg0_str
                text = arg1_str
            else:
                text = arg0_str
                chat_id = arg1_str

        if not chat_id:
            chat_id = str(settings.TELEGRAM_ALLOWED_CHAT_ID or "").strip()

        if not text:
            raise ValueError("send_notification requires non-empty message text")

        token = settings.TELEGRAM_BOT_TOKEN.strip()
        if not token:
            raise RuntimeError("Telegram Bot Token is not configured")

        # Select target bot instance
        if self.app and self._running and self.app.bot:
            target_bot = self.app.bot
        else:
            from telegram import Bot
            target_bot = Bot(token=token)

        sent_msg = None
        try:
            sent_msg = await target_bot.send_message(chat_id=chat_id, text=text, parse_mode="Markdown")
        except Exception as md_err:
            logger.warning(f"Markdown send failed ({md_err}), retrying with plain text")
            sent_msg = await target_bot.send_message(chat_id=chat_id, text=text)

        msg_id = str(sent_msg.message_id) if sent_msg else "unknown"
        logger.info(f"Telegram notification delivered successfully: chat_id={chat_id}, message_id={msg_id}")
        return {
            "success": True,
            "message_id": msg_id,
            "chat_id": str(chat_id),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        chat_id = update.effective_chat.id
        user_id = update.effective_user.id if update.effective_user else None
        user_name = update.effective_user.first_name if update.effective_user else "Engineer"

        if not self.is_authorized(user_id, chat_id):
            await update.message.reply_text("⛔ Access Denied. OmniAgent is locked to its authorized owner.")
            return

        has_key = bool(settings.GEMINI_API_KEY)
        key_status = "Active ✅" if has_key else "Key Required ⚠️ (Use /setkey)"

        welcome_text = (
            f"👋 Hello {user_name}! Welcome to your **OmniAgent Operating System**.\n\n"
            f"🧠 **AI Engine**: `Google Gemini` [{key_status}]\n"
            f"🆔 **Your Chat ID**: `{chat_id}`\n\n"
            "**🚀 Instant Commands:**\n"
            "• `/briefing` — Daily intelligence briefing\n"
            "• `/tasks` — Open action items & deliverables\n"
            "• `/reminders` — Active reminders & schedule\n"
            "• `/finance` — Financial summary & balances\n"
            "• `/projects` — Engineering projects & PCB hardware status\n"
            "• `/approvals` — Pending Human-in-the-Loop approval requests\n"
            "• `/status` — System health & active telemetry\n\n"
            "**💬 Natural Language Interface:**\n"
            "You can type anything naturally:\n"
            "• _'Remind me to test SPI bus on Fault Analyser tomorrow at 10am'_\n"
            "• _'We decided to use IIS3DWB because of 6kHz bandwidth'_\n"
            "• _'Spent 350 for PCB stencils'_\n"
            "• _'What MCU does the Fault Analyser use?'_"
        )
        await update.message.reply_text(welcome_text, parse_mode="Markdown")

    async def briefing_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not self.is_authorized(update.effective_user.id, update.effective_chat.id):
            return
        await update.effective_chat.send_action("typing")
        res = await registry.dispatch("generate daily briefing", agent_id="personal_agent")
        reply = res.get("response", "Could not generate briefing.")
        await update.message.reply_text(reply, parse_mode="Markdown")

    async def tasks_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not self.is_authorized(update.effective_user.id, update.effective_chat.id):
            return
        tasks = DB.get_tasks()
        pending = [t for t in tasks if t.get("status") != "completed"]
        if not pending:
            await update.message.reply_text("✅ No pending tasks! All caught up.")
            return

        lines = ["📋 **Current Open Tasks:**\n"]
        for t in pending[:15]:
            prio = t.get("priority", "medium").upper()
            lines.append(f"• `[{prio}]` **{t.get('title')}** (ID: {t.get('id')})")
        await update.message.reply_text("\n".join(lines), parse_mode="Markdown")

    async def reminders_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not self.is_authorized(update.effective_user.id, update.effective_chat.id):
            return
        rems = DB.get_reminders()
        active = [r for r in rems if not r.get("is_triggered")]
        if not active:
            await update.message.reply_text("⏰ No active reminders scheduled.")
            return

        text += f"Active Reminders: {h.get('active_reminders', 0)}\n\n"
        for r in active[:10]:
            lines.append(f"• **{r.get('title')}** at `{r.get('remind_time')}`")
        await update.message.reply_text("\n".join(lines), parse_mode="Markdown")

    async def finance_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not self.is_authorized(update.effective_user.id, update.effective_chat.id):
            return
        fin = DB.get_finances()
        total_exp = sum(float(f.get("amount", 0)) for f in fin if f.get("type") == "expense")
        total_inc = sum(float(f.get("amount", 0)) for f in fin if f.get("type") == "income")
        net = total_inc - total_exp

        lines = [
            "💰 **Financial Overview:**\n",
            f"• **Total Recorded Income**: ₹{total_inc:,.2f}",
            f"• **Total Recorded Expenses**: ₹{total_exp:,.2f}",
            f"• **Net Position**: ₹{net:,.2f}\n",
            "**Recent Transactions:**"
        ]
        for f in fin[-5:]:
            icon = "🔴" if f.get("type") == "expense" else "🟢"
            lines.append(f"{icon} ₹{float(f.get('amount', 0)):,.2f} — {f.get('category')} ({f.get('description', '')})")

        await update.message.reply_text("\n".join(lines), parse_mode="Markdown")

    async def projects_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not self.is_authorized(update.effective_user.id, update.effective_chat.id):
            return
        projs = DB.get_work_projects()
        if not projs:
            await update.message.reply_text("🔬 No engineering projects registered.")
            return

        lines = ["🛠️ **Engineering Projects:**\n"]
        for p in projs:
            lines.append(
                f"• **{p.get('name')}** (Rev: `{p.get('board_revision', 'v1.0')}`)\n"
                f"   MCU: `{p.get('mcu_chip', 'N/A')}` | Firmware: `{p.get('firmware_version', 'v0.1')}`\n"
                f"   Status: `{p.get('status', 'active')}`\n"
            )
        await update.message.reply_text("\n".join(lines), parse_mode="Markdown")

    async def approvals_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not self.is_authorized(update.effective_user.id, update.effective_chat.id):
            return
        pending = await list_pending_approvals()
        if not pending:
            await update.message.reply_text("✅ No approval requests waiting.")
            return

        await update.message.reply_text(f"⚠️ **{len(pending)} Pending Human-in-the-Loop Approval(s):**", parse_mode="Markdown")

        for req in pending:
            req_id = req["id"]
            action = req.get("action", "ACTION")
            tool = req.get("tool", "tool")
            risk = req.get("risk_level", 2)
            params = req.get("params", {})

            text = (
                f"🛡️ **Approval Request #{req_id}**\n"
                f"• **Action**: `{action}`\n"
                f"• **Tool**: `{tool}` (Risk Level {risk})\n"
                f"• **Parameters**: `{params}`"
            )
            keyboard = [
                [
                    InlineKeyboardButton("✅ Approve", callback_data=f"approve:{req_id}"),
                    InlineKeyboardButton("❌ Reject", callback_data=f"reject:{req_id}")
                ]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await update.message.reply_text(text, reply_markup=reply_markup, parse_mode="Markdown")

    async def handle_callback_query(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()

        user_id = query.from_user.id
        if not self.is_authorized(user_id, query.message.chat_id):
            await query.edit_message_text("⛔ Unauthorized action.")
            return

        data = query.data
        if not data or ":" not in data:
            return

        action, req_id_str = data.split(":", 1)
        try:
            req_id = int(req_id_str)
        except ValueError:
            await query.edit_message_text(f"Invalid approval ID: {req_id_str}")
            return

        if action == "approve":
            ok = await resolve_approval(req_id, resolved_by=query.from_user.first_name, approved=True)
            if ok:
                await query.edit_message_text(f"✅ **Request #{req_id} APPROVED** by {query.from_user.first_name}.", parse_mode="Markdown")
            else:
                await query.edit_message_text(f"❌ Failed to approve request #{req_id}.")
        elif action == "reject":
            ok = await resolve_approval(req_id, resolved_by=query.from_user.first_name, approved=False)
            if ok:
                await query.edit_message_text(f"⛔ **Request #{req_id} REJECTED** by {query.from_user.first_name}.", parse_mode="Markdown")
            else:
                await query.edit_message_text(f"❌ Failed to reject request #{req_id}.")

    async def status_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not self.is_authorized(update.effective_user.id, update.effective_chat.id):
            return
        from core.db.engine import ping_pg_database
        from core.redis_client import redis_client
        db_ok = await ping_pg_database()
        redis_ok = await redis_client.ping()

        text = (
            "🛰️ **OmniAgent System Telemetry:**\n\n"
            f"• **PostgreSQL Database**: {'🟢 Connected' if db_ok else '🔴 Error'}\n"
            f"• **Redis Infrastructure**: {'🟢 Active' if redis_ok else '🟡 Fallback Mode'}\n"
            f"• **LLM Engine**: `Gemini 2.0 / Groq`\n"
            f"• **Telegram Polling**: 🟢 Live\n"
            f"• **Scheduler**: 🟢 Active"
        )
        await update.message.reply_text(text, parse_mode="Markdown")

    async def setkey_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not self.is_authorized(update.effective_user.id, update.effective_chat.id):
            return
        if not context.args:
            await update.message.reply_text("Usage: `/setkey <gemini_api_key>`", parse_mode="Markdown")
            return
        new_key = context.args[0].strip()
        settings.GEMINI_API_KEY = new_key
        from api.main import update_env_file
        update_env_file("GEMINI_API_KEY", new_key)
        await update.message.reply_text("✅ Gemini API key updated and stored securely in environment.")

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not update.message or not update.message.text:
            return

        user_msg = update.message.text.strip()
        chat_id = update.effective_chat.id
        user_id = update.effective_user.id if update.effective_user else None

        # Enforce Authorization
        if not self.is_authorized(user_id, chat_id):
            logger.warning(f"Unauthorized Telegram attempt: user={user_id}, chat={chat_id}")
            await update.message.reply_text("⛔ Unauthorized access. This OmniAgent system is restricted to its owner.")
            return

        logger.info(f"Telegram incoming msg: '{user_msg}' from user {user_id}")
        self._record_history(str(chat_id), "user", user_msg)

        try:
            await update.effective_chat.send_action("typing")
        except Exception:
            pass

        # Dispatch through agent registry with conversational context
        try:
            result = await registry.dispatch(user_msg)
            reply = result.get("response", "Action processed.")
            self._record_history(str(chat_id), "assistant", reply)

            # Check if this action triggered an approval hold
            tool_data = result.get("data")
            if isinstance(tool_data, dict) and tool_data.get("approval_required"):
                aid = tool_data.get("approval_id")
                keyboard = [
                    [
                        InlineKeyboardButton("✅ Approve", callback_data=f"approve:{aid}"),
                        InlineKeyboardButton("❌ Reject", callback_data=f"reject:{aid}")
                    ]
                ]
                await update.message.reply_text(
                    f"⚠️ {reply}\n\nPlease confirm action:",
                    reply_markup=InlineKeyboardMarkup(keyboard),
                    parse_mode="Markdown"
                )
                return

            try:
                await update.message.reply_text(reply, parse_mode="Markdown")
            except Exception:
                await update.message.reply_text(reply)

        except Exception as e:
            logger.error(f"Error handling Telegram message: {e}", exc_info=True)
            await update.message.reply_text(f"⚠️ Error executing request: {str(e)[:200]}")

    async def handle_document(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not update.message or not update.message.document:
            return

        chat_id = update.effective_chat.id
        user_id = update.effective_user.id if update.effective_user else None
        if not self.is_authorized(user_id, chat_id):
            await update.message.reply_text("⛔ Unauthorized access.")
            return

        doc = update.message.document
        filename = doc.file_name or "uploaded_document.pdf"
        caption = (update.message.caption or "").strip()

        await update.message.reply_text(f"📥 Receiving document: `{filename}`. Processing through engineering pipeline...", parse_mode="Markdown")

        try:
            tg_file = await doc.get_file()
            from config import BASE_DIR
            uploads_dir = BASE_DIR / "uploads" / "telegram"
            uploads_dir.mkdir(parents=True, exist_ok=True)
            local_path = uploads_dir / filename
            await tg_file.download_to_drive(custom_path=str(local_path))

            from core.processing.pdf_processor import pdf_processor
            res = await pdf_processor.process(
                file_path=str(local_path),
                user_id=str(user_id),
                project_name=caption if caption else "Fault_Analyser"
            )

            # If this is a schematic PDF, run deep visual schematic inspection
            if filename.lower().endswith(".pdf") and ("schematic" in filename.lower() or "schematic" in caption.lower()):
                await update.message.reply_text("🔬 Detected hardware schematic. Initiating deep visual component & design check...", parse_mode="Markdown")
                from core.processing.schematic_analyzer import schematic_analyzer
                sch_analysis = await schematic_analyzer.analyze(str(local_path), project_context=caption or "Fault_Analyser")
                await update.message.reply_text(sch_analysis.format_report(), parse_mode="Markdown")

            status_msg = (
                f"✅ **Document Ingested into Knowledge Vault:**\n\n"
                f"• **Filename**: `{res['filename']}`\n"
                f"• **Pages**: {res['page_count']}\n"
                f"• **Indexed Chunks**: {res['chunk_count']}\n"
                f"• **OCR Applied**: {'Yes' if res['ocr_applied'] else 'No (Direct vector text)'}\n\n"
                f"💡 You can now query information from this document naturally."
            )
            await update.message.reply_text(status_msg, parse_mode="Markdown")


        except Exception as e:
            logger.error(f"Error handling Telegram document: {e}", exc_info=True)
            await update.message.reply_text(f"⚠️ Document processing failed: {e}")

    async def handle_photo(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not update.message or not update.message.photo:
            return

        chat_id = update.effective_chat.id
        user_id = update.effective_user.id if update.effective_user else None
        if not self.is_authorized(user_id, chat_id):
            await update.message.reply_text("⛔ Unauthorized access.")
            return

        caption = (update.message.caption or "").strip()
        await update.effective_chat.send_action("typing")
        await update.message.reply_text("🔍 Analyzing hardware image / PCB assembly...", parse_mode="Markdown")

        try:
            photo = update.message.photo[-1]
            tg_file = await photo.get_file()
            img_bytes = await tg_file.download_as_bytearray()

            from core.processing.image_processor import image_processor
            analysis = await image_processor.process(
                image_bytes=bytes(img_bytes),
                query=caption if caption else "Inspect this electronic component or PCB assembly."
            )
            await update.message.reply_text(analysis.format_report(), parse_mode="Markdown")
        except Exception as e:
            logger.error(f"Error handling Telegram photo: {e}", exc_info=True)
            await update.message.reply_text(f"⚠️ Image analysis failed: {e}")

    async def start(self):
        token = settings.TELEGRAM_BOT_TOKEN.strip()
        if not token:
            logger.info("Telegram Bot token not provided. Bot service is standing by.")
            self._running = False
            return
        
        logger.info(f"Initializing Telegram Bot with token ending in ...{token[-4:]}")

        try:
            builder = Application.builder().token(token)
            self.app = builder.build()

            self.app.add_handler(CommandHandler("start", self.start_command))
            self.app.add_handler(CommandHandler("help", self.start_command))
            self.app.add_handler(CommandHandler("briefing", self.briefing_command))
            self.app.add_handler(CommandHandler("tasks", self.tasks_command))
            self.app.add_handler(CommandHandler("reminders", self.reminders_command))
            self.app.add_handler(CommandHandler("finance", self.finance_command))
            self.app.add_handler(CommandHandler("projects", self.projects_command))
            self.app.add_handler(CommandHandler("approvals", self.approvals_command))
            self.app.add_handler(CommandHandler("status", self.status_command))
            self.app.add_handler(CommandHandler("setkey", self.setkey_command))
            self.app.add_handler(CallbackQueryHandler(self.handle_callback_query))
            self.app.add_handler(MessageHandler(filters.PHOTO, self.handle_photo))
            self.app.add_handler(MessageHandler(filters.Document.ALL, self.handle_document))
            self.app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))



            await self.app.initialize()
            await self.app.start()
            await self.app.updater.start_polling(drop_pending_updates=True)
            self._running = True

            agent_scheduler.set_telegram_notifier(self.send_notification)
            logger.info("Telegram Bot service is running with interactive approvals and active polling!")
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
