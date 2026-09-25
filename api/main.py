import os
import logging
from contextlib import asynccontextmanager
from collections import deque
from typing import Optional, List, Dict, Any
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, File, UploadFile, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, PlainTextResponse, JSONResponse
import uuid
import time
from fastapi import Request
from pydantic import BaseModel

from config import settings, BASE_DIR, PUBLIC_URL_FILE
from core.database import init_db, DB
from core.registry import registry
from core.scheduler import agent_scheduler
from agents.personal_agent import PersonalAgent
from agents.work_agent import WorkAgent
from bot.telegram_bot import telegram_service
from core.observability import metrics_collector
from core.logging_config import configure_logging, correlation_id_ctx, get_logger

configure_logging(level=logging.INFO)
logger = get_logger("OmniAgent.API")

def update_env_file(key: str, value: str):
    env_path = BASE_DIR / ".env"
    if not env_path.exists():
        env_path.write_text(f'{key}="{value}"\n')
        return

    lines = env_path.read_text().splitlines()
    new_lines = []
    found = False
    for line in lines:
        if line.startswith(f"{key}="):
            new_lines.append(f'{key}="{value}"')
            found = True
        else:
            new_lines.append(line)
    if not found:
        new_lines.append(f'{key}="{value}"')
    env_path.write_text("\n".join(new_lines) + "\n")

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initializing OmniAgent Hub...")
    init_db()
    
    # Register Agents
    personal_agent = PersonalAgent()
    registry.register(personal_agent)
    
    work_agent = WorkAgent()
    registry.register(work_agent)
    
    # Default initial project
    if not DB.get_work_projects():
        DB.add_work_project(
            name="Fault_Analyser",
            description="Industrial Fault Analyser with ESP32 & PIC MCU",
            mcu_chip="ESP32-WROOM-32",
            pcb_revision="v4.0",
            firmware_version="v4.1.0",
            status="active"
        )
    
    agent_scheduler.start()
    await telegram_service.start()
    
    logger.info("OmniAgent Hub is online with Personal + Work Agents!")
    yield
    
    logger.info("Shutting down OmniAgent Hub...")
    await telegram_service.stop()
    agent_scheduler.stop()

app = FastAPI(
    title="OmniAgent Hub",
    description="Multi-Agent AI System for Personal Life & Work (PCB, Firmware, Hardware)",
    version="1.2.0",
    lifespan=lifespan
)

from api.routes.files import router as files_router
app.include_router(files_router)
from api.routes.finance_activity import router as finance_activity_router
app.include_router(finance_activity_router)
from api.routes.news import router as news_router
app.include_router(news_router)
from api.routes.auth import router as auth_router
app.include_router(auth_router)

from core.security.middleware import SecurityHeadersMiddleware, RateLimitMiddleware
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RateLimitMiddleware)

ALLOWED_ORIGINS = ["http://localhost:8000", "http://127.0.0.1:8000"]
public_url_file = BASE_DIR / "data" / "public_url.txt"
if public_url_file.exists():
    tunnel_url = public_url_file.read_text().strip()
    if tunnel_url:
        ALLOWED_ORIGINS.append(tunnel_url)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def telemetry_middleware(request: Request, call_next):
    correlation_id = request.headers.get("X-Correlation-ID") or str(uuid.uuid4())
    token = correlation_id_ctx.set(correlation_id)
    request.state.correlation_id = correlation_id
    start_time = time.perf_counter()
    try:
        response = await call_next(request)
    finally:
        correlation_id_ctx.reset(token)
    duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
    response.headers["X-Correlation-ID"] = correlation_id
    response.headers["X-Process-Time"] = f"{duration_ms}ms"
    metrics_collector.record_request(request.method, request.url.path, response.status_code, duration_ms)
    return response

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    correlation_id = getattr(request.state, "correlation_id", correlation_id_ctx.get() or str(uuid.uuid4()))
    logger.error(f"Unhandled system error [cid:{correlation_id}]: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        headers={"X-Correlation-ID": correlation_id},
        content={
            "error": "InternalServerError",
            "message": "An unexpected system error occurred. Please reference the correlation ID.",
            "correlation_id": correlation_id
        }
    )

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    correlation_id = getattr(request.state, "correlation_id", correlation_id_ctx.get() or str(uuid.uuid4()))
    return JSONResponse(
        status_code=exc.status_code,
        headers={"X-Correlation-ID": correlation_id},
        content={
            "error": exc.detail if isinstance(exc.detail, str) else "HttpError",
            "message": exc.detail if isinstance(exc.detail, str) else str(exc.detail),
            "correlation_id": correlation_id
        }
    )



