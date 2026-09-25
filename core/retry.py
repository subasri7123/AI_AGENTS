# ==============================================================================
# OmniAgent Resilience & Retry Utilities
# Exponential Backoff, Circuit Breaker, and Idempotency Guards
# ==============================================================================
import inspect
import asyncio
import functools
import logging
import random
import time
from typing import Callable, Any, Type, Tuple, Optional

logger = logging.getLogger("OmniAgent.Retry")

class RetryableError(Exception):
    """Base class for errors that can be safely retried."""
    pass

class CircuitBreakerOpenError(Exception):
    """Raised when an operation is attempted on an open circuit breaker."""
    pass

class CircuitBreaker:
    """
    Three-state circuit breaker: CLOSED -> OPEN -> HALF_OPEN -> CLOSED.
    Prevents repeated cascading failures to overloaded external services.
    """
    def __init__(self, failure_threshold: int = 5, recovery_timeout: float = 30.0, name: str = "default"):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.name = name
        self.state = "CLOSED"
        self.failure_count = 0
        self.last_failure_time: Optional[float] = None

    def __call__(self, func: Callable):
        if inspect.iscoroutinefunction(func):
            @functools.wraps(func)
            async def async_wrapper(*args, **kwargs):
                self._check_state()
                try:
                    res = await func(*args, **kwargs)
                    self._on_success()
                    return res
                except Exception as e:
                    self._on_failure(e)
                    raise
            return async_wrapper
        else:
            @functools.wraps(func)
            def sync_wrapper(*args, **kwargs):
                self._check_state()
                try:
                    res = func(*args, **kwargs)
                    self._on_success()
                    return res
                except Exception as e:
                    self._on_failure(e)
                    raise
            return sync_wrapper

    def _check_state(self):
        now = time.monotonic()
        if self.state == "OPEN":
            if self.last_failure_time and (now - self.last_failure_time > self.recovery_timeout):
                logger.info(f"CircuitBreaker '{self.name}' entering HALF_OPEN probe state.")
                self.state = "HALF_OPEN"
            else:
                raise CircuitBreakerOpenError(f"CircuitBreaker '{self.name}' is OPEN. Fast-failing request.")

    def _on_success(self):
        if self.state != "CLOSED":
            logger.info(f"CircuitBreaker '{self.name}' recovered: reset to CLOSED.")
        self.state = "CLOSED"
        self.failure_count = 0

    def _on_failure(self, error: Exception):
        self.failure_count += 1
        self.last_failure_time = time.monotonic()
        if self.failure_count >= self.failure_threshold:
            self.state = "OPEN"
            logger.error(f"CircuitBreaker '{self.name}' tripped to OPEN after {self.failure_count} failures: {error}")

def retry(
    max_attempts: int = 3,
    backoff_factor: float = 1.5,
    initial_delay: float = 0.5,
    max_delay: float = 10.0,
    exceptions: Tuple[Type[Exception], ...] = (Exception,),
    jitter: bool = True
):
    """
    Decorator for async and sync calls with exponential backoff and jitter.
    """
    def decorator(func: Callable):
        if inspect.iscoroutinefunction(func):
            @functools.wraps(func)
            async def async_wrapper(*args, **kwargs):
                attempt = 0
                delay = initial_delay
                while True:
                    attempt += 1
                    try:
                        return await func(*args, **kwargs)
                    except exceptions as e:
                        if attempt >= max_attempts:
                            logger.warning(f"Function '{func.__name__}' failed after {attempt} attempts: {e}")
                            raise
                        
                        sleep_time = min(delay, max_delay)
                        if jitter:
                            sleep_time *= (0.8 + 0.4 * random.random())
                        
                        logger.info(f"Retrying '{func.__name__}' attempt {attempt}/{max_attempts} in {sleep_time:.2f}s due to: {e}")
                        await asyncio.sleep(sleep_time)
                        delay *= backoff_factor
            return async_wrapper
        else:
            @functools.wraps(func)
            def sync_wrapper(*args, **kwargs):
                attempt = 0
                delay = initial_delay
                while True:
                    attempt += 1
                    try:
                        return func(*args, **kwargs)
                    except exceptions as e:
                        if attempt >= max_attempts:
                            logger.warning(f"Function '{func.__name__}' failed after {attempt} attempts: {e}")
                            raise
                        
                        sleep_time = min(delay, max_delay)
                        if jitter:
                            sleep_time *= (0.8 + 0.4 * random.random())
                        
                        logger.info(f"Retrying '{func.__name__}' attempt {attempt}/{max_attempts} in {sleep_time:.2f}s due to: {e}")
                        time.sleep(sleep_time)
                        delay *= backoff_factor
            return sync_wrapper
    return decorator
