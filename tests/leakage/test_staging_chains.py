"""A filter on the label in a staging step is only a choice of output rows when the filtered rows
reach the output through plain projections and filters, however many steps that takes. A step that
reads the filtered rows a second time, joins them back, groups, ranks or mixes the label with a
feature makes the filter a use of the label again.

Each leaky twin has the same shape as the clean query with one of those changes."""

import pytest

from sqlguard.leakage.spec import LeakageSpec
from sqlguard.leakage.validator import static_findings

from .conftest import SCHEMA, SPEC


def rules(sql: str) -> set[str]:
    return {f.rule_id for f in static_findings(sql, LeakageSpec.from_dict(SPEC), SCHEMA)}


def chain(*steps: str, tail: str = "SELECT user_id, churned FROM {last}") -> str:
    """CTE `source` over the label table, each step as the next CTE; the tail reads the last."""
    names = ["source"] + [f"s{i}" for i in range(1, len(steps) + 1)]
    ctes = ["source AS (SELECT * FROM labels)"]
    for index, step in enumerate(steps, start=1):
        ctes.append(f"{names[index]} AS ({step.format(prev=names[index - 1])})")
    return "WITH " + ",\n".join(ctes) + "\n" + tail.format(last=names[-1])


FILTER = "SELECT * FROM {prev} WHERE churned IS NOT NULL"
RENAME = "SELECT user_id AS user_id, churned AS churned FROM {prev}"
TRIM = "SELECT user_id, churned FROM {prev} WHERE user_id IS NOT NULL"


@pytest.mark.parametrize(
    "steps",
    [
        (FILTER, RENAME),
        (FILTER, RENAME, TRIM),
        (FILTER, RENAME, TRIM, RENAME, TRIM),
        (RENAME, FILTER, TRIM, RENAME),
    ],
)
def test_a_label_null_filter_is_a_choice_of_output_rows_through_any_number_of_plain_steps(steps):
    # the output carries no prediction time, which is reported as a spec error and nothing else
    assert rules(chain(*steps)) == {"SPEC"}


@pytest.mark.parametrize(
    "query",
    [
        # the filtered rows are read twice: once for the output, once for a feature
        chain(
            FILTER,
            RENAME,
            tail="""SELECT a.user_id, a.churned,
  (SELECT COUNT(*) FROM {last} b WHERE b.user_id = a.user_id) AS n FROM {last} a""",
        ),
        # the filtered rows are joined to a second copy of themselves
        chain(
            FILTER,
            RENAME,
            tail="SELECT a.user_id, a.churned, b.churned AS other FROM {last} a "
            "LEFT JOIN {last} b ON b.user_id = a.user_id",
        ),
        # a step in between ranks the rows before the output reads them
        chain(
            FILTER,
            "SELECT *, ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY churned) AS rn FROM {prev}",
            "SELECT user_id, churned FROM {prev} WHERE rn = 1",
        ),
        # a step in between groups the rows
        chain(
            FILTER, "SELECT user_id, MAX(churned) AS churned FROM {prev} GROUP BY user_id", RENAME
        ),
        # the filter mixes the label with a feature column
        chain(
            "SELECT s.user_id, s.churned, e.amount FROM source s LEFT JOIN events e "
            "ON e.user_id = s.user_id",
            "SELECT * FROM {prev} WHERE churned IS NOT NULL OR amount > 0",
            "SELECT user_id, churned, amount FROM {prev}",
            tail="SELECT user_id, churned, amount FROM {last}",
        ),
        # both branches of a UNION read the filtered rows
        chain(
            FILTER,
            RENAME,
            tail="SELECT user_id, churned FROM {last} UNION ALL "
            "SELECT user_id, churned FROM {last}",
        ),
        # a subquery reads them to choose output rows
        chain(
            FILTER,
            RENAME,
            tail="SELECT user_id, churned FROM labels "
            "WHERE user_id IN (SELECT user_id FROM {last})",
        ),
        # a semi join reads them to say whether the user has a label row
        chain(
            "SELECT * FROM {prev} WHERE churned = 1",
            "SELECT user_id AS user_id, churned AS churned FROM {prev}",
            tail="""SELECT a.user_id, a.churned,
  (SELECT COUNT(*) FROM entities en SEMI JOIN s1 ON s1.user_id = en.user_id
   WHERE en.user_id = a.user_id) AS ever_churned FROM {last} a""",
        ),
        # the label feeds a column further down the chain
        chain(FILTER, RENAME, tail="SELECT user_id, churned * 2 AS doubled FROM {last}"),
    ],
)
def test_a_label_filter_whose_rows_do_more_than_reach_the_output_is_still_a_use(query):
    assert "L6" in rules(query)