# Pydantic Models
class ChatRequest(BaseModel):
    message: str
    agent_id: Optional[str] = None

class TaskCreate(BaseModel):
    title: str
    description: Optional[str] = ""
    category: Optional[str] = "Personal"
    priority: Optional[str] = "medium"
    due_date: Optional[str] = ""

class TaskUpdate(BaseModel):
    status: str

class ReminderCreate(BaseModel):
    title: str
    remind_time: str
    repeat: Optional[str] = "none"

class NoteCreate(BaseModel):
    title: str
    content: str
    category: Optional[str] = "Personal"
    tags: Optional[str] = ""

class MemoryCreate(BaseModel):
    category: str
    content: str
    key: Optional[str] = ""
    project_name: Optional[str] = ""
    importance: Optional[int] = 5
    sensitivity: Optional[str] = "normal"

class MemoryUpdate(BaseModel):
    content: str

class FinanceCreate(BaseModel):
    type: str
    amount: float
    category: Optional[str] = "General"
    description: Optional[str] = ""
    date: Optional[str] = ""

class ProductivityCreate(BaseModel):
    productive_hours: Optional[float] = 0.0
    screen_time_hours: Optional[float] = 0.0
    category: Optional[str] = "Focus Work"
    notes: Optional[str] = ""

class HealthUpdate(BaseModel):
    water_ml: Optional[int] = None
    sleep_hours: Optional[float] = None
    workout_minutes: Optional[int] = None
    workout_type: Optional[str] = None
    steps: Optional[int] = None
    mood: Optional[str] = None

class WaterAdd(BaseModel):
    amount_ml: Optional[int] = 250

class ProjectCreate(BaseModel):
    name: str
    description: Optional[str] = ""
    mcu_chip: Optional[str] = "ESP32"
    pcb_revision: Optional[str] = "v1.0"
    firmware_version: Optional[str] = "v1.0.0"
    status: Optional[str] = "in_progress"

class DatasheetFetch(BaseModel):
    part_number: str
    project_name: Optional[str] = "Fault_Analyser"

class WorkLogCreate(BaseModel):
    project_name: str
    log_type: str
    title: str
    details: Optional[str] = ""

class SettingsUpdate(BaseModel):
    default_llm_provider: Optional[str] = None
    groq_api_key: Optional[str] = None
    gemini_api_key: Optional[str] = None
    telegram_bot_token: Optional[str] = None
    telegram_bot_username: Optional[str] = None
    telegram_chat_id: Optional[str] = None

# --- CORE ENDPOINTS ---

# --- DURABLE JOB QUEUE ENDPOINTS ---
from core.queue import job_queue


# --- APPROVALS ENDPOINTS (HITL) ---
from core.approvals import approval_manager

@app.get("/api/approvals/pending")
async def list_pending_approvals_endpoint(user_id: Optional[str] = None):
    from core.audit import list_pending_approvals
    approvals = await list_pending_approvals(user_id=user_id)
    # Also include in-memory pending if any
    mem_pending = approval_manager.list_pending()
    combined = list(approvals)
    for m in mem_pending:
        if not any(str(c.get("id")) == str(m.get("id")) for c in combined):
            combined.append(m)
    return {"status": "success", "count": len(combined), "pending": combined, "approvals": combined}

@app.post("/api/approvals/{req_id}/approve")
async def approve_request(req_id: str):
    from core.audit import resolve_approval
    try:
        aid = int(req_id)
        ok = await resolve_approval(aid, resolved_by="user", approved=True)
        if ok:
            return {"success": True, "message": f"Request {req_id} approved."}
    except ValueError:
        pass
    res = await approval_manager.approve(req_id)
    return res

