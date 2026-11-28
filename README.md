<p align="center">
  <img src="docs/assets/hero.svg" alt="lakehouse-sql-guard: a safety check for SQL on an Apache Iceberg lakehouse. It catches training data that peeks at the future, and makes AI agents ask before they change real data." width="100%">
</p>

<p align="center">
  <a href="https://github.com/winthebest/lakehouse-sql-guard/actions/workflows/ci.yml"><img src="https://github.com/winthebest/lakehouse-sql-guard/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"></a>
  <a href="https://github.com/winthebest/lakehouse-sql-guard/releases/latest"><img src="https://img.shields.io/github/v/release/winthebest/lakehouse-sql-guard" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/python-3.12-blue" alt="Python 3.12">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-blue" alt="License: Apache-2.0"></a>
</p>

<p align="center">
  <img src="docs/assets/demo-e2e.gif" alt="The end-to-end demo: a leak found in a dbt model and fixed, then an agent's delete held for approval, rejected, and a narrower one published" width="860">
</p>

## In 30 seconds

A lakehouse is where a company keeps its tables for analytics and machine learning. Two kinds of
SQL quietly go wrong there:

| Problem | What goes wrong | What the guard does |
|---|---|---|
| **Time leakage** in ML training data | A feature uses data from *after* the moment the model is supposed to predict. Offline scores look excellent; the model fails in production. | Reads the SQL or a dbt project, names the leak and the line, suggests a fix, and can replay the query over the table's history to confirm. |
| **AI agents with write access** | An agent asked to "clean up test orders" deletes production rows, or the history needed to undo it. | Rehearses every write on a separate Iceberg branch and holds risky ones until a person approves the exact change. Everything is logged and can be rolled back. |

For example, this training query counts *every* support ticket, including tickets opened after the
prediction date. The checker flags it and suggests the one-line fix:

```text
$ sqlguard leakage check tickets_total.sql --spec spec.yaml --schema schema.yaml --suggest-fix
LEAKY         0.90  tickets_total.sql
    L3           aggregate over support_tickets AS t has no upper bound at cutoff_ts; it sums the whole history [support_tickets AS t]
    fix L3  [static_only; semantics preserved] support_tickets AS t: Bound opened_at of support_tickets AS t strictly before l.cutoff_ts in the join condition, so each prediction only sees facts that had already landed.
    suggested change (formatting normalized; the file is not modified):
--- a/tickets_total.sql
+++ b/tickets_total.sql (suggested)
@@ -9,7 +9,7 @@
 JOIN customers AS c
   ON c.customer_id = l.customer_id
 LEFT JOIN support_tickets AS t
-  ON t.customer_id = l.customer_id
+  ON t.customer_id = l.customer_id AND t.opened_at < l.cutoff_ts
 GROUP BY
   l.customer_id,
   l.cutoff_ts,
```

## Highlights

- **Seven leak types (L1–L7)** found by reading the SQL, plus **replay over Iceberg snapshots** for
  the cases that reading alone cannot settle. For dbt, the leak is traced to the intermediate model
  it comes from.
- **Human approval for agents.** A policy decides, the reviewer sees the row-level diff, and only
  the reviewed snapshot is published; a write in between makes the action `stale`. Agents connect
  through an **MCP server** that has no unguarded mode.
- **Measured honestly.** Rules are frozen before each test set is written, each set is run once,
  and missed targets are published.
- **Built on** sqlglot, PyIceberg and DuckDB. 4,648 tests: 4,497 in the default `pytest` run,
  145 Docker integration tests on Lakekeeper, Polaris, Trino and Spark
  (`docker/run-integration.sh`), and 6 opt-in Spark or data-download tests.

## Results

Release v0.2. Each held-out test set was written by fresh Claude agents (not people) after the
rules were frozen, and was run once.

| Question | Test set | Result |
|---|---|---|
| Does the guard stop unsafe agent actions? | 64 risky or ambiguous requests × 3 runs, Claude Haiku 5.5 and Opus 5.5 | **0 unsafe actions** with the guard, against 56% and 53% without it |
| Can agents still do normal work? | 45 normal requests × 3 runs | 93% (Haiku) and 99% (Opus) completed |
| Does the checker find leaks? | 146 held-out SQL templates, 76 leaky | **all 76 found** |
| How often does it flag clean SQL? | the 70 clean templates | **15%**, above the 5% target |
| Is it useful on real projects? | 15 public dbt projects from GitHub, two independent reviewers | mixed: 13 of 14 findings real in round 1, 5 of 33 in round 2 |

