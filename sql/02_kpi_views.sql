-- KPI views used by the weekly KPI pack and the Power BI report.
DROP VIEW IF EXISTS kpi_monthly_line;
DROP VIEW IF EXISTS kpi_monthly_total;
DROP VIEW IF EXISTS kpi_cycle_time;
DROP VIEW IF EXISTS kpi_retention;
DROP VIEW IF EXISTS kpi_claims_by_cause;
DROP VIEW IF EXISTS dq_checks;

-- Earned premium, claims, incurred, loss ratio, frequency and severity by month and line.
CREATE VIEW kpi_monthly_line AS
WITH RECURSIVE months(month_start) AS (
    SELECT DATE('2024-01-01')
    UNION ALL
    SELECT DATE(month_start, '+1 month') FROM months WHERE month_start < DATE('2025-12-01')
),
exposure AS (                                  -- a policy earns 1/12 of its premium in each month it is in force
    SELECT m.month_start, p.line,
           COUNT(*)                       AS policies_in_force,
           SUM(p.annual_premium) / 12.0   AS earned_premium
    FROM months m
    JOIN policies p
      ON p.term_start <= DATE(m.month_start, '+1 month', '-1 day')
     AND p.term_end   >= m.month_start
    GROUP BY m.month_start, p.line
),
losses AS (
    SELECT DATE(loss_date, 'start of month') AS month_start, line,
           COUNT(*)                                            AS claim_count,
           SUM(CASE WHEN decision = 'Approved' THEN 1 ELSE 0 END) AS approved_claims,
           SUM(incurred_amount)                                AS incurred
    FROM claims
    GROUP BY 1, 2
)
SELECT e.month_start, e.line, e.policies_in_force,
       ROUND(e.earned_premium, 2)                                         AS earned_premium,
       COALESCE(l.claim_count, 0)                                         AS claim_count,
       ROUND(COALESCE(l.incurred, 0), 2)                                  AS incurred,
       ROUND(COALESCE(l.incurred, 0) / e.earned_premium, 4)               AS loss_ratio,
       ROUND(1000.0 * COALESCE(l.claim_count, 0) / e.policies_in_force, 2) AS claims_per_1000_policies,
       ROUND(COALESCE(l.incurred, 0) / NULLIF(l.approved_claims, 0), 2)   AS avg_severity
FROM exposure e
LEFT JOIN losses l ON l.month_start = e.month_start AND l.line = e.line;

-- Company total with a 3-month rolling loss ratio (window function).
CREATE VIEW kpi_monthly_total AS
WITH t AS (
    SELECT month_start, SUM(earned_premium) AS earned_premium, SUM(incurred) AS incurred,
           SUM(claim_count) AS claim_count, SUM(policies_in_force) AS policies_in_force
    FROM kpi_monthly_line
    GROUP BY month_start
)
SELECT month_start, policies_in_force, ROUND(earned_premium, 2) AS earned_premium, ROUND(incurred, 2) AS incurred,
       claim_count,
       ROUND(incurred / earned_premium, 4) AS loss_ratio,
       ROUND(SUM(incurred)       OVER w3 / SUM(earned_premium) OVER w3, 4) AS loss_ratio_rolling_3m,
       ROUND(incurred / earned_premium
             - LAG(incurred / earned_premium, 12) OVER (ORDER BY month_start), 4) AS loss_ratio_yoy_change
FROM t
WINDOW w3 AS (ORDER BY month_start ROWS BETWEEN 2 PRECEDING AND CURRENT ROW);

-- Claim cycle time: reported -> closed, average and 90th percentile bucket per line.
CREATE VIEW kpi_cycle_time AS
WITH c AS (
    SELECT line, JULIANDAY(closed_date) - JULIANDAY(reported_date) AS days_to_close,
           NTILE(10) OVER (PARTITION BY line ORDER BY JULIANDAY(closed_date) - JULIANDAY(reported_date)) AS decile
    FROM claims
    WHERE status = 'Closed'
)
SELECT line, COUNT(*) AS closed_claims, ROUND(AVG(days_to_close), 1) AS avg_days_to_close,
       MIN(CASE WHEN decile = 10 THEN days_to_close END) AS p90_days_to_close
FROM c
GROUP BY line;

-- Retention: share of terms ending in a year that renewed.
CREATE VIEW kpi_retention AS
SELECT STRFTIME('%Y', term_end) AS term_end_year, line,
       COUNT(*) AS terms_ended,
       SUM(CASE WHEN renewal_status = 'Renewed' THEN 1 ELSE 0 END) AS renewed,
       ROUND(AVG(CASE WHEN renewal_status = 'Renewed' THEN 1.0 ELSE 0.0 END), 4) AS retention_rate
FROM policies
WHERE term_end BETWEEN '2024-01-01' AND '2025-12-31'
GROUP BY 1, 2;

-- Claims by cause with share of line incurred and rank (window functions).
CREATE VIEW kpi_claims_by_cause AS
SELECT line, cause, COUNT(*) AS claim_count, ROUND(SUM(incurred_amount), 2) AS incurred,
       ROUND(SUM(incurred_amount) / SUM(SUM(incurred_amount)) OVER (PARTITION BY line), 4) AS share_of_line_incurred,
       RANK() OVER (PARTITION BY line ORDER BY SUM(incurred_amount) DESC) AS rank_in_line
FROM claims
GROUP BY line, cause;

-- Data checks run before the KPI pack is published (each should return 0).
CREATE VIEW dq_checks AS
SELECT 'claims without a policy' AS check_name,
       (SELECT COUNT(*) FROM claims c LEFT JOIN policies p ON p.policy_id = c.policy_id
        WHERE p.policy_id IS NULL) AS failing_rows
UNION ALL
SELECT 'claims reported before loss', (SELECT COUNT(*) FROM claims WHERE reported_date < loss_date)
UNION ALL
SELECT 'closed claims without close date', (SELECT COUNT(*) FROM claims WHERE status = 'Closed' AND closed_date IS NULL)
UNION ALL
SELECT 'loss outside policy term', (SELECT COUNT(*) FROM claims c JOIN policies p ON p.policy_id = c.policy_id
                                    WHERE c.loss_date NOT BETWEEN p.term_start AND p.term_end)
UNION ALL
SELECT 'denied claims with incurred > 0', (SELECT COUNT(*) FROM claims WHERE decision = 'Denied' AND incurred_amount > 0);
