# AGENTS.md — AeroGuard AI Engineering Instructions

This file is the primary instruction set for Antigravity and any coding agent working in this repository.

## 1. Read the project documentation first

Before editing or generating code, read these files in order:

1. `README.md`
2. `docs/PROJECT_OVERVIEW.md`
3. `docs/REQUIREMENTS.md`
4. `docs/DATA_AND_ML_SPECIFICATION.md`
5. `docs/SYSTEM_ARCHITECTURE.md`
6. `docs/API_CONTRACT.md`
7. `docs/UI_UX_SPECIFICATION.md`
8. `docs/IMPLEMENTATION_PLAN.md`
9. `docs/TESTING_AND_ACCEPTANCE.md`

Then inspect the actual repository. Documentation is the intended contract; the repository, notebooks, model bundles and source manifest are the evidence of what currently exists. When they disagree, do not silently assume. Report the mismatch and preserve the working artifacts until the discrepancy is resolved.

## 2. Project truths that must not be changed

- The project is **AeroGuard AI**, a PS08 airport wildlife-intelligence prototype.
- The current incident modelling source is the FAA National Wildlife Strike Database. It is U.S.-focused and based on reported events. Do not describe the current models as validated for Indian or worldwide airport operations.
- OurAirports is airport reference/metadata, not an incident dataset.
- NASA POWER is optional enrichment. In Notebook 01 it is disabled by default (`COLLECT_NASA_WEATHER = False`); do not claim it was collected unless the raw responses and manifest prove it.
- Do not use Kaggle datasets, fabricate records, generate synthetic wildlife incidents, invent performance metrics, or create placeholder observations that look real.
- Do not call the output a calibrated collision probability. Current risk labels represent relative next-month **reported strike-count** categories.
- A zero in the airport-month panel means no matching report was present in the collected extract. It is not confirmation that no strike occurred.
- The severity notebook predicts the source field `INDICATED_DAMAGE`, a binary damage-indication field. It is not a multi-class ICAO damage-severity classifier.
- The two current serialized models are separate tasks: `risk_classifier.joblib` and `severity_classifier.joblib`. Never combine their outputs into one arbitrary score.

## 3. Protect existing research artifacts

- Treat `notebooks/`, `data/raw/`, `data/processed/`, `data/metadata/`, `models/` and `reports/` as research assets.
- Do not overwrite raw data, source manifests, cleaned datasets, executed notebooks, model bundles or evaluation outputs unless the user explicitly requests it.
- Do not regenerate the models as a side effect of starting the web application.
- Keep model inference separate from notebook training. The backend loads trained pipelines; it does not retrain models during an API request.
- Before moving or renaming any artifact, search every notebook and script for references and update all affected paths consistently.
- The documentation ZIP does not contain the datasets, notebooks or `.joblib` files. Verify that the user's actual repository contains them before coding against those paths.

## 4. Model-loading contract

Inspect the real `.joblib` bundles before implementing endpoints. Current notebook code indicates these expected structures:

### Risk bundle — `models/risk_classifier.joblib`

Expected keys:

- `pipeline`
- `model_name`
- `feature_columns`
- `target_column`
- `target_definition`
- `risk_threshold_positive_median`
- `risk_label_rules`
- `train_end_exclusive`
- `test_start`
- `limitations`

The pipeline steps are named `preprocessor` and `classifier` in the current Notebook 04. Preserve the full pipeline and pass raw feature columns in the exact saved order. Do not rebuild preprocessing in the API.

### Damage-indication bundle — `models/severity_classifier.joblib`

Expected keys:

- `pipeline`
- `feature_columns`
- `target`
- `target_classes`
- `balance_method`
- `training_class_weights`

The current Notebook 07 pipeline steps are `prep` and `model`. The model is trained with inverse-frequency `sample_weight` and `class_weight=None`.

Treat these as expected schemas, not a substitute for checking the actual bundle. Fail clearly if keys, pipeline steps, feature columns or dependency versions do not match. Load only trusted model artifacts from the repository; never accept arbitrary user-uploaded joblib/pickle files.

