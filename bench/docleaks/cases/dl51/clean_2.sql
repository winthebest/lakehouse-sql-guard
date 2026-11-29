SELECT
    l.user_id,
    l.label_time,
    l.churned,
    arg_max(f.tier, f.updated_at) AS tier
FROM labels AS l
LEFT JOIN features AS f
    ON f.user_id = l.user_id
    AND f.updated_at < l.label_time
GROUP BY l.user_id, l.label_time, l.churned
