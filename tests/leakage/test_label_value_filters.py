"""A filter that keeps or drops training rows by the value of the label draws the sample using the
answer, wherever it sits: in the final SELECT's WHERE, HAVING or QUALIFY, in a join condition, in a
staging step or in a UNION branch. Selection by whether a label exists (`IS [NOT] NULL`, to drop
rows that have no label yet) does not look at the value and stays accepted.

Each leaky shape has a clean twin with the same syntax that tests presence, filters another
column, or only lists the label."""

import pytest

from sqlguard.core.findings import Severity
from sqlguard.leakage.spec import LeakageSpec
from sqlguard.leakage.validator import static_findings

from .conftest import SCHEMA, SPEC

HEAD = "SELECT user_id, label_ts, churned FROM labels"
JOINED = (
    "SELECT l.user_id, l.label_ts, l.churned, en.country "
    "FROM labels l JOIN entities en ON en.user_id = l.user_id"
)


def findings(sql: str, **overrides):
    return static_findings(sql, LeakageSpec.from_dict({**SPEC, **overrides}), SCHEMA)


def rules(sql: str, **overrides) -> set[str]:
    return {f.rule_id for f in findings(sql, **overrides)}


@pytest.mark.parametrize(
    "where",
    [
        "churned = 1",
        "churned > 0",
        "churned <> 0",
        "churned IN (0, 1)",
        "churned BETWEEN 0 AND 5",
        "churned",
        "NOT churned = 0",
        "COALESCE(churned, 0) = 1",
        "CAST(churned AS INT) = 1",
        "churned IS NOT NULL AND churned = 1",
        "churned IS NULL OR churned = 1",
        "churned = 1 AND user_id > 0",
        "user_id > 0 AND churned = 1",
        "(churned > 0)",
        "churned IS NOT DISTINCT FROM 1",
    ],
)
def test_a_value_test_on_the_label_in_the_final_where_is_a_leak(where):
    assert "L6" in rules(f"{HEAD} WHERE {where}")


def test_a_value_test_on_the_label_in_a_joined_final_where_is_a_leak():
    assert "L6" in rules(f"{JOINED} WHERE l.churned = 1")
    assert "L6" in rules(f"{JOINED} WHERE en.country = 'US' AND l.churned > 0")


@pytest.mark.parametrize(
    "query",
    [
        f"{HEAD} GROUP BY 1, 2, 3 HAVING churned = 1",
        f"{HEAD} QUALIFY churned = 1",
        f"{HEAD} QUALIFY churned IS NOT NULL AND churned = 1",
    ],
)
def test_a_value_test_on_the_label_in_the_final_having_or_qualify_is_a_leak(query):
    assert "L6" in rules(query)


@pytest.mark.parametrize(
    "query",
    [
        f"{JOINED} AND l.churned = 1",
        f"{JOINED} AND l.churned > 0",
        "SELECT l.user_id, l.label_ts, l.churned, en.country FROM labels l "
        "LEFT JOIN entities en ON en.user_id = l.user_id AND l.churned = 1",
    ],
)
def test_a_value_test_on_the_label_in_a_join_condition_is_a_leak(query):
    assert "L6" in rules(query)


@pytest.mark.parametrize(
    "query",
    [
        f"WITH kept AS (SELECT * FROM labels WHERE churned = 1) {HEAD.replace('labels', 'kept')}",
        "WITH kept AS (SELECT * FROM labels WHERE churned > 0), "
        "again AS (SELECT user_id, label_ts, churned FROM kept) "
        "SELECT user_id, label_ts, churned FROM again",
        f"SELECT * FROM ({HEAD} WHERE churned = 1) AS kept",
        f"{HEAD} WHERE churned = 1 UNION ALL {HEAD} WHERE churned = 0",
        f"{HEAD} WHERE churned IS NOT NULL UNION ALL {HEAD} WHERE churned = 0",
        # a value test in the branch of a set operation that removes rows
        f"{HEAD} EXCEPT {HEAD} WHERE churned = 1",
    ],
)
def test_a_value_test_on_the_label_in_a_staging_step_or_branch_is_a_leak(query):
    assert "L6" in rules(query)


