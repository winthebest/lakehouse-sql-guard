"""A calendar day on a timestamp with a time zone is 23, 24 or 25 hours long where the zone changes
its clock. A bound that adds a day-sized interval to an hour-sized one (`- INTERVAL 1 DAY +
INTERVAL 24 HOUR`) is zero hours only on days without a change: on the others it lands up to an
hour after the prediction time, so facts stamped in that hour pass.

The same arithmetic on plain timestamps (no zone, no change of clock) is exact, and a single unit
kind (`INTERVAL 1 DAY`, `INTERVAL 24 HOUR`) is read as it was written."""

import pytest

from sqlguard.leakage.spec import LeakageSpec
from sqlguard.leakage.validator import validate

SPEC = {
    "label_table": "labels",
    "entity_keys": ["user_id"],
    "prediction_ts": "label_ts",
    "label_columns": ["churned"],
    "time_columns": {"events": "event_ts"},
    "availability_columns": {"events": "ingested_at"},
}


def schema(kind: str) -> dict:
    return {
        "labels": {"user_id": "BIGINT", "label_ts": kind, "churned": "BIGINT"},
        "events": {
            "user_id": "BIGINT",
            "event_ts": kind,
            "ingested_at": kind,
            "amount": "DOUBLE",
        },
    }


def rules(bound: str, kind: str = "TIMESTAMPTZ", feature_side: str = "e.ingested_at") -> set[str]:
    sql = (
        "SELECT l.user_id, l.label_ts, l.churned, SUM(e.amount) AS total "
        "FROM labels l LEFT JOIN events e ON e.user_id = l.user_id "
        f"AND {feature_side} < {bound} AND e.event_ts < {bound} GROUP BY 1, 2, 3"
    )
    spec = LeakageSpec.from_dict(SPEC)
    return {f.rule_id for f in validate(sql, spec, schema=schema(kind)).findings}


# nets of zero, or of less than an hour, written with a day and hours
CANCELLING = [
    "l.label_ts - INTERVAL 1 DAY + INTERVAL 24 HOUR",
    "l.label_ts + INTERVAL 24 HOUR - INTERVAL 1 DAY",
    "l.label_ts - INTERVAL 24 HOUR + INTERVAL 1 DAY",
    "l.label_ts - INTERVAL 1 DAY + INTERVAL 23 HOUR + INTERVAL 30 MINUTE",
    "l.label_ts - INTERVAL 1 DAY + INTERVAL 22 HOUR + INTERVAL 30 MINUTE",
    "l.label_ts - INTERVAL 200 DAY + INTERVAL 4800 HOUR",
    "l.label_ts - INTERVAL '1 day' + INTERVAL '24 hours'",
    "l.label_ts - INTERVAL 7 DAY + INTERVAL 168 HOUR",
    "l.label_ts - INTERVAL 2 WEEK + INTERVAL 336 HOUR",
]

# hours given as seconds of an epoch number, or a day shift applied after a cast to an instant
EPOCH_AND_CAST = [
    ("epoch(l.label_ts - INTERVAL 1 DAY) + 86400", "epoch(e.ingested_at)", "epoch(e.event_ts)"),
    (
        "CAST(l.label_ts AS TIMESTAMPTZ) - INTERVAL 1 DAY + INTERVAL 24 HOUR",
        "e.ingested_at",
        "e.event_ts",
    ),
]


@pytest.mark.parametrize("bound", CANCELLING)
def test_a_day_and_hours_that_cancel_on_an_instant_column_are_not_a_strict_bound(bound):
    assert rules(bound) != set()


@pytest.mark.parametrize("bound", CANCELLING)
def test_the_same_arithmetic_on_plain_timestamps_stays_a_bound(bound):
    # a plain timestamp has no zone, so a day is always 24 hours and the net is what it says
    assert rules(bound, kind="TIMESTAMP") == set()


@pytest.mark.parametrize(
    "bound",
    [
        "l.label_ts - INTERVAL 1 DAY",
        "l.label_ts - INTERVAL 24 HOUR",
        "l.label_ts - INTERVAL 1 DAY - INTERVAL 1 HOUR",
        "l.label_ts - INTERVAL 1 DAY + INTERVAL 12 HOUR",
        "l.label_ts - INTERVAL 1 DAY + INTERVAL 21 HOUR",
        "l.label_ts - INTERVAL 2 DAY + INTERVAL 24 HOUR",
        "l.label_ts - INTERVAL 7 DAY + INTERVAL 160 HOUR",
    ],
)
def test_a_margin_of_more_than_an_hour_survives_the_change_of_clock(bound):
    assert rules(bound) == set()
    assert rules(bound, kind="TIMESTAMP") == set()


@pytest.mark.parametrize(("bound", "availability", "event"), EPOCH_AND_CAST)
def test_hours_written_as_epoch_seconds_or_a_day_after_a_cast_to_an_instant_keep_the_slack(
    bound, availability, event
):
    sql = (
        "SELECT l.user_id, l.label_ts, l.churned, SUM(e.amount) AS total "
        "FROM labels l LEFT JOIN events e ON e.user_id = l.user_id "
        f"AND {availability} < {bound} AND {event} < {bound} GROUP BY 1, 2, 3"
    )
    spec = LeakageSpec.from_dict(SPEC)
    plain = {f.rule_id for f in validate(sql, spec, schema=schema("TIMESTAMP")).findings}
    instant = {f.rule_id for f in validate(sql, spec, schema=schema("TIMESTAMPTZ")).findings}
    assert instant != set()
    assert plain == set() or "CAST" in bound  # a cast to an instant makes a plain column one
