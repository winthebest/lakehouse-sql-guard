SELECT
    o.obs_id,
    o.account_id,
    o.obs_ts,
    o.is_fraud,
    f.txn_amount_7d_sum
FROM observations AS o
LEFT JOIN transaction_features AS f
    ON f.account_id = o.account_id
    AND f.feature_ts >= o.obs_ts - INTERVAL 3 DAY
    AND f.feature_ts < o.obs_ts - INTERVAL 12 HOUR
QUALIFY ROW_NUMBER() OVER (PARTITION BY o.obs_id ORDER BY f.feature_ts DESC) = 1
