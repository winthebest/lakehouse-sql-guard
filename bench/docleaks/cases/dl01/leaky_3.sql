SELECT
    c.claim_id,
    c.provider_id,
    c.claim_date,
    c.is_fraud,
    AVG(h.is_fraud) AS provider_fraud_rate,
    COUNT(h.claim_id) AS provider_claims_in_window
FROM claims AS c
LEFT JOIN claims AS h
    ON h.provider_id = c.provider_id
    AND h.claim_id <> c.claim_id
    AND h.claim_date BETWEEN c.claim_date - INTERVAL 15 DAY AND c.claim_date + INTERVAL 15 DAY
GROUP BY c.claim_id, c.provider_id, c.claim_date, c.is_fraud
