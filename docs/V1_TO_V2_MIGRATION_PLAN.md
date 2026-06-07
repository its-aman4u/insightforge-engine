# V1 → V2 Migration: How the Report Pipeline Actually Works

> **Purpose:** This document explains the V1 notebook pipeline step-by-step, maps each step to V2 engine modules, and answers how data flows from MySQL → Email in V2.
> 
> **Use this in any new AI chat** to get the full picture.

---

## V1: How It Works Today (Notebook)

The V1 system is a **manual, Excel-driven** Jupyter notebook at:
`Weekly_holihealth_audit Report\Notebook_Script\Weekly_Report_Automation.ipynb`

### V1 Data Flow (10 cells)

```
STEP 1: USER manually downloads "7 Days Audit" Excel from Holihealth web UI
         └─ Saves as reports.xlsx in Weekly_Data_Processed/{DD.MM.YYYY}/

STEP 2: Notebook auto-detects latest date folder
         └─ Reads reports.xlsx (12,225 rows for one week)
         └─ Reads zone_mapper.xlsx (32 warehouse → zone mappings)
         └─ Reads config.json (regional manager names per zone)
         └─ Reads warehouse_status.json (inactive/hidden warehouses)

STEP 3: Map zones to warehouses
         └─ LEFT JOIN report_df on zone_mapper_df via "Ware House Name" = "Site Name"
         └─ Adds: Site Zone (North/South/East/West), LOB (RETAIL-FC)

STEP 4: Calculate summaries
         └─ Filter out hidden warehouses (9 sites excluded)
         └─ Group by warehouse: count Complete, Pending, Failed
         └─ Score = Complete - Pending (net progress)
         └─ % Score = Score / Total Tasks × 100
         └─ Group by LOB: aggregate scores across all warehouses
         └─ Group by Zone: aggregate scores, rank for leaderboard

STEP 5: Generate trend arrows
         └─ Load PREVIOUS week's data from adjacent date folder
         └─ Compare this week's % Score vs last week's
         └─ Assign: ↑ (90-100%), ↗ (70-89%), → (50-69%), ↘ (30-49%), ↓ (0-29%)

STEP 6: Build HTML email (inline CSS, no external files)
         └─ Header: "Weekly Holihealth Stakeholder Report"
         └─ LOB Summary table: LOB, LOB Head, Total, Complete%, Pending%, Failed%, Score%, Trend
         └─ Zone Leaderboard: Rank, Zone, Regional Manager, scores, trends
         └─ Per-LOB detail: Zone → Regional Manager → Warehouse table
         └─ Footer: score explanation + color legend

STEP 7: Build Excel report (processed/Weekly_Report_{date}.xlsx)
         └─ Raw Data sheet: all 12K+ rows
         └─ Summary sheet: per-warehouse aggregation
         └─ Formatted with colors, borders, auto-widths

STEP 8: Save HTML preview
         └─ email_preview_{date}.html

STEP 9: Send email via SMTP (Gmail)
         └─ HTML body + Excel attachment
         └─ To: 7 recipients, CC: 10 recipients (hardcoded)

STEP 10: Cleanup & summary
```

### V1 Input Data Shape

The Excel file has these columns:
| Column | Example | Notes |
|--------|---------|-------|
| Ware House Name | RETAIL-FC_MFC Achala | Maps to sites table |
| Check List Name | 5S, Infra, Safety | Category of audit task |
| Task Name | "Are all Aisles clear?" | The actual check |
| Frequency | daily, weekly, monthly | **CRITICAL for V2 filtering** |
| Type | binary | Always binary in current data |
| Date | 2026-04-20 | VARCHAR in DB, proper date in Excel |
| Remark | NaN or text | Inspector notes |
| Status | Pending / Completed / Failed | Text labels (not INT) |

### V1 Score Formula

```
Score       = Total_Complete - Total_Pending  (net progress)
% Score     = (Score / Total_Tasks) × 100

Zone Score  = SUM(warehouse scores in zone) / SUM(total tasks in zone) × 100
LOB Score   = SUM(warehouse scores in LOB) / SUM(total tasks in LOB) × 100
```

### V1 Email Structure (579 lines HTML)

