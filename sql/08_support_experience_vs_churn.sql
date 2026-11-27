-- 08 · Does a bad support experience predict churn?
-- Same churn definition as query 05 (active in Q1 2026, silent in Q2 2026).
-- Support experience = the WORST rating the customer gave in the 6 months
-- before 2026-04-01 (only tickets BEFORE the churn window, so cause precedes effect).
-- Concepts: CTE reuse, bucketing with CASE, multiple LEFT JOINs.

WITH activity AS (
    SELECT customer_id, session_date AS d FROM app_sessions
    UNION ALL
    SELECT customer_id, txn_date FROM transactions
),
base AS (
    SELECT customer_id,
           MAX(d >= '2026-04-01') AS active_in_q2
    FROM activity
    GROUP BY customer_id
    HAVING SUM(d BETWEEN '2026-01-01' AND '2026-03-31') > 0
),
recent_tickets AS (
    SELECT customer_id,
           COUNT(*)                AS tickets,
           MIN(satisfaction_score) AS worst_csat
    FROM support_tickets
    WHERE created_date BETWEEN '2025-10-01' AND '2026-03-31'
    GROUP BY customer_id
)
SELECT CASE
           WHEN t.customer_id IS NULL THEN '0. No tickets'
           WHEN t.worst_csat IS NULL  THEN '1. Ticket, no rating'
           WHEN t.worst_csat <= 2     THEN '2. Bad experience (1-2)'
           WHEN t.worst_csat = 3      THEN '3. Neutral (3)'
           ELSE                            '4. Good experience (4-5)'
       END                                            AS support_experience,
       COUNT(*)                                       AS customers,
       ROUND(100.0 * AVG(1 - b.active_in_q2), 1)      AS churn_rate_pct
FROM base b
LEFT JOIN recent_tickets t ON t.customer_id = b.customer_id
GROUP BY support_experience
ORDER BY support_experience;
