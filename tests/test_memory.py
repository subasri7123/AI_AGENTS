import pytest
from core.memory import ProjectMemory, MemoryType

def test_project_memory_lifecycle():
    pm = ProjectMemory()
    
    # Save a technical constraint
    m1 = pm.save_memory(
        project_name="Fault_Analyser",
        memory_type=MemoryType.CONSTRAINT,
        content="Board supply rail must be 3.3V with ripple below 30mV"
    )
    assert m1["id"] is not None
    assert m1["memory_type"] == MemoryType.CONSTRAINT

    # Save a design decision
    pm.save_memory(
        project_name="Fault_Analyser",
        memory_type=MemoryType.DECISION,
        content="Selected INA219 current sensor on I2C bus address 0x40"
    )

    # Query memories
    constraints = pm.search_memories(project_name="Fault_Analyser", memory_type=MemoryType.CONSTRAINT)
    assert len(constraints) == 1
    assert "30mV" in constraints[0]["content"]

    # Generate context markdown
    ctx = pm.get_project_context("Fault_Analyser")
    assert "Selected INA219" in ctx
    assert "3.3V" in ctx