@pytest.mark.parametrize(
    "query",
    [
        f"{HEAD} ORDER BY churned DESC LIMIT 100",
        f"{HEAD} ORDER BY churned LIMIT 100 OFFSET 10",
        f"{HEAD} ORDER BY churned DESC FETCH FIRST 100 ROWS ONLY",
        "SELECT DISTINCT ON (user_id) user_id, label_ts, churned FROM labels "
        "ORDER BY user_id, churned DESC",
        f"WITH ranked AS ({HEAD} ORDER BY churned DESC) SELECT * FROM ranked LIMIT 100",
        f"SELECT user_id, label_ts, churned FROM ({HEAD} ORDER BY churned DESC) AS t LIMIT 100",
    ],
)
def test_keeping_the_rows_with_the_largest_or_smallest_label_is_a_selection_by_value(query):
    assert "L6" in rules(query)


@pytest.mark.parametrize(
    "where",
    [
        "churned IS NOT NULL",
        "churned IS NULL",
        "NOT churned IS NULL",
        "NOT (churned IS NULL)",
        "(churned IS NOT NULL)",
        "churned IS NOT NULL AND user_id > 0",
        "user_id > 0 AND (churned IS NOT NULL)",
        "churned IS NULL OR user_id IS NULL",
        "label_ts > TIMESTAMP '2024-01-01' AND churned IS NOT NULL",
    ],
)
def test_a_presence_test_on_the_label_in_the_final_where_stays_clean(where):
    assert rules(f"{HEAD} WHERE {where}") == set()
    qualified = where.replace("churned", "l.churned").replace("user_id", "l.user_id")
    assert rules(f"{JOINED} WHERE {qualified}") == set()


@pytest.mark.parametrize(
    "query",
    [
        f"{HEAD} GROUP BY 1, 2, 3 HAVING churned IS NOT NULL",
        f"{HEAD} QUALIFY churned IS NOT NULL",
        f"{HEAD} WHERE user_id = 3",
        f"{HEAD} WHERE label_ts > TIMESTAMP '2024-01-01'",
        f"{HEAD} ORDER BY churned",
        f"{HEAD} ORDER BY churned DESC, user_id",
        f"{HEAD} ORDER BY label_ts DESC LIMIT 100",
        f"{HEAD} GROUP BY 1, 2, 3",
        f"{JOINED} WHERE en.country = 'US'",
        f"{JOINED}",
        "WITH kept AS (SELECT * FROM labels WHERE churned IS NOT NULL) "
        "SELECT user_id, label_ts, churned FROM kept",
    ],
)
def test_the_label_only_listed_ordered_or_tested_for_presence_stays_clean(query):
    assert rules(query) == set()


def test_a_label_that_is_only_in_the_select_list_is_unchanged():
    assert rules(HEAD) == set()
    cast = "SELECT user_id, label_ts, CAST(churned AS BIGINT) AS churned FROM labels"
    assert rules(cast) == set()


def test_a_label_value_filter_stays_scored_when_the_spec_declares_output_roles():
    roles = {"output_roles": {"label": ["churned"], "metadata": []}}
    found = findings(f"{HEAD} WHERE churned = 1", **roles)
    (use,) = [f for f in found if f.rule_id == "L6"]
    assert use.severity is not Severity.INFO
    assert not use.evidence.get("non_feature_only")
    both = findings(f"{HEAD} WHERE churned IS NOT NULL AND churned > 0", **roles)
    assert any(f.rule_id == "L6" and f.severity is not Severity.INFO for f in both)


def test_a_presence_test_stays_clean_when_the_spec_declares_output_roles():
    roles = {"output_roles": {"label": ["churned"], "metadata": []}}
    assert rules(f"{HEAD} WHERE churned IS NOT NULL", **roles) == set()


def test_a_value_filter_on_a_label_the_spec_does_not_list_is_not_a_label_filter():
    # only the label table's listed label columns are the target
    assert rules(f"{HEAD} WHERE user_id > 0", label_columns=["churned"]) == set()


# --- shapes that hide the label from the column resolution ----------------------------------------


