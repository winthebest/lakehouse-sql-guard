SELECT
    e.driver_id,
    e.event_timestamp,
    e.trip_success,
    (
        SELECT s.earnings_today
        FROM driver_hourly_stats AS s
        WHERE s.driver_id = e.driver_id
            AND s.event_timestamp < e.event_timestamp
            AND s.event_timestamp >= e.event_timestamp - INTERVAL 2 HOUR
            AND s.created < e.event_timestamp
        ORDER BY s.event_timestamp DESC, s.created DESC
        LIMIT 1
    ) AS earnings_today
FROM entity_df AS e
