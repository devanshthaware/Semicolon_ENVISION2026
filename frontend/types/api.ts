export interface ApiErrorPayload {
  error?: {
    code: string;
    message: string;
    details?: unknown;
  };
}

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  ready: boolean;
  artifacts: {
    panel_loaded: boolean;
    panel_rows: number;
    airports_loaded: number;
    risk_model_loaded: boolean;
    severity_model_loaded: boolean;
    shap_available: boolean;
    data_errors: string[];
  };
}

export interface MetadataResponse {
  project: string;
  problem_statement: string;
  data: {
    incident_source: string;
    airport_reference: string;
    geographic_scope: string;
    date_start: string | null;
    date_end: string | null;
    reported_incident_records: number | null;
    airport_count: number | null;
    airport_month_rows: number | null;
    panel_months: number | null;
    nasa_power_collected: boolean;
    ebird_gbif_collected: boolean;
  };
  models: {
    risk_classifier: {
      available: boolean;
      model_name: string | null;
      target: string | null;
      classes: string[];
    };
    severity_classifier: {
      available: boolean;
      target: string;
      release_status: string;
      operational_endpoint_enabled: boolean;
    };
  };
  source_manifest: Record<string, Record<string, unknown>>;
  limitations: string[];
}

export interface DashboardSummaryResponse {
  reported_incident_records: number;
  airports_in_panel: number;
  airports_mapped: number;
  airports_unmapped: number;
  panel_rows: number;
  panel_months: number;
  date_range: { start: string | null; end: string | null };
  available_reports: string[];
  monthly_trend: Array<{ month: string; reported_strikes: number }>;
  annual_trend: Array<{ YEAR: number; reported_records: number }>;
  seasonal_distribution: Array<{ SEASON: string; reported_records: number }>;
  top_airports: Array<{
    AIRPORT_ID: string;
    airport_name: string;
    faa_airport_name: string;
    iso_country: string;
    total_reported_strikes: number;
    latitude: number | string;
    longitude: number | string;
  }>;
  top_species: Array<{ species: string; reported_records: number }>;
  risk_model_comparison: Array<{
    model: string;
    accuracy: number;
    balanced_accuracy: number;
    macro_f1: number;
  }>;
  forecast_preview: Array<{ month: string; month_date: string; forecast_mean: number }>;
  data_quality: Record<string, unknown>;
  source_scope: string;
  count_interpretation: string;
}

export interface AirportListItem {
  airport_id: string;
  airport_name: string | null;
  faa_airport_name: string | null;
  ourairports_ident: string | null;
  iata_code: string | null;
  iso_country: string | null;
  airport_type: string | null;
  latitude: number | null;
  longitude: number | null;
  total_reported_strikes: number;
  positive_months: number;
  total_months: number;
  date_start: string | null;
  date_end: string | null;
  coordinate_matched: boolean;
}

export interface AirportListResponse {
  total: number;
  limit: number;
  offset: number;
  countries: string[];
  types: string[];
  items: AirportListItem[];
}

export interface AirportDetailResponse {
  airport: AirportListItem;
  seasonal_breakdown: Array<{ season: string; reported_strikes: number }>;
  available_months: string[];
  latest_month: string | null;
  coordinate_provenance: string;
  coverage_note: string;
}

export interface AirportHistoryResponse {
  airport_id: string;
  total_points: number;
  zero_report_note: string;
  items: Array<{
    month_start: string;
    reported_strike_count: number;
    has_reported_strike: number;
    year: number;
    month: number;
    season: string | null;
    lag_1m_reported_strikes: number | null;
    lag_3m_reported_strikes: number | null;
    rolling_3m_mean_prior: number | null;
    rolling_12m_mean_prior: number | null;
  }>;
}

export interface RiskPredictionResponse {
  airport_id: string;
  as_of_month: string;
  target_month: string;
  prediction_task: string;
  risk_category: string;
  class_scores: Record<string, number> | null;
  score_semantics: string;
  model_name: string;
  risk_threshold_positive_median: number | null;
  risk_label_rules: Record<string, string>;
  feature_values_used: Record<string, unknown>;
  limitations: string[];
}

