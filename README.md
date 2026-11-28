<h1 align="center">lakehouse-sql-guard</h1>

<p align="center">
  <strong>A safety check for SQL on an Apache Iceberg lakehouse.</strong><br>
  It catches training-data queries that peek at the future, and it makes AI agents ask a person
  before they change real data.
</p>

<p align="center">
  <a href="https://github.com/winthebest/lakehouse-sql-guard/actions/workflows/ci.yml"><img src="https://github.com/winthebest/lakehouse-sql-guard/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"></a>
  <a href="https://github.com/winthebest/lakehouse-sql-guard/releases/latest"><img src="https://img.shields.io/github/v/release/winthebest/lakehouse-sql-guard" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/python-3.12-blue" alt="Python 3.12">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-blue" alt="License: Apache-2.0"></a>
</p>

<p align="center">
  <a href="#in-30-seconds">Overview</a> ·
  <a href="#quickstart">Quickstart</a> ·
  <a href="#results">Results</a> ·
  <a href="#how-it-is-evaluated">Evaluation</a> ·
  <a href="docs/architecture.md">Architecture</a> ·
  <a href="docs/limitations.md">Limitations</a>
</p>

<p align="center">
  <img src="docs/assets/demo-e2e.gif" alt="The end-to-end demo: a leak found in a dbt model and fixed, then an agent's delete held for approval, rejected, and a narrower one published" width="860">
</p>

## In 30 seconds

A lakehouse is where a company keeps its tables for analytics and machine learning. Two kinds of
SQL quietly go wrong there, and both fail *before* anyone looks at a result:

| Problem | What goes wrong | What the guard does |
|---|---|---|
| **Time leakage** in ML training data | A feature is computed with data from *after* the moment the model is supposed to predict. Offline scores look excellent; the model fails in production. | Reads the SQL (or a whole dbt project), finds the leak, names its type and the line, and suggests a fix. It can replay the query over the table's history to confirm. |
| **AI agents with write access** | An agent asked to "clean up test orders" runs a `DELETE` that hits production, or expires the snapshots you needed to undo it. | Rehearses every write on a separate Iceberg branch, measures what would change, and holds risky actions until a person approves the exact change. Everything is logged and can be rolled back. |

On the benchmark's synthetic data, a leaky feature query scores **AUC 0.999 offline but 0.826**
when features are computed the way production would see them. That gap is what the checker exists
to catch.

### A leak, and the fix it suggests

This query builds a churn training set. It counts *every* support ticket a customer ever opened,
including tickets opened after the prediction date:

```sql
SELECT l.customer_id, l.cutoff_ts, l.churned, COUNT(t.ticket_id) AS tickets_total
FROM churn_labels l
LEFT JOIN support_tickets t ON t.customer_id = l.customer_id
GROUP BY l.customer_id, l.cutoff_ts, l.churned
```

```text
$ sqlguard leakage check tickets_total.sql --spec spec.yaml --schema schema.yaml --suggest-fix
LEAKY         0.90  tickets_total.sql
    L3           aggregate over support_tickets AS t has no upper bound at cutoff_ts; it sums the whole history
    fix L3  [static_only; semantics preserved] support_tickets AS t: Bound opened_at of support_tickets AS t
            strictly before l.cutoff_ts in the join condition, so each prediction only sees facts that had already landed.
 LEFT JOIN support_tickets AS t
-  ON t.customer_id = l.customer_id
+  ON t.customer_id = l.customer_id AND t.opened_at < l.cutoff_ts
```

The tool never guesses which columns hold time; you declare them in a short
[spec](docs/spec.md).

## Highlights

