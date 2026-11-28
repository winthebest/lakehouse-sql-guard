# Checking a dbt project

`sqlguard leakage dbt` checks every model with `meta.leakage.role: training_set` in a compiled
dbt project. It reads `manifest.json` only (schema v12, dbt-core 1.8 to 1.12; anything else exits
2). A worked example is in [examples/dbt](../examples/dbt).

## How it works

Leaks usually sit in an intermediate model (a lifetime aggregate in `int_*`), not in the model
that joins it. The guard replaces each upstream model with a CTE holding its compiled SQL, down to
sources, seeds, snapshots and models you declare as label spine, static or temporal, and checks
the resulting single query with the normal rules. Ephemeral models, which dbt pastes into their
parent, are checked too, including what they read. Findings name the model that holds the leak
(`original_file_path`); when that cannot be told apart, the candidates are listed. `--suggest-fix`
prints a diff of the inlined query and never writes a file.

## Declare time in meta

```yaml
sources:
  - name: raw
    tables:
      - name: churn_labels
        config: {meta: {leakage: {role: label_spine, entity_keys: [customer_id],
                                  prediction_ts: cutoff_ts, label_columns: [churned]}}}
      - name: orders
        config: {meta: {leakage: {time_column: ordered_at, availability_column: loaded_at,
                                  max_ingest_delay: 2 days}}}
      - name: customers
        config: {meta: {leakage: {role: static}}}
models:
  - name: training_churn
    config: {meta: {leakage: {role: training_set}}}
```

`entity_keys`, `prediction_ts`, `label_columns`, `output_roles`, `boundary` and
`label_known_after` may be set on the training model (it wins) or on the label spine.
`outcome_columns: [col]` on a table marks those columns as known only after the outcome; on a
table that also holds other classified data only the listed columns are flagged. A table that
declares nothing is unclassified and the model is unverifiable. Unknown roles are an error.

### Keys that describe a table

