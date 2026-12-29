# ADR-007: Explicit permission profiles for PHASE 6 controlled autonomy

**Status:** Accepted  
**Context:** PHASE 6 introduces controlled autonomy. The agent must not hold blanket permissions across all profiles, files, external services, and system configuration. We need explicit permission profiles that define, for each purpose, which actions are autonomous vs. require an explicit user ask. AGENTS.md §3 already encodes several ask-first rules (system packages, file/database deletion, browser-profile restart, deployment), but they are global — not scoped per activity or profile.  
**Options considered:**  
- Single blanket profile (simple but unsafe)  
- Multiple hardcoded profiles keyed by purpose (development / parsing / testing / system)  
- Session-scoped permissions stored in OpenCode sessions  

**Decision:** Use session-scoped, session-directory permission profiles documented under `docs/decisions/ad7-explicit-permission-profiles.md`. Four profiles:

| Profile | Directory / session | Autonomous actions | Requires explicit user ask |
|---------|---------------------|--------------------|----------------------------|
| **development** | `projects/websites/starter-site`, `tests/browser` (mock pages) | Edit project files, run local Flask dev server, run Playwright against local pages, submit mock jobs to the file-based worker queue, read/write test data under `~/browser-data/data/` | Connect to external websites (live Avito), create new Firefox profiles outside `~/browser-data/profiles/`, modify system configuration (packages, firewall, VPN), delete any data outside `tests/` or `~/browser-data/data/` test dirs |
| **parsing** | `parsing/run_avito_search.py`, worker queue `~/browser-data/data/avito-jobs/` | Submit/reuse jobs against existing profiles, read `~/browser-data/data/*.jsonl` output and `~/browser-data/logs/*.log` | Start/stop a worker on the live avito profile (`--stop` only on explicit request), create new profiles, solve CAPTCHA/challenges automatically (never), connect to Avito unless the user has initiated the specific run |
| **testing** | `tests/browser/opencode_restart_test.py`, profile `~/browser-data/profiles/dev-lifecycle` | Run restart-recovery / reliability mock tests on the dev-lifecycle profile, write test snapshots under `~/browser-data/data/` | Touch avito profile data, run live Avito jobs |
| **system** | Any location outside the project | None (everything requires approval) | All system-level changes |

**Consequences:** The agent checks its active profile before acting. When a task crosses profiles (e.g., development code change that affects parsing), the agent must complete the development profile task first, then the user explicitly switches to parsing profile. Profiles are enforced socially (documented convention) and may later be enforced technically via dedicated OpenCode sessions/worktrees per profile.  
**Reconsideration conditions:** If a user frequently overrides a profile's boundaries, tighten the profile or add new granularity.
