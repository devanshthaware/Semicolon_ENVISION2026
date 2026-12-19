from __future__ import annotations

import logging
import time
from typing import Any, Optional

import httpx

logger = logging.getLogger("aeroguard.weather")

METAR_API_URL = "https://aviationweather.gov/api/data/metar"


class WeatherService:
    """Fetches live METAR aviation weather from NOAA AviationWeather.gov with TTL caching."""

    def __init__(self, ttl_seconds: int = 120) -> None:
        self.ttl_seconds = ttl_seconds
        self._cache: dict[str, tuple[float, dict[str, Any]]] = {}

    def get_live_metar(self, airport_id: str) -> dict[str, Any]:
        aid = airport_id.strip().upper()
        if not aid or aid == "ZZZZ" or len(aid) < 3 or len(aid) > 5 or not aid.isalnum():
            return {
                "airport_id": airport_id,
                "available": False,
                "source": "NOAA AviationWeather.gov (METAR)",
                "reason": "Airport identifier is not a valid ICAO/METAR station code.",
                "note": "Live weather is contextual meteorological data only, not a wildlife-strike indicator.",
            }

        now = time.time()
        cached = self._cache.get(aid)
        if cached and (now - cached[0]) < self.ttl_seconds:
            return cached[1]

        try:
            with httpx.Client(timeout=5.0) as client:
                resp = client.get(METAR_API_URL, params={"ids": aid, "format": "json"})
                resp.raise_for_status()
                payload = resp.json()

            if not isinstance(payload, list) or len(payload) == 0:
                result = {
                    "airport_id": aid,
                    "available": False,
                    "source": "NOAA AviationWeather.gov (METAR)",
                    "reason": f"No active METAR station report returned for {aid}.",
                    "note": "Live weather is contextual meteorological data only, not a wildlife-strike indicator.",
                }
            else:
                m = payload[0]
                result = {
                    "airport_id": aid,
                    "available": True,
                    "source": "NOAA AviationWeather.gov (METAR)",
                    "icao_id": m.get("icaoId") or aid,
                    "station_name": m.get("name"),
                    "observation_time": m.get("reportTime") or m.get("obsTime"),
                    "temp_c": m.get("temp"),
                    "dewpoint_c": m.get("dewp"),
                    "wind_dir_deg": m.get("wdir"),
                    "wind_speed_kt": m.get("wspd"),
                    "wind_gust_kt": m.get("wgst"),
                    "visibility": m.get("visib"),
                    "altimeter_hpa": m.get("altim"),
                    "flight_category": m.get("fltCat"),
                    "raw_metar": m.get("rawOb"),
                    "note": "Live METAR is contextual airfield weather only; it does not predict or confirm wildlife presence.",
                }
            self._cache[aid] = (now, result)
            return result
        except Exception as exc:
            logger.warning("METAR fetch failed for %s: %s", aid, type(exc).__name__)
            return {
                "airport_id": aid,
                "available": False,
                "source": "NOAA AviationWeather.gov (METAR)",
                "reason": "Live METAR service temporarily unreachable or offline.",
                "note": "Live weather is contextual meteorological data only, not a wildlife-strike indicator.",
            }