These go in the `meta.leakage` of the source, seed, snapshot or model that is read as a physical
table. Each is the dbt spelling of a [spec field](spec.md#optional-fields) and means the same.

| key | on | meaning |
|---|---|---|
| `role` | any | `label_spine`, `static` or `training_set` |
| `time_column`, `availability_column`, `max_ingest_delay` | a temporal table | event time, load time, longest delay between them. The last two need `time_column` |
| `time_unit` | a temporal table | `seconds`, `milliseconds` or `microseconds`: the unit of an integer `time_column` (needs `time_column`) |
| `validity_end_column` | a temporal table | the column that holds when a row's validity ended (an SCD2 `valid_to`), as the time the row was closed; never a scheduled future end. An upper bound on it counts as a time bound. Needs `time_column`, and may not be the time or availability column |
| `unique_keys` | any | `[id]` or `[[a, b], [c]]`: columns whose values never repeat. Declare only what the data guarantees |
| `outcome_columns` | any | columns known only after the outcome |
| `iceberg_table` | any | the catalog table the relation is, when it is not `<schema>.<identifier>` |

```yaml
sources:
  - name: raw
    tables:
      - name: interactions            # label table that is also the event history
        config:
          meta:
            leakage:
              role: label_spine
              entity_keys: [user_id]  # [] for a single series
              prediction_ts: ts
              time_column: ts         # makes the label table temporal too
              time_unit: milliseconds # an integer time column: seconds | milliseconds | microseconds
              label_known_after: 0    # labels are final when the row is stamped
              unique_keys: [interaction_id]
      - name: plans
        config:
          meta:
            leakage: {time_column: valid_from, availability_column: loaded_at,
                      validity_end_column: valid_to}
models:
  - name: training_set
    config:
      meta:
        leakage:
          role: training_set
          output_roles:               # cite the docs line for each column in a comment
            label: [churned]          # derived label columns (no label_columns needed)
            metadata: [dbt_updated_at, model_built_at]
            # features: [..]          # optional: the complete feature list
```

- `output_roles` is read from the training model first, then from the label spine, as one value
  (the roles of the two are not merged). It says which output columns are labels, run metadata, or
  the only features; findings that reach only those are shown as INFO and not scored (see
  [output roles](spec.md#output-roles)). Declare a role only for a column the project documents,
  and cite the line.
- `time_unit` and `validity_end_column` need `time_column` on the same table, or the spec is an
  error.
- `entity_keys: []` and `label_known_after: 0` are declarations, not "unset". A label spine with a
  `time_column` is the label table and also its own event history.

## Compile, then check

```bash
dbt compile --target-path build_ci --select "+config.meta.leakage.role:training_set"
sqlguard leakage dbt --manifest build_ci/manifest.json [--select 'training_*'] [--suggest-fix] [--json]
```

Compile with your real warehouse profile: macros that introspect the warehouse (`run_query`) do
not compile on DuckDB. Do not select with `state:modified+`: dbt ignores meta-only edits, and a
changed `time_column` must be re-checked. Ancestors need `compiled_code` (`dbt parse` is not
enough).

Column names and types come from the yml `columns:` (give time columns a `data_type`) or from
`--catalog-json` (`dbt docs generate`); without them the model is unverifiable.

In CI, see [examples/github-action-dbt.yml](../examples/github-action-dbt.yml). The
`sqlguard-leakage-dbt` pre-commit hook is in `.pre-commit-hooks.yaml`.

## `--spec`, replay

`--spec leakage.yml` (a leakage spec file) is merged over the meta and wins, with a warning for
each value it changes and for each key that can relax a rule (`boundary` other than strict,
`max_ingest_delay`, `label_known_after`, availability columns, static tables, the label table,
`relations`, `output_roles`, `validity_end_columns`, `unique_keys`). The warning names the
key and the value (`--spec sets output_roles[label] = churned (the dbt meta does not); this can
relax a rule`); every column the file adds to a role is warned about, even when the meta sets
nothing there, and a `--spec` `output_roles` replaces the meta value as a whole. `time_units` is a
fact about the data and does not warn unless it changes a value the meta set. `--replay --catalog NAME` replays the physical tables (sources); materialized models
have no Iceberg history, so only declare label spine, static or temporal models that are Iceberg
tables if you want them replayed. dbt's database and schema become the relations map
(`db.raw.orders` -> `raw.orders`); set `iceberg_table` in a source's meta, or `relations` in
`--spec`, when the catalog table has another name. Static analysis and replay both apply it.

## On a lakehouse with nightly commits

[examples/dbt-lakehouse](../examples/dbt-lakehouse) is the project of the
[end-to-end demo](mcp.md#end-to-end-demo). Its sources are Iceberg tables in a REST catalog
(Lakekeeper), read by dbt-duckdb's `iceberg` plugin, and `load-lakehouse.py` writes them the way a
nightly job would: one Iceberg commit per night, and one row in five arrives one to three days late.
The training set joins `int_customer_orders_7d`, whose 7-day window is bounded on `ordered_at`
only. `dbt build` passes, `sqlguard leakage dbt --replay --catalog lakehouse --catalog-namespace raw
--suggest-fix` reports L4 against that model, replay shows the feature values differ, and the
suggested change (one more join condition, `loaded_at < cutoff_ts`) makes the check clean.

**`sqlguard.logical-ts`.** The loader writes 29 commits within a few seconds, so their commit
times cannot tell one night from the next. Each commit therefore sets the snapshot property
`sqlguard.logical-ts` to the night it stands for (ISO-8601), and replay uses it instead of the
commit time. A real nightly job commits when the data lands and needs no property; set it only for a
history you simulate or backfill. The demo says so in its output.

The suggested fix is a diff of the inlined query, not a file edit: the demo applies it by copying
`fix/int_customer_orders_7d.sql` over the model (the two files differ by that one line). The fix
carries `semantics: changed` with a caveat (it cannot show that only the bound changed), because a
join sits above the values; that is printed as is.

## What is not checked

A model that declares `time_column`, `role: static` or `role: label_spine` is read as a physical
table and trusted as declared: its own SQL is not inlined or checked, and a leak inside it is not
found. Every run lists these models (`trusted without inlining: ...` in the text,
`trusted_models` in the JSON). Replay of such a model, if it is an Iceberg table, checks its
snapshot history "as built": a model that was rebuilt or backfilled has snapshots from build
time, which may already contain facts from after the prediction time.

## Stale manifests

The guard reads the manifest; it does not compile. The `sqlguard-leakage-dbt` hook therefore
checks the SQL of the last `dbt compile`; add a `dbt compile` step before it (a `repo: local`
hook). When a checked model or yml file is newer than the manifest, a warning says so (only when
the project is found from the working directory or next to the manifest).

## Exit codes

0 clean; 1 leaky or unverifiable (`--allow-unverifiable` accepts unverifiable); 2 unusable input:
wrong manifest version, missing `compiled_code` (the message says `dbt compile --select
+<model>`), no `training_set`, or a training set that reads no table with a `time_column`.
