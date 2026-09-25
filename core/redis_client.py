# ==============================================================================
# OmniAgent Redis Client Interface
# Connection Pooling, Caching, Session Management, and PubSub Streams
# ==============================================================================
import logging
import json
from typing import Optional, Any
from config import settings

logger = logging.getLogger("OmniAgent.Redis")

try:
    import redis.asyncio as aioredis
    HAS_REDIS = True
except ImportError:
    HAS_REDIS = False

class RedisManager:
    """
    Manages Redis async connections with graceful in-memory fallbacks
    if Redis is temporarily unreachable or disabled.
    """
    def __init__(self, url: Optional[str] = None):
        self.url = url or getattr(settings, "REDIS_URL", "redis://localhost:6379/0")
        self._redis: Optional[Any] = None
        self._memory_cache: dict = {}
        self._connected = False

    async def connect(self):
        if not HAS_REDIS:
            logger.warning("redis-py is not installed; falling back to in-memory store.")
            return

        try:
            self._redis = aioredis.from_url(
                self.url,
                encoding="utf-8",
                decode_responses=True,
                socket_timeout=3.0,
                socket_connect_timeout=3.0
            )
            await self._redis.ping()
            self._connected = True
            logger.info(f"Connected to Redis at {self.url}")
        except Exception as e:
            self._connected = False
            logger.warning(f"Could not connect to Redis at {self.url}: {e}. Falling back to in-memory cache.")

    async def disconnect(self):
        if self._redis and self._connected:
            await self._redis.aclose()
            self._connected = False
            logger.info("Disconnected from Redis.")

    @property
    def is_connected(self) -> bool:
        return self._connected

    async def get(self, key: str) -> Optional[str]:
        if self._connected and self._redis:
            try:
                return await self._redis.get(key)
            except Exception as e:
                logger.warning(f"Redis get error for key '{key}': {e}")
        return self._memory_cache.get(key)

    async def set(self, key: str, value: str, expire_seconds: Optional[int] = None) -> bool:
        if self._connected and self._redis:
            try:
                await self._redis.set(key, value, ex=expire_seconds)
                return True
            except Exception as e:
                logger.warning(f"Redis set error for key '{key}': {e}")
        self._memory_cache[key] = value
        return True

    async def delete(self, key: str) -> bool:
        if self._connected and self._redis:
            try:
                await self._redis.delete(key)
                return True
            except Exception as e:
                logger.warning(f"Redis delete error for key '{key}': {e}")
        self._memory_cache.pop(key, None)
        return True

    async def ping(self) -> bool:
        if self._connected and self._redis:
            try:
                return await self._redis.ping()
            except Exception:
                return False
        return False

redis_client = RedisManager()
