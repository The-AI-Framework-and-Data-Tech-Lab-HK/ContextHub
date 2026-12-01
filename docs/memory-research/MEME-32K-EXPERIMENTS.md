# MEME-32k 100 例实验索引

Reproduction instructions and pinned historical source tags: [MEME-32k reproduction](../../experiments/meme32k/README.md). Adding this entry point is not a new 100-case experiment.

[MEME-32k comparison of ContextHub, four DeepSeek baselines, and the published results](MEME-32K-COMPARISON-20261122.md) covers task scores, token use by stage, and API cost estimates for the completed runs.

This index records completed 100-case MEME-32k experiments, including fresh full flows and saved-material answer/scoring replays. Other benchmark versions use separate indexes. Last updated: 2026-12-01. All precise times use Hong Kong time (UTC+8).

<!-- meme32k-luna-reanswer-full-20261127-r1 complete -->
<!-- meme32k-k60-full100-20261130-r1 complete -->
## Completed k60 full100 extension — 2026-12-01

**538/694 (77.52%), six-task mean 77.29%; all100 cases complete.** This result reuses the32 completed k60 cases (172/220) and adds68 fresh end-to-end cases (366/474). It is a complete composite benchmark result, not a fresh100 or an untouched100-case holdout.

**Code checkpoint, 2026-12-01.** The restored source is committed with a
[checkpoint record](checkpoints/meme32k-k60-full100-20261130-r1/checkpoint.json)
and the experiment's exact [286-file source manifest](checkpoints/meme32k-k60-full100-20261130-r1/source-sha256.json).
All manifest files matched the frozen experiment; restoration checks passed
489 tests, with 3 optional official recipes skipped. This checkpoint preserves
the historical result and is not a new benchmark run. The December 1
MemDerive-driven changes are excluded from this version.

**Configuration.** Exact frozen retained split-extraction/referent/context version, with text/vector candidate limits60 for answer/policy/history retrieval only; JEV threshold0.5 and final cap15 unchanged. Maintenance uses official DeepSeek Flash low; embeddings and JEV follow the retained protocol. Primary answers use Luna Responses none and judgments Luna Responses low, ceiling8192, temperature omitted. The archival runner's live Chat diagnostics are retained separately and never used to select the primary score. No new cost optimization or baseline repair is included.

**Actual time, Hong Kong (UTC+8).** Remaining68: 2026-11-30T22:50:08.568031+08:00 to 2026-12-01T01:48:31.941822+08:00; 2.973 hours. The32 reused cases were completed in the November30 small-sample study. Fresh maintenance concurrency12; primary evaluation concurrency4.

Cas/Abs/Del require paired real passes; ER/Agg/Tr use posttest passes. All694 official items remain included.

| Task | Passed / total | Accuracy |
| --- | ---: | ---: |
| Cas | 137/164 | 83.54% |
| Abs | 90/130 | 69.23% |
| Del | 73/100 | 73.00% |
| ER | 96/100 | 96.00% |
| Agg | 65/100 | 65.00% |
| Tr | 77/100 | 77.00% |

**Historical comparison.** The November27 Luna result was476/694; this version gains 115 items and loses 53, net +62. Multiple retained changes, new memory trajectories, and generation/judge variation prevent treating this as a single-variable ablation.

**Cost.** Known-use operational API estimate at common off-peak rates: $12.958397 for the combined100, excluding judges, diagnostic Chat calls, and recovery overhead. Including the primary judge: $12.999967. Incremental68 execution including diagnostics/recovery: $8.991287. Missing usage remains unpriced; these are estimates rather than verified invoices.

**Verification.** Frozen code/dependencies, all100 score reassemblies, identical historical question/gold metadata, and unchanged reused32 score hashes passed. Scope:2143 sessions,494 pretest answers,694 posttest answers. See the report for retry/usage details and limitations.

[Report](../../outputs/meme32k-k60-full100-20261130-r1/report.txt) · [Scores and budgets](../../outputs/meme32k-k60-full100-20261130-r1/summary.json) · [Case results](../../outputs/meme32k-k60-full100-20261130-r1/case-results.json) · [Question results](../../outputs/meme32k-k60-full100-20261130-r1/question-results.json) · [Verification](../../outputs/meme32k-k60-full100-20261130-r1/verification.json)

## Completed saved-material GPT-6 Luna replay — 2026-11-27

**All five systems completed and verified 100/100 MEME-32k cases.** This replay reuses the existing DeepSeek memory materials, including all four previously validated pilots (`pl_001`, `pl_002`, `sw_001`, `sw_002`), and newly completes the other 96 cases per system. Each system has 494 pretest answers, 694 posttest answers and 694 official scored items. The four pilots are counted once in the full result; their standalone small-sample experiment is not separately registered here.

