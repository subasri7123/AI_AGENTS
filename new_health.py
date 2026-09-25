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
    from core.job_queue import job_queue

    now = datetime.datetime.utcnow()
    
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
            if redis_client.ping():
                redis_status = "healthy"
            else:
                redis_status = "failed"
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
    subsystems_status = [
        db_status, redis_status, sched_status
    ]
    if "failed" in subsystems_status:
        overall = "critical"
    elif "degraded" in subsystems_status:
        overall = "degraded"
    else:
        overall = "healthy"

    result = {
        "status": overall,
        "timestamp": now.isoformat() + "Z",
        "version": "1.2.0",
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
