# ==============================================================================
# Phase 3 Database & Redis Unit Tests
# ==============================================================================
import pytest
import asyncio
from core.db.engine import init_pg_tables, ping_pg_database, AsyncSessionLocal
from core.db.schema import Task, Reminder, WorkProject
from core.redis_client import redis_client
from sqlalchemy import select

@pytest.mark.asyncio
async def test_redis_operations():
    await redis_client.connect()
    # Test set and get
    await redis_client.set("omni_test_key", "val_123", expire_seconds=60)
    val = await redis_client.get("omni_test_key")
    assert val == "val_123"

    # Test delete
    await redis_client.delete("omni_test_key")
    val_after = await redis_client.get("omni_test_key")
    assert val_after is None

@pytest.mark.asyncio
async def test_pg_engine_and_schema():
    # Verify connectivity
    is_live = await ping_pg_database()
    assert is_live is True, "PostgreSQL database should be reachable"

    # Initialize tables
    await init_pg_tables()

    # Insert a task via AsyncSession
    async with AsyncSessionLocal() as session:
        test_task = Task(
            title="Phase 3 Verification Task",
            description="Testing SQLAlchemy Async on PostgreSQL",
            priority="high",
            status="pending"
        )
        session.add(test_task)
        await session.commit()
        await session.refresh(test_task)

        assert test_task.id is not None

        # Query back
        res = await session.execute(select(Task).where(Task.title == "Phase 3 Verification Task"))
        found = res.scalar_one_or_none()
        assert found is not None
        assert found.priority == "high"

        # Cleanup
        await session.delete(found)
        await session.commit()
