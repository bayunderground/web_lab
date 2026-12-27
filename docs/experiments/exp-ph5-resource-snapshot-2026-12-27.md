# Experiment: PHASE 5 resource snapshot — offline mock parse (2026-12-27)

## Objective

Measure actual resource consumption of the verified parse pipeline on the
Raspberry Pi `pi5home` during a real job: browser startup + 1-page navigation +
extraction + structured output. CLAUDE.md 13.4 requires recording RAM,
CPU, duration, disk usage and browser process count before/after/during tasks.

Configuration follows the verified offline pipeline check (no Avito traffic):
`--url file://$PWD/tests/browser/mock_avito_search.html --out ...` (runbook,
AGENTS.md 11). No live Avito traffic, so no anti-bot risk.

## Configuration

- Machine: pi5home (Raspberry Pi 5, aarch64, 8 GB RAM, mmcblk0p2 microSD,
  Debian 13 trixie)
- Worker model: detached worker owns headed Firefox on `~/browser-data/profiles/avito`
  (CLAUDE.md 6.4-6.6, `parsing/run_avito_search.py`)
- Job: 1 page from `tests/browser/mock_avito_search.html` (6 expected rows)
- Output: `~/browser-data/data/ph5-mock-avito.jsonl` (outside Git)
- Request log: `~/browser-data/data/ph5-mock-avito.requests.jsonl`
- Sampler script: `/tmp/opencode/ph5_resource_sampler.py` (temp; samples every
  2 s: MemAvailable, /proc/stat CPU%, Firefox count + summed VmRSS)

## Results (FACT)

The run spawned a new worker (pid 71743; Firefox pid 71758 holds the profile).
Job result: **PASS**, 6 rows extracted and validated.

| Metric | Value |
|--------|-------|
| Duration (job start → finish) | 14.2 s |
| Exit code | 0 |
| Rows extracted | 6 |
| Mem total | 8062 MB |
| Mem available before | 5414 MB |
| Mem available min during run | 4700 MB |
| Mem available after | 4708 MB |
| Peak CPU (1m window) | 59.8 % |
| Avg CPU during run | 27.9 % |
| Firefox peak count | 8 processes |
| Firefox peak summed RSS | 937 MB |
| Firefox end RSS | 937 MB |
| Disk free (/) before | 37.33 GiB |
| Disk free (/) after | 37.33 GiB |

The worker stays open after the job (default behavior per CLAUDE.md 6.6;
shutdown explicit via `--stop`). Peak Firefox RSS ~937 MB is roughly 11-12 %
of Pi RAM; memory headroom stayed above 4.7 GB throughout.

## Notes

- All 8 validity checks passed (`not_blocked`, `cards_found`,
  `pagination_complete`, cards-per-page, titles, prices, hrefs, unique hrefs,
  normalized prices).
- Disk unchanged during the run; logs remain small (~288 KB under
  `browser-data/logs`).
- Raw Avito real-run resource numbers were not measured (user rule: few
  requests to Avito); this snapshot uses the local mock page instead.

## Next step

Consolidate technology decisions (browser stack, framework, storage,
worker model) into a decision record — PHASE 5 deliverable
(`docs/decisions/technology-decisions-2026-12-27.md`).