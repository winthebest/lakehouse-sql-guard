SELECT
    claim_id,
    provider_id,
    claim_date,
    is_fraud,
    SUM(is_fraud) OVER (
        PARTITION BY provider_id
        ORDER BY claim_date
        RANGE BETWEEN INTERVAL 15 DAYS PRECEDING AND INTERVAL 15 DAYS FOLLOWING
    ) AS provider_fraud_claims_window
FROM claims