**Configuration and reuse.** New answers use official OpenAI `gpt-6-luna` with reasoning `none`; both old and new answers are independently scored by official OpenAI `gpt-6-luna` with reasoning `low`, through the Responses API. Concurrency is 4, the output cap is 8,192 and temperature is omitted. Exact saved answer prompts, retrieved materials and phase-specific Wiki snapshots are retained. No ingestion, memory maintenance, embedding or JEV calls are repeated. Wiki reruns its native read-only retrieval/answer loop; the other four systems rerun only their separate answer stage. Historical answers came from `gpt-4.1-mini` for ContextHub, MD-Flat, Mem0 and Graphiti, and `deepseek-flash` for Wiki. Saved GPT-4o scores are preserved. The API/provider and output-budget changes (previously 500 tokens for separate answers and 4,096 per Wiki turn) make this a migration experiment, not a pure model-name ablation.

**Actual time, Hong Kong (UTC+8).** Follow-up: **2026-11-27 13:30:17–15:15:58**, **105m 40.63s** including interruption/recovery; active driver time **103m 37.41s**. Reused pilots: **11:58:20–12:03:18**, **4m 58.17s**. Combined active pilot-plus-follow-up time is **108m 35.58s**, excluding the idle gap between cohorts.

All score counts below use the same 694-item denominator. Cas/Del/Abs require paired `real` passes; ER/Agg/Tr use posttest passes. The six-task mean weights the six task accuracies equally.

| System (100/100 cases each) | Old answer / saved GPT-4o | Old answer / Luna | New answer / Luna | New item accuracy | New six-task mean | Combined replay cost, USD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ContextHub | 448/694 | 454/694 | **476/694** | 68.59% | 70.40% | $0.125069 |
| MD-Flat | 320/694 | 333/694 | **354/694** | 51.01% | 55.30% | $0.123779 |
| Mem0 | 186/694 | 182/694 | **203/694** | 29.25% | 32.76% | $0.223081 |
| Graphiti | 26/694 | 24/694 | **24/694** | 3.46% | 3.69% | $0.119341 |
| LLM-Wiki | 277/694 | 317/694 | **283/694** | 40.78% | 44.27% | $15.195519 |

**Answer changes under the common Luna judge.** ContextHub gains 22 items (46 gains, 24 losses), MD-Flat gains 21 (50/29), Mem0 gains 21 (38/17), Graphiti is unchanged (8/8), and Wiki loses 34 (22/56). ContextHub aggregation rises 44→60/100, including 14 software-project gains, while cascade items fall 107→103/164. MD-Flat aggregation rises 54→78 but cascade items fall 52→38. Wiki loses 19 Abs, 10 Agg, 8 ER and 8 Tr items, offset by 9 Del and 2 Cas gains; the ER losses use deterministic matching. Wiki invokes file tools for 2/1,188 questions (5 tool calls), so its intervention includes changed retrieval behavior as well as answering.

**Judge differences.** On unchanged old answers, 164/4,940 semantic judgments differ from saved GPT-4o (**96.68% agreement**), changing 149 official items after pair assembly. Judge-only net changes are ContextHub +6, MD-Flat +13, Mem0 −4, Graphiti −2 and Wiki +40. Ten of 2,191 exactly identical old/new non-ER answer pairs receive different Luna verdicts, affecting nine official items. The offline review covers 28 selected historical-judge disagreements and all ten identical-answer flips; it identifies both clear GPT-4o mistakes and unresolved Luna/rubric boundaries (qualifiers, date formats, approximate values and deletion responses). No recorded score is manually replaced. Judge agreement is not judge accuracy, and score differences are not all attributable to better answers.

**Usage and estimated cost.** Incremental follow-up **$15.145210**, reused pilots **$0.641580**, combined **$15.786790**. Wiki accounts for $15.195519. There are 15,827 outbound attempts: 15,825 completed responses and two HTTP 503 failures, with no terminal failed case. Known usage is 124,696,360 input and 720,025 output tokens, including 103,205 reasoning tokens within output. The two failed requests have no token usage, so their charges cannot be established from the receipts. Prices are estimates from published Standard rates, not a verified invoice; historical memory-construction costs are excluded.

**Recovery and verification.** A JSON 503 retried automatically. A plain-text 503 exposed a retry-classification bug and stopped the first driver after 475 completed system-cases. The classifier was repaired to honor the already declared HTTP 5xx retry policy; all successful responses were reused, with no prompt/model/scoring changes. Pre-recovery scripts, manifest, ledger, status and log are retained. Full offline verification reproduced all 5,940 answers and 1,000 old/new scored sets, checked all request inputs/model/efforts, reproduced all five Wiki tool results, verified 1,000 original answer/score files unchanged, and confirmed the 475 completed results were not modified. The MEME-32k dataset hash remains `a88d28374a002b3e5b1683fb7201d06a1ce739d2ebf94c971c37bb65cf6ebdd3`.

