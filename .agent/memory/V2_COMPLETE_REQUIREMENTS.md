# InsightForge V2 — Complete Requirements & Architecture

> **Purpose:** This is the MASTER document for V2. Give this to ANY AI to understand the full scope.
> **Status:** Draft — awaiting user approval on scope and scoring model.
> **Updated:** 2026-05-08, based on user's detailed feedback on V1→V2 migration plan.

---

## What V2 Is NOT

V2 is **not** "V1 with SSH instead of Excel." V2 is a fundamentally different system:

| V1 | V2 |
|----|-----|
| One email type (weekly stakeholder) | 8 email types (daily/weekly/monthly × individual/stakeholder) |
| Manual Excel download | Live SSH → MySQL queries |
| One score formula | Frequency-aware scoring (daily/weekly/monthly separated) |
| Hardcoded recipients | Dynamic recipients from DB + escalation chains |
| zone_mapper.xlsx + config.json | Local DB with admin UI for all mappings |
| No mail tracking | Full mail log: who got what, when, delivery status |
| Snapshot view only | Time-series: daily trends, weekly trends, MTD, YTD, yearly |

---

## 1. Reference Data Layer (Sync from Production → Local DB)

### What gets synced

These production MySQL tables are synced to local DuckDB **once on first setup**, then **refreshable on demand** by admin, plus optional scheduler for auto-detection of changes.

| Production Table | Local DuckDB Table | What it gives us |
|-----------------|-------------------|-----------------|
| `sites` | `ref_sites` | All warehouses, active/inactive status |
| `users` | `ref_users` | All users, emails, roles |
| `module_sites` | `ref_module_sites` | Which module (LOB) assigned to which site |
| `check_lists` | `ref_checklists` | Checklist definitions |
| `check_list_tasks` | `ref_tasks` | Task definitions + **frequency** (daily/weekly/monthly) |
| `statuses` | `ref_statuses` | Status ID → label mapping |
| `module_site_email_mappings` | `ref_email_routing` | Who gets emails for which site+module |

### What gets created locally (NOT from production)

| Local Table | Purpose |
|------------|---------|
| `map_zone` | Zone mapping (replaces zone_mapper.xlsx). Editable in admin UI |
| `map_lob` | LOB mapping (which sites belong to which LOB) |
| `map_user_hierarchy` | Warehouse Incharge → Regional Manager → LOB Head → Stakeholder |
| `map_escalation_chain` | If task failed → escalates to whom → response received? → cleared? |
| `log_mail` | Every email sent: timestamp, type, recipient, delivery status, report_type |
| `log_sync` | When was reference data last synced, what changed (added/removed sites, users) |
| `config_templates` | Email template metadata: name, type, variables, preview thumbnail |
| `config_scheduler` | Cron definitions: which report, when, to whom |

### Sync behavior

```
FIRST RUN (setup):
  Admin clicks "Sync All Reference Data" → SSH → fetch all 7 tables → store in DuckDB

ADMIN REFRESH:
  Admin clicks "Refresh Sites" / "Refresh Users" → re-fetch that specific table

AUTO SCHEDULER (optional):
  Every Monday 9:00 AM → check for:
    - New sites added (not in local ref_sites)
    - Sites marked inactive (status changed)
    - New users added
    - Mapping changes (new checklist assignments)
  → Log changes in log_sync → Alert admin in Command Center dashboard
```

### Schema fetch

**One-time operation** for any new DBMS. Admin can click "Refresh Schema" to re-fetch. The existing `engine/schema/fetcher.py` handles this — it extracts tables, columns, keys, indexes to CSV. This is for EXPLORATION only, not for the reporting pipeline.

---

## 2. Task Distribution Awareness

### The problem V1 ignores

A warehouse might have:
- **60 daily tasks** (must be done every day)
- **30 weekly tasks** (can be done any day in the week)
- **10 monthly tasks** (can be done any day in the month)

V1 lumps them all together → inflated denominators → inaccurate scores.

### V2 approach

```sql
-- Query to get task distribution per warehouse
SELECT
    s.name AS warehouse,
    t.frequency,
    COUNT(DISTINCT t.id) AS task_count
FROM check_list_tasks t
JOIN check_lists cl ON t.check_list_id = cl.id
JOIN module_sites ms ON cl.module_id = ms.module_id
JOIN sites s ON ms.site_id = s.id
WHERE s.deleted_at IS NULL
GROUP BY s.name, t.frequency
ORDER BY s.name, t.frequency;
```

