SELECT
    l.user_id,
    l.label_time,
    l.churned,
    arg_max(f.tier, f.updated_at) AS tier
FROM labels AS l
LEFT JOIN features AS f
    ON f.user_id = l.user_id
GROUP BY l.user_id, l.label_time, l.churned