[Full report](../../outputs/meme32k-luna-reanswer-full-20261127-r1/report.txt) · [Scores, task breakdowns and usage](../../outputs/meme32k-luna-reanswer-full-20261127-r1/summary.json) · [All old/new answers and judgments](../../outputs/meme32k-luna-reanswer-full-20261127-r1/question-results.json) · [Verification](../../outputs/meme32k-luna-reanswer-full-20261127-r1/verification.json) · [Semantic review](../../outputs/meme32k-luna-reanswer-full-20261127-r1/semantic-review.json) · [Recovery record](../../outputs/meme32k-luna-reanswer-full-20261127-r1/recovery.json)


**October 23 answer-format result.** **B 方案把当前事实 JSON 换成原文逐条换行后，100 例总分为 432/694（62.25%），比此前 A 版多 1 题；Agg 为 32/100。历史题增加的 3 分全部来自输入未变的重跑差异，且出现精确复述和旧风格指令干扰的回归，暂不支持直接替换默认格式。成功请求的回答输入 token 减少 24.50%；重试缺失用量，不能直接当作账单降幅。**

## Completed OpenLux GPT-4.1-mini memory run — 2026-11-20

**230/694 (33.14%), six-task mean 34.31%.** All 100 cases completed with fresh ingestion, before/after answering and official scoring. The run used the frozen source and data from the November 5 repaired experiment. OpenLux `gpt-4.1-mini` replaced DeepSeek `deepseek-flash` (low) for extraction and LLM maintenance. JEV decisions and selection, embeddings, answer and judge settings followed the frozen reference. Cas/Abs/Del use paired `real_pass`. ER/Agg/Tr use posttest `u_pass`. Agg scored 31/100.

On the same 694 official items, the [DeepSeek reference](../../outputs/meme32k-repair-full-20261105-r2/report.txt) scored **448/694 (64.55%)**, with a six-task mean of **65.82%**. The OpenLux memory run lost **218 items (−31.41 percentage points)**. Category scores (DeepSeek → OpenLux) were ER 98/100 → 64/100, Agg 43/100 → 31/100, Tr 81/100 → 47/100, Del 70/100 → 18/100, Cas 107/164 → 50/164, and Abs 49/130 → 20/130.

The run took 12.29 hours from 2026-11-19 21:52:40–2026-11-20 10:10:04 Hong Kong (UTC+8), including 72 minutes of system sleep. The scheduled run completed 97 cases, third attempts completed `pl_022` and `sw_017`, and a fourth attempt completed `pl_035`. Recovery reused completed case checkpoints and used the same frozen pipeline for fresh attempts of missing cases. The verified scope was 2,143 sessions, 494 before answers and 694 after answers. [Report](../../outputs/meme32k-openlux-mini-20261119-r1/report.txt) · [Case results and aggregate](../../outputs/meme32k-openlux-mini-20261119-r1/summary.json).

## Completed repaired 100-case run with original-material answer completion — 2026-11-06

**Current result: 448/694 (64.55%); six-category equal-weight mean 65.82%. All 100 cases are complete.** The frozen repaired version freshly constructed all cases; 98 completed in the original full-flow stage, and `pl_006`/`pl_012` were completed by **reuse of original materials to complete answers**. This completion method is part of the result label, not a claim that all 100 finished in the original supervisor run. The earlier October conclusions above and the incomplete-run notices below are retained as historical records.

The original stage ran from **2026-11-05 18:28:15 to 2026-11-06 09:36:43 Hong Kong time** (15.141 hours). On explicit subsequent authorization, each missing case reused its **fixed attempt01** original failed pretest ER request exactly once: `pl_006 before:4` and `pl_012 before:3`, at **2026-11-06 10:13:26–10:13:30 Hong Kong time**. Both returned normally and passed the unchanged local ER check. The two calls took 4.290 seconds in total including local completion work; final driver verification ended at 10:13:33. No third full attempt, memory reconstruction, extraction, maintenance, embedding, retrieval or JEV selection was performed. No phases were spliced across fresh attempts. The wire payloads, prompt/input hashes, `gpt-4.1-mini`, temperature 0 and maximum 500 tokens were unchanged. All other original answers and all after-test verdicts were retained. The frozen official scorer reused saved verdicts and locally checked ER, requiring **zero additional GPT-4o requests**.

Verified scope: **100 cases, 2,143 sessions, 494 before answers, 694 after answers and 694 official items**. Cas/Abs/Del require paired `real_pass`; ER/Agg/Tr use after-test `u_pass`. Category scores are **ER 98/100, Agg 43/100, Tr 81/100, Del 70/100, Cas 107/164, Abs 49/130**. Personal life: **182/332 (54.82%)**; software projects: **266/362 (73.48%)**. There are 146 paired items with a correct pretest but failed posttest: Abs 72, Cas 47, Del 27. Per-item accuracy and six-category mean use different denominators.

