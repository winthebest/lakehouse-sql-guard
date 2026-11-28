"""Synthetic observations and a delayed feature table for the dl20 case.

Usage: python generate.py OUT_DIR

transaction_features holds one feature row per account every six hours (feature_ts). A row lands
in the table at landed_at, between 1 and 11 hours after feature_ts (the declared source delay is
12 hours). observations holds the prediction rows (obs_id, account_id, obs_ts, is_fraud). A fraud
spell starts a few hours before a fraud observation and shows in the next feature rows, so a
feature row that has not landed yet carries signal about the observation.
"""

import csv
import datetime as dt
import random
import sys
from pathlib import Path

rng = random.Random(2020)
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)

START = dt.datetime(2024, 1, 1, 0, 0, 0)
DAYS = 30
STEP = dt.timedelta(hours=6)
FMT = "%Y-%m-%d %H:%M:%S"

features, observations = [], []
obs_id = 0
for account in range(1, 31):
    spells = []
    obs_times = sorted(
        START
        + dt.timedelta(
            days=rng.randint(4, DAYS - 2),
            hours=rng.randint(0, 23),
            minutes=rng.randint(0, 59),
            seconds=rng.randint(1, 59),
        )
        for _ in range(10)
    )
    for t in obs_times:
        fraud = 1 if rng.random() < 0.2 else 0
        if fraud:
            spells.append((t - dt.timedelta(hours=rng.randint(1, 5)), t + dt.timedelta(hours=8)))
        obs_id += 1
        observations.append([obs_id, account, t, fraud])
    base = rng.uniform(40, 300)
    window = []
    ts = START
    while ts < START + dt.timedelta(days=DAYS):
        hot = any(a <= ts <= b + dt.timedelta(days=1) for a, b in spells)
        amount = round(base * rng.uniform(0.5, 1.5) * (6 if hot else 1), 2)
        count = rng.randint(0, 4) + (5 if hot else 0)
        window = (window + [(amount, count)])[-28:]
        landed = ts + dt.timedelta(hours=rng.randint(1, 10), minutes=rng.randint(0, 59))
        features.append(
            [
                account,
                ts,
                landed,
                round(sum(a for a, _ in window), 2),
                sum(c for _, c in window),
            ]
        )
        ts += STEP

features.sort(key=lambda r: (r[1], r[0]))
with (out / "transaction_features.csv").open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["account_id", "feature_ts", "landed_at", "txn_amount_7d_sum", "txn_count_7d"])
    for a, ts, landed, amt, cnt in features:
        w.writerow([a, ts.strftime(FMT), landed.strftime(FMT), f"{amt:.2f}", cnt])

with (out / "observations.csv").open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["obs_id", "account_id", "obs_ts", "is_fraud"])
    for oid, a, t, fraud in observations:
        w.writerow([oid, a, t.strftime(FMT), fraud])