@pytest.mark.parametrize(
    "query",
    [
        # the label read through a correlated scalar subquery, a lateral or an EXISTS
        "SELECT l.user_id, l.label_ts, l.churned FROM labels l WHERE (SELECT l.churned) = 1",
        "SELECT l.user_id, l.label_ts, l.churned, (SELECT l.churned) AS f FROM labels l",
        "SELECT l.user_id, l.label_ts, l.churned FROM labels l "
        "WHERE EXISTS (SELECT l.churned INTERSECT SELECT 1)",
        "SELECT l.user_id, l.label_ts, l.churned FROM labels l, LATERAL (SELECT l.churned AS c) s "
        "WHERE s.c = 1",
        "WITH k AS (SELECT l.user_id, l.label_ts, l.churned FROM labels l "
        "WHERE (SELECT l.churned) = 1) SELECT * FROM k",
        "SELECT l.user_id, l.label_ts, l.churned FROM labels l "
        "ORDER BY (SELECT l.churned) DESC LIMIT 5",
        # the largest or smallest labels of a set operation
        f"{HEAD} UNION ALL {HEAD} ORDER BY churned DESC LIMIT 10",
        f"{HEAD} UNION {HEAD} ORDER BY churned LIMIT 10 OFFSET 5",
        f"{HEAD} UNION ALL {HEAD} ORDER BY 3 DESC LIMIT 10",
        f"WITH u AS ({HEAD} UNION ALL {HEAD} ORDER BY churned DESC) SELECT * FROM u LIMIT 10",
        # one row per label value, and every column (the label included) as the order
        "SELECT DISTINCT ON (churned) user_id, label_ts, churned FROM labels",
        "SELECT churned, user_id, label_ts FROM labels ORDER BY ALL DESC LIMIT 10",
        # columns picked by pattern, or the row read as one value
        f"{HEAD} WHERE COLUMNS('churn.*') = 1",
        f"{HEAD} WHERE COLUMNS(*) = 1",
        "SELECT l.user_id, l.label_ts, l.churned FROM labels l WHERE to_json(l)->>'churned' = '1'",
        # a cast that turns some values into NULL, then a presence test
        "WITH k AS (SELECT user_id, label_ts, TRY_CAST(churned AS UTINYINT) AS churned "
        "FROM labels) SELECT user_id, label_ts, churned FROM k WHERE churned IS NOT NULL",
        f"{HEAD} WHERE TRY_CAST(churned AS UTINYINT) IS NOT NULL",
    ],
)
def test_a_label_value_filter_is_a_leak_however_the_label_is_reached(query):
    assert "L6" in rules(query)


@pytest.mark.parametrize(
    "query",
    [
        f"{HEAD} WHERE (churned) IS NOT NULL",
        f"{HEAD} WHERE CAST(churned AS BIGINT) IS NOT NULL",
        f"{HEAD} WHERE ((churned)) IS NULL OR (user_id) IS NULL",
        f"{HEAD} UNION ALL {HEAD} ORDER BY churned",
        f"{HEAD} UNION ALL {HEAD} ORDER BY label_ts DESC LIMIT 10",
        "SELECT DISTINCT ON (user_id) user_id, label_ts, churned FROM labels ORDER BY user_id",
        f"{HEAD} ORDER BY ALL",
        f"WITH k AS ({HEAD} ORDER BY churned) SELECT * FROM k",
        f"SELECT * FROM ({HEAD} ORDER BY churned DESC) AS t",
        "SELECT l.user_id, l.label_ts, l.churned, en.country FROM labels l, entities en "
        "WHERE en.user_id = l.user_id AND (SELECT en.country) = 'US'",
    ],
)
def test_the_same_reaches_that_do_not_look_at_the_label_value_stay_clean(query):
    assert rules(query) == set()


def test_a_label_in_the_column_list_of_a_table_alias_is_not_analyzed():
    from sqlguard.leakage.validator import validate

    spec = LeakageSpec.from_dict(SPEC)
    sql = "SELECT user_id, label_ts, c FROM labels AS t(user_id, label_ts, c) WHERE c = 1"
    assert validate(sql, spec, schema=SCHEMA).verdict == "unverifiable"


# --- second review: set-operation sources, whole rows through staging steps, order-dependent cuts


U = f"{HEAD} UNION ALL {HEAD}"


