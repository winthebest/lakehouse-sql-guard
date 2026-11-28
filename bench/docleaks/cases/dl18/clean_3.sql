SELECT
    e.driver_id,
    e.event_timestamp,
    e.trip_success,
    AVG(s.earnings_today) AS earnings_today_avg_2h,
    MAX(s.trips_today) AS trips_today_max_2h
FROM entity_df AS e
LEFT JOIN driver_hourly_stats AS s
    ON s.driver_id = e.driver_id
    AND s.event_timestamp < e.event_timestamp
    AND s.event_timestamp >= e.event_timestamp - INTERVAL 2 HOUR
    AND s.created < e.event_timestamp
GROUP BY e.driver_id, e.event_timestamp, e.trip_success
