"""Incremental authentic source refresh mirroring Notebooks 01 and 02."""
from __future__ import annotations

import hashlib
import json
import logging
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
import numpy as np
import pandas as pd
from openpyxl import load_workbook

from app.core.config import Settings

logger = logging.getLogger("aeroguard.refresh")

FAA_ZIP_URL = "https://wildlife.faa.gov/assets/database_excel.zip"
OURAIRPORTS_URL = "https://raw.githubusercontent.com/davidmegginson/ourairports-data/main/airports.csv"


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _clean_text(series: pd.Series) -> pd.Series:
    cleaned = series.astype("string").str.strip()
    return cleaned.mask(cleaned.eq(""))


def _parse_faa_date(series: pd.Series) -> pd.Series:
    if pd.api.types.is_datetime64_any_dtype(series):
        return pd.to_datetime(series, errors="coerce")
    numeric = pd.to_numeric(series, errors="coerce")
    if len(series) and numeric.notna().mean() >= 0.80:
        non_null = numeric.dropna()
        if not non_null.empty:
            med = float(non_null.median())
            if med >= 19000101:
                return pd.to_datetime(numeric.round().astype("Int64").astype("string"), format="%Y%m%d", errors="coerce")
            if 20000 <= med <= 80000:
                return pd.to_datetime(numeric, unit="D", origin="1899-12-30", errors="coerce")
    return pd.to_datetime(series, errors="coerce")


def _detect_faa_sheet(xlsx_path: Path) -> tuple[str, int]:
    wb = load_workbook(xlsx_path, read_only=True, data_only=True)
    for ws in wb.worksheets:
        for idx, row in enumerate(ws.iter_rows(min_row=1, max_row=15, values_only=True)):
            vals = {str(v).strip().upper() for v in row if v is not None}
            if {"AIRPORT_ID", "INCIDENT_DATE"}.issubset(vals):
                return ws.title, idx
    return wb.worksheets[0].title, 0


