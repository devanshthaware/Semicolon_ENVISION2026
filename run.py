"""Single-command launcher for AeroGuard AI (FastAPI backend + Next.js frontend)."""
from __future__ import annotations

import argparse
import shutil
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND_DIR = ROOT / "backend"
FRONTEND_DIR = ROOT / "frontend"

BACKEND_HOST = "127.0.0.1"
BACKEND_PORT = 8000
FRONTEND_URL = "http://127.0.0.1:3000"


def wait_for_backend(url: str, timeout_sec: int = 60) -> bool:
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:
                if resp.status == 200:
                    return True
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            pass
        time.sleep(1.0)
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description="Run AeroGuard AI backend and frontend.")
    parser.add_argument("--prod", action="store_true", help="Run Next.js with 'npm run start' instead of 'npm run dev'.")
    parser.add_argument("--no-browser", action="store_true", help="Do not automatically open the browser.")
    args = parser.parse_args()

    npm_bin = shutil.which("npm.cmd") or shutil.which("npm")
    if not npm_bin:
        print("Error: npm was not found on PATH. Install Node.js 20+ and retry.", file=sys.stderr)
        return 1

    backend_cmd = [
        sys.executable,
        "-m",
        "uvicorn",
        "app.main:app",
        "--app-dir",
        str(BACKEND_DIR),
        "--host",
        BACKEND_HOST,
        "--port",
        str(BACKEND_PORT),
    ]
    frontend_cmd = [npm_bin, "run", "start" if args.prod else "dev"]

    print(f"Starting AeroGuard AI Backend on http://{BACKEND_HOST}:{BACKEND_PORT} ...")
    backend_proc = subprocess.Popen(backend_cmd, cwd=str(ROOT))

    print(f"Starting AeroGuard AI Frontend on {FRONTEND_URL} ...")
    frontend_proc = subprocess.Popen(frontend_cmd, cwd=str(FRONTEND_DIR))

    def shutdown(*_args: object) -> None:
        print("\nShutting down AeroGuard AI services...")
        for proc in (frontend_proc, backend_proc):
            if proc.poll() is None:
                proc.terminate()
        for proc in (frontend_proc, backend_proc):
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    try:
        print("Waiting for backend /health to become ready (loading panel & models)...")
        if wait_for_backend(f"http://{BACKEND_HOST}:{BACKEND_PORT}/health", timeout_sec=60):
            print(f"Backend is ready! Frontend available at {FRONTEND_URL}")
            if not args.no_browser:
                webbrowser.open(FRONTEND_URL)
        else:
            print("Warning: Backend did not respond to /health within 60s; check logs above.")

        while True:
            if backend_proc.poll() is not None:
                print(f"Backend exited with code {backend_proc.returncode}.")
                break
            if frontend_proc.poll() is not None:
                print(f"Frontend exited with code {frontend_proc.returncode}.")
                break
            time.sleep(1.0)
    except KeyboardInterrupt:
        pass
    finally:
        shutdown()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
