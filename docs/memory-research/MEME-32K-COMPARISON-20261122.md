# MEME-32k accuracy, token usage, and API cost comparison

This is the historical November 22 comparison, using the answer/judge protocols below. Later Luna and k60 results are recorded in the [experiment index](MEME-32K-EXPERIMENTS.md) and should not be substituted into these rows. Links into `outputs/` identify local artifacts, which are not included in a fresh clone.

ContextHub scored **65.82%** on the six-task mean and passed **448/694** items. MD-flat led the four local DeepSeek baselines at **49.11%**. The largest gap between ContextHub and MD-flat was in Tracking (Tr), at **81% versus 31%**. Their Cascade (Cas) scores were **65.24% versus 31.71%**. LLM-Wiki led in Aggregation (Agg) and Absence (Abs).

ContextHub used **58.45 million** known API tokens and had an estimated API cost of **$10.75** for the 100 scored episodes, including judging. Jev contributed **46.8%** of the known tokens and **9.5%** of the estimate. MD-flat and Mem0 cost less. Graphiti and LLM-Wiki each cost more than three times as much. [ContextHub report](../../outputs/meme32k-repair-full-20261105-r2/report.txt) · [Local baseline report](../../outputs/meme32k-baselines-deepseek-99-20261121-r1/report.md)

## Dataset and runs