## 5. Severity-model release gate

Notebook 07 currently initializes `LEAKAGE_COLS = []`, removes the target and high-cardinality free-text columns, then uses the remaining fields. This is not proof that all remaining fields are available at prediction time.

Before exposing a damage prediction endpoint:

1. Inspect every candidate feature against the FAA field dictionary and the real cleaned schema.
2. Exclude fields only known after a wildlife strike or during post-event reporting/investigation.
3. Confirm the raw `INDICATED_DAMAGE` value mapping for classes `0` and `1` from the source data and model outputs. Do not invent friendly labels.
4. Record the approved feature allowlist and the prediction-time scenario in `docs/DATA_AND_ML_SPECIFICATION.md`.
5. Add temporal validation or an explicit validation rationale before describing the model as suitable for future-event prediction.

Until these checks pass, the frontend may show the trained model as a research result, but must not present it as a reliable pre-event operational warning.

## 6. Geographic and reporting safeguards

- Notebook 06 detects latitude/longitude columns from the strike table. The FAA field dictionary describes `AIRPORT_LATITUDE` and `AIRPORT_LONGITUDE` as airport coordinates. Confirm the selected coordinate columns before calling DBSCAN output a strike-location hotspot. If they are airport-centroid coordinates, label the map as airport-level/report concentration, not precise wildlife encounter coordinates.
- Validate the FAA `AIRPORT_ID` to OurAirports `ident` join. Do not silently assume every row matches or force unmatched identifiers to a nearest airport.
- Show coverage, source geography, data dates and coordinate provenance on maps and airport detail pages.
- Never infer an absence of risk from missing reporting or missing rows.

## 7. Preferred implementation approach

The proposed application stack is:

- Frontend: Next.js App Router, TypeScript, Tailwind CSS and shadcn/ui.
- Backend: Python FastAPI.
- ML runtime: the existing scikit-learn pipelines loaded with joblib.
- Initial data serving: read-only processed CSV/JSON artifacts and notebook-generated reports.
- Database: do not add one unless a concrete feature requires persistence, user accounts or mutable operational records. If needed, propose a database and migration plan before adding it.

These are implementation recommendations, not claims that a frontend, backend or database already exists. Follow a different stack only if the repository or user explicitly establishes one.

## 8. Coding standards

- Prefer small, typed, testable modules over monolithic route files or giant components.
- Keep API schemas explicit with Pydantic models and validate all query/body values.
- Use configuration through environment variables; never hardcode secrets.
- Restrict CORS to configured origins. Do not use wildcard CORS in production.
- Keep paths project-relative and robust to different working directories.
- Add structured logging without exposing personal or sensitive information.
- Handle missing files, model incompatibility, unknown airports and incomplete features with clear errors.
- Do not silently impute unavailable prediction-time features differently from the trained pipeline.
- Do not expose raw incident narratives, names or personal reporting fields in the public dashboard.
- Keep dependencies minimal and document exact install/run commands.

## 9. Required workflow for the coding agent

1. Inspect the repository and produce a short inventory of existing folders, notebooks, data files, reports, models and frontend/backend code.
2. Validate both model bundles and the expected CSV/report inputs without changing them.
3. Identify any mismatch between actual files and this documentation.
4. Implement one phase at a time according to `docs/IMPLEMENTATION_PLAN.md`.
5. Add tests before or alongside each feature.
6. Run backend tests, frontend checks and end-to-end smoke tests.
7. Update documentation when API fields, routes, environment variables or artifact paths change.
8. Report what was implemented, what was tested, exact commands run, and unresolved limitations. Never claim a test passed unless it was actually executed.

## 10. Definition of done

A feature is not complete merely because its page renders. It is complete only when it uses the real project artifacts, handles absent/invalid data, labels uncertainty and limitations correctly, has tests, and is documented. The full project is accepted only against `docs/TESTING_AND_ACCEPTANCE.md`.
