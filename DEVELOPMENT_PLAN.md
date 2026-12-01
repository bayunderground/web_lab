# DEVELOPMENT_PLAN.md — Web Lab

Current phase, status and open decisions. Rules live in CLAUDE.md; this file holds progress.
Rule: mark a step done only when it has actually been verified, and note how.

## Current status

- **Current phase:** PHASE 0 closed, PHASE 1 core verified (one leftover). Avito parsing (Phase 3 core) works as a test workflow.
- **Last updated:** 2026-12-01
- **First action for a new session:** PHASE 1 leftovers — apply the detached-holder pattern to the parse runner ("browser stays open" deviation, CLAUDE.md 6.6), then the user's VNC check-off. (User-confirmed order, 2026-12-01.)

## Runtime reference (Raspberry Pi `pi5home`)

- Parse: `~/.venvs/web-lab-playwright/bin/python parsing/run_avito_search.py [--pages N] [--auto-close] [--max-wait SECONDS]`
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
- Avito parse: `parsing/run_avito_search.py` PASS — 2026-11-27 (1 page, 50 rows), 2026-12-01 (2 pages via site pagination links, 100 rows, 0 duplicate hrefs, 100/100 prices normalized).
- Schema v0 confirmed by user 2026-12-01: `title, price_raw, price_value, price_note, href, page` + metadata. Raw kept beside normalized. Recorded in `docs/decisions/avito-parsing-options.md`.
- Human intervention via VNC: user completed Avito security checks through VNC (2026-11-25, and 2026-11-27 after a wrong-window mistake — the runbook now names the exact window).

## Known behavior / gotchas

- Avito serves a self-resolving security check: first document status 439 with full, valid content. Success is validated by content, not HTTP status.
- The avito profile gets flagged every few days → challenge page on every run. Recovery: delete the Avito cookies from the profile (exact command in `docs/experiments/avito-access-recovery-2026-11-27.md`, "Recovery procedure"). **Policy: ask the user before each reset** (user decision 2026-12-01).
- Few requests to Avito — user rule, to avoid the anti-bot.
- Never mask `navigator.webdriver`, never solve challenges (CLAUDE.md 8.3). The Avito official API is excluded (user decision 2026-11-25).
- Two Firefox profiles must not be confused: `~/.config/mozilla/firefox/dv1kd7y1.default-esr` is the user's own; `~/browser-data/profiles/avito` is the parser's.
- `git push` to `git@github-web-lab` can hang on a stale SSH connection (~18 min observed 2026-12-01). Kill it and retry with `GIT_SSH_COMMAND='ssh -o BatchMode=yes -o ConnectTimeout=10 -o ServerAliveInterval=5 -o ServerAliveCountMax=3'`.

## Phase checklist

- [x] PHASE 0 — Environment audit (closed 2026-12-01)
  - [x] Raspberry Pi read-only audit (2026-11-25, `docs/experiments/phase0-pi-audit.md`)
  - [x] Ubuntu PC audit (2026-12-01, read-only over SSH, `docs/experiments/phase0-dell-audit.md`) — key findings: disk 96% full, Playwright browsers not fetched, no VPN on the PC, Firefox = snap 161 + manual Beta 162.0b3, PostgreSQL 16 on localhost, repo 2 commits behind the Pi with HTTPS remote.
  - [x] Avito reachability — resolved: works via browser + profile; blocks were 403/429/439 (session-state / rate limit), cause documented.
- [ ] PHASE 1 — Browser laboratory
  - [x] Firefox installation (ESR 153.7.0esr), profile creation, persistent profile, Playwright on ARM64, browser control, DOM inspection, profile locking
  - [x] VNC human intervention (user-verified during security checks)
  - [x] Recovery after OpenCode restart (2026-12-01): live browser state (session cookie, localStorage) survived a client restart with a detached holder process; `opencode serve` restart inferred, not tested. `docs/experiments/opencode-restart-recovery-2026-12-01.md`
  - [ ] Browser stays open after a task (scripts currently close it — known deviation from CLAUDE.md 6.6; runner keeps it open unless `--auto-close`)
- [ ] PHASE 2 — OpenCode integration (both machines, no conflicting profile control)
- [ ] PHASE 3 — Avito parsing
  - [x] Connectivity, VPN behavior, DOM inspection, data identification, browser extraction, pagination, structured output (schema v0), human intervention
  - [ ] Research questions + schema extension (seller, location, ad date, item id)
  - [ ] Reliability: repeated runs, duplicate detection over time, partial failures
- [ ] PHASE 4 — Website development
- [ ] PHASE 5 — Optimization
- [ ] PHASE 6 — Controlled autonomy

## Next steps

1. PHASE 1 leftovers: apply the detached-holder pattern (proven 2026-12-01) to `parsing/run_avito_search.py` — fixes the "browser stays open" deviation (CLAUDE.md 6.6) and makes parse runs survive OpenCode restarts; then the user's VNC check-off. Optional stronger recovery test: restart `opencode serve` itself and re-verify.
2. `domains-to-cidr` gaps (user's project `~/domains-to-cidr`): `failed-domains.txt` lists Avito CDN hosts that never resolve (the `www.`-prefixed names are wrong; `*.img.avito.st` resolves); `networks.txt` holds /24 entries while the tool docs say /20. VPN exception design: VPN on for LIVE, Avito networks as exceptions, user adds them manually.
3. PHASE 2: browser control from both machines, profile locking across SSH. PC-side prerequisites from the audit: fetch Playwright browsers (needs disk space) and align the Playwright version with the Pi.
4. PHASE 3: research questions → schema extension; reliability runs.

## Open decisions

- Session-flag reset: **ask the user for approval on every reset** (2026-12-01).
- Avito research questions and schema extension: _undecided_ (schema v0 confirmed; extensions need the user's decision).
- Python web framework (FastAPI, Flask, Django): _Phase 4_.
- PostgreSQL: _deferred until the data model is known_.
- Backups (CLAUDE.md 6.7): _deferred_ — testing environment, no live data.
- Docker: not installed; no need identified.

## Decision records and experiment reports

- `docs/decisions/avito-parsing-options.md` — parsing options + schema v0 (confirmed 2026-12-01).
- `docs/experiments/phase0-pi-audit.md` — Pi audit (2026-11-25).
- `docs/experiments/phase0-dell-audit.md` — Ubuntu PC audit (2026-12-01).
- `docs/experiments/opencode-restart-recovery-2026-12-01.md` — browser survives OpenCode restart (2026-12-01).
- `docs/experiments/avito-access-recovery-2026-11-27.md` — root cause, recovery procedure, runbook (2026-11-27).
