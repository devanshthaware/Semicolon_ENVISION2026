# Application Readiness Audit — AeroGuard AI (PS08)

**Audit Date:** 2026-12-20  
**Target Stack:** FastAPI (Python) + Next.js App Router (TypeScript, Tailwind CSS)  
**Runtime Verified:** Python 3.14.6 (`scikit-learn 1.9.0`, `joblib 1.5.3`, `pydantic 2.13.4`, `uvicorn 0.40.0`, `pytest 9.0.3`, `httpx 0.28.1`; `fastapi` to be installed; `shap` not installed), Node.js `v26.1.0`, npm `11.13.0`.

---

## 1. Repository Inventory

- **Root files:** `AGENTS.md`, `README.md`, `SOURCE_REFERENCES.md`, `requirements.txt`, `app.py` (existing Streamlit prototype).
- **Documentation (`docs/`):** All 9 specification files present (`PROJECT_OVERVIEW.md`, `REQUIREMENTS.md`, `SYSTEM_ARCHITECTURE.md`, `DATA_AND_ML_SPECIFICATION.md`, `API_CONTRACT.md`, `UI_UX_SPECIFICATION.md`, `IMPLEMENTATION_PLAN.md`, `TESTING_AND_ACCEPTANCE.md`, `NOTEBOOK_TRACEABILITY.md`).
- **Notebooks (`notebooks/`):** All 9 notebooks (`01` through `09`) present.
- **Data (`data/`):**
  - `data/raw/`: `faa_wildlife_strikes.zip` (134.68 MB), `Public.xlsx` (160.78 MB), `ourairports_airports.csv` (12.79 MB). No `nasa_power/` directory (`COLLECT_NASA_WEATHER = False`).
  - `data/processed/`: `cleaned_faa_strikes.csv` (218.88 MB; 363,315 rows × 106 cols), `cleaned_airports.csv` (12.24 MB; 86,582 rows × 21 cols), `airport_monthly_dataset.csv` (382.15 MB; 1,250,748 rows × 26 cols), plus 3 duplicate-review CSVs.
  - `data/metadata/`: `source_manifest.json`.
- **Models (`models/`):** `risk_classifier.joblib` (1.88 GB), `severity_classifier.joblib` (168.13 MB).
- **Frontend/Backend code:** None yet (`backend/` and `frontend/` do not exist).

---

## 2. Model Compatibility & Feature Schemas

### Model A: Risk Classifier (`models/risk_classifier.joblib`)
- **Status:** Compatible and loadable (`scikit-learn 1.9.0`, ~4.21s load time).
- **Bundle Keys:** `pipeline`, `model_name` (`"Random Forest"`), `feature_columns`, `target_column` (`"NEXT_MONTH_STRIKES"`), `target_definition`, `risk_threshold_positive_median` (`1.0`), `risk_label_rules`, `train_end_exclusive` (`"2019-07-01"`), `test_start` (`"2019-07-01"`), `limitations`.
- **Pipeline Steps:** `["preprocessor", "classifier"]`.
- **Saved Feature Columns (12, exact order):** `YEAR`, `MONTH`, `QUARTER`, `SEASON`, `MONTH_SIN`, `MONTH_COS`, `LATITUDE`, `LONGITUDE`, `LAG_1M_REPORTED_STRIKES`, `LAG_3M_REPORTED_STRIKES`, `ROLLING_3M_MEAN_PRIOR`, `ROLLING_12M_MEAN_PRIOR`.
- **Observed Classes:** `["High", "Low"]` only. Because `risk_threshold_positive_median == 1.0`, `0 < count < 1.0` has no integer realizations, so `Medium` does not appear in the trained classifier.

### Model B: Damage-Indication Classifier (`models/severity_classifier.joblib`)
- **Status:** Loadable (~0.81s), **GATED — Research Only (Release Gate NOT Passed)**.
- **Bundle Keys:** `pipeline`, `feature_columns` (100 columns), `target` (`"INDICATED_DAMAGE"`), `target_classes` (`["0", "1"]`), `balance_method` (`"inverse-frequency sample weights"`), `training_class_weights` (`{'0': 0.5329, '1': 8.1016}`).
- **Pipeline Steps:** `["prep", "model"]`.
- **Raw Target Distribution (`cleaned_faa_strikes.csv`):** `0` = 340,893 (no indicated damage); `1` = 22,422 (indicated damage).
- **Leakage Audit Finding:** `LEAKAGE_COLS` was empty in Notebook 07. The 100 features include post-event outcome fields (`DAMAGE_LEVEL`, `DAM_*`, `STR_*`, `ING_*`, `COST_REPAIRS`, `COST_OTHER`, `AOS`, `EFFECT`, `NR_INJURIES`, `NR_FATALITIES`, `REMAINS_COLLECTED`, `REMARKS`, `COMMENTS`, `LUPDATE`). Therefore, no operational damage-prediction endpoint will be exposed.

---

## 3. Report and Visualization Inventory

- **Present in `reports/`:** `data_quality_summary.json`, `airport_month_panel_validation.json`, `model_run_manifest.json`, `risk_model_metadata.json`, `risk_model_comparison.csv`, `forecast_model_comparison.csv`, `monthly_strike_forecast.csv`, `geographic_hotspot_summary.csv` (718 rows), `severity_model_comparison.csv`, EDA CSVs (`eda_*`), missing-value reports, and `reports/visualizations/` (Plotly HTMLs + `overview_metrics.csv`, `airport_map_coverage.json`, `airport_reported_counts.csv`).
- **Missing / Not Generated:**
  - `reports/shap_global_feature_importance.csv` — **Not generated** because `shap` was not installed when Notebook 08 executed.
  - Folium HTML hotspot map — **Not generated** because `folium` was not installed when Notebook 06 executed (`geographic_hotspot_summary.csv` WAS generated).
  - NASA POWER weather data — **Not collected** (`COLLECT_NASA_WEATHER = False`).

---

## 4. Missing Dependencies & Identified Risks

1. **Missing Python package:** `fastapi` needs to be installed in the Python environment for the backend.
2. **Large Panel & Model Footprint:** `airport_monthly_dataset.csv` is 382 MB (1.25M rows) and `risk_classifier.joblib` is 1.88 GB. Startup must load the model once and build compact in-memory lookup indexes/precomputed summaries rather than scanning CSVs per request.
3. **Absent `Medium` class & Missing SHAP CSV:** The API and UI must handle `["High", "Low"]` classes and the missing `shap_global_feature_importance.csv` gracefully without fabricating data.

---

## 5. Recommended Implementation Sequence

1. **Phase 1–2 (Backend Foundation & Read-Only APIs):** Install `fastapi`, create `backend/app/` with startup artifact validation, compact airport/panel indexing, and `/health`, `/api/v1/metadata`, `/api/v1/dashboard/summary`, `/api/v1/airports`, `/api/v1/analytics/forecast`, `/api/v1/analytics/hotspots`, and `/api/v1/models/*`.
2. **Phase 3–4 (Risk Inference & Severity Gate):** Implement `/api/v1/airports/{airport_id}/risk` using the exact 12 `feature_columns` and saved pipeline; keep `/api/v1/models/damage-indication/predict` disabled/gated; write pytest suite including direct pipeline parity tests.
3. **Phase 5–6 (Next.js Frontend):** Initialize `frontend/` with Next.js App Router, TypeScript, Tailwind CSS, Recharts, and Leaflet; build all 6 required modules with dark aviation-safety theme and explicit limitations.
4. **Phase 7–8 (QA, Builds, Docs):** Run backend pytest suite, frontend TypeScript/production build, end-to-end smoke test, and synchronize documentation.
