from __future__ import annotations

import logging
import time
from typing import Any, Optional

import httpx

logger = logging.getLogger("aeroguard.traffic")

OPENSKY_STATES_URL = "https://opensky-network.org/api/states/all"


class TrafficService:
    """Fetches real-time ADS-B aircraft counts near an airport via OpenSky Network."""

    def __init__(self, ttl_seconds: int = 60) -> None:
        self.ttl_seconds = ttl_seconds
        self._cache: dict[str, tuple[float, dict[str, Any]]] = {}

    def get_live_airspace(
        self,
        airport_id: str,
        latitude: Optional[float],
        longitude: Optional[float],
        radius_deg: float = 0.35,
    ) -> dict[str, Any]:
        aid = airport_id.strip().upper()
        if latitude is None or longitude is None:
            return {
                "airport_id": aid,
                "available": False,
                "source": "OpenSky Network (Live ADS-B)",
                "reason": "Airport has no validated coordinates for airspace bounding-box lookup.",
                "note": "Live ADS-B traffic provides operational airspace context only, not wildlife detections.",
            }

        now = time.time()
        cached = self._cache.get(aid)
        if cached and (now - cached[0]) < self.ttl_seconds:
            return cached[1]

        params = {
            "lamin": round(latitude - radius_deg, 4),
            "lomin": round(longitude - radius_deg, 4),
            "lamax": round(latitude + radius_deg, 4),
            "lomax": round(longitude + radius_deg, 4),
        }

        try:
            with httpx.Client(timeout=6.0) as client:
                resp = client.get(OPENSKY_STATES_URL, params=params)
                resp.raise_for_status()
                payload = resp.json()

            states = payload.get("states") or []
            total_aircraft = len(states)
            airborne = sum(1 for s in states if len(s) > 8 and s[8] is False)
            on_ground = sum(1 for s in states if len(s) > 8 and s[8] is True)

            result = {
                "airport_id": aid,
                "available": True,
                "source": "OpenSky Network (Live ADS-B)",
                "observed_at_unix": payload.get("time"),
                "radius_deg": radius_deg,
                "total_aircraft": total_aircraft,
                "airborne_aircraft": airborne,
                "on_ground_aircraft": on_ground,
                "note": "Live ADS-B transponder count within ~40 km bounding box; reflects operational traffic exposure, not wildlife.",
            }
            self._cache[aid] = (now, result)
            return result
        except Exception as exc:
            logger.warning("OpenSky ADS-B fetch failed for %s: %s", aid, type(exc).__name__)
            return {
                "airport_id": aid,
                "available": False,
                "source": "OpenSky Network (Live ADS-B)",
                "reason": "OpenSky Network API is temporarily rate-limited or unreachable.",
                "note": "Live ADS-B traffic provides operational airspace context only, not wildlife detections.",
            }
