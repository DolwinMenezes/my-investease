-- 03 · Cohort retention: of customers who signed up in month X, what % were
-- still using the app 1, 3, 6 and 12 months later?
-- This is THE classic product-analytics question.
-- Concepts: multi-step CTEs, date arithmetic, conditional aggregation (pivot).
--
-- Pitfall avoided: the denominator is EVERYONE who signed up in the cohort
-- (cohort_size), not just those active in month 0 — otherwise you can get >100%.

WITH cohort AS (
    SELECT customer_id,
           STRFTIME('%Y-%m', signup_date) AS cohort_month,
           (CAST(STRFTIME('%Y', signup_date) AS INT) * 12
            + CAST(STRFTIME('%m', signup_date) AS INT)) AS cohort_idx
    FROM customers
),
activity AS (
    SELECT DISTINCT customer_id,
           (CAST(STRFTIME('%Y', session_date) AS INT) * 12
            + CAST(STRFTIME('%m', session_date) AS INT)) AS active_idx
    FROM app_sessions
),
months_since AS (
    SELECT c.cohort_month, c.customer_id, a.active_idx - c.cohort_idx AS month_number
    FROM cohort c
    LEFT JOIN activity a ON a.customer_id = c.customer_id
)
SELECT cohort_month,
       COUNT(DISTINCT customer_id) AS cohort_size,
       ROUND(100.0 * COUNT(DISTINCT CASE WHEN month_number = 1  THEN customer_id END) / COUNT(DISTINCT customer_id), 1) AS m1_pct,
       ROUND(100.0 * COUNT(DISTINCT CASE WHEN month_number = 3  THEN customer_id END) / COUNT(DISTINCT customer_id), 1) AS m3_pct,
       ROUND(100.0 * COUNT(DISTINCT CASE WHEN month_number = 6  THEN customer_id END) / COUNT(DISTINCT customer_id), 1) AS m6_pct,
       ROUND(100.0 * COUNT(DISTINCT CASE WHEN month_number = 12 THEN customer_id END) / COUNT(DISTINCT customer_id), 1) AS m12_pct
FROM months_since
GROUP BY cohort_month
ORDER BY cohort_month;
