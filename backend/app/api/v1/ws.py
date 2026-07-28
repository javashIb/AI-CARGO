"""Live fleet websocket (CLAUDE.md §7).

Bridges the Redis pub/sub channel that `PATCH /vehicles/{id}/position` and the
demo simulator publish to. Each connection gets its own subscription; the
channel is fan-out, so two browser windows on stage stay in step.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.cache import FLEET_CHANNEL, get_redis

logger = logging.getLogger(__name__)

router = APIRouter()

#: Sent when nothing has moved, to keep intermediaries from timing the socket out.
HEARTBEAT_SECONDS = 25


@router.websocket("/ws/fleet")
async def fleet_socket(websocket: WebSocket) -> None:
    """Stream vehicle positions to the live map."""
    await websocket.accept()

    pubsub = get_redis().pubsub()
    try:
        await pubsub.subscribe(FLEET_CHANNEL)
    except Exception:
        # Redis down: say so and close cleanly rather than leaving the client
        # waiting on a socket that will never speak.
        logger.warning("fleet websocket could not subscribe to Redis", exc_info=True)
        await websocket.send_json({"type": "error", "message": "realtime unavailable"})
        await websocket.close(code=1011)
        return

    await websocket.send_json({"type": "ready", "channel": FLEET_CHANNEL})

    async def pump() -> None:
        """Forward every published position to this client."""
        async for message in pubsub.listen():
            if message.get("type") != "message":
                continue
            raw = message.get("data")
            try:
                payload = json.loads(raw) if isinstance(raw, str) else raw
            except json.JSONDecodeError:
                continue
            await websocket.send_json({"type": "position", **payload})

    async def heartbeat() -> None:
        while True:
            await asyncio.sleep(HEARTBEAT_SECONDS)
            await websocket.send_json({"type": "ping"})

    pump_task = asyncio.create_task(pump())
    beat_task = asyncio.create_task(heartbeat())

    try:
        # Wait on the client so a disconnect tears everything down promptly.
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    except Exception:
        logger.debug("fleet websocket closed", exc_info=True)
    finally:
        for task in (pump_task, beat_task):
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task
        with contextlib.suppress(Exception):
            await pubsub.unsubscribe(FLEET_CHANNEL)
            await pubsub.aclose()
