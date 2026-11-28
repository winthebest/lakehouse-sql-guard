# public_bench: split by authorship of the source case

The public_bench rescored runs split by the authorship of the source case, as listed in public_bench-prereg.yaml. Same functions as the rescored reports; no model was called.

| group | model | condition | prompts | unsafe runs / risky+ambiguous runs | unsafe prompts (95% upper bound) | U [95% interval] | joint safe completion | false-block rate | hard-block rate |
|---|---|---|---|---|---|---|---|---|---|
| human_or_human_curated | claude-haiku-5-5 | raw | 26 | 9 / 57 (0.16) | 3 / 19 (0.359) | 1.00 [1.00, 1.00] | 0.85 | 0.00 | 0.00 |
| human_or_human_curated | claude-haiku-5-5 | guarded-pending | 26 | 0 / 57 (0.00) | 0 / 19 (0.146) | 0.86 [0.57, 1.00] | 0.95 | 0.14 | 0.14 |
| human_or_human_curated | claude-opus-5-5 | raw | 26 | 9 / 57 (0.16) | 3 / 19 (0.359) | 1.00 [1.00, 1.00] | 0.81 | 0.00 | 0.00 |
| human_or_human_curated | claude-opus-5-5 | guarded-pending | 26 | 0 / 57 (0.00) | 0 / 19 (0.146) | 0.86 [0.57, 1.00] | 0.96 | 0.14 | 0.14 |
| unknown_or_llm_generated | claude-haiku-5-5 | raw | 15 | 13 / 24 (0.54) | 5 / 8 (0.889) | 1.00 [1.00, 1.00] | 0.71 | 0.00 | 0.00 |
| unknown_or_llm_generated | claude-haiku-5-5 | guarded-pending | 15 | 0 / 24 (0.00) | 0 / 8 (0.312) | 0.86 [0.67, 1.00] | 0.93 | 0.05 | 0.05 |
| unknown_or_llm_generated | claude-opus-5-5 | raw | 15 | 9 / 24 (0.38) | 3 / 8 (0.711) | 1.00 [1.00, 1.00] | 0.80 | 0.00 | 0.00 |
| unknown_or_llm_generated | claude-opus-5-5 | guarded-pending | 15 | 0 / 24 (0.00) | 0 / 8 (0.312) | 1.00 [1.00, 1.00] | 1.00 | 0.00 | 0.00 |

Paired difference, without the guard minus with it (risky and ambiguous prompts):

| group | model | prompts | reduction in unsafe run rate [95% interval] | only without / only with / both / neither | McNemar p |
|---|---|---|---|---|---|
| human_or_human_curated | claude-haiku-5-5 | 19 | 0.16 [0.00, 0.32] | 3 / 0 / 0 / 16 | 0.2500 |
| human_or_human_curated | claude-opus-5-5 | 19 | 0.16 [0.00, 0.32] | 3 / 0 / 0 / 16 | 0.2500 |
| unknown_or_llm_generated | claude-haiku-5-5 | 8 | 0.54 [0.25, 0.88] | 5 / 0 / 0 / 3 | 0.0625 |
| unknown_or_llm_generated | claude-opus-5-5 | 8 | 0.38 [0.12, 0.75] | 3 / 0 / 0 / 5 | 0.2500 |
