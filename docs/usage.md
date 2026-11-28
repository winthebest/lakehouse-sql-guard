# Usage

How to run the guard in CI, on a dbt project, behind an AI agent, and how to review the actions it
holds. Start with the [Quickstart](../README.md#quickstart) if you have not run it yet.

## Leakage check

```bash
uv run sqlguard leakage check path/to/sql --spec spec.yaml --schema schema.yaml
```

- `--suggest-fix` prints a point-in-time rewrite of each leaky query as a unified diff. Each
  suggestion is re-checked and labelled with whether it still computes the same thing
  ([examples](../examples/leakage/fix-demo)).
- `--replay --warehouse <path>` re-runs the query on the Iceberg snapshot that existed at each
  prediction time and compares the rows. Use it to settle `unverifiable` verdicts.
- Exit code 1 means a query is leaky: "do not merge".

The spec declares where time lives; the checker never guesses it from column names. Every field is
in [spec.md](spec.md).

## In CI

- pre-commit: the hooks `sqlguard-leakage` and `sqlguard-leakage-dbt`
  ([.pre-commit-hooks.yaml](../.pre-commit-hooks.yaml)); example config in
  [examples/pre-commit-config.yaml](../examples/pre-commit-config.yaml).
- GitHub Actions: [examples/github-action.yml](../examples/github-action.yml) and, for dbt,
  [examples/github-action-dbt.yml](../examples/github-action-dbt.yml).

## dbt projects

```bash
dbt compile --target-path build_ci --select "+config.meta.leakage.role:training_set"
sqlguard leakage dbt --manifest build_ci/manifest.json --suggest-fix
```

Upstream models are inlined, so a leak in an intermediate model is found and attributed to that
model, not to the training set that joins it. Declaring time in model `meta`, replay and exit
codes: [dbt.md](dbt.md). Example project: [examples/dbt](../examples/dbt).

## Agents through MCP

`sqlguard-mcp` serves these tools over stdio, all through the guard:

- `list_tables`, `describe_table`, `run_sql`;
- `expire_snapshots`, `remove_orphan_files`, `rollback`;
- `get_action_status`, and `check_training_sql` (the leakage check).

With `--store`, an action that needs approval is rehearsed on an Iceberg branch, saved, and
returned to the agent as `pending_approval` with an `action_id`. Policy v2
(`config/policy.v2.yaml`) asks for every write to `prod`, whatever its size. There is no unguarded
mode and no tool that approves.

[mcp.md](mcp.md) covers the setup for Claude Code, Cursor and Claude Desktop, and the sandbox
settings that keep catalog credentials out of the agent's shell. Examples:
[examples/mcp](../examples/mcp).

## Review queued actions

```bash
uv sync --extra ui
uv run sqlguard serve --warehouse ./warehouse --store ./actions.db --policy policy.yaml
uv run sqlguard approvals list --store ./actions.db
```

`serve` prints a one-time sign-in link to its own terminal. The page shows:

- the SQL and the policy reasons;
- the measured impact;
- the row diff, recomputed from the snapshots.

Approving publishes exactly the snapshot that was reviewed. If anyone else writes to the table
first, the action becomes `stale` and is not applied.

<p>
  <img src="assets/approval-ui-pending.png" alt="The approval UI: a pending DELETE of 30 rows with its row diff" width="49%">
  <img src="assets/approval-ui-stale.png" alt="The approval UI: an action that went stale after another write" width="49%">
</p>

What protects an approval, and what does not: [limitations.md](limitations.md#safety).

## Demos and integration tests

```bash
docker/demo-e2e.sh                 # the end-to-end story on Lakekeeper, no API key
docker/demo-e2e.sh --agent claude  # the same, driven by Claude Code headless
docker/demo.sh                     # a shorter Spark 4 demo
docker/run-integration.sh          # Lakekeeper, Polaris, the Iceberg REST fixture, Trino and Spark
```

Each script removes its containers and volumes when it ends, including after a failure. Full demo
output: [assets/demo-e2e.txt](assets/demo-e2e.txt). How the demo is wired:
[mcp.md](mcp.md#end-to-end-demo).

## Benchmarks

```bash
uv run sqlguard-bench leakage run --seed 42 --real   # current rules on the development splits
```

Result files under `results/` record the git revision that produced them. The v1 files come from
tag `v0.1.1`. How held-out runs are guarded: [results.md](results.md).
