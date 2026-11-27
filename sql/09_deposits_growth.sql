-- 09 · Monthly net deposits with month-over-month growth and running total.
-- Concepts: LAG() for previous row, SUM() OVER for running totals.

WITH monthly AS (
    SELECT STRFTIME('%Y-%m', txn_date) AS month,
           SUM(CASE WHEN txn_type = 'DEPOSIT'    THEN amount_aud
                    WHEN txn_type = 'WITHDRAWAL' THEN -amount_aud ELSE 0 END) AS net_deposits
    FROM transactions
    WHERE status = 'SUCCESS'
    GROUP BY month
)
SELECT month,
       ROUND(net_deposits, 0)                                               AS net_deposits_aud,
       ROUND(100.0 * (net_deposits - LAG(net_deposits) OVER (ORDER BY month))
             / LAG(net_deposits) OVER (ORDER BY month), 1)                  AS mom_growth_pct,
       ROUND(SUM(net_deposits) OVER (ORDER BY month), 0)                    AS cumulative_aud
FROM monthly
ORDER BY month;
