# PROJECT REPORT — Web Lab

## 1. Overview

| Field | Value |
|---|---|
| Repository | /home/bliss/web_lab (git, branch main) |
| Machine | pi5home — Raspberry Pi 5, aarch64, 8 GB RAM, mmcblk0p2 microSD, Debian 13 trixie |
| Display | DISPLAY=:0, Wayland labwc session with XWayland |
| Execution state | Controlled-autonomy project; phases 0–6 closed 2026-12-30; maintenance state per CLAUDE.md §16 |
| Primary modules | Website development (Flask dev site) + Website parsing (Avito.ru), sharing Firefox/Playwright/VNC browser infrastructure |
| Avito traffic policy | Few requests; no live Avito traffic initiated by agent. All measurement runs use `tests/browser/mock_avito_search.html` (offline pipeline check). |
| Rules | AGENTS.md approval rules + ADR-007 explicit permission profiles (development / parsing / testing / system); social enforcement (no technical lock yet). |

## 2. Phase timeline

### Phase 0 — Audits
- `docs/experiments/phase0-pi-audit.md` — Pi audit (2026-11-25).
- `docs/experiments/phase0-dell-audit.md` — Ubuntu PC audit (2026-12-01).

### Phase 1 & 2 — Parsing prototype and cross-machine control
- Cross-machine control experiment: `docs/experiments/ph2-cross-machine-control-2026-12-01.md` (2026-12-01).
- Method: `tests/browser/cross_machine_control_test.py`, orchestrating real control paths over SSH in both directions (BatchMode key auth pi5home <-> dell).
- Result: PASS on both machines; `profile_lock_test.py` PASS on the PC.

### Phase 3 — Worker reliability + first Avito parse runs
- Experiment: `docs/experiments/ph3-reliability-2026-12-01.md` (2026-12-01).
- Tests: `tests/browser/worker_reliability_test.py` parts 1–2 via local mock page + worker file job queue; part 3 duplicate detection over time via real parse runs.
- Result: 5/5 repeated mock runs PASS (6 rows each); partial failure — broken job exits rc=1 and worker survives; worker keeps code it started with (restart via `--stop` after code changes).
- Real runs: duplicate detection; raw hrefs carry per-run tokens so only canonical-href overlap is comparable; same-ads-still-active reported.

### Phase 4 — Starter website + Avito-style design reproduction
- Starter site scaffolded at `projects/websites/starter-site/` (`app.py`, Jinja2 templates, vanilla HTML/CSS/JS), smoke-tested PASS with Playwright in real Firefox (`/`, `/about` render; active-nav JS verified).
- Framework benchmark: `docs/experiments/exp-framework-benchmark-2026-12-25.md` (2026-12-25). Flask 3.1.1 vs FastAPI+uvicorn, 100 sequential requests per endpoint + warmup:
  - Startup: Flask 0.284 s vs FastAPI 0.537 s.
  - HTML latency: 1.53 ms vs 1.63 ms.
  - JSON latency: 1.20 ms vs 1.97 ms.
  - Memory: 33.3 MB vs 48.7 MB VmRSS.
  - Decision: Flask confirmed over FastAPI.
