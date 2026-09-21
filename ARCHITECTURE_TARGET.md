# OmniAgent Target Architecture Blueprint

## 1. System Vision & Paradigm
OmniAgent evolves into a modular, resilient, and observable Personal + Engineering AI Operating System.
The system is governed by a strict hierarchy:

```
USER (Telegram / Web Cockpit)
  ↓
Ingress Gateway (Cloudflare Tunnel + FastAPI + Auth)
  ↓
AI Orchestrator (Intent Classification + Context Resolution + Planner)
  ↓
Durable Job Queue (Redis + Async Workers)
  ↓
Specialized Workers (Personal, Engineering, Research)
  ↓
Controlled Tool Layer (Permissions Level 0-3, Validation, Audit Logs, HITL)
  ↓
Real Systems & State (PostgreSQL, Local/S3 Filesystem, GitHub, Hardware EDA)
```

## 2. Core Architectural Components

### 2.1 Ingress & Security Layer
- **Cloudflare Zero-Trust Ingress**: Tunnels HTTPS requests securely to internal ASGI port without public IP exposures.
- **FastAPI Gateway**: Handles HTTP routing, static UI serving, session tokens, and webhook ingresses.
- **Telegram Bot Polling**: Bi-directional asynchronous client bound strictly to authorized owner chat IDs.

### 2.2 Asynchronous Job Queue & Workers
- **Redis Broker**: Manages reliable FIFO queues for long-running engineering and crawler tasks.
- **Async Workers (ARQ / Celery)**:
  - `worker-personal`: Daily briefing generation, recurring finance summaries, habit monitoring.
  - `worker-engineering`: Datasheet crawling, PDF text extraction, pinout indexing, BOM audits.
  - `worker-research`: Web searches, technical document summaries, GitHub tracking.

### 2.3 Controlled Tool Layer (4-Tier Permissions)
Every agent action is routed through explicit, typed Tool abstractions:
- **Level 0 (Read-Only)**: `read_project`, `search_datasheets`, `list_tasks`. Auto-approved.
- **Level 1 (Low-Risk Creation)**: `create_task`, `add_note`, `log_water`. Auto-approved.
- **Level 2 (External Communications)**: `send_email`, `send_telegram`, `git_push`. Configurable confirmation.
- **Level 3 (Destructive / Financial)**: `delete_project`, `delete_datasheet`, `record_large_transaction`. **Mandatory Human-in-the-Loop (HITL) approval**.

### 2.4 Persistence & Memory System
- **PostgreSQL Database**: Replaces SQLite to ensure ACID transactions, foreign keys, multi-tenant fields (`tenant_id`, `user_id`), and JSONB structured metadata.
- **Object / File Storage**: Storage abstraction (`StorageProvider`) supporting both local filesystem vaults and AWS S3 buckets.
