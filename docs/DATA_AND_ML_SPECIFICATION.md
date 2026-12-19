# Data and ML Specification — AeroGuard AI

**Research baseline inspected:** notebooks 01–09 from the available project package; external source pages rechecked 20 December 2026.

## 1. Data-source inventory

### 1.1 FAA National Wildlife Strike Database — primary incident data

| Item | Specification |
|---|---|
| Publisher | Federal Aviation Administration (FAA), National Wildlife Strike Database |
| Direct archive used by Notebook 01 | <https://wildlife.faa.gov/assets/database_excel.zip> |
| Official wildlife hazard page | <https://www.faa.gov/airports/airport_safety/wildlife> |
| Field dictionary used by this project | <https://wildlife.faa.gov/assets/fieldlist.pdf> |
| Data role | Primary reported wildlife-strike incident records |
| Geography | U.S.-focused civil aviation records in the FAA dataset; do not describe it as an Indian or global incident source |
| Coverage note | FAA's current public page links to its 1990–2025 report, added 4 August 2026. The exact date range in the local downloaded workbook must be read from the source snapshot and manifest. |
| Collection method | Direct download of the official ZIP archive, extract workbook, inspect worksheets/header, load and clean conservatively |

The FAA states that its wildlife strike reporting environment is voluntary. Its 1990–2025 report also discusses the use of reported-strike rates per 100,000 aircraft movements for selected airport/aircraft groups. This reinforces two rules for AeroGuard: reported counts are not a complete census, and meaningful exposure-adjusted rates require a compatible movements denominator and population definition.

Relevant FAA field definitions:

- `AIRPORT_ID`: ICAO airport identifier for the location of the strike, whether on or off airport.
- `AIRPORT`: airport name.
- `AIRPORT_LATITUDE` / `AIRPORT_LONGITUDE`: airport latitude and longitude. Confirm whether the chosen coordinates represent the airport rather than an exact strike position.
- `INCIDENT_DATE`: date the strike occurred.
- `PHASE_OF_FLT`: phase of flight.
- `SPECIES_ID` / `SPECIES`: wildlife code and common name.
- `DAMAGE`: detailed reported damage category. The field list defines blank as unknown, `N` as none, `M` as minor, `M?` as undetermined, `S` as substantial and `D` as destroyed.
- `INDICATED_DAMAGE`: indicates whether or not the aircraft was damaged. The current Notebook 07 uses this binary field as its target. Verify the local `0`/`1` coding before assigning user-facing class labels.

### 1.2 OurAirports `airports.csv` — airport reference data

| Item | Specification |
|---|---|
| Publisher | OurAirports / `davidmegginson/ourairports-data` |
| Source CSV | <https://raw.githubusercontent.com/davidmegginson/ourairports-data/main/airports.csv> |
| Downloads and terms | <https://ourairports.com/data/> |
| Data dictionary | <https://ourairports.com/help/data-dictionary.html> |
| Data role | Airport names, identifiers, airport type, country and geographic coordinates |
| Update cadence | The publisher says its CSV dump is updated nightly |
| Terms | Public domain; publisher gives no guarantee of accuracy or fitness for use |

The OurAirports dictionary says `ident` is the primary interoperability key. It is generally the ICAO code when available, but may be a local code or an internally generated identifier. The FAA field dictionary describes `AIRPORT_ID` as an ICAO airport identifier. The notebook joins FAA `AIRPORT_ID` to OurAirports `ident`; retain a join-quality report and manually review unmatched or ambiguous values.

Core fields used by Notebook 02 include `ident`, `name`, `latitude_deg`, `longitude_deg`, `iso_country`, `type` and `iata_code`.

### 1.3 NASA POWER monthly point API — optional enrichment

| Item | Specification |
|---|---|
| Publisher | NASA POWER |
| Endpoint used by Notebook 01 | <https://power.larc.nasa.gov/api/temporal/monthly/point> |
| Documentation | <https://power.larc.nasa.gov/docs/services/api/temporal/monthly/> |
| Role | Monthly meteorological context at a requested latitude/longitude |
| Notebook configuration | `COLLECT_NASA_WEATHER = False` by default; `MAX_WEATHER_AIRPORTS = 10`; `community = AG` |
| Parameters configured | `T2M`, `PRECTOTCORR`, `WS10M` |
| Raw retention | JSON response per requested airport under `data/raw/nasa_power/` |
| Processed output | `data/processed/nasa_weather_monthly.csv`, only when enabled and requests succeed |

