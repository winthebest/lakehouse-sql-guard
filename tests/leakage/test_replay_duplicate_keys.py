"""Replay takes (entity keys, prediction time) to name one row of the label table. A window that
counts rows (ROWS frames, LAG / LEAD, ROW_NUMBER / RANK) reads a sibling stamped at the same
instant as an earlier row when two rows share the pair, so replay cannot tell what was knowable:
it says UNVERIFIABLE, with the reason, and the verdict stays open. A frame by value (RANGE) puts
rows stamped at the same instant on one side of the cut, and a table without duplicated pairs
keeps its verdict."""

import pyarrow as pa
import pyarrow.compute as pc
import pytest

from sqlguard.leakage.replay import Replayer, ReplayStatus

from .test_replay_time_types import build_catalog, labels_table, spec_for

HEAD = "SELECT l.user_id, l.label_ts, l.churned"
OVER = "PARTITION BY l.user_id ORDER BY l.label_ts"


def with_duplicates() -> pa.Table:
    """Every user's row of the fifth day is there twice, with the other label."""
    base = labels_table("timestamp")
    day = base.filter(pc.equal(pc.day(base.column("label_ts")), 5))
    twin = day.set_column(2, "churned", pc.subtract(1, day.column("churned")))
    return pa.concat_tables([base, twin])


@pytest.fixture(scope="module")
def duplicated(tmp_path_factory):
    return build_catalog(tmp_path_factory.mktemp("dup"), "timestamp", labels=with_duplicates())


@pytest.fixture(scope="module")
def unique(tmp_path_factory):
    return build_catalog(tmp_path_factory.mktemp("uniq"), "timestamp")


def replay(catalog, sql: str, **extra):
    return Replayer(catalog, spec_for("timestamp", **extra)).run(sql)


ROW_COUNTING = [
    f"{HEAD}, LAG(l.churned) OVER ({OVER}) AS prev FROM labels l",
    f"{HEAD}, LEAD(l.churned) OVER ({OVER}) AS nxt FROM labels l",
    f"{HEAD}, AVG(l.churned) OVER ({OVER} ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING) AS ma "
    "FROM labels l",
    f"{HEAD}, ROW_NUMBER() OVER ({OVER}) AS n FROM labels l",
    f"{HEAD}, RANK() OVER ({OVER}) AS r FROM labels l",
    "SELECT * FROM (SELECT l.user_id, l.label_ts, l.churned, "
    "ROW_NUMBER() OVER (PARTITION BY l.user_id ORDER BY l.label_ts DESC) AS rn "
    "FROM labels l) WHERE rn = 1",
    # through a CTE
    f"WITH base AS (SELECT * FROM labels) {HEAD}, "
    f"LAG(l.churned, 2) OVER ({OVER}) AS prev2 FROM base l",
    # a named window
    f"{HEAD}, LAG(l.churned) OVER w AS prev FROM labels l WINDOW w AS ({OVER})",
]


@pytest.mark.parametrize("sql", ROW_COUNTING)
def test_a_row_counting_window_over_duplicated_label_keys_is_unverifiable(duplicated, sql):
    result = replay(duplicated, sql)
    assert result.status is ReplayStatus.UNVERIFIABLE
    assert "more than one row" in result.reason and "user_id" in result.reason
    assert result.insufficient_evidence is False  # an open question, not a small sample


@pytest.mark.parametrize("sql", ROW_COUNTING)
def test_the_same_window_over_unique_label_keys_is_replayed(unique, sql):
    result = replay(unique, sql)
    assert "more than one row" not in result.reason


@pytest.mark.parametrize(
    "sql",
    [
        # a frame by value
        f"{HEAD}, AVG(l.churned) OVER (PARTITION BY l.user_id ORDER BY l.label_ts "
        "RANGE BETWEEN INTERVAL 3 DAY PRECEDING AND INTERVAL 1 DAY PRECEDING) AS ma FROM labels l",
        # no window at all
        f"{HEAD} FROM labels l",
        # a row-counting window over another table
        f"{HEAD}, (SELECT COUNT(*) FROM (SELECT SUM(e.amount) OVER (PARTITION BY e.user_id "
        "ORDER BY e.event_ts ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS s FROM events e "
        "WHERE e.user_id = l.user_id AND e.event_ts < l.label_ts)) AS n FROM labels l",
        # an aggregate over the whole partition: the pair does not decide which row it reads
        f"{HEAD}, COUNT(*) OVER (PARTITION BY l.user_id) AS k FROM labels l",
    ],
)
def test_windows_that_do_not_count_rows_of_the_label_table_keep_their_verdict(duplicated, sql):
    result = replay(duplicated, sql)
    assert "more than one row" not in result.reason


def test_a_single_series_with_repeated_times_is_checked_on_the_time_alone(tmp_path):
    table = labels_table("timestamp")
    catalog = build_catalog(tmp_path, "timestamp", labels=table)
    sql = "SELECT l.label_ts, LAG(l.churned) OVER (ORDER BY l.label_ts) AS prev FROM labels l"
    # the twelve users share each prediction time: with no entity key that is a duplicated pair
    spec = spec_for("timestamp", entity_keys=[])
    result = Replayer(catalog, spec).run(sql)
    assert result.status is ReplayStatus.UNVERIFIABLE and "more than one row" in result.reason


def test_the_verdict_stays_open_when_static_analysis_finds_nothing_and_replay_cannot_say(
    duplicated,
):
    from sqlguard.leakage.validator import validate

    sql = f"{HEAD}, LAG(l.churned) OVER ({OVER}) AS prev FROM labels l"
    spec = spec_for("timestamp", label_known_after=0)
    report = validate(sql, spec, schema=duplicated.schema_for(), catalog=duplicated, replay=True)
    assert report.replay is not None and report.replay.status is ReplayStatus.UNVERIFIABLE
    assert report.verdict == "unverifiable"


def test_a_key_the_label_table_lacks_is_unverifiable_and_not_a_crash(unique):
    sql = f"{HEAD}, LAG(l.churned) OVER ({OVER}) AS prev FROM labels l"
    result = replay(unique, sql, entity_keys=["user_id", "nonexistent_key"])
    assert result.status is ReplayStatus.UNVERIFIABLE
