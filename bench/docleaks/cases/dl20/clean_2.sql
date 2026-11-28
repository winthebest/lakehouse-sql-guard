SELECT
    o.obs_id,
    o.account_id,
    o.obs_ts,
    o.is_fraud,
    (
        SELECT f.txn_count_7d
        FROM transaction_features AS f
        WHERE f.account_id = o.account_id
            AND f.feature_ts >= o.obs_ts - INTERVAL 3 DAY
            AND f.feature_ts < o.obs_ts
            AND f.landed_at < o.obs_ts
        ORDER BY f.feature_ts DESC
        LIMIT 1
    ) AS txn_count_7d
FROM observations AS o
