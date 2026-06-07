# AGENTS.md — InsightForge

> Instructions for any AI agent working on this project.
> Read `.agent/CONTEXT_FOR_AI.md` for full project state.

---

## Project Identity

- **Name:** InsightForge Engine
- **Type:** Multi-DBMS analytics engine with AI-assisted research
- **Owner:** Personal R&D project
- **Location:** `d:\a_Projects\InsightForge\`
- **Sibling:** `d:\a_Projects\2_holihealth\Holisol_DataPipeline\` (company build, no AI)
- **Python:** 3.12 — venv at `venv\` (created with `uv`)
- **Tests:** `venv\Scripts\python.exe -m pytest tests\ -v`

---

## Before You Write Any Code

1. **Read** `.agent/CONTEXT_FOR_AI.md` — it has full project state and what's next
2. **Read** `.agent/memory/checklist.md` — see what's done vs remaining
3. **Read** `.agent/memory/timeline.log.md` — see session history
4. **Read** `.agent/context/current_client.yaml` — know which client & gotchas
5. **Read** `clients/holihealth/config.yaml` — know DB layout, status mapping, crons
6. **Run tests** before and after changes: `venv\Scripts\python.exe -m pytest tests\ -v`

---

## Architecture Rules

### Safety
- **EVERY query → `assert_readonly()` first.** No exceptions. No shortcuts.
- Production DB is read-only. Only `SELECT` queries. `engine/connector/safety.py` enforces this.
- Test with `tests/test_safety.py` — must always be 22/22 passed.

### Data Flow
```
Source DB (MySQL via SSH) → Bronze (data/raw/*.csv, timestamped, never delete)
    → Cleaning (engine/clean/) → Silver (local_db/insightforge.duckdb)
    → Analytics (engine/analyse/) → Gold (data/insights/)
    → Reports (templates/*.html + engine/report/) → Email (SMTP)
```

### Engine Is Client-Agnostic
- `engine/` has **zero** Holihealth-specific knowledge
- All client specifics live in `clients/{client_name}/`
- If you need to reference a table name, column name, or business rule, it goes in `clients/`, not `engine/`

### Code Organisation
| Folder | Responsibility |
|--------|---------------|
| `engine/connector/` | SSH tunnel, DB engine factory, safety guard |
| `engine/schema/` | Schema discovery, extraction, dialect SQL |
| `engine/storage/` | Bronze (CSV), Silver (DuckDB), Gold (insights) |
| `engine/clean/` | 10-step universal cleaning pipeline |
| `engine/analyse/` | Date slicer, aggregator, anomaly detection |
| `engine/report/` | Jinja2 renderer, SMTP mailer, Excel builder |
| `ai_sandbox/` | Ollama client, schema analyst, query proposer, privacy sampler |
| `frontend/` | Streamlit Command Center (7 pages) |
| `clients/` | Per-client config, approved SQL queries, transforms |
| `.agent/` | AI memory: skills, session history, client context |

---

## Holihealth-Specific Gotchas (Critical)

| Field | Problem | Fix |
|-------|---------|-----|
| `reports.date` | VARCHAR, not DATE | `STR_TO_DATE(r.date, '%Y-%m-%d')` in MySQL; cast in DuckDB |
| `reports.status` | INT (1-9), not text | JOIN to `statuses` table for human labels |
| `reports.reviewer` | JSON string | `JSON_EXTRACT()` in MySQL or `json.loads()` after fetch |
| Frequency mixing | Denominator inflation if daily+weekly+monthly tasks mixed | Filter by `frequency` column before calculating completion % |
| SSH tunnel port | "Address already in use" | Use `local_bind_address=('127.0.0.1', 0)` — OS picks free port |

---

## After Your Session

1. **Update** `.agent/memory/checklist.md` — mark completed items `[x]`, new items `[ ]`
2. **Append** to `.agent/memory/timeline.log.md` — add session entry with date, summary, decisions, files changed
3. **Run tests** — ensure 22/22 safety tests pass
4. **If you changed `engine/`** — note that `Holisol_DataPipeline` needs the same update (engine is shared)

---

## Do NOT

- ❌ Write INSERT/UPDATE/DELETE/DROP on production databases
- ❌ Commit `.env` or PEM files to Git
- ❌ Delete or overwrite Bronze CSV files (they're the audit trail)
- ❌ Put client-specific logic in `engine/`
- ❌ Skip `assert_readonly()` for "just testing"
- ❌ Edit old entries in `timeline.log.md` — it's append-only
