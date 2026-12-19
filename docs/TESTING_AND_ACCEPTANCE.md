# Testing and Acceptance — AeroGuard AI

## 1. Testing principles

- Test against the real processed datasets and saved model files.
- Use small synthetic objects only inside isolated unit tests when clearly marked as test fixtures; never mix them into project datasets, model training or dashboard demonstrations as if they were real wildlife incidents.
- Do not invent expected metrics. Compare actual API predictions against direct inference from the saved pipeline.
- Keep data, model, API, frontend and end-to-end tests separate.

## 2. Data validation tests

| ID | Test | Expected result |
|---|---|---|
| D-01 | Verify required processed input files exist | Missing files are reported clearly |
| D-02 | Validate column names and types | Schema matches the documented current dataset or a controlled compatibility error is returned |
| D-03 | Validate `AIRPORT_ID` + `MONTH_START` uniqueness in the panel | No silent duplicate aggregation |
| D-04 | Parse month keys and check valid date range | Invalid values are rejected or reported |
| D-05 | Validate reported strike counts are non-negative | Invalid negative values are flagged |
| D-06 | Verify airport-to-OurAirports join | Match and unmatched counts are reported |
| D-07 | Verify coordinates | Values fall within legal latitude/longitude ranges and field provenance is recorded |
| D-08 | Verify source manifest | URL, collection time, checksum and local file information exist where expected |
| D-09 | Verify zero semantics | Zero-report values retain the no-report caveat in API/UI |
| D-10 | Verify optional NASA state | Dashboard says unavailable/not collected unless raw NASA responses and manifest exist |

## 3. Model artifact tests

### Risk model

- File exists and loads from a trusted repository path.
- Bundle contains `pipeline`, `model_name`, `feature_columns`, `target_column`, `target_definition`, `risk_threshold_positive_median`, `risk_label_rules`, `train_end_exclusive`, `test_start` and `limitations`.
- Pipeline has `preprocessor` and `classifier` steps (or a separately documented compatibility adapter).
- Each required feature exists in the monthly dataset.
- Feature ordering matches the saved feature list exactly.
- One known row predicts successfully.
- API prediction matches direct `bundle["pipeline"].predict(row)` output.
- If `predict_proba` is exposed, output class order matches `classifier.classes_`.
- Unknown airports, duplicate airport-month rows and missing feature rows fail explicitly.

### Damage-indication model

- File exists and loads from a trusted repository path.
- Bundle has `pipeline`, `feature_columns`, `target`, `target_classes`, `balance_method` and `training_class_weights`.
- Pipeline has `prep` and `model` steps or a separately documented compatibility adapter.
- Target is confirmed as `INDICATED_DAMAGE` for the current training artifact.
- Class labels `0` and `1` are mapped only after the source coding has been checked.
- Feature leakage audit passes before an inference endpoint is enabled.
- Any endpoint input uses an approved feature allowlist, not arbitrary fields from an incident row.
- The model's retrospective vs pre-event prediction scenario is stated accurately.

## 4. ML evaluation tests

### Risk classifier

- Confirm chronological split boundaries are read from model metadata.
- Capture per-class precision, recall, F1 and support.
- Review macro-F1 and balanced accuracy alongside accuracy.
- Confirm thresholds were learned from training data only.
- Check whether the Medium class exists; do not force it if the threshold definition produces no Medium examples.
- Compare against a simple baseline using the same test period.
- Document that these are reported-count categories, not exposure-adjusted risk rates.

### Forecast

- Confirm forecast scope (system-wide or specific airport).
- Confirm at least 36 monthly observations were used for the 12-month horizon.
- Confirm holdout covers the final 12 months in the saved execution.
- Capture seasonal-naive and SARIMA MAE/RMSE.
- Confirm the selected method matches the notebook output.
- Display confidence intervals only when the saved output includes them.
- Preserve no-report zero caveat.

### Geographic clusters

- Check valid coordinate counts and rows excluded.
- Confirm coordinate column names and whether they represent airport or strike locations.
- Confirm DBSCAN settings (`EPS_KM=25`, `MIN_SAMPLES=8`) or record the actual run settings if changed.
- Preserve `-1` as noise/unassigned.
- Do not describe clusters as causal risk or wildlife population density.

