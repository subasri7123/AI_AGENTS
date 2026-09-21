# ==============================================================================
# OmniAgent Unified Data Models (PostgreSQL & SQLite Dual-Engine Support)
# ==============================================================================
import uuid
from datetime import datetime, date, timezone
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field

def generate_uuid() -> str:
    return str(uuid.uuid4())

# --- Multi-Tenancy & User ---
class TenantModel(BaseModel):
    id: str = Field(default_factory=generate_uuid)
    slug: str
    name: str
    tier: str = "personal"
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

class UserModel(BaseModel):
    id: str = Field(default_factory=generate_uuid)
    tenant_id: str
    email: str
    full_name: str
    role: str = "owner"
    telegram_chat_id: Optional[str] = None
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

# --- Engineering Project & Knowledge ---
class ProjectModel(BaseModel):
    id: str = Field(default_factory=generate_uuid)
    name: str
    description: str = ""
    mcu_chip: str = "ESP32"
    pcb_revision: str = "v1.0"
    firmware_version: str = "v1.0.0"
    status: str = "active"
    folder_path: str = ""
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

class DatasheetModel(BaseModel):
    id: str = Field(default_factory=generate_uuid)
    project_id: Optional[str] = None
    project_name: str = "General"
    part_number: str
    manufacturer: str = ""
    description: str = ""
    file_name: str
    file_path: str
    file_size_kb: int = 0
    sha256: str = ""
    mime_type: str = "application/pdf"
    source_url: str = ""
    extracted_text: str = ""
    downloaded_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

class WorkLogModel(BaseModel):
    id: str = Field(default_factory=generate_uuid)
    project_name: str
    log_type: str  # 'firmware', 'pcb', 'hardware', 'debug'
    title: str
    details: str = ""
    metadata: Dict[str, Any] = Field(default_factory=dict)
    logged_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

class DesignDecisionModel(BaseModel):
    id: str = Field(default_factory=generate_uuid)
    project_name: str
    title: str
    rationale: str
    alternatives: str = ""
    status: str = "approved"
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

# --- Personal Operations ---
class TaskModel(BaseModel):
    id: str = Field(default_factory=generate_uuid)
    title: str
    description: str = ""
    category: str = "Personal"
    priority: str = "medium"
    status: str = "pending"
    due_date: str = ""
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

class FinanceModel(BaseModel):
    id: str = Field(default_factory=generate_uuid)
    type: str  # 'income' or 'expense'
    amount: float
    category: str = "General"
    description: str = ""
    date: str = Field(default_factory=lambda: date.today().isoformat())
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

class ProductivityLogModel(BaseModel):
    id: str = Field(default_factory=generate_uuid)
    date: str = Field(default_factory=lambda: date.today().isoformat())
    productive_hours: float = 0.0
    screen_time_hours: float = 0.0
    category: str = "Focus Work"
    notes: str = ""
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

class HealthLogModel(BaseModel):
    id: str = Field(default_factory=generate_uuid)
    date: str = Field(default_factory=lambda: date.today().isoformat())
    water_ml: int = 0
    sleep_hours: float = 0.0
    workout_minutes: int = 0
    workout_type: str = "Workout"
    steps: int = 0
    mood: str = "good"
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

# --- Jobs & Approvals ---
class JobModel(BaseModel):
    id: str = Field(default_factory=generate_uuid)
    job_type: str
    status: str = "queued"  # 'queued', 'running', 'completed', 'failed', 'retrying', 'cancelled'
    payload: Dict[str, Any] = Field(default_factory=dict)
    result: Dict[str, Any] = Field(default_factory=dict)
    retry_count: int = 0
    max_retries: int = 3
    error: Optional[str] = None
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    completed_at: Optional[str] = None

class ApprovalModel(BaseModel):
    id: str = Field(default_factory=generate_uuid)
    job_id: Optional[str] = None
    tool_name: str
    risk_level: int = 1  # 0, 1, 2, 3
    description: str
    payload: Dict[str, Any] = Field(default_factory=dict)
    status: str = "pending"  # 'pending', 'approved', 'rejected'
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    reviewed_at: Optional[str] = None

class MemoryModel(BaseModel):
    id: str = Field(default_factory=generate_uuid)
    project_name: Optional[str] = None
    memory_type: str  # 'fact', 'decision', 'preference', 'technical_constraint'
    content: str
    confidence: float = 1.0
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