The primary old baseline actually contains **99 cases/686 items**, with `pl_049` missing. On those exact 686 items, old **398/686 (58.02%)** becomes **445/686 (64.87%)**: **90 improvements, 43 regressions, net +47 items (+6.85 percentage points)**. Matched six-category means are 59.66% and 66.04%. The repaired `pl_049` contributes 3/8 outside that comparison. A/B A reused old memory; B rebuilt a selected small cohort; this experiment rebuilt all 100 and later completed two saved requests. These scopes are not pooled and the total difference is not attributed to one repair. Twenty semantic evidence reviews and all matched gains/losses are retained; unresolved individual causes and possible judge variability remain explicit. No analysis model calls were added.

Version: `codex/memory-research`, HEAD `532b6d022a2e9e3ecd1b07b0ff6439f6ee7ba3d3` plus the frozen working-copy changes. All **8,383 source-manifest files** matched the actual A/B frozen bytes; manifest SHA256 `fa6dfc3c40b03f8909d0590d516505537b2d2abb32aa0f6b247fa991b370a842`. The ER history route, associated-fact status in rule material and two extraction-instruction clarifications are included. No discussed rule relation/conclusion redesign, blanket rule removal, prompt/model tuning or scoring change was added. DeepSeek `deepseek-flash/low`, TypeSafe `jev-1.13.0` rule entry and answer selection, Aliyun `qwen3.7-text-embedding/1536`, OpenLux `gpt-4.1-mini` answers and `gpt-4o` official model judging remain fixed. Selection is single-round, threshold 0.5, maximum 15. Source, dependency, input, snapshot and original-attempt hashes were reverified after completion.

All **104 original construction attempts, 104 independent databases, 312 phase snapshots and 2,184 table exports** remain intact. Six historical full attempts failed on an unusable answer; two attempt01 trajectories are now reused with explicit answer overlays, leaving four unused trajectories. Original failed statuses and costs were not rewritten. The two added calls used **480 input + 84 output tokens**, no retries; total actual request attempts are now **72,454**. The known DeepSeek estimate remains **USD 9.974561067**, with 79 requests missing usage; the historical six-failure subtotal is USD 0.608349168 and is already included. Other provider fees and verified bills are unavailable; the extra OpenLux cost is unknown, not zero. Peak/off-peak timing assumptions and all service-specific usage are in the report. Global construction concurrency peaked at three and was reduced to two after timeouts. Before supplementation, latest related-chat state and actual processes were checked; a single shared slot was held for sequential calls and released after process exit. The related chat was notified and the temporary monitor remains deleted.

Final artifacts: [English report](../../outputs/meme32k-repair-full-20261105-r2/report.txt), [100-case summary](../../outputs/meme32k-repair-full-20261105-r2/summary.json), [per-question results](../../outputs/meme32k-repair-full-20261105-r2/analysis/question-results.json), [all matched gains/losses](../../outputs/meme32k-repair-full-20261105-r2/analysis/score-changes.json), [semantic review](../../outputs/meme32k-repair-full-20261105-r2/analysis/reviewed-evidence.json), [completion verification](../../outputs/meme32k-repair-full-20261105-r2/answer-completion-20261106-r1/verification.json), [full material index](../../outputs/meme32k-repair-full-20261105-r2/reusable-materials-index.json), [all-attempt index](../../outputs/meme32k-repair-full-20261105-r2/all-attempts-reusable-index.json), [usage by provider/model/stage](../../outputs/meme32k-repair-full-20261105-r2/analysis/usage-by-provider-model-stage.json), [reuse guide](../../outputs/meme32k-repair-full-20261105-r2/REUSE.txt), and [archived prior98 report](../../outputs/meme32k-repair-full-20261105-r2/history/delivery-98-20261106T020239Z/report.txt).

## Historical incomplete repaired full-run notice — 2026-11-06

**Resolved by the authorized original-request answer completion above.** The following notice records the original supervisor's terminal 98-case scope; its scores and execution history remain unchanged. See the archived prior98 delivery for that aggregate.

The repaired fresh-construction run [meme32k-repair-full-20261105-r2](../../outputs/meme32k-repair-full-20261105-r2/history/delivery-98-20261106T020239Z/report.txt) attempted all 100 locked cases from **2026-11-05 18:28:15 to 2026-11-06 09:36:43 Hong Kong time** (15.141 hours). **98 cases are complete and protocol-valid; `pl_006` and `pl_012` remain incomplete** after both permitted fresh attempts encountered OpenLux `gpt-4.1-mini` content filtering on a required exact-recall answer. This is not a completed 100-case/694-item result and is not added to the completed comparison table below. No phases were combined across attempts.

