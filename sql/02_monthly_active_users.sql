-- 02 · Monthly active users (MAU) and new signups per month.
-- Concepts: GROUP BY on a derived month, CTEs (WITH), LEFT JOIN.

WITH mau AS (
    SELECT STRFTIME('%Y-%m', session_date) AS month,
           COUNT(DISTINCT customer_id)     AS active_users
    FROM app_sessions
    GROUP BY month
),
signups AS (
    SELECT STRFTIME('%Y-%m', signup_date) AS month,
           COUNT(*)                       AS new_customers
    FROM customers
    GROUP BY month
)
SELECT m.month,
       m.active_users,
       COALESCE(s.new_customers, 0) AS new_customers
FROM mau m
LEFT JOIN signups s ON s.month = m.month
ORDER BY m.month;
