WITH customer_spend AS (
    SELECT
        s.user_id,
        COUNT(*) AS purchase_count,
        SUM(t.amount) AS total_spend
    FROM spine AS s
    JOIN transactions AS t
        ON t.user_id = s.user_id
        AND t.transaction_date <= s.application_date
    GROUP BY s.user_id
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