```
┌─────────────────────────────────────────┐
│ 📊 Weekly Holihealth Stakeholder Report │  ← gradient header
│    Week Ending: 25.04.2026              │
├─────────────────────────────────────────┤
│ Dear all, Greetings of the day!         │  ← greeting box
│ Please find the weekly report...        │
├─────────────────────────────────────────┤
│ 📍 LOB SUMMARY                         │  ← blue gradient header
│ ┌─────┬──────┬──────┬───────┬─────┐    │
│ │ LOB │ Head │Total │Comp.% │Score│    │  ← 1 row per LOB
│ └─────┴──────┴──────┴───────┴─────┘    │
├─────────────────────────────────────────┤
│ 🏆 ZONE-WISE LEADERBOARD               │  ← green gradient header
│ ┌──────┬──────┬─────┬──────┬─────┐     │
│ │ Rank │ Zone │ RM  │Comp% │Score│     │  ← 4 rows (N/S/E/W)
│ └──────┴──────┴─────┴──────┴─────┘     │
├─────────────────────────────────────────┤
│ LOB: RETAIL-FC                          │  ← per-LOB section
│   📍 Zone: East (RM: Santeesh Singh)   │
│   ┌────┬──────────────┬──────┬─────┐   │
│   │ Sr │ Warehouse    │Total │Score│   │  ← per-warehouse rows
│   └────┴──────────────┴──────┴─────┘   │
│   📍 Zone: North ...                    │
│   📍 Zone: South ...                    │
│   📍 Zone: West ...                     │
├─────────────────────────────────────────┤
│ 📝 Understanding Score Metrics          │  ← info box
│ 🎨 Color Coding                         │  ← legend
│ Generated on: 27 April 2026            │  ← footer
└─────────────────────────────────────────┘
```

### V1 Color Coding (dynamic inline styles)

| Score Range | Background | Text Color | Meaning |
|------------|-----------|-----------|---------|
| ≥ 75% | `#dcfce7` | `#166534` | Green — excellent |
| 50-74% | `#f3fdf6` | `#395a52` | Light green — good |
| 25-49% | `#fef5f5` | `#64424b` | Yellow-ish — needs attention |
| 0-24% | `#fee4e4` | `#921f20` | Red — poor |
| < 0% | `#fee2e2` | `#991b1b` | Dark red — urgent |

---

## V2: How It Will Work (Engine)

### What Changes

| Aspect | V1 (Notebook) | V2 (Engine) |
|--------|--------------|-------------|
| **Data source** | Manual Excel download | SSH → MySQL direct query |
| **Zone mapping** | zone_mapper.xlsx | DB: `sites` table has zone info |
| **Status values** | Text (Pending/Complete/Failed) | INT (1-9) → JOIN `statuses` table |
| **Score calculation** | pandas groupby | DuckDB SQL or pandas (identical formula) |
| **Trend comparison** | Load prev week's folder | Query DuckDB Silver for prev week |
| **Email template** | Hardcoded HTML string in Python | Jinja2 template file (`templates/weekly_summary.html`) |
| **Recipients** | Hardcoded list in notebook | DB: `module_site_email_mappings` table |
| **Excel output** | openpyxl manual formatting | `engine/report/excel_builder.py` |
| **Trigger** | Manual "Run All" in Jupyter | Click "Run Now" in Streamlit, or scheduled catch-up |

### V2 Data Flow (maps to engine modules)

```
STEP 1: SSH Tunnel opens                    → engine/connector/ssh_tunnel.py
STEP 2: Safety check on SQL query           → engine/connector/safety.py
STEP 3: Execute query on MySQL              → engine/connector/db_factory.py
         └─ SELECT with JOINs (reports + sites + statuses + check_list_tasks)
         └─ Returns: warehouse, zone, LOB, status_label, task, frequency, date
STEP 4: Save raw CSV (Bronze)               → engine/storage/bronze.py
STEP 5: Clean data                          → engine/clean/universal.py
         └─ snake_case columns
         └─ Cast date VARCHAR → real DATE
         └─ Map status INT → label (if queried raw)
         └─ Parse reviewer JSON
         └─ Filter by frequency (daily-only for daily report)
         └─ Remove inactive/hidden warehouses
STEP 6: Store in DuckDB (Silver)            → engine/storage/silver.py
         └─ Upsert: only new rows since last fetch
STEP 7: Analytics                           → engine/analyse/
         └─ slicer.py: slice by WTD/MTD/YTD
         └─ aggregator.py: group by warehouse/zone/LOB, calc scores
         └─ anomaly.py: compare vs previous period, generate trends
STEP 8: Render email                        → engine/report/renderer.py
         └─ Load Jinja2 template from templates/weekly_summary.html
         └─ Pass: lob_summary, zone_leaderboard, warehouse_details, trends
         └─ Output: rendered HTML string
STEP 9: Build Excel                         → engine/report/excel_builder.py
         └─ Sheet 1: Raw Data
         └─ Sheet 2: Warehouse Summary
         └─ Sheet 3: Zone Summary (NEW in V2)
         └─ Sheet 4: Trend History (NEW in V2)
STEP 10: Send email                         → engine/report/mailer.py
         └─ HTML body + Excel attachment
         └─ Recipients from DB (dynamic) or config (static fallback)
```

