from __future__ import annotations

from fastapi import APIRouter, HTTPException
from app.core.state import app_state
from app.schemas.api_schemas import DashboardSummaryResponse

router = APIRouter(prefix="/api/v1/dashboard", tags=["Dashboard"])


@router.get("/summary", response_model=DashboardSummaryResponse)
def get_dashboard_summary() -> DashboardSummaryResponse:
    ds = app_state.data_service
    ms = app_state.model_service
    fs = app_state.forecast_service
    if not ds.ready or ds.airports_summary_df is None:
        raise HTTPException(
            status_code=503,
            detail={"code": "DATA_UNAVAILABLE", "message": "Processed datasets are not loaded."},
        )

    dq = ds.data_quality_summary
    pv = ds.panel_validation
    mc = ds.map_coverage

    top_airports = (
        ds.airports_summary_df.head(15)[
            ["AIRPORT_ID", "airport_name", "faa_airport_name", "iso_country", "total_reported_strikes", "latitude", "longitude"]
        ]
        .fillna("")
        .to_dict(orient="records")
    )

    monthly_trend = ds.get_monthly_panel_totals(limit=120)
    forecast_data = fs.get_forecast(ds)

    return DashboardSummaryResponse(
        reported_incident_records=int(dq.get("faa", {}).get("clean_rows", 0)),
        airports_in_panel=int(pv.get("airports", len(ds.airports_summary_df))),
        airports_mapped=int(mc.get("airport_ids_mapped", 0)),
        airports_unmapped=int(mc.get("airport_ids_without_coordinates", 0)),
        panel_rows=int(pv.get("rows", 0)),
        panel_months=int(pv.get("months", 0)),
        date_range={
            "start": str(dq.get("faa", {}).get("date_min", ""))[:10] or None,
            "end": str(dq.get("faa", {}).get("date_max", ""))[:10] or None,
        },
        available_reports=ds.available_reports,
        monthly_trend=monthly_trend,
        annual_trend=ds.annual_counts,
        seasonal_distribution=ds.seasonal_counts,
        top_airports=top_airports,
        top_species=ds.top_species,
        risk_model_comparison=ms.risk_comparison,
        forecast_preview=forecast_data.get("forecast", []),
        data_quality=dq,
        source_scope="US-focused FAA reported wildlife-strike data",
        count_interpretation="Historical FAA reported wildlife-strike records. Reporting is voluntary and the dataset is U.S.-focused. Counts are not exposure-adjusted collision probabilities.",
    )
