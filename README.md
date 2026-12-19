# AeroGuard AI — PS08 Airport Wildlife Intelligence Platform

AeroGuard AI is a data-driven airport wildlife-strike analytics and decision-support platform built on the executed research notebooks (`01`–`09`), processed FAA/OurAirports datasets, and trained scikit-learn pipelines in this repository.

> **Positioning:** AeroGuard AI is a historical-data-driven research and decision-support prototype. It is **not** a real-time bird detection system, live airport surveillance system, or calibrated collision-probability calculator.

---

## Architecture

- **Backend (`backend/`):** Python FastAPI + Pydantic + scikit-learn (`1.9.0`) + joblib (`1.5.3`) serving read-only processed datasets, report artifacts, and controlled ML inference on `http://127.0.0.1:8000` (OpenAPI docs at `/docs`).
- **Frontend (`frontend/`):** Next.js App Router + TypeScript + Tailwind CSS + Recharts + Leaflet (`http://127.0.0.1:3000`).
- **Research Notebooks (`notebooks/`):** Sequential notebooks `01` through `09` (preserved unchanged).

---

## Prerequisites

- **Python:** 3.10+ (tested on Python 3.14.6 with `scikit-learn==1.9.0`)
- **Node.js:** 20+ and npm (tested on Node `v26.1.0`, npm `11.13.0`)

---

## Backend Setup & Run

```powershell
# 1. Install backend dependencies
pip install -r backend/requirements.txt

# 2. Configure environment variables (optional; defaults work locally)
Copy-Item backend/.env.example backend/.env

# 3. Start FastAPI server (from repository root)
$env:PYTHONPATH="backend"
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

- Health check: `http://127.0.0.1:8000/health`
- Interactive OpenAPI docs: `http://127.0.0.1:8000/docs`

### Backend Tests (Pytest + ML Pipeline Parity)

```powershell
$env:PYTHONPATH="backend"
python -m pytest backend/app/tests/test_api.py -v
```

---

## Frontend Setup & Run

```powershell
cd frontend
npm install

# Configure backend URL
Copy-Item .env.example .env.local

# Development server
npm run dev

# Production build & start
npm run build
npm run start
```

Open `http://127.0.0.1:3000` in your browser.

---

## Environment Variables

### Backend (`backend/.env.example`)
- `AEROGUARD_ENV`: `development` | `production`
- `AEROGUARD_PROJECT_ROOT`: Path to repository root (`..` from `backend/`)
- `AEROGUARD_CORS_ORIGINS`: Comma-separated allowed origins (default: `http://localhost:3000,http://127.0.0.1:3000`)
- `AEROGUARD_LOAD_RISK_MODEL`: `true` | `false`
- `AEROGUARD_LOAD_SEVERITY_MODEL`: `true` | `false`
- `AEROGUARD_LOG_LEVEL`: `INFO`

### Frontend (`frontend/.env.example`)
- `NEXT_PUBLIC_API_BASE_URL`: Backend base URL (default: `http://127.0.0.1:8000`)

---

## Model & Data Artifacts

- `data/processed/cleaned_faa_strikes.csv` — `363,315` rows × `106` columns (`1990-01-02` to `2026-12-11`)
- `data/processed/cleaned_airports.csv` — `86,582` rows × `21` columns (OurAirports)
- `data/processed/airport_monthly_dataset.csv` — `1,250,748` rows × `26` columns (`2,817` airports × `444` months)
- `models/risk_classifier.joblib` — Random Forest next-month reported-strike category (`High`, `Low`; `12` exact features)
- `models/severity_classifier.joblib` — Binary `INDICATED_DAMAGE` model (**gated / research-only**; `POST /api/v1/models/damage-indication/predict` returns `403 SEVERITY_RELEASE_GATE_ACTIVE`)

---

## Known Limitations

1. **Voluntary & U.S.-focused reporting:** FAA wildlife-strike records are not a complete census and are not validated for Indian or global airport operations.
2. **Zero-report semantics:** Zeros in `airport_monthly_dataset.csv` mean no matching report in the collected FAA extract, not confirmed absence of strikes.
3. **No exposure denominator:** Counts are not normalized by aircraft movements.
4. **Severity model gate:** `severity_classifier.joblib` was trained with `LEAKAGE_COLS = []` and includes post-event outcome fields; operational prediction remains disabled.
5. **Uncollected optional sources:** NASA POWER weather (`COLLECT_NASA_WEATHER = False`) and eBird/GBIF are not present and are reported honestly as unavailable. Global SHAP importance (`reports/shap_global_feature_importance.csv`) is served from Notebook 08.
