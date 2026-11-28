WITH ranked AS (
    SELECT
        l.user_id,
        f.country,
        ROW_NUMBER() OVER (PARTITION BY l.user_id ORDER BY f.updated_at DESC) AS rn
    FROM labels AS l
    JOIN features AS f
        ON f.user_id = l.user_id
        AND f.updated_at < l.label_time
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
