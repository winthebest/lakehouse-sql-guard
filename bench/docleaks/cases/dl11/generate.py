"""Synthetic room sensors and occupancy observations for the dl11 case.

Usage: python generate.py OUT_DIR

Three sensor tables (room_co2, room_temperature, room_humidity) hold readings keyed by room and
ts, taken every 20 to 40 minutes. ground_truth holds occupancy observations keyed by room and ts.
CO2, temperature and humidity rise while a room is occupied, so a reading taken just after an
observation carries the observed state. Room 104's humidity sensor is off for nine days, so the
7-day lookback leaves some observations without a humidity value. Room 101 has an observation at
08:50 and a CO2 reading of 630 at 08:52 on the same morning.
"""

import csv
import datetime as dt
import random
import sys
from pathlib import Path

rng = random.Random(1111)
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)

START = dt.datetime(2024, 3, 1, 0, 0, 0)
END = START + dt.timedelta(days=20)
ROOMS = [101, 102, 103, 104]
FMT = "%Y-%m-%d %H:%M:%S"
SPECIAL_OBS = dt.datetime(2024, 3, 12, 8, 50, 0)
SPECIAL_CO2 = dt.datetime(2024, 3, 12, 8, 52, 0)


def occupied(room: int, t: dt.datetime) -> int:
    if t.weekday() >= 5:
        return 0
    start = 8 + (room % 3)
    return 1 if start <= t.hour < start + 6 + (room % 2) * 2 else 0


co2, temperature, humidity, truth = [], [], [], []
for room in ROOMS:
    t = START + dt.timedelta(minutes=rng.randint(0, 30), seconds=rng.randint(0, 59))
    while t < END:
        occ = occupied(room, t)
        if not (room == 101 and abs((t - SPECIAL_CO2).total_seconds()) < 60):
            co2.append([room, t, round(420 + occ * rng.uniform(250, 500) + rng.gauss(0, 25))])
        temperature.append(
            [room, t, round(20.5 + occ * rng.uniform(1.0, 2.5) + rng.gauss(0, 0.3), 2)]
        )
        off = room == 104 and dt.datetime(2024, 3, 6) <= t < dt.datetime(2024, 3, 15)
        if not off:
            humidity.append([room, t, round(38 + occ * rng.uniform(5, 12) + rng.gauss(0, 1.5), 1)])
        t += dt.timedelta(minutes=rng.randint(20, 40), seconds=rng.randint(0, 59))
    seen = set()
    while len(seen) < 60:
        day = rng.randint(1, 19)
        obs = START + dt.timedelta(days=day, hours=rng.randint(6, 19), minutes=rng.randint(0, 59))
        if obs not in seen and not (room == 101 and obs.date() == SPECIAL_OBS.date()):
            seen.add(obs)
    if room == 101:
        seen.add(SPECIAL_OBS)
        co2.append([room, SPECIAL_CO2, 630])
    for obs in seen:
        # the 08:50 observation in room 101 records people arriving early
        truth.append([room, obs, 1 if obs == SPECIAL_OBS else occupied(room, obs)])


def write(name: str, header: list[str], rows: list[list]) -> None:
    rows.sort(key=lambda r: (r[1], r[0]))
    with (out / f"{name}.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        for r in rows:
            w.writerow([r[0], r[1].strftime(FMT), *r[2:]])


write("room_co2", ["room", "ts", "co2"], co2)
write("room_temperature", ["room", "ts", "temperature"], temperature)
write("room_humidity", ["room", "ts", "humidity"], humidity)
write("ground_truth", ["room", "ts", "occupied"], truth)
