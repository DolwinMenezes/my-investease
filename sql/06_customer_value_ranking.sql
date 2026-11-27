-- 06 · Rank customers by fee revenue within each state; split into deciles.
-- Concepts: window functions RANK(), NTILE(), PARTITION BY.

WITH customer_value AS (
    SELECT c.customer_id, c.state, c.plan,
           ROUND(SUM(t.fee_aud), 2) AS lifetime_fees_aud,
           COUNT(t.txn_id)          AS txn_count
    FROM customers c
    JOIN transactions t ON t.customer_id = c.customer_id
    GROUP BY c.customer_id, c.state, c.plan
)
SELECT *
FROM (
    SELECT customer_id, state, plan, lifetime_fees_aud, txn_count,
           RANK()   OVER (PARTITION BY state ORDER BY lifetime_fees_aud DESC) AS rank_in_state,
           NTILE(10) OVER (ORDER BY lifetime_fees_aud DESC)                    AS value_decile
    FROM customer_value
)
WHERE rank_in_state <= 3
ORDER BY state, rank_in_state;