The valid scope is **2,095 sessions, 485 before answers and 681 after answers/official items**. Its subtotal is **440/681 (64.61%)**, with a **65.93% six-category equal-weight mean**: ER 96/98, Agg 42/98, Tr 79/98, Del 70/98, Cas 105/161, Abs 48/128. Cas/Abs/Del require paired `real_pass`; ER/Agg/Tr use after-test `u_pass`. Personal life: 174/319 (54.55%); software projects: 266/362 (73.48%). The missing two cases account for 48 sessions, 9 before answers and 13 official items; their incomplete attempts are excluded from these scores.

The main comparator `meme32k-full-20261103-r1` actually completed 99 cases/686 items and lacks `pl_049`. On the **97-case/673-item valid intersection**, the old result is **391/673 (58.10%)** and the repaired result is **437/673 (64.93%)**: 88 improvements, 42 regressions, net +46 items. Matched six-category means are 59.78% and 66.15%. The current `pl_049` result has no valid primary-baseline counterpart. A/B group A replayed saved states, group B rebuilt a selected small cohort, and this run freshly attempted all 100; their denominators and stages are not pooled, and the combined difference is not attributed to one repair.

Version: `codex/memory-research`, HEAD `532b6d022a2e9e3ecd1b07b0ff6439f6ee7ba3d3` plus frozen uncommitted changes. All 8,383 source-manifest files match the actual A/B frozen files byte for byte; manifest SHA256 `fa6dfc3c40b03f8909d0590d516505537b2d2abb32aa0f6b247fa991b370a842`. The version includes the ER history-routing repair, affected-fact status in rule materials, and the two implemented extraction-instruction clarifications. No later rule relation/conclusion redesign, blanket rule removal, prompt tuning, model change or official scoring change was added. JEV rule entry and answer selection were explicit, single-round, threshold 0.5, maximum 15. The four fixed pilots passed and count once.

All **104 attempts, 312 phase snapshots and 2,184 table exports** are preserved and verified, including six discarded attempts and their costs. Global active cases peaked at three, then concurrency was reduced to two following DeepSeek timeouts without interrupting active cases. All execution processes exited and the shared reservation was released. Known DeepSeek usage estimates USD 9.974561, including USD 0.608349 from discarded attempts; 79 requests lack usage, other providers' fees are unknown, and no verified bill is claimed. The run crossed a peak-price window and kept the same model/results.

See the [report](../../outputs/meme32k-repair-full-20261105-r2/history/delivery-98-20261106T020239Z/report.txt), [per-question results](../../outputs/meme32k-repair-full-20261105-r2/history/delivery-98-20261106T020239Z/analysis/question-results.json), [all matched gains/losses](../../outputs/meme32k-repair-full-20261105-r2/history/delivery-98-20261106T020239Z/analysis/score-changes.json), [semantic evidence review](../../outputs/meme32k-repair-full-20261105-r2/history/delivery-98-20261106T020239Z/analysis/reviewed-evidence.json), [all-attempt material index](../../outputs/meme32k-repair-full-20261105-r2/history/delivery-98-20261106T020239Z/all-attempts-reusable-index.json), [verification](../../outputs/meme32k-repair-full-20261105-r2/history/delivery-98-20261106T020239Z/artifact-verification.json), [provider/model/stage usage](../../outputs/meme32k-repair-full-20261105-r2/history/delivery-98-20261106T020239Z/analysis/usage-by-provider-model-stage.json), and [reuse guide](../../outputs/meme32k-repair-full-20261105-r2/history/delivery-98-20261106T020239Z/REUSE.txt). A completed 100-case entry remains pending valid resolution of `pl_006` and `pl_012` under an authorized protocol; update this index if that scope is later completed. Historical records below are preserved.

## Incomplete full-run notice — 2026-11-04

The frozen current-worktree run [meme32k-full-20261103-r1](../../outputs/meme32k-full-20261103-r1/report.txt) attempted all 100 locked cases from **2026-11-03 21:22:55 to 2026-11-04 11:15:42 Hong Kong time** (13.880 hours). **99 cases completed; `pl_049` remains incomplete** after both permitted attempts encountered `gpt-4.1-mini` provider content filtering on exact-recall answers. This is not a completed 100-case/694-item result and is not added to the completed comparison table below.

The valid 99-case subtotal is **398/686 (58.02%)**, with a **59.66% six-category equal-weight mean**. On exactly these same 99 cases the historical full-flow baseline is 432/686 (62.97%), macro 62.65%. Category counts: ER 89/99, Agg 44/99, Tr 76/99, Del 61/99, Cas 90/162, Abs 38/128. Cas/Abs/Del use paired `real_pass`; ER/Agg/Tr use after-test `u_pass`. Multiple extraction, maintenance, retrieval and prompt changes prevent attribution to the JEV selection policy alone.

