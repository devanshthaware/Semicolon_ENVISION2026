# Implementation Plan — AeroGuard AI

## 1. Objective

Turn the executed notebook workflow and its two trained model artifacts into a reproducible, testable web application without disrupting existing research files.

## 2. Before implementation: repository inspection gate

Antigravity must first:

1. List the actual repository folders and files.
2. Locate all nine notebooks and compare them with the documented versions.
3. Locate raw/processed data, source manifest, quality reports and visualization outputs.
4. Locate both `.joblib` bundles and inspect their top-level keys, pipeline step names, feature lists, class labels and metadata without modifying them.
5. Locate model comparison/forecast/hotspot/SHAP outputs and capture actual metrics.
6. Confirm the current Python, scikit-learn and dependency versions used for training and serving.
7. Report mismatches with this document before moving files or generating a new pipeline.

**Gate 0 deliverable:** a concise repository inventory and artifact compatibility report. No frontend/backend implementation yet.

## 3. Phase 1 — Backend foundation

Tasks:

- Create FastAPI app and versioned router structure.
- Add Pydantic configuration and environment-variable support.
- Add health and metadata endpoints.
- Implement data-path resolution and startup diagnostics.
- Load `risk_classifier.joblib` and `severity_classifier.joblib` only if present and compatible.
- Validate bundle keys, pipeline steps and feature columns.
- Keep model loading and data reading out of route handlers.
- Add unit tests for successful load, missing file, malformed bundle, feature mismatch and dependency mismatch.

**Exit criteria:** backend starts reliably; `/health` works; diagnostics report actual data/model availability; missing files do not trigger synthetic fallback data.

## 4. Phase 2 — Read-only data services

Tasks:

- Load airport metadata and precompute compact summary structures at startup.
- Provide paginated airport directory and airport detail endpoints.
- Provide monthly history endpoints.
- Serve Notebook 05 forecast output when its scope is known.
- Serve Notebook 06 hotspot summaries and point outputs when present.
- Serve Notebook 08 global SHAP output when present.
- Surface source coverage, identifier matching and coordinate provenance.

Performance rule: do not read and scan the 1.25-million-row panel for every single API request. Measure file-backed performance and precompute summary files or use an appropriate store only if needed.

**Exit criteria:** every read endpoint is backed by actual generated files and has tests for empty, missing and filtered results.

## 5. Phase 3 — Risk inference service

Tasks:

- Inspect the actual risk bundle and its saved feature contract.
- Select a single airport-month input row from `airport_monthly_dataset.csv`.
- Order columns using the saved `feature_columns` field.
- Invoke the complete saved pipeline.
- Return target month, class label, optional model class scores, selected model name, threshold and limitations.
- Validate airport domain, consecutive month and missing input behaviour.
- Add regression tests comparing API predictions with direct calls to the same saved pipeline.

**Exit criteria:** prediction is reproducible for known test rows; no preprocessing is reimplemented; output is clearly described as reported-strike activity category.

## 6. Phase 4 — Severity model review (do not skip)

Tasks:

- Inspect actual target values and confirm mapping for `INDICATED_DAMAGE` labels.
- Inspect all feature columns in the saved bundle.
- Identify fields that are only available after a strike, including damage details, repair costs, out-of-service time, effects on flight, investigation/reporting fields or narrative fields.
- Confirm the use case: retrospective classification of a reported incident, or pre-event severity estimation. These are different tasks.
- Create an approved feature allowlist and update `LEAKAGE_COLS`/training evaluation only with a documented decision.
- Consider a temporal split if the product claim is future-event generalization.
- Only then define and enable a damage model API route.

**Exit criteria:** target mapping, prediction scenario, allowed features and validation caveats are reviewed and documented. Until then, display this model as research-only or keep inference disabled.

## 7. Phase 5 — Frontend application

Tasks:

- Build app shell, navigation and design tokens.
- Create Overview page from real summary API.
- Create Airports directory and detail page.
- Create Trends & Forecast page.
- Create Hotspots Map with coordinate and clustering caveats.
- Create Model Insights page for risk metrics and global SHAP.
- Add damage-indication section only with the status defined by Phase 4.
- Create Methodology page using actual provenance/quality metadata.
- Implement responsive, accessible loading/error/empty states.

**Exit criteria:** all visible numbers/charts come from API responses or saved artifacts; no invented demo rows or hard-coded evaluation metrics.

## 8. Phase 6 — Integration and end-to-end verification

Tasks:

- Configure API base URL, CORS allowlist and environment variables.
- Test frontend-to-backend calls in local development.
- Test all filters, pagination, airport details and chart/map data.
- Test missing artifact and backend-unavailable states.
- Verify risk predictions against direct notebook pipeline predictions.
- Check mobile layouts and accessibility basics.
- Check console/network errors and production build.

**Exit criteria:** full local demo runs from documented commands and passes the acceptance checklist.

## 9. Phase 7 — Deployment and handover

Tasks:

- Build production frontend and backend deployment configuration.
- Place model/data artifacts in durable storage accessible to the backend.
- Set environment variables and CORS origins securely.
- Add health checks and startup validation.
- Record exact model/data versions deployed.
- Update README with deployment URLs only after the deployment actually exists.
- Prepare demo script, screenshots and a short explanation of dataset limitations.

**Exit criteria:** deployed service loads the verified artifact versions, deployment health checks pass and handover documentation is accurate.

## 10. Suggested task order

| Priority | Task | Dependency |
|---|---|---|
| P0 | Repository/model/data audit | None |
| P0 | Verify model bundle compatibility and local feature contracts | P0 audit |
| P1 | FastAPI health, metadata and artifact loaders | P0 |
| P1 | Airport/history/summary data services | P0 |
| P1 | Risk inference endpoint and regression test | Model audit |
| P1 | Severity feature leakage/label review | P0 |
| P2 | Forecast, hotspot and SHAP endpoints | Existing report files |
| P2 | Next.js dashboard shell and overview | Backend contracts |
| P2 | Airports, trends, maps and insights pages | Data APIs |
| P3 | Integration, performance and responsive QA | Frontend/backend complete |
| P3 | Deployment and demo handover | QA passed |

## 11. Change-control rules

- Do not edit notebooks just to make application integration easier. Prefer a documented adapter first.
- If a notebook must change, preserve the prior version and explain why.
- Never retrain or replace the two saved model bundles as part of ordinary app development.
- If a saved model is retrained, version it, preserve its evaluation report and update the schema/metadata contract.
- Update the relevant MD file whenever an endpoint, model feature contract, source, environment variable or output artifact changes.
