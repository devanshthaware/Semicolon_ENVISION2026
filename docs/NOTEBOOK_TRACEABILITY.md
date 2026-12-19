# Notebook Traceability — AeroGuard AI

This supplemental index maps every notebook to its inputs, transformations, outputs and integration usage. The main methodological detail is in `DATA_AND_ML_SPECIFICATION.md`.

| Notebook | Input | Main processing | Output / consumer |
|---|---|---|---|
| 01 Data Collection and Cleaning | FAA ZIP/workbook; OurAirports CSV; optional NASA POWER API | Source download, checksum/provenance, schema inspection, cleaning, duplicate review, quality reports | Cleaned FAA/airport datasets; source manifest; optional NASA weather CSV |
| 02 EDA and Feature Engineering | Cleaned FAA, airport metadata, optional weather | EDA, airport-month aggregation, zero-report panel, airport lookup join, cyclic calendar features, lag and prior rolling means | `airport_monthly_dataset.csv`; EDA/quality outputs |
| 03 Data Visualization | Cleaned FAA, cleaned airports, airport-month panel | Plotly distributions, time trends, heatmap, airport summary and map | Interactive HTML charts, CSV summaries and map coverage JSON |
| 04 Risk Classification Models | Airport-month panel | Forward shift per airport, consecutive-month filter, training-only median labels, chronological split, Logistic Regression/Random Forest | Risk comparison CSV, metadata JSON and `risk_classifier.joblib` |
| 05 Seasonal Risk Forecasting | Cleaned FAA strike records | Monthly aggregation, seasonal-naive vs SARIMA, 12-month horizon | Forecast comparison CSV and monthly forecast CSV |
| 06 Wildlife Hotspot Clustering | Cleaned FAA strike records with valid coordinates | Haversine DBSCAN, 25 km epsilon and 8 minimum samples | Geographic hotspot summary CSV and optional Folium map |
| 07 Strike Severity Analysis | Cleaned FAA strike records | Target detection, target cleanup, leakage list, high-cardinality text exclusion, random stratified split, weighted Random Forest | Severity comparison CSV and `severity_classifier.joblib` |
| 08 Explainable AI SHAP | Risk model bundle; airport-month panel | Exact stored feature selection, sample up to 300 rows, transformed features, SHAP global importance | SHAP global feature importance CSV/plot |
| 09 Model Integration and Evaluation | Existing report CSVs, data paths and model paths | Artifact presence check, display summaries, run manifest creation | `model_run_manifest.json` |

## Expected key files

```text
models/
├── risk_classifier.joblib
└── severity_classifier.joblib

reports/
├── risk_model_comparison.csv
├── risk_model_metadata.json
├── forecast_model_comparison.csv
├── monthly_strike_forecast.csv
├── geographic_hotspot_summary.csv
├── severity_model_comparison.csv
├── shap_global_feature_importance.csv
└── model_run_manifest.json
```

Actual output sets may differ if optional sections were skipped or a notebook was changed. The runtime must inspect what exists rather than assume every output was generated.

## Known cross-notebook dependencies

- Notebook 02 requires outputs from Notebook 01.
- Notebook 03 requires the two cleaned datasets and airport-month panel.
- Notebook 04 requires `airport_monthly_dataset.csv`.
- Notebook 05 and 06 require `cleaned_faa_strikes.csv`.
- Notebook 07 requires `cleaned_faa_strikes.csv` with the target field.
- Notebook 08 requires the Notebook 04 risk bundle and the same feature schema.
- Notebook 09 inventories the comparison/summary CSVs from Notebooks 04–07.

## Integration cautions

- The Notebook 04 risk model and Notebook 07 damage-indication model have different feature lists, pipeline step names and target semantics.
- Notebook 05 saves forecast outputs but no joblib model.
- Notebook 06 exports clusters but no serialized sklearn estimator.
- Notebook 08 outputs global feature importance, not a complete local-explanation API.
- Notebook 09 is an artifact-presence and reporting notebook, not an inference ensemble.
