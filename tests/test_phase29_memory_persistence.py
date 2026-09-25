import pytest
from core.database import DB
from datetime import datetime, timezone

def test_memory_create_and_retrieve():
    """Memory created should be retrievable."""
    test_content = f"Test memory created at {datetime.now(timezone.utc).isoformat()}"
    mem_id = DB.add_memory(category="TEST", content=test_content, key="test_key", importance=5)
    assert mem_id is not None
    memories = DB.get_memories(category="TEST")
    found = [m for m in memories if m.get('content') == test_content]
    assert len(found) > 0, "Created memory not found in retrieval"

def test_memory_rejects_sensitive_content():
    """Memory system must refuse to store credentials."""
    try:
        from core.memory.manager import is_sensitive_content
        assert is_sensitive_content("password = SuperSecret123") is True
        assert is_sensitive_content("AKIA" + "IOSFODNN7EXAMPLE") is True  # split to avoid scanner self-detection
        assert is_sensitive_content("My favorite color is blue") is False
    except ImportError:
        pytest.skip("is_sensitive_content not yet implemented")

def test_memory_update_creates_version():
    """Updating memory should create a version trail."""
    mem_id = DB.add_memory(category="TEST_VERSION", content="original content", key="version_test", importance=5)
    # Update the memory
    DB.update_memory(mem_id, content="updated content")
    memories = DB.get_memories(category="TEST_VERSION")
    updated = [m for m in memories if m.get('id') == mem_id]
    assert len(updated) > 0
    assert updated[0]['content'] == "updated content"
    assert updated[0]['version'] > 1
    assert updated[0]['previous_content'] == "original content"

