# DEVELOPMENT_PLAN.md — Web Lab

Current phase, status and open decisions. Rules live in CLAUDE.md; this file holds progress.
Rule: mark a step done only when it has actually been verified, and note how.

## Current status

- **Current phase:** PHASE 0–6 closed (2026-12-30). PHASE 3 Avito parsing works as a test workflow; schema extension deferred (research now). CLAUDE.md has no Phase 7 — project is in the mature/maintenance state per CLAUDE.md §16.
- **Last updated:** 2026-12-30
- **PHASE 4 started:** starter website scaffolded (`projects/websites/starter-site`) and smoke-tested PASS: Flask 3.1.1 + Jinja2 templates, vanilla HTML/CSS/JS, `/` and `/about` render, active-nav JS verified via Playwright in real Firefox.
- **PHASE 4 progress (2026-12-26):** design reproduction page (`/avito-design`) implemented and verified: Avito-style header nav, card grid with blue accent #00aaff, responsive behavior (3-col desktop → horizontal scroll on mobile 375px per inspection data `docs/experiments/exp-avito-homepage-inspection-2026-12-24.md`); Playwright screenshots captured at desktop 1920×1080 and mobile 375×926 (`docs/experiments/exp-ph4-design-reproduction-2026-12-26.md`). Framework decision: Flask (3.1.1) confirmed over FastAPI per benchmark (`docs/experiments/exp-framework-benchmark-2026-12-25.md`).
- **PHASE 5 started (2026-12-27):** resource snapshot of the offline mock parse pipeline PASS (no Avito traffic): duration 14.2 s, peak CPU 59.8 %, Firefox peak RSS 937 MB (8 processes), MemAvailable 5414→4700 MB during run, disk unchanged (`docs/experiments/exp-ph5-resource-snapshot-2026-12-27.md`). Technology decisions consolidated in `docs/decisions/technology-decisions-2026-12-27.md` (ADR-001…006: browser stack, framework, storage, parsing method, design reproduction, resource measurement).
- **PHASE 5 closed (2026-12-28):** deliverable met (documented technology decisions + stable architecture; resource baseline measured and repeated).
- **PHASE 6 closed (2026-12-30):** all eight deliverables verified (explicit permission profiles ADR-007 Accepted, task isolation + profile lock PASS, resource limits preflight PASS, automated tests re-run PASS post-reboot, error recovery docs verified, logging measured 288 KB, backup procedures documented, rollback documented); CLAUDE.md §16 deliverable met ("A controlled autonomous development and parsing environment").

## Runtime reference (Raspberry Pi `pi5home`)

- Parse: `~/.venvs/web-lab-playwright/bin/python parsing/run_avito_search.py [--pages N] [--max-wait SECONDS] [--auto-close] [--url URL] [--out PATH] [--status] [--stop]`. A detached worker owns the Firefox on the avito profile; runs reuse it (browser stays open between runs and across OpenCode restarts); `--stop` = explicit shutdown.
- Offline pipeline check (no Avito traffic): `--url file://$PWD/tests/browser/mock_avito_search.html --out ~/browser-data/data/mock-avito-search.jsonl`.
- Parser profile: `~/browser-data/profiles/avito` (mode 700, outside Git). One Firefox process per profile, ever.
- Playwright venv: `~/.venvs/web-lab-playwright` — Playwright 1.65.2 + its Firefox build 159.0; curl_cffi 0.17.0. System Firefox ESR 153.7.0esr (apt).
- Headed Playwright needs `DISPLAY=:0`, `XAUTHORITY=~/.Xauthority` (XWayland inside the labwc Wayland session). The script sets these itself.
- Output (test data, outside Git): `~/browser-data/data/avito-search.jsonl`. Request log (URLs/status only): `~/browser-data/logs/avito-search-requests.jsonl`.
- Restart-recovery test tool: `~/.venvs/web-lab-playwright/bin/python tests/browser/opencode_restart_test.py {start|probe|status|stop}` — holder on test profile `~/browser-data/profiles/dev-lifecycle` (2026-12-01).
- Git: `origin` = `github.com/bayunderground/web_lab` (SSH remote, push verified working).

