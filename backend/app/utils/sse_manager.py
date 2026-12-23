"""In-process Server-Sent Events broadcaster keyed by audit run id.

Each audit run gets an ``asyncio.Queue`` that the pipeline publishes progress events to and that
the SSE endpoint drains. Multiple subscribers per audit are supported (e.g. several browser tabs).
"""
from __future__ import annotations

import asyncio
import json
from typing import Any, AsyncGenerator, Dict, List


class SSEManager:
    """Fan-out manager for audit progress events."""

    def __init__(self) -> None:
        self._subscribers: Dict[str, List[asyncio.Queue]] = {}
        self._last_event: Dict[str, Dict[str, Any]] = {}
        self._lock = asyncio.Lock()

    async def subscribe(self, channel: str) -> asyncio.Queue:
        """Register a new subscriber queue for a channel and return it."""
        queue: asyncio.Queue = asyncio.Queue(maxsize=256)
        async with self._lock:
            self._subscribers.setdefault(channel, []).append(queue)
            # Replay the most recent event so late subscribers see current state immediately.
            if channel in self._last_event:
                await queue.put(self._last_event[channel])
        return queue

    async def unsubscribe(self, channel: str, queue: asyncio.Queue) -> None:
        """Remove a subscriber queue."""
        async with self._lock:
            queues = self._subscribers.get(channel)
            if queues and queue in queues:
                queues.remove(queue)
            if queues is not None and not queues:
                self._subscribers.pop(channel, None)

    async def publish(self, channel: str, event: Dict[str, Any]) -> None:
        """Publish an event to all subscribers of a channel."""
        async with self._lock:
            self._last_event[channel] = event
            for queue in list(self._subscribers.get(channel, [])):
                try:
                    queue.put_nowait(event)
                except asyncio.QueueFull:  # pragma: no cover - backpressure safety
                    pass

    async def stream(self, channel: str) -> AsyncGenerator[Dict[str, str], None]:
        """Yield SSE-formatted dicts for sse-starlette ``EventSourceResponse``."""
        queue = await self.subscribe(channel)
        try:
            while True:
                event = await queue.get()
                yield {
                    "event": event.get("type", "progress"),
                    "data": json.dumps(event),
                }
                if event.get("type") in ("complete", "failed"):
                    break
        finally:
            await self.unsubscribe(channel, queue)

    def clear(self, channel: str) -> None:
        """Drop cached state for a channel once it is fully consumed."""
        self._last_event.pop(channel, None)


sse_manager = SSEManager()
