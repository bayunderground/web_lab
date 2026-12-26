#!/usr/bin/env python3
"""Flask vs FastAPI comparison for PHASE 4 (CLAUDE.md 9.1, open decision).

Starts each minimal app as a local subprocess, measures:
  - startup time: from process launch to the first successful HTTP response
  - HTML page latency: sequential GET / requests
  - JSON API latency: sequential GET /api/items requests
  - server RSS memory after the requests (main process)

Results are printed as JSON and saved to results.json.

Fairness notes: Flask runs its development server (werkzeug); FastAPI runs under
uvicorn (its standard ASGI server). Both single process, debug off, 127.0.0.1
only, same Jinja2 template and same 50-item JSON payload. Sequential requests
over fresh connections (stdlib urllib), so latency includes connection setup.
"""
import json
import statistics
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent
VENV_PY = str(BASE / ".venv/bin/python")
REQUESTS = 100
WARMUP = 5
RESULTS = BASE / "results.json"

APPS = [
    {"name": "flask", "cmd": [VENV_PY, str(BASE / "flask_app.py")], "port": 5001},
    {"name": "fastapi", "cmd": [VENV_PY, str(BASE / "fastapi_app.py")], "port": 8001},
]


def get(url, timeout=10):
    with urllib.request.urlopen(url, timeout=timeout) as response:
        return response.status, response.read()


def wait_ready(port, timeout=60):
    """Wait for the first successful response; return seconds or None."""
    url = f"http://127.0.0.1:{port}/api/items"
    start = time.perf_counter()
    while time.perf_counter() - start < timeout:
        try:
            status, _ = get(url, timeout=1)
            if status == 200:
                return time.perf_counter() - start
        except Exception:
            pass
        time.sleep(0.05)
    return None


def rss_kb(pid):
    try:
        for line in Path(f"/proc/{pid}/status").read_text().splitlines():
            if line.startswith("VmRSS:"):
                return int(line.split()[1])
    except OSError:
        pass
    return None


def bench_app(app):
    print(f"=== {app['name']} ===", flush=True)
    process = subprocess.Popen(app["cmd"], cwd=str(BASE),
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        startup = wait_ready(app["port"])
        if startup is None:
            return {"name": app["name"], "error": "did not become ready"}

        base = f"http://127.0.0.1:{app['port']}"
        for _ in range(WARMUP):
            get(base + "/")
            get(base + "/api/items")

        result = {"name": app["name"], "startup_s": round(startup, 3)}
        for label, path in (("html", "/"), ("json", "/api/items")):
            latencies = []
            for _ in range(REQUESTS):
                t0 = time.perf_counter()
                status, body = get(base + path)
                latencies.append((time.perf_counter() - t0) * 1000.0)
                if status != 200:
                    result.setdefault("errors", []).append(f"{path}: HTTP {status}")
            result[label] = {
                "requests": REQUESTS,
                "avg_ms": round(statistics.mean(latencies), 2),
                "median_ms": round(statistics.median(latencies), 2),
                "min_ms": round(min(latencies), 2),
                "max_ms": round(max(latencies), 2),
                "bytes": len(body),
            }
        result["rss_kb"] = rss_kb(process.pid)
        return result
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()


def main():
    results = []
    for app in APPS:
        results.append(bench_app(app))
    print(json.dumps(results, indent=2, ensure_ascii=False), flush=True)
    RESULTS.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"saved -> {RESULTS}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
