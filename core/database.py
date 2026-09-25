import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional

try:
    from config import DB_PATH
except ImportError:
    DB_PATH = Path(__file__).resolve().parent.parent / "data" / "agent.db"

CURRENT_DB_PATH = DB_PATH

def set_db_path(new_path):
    global CURRENT_DB_PATH
    CURRENT_DB_PATH = Path(new_path)
    if not CURRENT_DB_PATH.parent.exists():
        CURRENT_DB_PATH.parent.mkdir(parents=True, exist_ok=True)

def get_db_connection(custom_path=None):
    path = custom_path or CURRENT_DB_PATH
    conn = sqlite3.connect(str(path), timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('''
    CREATE TABLE IF NOT EXISTS memories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category TEXT NOT NULL,
        content TEXT NOT NULL,
        key TEXT DEFAULT '',
        importance INTEGER DEFAULT 5,
        version INTEGER DEFAULT 1,
        previous_content TEXT DEFAULT NULL,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    ''')

    
    # 1. Tasks
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        description TEXT DEFAULT '',
        category TEXT DEFAULT 'Personal',
        priority TEXT DEFAULT 'medium',
        status TEXT DEFAULT 'pending',
        due_date TEXT DEFAULT '',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    ''')
    
    # 2. Reminders
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS reminders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        remind_time TEXT NOT NULL,
        repeat TEXT DEFAULT 'none',
        is_triggered INTEGER DEFAULT 0,
        status TEXT DEFAULT 'CREATED',
        retry_count INTEGER DEFAULT 0,
        telegram_message_id TEXT DEFAULT NULL,
        error_message TEXT DEFAULT NULL,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    ''')
    for col, col_type in [
        ('retry_count', 'INTEGER DEFAULT 0'),
        ('telegram_message_id', 'TEXT DEFAULT NULL'),
        ('error_message', 'TEXT DEFAULT NULL'),
        ('updated_at', 'TEXT DEFAULT NULL')
    ]:
        try:
            cursor.execute(f'ALTER TABLE reminders ADD COLUMN {col} {col_type}')
        except Exception:
            pass
    
    # 3. Notes
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS notes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        content TEXT NOT NULL,
        category TEXT DEFAULT 'General',
        tags TEXT DEFAULT '',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    ''')
    
    # 4. Activity Logs
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS activity_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        activity_type TEXT NOT NULL,
        title TEXT NOT NULL,
        amount REAL DEFAULT 0.0,
        notes TEXT DEFAULT '',
        logged_at TEXT NOT NULL
    )
    ''')
    
    # 5. Chat History
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS chat_messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        agent_id TEXT NOT NULL,
        sender TEXT NOT NULL,
        message TEXT NOT NULL,
        metadata TEXT DEFAULT '{}',
        timestamp TEXT NOT NULL
    )
    ''')
    
    # 6. Agent Registry State
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS agent_registry (
        agent_id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        description TEXT NOT NULL,
        status TEXT DEFAULT 'active',
        config_json TEXT DEFAULT '{}',
        updated_at TEXT NOT NULL
    )
    ''')

    # 7. Finances
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS finances (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        type TEXT NOT NULL,
        amount REAL NOT NULL,
        category TEXT DEFAULT 'General',
        description TEXT DEFAULT '',
        date TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    ''')

    # 8. Productivity
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS productivity_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT NOT NULL,
        productive_hours REAL DEFAULT 0.0,
        screen_time_hours REAL DEFAULT 0.0,
        category TEXT DEFAULT 'Focus Work',
        notes TEXT DEFAULT '',
        created_at TEXT NOT NULL
    )
    ''')

    # 9. Health
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS health_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT UNIQUE NOT NULL,
        water_ml INTEGER DEFAULT 0,
        sleep_hours REAL DEFAULT 0.0,
        workout_minutes INTEGER DEFAULT 0,
        workout_type TEXT DEFAULT 'Workout',
        steps INTEGER DEFAULT 0,
        mood TEXT DEFAULT 'good',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    ''')

    # 10. Work Projects (PCB, Firmware, Hardware)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS work_projects (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        description TEXT DEFAULT '',
        mcu_chip TEXT DEFAULT 'ESP32',
        pcb_revision TEXT DEFAULT 'v1.0',
        firmware_version TEXT DEFAULT 'v1.0.0',
        status TEXT DEFAULT 'in_progress',
        folder_path TEXT DEFAULT '',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    ''')

    # 11. Work Datasheets & Assets
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS work_datasheets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project_name TEXT NOT NULL,
        part_number TEXT NOT NULL,
        description TEXT DEFAULT '',
        file_name TEXT NOT NULL,
        file_path TEXT NOT NULL,
        file_size_kb INTEGER DEFAULT 0,
        source_url TEXT DEFAULT '',
        downloaded_at TEXT NOT NULL
    )
    ''')

    # 12. Work Progress & Monitoring Logs
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS work_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project_name TEXT NOT NULL,
        log_type TEXT NOT NULL, -- 'firmware', 'pcb', 'hardware', 'debug', 'milestone'
        title TEXT NOT NULL,
        details TEXT DEFAULT '',
        logged_at TEXT NOT NULL
    )
    ''')
    
    
    # Performance & Concurrency Indexes
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS news_feed_health (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        feed_url TEXT NOT NULL UNIQUE,
        source_name TEXT,
        category TEXT,
        enabled INTEGER DEFAULT 1,
        last_successful_fetch TEXT,
        last_attempted_fetch TEXT,
        last_http_status INTEGER,
        last_article_count INTEGER DEFAULT 0,
        newest_article_at TEXT,
        failure_reason TEXT,
        retry_count INTEGER DEFAULT 0,
        updated_at TEXT NOT NULL
    )
    """)

    cursor.execute("CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_reminders_status_time ON reminders(status, remind_time);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_finances_date_type ON finances(date, type);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_work_datasheets_project ON work_datasheets(project_name);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_work_logs_project ON work_logs(project_name);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_chat_agent_time ON chat_messages(agent_id, timestamp);")

    conn.commit()
    conn.close()

# Helper DB operations
class DB:

    # --- MEMORIES ---
    @staticmethod
    def add_memory(category: str, content: str, key: str = '', importance: int = 5) -> int:
        now = datetime.now().isoformat()
        conn = get_db_connection()
        c = conn.cursor()
        c.execute(
            "INSERT INTO memories (category, content, key, importance, version, previous_content, created_at, updated_at) VALUES (?, ?, ?, ?, 1, NULL, ?, ?)",
            (category, content, key, importance, now, now)
        )
        mem_id = c.lastrowid
        conn.commit()
        conn.close()
        return mem_id

    @staticmethod
    def get_memories(category: str = None):
        import sqlite3
        conn = get_db_connection()
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        if category:
            c.execute("SELECT * FROM memories WHERE category = ?", (category,))
        else:
            c.execute("SELECT * FROM memories")
        rows = [dict(r) for r in c.fetchall()]
        conn.close()
        return rows

    @staticmethod
    def update_memory(memory_id: int, content: str) -> bool:
        now = datetime.now().isoformat()
        conn = get_db_connection()
        c = conn.cursor()
        
        c.execute("SELECT content, version FROM memories WHERE id = ?", (memory_id,))
        row = c.fetchone()
        if not row:
            conn.close()
            return False
            
        current_content = row[0]
        current_version = row[1] if row[1] is not None else 1
        
        c.execute(
            "UPDATE memories SET previous_content = ?, version = ?, content = ?, updated_at = ? WHERE id = ?",
            (current_content, current_version + 1, content, now, memory_id)
        )
        conn.commit()
        conn.close()
        return True

    # --- TASKS ---
    @staticmethod
    def add_task(title: str, description: str = '', category: str = 'Personal', priority: str = 'medium', due_date: str = '') -> Dict[str, Any]:
        now = datetime.now().isoformat()
        conn = get_db_connection()
        c = conn.cursor()
        c.execute(
            "INSERT INTO tasks (title, description, category, priority, status, due_date, created_at, updated_at) VALUES (?, ?, ?, ?, 'pending', ?, ?, ?)",
            (title, description, category, priority, due_date, now, now)
        )
        task_id = c.lastrowid
        conn.commit()
        conn.close()
        return {"id": task_id, "title": title, "category": category, "priority": priority, "status": "pending", "due_date": due_date}

    @staticmethod
    def get_tasks(status: Optional[str] = None, category: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        query = "SELECT * FROM tasks WHERE 1=1"
        params = []
        if status:
            query += " AND status = ?"
            params.append(status)
        if category:
            query += " AND category = ?"
            params.append(category)
        query += " ORDER BY CASE priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 WHEN 'low' THEN 3 ELSE 4 END, id DESC"
        c = conn.cursor()
        c.execute(query, params)
        rows = [dict(r) for r in c.fetchall()]
        conn.close()
        return rows

    @staticmethod
    def update_task_status(task_id: int, status: str) -> bool:
        now = datetime.now().isoformat()
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("UPDATE tasks SET status = ?, updated_at = ? WHERE id = ?", (status, now, task_id))
        updated = c.rowcount > 0
        conn.commit()
        conn.close()
        return updated

    @staticmethod
    def delete_task(task_id: int) -> bool:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        deleted = c.rowcount > 0
        conn.commit()
        conn.close()
        return deleted

    # --- REMINDERS ---
    @staticmethod
    def add_reminder(title: str, remind_time: str, repeat: str = 'none') -> dict:
        now = datetime.now().isoformat()
        conn = get_db_connection()
        c = conn.cursor()
        c.execute(
            """INSERT INTO reminders 
               (title, remind_time, repeat, is_triggered, status, retry_count, created_at, updated_at) 
               VALUES (?, ?, ?, 0, 'CREATED', 0, ?, ?)""",
            (title, remind_time, repeat, now, now)
        )
        rem_id = c.lastrowid
        conn.commit()
        conn.close()
        return {
            "id": rem_id,
            "title": title,
            "remind_time": remind_time,
            "repeat": repeat,
            "is_triggered": 0,
            "status": "CREATED",
            "retry_count": 0,
            "telegram_message_id": None,
            "error_message": None,
            "created_at": now,
            "updated_at": now
        }

    @staticmethod
    def get_reminders(status: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        query = "SELECT * FROM reminders"
        params = []
        if status:
            if status == "active":
                query += " WHERE (status IN ('CREATED', 'QUEUED', 'RETRYING', 'active') AND is_triggered = 0)"
            elif status == "completed":
                query += " WHERE (status IN ('CONFIRMED', 'completed') OR is_triggered = 1)"
            elif status == "failed":
                query += " WHERE (status IN ('FAILED', 'DEAD_LETTER'))"
            else:
                query += " WHERE status = ?"
                params.append(status)
        query += " ORDER BY remind_time ASC"
        c = conn.cursor()
        c.execute(query, params)
        rows = [dict(r) for r in c.fetchall()]
        conn.close()
        return rows

    @staticmethod
    def update_reminder_status(
        reminder_id: int, 
        status: str, 
        telegram_message_id: Optional[str] = None, 
        error_message: Optional[str] = None, 
        retry_count: Optional[int] = None
    ) -> bool:
        now = datetime.now().isoformat()
        conn = get_db_connection()
        c = conn.cursor()
        fields = ["status = ?", "updated_at = ?"]
        params = [status, now]
        if status == "CONFIRMED":
            fields.append("is_triggered = 1")
        if telegram_message_id is not None:
            fields.append("telegram_message_id = ?")
            params.append(str(telegram_message_id))
        if error_message is not None:
            fields.append("error_message = ?")
            params.append(error_message)
        if retry_count is not None:
            fields.append("retry_count = ?")
            params.append(retry_count)
        params.append(reminder_id)
        
        sql = f"UPDATE reminders SET {', '.join(fields)} WHERE id = ?"
        c.execute(sql, params)
        conn.commit()
        ok = c.rowcount > 0
        conn.close()
        return ok

    @staticmethod
    def mark_reminder_triggered(reminder_id: int, telegram_message_id: Optional[str] = None):
        return DB.update_reminder_status(
            reminder_id=reminder_id, 
            status="CONFIRMED", 
            telegram_message_id=telegram_message_id
        )

    @staticmethod
    def delete_reminder(reminder_id: int) -> bool:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("DELETE FROM reminders WHERE id = ?", (reminder_id,))
        deleted = c.rowcount > 0
        conn.commit()
        conn.close()
        return deleted

    # --- NOTES ---
    @staticmethod
    def add_note(title: str, content: str, category: str = 'General', tags: str = '') -> Dict[str, Any]:
        now = datetime.now().isoformat()
        conn = get_db_connection()
        c = conn.cursor()
        c.execute(
            "INSERT INTO notes (title, content, category, tags, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
            (title, content, category, tags, now, now)
        )
        note_id = c.lastrowid
        conn.commit()
        conn.close()
        return {"id": note_id, "title": title, "content": content, "category": category, "tags": tags}

    @staticmethod
    def get_notes(search: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        query = "SELECT * FROM notes"
        params = []
        if search:
            query += " WHERE title LIKE ? OR content LIKE ? OR tags LIKE ?"
            s = f"%{search}%"
            params = [s, s, s]
        query += " ORDER BY id DESC"
        c = conn.cursor()
        c.execute(query, params)
        rows = [dict(r) for r in c.fetchall()]
        conn.close()
        return rows

    @staticmethod
    def delete_note(note_id: int) -> bool:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("DELETE FROM notes WHERE id = ?", (note_id,))
        deleted = c.rowcount > 0
        conn.commit()
        conn.close()
        return deleted

    # --- FINANCES ---
    @staticmethod
    def add_finance(trans_type: str, amount: float, category: str = 'General', description: str = '', trans_date: str = '') -> Dict[str, Any]:
        now = datetime.now().isoformat()
        t_date = trans_date or datetime.now().strftime('%Y-%m-%d')
        conn = get_db_connection()
        c = conn.cursor()
        c.execute(
            "INSERT INTO finances (type, amount, category, description, date, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (trans_type.lower(), amount, category, description, t_date, now)
        )
        trans_id = c.lastrowid
        conn.commit()
        conn.close()
        return {"id": trans_id, "type": trans_type.lower(), "amount": amount, "category": category, "description": description, "date": t_date}

    @staticmethod
    def get_finances(trans_type: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        query = "SELECT * FROM finances"
        params = []
        if trans_type:
            query += " WHERE type = ?"
            params.append(trans_type.lower())
        query += " ORDER BY date DESC, id DESC LIMIT ?"
        params.append(limit)
        c = conn.cursor()
        c.execute(query, params)
        rows = [dict(r) for r in c.fetchall()]
        conn.close()
        return rows

    @staticmethod
    def _get_cutoff_date(period: str):
        from datetime import timedelta
        today = datetime.now()
        if period == "day":
            return today.strftime('%Y-%m-%d')
        elif period == "week":
            return (today - timedelta(days=7)).strftime('%Y-%m-%d')
        elif period == "month":
            return (today - timedelta(days=30)).strftime('%Y-%m-%d')
        elif period == "year":
            return (today - timedelta(days=365)).strftime('%Y-%m-%d')
        return None

    @staticmethod
    def get_finance_summary(period: str = "all") -> Dict[str, Any]:
        conn = get_db_connection()
        c = conn.cursor()
        cutoff = DB._get_cutoff_date(period)
        
        income_query = "SELECT SUM(amount) FROM finances WHERE type = 'income'"
        expense_query = "SELECT SUM(amount) FROM finances WHERE type = 'expense'"
        params = []
        if cutoff:
            income_query += " AND date >= ?"
            expense_query += " AND date >= ?"
            params = [cutoff]
            
        c.execute(income_query, params)
        total_income = c.fetchone()[0] or 0.0
        c.execute(expense_query, params)
        total_expense = c.fetchone()[0] or 0.0
        net_savings = total_income - total_expense
        conn.close()
        return {
            "period": period,
            "mode": "CALCULATED",
            "total_income": round(total_income, 2),
            "total_expense": round(total_expense, 2),
            "net_savings": round(net_savings, 2)
        }

    @staticmethod
    def get_spending_by_category(period: str = "all") -> Dict[str, float]:
        conn = get_db_connection()
        c = conn.cursor()
        cutoff = DB._get_cutoff_date(period)
        query = "SELECT category, SUM(amount) FROM finances WHERE type = 'expense'"
        params = []
        if cutoff:
            query += " AND date >= ?"
            params = [cutoff]
        query += " GROUP BY category ORDER BY SUM(amount) DESC"
        c.execute(query, params)
        rows = c.fetchall()
        conn.close()
        return {r[0]: round(float(r[1]), 2) for r in rows}

    @staticmethod
    def get_balance() -> Dict[str, Any]:
        summary = DB.get_finance_summary(period="all")
        return {
            "balance": summary["net_savings"],
            "total_income": summary["total_income"],
            "total_expense": summary["total_expense"],
            "mode": "CALCULATED"
        }

    @staticmethod
    def delete_finance(trans_id: int) -> bool:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("DELETE FROM finances WHERE id = ?", (trans_id,))
        deleted = c.rowcount > 0
        conn.commit()
        conn.close()
        return deleted

    # --- PRODUCTIVITY ---
    @staticmethod
    def log_productivity(productive_hours: float, screen_time_hours: float, category: str = 'Focus Work', notes: str = '', log_date: str = '') -> Dict[str, Any]:
        now = datetime.now().isoformat()
        t_date = log_date or datetime.now().strftime('%Y-%m-%d')
        conn = get_db_connection()
        c = conn.cursor()
        c.execute(
            "INSERT INTO productivity_logs (date, productive_hours, screen_time_hours, category, notes, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (t_date, productive_hours, screen_time_hours, category, notes, now)
        )
        prod_id = c.lastrowid
        conn.commit()
        conn.close()
        return {"id": prod_id, "date": t_date, "productive_hours": productive_hours, "screen_time_hours": screen_time_hours, "category": category, "notes": notes}

    @staticmethod
    def get_productivity_logs(limit: int = 30) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("SELECT * FROM productivity_logs ORDER BY date DESC, id DESC LIMIT ?", (limit,))
        rows = [dict(r) for r in c.fetchall()]
        conn.close()
        return rows

    @staticmethod
    def get_productivity_summary() -> Dict[str, Any]:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("SELECT SUM(productive_hours), SUM(screen_time_hours) FROM productivity_logs")
        row = c.fetchone()
        prod_total = row[0] or 0.0
        screen_total = row[1] or 0.0
        total_logged = prod_total + screen_total
        ratio = round((prod_total / total_logged * 100), 1) if total_logged > 0 else 0.0
        conn.close()
        return {
            "total_productive_hours": round(prod_total, 1),
            "total_screen_time_hours": round(screen_total, 1),
            "productivity_ratio_pct": ratio
        }

    # --- HEALTH ---
    @staticmethod
    def get_today_health() -> Dict[str, Any]:
        today_str = datetime.now().strftime('%Y-%m-%d')
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("SELECT * FROM health_logs WHERE date = ?", (today_str,))
        row = c.fetchone()
        if not row:
            now = datetime.now().isoformat()
            c.execute(
                "INSERT INTO health_logs (date, water_ml, sleep_hours, workout_minutes, workout_type, steps, mood, created_at, updated_at) VALUES (?, 0, 0.0, 0, 'None', 0, 'Good', ?, ?)",
                (today_str, now, now)
            )
            conn.commit()
            c.execute("SELECT * FROM health_logs WHERE date = ?", (today_str,))
            row = c.fetchone()
        data = dict(row)
        conn.close()
        return data

    @staticmethod
    def update_health(water_ml: Optional[int] = None, sleep_hours: Optional[float] = None, workout_minutes: Optional[int] = None, workout_type: Optional[str] = None, steps: Optional[int] = None, mood: Optional[str] = None) -> Dict[str, Any]:
        today_str = datetime.now().strftime('%Y-%m-%d')
        health = DB.get_today_health()
        now = datetime.now().isoformat()
        
        new_water = water_ml if water_ml is not None else health["water_ml"]
        new_sleep = sleep_hours if sleep_hours is not None else health["sleep_hours"]
        new_workout = workout_minutes if workout_minutes is not None else health["workout_minutes"]
        new_wtype = workout_type if workout_type is not None else health["workout_type"]
        new_steps = steps if steps is not None else health["steps"]
        new_mood = mood if mood is not None else health["mood"]

        conn = get_db_connection()
        c = conn.cursor()
        c.execute('''
            UPDATE health_logs SET water_ml = ?, sleep_hours = ?, workout_minutes = ?, workout_type = ?, steps = ?, mood = ?, updated_at = ?
            WHERE date = ?
        ''', (new_water, new_sleep, new_workout, new_wtype, new_steps, new_mood, now, today_str))
        conn.commit()
        conn.close()
        return DB.get_today_health()

    @staticmethod
    def add_water(amount_ml: int = 250) -> Dict[str, Any]:
        health = DB.get_today_health()
        new_water = health["water_ml"] + amount_ml
        return DB.update_health(water_ml=new_water)

    @staticmethod
    def get_health_logs(limit: int = 14) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("SELECT * FROM health_logs ORDER BY date DESC LIMIT ?", (limit,))
        rows = [dict(r) for r in c.fetchall()]
        conn.close()
        return rows

    # --- WORK PROJECTS (PCB, FIRMWARE, HARDWARE) ---
    @staticmethod
    def add_work_project(name: str, description: str = '', mcu_chip: str = 'ESP32', pcb_revision: str = 'v1.0', firmware_version: str = 'v1.0.0', status: str = 'in_progress', folder_path: str = '') -> Dict[str, Any]:
        now = datetime.now().isoformat()
        clean_name = name.strip().replace(" ", "_")
        conn = get_db_connection()
        c = conn.cursor()
        c.execute(
            "INSERT INTO work_projects (name, description, mcu_chip, pcb_revision, firmware_version, status, folder_path, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (clean_name, description, mcu_chip, pcb_revision, firmware_version, status, folder_path, now, now)
        )
        proj_id = c.lastrowid
        conn.commit()
        conn.close()
        return {
            "id": proj_id, "name": clean_name, "description": description, 
            "mcu_chip": mcu_chip, "pcb_revision": pcb_revision, 
            "firmware_version": firmware_version, "status": status, "folder_path": folder_path
        }

    @staticmethod
    def get_work_projects() -> List[Dict[str, Any]]:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("SELECT * FROM work_projects ORDER BY id DESC")
        rows = [dict(r) for r in c.fetchall()]
        conn.close()
        return rows

    @staticmethod
    def get_project_by_name(name: str) -> Optional[Dict[str, Any]]:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("SELECT * FROM work_projects WHERE name = ? COLLATE NOCASE", (name.strip(),))
        row = c.fetchone()
        conn.close()
        return dict(row) if row else None

    @staticmethod
    def get_work_project_by_name(name: str) -> Optional[Dict[str, Any]]:
        return DB.get_project_by_name(name)

    @staticmethod
    def get_work_project_by_id(project_id: int) -> Optional[Dict[str, Any]]:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("SELECT * FROM work_projects WHERE id = ?", (project_id,))
        row = c.fetchone()
        conn.close()
        return dict(row) if row else None

    @staticmethod
    def update_work_project(project_id: int, pcb_revision: Optional[str] = None, firmware_version: Optional[str] = None, status: Optional[str] = None) -> bool:
        conn = get_db_connection()
        c = conn.cursor()
        updates = []
        params = []
        if pcb_revision is not None:
            updates.append("pcb_revision = ?")
            params.append(pcb_revision)
        if firmware_version is not None:
            updates.append("firmware_version = ?")
            params.append(firmware_version)
        if status is not None:
            updates.append("status = ?")
            params.append(status)
        if not updates:
            conn.close()
            return True
        updates.append("updated_at = ?")
        params.append(datetime.now().isoformat())
        params.append(project_id)
        sql = f"UPDATE work_projects SET {', '.join(updates)} WHERE id = ?"
        c.execute(sql, tuple(params))
        ok = c.rowcount > 0
        conn.commit()
        conn.close()
        return ok

    @staticmethod
    def delete_work_project(proj_id: int) -> bool:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("DELETE FROM work_projects WHERE id = ?", (proj_id,))
        deleted = c.rowcount > 0
        conn.commit()
        conn.close()
        return deleted

    # --- WORK DATASHEETS ---
    @staticmethod
    def add_datasheet(project_name: str, part_number: str, description: str, file_name: str, file_path: str, file_size_kb: int = 0, source_url: str = '') -> Dict[str, Any]:
        now = datetime.now().isoformat()
        conn = get_db_connection()
        c = conn.cursor()
        c.execute(
            "INSERT INTO work_datasheets (project_name, part_number, description, file_name, file_path, file_size_kb, source_url, downloaded_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (project_name, part_number.upper(), description, file_name, file_path, file_size_kb, source_url, now)
        )
        ds_id = c.lastrowid
        conn.commit()
        conn.close()
        return {
            "id": ds_id, "project_name": project_name, "part_number": part_number.upper(), 
            "file_name": file_name, "file_path": file_path, "file_size_kb": file_size_kb, "source_url": source_url
        }

    @staticmethod
    def get_datasheets(project_name: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        query = "SELECT * FROM work_datasheets"
        params = []
        if project_name:
            query += " WHERE project_name = ? COLLATE NOCASE"
            params.append(project_name)
        query += " ORDER BY id DESC"
        c = conn.cursor()
        c.execute(query, params)
        rows = [dict(r) for r in c.fetchall()]
        conn.close()
        return rows

    get_work_datasheets = get_datasheets

    @staticmethod
    def delete_datasheet(ds_id: int) -> bool:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("DELETE FROM work_datasheets WHERE id = ?", (ds_id,))
        deleted = c.rowcount > 0
        conn.commit()
        conn.close()
        return deleted

    # --- WORK MONITORING LOGS ---
    @staticmethod
    def add_work_log(project_name: str, log_type: str, title: str, details: str = '') -> Dict[str, Any]:
        now = datetime.now().isoformat()
        conn = get_db_connection()
        c = conn.cursor()
        c.execute(
            "INSERT INTO work_logs (project_name, log_type, title, details, logged_at) VALUES (?, ?, ?, ?, ?)",
            (project_name, log_type.lower(), title, details, now)
        )
        log_id = c.lastrowid
        conn.commit()
        conn.close()
        return {"id": log_id, "project_name": project_name, "log_type": log_type, "title": title, "details": details, "logged_at": now}

    @staticmethod
    def get_work_logs(project_name: Optional[str] = None, limit: int = 40) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        query = "SELECT * FROM work_logs"
        params = []
        if project_name:
            query += " WHERE project_name = ? COLLATE NOCASE"
            params.append(project_name)
        query += " ORDER BY id DESC LIMIT ?"
        params.append(limit)
        c = conn.cursor()
        c.execute(query, params)
        rows = [dict(r) for r in c.fetchall()]
        conn.close()
        return rows


    @staticmethod
    def add_notification_log(notification_type: str, reference_id: str, chat_id: str, message_text: str = None) -> int:
        now = datetime.now().isoformat()
        conn = get_db_connection()
        c = conn.cursor()
        c.execute(
            """INSERT INTO notification_log 
            (notification_type, reference_id, chat_id, message_text, created_at) 
            VALUES (?, ?, ?, ?, ?)""",
            (notification_type, str(reference_id), str(chat_id), message_text, now)
        )
        log_id = c.lastrowid
        conn.commit()
        conn.close()
        return log_id

    @staticmethod
    def update_notification_log(log_id: int, status: str, telegram_message_id: str = None, error_message: str = None, retry_count: int = None) -> bool:
        now = datetime.now().isoformat()
        conn = get_db_connection()
        c = conn.cursor()
        
        updates = ["status = ?"]
        params = [status]
        
        if telegram_message_id is not None:
            updates.append("telegram_message_id = ?")
            params.append(telegram_message_id)
        if error_message is not None:
            updates.append("error_message = ?")
            params.append(error_message)
        if retry_count is not None:
            updates.append("retry_count = ?")
            params.append(retry_count)
            
        if status == "SENT" or status == "CONFIRMED":
            updates.append("sent_at = ?")
            params.append(now)
            if status == "CONFIRMED":
                updates.append("confirmed_at = ?")
                params.append(now)
                
        params.append(log_id)
        
        sql = f"UPDATE notification_log SET {', '.join(updates)} WHERE id = ?"
        c.execute(sql, tuple(params))
        ok = c.rowcount > 0
        conn.commit()
        conn.close()
        return ok

    @staticmethod
    def get_notification_log(reference_id: str = None, notification_type: str = None) -> list:
        conn = get_db_connection()
        c = conn.cursor()
        query = "SELECT * FROM notification_log WHERE 1=1"
        params = []
        if reference_id:
            query += " AND reference_id = ?"
            params.append(str(reference_id))
        if notification_type:
            query += " AND notification_type = ?"
            params.append(notification_type)
        c.execute(query, params)
        rows = [dict(r) for r in c.fetchall()]
        conn.close()
        return rows

    # --- CHAT & ACTIVITY ---
    @staticmethod
    def save_chat(agent_id: str, sender: str, message: str, metadata: dict = None):
        now = datetime.now().isoformat()
        meta_str = json.dumps(metadata or {})
        conn = get_db_connection()
        c = conn.cursor()
        c.execute(
            "INSERT INTO chat_messages (agent_id, sender, message, metadata, timestamp) VALUES (?, ?, ?, ?, ?)",
            (agent_id, sender, message, meta_str, now)
        )
        conn.commit()
        conn.close()

    @staticmethod
    def get_chat_history(agent_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute(
            "SELECT * FROM (SELECT * FROM chat_messages WHERE agent_id = ? ORDER BY id DESC LIMIT ?) ORDER BY id ASC",
            (agent_id, limit)
        )
        rows = [dict(r) for r in c.fetchall()]
        conn.close()
        return rows

    @staticmethod
    def add_activity(activity_type: str, title: str, amount: float = 0.0, notes: str = '') -> Dict[str, Any]:
        now = datetime.now().isoformat()
        conn = get_db_connection()
        c = conn.cursor()
        c.execute(
            "INSERT INTO activity_logs (activity_type, title, amount, notes, logged_at) VALUES (?, ?, ?, ?, ?)",
            (activity_type, title, amount, notes, now)
        )
        act_id = c.lastrowid
        conn.commit()
        conn.close()
        return {"id": act_id, "activity_type": activity_type, "title": title, "amount": amount, "logged_at": now}

    @staticmethod
    def get_recent_activities(limit: int = 20) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("SELECT * FROM activity_logs ORDER BY id DESC LIMIT ?", (limit,))
        rows = [dict(r) for r in c.fetchall()]
        conn.close()
        return rows

    @staticmethod
    def get_activities(activity_type: Optional[str] = None, date_str: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        c = conn.cursor()
        query = "SELECT * FROM activity_logs WHERE 1=1"
        params = []
        if activity_type:
            query += " AND activity_type = ?"
            params.append(activity_type.lower())
        if date_str:
            query += " AND logged_at LIKE ?"
            params.append(f"{date_str}%")
        query += " ORDER BY id DESC LIMIT ?"
        params.append(limit)
        c.execute(query, params)
        rows = [dict(r) for r in c.fetchall()]
        conn.close()
        return rows

    @staticmethod
    def upsert_feed_health(feed_url: str, **kwargs):
        from datetime import datetime, timezone
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("SELECT id, retry_count FROM news_feed_health WHERE feed_url = ?", (feed_url,))
        row = c.fetchone()
        
        kwargs['updated_at'] = datetime.now(timezone.utc).isoformat()
        
        if row:
            updates = []
            params = []
            for k, v in kwargs.items():
                if k == 'retry_count' and v == 'INCREMENT':
                    updates.append("retry_count = retry_count + 1")
                else:
                    updates.append(f"{k} = ?")
                    params.append(v)
            params.append(feed_url)
            sql = f"UPDATE news_feed_health SET {', '.join(updates)} WHERE feed_url = ?"
            c.execute(sql, tuple(params))
        else:
            kwargs['feed_url'] = feed_url
            if kwargs.get('retry_count') == 'INCREMENT':
                kwargs['retry_count'] = 1
            cols = ', '.join(kwargs.keys())
            qmarks = ', '.join(['?'] * len(kwargs))
            sql = f"INSERT INTO news_feed_health ({cols}) VALUES ({qmarks})"
            c.execute(sql, tuple(kwargs.values()))
            
        conn.commit()
        conn.close()

    @staticmethod
    def get_all_feed_health():
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("SELECT * FROM news_feed_health")
        rows = [dict(r) for r in c.fetchall()]
        conn.close()
        return rows
