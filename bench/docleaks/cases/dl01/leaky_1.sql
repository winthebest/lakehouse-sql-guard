SELECT
    claim_id,
    provider_id,
    claim_date,
    is_fraud,
    AVG(is_fraud) OVER (
        PARTITION BY provider_id
        ORDER BY claim_date
        ROWS BETWEEN 14 PRECEDING AND 15 FOLLOWING
    ) AS provider_fraud_rate
FROM claims
