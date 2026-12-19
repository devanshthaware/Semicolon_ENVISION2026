from __future__ import annotations

from typing import Any
import numpy as np
import pandas as pd

from app.core.config import Settings, settings


class HotspotService:
    """Serves actual Notebook 06 DBSCAN clustering summary outputs."""

    def __init__(self, cfg: Settings = settings) -> None:
        self.cfg = cfg

    def get_hotspots(self) -> dict[str, Any]:
        path = self.cfg.reports_dir / "geographic_hotspot_summary.csv"
        if not path.exists():
            return {
                "available": False,
                "eps_km": 25.0,
                "min_samples": 8,
                "earth_radius_km": 6371.0088,
                "coordinate_fields": ["LATITUDE", "LONGITUDE"],
                "coordinate_provenance": "Airport-level coordinates from FAA strike records",
                "total_clusters_excluding_noise": 0,
                "noise_records": 0,
                "total_clustered_records": 0,
                "clusters": [],
                "limitations": ["Hotspot summary file geographic_hotspot_summary.csv was not found."],
            }

        df = pd.read_csv(path)
        clusters = []
        noise_records = 0
        total_records = 0
        non_noise_count = 0

        for r in df.replace({np.nan: None}).to_dict(orient="records"):
            cid = int(r["geo_cluster"])
            rec = int(r["records"])
            is_noise = cid == -1
            if is_noise:
                noise_records += rec
            else:
                non_noise_count += 1
            total_records += rec
            clusters.append(
                {
                    "cluster_id": cid,
                    "is_noise": is_noise,
                    "records": rec,
                    "centroid_lat": float(r["centroid_lat"]),
                    "centroid_lon": float(r["centroid_lon"]),
                }
            )

        return {
            "available": True,
            "eps_km": 25.0,
            "min_samples": 8,
            "earth_radius_km": 6371.0088,
            "coordinate_fields": ["LATITUDE", "LONGITUDE"],
            "coordinate_provenance": "Airport-level coordinates from FAA strike records (49,660 rows removed for invalid/missing coordinates in Notebook 06). Clusters represent airport-level report concentration, not exact wildlife encounter coordinates.",
            "total_clusters_excluding_noise": non_noise_count,
            "noise_records": noise_records,
            "total_clustered_records": total_records,
            "clusters": clusters,
            "limitations": [
                "DBSCAN label -1 represents unassigned/noise points, NOT low risk.",
                "Clusters reflect spatial concentration of reported strikes at airport coordinates, not wildlife population density or collision probability.",
                "49,660 FAA records with invalid or missing coordinates were excluded before clustering.",
            ],
        }
