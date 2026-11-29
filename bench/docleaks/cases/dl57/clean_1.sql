SELECT
    s.user_id,
    s.application_date,
    s.target,
    AVG(t.amount) AS avg_purchase
FROM spine AS s
LEFT JOIN transactions AS t
    ON t.user_id = s.user_id
    AND t.transaction_date <= s.application_date
GROUP BY s.user_id, s.application_date, s.target
