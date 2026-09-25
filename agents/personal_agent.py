from zoneinfo import ZoneInfo
import re
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from core.base_agent import BaseAgent
from core.database import DB
from core.llm_adapter import LLMAdapter
from config import settings

logger = logging.getLogger("OmniAgent.PersonalAgent")

def parse_clock_time(time_str: str, ref_dt: datetime, force_tomorrow: bool = False) -> Optional[datetime]:
    """Parses natural time expressions like '4pm', '4:30 pm', '16:00' into a datetime."""
    m = re.match(r"^(\d{1,2})(?::(\d{2}))?\s*(am|pm)?$", time_str.strip().lower())
    if not m:
        return None
    hours = int(m.group(1))
    minutes = int(m.group(2) or 0)
    meridiem = m.group(3)
    if meridiem:
        if meridiem == "pm" and hours < 12:
            hours += 12
        elif meridiem == "am" and hours == 12:
            hours = 0
    target = ref_dt.replace(hour=hours, minute=minutes, second=0, microsecond=0)
    if force_tomorrow or target <= ref_dt:
        if not force_tomorrow and (ref_dt - target).total_seconds() > 60:
            target += timedelta(days=1)
        elif force_tomorrow:
            target += timedelta(days=1)
    return target

class PersonalAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            agent_id="personal_agent",
            name="Personal Activities Agent",
            description="Manages daily schedule, to-dos, reminders, finances (income/expense), productivity, phone usage, health, and notes.",
            icon="user-check"
        )
        self.tools = {
            "add_task": self.tool_add_task,
            "list_tasks": self.tool_list_tasks,
            "complete_task": self.tool_complete_task,
            "set_reminder": self.tool_set_reminder,
            "list_reminders": self.tool_list_reminders,
            "save_note": self.tool_save_note,
            "search_notes": self.tool_search_notes,
            "add_finance": self.tool_add_finance,
            "get_finance_summary": self.tool_get_finance_summary,
            "log_productivity": self.tool_log_productivity,
            "get_productivity_summary": self.tool_get_productivity_summary,
            "log_health": self.tool_log_health,
            "add_water": self.tool_add_water,
            "get_today_health": self.tool_get_today_health,
            "get_daily_briefing": self.tool_get_daily_briefing
        }

    # Tasks & Reminders Tools
    async def tool_add_task(self, title: str, category: str = "Personal", priority: str = "medium", due_date: str = "") -> Dict[str, Any]:
        task = DB.add_task(title=title, category=category, priority=priority, due_date=due_date)
        return {"action": "add_task", "status": "success", "task": task, "message": f"Added task '{title}'"}

    async def tool_list_tasks(self, status: str = "pending") -> Dict[str, Any]:
        tasks = DB.get_tasks(status=status)
        return {"action": "list_tasks", "status": "success", "tasks": tasks, "count": len(tasks)}

    async def tool_complete_task(self, task_id: int) -> Dict[str, Any]:
        success = DB.update_task_status(task_id, "completed")
        return {"action": "complete_task", "status": "success" if success else "not_found", "task_id": task_id}

    async def tool_set_reminder(self, title: str, remind_time_iso: str, repeat: str = "none") -> Dict[str, Any]:
        reminder = DB.add_reminder(title=title, remind_time=remind_time_iso, repeat=repeat)
        return {"action": "set_reminder", "status": "success", "reminder": reminder}

    async def tool_list_reminders(self, status: str = "active") -> Dict[str, Any]:
        reminders = DB.get_reminders(status=status)
        return {"action": "list_reminders", "status": "success", "reminders": reminders}

    async def tool_save_note(self, title: str, content: str, category: str = "Personal", tags: str = "") -> Dict[str, Any]:
        note = DB.add_note(title=title, content=content, category=category, tags=tags)
        return {"action": "save_note", "status": "success", "note": note}

    async def tool_search_notes(self, query: str = "") -> Dict[str, Any]:
        notes = DB.get_notes(search=query)
        return {"action": "search_notes", "status": "success", "notes": notes}

    # Finances Tools
    async def tool_add_finance(self, trans_type: str, amount: float, category: str = "General", description: str = "") -> Dict[str, Any]:
        t = DB.add_finance(trans_type=trans_type, amount=amount, category=category, description=description)
        return {"action": "add_finance", "status": "success", "transaction": t}

    async def tool_get_finance_summary(self) -> Dict[str, Any]:
        summary = DB.get_finance_summary()
        return {"action": "finance_summary", "status": "success", "summary": summary}

    # Productivity & Screen Time Tools
    async def tool_log_productivity(self, productive_hours: float = 0.0, screen_time_hours: float = 0.0, category: str = "Focus Work", notes: str = "") -> Dict[str, Any]:
        log = DB.log_productivity(productive_hours=productive_hours, screen_time_hours=screen_time_hours, category=category, notes=notes)
        return {"action": "log_productivity", "status": "success", "log": log}

    async def tool_get_productivity_summary(self) -> Dict[str, Any]:
        summary = DB.get_productivity_summary()
        return {"action": "productivity_summary", "status": "success", "summary": summary}

    # Health Tools
    async def tool_log_health(self, water_ml: Optional[int] = None, sleep_hours: Optional[float] = None, workout_minutes: Optional[int] = None, workout_type: Optional[str] = None, steps: Optional[int] = None, mood: Optional[str] = None) -> Dict[str, Any]:
        h = DB.update_health(water_ml=water_ml, sleep_hours=sleep_hours, workout_minutes=workout_minutes, workout_type=workout_type, steps=steps, mood=mood)
        return {"action": "log_health", "status": "success", "health": h}

    async def tool_add_water(self, amount_ml: int = 250) -> Dict[str, Any]:
        h = DB.add_water(amount_ml)
        return {"action": "add_water", "status": "success", "total_water_ml": h["water_ml"]}

    async def tool_get_today_health(self) -> Dict[str, Any]:
        h = DB.get_today_health()
        return {"action": "get_health", "status": "success", "health": h}

    # Comprehensive Daily Briefing
    async def tool_get_daily_briefing(self) -> Dict[str, Any]:
        now = datetime.now()
        tasks = DB.get_tasks(status="pending")
        reminders = DB.get_reminders(status="active")
        fin = DB.get_finance_summary()
        health = DB.get_today_health()
        prod = DB.get_productivity_summary()

        high_prio = [t for t in tasks if t.get("priority") == "high"]

        briefing_text = (
            f"☀️ **Good day, {settings.USER_NAME}!**\n"
            f"_{now.strftime('%A, %B %d, %Y (%I:%M %p)')}_\n\n"
            f"📋 **Tasks**: {len(tasks)} pending ({len(high_prio)} high priority)\n"
        )
        if high_prio:
            briefing_text += f"   ⚡ Top: {', '.join(['\"' + t['title'] + '\"' for t in high_prio[:2]])}\n"

        briefing_text += f"⏰ **Reminders**: {len(reminders)} active\n\n"
        
        briefing_text += (
            f"💰 **Finances Overview**:\n"
            f"   • Income: ₹{fin['total_income']:,.2f}\n"
            f"   • Expense: ₹{fin['total_expense']:,.2f}\n"
            f"   • Net Balance: ₹{fin['net_savings']:,.2f}\n\n"
        )

        briefing_text += (
            f"📈 **Productivity & Usage**:\n"
            f"   • Total Focus Time: {prod['total_productive_hours']} hrs\n"
            f"   • Phone Screen Time: {prod['total_screen_time_hours']} hrs\n"
            f"   • Focus Ratio: {prod['productivity_ratio_pct']}%\n\n"
        )

        briefing_text += (
            f"🏃 **Today's Health**:\n"
            f"   • Water: {health['water_ml']} ml\n"
            f"   • Sleep: {health['sleep_hours']} hrs | Workout: {health['workout_minutes']} mins\n"
            f"   • Mood: {health['mood']}\n"
        )

        return {
            "action": "daily_briefing",
            "status": "success",
            "briefing": briefing_text
        }

    # Intent Parsing Engine
    def parse_natural_intents(self, text: str) -> Optional[Dict[str, Any]]:
        raw = text.strip()
        low = raw.lower()

        # 1. Daily Briefing
        if any(w in low for w in ["briefing", "daily brief", "agenda today", "what's on my plate", "morning summary", "overall summary"]):
            return {"intent": "briefing"}

        # 2. Add Expense
        exp_match = re.search(r"(?:add\s+expense|spent|expense|paid)[:\s]+(?:₹|\$|rs\.?)?\s*(\d+(?:\.\d+)?)\s*(?:for|on)?\s*(.*)", raw, re.IGNORECASE)
        if exp_match:
            amount = float(exp_match.group(1))
            desc = exp_match.group(2).strip() or "Expense"
            cat = "General"
            for c in ["food", "lunch", "dinner", "groceries", "travel", "taxi", "fuel", "tech", "bills", "shopping", "health"]:
                if c in desc.lower():
                    cat = c.capitalize()
                    break
            return {"intent": "add_finance", "type": "expense", "amount": amount, "description": desc, "category": cat}

        # 3. Add Income
        inc_match = re.search(r"(?:add\s+income|received|earned|income)[:\s]+(?:₹|\$|rs\.?)?\s*(\d+(?:\.\d+)?)\s*(?:from|for)?\s*(.*)", raw, re.IGNORECASE)
        if inc_match:
            amount = float(inc_match.group(1))
            desc = inc_match.group(2).strip() or "Income"
            cat = "Salary" if "salary" in desc.lower() else ("Freelance" if "freelance" in desc.lower() else "General")
            return {"intent": "add_finance", "type": "income", "amount": amount, "description": desc, "category": cat}

        # 4. Finance Summary
        if any(w in low for w in ["show finances", "show my finances", "spending status", "financial status", "how much have i spent", "finance overview"]):
            return {"intent": "finance_summary"}

        # 5. Screen Time / Phone usage
        screen_m1 = re.search(r"(?:log\s+)?(\d+(?:\.\d+)?)\s*(?:hours?|hrs?)\s*(?:of\s+)?(?:phone|screen\s*time|phone\s*screen\s*time|screen)(?:\s*usage)?", raw, re.IGNORECASE)
        if screen_m1:
            hours = float(screen_m1.group(1))
            return {"intent": "log_productivity", "productive_hours": 0.0, "screen_time": hours, "category": "Phone Usage"}

        screen_m2 = re.search(r"(?:log\s+)?(?:phone\s*(?:usage)?|screen\s*time)[:\s]*(\d+(?:\.\d+)?)\s*(?:hours?|hrs?)", raw, re.IGNORECASE)
        if screen_m2:
            hours = float(screen_m2.group(1))
            return {"intent": "log_productivity", "productive_hours": 0.0, "screen_time": hours, "category": "Phone Usage"}

        # 6. Log Productivity / Focus Hours
        prod_m1 = re.search(r"(?:log\s+)?(\d+(?:\.\d+)?)\s*(?:productive|focus|deep\s*work)\s*(?:hours?|hrs?)(?:\s*(?:on|in)\s*(.*))?", raw, re.IGNORECASE)
        if prod_m1:
            hours = float(prod_m1.group(1))
            topic = (prod_m1.group(2) or "Focus Work").strip()
            return {"intent": "log_productivity", "productive_hours": hours, "screen_time": 0.0, "category": topic}

        prod_m2 = re.search(r"(?:log\s+)?(\d+(?:\.\d+)?)\s*(?:hours?|hrs?)\s*(?:of\s+)?(?:productive|focus|deep\s*work)?(?:\s*(?:on|in)\s*(.*))?", raw, re.IGNORECASE)
        if prod_m2 and any(w in low for w in ["productive", "focus", "deep work", "work"]):
            hours = float(prod_m2.group(1))
            topic = (prod_m2.group(2) or "Focus Work").strip()
            return {"intent": "log_productivity", "productive_hours": hours, "screen_time": 0.0, "category": topic}

        # 7. Productivity Summary
        if any(w in low for w in ["productivity summary", "show productivity", "phone usage stats", "screen time stats"]):
            return {"intent": "productivity_summary"}

        # 8. Health - Water
        water_ml_match = re.search(r"(?:drank|log|add)?\s*(\d+)\s*ml\s*water", raw, re.IGNORECASE)
        if water_ml_match:
            ml = int(water_ml_match.group(1))
            return {"intent": "add_water", "amount_ml": ml}

        water_glass_match = re.search(r"(?:drank|log|add)?\s*(\d+)\s*glass(?:es)?\s*(?:of\s*)?water", raw, re.IGNORECASE)
        if water_glass_match:
            glasses = int(water_glass_match.group(1))
            return {"intent": "add_water", "amount_ml": glasses * 250}

        # 9. Health - Workout
        workout_match = re.search(r"(?:log\s+)?(\d+)\s*(?:mins?|minutes?)\s*(?:of\s+)?(?:workout|exercise|gym|running|cardio|yoga)(?:\s*(?:in|at)?\s*(.*))?", raw, re.IGNORECASE)
        if workout_match:
            mins = int(workout_match.group(1))
            wtype = (workout_match.group(2) or "Workout").strip()
            return {"intent": "log_workout", "minutes": mins, "type": wtype}

        # 10. Health - Sleep
        sleep_match = re.search(r"(?:log\s+)?(?:slept|sleep)[:\s]*(\d+(?:\.\d+)?)\s*(?:hours?|hrs?)", raw, re.IGNORECASE)
        if sleep_match:
            hours = float(sleep_match.group(1))
            return {"intent": "log_sleep", "hours": hours}

        # 11. Health Summary
        if any(w in low for w in ["health status", "health stats", "my health", "water intake status"]):
            return {"intent": "health_summary"}

        # 12. Add Task
        task_match = re.search(r"^(?:add\s+task|task|todo|add\s+todo)[:\s]+(.+)$", raw, re.IGNORECASE)
        if task_match:
            task_content = task_match.group(1).strip()
            prio = "medium"
            cat = "Personal"
            if "high priority" in task_content.lower() or "urgent" in task_content.lower():
                prio = "high"
                task_content = re.sub(r"(?i)\s*(?:with\s+)?(?:high\s+priority|urgent|urgently)", "", task_content).strip()
            if "work" in task_content.lower():
                cat = "Work"
            return {"intent": "add_task", "title": task_content, "priority": prio, "category": cat}

        # 13. Complete Task
        comp_match = re.search(r"^(?:complete|done|finish)\s+task\s+(\d+)$", low)
        if comp_match:
            return {"intent": "complete_task", "task_id": int(comp_match.group(1))}

        # 14. List Tasks
        if any(w in low for w in ["list tasks", "show tasks", "my tasks", "pending tasks", "what are my tasks"]):
            return {"intent": "list_tasks"}

        # 15. Set Reminder (Multi-pattern natural language & timezone-aware)
        user_tz_name = getattr(settings, "USER_TIMEZONE", "Asia/Kolkata")
        try:
            user_tz = ZoneInfo(user_tz_name)
        except Exception:
            user_tz = timezone.utc

        now_user = datetime.now(user_tz)

        # Pattern A: "remind me in 10 minutes to <action>"
        m_a = re.search(r"remind\s+me\s+in\s+(\d+)\s*(minute|min|hour|hr|second|sec)s?\s+(?:to\s+)?(.+)", raw, re.IGNORECASE)
        if m_a:
            val = int(m_a.group(1))
            unit = m_a.group(2).lower()
            action = m_a.group(3).strip()
            delta = timedelta(seconds=val) if "sec" in unit else (timedelta(hours=val) if "hr" in unit or "hour" in unit else timedelta(minutes=val))
            target_dt = now_user + delta
            return {"intent": "set_reminder", "title": action, "time_iso": target_dt.isoformat()}

        # Pattern B: "remind me to <action> in 10 minutes"
        m_b = re.search(r"remind\s+me\s+(?:to\s+)?(.+?)\s+in\s+(\d+)\s*(minute|min|hour|hr|second|sec)s?$", raw, re.IGNORECASE)
        if m_b:
            action = m_b.group(1).strip()
            val = int(m_b.group(2))
            unit = m_b.group(3).lower()
            delta = timedelta(seconds=val) if "sec" in unit else (timedelta(hours=val) if "hr" in unit or "hour" in unit else timedelta(minutes=val))
            target_dt = now_user + delta
            return {"intent": "set_reminder", "title": action, "time_iso": target_dt.isoformat()}

        # Pattern C: "remind me (tomorrow )?at <time> to <action>"
        m_c = re.search(r"remind\s+me\s+(?:(tomorrow)\s+)?at\s+(\d{1,2}(?::\d{2})?\s*(?:am|pm)?)\s+(?:to\s+)?(.+)", raw, re.IGNORECASE)
        if m_c:
            is_tomorrow = bool(m_c.group(1))
            time_part = m_c.group(2).strip().lower()
            action = m_c.group(3).strip()
            target_dt = parse_clock_time(time_part, now_user, force_tomorrow=is_tomorrow)
            if target_dt:
                return {"intent": "set_reminder", "title": action, "time_iso": target_dt.isoformat()}

        # Pattern D: "remind me to <action> (tomorrow )?at <time>"
        m_d = re.search(r"remind\s+me\s+(?:to\s+)?(.+?)\s+(?:(tomorrow)\s+)?at\s+(\d{1,2}(?::\d{2})?\s*(?:am|pm)?)$", raw, re.IGNORECASE)
        if m_d:
            action = m_d.group(1).strip()
            is_tomorrow = bool(m_d.group(2))
            time_part = m_d.group(3).strip().lower()
            target_dt = parse_clock_time(time_part, now_user, force_tomorrow=is_tomorrow)
            if target_dt:
                return {"intent": "set_reminder", "title": action, "time_iso": target_dt.isoformat()}

        # Pattern E: "set (?:a )?reminder (?:for|to) <action> (?:in|at) <time>"
        m_e = re.search(r"set\s+(?:a\s+)?reminder\s+(?:for|to)\s+(.+?)\s+(?:in\s+(\d+)\s*(minute|min|hour|hr)s?|at\s+(\d{1,2}(?::\d{2})?\s*(?:am|pm)?))", raw, re.IGNORECASE)
        if m_e:
            action = m_e.group(1).strip()
            if m_e.group(2):
                val = int(m_e.group(2))
                unit = m_e.group(3).lower()
                delta = timedelta(hours=val) if "hr" in unit or "hour" in unit else timedelta(minutes=val)
                target_dt = now_user + delta
                return {"intent": "set_reminder", "title": action, "time_iso": target_dt.isoformat()}
            elif m_e.group(4):
                target_dt = parse_clock_time(m_e.group(4).strip().lower(), now_user)
                if target_dt:
                    return {"intent": "set_reminder", "title": action, "time_iso": target_dt.isoformat()}

        # 16. Save Note
        note_match = re.search(r"^(?:save\s+note|note|add\s+note)[:\s]+(.+)$", raw, re.IGNORECASE)
        if note_match:
            content = note_match.group(1).strip()
            title = content.split(".")[0][:40] or "Quick Note"
            return {"intent": "save_note", "title": title, "content": content}

        return None

    async def handle_message(self, user_message: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        actions_taken = []
        DB.save_chat(agent_id=self.agent_id, sender="user", message=user_message)

        # Check for explicit memory commands (Phase 4 & 5 integration)
        from core.memory import memory_extractor, memory_manager
        mem_act = await memory_extractor.process_user_input(user_message, agent_type="personal")
        if mem_act:
            reply = mem_act["response"]
            DB.save_chat(agent_id=self.agent_id, sender="assistant", message=reply)
            return {"response": reply, "actions_taken": [mem_act], "agent_id": self.agent_id}

        parsed = self.parse_natural_intents(user_message)
        if parsed:
            intent = parsed["intent"]

            if intent == "briefing":
                res = await self.tool_get_daily_briefing()
                actions_taken.append(res)
                reply = res["briefing"]
                DB.save_chat(agent_id=self.agent_id, sender="assistant", message=reply)
                return {"response": reply, "actions_taken": actions_taken, "agent_id": self.agent_id}

            elif intent == "add_finance":
                res = await self.tool_add_finance(trans_type=parsed["type"], amount=parsed["amount"], category=parsed["category"], description=parsed["description"])
                actions_taken.append(res)
                icon = "💸" if parsed["type"] == "expense" else "💵"
                reply = f"{icon} **Logged {parsed['type'].capitalize()}**: ₹{parsed['amount']:,.2f} for *{parsed['description']}* ({parsed['category']})."
                DB.save_chat(agent_id=self.agent_id, sender="assistant", message=reply)
                return {"response": reply, "actions_taken": actions_taken, "agent_id": self.agent_id}

            elif intent == "finance_summary":
                res = await self.tool_get_finance_summary()
                actions_taken.append(res)
                s = res["summary"]
                reply = (
                    f"💰 **Financial Overview**:\n"
                    f"• **Total Income**: ₹{s['total_income']:,.2f}\n"
                    f"• **Total Expenses**: ₹{s['total_expense']:,.2f}\n"
                    f"• **Net Savings**: ₹{s['net_savings']:,.2f}"
                )
                DB.save_chat(agent_id=self.agent_id, sender="assistant", message=reply)
                return {"response": reply, "actions_taken": actions_taken, "agent_id": self.agent_id}

            elif intent == "log_productivity":
                res = await self.tool_log_productivity(productive_hours=parsed["productive_hours"], screen_time_hours=parsed["screen_time"], category=parsed["category"])
                actions_taken.append(res)
                if parsed["productive_hours"] > 0:
                    reply = f"🎯 Logged **{parsed['productive_hours']} productive hours** on *{parsed['category']}*!"
                else:
                    reply = f"📱 Logged **{parsed['screen_time']} hours** of phone screen time."
                DB.save_chat(agent_id=self.agent_id, sender="assistant", message=reply)
                return {"response": reply, "actions_taken": actions_taken, "agent_id": self.agent_id}

            elif intent == "productivity_summary":
                res = await self.tool_get_productivity_summary()
                actions_taken.append(res)
                s = res["summary"]
                reply = (
                    f"📈 **Productivity Summary**:\n"
                    f"• Total Focus Hours: **{s['total_productive_hours']} hrs**\n"
                    f"• Total Phone Screen Time: **{s['total_screen_time_hours']} hrs**\n"
                    f"• Focus Efficiency Ratio: **{s['productivity_ratio_pct']}%**"
                )
                DB.save_chat(agent_id=self.agent_id, sender="assistant", message=reply)
                return {"response": reply, "actions_taken": actions_taken, "agent_id": self.agent_id}

            elif intent == "add_water":
                res = await self.tool_add_water(parsed["amount_ml"])
                actions_taken.append(res)
                reply = f"💧 Logged **+{parsed['amount_ml']} ml** of water. Today's total: **{res['total_water_ml']} ml**."
                DB.save_chat(agent_id=self.agent_id, sender="assistant", message=reply)
                return {"response": reply, "actions_taken": actions_taken, "agent_id": self.agent_id}

            elif intent == "log_workout":
                res = await self.tool_log_health(workout_minutes=parsed["minutes"], workout_type=parsed["type"])
                actions_taken.append(res)
                reply = f"💪 Great job! Logged **{parsed['minutes']} mins** of *{parsed['type']}*."
                DB.save_chat(agent_id=self.agent_id, sender="assistant", message=reply)
                return {"response": reply, "actions_taken": actions_taken, "agent_id": self.agent_id}

            elif intent == "log_sleep":
                res = await self.tool_log_health(sleep_hours=parsed["hours"])
                actions_taken.append(res)
                reply = f"😴 Logged **{parsed['hours']} hours** of sleep."
                DB.save_chat(agent_id=self.agent_id, sender="assistant", message=reply)
                return {"response": reply, "actions_taken": actions_taken, "agent_id": self.agent_id}

            elif intent == "health_summary":
                res = await self.tool_get_today_health()
                actions_taken.append(res)
                h = res["health"]
                reply = (
                    f"🏃 **Today's Health Stats**:\n"
                    f"• 💧 Water: **{h['water_ml']} ml**\n"
                    f"• 😴 Sleep: **{h['sleep_hours']} hrs**\n"
                    f"• 🏋️ Workout: **{h['workout_minutes']} mins** ({h['workout_type']})\n"
                    f"• 😊 Mood: **{h['mood']}**"
                )
                DB.save_chat(agent_id=self.agent_id, sender="assistant", message=reply)
                return {"response": reply, "actions_taken": actions_taken, "agent_id": self.agent_id}

            elif intent == "add_task":
                res = await self.tool_add_task(title=parsed["title"], category=parsed["category"], priority=parsed["priority"])
                actions_taken.append(res)
                reply = f"✅ Added task: **{parsed['title']}** (Priority: {parsed['priority']}, Category: {parsed['category']})."
                DB.save_chat(agent_id=self.agent_id, sender="assistant", message=reply)
                return {"response": reply, "actions_taken": actions_taken, "agent_id": self.agent_id}

            elif intent == "complete_task":
                res = await self.tool_complete_task(parsed["task_id"])
                actions_taken.append(res)
                reply = f"🎉 Marked task #{parsed['task_id']} as completed!" if res["status"] == "success" else f"Task #{parsed['task_id']} not found."
                DB.save_chat(agent_id=self.agent_id, sender="assistant", message=reply)
                return {"response": reply, "actions_taken": actions_taken, "agent_id": self.agent_id}

            elif intent == "list_tasks":
                res = await self.tool_list_tasks()
                actions_taken.append(res)
                tasks = res["tasks"]
                if not tasks:
                    reply = "You currently have no pending tasks! Everything is clear."
                else:
                    reply = f"📋 **Pending tasks ({len(tasks)})**:\n"
                    for t in tasks:
                        prio_icon = "🔴" if t["priority"] == "high" else ("🟡" if t["priority"] == "medium" else "🟢")
                        reply += f"- {prio_icon} [#{t['id']}] **{t['title']}** ({t['category']})\n"
                DB.save_chat(agent_id=self.agent_id, sender="assistant", message=reply)
                return {"response": reply, "actions_taken": actions_taken, "agent_id": self.agent_id}

            elif intent == "set_reminder":
                res = await self.tool_set_reminder(title=parsed["title"], remind_time_iso=parsed["time_iso"])
                actions_taken.append(res)
                reply = f"⏰ Reminder set for **{parsed['title']}** at `{parsed['time_iso']}`."
                DB.save_chat(agent_id=self.agent_id, sender="assistant", message=reply)
                return {"response": reply, "actions_taken": actions_taken, "agent_id": self.agent_id}

            elif intent == "save_note":
                res = await self.tool_save_note(title=parsed["title"], content=parsed["content"])
                actions_taken.append(res)
                reply = f"📝 Saved your note: **{parsed['title']}**."
                DB.save_chat(agent_id=self.agent_id, sender="assistant", message=reply)
                return {"response": reply, "actions_taken": actions_taken, "agent_id": self.agent_id}

        # 2. General conversational or reasoning request -> Pass to LLM Adapter
        system_prompt = (
            f"You are OmniAgent, personal AI assistant for {settings.USER_NAME}. "
            f"You manage daily activities, tasks, reminders, finances (income/expenses), productivity, and health. "
            f"Current time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}. "
            "Be concise, organized, helpful, and supportive. Use markdown formatting with bullet points."
        )

        # Inject relevant persistent long-term memory context (Phase 4 & 5 integration)
        from core.memory import memory_manager
        mem_ctx = await memory_manager.get_context_for_agent(agent_type="personal", query=user_message)
        if mem_ctx:
            system_prompt += f"\n{mem_ctx}"

        history_records = DB.get_chat_history(agent_id=self.agent_id, limit=8)
        history = []
        for h in history_records:
            history.append({
                "role": "user" if h["sender"] == "user" else "assistant",
                "content": h["message"]
            })

        reply = await LLMAdapter.generate_response(
            prompt=user_message,
            system_prompt=system_prompt,
            history=history
        )

        DB.save_chat(agent_id=self.agent_id, sender="assistant", message=reply)
        return {
            "response": reply,
            "actions_taken": actions_taken,
            "agent_id": self.agent_id
        }
