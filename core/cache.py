"""Redis-backed cache helpers with in-memory fallback for local/tests."""

from __future__ import annotations

import logging
import threading
import time
from typing import Optional

from redis import Redis
from redis.exceptions import RedisError

from core import settings

logger = logging.getLogger(__name__)

_local_blacklist: dict[str, float] = {}
_local_rate_limits: dict[str, list[float]] = {}
_lock = threading.Lock()
_redis_client: Optional[Redis] = None


def get_redis_client() -> Optional[Redis]:
    global _redis_client
    if _redis_client is not None:
        return _redis_client
    try:
        client = Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            db=settings.REDIS_DB,
            decode_responses=True,
            socket_connect_timeout=1,
            socket_timeout=1,
        )
        client.ping()
        _redis_client = client
        return _redis_client
    except Exception as exc:
        logger.warning("Redis unavailable; using in-memory cache fallback: %s", exc)
        return None


def blacklist_token(token: str, expiry_seconds: int) -> None:
    client = get_redis_client()
    key = f"token:blacklist:{token}"
    if client:
        try:
            client.setex(key, max(expiry_seconds, 1), "1")
            return
        except RedisError as exc:
            logger.warning("Failed to blacklist token in Redis: %s", exc)

    with _lock:
        _local_blacklist[token] = time.time() + max(expiry_seconds, 1)


def is_token_blacklisted(token: str) -> bool:
    client = get_redis_client()
    key = f"token:blacklist:{token}"
    if client:
        try:
            return bool(client.exists(key))
        except RedisError as exc:
            logger.warning("Failed to check token blacklist in Redis: %s", exc)

    now = time.time()
    with _lock:
        expires_at = _local_blacklist.get(token)
        if expires_at is None:
            return False
        if expires_at <= now:
            _local_blacklist.pop(token, None)
            return False
        return True


def is_rate_limited(key: str, limit: int, window_seconds: int) -> bool:
    """Return True when the key has exceeded the allowed request rate."""
    client = get_redis_client()
    redis_key = f"rate_limit:{key}"
    if client:
        try:
            current = client.incr(redis_key)
            if current == 1:
                client.expire(redis_key, window_seconds)
            return current > limit
        except RedisError as exc:
            logger.warning("Failed to apply Redis rate limit: %s", exc)

    now = time.time()
    with _lock:
        bucket = _local_rate_limits.setdefault(key, [])
        cutoff = now - window_seconds
        _local_rate_limits[key] = [ts for ts in bucket if ts > cutoff]
        if len(_local_rate_limits[key]) >= limit:
            return True
        _local_rate_limits[key].append(now)
        return False


def ping_redis() -> bool:
    client = get_redis_client()
    if not client:
        return False
    try:
        return bool(client.ping())
    except RedisError:
        return False
