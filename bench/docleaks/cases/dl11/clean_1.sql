SELECT
    g.room,
    g.ts,
    g.occupied,
    (
        SELECT t.temperature
        FROM room_temperature AS t
        WHERE t.room = g.room
            AND t.ts < g.ts
            AND t.ts >= g.ts - INTERVAL 7 DAY
        ORDER BY t.ts DESC
        LIMIT 1
    ) AS temperature
FROM ground_truth AS g
