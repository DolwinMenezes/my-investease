-- 05 · 90-day churn rate by acquisition channel and plan.
--
-- Churn definition (used everywhere in this project, including the ML model):
--   * Base     = customers with ANY activity in Q1 2026 (2026-01-01 .. 2026-03-31)
--   * Churned  = of those, NO activity at all in Q2 2026 (2026-04-01 .. 2026-06-30)
-- Comparing everyone over the same window avoids survivorship bias.
-- Concepts: UNION ALL, CTE chains, EXISTS / NOT EXISTS, boolean averages.

WITH activity AS (
    SELECT customer_id, session_date AS activity_date FROM app_sessions
    UNION ALL
    SELECT customer_id, txn_date FROM transactions
),
base AS (
    SELECT DISTINCT customer_id FROM activity
    WHERE activity_date BETWEEN '2026-01-01' AND '2026-03-31'
),
flagged AS (
    SELECT c.*,
           CASE WHEN NOT EXISTS (
                    SELECT 1 FROM activity a
                    WHERE a.customer_id = c.customer_id AND a.activity_date >= '2026-04-01'
                ) THEN 1 ELSE 0 END AS churned
    FROM customers c
    JOIN base b ON b.customer_id = c.customer_id
)
SELECT acquisition_channel,
       plan,
       COUNT(*)                        AS customers,
       SUM(churned)                    AS churned,
       ROUND(100.0 * AVG(churned), 1)  AS churn_rate_pct
FROM flagged
GROUP BY acquisition_channel, plan
ORDER BY churn_rate_pct DESC;