NASA documents monthly/annual time series as analysis-ready data. Meteorological variables are derived from the MERRA-2 assimilation model and NASA states a current meteorological grid resolution of 0.5° × 0.625°. This is not an airport runway weather-station reading. Do not claim that monthly gridded values describe the weather at the exact strike time. Use the NASA parameter dictionary to explain the units of each variable, and retain the request parameters and raw JSON.

### 1.4 Sources not currently integrated

The earlier data reference report lists GBIF wildlife occurrences and eBird observations as possible enrichment sources. They are not automatically collected by the current notebooks. Do not show them in the dashboard's “data used” list unless an actual dataset/query, licence/terms review, collection record and quality review are added.

## 2. Source provenance and dataset-size reporting

Do not copy stale file-size figures from a report or website. For each actual local source snapshot, record:

- Exact source URL and publisher.
- Collection timestamp in UTC.
- Local filename and byte size.
- SHA-256 checksum.
- Raw row/column count and, separately, processed row/column count.
- Date range and geographic coverage.
- Query/API parameters for any API-based source.
- Cleaning actions, excluded rows and duplicate-review outputs.
- Licence/terms and source limitations.

Notebook 01 writes `data/metadata/source_manifest.json` and a data-quality summary. The application documentation should read the actual current manifest rather than hard-code a date or source size.

## 3. Processed datasets and reported schema

### 3.1 `cleaned_faa_strikes.csv`

Produced by Notebook 01. It is the incident-level cleaned FAA table used by Notebooks 02, 03, 05, 06 and 07. The complete current local schema and exact row count must be read from the actual CSV and generated quality report; those files were not included in the documentation workspace.

The notebooks use or detect fields including `AIRPORT_ID`, `AIRPORT`, `INCIDENT_DATE_PARSED`, `SPECIES_CLEAN`, `DAMAGE`, `INDICATED_DAMAGE`, `PHASE_OF_FLT`, `AIRPORT_LATITUDE` and `AIRPORT_LONGITUDE` where present. Do not assume every source version contains every field.

### 3.2 `cleaned_airports.csv`

Produced by Notebook 01 from OurAirports. It contains normalized airport metadata, validated/flagged coordinates and review outputs for duplicate identifiers. Exact row/column counts must come from the local generated reports.

### 3.3 `airport_monthly_dataset.csv`

Produced by Notebook 02 by aggregating incident records to airport-month and joining airport metadata. The project owner previously reported this schema as **1,250,748 rows × 26 columns**. This count was not re-computed in this documentation workspace and must be refreshed after any dataset regeneration.

| Column | Reported type | Meaning / use |
|---|---|---|
| `AIRPORT_ID` | string | Airport identifier used to group the panel |
| `MONTH_START` | string | Month start date |
| `REPORTED_STRIKE_COUNT` | int64 | Count of FAA reported records for airport-month |
| `HAS_REPORTED_STRIKE` | int64 | 1 when count > 0, else 0 |
| `YEAR` | int64 | Calendar year |
| `MONTH` | int64 | Calendar month |
| `QUARTER` | int64 | Calendar quarter |
| `SEASON` | string | Calendar season label |
| `MONTH_SIN` | float64 | Cyclic month encoding, sine component |
| `MONTH_COS` | float64 | Cyclic month encoding, cosine component |
| `REPORTING_ZERO_NOTE` | string | Warning that zero means no report in the collected FAA dataset, not confirmed no strike |
| `FAA_AIRPORT_NAME` | string | FAA airport name, where available |
| `ident` | string | OurAirports interoperability identifier after attempted join |
| `name` | string | OurAirports airport name |
| `latitude_deg` | float64 | OurAirports latitude |
| `longitude_deg` | float64 | OurAirports longitude |
| `iso_country` | string | OurAirports country code |
| `type` | string | OurAirports airport type |
| `iata_code` | string | IATA code, where available |
| `AIRPORT_NAME` | string | Resolved display name used in the panel |
| `LATITUDE` | float64 | Resolved airport latitude |
| `LONGITUDE` | float64 | Resolved airport longitude |
| `LAG_1M_REPORTED_STRIKES` | float64 | Previous month's reported strike count |
| `LAG_3M_REPORTED_STRIKES` | float64 | Three-month lagged reported strike count |
| `ROLLING_3M_MEAN_PRIOR` | float64 | Mean of up to three prior months; current month excluded |
| `ROLLING_12M_MEAN_PRIOR` | float64 | Mean of up to twelve prior months; current month excluded |

