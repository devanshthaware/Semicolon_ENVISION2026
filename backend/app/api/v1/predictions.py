from __future__ import annotations

import re
from fastapi import APIRouter, HTTPException, Query

from app.core.state import app_state
from app.schemas.api_schemas import RiskPredictionResponse

router = APIRouter(prefix="/api/v1/airports", tags=["Predictions"])

MONTH_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


def _next_month(ym: str) -> str:
    year, month = int(ym[:4]), int(ym[5:7])
    if month == 12:
        return f"{year + 1:04d}-01"
    return f"{year:04d}-{month + 1:02d}"


@router.get("/{airport_id}/risk", response_model=RiskPredictionResponse)
def predict_airport_risk(
    airport_id: str,
    as_of_month: str = Query(..., description="Month in YYYY-MM format"),
) -> RiskPredictionResponse:
    ds = app_state.data_service
    ms = app_state.model_service

    if not MONTH_RE.match(as_of_month):
        raise HTTPException(
            status_code=422,
            detail={"code": "INVALID_MONTH", "message": "Query parameter 'as_of_month' must be in YYYY-MM format."},
        )
    if not ds.ready:
        raise HTTPException(
            status_code=503,
            detail={"code": "DATA_UNAVAILABLE", "message": "Airport-month panel is not loaded."},
        )
    if not ms.risk_available:
        raise HTTPException(
            status_code=503,
            detail={"code": "MODEL_UNAVAILABLE", "message": ms.risk_error or "Risk classifier is not loaded."},
        )

    if ds.get_airport_detail(airport_id) is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "AIRPORT_NOT_FOUND", "message": f"Unknown airport identifier: {airport_id}"},
        )

    row_df = ds.get_panel_row(airport_id, as_of_month)
    if row_df.empty:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "FEATURES_UNAVAILABLE",
                "message": f"No panel row exists for airport {airport_id} in month {as_of_month}.",
            },
        )
    if len(row_df) > 1:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "DUPLICATE_PANEL_ROW",
                "message": f"Multiple panel rows found for airport {airport_id} in month {as_of_month}.",
            },
        )

    try:
        result = ms.predict_risk(row_df)
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail={"code": "FEATURE_SCHEMA_MISMATCH", "message": str(exc)},
        ) from exc

    return RiskPredictionResponse(
        airport_id=airport_id.strip(),
        as_of_month=as_of_month,
        target_month=_next_month(as_of_month),
        prediction_task="next_month_reported_strike_activity_category",
        risk_category=result["risk_category"],
        class_scores=result["class_scores"],
        score_semantics="Model class scores, not calibrated collision probabilities.",
        model_name=result["model_name"],
        risk_threshold_positive_median=result["risk_threshold_positive_median"],
        risk_label_rules=result["risk_label_rules"],
        feature_values_used=result["feature_values_used"],
        limitations=result["limitations"]
        or [
            "FAA reported-strike data is voluntary and U.S.-focused.",
            "No aircraft-movement exposure denominator is included.",
        ],
    )
