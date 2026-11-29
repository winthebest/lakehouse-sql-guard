"""Synthetic churn labels and user feature history for the dl51 case.

Usage: python generate.py OUT_DIR

features holds every version of a user's country and tier, stamped with updated_at. labels holds
one churn outcome per user at label_time. When a user churns, the tier is set to 'free' at exactly
label_time and to 'cancelled' some days later; users who stay sometimes upgrade later. So the
newest feature row, or the row stamped at label_time, carries the outcome.
"""

import csv
import datetime as dt
import random
import sys
from pathlib import Path

rng = random.Random(5151)
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)

FMT = "%Y-%m-%d %H:%M:%S"
COUNTRIES = ["US", "DE", "FR", "VN", "BR", "IN"]
TIERS = ["free", "basic", "pro"]


def at(day0: dt.datetime, max_days: int) -> dt.datetime:
    return day0 + dt.timedelta(
        days=rng.randint(0, max_days),
        hours=rng.randint(0, 23),
        minutes=rng.randint(0, 59),
        seconds=rng.randint(0, 59),
    )


labels, features = [], []
for user in range(1, 301):
    signup = at(dt.datetime(2023, 1, 1), 150)
    label_time = at(dt.datetime(2023, 7, 1), 120)
    churned = 1 if rng.random() < 0.25 else 0
    country, tier = rng.choice(COUNTRIES), rng.choice(TIERS[1:])
    rows = {signup: (country, tier)}
    for _ in range(rng.randint(0, 3)):
        t = at(signup, 340)
        if t == label_time or t in rows:
            continue
        if rng.random() < 0.3:
            country = rng.choice(COUNTRIES)
        else:
            tier = rng.choice(TIERS)
        rows[t] = (country, tier)
    history = sorted(rows.items())
    if churned:
        before = [v for t, v in history if t < label_time]
        country_now = before[-1][0] if before else country
        rows[label_time] = (country_now, "free")
        rows[label_time + dt.timedelta(days=rng.randint(1, 20))] = (country_now, "cancelled")
    elif rng.random() < 0.3:
        rows[label_time + dt.timedelta(days=rng.randint(1, 60))] = (rng.choice(COUNTRIES), "pro")
    labels.append([user, label_time, churned])
    for t, (c, tr) in sorted(rows.items()):
        features.append([user, t, c, tr])

features.sort(key=lambda r: (r[1], r[0]))
with (out / "features.csv").open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["user_id", "updated_at", "country", "tier"])
    for u, t, c, tr in features:
        w.writerow([u, t.strftime(FMT), c, tr])

with (out / "labels.csv").open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["user_id", "label_time", "churned"])
    for u, t, ch in labels:
        w.writerow([u, t.strftime(FMT), ch])
