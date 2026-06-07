# InsightForge — Project Checklist & Sprint Plan

> **For AI agents:** Read this FIRST. It tells you exactly what's built, what's empty, and what to build next.
> 
> **Status legend:** `[x]` Done (tested) · `[/]` In progress · `[ ]` Not started · `[~]` Placeholder file exists but empty

---

## Current State Summary

**Session 1 completed:** 2026-05-08
**Built:** 14 files with real code (855 lines total)
**Empty placeholders:** 34 files (created but contain no logic)
**Tests:** 22/22 safety tests passing
**Venv:** uv, Python 3.12.10, 73 packages installed

---

## File Status Map

> If a file says `[~] EMPTY` — that's YOUR job to fill it in. The file exists but has no code.

### engine/connector/ — ✅ COMPLETE
- [x] `ssh_tunnel.py` (63 lines) — SSH context manager, PEM + password auth
- [x] `db_factory.py` (96 lines) — Multi-DBMS engine factory, safe query runner
- [x] `safety.py` (71 lines) — Read-only guard, blocks 15 write patterns
- [x] `__init__.py` (11 lines) — Public API exports

### engine/schema/ — ✅ COMPLETE
- [x] `fetcher.py` (113 lines) — Multi-DB schema extraction → 5 CSVs per DB
- [x] `dialect_queries.py` (140 lines) — MySQL, PostgreSQL, SQLite schema SQL
- [x] `__init__.py` (2 lines)
- [~] `relationship_mapper.py` — EMPTY (auto-detect JOINs from FKs — Phase 2)

### engine/storage/ — ✅ COMPLETE (except Gold)
- [x] `bronze.py` (53 lines) — Raw CSV archival with timestamps
- [x] `silver.py` (115 lines) — DuckDB manager with upsert + incremental fetch
- [x] `__init__.py` (3 lines)
- [~] `gold.py` — EMPTY (aggregated analytics tables — Phase 2)

### engine/analyse/ — 🟡 PARTIAL (1 of 4 built)
- [x] `slicer.py` (78 lines) — WTD/MTD/YTD date ranges + frequency filter
- [~] `aggregator.py` — EMPTY (completion %, scores per site/zone — Phase 2)
- [~] `anomaly.py` — EMPTY (rolling Z-score for alerts — Phase 2)
- [~] `profiler.py` — EMPTY (data profiling/stats — Phase 3)
- [~] `__init__.py` — EMPTY (needs exports after aggregator is built)

### engine/clean/ — 🔴 NOT BUILT
- [~] `universal.py` — EMPTY (10-step cleaning pipeline — Phase 2)
- [~] `__init__.py` — EMPTY

### engine/ingest/ — 🔴 NOT BUILT
- [~] `universal.py` — EMPTY (CSV/Excel/JSON file loader — Phase 2)
- [~] `__init__.py` — EMPTY

### engine/report/ — 🔴 NOT BUILT
- [~] `renderer.py` — EMPTY (Jinja2 HTML render — Phase 3)
- [~] `mailer.py` — EMPTY (SMTP send with attachments — Phase 3)
- [~] `excel_builder.py` — EMPTY (multi-sheet Excel generator — Phase 3)
- [~] `__init__.py` — EMPTY

### frontend/ — 🔴 NOT BUILT
- [~] `app.py` — EMPTY (Streamlit main entry — Phase 4)
- [~] `pages/01_dashboard.py` — EMPTY
- [~] `pages/02_connections.py` — EMPTY
- [~] `pages/03_schema_explorer.py` — EMPTY
- [~] `pages/04_query_manager.py` — EMPTY
- [~] `pages/05_template_builder.py` — EMPTY
- [~] `pages/06_scheduler.py` — EMPTY
- [~] `pages/07_ai_research.py` — EMPTY
- [~] `components/blocks.py` — EMPTY

### ai_sandbox/ — 🔴 NOT BUILT (Phase 5)
- [~] `ollama_client.py` — EMPTY
- [~] `schema_analyst.py` — EMPTY
- [~] `query_proposer.py` — EMPTY
- [~] `privacy_sampler.py` — EMPTY
- [~] `sandbox_db.py` — EMPTY
- [~] `__init__.py` — EMPTY

### templates/ — 🔴 NOT BUILT
- [~] `base.html` — EMPTY (base Jinja2 layout — Phase 3)
- [~] `daily_pulse.html` — EMPTY
- [~] `weekly_summary.html` — EMPTY

### tests/ — 🟡 PARTIAL (1 of 4 built)
- [x] `test_safety.py` (70 lines) — 22 tests, ALL passing
- [~] `test_schema_fetcher.py` — EMPTY
- [~] `test_cleaning.py` — EMPTY
- [~] `test_aggregator.py` — EMPTY

### config & docs — ✅ COMPLETE
- [x] `.gitignore`, `.env.example`, `requirements.txt`, `README.md`, `AGENTS.md`
- [x] `start_command_center.bat`
- [x] `clients/holihealth/config.yaml`
- [x] `clients/holihealth/queries/weekly_report.sql`
- [~] `clients/holihealth/transforms/status_map.yaml` — EMPTY

