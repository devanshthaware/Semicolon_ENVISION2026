from __future__ import annotations

import json
import logging
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import numpy as np
import pandas as pd

from app.core.config import Settings, settings

logger = logging.getLogger("aeroguard.data")


class DataService:
    """Read-only data loader and in-memory index for AeroGuard AI."""

    def __init__(self, cfg: Settings = settings) -> None:
        self.cfg = cfg
        self._lock = threading.RLock()
        self.panel_df: Optional[pd.DataFrame] = None
        self.airports_summary_df: Optional[pd.DataFrame] = None
        self.source_manifest: dict[str, Any] = {}
        self.data_quality_summary: dict[str, Any] = {}
        self.panel_validation: dict[str, Any] = {}
        self.map_coverage: dict[str, Any] = {}
        self.model_run_manifest: dict[str, Any] = {}
        self.annual_counts: list[dict[str, Any]] = []
        self.monthly_counts: list[dict[str, Any]] = []
        self.seasonal_counts: list[dict[str, Any]] = []
        self.top_species: list[dict[str, Any]] = []
        self.overview_metrics: dict[str, Any] = {}
        self.monthly_panel_totals: list[dict[str, Any]] = []
        self.available_reports: list[str] = []
        self.last_loaded_utc: Optional[str] = None
        self.data_version: int = 0
        self.ready: bool = False
        self.errors: list[str] = []

    def _read_json(self, path: Path) -> dict[str, Any]:
        if not path.exists():
            return {}
        return json.loads(path.read_text(encoding="utf-8"))

    def load(self) -> None:
        self.errors = []
        self.ready = False

        self.source_manifest = self._read_json(self.cfg.manifest_path)
        self.data_quality_summary = self._read_json(self.cfg.reports_dir / "data_quality_summary.json")
        self.panel_validation = self._read_json(self.cfg.reports_dir / "airport_month_panel_validation.json")
        self.map_coverage = self._read_json(self.cfg.reports_dir / "visualizations" / "airport_map_coverage.json")
        self.model_run_manifest = self._read_json(self.cfg.reports_dir / "model_run_manifest.json")

        if self.cfg.reports_dir.exists():
            self.available_reports = sorted(
                [p.name for p in self.cfg.reports_dir.iterdir() if p.is_file()]
            )

        # Load compact EDA CSVs if present
        self.annual_counts = self._load_csv_records(self.cfg.reports_dir / "eda_annual_counts.csv")
        self.monthly_counts = self._load_csv_records(self.cfg.reports_dir / "eda_monthly_counts.csv")
        self.seasonal_counts = self._load_csv_records(self.cfg.reports_dir / "eda_seasonal_counts.csv")
        self.top_species = self._load_csv_records(self.cfg.reports_dir / "eda_species_top50.csv", limit=15)

        ov_path = self.cfg.reports_dir / "visualizations" / "overview_metrics.csv"
        if ov_path.exists():
            ov_df = pd.read_csv(ov_path)
            self.overview_metrics = {
                str(r["Metric"]): (None if pd.isna(r["Value"]) else r["Value"])
                for _, r in ov_df.iterrows()
            }

        if not self.cfg.panel_path.exists():
            msg = f"Missing processed panel dataset: {self.cfg.panel_path.name}"
            logger.error(msg)
            self.errors.append(msg)
            return

        logger.info("Loading airport-month panel from %s", self.cfg.panel_path)
        df = pd.read_csv(self.cfg.panel_path, low_memory=False)
        df["AIRPORT_ID"] = df["AIRPORT_ID"].astype(str).str.strip()
        df["MONTH_START"] = df["MONTH_START"].astype(str).str.strip()
        df["MONTH_KEY"] = df["MONTH_START"].str.slice(0, 7)

        with self._lock:
            self.panel_df = df
            self._build_airport_summary(df)
            self.monthly_panel_totals = (
                df.groupby("MONTH_KEY", as_index=False)["REPORTED_STRIKE_COUNT"]
                .sum()
                .sort_values("MONTH_KEY")
                .rename(columns={"MONTH_KEY": "month", "REPORTED_STRIKE_COUNT": "reported_strikes"})
                .to_dict(orient="records")
            )
            self.last_loaded_utc = datetime.now(timezone.utc).isoformat()
            self.data_version += 1
            self.ready = True
        logger.info(
            "DataService ready (v%d): %d panel rows, %d airports",
            self.data_version,
            len(df),
            len(self.airports_summary_df) if self.airports_summary_df is not None else 0,
        )

    def get_top_hubs(self, limit: int = 5) -> list[dict[str, Any]]:
        with self._lock:
            if self.airports_summary_df is None:
                return []
            valid = self.airports_summary_df.loc[
                (self.airports_summary_df["AIRPORT_ID"] != "ZZZZ")
                & self.airports_summary_df["coordinate_matched"]
            ].head(limit)
            return [
                {
                    "airport_id": str(r["AIRPORT_ID"]),
                    "airport_name": str(r["airport_name"] or r["faa_airport_name"] or r["AIRPORT_ID"]),
                    "latitude": float(r["latitude"]),
                    "longitude": float(r["longitude"]),
                    "total_reported_strikes": int(r["total_reported_strikes"]),
                }
                for _, r in valid.iterrows()
            ]

    def _load_csv_records(self, path: Path, limit: Optional[int] = None) -> list[dict[str, Any]]:
        if not path.exists():
            return []
        df = pd.read_csv(path)
        if limit is not None:
            df = df.head(limit)
        return df.replace({np.nan: None}).to_dict(orient="records")

    def _build_airport_summary(self, df: pd.DataFrame) -> None:
        agg = (
            df.groupby("AIRPORT_ID", as_index=False)
            .agg(
                airport_name=("AIRPORT_NAME", "first"),
                faa_airport_name=("FAA_AIRPORT_NAME", "first"),
                ourairports_ident=("ident", "first"),
                iata_code=("iata_code", "first"),
                iso_country=("iso_country", "first"),
                airport_type=("type", "first"),
                latitude=("LATITUDE", "first"),
                longitude=("LONGITUDE", "first"),
                total_reported_strikes=("REPORTED_STRIKE_COUNT", "sum"),
                positive_months=("HAS_REPORTED_STRIKE", "sum"),
                total_months=("MONTH_START", "count"),
                date_start=("MONTH_KEY", "min"),
                date_end=("MONTH_KEY", "max"),
            )
            .sort_values(["total_reported_strikes", "AIRPORT_ID"], ascending=[False, True])
            .reset_index(drop=True)
        )
        agg["coordinate_matched"] = agg["latitude"].notna() & agg["longitude"].notna()
        self.airports_summary_df = agg

    def list_airports(
        self,
        search: Optional[str] = None,
        country: Optional[str] = None,
        airport_type: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> dict[str, Any]:
        if self.airports_summary_df is None:
            raise RuntimeError("Airport summary is not loaded.")
        df = self.airports_summary_df

        countries = sorted([str(c) for c in df["iso_country"].dropna().unique()])
        types = sorted([str(t) for t in df["airport_type"].dropna().unique()])

        filtered = df
        if search:
            q = search.strip().lower()
            mask = (
                filtered["AIRPORT_ID"].astype(str).str.lower().str.contains(q, regex=False)
                | filtered["airport_name"].fillna("").astype(str).str.lower().str.contains(q, regex=False)
                | filtered["faa_airport_name"].fillna("").astype(str).str.lower().str.contains(q, regex=False)
                | filtered["iata_code"].fillna("").astype(str).str.lower().str.contains(q, regex=False)
            )
            filtered = filtered.loc[mask]
        if country:
            filtered = filtered.loc[filtered["iso_country"].fillna("").astype(str).str.upper() == country.strip().upper()]
        if airport_type:
            filtered = filtered.loc[filtered["airport_type"].fillna("").astype(str).str.upper() == airport_type.strip().upper()]

        total = int(len(filtered))
        page = filtered.iloc[offset : offset + limit].replace({np.nan: None})
        items = []
        for r in page.to_dict(orient="records"):
            items.append(
                {
                    "airport_id": r["AIRPORT_ID"],
                    "airport_name": r["airport_name"],
                    "faa_airport_name": r["faa_airport_name"],
                    "ourairports_ident": r["ourairports_ident"],
                    "iata_code": r["iata_code"],
                    "iso_country": r["iso_country"],
                    "airport_type": r["airport_type"],
                    "latitude": float(r["latitude"]) if r["latitude"] is not None else None,
                    "longitude": float(r["longitude"]) if r["longitude"] is not None else None,
                    "total_reported_strikes": int(r["total_reported_strikes"]),
                    "positive_months": int(r["positive_months"]),
                    "total_months": int(r["total_months"]),
                    "date_start": r["date_start"],
                    "date_end": r["date_end"],
                    "coordinate_matched": bool(r["coordinate_matched"]),
                }
            )
        return {
            "total": total,
            "limit": limit,
            "offset": offset,
            "countries": countries,
            "types": types,
            "items": items,
        }

    def get_airport_detail(self, airport_id: str) -> Optional[dict[str, Any]]:
        if self.airports_summary_df is None or self.panel_df is None:
            raise RuntimeError("DataService is not loaded.")
        aid = airport_id.strip()
        row_df = self.airports_summary_df.loc[self.airports_summary_df["AIRPORT_ID"] == aid]
        if row_df.empty:
            return None
        r = row_df.iloc[0].replace({np.nan: None}).to_dict()
        airport_item = {
            "airport_id": r["AIRPORT_ID"],
            "airport_name": r["airport_name"],
            "faa_airport_name": r["faa_airport_name"],
            "ourairports_ident": r["ourairports_ident"],
            "iata_code": r["iata_code"],
            "iso_country": r["iso_country"],
            "airport_type": r["airport_type"],
            "latitude": float(r["latitude"]) if r["latitude"] is not None else None,
            "longitude": float(r["longitude"]) if r["longitude"] is not None else None,
            "total_reported_strikes": int(r["total_reported_strikes"]),
            "positive_months": int(r["positive_months"]),
            "total_months": int(r["total_months"]),
            "date_start": r["date_start"],
            "date_end": r["date_end"],
            "coordinate_matched": bool(r["coordinate_matched"]),
        }

        sub = self.panel_df.loc[self.panel_df["AIRPORT_ID"] == aid].sort_values("MONTH_START")
        seasonal = (
            sub.groupby("SEASON", as_index=False)["REPORTED_STRIKE_COUNT"]
            .sum()
            .rename(columns={"SEASON": "season", "REPORTED_STRIKE_COUNT": "reported_strikes"})
            .to_dict(orient="records")
        )
        months = sub["MONTH_KEY"].tolist()
        return {
            "airport": airport_item,
            "seasonal_breakdown": seasonal,
            "available_months": months,
            "latest_month": months[-1] if months else None,
            "coordinate_provenance": (
                "Validated airport-level coordinates (FAA / OurAirports ident join)"
                if airport_item["coordinate_matched"]
                else "No matched coordinates in FAA or OurAirports metadata"
            ),
            "coverage_note": "Zero values in monthly history indicate no matching report in the collected FAA dataset, not confirmed absence of strikes.",
        }

    def get_airport_history(
        self,
        airport_id: str,
        month_from: Optional[str] = None,
        month_to: Optional[str] = None,
    ) -> Optional[dict[str, Any]]:
        if self.panel_df is None:
            raise RuntimeError("DataService is not loaded.")
        aid = airport_id.strip()
        sub = self.panel_df.loc[self.panel_df["AIRPORT_ID"] == aid].sort_values("MONTH_START")
        if sub.empty:
            return None
        if month_from:
            sub = sub.loc[sub["MONTH_KEY"] >= month_from]
        if month_to:
            sub = sub.loc[sub["MONTH_KEY"] <= month_to]

        sub_clean = sub.replace({np.nan: None})
        items = []
        for r in sub_clean.to_dict(orient="records"):
            items.append(
                {
                    "month_start": r["MONTH_KEY"],
                    "reported_strike_count": int(r["REPORTED_STRIKE_COUNT"]),
                    "has_reported_strike": int(r["HAS_REPORTED_STRIKE"]),
                    "year": int(r["YEAR"]),
                    "month": int(r["MONTH"]),
                    "season": r["SEASON"],
                    "lag_1m_reported_strikes": float(r["LAG_1M_REPORTED_STRIKES"]) if r["LAG_1M_REPORTED_STRIKES"] is not None else None,
                    "lag_3m_reported_strikes": float(r["LAG_3M_REPORTED_STRIKES"]) if r["LAG_3M_REPORTED_STRIKES"] is not None else None,
                    "rolling_3m_mean_prior": float(r["ROLLING_3M_MEAN_PRIOR"]) if r["ROLLING_3M_MEAN_PRIOR"] is not None else None,
                    "rolling_12m_mean_prior": float(r["ROLLING_12M_MEAN_PRIOR"]) if r["ROLLING_12M_MEAN_PRIOR"] is not None else None,
                }
            )
        return {
            "airport_id": aid,
            "total_points": len(items),
            "zero_report_note": "Zero means no matching report in the collected FAA dataset, not confirmed zero strikes.",
            "items": items,
        }

    def get_panel_row(self, airport_id: str, as_of_month: str) -> pd.DataFrame:
        if self.panel_df is None:
            raise RuntimeError("DataService is not loaded.")
        mask = (self.panel_df["AIRPORT_ID"] == airport_id.strip()) & (self.panel_df["MONTH_KEY"] == as_of_month.strip())
        return self.panel_df.loc[mask].copy()

    def get_monthly_panel_totals(self, limit: int = 36) -> list[dict[str, Any]]:
        if not self.monthly_panel_totals:
            return []
        return self.monthly_panel_totals[-limit:]
