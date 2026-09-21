# OmniAgent AI: Autonomous Multi-Agent Operating System

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-009688.svg)](https://fastapi.tiangolo.com)
[![Telegram](https://img.shields.io/badge/Telegram-Bot%20API-2CA5E0.svg)](https://core.telegram.org/bots)
[![Ollama](https://img.shields.io/badge/Ollama-Local%20LLM-black.svg)](https://ollama.ai)
[![Cloudflare Tunnel](https://img.shields.io/badge/Cloudflare-Zero%20Trust%20Tunnel-F38020.svg)](https://www.cloudflare.com/products/tunnel/)

**OmniAgent** is a production-grade, self-hosted, autonomous multi-agent operating system designed to run 24/7 on private infrastructure. It bridges the gap between daily lifestyle management (personal finance, habits, productivity, focus) and technical engineering orchestration (hardware PCB development, firmware tracking, automated component datasheet harvesting, and project documentation).

Interacting seamlessly via **Telegram** and a responsive **Web Dashboard** through an encrypted **Cloudflare HTTPS Tunnel**, OmniAgent operates proactively using local, private LLMs (Ollama) with automatic fallback to cloud intelligence (Groq, Google Gemini, OpenRouter).

---

## 1. System Architecture

```mermaid
flowchart TD
    subgraph Clients ["User Interaction Channels"]
        TG["Telegram Bot Client
(@GowthamPersonalBot)"]
        WEB["Responsive Dark-Mode Web Dashboard
(HTML5 / CSS3 / Vanilla JS)"]
        API_CLIENT["External REST API Consumer"]
    end

    subgraph Ingress ["Secure Ingress & Networking"]
        CF["Cloudflare Zero-Trust HTTPS Tunnel
(Public Encrypted Ingress)"]
        FASTAPI["FastAPI High-Performance Gateway
(Port 8000 / ASGI)"]
    end

    subgraph CoreEngine ["OmniAgent Orchestration Core"]
        ROUTER["Dynamic Multi-Agent Router
(Intent Classifier & Context Switcher)"]
        REGISTRY["Agent Registry & Lifecycle Manager"]
        SCHEDULER["APScheduler Background Worker
(24/7 Automated Proactive Cron)"]
        DB[(SQLite Persistent Database
Relational Schema & Foreign Keys)]
    end

    subgraph Agents ["Specialized Autonomous Agents"]
        PA["Personal Lifecycle Agent
• Tasks & Reminders
• Income & Expense Ledger
• Phone Screen Time vs Focus
• Hydration & Sleep Tracking
• Proactive Daily Briefings"]
        WA["Engineering & Work Agent
• PCB Design & Schematic Audits
• Firmware Architecture Tracking
• Automated Datasheet Crawler
• Local Project Component Vault
• Milestone & Work Logging"]
    end

    subgraph LLM_Layer ["Multi-Provider LLM Adapter"]
        OLLAMA["Local Ollama Instance
(Qwen 2.5 1.5B / 100% Free & Private)"]
        GROQ["Groq Cloud Adapter
(Llama 3.3 70B Versatile)"]
        GEMINI["Google Gemini Adapter
(Gemini 1.5 Flash)"]
        OPENROUTER["OpenRouter Adapter
(Llama 3.2 3B Free)"]
    end

    TG -->|Long Polling Async API| FASTAPI
    WEB -->|HTTPS / WSS| CF --> FASTAPI
    API_CLIENT -->|REST Requests| CF --> FASTAPI

    FASTAPI --> ROUTER
    ROUTER --> REGISTRY
    REGISTRY --> PA
    REGISTRY --> WA

    PA <--> DB
    WA <--> DB
    SCHEDULER -->|Scheduled Jobs| PA
    SCHEDULER -->|Scheduled Jobs| WA

    PA --> LLM_Layer
    WA --> LLM_Layer
    LLM_Layer --> OLLAMA
    LLM_Layer -.->|Fallback| GROQ
    LLM_Layer -.->|Fallback| GEMINI
    LLM_Layer -.->|Fallback| OPENROUTER
```

---

## 2. Multi-Agent Routing & Request Lifecycle

OmniAgent processes inbound queries through an intelligent two-tier classifier: high-speed heuristic keyword pattern matching combined with LLM semantic intent classification.

```mermaid
flowchart TD
    START(["Inbound User Prompt Received
(Telegram or Web Dashboard)"]) --> INGEST["FastAPI / Telegram Bot Handler"]
    INGEST --> ROUTER{"Multi-Agent Router
Intent Evaluation"}

    ROUTER -->|Keywords: pcb, firmware, datasheet, component, hardware, code| WORK_PATH["Dispatch to WorkAgent"]
    ROUTER -->|Keywords: expense, income, task, reminder, water, sleep, screen time| PERS_PATH["Dispatch to PersonalAgent"]
    ROUTER -->|Ambiguous Intent| LLM_CLASSIFY["LLM Intent Extraction
(Multi-Agent Context Analyzer)"]

    LLM_CLASSIFY -->|Technical / Engineering| WORK_PATH
    LLM_CLASSIFY -->|Personal / Routine| PERS_PATH

    subgraph WorkExecution ["Work Agent Processing"]
        WORK_PATH --> W_ACTION{"Determine Work Action"}
        W_ACTION -->|Datasheet Query| DS_ENGINE["Component Datasheet Engine
(Search & Download Pipeline)"]
        W_ACTION -->|Project Log| LOG_ENGINE["Append Milestone to Project History"]
        W_ACTION -->|General Hardware Guidance| LLM_HW["Generate Technical Analysis via LLM"]
    end

    subgraph PersonalExecution ["Personal Agent Processing"]
        PERS_PATH --> P_ACTION{"Determine Lifestyle Action"}
        P_ACTION -->|Finance| FIN_DB["Update Financial Ledger (Income/Expense)"]
        P_ACTION -->|Health| HLT_DB["Update Hydration / Sleep Logs"]
        P_ACTION -->|Productivity| PROD_DB["Record Phone Usage & Focus Hours"]
        P_ACTION -->|Daily Briefing| BR_GEN["Compile Comprehensive Day Summary"]
    end

    DS_ENGINE --> COMMIT_DB[("Commit State to SQLite Database")]
    LOG_ENGINE --> COMMIT_DB
    LLM_HW --> COMMIT_DB
    FIN_DB --> COMMIT_DB
    HLT_DB --> COMMIT_DB
    PROD_DB --> COMMIT_DB
    BR_GEN --> COMMIT_DB

    COMMIT_DB --> FORMAT["Markdown Response Formatter & Attachment Builder"]
    FORMAT --> OUT_TG["Deliver to Telegram Bot Channel"]
    FORMAT --> OUT_WEB["Broadcast to Real-Time Web Dashboard"]
    OUT_TG --> END_NODE(["Response Delivered to User"])
    OUT_WEB --> END_NODE
```

---

## 3. Engineering & Datasheet Harvester Pipeline

The **Work Agent** includes a dedicated component harvesting engine for embedded systems, PCB designers, and firmware engineers. When a datasheet is requested, the system automatically checks the local project vault, crawls official technical distributors/manufacturers, validates the PDF integrity, stores it in the project's local directory, and makes it instantly accessible via web and Telegram.

```mermaid
flowchart TD
    REQ(["User Request: 'Get datasheet for ESP32-WROOM-32 for project Fault_Analyser'"]) --> PARSE["Parse Component Name & Project Name"]
    PARSE --> LOCAL_CHECK{"Check Local Project Vault
`data/projects/<project>/datasheets/`"}

    LOCAL_CHECK -->|File Found in Cache| SERVE["Load Cached Datasheet Metadata"]
    LOCAL_CHECK -->|Not Found| WEB_HARVEST["Initiate Multi-Source Technical Crawler"]

    WEB_HARVEST --> CANDIDATES["Search Technical Portals & Direct Manufacturer Links
(Espressif, Texas Instruments, STMicroelectronics, Mouser, Alldatasheet)"]
    CANDIDATES --> FETCH["Download Candidate PDF Streams
(HTTPX Streaming Client with SSL Validation)"]
    FETCH --> VALIDATE{"Validate Header
Starts with `%PDF` & Size > 10KB?"}

    VALIDATE -->|Validation Failed| RETRY["Try Fallback Technical Mirror"]
    RETRY --> FETCH
    VALIDATE -->|Validation Passed| SAVE["Save to Project Datasheet Vault
`data/projects/<project>/datasheets/<part>.pdf`"]

    SAVE --> RECORD["Insert Record into `datasheets` Database Table
(Part, Local Path, File Size, Source URL, Timestamp)"]
    RECORD --> GEN_URL["Generate Local Gateway Download URL
`/api/work/download/<project>/<part>.pdf`"]
    SERVE --> GEN_URL

    GEN_URL --> NOTIFY["Send Confirmation with Direct Link & Specs Summary
(Attach document directly to Telegram if requested)"]
    NOTIFY --> DONE(["Datasheet Secured in Project Vault"])
```

---

## 4. Multi-Agent Capabilities Matrix

### 👤 Agent #1: Personal Lifecycle Agent
| Capability Area | Description | Sample Commands / Triggers |
|---|---|---|
| **Personal Finance** | Records incomes, expenses, categories, payment methods, and calculates net real-time balance. | `"Spent ₹350 for lunch on GPay"`, `"Received ₹15,000 freelance income"`, `"Show my finances"` |
| **Productivity & Focus** | Tracks phone usage, screen time, deep focus hours, and flags unproductive intervals. | `"Today screen time was 3 hours, focus 6 hours"`, `"Show productivity stats"` |
| **Health & Wellbeing** | Monitors hydration (glasses/ml), sleep duration, and gives proactive wellness recommendations. | `"Drank 2 glasses of water"`, `"Slept 7.5 hours last night"`, `"Show health status"` |
| **Tasks & Reminders** | Manages to-do items, deadlines, priority flags, and schedules proactive notifications. | `"Remind me to call the supplier at 5 PM"`, `"Add task: Review battery board layout"` |
| **Daily Briefings** | Synthesizes an executive morning and evening briefing summarizing pending tasks, focus targets, and budget. | `"Give me today's briefing"`, `/briefing` |

### 🛠️ Agent #2: Engineering & Work Agent
| Capability Area | Description | Sample Commands / Triggers |
|---|---|---|
| **PCB Engineering** | Tracks PCB revisions, schematics, stackups, power rails, differential pairs, and design review checkpoints. | `"Start PCB review for Fault_Analyser power stage"`, `"Updated schematic for 3.3V LDO"` |
| **Firmware Development** | Logs microcontroller firmware milestones, peripheral drivers, register mappings, and build statuses. | `"Added I2C driver for INA219 current sensor"`, `"Firmware milestone: FreeRTOS task scheduler verified"` |
| **Datasheet Harvester** | Automatically searches, downloads, validates, and archives component datasheets in local project folders. | `"Get datasheet for ESP32-WROOM-32"`, `"Download datasheet for INA219AIDR"` |
| **Project Vault** | Organizes schematics, firmware notes, datasheets, and logs in segregated per-project directories. | `data/projects/<Project_Name>/datasheets/` |

---

## 5. Technology Stack

- **Backend Framework**: [FastAPI](https://fastapi.tiangolo.com) (Python 3.10+ / 3.14 async ASGI)
- **Telegram Bot Framework**: [python-telegram-bot v22+](https://python-telegram-bot.org) (Async/Await long polling)
- **Database**: [SQLite 3](https://sqlite.org) with WAL (Write-Ahead Logging) and Foreign Key Constraints
- **Task Automation**: [APScheduler](https://apscheduler.readthedocs.io) (Background Job Scheduler)
- **Local AI Engine**: [Ollama](https://ollama.ai) running `qwen2.5:1.5b` (Zero cost, complete privacy)
- **Cloud AI Engine**: Groq API (`llama-3.3-70b-versatile`), Google Gemini API (`gemini-1.5-flash`), OpenRouter
- **Public Networking**: [Cloudflare Zero-Trust Tunnels](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/) (End-to-end encrypted HTTPS without open firewall ports)
- **Frontend Dashboard**: Vanilla HTML5 / CSS3 / JavaScript (Dark theme, responsive flexbox/grid layout)

---

## 6. Repository File Hierarchy

```
AI_AGENTS/
├── .env.example                     # Environment configuration template
├── .gitignore                       # Git ignore configuration for secrets and build files
├── LICENSE                          # MIT Open Source License
├── README.md                        # Comprehensive system documentation & architecture
├── requirements.txt                 # Production Python dependencies
├── config.py                        # Centralized system settings and environment loader
├── run_tunnel.py                    # Cloudflare Zero-Trust Tunnel automated launcher
│
├── agents/                          # Specialized Autonomous Agent Implementations
│   ├── personal_agent.py            # Personal agent (Finances, Productivity, Health, Tasks)
│   └── work_agent.py                # Work agent (PCB, Firmware, Automated Datasheet Vault)
│
├── api/                             # REST API & Web Server Endpoints
│   └── main.py                      # FastAPI application with static files and endpoints
│
├── bot/                             # Messaging Bot Client Interfaces
│   └── telegram_bot.py              # 24/7 Async Telegram Bot polling handler
│
├── core/                            # Core Framework Subsystems
│   ├── base_agent.py                # Abstract agent foundation class
│   ├── database.py                  # SQLite schema creation and relational helper functions
│   ├── llm_adapter.py               # Multi-provider LLM interface (Ollama / Groq / Gemini)
│   ├── registry.py                  # Dynamic agent registry and intent routing engine
│   └── scheduler.py                 # 24/7 Background cron and reminder scheduler
│
├── deploy/                          # Production Deployment Configurations
│   ├── personal-agent.service       # Systemd service for FastAPI and Telegram daemon
│   └── omniagent-tunnel.service     # Systemd service for Cloudflare HTTPS tunnel
│
├── scripts/                         # Automation & Maintenance Scripts
│   └── git_sync.sh                  # Automated git commit and push synchronization engine
│
└── web/                             # Real-Time Web User Interface
    ├── static/
    │   ├── app.js                   # Client-side reactivity, REST polling, and rendering
    │   └── style.css                # Modern dark-mode UI styling
    └── templates/
        └── index.html               # Responsive multi-tab dashboard layout
```

---

## 7. REST API Reference

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/chat` | Main multi-agent natural language chat dispatch endpoint. |
| `GET` | `/api/status` | Real-time system telemetry: agent states, active LLM, memory usage, uptime. |
| `GET` | `/api/tasks` | Retrieves all active and completed tasks. |
| `POST` | `/api/tasks` | Creates a new task or reminder. |
| `GET` | `/api/finances` | Retrieves total income, expenses, net balance, and recent transaction records. |
| `POST` | `/api/finances` | Adds a financial entry (income or expense). |
| `GET` | `/api/productivity` | Retrieves logged phone usage and deep focus hours. |
| `GET` | `/api/health` | Retrieves daily hydration count and sleep duration records. |
| `GET` | `/api/briefing` | Generates on-demand executive daily summary. |
| `GET` | `/api/work/projects` | Lists all active engineering projects. |
| `GET` | `/api/work/datasheets/{project_name}` | Lists all cached component datasheets for a project. |
| `GET` | `/api/work/download/{project_name}/{filename}` | Direct binary download endpoint for cached datasheets. |

---

## 8. Telegram Bot Commands

Connect with your bot on Telegram (e.g., `@GowthamPersonalBot`):

| Command | Action |
|---|---|
| `/start` | Introduces the agent system and displays quick action shortcuts. |
| `/status` | Reports live system status, memory footprint, and active AI engine. |
| `/briefing` | Triggers a real-time executive morning/daily summary. |
| `/help` | Displays conversational examples for finance, health, PCB, and datasheets. |

---

## 9. Quickstart & Deployment Guide

### Prerequisites
- Linux Server (Ubuntu 22.04 / 24.04 recommended, e.g., AWS EC2)
- Python 3.10+
- Git
- Ollama (optional for local LLM)

### 1. Clone & Set Up Environment
```bash
git clone https://github.com/subasri7123/AI_AGENTS.git
cd AI_AGENTS

python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### 2. Configure Environment Variables
```bash
cp .env.example .env
nano .env
```
Fill in your `TELEGRAM_BOT_TOKEN`, `USER_NAME`, and any optional API keys.

### 3. Start Locally for Development
```bash
# Start FastAPI and Telegram Bot
python3 -m uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload

# Start Cloudflare Public Tunnel (in a separate terminal)
python3 run_tunnel.py
```

---

## 10. Production 24/7 Daemon Deployment (Systemd)

To ensure OmniAgent runs continuously, recovers from server restarts, and stays operational 24/7:

```bash
# 1. Copy service configuration templates
sudo cp deploy/personal-agent.service /etc/systemd/system/
sudo cp deploy/omniagent-tunnel.service /etc/systemd/system/

# 2. Reload systemd daemon
sudo systemctl daemon-reload

# 3. Enable and start the services
sudo systemctl enable --now personal-agent.service
sudo systemctl enable --now omniagent-tunnel.service

# 4. Check service status
sudo systemctl status personal-agent.service
sudo systemctl status omniagent-tunnel.service
```

---

## 11. Automated Git Auto-Sync

OmniAgent includes a self-updating synchronization utility in `scripts/git_sync.sh` that checks for new changes, commits them with an automated UTC timestamp, and pushes them to GitHub.

### Setup Regular Auto-Sync via Cron
To run auto-sync every 6 hours (or any desired interval):

```bash
# Edit crontab
crontab -e

# Add the following entry:
0 */6 * * * /home/ubuntu/personal-ai-agent/scripts/git_sync.sh >> /home/ubuntu/personal-ai-agent/data/git_sync.log 2>&1
```

---

## 12. License

This project is licensed under the **MIT License** - see the [LICENSE](LICENSE) file for details.

Developed with ❤️ for autonomous personal lifestyle & hardware engineering management.