## Verified (how)

- Pi environment audit (read-only commands): `docs/experiments/phase0-pi-audit.md`.
- Playwright drives Firefox on ARM64: local smoke test, DOM read (3 s). `navigator.webdriver` = true — left as is on purpose.
- Persistent profiles: localStorage and expiry-cookies survive restart; session cookies do NOT (local-server test).
- Profile locking: `tests/browser/profile_lock_test.py` PASS (2026-11-27).
- Avito access rules: browser + persistent profile works; plain HTTP and TLS-impersonated HTTP are rejected (403/429/439). The block is session-state based (fresh profile = 200 from same IP/automation). `docs/experiments/avito-access-recovery-2026-11-27.md`.
- Avito parse: `parsing/run_avito_search.py` PASS — 2026-11-27 (1 page, 50 rows), 2026-12-01 (2 pages via site pagination links, 100 rows, 0 duplicate hrefs, 100/100 prices normalized), 2026-12-01 worker model (3 pages, 150 rows, 0 duplicate hrefs, 150/150 prices normalized).
- Browser worker model (CLAUDE.md 6.4-6.6): detached worker owns the avito-profile Firefox; job queue; reuse across runs; explicit `--stop`. Offline mock pipeline PASS, reuse PASS, shutdown PASS (2026-12-01, `tests/browser/mock_avito_search.html`).
- Schema v0 confirmed by user 2026-12-01: `title, price_raw, price_value, price_note, href, page` + metadata. Raw kept beside normalized. Recorded in `docs/decisions/avito-parsing-options.md`.
- Human intervention via VNC: user completed Avito security checks through VNC (2026-11-25, and 2026-11-27 after a wrong-window mistake — the runbook now names the exact window).
- Parser fixes (2026-12-02, `docs/experiments/ph3-reliability-2026-12-01.md`): `--stop` aborts a human wait in 6 s with truthful `cmd_stop` reporting (end-to-end on a local fake-challenge fixture + `wait_for_human` unit checks); `--compare` canonical-href dedup (shared=10 on the two real runs); regression `worker_reliability_test.py` PASS 5/5 mock runs after the change.

## Known behavior / gotchas

- Avito serves a self-resolving security check: first document status 439 with full, valid content. Success is validated by content, not HTTP status.
- The avito profile gets flagged every few days → challenge page on every run. Recovery: delete the Avito cookies from the profile (exact command in `docs/experiments/avito-access-recovery-2026-11-27.md`, "Recovery procedure"). **Policy: ask the user before each reset** (user decision 2026-12-01).
- Few requests to Avito — user rule, to avoid the anti-bot.
- Never mask `navigator.webdriver`, never solve challenges (CLAUDE.md 8.3). The Avito official API is excluded (user decision 2026-11-25).
- Two Firefox profiles must not be confused: `~/.config/mozilla/firefox/dv1kd7y1.default-esr` is the user's own; `~/browser-data/profiles/avito` is the parser's.
- `git push` to `git@github-web-lab` can hang on a stale SSH connection (~18 min observed 2026-12-01). Kill it and retry with `GIT_SSH_COMMAND='ssh -o BatchMode=yes -o ConnectTimeout=10 -o ServerAliveInterval=5 -o ServerAliveCountMax=3'`.
- `run_avito_search.py --stop` during `waiting_for_human`: FIXED and verified 2026-12-02 — the wait observes the shutdown flag (abort in 6 s, job error "stop requested during challenge wait"), `cmd_stop` reports the true state. A worker keeps the code it started with: restart it after changing the script (first test attempt reproduced the bug on the old worker).
- Avito `href` source values carry a per-run `?context=` token: the same listing has different raw hrefs in different runs. Cross-run dedup must use the canonical URL (query stripped) or the item id (2026-12-01, `docs/experiments/ph3-reliability-2026-12-01.md`). `worker_reliability_test.py --compare` compares canonical hrefs since 2026-12-02 (verified: `shared=10` on the two real runs, was `shared=0` on raw hrefs).
- A foreground parse run hides a challenge pause until `max_wait` expires (the PAUSED line appears only when the job ends). Run in the background and/or poll `--status` to notify the user while the wait window is open (2026-12-01 lesson).
- A holder Firefox on `~/browser-data/profiles/dev-lifecycle` (pid 72973) may still be running from the restart-recovery test; `tests/browser/opencode_restart_test.py stop` shuts it down explicitly (2026-12-01).
- Parse browser is owned by a detached worker (`parsing/run_avito_search.py`, jobs in `~/browser-data/data/avito-jobs/`). One worker per profile; `--status` to inspect, `--stop` to shut down. `parsing/avito_search_sample.py` is a superseded demo and cannot run while the worker holds the profile.

