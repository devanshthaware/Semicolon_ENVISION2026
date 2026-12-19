# API Contract — AeroGuard AI

**Status:** Proposed contract for the first web application release. These routes are not claimed to exist yet. Implement only after verifying the real repository, data artifacts and model bundles.

Base path: `/api/v1`

## 1. General API rules

- JSON request and response bodies.
- ISO dates: `YYYY-MM` for airport-month keys and `YYYY-MM-DD` for date boundaries.
- Airport identifiers are strings; do not coerce away leading zeros.
- Paginate lists with bounded `limit` and `offset`.
- Return a request error for unknown IDs, invalid dates or unavailable features.
- Never fabricate empty data or replace a missing dataset with demo observations.
- Include `data_as_of`, `source_scope` and `limitations` where relevant.
- Prediction outputs must identify the model task and prediction horizon.

## 2. Health and metadata

### `GET /health`

Confirms that the process is responding. It does not alone prove the models or datasets are ready.

Example response:

```json
{
  "status": "ok",
  "service": "aeroguard-api",
  "version": "0.1.0"
}
```

### `GET /api/v1/metadata`

Returns actual loaded data/model status and source coverage. Values must be populated from the source manifest, metadata JSON and runtime checks.

```json
{
  "project": "AeroGuard AI",
  "data": {
    "incident_source": "FAA National Wildlife Strike Database",
    "geographic_scope": "US-focused FAA reported records",
    "date_start": null,
    "date_end": null,
    "airport_count": null,
    "airport_month_rows": null,
    "nasa_power_collected": false
  },
  "models": {
    "risk_classifier": {"available": false, "model_name": null},
    "severity_classifier": {"available": false, "target": null, "release_status": "review_required"}
  },
  "limitations": [
    "Reported incidents are not a complete census of strikes.",
    "Current data does not include an aligned aircraft-movement exposure denominator."
  ]
}
```

The `null` and `false` values above are schema examples, not claims about a current deployment. Populate values from real files.

## 3. Dashboard summary

### `GET /api/v1/dashboard/summary`

Returns computed summary metrics such as reported incidents, airports in the processed panel, observed date range and model/report availability.

Suggested response shape:

```json
{
  "reported_incident_records": 0,
  "airports_in_panel": 0,
  "panel_months": 0,
  "date_range": {"start": null, "end": null},
  "available_reports": [],
  "source_scope": "US-focused FAA reported wildlife-strike data",
  "count_interpretation": "Counts are reports in the collected dataset, not exposure-adjusted rates."
}
```

Numbers must be read from the actual dataset. Do not ship the example zeroes as mock production data.

## 4. Airport endpoints

### `GET /api/v1/airports?search=&country=&limit=50&offset=0`

Returns only validated airport records represented in the current analysis dataset. Support search by ID/name and optional country filter when available.

### `GET /api/v1/airports/{airport_id}`

Returns one airport's validated metadata, matched identifier, coordinate provenance and reported-data coverage.

### `GET /api/v1/airports/{airport_id}/history?from=YYYY-MM&to=YYYY-MM`

Returns airport-month reported counts and optional lag/rolling fields. Mark zero values as no-report markers. Do not label them as confirmed zero strikes.

## 5. Risk prediction

### `GET /api/v1/airports/{airport_id}/risk?as_of_month=YYYY-MM`

Predicts the next consecutive calendar month's **reported strike-count category** for one airport.

Backend flow:

1. Confirm the airport exists in the FAA-derived panel and is within the training source domain.
2. Locate exactly one row for the requested `as_of_month`.
3. Read `feature_columns` from `risk_classifier.joblib`.
4. Select and order exactly those feature columns.
5. Pass the raw DataFrame into the saved pipeline. Do not manually reimplement its imputer/scaler/encoder.
6. Return predicted class and model class scores, if `predict_proba` exists.
7. Include the next-month target horizon, model metadata and reporting limitations.

Suggested response:

```json
{
  "airport_id": "<airport-id>",
  "as_of_month": "YYYY-MM",
  "target_month": "YYYY-MM",
  "prediction_task": "next_month_reported_strike_activity_category",
  "risk_category": "Low|Medium|High",
  "class_scores": null,
  "score_semantics": "Model class scores, not calibrated collision probabilities.",
  "model_name": "<loaded model name>",
  "risk_threshold_positive_median": null,
  "limitations": [
    "FAA reported-strike data is voluntary and U.S.-focused.",
    "No aircraft-movement exposure denominator is included."
  ]
}
```

The example class and null fields are schema placeholders only. Return 404 when the airport is unknown; return 422 when the month row or required features are unavailable. Do not forward-fill a row or synthesize feature values.

## 6. Forecast and hotspot endpoints

### `GET /api/v1/analytics/forecast`

Serves `monthly_strike_forecast.csv` and `forecast_model_comparison.csv` when available. It must identify whether the forecast is system-wide or airport-filtered, the selected method and the forecast horizon. Notebook 05 currently defaults to a system-wide monthly series with a 12-month horizon. If a user requests an airport-specific forecast but the saved report is system-wide, return an explicit scope mismatch.

Suggested response:

```json
{
  "scope": "system_wide|airport",
  "airport_id": null,
  "selected_method": "<from actual run output>",
  "horizon_months": 12,
  "forecast": [],
  "comparison_metrics": [],
  "limitations": ["Forecasts are for reported counts, not collision probabilities."]
}
```

### `GET /api/v1/analytics/hotspots`

Serves the actual DBSCAN summary/point outputs. Include `eps_km`, `min_samples`, coordinate field names, coordinate meaning and cluster count. If point-level results were not saved, return summary centroids only. Never treat noise cluster `-1` as low risk.

## 7. Explainability endpoint

### `GET /api/v1/models/risk/explanations/global`

Serves `shap_global_feature_importance.csv`, if generated. Return feature name, global mean absolute SHAP value, model/version metadata and a non-causality disclaimer. Do not claim local explanations for a specific airport unless local SHAP values are separately computed and validated.

## 8. Damage-indication endpoint — gated

### `POST /api/v1/models/damage-indication/predict`

**Do not enable this route until the severity-model release gate in `DATA_AND_ML_SPECIFICATION.md` passes.**

The current `INDICATED_DAMAGE` model was trained on existing incident records, and its candidate features have not been shown to be wholly available before an incident. The route must not imply that it predicts the damage from a future collision before a strike occurs.

If approved for a clearly defined research use case, require an explicit allowlisted feature object, validate every required feature, invoke the saved pipeline, and label the result as damage-indication classification under the approved prediction scenario. Use the model's actual `classes_` values and verified class mapping.

## 9. Errors

Use stable response shapes:

```json
{
  "error": {
    "code": "FEATURES_UNAVAILABLE",
    "message": "Prediction cannot be generated for this airport-month.",
    "details": null
  }
}
```

Suggested HTTP status codes:

| Status | Use |
|---|---|
| 400 | Malformed query or body |
| 404 | Unknown airport or report artifact |
| 422 | Valid syntax but invalid month/features/domain |
| 503 | Required model or dataset not loaded |
| 500 | Unexpected internal error; no internal traceback in response |

## 10. API versioning and contract maintenance

- Keep all first-release routes under `/api/v1`.
- Generate OpenAPI docs from FastAPI/Pydantic schemas.
- Add contract tests for happy paths, missing artifacts, unknown IDs, date parsing, feature mismatch and unavailable severity endpoint.
- Update this document and frontend TypeScript types whenever the real API contract changes.