@app.post("/api/approvals/{req_id}/reject")
async def reject_request(req_id: str):
    from core.audit import resolve_approval
    try:
        aid = int(req_id)
        ok = await resolve_approval(aid, resolved_by="user", approved=False)
        if ok:
            return {"success": True, "message": f"Request {req_id} rejected."}
    except ValueError:
        pass
    res = approval_manager.reject(req_id)
    return res


@app.get("/api/jobs")
async def list_jobs(limit: int = 50):
    return {"jobs": job_queue.list_jobs(limit=limit)}

@app.get("/api/jobs/{job_id}")
async def get_job_status(job_id: str):
    job = job_queue.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
    return {"job": job.to_dict()}

@app.post("/api/jobs/{job_id}/cancel")
async def cancel_job(job_id: str):
    ok = job_queue.cancel_job(job_id)
    if not ok:
        raise HTTPException(status_code=400, detail="Cannot cancel job: job not found or not in cancellable state")
    return {"success": True, "job_id": job_id}

@app.post("/api/react")
async def execute_react(req: Dict[str, Any]):
    prompt = req.get("prompt", "").strip()
    if not prompt:
        raise HTTPException(status_code=400, detail="Prompt is required")
    from core.react_agent import react_agent
    result = await react_agent.execute_step(prompt, user_id="api_client")
    return result

@app.get("/api/events")
async def list_events(limit: int = 50):
    from core.events import event_bus
    return {"events": event_bus.get_history(limit=limit)}

@app.get("/metrics", response_class=PlainTextResponse)
async def get_prometheus_metrics():
    return PlainTextResponse(metrics_collector.generate_prometheus_metrics(), media_type="text/plain; version=0.0.4")

import datetime
from collections import deque
import os

health_history = deque(maxlen=10)

