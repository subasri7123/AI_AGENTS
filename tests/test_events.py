import pytest
import asyncio
from core.events import EventBus, Event

@pytest.mark.asyncio
async def test_event_exact_subscription():
    bus = EventBus()
    received = []

    async def on_task_created(event: Event):
        received.append(event)

    bus.subscribe("task.created", on_task_created)

    await bus.emit("task.created", {"task_id": 1, "title": "Review Gerber files"})
    await bus.emit("task.updated", {"task_id": 1, "status": "done"})

    assert len(received) == 1
    assert received[0].payload["title"] == "Review Gerber files"

@pytest.mark.asyncio
async def test_event_wildcard_subscription():
    bus = EventBus()
    received = []

    async def on_project_event(event: Event):
        received.append(event.event_name)

    bus.subscribe("project.*", on_project_event)

    await bus.emit("project.created", {"id": 10})
    await bus.emit("project.deleted", {"id": 10})
    await bus.emit("task.created", {"id": 1})

    assert len(received) == 2
    assert "project.created" in received
    assert "project.deleted" in received

@pytest.mark.asyncio
async def test_event_handler_error_isolation():
    bus = EventBus()
    received_by_healthy = []

    async def faulty_handler(event: Event):
        raise RuntimeError("Simulated transient subscriber failure")

    async def healthy_handler(event: Event):
        received_by_healthy.append(event.event_name)

    bus.subscribe("*", faulty_handler)
    bus.subscribe("*", healthy_handler)

    await bus.emit("system.ping", {"status": "ok"})

    # Even though faulty_handler crashed, healthy_handler received the event
    assert len(received_by_healthy) == 1
    assert received_by_healthy[0] == "system.ping"

@pytest.mark.asyncio
async def test_event_history_and_dict():
    bus = EventBus(max_history=5)
    for i in range(10):
        await bus.emit("audit.log", {"index": i})

    history = bus.get_history()
    assert len(history) == 5
    assert history[-1]["payload"]["index"] == 9
