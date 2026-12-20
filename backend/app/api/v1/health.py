from __future__ import annotations

from fastapi import APIRouter, Query
from app.core.config import settings
from app.core.state import app_state
from app.schemas.api_schemas import HealthResponse, MetadataResponse, SyncStatusResponse

router = APIRouter(tags=["Health & Metadata"])


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    ds = app_state.data_service
    ms = app_state.model_service
    return HealthResponse(
        status="ok",
        service="aeroguard-api",
        version=settings.app_version,
        ready=ds.ready and ms.risk_available,
        artifacts={
            "panel_loaded": ds.ready,
            "panel_rows": int(len(ds.panel_df)) if ds.panel_df is not None else 0,
            "airports_loaded": int(len(ds.airports_summary_df)) if ds.airports_summary_df is not None else 0,
            "risk_model_loaded": ms.risk_available,
            "severity_model_loaded": ms.severity_available,
            "shap_available": ms.shap_available,
            "data_errors": ds.errors,
        },
    )


@router.get("/api/v1/metadata", response_model=MetadataResponse)
def get_metadata() -> MetadataResponse:
    ds = app_state.data_service
    ms = app_state.model_service
    dq = ds.data_quality_summary
    pv = ds.panel_validation
    return MetadataResponse(
        project="AeroGuard AI",
        problem_statement="PS08 — Airport Wildlife Intelligence: Predicting Aircraft-Wildlife Collision Risks",
        data={
            "incident_source": "FAA National Wildlife Strike Database",
            "airport_reference": "OurAirports (airports.csv)",
            "geographic_scope": "US-focused FAA reported records (not validated for Indian or global operations)",
            "date_start": str(dq.get("faa", {}).get("date_min", ""))[:10] or None,
            "date_end": str(dq.get("faa", {}).get("date_max", ""))[:10] or None,
            "reported_incident_records": dq.get("faa", {}).get("clean_rows"),
            "airport_count": pv.get("airports"),
            "airport_month_rows": pv.get("rows"),
            "panel_months": pv.get("months"),
            "nasa_power_collected": False,
            "ebird_gbif_collected": False,
        },
        models={
            "risk_classifier": {
                "available": ms.risk_available,
                "model_name": ms.risk_bundle.get("model_name") if ms.risk_bundle else None,
                "target": ms.risk_bundle.get("target_column") if ms.risk_bundle else None,
                "classes": [str(c) for c in ms.risk_bundle["pipeline"].classes_] if ms.risk_bundle else [],
            },
            "severity_classifier": {
                "available": ms.severity_available,
                "target": "INDICATED_DAMAGE",
                "release_status": "review_required",
                "operational_endpoint_enabled": False,
            },
        },
        source_manifest=ds.source_manifest,
        limitations=[
            "FAA wildlife-strike reporting is voluntary and U.S.-focused; reported incidents are not a complete census.",
            "Current data does not include an aligned aircraft-movement exposure denominator.",
            "A zero in the airport-month panel means no matching report in the collected FAA dataset, not confirmed absence of a strike.",
            "Risk classifier outputs are next-month reported-strike-count categories, not calibrated collision probabilities.",
            "Severity classifier (INDICATED_DAMAGE) is research-only pending post-event feature leakage audit.",
        ],
    )


@router.get("/api/v1/sync/status", response_model=SyncStatusResponse)
def get_sync_status(force: bool = Query(default=False)) -> SyncStatusResponse:
    ds = app_state.data_service
    return SyncStatusResponse(**app_state.sync_service.check_upstream(ds.source_manifest, force=force))
