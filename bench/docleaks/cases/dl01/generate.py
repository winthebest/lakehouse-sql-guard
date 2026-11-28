"""Synthetic insurance claims for the dl01 case. Usage: python generate.py OUT_DIR

One table, claims: every claim is a prediction row and, once its fraud flag is settled, history
for the provider's later claims. Each provider files at most one claim per day, at least two days
apart, so the flag of every earlier claim is settled (one day after the claim) by the next claim.
Providers go through spells of fraud, so a window that also reads the provider's later claims
carries strong signal about the current claim.
"""

import csv
import datetime as dt
import random
import sys
from pathlib import Path

rng = random.Random(20250801)
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)

START = dt.date(2024, 1, 1)
DAYS = 240
rows = []
for provider_id in range(1, 21):
    base = rng.choice([0.02, 0.05, 0.1])
    day = rng.randint(0, 5)
    spell_until = -1
    while day < DAYS:
        if day > spell_until and rng.random() < 0.04:
            spell_until = day + rng.randint(15, 40)
        p = 0.6 if day <= spell_until else base
        fraud = 1 if rng.random() < p else 0
        amount = round(rng.uniform(80, 900) * (2.5 if fraud else 1.0), 2)
        rows.append([provider_id, START + dt.timedelta(days=day), amount, fraud])
        day += rng.randint(2, 6)

rows.sort(key=lambda r: (r[1], r[0]))
with (out / "claims.csv").open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["claim_id", "provider_id", "claim_date", "amount", "is_fraud"])
    for i, (provider_id, day, amount, fraud) in enumerate(rows, start=1):
        w.writerow([i, provider_id, day.isoformat(), f"{amount:.2f}", fraud])
