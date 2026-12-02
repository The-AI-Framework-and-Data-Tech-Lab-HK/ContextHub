# MEME-32k retained result

`meme32k-k60-full100-20261130-r1` scored **538/694 (77.52%)**, with a
**77.29% six-task mean**. This is the selected result published with this version.

## Scope and scoring

All 100 cases are complete: **32 reused k60 cases and 68 fresh end-to-end cases**.
The result covers 2,143 sessions, 494 pretest answers and 694 posttest answers.
It is a composite result, not a fresh 100-case run or an untouched holdout.

Cas, Abs and Del require both pretest and posttest success. ER, Agg and Tr use
posttest success. Item accuracy pools all 694 items; the six-task mean weights
the six task accuracies equally.

| Task | Passed / total | Accuracy |
| --- | ---: | ---: |
| Cascade (Cas) | 137/164 | 83.54% |
| Absence (Abs) | 90/130 | 69.23% |
| Deletion (Del) | 73/100 | 73.00% |
| Exact Recall (ER) | 96/100 | 96.00% |
| Aggregation (Agg) | 65/100 | 65.00% |
| Tracking (Tr) | 77/100 | 77.00% |

## Configuration

- Memory extraction and maintenance: DeepSeek `deepseek-flash`, low reasoning,
  with split extraction and TypeSafe `jev-1.13.0` decisions.
- Embeddings: Aliyun `qwen3.7-text-embedding`, 1,536 dimensions.
- Answer/policy/history retrieval: text and vector candidate limits of 60;
  Jev selection retains at most 15 items with usefulness at least 0.5.
- Primary answers and judgments: OpenAI `gpt-6-luna` through the Responses API,
  with reasoning `none` for answers and `low` for judgments, an 8,192-token output
  ceiling, omitted temperature and evaluation concurrency of 4.
- Primary evaluation uses each trajectory's saved context without another
  retrieval pass. Live Chat diagnostics are excluded from the primary scores.

The 68 fresh cases ran from **2026-11-30 22:50:08 to 2026-12-01 01:48:32**
in Hong Kong time (UTC+8), taking approximately **2 h 58 min 23 s**. The 32 reused
cases were completed on November 30; that earlier work is outside this duration.

## Source and evidence

Frozen source commit: `79f108b7e167e7a8f5d520cbea8698f5df853447`.
The [checkpoint record](checkpoints/meme32k-k60-full100-20261130-r1/checkpoint.json)
contains task counts, cohort breakdowns, configuration, input hashes and artifact
hashes. Its [source manifest](checkpoints/meme32k-k60-full100-20261130-r1/source-sha256.json)
identifies the original 286-file checkpoint, including files subsequently archived
locally. It is not a file list for the current checkout.

Raw reports, case/question results and usage records remain local under
`outputs/meme32k-k60-full100-20261130-r1/`; they are not included in a fresh clone.
Earlier experiment results and comparisons are also retained locally.

The [runner guide](../../experiments/meme32k/README.md) documents the tracked
batch entry point and its different evaluation configuration. Exact replay of
this result additionally requires the archived k60 launcher and Luna Responses
evaluator. Later source cleanup is not a new benchmark measurement, and hosted
model variation can affect future runs.
