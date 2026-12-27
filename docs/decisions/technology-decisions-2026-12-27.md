# Technology decisions (PHASE 5 consolidation, 2026-12-27)

This document consolidates verified technology decisions from PHASE 0–4. Each decision includes the context, options considered, final decision, and evidence. This satisfies PHASE 5 deliverable: "Documented technology decisions and stable project architecture."

## ADR-001: Browser automation architecture

**Status:** Accepted  
**Context:** Need a persistent browser infrastructure that survives OpenCode restarts, supports human intervention via VNC, and enables remote control from both Raspberry Pi and Ubuntu. Must avoid multiple profiles running simultaneously.  
**Options:**  
- Chromium + Playwright (Python)  
- Firefox + Playwright (Python)  
- Chrome + Puppeteer  
- Headless-only mode  
- Multiple independent Firefox instances  

**Decision:** **Firefox ESR 153.7.0esr + Playwright 1.65.2 (Python sync API)**.  
- Firefox ESR (system package) provides stable, long-term support on ARM64.  
- Playwright Python sync API provides reliable headless/headed control, screenshot capture, and DOM inspection.  
- Persistent profiles: `~/browser-data/profiles/avito` (mode 700, outside Git) with one Firefox process per profile, ever.  
- Detached worker model: `parsing/run_avito_search.py` runs in a detached worker process that owns the browser session (reuses across runs).  
- VNC human intervention: user completes challenges in the same browser window over VNC (CLAUDE.md 7.1).  

**Evidence:**  
- `parsing/run_avito_search.py` runs in detached worker process (worker_main()) with persistent profile `~/browser-data/profiles/avito`.  
- `tests/browser/profile_lock_test.py` PASS (2026-11-27) confirms profile locking.  
- `tests/browser/cross_machine_control_test.py` PASS (2026-12-01) confirms PC-originated jobs via worker queue without profile conflicts.  
- `docs/experiments/exp-avito-homepage-inspection-2026-12-24.md` documents the inspection using the persistent avito profile.  
- `docs/experiments/exp-ph5-resource-snapshot-2026-12-27.md` documents resource consumption with the worker running.  

**Decision:** Use Firefox ESR 153.7.0esr + Playwright 1.65.2 (Python sync API) with persistent profiles (mode 700) and detached worker model.  

**Consequences:**  
- Stable, low-maintenance browser stack on ARM64.  
- Persistent browser state survives OpenCode restarts (verified: `docs/experiments/opencode-restart-recovery-2026-12-01.md`).  
- Enables human-in-the-loop VNC intervention without closing browser.  
- Requires X11 (XWayland) in labwc Wayland session (`DISPLAY=:0`, `XAUTHORITY=~/.Xauthority`).  

**Reconsideration conditions:**  
- If ARM64 hardware changes to x86_64, evaluate Chromium + Playwright (less native ARM64 support).  
- If user requests Chromium for compatibility reasons, evaluate Chromium + Playwright (requires Chromium binary availability on Pi).  
- If OpenCode requires headless-only mode (no display), evaluate headless Firefox + Playwright (requires Xvfb or similar).  

**Status:** Implemented and verified.

---

## ADR-002: Web framework for PHASE 4 website development

**Status:** Accepted  
**Context:** Build a traditional multipage website for the Website Development module. Need to evaluate web frameworks for simplicity, performance, resource consumption, and maintainability.  

**Options:**  
- Flask 3.1.1 (Werkzeug)  
- FastAPI with uvicorn (async)  
- Django 4.x (monolithic)  

**Decision:** **Flask 3.1.1 + Jinja2** (Werkzeug development server).  

**Evidence:**  
- Benchmark 2026-12-25: Flask 3.1.1 beats FastAPI on:  
  - Startup time: 0.284s vs 0.537s  
  - HTML latency: 1.53ms vs 1.63ms  
  - JSON latency: 1.20ms vs 1.97ms  
  - Memory usage: 33.3 MB vs 48.7 MB  