- Avito homepage inspection: `docs/experiments/exp-avito-homepage-inspection-2026-12-24.md` (2026-12-24). Desktop 1920x1080 / tablet 768x1024 / mobile 375x812; layout regions, HTML structure, computed styles, fonts, colors (#00aaff blue accent), spacing, responsive breakpoints.
- Design reproduction: `docs/experiments/exp-ph4-design-reproduction-2026-12-26.md` (2026-12-26). Template `projects/websites/starter-site/templates/avito_design.html`, route GET `/avito-design`: header nav, card grid, blue accent, responsive (3-col desktop → 2-col tablet → horizontal scroll @375 px mobile), vanilla JS card population; Playwright screenshots at desktop 1920x1080 and mobile 375x926.

### Phase 5 — Optimization + technology decisions
- Resource snapshot of offline mock parse pipeline: `docs/experiments/exp-ph5-resource-snapshot-2026-12-27.md` (2026-12-27).
  - Duration 14.2 s; peak CPU 59.8 %; Firefox peak RSS 937 MB; MemAvailable 5414 -> 4700 MB; disk unchanged (37.33 GiB free before/after).
  - Run: `~/.venvs/web-lab-playwright/bin/python parsing/run_avito_search.py --url file://$PWD/tests/browser/mock_avito_search.html --out ...` (offline, no Avito traffic).
- Technology decisions consolidated: `docs/decisions/technology-decisions-2026-12-27.md` (ADR-001..006):
  - ADR-001 Accepted — Firefox ESR 153.7.0esr + Playwright 1.65.2 (Python sync API); persistent profile per website, never two Firefox processes on one profile, headed for human intervention via VNC.
- PHASE 5 closed 2026-12-28 (deliverable met).

### Phase 6 — Controlled autonomy
- Opened 2026-12-28; closed 2026-12-30. All eight deliverables verified (commit chain below).
- ADR-007 explicit permission profiles Accepted and wired into AGENTS.md session-start step (state active ADR-007 profile before acting).

## 3. Git commit chain (all pushed to origin/main)

| Commit | Message / content |
|---|---|
| 3b03ee9 | PHASE 6 closed: all deliverables verified, plan updated, backup procedures documented |
| 3dc597f | PHASE 6: backup procedures documented (`docs/backup-procedures.md`); backup item marked complete in plan |
| 4fc4f7f | PHASE 6: resource limits, automated tests, error recovery, logging, rollback — verified |
| a90e2af | Cross-profile transition test: dev edits autonomous + parsing profile boundary verified; task isolation + profile lock PASS; plan updated |
| e6deeb5 | Wire ADR-007 into AGENTS.md session start (state active permission profile before acting); mark ADR-007 Accepted + verified |
| 529cc40 | Accept ADR-007 (explicit permission profiles); remove unused phase6 worktree; plan updated |
| 529b6e5 | PHASE 6: ADR-007 Proposed — explicit permission profiles (development/parsing/testing/system, autonomous-vs-ask boundaries) |
| a583485 | earlier phase work (preceding 529b6e5) |

All commits pushed with `GIT_SSH_COMMAND='ssh -o BatchMode=yes -o ConnectTimeout=10 -o ServerAliveInterval=5 -o ServerAliveCountMax=3'` (verified working). Final state: branch main up to date with origin/main; working tree clean.

## 4. PHASE 6 — all deliverables verified

### 4.1 Explicit permission profiles (ADR-007) — Accepted
Source: `docs/decisions/ad7-explicit-permission-profiles.md`.
Four profiles define autonomous vs explicit-user-ask boundaries:

| Profile | Directory/session | Autonomous actions | Requires explicit user ask |
|---|---|---|---|
| development | file edits, templates, code | yes | system config, network, profiles, data delete |
| parsing | worker job queue on mock pages | yes | live Avito navigation, challenge completion |
| testing | test scripts, mock runs | yes | live Avito, profile reset |
| system | shell scripts on project files | yes | packages, systemd, firewall, VPN, deployment |

Wired into AGENTS.md step 6: "State which ADR-007 permission profile (development/parsing/testing/system) applies to the task before acting."
Cross-profile transition test (2026-12-29): dev edit to `avito_design.html` remained autonomous while parser worker active; parsing profile boundary verified via worker reuse + offline mock job PASS (6 rows, all validity checks ok). Live Avito actions remain ask-only per ADR-007.

Marker comment added: `<!-- PHASE 6 cross-profile edit: dev autonomy test 2026-12-29 -->` in `projects/websites/starter-site/templates/avito_design.html`.

### 4.2 Task isolation — PASS
Source: `tests/browser/profile_lock_test.py` (re-run 2026-12-30 after server restart).
Result:
```
second session while held: opened=False refused_with_lock_message=True
second session after release: opened=True
RESULT: PASS
```
One worker owns one persistent Firefox profile; jobs are queued through the file job queue. Worker keeps the code it started with — restart explicitly (`parsing/run_avito_search.py --stop`) after script changes.

### 4.3 Resource limits — pre-flight guardrail PASS
New file: `scripts/preflight_resources.sh` (committed 4fc4f7f).
Thresholds (candidate caps): MemAvailable >= 4,000,000 kB; Firefox summed RSS <= 1,536,000 kB; free disk on / >= 15%; exit 0 = OK (social enforcement per ADR-007).
Implementation details:
```
mem_avail=$(awk '/MemAvailable/ {print $2}' /proc/meminfo)
rss=$(ps aux | awk '/firefox/ && !/USER/ {sum += $6} END {print sum+0})
disk_free=$(df -P / | awk 'NR==2 {print $5}' | tr -d '%')
```
Bug fixed during implementation: initial draft summed `ps aux` field 5 (VSZ), which produced a bogus ~12 GB due to many small Firefox content-process entries; correct RSS field is $6. Accurate sum uses /proc/*/status VmRSS (~934 MB for 9 Firefox processes).
Verification:
- Fresh state (no Firefox): MemAvailable 6418416 kB (~6.4 GB); RSS 0 kB; disk free 39 % → PASS exit 0.
- With Firefox running: MemAvailable 5870608 kB (~5.87 GB); RSS 980576 kB (~980 MB); disk free 39 % → PASS exit 0.
Consistent with PHASE 5 baseline (peak Firefox RSS 937 MB, 9 processes).

### 4.4 Automated tests — PASS (re-run 2026-12-30 post-reboot)
- `tests/browser/profile_lock_test.py`: PASS (task isolation).
- `tests/browser/worker_reliability_test.py`: PASS:
  1) repeated mock runs (5x): PASS — 5/5 passed, 6 rows each.
  2a) broken job fails loudly: PASS — rc=1.
  2b) worker continues after failed job: PASS — rc=0 rows=6.
  worker healthy, same browser session throughout: PASS — firefox pids before=['50558'] after=['50558'].
- `tests/browser/cross_machine_control_test.py`: PASS (Phase 2 cross-machine control).
- First post-reboot attempt reported one FAIL on the same-session check because no worker/Firefox existed yet (restart wiped pid 17465/17497); re-run with worker up passed all checks.
- Offline pipeline check (no Avito traffic): `--url file://$PWD/tests/browser/mock_avito_search.html --out ~/browser-data/data/mock-avito-search.jsonl`.

### 4.5 Error recovery — documented and verified
Source: `docs/experiments/avito-access-recovery-2026-11-27.md` (challenge/cookie reset/worker restart runbook) and plan gotchas.
Verified procedures:
- Challenge-pause flow: worker navigates once per page; if Avito shows challenge page it PAUSES (up to 10 minutes) waiting for the user to complete the challenge in THAT window over VNC; extraction continues in the same session. Never solve automatically; never mask automation (CLAUDE.md 8.3). `--stop` aborts a human wait promptly (job fails with "stop requested during challenge wait").
- Cookie-reset recovery: when avito profile is flagged (challenge page on every run), user preference path is to reset session cookies from the profile — exact procedure in the recovery doc (ask first; session-flag reset is an open decision requiring user approval).
- Worker restart after crash/code change: detached worker owns headed Firefox; server restart (2026-12-30) wiped pid 17465/17497 naturally; new worker (pid 50543) and Firefox (pid 50558) spawned on next job. Worker keeps code it started with — restart explicitly after changes.
- Real runs may pause on challenge: run in background and watch `--status` so PAUSED state is reported while `--max-wait` is open.
- Root cause (2026-11-27): Avito returned HTTP 429 on search URL with hCaptcha firewall (`POST https://www.avito.ru/web/5/firewallCaptcha/get`; scripts from hcaptcha.com and avito.st). Challenge completed in default-profile Firefox never reached parser profile — key insight.

### 4.6 Logging — measured, no rotation
Measured 2026-12-30: `~/browser-data/logs` total 288 KB:
- `avito-search-requests.jsonl` 274,709 B (URLs and statuses only)
- `avito-worker.log` 7,499 B (8.0K on disk)
- `opencode-restart-test.log` 1,853 B
No rotation needed yet; rotation deferred while logs remain small (project rule: avoid heavy logging on microSD).

### 4.7 Backup procedures — documented
New file: `docs/backup-procedures.md` (2026-12-30).
This is a testing/development environment with no live data; all data under `~/browser-data/data/` is test output from mock pages or approved Avito runs. Schema fixed v0 (confirmed 2026-12-01): title, price_raw, price_value, price_note, href, page + metadata.

What to back up:

| Path | Content | Strategy |
|---|---|---|
| `~/browser-data/data/` | Test JSONL outputs, job results, restart snapshots (~1 MB total) | Copy externally on demand; regenerable by re-running experiments |
| `~/browser-data/profiles/avito` | Persistent Firefox profile (cookies, localStorage, cache) ~10–20 MB | Copy directory; recreatable by re-running parser (hits challenge → human via VNC) |
| `~/browser-data/profiles/dev-lifecycle` | Dev/test profile for restart-recovery tests ~5 MB | Copy directory; recreatable via `tests/browser/opencode_restart_test.py` |
| `~/browser-data/logs/` | Requests log 274 KB, worker log 7 KB, restart-test log 1 KB | Copy externally on demand |
| Git repo `/home/bliss/web_lab` | All code, configs, documentation, experiment reports, ADRs | `git push origin main` — verified working |

Backup procedure (manual, on demand):
```bash
cd /home/bliss/web_lab && GIT_SSH_COMMAND='ssh -o BatchMode=yes -o ConnectTimeout=10 -o ServerAliveInterval=5 -o ServerAliveCountMax=3' git push origin main
tar -czf /tmp/browser-data-backup-$(date +%F).tar.gz ~/browser-data/data ~/browser-data/profiles ~/browser-data/logs
# move tar to external host / USB
```
Recovery: git clone for code/config/docs; extract profiles/data/logs from tar; missing profile recreatable via parser run; missing data regenerable via experiments.
Not backed up: full microSD image, Debian base system (reinstallable via apt), VPN gateway config (external).
Decision: no automated/periodic backups — testing environment with no live data; all critical IP is in Git.

### 4.8 Rollback — documented
- `git revert <commit>` for a bad change (recommended after push).
- `git reset --hard <commit>` locally before push if needed.
- Origin push verified working for all commits above.
- Worker keeps code it started with, so restart explicitly (`--stop`) after code changes before trusting a rollback at runtime.

## 5. Current environment snapshot (2026-12-30)

- Disk: `/dev/mmcblk0p2` 58G total, ~35G free, 39 % used (df -P /).
- Memory: 8062 MB total per free -m; MemAvailable ~5.8–6.4 GB depending on Firefox state.
- Firefox/worker runtime: worker pid 50543 alive since 2026-12-30T16:24:27; Firefox pid 50558 same session throughout test re-runs.
- Pre-flight check passes both fresh and with Firefox running (see 4.3).
- Logs ~288 KB total (see 4.6).
- Data dir contents (sample): avito-search.jsonl 93,723 B; mock-avito-search.jsonl 2,692 B; ph2 cross-machine outputs; ph3 after-failure outputs; opencode restart snapshots (284 B / 212 B); empty `.requests.jsonl` placeholders for offline runs.
- No Firefox/worker survived the server restart (fresh state confirmed before re-running tests).

## 6. Open decisions (still pending)
- Avito schema extension — undecided.
- PostgreSQL — deferred until data model known.
- Docker — not installed (outside project scope for now).
- Session-flag reset (Avito cookie reset) — ask first; requires user approval.

## 7. Runbook references (AGENTS.md section 11)
- `~/.venvs/web-lab-playwright/bin/python parsing/run_avito_search.py` (needs DISPLAY=:0).
- `--pages N` pagination follows site's own page links; `--status` worker state; `--stop` explicit shutdown; `--auto-close` shutdown after job.
- Offline pipeline check: `--url file://$PWD/tests/browser/mock_avito_search.html --out ~/browser-data/data/mock-avito-search.jsonl` (no Avito traffic).
- PHASE 6 pre-flight check: `scripts/preflight_resources.sh` before parse jobs (MemAvailable >= 4 GB, Firefox RSS <= 1.5 GB, disk free >= 15%; exit 0 OK).
- VNC challenge handling: name exact parser profile window (`~/browser-data/profiles/avito`); challenge completed in user's default-profile Firefox does not help the parser.
- Never open same profile in two Firefox processes; never clear cookies/storage; shutdown explicit.

## 8. Files changed in PHASE 6 (this session)
- `scripts/preflight_resources.sh` — new pre-flight resource guardrail (committed 4fc4f7f; buggy `.py` draft deleted with user approval).
- `docs/backup-procedures.md` — new backup procedures doc (committed 3dc597f).
- `DEVELOPMENT_PLAN.md` — Phase 6 checklist fully checked; phases 0–6 closed; ADR-007 wired into AGENTS.md references.
- `AGENTS.md` — session-start step added: state active ADR-007 profile before acting; pre-flight runbook instruction added.
- `docs/decisions/ad7-explicit-permission-profiles.md` — ADR-007 Accepted.
- `projects/websites/starter-site/templates/avito_design.html` — dev-edit marker comment (cross-profile autonomy test).

## 9. Conclusion

PHASE 6 is closed (2026-12-30). Phases 0–6 are complete; per CLAUDE.md §16 the project is in the mature/maintenance state and there is no Phase 7. All eight PHASE 6 deliverables are verified: explicit permission profiles ADR-007 Accepted; task isolation via profile_lock_test PASS; resource-limit pre-flight PASS; automated tests PASS (profile lock, worker reliability 5/5 mock, cross-machine control); error recovery documented and verified; logging measured at 288 KB with no rotation needed; backup procedures documented (no live data, copy-on-demand); rollback documented via git revert/reset with verified origin push. No live Avito traffic was initiated; all validation used the offline mock page. Next logical steps: Avito schema extension research, or starting a new experiment cycle.