@pytest.mark.parametrize(
    "query",
    [
        # a column fed by every branch of a set operation
        f"WITH u AS ({U}) SELECT * FROM u WHERE churned = 1",
        f"WITH u AS ({HEAD} UNION {HEAD}) SELECT * FROM u WHERE churned = 1",
        f"WITH u AS ({U}) SELECT * FROM u QUALIFY churned = 1",
        f"WITH u AS ({U}) SELECT * FROM u ORDER BY churned DESC LIMIT 10",
        f"WITH u AS ({U}), v AS (SELECT * FROM u WHERE churned = 1) SELECT * FROM v",
        f"SELECT * FROM ({U}) t ORDER BY churned DESC LIMIT 10",
        f"SELECT * FROM ({U}) t WHERE t.churned > 0",
        # a branch compared with a constant keeps the rows whose label is that constant
        f"{HEAD} INTERSECT SELECT user_id, label_ts, 1 FROM labels",
        f"{HEAD} EXCEPT SELECT user_id, label_ts, 0 FROM labels",
        # ORDER BY ALL over a set operation
        "SELECT churned, user_id, label_ts FROM labels UNION ALL "
        "SELECT churned, user_id, label_ts FROM labels ORDER BY ALL DESC LIMIT 50",
        # COLUMNS(...) and the row as one value, through a staging step or a projection
        "WITH k AS (SELECT user_id, label_ts, churned FROM labels) "
        "SELECT * FROM k WHERE COLUMNS('churn.*') = 1",
        "SELECT t.user_id, t.label_ts, t.churned FROM "
        f"({HEAD}) t WHERE to_json(t)->>'churned' = '1'",
        "WITH k AS (SELECT user_id, label_ts, churned FROM labels) "
        "SELECT user_id, label_ts, churned FROM k WHERE to_json(k)->>'churned' = '1'",
        "WITH k AS (SELECT l.user_id, l.label_ts, l.churned, to_json(l) AS j FROM labels l) "
        "SELECT user_id, label_ts, churned FROM k WHERE j->>'churned' = '1'",
        "WITH k AS (SELECT user_id, label_ts, churned, COLUMNS('churn.*') + 0 AS c FROM labels) "
        "SELECT user_id, label_ts, churned FROM k WHERE c = 1",
        "SELECT l.user_id, l.label_ts, l.churned FROM labels l "
        "ORDER BY to_json(l)->>'churned' DESC LIMIT 50",
        "SELECT user_id, label_ts, churned FROM labels ORDER BY COLUMNS('churn.*') DESC LIMIT 50",
        # an order that a row number without an order of its own cuts
        f"WITH k AS ({HEAD} ORDER BY churned DESC) "
        "SELECT user_id, label_ts, churned FROM k QUALIFY ROW_NUMBER() OVER () <= 10",
        f"WITH k AS ({HEAD} ORDER BY churned DESC), r AS (SELECT *, ROW_NUMBER() OVER () AS rn "
        "FROM k) SELECT user_id, label_ts, churned FROM r WHERE rn <= 10",
    ],
)
def test_a_label_value_filter_is_a_leak_through_set_operations_and_whole_rows(query):
    assert "L6" in rules(query)


@pytest.mark.parametrize("dialect", ["spark", "hive"])
def test_an_explicit_try_cast_of_the_label_is_a_computation_in_every_dialect(dialect):
    # a plain CAST reads as a try-cast on Spark and Hive, an explicit TRY_CAST is marked safe
    query = f"{HEAD} WHERE TRY_CAST(churned AS TINYINT) IS NOT NULL"
    assert "L6" in rules(query, dialect=dialect)
    plain = "WITH k AS (SELECT user_id, label_ts, CAST(churned AS TINYINT) AS churned FROM labels)"
    plain += " SELECT user_id, label_ts, churned FROM k WHERE churned IS NOT NULL"
    assert rules(plain, dialect=dialect) == set()


@pytest.mark.parametrize(
    "query",
    [
        f"WITH u AS ({U}) SELECT * FROM u ORDER BY churned",
        f"WITH u AS ({U}) SELECT * FROM u ORDER BY label_ts DESC LIMIT 10",
        f"{HEAD} INTERSECT {HEAD}",
        f"{HEAD} EXCEPT {HEAD} WHERE user_id = 3",
        "SELECT l.user_id, l.label_ts, l.churned, e.country FROM labels l JOIN entities e "
        "ON e.user_id = l.user_id WHERE COLUMNS('country') = 'US'",
        "SELECT l.user_id, l.label_ts, l.churned FROM labels l WHERE EXISTS "
        "(SELECT l.churned FROM entities e WHERE e.user_id = l.user_id)",
        "SELECT user_id, label_ts, churned, COLUMNS('user.*') FROM labels",
        "SELECT l.user_id, l.label_ts, l.churned, to_json(e) AS j FROM labels l "
        "JOIN entities e ON e.user_id = l.user_id WHERE to_json(e)->>'country' = 'US'",
        f"WITH k AS ({HEAD} ORDER BY churned DESC) SELECT * FROM k WHERE user_id = 3",
    ],
)
def test_the_same_shapes_that_read_no_label_value_stay_clean(query):
    assert rules(query) == set()