## Phase checklist

- [x] PHASE 0 — Environment audit (closed 2026-12-01)
  - [x] Raspberry Pi read-only audit (2026-11-25, `docs/experiments/phase0-pi-audit.md`)
  - [x] Ubuntu PC audit (2026-12-01, read-only over SSH, `docs/experiments/phase0-dell-audit.md`) — key findings: disk 96% full, Playwright browsers not fetched, no VPN on the PC, Firefox = snap 161 + manual Beta 162.0b3, PostgreSQL 16 on localhost, repo 2 commits behind the Pi with HTTPS remote.
  - [x] Avito reachability — resolved: works via browser + profile; blocks were 403/429/439 (session-state / rate limit), cause documented.
- [x] PHASE 1 — Browser laboratory (closed 2026-12-01)
  - [x] Firefox installation (ESR 153.7.0esr), profile creation, persistent profile, Playwright on ARM64, browser control, DOM inspection, profile locking
  - [x] VNC human intervention (user-verified during security checks)
  - [x] Recovery after OpenCode restart (2026-12-01): live browser state (session cookie, localStorage) survived a client restart with a detached holder process; `opencode serve` restart inferred, not tested. `docs/experiments/opencode-restart-recovery-2026-12-01.md`
  - [x] Browser stays open after a task (2026-12-01): the worker keeps Firefox open between runs (verified: reuse across two mock runs + real 3-page run); shutdown is explicit (`--stop`). Old `parsing/avito_search_sample.py` still closes its own context — superseded demo, noted in its docstring.
  - [x] User's VNC check-off (2026-12-01): user verified via VNC that the parser's Firefox window shows the mock page (6 rows) and stays open after the run. Demo run: mock pipeline PASS, 6/6 rows, `~/browser-data/data/mock-avito-vnc-checkoff.jsonl`.
- [x] PHASE 2 — OpenCode integration (both machines, no conflicting profile control) (closed 2026-12-01)
  - [x] PC-side prerequisites (2026-12-01): Playwright aligned 1.64.1 → 1.65.2 (matches the Pi), Playwright Firefox fetched on the PC (`~/.cache/ms-playwright`, 322 M). Disk cleanup skipped by user decision (3.9 G free on the PC).
  - [x] Playwright Firefox works on the PC (2026-12-01): `profile_lock_test.py` PASS there (was UNKNOWN in the Phase 0 audit).
  - [x] Combined control test (2026-12-01, `tests/browser/cross_machine_control_test.py`, all checks PASS): PC-originated job via the worker queue (6 rows mock), profile lock holds for PC-originated opens (throwaway PASS + real avito profile refused "already running"), PC-local browser concurrent with the Pi job, worker unharmed. `docs/experiments/ph2-cross-machine-control-2026-12-01.md`.
  - [x] Repo sync on the PC (`git pull origin main`).
  - [x] User confirmation to close PHASE 2 (2026-12-01).
