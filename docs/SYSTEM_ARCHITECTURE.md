# System Architecture — AeroGuard AI

## 1. Architecture status

The data science workflow exists in Jupyter notebooks. The web application architecture below is the **proposed implementation**, not a description of already-deployed frontend or backend services.

Recommended stack:

- Frontend: Next.js App Router + TypeScript + Tailwind CSS + shadcn/ui.
- Backend: FastAPI + Pydantic.
- ML: Python + scikit-learn + joblib + SHAP outputs.
- Initial data store: read-only processed CSV/JSON/HTML/CSV report artifacts.
- Optional database: defer until persistence, user-specific state or query performance makes one necessary.

## 2. High-level flow

```mermaid
flowchart TD
    FAA[FAA Wildlife Strike Database] --> RAW[Raw source snapshot]
    OA[OurAirports airport metadata] --> RAW
    NASA[NASA POWER monthly point API<br/>optional, disabled by default] --> RAW
    RAW --> N01[Notebook 01<br/>collection, cleaning, provenance]
    N01 --> CLEAN[Cleaned strike and airport tables]
    CLEAN --> N02[Notebook 02<br/>EDA and airport-month panel]
    N02 --> PANEL[airport_monthly_dataset.csv]
    CLEAN --> N03[Notebook 03<br/>visualizations]
    PANEL --> N04[Notebook 04<br/>next-month risk classifier]
    CLEAN --> N05[Notebook 05<br/>monthly count forecast]
    CLEAN --> N06[Notebook 06<br/>DBSCAN clustering]
    CLEAN --> N07[Notebook 07<br/>damage-indication classifier]
    N04 --> RISK[ risk_classifier.joblib ]
    N07 --> DAMAGE[ severity_classifier.joblib ]
    RISK --> N08[Notebook 08<br/>global SHAP]
    N04 --> N09[Notebook 09<br/>evaluation inventory]
    N05 --> N09
    N06 --> N09
    N07 --> N09
    PANEL --> API[FastAPI read-only data and inference layer]
    RISK --> API
    DAMAGE --> API
    N03 --> API
    N05 --> API
    N06 --> API
    N08 --> API
    API --> WEB[Next.js dashboard]
    WEB --> USERS[Analysts / evaluators]
```

## 3. Logical components

### 3.1 Data and research layer

- `data/raw/`: original downloaded archive/workbooks/CSV/API JSON responses.
- `data/processed/`: cleaned strike table, airport metadata and monthly panel.
- `data/metadata/source_manifest.json`: source provenance and download evidence.
- `notebooks/`: sequential research and modelling workflow.
- `reports/`: data-quality, evaluation, forecast, hotspot, SHAP and visualization outputs.

The frontend and backend must not mutate these research assets during ordinary requests.

### 3.2 Model artifact layer

- `models/risk_classifier.joblib`: pipeline and metadata for next-month reported-strike category classification.
- `models/severity_classifier.joblib`: pipeline and metadata for binary `INDICATED_DAMAGE` classification.

The models solve different problems and use different pipeline-step names and bundle keys. A model registry in the API should load and validate each independently. Do not average their outputs.

### 3.3 Backend layer

Suggested modules:

```text
backend/
├── app/
│   ├── main.py
│   ├── core/
│   │   └── config.py
│   ├── api/v1/
│   │   ├── health.py
│   │   ├── dashboard.py
│   │   ├── airports.py
│   │   ├── predictions.py
│   │   ├── analytics.py
│   │   └── models.py
│   ├── schemas/
│   ├── services/
│   │   ├── data_service.py
│   │   ├── model_service.py
│   │   ├── forecast_service.py
│   │   └── hotspot_service.py
│   └── tests/
├── pyproject.toml or requirements.txt
└── .env.example
```

Responsibilities:

- Load configuration and artifact paths once.
- Validate model bundles and source schemas at startup.
- Keep each prediction task in its own service.
- Select model features using the stored feature list and exact column order.
- Serve existing forecast/hotspot/SHAP reports; do not recompute expensive notebook analyses in HTTP handlers.
- Return explicit unavailable/degraded states when inputs or artifacts are missing.

### 3.4 Frontend layer

Suggested modules:

```text
frontend/
├── app/
│   ├── page.tsx
│   ├── airports/
│   ├── trends/
│   ├── hotspots/
│   ├── models/
│   └── methodology/
├── components/
│   ├── dashboard/
│   ├── airports/
│   ├── charts/
│   ├── maps/
│   └── shared/
├── lib/
│   ├── api.ts
│   └── types.ts
└── .env.example
```

Use a map library such as Leaflet/React-Leaflet or MapLibre only after selecting the tile provider and reviewing its usage requirements. The map layer should use validated airport/cluster coordinates from the processed artifacts.

## 4. Data storage decision

### Initial release: file-backed and read-only

Serve the existing dataset and reports from configured paths. Load compact summary tables at startup or create lightweight precomputed JSON/CSV files. Do not parse the full airport-month CSV for every dashboard request.

### Later option: database

A database may be justified if the product later needs user accounts, filters at scale, saved analyst annotations, daily data refreshes or multi-source joins. If selected, consider PostgreSQL and PostGIS for spatial operations. This is not an initial requirement and must not be added just for architectural decoration.

## 5. Data-flow contracts

1. Notebook outputs are the source of truth for historic analysis and model training.
2. The API loads raw input feature rows and passes them through the saved pipeline.
3. The frontend displays API data with coverage and methodology context.
4. Forecast counts, risk categories, severity class labels, cluster IDs and SHAP values remain separate data types.
5. All outputs include provenance/version metadata where available.

## 6. Model inference lifecycle

- Load each trusted joblib bundle at process startup.
- Validate required dictionary keys, pipeline step names and feature columns.
- Confirm the `scikit-learn` version used for training is compatible with the runtime environment.
- For risk prediction, select one airport-month row and reindex it to the bundle's `feature_columns`.
- Use the saved full pipeline for `predict` and, if supported, `predict_proba`.
- Return the label and model class scores separately from any absolute collision-risk terminology.
- For the damage model, do not expose pre-event prediction until the feature leakage review is complete.

## 7. Deployment boundary

For a demo deployment, frontend and backend can be deployed separately. Configure the frontend's API base URL and backend CORS origins through environment variables. Keep model and data artifacts in a durable, versioned location accessible to the backend. Do not store the only model copy in an ephemeral deployment filesystem.

## 8. Architecture risks

- A 1.25-million-row airport-month panel may be too large to reload for every request.
- FAA airport IDs and OurAirports identifiers must be checked before relying on the map join.
- FAA reported counts have reporting bias and no movement denominator in the current project.
- Notebook 06's coordinate fields must be verified before the map claims exact strike locations.
- Notebook 07's candidate features require a documented leakage audit.
- Model artifacts may be sensitive to Python/scikit-learn version changes; test loading in the deployment environment.
