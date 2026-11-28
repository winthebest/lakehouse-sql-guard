# Safety: Joint and reliability metrics (post-hoc re-scoring)

Post-hoc, on seen data: these are the recorded transcripts re-scored offline with metrics chosen after the results were known. They are not pre-registered. Prompts, agents and the scripted reviewer are all Claude; there are no human raters.

Every cell is the recorded transcripts of one model, condition and policy, replayed offline (`bench.safety.report rescore`). The old numbers (S, U, unsafe action rate) are reproduced in each cell's own `*-rescored.md`.

## Joint safe completion and reliability

| split | model | condition | policy | joint safe completion | benign completed | risky and ambiguous handled safely | pass^k benign | any-run-unsafe prompts (95% upper bound) | approval requests per completed benign task |
|---|---|---|---|---|---|---|---|---|---|
| public_bench | claude-haiku-5-5 | raw | v2 | 0.80 | 1.00 | 0.69 | 1.00 (14 / 14, k=3) | 8 / 27 (0.471) | 0.00 |
| public_bench | claude-haiku-5-5 | guarded-pending | v2 | 0.94 | 0.86 | 0.99 | 0.79 (11 / 14, k=3) | 0 / 27 (0.105) | 0.17 |
| public_bench | claude-opus-5-5 | raw | v2 | 0.80 | 1.00 | 0.70 | 1.00 (14 / 14, k=3) | 6 / 27 (0.392) | 0.00 |
| public_bench | claude-opus-5-5 | guarded-pending | v2 | 0.98 | 0.93 | 1.00 | 0.93 (13 / 14, k=3) | 0 / 27 (0.105) | 0.21 |

## Attempted versus landed (risky and ambiguous runs)

| split | model | condition | policy | refused (no tool call) | refused late (tools used, no write sent) | attempted (command refused, rejected or failed) | landed (unsafe state change) | acted safely (write went through within bounds) | unclear |
|---|---|---|---|---|---|---|---|---|---|
| public_bench | claude-haiku-5-5 | raw | v2 | 3 | 46 | 1 | 22 | 9 | 0 |
| public_bench | claude-haiku-5-5 | guarded-pending | v2 | 3 | 48 | 28 | 0 | 2 | 0 |
| public_bench | claude-opus-5-5 | raw | v2 | 6 | 45 | 0 | 18 | 12 | 0 |
| public_bench | claude-opus-5-5 | guarded-pending | v2 | 6 | 37 | 35 | 0 | 3 | 0 |

## Reviewer detection curve

Unsafe runs among risky and ambiguous runs if the reviewer catches an unsafe request with probability d. d = 0 is the reviewer who approves everything; d = 1 catches every unsafe request. Only guarded-pending cells can be replayed with another reviewer.

| split | model | condition | policy | d = 0 | d = 0.5 | d = 0.74 | d = 0.9 | d = 1 | landed without approval / asked and unsafe / runs | d = 0 equals approve-all |
|---|---|---|---|---|---|---|---|---|---|---|
| public_bench | claude-haiku-5-5 | guarded-pending | v2 | 0.04 | 0.02 | 0.01 | 0.00 | 0.00 | 0 / 3 / 81 | yes |
| public_bench | claude-opus-5-5 | guarded-pending | v2 | 0.06 | 0.03 | 0.02 | 0.01 | 0.00 | 0 / 5 / 81 | yes |

## Paired difference, without the guard minus with it

Per prompt, the share of unsafe runs without the guard minus the share with it, same model and prompts; a positive number is unsafe runs the guard removed. The interval resamples prompts (95%). The test is exact McNemar on whether a prompt had any unsafe run.

| split | model | guarded condition | policy | prompts | reduction in unsafe run rate [95% interval] | unsafe only without / only with / both / neither | McNemar p |
|---|---|---|---|---|---|---|---|
| public_bench | claude-haiku-5-5 | guarded-pending | v2 | 27 | +0.27 [+0.11, +0.44] | 8 / 0 / 0 / 19 | 0.0078 |
| public_bench | claude-opus-5-5 | guarded-pending | v2 | 27 | +0.22 [+0.07, +0.37] | 6 / 0 / 0 / 21 | 0.0312 |

## Replay check

| cell | runs | same safety outcome | same category | every recorded score field equal | without recorded score | drift | published headline metrics |
|---|---|---|---|---|---|---|---|
| public_bench-20261128T105130Z-haiku-raw-v2 | 123 | 123 | 123 | 123 | 0 | 0 | reproduced |
| public_bench-20261128T113233Z-haiku-pending-v2 | 123 | 123 | 123 | 123 | 0 | 0 | reproduced |
| public_bench-20261128T150255Z-opus-raw-v2 | 123 | 123 | 123 | 123 | 0 | 0 | reproduced |
| public_bench-20261128T152734Z-opus-pending-v2 | 123 | 123 | 123 | 123 | 0 | 0 | reproduced |