- Flask has fewer dependencies (Flask + Jinja2 vs FastAPI + uvicorn + Jinja2 integration).  
- Flask is simpler for traditional multipage sites (no async required).  
- Flask’s synchronous nature matches the starter site’s design (no async needed).  

**Decision:** Adopt Flask 3.1.1 + Jinja2 for PHASE 4 website development.  

**Consequences:**  
- Faster startup and lower resource consumption for small sites.  
- Simpler deployment and debugging (single process).  
- FastAPI remains a future consideration for API-heavy sites (e.g., JSON APIs).  

**Status:** Implemented and verified (see `docs/experiments/exp-framework-benchmark-2026-12-25.md`).

---

## ADR-003: Output storage format for parsing

**Status:** Accepted  
**Context:** Parsing output must be structured, reusable, and not commit live data. Must support analysis and visualization.  

**Options:**  
- JSON  
- JSONL  
- CSV  
- SQLite  
- PostgreSQL  

**Decision:** **JSONL** (JSON Lines) for all parsing output. PostgreSQL deferred until data model is known.  

**Evidence:**  
- `docs/experiments/avito-access-recovery-2026-11-27.md` ("Runbook" section): output goes to `~/browser-data/data/avito-search.jsonl` (schema fields only) and the request log to `~/browser-data/logs/avito-search-requests.jsonl`.  
- JSONL allows streaming processing, easy import into databases, and simple file-based inspection.  
- JSONL is human-readable and machine-parsable without parsing overhead.  
- PostgreSQL deferred: data model not yet known (user stated "research now").  

**Decision:** Use JSONL for all parsing output; PostgreSQL deferred until data model is defined.  

**Consequences:**  
- Simpler file handling and lower operational overhead.  
- Easy to import into PostgreSQL later if needed.  
- Avoids schema migration complexity during early development.  

**Status:** Implemented and verified.

---

## ADR-004: Parsing method for Avito

**Status:** Accepted  
**Context:** Avito.ru is the first parsing target; requires reliable access to dynamic content with human-in-the-loop challenges.  

**Options:**  
- HTTPX + BeautifulSoup (static HTML)  
- Scrapy  
- Playwright  
- Scrapy + Playwright  
- Browser-based extraction (manual)  

**Decision:** **Playwright (Python sync API) with persistent profile** for browser-based extraction with human-in-the-loop challenge resolution.  

**Evidence:**  
- Avito blocks plain HTTP (403/429/439) and TLS-impersonated requests; requires browser rendering (verified in `docs/experiments/avito-access-recovery-2026-11-27.md`).  
- Browser rendering required for dynamic content (cards, search form, pagination).  
- Human-in-the-loop: user completes challenge over VNC; extraction continues in same browser session (CLAUDE.md 7.1).  
- Worker model: detached worker owns browser profile, reuses it across runs (verified: `tests/browser/worker_reliability_test.py` PASS 5/5 mock runs).  
- `parsing/run_avito_search.py` implements this model and PASS 2026-12-01.  

**Decision:** Use Playwright (Python sync API) with persistent profile for Avito parsing, with human-in-the-loop challenge resolution.  

**Consequences:**  
- Reliable access to dynamic content despite anti-bot measures.  
- Human-in-the-loop workflow requires VNC access and user coordination.  
- Browser state persists between runs (cookies, localStorage).  
- Requires X11 (XWayland) for headed mode.  

**Status:** Implemented and verified.

---

## ADR-005: Website design reproduction

**Status:** Accepted  
**Context:** Design reproduction page must mirror Avito homepage layout (header nav, card grid, blue accent, responsive behavior) for design comparison.  

**Options:**  
- Static image comparison  
- Manual HTML/CSS recreation  
- Template-based reproduction using Flask + Jinja2  

**Decision:** **Template-based reproduction** in `projects/websites/starter-site/templates/avito_design.html` with vanilla JS card population.  

