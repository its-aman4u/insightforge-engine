# InsightForge — Timeline Log

> Append-only. NEVER delete old entries. Add new entries at the bottom.

---

## Session 1 — 2026-05-08

**Duration:** ~3 hours
**AI:** Antigravity (Gemini-based)

### What was done:
1. **Architecture decided:** Dual-track strategy (InsightForge personal + Holisol_DataPipeline company)
2. **Full project structure created:** 23 directories, all `__init__.py` files
3. **Engine core built (with real code):**
   - `engine/connector/` — SSH tunnel, DB factory, safety guard (22 tests passing)
   - `engine/schema/` — schema fetcher, dialect queries for MySQL/PG/SQLite
   - `engine/storage/` — Bronze CSV archiver, Silver DuckDB manager
   - `engine/analyse/` — WTD/MTD/YTD date slicer with frequency awareness
4. **Client config:** `clients/holihealth/config.yaml`, `weekly_report.sql`
5. **AI memory system:** `.agent/CONTEXT_FOR_AI.md`, `system_prompt.md`, `checklist.md`, `timeline.log.md`, `current_client.yaml`
6. **Virtual environment:** `uv venv` with Python 3.12, 73 packages
7. **AGENTS.md created** for both projects
8. **Holisol_DataPipeline created:** Identical engine, stripped of all AI — verified zero contamination
9. **Holisol `.env.example`:** Fixed — removed Ollama section, rebranded to Holisol
10. **Holisol engine files:** Fixed — changed all `insightforge` defaults to `holisol`

### What was NOT done (empty placeholder files):
- engine/clean/, engine/ingest/, engine/report/ — all empty
- engine/analyse/aggregator.py, anomaly.py, profiler.py — empty
- frontend/ — all 7+1 pages empty
- ai_sandbox/ — all 5 files empty
- templates/ — all 3 HTML files empty

### Decisions made:
- InsightForge lives at `d:\a_Projects\InsightForge\` (outside holihealth folder — intentional)
- Holisol_DataPipeline lives at `d:\a_Projects\2_holihealth\Holisol_DataPipeline\`
- DuckDB default: `insightforge.duckdb` (personal) vs `holisol.duckdb` (company)
- Scheduler will use "catch-up mode" since PC is only on 10 AM–6 PM
- Engine is client-agnostic; all Holihealth specifics in `clients/holihealth/`

### Critical gotchas documented:
- `reports.date` is VARCHAR → must cast with `STR_TO_DATE()`
- `reports.status` is INT → must JOIN to `statuses` table
- `reports.reviewer` is JSON string → must parse
- Frequency mixing causes denominator inflation → filter by frequency column

### Next session should:
1. User fills `.env` with real SSH/MySQL credentials
2. Test SSH tunnel → run `weekly_report.sql` → verify data
3. Build cleaning pipeline (`engine/clean/universal.py`)
4. Build aggregator (`engine/analyse/aggregator.py`)
