# PHASE 2 experiment: browser control from both machines

Date: 2026-12-01
Method: `tests/browser/cross_machine_control_test.py`, run on the Raspberry Pi,
orchestrating real control paths over SSH in both directions (BatchMode key
auth: pi5home -> dell, dell -> pi5home). No external network requests; the
parse job used the local mock page (`tests/browser/mock_avito_search.html`).
Labels: FACT = observed in this experiment. UNKNOWN = not determined here.

## PC-side preparation (approved by the user, 2026-12-01)

- FACT: `playwright` upgraded 1.64.1 -> 1.65.2 on the PC (`pip install --user
  --break-system-packages`, PEP 668 override as for the pre-existing user
  packages). Versions now match the Pi (1.65.2).
- FACT: Playwright Firefox + ffmpeg fetched on the PC:
  `~/.cache/ms-playwright` = 322 M. Disk after: 3.9 G free (97 % used).
- FACT: disk cleanup on the PC was explicitly skipped by the user (4.3 G free
  is considered enough for now).
- FACT: `tests/browser/profile_lock_test.py` PASS on the PC (2026-12-01):
  second session refused while held ("already running"), opens after release.
  Before this, "Playwright Firefox works on the PC" was UNKNOWN (Phase 0 audit).

## Results of the combined control test (all PASS)

| Check | Result | Evidence |
|---|---|---|
| (a) PC-originated job via the Pi worker's queue | PASS | job submitted as `ssh dell -> ssh pi5home -> run_avito_search.py --url file://mock`, RESULT: PASS, 6 rows, 0 validation failures |
| (b1) profile lock, triggered from the PC | PASS | `profile_lock_test.py` run on the Pi via the PC: second open refused while held, opens after release |
| (b2) real avito profile refused for a PC-originated open | PASS | while the worker's Firefox (pid 75717) held `~/browser-data/profiles/avito`, `launch_persistent_context` from a PC-originated session failed with "already running" |
| (c) PC-local browser concurrent with the Pi job | PASS | the PC ran its own throwaway-profile Firefox during (a); no interference |
| worker health after the tests | PASS | Firefox pid 75717 unchanged before/after |

Output kept: `~/browser-data/data/ph2-cross-machine-20261201T181348Z.jsonl`
(+ `.requests.jsonl`). Test data is outside Git; deletion needs user approval.

## Interpretation

- FACT: profile locking is enforced at the Firefox profile level
  (`parent.lock`) and holds no matter where the second open command comes
  from — a controller on the PC cannot bypass it.
- FACT: the supported control path from the PC is the worker's file job queue
  (`~/browser-data/data/avito-jobs/*.job.json`) via SSH; jobs are serialized
  one at a time per profile.
- FACT: the two machines can drive browsers simultaneously without conflict:
  profiles are machine-local and the parse profile exists only on the Pi.

## Limitations / not tested

- The PC has no local persistent website profile yet; (c) used a throwaway
  profile. A real PC-side profile (Phase 4 dev work) is not created yet.
- Simultaneous *jobs* against the Pi worker (two controllers enqueueing at
  once) were not exercised; the queue serializes them by design (one job at a
  time per profile), observed indirectly.
- UNKNOWN: behavior when the PC mounts the Pi's filesystem (SSHFS/NFS) — no
  shared filesystem exists, so this control path does not apply today.
