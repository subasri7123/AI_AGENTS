import pytest
import asyncio
from core.queue import DurableJobQueue, JobStatus

@pytest.mark.asyncio
async def test_job_enqueue_and_execution():
    q = DurableJobQueue()
    
    async def sample_handler(payload):
        return {"processed": payload["value"] * 2}
        
    q.register_handler("math_double", sample_handler)
    
    job = await q.enqueue("math_double", {"value": 21})
    assert job.status == JobStatus.QUEUED
    
    # Process one item
    handled = await q.process_one()
    assert handled is True
    
    completed = q.get_job(job.id)
    assert completed.status == JobStatus.COMPLETED
    assert completed.result["processed"] == 42

@pytest.mark.asyncio
async def test_job_cancellation():
    q = DurableJobQueue()
    job = await q.enqueue("long_task", {"task": "test"})
    assert job.status == JobStatus.QUEUED
    
    ok = q.cancel_job(job.id)
    assert ok is True
    assert q.get_job(job.id).status == JobStatus.CANCELLED
    
    # Attempting to process cancelled job
    handled = await q.process_one()
    assert handled is False

@pytest.mark.asyncio
async def test_job_retry_on_failure():
    q = DurableJobQueue()
    attempts = 0
    
    async def flaking_handler(payload):
        nonlocal attempts
        attempts += 1
        if attempts < 2:
            raise ValueError("Simulated network blip")
        return {"status": "recovered"}
        
    q.register_handler("flaky", flaking_handler)
    job = await q.enqueue("flaky", {}, max_retries=2)
    
    # First attempt fails, re-enqueues
    await q.process_one()
    assert job.status == JobStatus.RETRYING
    assert job.retry_count == 1
    
    # Second attempt succeeds
    await q.process_one()
    assert job.status == JobStatus.COMPLETED
    assert job.result["status"] == "recovered"
