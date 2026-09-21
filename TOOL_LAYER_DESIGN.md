# OmniAgent Controlled Tool Layer & Governance Architecture

## 1. Governance Principles
In OmniAgent, AI agents are prohibited from accessing arbitrary shell commands, raw filesystem operations, or direct database mutations. Every meaningful side effect is mediated through a formal **Tool Layer** equipped with:
1. Pydantic input/output schemas with runtime parameter validation.
2. 4-tier risk classification (Level 0 to Level 3).
3. Human-in-the-Loop (HITL) approval gateways for sensitive and destructive operations.
4. Comprehensive audit event emission (correlation ID, model, latency, status, error).

---

## 2. Risk Level Tiers

| Level | Classification | Examples | Approval Requirement |
|---|---|---|---|
| **Level 0** | **Read-Only / Pure Informational** | `read_project`, `search_datasheet`, `list_tasks`, `get_daily_briefing` | **Auto-Approved** |
| **Level 1** | **Low-Risk Local Mutation** | `create_task`, `add_note`, `log_water`, `log_milestone` | **Auto-Approved** (Configurable) |
| **Level 2** | **External Communication & Commits** | `send_email`, `send_telegram`, `git_push` | **Approval Required by Default** |
| **Level 3** | **Destructive / High Financial Impact** | `delete_project`, `delete_datasheet`, `high_value_expense` | **Mandatory Human-in-the-Loop Approval** |

---

## 3. Human-in-the-Loop (HITL) Approval Flow

```mermaid
sequenceDiagram
    participant User
    participant Agent as Specialized Agent
    participant Tool as Tool Gateway
    participant HITL as Approval Manager
    participant Sys as System / DB

    User->>Agent: "Delete project Fault_Analyser"
    Agent->>Tool: Invoke `delete_project(Fault_Analyser)`
    Tool->>Tool: Evaluate Risk Level (Level 3 - Destructive)
    Tool->>HITL: Register ApprovalRequest(id, tool, reason, params)
    HITL->>User: Alert via Telegram/Web ("Approval Required: Delete Project")
    Note over User: User inspects parameters & expected outcome
    alt User Approves
        User->>HITL: `/approve <id>` or Web UI Click
        HITL->>Tool: Release & Execute
        Tool->>Sys: Delete project record & archive folder
        Tool->>User: "Action confirmed & executed."
    else User Rejects
        User->>HITL: `/reject <id>`
        HITL->>Tool: Cancel Action
        Tool->>User: "Action rejected. No changes made."
    end
```
