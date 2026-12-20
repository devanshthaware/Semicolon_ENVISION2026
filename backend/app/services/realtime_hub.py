"""Real-time event bus for SSE telemetry, data hot-reload notifications, and external sensor ingestion."""
from __future__ import annotations

import asyncio
from collections import deque
from datetime import datetime, timezone
from typing import Any


class RealtimeHub:
    """In-memory pub/sub hub for SSE/WebSocket real-time synchronization."""

    def __init__(self, max_sensor_events: int = 100) -> None:
        self._subscribers: set[asyncio.Queue[dict[str, Any]]] = set()
        self._sensor_events: deque[dict[str, Any]] = deque(maxlen=max_sensor_events)
        self._connected_sensor_airports: set[str] = set()

    def subscribe(self) -> asyncio.Queue[dict[str, Any]]:
        q: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=50)
        self._subscribers.add(q)
        return q

    def unsubscribe(self, q: asyncio.Queue[dict[str, Any]]) -> None:
        self._subscribers.discard(q)

    async def publish(self, event_type: str, data: dict[str, Any]) -> None:
        message = {
            "event": event_type,
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "data": data,
        }
        stale: list[asyncio.Queue[dict[str, Any]]] = []
        for q in self._subscribers:
            try:
                if q.full():
                    q.get_nowait()
                q.put_nowait(message)
            except Exception:
                stale.append(q)
        for q in stale:
            self._subscribers.discard(q)

    def register_sensor(self, airport_id: str) -> None:
        self._connected_sensor_airports.add(airport_id.strip().upper())

    def unregister_sensor(self, airport_id: str) -> None:
        self._connected_sensor_airports.discard(airport_id.strip().upper())

    async def record_sensor_detection(self, event: dict[str, Any]) -> dict[str, Any]:
        enriched = {
            **event,
            "received_at_utc": datetime.now(timezone.utc).isoformat(),
        }
        self._sensor_events.appendleft(enriched)
        await self.publish("sensor_detection", enriched)
        return enriched

    def get_sensor_snapshot(self, airport_id: str | None = None) -> dict[str, Any]:
        events = list(self._sensor_events)
        if airport_id:
            aid = airport_id.strip().upper()
            events = [e for e in events if str(e.get("airport_id", "")).upper() == aid]
        return {
            "connected_sensor_airports": sorted(self._connected_sensor_airports),
            "sensors_active": len(self._connected_sensor_airports) > 0,
            "recent_detections": events[:25],
        }