@app.get("/api/health")
async def health():
    import datetime
    import os
    from core.database import DB, get_db_connection
    from core.redis_client import redis_client
    from core.scheduler import agent_scheduler
    from bot.telegram_bot import telegram_service
    from config import settings
    from core.queue import job_queue

    now = datetime.datetime.now(datetime.timezone.utc)
    
    # API
    from core.observability import metrics_collector
    api_stats = {"status": "healthy", "uptime_seconds": metrics_collector.get_uptime_seconds()}

    def execute_query(q):
        conn = get_db_connection()
        c = conn.cursor()
        c.execute(q)
        res = c.fetchone()[0]
        conn.close()
        return res

    # DB
    db_status = "failed"
    db_size = 0.0
    try:
        execute_query("SELECT COUNT(*) FROM tasks")
        db_status = "healthy"
        db_path = "data/agent.db"
        if os.path.exists(db_path):
            db_size = round(os.path.getsize(db_path) / (1024 * 1024), 2)
    except Exception as e:
        db_path = "data/agent.db"
    db_stats = {"status": db_status, "type": "sqlite", "path": db_path, "size_mb": db_size}

    # Redis
    redis_status = "not_configured"
    redis_url = settings.REDIS_URL or "redis://localhost:6379"
    if redis_client:
        try:
            import redis
            r = redis.Redis.from_url(settings.REDIS_URL or "redis://localhost:6379/0", socket_connect_timeout=1)
            r.ping()
            redis_status = "healthy"
        except Exception:
            redis_status = "failed"
    redis_stats = {"status": redis_status, "url": redis_url}

    # Scheduler
    sched_status = "healthy" if agent_scheduler.scheduler.running else "failed"
    active_jobs = len(agent_scheduler.scheduler.get_jobs())
    next_rem = None
    for j in agent_scheduler.scheduler.get_jobs():
        if "reminder" in j.id.lower() or j.id == "check_reminders":
            next_rem = j.next_run_time.isoformat() if j.next_run_time else None
            break
    if not next_rem:
        next_rem = now.isoformat() # fallback
    sched_stats = {"status": sched_status, "active_jobs": active_jobs, "next_reminder_check": next_rem}

    # Telegram
    tg_status = "not_configured"
    if settings.TELEGRAM_BOT_TOKEN:
        tg_status = "healthy" if getattr(telegram_service, '_running', False) else "failed"
    tg_stats = {"status": tg_status, "polling": getattr(telegram_service, '_running', False)}

    # Email
    email_status = "not_configured"
    if getattr(settings, 'IMAP_HOST', None) and getattr(settings, 'EMAIL_USERNAME', None):
        email_status = "healthy"
    email_stats = {"status": email_status, "last_sync": None}

    # News
    news_status = "healthy"
    try:
        feeds = DB.get_news_feeds() if hasattr(DB, 'get_news_feeds') else []
        feed_count = len(feeds)
    except Exception:
        feed_count = 0
    news_stats = {"status": news_status, "feed_count": feed_count, "last_fetch": None}

    # LLM
    llm_status = "not_configured"
    provider = getattr(settings, 'DEFAULT_LLM_PROVIDER', 'unknown')
    if getattr(settings, 'GEMINI_API_KEY', None) or getattr(settings, 'GROQ_API_KEY', None):
        llm_status = "configured"
    llm_stats = {"status": llm_status, "provider": provider}

    # Storage
    s3_config = bool(getattr(settings, 'AWS_ACCESS_KEY_ID', None) and getattr(settings, 'S3_BUCKET', None))
    storage_stats = {"status": "local", "s3_configured": s3_config}

    # Backup
    backup_stats = {"status": "not_run", "last_backup": None}

    # Memory
    mem_status = "healthy"
    mem_count = 0
    try:
        mem_count = execute_query("SELECT COUNT(*) FROM memory")
    except Exception:
        pass
    mem_stats = {"status": mem_status, "record_count": mem_count}

    # RAG
    rag_stats = {"status": "healthy"}

    # Counts
    pending_approvals = 0
    try:
        pending_approvals = execute_query("SELECT COUNT(*) FROM tasks WHERE status='pending_approval'")
    except Exception:
        pass
    
    dead_letter_jobs = 0
    if hasattr(job_queue, 'dead_letter'):
        dead_letter_jobs = len(job_queue.dead_letter)
        
    active_reminders = 0
    try:
        active_reminders = execute_query("SELECT COUNT(*) FROM reminders WHERE status='CREATED' OR status='active'")
    except Exception:
        pass

    # Overall Status
    # Only DB is truly critical — all others = degraded when failed
    if db_status == "failed":
        overall = "critical"
    elif "failed" in [redis_status, sched_status, tg_status] or "degraded" in [redis_status, sched_status, tg_status]:
        overall = "degraded"
    else:
        overall = "healthy"

    result = {
        "status": overall,
        "timestamp": now.isoformat() + "Z",
        "version": "1.2.0",
        "active_agents": len(registry.list_agents()) if hasattr(registry, 'list_agents') else 2,
        "subsystems": {
            "api": api_stats,
            "database": db_stats,
            "redis": redis_stats,
            "scheduler": sched_stats,
            "telegram": tg_stats,
            "email": email_stats,
            "news": news_stats,
            "llm": llm_stats,
            "storage": storage_stats,
            "backup": backup_stats,
            "memory": mem_stats,
            "rag": rag_stats
        },
        "pending_approvals": pending_approvals,
        "dead_letter_jobs": dead_letter_jobs,
        "active_reminders": active_reminders
    }
    
    health_history.appendleft(result)
    return result

@app.get("/api/health/history")
async def health_history_endpoint():
    return list(health_history)

@app.get("/api/public-info")
async def get_public_info():
    pub_url = ""
    if PUBLIC_URL_FILE.exists():
        try:
            pub_url = PUBLIC_URL_FILE.read_text().strip()
        except Exception:
            pass
    if not pub_url:
        pub_url = "http://16.16.124.247"

    tg_username = settings.TELEGRAM_BOT_USERNAME.strip().lstrip("@")
    tg_link = f"https://t.me/{tg_username}" if tg_username else ""
    return {
        "public_url": pub_url,
        "telegram_link": tg_link,
        "telegram_username": tg_username,
        "is_telegram_active": bool(telegram_service._running)
    }

@app.get("/api/agents")
async def list_agents():
    return {"agents": registry.list_agents()}

@app.post("/api/chat")
async def chat(req: ChatRequest):
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")
    result = await registry.dispatch(req.message, agent_id=req.agent_id)
    return result

