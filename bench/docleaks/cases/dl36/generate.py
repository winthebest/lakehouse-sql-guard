"""Synthetic sessions, events, orders and visitor mapping for the dl36 case.

Usage: python generate.py OUT_DIR

SESSIONS are the spine: one row per visit with IS_CONVERTED. About a third of the visitors convert
in one of their sessions; a row in VISITOR_SUBSCRIBER_MAPPING is written a few minutes after that
session starts, and the visitor places ORDERS afterwards. Each session writes EVENTS during its
first 30 minutes; an event lands in the table (LOADED_AT) 1 to 119 minutes after EVENT_TS. Some
visitors come back within a few hours, so recent events of an earlier visit may not have landed
when the next visit starts.
"""

import csv
import datetime as dt
import random
import sys
from pathlib import Path

rng = random.Random(3636)
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)

START = dt.datetime(2024, 5, 1, 0, 0, 0)
END = START + dt.timedelta(days=60)
FMT = "%Y-%m-%d %H:%M:%S"

sessions, events, orders, mapping = [], [], [], []
session_id = 0
for user in range(1, 151):
    n = rng.randint(2, 6)
    t = START + dt.timedelta(
        days=rng.randint(0, 20),
        hours=rng.randint(7, 22),
        minutes=rng.randint(0, 59),
        seconds=rng.randint(0, 59),
    )
    starts = []
    for _ in range(n):
        if t >= END - dt.timedelta(days=1):
            break
        starts.append(t)
        if rng.random() < 0.4:
            t += dt.timedelta(minutes=rng.randint(35, 360), seconds=rng.randint(0, 59))
        else:
            t += dt.timedelta(days=rng.randint(1, 12), minutes=rng.randint(0, 600))
    converts_at = rng.randrange(1, len(starts)) if len(starts) > 1 and rng.random() < 0.35 else None
    for i, s in enumerate(starts):
        session_id += 1
        converted = 1 if i == converts_at else 0
        sessions.append([session_id, user, s, converted])
        k = rng.randint(3, 12) + (6 if converts_at is not None and i >= converts_at - 1 else 0)
        offsets = sorted(rng.sample(range(1, 1800), k))
        for off in offsets:
            ev = s + dt.timedelta(seconds=off)
            events.append(
                [
                    user,
                    ev,
                    ev + dt.timedelta(minutes=rng.randint(1, 119), seconds=rng.randint(0, 59)),
                ]
            )
        if converted:
            mapped = s + dt.timedelta(minutes=rng.randint(5, 40))
            mapping.append([user, 90000 + user, mapped])
            o = mapped
            for _ in range(rng.randint(1, 4)):
                o += dt.timedelta(hours=rng.randint(1, 200), minutes=rng.randint(0, 59))
                if o < END:
                    orders.append([user, o])
    if converts_at is None and rng.random() < 0.15:
        o = starts[0] + dt.timedelta(days=rng.randint(1, 30), minutes=rng.randint(0, 900))
        if o < END:
            orders.append([user, o])


def write(name: str, header: list[str], rows: list[list]) -> None:
    with (out / f"{name}.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        for r in rows:
            w.writerow([v.strftime(FMT) if isinstance(v, dt.datetime) else v for v in r])


write("SESSIONS", ["SESSION_ID", "USER_ID", "SESSION_START_TS", "IS_CONVERTED"], sessions)
write("EVENTS", ["USER_ID", "EVENT_TS", "LOADED_AT"], sorted(events, key=lambda r: (r[1], r[0])))
write("ORDERS", ["USER_ID", "ORDER_TS"], sorted(orders, key=lambda r: (r[1], r[0])))
write("VISITOR_SUBSCRIBER_MAPPING", ["VISITOR_ID", "SUBSCRIBER_ID", "MAPPED_AT"], mapping)
