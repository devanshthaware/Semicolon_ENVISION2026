from __future__ import annotations

import asyncio
import json
from typing import Any, Optional

from fastapi import APIRouter, BackgroundTasks, Header, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.core.config import settings
from app.core.state import app_state

router = APIRouter(tags=["Real-Time Telemetry & Sync"])


class SensorDetectionPayload(BaseModel):
    sensor_type: str = Field(..., min_length=2, max_length=40, description="e.g., avian_radar, thermal_cv, acoustic")
    sensor_id: str = Field(..., min_length=1, max_length=64)
    species_group: Optional[str] = Field(default=None, max_length=80)
    confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    altitude_ft: Optional[float] = Field(default=None, ge=0.0)
    notes: Optional[str] = Field(default=None, max_length=240)


def _build_hubs_snapshot() -> dict[str, Any]:
    ds = app_state.data_service
    hubs = ds.get_top_hubs(limit=5)
    enriched: list[dict[str, Any]] = []
    for h in hubs:
        aid = h["airport_id"]
        weather = app_state.weather_service.get_live_metar(aid)
        traffic = app_state.traffic_service.get_live_airspace(
            aid, latitude=h["latitude"], longitude=h["longitude"]
        )
        enriched.append(
            {
                **h,
                "weather": weather,
                "traffic": traffic,
            }
        )
    return {
        "data_version": ds.data_version,
        "last_loaded_utc": ds.last_loaded_utc,
        "hubs": enriched,
        "sensors": app_state.realtime_hub.get_sensor_snapshot(),
    }


@router.get("/api/v1/live/hubs")
async def get_live_hubs() -> dict[str, Any]:
    if not app_state.data_service.ready:
        raise HTTPException(status_code=503, detail={"code": "DATA_UNAVAILABLE", "message": "Dataset not loaded."})
    return await asyncio.to_thread(_build_hubs_snapshot)


@router.get("/api/v1/sensors/status")
def get_sensors_status(airport_id: Optional[str] = None) -> dict[str, Any]:
    return app_state.realtime_hub.get_sensor_snapshot(airport_id=airport_id)


@router.post("/api/v1/sensors/{airport_id}/detections")
async def ingest_sensor_detection(
    airport_id: str,
    payload: SensorDetectionPayload,
    x_sensor_key: Optional[str] = Header(default=None),
) -> dict[str, Any]:
    if settings.sensor_api_key and x_sensor_key != settings.sensor_api_key:
        raise HTTPException(status_code=401, detail={"code": "INVALID_SENSOR_KEY", "message": "Invalid sensor API key."})
    ds = app_state.data_service
    if ds.get_airport_detail(airport_id) is None:
        raise HTTPException(status_code=404, detail={"code": "AIRPORT_NOT_FOUND", "message": f"Unknown airport: {airport_id}"})

    aid = airport_id.strip().upper()
    app_state.realtime_hub.register_sensor(aid)
    recorded = await app_state.realtime_hub.record_sensor_detection(
        {"airport_id": aid, **payload.model_dump()}
    )
    return {"status": "accepted", "detection": recorded}


@router.websocket("/ws/v1/airports/{airport_id}/detections")
async def sensor_websocket(websocket: WebSocket, airport_id: str) -> None:
    aid = airport_id.strip().upper()
    await websocket.accept()
    app_state.realtime_hub.register_sensor(aid)
    try:
        while True:
            raw = await websocket.receive_json()
            parsed = SensorDetectionPayload(**raw)
            recorded = await app_state.realtime_hub.record_sensor_detection(
                {"airport_id": aid, **parsed.model_dump()}
            )
            await websocket.send_json({"status": "accepted", "detection": recorded})
    except WebSocketDisconnect:
        app_state.realtime_hub.unregister_sensor(aid)


async def _background_sync_and_notify(force: bool) -> None:
    res = await asyncio.to_thread(app_state.sync_service.run_refresh_sync, app_state.data_service, force)
    if res.get("rebuilt"):
        await app_state.realtime_hub.publish("data_reloaded", res)
    else:
        await app_state.realtime_hub.publish("sync_checked", res)


@router.post("/api/v1/sync/run")
async def run_live_sync(background_tasks: BackgroundTasks, force: bool = False) -> dict[str, Any]:
    if app_state.sync_service.sync_in_progress:
        return {"status": "already_running", "message": "Sync is currently running in the background."}
    background_tasks.add_task(_background_sync_and_notify, force)
    return {"status": "scheduled", "message": "Upstream FAA/OurAirports check & hot-reload scheduled."}


@router.get("/api/v1/stream/events")
async def stream_events() -> StreamingResponse:
    queue = app_state.realtime_hub.subscribe()

    async def event_generator():
        try:
            init_payload = {
                "data_version": app_state.data_service.data_version,
                "last_loaded_utc": app_state.data_service.last_loaded_utc,
                "sensors": app_state.realtime_hub.get_sensor_snapshot(),
            }
            yield f"event: connected\ndata: {json.dumps(init_payload)}\n\n"
            while True:
                try:
                    msg = await asyncio.wait_for(queue.get(), timeout=30.0)
                    yield f"event: {msg['event']}\ndata: {json.dumps(msg)}\n\n"
                except asyncio.TimeoutError:
                    hb = {
                        "data_version": app_state.data_service.data_version,
                        "sensors_active": app_state.realtime_hub.get_sensor_snapshot()["sensors_active"],
                    }
                    yield f"event: heartbeat\ndata: {json.dumps(hb)}\n\n"
        finally:
            app_state.realtime_hub.unsubscribe(queue)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )
