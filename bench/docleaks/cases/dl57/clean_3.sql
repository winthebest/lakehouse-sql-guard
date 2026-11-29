SELECT
    s.user_id,
    s.application_date,
    s.target,
    coalesce(SUM(t.amount), 0) AS spend_90d
FROM spine AS s
LEFT JOIN transactions AS t
    ON t.user_id = s.user_id
    AND t.transaction_date > s.application_date - INTERVAL 90 DAY
    AND t.transaction_date <= s.application_date
GROUP BY s.user_id, s.application_date, s.target
