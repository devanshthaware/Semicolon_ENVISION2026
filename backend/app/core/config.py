from __future__ import annotations

import os
from pathlib import Path
from pydantic import BaseModel, Field


def _resolve_project_root() -> Path:
    env_root = os.getenv("AEROGUARD_PROJECT_ROOT")
    if env_root:
        p = Path(env_root)
        if not p.is_absolute():
            p = (Path(__file__).resolve().parents[2] / p).resolve()
        return p
    # Default: backend/app/core/config.py -> repo root is 3 levels up
    return Path(__file__).resolve().parents[3]


class Settings(BaseModel):
    app_name: str = "AeroGuard AI API"
    app_version: str = "0.1.0"
    env: str = Field(default_factory=lambda: os.getenv("AEROGUARD_ENV", "development"))
    log_level: str = Field(default_factory=lambda: os.getenv("AEROGUARD_LOG_LEVEL", "INFO"))
    project_root: Path = Field(default_factory=_resolve_project_root)
    cors_origins: list[str] = Field(
        default_factory=lambda: [
            o.strip()
            for o in os.getenv(
                "AEROGUARD_CORS_ORIGINS",
                "http://localhost:3000,http://127.0.0.1:3000",
            ).split(",")
            if o.strip()
        ]
    )
    load_risk_model: bool = Field(
        default_factory=lambda: os.getenv("AEROGUARD_LOAD_RISK_MODEL", "true").lower() == "true"
    )
    load_severity_model: bool = Field(
        default_factory=lambda: os.getenv("AEROGUARD_LOAD_SEVERITY_MODEL", "true").lower() == "true"
    )
    auto_sync_interval_sec: int = Field(
        default_factory=lambda: int(os.getenv("AEROGUARD_AUTO_SYNC_INTERVAL_SEC", "3600"))
    )
    sensor_api_key: str = Field(
        default_factory=lambda: os.getenv("AEROGUARD_SENSOR_API_KEY", "")
    )

    @property
    def data_raw_dir(self) -> Path:
        return self.project_root / "data" / "raw"

    @property
    def data_processed_dir(self) -> Path:
        return self.project_root / "data" / "processed"

    @property
    def data_metadata_dir(self) -> Path:
        return self.project_root / "data" / "metadata"

    @property
    def models_dir(self) -> Path:
        return self.project_root / "models"

    @property
    def reports_dir(self) -> Path:
        return self.project_root / "reports"

    @property
    def panel_path(self) -> Path:
        return self.data_processed_dir / "airport_monthly_dataset.csv"

    @property
    def faa_clean_path(self) -> Path:
        return self.data_processed_dir / "cleaned_faa_strikes.csv"

    @property
    def airports_clean_path(self) -> Path:
        return self.data_processed_dir / "cleaned_airports.csv"

    @property
    def manifest_path(self) -> Path:
        return self.data_metadata_dir / "source_manifest.json"

    @property
    def risk_model_path(self) -> Path:
        return self.models_dir / "risk_classifier.joblib"

    @property
    def severity_model_path(self) -> Path:
        return self.models_dir / "severity_classifier.joblib"


settings = Settings()
