# InsightForge — AI Context File
# READ THIS FIRST when starting any new chat session on this project.
# This file tells you exactly where we are so you can continue without asking.

---

## What Is This Project?

InsightForge is a **reusable, multi-DBMS analytics engine** that:
- Connects to production databases via SSH tunnel (read-only, PEM key)
- Extracts and stores data (Bronze CSV → Silver DuckDB → Gold insights)
- Runs analytics (WTD/MTD/YTD), detects anomalies
- Sends formatted email reports via Jinja2 + SMTP
- Has a Streamlit Command Center (7 pages)
- Has an AI sandbox (Ollama local LLM) for query proposals

**Primary client:** Holihealth (warehouse audit system, MySQL, ~766K rows in `reports` table)

---

## Project Locations

| Project | Path | GitHub |
|---------|------|--------|
| InsightForge (Personal, Full AI) | `d:\a_Projects\InsightForge\` | Personal repo |
| Holisol_DataPipeline (Company, No AI) | `d:\a_Projects\2_holihealth\Holisol_DataPipeline\` | Company repo |

---

## Current State (as of 2026-05-08, Session 1)

### ✅ DONE — Built and Tested
- Full project folder structure (23 dirs)
- `.gitignore`, `.env.example`, `requirements.txt`
- `engine/connector/` — `ssh_tunnel.py`, `db_factory.py`, `safety.py`, `__init__.py`
- `engine/schema/` — `fetcher.py`, `dialect_queries.py`
- `engine/storage/` — `bronze.py`, `silver.py`
- `engine/analyse/` — `slicer.py`
- `.agent/memory/checklist.md` — living task tracker
- `.agent/memory/timeline.log.md` — append-only history
- `.agent/system_prompt.md` — AI rules for every session
- `.agent/context/current_client.yaml` — current client/mode state
- `clients/holihealth/config.yaml` — Holihealth DB config, status mapping, scheduler crons
- `clients/holihealth/queries/weekly_report.sql` — first approved query (V1-verified JOIN)
- `tests/test_safety.py` — **22/22 tests passing** ✅
- Virtual environment created with `uv` at `venv/`, all 72 packages installed
- `README.md` — full setup docs (uv + venv options)
- `start_command_center.bat` — Windows launcher for Streamlit

### 🔲 TODO — Next Session Should Start Here

**Phase 1 remaining (connect to real DB):**
1. User copies `.env.example` → `.env` and fills in real SSH/MySQL credentials
2. Test SSH tunnel: `venv\Scripts\python.exe -c "from engine.connector import open_tunnel, verify_connection, get_engine; ..."`
3. Run `weekly_report.sql` against production, save Bronze CSV
4. Write Silver DuckDB table with `SilverDB.write_table()`

**Phase 2 — Build cleaning pipeline:**
- `engine/clean/universal.py` — 10-step pipeline (snake_case, date cast, status map, JSON flatten)
- `engine/storage/gold.py` — aggregated analytics tables
- `engine/analyse/aggregator.py` — completion %, scores by site/zone
- `engine/analyse/anomaly.py` — rolling Z-score for alerts

**Phase 3 — Reports:**
- `engine/report/renderer.py` — Jinja2 HTML render
- `engine/report/mailer.py` — SMTP send
- `engine/report/excel_builder.py` — Excel with Raw + Analytics sheets
- `templates/` — port V1 email template to Jinja2

**Phase 4 — Command Center (Streamlit):**
- `frontend/app.py` — main entry
- 7 pages under `frontend/pages/`

**Phase 5 — AI Sandbox:**
- `ai_sandbox/` — Ollama integration
- `frontend/pages/07_ai_research.py` — chat interface

---

## Critical Technical Gotchas (MEMORIZE THESE)

| Gotcha | Fix |
|--------|-----|
| `reports.date` is **VARCHAR**, not DATE | Use `STR_TO_DATE(r.date, '%Y-%m-%d')` in MySQL; cast to DATE in DuckDB Silver |
| `reports.status` is **INT** (1-9) | JOIN to `statuses` table for labels |
| `reports.reviewer` is **JSON string** | Use `JSON_EXTRACT()` in MySQL or `json.loads()` post-fetch |
| **Frequency mixing** causes denominator inflation | Filter by `frequency` column before calculating % complete |
| SSH tunnel `local_bind_address=(127.0.0.1, 0)` | Port 0 = OS picks free port — avoids "Address in use" |

---

## Holihealth DB Summary

- **DBMS:** MySQL (3 logical DBs: `holihealth`, `information_schema`, `performance_schema`)
- **Fact table:** `reports` — 766,691 rows, joins to `sites`, `statuses`, `check_list_tasks`
- **Statuses:** 9 values (1=pending, 4=completed, 5=approved, etc.)
- **Sites:** warehouse locations
- **Email routing:** `module_site_email_mappings` table → dynamic recipients per site

---

## Key Conventions

- **Every query must pass `assert_readonly()` before execution** — no exceptions
- **All fetched data → Bronze CSV first**, then clean → Silver
- **`engine/` has zero client knowledge** — all client specifics live in `clients/`
- **`.agent/memory/timeline.log.md` is append-only** — never delete old entries
- **Activate venv before running anything:** `venv\Scripts\activate`

---

## How to Read Skills

Before writing any code, check `docs/skill/` (or original reference at `.agent/skills/`). Key references:
- `01-ssh-connect.md` — SSH tunnel + engine factory pattern
- `06-email-report.md` — Jinja2 email dispatch
- `08-future-ai.md` — Ollama integration pattern

---

## How to Run Tests

```powershell
# From d:\a_Projects\InsightForge
venv\Scripts\activate
python -m pytest tests\test_safety.py -v   # Should be 22 passed
```
