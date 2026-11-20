# MEME-32k Table 2 baselines with DeepSeek V4.1 Flash

Use the authors' episode runner, four memory adapters and official judge on the same
MEME-32k dataset as the ContextHub November 5 run. These are internal-model swap
experiments. Table 2 compares the equally weighted mean of the six task accuracies.
The ContextHub reference scored 65.82% on this metric and 448/694 (64.55%) per item.

| CLI system | MEME agent | Internal model duties | Final answer |
| --- | --- | --- | --- |
| `md-flat` | `md_file` | Write, update and read memory.md | OpenLux GPT-4.1-mini |
| `mem0` | `mem0` | Mem0 fact extraction and maintenance | OpenLux GPT-4.1-mini |
| `graphiti` | `graphiti` | Graphiti entity and edge processing, including its small-model calls | OpenLux GPT-4.1-mini |
| `llm-wiki` | `karpathy` | Flush daily notes, compile articles and query the wiki | DeepSeek in the native combined retrieval/answer step |

The internal model ID is `deepseek-flash`, with low reasoning effort, through
the official DeepSeek API. This rolling alias served DeepSeek-V4.1-Flash-1017 at
setup time. The ContextHub reference used the same alias and effort. Mem0 and
Graphiti retain upstream OpenAI `text-embedding-3-small` embeddings. ContextHub
used Aliyun embeddings and additional TypeSafe/Jev decisions. These differences
matter when interpreting the comparison. All four systems use OpenLux GPT-4o
for official model judgments and the official local ER matcher. The API alias is
listed in [DeepSeek’s model table](https://api-docs.deepseek.com/quick_start/pricing/).

## Install

From the ContextHub repository root on macOS or Linux, with Python 3.12 or 3.13, Git, and Docker
Compose v2 or later:

```bash
PYTHON=python3.13 bash experiments/meme32k/baselines/setup.sh
docker compose -f experiments/meme32k/baselines/compose.yaml up -d --wait
```

Only Mem0 and Graphiti need Docker. The compose project creates dedicated
Qdrant and Neo4j instances on dynamically assigned loopback ports. Upstream
Graphiti deletes all nodes between episodes. Run one Graphiti process at a time
against this Compose project. The launcher looks up the project's own port.

The installer fetches the [MEME reference implementation](https://github.com/SeokwonJung-Jay/MEME-public/tree/0271ad85389a963cbc4892a36391f868ba4d18d1)
and its [Wiki compiler dependency](https://github.com/coleam00/claude-memory-compiler/tree/54eddd709e83d3be244e9c56c9fc3a6cf375d534).
The MEME package requirements use version ranges. The installer pins Mem0 2.0.2
and Graphiti 0.28.2 from the paper's release period. The authors' complete historical
dependency lock is unavailable. Python package versions used by the launcher appear
in the run manifest. Mem0 uses the base installation specified by MEME. Its optional
fastembed BM25 and spaCy NLP extensions are disabled. Graphiti 0.28.2 takes the
first 1,024 embedding coordinates by default. Mem0 uses 1,536.

The two patches configure the clients. Mem0's reset rebuilds its client, so both
construction sites select its DeepSeek provider. Graphiti keeps its original
OpenAIClient and structured Responses API. The published Wiki compiler drops the
model argument and calls the Claude SDK. The Wiki patch keeps the compiler's own
prompts, daily notes, article state and combined query, and uses MEME's supplied
OpenAI-compatible file tool loop. Its file tools and message framing replace the
Claude SDK runtime preset. Flush has no tools, compile has file tools, and
query has read-only tools. Wiki cost fields inherited from the Claude SDK do not
measure DeepSeek spend. The program preserves API failures for diagnosis.

## Data and credentials

Download the original [MEME-32k dataset](https://huggingface.co/datasets/meme-benchmark/MEME/blob/main/meme_filler32k.json)
or use the exact input saved by the ContextHub reference. The launcher verifies
its SHA-256. The benchmark's ten known Absence label issues retain the released
gold answers. See the [MEME project](https://github.com/SeokwonJung-Jay/MEME-public#known-issues).

Set `DEEPSEEK_API_KEY` and `OPENLUX_API_KEY`. Mem0 and Graphiti also need
`OPENAI_API_KEY` for embeddings. Alternatively append
`--providers model_providers.local.json` to each command to read these accounts
from a private ContextHub config. The official OpenAI target for embeddings has
label `openai` and base URL `https://api.openai.com/v1`.

## Run a smoke case or a full experiment

```bash
runner=experiments/meme32k/baselines/run.py
envs=outputs/meme32k-envs
args=(--case pl_001 --data outputs/meme-inputs/meme_filler32k.json
      --output outputs/meme32k-baselines-smoke)
"$envs/files/bin/python"    -u "$runner" md-flat  "${args[@]}"
"$envs/mem0/bin/python"     -u "$runner" mem0     "${args[@]}"
"$envs/graphiti/bin/python" -u "$runner" graphiti "${args[@]}"
"$envs/files/bin/python"    -u "$runner" llm-wiki "${args[@]}"
```

For a full run of one system use `--all` in place of `--case pl_001` and a fresh
output directory. Both modes run paid inference. Each system gets its own output
directory. Repeating a command with the same protocol reuses finished episode
answers or judgments. An interruption during ingestion restarts that episode from
its first session. Each episode writes `agent.json` and `judge.json`. The former
includes memory snapshots, retrieved context and both phases' answers.

`summary.json` reports item accuracy and the six-task mean. Cas, Abs and Del
use paired real passes. ER, Agg and Tr use after-test passes. A full result has
100 cases and 694 scored items. Keep the smoke output separate. To stop the
experiment containers, run `docker compose -f experiments/meme32k/baselines/compose.yaml down`.

## Single-case verification

On 2026-11-20 each system completed case `pl_001` from fresh memory, including
24 sessions, five before answers, seven after answers and ten GPT-4o judgments.
These are operational smoke results for one personal-life episode.

| System | Official passes | Elapsed, including judging |
| --- | ---: | ---: |
| MD-flat | 3/7 | 3m 09s |
| Mem0 | 1/7 | 5m 02s |
| Graphiti | 1/7 | 28m 47s |
| LLM-Wiki | 3/7 | 31m 38s |

The ContextHub reference scored 5/7 on this episode. The runs overlapped on one
machine. Checkpoint replay reproduced all four summaries offline. Separate local
checks verified per-episode Mem0 history files.

## OpenLux memory model and remaining episodes

Use `--memory-provider openlux` to route internal generation to OpenLux
`deepseek-v4.1-flash` with low reasoning effort. This route uses `OPENLUX_API_KEY`.
Mem0 and Graphiti additionally use `OPENAI_API_KEY` for their native embeddings.
The separate answer and judge roles use their existing OpenLux models.
Each manifest identifies the selected provider, endpoint, model, episode IDs
and script hashes. Each episode writes its reconciled token and question reports
after scoring.

For a 99-episode follow-up, use the smoke-run command above with
`--all --exclude-case pl_001 --memory-provider openlux` and a fresh output root.
Report this cohort separately when combining it with a previously scored episode
that used the direct DeepSeek endpoint.

## Per-request token accounting

The launcher records each outbound SDK send, including embeddings, before the SDK parses
the response. Each system and case has its own `usage/` directory. Agent and judge
checkpoints identify the runs used for the official result with `usage_run_id`. Restarted
runs retain earlier attempts there. A run's `started.jsonl`, `finished.jsonl` and
`operations.jsonl` link through send and logical call IDs. Each finished row links to the
request JSON and raw provider response in `wire/`. Request headers and API keys are excluded.

After a live run, reconcile its saved outputs offline, for example:

```bash
python3 experiments/meme32k/baselines/report_usage.py outputs/meme32k-baselines-smoke/*/pl_001
```

The report creates three files inside each case directory.

| File | Contents |
| --- | --- |
| `execution-attempts.jsonl` | One row per send, including HTTP and transport errors, elapsed time, requested and returned model, request/response IDs when supplied, original wire path, selected run and acceptance. |
| `question-results.json` | Before/after question ID, task, gold, retrieved context, answer, elapsed answer time, judge reason, official item result and token counts by stage, model and attempt kind. Local ER checks use no API tokens. The official scorer skips the before ER question. A separate field records its local diagnostic. |
| `usage-summary.json` | All sends, selected and unused runs, accepted sends, first sends and retries, stage/model totals, per-session usage, and separate shared and question totals. |

`attempt_kind` distinguishes the first send, SDK transport/HTTP retries, and
application retries by Graphiti or the official judge. A successful retry can be the
accepted send. Consecutive file-tool turns perform distinct work and count as first
sends. The offline report separately flags turns that received an explicit tool error,
such as invalid arguments or a missing file. Those sends are already included in the totals.
`accepted` means the SDK, or the enclosing Graphiti generation or judge check,
returned that send's result. Correctness is recorded separately. Interrupted calls
can have unknown acceptance or usage. Provider-reported cached input and reasoning
are subsets of input and output respectively. Each subtotal includes missing-field
counts. An embedding response may report input and total only. Unknown usage stays
unknown. The report does not estimate the tokens of a failed send.

A shared ingest call carries a session index and source session ID. Wiki compilation
is shared by the questions in its phase. The Wiki's native combined retrieval and
answer uses `retrieve_answer`. For the other systems, query embeddings, model-assisted
retrieval and the final answer have separate stages when applicable. The agent
checkpoint retains session memory snapshots, including the two test boundaries.


## Official DeepSeek 99-episode follow-up

Use `batch.py` to run the four baselines on the same 99 cases with the direct
DeepSeek API. The official model ID is `deepseek-flash` and currently serves
V4.1 Flash 1017. Graphiti uses its native Responses API schema. Supply the root
of an already verified metered `pl_001` run through `--prior`. The batch reports
the 99 fresh episodes separately and includes a 100-case summary when a cohort
is verified. An optional `--index` registers each finished 100-case result.

```bash
outputs/meme32k-envs/files/bin/python -u experiments/meme32k/baselines/batch.py \
  --data path/to/meme_filler32k.json --meme outputs/meme32k-upstream \
  --envs outputs/meme32k-envs --providers model_providers.local.json \
  --prior outputs/meme32k-baselines-pl001-metered-r1 \
  --output outputs/meme32k-baselines-deepseek-99
```

The batch writes `report.md` and `progress.json` after each case. Each worker has
its own episode directory. Optional extra Graphiti workers need separate Compose
projects with healthy Neo4j instances. Graphiti's native reset deletes the data
of its instance. Workers in other baselines can run concurrently with
`--workers`; Mem0 creates a fresh collection for each agent.

The wire archive saves the request before the send and saves the receipt
atomically before the completion event. Session snapshots, answers and
judgments are appended to each attempt's `checkpoints.jsonl` as they arrive.
Repeat the same command to reuse completed episode or judge checkpoints.
If an episode's memory construction was interrupted, the next attempt builds
fresh memory and retains the earlier snapshots, responses and usage by attempt.
A started send without a saved provider receipt has unknown usage.
