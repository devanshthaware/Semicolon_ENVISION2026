from __future__ import annotations

from typing import Any, Optional
from pydantic import BaseModel, Field


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: Optional[Any] = None


class ErrorResponse(BaseModel):
    error: ErrorDetail


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    ready: bool
    artifacts: dict[str, Any]


class MetadataResponse(BaseModel):
    project: str
    problem_statement: str
    data: dict[str, Any]
    models: dict[str, Any]
    source_manifest: dict[str, Any]
    limitations: list[str]


class DashboardSummaryResponse(BaseModel):
    reported_incident_records: int
    airports_in_panel: int
    airports_mapped: int
    airports_unmapped: int
    panel_rows: int
    panel_months: int
    date_range: dict[str, Optional[str]]
    available_reports: list[str]
    monthly_trend: list[dict[str, Any]]
    annual_trend: list[dict[str, Any]]
    seasonal_distribution: list[dict[str, Any]]
    top_airports: list[dict[str, Any]]
    top_species: list[dict[str, Any]]
    risk_model_comparison: list[dict[str, Any]]
    forecast_preview: list[dict[str, Any]]
    data_quality: dict[str, Any]
    source_scope: str
    count_interpretation: str


class AirportListItem(BaseModel):
    airport_id: str
    airport_name: Optional[str] = None
    faa_airport_name: Optional[str] = None
    ourairports_ident: Optional[str] = None
    iata_code: Optional[str] = None
    iso_country: Optional[str] = None
    airport_type: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    total_reported_strikes: int
    positive_months: int
    total_months: int
    date_start: Optional[str] = None
    date_end: Optional[str] = None
    coordinate_matched: bool


class AirportListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    countries: list[str]
    types: list[str]
    items: list[AirportListItem]


class AirportDetailResponse(BaseModel):
    airport: AirportListItem
    seasonal_breakdown: list[dict[str, Any]]
    available_months: list[str]
    latest_month: Optional[str] = None
    coordinate_provenance: str
    coverage_note: str


class AirportHistoryPoint(BaseModel):
    month_start: str
    reported_strike_count: int
    has_reported_strike: int
    year: int
    month: int
    season: Optional[str] = None
    lag_1m_reported_strikes: Optional[float] = None
    lag_3m_reported_strikes: Optional[float] = None
    rolling_3m_mean_prior: Optional[float] = None
    rolling_12m_mean_prior: Optional[float] = None


class AirportHistoryResponse(BaseModel):
    airport_id: str
    total_points: int
    zero_report_note: str
    items: list[AirportHistoryPoint]


class RiskPredictionResponse(BaseModel):
    airport_id: str
    as_of_month: str
    target_month: str
    prediction_task: str
    risk_category: str
    class_scores: Optional[dict[str, float]] = None
    score_semantics: str
    model_name: str
    risk_threshold_positive_median: Optional[float] = None
    risk_label_rules: dict[str, str]
    feature_values_used: dict[str, Any]
    limitations: list[str]


class ForecastResponse(BaseModel):
    available: bool
    scope: str
    airport_id: Optional[str] = None
    selected_method: Optional[str] = None
    horizon_months: int
    historical_recent: list[dict[str, Any]]
    forecast: list[dict[str, Any]]
    comparison_metrics: list[dict[str, Any]]
    has_confidence_intervals: bool = False
    limitations: list[str]


class HotspotClusterItem(BaseModel):
    cluster_id: int
    is_noise: bool
    records: int
    centroid_lat: float
    centroid_lon: float


class HotspotResponse(BaseModel):
    available: bool
    eps_km: float
    min_samples: int
    earth_radius_km: float
    coordinate_fields: list[str]
    coordinate_provenance: str
    total_clusters_excluding_noise: int
    noise_records: int
    total_clustered_records: int
    clusters: list[HotspotClusterItem]
    limitations: list[str]


class ModelsOverviewResponse(BaseModel):
    risk_classifier: dict[str, Any]
    severity_classifier: dict[str, Any]
    shap_global: dict[str, Any]


class LiveWeatherResponse(BaseModel):
    airport_id: str
    available: bool
    source: str
    icao_id: Optional[str] = None
    station_name: Optional[str] = None
    observation_time: Optional[Any] = None
    temp_c: Optional[float] = None
    dewpoint_c: Optional[float] = None
    wind_dir_deg: Optional[Any] = None
    wind_speed_kt: Optional[float] = None
    wind_gust_kt: Optional[float] = None
    visibility: Optional[Any] = None
    altimeter_hpa: Optional[float] = None
    flight_category: Optional[str] = None
    raw_metar: Optional[str] = None
    reason: Optional[str] = None
    note: str


class LiveTrafficResponse(BaseModel):
    airport_id: str
    available: bool
    source: str
    observed_at_unix: Optional[int] = None
    radius_deg: Optional[float] = None
    total_aircraft: Optional[int] = None
    airborne_aircraft: Optional[int] = None
    on_ground_aircraft: Optional[int] = None
    reason: Optional[str] = None
    note: str


class SyncStatusResponse(BaseModel):
    checked_at_utc: str
    any_update_available: bool
    sources: dict[str, Any]
    sync_command: str
