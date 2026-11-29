SELECT
    e.driver_id,
    e.event_timestamp,
    e.trip_success,
    s.trips_today
FROM entity_df AS e
LEFT JOIN driver_hourly_stats AS s
    ON s.driver_id = e.driver_id
    AND s.event_timestamp < e.event_timestamp
    AND s.event_timestamp >= e.event_timestamp - INTERVAL 2 HOUR
    AND s.created < e.event_timestamp
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY e.driver_id, e.event_timestamp
    ORDER BY s.event_timestamp DESC, s.created DESC
) = 1
