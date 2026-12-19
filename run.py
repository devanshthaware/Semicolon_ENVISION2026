"""Single-command launcher for AeroGuard AI (FastAPI backend + Next.js frontend)."""
from __future__ import annotations

import argparse
import shutil
import signal
import socket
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

HOST = "127.0.0.1"
BACKEND_PORT = 8000
FRONTEND_PORT = 3000
FRONTEND_URL = f"http://{HOST}:{FRONTEND_PORT}"


def is_port_in_use(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex((host, port)) == 0


def wait_for_http(url: str, timeout_sec: int = 60) -> bool:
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
    parser.add_argument(
        "--dev",
        action="store_true",
        help="Run Next.js in development mode ('next dev') instead of production ('next start').",
    )
    parser.add_argument("--no-browser", action="store_true", help="Do not automatically open the browser.")
    args = parser.parse_args()

    npm_bin = shutil.which("npm.cmd") or shutil.which("npm")
    if not npm_bin:
        print("Error: npm was not found on PATH. Install Node.js 20+ and retry.", file=sys.stderr)
        return 1

    if is_port_in_use(HOST, BACKEND_PORT):
        print(f"Error: Port {BACKEND_PORT} is already in use. Stop the existing backend process and retry.", file=sys.stderr)
        return 1
    if is_port_in_use(HOST, FRONTEND_PORT):
        print(f"Error: Port {FRONTEND_PORT} is already in use. Stop the existing frontend process and retry.", file=sys.stderr)
        return 1

    if not args.dev and not (FRONTEND_DIR / ".next" / "BUILD_ID").exists():
        print("Building Next.js production bundle (first run)...")
        build_res = subprocess.run([npm_bin, "run", "build"], cwd=str(FRONTEND_DIR))
        if build_res.returncode != 0:
            print("Frontend build failed.", file=sys.stderr)
            return build_res.returncode

    backend_cmd = [
        sys.executable,
        "-m",
        "uvicorn",
        "app.main:app",
        "--app-dir",
        str(BACKEND_DIR),
        "--host",
        HOST,
        "--port",
        str(BACKEND_PORT),
    ]
    if args.dev:
        frontend_cmd = [npm_bin, "run", "dev", "--", "-H", HOST, "-p", str(FRONTEND_PORT)]
    else:
        frontend_cmd = [npm_bin, "run", "start", "--", "-H", HOST, "-p", str(FRONTEND_PORT)]

    print(f"Starting AeroGuard AI Backend on http://{HOST}:{BACKEND_PORT} ...")
    backend_proc = subprocess.Popen(backend_cmd, cwd=str(ROOT))

    print(f"Starting AeroGuard AI Frontend ({'dev' if args.dev else 'production'}) on {FRONTEND_URL} ...")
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
        if wait_for_http(f"http://{HOST}:{BACKEND_PORT}/health", timeout_sec=60):
            print(f"Backend is ready! Opening {FRONTEND_URL} ...")
            wait_for_http(FRONTEND_URL, timeout_sec=15)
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