- The five local results use the same released MEME-32k dataset, with 50 personal-life episodes, 50 software-project episodes, 2,143 sessions, 494 pretest answers and 694 posttest answers per system. The input file `meme_filler32k.json` has SHA-256 `a88d28374a002b3e5b1683fb7201d06a1ce739d2ebf94c971c37bb65cf6ebdd3`. [Dataset release](https://huggingface.co/datasets/meme-benchmark/MEME/blob/main/meme_filler32k.json) · [Baseline configuration](../../experiments/meme32k/baselines/README.md)
- **ContextHub.** The repaired run started on November 5 and was verified on November 6, 2026, Hong Kong time (UTC+8). It uses the selected 100 case histories. The two ER pretest completions in `pl_006` and `pl_012` reused the original answer inputs. DeepSeek's official `deepseek-flash` (DeepSeek V4.1 Flash 1017, low reasoning effort) ran extraction and maintenance. TypeSafe `jev-1.13.0` served structured decisions and context selection. Alibaba Cloud `qwen3.7-text-embedding` supplied embeddings and OpenLux GPT-4.1-mini generated answers. [ContextHub protocol and recovery](../../outputs/meme32k-repair-full-20261105-r2/report.txt)
- **Local baselines.** Each result combines the metered `pl_001` from November 20 with 99 fresh episodes run November 21–22, 2026, Hong Kong time. All 100 use the official DeepSeek Flash endpoint for internal generation, with low reasoning effort. MD-flat, Mem0 and Graphiti use OpenLux GPT-4.1-mini for final answers. Mem0 and Graphiti use OpenAI `text-embedding-3-small`. LLM-Wiki uses DeepSeek for its combined retrieval and answer loop and uses the MEME file-tool runner for Wiki work. Graphiti uses its native structured Responses API. Recovery replayed the unfinished Graphiti `pl_008` with the same protocol and reconciled `pl_010` offline from saved answers and judgments. [Metered first episode](../../outputs/meme32k-baselines-pl001-metered-r1/report.md) · [Verified 100-episode aggregates](../../outputs/meme32k-baselines-deepseek-99-20261121-r1/progress.json) · [Baseline source and package pins](../../experiments/meme32k/baselines/README.md)
- **Published baselines.** The four paper rows use MEME v2 Table 2 for accuracy and Table 5 for token use. The paper configuration uses GPT-4.1-mini for memory operations and answering. The MD-flat Cascade score is 5% in v2 and 6% in v1. The local results reflect the pinned adapters and providers described above, including the Wiki tool runtime. The differences from the paper therefore reflect complete system configurations. [MEME v2 Table 2](https://arxiv.org/html/2605.12477v2#S4.T2) · [MEME v2 Table 5](https://arxiv.org/html/2605.12477v2#A1.T5) · [MEME v1 Table 2](https://arxiv.org/html/2605.12477v1#S4.T2)

## Scoring

- Cascade (Cas), Deletion (Del) and Absence (Abs) receive credit when both the paired pretest and posttest pass. This is the official real-pass criterion.
- Exact Recall (ER), Aggregation (Agg) and Tracking (Tr) use posttest verdicts. Agg requires all target values for a pass. Tr evaluates the complete ordered history.
- The local scored runs use OpenLux GPT-4o for semantic judgments. Their official ER score uses a deterministic substring match after case and whitespace normalization. Pretest ER checks do not contribute to the official score.
- The six-task mean weights each task's accuracy equally. Item accuracy pools all 694 scored items. Local cells show the passed count and denominator. The paper rows retain the published precision.

| System | Cas | Del | ER | Abs | Agg | Tr | Six-task mean | Item accuracy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **ContextHub** | 107/164 (65.24%) | 70/100 (70%) | 98/100 (98%) | 49/130 (37.69%) | 43/100 (43%) | 81/100 (81%) | **65.82%** | **448/694 (64.55%)** |
| MD-flat · local DeepSeek | 52/164 (31.71%) | 69/100 (69%) | 92/100 (92%) | 22/130 (16.92%) | 54/100 (54%) | 31/100 (31%) | 49.11% | 320/694 (46.11%) |
| MD-flat · paper | 5% | 25% | 94% | 5% | 45% | 77% | 42% | Unreported |
| Mem0 · local DeepSeek | 6/164 (3.66%) | 12/100 (12%) | 87/100 (87%) | 1/130 (0.77%) | 31/100 (31%) | 49/100 (49%) | 30.57% | 186/694 (26.80%) |
| Mem0 · paper | 3% | 21% | 67% | 0% | 35% | 43% | 28% | Unreported |
| Graphiti · local DeepSeek | 3/164 (1.83%) | 3/100 (3%) | 8/100 (8%) | 3/130 (2.31%) | 2/100 (2%) | 7/100 (7%) | 4.02% | 26/694 (3.75%) |
| Graphiti · paper | 2% | 9% | 3% | 1% | 1% | 4% | 3% | Unreported |
| LLM-Wiki · local DeepSeek | 6/164 (3.66%) | 35/100 (35%) | 76/100 (76%) | 53/130 (40.77%) | 64/100 (64%) | 43/100 (43%) | 43.74% | 277/694 (39.91%) |
| LLM-Wiki · paper | 1% | 3% | 11% | 2% | 18% | 27% | 10% | Unreported |

The ContextHub score source also contains pretest and posttest pairing diagnostics. [Local baseline aggregates](../../outputs/meme32k-baselines-deepseek-99-20261121-r1/progress.json) · [ContextHub case and task scores](../../outputs/meme32k-repair-full-20261105-r2/report.txt) · [Published scoring protocol](https://arxiv.org/html/2605.12477v2#S4)

## Token usage by stage

Values are **thousands of tokens per episode**, averaged over 100 episodes. Paired cells show **input / output**. Embedding columns show input only. Dashes indicate stages with no separate call. “Unreported” indicates usage absent from the paper's tables.

| System | Memory construction and maintenance | Memory embedding input | Retrieval and selection | Question embedding input | Answer generation | Judge | Known total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **ContextHub** | 354.34 / 157.57 | 14.41 | 48.16 / 4.54 | 0.29 | 2.68 / 0.22 | 1.99 / 0.31 | **584.51** |
| MD-flat · local DeepSeek | 184.50 / 10.01 | — | 27.04 / 2.22 | — | 2.03 / 0.26 | 2.04 / 0.31 | 228.41 |
| MD-flat · paper | 89.20 / 4.99 | — | 25.21 / 0.76 | — | 1.53 / 0.35 | Unreported | Unreported |
| Mem0 · local DeepSeek | 235.77 / 23.44 | 40.39 | — | 0.09 | 11.56 / 0.23 | 2.01 / 0.31 | 313.80 |
| Mem0 · paper | 223.52 / 8.70 | Unreported | — | Unreported | 11.45 / 0.41 | Unreported | Unreported |
| Graphiti · local DeepSeek | 1,667.82 / 286.29 | 26.25 | — | 0.09 | 2.98 / 0.11 | 1.97 / 0.32 | 1,985.83 |
| Graphiti · paper | 1,297.46 / 22.15 | Unreported | — | Unreported | 3.87 / 0.24 | Unreported | Unreported |
| LLM-Wiki · local DeepSeek | 16,318.44 / 217.58 | — | 1,458.20 / 7.81 | — | Included in retrieval | 6.98 / 0.36 | 18,009.37 |
| LLM-Wiki · paper | 2,660.56 / 67.49 | — | 531.56 / 2.25 | — | Included in retrieval | Unreported | Unreported |

- **Stage mapping.** Construction includes shared ingestion, extraction and maintenance, including Wiki compilation. ContextHub's Jev memory decisions are counted in construction, and its Jev answer-context selection is counted in retrieval. Embedding calls associated with a pretest or posttest question count as question embeddings. Indexing, topic embeddings, and maintenance queries count as memory embeddings. Both LLM-Wiki rows report the combined query under retrieval. Paper Table 5 covers ingestion, LLM retrieval and answer generation, with embeddings and judging outside the reported token scope. [ContextHub usage by provider and stage](../../outputs/meme32k-repair-full-20261105-r2/analysis/usage-by-provider-model-stage.json) · [Paper Table 5](https://arxiv.org/html/2605.12477v2#A1.T5)
- **Attempt scope.** Local table values cover the trajectories used for scoring and any provider-reported usage from retries or failed calls within those trajectories. ContextHub's two replacement ER answer calls are included once. Unused full attempts account for a further 2,311,478 known tokens for ContextHub, 0 for MD-flat, 80,228 for Mem0, 8,877,496 for Graphiti, and 18,973,486 for LLM-Wiki. [ContextHub request accounting](../../outputs/meme32k-repair-full-20261105-r2/report.txt) · [Baseline attempt summaries and ledgers](../../outputs/meme32k-baselines-deepseek-99-20261121-r1/report.md)
- **Units.** Each service reports tokens using its own tokenizer. Cached input is part of total input. Reasoning is part of total output. Totals use unrounded reported counts, and usage without a provider receipt remains unknown.

## Estimated API charges

Amounts are **USD for the 100 episodes**. All token columns use **millions of known tokens**. The main scope matches the token table. The last column adds the estimated cost of unused full attempts from those experiments.

| System | All API tokens | DeepSeek tokens | DeepSeek cached input / uncached input / output | DeepSeek | Jev | Embeddings | Answer and judge (OpenLux) | API total | With unused attempts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **ContextHub** | **58.45** | **29.10** | 7.13 / 8.76 / 13.21 | $9.582 | $1.023 | $0.103 | $0.042 | **$10.75** | **$11.18** |
| MD-flat | 22.84 | 22.38 | 12.74 / 8.41 / 1.22 | $2.034 | — | — | $0.042 | $2.08 | $2.08 |
| Mem0 | 31.38 | 25.92 | 17.40 / 6.17 / 2.34 | $2.384 | — | $0.081 | $0.058 | $2.52 | $2.53 |
| Graphiti | 198.58 | 195.41 | 57.61 / 109.17 / 28.63 | $33.726 | — | $0.053 | $0.042 | $33.82 | $35.22 |
| LLM-Wiki | 1,800.94 | 1,800.20 | 1,656.71 / 120.95 / 22.54 | $36.636 | — | — | $0.093 | $36.73 | $37.19 |

### Rates and calculation

- **DeepSeek Flash.** For each request, multiply cached input, uncached input and output by their respective rates at the recorded request start. Rates per million tokens are **$0.003 / $0.15 / $0.60** off-peak and **$0.006 / $0.30 / $1.20** at peak. Peak is 09:00–12:00 and 14:00–18:00 Hong Kong time on weekdays, excluding Chinese public holidays. All four local baseline runs were off-peak. ContextHub crossed a peak window. Applying the off-peak rate throughout would give ContextHub **$9.26** in DeepSeek charges. [DeepSeek pricing](https://api-docs.deepseek.com/quick_start/pricing/) · [ContextHub historical pricing check](../../outputs/meme32k-repair-full-20261105-r2/analysis/pricing-recheck-20261106.json) · [ContextHub estimates by attempt](../../outputs/meme32k-repair-full-20261105-r2/analysis/deepseek-estimate.json)
- **TypeSafe Jev.** The rate is **$0.042 per million input tokens** with free output. The selected ContextHub trajectories used exactly **24,353,914 input** and **3,003,108 output** Jev tokens, for **$1.022864** at list price. [TypeSafe pricing](https://help.typesafe.ai/articles/5187202169-how-much-does-jev-cost)
- **Embeddings.** Alibaba Cloud's international `qwen3.7-text-embedding` rate is **$0.07 per million input tokens**. OpenAI's `text-embedding-3-small` rate is **$0.02 per million input tokens**. [Alibaba Cloud pricing](https://www.alibabacloud.com/help/en/model-studio/text-embedding-synchronous-api) · [OpenAI pricing](https://developers.openai.com/api/docs/models/text-embedding-3-small)
- **OpenLux.** The November 21, 2026 UTC public price snapshot supplies the lowest listed group rates as a common estimate. The input/output rates per million are **$0.0176 / $0.0704** for GPT-4.1-mini and **$0.11 / $0.44** for GPT-4o. Saved replies provide usage counts, so account-specific charges remain unverified. LLM-Wiki's generation is included in its DeepSeek column. [OpenLux pricing](https://www.openlux.ai/pricing)

The estimates cover known API usage at the listed rates before account-specific credits, discounts, taxes or infrastructure costs. Totals use unrounded subtotals. The known-use accounting leaves **79, 13, 21, 744 and 54** requests with missing total-token counts in the selected trajectories for ContextHub, MD-flat, Mem0, Graphiti and LLM-Wiki, respectively. With unused trajectories included, those counts are **81, 13, 25, 841 and 64**, respectively.

The paper reports nominal per-episode LLM costs of $0.056 for MD-flat, $0.109 for Mem0, $0.556 for Graphiti and $1.388 for LLM-Wiki. Those figures use the paper's GPT-4.1-mini rates and cover the reported ingestion, retrieval and answer stages. The local API totals also cover embeddings and judging where used. [Paper Table 5](https://arxiv.org/html/2605.12477v2#A1.T5)

## Audit artifacts

- ContextHub's [selected case list](../../outputs/meme32k-repair-full-20261105-r2/case-results.json), [per-question scores](../../outputs/meme32k-repair-full-20261105-r2/analysis/question-results.json) and [provider-stage accounting](../../outputs/meme32k-repair-full-20261105-r2/analysis/usage-by-provider-model-stage.json) identify the trajectories, score fields and two saved-input completions.
- The baseline [run report](../../outputs/meme32k-baselines-deepseek-99-20261121-r1/report.md) links per-case question results, usage summaries and individual requests. Their ledgers identify the stage, model, first call, SDK retry, application retry, selected trajectory and unused trajectory. The earlier [`pl_001` ledgers](../../outputs/meme32k-baselines-pl001-metered-r1/report.md) supply one episode for each system.
- The repository contains the [baseline launcher and accounting instructions](../../experiments/meme32k/baselines/README.md). The experiment links above resolve in a workspace with the local `outputs/` archives. The tables in this report are self-contained.
