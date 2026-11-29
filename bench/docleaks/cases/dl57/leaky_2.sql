WITH customer_spend AS (
    SELECT
        user_id,
        COUNT(*) AS purchase_count,
        SUM(amount) AS total_spend
    FROM transactions
    GROUP BY user_id
)
SELECT
    s.user_id,
    s.application_date,
    s.target,
    coalesce(c.purchase_count, 0) AS purchase_count,
    coalesce(c.total_spend, 0) AS total_spend
FROM spine AS s
LEFT JOIN customer_spend AS c
    ON c.user_id = s.user_id
