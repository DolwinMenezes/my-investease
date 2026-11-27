-- 04 · Fee revenue by product and year — which vertical makes the money?
-- Concepts: GROUP BY multiple columns, share-of-total with a window function.

SELECT STRFTIME('%Y', txn_date)                   AS year,
       product,
       COUNT(*)                                   AS trades,
       ROUND(SUM(amount_aud), 0)                  AS traded_value_aud,
       ROUND(SUM(fee_aud), 0)                     AS fee_revenue_aud,
       ROUND(100.0 * SUM(fee_aud)
             / SUM(SUM(fee_aud)) OVER (PARTITION BY STRFTIME('%Y', txn_date)), 1) AS revenue_share_pct
FROM transactions
WHERE status = 'SUCCESS' AND txn_type IN ('BUY', 'SELL')
GROUP BY year, product
ORDER BY year, fee_revenue_aud DESC;