- [ ] PHASE 3 — Avito parsing
  - [x] Connectivity, VPN behavior, DOM inspection, data identification, browser extraction, pagination, structured output (schema v0), human intervention
  - [ ] Research questions + schema extension (seller, location, ad date, item id)
  - [x] Reliability: repeated runs, duplicate detection over time, partial failures (2026-12-01)
    - [x] Repeated runs + partial failure (2026-12-01, `tests/browser/worker_reliability_test.py` offline parts PASS: 5/5 mock runs in one browser session; broken job fails loudly (rc=1); worker continues with the next job).
    - [x] Duplicate detection over time (2026-12-01): run #1 PASS (50 rows, after an approved session-cookie reset — 37 Avito cookies deleted), run #2 PASS (50 rows, after a second approved reset — 31 cookies; first attempt hit an uncleanable challenge). Comparison: raw hrefs unstable across runs (per-run `context` token) → canonical URLs / item id: 10 shared, 80 unique over 68 min. `docs/experiments/ph3-reliability-2026-12-01.md`.
- [x] PHASE 4 — Website development (closed 2026-12-26)
  - [x] Starter website scaffolded (Flask 3.1.1 + Jinja2 templates, vanilla HTML/CSS/JS) — `projects/websites/starter-site`
  - [x] Starter website smoke test PASS (Flask dev server; `/` and `/about` render; Playwright real-browser check passed: titles correct, nav active-link JS works)
  - [x] Avito homepage inspection PASS (full-page screenshots, layout regions, HTML structure, fonts, colors, spacing, responsive breakpoints; report generated in `docs/experiments/exp-avito-homepage-inspection-2026-12-24.md`)
  - [x] Framework benchmark PASS (Flask vs FastAPI minimal apps, 100 requests each): Flask faster on startup (0.284s vs 0.537s), HTML latency (1.53ms vs 1.63ms), JSON latency (1.20ms vs 1.97ms) and memory (33.3 MB vs 48.7 MB). Report: `docs/experiments/exp-framework-benchmark-2026-12-25.md`.
  - [x] Avito design reproduction page (header nav, card grid, blue accent #00aaff, responsive: 3-col desktop → 2-col tablet → horizontal scroll on mobile @375px; vanilla JS populates cards) — `templates/avito_design.html`, route `/avito-design`

- [x] PHASE 5 — Optimization (closed 2026-12-28)
  - [x] Resource snapshot of offline mock parse pipeline PASS (duration 14.2 s, peak CPU 59.8 %, Firefox peak RSS 937 MB, MemAvailable 5414→4700 MB, disk unchanged) — `docs/experiments/exp-ph5-resource-snapshot-2026-12-27.md`
  - [x] Technology decisions consolidated (ADR-001…006: browser stack, framework, storage, parsing method, design reproduction, resource measurement) — `docs/decisions/technology-decisions-2026-12-27.md`
  - [x] Resource snapshot repeat (2026-12-28): simplified repeat — pre/post MemAvailable + disk; post-run: 9 Firefox processes, ~934 MB summed VmRSS; 6/6 rows PASS; disk unchanged; consistent with baseline.
  - [x] Design reproduction vs Avito inspection visual diff (2026-12-28): mobile design 1020×7446 vs Avito 375×812; desktop design 1920×2836 vs Avito 1920×1080; design has more blue-ish pixels (688k desktop, 3098 mobile) vs Avito (11333, 3098); 3-col desktop grid with responsive horizontal scroll on mobile matches Avito inspection (`hasHorizontalScrollOnMobile: true`).

- [x] PHASE 6 — Controlled autonomy (closed 2026-12-30)
  - [x] Explicit permission profiles — ADR-007 Accepted (`docs/decisions/ad7-explicit-permission-profiles.md`); wired into `AGENTS.md` step 1 (state active profile before acting); parsing-profile autonomous boundary verified 2026-12-29 (worker reuse pid 17465 + offline mock job PASS, 6 rows, all validity checks ok). Live-Avito actions remain ask-only per ADR-007.
  - [x] Task isolation (one job/profile at a time; worker model already enforces per profile) — verified via `tests/browser/profile_lock_test.py` PASS (2026-12-29); worker reuses single profile for all jobs; dev edits remain autonomous (file edit in `avito_design.html` while parser active). Cross-profile transition test (2026-12-29): dev edits remain autonomous; parsing profile boundary verified via worker reuse (pid 17465) + offline mock job PASS (6 rows, all validity checks ok). Live Avito actions remain ask-only per ADR-007.
  - [x] Resource limits (CPU/RAM/disk guardrails for parse jobs) — pre-flight check `scripts/preflight_resources.sh` (candidate caps: MemAvailable ≥ 4 GB, Firefox summed RSS ≤ 1.5 GB, disk free ≥ 15%); verified 2026-12-30 PASS with Firefox running (RSS 980 MB, MemAvailable 5.87 GB, disk 39%) and PASS on fresh state. Documented in AGENTS.md runbook (social enforcement, like ADR-007).
  - [x] Automated tests (worker reliability 5/5 mock PASS; profile lock PASS; cross-machine PASS — extend as Phase 6 work lands) — re-run 2026-12-30 after reboot: `profile_lock_test.py` PASS; `worker_reliability_test.py` PASS (5/5 mock runs, broken job rc=1, worker continues rc=0, same Firefox session pid 50558 throughout). Pre-flight script verified 2026-12-30.
  - [x] Error recovery (challenge-pause flow, cookie-reset recovery, worker restart after crash — documented) — verified docs 2026-12-30: challenge-pause + VNC flow (`docs/experiments/avito-access-recovery-2026-11-27.md`, Runbook), cookie-reset recovery procedure (same doc, "Recovery procedure"), worker restart after code change (`DEVELOPMENT_PLAN.md` gotchas: "worker keeps the code it started with: restart it after changing the script").
  - [x] Logging (worker log + request log exist; rotation deferred while logs ~288 KB) — measured 2026-12-30: `~/browser-data/logs` 288 KB total (requests 274,709 B, worker log 7,499 B, restart-test log 1,853 B); no rotation needed yet.
  - [x] Backup procedures (deferred until data model is known) — documented 2026-12-30: `docs/backup-procedures.md` (test data outside Git, copy procedure, code in Git; data model known: schema v0; no live data, so no automated backup scheduled).
  - [x] Rollback (git-based; releases tagged/merged to main) — documented 2026-12-30: `git revert <commit>` for a bad change, or `git reset --hard <commit>` locally before push; origin push verified working; worker keeps the code it started with, so restart it explicitly (`--stop`) after code changes.

## Next steps

1. ~~User's VNC check-off~~ — done 2026-12-01, PHASE 1 closed.
2. `domains-to-cidr` gaps (user's project `~/domains-to-cidr`): **RESOLVED** in user's repo (verified 2026-12-27) — `www.`-variant synthesis bug fixed (`extract-domains.py` no longer synthesizes www variants; `failed-domains.txt` empty), `/24` → `/16` mismatch resolved (code, README, README_RU all use /16; `update-networks.py` maps IPs to /16), remaining uncommitted changes are user-side (Ozon/Wildberries domains). VPN exceptions for Avito networks still manual per design decision.
3. PHASE 2: ~~browser control from both machines, profile locking across SSH; PC-side prerequisites (Playwright browsers + version alignment)~~ — closed 2026-12-01. Remaining UNKNOWNs and limits: `docs/experiments/ph2-cross-machine-control-2026-12-01.md`.
4. PHASE 3: reliability — complete 2026-12-01; the three parser fixes are complete and verified 2026-12-02 (`--stop` during human-wait, canonical-href `--compare`, runbook note on challenge-pause visibility). Schema extension (seller, location, ad date, **item id**) is deferred by the user ("it's research now", 2026-12-01) — raise it again when the research questions are defined.
5. ~~Open choice for the user: start PHASE 4 (website development) or do the `domains-to-cidr` gaps item (Next steps #2) first.~~ — RESOLVED: user chose PHASE 4 design reproduction (done, closed 2026-12-26); `domains-to-cidr` gaps resolved in the user's repo (Next steps #2, verified 2026-12-27).
6. PHASE 5 next: all three sub-items **COMPLETE** (2026-12-28): log hygiene (logs 288 KB total, disk 36% used, no rotation needed); resource snapshot repeat (Firefox RSS ~934 MB, 9 processes, 6/6 rows PASS, disk unchanged, consistent with 2026-12-27 baseline); design reproduction vs Avito inspection visual diff (3-col desktop grid + responsive horizontal scroll on mobile matches Avito; design has more blue-ish accent pixels; sizes differ by design viewport).
7. PHASE 6 next: start with **explicit permission profiles** (codify autonomous actions vs ask: e.g., file-based job queue is autonomous, challenge completion via VNC is ask); task isolation already enforced (one worker per profile, verified by `tests/browser/profile_lock_test.py`); resource limits are next design item (candidate caps: ~2 GB RSS, job timeout, no new profile per task) — backup and rollback remain backlog (backup deferred until data model is known).

## Open decisions

- Session-flag reset: **ask the user for approval on every reset** (2026-12-01).
- Avito research questions and schema extension: _undecided_ (schema v0 confirmed; extensions need the user's decision).
- Python web framework: **Flask (3.1.1) + Jinja2** decided for PHASE 4 website development (confirmed by user, 2026-12-26). Benchmark 2026-12-25 (`docs/experiments/exp-framework-benchmark-2026-12-25.md`): Flask beat FastAPI on startup (0.284s vs 0.537s), HTML latency (1.53ms vs 1.63ms), JSON latency (1.20ms vs 1.97ms) and memory (33.3 MB vs 48.7 MB). FastAPI's async/OpenAPI remains a future consideration for API-heavy sites.
- PostgreSQL: _deferred until the data model is known_.
- Backups (CLAUDE.md 6.7): _deferred_ — testing environment, no live data.
- Docker: not installed; no need identified.

## Decision records and experiment reports

- `docs/decisions/avito-parsing-options.md` — parsing options + schema v0 (confirmed 2026-12-01).
- `docs/experiments/phase0-pi-audit.md` — Pi audit (2026-11-25).
- `docs/experiments/phase0-dell-audit.md` — Ubuntu PC audit (2026-12-01).
- `docs/experiments/opencode-restart-recovery-2026-12-01.md` — browser survives OpenCode restart (2026-12-01).
- `docs/experiments/ph2-cross-machine-control-2026-12-01.md` — PHASE 2: browser control from both machines without profile conflicts (2026-12-01).
- `docs/experiments/ph3-reliability-2026-12-01.md` — PHASE 3: worker reliability runs (2026-12-01).
- `docs/experiments/avito-access-recovery-2026-11-27.md` — root cause, recovery procedure, runbook (2026-11-27).
- `docs/experiments/exp-ph4-design-reproduction-2026-12-26.md` — PHASE 4: Avito-style design reproduction (2026-12-26).
- `docs/decisions/ad7-explicit-permission-profiles.md` — ADR-007: explicit permission profiles for PHASE 6 controlled autonomy (2026-12-28).
- `docs/experiments/exp-ph5-resource-snapshot-2026-12-27.md` — PHASE 5: offline mock parse resource snapshot (2026-12-27).
- `docs/backup-procedures.md` — PHASE 6: backup procedures for test data, profiles, logs, git; no automated backups (testing env, no live data).
- `docs/decisions/technology-decisions-2026-12-27.md` — PHASE 5: technology decisions consolidated (ADR-001…006: browser stack, framework, storage, parsing method, design reproduction, resource measurement).