### SHAP

- Confirm the risk model loaded from the intended bundle/version.
- Confirm the saved feature list matches the notebook's feature input.
- Confirm global importance output exists and contains finite values.
- Label the result as global model explanation, not causality or local airport-level attribution.

## 5. Backend/API tests

- `GET /health` returns expected service status.
- Metadata accurately reflects available data, reports and models.
- Missing model file returns a controlled degraded/unavailable state.
- Missing dataset returns a clear error without fallback fake data.
- Airport search, pagination and filters validate inputs.
- Unknown airport IDs return 404.
- Invalid month/date parameters return 400/422.
- Risk route selects one row and reproduces direct pipeline inference.
- Risk route refuses out-of-domain or missing-feature requests.
- Forecast route refuses an airport-specific request when only a system-wide forecast is available.
- Hotspot route preserves cluster `-1` semantics and coordinate metadata.
- Damage route remains disabled until its release gate is satisfied.
- Error responses do not expose stack traces or server paths.

## 6. Frontend tests

- Overview KPIs match API values.
- Airport list search, filters and pagination work.
- Airport detail page matches the selected airport ID.
- History charts label units and no-report semantics.
- Risk card shows prediction month and category definition.
- Forecast chart shows method, scope and actual uncertainty availability.
- Map shows legend, clustering settings and coordinate provenance.
- SHAP chart shows global feature contributions and non-causality note.
- Unknown/missing data states are visible and not replaced with fabricated points.
- Navigation works at desktop, tablet and mobile widths.
- Keyboard focus, labels, contrast and chart text alternatives are checked.

## 7. Security and deployment tests

- No secrets are committed.
- CORS permits only configured origins.
- Only trusted local model bundles are loaded.
- Public API does not expose raw reporter names, private details or unrestricted raw narratives.
- Model and data files survive deployment restarts (durable storage).
- Frontend production build and backend production start command succeed.
- Health checks pass against deployed services.

## 8. End-to-end demo scenarios

1. Open Overview and verify source scope, data dates and actual summary figures.
2. Search for an airport represented in the current FAA-derived panel.
3. Open its reported monthly history and inspect the next-month reported-strike category if a valid row exists.
4. Open Trends and confirm forecast scope/method and holdout metrics.
5. Open Hotspots and inspect cluster parameters and coordinate caveat.
6. Open Model Insights and verify risk metrics and SHAP global features.
7. Confirm the damage-indication model is shown only with the correct research/release status.
8. Open Methodology and find the official source links and limitations.
9. Trigger a missing or unknown airport state and verify the app explains why the prediction is unavailable.

## 9. Release acceptance checklist

- [ ] All source and processed data files are inventoried with current provenance.
- [ ] Both model bundles load and pass their schema/feature checks.
- [ ] Risk prediction matches direct saved-pipeline inference.
- [ ] Severity target coding and leakage review are documented; endpoint is gated until complete.
- [ ] Forecast scope and selected method match actual Notebook 05 outputs.
- [ ] Hotspot coordinate provenance is confirmed.
- [ ] Airport identifier join coverage is reported.
- [ ] No fabricated metrics or incident observations appear in the application.
- [ ] No collision-probability claim is made from the current model outputs.
- [ ] U.S.-focused source coverage is visible; no unsupported Indian airport claim is made.
- [ ] API and frontend tests pass.
- [ ] Production builds and health checks pass.
- [ ] README setup instructions reproduce the local demo.
- [ ] Known limitations are visible in the dashboard and handover materials.

## 10. Test report template

| Item | Result | Evidence / command | Notes |
|---|---|---|---|
| Data validation | Pending |  |  |
| Risk bundle loading | Pending |  |  |
| Severity bundle loading | Pending |  |  |
| Risk API parity | Pending |  |  |
| Airport API | Pending |  |  |
| Forecast API | Pending |  |  |
| Hotspot API | Pending |  |  |
| SHAP API | Pending |  |  |
| Frontend unit/build checks | Pending |  |  |
| End-to-end demo | Pending |  |  |
| Deployment health | Pending |  |  |
