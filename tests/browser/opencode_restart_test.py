#!/usr/bin/env python3
"""OpenCode-restart recovery test (Phase 1).

Proves CLAUDE.md section 16 "browser state survives OpenCode restarts" for a
browser that is detached from the OpenCode process tree. This is also the
smallest seed of the future browser service (CLAUDE.md 6.4): the browser is
independent of the AI agent's lifecycle.

The holder process:
  - launches headed Playwright Firefox with the test profile
    ~/browser-data/profiles/dev-lifecycle (NOT the avito profile),
  - opens a page from a built-in local HTTP server (no external requests),
  - sets a session cookie and a localStorage marker in that page,
  - keeps the browser open and waits,
  - on SIGUSR1 writes a state snapshot (cookie, localStorage, title, Firefox
    PIDs) to ~/browser-data/data/opencode-restart-test-snapshot.json,
  - on SIGTERM/SIGINT closes the browser explicitly (shutdown is an explicit
    operation, CLAUDE.md 6.6).

Usage:
  # start detached (own session, survives OpenCode):
  setsid nohup ~/.venvs/web-lab-playwright/bin/python \
      tests/browser/opencode_restart_test.py start \
      > ~/browser-data/logs/opencode-restart-test.log 2>&1 &

  ~/.venvs/web-lab-playwright/bin/python \
      tests/browser/opencode_restart_test.py probe    # signal + snapshot
  ~/.venvs/web-lab-playwright/bin/python \
      tests/browser/opencode_restart_test.py status   # pid/process checks
  ~/.venvs/web-lab-playwright/bin/python \
      tests/browser/opencode_restart_test.py stop     # SIGTERM = explicit shutdown

Test procedure:
  1. start + probe  -> "before" snapshot (cookie + localStorage marker present)
  2. restart OpenCode
  3. status + probe -> Firefox PID unchanged and markers still present = PASS
"""
import json
import os
import signal
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

os.environ.setdefault("DISPLAY", ":0")
os.environ.setdefault("XAUTHORITY", str(Path.home() / ".Xauthority"))

PROFILE = Path.home() / "browser-data/profiles/dev-lifecycle"
DATA_DIR = Path.home() / "browser-data/data"
LOG_DIR = Path.home() / "browser-data/logs"
STATE_FILE = DATA_DIR / "opencode-restart-test-state.json"
SNAPSHOT_FILE = DATA_DIR / "opencode-restart-test-snapshot.json"

COOKIE_NAME = "wl_restart_test"
COOKIE_VALUE = "session-alive"
LS_KEY = "wl_restart_test"
LS_VALUE = "alive"

PAGE_HTML = """<!doctype html>
<html><head><meta charset="utf-8"><title>Web Lab restart test</title></head>
<body><h1>Web Lab restart test page</h1></body></html>"""

