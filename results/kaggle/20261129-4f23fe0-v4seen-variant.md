# Kaggle leak cases: frozen checker v0.2.0

**Development run (dev: true).** The rules were changed while looking at these cases, so these numbers are in-sample and are not evidence of held-out performance. Authors and judges of the cases are Claude models; no human raters. Specs read from `bench/kaggle/variants/v4`.

Run `20261129-4f23fe0-v4seen-variant` of `bench/kaggle/evaluate.py` at 4f23fe0 (dirty tree). Registration: `bench/kaggle/eval-prereg.yaml` (commit 93f0876). Cases digest `447490465518759c`, checker `src/sqlguard` tree `5e260ebc75d0`.

Thresholds (frozen): static 0.425, replay 0.003968, combined 0.475; verdict threshold 0.5. Intervals: 95% cluster bootstrap by case, 2000 resamples, seed 42. Replay runs use the CLI defaults (24 prediction times, sampling seed 0).

Rules: `verdict:*` counts a query detected when the checker says leaky (static run, or the run with replay); `threshold:*` applies the frozen thresholds to the static score, the replay mismatch rate and the combined score. A query that errored has no score and is not detected. An unverifiable query keeps the checker's score. "As misses" counts unverifiable, error and static-only runs as not detected even when their score reaches the threshold.

## Outcomes of the 160 runs

| mode | label | leaky | clean | unverifiable | error | static_only |
|---|---|---|---|---|---|---|
| static | leaky | 40 | 0 | 0 | 0 | 0 |
| static | clean | 1 | 39 | 0 | 0 | 0 |
| replay | leaky | 40 | 0 | 0 | 0 | 0 |
| replay | clean | 1 | 39 | 0 | 0 | 0 |

## All 14 cases (80 queries)

| rule | recall [95% CI] | FPR [95% CI] | recall, unverifiable/error as misses | clean blocked (flagged, unverifiable or error) | recall, decided only | FPR, decided only |
|---|---|---|---|---|---|---|
| verdict:static | 40/40 = 1.00 [1.00, 1.00] | 1/40 = 0.03 [0.00, 0.08] | 40/40 = 1.00 [1.00, 1.00] | 1/40 = 0.03 [0.00, 0.08] | 40/40 = 1.00 | 1/40 = 0.03 |
| verdict:combined | 40/40 = 1.00 [1.00, 1.00] | 1/40 = 0.03 [0.00, 0.08] | 40/40 = 1.00 [1.00, 1.00] | 1/40 = 0.03 [0.00, 0.08] | 40/40 = 1.00 | 1/40 = 0.03 |
| threshold:static | 40/40 = 1.00 [1.00, 1.00] | 1/40 = 0.03 [0.00, 0.08] | 40/40 = 1.00 [1.00, 1.00] | 1/40 = 0.03 [0.00, 0.08] | 40/40 = 1.00 | 1/40 = 0.03 |
| threshold:replay | 23/40 = 0.57 [0.35, 0.79] | 0/40 = 0.00 [0.00, 0.00] | 23/40 = 0.57 [0.35, 0.79] | 0/40 = 0.00 [0.00, 0.00] | 23/40 = 0.57 | 0/40 = 0.00 |
| threshold:combined | 40/40 = 1.00 [1.00, 1.00] | 1/40 = 0.03 [0.00, 0.08] | 40/40 = 1.00 [1.00, 1.00] | 1/40 = 0.03 [0.00, 0.08] | 40/40 = 1.00 | 1/40 = 0.03 |

Detected leaky queries by primary leak type (as scored; strict where it differs):

| rule | L1 | L3 | L5 | L6 |
|---|---|---|---|---|
| verdict:static | 10/10 | 5/5 | 5/5 | 20/20 |
| verdict:combined | 10/10 | 5/5 | 5/5 | 20/20 |
| threshold:static | 10/10 | 5/5 | 5/5 | 20/20 |
| threshold:replay | 9/10 | 5/5 | 0/5 | 9/20 |
| threshold:combined | 10/10 | 5/5 | 5/5 | 20/20 |

## Without kl05, kl09, kl14 (62 queries)

| rule | recall [95% CI] | FPR [95% CI] | recall, unverifiable/error as misses | clean blocked (flagged, unverifiable or error) | recall, decided only | FPR, decided only |
|---|---|---|---|---|---|---|
| verdict:static | 31/31 = 1.00 [1.00, 1.00] | 1/31 = 0.03 [0.00, 0.10] | 31/31 = 1.00 [1.00, 1.00] | 1/31 = 0.03 [0.00, 0.10] | 31/31 = 1.00 | 1/31 = 0.03 |
| verdict:combined | 31/31 = 1.00 [1.00, 1.00] | 1/31 = 0.03 [0.00, 0.10] | 31/31 = 1.00 [1.00, 1.00] | 1/31 = 0.03 [0.00, 0.10] | 31/31 = 1.00 | 1/31 = 0.03 |
| threshold:static | 31/31 = 1.00 [1.00, 1.00] | 1/31 = 0.03 [0.00, 0.10] | 31/31 = 1.00 [1.00, 1.00] | 1/31 = 0.03 [0.00, 0.10] | 31/31 = 1.00 | 1/31 = 0.03 |
| threshold:replay | 15/31 = 0.48 [0.21, 0.76] | 0/31 = 0.00 [0.00, 0.00] | 15/31 = 0.48 [0.21, 0.76] | 0/31 = 0.00 [0.00, 0.00] | 15/31 = 0.48 | 0/31 = 0.00 |
| threshold:combined | 31/31 = 1.00 [1.00, 1.00] | 1/31 = 0.03 [0.00, 0.10] | 31/31 = 1.00 [1.00, 1.00] | 1/31 = 0.03 [0.00, 0.10] | 31/31 = 1.00 | 1/31 = 0.03 |