### 3.4 Important interpretation of zero-filled months

Notebook 02 builds a full Cartesian product of the airport identifiers and all calendar months between the overall minimum and maximum observed incident months, then fills missing airport-month counts with zero. It adds `REPORTING_ZERO_NOTE` to state that zero means no report in the collected FAA dataset.

This is a useful panel-construction convention, but it does not prove that an airport had complete reporting coverage or that no strike occurred. The full cross-product may also create zero rows before an airport's first reported record or after its last reported record. Future improvements should add per-airport coverage/observation-window flags before interpreting these zeroes as model negatives.

## 4. Notebook-by-notebook method traceability

### Notebook 01 — Data Collection and Cleaning

- Downloads FAA archive and extracts the largest workbook found inside the ZIP.
- Inspects workbook sheets/header rows for incident-field patterns.
- Downloads OurAirports CSV directly from the publisher-linked GitHub source.
- Preserves raw files, normalizes field names/text, parses dates and known numeric fields.
- Exports exact duplicate rows for review and removes exact duplicates from the processed incident table; repeated incident identifiers are exported for review rather than automatically discarded.
- Cleans airport metadata and produces duplicate-ID review output.
- Writes source manifest, data-quality summary and cleaned tables.
- Optional NASA collection is disabled by default.

### Notebook 02 — EDA and Feature Engineering

- Profiles record counts, date range, unique airports/species and missingness.
- Analyzes airport, time, species, damage and flight-phase patterns.
- Aggregates actual incident rows by `AIRPORT_ID` and month.
- Creates a full airport × month panel for the observed global time span and fills missing counts with zero-report markers.
- Joins OurAirports using `AIRPORT_ID` → `ident`; emits a match-rate diagnostic.
- Optionally joins NASA monthly fields when the optional weather file exists.
- Creates strictly prior-period lags and shifted rolling means.

### Notebook 03 — Data Visualization

- Exports interactive HTML charts using Plotly.
- Shows overview metrics, top airports by reported counts, monthly and annual trends, year-month heatmap, species, damage and flight-phase distributions.
- Maps airport-level reported counts using coordinates from the airport-month panel.
- Exports a visualization index and map-coverage summary.

### Notebook 04 — Next-month reported-strike category classifier

**Task:** Given an airport's current historical/monthly features, predict the next consecutive calendar month's reported strike count category.

- Required input columns: `AIRPORT_ID`, `MONTH_START`, `REPORTED_STRIKE_COUNT`.
- Creates `NEXT_MONTH_STRIKES` by shifting the reported count forward within each airport.
- Keeps only consecutive airport-month pairs. Gaps are not treated as zero outcomes.
- Features, when present: `YEAR`, `MONTH`, `QUARTER`, `SEASON`, `MONTH_SIN`, `MONTH_COS`, `LATITUDE`, `LONGITUDE`, `LAG_1M_REPORTED_STRIKES`, `LAG_3M_REPORTED_STRIKES`, `ROLLING_3M_MEAN_PRIOR`, `ROLLING_12M_MEAN_PRIOR`.
- Explicitly excludes identifiers, month keys, current outcome count, future target and `HAS_REPORTED_STRIKE`.
- Uses a chronological split by unique `MONTH_START`: first 80% for training and final 20% for test.
- Calculates the median of positive `NEXT_MONTH_STRIKES` in the training set only.
- Labels: `Low` = zero; `Medium` = positive and below training positive median; `High` = at/above training positive median.
- Preprocessing: median imputation + scaling for numeric fields; most-frequent imputation + one-hot encoding for categorical fields.
- Models compared: Logistic Regression and Random Forest, both with `class_weight="balanced"`.
- Metrics: accuracy, balanced accuracy, macro-F1, classification report and confusion matrix.
- Saves `models/risk_classifier.joblib` and `reports/risk_model_metadata.json`; comparison to `reports/risk_model_comparison.csv`.