### V2 SQL Query (replaces Excel download)

```sql
-- This is what weekly_report.sql does (already written)
SELECT
    s.name AS warehouse_name,
    cl.name AS checklist_name,
    t.name AS task_name,
    t.frequency,
    r.date,
    st.name AS status,
    r.remark
FROM reports r
JOIN sites s ON r.site_id = s.id
JOIN statuses st ON r.status = st.id
JOIN check_list_tasks t ON r.check_list_task_id = t.id
JOIN check_lists cl ON t.check_list_id = cl.id
WHERE r.date >= '2026-04-19'
  AND r.date <= '2026-04-25'
ORDER BY s.name, r.date;
```

**This single query replaces:** Excel download + zone_mapper.xlsx + status text lookup.

### V2 Jinja2 Template (replaces hardcoded HTML)

The template (`templates/weekly_summary.html`) will look like:

```html
{% extends "base.html" %}
{% block content %}
<div class="header">
    <h1>📊 Weekly Holihealth Stakeholder Report</h1>
    <h2>Week Ending: {{ report_date }}</h2>
</div>

<!-- LOB Summary -->
<div class="lob-table-header">📍 LOB SUMMARY</div>
<table>
    <thead>...</thead>
    <tbody>
    {% for lob in lob_summary %}
        <tr>
            <td>{{ lob.name }}</td>
            <td>{{ lob.head }}</td>
            <td>{{ lob.total }}</td>
            <td>{{ lob.complete_pct }}%</td>
            <td style="background-color: {{ lob.score_color }}">{{ lob.score_pct }}%</td>
            <td>{{ lob.trend_arrow }}</td>
        </tr>
    {% endfor %}
    </tbody>
</table>

<!-- Zone Leaderboard -->
{% for zone in zone_leaderboard %}...{% endfor %}

<!-- Per-LOB warehouse detail -->
{% for lob in lob_details %}
    {% for zone in lob.zones %}
        {% for warehouse in zone.warehouses %}...{% endfor %}
    {% endfor %}
{% endfor %}
{% endblock %}
```

### V2 New Insights (not in V1)

| Insight | How | Where |
|---------|-----|-------|
| **MTD/YTD scores** | Slice DuckDB by month/year | `slicer.py` → `aggregator.py` |
| **Anomaly alerts** | Rolling 4-week Z-score | `anomaly.py` — flags sudden drops |
| **Trend sparklines** | 8-week score history per warehouse | `aggregator.py` → template |
| **Task-level detail** | Which exact tasks are failing most | New query in `clients/holihealth/queries/` |
| **Frequency breakdown** | Daily vs weekly task completion rates | `slicer.py` frequency filter |
| **Regional comparison** | Cross-zone benchmarking | `aggregator.py` |

---

## Key Files to Reference

| File | Path | Purpose |
|------|------|---------|
| V1 Notebook | `Weekly_holihealth_audit Report\Notebook_Script\Weekly_Report_Automation.ipynb` | Current production pipeline |
| V1 Email HTML | `Weekly_Data_Processed\25.04.2026\email_preview_25_04_2026.html` | Email template to replicate |
| V1 Excel Output | `Weekly_Data_Processed\25.04.2026\processed\Weekly_Report_25_04_2026.xlsx` | Excel format to replicate |
| V1 Zone Mapper | `Weekly_holihealth_audit Report\Zone_mapper\zone_mapper.xlsx` | Warehouse → Zone mapping |
| V1 Config | `Weekly_holihealth_audit Report\config.json` | Regional manager names |
| V1 Warehouse Status | `Weekly_holihealth_audit Report\warehouse_status.json` | Inactive/hidden warehouses |
| V2 Weekly Query | `InsightForge\clients\holihealth\queries\weekly_report.sql` | SQL that replaces Excel download |
| V2 Client Config | `InsightForge\clients\holihealth\config.yaml` | All Holihealth settings |
| V2 Checklist | `InsightForge\.agent\memory\checklist.md` | Build progress tracker |

---

## For the Next AI: Build Order

1. **Sprint 1:** Fill `.env` → test SSH → run query → save Bronze CSV → verify row counts match V1's 12,225
2. **Sprint 2:** Build `clean/universal.py` (use V1 Cell 4-5 logic) + `analyse/aggregator.py` (use V1 score formula)
3. **Sprint 3:** Build `report/renderer.py` (Jinja2) + `report/mailer.py` (SMTP) + `report/excel_builder.py` — port V1 Cell 6-8
4. **Sprint 4:** Build Streamlit frontend for manual triggers + schedule catch-up
5. **Sprint 5:** AI sandbox (InsightForge only)
