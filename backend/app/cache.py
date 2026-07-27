"""Redis access: match caching and the live-fleet pub/sub channel.

Redis is a cache and a message bus here, never a source of truth. Every read
path degrades to "recompute from Postgres" if Redis is unavailable, because a
dropped cache must never be able to take the demo down.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from redis.asyncio import Redis

from app.config import settings

logger = logging.getLogger(__name__)

#: Channel the position simulator publishes to and the fleet websocket reads.
FLEET_CHANNEL = "yukai:fleet:positions"

#: Match results stay warm for two minutes (CLAUDE.md §6).
MATCH_TTL_SECONDS = 120

_client: Redis | None = None


def get_redis() -> Redis:
    """Process-wide Redis client. Lazily created, decodes to str."""
    global _client
    if _client is None:
        _client = Redis.from_url(
            settings.redis_url, encoding="utf-8", decode_responses=True
        )
    return _client


async def close_redis() -> None:
    """Release the connection pool on shutdown."""
    global _client
    if _client is not None:
        await _client.aclose()
        _client = None


def match_cache_key(load_id: object, weights_hash: str) -> str:
    """`match:{load_id}:{weights_hash}` — per CLAUDE.md §6."""
    return f"match:{load_id}:{weights_hash}"


async def cache_get_json(key: str) -> Any | None:
    """Read and decode a cached payload, returning None on any failure.

    Cache problems are logged and swallowed: a stale or missing entry is a
    performance issue, an exception here would be an outage.
    """
    try:
        raw = await get_redis().get(key)
    except Exception:
        logger.warning("redis GET failed for %s; falling through to compute", key, exc_info=True)
        return None
    if raw is None:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        logger.warning("discarding malformed cache entry at %s", key)
        return None


async def cache_set_json(key: str, value: Any, ttl_seconds: int = MATCH_TTL_SECONDS) -> None:
    """Write a payload with a TTL, swallowing failures."""
    try:
        await get_redis().set(key, json.dumps(value, default=str), ex=ttl_seconds)
    except Exception:
        logger.warning("redis SET failed for %s; continuing uncached", key, exc_info=True)


async def cache_delete_prefix(pattern: str) -> int:
    """Delete every key matching `pattern`. Used by the demo reset endpoint."""
    client = get_redis()
    deleted = 0
    try:
        async for key in client.scan_iter(match=pattern, count=200):
            deleted += await client.delete(key)
    except Exception:
        logger.warning("redis SCAN/DEL failed for %s", pattern, exc_info=True)
    return deleted


async def publish_position(payload: dict[str, Any]) -> None:
    """Push a vehicle position onto the fleet channel for the websocket."""
    try:
        await get_redis().publish(FLEET_CHANNEL, json.dumps(payload, default=str))
    except Exception:
        logger.warning("redis PUBLISH failed; live map will not update", exc_info=True)
