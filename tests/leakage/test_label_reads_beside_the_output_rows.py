"""A filter on the label chooses output rows only where the output rows are chosen. The same
filter inside a correlated subquery, a lateral or derived table, or on the null-supplying side of
an outer join decides a value that other columns then read (does a row exist, is it null), so the
label reaches a feature through the filter even when the filtered table is the spine row itself.

Each leaky shape reads the label of the very row it describes (equal entity and prediction time),
the way a copy of the spine is read to look at its own outcome. The clean twins keep the same
syntax and filter only the output rows, or read something that is not the label."""

import pytest

from sqlguard.leakage.spec import LeakageSpec
from sqlguard.leakage.validator import static_findings

from .conftest import SCHEMA, SPEC

SAME_ROW = "l2.user_id = l.user_id AND l2.label_ts = l.label_ts"
HEAD = "SELECT l.user_id, l.label_ts, l.churned"


def rules(sql: str) -> set[str]:
    return {f.rule_id for f in static_findings(sql, LeakageSpec.from_dict(SPEC), SCHEMA)}


@pytest.mark.parametrize(
    "query",
    [
        # correlated EXISTS / NOT EXISTS whose WHERE tests the label of the same row
        f"{HEAD}, EXISTS (SELECT 1 FROM labels l2 WHERE {SAME_ROW} AND l2.churned = 1) AS f "
        "FROM labels l",
        f"{HEAD}, NOT EXISTS (SELECT 1 FROM labels l2 WHERE {SAME_ROW} AND l2.churned = 1) AS f "
        "FROM labels l",
        f"{HEAD}, CASE WHEN EXISTS (SELECT 1 FROM labels l2 WHERE {SAME_ROW} AND l2.churned = 1) "
        "THEN 1 ELSE 0 END AS f FROM labels l",
        f"{HEAD}, SUM(CASE WHEN EXISTS (SELECT 1 FROM labels l2 WHERE {SAME_ROW} "
        "AND l2.churned = 1) THEN 1 ELSE 0 END) AS f FROM labels l GROUP BY 1, 2, 3",
        # a window of the same SELECT counts or dates earlier rows by their outcome
        f"{HEAD}, COUNT(*) OVER (PARTITION BY l.user_id ORDER BY l.label_ts ROWS UNBOUNDED "
        "PRECEDING) AS n_prior FROM labels l WHERE l.churned = 1",
        f"{HEAD}, LAG(l.label_ts) OVER (PARTITION BY l.user_id ORDER BY l.label_ts) AS prev_ts "
        "FROM labels l WHERE l.churned = 1",
        # EXISTS that keeps or drops output rows by the label
        f"{HEAD} FROM labels l WHERE EXISTS (SELECT 1 FROM labels l2 WHERE {SAME_ROW} "
        "AND l2.churned = 1)",
        # a scalar subquery and a lateral subquery that count rows by the label
        f"{HEAD}, (SELECT COUNT(*) FROM labels l2 WHERE {SAME_ROW} AND l2.churned = 1) AS f "
        "FROM labels l",
        f"{HEAD}, x.f FROM labels l, LATERAL (SELECT COUNT(*) AS f FROM labels l2 "
        f"WHERE {SAME_ROW} AND l2.churned = 1) x",
        # the null-supplying side of a join: a derived table filtered by the label
        f"{HEAD}, x.user_id IS NOT NULL AS f FROM labels l LEFT JOIN "
        "(SELECT user_id, label_ts FROM labels WHERE churned = 1) x "
        "ON x.user_id = l.user_id AND x.label_ts = l.label_ts",
        # the null-supplying side of a join: the label tested in the WHERE, NULL rows kept
        f"{HEAD}, l2.user_id AS f FROM labels l LEFT JOIN labels l2 ON {SAME_ROW} "
        "WHERE l2.churned = 1 OR l2.churned IS NULL",
        f"{HEAD}, l2.user_id AS f FROM labels l2 RIGHT JOIN labels l ON {SAME_ROW} "
        "WHERE l2.churned = 1 OR l2.churned IS NULL",
        f"{HEAD}, l2.user_id AS f FROM labels l FULL JOIN labels l2 ON {SAME_ROW} "
        "WHERE l2.churned = 1 OR l2.churned IS NULL",
    ],
)
def test_a_label_filter_beside_the_output_rows_is_a_use_of_the_label(query):
    assert "L6" in rules(query)


@pytest.mark.parametrize(
    "query",
    [
        # EXISTS over a temporal table, bounded
        f"{HEAD}, EXISTS (SELECT 1 FROM events e WHERE e.user_id = l.user_id "
        "AND e.ingested_at < l.label_ts - INTERVAL 1 DAY AND e.event_ts < l.label_ts) AS f "
        "FROM labels l",
        # EXISTS over the label table that reads no label column, earlier rows only
        f"{HEAD}, EXISTS (SELECT 1 FROM labels l2 WHERE l2.user_id = l.user_id "
        "AND l2.label_ts < l.label_ts) AS f FROM labels l",
        # the preserved side of an outer join, and the output rows themselves
        f"{HEAD}, en.country FROM labels l LEFT JOIN entities en ON en.user_id = l.user_id "
        "WHERE l.churned IS NOT NULL",
        f"{HEAD} FROM labels l WHERE l.churned IS NOT NULL",
        f"{HEAD}, en.country FROM labels l JOIN entities en ON en.user_id = l.user_id "
        "WHERE l.churned IS NOT NULL",
    ],
)
def test_the_same_syntax_that_reads_no_label_or_filters_only_the_output_rows_stays_clean(query):
    assert rules(query) == set()