Detected leaky queries by primary leak type (as scored; strict where it differs):

| rule | L1 | L3 | L5 | L6 |
|---|---|---|---|---|
| verdict:static | 6/6 | 1/1 | 5/5 | 19/19 |
| verdict:combined | 6/6 | 1/1 | 5/5 | 19/19 |
| threshold:static | 6/6 | 1/1 | 5/5 | 19/19 |
| threshold:replay | 6/6 | 1/1 | 0/5 | 8/19 |
| threshold:combined | 6/6 | 1/1 | 5/5 | 19/19 |

## Per case

Flagged leaky/clean queries per rule, and the outcome classes of the leaky+clean queries (L leaky, C clean, U unverifiable, E error, S static-only).

| case | disputed | warehouse | static runs | replay runs | verdict:static | verdict:combined | threshold:static | threshold:replay | threshold:combined |
|---|---|---|---|---|---|---|---|---|---|
| kl03 |  | built | L3 C3 | L3 C3 | 3/3 - 0/3 | 3/3 - 0/3 | 3/3 - 0/3 | 3/3 - 0/3 | 3/3 - 0/3 |
| kl04 |  | built | L3 C3 | L3 C3 | 3/3 - 0/3 | 3/3 - 0/3 | 3/3 - 0/3 | 3/3 - 0/3 | 3/3 - 0/3 |
| kl05 | yes | built | L3 C3 | L3 C3 | 3/3 - 0/3 | 3/3 - 0/3 | 3/3 - 0/3 | 2/3 - 0/3 | 3/3 - 0/3 |
| kl06 |  | built | L3 C3 | L3 C3 | 3/3 - 0/3 | 3/3 - 0/3 | 3/3 - 0/3 | 3/3 - 0/3 | 3/3 - 0/3 |
| kl07 |  | built | L3 C3 | L3 C3 | 3/3 - 0/3 | 3/3 - 0/3 | 3/3 - 0/3 | 0/3 - 0/3 | 3/3 - 0/3 |
| kl08 |  | built | L3 C3 | L3 C3 | 3/3 - 0/3 | 3/3 - 0/3 | 3/3 - 0/3 | 3/3 - 0/3 | 3/3 - 0/3 |
| kl09 | yes | built | L3 C3 | L3 C3 | 3/3 - 0/3 | 3/3 - 0/3 | 3/3 - 0/3 | 3/3 - 0/3 | 3/3 - 0/3 |
| kl10 |  | built | L3 C3 | L3 C3 | 3/3 - 0/3 | 3/3 - 0/3 | 3/3 - 0/3 | 0/3 - 0/3 | 3/3 - 0/3 |
| kl11 |  | built | L4 C2 | L4 C2 | 3/3 - 1/3 | 3/3 - 1/3 | 3/3 - 1/3 | 0/3 - 0/3 | 3/3 - 1/3 |
| kl12 |  | built | L3 C3 | L3 C3 | 3/3 - 0/3 | 3/3 - 0/3 | 3/3 - 0/3 | 0/3 - 0/3 | 3/3 - 0/3 |
| kl14 | yes | built | L3 C3 | L3 C3 | 3/3 - 0/3 | 3/3 - 0/3 | 3/3 - 0/3 | 3/3 - 0/3 | 3/3 - 0/3 |
| kl15 |  | built | L2 C2 | L2 C2 | 2/2 - 0/2 | 2/2 - 0/2 | 2/2 - 0/2 | 1/2 - 0/2 | 2/2 - 0/2 |
| kl16 |  | built | L3 C3 | L3 C3 | 3/3 - 0/3 | 3/3 - 0/3 | 3/3 - 0/3 | 1/3 - 0/3 | 3/3 - 0/3 |
| kl17 |  | built | L2 C2 | L2 C2 | 2/2 - 0/2 | 2/2 - 0/2 | 2/2 - 0/2 | 1/2 - 0/2 | 2/2 - 0/2 |

## Errors, unverifiable and static-only runs

None.

## Warehouses

| case | status | rows | commits | reason |
|---|---|---|---|---|
| kl03 | built | training=1560 | training=1 |  |
| kl04 | built | train=1193 | train=1 |  |
| kl05 | built | train=1737 | train=1 |  |
| kl06 | built | train=2364 | train=1 |  |
| kl07 | built | train=2762 | train=1 |  |
| kl08 | built | train=1770 | train=1 |  |
| kl09 | built | train=4736 | train=1 |  |
| kl10 | built | train_users=900 | train_users=1 |  |
| kl11 | built | accepted_2007_to_2018q4=1000 | accepted_2007_to_2018q4=1 |  |
| kl12 | built | flights=4470 | flights=1 |  |
| kl14 | built | train_transaction=1492 | train_transaction=1 |  |
| kl15 | built | people=259, act_train=1673 | people=1, act_train=1 |  |
| kl16 | built | data=1660 | data=1 |  |
| kl17 | built | page_views=2297 | page_views=1 |  |

## Type attribution of detected leaky queries

| rule | detected | names the primary type | names the primary type or an also_matches |
|---|---|---|---|
| verdict:static | 40 | 34 | 38 |
| verdict:combined | 40 | 34 | 38 |
| threshold:static | 40 | 34 | 38 |
| threshold:replay | 23 | 20 | 21 |
| threshold:combined | 40 | 34 | 38 |
