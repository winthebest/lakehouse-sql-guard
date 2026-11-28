SELECT
    o.obs_id,
    o.account_id,
    o.obs_ts,
    o.is_fraud,
    AVG(f.txn_amount_7d_sum) AS txn_amount_7d_sum_avg_3d,
    MAX(f.txn_count_7d) AS txn_count_7d_max_3d
FROM observations AS o
LEFT JOIN transaction_features AS f
    ON f.account_id = o.account_id
    AND f.feature_ts >= o.obs_ts - INTERVAL 3 DAY
    AND f.feature_ts < o.obs_ts - INTERVAL 12 HOUR
GROUP BY o.obs_id, o.account_id, o.obs_ts, o.is_fraud
