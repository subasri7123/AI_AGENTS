# ==============================================================================
# OmniAgent Declarative Database Models (PostgreSQL & SQLite Compatible)
# ==============================================================================
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import (
    Column, Integer, String, Text, Float, Boolean, DateTime, Index
)
from core.db.engine import Base

try:
    from pgvector.sqlalchemy import Vector
    HAS_PGVECTOR = True
except ImportError:
    HAS_PGVECTOR = False

def utc_now_iso():
    return datetime.now(timezone.utc).isoformat()

# 1. Tasks
class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(500), nullable=False)
    description = Column(Text, default="")
    category = Column(String(100), default="Personal")
    priority = Column(String(50), default="medium")
    status = Column(String(50), default="pending", index=True)
    due_date = Column(String(100), default="")
    created_at = Column(String(100), default=utc_now_iso)
    updated_at = Column(String(100), default=utc_now_iso, onupdate=utc_now_iso)

# 2. Reminders
class Reminder(Base):
    __tablename__ = "reminders"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(500), nullable=False)
    remind_time = Column(String(100), nullable=False, index=True)
    repeat = Column(String(50), default="none")
    is_triggered = Column(Integer, default=0)
    status = Column(String(50), default="CREATED", index=True)
    retry_count = Column(Integer, default=0)
    telegram_message_id = Column(String(100), nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(String(100), default=utc_now_iso)
    updated_at = Column(String(100), default=utc_now_iso, onupdate=utc_now_iso)

# 3. Notes
class Note(Base):
    __tablename__ = "notes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(500), nullable=False)
    content = Column(Text, nullable=False)
    category = Column(String(100), default="General")
    tags = Column(String(500), default="")
    created_at = Column(String(100), default=utc_now_iso)
    updated_at = Column(String(100), default=utc_now_iso)

# 4. Activity Logs
class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    activity_type = Column(String(100), nullable=False, index=True)
    title = Column(String(500), nullable=False)
    amount = Column(Float, default=0.0)
    notes = Column(Text, default="")
    logged_at = Column(String(100), default=utc_now_iso)

# 5. Chat History
class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    agent_id = Column(String(100), nullable=False, index=True)
    sender = Column(String(50), nullable=False)
    message = Column(Text, nullable=False)
    metadata_json = Column(Text, default="{}")
    timestamp = Column(String(100), default=utc_now_iso)

# 6. Agent Registry State
class AgentRegistryState(Base):
    __tablename__ = "agent_registry"

    agent_id = Column(String(100), primary_key=True)
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    status = Column(String(50), default="active")
    config_json = Column(Text, default="{}")
    updated_at = Column(String(100), default=utc_now_iso)

# 7. Finances
class Finance(Base):
    __tablename__ = "finances"

    id = Column(Integer, primary_key=True, autoincrement=True)
    type = Column(String(50), nullable=False)
    amount = Column(Float, nullable=False)
    category = Column(String(100), default="General")
    description = Column(Text, default="")
    date = Column(String(100), nullable=False, index=True)
    created_at = Column(String(100), default=utc_now_iso)

# 8. Productivity
class ProductivityLog(Base):
    __tablename__ = "productivity_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    date = Column(String(100), nullable=False, index=True)
    productive_hours = Column(Float, default=0.0)
    screen_time_hours = Column(Float, default=0.0)
    category = Column(String(100), default="Focus Work")
    notes = Column(Text, default="")
    created_at = Column(String(100), default=utc_now_iso)

# 9. Health
class HealthLog(Base):
    __tablename__ = "health_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    date = Column(String(100), unique=True, nullable=False, index=True)
    water_ml = Column(Integer, default=0)
    sleep_hours = Column(Float, default=0.0)
    workout_minutes = Column(Integer, default=0)
    workout_type = Column(String(100), default="Workout")
    steps = Column(Integer, default=0)
    mood = Column(String(50), default="good")
    created_at = Column(String(100), default=utc_now_iso)
    updated_at = Column(String(100), default=utc_now_iso)

# 10. Work Projects
class WorkProject(Base):
    __tablename__ = "work_projects"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), unique=True, nullable=False, index=True)
    description = Column(Text, default="")
    mcu_chip = Column(String(100), default="ESP32")
    pcb_revision = Column(String(50), default="v1.0")
    firmware_version = Column(String(50), default="v1.0.0")
    status = Column(String(50), default="in_progress")
    folder_path = Column(String(500), default="")
    created_at = Column(String(100), default=utc_now_iso)
    updated_at = Column(String(100), default=utc_now_iso)

# 11. Work Datasheets
class WorkDatasheet(Base):
    __tablename__ = "work_datasheets"

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_name = Column(String(200), nullable=False, index=True)
    part_number = Column(String(200), nullable=False)
    description = Column(Text, default="")
    file_name = Column(String(500), nullable=False)
    file_path = Column(String(1000), nullable=False)
    file_size_kb = Column(Integer, default=0)
    source_url = Column(String(1000), default="")
    downloaded_at = Column(String(100), default=utc_now_iso)

# 12. Work Progress & Monitoring Logs
class WorkLog(Base):
    __tablename__ = "work_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_name = Column(String(200), nullable=False, index=True)
    log_type = Column(String(50), nullable=False)
    title = Column(String(500), nullable=False)
    details = Column(Text, default="")
    logged_at = Column(String(100), default=utc_now_iso)

