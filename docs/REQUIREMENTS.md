# Product Requirements — AeroGuard AI

## 1. Scope

This requirements document covers the web application built around the existing notebooks and trained artifacts. The first release is a read-only analytics dashboard with controlled model inference. It is not a real-time aviation safety system.

## 2. User roles

| Role | Access / needs |
|---|---|
| Viewer / evaluator | Read dashboard metrics, maps, trends, explanations, source and methodology pages |
| Analyst | Filter airport and time data, inspect detailed trends and model evaluation |
| Developer / maintainer | Run data and model checks, update source snapshots, manage model versions and application configuration |

Authentication is not required for the initial local/demo prototype unless the repository or deployment environment requires it. Do not invent an admin workflow without a product requirement.

## 3. Functional requirements

### FR-01 — Data and artifact validation

- The backend must verify the configured processed-data files and model bundles at startup or through an explicit diagnostics command.
- Report absent files and schema mismatches clearly.
- Do not create replacement data or substitute fabricated data when an artifact is missing.
- Expose the available data date range, airport coverage and last-updated/provenance fields when available.

### FR-02 — Dashboard overview

- Show real summary figures derived from the processed datasets or saved reports.
- Suitable summary fields include reported incident records, airports represented, observed date range, available model artifacts and latest processed-data update.
- Do not use a card titled “collision probability” or display a percentage as a collision probability unless a separate calibrated and validated model is added.

### FR-03 — Airport explorer

- Provide searchable/filterable airports represented in the current FAA-derived airport-month panel.
- Show airport identifier, name, country and coordinates only where they have validated metadata matches.
- Show historical reported-strike counts by month and the relevant coverage caveat.
- Unknown airport identifiers must remain identifiable as unmatched; do not silently delete them or assign a nearby airport.

### FR-04 — Next-month reported-strike classification

- Use `risk_classifier.joblib` and the exact `feature_columns` stored in its bundle.
- Resolve one valid airport-month feature row and predict the next consecutive calendar month's reported-strike activity category.
- Display Low / Medium / High with the saved target definition and training-derived threshold context.
- If an airport has no usable row or required features are unavailable, return an explicit unavailable response rather than guessing.
- Any `predict_proba` values must be labelled as model class scores/estimated class probabilities, not collision probabilities or calibrated safety risk.

### FR-05 — Seasonal / monthly count forecast

- Show the saved output of Notebook 05 (`monthly_strike_forecast.csv`) and the comparison report (`forecast_model_comparison.csv`) when present.
- Clearly state the time horizon, series scope (system-wide or selected airport), forecast method selected and forecast uncertainty availability.
- The current notebook uses a 12-month horizon and compares seasonal-naive with SARIMA. It does not save a persistent forecast `.joblib` model.
- If the selected forecast output does not correspond to the requested airport, do not present it as airport-specific.

### FR-06 — Geographic hotspot exploration

- Show actual DBSCAN output from Notebook 06 when available.
- Display cluster centroids/counts and preserve `-1` as noise/unassigned when point-level labels are available.
- Show the exact coordinate provenance and chosen radius/minimum-sample settings.
- Do not label a cluster “high collision probability”.
- If the selected coordinates are airport coordinates, label the view as airport-level concentration of reports rather than precise strike locations.

### FR-07 — Damage-indication research output

- Show `severity_classifier.joblib` metadata and evaluation only after the model's target mapping and feature leakage audit are documented.
- Target field: `INDICATED_DAMAGE` (binary indicator in the current training run).
- Do not call this a multi-class damage-severity forecast. The separate FAA `DAMAGE` field has detailed categories, but Notebook 07 currently detects and trains on `INDICATED_DAMAGE`.
- Do not offer pre-event damage prediction until the allowed features are verified to exist before an incident.

### FR-08 — Explainability

- Show the global SHAP feature-importance output from Notebook 08 when available.
- Explain that SHAP values indicate model contribution/behaviour, not causal relationships.
- The current notebook creates global importance; do not imply that it creates a validated per-airport local explanation unless that capability is implemented and tested separately.

### FR-09 — Model and data methodology

- Provide a methodology page describing source links, collection coverage, transformation steps, model purpose, validation design and limitations.
- Distinguish collected datasets from optional sources that were only considered.
- Display current source geography and coverage. Do not imply Indian validation.

### FR-10 — Health and diagnostics

- Expose a health endpoint that confirms the API process is running.
- Provide a model/data diagnostics endpoint or developer command that reports model bundle loading, key presence, expected feature columns, input files and report availability.
- Do not expose filesystem paths or stack traces to public users.

## 4. Non-functional requirements

### NFR-01 — Reproducibility

- Keep source manifests, collection timestamps, SHA-256 hashes, data-quality outputs and model metadata.
- Pin or constrain Python package versions used by the serialized scikit-learn pipelines.
- The same feature row and same model artifact should reproduce the same prediction, subject to documented software-version constraints.

### NFR-02 — Reliability

- Missing or corrupt datasets/models must cause a clear degraded state, not a fake empty dashboard.
- API routes must validate identifiers, dates, limits and filters.
- Prediction services must use the saved preprocessing pipeline.

### NFR-03 — Performance

- Load models once at application startup, not once per request.
- Avoid loading the full 1.25-million-row panel on every API call. Use startup caching, compact derived summaries or a database only when required.
- Paginate airport lists and limit large history queries.

### NFR-04 — Security

- Do not commit secrets, `.env` files, credentials or personal reporter fields.
- Restrict CORS and validate request bodies.
- Load only trusted project-owned joblib files. Joblib/pickle artifacts must not be accepted from untrusted users.
- Do not expose full raw comments, remarks, reporter names or other unnecessary personally identifying fields in the UI.

### NFR-05 — Accessibility and usability

- Responsive layouts for desktop and mobile.
- Keyboard-accessible controls, readable labels, sufficient contrast and text alternatives for charts/maps.
- Colour must not be the only way to distinguish risk categories or cluster states.

### NFR-06 — Explainability and honesty

- Every model output must identify the task, time horizon, data basis, model version and limitations.
- Never state that model output guarantees safety or predicts a collision with certainty.

## 5. Out of scope for initial release

- Real-time wildlife radar, cameras, acoustic/IoT sensors or live bird tracking.
- Automated runway closure, flight dispatch or air traffic control recommendations.
- A universal/global collision probability.
- Model training from the web application.
- Synthetic or generated incident records.
- Multi-tenant account management unless separately requested.

## 6. Acceptance summary

A release must satisfy the tests in `TESTING_AND_ACCEPTANCE.md`, and the severity endpoint must remain disabled or clearly research-only until its feature leakage and target mapping release gates pass.
