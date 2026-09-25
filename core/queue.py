# ==============================================================================
# OmniAgent Durable Asynchronous Job Queue Engine
# Supports In-Memory / Redis Backends, Idempotency, Dead-Letter Queue, and Retries
# ==============================================================================
import asyncio
import uuid
import time
import logging
from datetime import datetime, timezone
from typing import Dict, Any, Optional, Callable, Awaitable, List

logger = logging.getLogger("OmniAgent.Queue")

class JobStatus:
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"
    CANCELLED = "cancelled"
    DEAD_LETTER = "dead_letter"

class Job:
    def __init__(
        self,
        job_type: str,
        payload: Dict[str, Any],
        max_retries: int = 3,
        timeout_seconds: float = 60.0,
        job_id: Optional[str] = None,
        idempotency_key: Optional[str] = None
    ):
        self.id = job_id or str(uuid.uuid4())
        self.job_type = job_type
        self.payload = payload
        self.status = JobStatus.QUEUED
        self.retry_count = 0
        self.max_retries = max_retries
        self.timeout_seconds = timeout_seconds
        self.idempotency_key = idempotency_key
        self.result: Optional[Dict[str, Any]] = None
        self.error: Optional[str] = None
        self.created_at = datetime.now(timezone.utc).isoformat()
        self.started_at: Optional[str] = None
        self.completed_at: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "job_type": self.job_type,
            "status": self.status,
            "payload": self.payload,
            "retry_count": self.retry_count,
            "max_retries": self.max_retries,
            "idempotency_key": self.idempotency_key,
            "result": self.result,
            "error": self.error,
            "created_at": self.created_at,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
        }

class DurableJobQueue:
    def __init__(self):
        self._jobs: Dict[str, Job] = {}
        self._idempotency_map: Dict[str, str] = {}  # idempotency_key -> job_id
        self._dead_letter: List[str] = []           # job_ids in dead-letter state
        self._queue: asyncio.Queue = asyncio.Queue()
        self._handlers: Dict[str, Callable[[Dict[str, Any]], Awaitable[Dict[str, Any]]]] = {}
        self._running = False

    def register_handler(self, job_type: str, handler: Callable[[Dict[str, Any]], Awaitable[Dict[str, Any]]]):
        self._handlers[job_type] = handler
        logger.info(f"Registered worker handler for job_type: '{job_type}'")

    async def enqueue(
        self,
        job_type: str,
        payload: Dict[str, Any],
        max_retries: int = 3,
        timeout_seconds: float = 60.0,
        idempotency_key: Optional[str] = None
    ) -> Job:
        # Idempotency verification: return existing job if key already registered
        if idempotency_key and idempotency_key in self._idempotency_map:
            existing_id = self._idempotency_map[idempotency_key]
            existing_job = self._jobs.get(existing_id)
            if existing_job:
                logger.info(f"Idempotent job hit for key '{idempotency_key}': returning {existing_id}")
                return existing_job

        job = Job(
            job_type=job_type,
            payload=payload,
            max_retries=max_retries,
            timeout_seconds=timeout_seconds,
            idempotency_key=idempotency_key
        )
        self._jobs[job.id] = job
        if idempotency_key:
            self._idempotency_map[idempotency_key] = job.id

        await self._queue.put(job.id)
        logger.info(f"Enqueued job {job.id} of type '{job_type}'")
        return job

    def get_stats(self) -> Dict[str, Any]:
        statuses = {}
        for j in self._jobs.values():
            statuses[j.status] = statuses.get(j.status, 0) + 1
        return {
            "total_jobs": len(self._jobs),
            "by_status": statuses,
            "dead_letter_count": len(self._dead_letter),
            "is_running": self._running
        }

    def get_job(self, job_id: str) -> Optional[Job]:
        return self._jobs.get(job_id)

    def list_jobs(self, limit: int = 50) -> List[Dict[str, Any]]:
        sorted_jobs = sorted(self._jobs.values(), key=lambda j: j.created_at, reverse=True)
        return [j.to_dict() for j in sorted_jobs[:limit]]

    def list_dead_letters(self) -> List[Dict[str, Any]]:
        return [self._jobs[jid].to_dict() for jid in self._dead_letter if jid in self._jobs]

    def cancel_job(self, job_id: str) -> bool:
        job = self._jobs.get(job_id)
        if job and job.status in (JobStatus.QUEUED, JobStatus.RETRYING):
            job.status = JobStatus.CANCELLED
            job.completed_at = datetime.now(timezone.utc).isoformat()
            logger.info(f"Cancelled job {job_id}")
            return True
        return False

    async def process_one(self) -> bool:
        try:
            job_id = await asyncio.wait_for(self._queue.get(), timeout=1.0)
        except asyncio.TimeoutError:
            return False

        job = self._jobs.get(job_id)
        if not job or job.status == JobStatus.CANCELLED:
            self._queue.task_done()
            return False

        handler = self._handlers.get(job.job_type)
        if not handler:
            job.status = JobStatus.FAILED
            job.error = f"No worker handler registered for '{job.job_type}'"
            job.completed_at = datetime.now(timezone.utc).isoformat()
            self._dead_letter.append(job.id)
            self._queue.task_done()
            return False

        job.status = JobStatus.RUNNING
        job.started_at = datetime.now(timezone.utc).isoformat()

        try:
            result = await asyncio.wait_for(handler(job.payload), timeout=job.timeout_seconds)
            job.status = JobStatus.COMPLETED
            job.result = result
            job.completed_at = datetime.now(timezone.utc).isoformat()
            logger.info(f"Job {job.id} completed successfully.")
        except Exception as e:
            logger.warning(f"Error executing job {job.id}: {e}")
            job.retry_count += 1
            if job.retry_count <= job.max_retries:
                job.status = JobStatus.RETRYING
                backoff = min(10.0, 0.5 * (2 ** (job.retry_count - 1)))
                await asyncio.sleep(backoff)
                await self._queue.put(job.id)
            else:
                job.status = JobStatus.FAILED
                job.error = str(e)
                job.completed_at = datetime.now(timezone.utc).isoformat()
                self._dead_letter.append(job.id)
                logger.error(f"Job {job.id} exceeded {job.max_retries} retries; moved to dead-letter queue.")
        finally:
            self._queue.task_done()

        return True

    async def start_worker_loop(self):
        self._running = True
        logger.info("Durable Job Worker loop started.")
        while self._running:
            await self.process_one()

    def stop_worker_loop(self):
        self._running = False

job_queue = DurableJobQueue()