This gives us:
| warehouse | frequency | task_count |
|-----------|-----------|-----------|
| MFC Achala | daily | 60 |
| MFC Achala | weekly | 30 |
| MFC Achala | monthly | 10 |
| MFC Mundka | daily | 80 |
| MFC Mundka | weekly | 35 |
| MFC Mundka | monthly | 5 |

### How reports use this

| Report Type | Which tasks included | Denominator |
|-------------|---------------------|-------------|
| Daily Pulse | Only `frequency = 'daily'` for that specific date | 60 (not 100) |
| Weekly Summary | All daily (×7 days) + weekly tasks | (60×7) + 30 = 450 |
| Monthly Report | All daily (×days) + weekly (×weeks) + monthly | Full month's worth |
| Yearly Consolidated | Everything | Full year |

---

## 3. Multi-Frequency Email System

### Email types and schedule

| # | Email Type | When | To Whom | Content |
|---|-----------|------|---------|---------|
| 1 | **Morning Reminder** | Daily 7:00 AM | Warehouse incharge | "Your 60 daily tasks for today" |
| 2 | **Evening Status** | Daily 6:00 PM | Warehouse incharge | Task status + score for today |
| 3 | **Daily Stakeholder** | Daily 6:30 PM | RM, LOB Head, Stakeholders | LOB+Zone summary (daily tasks only) |
| 4 | **Weekly Task Reminder** | Friday 7:00 AM | Warehouse incharge | "Complete your 30 weekly tasks by Saturday" |
| 5 | **Weekly Summary** | Saturday 6:00 PM | All | Daily aggregate (Mon-Sat) + weekly tasks + scores + trends |
| 6 | **Monthly Task Reminder** | 15th of month 7:00 AM | Warehouse incharge | "Complete your 10 monthly tasks by month-end" |
| 7 | **Monthly Consolidation** | Last day 6:00 PM | All stakeholders | Full month: daily+weekly+monthly + MTD comparison |
| 8 | **Yearly Report** | Dec 31 / Jan 1 | All stakeholders | Annual consolidation |

### Email audience hierarchy

```
Warehouse Incharge (individual)
  └─ Gets: morning reminder, evening status (their warehouse only)
  └─ Gets: weekly/monthly task reminders (their tasks only)

Regional Manager (zone-level)
  └─ Gets: daily stakeholder email for their zone
  └─ Gets: escalation alerts when tasks fail in their zone

LOB Head (LOB-level)
  └─ Gets: daily/weekly/monthly summaries for their LOB

Stakeholders (org-wide)
  └─ Gets: full cross-org view (like V1 but accurate)
```

### Mail logging

Every email sent gets logged:
```
log_mail:
  - id (auto)
  - sent_at (timestamp)
  - report_type (daily_reminder / evening_status / weekly_summary / ...)
  - recipient_email
  - recipient_role (incharge / rm / lob_head / stakeholder)
  - warehouse_name (if individual mail)
  - delivery_status (sent / failed / bounced)
  - attachment_path (if Excel attached)
  - mail_count_today (running count per recipient)
```

This lets you answer: "How many mails has MFC Achala's incharge received this month?"

---

## 4. Scoring System V2

### Status buckets

| Bucket | Status IDs | Labels | Weight |
|--------|-----------|--------|--------|
| ✅ **Positive** | 4, 5, 8 | Complete, Approved, Reviewed/Closed | +1 |
| ⏳ **In-Progress** | 1, 2, 6 | Pending, Ongoing, Assigned To | 0 |
| ❌ **Critical** | 3, 7, 9 | Failed, Escalated, Rejected | -1 |

> [!IMPORTANT]
> The exact status IDs need to be confirmed against the `statuses` table. The above is based on V1 analysis. Run `SELECT * FROM statuses` on first SSH connection.

### V2 Score Formulas

**Per-warehouse, per-frequency, per-day:**
```
daily_completion_rate = completed_daily_tasks / total_daily_tasks × 100
```

