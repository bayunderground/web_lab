#!/usr/bin/env python3
"""Avito search parse with human-in-the-loop challenge recovery (alpha).

Browser lifecycle (CLAUDE.md 6.4-6.6, 16): the headed Firefox on the persistent
profile ~/browser-data/profiles/avito is owned by a detached WORKER process
(own session, survives OpenCode restarts). The worker never closes the browser
after a task; shutdown is an explicit operation (`--stop`). Parse runs are
jobs in a small file queue; one job at a time per profile. A run reuses an
already-running worker, so short-lived session cookies (e.g. the Avito
clearance) survive between runs.

If Avito serves a block/challenge page (HTTP 429 + hCaptcha firewall), the job
PAUSES: the user completes the challenge in the same window over VNC
(CLAUDE.md section 7.1). Extraction continues in the same browser session.
Pause state is kept in ~/browser-data/data/avito-jobs/worker-state.json, not
only in memory (CLAUDE.md 7.2).

Output (outside Git, test data):
  ~/browser-data/data/avito-search.jsonl            one row per listing
  ~/browser-data/logs/avito-search-requests.jsonl   request log (URL/status only)

Usage:
  ~/.venvs/web-lab-playwright/bin/python parsing/run_avito_search.py \
      [--pages N] [--max-wait SECONDS] [--auto-close] \
      [--url URL] [--out PATH] [--status] [--stop]

  --pages N      number of result pages to parse (default 1). Pagination
                 follows the site's own page links; if a next-page link is
                 missing the run stops and reports incomplete pagination.
  --max-wait     seconds to wait for the user on a challenge page
                 (default 600). Keep it small to fail fast instead of
                 leaving a challenge window on screen.
  --auto-close   close the browser and the worker after this job. Default:
                 the browser stays open (CLAUDE.md 6.6).
  --url URL      test hook: parse a different search URL (e.g. the local mock
                 page tests/browser/mock_avito_search.html). Default: Avito.
  --out PATH     test hook: write rows elsewhere (the request log follows).
  --status       show worker/browser state and the last result.
  --stop         explicit shutdown: close the browser and the worker. Also
                 aborts a human wait in progress (the job fails with "stop
                 requested during challenge wait").

Exit code 0 = data extracted and validated, 1 = failed or human wait timed out.

Rules honored: one navigation per page, no challenge solving by the agent, no
cookie or storage clearing, no HTML saved, schema fields only (CLAUDE.md 7, 8.5).

Output schema (v0, confirmed 2026-12-01):
  title            source text of the listing title
  price_raw        source text of the price block
  price_value      normalized integer amount (first amount in price_raw)
  price_note       remainder of price_raw after the first amount
                   (e.g. "от 35 723 ₽ в месяц" credit text, "от" prefix)
  href             source link (relative, includes tracking params)
  page             result page number
  source_url, final_url, fetched_at, http_status   extraction metadata
"""
import json
import os
import re
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

os.environ.setdefault("DISPLAY", ":0")
os.environ.setdefault("XAUTHORITY", str(Path.home() / ".Xauthority"))

from playwright.sync_api import sync_playwright  # noqa: E402

PROFILE = str(Path.home() / "browser-data/profiles/avito")
SEARCH_URL = "https://www.avito.ru/all/avtomobili?cd=1"
DATA_OUT = Path.home() / "browser-data/data/avito-search.jsonl"
REQ_LOG = Path.home() / "browser-data/logs/avito-search-requests.jsonl"
JOBS_DIR = Path.home() / "browser-data/data/avito-jobs"
STATE_FILE = JOBS_DIR / "worker-state.json"
WORKER_LOG = Path.home() / "browser-data/logs/avito-worker.log"

MAX_CARDS = 50
WAIT_FOR_HUMAN_S = 600      # give the user 10 minutes over VNC
POLL_INTERVAL_S = 5
BLOCK_MARKERS = ("Доступ ограничен", "проверка безопасности", "firewallCaptcha")

