#!/usr/bin/env python3
"""PHASE 3 check: worker reliability - repeated runs, partial failures,
duplicate detection over time.

Runs ON the Raspberry Pi. Parts 1-2 use only the local mock page
(tests/browser/mock_avito_search.html) and the worker's file job queue: no
external network requests. Part 3 compares outputs of earlier parse runs.

Modes:
  default   (1) repeated mock runs through the worker: every run must PASS
            with 6 rows, one browser session throughout.
            (2) partial failure: a broken job (file:// URL that does not
            exist) must end in RESULT: FAIL (exit 1) and the next queued job
            must still PASS with the worker alive.
  --compare A.jsonl B.jsonl [C.jsonl ...]
            (3) duplicate detection over time: canonical-href overlap between
            parse runs of the same search (query strings are stripped: raw
            hrefs carry a per-run ?context= token and are not comparable).
            In-run duplicate or missing hrefs = FAIL; cross-run overlap is
            reported (same ads still active).

Exit code 0 = PASS, 1 = FAIL. Output files are kept under
~/browser-data/data/ (deletion needs user approval).

Run on the Pi:
    ~/.venvs/web-lab-playwright/bin/python tests/browser/worker_reliability_test.py
    ~/.venvs/web-lab-playwright/bin/python tests/browser/worker_reliability_test.py --compare A.jsonl B.jsonl
"""
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

PY = str(Path.home() / ".venvs/web-lab-playwright/bin/python")
REPO = Path("/home/bliss/web_lab")
RUNNER = REPO / "parsing/run_avito_search.py"
MOCK = REPO / "tests/browser/mock_avito_search.html"
DATA = Path.home() / "browser-data/data"
MOCK_RUNS = 5
MOCK_ROWS = 6

results = []


def run_cmd(args, timeout=240):
    env = {**os.environ, "DISPLAY": ":0"}
    try:
        proc = subprocess.run(args, capture_output=True, text=True, env=env,
                              timeout=timeout)
        return proc.returncode, proc.stdout, proc.stderr
    except subprocess.TimeoutExpired:
        return 124, "", f"timeout after {timeout}s"


def parse_job(url, out_path):
    """Queue one job on the worker and wait for its result."""
    return run_cmd([PY, str(RUNNER), "--url", url, "--out", str(out_path)])


def worker_status():
    rc, out, err = run_cmd([PY, str(RUNNER), "--status"], timeout=30)
    return out


def rows_in_stdout(out):
    m = re.search(r"rows: (\d+)", out)
    return int(m.group(1)) if m else None


def record(name, ok, detail=""):
    results.append((name, "PASS" if ok else "FAIL", detail))
    print(f"{name}: {'PASS' if ok else 'FAIL'}" + (f" - {detail}" if detail else ""),
          flush=True)


def part_repeated_mock_runs():
    ts = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    oks = 0
    for i in range(1, MOCK_RUNS + 1):
        out_path = DATA / f"ph3-mock-run{i}-{ts}.jsonl"
        rc, out, err = parse_job(f"file://{MOCK}", out_path)
        ok = rc == 0 and "RESULT: PASS" in out and rows_in_stdout(out) == MOCK_ROWS
        oks += ok
        print(f"  mock run {i}/{MOCK_RUNS}: {'PASS' if ok else 'FAIL'} "
              f"rc={rc} rows={rows_in_stdout(out)}", flush=True)
    record(f"1) repeated mock runs ({MOCK_RUNS}x)", oks == MOCK_RUNS,
           f"{oks}/{MOCK_RUNS} passed")


def part_partial_failure():
    ts = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    bad_out = DATA / f"ph3-bad-job-{ts}.jsonl"
    rc, out, err = parse_job("file:///nonexistent/ph3-does-not-exist.html", bad_out)
    bad_ok = rc == 1 and "RESULT: FAIL" in out
    record("2a) broken job fails loudly", bad_ok,
           f"rc={rc}" + ("" if bad_ok else f" {(err or out)[:120]}"))

    good_out = DATA / f"ph3-after-failure-{ts}.jsonl"
    rc, out, err = parse_job(f"file://{MOCK}", good_out)
    good_ok = rc == 0 and "RESULT: PASS" in out and rows_in_stdout(out) == MOCK_ROWS
    record("2b) worker continues after a failed job", good_ok,
           f"rc={rc} rows={rows_in_stdout(out)}")


def canon(h):
    """Canonical item URL. Avito hrefs carry a per-run ?context= token, so raw
    hrefs are not comparable across runs (verified 2026-12-01); the same
    listing yields different raw hrefs in different runs."""
    return h.split("?")[0] if h else h


def part_compare(paths):
    runs = []
    for p in paths:
        rows = [json.loads(line) for line in Path(p).read_text().splitlines()
                if line.strip()]
        hrefs = [canon(r.get("href")) for r in rows]
        runs.append((Path(p).name, hrefs))

    ok = True
    for name, hrefs in runs:
        dup = len(hrefs) - len(set(hrefs))
        missing = sum(1 for h in hrefs if not h)
        print(f"  {name}: {len(hrefs)} rows, {dup} in-run duplicate canonical "
              f"hrefs, {missing} rows without href", flush=True)
        if dup or missing:
            ok = False
    for i in range(len(runs)):
        for j in range(i + 1, len(runs)):
            a, b = set(runs[i][1]), set(runs[j][1])
            print(f"  {runs[i][0]} vs {runs[j][0]} (canonical hrefs): "
                  f"shared={len(a & b)} only_first={len(a - b)} "
                  f"only_second={len(b - a)}", flush=True)
    record("3) duplicate detection over time", ok,
           "in-run canonical hrefs clean" if ok
           else "in-run duplicates or missing hrefs")


def main():
    args = sys.argv[1:]
    if args and args[0] == "--compare":
        if len(args) < 3:
            print("usage: worker_reliability_test.py --compare A.jsonl "
                  "B.jsonl [C.jsonl ...]")
            return 1
        part_compare(args[1:])
    else:
        status_before = worker_status()
        part_repeated_mock_runs()
        part_partial_failure()
        status_after = worker_status()
        pids_before = re.findall(r"now: \[([^\]]*)\]", status_before)
        pids_after = re.findall(r"now: \[([^\]]*)\]", status_after)
        record("worker healthy, same browser session throughout",
               "worker pid" in status_after and pids_before == pids_after
               and bool(pids_after and pids_after[0]),
               f"firefox pids before={pids_before} after={pids_after}")

    print()
    for name, st, detail in results:
        print(f"  {st:4} {name}" + (f" - {detail}" if detail else ""))
    failed = [r for r in results if r[1] == "FAIL"]
    print("RESULT:", "FAIL" if failed else "PASS")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
