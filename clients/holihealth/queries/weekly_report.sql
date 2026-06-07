-- Holihealth Weekly Report Query (V1 Verified)
-- Source: Claude's schema analysis, verified against TablePlus
-- Status: APPROVED (first approved query for V2 pipeline)
--
-- This query reproduces the manual Excel download from Holihealth.
-- JOINs: reports → sites (warehouse names), reports → statuses (labels)
-- Gotcha: reports.date is VARCHAR — use STR_TO_DATE for date filtering

SELECT
    r.id,
    r.company_id,
    s.name AS site_name,
    r.check_list_name,
    r.task_name,
    r.frequency,
    STR_TO_DATE(r.date, '%Y-%m-%d') AS report_date,
    r.created_at,
    st.status AS status_label,
    r.status AS status_id,
    r.remark,
    r.image,
    r.result,
    r.reviewer,
    r.site_id
FROM reports r
JOIN sites s ON r.site_id = s.id
JOIN statuses st ON r.status = st.id
WHERE STR_TO_DATE(r.date, '%Y-%m-%d') BETWEEN :start_date AND :end_date
ORDER BY r.created_at DESC;