ITEMS_JS = """
(maxCards) => {
  const cards = Array.from(document.querySelectorAll('[data-marker="item"]')).slice(0, maxCards);
  return cards.map(el => {
    const a = el.querySelector('a[href]');
    const title = el.querySelector('[data-marker="item-title"], [itemprop="name"], h3');
    const price = el.querySelector('[data-marker="item-price"]');
    return {
      title: ((title ? title.innerText : (a ? a.innerText : '')) || '').trim().slice(0, 200),
      price: price ? price.innerText.trim() : null,
      href: a ? a.getAttribute('href') : null,
    };
  });
}
"""


PAGINATION_JS = """
(wantPage) => {
  const re = new RegExp('[?&]p=' + wantPage + '(&|$)');
  const hit = Array.from(document.querySelectorAll('a[href]'))
    .map(a => a.getAttribute('href'))
    .find(h => h && re.test(h));
  return hit ? new URL(hit, location.origin).href : null;
}
"""

PRICE_RE = re.compile(r"([\d\u00a0\u202f ]+)\s*₽")


# ---------------------------------------------------------------- extraction

def normalize_price(raw):
    """Return (price_value, price_note) from the source price text."""
    if not raw:
        return None, None
    m = PRICE_RE.search(raw)
    if not m:
        return None, raw.strip() or None
    digits = re.sub(r"\D", "", m.group(1))
    value = int(digits) if digits else None
    note = re.sub(r"\s+", " ", raw.replace(m.group(0), "", 1)).strip() or None
    return value, note


def is_blocked(html):
    return any(marker in html for marker in BLOCK_MARKERS)


def wait_for_human(page, timeout_s, should_stop=None):
    """Watch the page (local DOM reads only) until the challenge is cleared.

    Returns "cleared", "timeout" or "stopped" (shutdown requested while
    waiting, see --stop).
    """
    print(f"PAUSED: a challenge page is showing. Complete it in the Firefox "
          f"window over VNC. Waiting up to {timeout_s} s...",
          flush=True)
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if should_stop is not None and should_stop():
            print("shutdown requested while waiting for the human; "
                  "aborting the job", flush=True)
            return "stopped"
        time.sleep(POLL_INTERVAL_S)
        try:
            if not is_blocked(page.content()):
                print("challenge cleared, continuing", flush=True)
                return "cleared"
        except Exception as exc:
            print("page read failed while waiting:", exc, flush=True)
            return "timeout"
    return "timeout"


# ------------------------------------------------------------- small helpers

def _now():
    return datetime.now(timezone.utc).isoformat()


def _write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def _read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def pid_alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def worker_pid():
    """PID of the live worker holding the profile, or None."""
    if not STATE_FILE.exists():
        return None
    try:
        pid = _read_json(STATE_FILE).get("holder_pid")
    except Exception:
        return None
    if not pid or not pid_alive(pid):
        return None
    try:
        cmdline = Path(f"/proc/{pid}/cmdline").read_bytes()
    except OSError:
        return None
    return pid if b"--worker" in cmdline else None


def firefox_pids():
    """PIDs of Firefox processes holding the avito profile (never this process)."""
    out = subprocess.run(["pgrep", "-f", "profiles/avito"],
                         capture_output=True, text=True).stdout.split()
    me = os.getpid()
    return sorted(int(p) for p in out if int(p) != me)


def _set_phase(phase, current_job=None):
    state = _read_json(STATE_FILE) if STATE_FILE.exists() else {}
    state["phase"] = phase
    if current_job is not None:
        state["current_job"] = {**current_job, "phase": phase, "updated_at": _now()}
    _write_json(STATE_FILE, state)