export interface ForecastResponse {
  available: boolean;
  scope: string;
  airport_id: string | null;
  selected_method: string | null;
  horizon_months: number;
  historical_recent: Array<{ month: string; reported_strikes: number }>;
  forecast: Array<{ month: string; month_date: string; forecast_mean: number }>;
  comparison_metrics: Array<{ model: string; MAE: number; RMSE: number }>;
  has_confidence_intervals: boolean;
  limitations: string[];
}

export interface HotspotClusterItem {
  cluster_id: number;
  is_noise: boolean;
  records: number;
  centroid_lat: number;
  centroid_lon: number;
}

export interface HotspotResponse {
  available: boolean;
  eps_km: number;
  min_samples: number;
  earth_radius_km: number;
  coordinate_fields: string[];
  coordinate_provenance: string;
  total_clusters_excluding_noise: number;
  noise_records: number;
  total_clustered_records: number;
  clusters: HotspotClusterItem[];
  limitations: string[];
}

export interface ModelsOverviewResponse {
  risk_classifier: {
    available: boolean;
    model_name?: string;
    target_column?: string;
    target_definition?: string;
    feature_columns?: string[];
    feature_count?: number;
    classes?: string[];
    medium_class_note?: string | null;
    risk_threshold_positive_median?: number;
    risk_label_rules?: Record<string, string>;
    train_end_exclusive?: string;
    test_start?: string;
    pipeline_steps?: string[];
    comparison_metrics?: Array<{ model: string; accuracy: number; balanced_accuracy: number; macro_f1: number }>;
    limitations?: string[];
    sklearn_version?: string;
    error?: string;
  };
  severity_classifier: {
    available: boolean;
    release_status: string;
    operational_endpoint_enabled: boolean;
    status_banner: string;
    target: string;
    target_description: string;
    comparison_metrics: Array<{ model: string; balanced_accuracy: number; macro_f1: number }>;
    leakage_audit_summary: string;
    target_classes?: string[];
    balance_method?: string;
    training_class_weights?: Record<string, number>;
    feature_count?: number;
    pipeline_steps?: string[];
    error?: string;
  };
  shap_global: {
    available: boolean;
    features: Array<{
      feature: string;
      importance_mean: number;
      importance_std: number;
      method: string;
    }>;
    reason?: string;
    disclaimer: string;
  };
}

export interface LiveWeatherResponse {
  airport_id: string;
  available: boolean;
  source: string;
  icao_id?: string | null;
  station_name?: string | null;
  observation_time?: string | number | null;
  temp_c?: number | null;
  dewpoint_c?: number | null;
  wind_dir_deg?: string | number | null;
  wind_speed_kt?: number | null;
  wind_gust_kt?: number | null;
  visibility?: string | number | null;
  altimeter_hpa?: number | null;
  flight_category?: string | null;
  raw_metar?: string | null;
  reason?: string | null;
  note: string;
}

export interface LiveTrafficResponse {
  airport_id: string;
  available: boolean;
  source: string;
  observed_at_unix?: number | null;
  radius_deg?: number | null;
  total_aircraft?: number | null;
  airborne_aircraft?: number | null;
  on_ground_aircraft?: number | null;
  reason?: string | null;
  note: string;
}

export interface SyncStatusResponse {
  checked_at_utc: string;
  any_update_available: boolean;
  sources: Record<
    string,
    {
      url: string;
      reachable: boolean;
      local_size_bytes: number | null;
      remote_size_bytes: number | null;
      local_downloaded_at_utc: string | null;
      remote_last_modified: string | null;
      update_available: boolean;
    }
  >;
  sync_command: string;
}

export interface LiveHubsResponse {
  data_version: number;
  last_loaded_utc: string | null;
  hubs: Array<{
    airport_id: string;
    airport_name: string;
    latitude: number;
    longitude: number;
    total_reported_strikes: number;
    weather: LiveWeatherResponse;
    traffic: LiveTrafficResponse;
  }>;
  sensors: {
    connected_sensor_airports: string[];
    sensors_active: boolean;
    recent_detections: Array<Record<string, unknown>>;
  };
}
