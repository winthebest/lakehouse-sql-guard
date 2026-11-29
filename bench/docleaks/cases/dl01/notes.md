# dl01 notes

- leaky_1.sql (L1): the frame `15 FOLLOWING` averages the fraud flags of the provider's next 15 claims, which are dated after claim_date; the current claim's own flag is in the frame too.
- clean_1.sql: the frame `14 PRECEDING AND 1 PRECEDING` reads only earlier claims of the provider, at least two days back, whose flags are settled (label_known_after 1 day).
- leaky_2.sql (L1): `RANGE ... INTERVAL 15 DAYS FOLLOWING` counts fraud flags of claims up to 15 days after claim_date, and the current claim's own flag.
- clean_2.sql: the range ends one day before claim_date; with claims at least two days apart, every claim in it is earlier and settled.
- leaky_3.sql (L1): the self-join takes the provider's other claims up to 15 days after claim_date.
- clean_3.sql: the join window ends one day before claim_date, so it only takes earlier, settled claims.
