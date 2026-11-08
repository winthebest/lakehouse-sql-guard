"""A label column built from later rows (`LEAD(close) AS next_return`) is only the label. The usual
last step drops the rows that have no label yet (`WHERE next_return IS NOT NULL`): that keeps or
drops a row by whether its label exists, and says nothing about the label's value.

The null test counts as that only when it is a top-level term of the final SELECT's WHERE, tests
the declared label column itself, and the value reaches no feature. A test on the value, a test in
a step whose rows go on to other computations, a test of a column that is not an output, or a label
that also reaches a feature keeps the finding."""

import pytest

from sqlguard.leakage.spec import LeakageSpec
from sqlguard.leakage.validator import validate

SPEC = {
    "label_table": "prices",
    "entity_keys": ["symbol"],
    "prediction_ts": "day",
    "label_columns": [],
    "time_columns": {"prices": "day"},
    "output_roles": {"label": ["next_ret"]},
}
SCHEMA = {
    "prices": {"symbol": "VARCHAR", "day": "DATE", "close": "DOUBLE", "volume": "DOUBLE"},
}

CALC = """WITH calc AS (
  SELECT symbol, day, close, volume,
         (LEAD(close, 1) OVER (PARTITION BY symbol ORDER BY day) - close) / close AS next_ret
  FROM prices
)
"""


def scored(sql: str, **overrides) -> set[str]:
    spec = LeakageSpec.from_dict({**SPEC, **overrides})
    report = validate(sql, spec, schema=SCHEMA)
    return {f.rule_id for f in report.findings if not f.evidence.get("non_feature_only")}


def final(select: str, where: str) -> str:
    return f"{CALC}SELECT {select} FROM calc WHERE {where}"


KEEP = "symbol, day, close, next_ret"


@pytest.mark.parametrize(
    "where",
    [
        "next_ret IS NOT NULL",
        "NOT next_ret IS NULL",
        "(next_ret IS NOT NULL)",
        "close > 0 AND next_ret IS NOT NULL",
        "next_ret IS NOT NULL AND volume IS NOT NULL",
    ],
)
def test_dropping_the_rows_without_a_label_leaves_the_label_calculation_unscored(where):
    assert scored(final(KEEP, where)) == set()


@pytest.mark.parametrize(
    "query",
    [
        # a test on the value selects rows by the outcome
        final(KEEP, "next_ret > 0"),
        final(KEEP, "next_ret IS NOT NULL AND next_ret > 0"),
        final(KEEP, "COALESCE(next_ret, 0) <> 0"),
        # the label is mixed with a feature in one term
        final(KEEP, "next_ret IS NOT NULL OR close > 5"),
        final(KEEP, "(next_ret IS NOT NULL) = (close > 5)"),
        # the tested column is not an output: the node only decides which rows exist
        final("symbol, day, close", "next_ret IS NOT NULL"),
        # the label also reaches a column that is a feature
        final(KEEP + ", next_ret * 2 AS doubled", "next_ret IS NOT NULL"),
        final(KEEP + ", next_ret AS another", "next_ret IS NOT NULL"),
        # HAVING and QUALIFY are not the final row filter
        f"{CALC}SELECT {KEEP} FROM calc QUALIFY next_ret IS NOT NULL",
        # the test is in a step whose rows go on to a window or a join
        f"""{CALC}, kept AS (SELECT * FROM calc WHERE next_ret IS NOT NULL)
SELECT k.symbol, k.day, k.close, k.next_ret,
       AVG(k.close) OVER (PARTITION BY k.symbol ORDER BY k.day
                          ROWS BETWEEN 3 PRECEDING AND CURRENT ROW) AS ma
FROM kept k""",
        f"""{CALC}, kept AS (SELECT * FROM calc WHERE next_ret IS NOT NULL)
SELECT k.symbol, k.day, k.close, k.next_ret, o.close AS other_close
FROM kept k JOIN prices o ON o.symbol = k.symbol AND o.day = k.day""",
        # a window of the same SELECT runs after the WHERE, on the rows that have a label
        """WITH calc AS (SELECT symbol, day, close, volume,
  CASE WHEN LEAD(close, 5) OVER (PARTITION BY symbol ORDER BY day) > close THEN 1 END AS next_ret
  FROM prices)
SELECT symbol, day, close, next_ret,
  COUNT(*) OVER (PARTITION BY symbol ORDER BY day ROWS UNBOUNDED PRECEDING) AS n_so_far
FROM calc WHERE next_ret IS NOT NULL""",
        final(
            "symbol, day, close, next_ret, LAG(close) OVER (PARTITION BY symbol ORDER BY day) "
            "AS prev_close",
            "next_ret IS NOT NULL",
        ),
        # an aggregate, DISTINCT or a group of the same SELECT
        final("symbol, MAX(next_ret) AS next_ret", "next_ret IS NOT NULL") + " GROUP BY symbol",
        final("DISTINCT symbol, next_ret", "next_ret IS NOT NULL"),
        # an OR hidden under NOT
        final(KEEP, "NOT (next_ret IS NULL AND close > 5)"),
        final(KEEP, "NOT (next_ret IS NOT NULL AND close > 5)"),
        # the tested column belongs to another FROM item that has a column of the same name
        f"""{CALC}SELECT c.symbol, c.day, c.close, c.next_ret
FROM calc c JOIN calc d ON d.symbol = c.symbol AND d.day = c.day - 1
WHERE d.next_ret IS NOT NULL""",
        # a limit makes the order of the filtered rows matter
        final(KEEP, "next_ret IS NOT NULL") + " ORDER BY next_ret LIMIT 10",
    ],
)
def test_other_uses_of_the_label_calculation_are_still_scored(query):
    assert "L1" in scored(query)


def test_without_a_declared_label_the_calculation_is_scored():
    other = {"output_roles": {}, "label_columns": ["volume"]}
    assert "L1" in scored(final(KEEP, "next_ret IS NOT NULL"), **other)