def _write_request_log(request_log, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for entry in request_log:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")


# --------------------------------------------------------------- worker side

def run_job(page, job, request_log, should_stop=None):
    """Run one parse job on the worker's page. Returns a result dict."""
    out_path = Path(job["out"])
    req_path = Path(job["req_log"])
    pages = job["pages"]
    max_wait = job["max_wait"]
    fetched_at = _now()
    out_rows, page_meta = [], []
    current_url = job["url"]
    html = ""

    for page_no in range(1, pages + 1):
        _set_phase("navigating", {"id": job["id"], "page": page_no, "url": current_url})
        response = page.goto(current_url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(3000)
        status = response.status if response else None
        blocked = is_blocked(page.content())

        if blocked:
            _set_phase("waiting_for_human",
                       {"id": job["id"], "page": page_no, "url": page.url})
            outcome = wait_for_human(page, max_wait, should_stop)
            if outcome != "cleared":
                _write_request_log(request_log, req_path)
                error = ("stop requested during challenge wait"
                         if outcome == "stopped"
                         else "challenge not cleared in time")
                return {"exit_code": 1, "error": error,
                        "job": job, "pages": page_meta, "rows": len(out_rows),
                        "finished_at": _now()}
            page.wait_for_timeout(2000)

        html = page.content()
        rows = page.evaluate(ITEMS_JS, MAX_CARDS)
        final_url = page.url
        for r in rows:
            value, note = normalize_price(r.get("price"))
            out_rows.append({**r, "price_value": value, "price_note": note,
                             "page": page_no, "source_url": job["url"],
                             "final_url": final_url, "fetched_at": fetched_at,
                             "http_status": status})
        page_meta.append({"page": page_no, "status": status,
                          "url": final_url, "cards": len(rows)})

        if page_no < pages:
            next_url = page.evaluate(PAGINATION_JS, page_no + 1)
            if not next_url:
                print(f"pagination: no link for page {page_no + 1}, stopping",
                      flush=True)
                break
            current_url = next_url

    duplicate_hrefs = len(out_rows) - len({r["href"] for r in out_rows})
    checks = {
        # HTTP status is recorded per row but is not the success criterion:
        # Avito may deliver the real page after a self-resolving security check
        # (observed: initial document 439, full content, 50 cards).
        "not_blocked": not is_blocked(html),
        "cards_found": len(out_rows) > 0,
        "pagination_complete": len(page_meta) == pages,
        "cards_per_page": all(m["cards"] > 0 for m in page_meta),
        "titles_present": all(r["title"] for r in out_rows),
        "prices_present": all(r["price"] for r in out_rows),
        "hrefs_present": all(r["href"] for r in out_rows),
        "hrefs_unique": duplicate_hrefs == 0,
        "prices_normalized": all(r["price_value"] is not None for r in out_rows),
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        for r in out_rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    _write_request_log(request_log, req_path)

    passed = all(checks.values())
    return {"exit_code": 0 if passed else 1, "error": None, "job": job,
            "pages": page_meta, "rows": len(out_rows), "out": str(out_path),
            "checks": checks, "duplicate_hrefs": duplicate_hrefs,
            "request_log_events": len(request_log), "req_log": str(req_path),
            "finished_at": _now()}


def worker_main():
    """Own the browser; execute queued jobs; never close the browser per job."""
    stop = {"flag": False}

    def on_term(signum, frame):
        stop["flag"] = True

    signal.signal(signal.SIGTERM, on_term)
    signal.signal(signal.SIGINT, on_term)

    JOBS_DIR.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        try:
            ctx = p.firefox.launch_persistent_context(PROFILE, headless=False)
        except Exception as exc:
            print("worker could not open the profile:", exc, flush=True)
            return 1
        os.chmod(PROFILE, 0o700)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        request_log = []

        def on_request(req):
            request_log.append({"time": _now(), "event": "request",
                                "method": req.method, "url": req.url,
                                "resource_type": req.resource_type})

        def on_response(resp):
            request_log.append({"time": _now(), "event": "response",
                                "status": resp.status, "url": resp.url})

        page.on("request", on_request)
        page.on("response", on_response)

        _write_json(STATE_FILE, {
            "holder_pid": os.getpid(), "profile": PROFILE, "started_at": _now(),
            "firefox_pids": firefox_pids(), "phase": "idle",
            "current_job": None, "last_result": None,
        })
        print(f"worker pid {os.getpid()}, firefox pids {firefox_pids()}", flush=True)
        print("idle; jobs come from *.job.json, SIGTERM = explicit shutdown",
              flush=True)

        while not stop["flag"]:
            job_files = sorted(JOBS_DIR.glob("*.job.json"))
            if not job_files:
                if not ctx.pages:
                    print("browser window closed by hand; worker exit", flush=True)
                    break
                time.sleep(0.5)
                continue

            job_file = job_files[0]
            job = _read_json(job_file)
            print(f"job {job['id']}: {job['pages']} page(s) from {job['url']}",
                  flush=True)
            request_log.clear()
            try:
                result = run_job(page, job, request_log, lambda: stop["flag"])
            except Exception as exc:
                result = {"exit_code": 1, "error": str(exc), "job": job,
                          "pages": [], "rows": 0, "finished_at": _now()}
            _write_json(JOBS_DIR / f"{job['id']}.result.json", result)
            job_file.unlink()
            state = _read_json(STATE_FILE)
            state["phase"] = "idle"
            state["current_job"] = None
            state["last_result"] = {"id": job["id"],
                                    "exit_code": result["exit_code"],
                                    "finished_at": result["finished_at"]}
            _write_json(STATE_FILE, state)
            print(f"job {job['id']} done, exit code {result['exit_code']}",
                  flush=True)

            if job.get("auto_close"):
                print("--auto-close: shutting down after this job", flush=True)
                break

        try:
            ctx.close()
        except Exception:
            pass

    if STATE_FILE.exists():
        try:
            if _read_json(STATE_FILE).get("holder_pid") == os.getpid():
                STATE_FILE.unlink()
        except Exception:
            pass
    print("worker exit: browser closed explicitly", flush=True)
    return 0


# --------------------------------------------------------------- client side

def spawn_worker():
    WORKER_LOG.parent.mkdir(parents=True, exist_ok=True)
    log = WORKER_LOG.open("a", encoding="utf-8")
    subprocess.Popen([sys.executable, os.path.abspath(__file__), "--worker"],
                     start_new_session=True, stdout=log,
                     stderr=subprocess.STDOUT)
    for _ in range(60):
        time.sleep(0.5)
        pid = worker_pid()
        if pid:
            return pid
    raise RuntimeError(f"worker did not start; see {WORKER_LOG}")


def _print_result(result):
    for m in result.get("pages", []):
        print(f"page {m['page']}: status {m['status']}, {m['cards']} cards, {m['url']}")
    job = result.get("job", {})
    print("rows:", result.get("rows"), "->", job.get("out"))
    if result.get("error"):
        print("error:", result["error"])
    if result.get("duplicate_hrefs"):
        print("duplicate hrefs across pages:", result["duplicate_hrefs"])
    for name, ok in (result.get("checks") or {}).items():
        print(f"  {name}: {'ok' if ok else 'FAIL'}")
    if result.get("req_log"):
        print("request log:", result.get("request_log_events"), "events ->",
              result["req_log"])
    print("RESULT:", "PASS" if result.get("exit_code") == 0 else "FAIL")


def monitor(job):
    """Wait for a job result while streaming phase changes. Returns exit code."""
    result_path = JOBS_DIR / f"{job['id']}.result.json"
    last_phase = None
    while True:
        if result_path.exists():
            result = _read_json(result_path)
            _print_result(result)
            return result.get("exit_code", 1)
        state = _read_json(STATE_FILE) if STATE_FILE.exists() else {}
        current = state.get("current_job") or {}
        if current.get("id") == job["id"] and current.get("phase") != last_phase:
            last_phase = current.get("phase")
            if last_phase == "waiting_for_human":
                print("PAUSED: a challenge page is showing. Complete it in the "
                      "Firefox window over VNC.", flush=True)
            elif last_phase:
                print(f"phase: {last_phase}", flush=True)
        if not worker_pid():
            print("RESULT: FAIL (worker is gone and wrote no result)", flush=True)
            return 1
        time.sleep(1)


def cmd_run(opts):
    pid = worker_pid()
    if pid:
        print(f"reusing worker pid {pid} (browser stays open between runs)")
    else:
        held = firefox_pids()
        if held:
            print(f"REFUSED: Firefox pids {held} already hold {PROFILE} "
                  f"(one Firefox per profile, ever)")
            return 1
        pid = spawn_worker()
        print(f"worker started, pid {pid}")
    job = {"id": datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
           "url": opts["url"], "pages": opts["pages"],
           "max_wait": opts["max_wait"], "auto_close": opts["auto_close"],
           "out": str(opts["out"]), "req_log": str(opts["req_log"]),
           "created_at": _now()}
    _write_json(JOBS_DIR / f"{job['id']}.job.json", job)
    print(f"job {job['id']} queued: {job['pages']} page(s) from {job['url']}")
    return monitor(job)


def cmd_status():
    pid = worker_pid()
    if not pid:
        print("no worker running")
        if STATE_FILE.exists():
            print("stale state file:", STATE_FILE)
        return 0
    state = _read_json(STATE_FILE)
    print(f"worker pid {pid}: alive since {state.get('started_at')}")
    print("firefox pids at start:", state.get("firefox_pids"),
          "| now:", firefox_pids())
    print("phase:", state.get("phase"))
    current = state.get("current_job")
    if current:
        print("current job:", current)
    last = state.get("last_result")
    if last:
        print("last result:", last)
    return 0


def cmd_stop():
    pid = worker_pid()
    if not pid:
        print("no worker running")
        return 0
    try:
        state = _read_json(STATE_FILE)
    except Exception:
        state = {}
    if (state.get("current_job") or {}).get("phase") == "waiting_for_human":
        print("note: the worker is waiting for a human on a challenge page; "
              "this stop aborts that wait")
    os.kill(pid, signal.SIGTERM)
    for _ in range(60):
        time.sleep(0.5)
        if not pid_alive(pid):
            break
    leftover = firefox_pids()
    if pid_alive(pid) or leftover:
        print(f"stop requested, shutdown NOT complete yet: worker pid {pid} "
              f"{'alive' if pid_alive(pid) else 'gone'}, "
              f"firefox pids left: {leftover or 'none'}")
        return 1
    print("worker stopped; firefox pids left: none")
    return 0


# ----------------------------------------------------------------------- CLI

def parse_args(argv):
    opts = {"mode": "run", "pages": 1, "max_wait": WAIT_FOR_HUMAN_S,
            "auto_close": False, "url": SEARCH_URL, "out": None}
    args = list(argv)
    while args:
        a = args.pop(0)
        if a == "--worker":
            opts["mode"] = "worker"
        elif a == "--status":
            opts["mode"] = "status"
        elif a == "--stop":
            opts["mode"] = "stop"
        elif a == "--auto-close":
            opts["auto_close"] = True
        elif a == "--pages":
            opts["pages"] = max(1, int(args.pop(0)))
        elif a == "--max-wait":
            opts["max_wait"] = int(args.pop(0))
        elif a == "--url":
            opts["url"] = args.pop(0)
        elif a == "--out":
            opts["out"] = Path(args.pop(0)).expanduser()
        else:
            raise SystemExit(f"unknown argument: {a}")
    if opts["out"] is None:
        opts["out"] = DATA_OUT
    opts["req_log"] = (REQ_LOG if opts["out"] == DATA_OUT
                       else opts["out"].with_name(opts["out"].stem + ".requests.jsonl"))
    return opts


def main():
    opts = parse_args(sys.argv[1:])
    if opts["mode"] == "worker":
        return worker_main()
    if opts["mode"] == "status":
        return cmd_status()
    if opts["mode"] == "stop":
        return cmd_stop()
    return cmd_run(opts)


if __name__ == "__main__":
    sys.exit(main())
