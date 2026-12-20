from __future__ import annotations

import re
from typing import Optional
from fastapi import APIRouter, HTTPException, Query

from app.core.state import app_state
from app.schemas.api_schemas import (
    AirportDetailResponse,
    AirportHistoryResponse,
    AirportListResponse,
    LiveTrafficResponse,
    LiveWeatherResponse,
)

router = APIRouter(prefix="/api/v1/airports", tags=["Airports"])

MONTH_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


@router.get("", response_model=AirportListResponse)
def list_airports(
    search: Optional[str] = Query(default=None, max_length=80),
    country: Optional[str] = Query(default=None, max_length=10),
    airport_type: Optional[str] = Query(default=None, max_length=40),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> AirportListResponse:
    ds = app_state.data_service
    if not ds.ready:
        raise HTTPException(status_code=503, detail={"code": "DATA_UNAVAILABLE", "message": "Airport dataset not loaded."})
    res = ds.list_airports(search=search, country=country, airport_type=airport_type, limit=limit, offset=offset)
    return AirportListResponse(**res)


@router.get("/{airport_id}", response_model=AirportDetailResponse)
def get_airport_detail(airport_id: str) -> AirportDetailResponse:
    ds = app_state.data_service
    if not ds.ready:
        raise HTTPException(status_code=503, detail={"code": "DATA_UNAVAILABLE", "message": "Airport dataset not loaded."})
    detail = ds.get_airport_detail(airport_id)
    if detail is None:
        raise HTTPException(status_code=404, detail={"code": "AIRPORT_NOT_FOUND", "message": f"Unknown airport identifier: {airport_id}"})
    return AirportDetailResponse(**detail)


@router.get("/{airport_id}/history", response_model=AirportHistoryResponse)
def get_airport_history(
    airport_id: str,
    month_from: Optional[str] = Query(default=None, alias="from"),
    month_to: Optional[str] = Query(default=None, alias="to"),
) -> AirportHistoryResponse:
    ds = app_state.data_service
    if not ds.ready:
        raise HTTPException(status_code=503, detail={"code": "DATA_UNAVAILABLE", "message": "Airport dataset not loaded."})
    if month_from and not MONTH_RE.match(month_from):
        raise HTTPException(status_code=422, detail={"code": "INVALID_MONTH", "message": "Query parameter 'from' must be YYYY-MM."})
    if month_to and not MONTH_RE.match(month_to):
        raise HTTPException(status_code=422, detail={"code": "INVALID_MONTH", "message": "Query parameter 'to' must be YYYY-MM."})

    history = ds.get_airport_history(airport_id, month_from=month_from, month_to=month_to)
    if history is None:
        raise HTTPException(status_code=404, detail={"code": "AIRPORT_NOT_FOUND", "message": f"Unknown airport identifier: {airport_id}"})
    return AirportHistoryResponse(**history)


@router.get("/{airport_id}/weather", response_model=LiveWeatherResponse)
def get_airport_live_weather(airport_id: str) -> LiveWeatherResponse:
    ds = app_state.data_service
    if not ds.ready:
        raise HTTPException(status_code=503, detail={"code": "DATA_UNAVAILABLE", "message": "Airport dataset not loaded."})
    if ds.get_airport_detail(airport_id) is None:
        raise HTTPException(status_code=404, detail={"code": "AIRPORT_NOT_FOUND", "message": f"Unknown airport identifier: {airport_id}"})
    return LiveWeatherResponse(**app_state.weather_service.get_live_metar(airport_id))


@router.get("/{airport_id}/traffic", response_model=LiveTrafficResponse)
def get_airport_live_traffic(airport_id: str) -> LiveTrafficResponse:
    ds = app_state.data_service
    if not ds.ready:
        raise HTTPException(status_code=503, detail={"code": "DATA_UNAVAILABLE", "message": "Airport dataset not loaded."})
    detail = ds.get_airport_detail(airport_id)
    if detail is None:
        raise HTTPException(status_code=404, detail={"code": "AIRPORT_NOT_FOUND", "message": f"Unknown airport identifier: {airport_id}"})
    airport = detail["airport"]
    return LiveTrafficResponse(
        **app_state.traffic_service.get_live_airspace(
            airport_id,
            latitude=airport.get("latitude"),
            longitude=airport.get("longitude"),
        )
    )
