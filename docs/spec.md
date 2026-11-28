# The time spec

The leakage checker never infers time from column names. You describe it in a small YAML file,
passed with `--spec`. In a dbt project the same facts can live in model `meta` instead (see
[dbt.md](dbt.md#declare-time-in-meta)).

## Fields

```yaml
label_table: churn_labels
entity_keys: [customer_id]
prediction_ts: cutoff_ts
label_columns: [churned]
time_columns: {orders: order_ts, support_tickets: opened_at}
availability_columns: {orders: loaded_at}      # when rows landed in the lakehouse
static_tables: [customers]
outcome_columns: [refunds.refund_amount]       # only known after the outcome
```

## Optional fields

Optional fields settle judgment calls the SQL alone cannot. Without them the strictest
reading applies; [src/sqlguard/leakage/spec.py](../src/sqlguard/leakage/spec.py) is the schema:

```yaml
boundary: strict                  # inclusive: a fact stamped exactly at prediction_ts is already known
max_ingest_delay: {orders: 8 days}   # longest a row takes to land after order_ts
label_known_after: 14 days        # a label is final this long after its own prediction_ts
relations: {analytics.main.stg_orders: orders}   # SQL name -> catalog table, for replay
time_units: {events: milliseconds}     # unit of an integer time column
output_roles: {label: [next_return], metadata: [built_at]}   # what the output columns are
validity_end_columns: {plans: valid_to}   # when a row's validity ended (SCD2)
unique_keys: {flags: [id]}             # columns whose values never repeat
```

- `max_ingest_delay`: an event-time bound at least that far before `prediction_ts` counts as
  an availability bound, so it no longer raises the L4 hint. Durations use seconds to weeks.
- `label_known_after`: labels of earlier rows old enough to be final may be aggregated
  (target encoding) without L6. Both are judged against `boundary`: strictly before
  `prediction_ts` unless `boundary: inclusive`.
- `boundary: inclusive` also removes L5 for `<= prediction_ts` and pins replay at
  `prediction_ts` instead of just before it.
- `relations`: maps qualified SQL names (dbt's database and schema are not Iceberg
  namespaces) to catalog tables. Static analysis and replay both apply it.
- `entity_keys: []` declares a single series (one market, one player). The key must still be
  written out; leaving it out is an error. The row is then named by `prediction_ts` alone.
- `label_known_after: 0` (or `0 seconds`) declares labels that are final the moment the row is
  stamped (a shot, an answer). Leaving the field out means no label is known to be final.
- The label table may also be listed in `time_columns` (with its own `availability_columns`,
  `max_ingest_delay` and `time_units` entries) when it doubles as event history, as an
  interaction log does. It may never be in `static_tables`.
- `time_units: {table: seconds | milliseconds | microseconds}` says an integer time column of a
  table in `time_columns` counts that unit since 1970. Without it the checker does not read a bare
  number as a time, and replay reports an integer prediction time as unverifiable ("integer
  prediction time without a declared unit"). A `DATE` column is midnight UTC in replay. See
  [unit conversions](#integer-time-columns) below.
- `outcome_columns` names columns one by one (`table.column`). In a table the spec classifies
  otherwise (the label table, a temporal or static table) only the listed columns are the target
  and the table's other columns stay readable; a table whose only entries are outcome columns is
  outcome data as a whole.
- `validity_end_columns: {table: column}` is the column of a temporal table that holds when a
  row's validity ended (an SCD2 `valid_to`). Declare it only when the value is the time the row
  was closed, set when its successor was loaded, in the clock of the table's `time_columns` entry;
  never a scheduled future end. An upper bound on it (`p.valid_to < l.label_ts - INTERVAL 8 DAY`)
  then limits what was known like a bound on the time column, `max_ingest_delay` and the L4/L5
  checks included. Lower bounds on it, and reads of its value, stay unread (replay decides). The
  table needs a `time_columns` entry, and the column may not be its time or availability column.
- `unique_keys: {table: [col]}` or `{table: [[a, b], [c]]}` lists columns whose values never repeat
  in the table. A second read of the label table equated to the spine on the same single-column
  key, in an inner join or a `WHERE` (`JOIN flags USING (id)`), is the same row as the spine, not
  history. It does not count in a subquery, on the preserved side of an outer join, or against a
  time or another key. Composite keys are stored but not read yet. Declare only what the data
  guarantees.
- The checker takes `(entity_keys, prediction_ts)` to name one row of the label table (as
  `key_columns` does). A window over earlier labels (`LAG`, a `ROWS` frame, a `CASE` guarded by
  `LAG(ts)`) relies on it. Replay checks it on the data: see
  [limitations.md](limitations.md#leakage-replay).

## Output roles

```yaml
output_roles:
  label: [next_return]             # derived label columns (no label_columns needed)
  metadata: [dbt_updated_at, model_built_at]
  features: [ma_7, ma_30]          # optional: the complete feature list
```

A look-ahead window, a wall-clock call or a use of the label is only a leak when what it computes
reaches a feature. `LEAD(close, 1) AS next_return` builds a label; `CURRENT_TIMESTAMP AS built_at`
is run metadata. `output_roles` says which output columns are which:

- `label` and `metadata` columns are not features. With `features`, it is the complete list and
  every other output column is not a feature either. A name can sit in one role only, and the
  entity key and the prediction time may not be named: they are never outside the features.
- `label` also names the label when the spec has no `label_columns` (a label computed in the
  model). Name at least one of the two.
- A finding of L1 (window), L3, L6 (a use of the label) or L7 is **INFO with weight 0** and
  `evidence.non_feature_only` when the trace of the expression through projections, CTEs, derived
  tables, subqueries and UNION branches reaches only output columns that are not features and the
  expression decides no row on the way. It stays in the report and does not move the score or the
  verdict. A finding that no output reads and that decides no row is INFO too once the spec
  declares any role. L2, L4 and L5 findings (a table's bounds) are never demoted.
- Fail closed: an expression that sits in, or feeds a column read by, a `WHERE`, `HAVING`,
  `QUALIFY`, join condition, `GROUP BY`, `DISTINCT`, a window's `PARTITION BY` or `ORDER BY`, a
  bounded `ORDER BY` (`LIMIT`, `OFFSET`, `DISTINCT ON`) or a set operation that compares whole rows
  decides rows and stays scored. So does anything the trace does not follow (a recursive CTE, a
  column read by position, a table alias that renames columns, `SELECT *` left unexpanded), and a
  label that also reaches a feature column.
- A label column that is only dropped when it is NULL (`WHERE next_ret IS NOT NULL` in the final
  SELECT) is still a label: the test keeps a row by whether the value exists, so a window that
  builds the column is shown as INFO. A test on the value (`WHERE next_ret > 0`) decides rows and
  keeps the finding scored.
- In replay, columns declared `label` or `metadata`, or outside a `features` list that names only
  output columns, are not compared between the pinned and the unpinned run. Rows present in one
  run only, the key, the prediction time and every feature are. A `label_columns` entry that is
  not declared in `output_roles` is compared as before.

## Filtering rows by the label

A filter that keeps or drops training rows by the **value** of the label draws the sample using
the answer, so L6 flags it at every scope: the final `WHERE`, `HAVING` or `QUALIFY`, a join
condition, a staging CTE or derived table, a branch of a set operation. It does not matter whether
the label also reaches a feature column.

```sql
SELECT user_id, label_ts, churned FROM labels WHERE churned = 1        -- L6
SELECT user_id, label_ts, price   FROM labels WHERE price > 0          -- L6
SELECT user_id, label_ts, churned FROM labels ORDER BY churned DESC LIMIT 100   -- L6
SELECT user_id, label_ts, churned FROM labels WHERE churned IS NOT NULL         -- clean
```

- A test only for whether the label exists (`IS NULL`, `IS NOT NULL`, `NOT (x IS NULL)`, and
  AND/OR combinations of those) does not look at the value and is accepted in the output rows'
  `WHERE`, `HAVING` or `QUALIFY`. A comparison, a sign, a list or range of values, a bare boolean
  label, a function of the label (`COALESCE`, `CAST`) or a test mixed with a feature column is not.
- An ordering is accepted until a `LIMIT`, an `OFFSET`, `FETCH` or `DISTINCT ON` turns it into a
  choice of rows (the largest or smallest labels; `ORDER BY ALL` with a limit orders by the label
  too). An ordering inside a CTE or derived table counts as soon as the query cuts rows anywhere.
  Grouping by the label and listing it in the `SELECT` are not uses.
- The label is a value the query reads wherever it is reached: through a correlated scalar
  subquery or lateral subquery (`WHERE (SELECT l.churned) = 1`; what an `EXISTS` lists is never
  read), `COLUMNS(...)` when its pattern can pick a column that carries the label, or the row as
  one value (`to_json(l)`, also of a CTE or derived table that carries the label). A column that
  several branches of a `UNION` feed is the label in each, and `INTERSECT` or `EXCEPT` against a
  constant in the label's place keeps the rows whose label is that constant. A `TRY_CAST` or
  `SAFE_CAST` is a computation, so a later `IS NOT NULL` on its result tests the value; a plain
  `CAST` is a passthrough, although on Spark, Databricks and Hive it also gives NULL for a value it
  cannot convert (a known gap). A column list
  on an alias of the label table (`labels AS t(a, b)`) makes the query unanalysable
  (unverifiable).
- Reads of earlier rows whose labels were final (`label_known_after`, past-label windows) are
  history, not the outcome, and are not filters in this sense.
- With `output_roles`: a value filter decides rows, so it is never demoted to INFO, whether or not
  the label column is declared a `label`. A filter on a column that `output_roles` declares as
  label but that is derived in the query (`next_ret` from a `LEAD`) is not an L6 use (L6 looks at
  `label_columns` of the label table); what keeps it scored is the look-ahead window that builds
  the column, which a test on its value turns into a row decision.
- A presence test (`IS NOT NULL`) is accepted only where the rows are the output rows. In a
  staging step that does more than reach the output through plain projections and filters (a
  second read, a join back, a window, a group) it is still a use.

## Integer time columns

For an integer time column with a declared `time_units`, a bound may scale it by a positive
constant that is exact in a double between 1e-12 and 1e12 (`* 1000`, `/ 1000`, `// 1000`, not
`* 0.001`), add bare constants up to 2^53, or convert it with DuckDB `to_timestamp` (seconds,
`TIMESTAMPTZ`), `epoch_ms` (milliseconds) or `make_timestamp` (microseconds) when the number
reaching the function is in the unit it expects.

- Both sides of a comparison must end in the same unit, or in the same family of timestamp
  (`to_timestamp` on one side and `epoch_ms` or `make_timestamp` on the other do not bound each
  other). Two columns in different declared units never bound each other without a conversion.
- A floor (`ts // 3600000 * 3600000`) costs a truncation the size of its step, and steps add up.
  A credit under 1 ms is lost in double arithmetic and counts as none. A fractional day or hour
  interval (`INTERVAL 0.5 DAY`) may be cut to whole units by the engine, so its fraction is no
  credit either.
- A wall-clock cutoff on the spine time may be written in the spine's unit
  (`s.ts_ms < epoch_ms(now() - INTERVAL 30 DAY)`).
- Not covered: epoch values before 1970 (DuckDB `//` truncates toward zero) and above 2^53, and a
  cast to an integer (it rounds), which is not read.

## Intervals and days

- `INTERVAL '10'` (no unit) is unknown: a bound made with it is no bound, whatever it is used for
  (`max_ingest_delay` and the lag exemptions included). Write `INTERVAL '10' DAY` or
  `INTERVAL '10 days'`.
- On an instant column (`TIMESTAMPTZ`, or a column of unknown type) a calendar day is 23, 24 or 25
  hours where the zone changes its clock. A bound made of a day or week interval together with
  hours (or a bare number added to an epoch) keeps two hours of slack, so
  `- INTERVAL 1 DAY + INTERVAL 24 HOUR` is not a strict bound. Write a margin of at least two hours
  beyond the combination you rely on, or use one unit. A pure day or pure hour shift is read at
  face value, and plain `TIMESTAMP`, `DATE` and integer columns are exact.
- A column read by position (`#2`) makes the query unanalysable (unverifiable).

