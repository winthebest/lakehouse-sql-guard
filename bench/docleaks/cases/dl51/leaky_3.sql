SELECT
    l.user_id,
    l.label_time,
    l.churned,
    (
        SELECT f.tier
        FROM features AS f
        WHERE f.user_id = l.user_id
            AND f.updated_at <= l.label_time
        ORDER BY f.updated_at DESC
        LIMIT 1
    ) AS tier
FROM labels AS l
