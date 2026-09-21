# OmniAgent Controlled Phased Migration Plan

This plan outlines the zero-downtime, non-destructive migration roadmap for evolving OmniAgent from prototype to production enterprise standard.

## Phase Overview

- **Phase 0: System Audit & Inventory (COMPLETED)**
  - Full codebase inspection and architecture gap analysis.
- **Phase 1: Security Hardening & Pytest Test Suite (COMPLETED)**
  - Path traversal and SSRF protections applied.
  - Automated Pytest test harness established (15/15 tests passing).
- **Phase 2: PostgreSQL Migration & Schema Setup**
  - Define SQLAlchemy / SQLModel models and Alembic migrations.
  - Create `sqlite_to_postgres.py` data migration utility with zero data loss.
- **Phase 3 & 4: Redis & Async Background Workers**
  - Introduce Redis container.
  - Migrate datasheet harvesting and heavy jobs to async worker processes.
- **Phase 5 & 6: Formal Tool Layer & 4-Tier Permissions**
  - Decouple agent DB calls into explicit Tool schemas.
  - Build interactive Human-in-the-Loop (HITL) approval flow via Telegram and Web.
- **Phase 7 & 8: Engineering Knowledge & Project Memory**
  - SHA256 deduplication, MIME validation, and text extraction for datasheets.
  - Persistent project facts, design decisions, and technical constraint memory.
- **Phase 9 & 10: Event Bus & Multi-Provider ReAct Orchestrator**
  - Domain event bus (`project.created`, `datasheet.downloaded`).
  - True LLM Function Calling replacing brittle regex ladders.
- **Phase 11 & 12: Web Dashboard Telemetry & Production Docker Compose**
  - Real-time job status notifications in Web UI.
  - Production `docker-compose.yml` deploying api, workers, redis, postgres, and tunnel.