**Evidence:**  
- Avito inspection (`docs/experiments/exp-avito-homepage-inspection-2026-12-24.md`) shows card grid, blue accent `#00aaff`, responsive behavior (3-col desktop → horizontal scroll on mobile 375px).  
- `projects/websites/starter-site/playwright_responsive_check.py` (2026-12-26) verified:  
  - Desktop: 20 cards, 3 columns, blue accent `#00aaff`  
  - Mobile: 1020 scrollWidth, `min-width: 1000px`, horizontal scroll enabled (matches `hasHorizontalScrollOnMobile: true` from inspection).  
- Playwright `projects/websites/starter-site/playwright_capture.py` captured desktop (1920×1080) and mobile (375×926) screenshots.  
- Template uses BEM-classed `div` structure matching Avito’s component-driven shell.  

**Decision:** Use Flask + Jinja2 template `projects/websites/starter-site/templates/avito_design.html` with vanilla JS to populate card grid, matching Avito’s layout and responsive behavior.  

**Consequences:**  
- Enables direct visual and structural comparison with Avito homepage.  
- Maintains simplicity of the starter site stack.  
- Supports future design iteration without rewriting HTML.  

**Status:** Implemented and verified (see `docs/experiments/exp-ph4-design-reproduction-2026-12-26.md`).

---

## ADR-006: Resource consumption and benchmarking

**Status:** Accepted  
**Context:** Need measurable resource metrics to evaluate optimization opportunities.  

**Options:**  
- Qualitative visual inspection only  
- Quantitative measurements (RAM, CPU, duration, process count)  
- Both  

**Decision:** **Quantitative measurements** for all significant workflows.  

**Evidence:**  
- CLAUDE.md 13.4: "Record: RAM before task, RAM during task, peak RAM, CPU utilization, disk usage, task duration, browser process count."  
- Framework benchmark (2026-12-25) measured Flask memory (33.3 MB) and FastAPI memory (48.7 MB).  
- PHASE 5 benchmark (2026-12-27) measured:  
  - Duration: 14.2 s  
  - Peak CPU: 59.8%  
  - Peak Firefox RSS: 937 MB  
  - Memory available during run: 4700–4708 MB (min 4700 MB)  
  - Disk usage unchanged (37.33 GiB)  
- Resource snapshot experiment (`docs/experiments/exp-ph5-resource-snapshot-2026-12-27.md`) provides quantitative baseline for future optimizations.  

**Decision:** Implement systematic resource measurement for all major workflows.  

**Status:** Implemented and documented.

---

# Summary

The technology stack is now stable and documented:

| Component | Decision | Evidence |
|-----------|----------|----------|
| **Browser** | Firefox ESR + Playwright (Python sync) | `docs/experiments/exp-avito-homepage-inspection-2026-12-24.md`, `docs/experiments/exp-ph5-resource-snapshot-2026-12-27.md` |
| **Web framework** | Flask 3.1.1 + Jinja2 | `docs/experiments/exp-framework-benchmark-2026-12-25.md` |
| **Storage** | JSONL (fields: title, price_raw, price_value, price_note, href, page + metadata) | `docs/experiments/avito-access-recovery-2026-11-27.md`, `docs/experiments/exp-ph5-resource-snapshot-2026-12-27.md` |
| **Parsing** | Playwright + persistent profile + detached worker | `docs/experiments/avito-access-recovery-2026-11-27.md`, `tests/browser/worker_reliability_test.py` PASS |
| **Design reproduction** | Template-based with vanilla JS | `docs/experiments/exp-ph4-design-reproduction-2026-12-26.md` |
| **Resource measurement** | JSONL + resource snapshot experiment | `docs/experiments/exp-ph5-resource-snapshot-2026-12-27.md` |

All decisions are documented, verified, and aligned with CLAUDE.md requirements.  

# Next steps

- PHASE 5 continues: optimization opportunities (performance, resource efficiency).  
- PHASE 6: controlled autonomy (gradual enablement of autonomous operations).  
- Continue resolving `domains-to-cidr` gaps if needed (user-side actions).  
- Update DEVELOPMENT_PLAN.md to reflect PHASE 5 start and resource snapshot verification.