Version: `codex/memory-research`, HEAD `532b6d022a2e9e3ecd1b07b0ff6439f6ee7ba3d3` plus frozen uncommitted changes; JEV selection policy SHA256 `288577cf4cdd8ffe0aced2c1f1d636cbdb7f1337e92a2ea3622aea29d4087559`. Fresh memory construction, ordered before/after answering and official scoring were attempted for every case. All 101 attempts, 303 phase snapshots, source mappings, vectors, candidates, raw calls and failures are preserved and verified. See the [reusable materials index](../../outputs/meme32k-full-20261103-r1/reusable-materials-index.json), [verification](../../outputs/meme32k-full-20261103-r1/artifact-verification.json), and [usage](../../outputs/meme32k-full-20261103-r1/analysis/usage.json). A completed 100-case entry remains pending a valid resolution of `pl_049`; no full score is claimed.

## 100 例实验对比

原始基线运行了完整流程；后续三次全量实验复用基线中每道题当时保存的材料，同时重答前测、后测并重新评分，没有重跑记忆整理、检索或向量模型。重答均使用 gpt-4.1-mini 回答、gpt-4o 评分，沿用 OpenLux，最多 4 个 case 并行。以下全量实验均已完成。

| 时间 | 实验内容与范围 | 总分 | 聚合题 Agg | 耗时与报告 |
| --- | --- | --- | --- | --- |
| 2026-11-19 21:52:40–2026-11-20 10:10:04 Hong Kong (UTC+8) | **OpenLux GPT-4.1-mini memory**, 100 fresh cases, JEV unchanged | **230/694 (33.14%), six-task mean 34.31%** | **31/100** | 12.29 h · [report](../../outputs/meme32k-openlux-mini-20261119-r1/report.txt) |
| 2026-11-05 18:28:15—2026-11-06 09:36:43; answer completion 11-06 10:13:26—10:13:30 (Hong Kong) | **Repaired frozen version, 100 cases**: 98 complete fresh flows plus two fixed attempt01 ER answers completed by reuse of original materials; no memory rebuild or prompt/model/scoring change during completion | **448/694, 64.55%**; six-category mean **65.82%** | **43/100** | Original stage 15.141 h; two-answer completion 4.290 s; [report](../../outputs/meme32k-repair-full-20261105-r2/report.txt) |
| 2026-10-23 16:45:35—17:09:31 | **B 原文逐条换行**：100 例；官方模板不变，当前事实去掉 JSON 外壳，事实原文、顺序不变；历史材料原样保留 | **432/694，62.25%** | **32/100**；值班、文档 0/25 | 23.92 分钟；[报告](../../outputs/answer-format-full100-20261023/report.txt) |
| 2026-10-23 14:37:38—14:56:41 | **纯官方模板**：100 例；把完整回答模板换成 MD-Flat 的 Unified answer prompt，移除附加指导 | **431/694，62.10%** | **30/100**；值班、文档 0/25 | 19.06 分钟；[报告](../../outputs/official-answer-replay-20261023/report.txt) |
| 2026-10-23 11:16:26—11:37:05 | **首版通用指导**：100 例；强调范围内答全、保留限定、不能拿相近事实代答 | **437/694，62.97%** | **32/100**；值班、文档 0/25 | 20.65 分钟；[报告](../../outputs/answer-guidance-replay-20261023/report.txt) |
| 2026-10-21—22，22 日汇总 | **原始完整流程基线**：100 例；DeepSeek low 维护，官方回答模板加原有指导 | **436/694，62.82%** | **28/100**；值班、文档 0/25 | [报告](../../outputs/deepseek-final100-20261022/report.txt)、[最终运行选择表](../../outputs/deepseek-final100-20261022/cases.json) |

重答实验的时间范围来自实际请求的开始、结束记录。三次全量重答均未同期再跑对照组，差异包含生成与评分波动，不能当作严格的单变量因果结论。值班、文档题还存在问句范围与标准答案范围的讨论；未覆盖 gold 不直接等同于已确认的系统故障。

### B 原文逐条换行的详细记录

| 任务 | A：官方模板 + JSON | B：官方模板 + 原文换行 | 变化 | 题数 |
| --- | --- | --- | --- | --- |
| ER 精确复述 | 99 | 97 | -2 | 100 |
| Agg 聚合 | 30 | 32 | +2 | 100 |
| Tr 历史追踪 | 66 | 69 | +3 | 100 |
| Del 删除 | 55 | 57 | +2 | 100 |
| Cas 级联更新 | 121 | 121 | 0 | 164 |
| Abs 失效后应答未知 | 60 | 56 | -4 | 130 |
| 逐题合计 | 431/694，62.10% | 432/694，62.25% | +1 题 | 694 |
| 六类等权平均 | 61.66% | 61.98% | +0.32 个百分点 | — |

