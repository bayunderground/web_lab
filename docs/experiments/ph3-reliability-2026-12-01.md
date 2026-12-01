# PHASE 3 experiment: worker reliability (repeated runs, partial failures, duplicates over time)

Date: 2026-12-01
Machine: pi5home (Raspberry Pi 5, aarch64)
Method: `tests/browser/worker_reliability_test.py` (offline parts 1-2 via the
local mock page and the worker's file job queue) and real parse runs through
`parsing/run_avito_search.py`. Labels: FACT = observed; UNKNOWN = not
determined here.

## Part 1 - repeated mock runs (PASS)

- FACT: 5/5 sequential mock runs through the worker: every run PASS with 6
  rows and all validation checks ok.
- FACT: one browser session throughout all jobs (Firefox pid 75717 before and
  after; the worker reuses the browser between runs).

## Part 2 - partial failure (PASS)

- FACT: a broken job (`file:///nonexistent/...`) fails loudly: exit code 1,
  `RESULT: FAIL`, error recorded in the job result.
- FACT: the worker survives the failed job and the next queued job passes
  (6 rows). Worker healthy after the sequence.

## Real runs for duplicate detection over time

- FACT: run #1 (2026-12-01, 1 page, search URL from the runbook) initially
  hit a challenge page (worker PAUSED for human). The user's attempt did not
  clear it; documented recovery was applied with user approval: explicit
  worker shutdown, delete Avito cookies from `~/browser-data/profiles/avito`
  (37 deleted, everything else kept), re-run.
- FACT: run #1 after the reset: `RESULT: PASS`, 50 rows, all checks ok. The
  document response status was 439 but the page resolved itself in JavaScript
  and delivered full content (363 request events) - same behavior as the
  verified 2026-11-27 recovery. Output: `~/browser-data/data/ph3-real-run1.jsonl`.
- PENDING: run #2 (scheduled ~45 min later, automation `aut_232e63530001wRDt77ikLZRgBk`)
  and the href comparison via `worker_reliability_test.py --compare`. To be
  filled in when run #2 completes.

## Bug found during the recovery (not yet fixed)

- FACT: `run_avito_search.py --stop` cannot stop the worker while a job is in
  `waiting_for_human`: SIGTERM only sets a flag that is checked between jobs,
  so the shutdown happens only after `max_wait` (600 s) expires. `cmd_stop`
  prints "worker stopped" even when it did not (its return code 1 was correct).
- Minimal fix direction: have the human-wait loop observe the stop flag (or
  have `cmd_stop` report truthfully and/or force-close after a grace period).

## Limitations / not tested

- Cross-run duplicate comparison: PENDING run #2 (see above).
- Reliability under worker restart mid-job was covered earlier
  (`opencode_restart_test.py`) and is out of scope here.
- Concurrent jobs from multiple controllers: queue serializes one job at a
  time per profile (by design); not stress-tested.
