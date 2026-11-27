-- 01 · KPI overview — the headline numbers a manager asks for first.
-- Concepts: aggregate functions, scalar subqueries, CASE inside aggregates.
-- "Today" in this dataset is 2026-06-30.

SELECT
    (SELECT COUNT(*) FROM customers)                                   AS total_customers,
    (SELECT COUNT(DISTINCT customer_id) FROM app_sessions
      WHERE session_date > DATE('2026-06-30', '-30 day'))              AS monthly_active_users,
    (SELECT ROUND(SUM(CASE WHEN txn_type = 'DEPOSIT' THEN amount_aud
                           WHEN txn_type = 'WITHDRAWAL' THEN -amount_aud END), 0)
       FROM transactions WHERE status = 'SUCCESS')                     AS net_deposits_aud,
    (SELECT ROUND(SUM(fee_aud), 0) FROM transactions)                  AS total_fee_revenue_aud,
    (SELECT ROUND(100.0 * SUM(status = 'FAILED') / COUNT(*), 2)
       FROM transactions)                                              AS failed_txn_pct,
    (SELECT ROUND(AVG(satisfaction_score), 2) FROM support_tickets)    AS avg_csat;
