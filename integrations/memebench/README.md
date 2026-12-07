# MEME integrations

## Current managed-memory adapter

The current MEME-32k adapter uses `contexthub.memory`, shared with the application ingestion and context APIs. Start with the [runner guide](../../experiments/meme32k/README.md) for data, configuration, batch execution and recovery.

The [retained result](../../docs/memory-research/MEME-32K-RESULTS.md) records the selected checkpoint's scoring and evaluation protocol. The tracked batch runner has different answer/retrieval defaults; the runner guide explains the distinction.

| Entry point | Purpose |
| --- | --- |
| [memory_research/batch.py](memory_research/batch.py) | Offline preflight, single-case runs, serial batches and resume. |
| [memory_research/cli.py](memory_research/cli.py) | Configure clients, run ingestion and retrieval, save evidence and evaluate a case. |
| [memory_research/runner.py](memory_research/runner.py) | Adapt MEME sessions and questions to the shared memory engine. |
| [memory_research/official.py](memory_research/official.py) | Load the pinned official scoring definitions. |
| [memory_research/prompts](memory_research/prompts/) | Official answer and judging templates. |

Application setup is documented in [the managed-memory guide](../../docs/memory-core.txt). Optional external baseline tools are documented in [the baseline runner guide](../../experiments/meme32k/baselines/README.md).

## Earlier research runners

The existing root-level modules implement earlier cascade and propagation experiments. They are separate from the managed-memory adapter above and do not reproduce its retained result.

| Entry point | Purpose |
| --- | --- |
| [run_full100_v3_p2.py](run_full100_v3_p2.py) | Earlier frozen P1 and durable P2 experiment driver. |
| [full100_continuation.py](full100_continuation.py) | Validate and continue saved runs from that driver. |
| [run_abs_official_rejudge.py](run_abs_official_rejudge.py) | Rejudge saved Absence answers under the earlier protocol. |
| [propagation_planner_eval.py](propagation_planner_eval.py) | Evaluate propagation-planning contracts. |

Their saved runs depend on their original source, configuration and input hashes. Use the matching archived environment when inspecting those runs; the current checkout is not a substitute for a frozen experiment snapshot. Historical run-status notes remain in local archives.
