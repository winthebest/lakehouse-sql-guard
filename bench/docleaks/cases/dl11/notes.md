# dl11 notes

- leaky_1.sql (L2): the subquery takes the room's newest temperature reading in the whole table, with no bound on t.ts, so every observation gets a reading taken after it.
- clean_1.sql: `t.ts < g.ts` with a 7-day lookback takes the latest reading strictly before the observation.
- leaky_2.sql (L2): the nearest reading by absolute time difference is after the observation whenever the next reading is closer than the previous one (the CO2 reading of 630 at 08:52 for the 08:50 observation in room 101).
- clean_2.sql: the same nearest-reading lookup restricted to readings strictly before ts within 7 days.
- leaky_3.sql (L2): the join on room alone lets arg_max pick the room's newest humidity reading, after the observation.
- clean_3.sql: the join bounds h.ts strictly before g.ts and within 7 days; arg_max then takes the latest known reading (NULL during room 104's outage).
