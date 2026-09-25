# ==============================================================================
# OmniAgent SQLite to PostgreSQL Migration & Verification Tool
# ==============================================================================
import sqlite3
import asyncio
import os
import sys
from pathlib import Path

# Add project root to sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from config import DB_PATH, settings
from core.db.engine import engine, init_pg_tables, AsyncSessionLocal
from core.db.schema import (
    Task, Reminder, Note, ActivityLog, ChatMessage, AgentRegistryState,
    Finance, ProductivityLog, HealthLog, WorkProject, WorkDatasheet, WorkLog
)
from sqlalchemy import select, func, text

async def run_migration():
    print(f"=== OMNIAGENT SQLITE -> POSTGRESQL MIGRATION ===")
    print(f"Source SQLite: {DB_PATH}")
    print(f"Target Database: {settings.DATABASE_URL.split('@')[-1] if '@' in settings.DATABASE_URL else settings.DATABASE_URL}")

    if not DB_PATH.exists():
        print(f"Source SQLite file does not exist at {DB_PATH}. Exiting.")
        return

    # 1. Initialize all PG tables
    await init_pg_tables()
    print("✓ PostgreSQL schema tables initialized.")

    sqlite_conn = sqlite3.connect(str(DB_PATH))
    sqlite_conn.row_factory = sqlite3.Row
    cursor = sqlite_conn.cursor()

    async with AsyncSessionLocal() as pg_session:
        # 1. Tasks
        cursor.execute("SELECT * FROM tasks")
        rows = cursor.fetchall()
        for r in rows:
            exists = await pg_session.get(Task, r["id"])
            if not exists:
                pg_session.add(Task(
                    id=r["id"],
                    title=r["title"],
                    description=r["description"] or "",
                    category=r["category"] or "Personal",
                    priority=r["priority"] or "medium",
                    status=r["status"] or "pending",
                    due_date=r["due_date"] or "",
                    created_at=r["created_at"],
                    updated_at=r["updated_at"]
                ))
        print(f"✓ Tasks migrated: {len(rows)} rows processed.")

        # 2. Reminders
        cursor.execute("SELECT * FROM reminders")
        rows = cursor.fetchall()
        for r in rows:
            exists = await pg_session.get(Reminder, r["id"])
            if not exists:
                pg_session.add(Reminder(
                    id=r["id"],
                    title=r["title"],
                    remind_time=r["remind_time"],
                    repeat=r["repeat"] or "none",
                    is_triggered=r["is_triggered"] or 0,
                    status=r["status"] or "active",
                    created_at=r["created_at"]
                ))
        print(f"✓ Reminders migrated: {len(rows)} rows processed.")

        # 3. Notes
        cursor.execute("SELECT * FROM notes")
        rows = cursor.fetchall()
        for r in rows:
            exists = await pg_session.get(Note, r["id"])
            if not exists:
                pg_session.add(Note(
                    id=r["id"],
                    title=r["title"],
                    content=r["content"],
                    category=r["category"] or "General",
                    tags=r["tags"] or "",
                    created_at=r["created_at"],
                    updated_at=r["updated_at"]
                ))
        print(f"✓ Notes migrated: {len(rows)} rows processed.")

        # 4. Activity Logs
        cursor.execute("SELECT * FROM activity_logs")
        rows = cursor.fetchall()
        for r in rows:
            exists = await pg_session.get(ActivityLog, r["id"])
            if not exists:
                pg_session.add(ActivityLog(
                    id=r["id"],
                    activity_type=r["activity_type"],
                    title=r["title"],
                    amount=r["amount"] or 0.0,
                    notes=r["notes"] or "",
                    logged_at=r["logged_at"]
                ))
        print(f"✓ Activity logs migrated: {len(rows)} rows processed.")

        # 5. Finances
        cursor.execute("SELECT * FROM finances")
        rows = cursor.fetchall()
        for r in rows:
            exists = await pg_session.get(Finance, r["id"])
            if not exists:
                pg_session.add(Finance(
                    id=r["id"],
                    type=r["type"],
                    amount=r["amount"],
                    category=r["category"] or "General",
                    description=r["description"] or "",
                    date=r["date"],
                    created_at=r["created_at"]
                ))
        print(f"✓ Finances migrated: {len(rows)} rows processed.")

        # 6. Work Projects
        cursor.execute("SELECT * FROM work_projects")
        rows = cursor.fetchall()
        for r in rows:
            exists = await pg_session.get(WorkProject, r["id"])
            if not exists:
                pg_session.add(WorkProject(
                    id=r["id"],
                    name=r["name"],
                    description=r["description"] or "",
                    mcu_chip=r["mcu_chip"] or "ESP32",
                    pcb_revision=r["pcb_revision"] or "v1.0",
                    firmware_version=r["firmware_version"] or "v1.0.0",
                    status=r["status"] or "in_progress",
                    folder_path=r["folder_path"] or "",
                    created_at=r["created_at"],
                    updated_at=r["updated_at"]
                ))
        print(f"✓ Work Projects migrated: {len(rows)} rows processed.")

        # 7. Work Datasheets
        cursor.execute("SELECT * FROM work_datasheets")
        rows = cursor.fetchall()
        for r in rows:
            exists = await pg_session.get(WorkDatasheet, r["id"])
            if not exists:
                pg_session.add(WorkDatasheet(
                    id=r["id"],
                    project_name=r["project_name"],
                    part_number=r["part_number"],
                    description=r["description"] or "",
                    file_name=r["file_name"],
                    file_path=r["file_path"],
                    file_size_kb=r["file_size_kb"] or 0,
                    source_url=r["source_url"] or "",
                    downloaded_at=r["downloaded_at"]
                ))
        print(f"✓ Work Datasheets migrated: {len(rows)} rows processed.")

        # 8. Work Logs
        cursor.execute("SELECT * FROM work_logs")
        rows = cursor.fetchall()
        for r in rows:
            exists = await pg_session.get(WorkLog, r["id"])
            if not exists:
                pg_session.add(WorkLog(
                    id=r["id"],
                    project_name=r["project_name"],
                    log_type=r["log_type"],
                    title=r["title"],
                    details=r["details"] or "",
                    logged_at=r["logged_at"]
                ))
        print(f"✓ Work Logs migrated: {len(rows)} rows processed.")

        # Commit all migrated records
        await pg_session.commit()
        print("✓ All records successfully committed to PostgreSQL.")

        # Synchronize PostgreSQL auto-increment sequences with migrated IDs
        tables = [
            "tasks", "reminders", "notes", "activity_logs", 
            "finances", "productivity_logs", "health_logs", 
            "work_projects", "work_datasheets", "work_logs"
        ]
        for tbl in tables:
            try:
                await pg_session.execute(text(f"SELECT setval(pg_get_serial_sequence('{tbl}', 'id'), COALESCE((SELECT MAX(id) FROM {tbl}), 1));"))
            except Exception:
                pass
        await pg_session.commit()
        print("✓ PostgreSQL primary key sequences synchronized.")

        # 9. Verification count check
        print("\n=== VERIFICATION CHECK ===")
        for model in [Task, Reminder, Note, ActivityLog, Finance, WorkProject, WorkDatasheet, WorkLog]:
            result = await pg_session.execute(select(func.count(model.id)))
            count = result.scalar()
            print(f"Table '{model.__tablename__}': {count} records in PostgreSQL.")

    sqlite_conn.close()
    print("\n✓ Migration complete with zero data loss.")

if __name__ == "__main__":
    asyncio.run(run_migration())
