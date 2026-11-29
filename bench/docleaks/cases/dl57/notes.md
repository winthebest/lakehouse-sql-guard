# dl57 notes

- leaky_1.sql (L3): the average runs over all of the user's purchases, including those after application_date (user 1 gets 116.67 instead of 50).
- clean_1.sql: the join keeps purchases with transaction_date <= application_date (the source's inclusive bound, declared as boundary: inclusive at day grain).
- leaky_2.sql (L3): customer_spend counts and sums every purchase of the user, with no upper time bound, and is joined to each application.
- clean_2.sql: customer_spend is computed per application from purchases on or before application_date.
- leaky_3.sql (L3): the 90-day spend has a lower bound only, so it also sums purchases after application_date.
- clean_3.sql: the same window with the upper bound transaction_date <= application_date.
