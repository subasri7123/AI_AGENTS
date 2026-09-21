# OmniAgent: Autonomous Personal + Engineering AI Operating System

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688.svg)](https://fastapi.tiangolo.com)
[![Docker](https://img.shields.io/badge/docker-compose-2496ED.svg)](https://www.docker.com/)
[![Tests](https://img.shields.io/badge/tests-41%20passing-brightgreen.svg)]()

OmniAgent is a 24/7 autonomous, distributed personal and engineering artificial intelligence operating system. Built for engineers, founders, and technical creators, OmniAgent unifies daily life operations (tasks, habits, hydration, finances, daily briefings) with embedded hardware engineering (KiCad PCBs, firmware milestones, MCU architectures, and secure PDF datasheet vaults).

---

## 1. System Architecture

```mermaid
graph TD
    subgraph Clients["User Ingress"]
        TG["Telegram Client (@GowthamPersonalBot)"]
        WEB["Responsive Web Dashboard"]
        API["REST API Clients"]
        CF["Cloudflare Zero-Trust Tunnel"]
    end

    subgraph Gateway["OmniAgent Core Gateway"]
        AUTH["Auth & Chat Whitelist"]
        OBS["Telemetry Middleware (X-Correlation-ID)"]
        DISP["Agent Dispatcher (core/registry.py)"]
    end

    subgraph Agents["Specialized Autonomous Agents"]
        PA["Personal Agent (Habits, Tasks, Health, Finances)"]
        EA["Engineering Agent (KiCad, MCUs, Firmware, Datasheets)"]
        RA["ReAct Agent (Autonomous Tool Execution Loop)"]
    end

    subgraph Governance["Safety & Human-in-the-Loop (HITL)"]
        HITL["4-Tier Risk Gatekeeper (core/approvals.py)"]
        QUEUE["Durable Job Queue (core/queue.py)"]
        EVENT["Async Domain Event Bus (core/events.py)"]
    end

    subgraph Storage["Dual-Engine Storage & Vaults"]
        DB[("Dual Database (SQLite WAL / PostgreSQL)")]
        VAULT["Engineering Datasheet Vault (SHA-256 + Magic Bytes)"]
        MEM["Project Structured Memory (core/memory.py)"]
    end

    subgraph LLMs["Multi-Provider LLM Fallback"]
        GEMINI["Google Gemini (3.5-flash-lite / 3.6-flash)"]
        GROQ["Groq Cloud (llama-3.3-70b)"]
        OR["OpenRouter Gateway"]
        OLLAMA["Local Air-Gapped Ollama"]
        RULE["Deterministic Rule Engine"]
    end

    TG --> CF --> AUTH --> OBS --> DISP
    WEB --> OBS --> DISP
    API --> OBS --> DISP

    DISP --> PA
    DISP --> EA
    DISP --> RA

    RA --> HITL
    HITL --> QUEUE
    HITL --> EVENT

    PA --> DB
    EA --> VAULT
    EA --> MEM
    EA --> DB

    PA -.-> GEMINI
    EA -.-> GEMINI
    RA -.-> GEMINI
    GEMINI -.-> GROQ -.-> OR -.-> OLLAMA -.-> RULE
```

---

## 2. Autonomous ReAct Execution Flow

```mermaid
flowchart TD
    A[User Request] --> B[ReAct Reasoner]
    B --> C{Tool Required?}
    C -- No --> D[Generate Final Response]
    C -- Yes --> E{Risk Level >= 3?}
    E -- Yes --> F[Intercept: Mint Approval Request ID]
    F --> G[Emit approval.requested on Event Bus]
    G --> H[Notify Human via Telegram: /approve or /reject]
    E -- No --> I[Execute Tool via ToolRegistry]
    I --> J[Emit tool.executed on Event Bus]
    J --> K[Feed Observation to ReAct Reasoner]
    K --> B
```

---

## 3. Core Capabilities

### 🛠️ Hardware & Firmware Engineering
- **Component Datasheet Vault**: Downloads, validates magic bytes (`%PDF-`), calculates SHA-256 integrity hashes, and indexes datasheets under isolated project directories (`data/projects/<project>/datasheets/`).
- **Structured Project Memory**: Preserves MCU pinouts, I2C addresses, SPI clock dividers, power rails, and revision logs in persistent JSON schemas.
- **Milestone & Firmware Tracking**: Records boot logs, register configurations, FreeRTOS tasks, and RTOS queue configurations with timestamped history.

### 👤 Personal Operating System
- **Task & Deliverable Management**: Priority categorization (low, medium, high), due dates, and completion status.
- **Health & Hydration**: Daily water consumption tracking, sleep tracking, and workout logs.
- **Financial Tracking**: Inflow and outflow accounting with category classification and balance summaries.
- **Executive Morning Briefings**: Automated 8:00 AM daily briefings delivered to your Telegram with pending deliverables and health metrics.

### 🛡️ 4-Tier Risk Governance & HITL
| Tier | Classification | Behavior | Examples |
|---|---|---|---|
| **Tier 0** | Read-Only | Auto-executes immediately | Searching datasheets, checking tasks |
| **Tier 1** | Low-Risk Mutation | Auto-executes with audit logging | Adding task, logging water, logging expense |
| **Tier 2** | External Communication | Requires confirmation if configured | Sending outbound emails, git pushes |
| **Tier 3** | Destructive Actions | **Mandatory Human Approval** | Deleting project workspaces, dropping database tables |

---

## 4. Architecture Documentation Index

| Document | Purpose |
|---|---|
| [`ARCHITECTURE_AUDIT.md`](ARCHITECTURE_AUDIT.md) | Baseline inventory of all services, ports, schemas, security issues, and risks. |
| [`ARCHITECTURE_TARGET.md`](ARCHITECTURE_TARGET.md) | Multi-tenancy vision, queue topology, state machines, and scaling roadmap. |
| [`SECURITY_REVIEW.md`](SECURITY_REVIEW.md) | Threat modeling, SSRF prevention, path traversal locks, and Telegram authentication. |
| [`DATABASE_DESIGN.md`](DATABASE_DESIGN.md) | Dual-engine SQLite/PostgreSQL models, zero-loss migration utility, and indexing. |
| [`TOOL_LAYER_DESIGN.md`](TOOL_LAYER_DESIGN.md) | Standardized BaseTool architecture, risk levels, and Pydantic schemas. |
| [`ENGINEERING_KNOWLEDGE_DESIGN.md`](ENGINEERING_KNOWLEDGE_DESIGN.md) | Datasheet validation, SHA-256 hashing, and project structured memory. |
| [`AGENT_DESIGN.md`](AGENT_DESIGN.md) | ReAct loop design, multi-provider LLM fallback, and domain event bus. |
| [`OBSERVABILITY_DESIGN.md`](OBSERVABILITY_DESIGN.md) | Prometheus metrics, correlation IDs, subsystem health probes, and alerting. |
| [`MIGRATION_PLAN.md`](MIGRATION_PLAN.md) | Zero-downtime 12-phase migration roadmap. |

---

## 5. Quickstart & Deployment

### Option A: Docker Compose (Recommended for Production)

```bash
# 1. Clone repository
git clone https://github.com/subasri7123/AI_AGENTS.git
cd AI_AGENTS

# 2. Configure environment
cp .env.example .env
nano .env  # Add your TELEGRAM_BOT_TOKEN and GEMINI_API_KEY

# 3. Launch full stack (API, Worker, Postgres 16, Redis 7)
docker compose up -d

# 4. Check system health
curl http://localhost:8000/api/health
```

### Option B: Linux Systemd on AWS EC2

```bash
# 1. Setup virtualenv
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 2. Start with systemd
sudo systemctl enable personal-agent.service
sudo systemctl start personal-agent.service

# 3. View live logs
journalctl -u personal-agent.service -f
```

---

## 6. Telegram Bot Commands (@GowthamPersonalBot)

| Command | Description |
|---|---|
| `/start` | Launch interactive interface and overview |
| `/briefing` | Instant executive daily summary |
| `/tasks` | List pending deliverables and priorities |
| `/work` | View active engineering projects and firmware versions |
| `/react <instruction>` | Run autonomous multi-turn ReAct reasoning loop |
| `/approve <request_id>` | Approve a Tier-3 destructive operation |
| `/reject <request_id>` | Cancel and reject a Tier-3 destructive operation |
| `/model` | Inspect active LLM engine status |
| `/setkey <api_key>` | Configure or hot-swap your Google Gemini API key |

---

## 7. REST API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Multi-subsystem deep readiness healthcheck |
| `GET` | `/metrics` | Prometheus exposition format metrics |
| `POST` | `/api/react` | Execute autonomous ReAct reasoning and tool invocation |
| `GET` | `/api/events` | Inspect real-time domain event bus history |
| `GET` | `/api/approvals/pending` | List pending Human-in-the-Loop approval requests |
| `POST` | `/api/approvals/{id}/approve` | Confirm and execute an approval request |
| `POST` | `/api/approvals/{id}/reject` | Reject and cancel an approval request |
| `GET` | `/api/jobs` | Query durable background queue status |
| `POST` | `/api/jobs/{id}/cancel` | Cancel a queued or retrying background job |
| `GET` | `/api/work/projects` | List engineering workspaces |
| `POST` | `/api/work/datasheets/fetch` | Validate and store datasheet in secure vault |

---

## 8. License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
