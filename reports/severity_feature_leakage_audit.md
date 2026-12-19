# Severity Model Feature Leakage Audit (`models/severity_classifier.joblib`)

**Audit Date:** 2026-12-20  
**Target:** `INDICATED_DAMAGE` (`0` = No indicated damage [340,893 rows], `1` = Indicated damage [22,422 rows])  
**Current Release Status:** **GATED — Research Only (`POST /api/v1/models/damage-indication/predict` disabled with HTTP 403)**

---

## 1. Audit Findings

`notebooks/07_Strike_Severity_Analysis.ipynb` initialized `LEAKAGE_COLS = []` and retained **100 predictor columns**. Inspecting `severity_classifier.joblib["feature_columns"]` confirms that **57+ columns** are post-event outcome, component-damage, repair-cost, or post-report investigation fields that are **not available before a wildlife strike occurs**.

---

## 2. Feature Classification

### A. Post-Event Leakage Columns (Must Be Added to `LEAKAGE_COLS` for Pre-Event Modeling)
- **Damage & Component Strike/Ingestion Flags (35 columns):** `DAMAGE_LEVEL`, `INGESTED_OTHER`, `STR_RAD`, `DAM_RAD`, `STR_WINDSHLD`, `DAM_WINDSHLD`, `STR_NOSE`, `DAM_NOSE`, `STR_ENG1`, `DAM_ENG1`, `ING_ENG1`, `STR_ENG2`, `DAM_ENG2`, `ING_ENG2`, `STR_ENG3`, `DAM_ENG3`, `ING_ENG3`, `STR_ENG4`, `DAM_ENG4`, `ING_ENG4`, `STR_PROP`, `DAM_PROP`, `STR_WING_ROT`, `DAM_WING_ROT`, `STR_FUSE`, `DAM_FUSE`, `STR_LG`, `DAM_LG`, `STR_TAIL`, `DAM_TAIL`, `STR_LGHTS`, `DAM_LGHTS`, `STR_OTHER`, `DAM_OTHER`, `OTHER_SPECIFY`.
- **Financial, Operational Impact & Casualty Outcomes (8 columns):** `AOS` (aircraft time out of service), `COST_REPAIRS`, `COST_OTHER`, `COST_REPAIRS_INFL_ADJ`, `COST_OTHER_INFL_ADJ`, `EFFECT`, `EFFECT_OTHER`, `NR_INJURIES`, `NR_FATALITIES`.
- **Post-Strike Investigation & Reporting Metadata (14 columns):** `INDEX_NR`, `REMAINS_COLLECTED`, `REMAINS_SENT`, `BIRD_BAND_NUMBER`, `REMARKS`, `COMMENTS`, `IMAGE`, `SOURCE`, `PERSON`, `LUPDATE`, `NUM_STRUCK`, `OUT_OF_RANGE_SPECIES`, `LOCATION`, `ENROUTE_STATE`.

### B. Candidate Pre-Event / Flight-Context Allowlist (Available Prior to or During Flight Operations)
- **Temporal & Airport Context:** `INCIDENT_MONTH`, `INCIDENT_YEAR`, `TIME_OF_DAY`, `AIRPORT_ID`, `LATITUDE`, `LONGITUDE`, `RUNWAY`, `STATE`, `FAAREGION`.
- **Aircraft & Operator Profile:** `OPID`, `OPERATOR`, `AIRCRAFT`, `AMA`, `AMO`, `EMA`, `EMO`, `AC_CLASS`, `AC_MASS`, `TYPE_ENG`, `NUM_ENGS`, `ENG_1_POS`, `ENG_2_POS`, `ENG_3_POS`, `ENG_4_POS`.
- **Flight Regime & Conditions:** `PHASE_OF_FLIGHT`, `HEIGHT`, `SPEED`, `DISTANCE`, `SKY`, `PRECIPITATION`, `WARNED`.
- **Wildlife Hazard Context (if species/size is known/observed prior to strike):** `SPECIES_ID`, `SPECIES_CLEAN`, `SIZE`, `NUM_SEEN`.

---

## 3. Required Steps Before Enabling Operational Endpoint
1. Update `LEAKAGE_COLS` in Notebook 07 to exclude all Category A columns.
2. Replace random stratified split with a **chronological holdout split** (matching Notebook 04).
3. Retrain and version `severity_classifier_v2.joblib`, then update `backend/app/api/v1/models.py` with an explicit Pydantic allowlist schema.
