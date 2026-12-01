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
- FACT: run #2 (2026-12-01 22:54 +03:00, 49 min after run #1, 1 page): first
  attempt at 22:26 hit a challenge page and the 600 s human-wait expired before
  anyone was notified (the run was executed in the foreground, so the PAUSED
  message was only visible after the job ended) - `RESULT: FAIL`, 0 rows. The
  user could not clear the challenge over VNC.
- FACT: documented recovery applied again with explicit user approval (2026-12-01):
  `--stop` (worker and Firefox shut down cleanly), delete Avito cookies from
  `~/browser-data/profiles/avito` (31 deleted, everything else kept), re-run in
  the background with `--max-wait 1800`.
- FACT: run #2 after the reset: `RESULT: PASS`, 50 rows, all checks ok. Initial
  document status 439 again, resolved in JavaScript, full content (401 request
  events). No challenge needed to be completed - same as the 2026-11-27 recovery.
  Output: `~/browser-data/data/ph3-real-run2.jsonl`.
- FACT: `worker_reliability_test.py --compare` on the two files: 50 rows each,
  0 in-run duplicate hrefs, 0 rows without href. Its cross-run line reports
  `shared=0` - see the caveat below: raw hrefs are NOT stable across runs.
- FACT (canonical comparison, query string stripped from href): shared=10,
  only run #1=40, only run #2=40. Item-id comparison gives identical numbers.
  The same 10 listings carried different raw hrefs in the two runs, so raw-href
  dedup is wrong and canonical-URL / item-id dedup is the correct one.
- OBSERVATION: on this default-sorted search query the top-50 feed turned over
  ~80% in 68 minutes (10 shared / 80 unique). Dedup over time must key on the
  item id, not on the raw href or on list membership.

## Caveat: hrefs carry a per-run `context` token (found 2026-12-01)

- FACT: the `href` source value is `path?context=<base64>` where `context`
  embeds a per-session token; the same listing yields different raw hrefs in
  different runs (verified: `belgee_x50_..._8467768514` appears in both runs
  with different `context` values).
- Consequence: any cross-run duplicate detection must strip the query string
  (canonical URL) or extract the item id (trailing numeric segment).
  `worker_reliability_test.py --compare` currently compares raw hrefs across
  files, so its `shared=` line undercounts (0 instead of 10 here). Its in-run
  duplicate check is unaffected (one run = one token).
- This is a candidate for the schema extension discussion: a normalized
  `item_id` (and canonical URL) would make dedup explicit instead of derived.

## Bug found during the recovery (not yet fixed)

- FACT: `run_avito_search.py --stop` cannot stop the worker while a job is in
  `waiting_for_human`: SIGTERM only sets a flag that is checked between jobs,
  so the shutdown happens only after `max_wait` (600 s) expires. `cmd_stop`
  prints "worker stopped" even when it did not (its return code 1 was correct).
- Minimal fix direction: have the human-wait loop observe the stop flag (or
  have `cmd_stop` report truthfully and/or force-close after a grace period).

## Limitations / not tested

- Cross-run duplicate comparison: DONE 2026-12-01 (see above) - 10/50 shared on
  canonical URLs over 68 min; raw-href comparison is unreliable (context token).
- Human-wait notification: a foreground run hides the PAUSED state until the
  wait expires. Run long jobs in the background (or poll `--status`) so the
  user is told while the wait window is still open. The `--stop` bug above is
  the same area and both are candidates for one minimal fix.
- Reliability under worker restart mid-job was covered earlier
  (`opencode_restart_test.py`) and is out of scope here.
- Concurrent jobs from multiple controllers: queue serializes one job at a
  time per profile (by design); not stress-tested.
