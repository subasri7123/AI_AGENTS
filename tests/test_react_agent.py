import pytest
from core.react_agent import ReActAgent
from core.tools.registry import tool_registry
from core.events import event_bus
from core.approvals import approval_manager

@pytest.mark.asyncio
async def test_react_agent_safe_tool_execution():
    agent = ReActAgent(registry=tool_registry)
    events_caught = []

    async def catch_event(evt):
        events_caught.append(evt.event_name)

    event_bus.subscribe("tool.create_task.executed", catch_event)

    result = await agent.execute_step("Add task: Assemble PCB prototype RevB")
    
    assert "Completed `create_task` successfully" in result["response"]
    assert "create_task" in result["actions_taken"]
    assert "tool.create_task.executed" in events_caught

@pytest.mark.asyncio
async def test_react_agent_destructive_tool_hitl_intercept():
    agent = ReActAgent(registry=tool_registry)
    events_caught = []

    async def catch_hitl(evt):
        events_caught.append(evt.event_name)

    event_bus.subscribe("approval.requested", catch_hitl)

    result = await agent.execute_step("Delete project 99")

    # Verify HITL gate stopped execution
    assert result.get("hitl_required") is True
    assert "Action Blocked: Human-in-the-Loop Approval Required" in result["response"]
    assert result.get("approval_id") is not None
    assert "approval.requested" in events_caught

    # Verify approval object exists in ApprovalManager
    req = approval_manager.get_request(result["approval_id"])
    assert req is not None
    assert req.tool_name == "delete_project"

@pytest.mark.asyncio
async def test_react_agent_conversational_fallback():
    agent = ReActAgent(registry=tool_registry)
    result = await agent.execute_step("Hello, what is your mission?")

    assert result.get("hitl_required") is not True
    assert len(result.get("actions_taken", [])) == 0
    assert "I received your request" in result["response"]
