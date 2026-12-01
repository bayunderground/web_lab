# Phase 0: Ubuntu PC (`dell`) environment audit

Date: 2026-12-01
Method: read-only commands over SSH from the Pi (`ssh bliss@dell`). Nothing was changed on the PC.
Labels: FACT = observed in this audit. UNKNOWN = not determined here.

## Hardware and OS

- FACT: Ubuntu 24.04.4 LTS (noble), kernel 6.17.0-40-generic, x86_64.
- FACT: CPU Intel Core i5-4200U @ 1.60 GHz, 4 cores.
- FACT: RAM 7.7 GiB total, ~3.1 GiB available at audit time (4.6 GiB in use).
- FACT: disk is one LVM volume (`/dev/mapper/ubuntu--vg-ubuntu--lv`), 108 G total,
  4.4 G free, **96 % used**. Same for `/` and `/home` (one volume).
- FACT: desktop session type is Wayland.

## Installed software

- FACT: Python 3.12.3 (`/usr/bin/python3`). No `~/.venvs`.
- FACT: user pip packages (`~/.local/lib/python3.12/site-packages`):
  playwright 1.64.1, beautifulsoup4 4.12.3, lxml 5.2.1 (plus `types-*` stubs).
- FACT: Playwright browser binaries are NOT downloaded on the PC
  (no `~/.cache/ms-playwright`). The pip package alone cannot drive a browser yet.
- FACT: Git 2.43.0.
- FACT: Docker is not installed.
- FACT: Firefox: snap `firefox` 161.0-1 is installed, but the running Firefox
  process is a manually installed binary `/home/bliss/apps/firefox/firefox`,
  version **162.0b3** (Firefox Beta). The snap variant could not report its
  version in a plain SSH shell (snap mount-namespace error, benign).
- FACT: snap `chromium` 158.0.8127.36 is also installed.
- FACT: OpenCode v2.4.2 at `~/.opencode/bin/opencode`.
- FACT: PostgreSQL server 16.15 (Ubuntu package) is active, listening on
  localhost only (`127.0.0.1:5432`, `::1:5432`); `psql` client present.

## Remote access (VNC / RDP)

- FACT: `wayvnc` 0.7.2 is installed but **not running**.
- FACT: `tigervnc-viewer` 1.13.1 (VNC client) and `xvfb` 2.1.12 are installed.
- FACT: `gnome-remote-desktop` is active: RDP listening on `*:3389`.
  The PC's remote desktop is RDP, not VNC.

## Network and VPN

- FACT: `wlp8s0` (Wi-Fi) 192.168.0.105/24 UP; `enp7s0` DOWN.
- FACT: default route via 192.168.0.118 (static). DNS: 192.168.0.1 and 1.1.1.1.
- FACT: no VPN on the PC: NetworkManager shows only the Wi-Fi connection and
  loopback; no WireGuard interface. The VPN runs on the Pi only.
- UNKNOWN: what 192.168.0.118 is (router, the Pi, or another host). Not investigated.
- Listening services: sshd `0.0.0.0:22`, CUPS `127.0.0.1:631`,
  PostgreSQL `localhost:5432`, gnome-remote-desktop `*:3389`,
  systemd-resolved stubs on 127.0.0.53/54.
- Avito reachability from the PC: NOT tested (few-requests rule; not part of this audit).

## Git repository (`/var/www/mini/web_lab`)

- FACT: branch `main`, working tree clean, HEAD `7dd807c` — 2 commits behind the
  Pi (which is at `3b4b334`). Needs a pull.
- FACT: remote `origin` = `https://github.com/bayunderground/web_lab.git` (HTTPS),
  while the Pi uses the SSH remote. No upstream tracking configured
  (`git status -sb` shows plain `## main`).
- FACT: repo size 680 K; contents match the Pi's layout (AGENTS.md, CLAUDE.md,
  DEVELOPMENT_PLAN.md, docs, parsing, tests).
- FACT: no `~/browser-data` on the PC — profiles and parse output live on the Pi only.

## Limitations

- **Disk 96 % full (4.4 G free)**: Playwright browser downloads (~150–300 MB),
  profiles and datasets would eat that quickly. Cleanup or an external disk is
  needed before the PC can host browser infrastructure.
- Playwright on the PC is a library only: browsers not fetched, no automation
  tested. UNKNOWN: whether Playwright Firefox works on this machine.
- Playwright version mismatch: 1.64.1 (PC) vs 1.65.2 (Pi). Pin or align later.
- Two Firefox installations (snap 161.0-1, manual Beta 162.0b3 in `~/apps`).
  Any automation or profile decision must pick one deliberately; profiles are
  not interchangeable between installs without checking.
- HTTPS remote without upstream tracking on the PC vs SSH remote on the Pi:
  pulls work, but pushes from the PC will prompt for credentials and
  `git pull` needs an explicit `origin main`.
- PostgreSQL 16 is already running on the PC (localhost only). Noted for Phase 4/5;
  the project's "PostgreSQL deferred" decision is unchanged.

## Conclusion

The PC is a usable development machine (Python 3.12, Git, OpenCode 2.4.2, repo
present) but is **not ready to host browser infrastructure**: Playwright
browsers are missing and disk is nearly full. The Pi remains the browser and
execution server (CLAUDE.md 4.2–4.3). PHASE 0 audits are now complete.