**Per-warehouse weekly score:**
```
weekly_score = (
    (completed_daily_tasks_this_week / (total_daily_tasks × days_in_week)) × 0.6
  + (completed_weekly_tasks / total_weekly_tasks) × 0.4
) × 100
```

**Or simpler (user to decide):**
```
simple_score = total_positive / total_tasks × 100  (per frequency tier)
```

> [!WARNING]
> **Open question for user:** Should the score be:
> - (A) `Complete / Total × 100` (0-100%, can never go negative) — industry standard
> - (B) `(Complete - Pending) / Total × 100` (can go negative) — V1 formula
> - (C) Weighted by status bucket: `(+1×Positive + 0×InProgress - 1×Critical) / Total × 100`

### Trend calculation

```
trend = this_period_score - last_period_score

↑  = score ≥ 90%
↗  = score 70-89%
→  = score 50-69%
↘  = score 30-49%
↓  = score < 30%
```

---

## 5. Escalation Tracking

### Flow

```
Task fails (status = Failed/Escalated)
  │
  ├─ Is escalation configured for this site?
  │   └─ YES → Send escalation email to next-in-chain
  │   └─ NO → Flag in dashboard only
  │
  ├─ Log: escalation_sent_at, escalated_to
  │
  ├─ Monitor: did escalated person respond?
  │   └─ Task cleared (status changed to Complete/Approved) → log resolution
  │   └─ No response in 24h → escalate to next level
  │
  └─ Report: "3 tasks escalated, 2 resolved, 1 pending response"
```

### Data needed in `map_escalation_chain`

| Column | Example |
|--------|---------|
| site_id | 42 |
| level_1_user_id | 101 (warehouse incharge) |
| level_2_user_id | 55 (regional manager) |
| level_3_user_id | 12 (LOB head) |
| auto_escalate_hours | 24 |

---

## 6. Template Builder (Email Design)

### Approach: Block-based + Pre-built templates

Instead of a full Canva clone (too complex), V2 uses a **block-based system**:

**Pre-built blocks:**
| Block Type | What it renders |
|-----------|----------------|
| `header` | Gradient banner with title + date |
| `greeting` | "Dear all, Greetings of the day!" — editable text |
| `metric_cards` | 3-4 KPI cards (Total Tasks, Completion %, Score, Trend) |
| `lob_summary_table` | LOB-level aggregation table |
| `zone_leaderboard` | Ranked zone table |
| `warehouse_detail` | Per-warehouse breakdown within zone sections |
| `trend_chart` | Inline SVG or embedded image sparkline |
| `text_block` | Free text (instructions, CTA, notes) |
| `footer` | Legend + timestamp + disclaimer |

**How the builder works:**
1. Admin opens Template Builder page in Streamlit
2. Picks a base template (daily_pulse / weekly_summary / monthly_report)
3. Adds/removes/reorders blocks
4. Customizes: colors, logo, greeting text, which metrics to show
5. Saves as JSON config in `config_templates` table
6. Renderer reads JSON → assembles Jinja2 blocks → produces final HTML

**Template storage:**
```
config_templates:
  - id
  - name (e.g., "Weekly Stakeholder Report")
  - report_type (daily_pulse / weekly_summary / monthly / yearly)
  - blocks_json (ordered list of block configs)
  - color_scheme (primary, secondary, accent colors)
  - logo_path (optional)
  - created_at, updated_at
```

### Base Jinja2 block files

```
templates/
  blocks/
    header.html          → gradient banner
    greeting.html        → text with left border
    metric_cards.html    → 3-4 inline KPI cards
    lob_summary.html     → LOB table
    zone_leaderboard.html → ranked zones
    warehouse_detail.html → per-warehouse tables
    text_block.html      → free text
    footer.html          → legend + timestamp
  assembled/
    daily_pulse.html     → pre-assembled: header + metric_cards + warehouse_detail + footer
    weekly_summary.html  → pre-assembled: header + greeting + lob_summary + leaderboard + warehouse_detail + footer
    monthly_report.html  → pre-assembled: header + greeting + metric_cards + lob_summary + leaderboard + warehouse_detail + trend_chart + footer
```

---

## 7. Admin UI Pages (Streamlit Command Center)

### Updated page list

