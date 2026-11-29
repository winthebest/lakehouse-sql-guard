# dl36 notes

- leaky_1.sql (L2): USER_FEATURES has one row per user with MAX(EVENT_TS) over all events, so every session gets the user's last event ever, including events of this and later sessions.
- clean_1.sql: the last event is taken over events with EVENT_TS more than 2 hours before SESSION_START_TS; every such event has landed (lag under 2 hours).
- leaky_2.sql (L2): USER_ORDERS has one row per user with the last order ever, often placed after the session.
- clean_2.sql: the last order is taken over orders strictly before SESSION_START_TS (ORDERS has no load lag).
- leaky_3.sql (L1, also L2): the mapping row is joined without a bound on MAPPED_AT, so sessions before (and including) the converting session are marked as a known subscriber.
- clean_3.sql: only mappings with MAPPED_AT strictly before SESSION_START_TS count.
- leaky_4.sql (L4): the 24-hour count bounds only EVENT_TS < SESSION_START_TS; events of a visit a few hours earlier may land after the session starts.
- clean_4.sql: the window ends 2 hours before SESSION_START_TS, the guide's conservative cutoff, so every event counted had landed.
