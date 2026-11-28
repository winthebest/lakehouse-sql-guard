SELECT
    g.room,
    g.ts,
    g.occupied,
    arg_max(h.humidity, h.ts) AS humidity
FROM ground_truth AS g
LEFT JOIN room_humidity AS h
    ON h.room = g.room
GROUP BY g.room, g.ts, g.occupied
