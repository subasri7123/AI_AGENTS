# OmniAgent: Autonomous Multi-Agent & ReAct Architecture

## 1. Executive Summary & Design Philosophy
OmniAgent is an enterprise-grade, distributed Personal and Engineering Operating System designed to autonomously assist engineers, founders, and technical leaders. To guarantee high reliability, zero silent failures, and complete human control, the agent layer follows five core tenets:
1. **Separation of Concerns**: Specialization between life-management (Personal Agent), hardware/firmware execution (Work Agent), and generic multi-turn execution (ReAct Agent).
2. **ReAct Paradigm**: Explicit Reasoning (*Thought*) $\rightarrow$ Action (*Tool Invocation*) $\rightarrow$ Observation (*Synthesis*) loops.
3. **Defense-in-Depth Governance**: A 4-Tier Risk Classification system where destructive operations are intercepted by Human-in-the-Loop (HITL) gates.
4. **Resilient Multi-Provider LLM Routing**: Dynamic fallback across Google Gemini, Groq, OpenRouter, local Ollama, and deterministic rule engines.
5. **Decoupled Event-Driven Bus**: Asynchronous domain event publishing ensuring complete observability and zero tight coupling between agents and background queues.

---

## 2. Agent Topology & Architecture

```
                       ┌─────────────────────────┐
                       │  Telegram / Web / API   │
                       └────────────┬────────────┘
                                    │
                                    ▼
                       ┌─────────────────────────┐
                       │   OmniAgent Dispatcher  │
                       │   (core/registry.py)    │
                       └──────┬───────────┬──────┘
                              │           │
           ┌──────────────────┘           └──────────────────┐
           ▼                                                 ▼
┌─────────────────────┐                           ┌─────────────────────┐
│   Personal Agent    │                           │  Engineering Agent  │
│ - Tasks & Habits    │                           │ - KiCad & PCBs      │
│ - Hydration & Health│                           │ - Microcontrollers  │
│ - Daily Briefings   │                           │ - Datasheet Vault   │
│ - Expense Tracking  │                           │ - Firmware Milestones│
└──────────┬──────────┘                           └──────────┬──────────┘
           │                                                 │
           └──────────────────┬──────────────────────────────┘
                              ▼
                  ┌───────────────────────┐
                  │      ReAct Agent      │
                  │  (core/react_agent.py)│
                  └───────────┬───────────┘
                              │
          ┌───────────────────┴───────────────────┐
          ▼                                       ▼
┌──────────────────┐                    ┌──────────────────┐
│  Tool Registry   │                    │   HITL Gateway   │
│ (Level 0, 1, 2)  │                    │ (Level 3 Block)  │
└─────────┬────────┘                    └─────────┬────────┘
          │                                       │
          └───────────────────┬───────────────────┘
                              ▼
                    ┌───────────────────┐
                    │     Event Bus     │
                    │  (core/events.py) │
                    └───────────────────┘
```

---

## 3. The ReAct (Reasoning + Acting) Execution Loop
The `ReActAgent` implements an iterative execution loop bounded by a maximum iteration threshold (default: 5 iterations) to prevent runaway execution:
1. **Reasoning Step**: The agent evaluates the user prompt and previous conversation turns/observations.
2. **Tool Selection**: A candidate tool from `ToolRegistry` is selected along with its strictly typed Pydantic parameters.
3. **Risk & HITL Evaluation**:
   - If the tool is classified as **Level 3 (DESTRUCTIVE)** (such as deleting project workspaces or dropping tables), execution halts immediately.
   - A unique 8-character `ApprovalRequest` is minted and stored in `ApprovalManager`.
   - An `approval.requested` event is fired over the `EventBus`.
   - The user is notified via Telegram/API with direct `/approve <id>` or `/reject <id>` actions.
4. **Execution & Observation**:
   - For permitted actions (Levels 0, 1, 2), the tool is executed inside an isolated try/except block with execution time metrics.
   - An event `tool.<tool_name>.executed` is published to the `EventBus`.
   - The result observation is formatted and fed back for final user response synthesis.

---

## 4. Multi-Provider LLM Fallback Hierarchy
OmniAgent never halts or fails if an individual LLM provider is rate-limited, deprecated, or offline. The `LLMAdapter` implements a cascaded failover:

| Priority | Provider | Primary Models | Use Case |
|---|---|---|---|
| **1** | **Google Gemini** | `gemini-3.5-flash-lite`, `gemini-3.6-flash` | Ultra-fast primary reasoning, large context window |
| **2** | **Groq Cloud** | `llama-3.3-70b-versatile` | Ultra-low latency inference fallback |
| **3** | **OpenRouter** | `meta-llama/llama-3.2-3b-instruct:free` | Free multi-model aggregate gateway |
| **4** | **Local Ollama** | `qwen2.5:1.5b`, `llama3.2:1b` | Air-gapped on-premise fallback without Internet |
| **5** | **Rule Engine** | Deterministic Regex & Keyword Engine | 100% reliable local fallback when no LLM keys are configured |

---

## 5. Domain Event Catalog (`core/events.py`)
The system publishes domain events asynchronously with wildcard support:
- `task.created`, `task.completed`, `task.deleted`
- `project.created`, `project.deleted`
- `datasheet.vault.secured`
- `approval.requested`, `approval.approved`, `approval.rejected`
- `job.queued`, `job.completed`, `job.failed`
- `tool.*.executed`

Subscribers can listen to exact events (`project.created`) or wildcards (`task.*`, `*`) without tight coupling.
