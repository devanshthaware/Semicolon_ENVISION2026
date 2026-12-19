from __future__ import annotations

from typing import Any, Optional
import numpy as np
import pandas as pd

from app.core.config import Settings, settings
from app.services.data_service import DataService


class ForecastService:
    """Serves actual Notebook 05 forecast and comparison outputs."""

    def __init__(self, cfg: Settings = settings) -> None:
        self.cfg = cfg

    def get_forecast(self, data_service: DataService, airport_id: Optional[str] = None) -> dict[str, Any]:
        if airport_id:
            raise ValueError(
                "Saved Notebook 05 forecast is system-wide only; airport-specific forecast is not available."
            )

        forecast_path = self.cfg.reports_dir / "monthly_strike_forecast.csv"
        comp_path = self.cfg.reports_dir / "forecast_model_comparison.csv"

        if not forecast_path.exists():
            return {
                "available": False,
                "scope": "system_wide",
                "airport_id": None,
                "selected_method": None,
                "horizon_months": 0,
                "historical_recent": [],
                "forecast": [],
                "comparison_metrics": [],
                "has_confidence_intervals": False,
                "limitations": ["Forecast report file monthly_strike_forecast.csv was not found."],
            }

        f_df = pd.read_csv(forecast_path)
        forecast_rows = []
        for r in f_df.replace({np.nan: None}).to_dict(orient="records"):
            m_str = str(r.get("month", ""))[:7]
            forecast_rows.append(
                {
                    "month": m_str,
                    "month_date": str(r.get("month", "")),
                    "forecast_mean": float(r["mean"]) if r.get("mean") is not None else None,
                }
            )

        comp_rows = []
        selected_method = "Seasonal naive"
        if comp_path.exists():
            c_df = pd.read_csv(comp_path)
            comp_rows = c_df.replace({np.nan: None}).to_dict(orient="records")
            if not c_df.empty and "MAE" in c_df.columns and "model" in c_df.columns:
                best_idx = c_df["MAE"].idxmin()
                selected_method = str(c_df.loc[best_idx, "model"])

        historical_recent = data_service.get_monthly_panel_totals(limit=36)

        return {
            "available": True,
            "scope": "system_wide",
            "airport_id": None,
            "selected_method": selected_method,
            "horizon_months": len(forecast_rows),
            "historical_recent": historical_recent,
            "forecast": forecast_rows,
            "comparison_metrics": comp_rows,
            "has_confidence_intervals": False,
            "limitations": [
                "Forecasts represent system-wide monthly reported strike counts, not calibrated collision probabilities.",
                "Seasonal-naive baseline was selected over SARIMA based on lower holdout MAE/RMSE; no confidence interval bands were saved.",
                "Zero-filled historical months represent no report in the collected FAA extract, not confirmed zero strikes.",
            ],
        }