def run_authentic_refresh(cfg: Settings, force_download: bool = False) -> dict[str, Any]:
    """Download updated FAA/OurAirports if changed, rebuild processed CSVs, and update manifest."""
    manifest = json.loads(cfg.manifest_path.read_text(encoding="utf-8")) if cfg.manifest_path.exists() else {}
    updated_sources: list[str] = []

    faa_zip = cfg.data_raw_dir / "faa_wildlife_strikes.zip"
    oa_csv = cfg.data_raw_dir / "ourairports_airports.csv"

    with httpx.Client(timeout=180.0, follow_redirects=True) as client:
        for key, url, dest in [
            ("faa_wildlife_strikes", FAA_ZIP_URL, faa_zip),
            ("ourairports_airports", OURAIRPORTS_URL, oa_csv),
        ]:
            local_size = manifest.get(key, {}).get("file_size_bytes")
            head = client.head(url)
            remote_len = head.headers.get("content-length")
            remote_size = int(remote_len) if remote_len and remote_len.isdigit() else None
            needs_dl = force_download or not dest.exists() or (remote_size is not None and local_size != remote_size)
            if needs_dl:
                logger.info("Downloading %s from %s", key, url)
                resp = client.get(url)
                resp.raise_for_status()
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(resp.content)
                sha = _sha256(dest)
                manifest.setdefault(key, {})
                manifest[key].update(
                    {
                        "source_url": url,
                        "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
                        "last_verified_at_utc": datetime.now(timezone.utc).isoformat(),
                        "file_size_bytes": len(resp.content),
                        "sha256": sha,
                    }
                )
                updated_sources.append(key)

    if not updated_sources:
        return {"rebuilt": False, "updated_sources": [], "message": "Local snapshots match upstream sizes."}

    # Extract largest workbook from FAA ZIP
    with zipfile.ZipFile(faa_zip, "r") as zf:
        xlsx_infos = [i for i in zf.infolist() if i.filename.lower().endswith((".xlsx", ".xlsm"))]
        if not xlsx_infos:
            raise ValueError("FAA ZIP archive contains no Excel workbook.")
        target_info = max(xlsx_infos, key=lambda i: i.file_size)
        zf.extract(target_info, cfg.data_raw_dir)
        xlsx_path = cfg.data_raw_dir / target_info.filename

    sheet_name, hdr_row = _detect_faa_sheet(xlsx_path)
    faa_raw = pd.read_excel(xlsx_path, sheet_name=sheet_name, header=hdr_row, dtype=object)
    faa_raw.columns = [str(c).strip().upper().replace(" ", "_") for c in faa_raw.columns]

    faa_clean = faa_raw.copy()
    for col in faa_clean.select_dtypes(include=["object", "string"]).columns:
        faa_clean[col] = _clean_text(faa_clean[col])
    for col in ["AIRPORT_ID", "STATE", "FAAREGION", "DAMAGE", "PHASE_OF_FLT", "TIME_OF_DAY", "SKY", "PRECIP", "WARNED"]:
        if col in faa_clean.columns:
            faa_clean[col] = faa_clean[col].astype("string").str.strip().str.upper()
    if "SPECIES" in faa_clean.columns:
        faa_clean["SPECIES_CLEAN"] = _clean_text(faa_clean["SPECIES"])
    for col in ["INCIDENT_YEAR", "INCIDENT_MONTH", "AIRPORT_LATITUDE", "AIRPORT_LONGITUDE", "HEIGHT", "SPEED", "DISTANCE", "AOS", "COST_REPAIRS", "COST_OTHER", "NUM_ENGS", "AC_MASS"]:
        if col in faa_clean.columns:
            vals = faa_clean[col].astype("string").str.replace(",", "", regex=False).str.replace("$", "", regex=False).str.strip()
            faa_clean[col] = pd.to_numeric(vals, errors="coerce")
    faa_clean["INCIDENT_DATE_PARSED"] = _parse_faa_date(faa_clean["INCIDENT_DATE"])
    faa_clean["DATE_VALID"] = faa_clean["INCIDENT_DATE_PARSED"].notna()
    if "INCIDENT_MONTH" in faa_clean.columns:
        faa_clean["MONTH_VALID"] = faa_clean["INCIDENT_MONTH"].between(1, 12) | faa_clean["INCIDENT_MONTH"].isna()
    faa_clean = faa_clean.loc[~faa_clean.duplicated(keep="first")].reset_index(drop=True)
    faa_clean.to_csv(cfg.faa_clean_path, index=False)

    # Clean OurAirports
    airports_raw = pd.read_csv(oa_csv, low_memory=False)
    airports_clean = airports_raw.copy()
    for col in airports_clean.select_dtypes(include=["object", "string"]).columns:
        airports_clean[col] = _clean_text(airports_clean[col])
    for col in ["ident", "iata_code", "gps_code", "local_code", "iso_country", "iso_region", "type"]:
        if col in airports_clean.columns:
            airports_clean[col] = airports_clean[col].astype("string").str.strip().str.upper()
    for col in ["latitude_deg", "longitude_deg", "elevation_ft"]:
        if col in airports_clean.columns:
            airports_clean[col] = pd.to_numeric(airports_clean[col], errors="coerce")
    airports_clean["COORDINATES_VALID"] = (
        airports_clean["latitude_deg"].between(-90, 90) & airports_clean["longitude_deg"].between(-180, 180)
    ).fillna(False)
    airports_clean["DUPLICATE_IDENT"] = airports_clean["ident"].duplicated(keep=False)
    airports_clean.to_csv(cfg.airports_clean_path, index=False)

    # Build Airport-Month Panel
    valid = faa_clean.dropna(subset=["AIRPORT_ID", "INCIDENT_DATE_PARSED"]).copy()
    valid["MONTH_START"] = valid["INCIDENT_DATE_PARSED"].dt.to_period("M").dt.to_timestamp()
    counts = valid.groupby(["AIRPORT_ID", "MONTH_START"], as_index=False).size().rename(columns={"size": "REPORTED_STRIKE_COUNT"})
    all_airports = np.sort(valid["AIRPORT_ID"].unique())
    all_months = pd.date_range(valid["MONTH_START"].min(), valid["MONTH_START"].max(), freq="MS")
    panel = pd.MultiIndex.from_product([all_airports, all_months], names=["AIRPORT_ID", "MONTH_START"]).to_frame(index=False)
    panel = panel.merge(counts, on=["AIRPORT_ID", "MONTH_START"], how="left")
    panel["REPORTED_STRIKE_COUNT"] = panel["REPORTED_STRIKE_COUNT"].fillna(0).astype("int32")
    panel["HAS_REPORTED_STRIKE"] = (panel["REPORTED_STRIKE_COUNT"] > 0).astype("int8")
    panel["YEAR"] = panel["MONTH_START"].dt.year.astype("int16")
    panel["MONTH"] = panel["MONTH_START"].dt.month.astype("int8")
    panel["QUARTER"] = panel["MONTH_START"].dt.quarter.astype("int8")
    panel["SEASON"] = panel["MONTH"].map({12:"Winter",1:"Winter",2:"Winter",3:"Spring",4:"Spring",5:"Spring",6:"Summer",7:"Summer",8:"Summer",9:"Autumn",10:"Autumn",11:"Autumn"})
    panel["MONTH_SIN"] = np.sin(2 * np.pi * panel["MONTH"] / 12)
    panel["MONTH_COS"] = np.cos(2 * np.pi * panel["MONTH"] / 12)
    panel["REPORTING_ZERO_NOTE"] = "Zero means no report in collected FAA dataset; not confirmed absence of a strike."

    agg_map = {}
    if "AIRPORT" in valid.columns:
        agg_map["FAA_AIRPORT_NAME"] = ("AIRPORT", lambda s: s.dropna().iloc[0] if s.notna().any() else pd.NA)
    if "LATITUDE" in valid.columns:
        agg_map["FAA_LATITUDE"] = ("LATITUDE", "median")
    if "LONGITUDE" in valid.columns:
        agg_map["FAA_LONGITUDE"] = ("LONGITUDE", "median")
    if agg_map:
        panel = panel.merge(valid.groupby("AIRPORT_ID", as_index=False).agg(**agg_map), on="AIRPORT_ID", how="left")

    our_cols = [c for c in ["ident", "name", "latitude_deg", "longitude_deg", "iso_country", "type", "iata_code"] if c in airports_clean.columns]
    oa_lookup = airports_clean[our_cols].drop_duplicates("ident")
    panel = panel.merge(oa_lookup, left_on="AIRPORT_ID", right_on="ident", how="left")
    panel["AIRPORT_NAME"] = panel.get("FAA_AIRPORT_NAME").combine_first(panel.get("name")) if "FAA_AIRPORT_NAME" in panel else panel.get("name")
    panel["LATITUDE"] = panel.get("FAA_LATITUDE").combine_first(panel.get("latitude_deg")) if "FAA_LATITUDE" in panel else panel.get("latitude_deg")
    panel["LONGITUDE"] = panel.get("FAA_LONGITUDE").combine_first(panel.get("longitude_deg")) if "FAA_LONGITUDE" in panel else panel.get("longitude_deg")

    panel = panel.sort_values(["AIRPORT_ID", "MONTH_START"]).reset_index(drop=True)
    grp = panel.groupby("AIRPORT_ID")["REPORTED_STRIKE_COUNT"]
    panel["LAG_1M_REPORTED_STRIKES"] = grp.shift(1)
    panel["LAG_3M_REPORTED_STRIKES"] = grp.shift(3)
    panel["ROLLING_3M_MEAN_PRIOR"] = grp.transform(lambda s: s.shift(1).rolling(3, min_periods=1).mean())
    panel["ROLLING_12M_MEAN_PRIOR"] = grp.transform(lambda s: s.shift(1).rolling(12, min_periods=1).mean())
    panel.to_csv(cfg.panel_path, index=False)

    cfg.manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return {
        "rebuilt": True,
        "updated_sources": updated_sources,
        "panel_rows": int(len(panel)),
        "faa_rows": int(len(faa_clean)),
    }