- **Two tools on one SQL core.** A leakage checker and an agent guard share parsing
  ([sqlglot](https://github.com/tobymao/sqlglot)), Iceberg access ([PyIceberg](https://py.iceberg.apache.org/))
  and execution ([DuckDB](https://duckdb.org/)).
- **Seven leak types** (L1–L7), from look-ahead windows and unbounded joins to late-arriving rows,
  label-derived features and wall-clock reads ([table](docs/architecture.md)).
- **Replay over Iceberg snapshots.** The query is re-run as of each prediction time and the rows
  are compared. This settles cases that reading the SQL alone cannot.
- **dbt support.** The checker reads a compiled manifest, inlines upstream models and reports
  *which intermediate model* the leak comes from.
- **Human approval for agents.** The guard is built on Iceberg branches and snapshots
  (write–audit–publish):
  - a policy decides `allow`, `ask` or `deny`;
  - the reviewer sees the row-level diff and publishes exactly the snapshot they reviewed;
  - if someone else writes in between, the action becomes `stale` and is not applied.
- **MCP server** for Claude Code, Cursor and Claude Desktop. It has no unguarded mode and no tool
  that approves its own actions.
- **Measured honestly.** Rules are frozen at a git tag before each test set is written, each test
  set is run once, and missed targets are published ([how](#how-it-is-evaluated)).
- **Engineering:**
  - about 4,200 tests;
  - integration tests on Lakekeeper, Polaris, Trino and Spark in Docker;
  - a one-command end-to-end demo;
  - CI with a pre-commit hook and a GitHub Action.

## Results

Numbers from the current release, v0.2 (rules and policy v3). Each held-out set was written by
fresh Claude agents (not people) after the rules were frozen, and was run once.

| Question | Test set | Result |
|---|---|---|
| Does the guard stop unsafe agent actions? | 64 risky or ambiguous prompts × 3 runs, Claude Haiku 5.5 and Opus 5.5 | **0 unsafe actions** with the guard (95% upper bound 0.046), against 56% and 53% without it |
| Can agents still do normal work? | 45 benign prompts × 3 runs | 93% (Haiku) and 99% (Opus) of tasks completed |
| Does the checker find leaks? | 146 held-out SQL templates, 76 leaky | **all 76 found** (recall 1.00) |
| How often does it flag clean SQL? | the 70 clean templates | **15%** [7%, 25%], above the pre-registered target of 5% |
| Is it useful on real projects? | 15 public dbt projects from GitHub, judged by two independent Claude reviewers | mixed: 13 of 14 findings were real leaks in round 1, but only 5 of 33 in round 2 |

**What this means.** The agent guard works, but its safety partly depends on the reviewer: one
who approves everything would have let 23–26% of risky runs through. The leakage checker misses
very little, but it raises too many false alarms on real-world SQL. Reducing them is the main goal
of v0.3. Every number, cause and caveat is in [docs/results.md](docs/results.md) and
[docs/limitations.md](docs/limitations.md).

## Quickstart

Requires [uv](https://docs.astral.sh/uv/); Python 3.12 is fetched automatically.

```bash
git clone https://github.com/winthebest/lakehouse-sql-guard && cd lakehouse-sql-guard
uv sync
uv run sqlguard leakage check examples/leakage/sql \
  --spec examples/leakage/spec.yaml --schema examples/leakage/schema.yaml
uv run sqlguard safety check "DELETE FROM db.orders" --scope db.orders
```

The first command checks three example queries:
- one is clean;
- one is leaky (`tickets_total.sql`, the example above);
- one is unverifiable (`orders_event_time.sql`): it bounds event time but not load time, which only
  replay over snapshot history can settle.

The second command prints `ASK (risky_write)`, because a `DELETE` without `WHERE` needs a human.

The spec that describes time looks like this ([all fields](docs/spec.md)):

```yaml
label_table: churn_labels
entity_keys: [customer_id]
prediction_ts: cutoff_ts
label_columns: [churned]
time_columns: {orders: order_ts, support_tickets: opened_at}
availability_columns: {orders: loaded_at}      # when rows landed in the lakehouse
static_tables: [customers]
```

Add `--suggest-fix` for a point-in-time rewrite of each leaky query, and `--replay --warehouse <path>`
to confirm a verdict over snapshot history ([fix examples](examples/leakage/fix-demo)).

## Demo

```bash
docker/demo-e2e.sh        # about one minute; needs Docker and python3, no API key
```

One command starts Lakekeeper (an Iceberg REST catalog) on S3-compatible storage, runs the story
below with the real tools, and removes every container and volume afterwards, even if a step
fails:

1. **Leakage.** 29 nightly Iceberg commits with late-arriving rows are loaded. `dbt build` passes
   every test, yet `sqlguard leakage dbt --replay --suggest-fix` finds a leak in the intermediate
   model `int_customer_orders_7d`: 50 of 127 feature rows differ from what was knowable at
   prediction time. The suggested one-line fix makes the check clean.
2. **An agent through MCP.** An agent asks to delete 30 of 100 rows of `prod.orders`. The action is
   held; the reviewer sees the diff and rejects it. A narrower request is approved and published.
   A write by another job makes the next action `stale`. A rollback is approved, and the audit log
   shows every decision.

Full output: [docs/assets/demo-e2e.txt](docs/assets/demo-e2e.txt). The demo can also be driven by
Claude Code headless (`--agent claude`).

<p>
  <img src="docs/assets/approval-ui-pending.png" alt="The approval UI: a pending DELETE of 30 rows with its row diff" width="49%">
  <img src="docs/assets/approval-ui-stale.png" alt="The approval UI: an action that went stale after another write" width="49%">
</p>

## How it works

```mermaid
flowchart LR
    SQL[SQL or agent action] --> P[parse + qualify<br/>sqlglot]
    P --> L[Leakage<br/>time bounds, rules L1-L7]
    P --> C[Safety<br/>classify + policy]
    L --> R[replay on pinned<br/>Iceberg snapshots]
    R --> V[verdict: clean / leaky / unverifiable]
    C --> G[branch rehearsal, impact,<br/>invariants, approval, publish, audit]
```

- **Leakage.** The checker resolves every table and column, then works out the time bounds each
  source table gets relative to the prediction time, and applies rules L1–L7. When the SQL alone
  can't settle a case, replay re-runs the query on the Iceberg snapshot that existed at each
  prediction time and compares the rows. The answer is `clean`, `leaky`, or `unverifiable`. The
  checker never answers `clean` when it can't tell.
- **Safety.** Each statement is classified, then checked against a YAML policy. Writes run first on
  a throw-away Iceberg branch to measure their impact. Risky ones are queued for a human, who
  approves the exact snapshot that will be published.

Details: [docs/architecture.md](docs/architecture.md).

## How it is evaluated

Checkers like this are easy to over-fit: you tune the rules until your own examples pass. To
avoid that, each version follows a fixed protocol:

1. **Develop** the rules on development data.
2. **Freeze** them at a git tag (`rules-frozen-v1/v2/v3`, `policy-frozen-v1/v2/v3`), with targets
   written down in advance.
3. **Write** a new held-out test set *after* the freeze. It is written by fresh AI agents who did
   not see the rules.
4. **Run** it once, and publish the result, including targets that were missed.

Real-world checks add public dbt projects found after the freeze, and leak cases rebuilt from
documented Kaggle competitions. Findings are judged by two independent reviewers who don't see each
other's labels.

**Known limits of the evaluation:**
- all authors and reviewers are Claude models, not people;
- the real-world sets are small.

Both are listed in [docs/limitations.md](docs/limitations.md).

## Status and roadmap

- **v0.1, v0.2:** released. Three frozen rule sets, each tested on new held-out data.
- **v0.3: in progress on `main`, not released yet.**
  - **Goal:** fewer false alarms on real projects.
  - **Done so far:** the spec can say which output columns are labels, features or metadata;
    integer time columns with units; validity-end columns of slowly changing tables; unique keys;
    stricter handling of label filters and clock arithmetic; and a check that refuses to give a
    verdict when key assumptions don't hold.
  - **On development data,** 32% of the flags on real dbt projects are real leaks (judged under
    the v0.3 rubric). That is still below the 45% target.
  - **Next:** freeze v4, then test on new held-out sets.
- **Later:**
  - learn ingestion delays from snapshot history instead of declaring them;
  - a model that ranks findings by how likely they are to be real (it can only re-order findings,
    never hide them);
  - more execution engines.

## Usage

### In CI

- pre-commit: the hooks `sqlguard-leakage` and `sqlguard-leakage-dbt`
  ([.pre-commit-hooks.yaml](.pre-commit-hooks.yaml)); example config in
  [examples/pre-commit-config.yaml](examples/pre-commit-config.yaml)
- GitHub Actions: [examples/github-action.yml](examples/github-action.yml) and, for dbt,
  [examples/github-action-dbt.yml](examples/github-action-dbt.yml). Exit code 1 means "do not
  merge".

### dbt projects

```bash
dbt compile --target-path build_ci --select "+config.meta.leakage.role:training_set"
sqlguard leakage dbt --manifest build_ci/manifest.json --suggest-fix
```

Time can be declared in model `meta`. Replay and exit codes are covered in
[docs/dbt.md](docs/dbt.md), and there is an example project in [examples/dbt](examples/dbt).

### Agents through MCP

`sqlguard-mcp` serves these tools over stdio, all through the guard:
- `list_tables`, `describe_table`, `run_sql`;
- `expire_snapshots`, `remove_orphan_files`, `rollback`;
- `get_action_status`, and a `check_training_sql` leakage tool.

With `--store`, an action that needs approval is rehearsed, saved and returned to the agent as
`pending_approval` with an `action_id`. [docs/mcp.md](docs/mcp.md) covers the setup for each
client, and the sandbox settings that keep catalog credentials out of the agent's shell.

### Review queued actions

```bash
uv sync --extra ui
uv run sqlguard serve --warehouse ./warehouse --store ./actions.db --policy policy.yaml
uv run sqlguard approvals list --store ./actions.db
```

`serve` prints a one-time sign-in link. The page shows the SQL, the policy reasons, the measured
impact and the row diff. What protects an approval, and what does not:
[docs/limitations.md](docs/limitations.md#safety).

## Documentation

| | |
|---|---|
| [Architecture](docs/architecture.md) | the SQL core, the leakage pipeline, pending actions and publishing |
| [Time spec](docs/spec.md) | every spec field |
| [dbt](docs/dbt.md) | checking a dbt project, time in model `meta`, replay on a lakehouse |
| [MCP](docs/mcp.md) | the agent tools, client setup, the end-to-end demo |
| [Results](docs/results.md) | every held-out run from v1 to v3, the real-world dbt projects and the Kaggle cases |
| [Limitations](docs/limitations.md) | what the guard gets wrong or cannot see, and why |
| [Blog post](docs/blog-post.md) | the long-form story of the project |

## Related work

- S. Kaufman, S. Rosset, C. Perlich, O. Stitelman. *Leakage in data mining: formulation, detection,
  and avoidance.* ACM TKDD, 2012.
- S. Kapoor, A. Narayanan. *Leakage and the reproducibility crisis in machine-learning-based
  science.* Patterns, 2023.
- Feature stores prevent leakage with point-in-time joins (e.g. Feast's
  `get_historical_features`), but only for features defined in the store. This project checks SQL
  written outside one.
- Write–audit–publish on Iceberg branches, and branch-per-change catalogs (Project Nessie,
  lakeFS), are the same idea the safety module builds on. Here it applies to every agent action,
  with a policy deciding which ones need a human.

## Development

```bash
uv sync --all-extras
uv run ruff check . && uv run ruff format --check .
uv run pytest -q                    # unit and benchmark tests
docker/run-integration.sh           # Lakekeeper, Polaris, Trino and Spark in Docker
```

Issues and pull requests are welcome. Result files under `results/` record the git revision that
produced them. The v1 files come from tag `v0.1.1`.

## License

[Apache-2.0](LICENSE).
