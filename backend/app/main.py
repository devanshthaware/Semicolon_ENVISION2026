from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1 import analytics, airports, dashboard, health, models, predictions
from app.core.config import settings
from app.core.state import app_state

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("aeroguard.main")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    logger.info("Starting AeroGuard AI API (project_root=%s)", settings.project_root)
    app_state.startup()
    yield
    logger.info("Shutting down AeroGuard AI API")


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Read-only wildlife-strike intelligence and controlled ML inference API for AeroGuard AI (PS08). "
        "Note: Damage-indication prediction (/api/v1/models/damage-indication/predict) is gated and disabled."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


@app.exception_handler(HTTPException)
async def http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
    if isinstance(exc.detail, dict) and "code" in exc.detail:
        payload = {"error": exc.detail}
    else:
        payload = {"error": {"code": "HTTP_ERROR", "message": str(exc.detail), "details": None}}
    return JSONResponse(status_code=exc.status_code, content=payload)


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled server error: %s", type(exc).__name__)
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "INTERNAL_SERVER_ERROR",
                "message": "An unexpected internal error occurred.",
                "details": None,
            }
        },
    )


app.include_router(health.router)
app.include_router(dashboard.router)
app.include_router(airports.router)
app.include_router(predictions.router)
app.include_router(analytics.router)
app.include_router(models.router)
