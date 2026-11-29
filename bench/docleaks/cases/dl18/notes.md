# dl18 notes

- leaky_1.sql (L4): the join bounds only s.event_timestamp, so a stats row for an earlier hour that was backfilled or corrected after the entity row (created later than e.event_timestamp) is joined, and the ordering prefers the latest-created correction.
- clean_1.sql: `s.created < e.event_timestamp` keeps only stats rows already written at the entity row's time.
- leaky_2.sql (L4): the subquery picks the newest stats row in the 2-hour window by event time and created time, without a bound on created, so later backfills and corrections are returned.
- clean_2.sql: the same lookup with `s.created < e.event_timestamp`.
- leaky_3.sql (L4): the 2-hour aggregates count rows written after the entity row's time (backfilled hours and corrections).
- clean_3.sql: the aggregates only count rows created before the entity row's time.
