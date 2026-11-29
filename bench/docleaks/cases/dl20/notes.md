# dl20 notes

- leaky_1.sql (L4): the join window [obs_ts - 3 days, obs_ts) bounds only feature_ts; feature rows from the last 1 to 11 hours have not landed at obs_ts, and the newest of them is chosen.
- clean_1.sql: the window ends at obs_ts - 12 hours (the source delay), and every row lands within 11 hours of feature_ts, so every row read had landed at obs_ts.
- leaky_2.sql (L4): the subquery reads the newest feature row by feature_ts before obs_ts, landed or not.
- clean_2.sql: the subquery also requires `landed_at < obs_ts`, so it reads the newest row already in the table.
- leaky_3.sql (L4): the 3-day aggregates include rows whose feature_ts is before obs_ts but which landed after it.
- clean_3.sql: the aggregates stop at obs_ts - 12 hours, so every row in them had landed.
