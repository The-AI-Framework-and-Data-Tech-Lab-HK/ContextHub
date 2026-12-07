# MEME-32k retained result

`meme32k-k60-full100-20261130-r1` scored **538/694 (77.52%)**, with a **77.29% six-task mean**. This is the selected result published with this version.

## Scope and scoring

All 100 cases are complete: **32 reused k60 cases and 68 fresh end-to-end cases**. The result covers 2,143 sessions, 494 pretest answers and 694 posttest answers. It is a composite result, not a fresh 100-case run or an untouched holdout.

Cas, Abs and Del require both pretest and posttest success. ER, Agg and Tr use posttest success. Item accuracy pools all 694 items; the six-task mean weights the six task accuracies equally.

| Task | Passed / total | Accuracy |
| --- | ---: | ---: |
| Cascade (Cas) | 137/164 | 83.54% |
| Absence (Abs) | 90/130 | 69.23% |
| Deletion (Del) | 73/100 | 73.00% |
| Exact Recall (ER) | 96/100 | 96.00% |
| Aggregation (Agg) | 65/100 | 65.00% |
| Tracking (Tr) | 77/100 | 77.00% |

## Configuration

- Memory extraction and maintenance: DeepSeek `deepseek-flash`, low reasoning, with temperature and the token limit omitted from those requests. Split extraction is enabled. Candidate screening, P1 binding and P2 intent decisions use TypeSafe `jev-1.13.0`; the P1 threshold is 0.5.
- Embeddings: Aliyun `qwen3.7-text-embedding`, 1,536 dimensions.
- Answer/policy/history retrieval: text and vector candidate limits of 60; Jev selection retains at most 15 items with usefulness at least 0.5.
- Primary answers and judgments: OpenAI `gpt-6-luna` through the Responses API, with reasoning `none` for answers and `low` for judgments, an 8,192-token output ceiling, omitted temperature and evaluation concurrency of 4.
- Primary evaluation uses each trajectory's saved context without another retrieval pass. Live Chat diagnostics are excluded from the primary scores.

The 68 fresh cases ran from **2026-11-30 22:50:08 to 2026-12-01 01:48:32** in Hong Kong time (UTC+8), taking approximately **2 h 58 min 23 s**. The 32 reused cases were completed on November 30; that earlier work is outside this duration.

## Source and evidence

Frozen source commit: `79f108b7e167e7a8f5d520cbea8698f5df853447`.

The pinned inputs are identified by their SHA-256 hashes:

| Input | SHA-256 |
| --- | --- |
| MEME `meme_filler32k.json` | `a88d28374a002b3e5b1683fb7201d06a1ce739d2ebf94c971c37bb65cf6ebdd3` |
| Official `judge.py` | `4d19e4a8acc4f3143ace3b5933aeeb92a91e019d57cd0bba42c3bcba7c91a218` |

The official scorer source is pinned to commit `0271ad85389a963cbc4892a36391f868ba4d18d1`. The [checkpoint in Git history](https://github.com/heathersherry/ContextHub/tree/79f108b7e167e7a8f5d520cbea8698f5df853447/docs/memory-research/checkpoints/meme32k-k60-full100-20261130-r1) contains the metadata and source-file hashes.

Raw reports, case/question results and usage records remain local under `outputs/meme32k-k60-full100-20261130-r1/`. The [research guide](README.md#local-experiment-records) links to the historical index and comparisons.

The [runner guide](../../experiments/meme32k/README.md) documents the tracked batch entry point and its different evaluation configuration. Exact replay of this result additionally requires the archived k60 launcher and Luna Responses evaluator. Later source cleanup is not a new benchmark measurement, and hosted model variation can affect future runs.
