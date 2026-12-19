# Project Overview — AeroGuard AI

## 1. Project identity

- **Project:** AeroGuard AI
- **Problem statement:** PS08 — Airport Wildlife Intelligence: Predicting Aircraft–Wildlife Collision Risks
- **Project type:** Data-driven airport wildlife-strike analytics and decision-support prototype
- **Current evidence base:** FAA reported wildlife-strike records, OurAirports airport metadata, and optional NASA POWER monthly environmental data

## 2. Problem

Wildlife strikes are an aviation-safety concern. Airport safety teams need useful ways to inspect historical incident patterns, understand when and where reports are concentrated, monitor damage-related records and plan wildlife-hazard reviews.

The available FAA dataset is a collection of reported incidents, not a complete census of every strike. The FAA describes the reporting environment as voluntary. Therefore observed report counts combine underlying incident activity with reporting coverage and behaviour. The prototype must communicate this distinction whenever it displays counts, trends or predictions.

## 3. Proposed solution

AeroGuard AI brings the existing research workflow into one dashboard. It combines:

1. Historical incident exploration by airport, month, species, phase of flight and damage-related fields.
2. An airport-level classifier for the next consecutive month's reported-strike activity category.
3. A monthly forecast of reported strike counts.
4. Exploratory geographic clustering of reported records.
5. A binary model for the FAA `INDICATED_DAMAGE` target, subject to prediction-time feature review.
6. Global feature-importance explanations for the risk classifier.
7. Clear data-coverage, provenance and model-limitation disclosures.

## 4. Goals

- Make the outputs of nine executed research notebooks usable from a single application.
- Preserve data and model provenance.
- Allow users to inspect airport-level historical reports and trends.
- Show the model's task, date horizon, class definition and evidence beside each prediction.
- Make the dashboard reproducible from the existing processed datasets and saved model bundles.
- Avoid overstating what a voluntary historical reporting dataset can establish.

## 5. Intended users

| User | Primary need | Relevant application areas |
|---|---|---|
| Airport wildlife / safety analyst | Inspect reports, species, phases, damage and temporal patterns | Overview, airport details, trends |
| Airport operations stakeholder | See where reports have clustered and which airports have notable historical activity | Airport explorer, map, hotspot analysis |
| Safety manager / researcher | Understand model outputs, limitations and performance | Risk analysis, model evaluation, methodology |
| Project evaluator | Verify data sources, workflow, model tasks and reproducibility | About, data methodology, model details |

The dashboard is an analytical aid. It does not replace airport wildlife hazard assessment, professional judgement, operational procedures or regulatory requirements.

## 6. Current implemented research capabilities

| Capability | Notebook | Current method / output | Interpretation |
|---|---|---|---|
| Source collection and cleaning | 01 | FAA ZIP/workbook and OurAirports CSV; conservative cleaning, duplicate review, source manifest | Data preparation, not model prediction |
| EDA and feature engineering | 02 | Report profiling, airport-month panel, cyclic calendar fields, lag and prior rolling means | Historical reported activity |
| Visualization | 03 | Plotly charts and geographic airport map | Counts and distributions of reported records |
| Next-month risk category | 04 | Logistic Regression and Random Forest; chronological holdout; Low/Medium/High labels from training-period positive-count median | Relative next-month reported strike count category |
| Seasonal forecast | 05 | Seasonal-naive baseline vs SARIMA; 12-month horizon; MAE/RMSE | Forecast of reported monthly counts |
| Geographic clustering | 06 | DBSCAN with a 25 km starting radius and `min_samples=8` | Exploratory spatial grouping of reported coordinates |
| Damage indication | 07 | Random Forest binary classification of `INDICATED_DAMAGE`; inverse-frequency sample weights | Damage-indication label among records with known target |
| Explainability | 08 | SHAP global feature importance on a sample of up to 300 rows | Model-behaviour explanation, not causality |
| Evaluation inventory | 09 | Presence check and summary of selected CSV outputs; run manifest | Artifact consolidation, not a new ensemble model |

## 7. Current boundaries and non-goals

The current notebooks do **not** implement or establish:

- Real-time bird detection, avian radar, computer vision, acoustic monitoring or IoT sensors.
- Live flight tracking, aircraft movement feeds or real-time airport operations integration.
- A calibrated probability that a future aircraft will collide with wildlife.
- A global wildlife-strike training dataset. The primary incident source is U.S.-focused.
- Validated prediction performance for Indian airports. OurAirports being global does not make the FAA incident target global.
- An automated recommendation to close a runway, delay a flight or alter air-traffic operations.
- A combined score created by averaging class scores, forecast counts and DBSCAN cluster labels.

## 8. Intended project outcome

A usable prototype that:

- Loads the already-trained pipelines without retraining.
- Displays authentic processed data and actual evaluation outputs.
- Presents next-month reported-strike categories, historical reported counts, forecast trends, geographic clusters and explainability in separate, well-labelled views.
- Shows the dataset's geography and time coverage and limitations close to the relevant visualization.
- Can be installed and run by another developer using the repository documentation.

## 9. Success criteria

The project is successful when the application is reproducible, its API and UI use the exact feature contracts saved with the models, all charts are backed by real notebook outputs, data gaps are visible, the model tasks are not conflated, and a reviewer can trace displayed information to an input dataset or generated report.