The label thresholds are relative to the training dataset, not an aviation standard. If the median is 1, the Medium class can be empty; do not manufacture a Medium class. Review class support and model performance by class.

### Notebook 05 — Seasonal reported-count forecasting

- Aggregates the cleaned incident table to a monthly system-wide series by default; an optional exact airport filter is supported in the notebook configuration.
- Missing months within the series' observed range are filled with zero reported rows, not confirmed no-strike events.
- Requires at least 36 monthly observations for a 12-month horizon.
- Uses the last 12 months as the holdout.
- Compares a seasonal-naive baseline against SARIMA `(1,1,1) × (1,1,1,12)` using MAE and RMSE.
- Selects the model with lower holdout MAE and writes `monthly_strike_forecast.csv` plus `forecast_model_comparison.csv`.
- Does not save a forecast `.joblib` model.

### Notebook 06 — Geographic clustering

- Detects latitude/longitude fields in the cleaned FAA table and removes invalid coordinate rows.
- Uses haversine DBSCAN with `EPS_KM=25`, `MIN_SAMPLES=8`, Earth radius 6371.0088 km.
- Exports cluster counts/centroids to `geographic_hotspot_summary.csv` and optionally a Folium map.
- DBSCAN `-1` is noise/unassigned, not a safe location.
- Coordinate provenance must be verified. FAA field definitions identify airport latitude/longitude; if these are the selected fields, the result groups records by airport locations, not precise impact points or wildlife populations.

### Notebook 07 — Binary damage-indication classifier

- Detects the target from fields containing `damage level`, `damage` or `aircraft damage`; the user's run identified `INDICATED_DAMAGE`.
- Keeps non-missing target labels and converts them to strings.
- Excludes the target and fields listed in `LEAKAGE_COLS`; the current notebook initializes `LEAKAGE_COLS = []`.
- Drops constant fields and high-cardinality object/string fields (over 100 unique values) as a free-text leakage guard.
- Uses remaining numeric/categorical columns with median/mode imputation, numeric scaling and one-hot encoding.
- Uses an 80/20 random stratified train/test split.
- Trains Random Forest with `class_weight=None` and explicit inverse-frequency `sample_weight` calculated only from the training labels. This avoids the previous scikit-learn class-weight key mismatch.
- Metrics: balanced accuracy, macro-F1 and classification report.
- Saves `models/severity_classifier.joblib` plus `reports/severity_model_comparison.csv`.

**Owner-reported target inspection:** `y_train` had 290,652 rows with string labels `0` (272,714 rows) and `1` (17,938 rows). This was the training split distribution shown in the inspection output, not a new independently computed dataset total. The FAA field dictionary says `INDICATED_DAMAGE` indicates whether the aircraft was damaged, but the friendly mapping of local values `0` and `1` must be verified from the actual source values before UI labelling.

**Critical release check:** Because `LEAKAGE_COLS` is currently empty, inspect the real feature list before using this model for any pre-event prediction. Strike narratives are dropped when high-cardinality, but that alone does not remove every post-event outcome field. The current stratified random split also does not establish temporal generalization.

### Notebook 08 — SHAP

- Loads the Notebook 04 risk bundle.
- Selects exactly the `feature_columns` saved in that bundle from the monthly panel.
- Samples up to 300 rows using a fixed random seed.
- Detects current or older pipeline step names (`preprocessor` / `classifier`, with fallback for `prep` / `model`).
- Calculates SHAP importance in transformed feature space and exports `shap_global_feature_importance.csv`.
- Produces global importance, not a validated per-airport causal explanation.

### Notebook 09 — Integration and evaluation inventory

- Checks presence of `risk_model_comparison.csv`, `forecast_model_comparison.csv`, `severity_model_comparison.csv` and `geographic_hotspot_summary.csv`.
- Displays available tables and writes `model_run_manifest.json` with input files, artifact availability and interpretation notes.
- Does not train a combined model, register a production ensemble or combine incompatible units.

## 5. Model bundle contracts

### Risk classifier

`risk_classifier.joblib` is a dictionary expected to contain:

| Key | Meaning |
|---|---|
| `pipeline` | Fitted scikit-learn pipeline |
| `model_name` | Selected estimator name |
| `feature_columns` | Exact prediction-time feature list and order |
| `target_column` | `NEXT_MONTH_STRIKES` |
| `target_definition` | Next consecutive calendar month's reported count per airport |
| `risk_threshold_positive_median` | Training-period positive-count median used to derive labels |
| `risk_label_rules` | Text definitions of Low/Medium/High |
| `train_end_exclusive`, `test_start` | Chronological split metadata |
| `limitations` | Known interpretation constraints |

Current pipeline steps are `preprocessor` and `classifier`.

### Severity classifier

`severity_classifier.joblib` is a dictionary expected to contain:

| Key | Meaning |
|---|---|
| `pipeline` | Fitted scikit-learn pipeline |
| `feature_columns` | Exact input feature columns |
| `target` | `INDICATED_DAMAGE` in the owner-reported run |
| `target_classes` | Model class labels |
| `balance_method` | `inverse-frequency sample weights` |
| `training_class_weights` | Per-class training weights |

Current pipeline steps are `prep` and `model`.

## 6. Model interpretation and limitations

1. **Voluntary reporting:** report counts are affected by whether an event was reported and how completely it was recorded.
2. **Exposure:** current modelling does not join an aligned aircraft-movement denominator. Count categories and forecasts are not rates per flight or calibrated collision probabilities.
3. **Geography:** FAA strike records are U.S.-focused. Global airport metadata does not provide global strike outcomes. Do not claim India-wide model validation.
4. **Zero-filled panel:** a zero represents no row in this collected FAA extract, not verified absence of a strike or equal reporting effort.
5. **Airport joins:** validate identifier formats and match rates. Never silently map unmatched airports.
6. **Coordinates:** verify whether coordinates denote airport location or exact strike location before calling clusters strike hotspots.
7. **Severity leakage:** pre-event feature availability must be audited; the current empty leakage list is a warning requiring review.
8. **Class imbalance:** assess per-class recall, precision, F1 and support, not accuracy alone.
9. **Temporal generalization:** risk uses chronological holdout; severity currently uses random stratification. The tasks have different validation designs.
10. **SHAP:** high feature importance is not evidence of causation.
11. **Weather:** NASA POWER is optional monthly grid/model data, not runway weather station observations or event-time weather.

## 7. Required evidence before public demo

Read the actual generated local files and populate:

| Evidence | Expected source |
|---|---|
| FAA raw archive size and checksum | `source_manifest.json` / filesystem |
| FAA cleaned row count, date range and missingness | `data_quality_summary.json` |
| Airport metadata row count and valid-coordinate count | `data_quality_summary.json` |
| Airport-month panel shape/date/airport counts | `airport_month_panel_validation.json` |
| FAA ↔ OurAirports match rate | Notebook 02 output or saved join QA report |
| Risk model metrics and class support | `risk_model_comparison.csv` plus classification report |
| Risk label threshold | `risk_model_metadata.json` |
| Forecast metrics and selected method | `forecast_model_comparison.csv` |
| Hotspot counts and parameters | `geographic_hotspot_summary.csv` and Notebook 06 settings |
| Damage-indication metrics and target mapping | `severity_model_comparison.csv` and raw target-value audit |
| SHAP top features | `shap_global_feature_importance.csv` |

Do not fill missing cells with assumed numbers. The documentation pack intentionally contains no fabricated performance statistics.

## 8. Research references

- FAA wildlife hazard mitigation and current 1990–2025 report listing: <https://www.faa.gov/airports/airport_safety/wildlife>
- FAA wildlife strike archive: <https://wildlife.faa.gov/assets/database_excel.zip>
- FAA field dictionary: <https://wildlife.faa.gov/assets/fieldlist.pdf>
- FAA report on wildlife strikes, 1990–2025 (August 2026): <https://www.faa.gov/airports/airport_safety/wildlife/arp-Wildlife-Strike-Report-1990-2025.pdf>
- FAA statement on voluntary reporting: <https://www.faa.gov/newsroom/statements/general-statements>
- OurAirports downloads and terms: <https://ourairports.com/data/>
- OurAirports data dictionary: <https://ourairports.com/help/data-dictionary.html>
- NASA POWER monthly API: <https://power.larc.nasa.gov/docs/services/api/temporal/monthly/>
- NASA POWER data services and spatial-resolution guidance: <https://power.larc.nasa.gov/docs/services/>
