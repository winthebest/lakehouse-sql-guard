SELECT
    g.room,
    g.ts,
    g.occupied,
    (
        SELECT c.co2
        FROM room_co2 AS c
        WHERE c.room = g.room
            AND c.ts < g.ts
            AND c.ts >= g.ts - INTERVAL 7 DAY
        ORDER BY abs(date_diff('second', c.ts, g.ts)), c.ts
        LIMIT 1
    ) AS co2
FROM ground_truth AS g
