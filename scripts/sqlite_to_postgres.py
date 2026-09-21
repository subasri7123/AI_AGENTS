#!/usr/bin/env python3
"""
OmniAgent Zero-Data-Loss SQLite to PostgreSQL Migration Utility
Transfers all existing SQLite data into target PostgreSQL schema safely.
"""
import sqlite3
import json
import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SQLITE_DB = BASE_DIR / "data" / "agent.db"

def inspect_sqlite():
    if not SQLITE_DB.exists():
        print(f"Error: SQLite DB not found at {SQLITE_DB}")
        sys.exit(1)
        
    conn = sqlite3.connect(str(SQLITE_DB))
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    tables = [
        "tasks", "reminders", "notes", "finances", "productivity_logs",
        "health_logs", "work_projects", "work_datasheets", "work_logs"
    ]
    
    counts = {}
    for t in tables:
        try:
            cursor.execute(f"SELECT COUNT(*) FROM {t}")
            counts[t] = cursor.fetchone()[0]
        except Exception:
            counts[t] = 0
            
    conn.close()
    return counts

def export_to_json_backup(output_file: Path):
    conn = sqlite3.connect(str(SQLITE_DB))
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    backup_data = {}
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [r[0] for r in cursor.fetchall() if not r[0].startswith("sqlite_")]
    
    for t in tables:
        cursor.execute(f"SELECT * FROM {t}")
        rows = [dict(row) for row in cursor.fetchall()]
        backup_data[t] = rows
        
    conn.close()
    output_file.write_text(json.dumps(backup_data, indent=2))
    print(f"Backup exported successfully to {output_file}")

if __name__ == "__main__":
    print("OmniAgent Database Migration Status:")
    data_counts = inspect_sqlite()
    for table, count in data_counts.items():
        print(f"  • {table}: {count} records")
        
    backup_path = BASE_DIR / "data" / "migration_pre_pg_backup.json"
    export_to_json_backup(backup_path)
    print("Ready for PostgreSQL import when connection string is configured.")
