from __future__ import annotations

import logging
import threading
import time
from datetime import datetime, timezone
from typing import Any

import httpx

from app.core.config import Settings, settings
from app.services.pipeline_refresh import run_authentic_refresh

logger = logging.getLogger("aeroguard.sync")

UPSTREAM_SOURCES = {
    "faa_wildlife_strikes": "https://wildlife.faa.gov/assets/database_excel.zip",
    "ourairports_airports": "https://raw.githubusercontent.com/davidmegginson/ourairports-data/main/airports.csv",
}


class SyncService:
    """Checks upstream FAA and OurAirports endpoints against local source_manifest.json."""

    def __init__(self, cfg: Settings = settings, ttl_seconds: int = 900) -> None:
        self.cfg = cfg
        self.ttl_seconds = ttl_seconds
        self._last_checked_ts: float = 0.0
        self._last_result: dict[str, Any] = {}
        self._sync_lock = threading.Lock()
        self.sync_in_progress: bool = False
        self.last_sync_run_utc: str | None = None
        self.last_sync_result: dict[str, Any] | None = None

    def run_refresh_sync(self, data_service: Any, force_download: bool = False) -> dict[str, Any]:
        if not self._sync_lock.acquire(blocking=False):
            return {"status": "already_running", "message": "A source sync job is already in progress."}
        try:
            self.sync_in_progress = True
            res = run_authentic_refresh(self.cfg, force_download=force_download)
            if res.get("rebuilt"):
                data_service.load()
                self._last_checked_ts = 0.0
            self.last_sync_run_utc = datetime.now(timezone.utc).isoformat()
            self.last_sync_result = res
            return {"status": "completed", "data_version": data_service.data_version, **res}
        finally:
            self.sync_in_progress = False
            self._sync_lock.release()

    def check_upstream(self, manifest: dict[str, Any], force: bool = False) -> dict[str, Any]:
        now = time.time()
        if not force and self._last_result and (now - self._last_checked_ts) < self.ttl_seconds:
            return self._last_result

        results: dict[str, Any] = {}
        any_update = False

        with httpx.Client(timeout=8.0, follow_redirects=True) as client:
            for key, url in UPSTREAM_SOURCES.items():
                local_meta = manifest.get(key, {})
                local_size = local_meta.get("file_size_bytes")
                downloaded_at = local_meta.get("downloaded_at_utc")
                try:
                    head = client.head(url)
                    remote_len = head.headers.get("content-length")
                    remote_size = int(remote_len) if remote_len and remote_len.isdigit() else None
                    update_available = (
                        remote_size is not None and local_size is not None and remote_size != int(local_size)
                    )
                    if update_available:
                        any_update = True
                    results[key] = {
                        "url": url,
                        "reachable": True,
                        "local_size_bytes": local_size,
                        "remote_size_bytes": remote_size,
                        "local_downloaded_at_utc": downloaded_at,
                        "remote_last_modified": head.headers.get("last-modified"),
                        "update_available": update_available,
                    }
                except Exception as exc:
                    logger.warning("Upstream HEAD check failed for %s: %s", key, type(exc).__name__)
                    results[key] = {
                        "url": url,
                        "reachable": False,
                        "local_size_bytes": local_size,
                        "remote_size_bytes": None,
                        "local_downloaded_at_utc": downloaded_at,
                        "remote_last_modified": None,
                        "update_available": False,
                    }

        payload = {
            "checked_at_utc": datetime.now(timezone.utc).isoformat(),
            "any_update_available": any_update,
            "sources": results,
            "sync_command": "python backend/jobs/sync_sources.py --apply",
        }
        self._last_checked_ts = now
        self._last_result = payload
        return payload
