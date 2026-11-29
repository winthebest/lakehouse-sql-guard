# dl51 notes

- leaky_1.sql (L2): the ranking orders each user's feature rows by updated_at with no reference to label_time and keeps the newest, so a user whose country changed after label_time gets the later country.
- clean_1.sql: feature rows are joined to the spine row first and limited to updated_at strictly before label_time, then ranked.
- leaky_2.sql (L2): arg_max over every feature row of the user returns the newest tier, which for churned users is 'cancelled', written after label_time.
- clean_2.sql: arg_max over rows with updated_at strictly before label_time.
- leaky_3.sql (L5): `updated_at <= label_time` takes the row stamped exactly at label_time, written when the churn happened (tier 'free'); the boundary is strict.
- clean_3.sql: `updated_at < label_time` takes the last row before the prediction time.
