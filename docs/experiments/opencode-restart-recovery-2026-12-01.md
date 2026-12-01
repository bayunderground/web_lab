# Experiment: browser survival across an OpenCode restart

Date: 2026-12-01
Hardware: Raspberry Pi 5 (8 GB), pi5home, aarch64
OS: Debian 13 (trixie)
Software: Playwright 1.65.2 (venv `~/.venvs/web-lab-playwright`), its Firefox build
(observed binary path `~/.cache/ms-playwright/firefox-1572/firefox/firefox`),
OpenCode client v2.4.2 + `opencode serve --service`
Labels: FACT = observed here. INFERENCE = reasoned from observed facts, not tested.

## Objective

Verify CLAUDE.md section 16: "Browser state survives OpenCode restarts", using
the smallest possible mechanism — a browser holder process detached from the
OpenCode process tree (the seed of the future browser service, CLAUDE.md 6.4).
Live browser state includes short-lived session cookies, which the earlier
profile test showed do NOT survive a browser restart.

## Configuration

- Test script: `tests/browser/opencode_restart_test.py` (new).
- Test profile: `~/browser-data/profiles/dev-lifecycle` (new, mode 700). The
  avito parsing profile was not touched.
- Page served from a built-in local HTTP server on 127.0.0.1 — no external
  network requests, no Avito traffic.
- Markers set in the page: session cookie `wl_restart_test=session-alive`
  (no expiry) and `localStorage.wl_restart_test=alive`.
- Holder started detached: `setsid nohup ... start &` from an OpenCode shell.

## Procedure

1. Start the holder; record holder PID, Firefox PID and a "before" snapshot
   (cookie, localStorage, title).
2. Restart OpenCode (user action).
3. Take an "after" snapshot; compare Firefox PID and markers.

## Results

- FACT: holder PID 72953, PPID 1, own session/process group — fully detached
  from the OpenCode process tree. Firefox PID 72973, profile `dev-lifecycle`.
- FACT: "before" snapshot 17:33:34 UTC — cookie `wl_restart_test=session-alive`,
  localStorage `wl_restart_test=alive`, Firefox PID 72973.
- FACT: the OpenCode client was restarted between the snapshots: a new
  `opencode` process (PID 73458) started 17:34:19 UTC.
- FACT: "after" snapshot 17:34:39 UTC — Firefox PID 72973 unchanged, session
  cookie and localStorage marker still present. `status` check: PASS.
- FACT: `opencode serve --service` (PID 67021, PPID 1, started before the test)
  was NOT restarted — the user's restart cycled the client, not the daemon.
- FACT: holder and serve daemon are both in cgroup
  `user-1000.slice/session-18.scope` (the login session scope); the serve
  daemon is not a systemd-managed unit.

## Resource consumption

- FACT: holder Python 36 MB RSS, Playwright driver 102 MB RSS,
  Firefox 412 MB RSS (~550 MB for one headed automated Firefox).
- FACT: system RAM during test: 1.8 GiB used of 7.9 GiB.

## Problems

- The first `git push` of this session hung for ~18 min on a stale SSH
  connection to `git@github-web-lab` (the `github-web-lab` alias of
  github.com). A fresh SSH connection worked immediately; killing the stuck
  push and retrying with `GIT_SSH_COMMAND='ssh -o ConnectTimeout=10
  -o ServerAliveInterval=5 -o ServerAliveCountMax=3'` pushed fine. Use bounded
  SSH options when pushing.

## Conclusion

- VERIFIED (FACT): live browser state (session cookie, localStorage) survives
  an OpenCode **client** restart when the browser is owned by a detached
  holder process.
- INFERENCE: it would also survive a restart of the `opencode serve` daemon,
  because the holder is not one of its descendants (PPID 1) and no systemd
  unit would sweep it. Not tested end-to-end.
- LIMITATION (FACT): a login/logout of the desktop session would kill the
  holder and Firefox (same session scope). That is machine-level, out of scope
  for CLAUDE.md 16.

## Next experiment

Optional stronger test: restart `opencode serve --service` itself and re-run
`status` + `probe`. Then apply the detached-holder pattern to the real parse
runner (this is also the fix for the "browser stays open" deviation, Phase 1).