### .agent/ memory — ✅ COMPLETE
- [x] `CONTEXT_FOR_AI.md`, `system_prompt.md`
- [x] `memory/checklist.md` (this file), `memory/timeline.log.md`
- [x] `context/current_client.yaml`

---

## Sprint Plan

### Sprint 1 — Connect & First Fetch (NEXT SESSION)
**Prerequisite:** User must fill `.env` with real SSH/MySQL credentials
**Goal:** Prove the pipeline works end-to-end with real data

| Task | File | Details |
|------|------|---------|
| Test SSH tunnel | — | Run `open_tunnel()` → verify connection |
| Run first query | `weekly_report.sql` | Execute against production MySQL |
| Save Bronze | `bronze.py` | Already built — save raw CSV |
| Write Silver | `silver.py` | Already built — store in DuckDB |
| Verify data | — | Compare row counts with V1 manual download |

**Estimated time:** 1 session (2-3 hours)

### Sprint 2 — Clean & Analyse
**Goal:** Clean raw data + build analytics

| Task | File | Details |
|------|------|---------|
| Build cleaning pipeline | `engine/clean/universal.py` | 10 steps: snake_case, date cast, status map, JSON flatten, dedup, nulls, types, 1NF, validate, log |
| Build file ingester | `engine/ingest/universal.py` | Load CSV/Excel/JSON with encoding detection |
| Build aggregator | `engine/analyse/aggregator.py` | Completion %, scores per site/zone/user |
| Build anomaly detector | `engine/analyse/anomaly.py` | Rolling Z-score, threshold alerts |
| Build Gold layer | `engine/storage/gold.py` | Pre-computed analytics tables |
| Build relationship mapper | `engine/schema/relationship_mapper.py` | Auto-detect JOINs from foreign keys |
| Write tests | `tests/test_cleaning.py`, `tests/test_aggregator.py` | Verify cleaning + scoring accuracy |

**Estimated time:** 2-3 sessions

### Sprint 3 — Report & Email
**Goal:** Automated email reports with Excel attachments

| Task | File | Details |
|------|------|---------|
| Build Jinja2 renderer | `engine/report/renderer.py` | Render HTML from template + data |
| Build SMTP mailer | `engine/report/mailer.py` | Send email with HTML body + Excel attachment |
| Build Excel builder | `engine/report/excel_builder.py` | Multi-sheet: Raw Data + Analytics + Summary |
| Port V1 email template | `templates/base.html` | Adapt the existing notebook email to Jinja2 |
| Build daily template | `templates/daily_pulse.html` | Daily summary format |
| Build weekly template | `templates/weekly_summary.html` | Weekly audit format |
| Build status_map | `clients/holihealth/transforms/status_map.yaml` | INT→label mapping config |

**Estimated time:** 2 sessions

### Sprint 4 — Command Center (Streamlit Frontend)
**Goal:** GUI to manage the entire pipeline without touching code

| Task | File | Details |
|------|------|---------|
| Main app entry | `frontend/app.py` | Streamlit config, sidebar, navigation |
| Dashboard | `frontend/pages/01_dashboard.py` | Pipeline status, last run, quick actions |
| Connections | `frontend/pages/02_connections.py` | Test SSH/DB connections, show status |
| Schema Explorer | `frontend/pages/03_schema_explorer.py` | Browse tables/columns from extracted schema |
| Query Manager | `frontend/pages/04_query_manager.py` | Store, edit, approve, run queries |
| Template Builder | `frontend/pages/05_template_builder.py` | Drag-and-drop email block designer |
| Scheduler | `frontend/pages/06_scheduler.py` | APScheduler cron setup + catch-up logic |
| UI Components | `frontend/components/blocks.py` | Reusable Streamlit widgets |

**Estimated time:** 3-4 sessions

### Sprint 5 — AI Sandbox (InsightForge Only)
**Goal:** Local LLM integration for query proposals

| Task | File | Details |
|------|------|---------|
| Ollama client | `ai_sandbox/ollama_client.py` | HTTP calls to local Ollama API |
| Schema analyst | `ai_sandbox/schema_analyst.py` | Feed schema to LLM, get JOIN suggestions |
| Query proposer | `ai_sandbox/query_proposer.py` | LLM proposes SQL, admin approves |
| Privacy sampler | `ai_sandbox/privacy_sampler.py` | Replace real values with synthetic before cloud AI |
| Sandbox DB | `ai_sandbox/sandbox_db.py` | Isolated DuckDB for AI experiments |
| AI Research page | `frontend/pages/07_ai_research.py` | Streamlit chat interface |

**Estimated time:** 2-3 sessions

---

## Total Remaining: ~10-13 sessions across 5 sprints

## How the 10 AM–6 PM Schedule Works

1. **Scheduler uses catch-up mode** — on startup, checks "did I miss any runs?" → fires immediately
2. **Manual trigger always available** — click "Run Now" on any report from Dashboard
3. **No hosting needed** — everything runs locally on your machine
4. **Data persists between sessions** — DuckDB + CSVs survive shutdown
5. **Incremental fetch** — after first backfill, only new rows fetched (fast, <10 seconds)
