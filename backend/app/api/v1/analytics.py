from __future__ import annotations

from typing import Optional
from fastapi import APIRouter, HTTPException, Query

from app.core.state import app_state
from app.schemas.api_schemas import ForecastResponse, HotspotResponse

router = APIRouter(prefix="/api/v1/analytics", tags=["Analytics"])


@router.get("/forecast", response_model=ForecastResponse)
def get_forecast(airport_id: Optional[str] = Query(default=None)) -> ForecastResponse:
    ds = app_state.data_service
    fs = app_state.forecast_service
    try:
        data = fs.get_forecast(ds, airport_id=airport_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail={"code": "FORECAST_SCOPE_MISMATCH", "message": str(exc)},
        ) from exc

    if not data["available"]:
        raise HTTPException(
            status_code=404,
            detail={"code": "FORECAST_UNAVAILABLE", "message": "Forecast output report is not available."},
        )
    return ForecastResponse(**data)


@router.get("/hotspots", response_model=HotspotResponse)
def get_hotspots() -> HotspotResponse:
    hs = app_state.hotspot_service
    data = hs.get_hotspots()
    if not data["available"]:
        raise HTTPException(
            status_code=404,
            detail={"code": "HOTSPOTS_UNAVAILABLE", "message": "Hotspot summary report is not available."},
        )
    return HotspotResponse(**data)
