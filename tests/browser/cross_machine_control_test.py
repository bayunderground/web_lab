#!/usr/bin/env python3
"""PHASE 2 check: browser control from both machines without profile conflicts.

Runs ON the Raspberry Pi (orchestrator). Exercises control paths in both
directions over SSH (BatchMode key auth, pi5home <-> dell):

(a) queue control from the PC: a mock parse job submitted to the Pi's browser
    worker, originated from the PC (ssh dell -> ssh pi5home), runs and
    extracts 6 rows from the local mock page.
(b1) profile lock from the PC: the throwaway-profile lock test run on the Pi,
    triggered from the PC (second open refused while held).
(b2) the real avito profile while the worker's Firefox holds it: a direct
    open from a PC-originated session must be refused ("already running").
    Skipped (reported as SKIP) when no worker holds the profile.
(c) PC-local independence: the PC runs its own throwaway-profile browser
    concurrently with (a) - no conflict with the Pi's worker.

No external network requests: local file:// mock page + SSH between the two
machines. Exit code 0 = PASS, 1 = FAIL. SKIP does not fail the run.
Test output: ~/browser-data/data/ph2-cross-machine-<ts>.jsonl (kept; delete
only with user approval).

Run on the Pi:
    ~/.venvs/web-lab-playwright/bin/python tests/browser/cross_machine_control_test.py
"""
import re
import shlex
import subprocess
import sys
import threading
import time
from pathlib import Path

PI = "bliss@pi5home"
PC = "bliss@dell"
PI_PY = str(Path.home() / ".venvs/web-lab-playwright/bin/python")
REPO = Path("/home/bliss/web_lab")
RUNNER = REPO / "parsing/run_avito_search.py"
MOCK = REPO / "tests/browser/mock_avito_search.html"
AVITO_PROFILE = Path.home() / "browser-data/profiles/avito"

SSH = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10"]

PC_SNIPPET = """\
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
parent = Path("/tmp/opencode")
parent.mkdir(exist_ok=True)
workdir = Path(tempfile.mkdtemp(prefix="ph2-pc-local-", dir=parent))
with sync_playwright() as p:
    ctx = p.firefox.launch_persistent_context(str(workdir / "profile"),
                                              headless=True, timeout=30000)
    page = ctx.new_page()
    page.set_content("<title>ph2-pc-local</title><h1>pc-local</h1>")
    assert page.title() == "ph2-pc-local"
    ctx.close()
print("pc-local: ok")
"""

B2_SNIPPET = """\
from playwright.sync_api import sync_playwright
profile = {profile!r}
try:
    with sync_playwright() as p:
        ctx = p.firefox.launch_persistent_context(profile, headless=True,
                                                  timeout=20000)
        ctx.close()
    print("ph2-b2: OPENED (lock NOT enforced)")
except Exception as exc:
    msg = str(exc)
    if "already running" in msg:
        print("ph2-b2: refused (already running)")
    else:
        print("ph2-b2: other-error", msg[:200])
"""

results = []


def run(cmd, input_text=None, timeout=180):
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True,
                              input=input_text, timeout=timeout)
        return proc.returncode, proc.stdout, proc.stderr
    except subprocess.TimeoutExpired:
        return 124, "", f"timeout after {timeout}s"


def from_pc(inner_cmd, timeout=180):
    """Run inner_cmd on the Pi, originated from the PC (pi5home -> dell -> pi5home)."""
    hop = f"ssh -o BatchMode=yes -o ConnectTimeout=10 {PI} {shlex.quote(inner_cmd)}"
    return run(SSH + [PC, hop], timeout=timeout)


def worker_status():
    rc, out, err = run([PI_PY, str(RUNNER), "--status"], timeout=30)
    return out


def record(name, ok, detail=""):
    results.append((name, "PASS" if ok else "FAIL", detail))
    print(f"{name}: {'PASS' if ok else 'FAIL'}" + (f" - {detail}" if detail else ""),
          flush=True)


def record_skip(name, detail):
    results.append((name, "SKIP", detail))
    print(f"{name}: SKIP - {detail}", flush=True)


def main():
    ts = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    out_path = Path.home() / f"browser-data/data/ph2-cross-machine-{ts}.jsonl"
    status_before = worker_status()

    # (a) and (c) concurrently: the PC submits a job to the Pi's worker queue
    # while the PC also runs its own local browser.
    a = {}

    def run_a():
        inner = (f"DISPLAY=:0 {PI_PY} {RUNNER} --url file://{MOCK} "
                 f"--out {out_path}")
        a["rc"], a["out"], a["err"] = from_pc(inner, timeout=240)

    t = threading.Thread(target=run_a)
    t.start()
    rc_c, out_c, err_c = run(SSH + [PC, "python3 -"], input_text=PC_SNIPPET,
                             timeout=120)
    t.join()

    ok_c = rc_c == 0 and "pc-local: ok" in out_c
    record("c) pc-local browser during pi job", ok_c,
           "" if ok_c else f"rc={rc_c} {(err_c or out_c)[:120]}")

    m = re.search(r"rows: (\d+)", a.get("out", ""))
    ok_a = (a.get("rc") == 0 and "RESULT: PASS" in a.get("out", "")
            and m is not None and int(m.group(1)) == 6)
    record("a) pc-originated job via worker queue", ok_a,
           f"rows={m.group(1) if m else '?'} out={out_path.name}")

    # (b1) profile lock mechanism, triggered from the PC.
    rc1, out1, err1 = from_pc(f"cd {REPO} && {PI_PY} tests/browser/profile_lock_test.py",
                              timeout=180)
    ok_b1 = rc1 == 0 and "RESULT: PASS" in out1
    record("b1) profile lock test triggered from pc", ok_b1,
           "" if ok_b1 else f"rc={rc1} {(err1 or out1)[:120]}")

    # (b2) real avito profile must be refused while the worker holds it.
    held = re.search(r"now: \[(\d+)", status_before) is not None and \
        "worker pid" in status_before
    if held:
        code = B2_SNIPPET.format(profile=str(AVITO_PROFILE))
        rc2, out2, err2 = from_pc(f"{PI_PY} -c {shlex.quote(code)}", timeout=120)
        refused = "ph2-b2: refused" in out2
        opened = "ph2-b2: OPENED" in out2
        ok_b2 = refused and not opened and rc2 == 0
        detail = out2.strip().splitlines()[-1] if out2.strip() else \
            f"rc={rc2} {(err2 or '')[:120]}"
        record("b2) avito profile refused for pc-originated open", ok_b2, detail)
    else:
        record_skip("b2) avito profile refused for pc-originated open",
                    "no live worker holding the profile")

    # The worker must be unharmed by (a) and (b2).
    status_after = worker_status()
    same_firefox = (re.findall(r"now: \[([^\]]*)\]", status_before) ==
                    re.findall(r"now: \[([^\]]*)\]", status_after))
    record("worker healthy after tests", "worker pid" in status_after and same_firefox,
           f"before={re.findall(r'now: \[([^\]]*)\]', status_before)} "
           f"after={re.findall(r'now: \[([^\]]*)\]', status_after)}")

    print()
    for name, st, detail in results:
        print(f"  {st:4} {name}" + (f" - {detail}" if detail else ""))
    failed = [r for r in results if r[1] == "FAIL"]
    print("RESULT:", "FAIL" if failed else "PASS")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
