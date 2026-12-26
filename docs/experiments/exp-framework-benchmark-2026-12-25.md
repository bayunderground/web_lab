# Experiment: Flask vs FastAPI benchmark (PHASE 4 website development)

Date: 2026-12-25
Hardware: Raspberry Pi 5, aarch64 (pi5home)
Python: 3.13.5 (system)

## Objective

Compare Flask (3.1.1) and FastAPI (with uvicorn) for the first website of the
Website Development module. Test on identical minimal apps: one Jinja2 HTML page
plus one JSON endpoint, same 50-item payload, same request volume.

## Configuration

- Apps: minimal single-page apps under
  `projects/websites/framework-bench/` (`flask_app.py`, `fastapi_app.py`).
- Flask runs its development server (werkzeug); FastAPI runs under uvicorn.
- Both single process, `debug=False`, bound to `127.0.0.1` only (CLAUDE.md 12.2).
- 100 sequential requests per endpoint (plus 5 warmup requests each).
- Startup measured from process launch to the first successful HTTP response.
- Memory measured as VmRSS of the main server process after the run.

## Procedure

1. Created a project-local venv (`projects/websites/framework-bench/.venv`,
   git-ignored via `.venv/` in the root .gitignore) and installed Flask 3.1.1,
   FastAPI, uvicorn, Jinja2 (latest).
2. Ran `benchmark.py`, which started each app as a subprocess, waited for
   readiness, sent 5 warmup requests, then 100 requests each to `/` (HTML) and
   `/api/items` (JSON), recording per-request latency, response byte counts and
   final VmRSS. Apps ran sequentially; ports 5001 (Flask) and 8001 (FastAPI).

## Results (FACT)

| Metric | Flask | FastAPI |
|--------|-------|---------|
| Startup time | 0.284 s | 0.537 s |
| HTML avg ms (100 req) | 1.53 | 1.63 |
| JSON avg ms (100 req) | 1.20 | 1.97 |
| RSS after run | 33.3 MB | 48.7 MB |
| HTML bytes | 2867 | 2867 |
| JSON bytes | 4544 | 3343 |

- All requests succeeded (HTTP 200) for both apps.
- Median latencies were lower than averages in all cases; min/max values were
  within the same ballpark for both apps.

## OBSERVATION

- Flask was faster on startup, HTML latency and JSON latency, and used less
  memory (33 MB vs 49 MB).
- The JSON payload differed in size (4544 vs 3343 bytes) — FastAPI's default JSON
  serialization is more compact; this is a serialization detail, not a
  performance issue.

## INFERENCE (preliminary, needs user confirmation)

- For this small-site prototype, Flask (with Jinja2) is the simpler and
  lower-resource choice: fewer dependencies (Flask + Jinja2 vs FastAPI +
  uvicorn + Jinja2 integration), faster startup, lower memory, comparable
  latency.
- FastAPI still provides async capabilities and auto-generated OpenAPI docs,
  which may matter for a future API-backed site.
- The next step should be the framework decision recorded in DEVELOPMENT_PLAN.md
  (Python web framework open decision), then design reproduction on top of the
  chosen stack.

## Next experiment

- Decide the PHASE 4 web framework based on this data plus project needs
  (traditional multipage sites vs JSON APIs).
- Build the design-reproduction page for the Avito layout (header, card grid,
  blue accent, responsive behavior) on top of the chosen stack.
