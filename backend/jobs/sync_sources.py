"""Scheduled source synchronization checker for AeroGuard AI.

Checks upstream FAA Wildlife Strike ZIP and OurAirports CSV against
data/metadata/source_manifest.json. Use --apply to download updated snapshots
to data/raw/ and refresh the manifest.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import httpx

ROOT = Path(__file__).resolve().parents[2]
MANIFEST_PATH = ROOT / "data" / "metadata" / "source_manifest.json"
RAW_DIR = ROOT / "data" / "raw"

SOURCES = {
    "faa_wildlife_strikes": {
        "url": "https://wildlife.faa.gov/assets/database_excel.zip",
        "local_file": RAW_DIR / "faa_wildlife_strikes.zip",
    },
    "ourairports_airports": {
        "url": "https://raw.githubusercontent.com/davidmegginson/ourairports-data/main/airports.csv",
        "local_file": RAW_DIR / "ourairports_airports.csv",
    },
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def check_sources(apply: bool = False) -> dict:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8")) if MANIFEST_PATH.exists() else {}
    report = {"checked_at_utc": datetime.now(timezone.utc).isoformat(), "sources": {}}

    with httpx.Client(timeout=30.0, follow_redirects=True) as client:
        for key, cfg in SOURCES.items():
            url = cfg["url"]
            local_path: Path = cfg["local_file"]
            old_size = manifest.get(key, {}).get("file_size_bytes")
            old_sha = manifest.get(key, {}).get("sha256")

            head = client.head(url)
            remote_len = head.headers.get("content-length")
            remote_etag = head.headers.get("etag")
            remote_last_mod = head.headers.get("last-modified")

            changed = (remote_len is not None and old_size is not None and int(remote_len) != int(old_size))
            status = {
                "url": url,
                "local_exists": local_path.exists(),
                "local_size_bytes": old_size,
                "remote_content_length": int(remote_len) if remote_len else None,
                "remote_etag": remote_etag,
                "remote_last_modified": remote_last_mod,
                "size_changed": changed,
                "updated": False,
            }

            if apply and (changed or not local_path.exists()):
                resp = client.get(url)
                resp.raise_for_status()
                local_path.parent.mkdir(parents=True, exist_ok=True)
                local_path.write_bytes(resp.content)
                new_sha = sha256_file(local_path)
                status["updated"] = True
                status["new_sha256"] = new_sha
                if key in manifest:
                    manifest[key]["file_size_bytes"] = len(resp.content)
                    manifest[key]["sha256"] = new_sha
                    manifest[key]["last_verified_at_utc"] = datetime.now(timezone.utc).isoformat()

            report["sources"][key] = status

    if apply and MANIFEST_PATH.exists():
        MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Check or sync AeroGuard AI upstream sources.")
    parser.add_argument("--apply", action="store_true", help="Download updated files if remote size changed.")
    args = parser.parse_args()
    result = check_sources(apply=args.apply)
    print(json.dumps(result, indent=2))
