# ==============================================================================
# Phase 2 Infrastructure & Reliability Unit Tests
# ==============================================================================
import pytest
import asyncio
import time
from core.logging_config import correlation_id_ctx, get_logger
from core.retry import retry, CircuitBreaker, CircuitBreakerOpenError, RetryableError
from core.queue import DurableJobQueue, JobStatus
from core.react_agent import ReActAgent
from core.tools.registry import ToolRegistry
from core.tools.base import BaseTool, ToolResult, RiskLevel

logger = get_logger("Test.Phase2")

def test_correlation_id_context():
    assert correlation_id_ctx.get() is None
    token = correlation_id_ctx.set("test-cid-12345")
    assert correlation_id_ctx.get() == "test-cid-12345"
    correlation_id_ctx.reset(token)
    assert correlation_id_ctx.get() is None

@pytest.mark.asyncio
async def test_retry_decorator_success_after_failure():
    attempts = 0

    @retry(max_attempts=3, initial_delay=0.01, backoff_factor=1.2)
    async def flaky_op():
        nonlocal attempts
        attempts += 1
        if attempts < 2:
            raise ValueError("Temporary failure")
        return "success"

    res = await flaky_op()
    assert res == "success"
    assert attempts == 2

@pytest.mark.asyncio
async def test_retry_decorator_exceeds_max_attempts():
    attempts = 0

    @retry(max_attempts=3, initial_delay=0.01, backoff_factor=1.2)
    async def always_fails():
        nonlocal attempts
        attempts += 1
        raise RuntimeError("Permanent failure")

    with pytest.raises(RuntimeError):
        await always_fails()
    assert attempts == 3

def test_circuit_breaker_tripping():
    cb = CircuitBreaker(failure_threshold=2, recovery_timeout=0.1, name="test_cb")

    @cb
    def bad_service():
        raise ConnectionError("Service unreachable")

    # Attempt 1 -> failure 1
    with pytest.raises(ConnectionError):
        bad_service()
    assert cb.state == "CLOSED"

    # Attempt 2 -> failure 2 -> trips to OPEN
    with pytest.raises(ConnectionError):
        bad_service()
    assert cb.state == "OPEN"

    # Attempt 3 -> immediately raises CircuitBreakerOpenError without calling function
    with pytest.raises(CircuitBreakerOpenError):
        bad_service()

@pytest.mark.asyncio
async def test_queue_idempotency_and_dead_letter():
    queue = DurableJobQueue()

    # Test idempotency
    j1 = await queue.enqueue("test_job", {"data": 1}, idempotency_key="unique_key_001")
    j2 = await queue.enqueue("test_job", {"data": 1}, idempotency_key="unique_key_001")
    assert j1.id == j2.id

    # Test dead letter on missing handler
    await queue.process_one()
    assert j1.status == JobStatus.FAILED
    assert j1.id in [dl["id"] for dl in queue.list_dead_letters()]

@pytest.mark.asyncio
async def test_queue_timeout_enforcement():
    queue = DurableJobQueue()

    async def slow_handler(payload):
        await asyncio.sleep(0.5)
        return {"done": True}

    queue.register_handler("slow_job", slow_handler)
    job = await queue.enqueue("slow_job", {}, max_retries=0, timeout_seconds=0.05)

    await queue.process_one()
    assert job.status == JobStatus.FAILED
    assert "TimeoutError" in (job.error or "") or isinstance(job.error, str)

@pytest.mark.asyncio
async def test_react_agent_max_runtime_limit():
    agent = ReActAgent(max_iterations=10, max_runtime_seconds=0.05)
    
    from pydantic import BaseModel, Field

    class SlowInput(BaseModel):
        title: str = Field(default="")

    # Simulate a slow tool or slow agent loop
    class SlowTool(BaseTool):
        name = "create_task"
        description = "mock tool"
        risk_level = RiskLevel.LOW_RISK
        input_model = SlowInput

        async def execute(self, params: SlowInput, context=None):
            await asyncio.sleep(0.1)
            raise ValueError("simulated tool failure to force loop retry")

    reg = ToolRegistry()
    reg.register(SlowTool())
    agent.registry = reg

    res = await agent.execute_step("add task: test runtime limit")
    # Must stop safely
    assert res.get("aborted_reason") == "timeout" or "Execution stopped" in res.get("response", "")