PROBE_JS = """
() => {
  const ls = {};
  for (let i = 0; i < localStorage.length; i++) {
    const k = localStorage.key(i);
    ls[k] = localStorage.getItem(k);
  }
  return { cookies: document.cookie, localStorage: ls,
           title: document.title, url: location.href };
}
"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = PAGE_HTML.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass  # keep the log small (microSD, CLAUDE.md 4.5)


def _now():
    return datetime.now(timezone.utc).isoformat()


def _write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def firefox_pids():
    """PIDs of Firefox processes using the test profile (never the holder itself)."""
    out = subprocess.run(["pgrep", "-f", f"profiles/{PROFILE.name}"],
                         capture_output=True, text=True).stdout.split()
    me = os.getpid()
    return sorted(int(p) for p in out if int(p) != me)


def pid_alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def cmd_start():
    from playwright.sync_api import sync_playwright

    stop = {"flag": False}
    probe = {"flag": False}

    def on_term(signum, frame):
        stop["flag"] = True

    def on_usr1(signum, frame):
        probe["flag"] = True

    signal.signal(signal.SIGTERM, on_term)
    signal.signal(signal.SIGINT, on_term)
    signal.signal(signal.SIGUSR1, on_usr1)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{port}/"

    with sync_playwright() as p:
        ctx = p.firefox.launch_persistent_context(str(PROFILE), headless=False)
        os.chmod(PROFILE, 0o700)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=30000)
        page.evaluate(
            """([ck, cv, lk, lv]) => {
                document.cookie = ck + '=' + cv;  // no expiry = session cookie
                localStorage.setItem(lk, lv);
            }""",
            [COOKIE_NAME, COOKIE_VALUE, LS_KEY, LS_VALUE],
        )
        _write(STATE_FILE, {
            "started_at": _now(),
            "holder_pid": os.getpid(),
            "profile": str(PROFILE),
            "url": url,
            "firefox_pids": firefox_pids(),
        })
        print(f"holder pid {os.getpid()}, firefox pids {firefox_pids()}, url {url}",
              flush=True)
        print("waiting; SIGUSR1 = snapshot, SIGTERM = explicit shutdown", flush=True)

        while not stop["flag"]:
            time.sleep(0.5)
            if probe["flag"]:
                probe["flag"] = False
                snap = page.evaluate(PROBE_JS)
                _write(SNAPSHOT_FILE, {
                    "probed_at": _now(),
                    "holder_pid": os.getpid(),
                    "firefox_pids": firefox_pids(),
                    **snap,
                })
                print(f"snapshot written at {_now()}", flush=True)

        ctx.close()
    print("browser closed explicitly", flush=True)


def cmd_probe():
    if not STATE_FILE.exists():
        print("no state file; holder not started")
        return 1
    state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    pid = state["holder_pid"]
    if not pid_alive(pid):
        print(f"holder pid {pid} is NOT running")
        return 1
    before = SNAPSHOT_FILE.stat().st_mtime if SNAPSHOT_FILE.exists() else 0
    os.kill(pid, signal.SIGUSR1)
    for _ in range(20):
        time.sleep(0.5)
        if SNAPSHOT_FILE.exists() and SNAPSHOT_FILE.stat().st_mtime > before:
            print(SNAPSHOT_FILE.read_text(encoding="utf-8"))
            return 0
    print("no snapshot appeared within 10 s")
    return 1


def cmd_status():
    ok = True
    if not STATE_FILE.exists():
        print("no state file; holder not started")
        return 1
    state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    holder_alive = pid_alive(state["holder_pid"])
    print(f"holder pid {state['holder_pid']}: {'alive' if holder_alive else 'DEAD'}")
    ok &= holder_alive
    expected = state.get("firefox_pids", [])
    current = firefox_pids()
    print(f"firefox pids at start: {expected}")
    print(f"firefox pids now:      {current}")
    same = bool(expected) and set(expected) == set(current)
    print(f"same firefox process(es): {'yes' if same else 'NO'}")
    ok &= same
    if SNAPSHOT_FILE.exists():
        snap = json.loads(SNAPSHOT_FILE.read_text(encoding="utf-8"))
        cookie_ok = COOKIE_NAME + "=" + COOKIE_VALUE in snap.get("cookies", "")
        ls_ok = snap.get("localStorage", {}).get(LS_KEY) == LS_VALUE
        print(f"last snapshot {snap.get('probed_at')}: "
              f"cookie {'ok' if cookie_ok else 'MISSING'}, "
              f"localStorage {'ok' if ls_ok else 'MISSING'}")
    print("RESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def cmd_stop():
    if not STATE_FILE.exists():
        print("no state file; holder not started")
        return 1
    pid = json.loads(STATE_FILE.read_text(encoding="utf-8"))["holder_pid"]
    if not pid_alive(pid):
        print(f"holder pid {pid} already stopped")
        return 0
    os.kill(pid, signal.SIGTERM)
    for _ in range(20):
        time.sleep(0.5)
        if not pid_alive(pid):
            print("holder stopped, browser closed explicitly")
            return 0
    print("holder did not stop within 10 s")
    return 1


if __name__ == "__main__":
    commands = {"start": cmd_start, "probe": cmd_probe,
                "status": cmd_status, "stop": cmd_stop}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        print(__doc__)
        sys.exit(2)
    sys.exit(commands[sys.argv[1]]() or 0)
