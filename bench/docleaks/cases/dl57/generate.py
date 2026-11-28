"""Synthetic applications and purchases for the dl57 case. Usage: python generate.py OUT_DIR

spine holds one application per user (user_id, application_date, target). transactions holds the
user's purchases (user_id, transaction_date, amount) from six months before the application to
six months after. Users with target 1 spend much more after applying, so purchase aggregates over
all history carry the outcome. User 1 is the documentation's example: an application on
2024-01-15 and purchases of 50, 100 and 200 on 2024-01-10, 2024-01-20 and 2024-01-30.
"""

import csv
import datetime as dt
import random
import sys
from pathlib import Path

rng = random.Random(5757)
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)

spine = [[1, dt.date(2024, 1, 15), 1]]
transactions = [
    [1, dt.date(2024, 1, 10), 50.0],
    [1, dt.date(2024, 1, 20), 100.0],
    [1, dt.date(2024, 1, 30), 200.0],
]
for user in range(2, 301):
    applied = dt.date(2024, 1, 1) + dt.timedelta(days=rng.randint(0, 180))
    target = 1 if rng.random() < 0.3 else 0
    spine.append([user, applied, target])
    base = rng.uniform(20, 120)
    for _ in range(rng.randint(1, 8)):
        d = applied - dt.timedelta(days=rng.randint(0, 180))
        transactions.append([user, d, round(base * rng.uniform(0.5, 1.5), 2)])
    for _ in range(rng.randint(0, 6) + (4 if target else 0)):
        d = applied + dt.timedelta(days=rng.randint(1, 180))
        transactions.append(
            [user, d, round(base * rng.uniform(0.5, 1.5) * (3 if target else 1), 2)]
        )

with (out / "spine.csv").open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["user_id", "application_date", "target"])
    for u, d, t in spine:
        w.writerow([u, d.isoformat(), t])

transactions.sort(key=lambda r: (r[1], r[0], r[2]))
with (out / "transactions.csv").open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["user_id", "transaction_date", "amount"])
    for u, d, a in transactions:
        w.writerow([u, d.isoformat(), f"{a:.2f}"])