| # | Page | Purpose |
|---|------|---------|
| 01 | **Dashboard** | Pipeline status, last sync, mail counts today, quick actions |
| 02 | **Connections** | Test SSH/DB, view connection health |
| 03 | **Schema Explorer** | Browse tables/columns, one-click refresh |
| 04 | **Site Manager** | Active/inactive sites, zone mapping, LOB assignment — editable |
| 05 | **User Manager** | User hierarchy, escalation chains, role assignments |
| 06 | **Query Manager** | Store, edit, approve, test SQL queries |
| 07 | **Template Builder** | Block-based email template designer |
| 08 | **Report Runner** | Manual trigger any report type, preview before send |
| 09 | **Scheduler** | Cron setup, catch-up logic, next-run preview |
| 10 | **Mail Log** | Audit trail: every email sent, delivery status, counts |
| 11 | **AI Research** | *(InsightForge only)* Ollama chat for query proposals |

---

## 8. Updated Sprint Plan

### Sprint 1 — SSH + First Fetch + Reference Data Sync
- Test SSH tunnel with real credentials
- Run `weekly_report.sql` → save Bronze CSV → verify vs V1 (12,225 rows)
- Build reference data sync: fetch sites, users, checklists, tasks, statuses, email mappings
- Store in DuckDB `ref_*` tables
- Build task distribution query (daily/weekly/monthly counts per warehouse)

### Sprint 2 — Local Mapping Tables + Admin UI (Site + User Manager)
- Create `map_zone`, `map_lob`, `map_user_hierarchy`, `map_escalation_chain` tables
- Port zone_mapper.xlsx → `map_zone`
- Port config.json → `map_user_hierarchy`
- Build Streamlit pages: Site Manager (04) + User Manager (05)
- Admin can edit zones, LOBs, user hierarchy in UI (stored in DuckDB)

### Sprint 3 — Cleaning Pipeline + V2 Scoring
- `engine/clean/universal.py` — 10-step pipeline
- `engine/analyse/aggregator.py` — frequency-aware scoring
- `engine/analyse/anomaly.py` — trend detection
- `engine/storage/gold.py` — pre-computed analytics
- Status bucket mapping (9 statuses → 3 buckets)
- Tests for scoring accuracy

### Sprint 4 — Multi-Frequency Reporting Engine
- Build 8 email templates (Jinja2 blocks)
- `engine/report/renderer.py` — block assembler
- `engine/report/mailer.py` — SMTP with CC, BCC, attachments
- `engine/report/excel_builder.py` — multi-sheet Excel
- Individual warehouse emails + stakeholder summaries
- Mail logging to `log_mail`

### Sprint 5 — Scheduler + Catch-up
- APScheduler with all 8 email cron triggers
- Catch-up mode for 10 AM–6 PM operation
- Reference data auto-sync scheduler
- Change detection (new site, inactive site, new user)
- Build Scheduler page (09)

### Sprint 6 — Template Builder + Report Runner
- Block-based template builder UI (07)
- Report Runner page (08) — manual trigger + preview
- Mail Log page (10)

### Sprint 7 — Dashboard + Schema + Query Manager
- Dashboard (01) — KPIs, last sync, mail counts, alerts
- Connections (02) — health check
- Schema Explorer (03) — browse + refresh
- Query Manager (06) — CRUD for SQL queries

### Sprint 8 — AI Sandbox (InsightForge only)
- Ollama integration
- AI Research page (11)
- Query proposal + approval workflow

**Estimated total: 20-25 sessions**

---

## 9. Open Questions for User

> [!IMPORTANT]
> These decisions affect the scoring model and email templates:

1. **Scoring formula:** (A) Simple completion rate, (B) V1 net-progress, or (C) Weighted buckets?
2. **Weekly task deadline:** Is Saturday the cutoff, or Sunday?
3. **Monthly task deadline:** Last day of month, or can they complete by 1st of next?
4. **Escalation timing:** Auto-escalate after how many hours? 24h? 48h?
5. **LOB structure:** Is "RETAIL-FC" the only LOB currently, or will more be added?
6. **Individual emails:** Should warehouse incharge get emails even on weekends?
7. **Mail count limit:** Is there a max emails per day per person to avoid spam?
8. **V1 parallel run:** Keep V1 running unchanged while V2 is being built? (Recommended: YES)
