# OmniAgent PostgreSQL Enterprise Database Design

This document details the multi-tenant relational schema design for OmniAgent, evolving from the initial SQLite prototype into an enterprise PostgreSQL schema with UUIDs, JSONB metadata, foreign key constraints, indexes, and full auditability.

---

## 1. Schema Entity Relationship Architecture

```mermaid
erDiagram
    TENANTS ||--o{ USERS : owns
    TENANTS ||--o{ PROJECTS : contains
    PROJECTS ||--o{ COMPONENTS : uses
    PROJECTS ||--o{ DATASHEETS : archives
    PROJECTS ||--o{ PCB_REVISIONS : tracks
    PROJECTS ||--o{ FIRMWARE_REVISIONS : tracks
    PROJECTS ||--o{ DESIGN_DECISIONS : logs
    PROJECTS ||--o{ WORK_LOGS : records
    PROJECTS ||--o{ MEMORIES : stores
    USERS ||--o{ TASKS : manages
    USERS ||--o{ FINANCES : records
    USERS ||--o{ PRODUCTIVITY_LOGS : tracks
    USERS ||--o{ HEALTH_LOGS : logs
    USERS ||--o{ APPROVALS : reviews
    TENANTS ||--o{ AUDIT_LOGS : captures
    TENANTS ||--o{ JOBS : executes
```

---

## 2. Table Specifications

### 2.1 Multi-Tenancy & Access Governance
* **`tenants`**: `id` (UUID PK), `slug` (VARCHAR UNIQUE), `name` (VARCHAR), `tier` (VARCHAR), `created_at` (TIMESTAMPTZ).
* **`users`**: `id` (UUID PK), `tenant_id` (UUID FK -> tenants), `email` (VARCHAR UNIQUE), `full_name` (VARCHAR), `role` (VARCHAR), `telegram_chat_id` (VARCHAR), `created_at` (TIMESTAMPTZ).

### 2.2 Engineering & Hardware Subsystem
* **`projects`**: `id` (UUID PK), `tenant_id` (UUID FK), `name` (VARCHAR UNIQUE), `description` (TEXT), `mcu_chip` (VARCHAR), `pcb_revision` (VARCHAR), `firmware_version` (VARCHAR), `status` (VARCHAR), `folder_path` (VARCHAR), `metadata` (JSONB), `created_at`, `updated_at`.
* **`datasheets`**: `id` (UUID PK), `project_id` (UUID FK -> projects), `part_number` (VARCHAR INDEX), `manufacturer` (VARCHAR), `description` (TEXT), `file_name` (VARCHAR), `file_path` (VARCHAR), `file_size_kb` (INTEGER), `sha256` (CHAR(64) INDEX), `mime_type` (VARCHAR), `source_url` (TEXT), `extracted_text` (TEXT), `pinout_data` (JSONB), `downloaded_at` (TIMESTAMPTZ).
* **`components`**: `id` (UUID PK), `project_id` (UUID FK), `part_number` (VARCHAR INDEX), `category` (VARCHAR), `footprint` (VARCHAR), `datasheet_id` (UUID FK), `created_at` (TIMESTAMPTZ).
* **`design_decisions`**: `id` (UUID PK), `project_id` (UUID FK), `title` (VARCHAR), `rationale` (TEXT), `alternatives_considered` (TEXT), `status` (VARCHAR), `created_at` (TIMESTAMPTZ).
* **`work_logs`**: `id` (UUID PK), `project_id` (UUID FK), `log_type` (VARCHAR), `title` (VARCHAR), `details` (TEXT), `metadata` (JSONB), `logged_at` (TIMESTAMPTZ).

### 2.3 Personal Operations Subsystem
* **`tasks`**: `id` (UUID PK), `tenant_id` (UUID FK), `user_id` (UUID FK), `title` (VARCHAR), `description` (TEXT), `category` (VARCHAR), `priority` (VARCHAR), `status` (VARCHAR INDEX), `due_date` (TIMESTAMPTZ INDEX), `created_at`, `updated_at`.
* **`finances`**: `id` (UUID PK), `tenant_id` (UUID FK), `type` (VARCHAR), `amount` (NUMERIC(12,2)), `category` (VARCHAR), `description` (TEXT), `trans_date` (DATE INDEX), `created_at`.
* **`productivity_logs`**: `id` (UUID PK), `user_id` (UUID FK), `log_date` (DATE INDEX), `productive_hours` (NUMERIC(4,2)), `screen_time_hours` (NUMERIC(4,2)), `category` (VARCHAR), `notes` (TEXT).
* **`health_logs`**: `id` (UUID PK), `user_id` (UUID FK), `log_date` (DATE UNIQUE), `water_ml` (INTEGER), `sleep_hours` (NUMERIC(4,2)), `workout_minutes` (INTEGER), `mood` (VARCHAR).

### 2.4 Autonomous Tool Layer & Execution
* **`jobs`**: `id` (UUID PK), `tenant_id` (UUID FK), `job_type` (VARCHAR INDEX), `status` (VARCHAR INDEX), `payload` (JSONB), `result` (JSONB), `retry_count` (INTEGER), `max_retries` (INTEGER), `error` (TEXT), `scheduled_at`, `started_at`, `completed_at`.
* **`approvals`**: `id` (UUID PK), `tenant_id` (UUID FK), `job_id` (UUID FK), `tool_name` (VARCHAR), `risk_level` (INTEGER), `description` (TEXT), `payload` (JSONB), `status` (VARCHAR INDEX), `reviewed_by` (UUID FK), `reviewed_at` (TIMESTAMPTZ).
* **`audit_logs`**: `id` (UUID PK), `tenant_id` (UUID FK), `user_id` (UUID FK), `correlation_id` (UUID INDEX), `agent_name` (VARCHAR), `tool_name` (VARCHAR), `risk_level` (INTEGER), `input_summary` (TEXT), `output_summary` (TEXT), `status` (VARCHAR), `latency_ms` (INTEGER), `model_used` (VARCHAR), `token_count` (INTEGER), `timestamp` (TIMESTAMPTZ INDEX).
* **`memories`**: `id` (UUID PK), `project_id` (UUID FK NULLABLE), `memory_type` (VARCHAR INDEX), `content` (TEXT), `confidence` (NUMERIC(3,2)), `metadata` (JSONB), `created_at` (TIMESTAMPTZ).