# 13. Cloud Files Metadata (Phase 14 pre-stage)
class StoredFile(Base):
    __tablename__ = "stored_files"

    id = Column(Integer, primary_key=True, autoincrement=True)
    filename = Column(String(500), nullable=False)
    original_filename = Column(String(500), nullable=False)
    mime_type = Column(String(100), default="")
    size_bytes = Column(Integer, default=0)
    storage_path = Column(String(1000), nullable=False)
    project_name = Column(String(200), default="")
    file_hash = Column(String(64), default="")
    user_id = Column(String(100), default="user")
    s3_key = Column(String(500), default="")
    created_at = Column(String(100), default=utc_now_iso)

# 14. News Intelligence Items (Phase 17 pre-stage)
class NewsItem(Base):
    __tablename__ = "news_items"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(Text, nullable=False)
    source = Column(String(200), default="")
    url = Column(String(1000), default="")
    category = Column(String(100), default="Technology")
    summary = Column(Text, default="")
    importance = Column(String(50), default="informational")
    verification_state = Column(String(50), default="unverified")
    published_at = Column(String(100), default="")
    notified = Column(Boolean, default=False)
    created_at = Column(String(100), default=utc_now_iso)

# 15. Project Components (Phase 6)
class ProjectComponent(Base):
    __tablename__ = "project_components"

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_name = Column(String(200), nullable=False, index=True)
    designator = Column(String(50), nullable=False)
    component = Column(String(100), nullable=False)
    value = Column(String(50), default="")
    package = Column(String(50), default="")
    manufacturer = Column(String(100), default="")
    part_number = Column(String(100), default="")
    notes = Column(Text, default="")
    created_at = Column(String(100), default=utc_now_iso)

# 16. Project Decisions (Phase 6)
class ProjectDecision(Base):
    __tablename__ = "project_decisions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_name = Column(String(200), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, default="")
    rationale = Column(Text, default="")
    alternatives = Column(Text, default="")
    decided_by = Column(String(100), default="Gowtham")
    created_at = Column(String(100), default=utc_now_iso)

# 17. Project Revisions (Phase 6)
class ProjectRevision(Base):
    __tablename__ = "project_revisions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_name = Column(String(200), nullable=False, index=True)
    revision_type = Column(String(50), default="pcb")
    version = Column(String(50), nullable=False)
    changes = Column(Text, default="")
    created_at = Column(String(100), default=utc_now_iso)

# 18. Audit Records (Phase 7 - Governance & Security)
class AuditRecord(Base):
    __tablename__ = "audit_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    action = Column(String(100), nullable=False, index=True)
    user_id = Column(String(100), default="default_user", index=True)
    resource_type = Column(String(100), default="")
    resource_id = Column(String(200), default="")
    agent = Column(String(100), default="")
    tool = Column(String(100), default="", index=True)
    result = Column(String(50), default="success")  # 'success', 'failure', 'rejected', 'timeout'
    risk_level = Column(Integer, default=0)
    correlation_id = Column(String(100), default="", index=True)
    error = Column(Text, default="")
    details_json = Column(Text, default="{}")
    created_at = Column(String(100), default=utc_now_iso)

# 19. Approval Requests (Phase 7 - Human-in-the-Loop)
class ApprovalRequest(Base):
    __tablename__ = "approval_requests"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(100), default="default_user", index=True)
    action = Column(String(100), nullable=False)
    tool = Column(String(100), nullable=False)
    risk_level = Column(Integer, default=2)
    params_json = Column(Text, default="{}")
    status = Column(String(50), default="pending", index=True)  # 'pending', 'approved', 'rejected', 'expired'
    correlation_id = Column(String(100), default="")
    requested_at = Column(String(100), default=utc_now_iso)
    resolved_at = Column(String(100), default="")
    resolved_by = Column(String(100), default="")

# 20. Knowledge Documents (Phase 8 - Engineering RAG Vault)
class KnowledgeDocument(Base):
    __tablename__ = "knowledge_documents"

    id = Column(Integer, primary_key=True, autoincrement=True)
    filename = Column(String(255), nullable=False)
    component = Column(String(100), default="")
    manufacturer = Column(String(100), default="")
    revision = Column(String(50), default="")
    source_url = Column(Text, default="")
    file_hash = Column(String(64), default="")
    storage_path = Column(String(500), default="")
    page_count = Column(Integer, default=1)
    project_name = Column(String(200), default="", index=True)
    user_id = Column(String(100), default="default_user", index=True)
    created_at = Column(String(100), default=utc_now_iso)

# 21. Knowledge Chunks with Vector Embeddings (Phase 8)
class KnowledgeChunk(Base):
    __tablename__ = "knowledge_chunks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    document_id = Column(Integer, nullable=False, index=True)
    chunk_index = Column(Integer, default=0)
    content = Column(Text, nullable=False)
    page_number = Column(Integer, default=1)
    section = Column(String(255), default="")
    if HAS_PGVECTOR:
        embedding = Column(Vector(768), nullable=True)
    else:
        embedding = Column(Text, nullable=True)
    created_at = Column(String(100), default=utc_now_iso)