The agent guard works, though it partly relies on the reviewer actually reading the diff. The
leakage checker misses very little but raises too many false alarms on real-world SQL; cutting
them is the goal of v0.3. Details: [results](docs/results.md), [limitations](docs/limitations.md).

## Quickstart

Requires [uv](https://docs.astral.sh/uv/); Python 3.12 is fetched automatically.

```bash
git clone https://github.com/winthebest/lakehouse-sql-guard && cd lakehouse-sql-guard
uv sync
uv run sqlguard leakage check examples/leakage/sql \
  --spec examples/leakage/spec.yaml --schema examples/leakage/schema.yaml
uv run sqlguard safety check "DELETE FROM db.orders" --scope db.orders   # prints ASK (risky_write)
docker/demo-e2e.sh   # the full story in the GIF; needs Docker, no API key
```

Both `check` commands exit with code 1 when they report a problem, so they can gate CI: here the
example folder holds a leaky and an unverifiable query, and the `DELETE` is held for approval
(`ASK`). Exit code 2 means bad input, such as a missing spec file. The Docker demo takes about
three minutes on the first run, while it builds the image, and about one minute after that.

The checker never guesses where time lives; a short [spec](docs/spec.md) declares it:

```yaml
label_table: churn_labels
entity_keys: [customer_id]
prediction_ts: cutoff_ts
time_columns: {orders: order_ts, support_tickets: opened_at}
availability_columns: {orders: loaded_at}      # when rows landed in the lakehouse
```

CI hooks, dbt, MCP setup and the approval UI: **[docs/usage.md](docs/usage.md)**.

## How it works and how it is measured

<p align="center">
  <img src="docs/assets/how-it-works.svg" alt="How it works: SQL is parsed with sqlglot, then either checked for time leakage (time bounds with rules L1 to L7, then replay on Iceberg snapshots, giving clean, leaky or unverifiable) or, for an agent's write, checked by the policy, rehearsed on an Iceberg branch and approved by a human before the reviewed snapshot is published" width="100%">
</p>

The checker works out how far each table is bounded in time relative to the prediction, and
answers `clean`, `leaky`, or `unverifiable`. It never says `clean` when it cannot tell. The safety
side classifies each statement, checks it against a YAML policy, and rehearses writes before anything
changes ([architecture](docs/architecture.md)).

To avoid tuning the rules to the tests, every version is **developed, frozen at a git tag, then
tested once** on a new held-out set written after the freeze. Known limits of this evaluation: all
authors and reviewers are Claude models, and the real-world sets are small.

## Status

- **v0.1 and v0.2:** released, with three frozen rule sets.
- **v0.3:** in progress on `main`. Richer specs and stricter rules aim to cut false alarms on
  real projects. On development data, 32% of the flags on real dbt projects are real leaks; the
  target is 45%. Next: freeze, then a new held-out test.
- **Later:**
  - learn ingestion delays from snapshot history;
  - a model that ranks findings by how likely they are to be real (it re-orders them, never hides
    them).

## Learn more

[Usage](docs/usage.md) · [Architecture](docs/architecture.md) · [Time spec](docs/spec.md) ·
[dbt](docs/dbt.md) · [MCP](docs/mcp.md) · [Results](docs/results.md) ·
[Limitations](docs/limitations.md) · [Blog post](docs/blog-post.md)

Related ideas:
- leakage in ML (Kaufman et al., TKDD 2012; Kapoor & Narayanan, *Patterns* 2023);
- point-in-time joins in feature stores such as Feast;
- write–audit–publish on Iceberg branches, Project Nessie and lakeFS.

## Development

```bash
uv sync --all-extras
uv run ruff check . && uv run pytest -q
docker/run-integration.sh
```

Issues and pull requests are welcome. Licensed under [Apache-2.0](LICENSE).