@app.get("/api/chat/history")
async def get_chat_history(agent_id: str = "personal_agent"):
    return {"history": DB.get_chat_history(agent_id=agent_id, limit=50)}

# --- WORK & ENGINEERING ENDPOINTS ---
@app.get("/api/work/projects")
async def get_work_projects():
    return {"projects": DB.get_work_projects()}

@app.post("/api/work/projects")
async def create_work_project(proj: ProjectCreate):
    agent = registry.get_agent("work_agent")
    if agent and hasattr(agent, "tool_create_project"):
        return await agent.tool_create_project(
            name=proj.name,
            description=proj.description or "",
            mcu_chip=proj.mcu_chip or "ESP32",
            pcb_revision=proj.pcb_revision or "v1.0",
            firmware_version=proj.firmware_version or "v1.0.0"
        )
    return DB.add_work_project(name=proj.name, description=proj.description or "", mcu_chip=proj.mcu_chip or "ESP32", pcb_revision=proj.pcb_revision or "v1.0")

@app.delete("/api/work/projects/{project_id}")
async def delete_work_project(project_id: int):
    ok = DB.delete_work_project(project_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Project not found")
    return {"success": True, "project_id": project_id}

@app.get("/api/work/datasheets")
async def get_datasheets(project_name: Optional[str] = None):
    return {"datasheets": DB.get_datasheets(project_name=project_name)}

@app.post("/api/work/datasheets/fetch")
async def fetch_datasheet(req: DatasheetFetch):
    agent = registry.get_agent("work_agent")
    if agent and hasattr(agent, "tool_fetch_datasheet"):
        return await agent.tool_fetch_datasheet(part_number=req.part_number, project_name=req.project_name or "Fault_Analyser")
    raise HTTPException(status_code=500, detail="Work agent unavailable")

@app.delete("/api/work/datasheets/{ds_id}")
async def delete_datasheet(ds_id: int):
    ok = DB.delete_datasheet(ds_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Datasheet record not found")
    return {"success": True, "datasheet_id": ds_id}

@app.get("/api/work/logs")
async def get_work_logs(project_name: Optional[str] = None):
    return {"logs": DB.get_work_logs(project_name=project_name)}

@app.post("/api/work/logs")
async def create_work_log(log: WorkLogCreate):
    return DB.add_work_log(
        project_name=log.project_name,
        log_type=log.log_type,
        title=log.title,
        details=log.details or ""
    )

@app.get("/datasheets/{project_name}/{filename}")
async def get_datasheet_file(project_name: str, filename: str):
    # Security: Strict Path Traversal Sanitization
    projects_base = (BASE_DIR / "data" / "projects").resolve()
    safe_project = Path(project_name).name
    safe_filename = Path(filename).name
    target_path = (projects_base / safe_project / "datasheets" / safe_filename).resolve()
    
    if not target_path.is_relative_to(projects_base) or not target_path.exists() or not target_path.is_file():
        raise HTTPException(status_code=404, detail="Datasheet not found or invalid path")
    return FileResponse(str(target_path), media_type="application/pdf", filename=safe_filename)

# --- FINANCES ---
@app.get("/api/finances")
async def get_finances(trans_type: Optional[str] = None):
    transactions = DB.get_finances(trans_type=trans_type, limit=50)
    summary = DB.get_finance_summary()
    return {"transactions": transactions, "summary": summary}

@app.post("/api/finances")
async def create_finance(f: FinanceCreate):
    return DB.add_finance(
        trans_type=f.type,
        amount=f.amount,
        category=f.category or "General",
        description=f.description or "",
        trans_date=f.date or ""
    )

@app.delete("/api/finances/{trans_id}")
async def delete_finance(trans_id: int):
    ok = DB.delete_finance(trans_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return {"success": True, "trans_id": trans_id}

# --- PRODUCTIVITY ---
@app.get("/api/productivity")
async def get_productivity():
    logs = DB.get_productivity_logs(limit=30)
    summary = DB.get_productivity_summary()
    return {"logs": logs, "summary": summary}

@app.post("/api/productivity")
async def create_productivity(p: ProductivityCreate):
    return DB.log_productivity(
        productive_hours=p.productive_hours or 0.0,
        screen_time_hours=p.screen_time_hours or 0.0,
        category=p.category or "Focus Work",
        notes=p.notes or ""
    )

# --- HEALTH ---
@app.get("/api/health-tracker")
async def get_health_tracker():
    today = DB.get_today_health()
    history = DB.get_health_logs(limit=7)
    return {"today": today, "history": history}

@app.post("/api/health-tracker")
async def update_health_tracker(h: HealthUpdate):
    return DB.update_health(
        water_ml=h.water_ml,
        sleep_hours=h.sleep_hours,
        workout_minutes=h.workout_minutes,
        workout_type=h.workout_type,
        steps=h.steps,
        mood=h.mood
    )

@app.post("/api/health-tracker/water")
async def add_water_quick(w: WaterAdd):
    return DB.add_water(amount_ml=w.amount_ml or 250)

# --- TASKS & REMINDERS ---
@app.get("/api/tasks")
async def get_tasks(status: Optional[str] = None, category: Optional[str] = None):
    return {"tasks": DB.get_tasks(status=status, category=category)}

@app.post("/api/tasks")
async def create_task(task: TaskCreate):
    return DB.add_task(title=task.title, description=task.description or "", category=task.category or "Personal", priority=task.priority or "medium", due_date=task.due_date or "")

@app.patch("/api/tasks/{task_id}")
async def update_task(task_id: int, update: TaskUpdate):
    ok = DB.update_task_status(task_id, update.status)
    if not ok:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"success": True, "task_id": task_id, "status": update.status}

@app.delete("/api/tasks/{task_id}")
async def delete_task(task_id: int):
    ok = DB.delete_task(task_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"success": True, "task_id": task_id}

@app.get("/api/reminders")
async def get_reminders(status: Optional[str] = None):
    return {"reminders": DB.get_reminders(status=status)}

@app.post("/api/reminders")
async def create_reminder(rem: ReminderCreate):
    return DB.add_reminder(title=rem.title, remind_time=rem.remind_time, repeat=rem.repeat or "none")

@app.delete("/api/reminders/{reminder_id}")
async def delete_reminder(reminder_id: int):
    ok = DB.delete_reminder(reminder_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Reminder not found")
    return {"success": True, "reminder_id": reminder_id}

@app.get("/api/notes")
async def get_notes(search: Optional[str] = None):
    return {"notes": DB.get_notes(search=search)}

@app.post("/api/notes")
async def create_note(note: NoteCreate):
    return DB.add_note(title=note.title, content=note.content, category=note.category or "Personal", tags=note.tags or "")

@app.delete("/api/notes/{note_id}")
async def delete_note(note_id: int):
    ok = DB.delete_note(note_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Note not found")
    return {"success": True, "note_id": note_id}

@app.get("/api/briefing")
async def get_briefing():
    agent = registry.get_agent("personal_agent")
    if hasattr(agent, "tool_get_daily_briefing"):
        return await agent.tool_get_daily_briefing()
    return {"status": "error", "message": "Personal agent not found"}

# Memory System Endpoints (Phase 4)
@app.get("/api/memory")
async def list_memories_endpoint(category: Optional[str] = None, project_name: Optional[str] = None):
    from core.memory.manager import memory_manager
    return {"memories": await memory_manager.list_memories(category=category, project_name=project_name)}

@app.post("/api/memory")
async def create_memory_endpoint(mem: MemoryCreate):
    from core.memory.manager import memory_manager, MemorySecurityException
    try:
        stored = await memory_manager.store(
            category=mem.category,
            content=mem.content,
            key=mem.key or "",
            project_name=mem.project_name or "",
            importance=mem.importance or 5,
            sensitivity=mem.sensitivity or "normal"
        )
        return {"status": "success", "memory": stored}
    except MemorySecurityException as e:
        raise HTTPException(status_code=400, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

@app.get("/api/memory/search")
async def search_memory_endpoint(q: str, category: Optional[str] = None, project_name: Optional[str] = None):
    from core.memory.manager import memory_manager
    results = await memory_manager.semantic_search(query=q, category=category, project_name=project_name)
    return {"results": results}

@app.get("/api/memory/{memory_id}")
async def get_memory_endpoint(memory_id: int):
    from core.memory.manager import memory_manager
    item = await memory_manager.get_by_id(memory_id)
    if not item:
        raise HTTPException(status_code=404, detail="Memory not found")
    return {"memory": item}

@app.put("/api/memory/{memory_id}")
async def update_memory_endpoint(memory_id: int, up: MemoryUpdate):
    from core.memory.manager import memory_manager, MemorySecurityException
    try:
        updated = await memory_manager.update(memory_id, up.content)
        if not updated:
            raise HTTPException(status_code=404, detail="Memory not found")
        return {"status": "success", "memory": updated}
    except MemorySecurityException as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.delete("/api/memory/{memory_id}")
async def delete_memory_endpoint(memory_id: int):
    from core.memory.manager import memory_manager
    ok = await memory_manager.delete(memory_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Memory not found")
# ==============================================================================
# Phase 7: Audit, Governance & Approvals Endpoints
# ==============================================================================
@app.get("/api/audit/logs")
async def get_audit_logs(
    user_id: Optional[str] = None,
    action: Optional[str] = None,
    tool: Optional[str] = None,
    limit: int = 50
):
    from core.audit import audit_logger
    logs = await audit_logger.query(user_id=user_id, action=action, tool=tool, limit=limit)
    return {"status": "success", "count": len(logs), "logs": logs}

class ResolveApprovalRequest(BaseModel):
    approved: bool
    resolved_by: str = "user"

@app.post("/api/approvals/{approval_id}/resolve")
async def resolve_approval_endpoint(approval_id: int, req: ResolveApprovalRequest):
    from core.audit import resolve_approval
    ok = await resolve_approval(approval_id, resolved_by=req.resolved_by, approved=req.approved)
    if not ok:
        raise HTTPException(status_code=404, detail="Approval request not found")
    return {"status": "success", "approval_id": approval_id, "resolved": True, "approved": req.approved}

@app.get("/api/tools")
async def get_registered_tools():
    from core.tools.registry import tool_registry
    tools = tool_registry.list_tools()
    return {
        "status": "success",
        "count": len(tools),
        "tools": [
            {
                "name": t.name,
                "description": t.description,
                "risk_level": t.risk_level,
                "requires_approval": t.requires_approval,
                "timeout_seconds": t.timeout_seconds
            }
            for t in tools
        ]
    }

# ==============================================================================
# Phase 8: Knowledge Vault & Engineering RAG Endpoints
# ==============================================================================
@app.get("/api/knowledge")
async def list_knowledge_documents(project_name: Optional[str] = None):
    from core.knowledge.vault import knowledge_vault
    docs = await knowledge_vault.list_documents(project_name=project_name)
    return {"status": "success", "count": len(docs), "documents": docs}

@app.post("/api/knowledge/upload")
async def upload_knowledge_document(
    file: UploadFile = File(...),
    component: str = Form(""),
    manufacturer: str = Form(""),
    revision: str = Form("v1.0"),
    project_name: str = Form("")
):
    from core.knowledge.vault import knowledge_vault
    uploads_dir = BASE_DIR / "uploads" / "datasheets"
    uploads_dir.mkdir(parents=True, exist_ok=True)
    dest_path = uploads_dir / file.filename
    with open(dest_path, "wb") as f:
        content = await file.read()
        f.write(content)

    meta = {
        "component": component,
        "manufacturer": manufacturer,
        "revision": revision,
        "project_name": project_name
    }
    try:
        res = await knowledge_vault.ingest_document(str(dest_path), metadata=meta)
        return {"status": "success", "document": res}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/knowledge/search")
async def search_knowledge(q: str, project_name: Optional[str] = None, limit: int = 5):
    from core.knowledge.vault import knowledge_vault
    results = await knowledge_vault.search(query=q, project_name=project_name, limit=limit)
    return {"status": "success", "query": q, "count": len(results), "results": results}

class AskKnowledgeRequest(BaseModel):
    query: str
    project_name: Optional[str] = None

@app.post("/api/knowledge/ask")
async def ask_knowledge(req: AskKnowledgeRequest):
    from core.knowledge.vault import knowledge_vault
    answer = await knowledge_vault.get_answer_with_provenance(query=req.query, project_name=req.project_name)
    return {"status": "success", "data": answer}

@app.delete("/api/knowledge/{doc_id}")
async def delete_knowledge_document(doc_id: int):
    from core.knowledge.vault import knowledge_vault
    ok = await knowledge_vault.delete_document(doc_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Document not found")
    return {"status": "success", "deleted_id": doc_id}

# ==============================================================================
# Phase 11 & 12: Multimodal Schematic & Image Analysis Endpoints
# ==============================================================================
@app.post("/api/image/analyze")
async def analyze_hardware_image(
    file: UploadFile = File(...),
    query: str = Form("Analyze this hardware image. Identify components and any defects.")
):
    from core.processing.image_processor import image_processor
    content = await file.read()
    try:
        res = await image_processor.process(
            image_bytes=content,
            query=query,
            filename=file.filename
        )
        return {"status": "success", "analysis": res.to_dict(), "report": res.format_report()}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/schematic/analyze")
async def analyze_schematic_endpoint(
    file: UploadFile = File(...),
    project_context: str = Form("Fault_Analyser")
):
    from core.processing.schematic_analyzer import schematic_analyzer
    uploads_dir = BASE_DIR / "uploads" / "schematics"
    uploads_dir.mkdir(parents=True, exist_ok=True)
    dest_path = uploads_dir / file.filename
    with open(dest_path, "wb") as f:
        content = await file.read()
        f.write(content)
    try:
        res = await schematic_analyzer.analyze(str(dest_path), project_context=project_context)
        return {"status": "success", "analysis": res.to_dict(), "report": res.format_report()}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/settings")



async def get_settings():
    return {
        "user_name": settings.USER_NAME,
        "user_timezone": settings.USER_TIMEZONE,
        "default_llm_provider": settings.DEFAULT_LLM_PROVIDER,
        "has_groq_key": bool(settings.GROQ_API_KEY),
        "has_gemini_key": bool(settings.GEMINI_API_KEY),
        "telegram_bot_username": settings.TELEGRAM_BOT_USERNAME,
        "telegram_configured": bool(settings.TELEGRAM_BOT_TOKEN),
        "is_telegram_active": bool(telegram_service._running)
    }

@app.post("/api/settings")
async def update_settings(up: SettingsUpdate):
    if up.default_llm_provider:
        settings.DEFAULT_LLM_PROVIDER = up.default_llm_provider
        update_env_file("DEFAULT_LLM_PROVIDER", up.default_llm_provider)

    if up.groq_api_key:
        settings.GROQ_API_KEY = up.groq_api_key
        update_env_file("GROQ_API_KEY", up.groq_api_key)

    if up.gemini_api_key:
        settings.GEMINI_API_KEY = up.gemini_api_key
        update_env_file("GEMINI_API_KEY", up.gemini_api_key)

    if up.telegram_bot_username is not None:
        settings.TELEGRAM_BOT_USERNAME = up.telegram_bot_username.strip().lstrip("@")
        update_env_file("TELEGRAM_BOT_USERNAME", settings.TELEGRAM_BOT_USERNAME)

    if up.telegram_bot_token is not None:
        token_clean = up.telegram_bot_token.strip()
        settings.TELEGRAM_BOT_TOKEN = token_clean
        update_env_file("TELEGRAM_BOT_TOKEN", token_clean)
        
        # Start or restart telegram bot service immediately
        logger.info("Restarting Telegram Bot service with new token...")
        await telegram_service.restart()

    if up.telegram_chat_id is not None:
        settings.TELEGRAM_ALLOWED_CHAT_ID = up.telegram_chat_id.strip()
        update_env_file("TELEGRAM_ALLOWED_CHAT_ID", settings.TELEGRAM_ALLOWED_CHAT_ID)

    return {
        "success": True, 
        "message": "Settings updated & saved to .env", 
        "is_telegram_active": bool(telegram_service._running)
    }

# Serve static frontend
web_dir = BASE_DIR / "web"
static_dir = web_dir / "static"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

@app.get("/")
@app.head("/")
async def serve_index():
    index_path = web_dir / "templates" / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path))
    return {"message": "OmniAgent Hub is running."}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api.main:app", host=settings.HOST, port=settings.PORT, reload=False)
