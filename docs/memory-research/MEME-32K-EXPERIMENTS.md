# MEME-32k 100-case experiment index

Reproduction instructions and pinned historical source tags: [MEME-32k reproduction](../../experiments/meme32k/README.md). Adding this entry point is not a new 100-case experiment.

[MEME-32k comparison of ContextHub, four DeepSeek baselines, and the published results](MEME-32K-COMPARISON-20261122.md) covers task scores, token use by stage, and API cost estimates for the completed runs.

This index records completed 100-case MEME-32k experiments, including fresh full flows and saved-material answer/scoring replays. Other benchmark versions use separate indexes. Last updated: 2026-12-02 (documentation cleanup; no new run). All precise times use Hong Kong time (UTC+8).

**Artifact availability.** Links into `outputs/` identify preserved local reports and are not included in a fresh clone. The checked-in checkpoint records summarize the retained source/configuration; raw artifacts must be obtained separately from the experiment owner. See [the research archive notes](README.md#historical-artifacts).

<!-- meme32k-luna-reanswer-full-20261127-r1 complete -->
<!-- meme32k-k60-full100-20261130-r1 complete -->
## Completed k60 full100 extension — 2026-12-01

**538/694 (77.52%), six-task mean 77.29%; all100 cases complete.** This result reuses the32 completed k60 cases (172/220) and adds68 fresh end-to-end cases (366/474). It is a complete composite benchmark result, not a fresh100 or an untouched100-case holdout.

**Code checkpoint, 2026-12-01.** Commit `79f108b7e167e7a8f5d520cbea8698f5df853447` preserves the restored source with a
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


**October 23 answer-format result.** **Replacing current-fact JSON with one original fact per line scored 432/694 (62.25%) across 100 cases, one item above A; Agg was 32/100. All three gains on history questions came from reruns with unchanged inputs. Exact-recall and old-style-instruction regressions did not support adopting the format as the default. Successful-answer input tokens fell 24.50%, but missing retry usage prevents treating this as a bill reduction.**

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

See the [report](../../outputs/meme32k-repair-full-20261105-r2/history/delivery-98-20261106T020239Z/report.txt), [per-question results](../../outputs/meme32k-repair-full-20261105-r2/history/delivery-98-20261106T020239Z/analysis/question-results.json), [all matched gains/losses](../../outputs/meme32k-repair-full-20261105-r2/history/delivery-98-20261106T020239Z/analysis/score-changes.json), [semantic evidence review](../../outputs/meme32k-repair-full-20261105-r2/history/delivery-98-20261106T020239Z/analysis/reviewed-evidence.json), [all-attempt material index](../../outputs/meme32k-repair-full-20261105-r2/history/delivery-98-20261106T020239Z/all-attempts-reusable-index.json), [verification](../../outputs/meme32k-repair-full-20261105-r2/history/delivery-98-20261106T020239Z/artifact-verification.json), [provider/model/stage usage](../../outputs/meme32k-repair-full-20261105-r2/history/delivery-98-20261106T020239Z/analysis/usage-by-provider-model-stage.json), and [reuse guide](../../outputs/meme32k-repair-full-20261105-r2/history/delivery-98-20261106T020239Z/REUSE.txt). At the original close, completion of `pl_006` and `pl_012` was still pending; the completed 100-case entry above records their subsequent original-request answer completion. This earlier 98-case record remains unchanged in scope.

## Incomplete full-run notice — 2026-11-04

The frozen current-worktree run [meme32k-full-20261103-r1](../../outputs/meme32k-full-20261103-r1/report.txt) attempted all 100 locked cases from **2026-11-03 21:22:55 to 2026-11-04 11:15:42 Hong Kong time** (13.880 hours). **99 cases completed; `pl_049` remains incomplete** after both permitted attempts encountered `gpt-4.1-mini` provider content filtering on exact-recall answers. This is not a completed 100-case/694-item result and is not added to the completed comparison table below.

The valid 99-case subtotal is **398/686 (58.02%)**, with a **59.66% six-category equal-weight mean**. On exactly these same 99 cases the historical full-flow baseline is 432/686 (62.97%), macro 62.65%. Category counts: ER 89/99, Agg 44/99, Tr 76/99, Del 61/99, Cas 90/162, Abs 38/128. Cas/Abs/Del use paired `real_pass`; ER/Agg/Tr use after-test `u_pass`. Multiple extraction, maintenance, retrieval and prompt changes prevent attribution to the JEV selection policy alone.

Version: `codex/memory-research`, HEAD `532b6d022a2e9e3ecd1b07b0ff6439f6ee7ba3d3` plus frozen uncommitted changes; JEV selection policy SHA256 `288577cf4cdd8ffe0aced2c1f1d636cbdb7f1337e92a2ea3622aea29d4087559`. Fresh memory construction, ordered before/after answering and official scoring were attempted for every case. All 101 attempts, 303 phase snapshots, source mappings, vectors, candidates, raw calls and failures are preserved and verified. See the [reusable materials index](../../outputs/meme32k-full-20261103-r1/reusable-materials-index.json), [verification](../../outputs/meme32k-full-20261103-r1/artifact-verification.json), and [usage](../../outputs/meme32k-full-20261103-r1/analysis/usage.json). A completed 100-case entry remains pending a valid resolution of `pl_049`; no full score is claimed.

## Historical 100-case comparisons

The original baseline ran the full flow. The following three answer replays
reused each question's saved materials for both pretests and posttests, without
repeating memory construction, retrieval or embeddings. They used OpenLux
GPT-4.1-mini answers, GPT-4o judgments and at most four concurrent cases.
All runs in this table completed their stated 100-case scope.

| Time, Hong Kong (UTC+8) | Change and scope | Score | Aggregation (Agg) | Duration and local report |
| --- | --- | --- | --- | --- |
| 2026-11-19 21:52:40–2026-11-20 10:10:04 | **OpenLux GPT-4.1-mini memory**, 100 fresh cases, JEV unchanged | **230/694 (33.14%), six-task mean 34.31%** | **31/100** | 12.29 h · [report](../../outputs/meme32k-openlux-mini-20261119-r1/report.txt) |
| 2026-11-05 18:28:15—2026-11-06 09:36:43; answer completion 11-06 10:13:26—10:13:30 | **Repaired frozen version, 100 cases**: 98 complete fresh flows plus two fixed attempt01 ER answers completed from original materials; no memory rebuild or prompt/model/scoring change during completion | **448/694, 64.55%**; six-task mean **65.82%** | **43/100** | Original stage 15.141 h; two-answer completion 4.290 s; [report](../../outputs/meme32k-repair-full-20261105-r2/report.txt) |
| 2026-10-23 16:45:35—17:09:31 | **B: one original fact per line**, 100 cases; official template unchanged, JSON wrapper removed from current facts, original wording/order preserved, history unchanged | **432/694, 62.25%** | **32/100**; on-call/document questions 0/25 | 23.92 min · [report](../../outputs/answer-format-full100-20261023/report.txt) |
| 2026-10-23 14:37:38—14:56:41 | **Official template only**, 100 cases; MD-Flat Unified answer prompt replaces the answer template, with extra guidance removed | **431/694, 62.10%** | **30/100**; on-call/document questions 0/25 | 19.06 min · [report](../../outputs/official-answer-replay-20261023/report.txt) |
| 2026-10-23 11:16:26—11:37:05 | **Initial general guidance**, 100 cases; answer all requested items, retain qualifications and avoid substituting nearby facts | **437/694, 62.97%** | **32/100**; on-call/document questions 0/25 | 20.65 min · [report](../../outputs/answer-guidance-replay-20261023/report.txt) |
| 2026-10-21—22, summarized on October 22 | **Original full-flow baseline**, 100 cases; DeepSeek low maintenance, official answer template with the earlier extra guidance | **436/694, 62.82%** | **28/100**; on-call/document questions 0/25 | [report](../../outputs/deepseek-final100-20261022/report.txt) · [selected runs](../../outputs/deepseek-final100-20261022/cases.json) |

Replay times come from actual request start/end records. None of the three replays
reran its control concurrently; generation and judge variation prevent a strict
single-variable causal interpretation. On-call/document questions also have
question-versus-gold scope ambiguities. Missing a gold item alone is not a
confirmed system defect.

### B: original facts separated by newlines

| Task | A: official template + JSON | B: official template + original lines | Change | Items |
| --- | --- | --- | --- | --- |
| ER | 99 | 97 | -2 | 100 |
| Agg | 30 | 32 | +2 | 100 |
| Tr | 66 | 69 | +3 | 100 |
| Del | 55 | 57 | +2 | 100 |
| Cas | 121 | 121 | 0 | 164 |
| Abs | 60 | 56 | -4 | 130 |
| Item total | 431/694, 62.10% | 432/694, 62.25% | +1 | 694 |
| Six-task mean | 61.66% | 61.98% | +0.32 percentage points | — |

- **Change and reuse:** 1,088 current-fact inputs lost their JSON wrapper; 100 history inputs stayed unchanged. No facts were removed, rewritten or grouped, and internal newlines were preserved. Only answers/judgments were rerun; production code/prompts were unchanged. [Protocol](../../outputs/answer-format-full100-20261023/protocol.txt) · [configuration](../../outputs/answer-format-full100-20261023/manifest.json).
- **Answer changes:** 10 gains and 9 losses. Agg recovered the hiking club in `pl_003`, running club in `pl_044`, and branch policy/default branch in `sw_024`, but lost the running club in `pl_007`. Target coverage rose 198→205/300. On-call remained 0/15 and documents 0/10; resolve scope ambiguities separately rather than tuning solely to gold coverage.
- **Changes unrelated to formatting:** all three improved Tr inputs were unchanged. `pl_026` and `pl_032` also had identical answers but different judgments; `sw_016` generated a different order. The 594 reformatted posttests scored 365→363, a diagnostic subtotal rather than a replacement official score. [Identical-answer judge changes](../../outputs/answer-format-full100-20261023/same-answer-judge-changes.json) · [unchanged-input changes](../../outputs/answer-format-full100-20261023/unchanged-input-score-changes.json).
- **Regressions and scoring questions:** `sw_003` and `sw_031` omitted whole log lines present in their inputs; `sw_005` added six unsolicited character comments. Some Abs/Del answers substituted nearby attributes or unsupported values, sometimes incorrectly described by the judge as deleted old values. The apartment answer in `pl_012` had supporting material despite unknown gold; temporal scope needs review. The existing 10 dataset conflicts retain official judgments with separate evidence. [Manual audit](../../outputs/answer-format-full100-20261023/manual-audit.txt) · [regressions](../../outputs/answer-format-full100-20261023/regressions.json) · [dataset conflicts](../../outputs/answer-format-full100-20261023/dataset-conflicts.json).
- **Time, calls and usage:** all 1,188 answers and 988 model judgments completed, plus 200 deterministic ER checks. Three answer failures and 10 judge timeouts recovered, giving 1,191 and 998 actual requests respectively, with no terminal failures. Successful-answer input tokens fell 953,364→719,833 (24.50%); failed-attempt usage was missing, so this is not a complete bill estimate. Elapsed time was 23.92 minutes, peak request concurrency four. Actual requests, raw responses and source hashes were verified. [Summary](../../outputs/answer-format-full100-20261023/summary.json).
- **Conclusion at the time:** B reduced known input tokens without demonstrating better overall quality and was not adopted as the default answer flow. Further comparisons should test general item/multiline-quotation boundaries and facts versus old behavioral instructions, with regression checks across all tasks.

### A: official template without extra guidance

| Task | Original baseline | Initial general guidance | Official template only | Items |
| --- | --- | --- | --- | --- |
| ER | 99 | 99 | 99 | 100 |
| Agg | 28 | 32 | 30 | 100 |
| Tr | 70 | 68 | 66 | 100 |
| Del | 58 | 56 | 55 | 100 |
| Cas | 121 | 121 | 121 | 164 |
| Abs | 60 | 61 | 60 | 130 |
| Item total | 436/694 | 437/694 | 431/694 | 694 |
| Six-task mean | 62.49% | 62.62% | 61.66% | — |

Cas/Abs/Del require both pretest and posttest passes; ER/Agg/Tr use posttests.
Item accuracy and the equal-weight six-task mean are distinct metrics. Known
dataset conflicts retain official judgments, with evidence recorded separately.

- **Change:** [answer_guidance.txt](../../integrations/memebench/memory_research/prompts/answer_guidance.txt) contains the complete official template, formatted once by [runner.py](../../integrations/memebench/memory_research/runner.py). The historical [template snapshot](../../outputs/official-answer-replay-20261023/answer_guidance.txt) and [code diff](../../outputs/official-answer-replay-20261023/code-changes.diff) preserve that run independently of later edits.
- **Calls:** 1,188 answers and 988 judgments completed without retries. ER used deterministic matching. Only answer/judge calls ran; original materials, order and frozen sources were unchanged. [Verified summary](../../outputs/official-answer-replay-20261023/verified-summary.json) · [configuration](../../outputs/official-answer-replay-20261023/manifest.json).
- **Uncovered items:** all 15 on-call questions omitted the handbook, 12 also omitted alerts, and all 10 document questions returned only the main document entry. Relevant facts were supplied, but question/gold scope ambiguity prevents treating each omission as a proven system defect. Agg target coverage was 198/300, versus 191/300 originally and 200/300 with initial guidance; partial coverage is not whole-question accuracy.
- **Scoring issues:** three question/phase instances across the two historical comparisons had identical answers but different judgments; two relative to initial guidance, one gain and one loss. Date-format and judge-rationale issues are documented separately. [Manual audit](../../outputs/official-answer-replay-20261023/manual-audit.txt) · [identical-answer judge changes](../../outputs/official-answer-replay-20261023/same-answer-judge-changes.json) · [dataset conflicts](../../outputs/official-answer-replay-20261023/dataset-conflicts.json).
- **Conclusion at the time:** representative aggregation omissions persisted; small score differences cannot all be attributed to the template. The official template was retained. Matching MD-Flat's answer prompt did not equalize maintenance models, supplied material, retrieval or providers, so this was not a controlled whole-system comparison.

The initial-guidance replay had one filtered answer attempt and three judge
timeouts recovered by retry. The official-template-only replay had no failed calls.

## Recording future experiments

After each complete 100-case MEME-32k experiment, add its actual Hong Kong time,
changes, executed/reused stages, completion status, scoring protocol, duration and
report references. Distinguish full-flow runs from answer/scoring replays. Preserve
all original reports and historical scores, including regressions. Small probes
and partial diagnostics retain their own reports outside this index.

[AGENTS.md](../../AGENTS.md) requires updating this index proactively and linking
it when delivering a completed experiment. Other dataset versions need their own
indexes. This documentation cleanup is not a new experiment.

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
