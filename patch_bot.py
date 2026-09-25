import re

with open('/home/ubuntu/personal-ai-agent/bot/telegram_bot.py', 'r') as f:
    content = f.read()

health_method = '''    async def health_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not self.is_authorized(update.effective_user.id, update.effective_chat.id):
            return
        
        try:
            from api.main import health
            h = await health()
        except ImportError:
            import httpx
            async with httpx.AsyncClient() as client:
                resp = await client.get("http://localhost:8000/api/health")
                h = resp.json()

        def s(st):
            return "✅" if st in ("healthy", "ok", "configured") else ("⚠️" if st in ("not_configured", "not_run", "degraded") else "🔴")

        ss = h.get("subsystems", {})
        
        db = ss.get("database", {})
        db_type = db.get("type", "sqlite")
        db_size = db.get("size_mb", 0)
        
        red = ss.get("redis", {})
        sch = ss.get("scheduler", {})
        sch_jobs = sch.get("active_jobs", 0)
        
        tg = ss.get("telegram", {})
        em = ss.get("email", {})
        nw = ss.get("news", {})
        nw_count = nw.get("feed_count", 0)
        
        llm = ss.get("llm", {})
        llm_prov = llm.get("provider", "")
        
        s3 = ss.get("storage", {})
        s3_conf = s3.get("s3_configured", False)
        
        bk = ss.get("backup", {})
        
        text = "🔵 OMNIAGENT HEALTH\n\n"
        text += f"{s(ss.get('api', {}).get('status', ''))} API: {ss.get('api', {}).get('status', '').upper()}\n"
        text += f"{s(db.get('status', ''))} Database: {db.get('status', '').upper()} ({db_type}, {db_size} MB)\n"
        text += f"{s(red.get('status', ''))} Redis: {red.get('status', '').upper()}\n"
        text += f"{s(sch.get('status', ''))} Scheduler: {sch.get('status', '').upper()} ({sch_jobs} jobs active)\n"
        text += f"{'✅' if tg.get('polling') else s(tg.get('status', ''))} Telegram: {'POLLING' if tg.get('polling') else tg.get('status', '').upper()}\n"
        text += f"{s(em.get('status', ''))} Email: {em.get('status', '').upper().replace('_', ' ')}\n"
        text += f"{s(nw.get('status', ''))} News: {'LIVE' if nw.get('status') == 'healthy' else nw.get('status', '').upper()} ({nw_count} feeds)\n"
        text += f"{s(llm.get('status', ''))} LLM: {llm.get('status', '').upper()} ({llm_prov})\n"
        text += f"{'✅' if s3_conf else '⚠️'} S3: {'CONFIGURED' if s3_conf else 'NOT CONFIGURED'}\n"
        text += f"{s(bk.get('status', ''))} Backup: {bk.get('status', '').upper().replace('_', ' ')}\n\n"
        
        text += f"Pending Approvals: {h.get('pending_approvals', 0)}\n"
        text += f"Dead Letter Jobs: {h.get('dead_letter_jobs', 0)}\n"
        text += f"Active Reminders: {h.get('active_reminders', 0)}\n\n"
        
        dt_str = h.get('timestamp', '')[:19].replace('T', ' ')
        text += f"📅 {dt_str} UTC"
        
        await update.message.reply_text(text)

    async def status_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):'''

content = content.replace('    async def status_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):', health_method)

handler_str = '            self.app.add_handler(CommandHandler("health", self.health_command))\n            self.app.add_handler(CommandHandler("status", self.status_command))'

content = content.replace('            self.app.add_handler(CommandHandler("status", self.status_command))', handler_str)

with open('/home/ubuntu/personal-ai-agent/bot/telegram_bot.py', 'w') as f:
    f.write(content)
