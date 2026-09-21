# ==============================================================================
# OmniAgent Event Bus & Domain Event Architecture
# ==============================================================================
import re
import uuid
import logging
import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, Any, Callable, Coroutine, List, Optional

logger = logging.getLogger("OmniAgent.Events")

@dataclass
class Event:
    event_name: str
    payload: Dict[str, Any]
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    correlation_id: Optional[str] = None
    user_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "event_name": self.event_name,
            "payload": self.payload,
            "timestamp": self.timestamp,
            "correlation_id": self.correlation_id,
            "user_id": self.user_id,
        }

class EventBus:
    """
    Asynchronous in-memory Event Bus with wildcard pattern matching,
    error isolation, and audit trail support.
    """
    def __init__(self, max_history: int = 200):
        self._subscribers: List[tuple[str, re.Pattern, Callable[[Event], Coroutine[Any, Any, None]]]] = []
        self._history: List[Event] = []
        self._max_history = max_history

    def _compile_pattern(self, pattern: str) -> re.Pattern:
        # Convert wildcards: "task.*" -> "^task\.[^.]+$", "*" -> "^.*$"
        if pattern == "*":
            return re.compile(r"^.*$")
        regex_str = "^" + re.escape(pattern).replace(r"\*", r"[^.]+") + "$"
        return re.compile(regex_str)

    def subscribe(self, pattern: str, handler: Callable[[Event], Coroutine[Any, Any, None]]) -> None:
        compiled = self._compile_pattern(pattern)
        self._subscribers.append((pattern, compiled, handler))
        logger.debug(f"Subscribed handler to event pattern: {pattern}")

    async def publish(self, event: Event) -> None:
        # 1. Record in history
        self._history.append(event)
        if len(self._history) > self._max_history:
            self._history.pop(0)

        logger.info(f"Event published: [{event.event_name}] (id: {event.event_id[:8]})")

        # 2. Dispatch to matching handlers with error isolation
        tasks = []
        for pattern, compiled, handler in self._subscribers:
            if compiled.match(event.event_name):
                tasks.append(self._safe_invoke(handler, event))

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    async def _safe_invoke(self, handler: Callable[[Event], Coroutine[Any, Any, None]], event: Event) -> None:
        try:
            await handler(event)
        except Exception as e:
            logger.error(f"Error in event handler for {event.event_name}: {e}", exc_info=True)

    async def emit(
        self,
        event_name: str,
        payload: Dict[str, Any],
        correlation_id: Optional[str] = None,
        user_id: Optional[str] = None
    ) -> Event:
        event = Event(
            event_name=event_name,
            payload=payload,
            correlation_id=correlation_id,
            user_id=user_id
        )
        await self.publish(event)
        return event

    def get_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        return [e.to_dict() for e in self._history[-limit:]]

    def clear(self) -> None:
        self._subscribers.clear()
        self._history.clear()

event_bus = EventBus()
