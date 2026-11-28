"""Synthetic driver stats and entity rows for the dl18 case. Usage: python generate.py OUT_DIR

driver_hourly_stats has one row per driver and hour (event_timestamp on the hour) written a few
minutes later (created). Some hours are missing when first written and backfilled one to three
days later; some hours get a corrected row, with the same event_timestamp and a later created
time. Corrections and backfills lean towards the outcome of the driver's trips in that hour, so
values written later carry signal about trip_success. entity_df holds the entity rows: driver_id,
event_timestamp (never on the hour) and trip_success.
"""

import csv
import datetime as dt
import random
import sys
from pathlib import Path

rng = random.Random(1818)
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)

START = dt.datetime(2021, 4, 12, 0, 0, 0)
HOURS = 5 * 24
DRIVERS = range(1001, 1011)
FMT = "%Y-%m-%d %H:%M:%S"

stats, entities = [], []
for driver in DRIVERS:
    skill = rng.uniform(0.3, 0.8)
    trips = 0
    earnings = 0.0
    good_hours = {}
    for h in range(HOURS):
        hour = START + dt.timedelta(hours=h)
        if hour.hour == 0:
            trips, earnings = 0, 0.0
        good = rng.random() < skill
        good_hours[h] = good
        n = rng.randint(0, 3) + (1 if good else 0)
        trips += n
        earnings = round(earnings + n * rng.uniform(8, 20), 2)
        created = hour + dt.timedelta(minutes=rng.randint(1, 15), seconds=rng.randint(0, 59))
        roll = rng.random()
        if roll < 0.10:
            created += dt.timedelta(days=rng.randint(1, 3))
        stats.append([driver, hour, created, trips, earnings])
        if roll > 0.92:
            bump = 2 if good else -2
            fixed = created + dt.timedelta(days=rng.randint(1, 2), minutes=rng.randint(0, 59))
            stats.append(
                [driver, hour, fixed, max(0, trips + bump), round(earnings + 15 * bump, 2)]
            )
    for _ in range(30):
        h = rng.randint(2, HOURS - 1)
        t = START + dt.timedelta(hours=h, minutes=rng.randint(1, 59), seconds=rng.randint(0, 59))
        if any(e[0] == driver and e[1] == t for e in entities):
            continue
        p = 0.75 if good_hours[h - 1] else 0.3
        entities.append([driver, t, 1 if rng.random() < p else 0])

stats.sort(key=lambda r: (r[1], r[0], r[2]))
with (out / "driver_hourly_stats.csv").open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["driver_id", "event_timestamp", "created", "trips_today", "earnings_today"])
    for d, ev, cr, tr, ea in stats:
        w.writerow([d, ev.strftime(FMT), cr.strftime(FMT), tr, f"{ea:.2f}"])

entities.sort(key=lambda r: (r[1], r[0]))
with (out / "entity_df.csv").open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["driver_id", "event_timestamp", "trip_success"])
    for d, t, s in entities:
        w.writerow([d, t.strftime(FMT), s])
