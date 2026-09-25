# ==============================================================================
# Phase 4 Persistent Structured Memory Unit Tests
# ==============================================================================
import pytest
from core.db.engine import init_pg_tables
from core.memory.manager import memory_manager, MemorySecurityException
from core.memory.extractor import memory_extractor

@pytest.mark.asyncio
async def test_memory_storage_and_retrieval():
    await init_pg_tables()

    # 1. Store user profile memory
    item = await memory_manager.store(
        category="user_profile",
        content="Prefers dark theme and technical metric displays",
        key="theme_pref",
        importance=8
    )
    assert item["id"] is not None
    assert item["category"] == "user_profile"

    # 2. Retrieve by list
    memories = await memory_manager.list_memories(category="user_profile")
    assert any(m["id"] == item["id"] for m in memories)

    # 3. Cleanup
    await memory_manager.delete(item["id"])

@pytest.mark.asyncio
async def test_secret_detection_blocks_credentials():
    await init_pg_tables()

    # Attempt to store an API key pattern
    with pytest.raises(MemorySecurityException):
        await memory_manager.store(
            category="personal",
            content="My API key is api_key = 'AIzaSyD-123456789012345678901234567890'"
        )

    # Attempt to store a password pattern
    with pytest.raises(MemorySecurityException):
        await memory_manager.store(
            category="personal",
            content="Here is my token: bearer ghp_123456789012345678901234567890123456"
        )

@pytest.mark.asyncio
async def test_access_governance():
    await init_pg_tables()

    # Store a sensitive personal memory
    item = await memory_manager.store(
        category="personal",
        content="Personal medical checkup booked for next week",
        sensitivity="sensitive"
    )

    # Work agent searching should NOT see sensitive personal memory
    results = await memory_manager.semantic_search(
        query="medical checkup",
        agent_type="work"
    )
    assert not any(r["id"] == item["id"] for r in results)

    # Personal agent searching SHOULD see it
    personal_results = await memory_manager.semantic_search(
        query="medical checkup",
        agent_type="personal"
    )
    assert any(r["id"] == item["id"] for r in personal_results)

    # Cleanup
    await memory_manager.delete(item["id"])

@pytest.mark.asyncio
async def test_semantic_search_and_context_injection():
    await init_pg_tables()

    m1 = await memory_manager.store(
        category="work",
        content="Prefers ESP32-S3 for dual USB-OTG and native vector instructions",
        project_name="Fault_Analyser"
    )
    m2 = await memory_manager.store(
        category="work",
        content="Uses IIS3DWB wideband accelerometer over SPI for 3-axis vibration",
        project_name="Fault_Analyser"
    )

    # Context injection for agent
    ctx = await memory_manager.get_context_for_agent(
        agent_type="work",
        query="Which accelerometer should we use for vibration sensing?",
        project_name="Fault_Analyser"
    )
    assert "IIS3DWB" in ctx

    # Cleanup
    await memory_manager.delete(m1["id"])
    await memory_manager.delete(m2["id"])

@pytest.mark.asyncio
async def test_memory_extractor_explicit_commands():
    await init_pg_tables()

    # Explicit remember command
    res = await memory_extractor.process_user_input(
        text="Remember that my main development board is ESP32-S3",
        agent_type="work"
    )
    assert res is not None
    assert res["action"] == "remembered"
    mem_id = res["memory"]["id"]

    # Explicit forget command
    forget_res = await memory_extractor.process_user_input(
        text=f"Delete memory {mem_id}"
    )
    assert forget_res is not None
    assert forget_res["action"] == "forgotten"
