WITH ranked AS (
    SELECT
        user_id,
        country,
        ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY updated_at DESC) AS rn
    FROM features
)
SELECT
    l.user_id,
    l.label_time,
    l.churned,
    r.country
FROM labels AS l
LEFT JOIN ranked AS r
    ON r.user_id = l.user_id
    AND r.rn = 1
