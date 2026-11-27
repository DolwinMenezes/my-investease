-- 10 · Early-warning list: still-active customers whose app usage dropped
-- sharply (last 30 days vs. the 60 days before). Hand this to the retention team.
-- Concepts: conditional aggregation over date windows, ratio thresholds.

WITH usage AS (
    SELECT customer_id,
           SUM(session_date >  DATE('2026-06-30', '-30 day'))                      AS sessions_last_30d,
           SUM(session_date <= DATE('2026-06-30', '-30 day')
               AND session_date > DATE('2026-06-30', '-90 day')) / 2.0             AS avg_sessions_prior_30d
    FROM app_sessions
    WHERE session_date > DATE('2026-06-30', '-90 day')
    GROUP BY customer_id
)
SELECT u.customer_id, c.plan, c.acquisition_channel,
       u.avg_sessions_prior_30d,
       u.sessions_last_30d,
       ROUND(100.0 * (u.sessions_last_30d - u.avg_sessions_prior_30d) / u.avg_sessions_prior_30d, 0) AS change_pct
FROM usage u
JOIN customers c ON c.customer_id = u.customer_id
WHERE u.avg_sessions_prior_30d >= 4
  AND u.sessions_last_30d <= 0.5 * u.avg_sessions_prior_30d
ORDER BY change_pct, u.avg_sessions_prior_30d DESC;