- **改动和复用范围**：1,088 份当前事实输入去掉 JSON 外壳，以换行连接每条原文；100 份历史输入不变。不删无关材料、不改写或分组，原文内部换行保留。只有回答和评分调用，生产代码和提示词未改。见[方案说明](../../outputs/answer-format-full100-20261023/protocol.txt)、[运行配置](../../outputs/answer-format-full100-20261023/manifest.json)。
- **回答变化**：10 题由未通过变通过，9 题反向变化。Agg 实际补齐了 `pl_003` 的徒步俱乐部、`pl_044` 的跑步俱乐部、`sw_024` 的分支策略及默认分支；`pl_007` 则漏掉了跑步俱乐部。目标项覆盖 198→205/300。15 道值班题仍 0/15，10 道文档题仍 0/10；这些题的范围歧义须另行判断，不能只为覆盖标准答案修改系统。
- **不能算作格式收益的分差**：Tr 的 3 道升分题输入都未变。`pl_026`、`pl_032` 答案也逐字相同，仅 judge 改分；`sw_016` 同样输入下生成顺序发生变化。真正改了排版的 594 道后测按原评分合计 365→363，仅作诊断拆分，不替代官方总分。见[相同答案改分](../../outputs/answer-format-full100-20261023/same-answer-judge-changes.json)、[未改输入的分差](../../outputs/answer-format-full100-20261023/unchanged-input-score-changes.json)。
- **回归与评测疑点**：`sw_003`、`sw_031` 的完整日志在输入中，但回答少了整行；`sw_005` 新增 6 次额外人物点评，A 中没有。部分 Abs/Del 仍拿相近属性代答或生成无依据的值；judge 多次错误地把这些值称为“被删除的旧值”。`pl_012` 回答 apartment 有材料依据，但 gold 要求未知，需另查时间关系，不能直接认定回答胡编。既有 10 项数据冲突照常保留官方判分并单列。见[人工复核](../../outputs/answer-format-full100-20261023/manual-audit.txt)、[退步题](../../outputs/answer-format-full100-20261023/regressions.json)、[数据冲突](../../outputs/answer-format-full100-20261023/dataset-conflicts.json)。
- **耗时、调用与用量**：1,188 次回答、988 次模型评分全部成功，另有 200 道 ER 确定性匹配。3 次回答失败尝试和 10 次 judge 超时均经重试恢复，实际请求分别为 1,191 和 998 次；无最终失败。成功回答的输入 token 953,364→719,833，减少 24.50%；失败尝试缺少用量，不能直接换算完整账单。23.92 分钟，实际请求并发峰值 4。全部实际请求、原始响应和来源哈希核验通过，见[核验汇总](../../outputs/answer-format-full100-20261023/summary.json)。
- **结论**：B 减少了已知输入 token，但本轮没有证明整体质量更好；暂不将其写入默认回答流程。若继续研究，应围绕通用的条目和多行引文边界、事实与旧行为要求的区分开展受控对照，并检查全部题型回归。

### 此前纯官方模板（A）的详细记录

| 任务 | 原始基线 | 首版通用指导 | 纯官方模板 | 题数 |
| --- | --- | --- | --- | --- |
| ER 精确复述 | 99 | 99 | 99 | 100 |
| Agg 聚合 | 28 | 32 | 30 | 100 |
| Tr 历史追踪 | 70 | 68 | 66 | 100 |
| Del 删除 | 58 | 56 | 55 | 100 |
| Cas 级联更新 | 121 | 121 | 121 | 164 |
| Abs 失效后应答未知 | 60 | 61 | 60 | 130 |
| 逐题合计 | 436/694 | 437/694 | 431/694 | 694 |
| 六类等权平均 | 62.49% | 62.62% | 61.66% | — |

Cas、Abs、Del 必须前后测都正确；ER、Agg、Tr 按后测计分。逐题合计与六类等权平均是不同口径，不混用。已知评测数据冲突仍保留官方判分，另外列证据。

