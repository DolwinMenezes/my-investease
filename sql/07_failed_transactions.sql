-- 07 · Failed-transaction rate by product and quarter — an operations health check.
-- Concepts: computed quarter, HAVING to filter groups.

SELECT STRFTIME('%Y', txn_date) || '-Q' || ((CAST(STRFTIME('%m', txn_date) AS INT) + 2) / 3) AS quarter,
       product,
       COUNT(*)                                          AS attempts,
       SUM(status = 'FAILED')                            AS failed,
       ROUND(100.0 * SUM(status = 'FAILED') / COUNT(*), 2) AS failure_rate_pct
FROM transactions
GROUP BY quarter, product
HAVING COUNT(*) >= 100
ORDER BY quarter, failure_rate_pct DESC;
