from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.core.state import app_state
from app.schemas.api_schemas import ModelsOverviewResponse

router = APIRouter(prefix="/api/v1/models", tags=["Models"])


@router.get("/overview", response_model=ModelsOverviewResponse)
def get_models_overview() -> ModelsOverviewResponse:
    ms = app_state.model_service
    return ModelsOverviewResponse(
        risk_classifier=ms.get_risk_info(),
        severity_classifier=ms.get_severity_info(),
        shap_global=ms.get_shap_info(),
    )


@router.get("/risk/explanations/global")
def get_global_shap() -> dict:
    ms = app_state.model_service
    shap_info = ms.get_shap_info()
    if not shap_info["available"]:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "SHAP_UNAVAILABLE",
                "message": shap_info.get("reason", "Global SHAP output was not generated."),
            },
        )
    return shap_info


@router.post("/damage-indication/predict")
def predict_damage_indication_gated() -> None:
    raise HTTPException(
        status_code=403,
        detail={
            "code": "SEVERITY_RELEASE_GATE_ACTIVE",
            "message": "Damage-indication operational prediction is disabled. Notebook 07 requires a post-event feature leakage audit and approved prediction-time allowlist before enabling this endpoint.",
        },
    )