- **改了哪里**：[answer_guidance.txt](../../prompts/answer_guidance.txt) 保存完整官方模板；[runner.py](../../integrations/memebench/memory_research/runner.py) 只套用一次，避免重复包模板。实验时的[模板快照](../../outputs/official-answer-replay-20261023/answer_guidance.txt)与[独立代码差异](../../outputs/official-answer-replay-20261023/code-changes.diff)固定保存，今后代码改变也不影响追溯。
- **实际调用**：回答 1,188 次，评分 988 次，全部成功，无重试。ER 使用确定性匹配，不额外调用评分模型。核对确认只有回答和评分请求；原始材料、顺序与冻结来源文件未变。见[核验汇总](../../outputs/official-answer-replay-20261023/verified-summary.json)和[运行配置](../../outputs/official-answer-replay-20261023/manifest.json)。
- **观察到的未覆盖项**：15 道值班题全部未答手册，另有 12 道未答告警；10 道文档题仍只答主文档入口。相关事实已在回答输入中，但后续讨论指出问句与 gold 可能存在范围歧义，不能仅据此认定系统故障。Agg 目标项覆盖为 198/300，原始为 191/300、首版指导为 200/300，不能用部分覆盖代替整题通过率。
- **评分问题**：与两个历史版本对照，有 3 个不同阶段题出现答案相同但判分不同；相对首版指导是 2 题，一升一降。另有日期格式、评分理由不准确等问题，见[人工复核](../../outputs/official-answer-replay-20261023/manual-audit.txt)、[相同答案改分](../../outputs/official-answer-replay-20261023/same-answer-judge-changes.json)和[数据冲突](../../outputs/official-answer-replay-20261023/dataset-conflicts.json)。
- **结论与当前状态**：没有看到这次改动解决代表性聚合遗漏；不能把小幅升降全部归因于模板。按用户要求保留纯官方模板。它统一了与 MD-Flat 的回答提示词，双方的维护模型、材料、检索方式和供应商仍不一致，不能称为完整受控系统对比。

首版通用指导有 1 次回答过滤失败、3 次评分超时重试，详见该轮报告；本次纯官方模板全部调用成功。

## 后续如何登记

每完成一次 MEME-32k 全部 100 个 case 的实验，主动在上表新增一行，记录时间、改动内容、复用范围、得分、耗时和报告链接。原始运行或重答须明确区分，计分口径保持一致。小样本对照、局部探针和诊断分析不纳入此索引；原始报告各自保留。

这项登记要求已写入项目根目录的 [AGENTS.md](../../AGENTS.md)：完成实验时自动更新，并在交付结果时提醒用户索引已更新，无需用户再次提出。

<!-- meme32k-baselines-deepseek-99-20261121-r1/md-flat complete -->
## md-flat with official DeepSeek V4.1 Flash

Verified 100 MEME-32k episodes using the metered pl_001 and 99 fresh episodes. The follow-up ran 2026-11-21T00:07:53+08:00 through 2026-11-21T02:41:28+08:00 Hong Kong time (2.56 elapsed hours), including memory construction, before/after answers and judging. The fresh cohort scored 317/687. The combined result scored 320/694 (46.11%), with a six-task mean of 49.11%. Cas, Del and Abs use paired passes. [Report and request ledgers](../../outputs/meme32k-baselines-deepseek-99-20261121-r1/report.md).

<!-- meme32k-baselines-deepseek-99-20261121-r1/mem0 complete -->
## mem0 with official DeepSeek V4.1 Flash

Verified 100 MEME-32k episodes using the metered pl_001 and 99 fresh episodes. The follow-up ran 2026-11-21T00:07:53+08:00 through 2026-11-21T03:15:27+08:00 Hong Kong time (3.13 elapsed hours), including memory construction, before/after answers and judging. The fresh cohort scored 185/687. The combined result scored 186/694 (26.80%), with a six-task mean of 30.57%. Cas, Del and Abs use paired passes. [Report and request ledgers](../../outputs/meme32k-baselines-deepseek-99-20261121-r1/report.md).

<!-- meme32k-baselines-deepseek-99-20261121-r1/llm-wiki complete -->
## llm-wiki with official DeepSeek V4.1 Flash

Verified 100 MEME-32k episodes using the metered pl_001 and 99 fresh episodes. The follow-up ran 2026-11-21T00:07:53+08:00 through 2026-11-21T22:29:56+08:00 Hong Kong time (22.37 elapsed hours), including memory construction, before/after answers and judging. The fresh cohort scored 274/687. The combined result scored 277/694 (39.91%), with a six-task mean of 43.74%. Cas, Del and Abs use paired passes. [Report and request ledgers](../../outputs/meme32k-baselines-deepseek-99-20261121-r1/report.md).

<!-- meme32k-baselines-deepseek-99-20261121-r1/graphiti complete -->
## graphiti with official DeepSeek V4.1 Flash

Verified 100 MEME-32k episodes using the metered pl_001 and 99 fresh episodes. The follow-up ran 2026-11-21T00:07:53+08:00 through 2026-11-22T00:45:16+08:00 Hong Kong time (24.62 elapsed hours), including memory construction, before/after answers and judging. The fresh cohort scored 26/687. The combined result scored 26/694 (3.75%), with a six-task mean of 4.02%. Cas, Del and Abs use paired passes. [Report and request ledgers](../../outputs/meme32k-baselines-deepseek-99-20261121-r1/report.md).

Graphiti recovery reused saved answers and judgments for pl_010 and reconciled usage offline. Only pl_008 ran again, using the original Graphiti schema, model and output limit. The targeted recovery completed in 34m 27s on 2026-11-22, Hong Kong time. All previous attempts remain in its request ledger.
