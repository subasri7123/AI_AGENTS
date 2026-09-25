# ==============================================================================
# OmniAgent Enterprise Database Engine (SQLAlchemy Async + PostgreSQL/SQLite)
# ==============================================================================
import os
import logging
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase
from config import settings

logger = logging.getLogger("OmniAgent.DBEngine")

# Base URL: prefer PostgreSQL with asyncpg, support sqlite+aiosqlite for local offline tests
DATABASE_URL = getattr(
    settings, 
    "DATABASE_URL", 
    os.getenv("DATABASE_URL", "postgresql+asyncpg://omniagent:omniagent_secure_pass_2026@localhost:5432/omniagent")
)

# SQLite fallback URL if postgresql is unavailable in specific test runs
if DATABASE_URL.startswith("sqlite:"):
    DATABASE_URL = DATABASE_URL.replace("sqlite:", "sqlite+aiosqlite:")

class Base(DeclarativeBase):
    pass

engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False
)

async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise

async def init_pg_tables():
    """Initializes all registered models into PostgreSQL / active backend."""
    from core.db import schema  # import models to register with Base.metadata
    from sqlalchemy import text
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        tables = [
            "tasks", "reminders", "notes", "activity_logs", 
            "finances", "productivity_logs", "health_logs", 
            "work_projects", "work_datasheets", "work_logs"
        ]
        for tbl in tables:
            try:
                await conn.execute(text(f"SELECT setval(pg_get_serial_sequence('{tbl}', 'id'), COALESCE((SELECT MAX(id) FROM {tbl}), 1));"))
            except Exception:
                pass
    logger.info(f"Initialized database schema on {DATABASE_URL.split('@')[-1] if '@' in DATABASE_URL else DATABASE_URL}")

async def ping_pg_database() -> bool:
    try:
        from sqlalchemy import text
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
        return True
    except Exception as e:
        logger.warning(f"Database ping failed: {e}")
        return False
