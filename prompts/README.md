# Prompt locations

Core prompts ship in [src/contexthub/memory/prompts](../src/contexthub/memory/prompts/). MEME answer and scoring templates live in [integrations/memebench/memory_research/prompts](../integrations/memebench/memory_research/prompts/). Applications and benchmark adapters use the same core components. Each run freezes the core and evaluation prompts separately.

## Extraction

The default LLM candidate-gate setting selects `Extractor`, whose session request returns one ordered `items` array of rule/content/forget_request entries. With `candidate_gate_backend=jev`, the factory selects `SplitExtractor`: initial Jev screening is followed by separate forgetting, facts and structured-rules branches. Empty candidate groups skip their branches. Jev also classifies fact time scope; assistant-proposed rules require later user evidence and an adoption check.

The split path filters editing tasks and separates conditional commitments from asserted facts. Returned items are ordered by their latest source message. Both paths preserve subject, scope, source message numbers and explicitly requested verbatim passages. Independent facts and rules are not inferred from questions, hypotheticals or unaccepted advice. Topics support retrieval, not identity or permission to update/delete.

| File | Purpose |
| --- | --- |
| [extractor.txt](../src/contexthub/memory/prompts/extractor.txt) | Joint extractor instructions and ordered `items` contract. |
| [extractor_rules.txt](../src/contexthub/memory/prompts/extractor_rules.txt) | Rule-confirmation fragment for the joint request. |
| [extractor_rule_jev.json](../src/contexthub/memory/prompts/extractor_rule_jev.json) | Rule candidate screening. |
| [extractor_forget_jev.json](../src/contexthub/memory/prompts/extractor_forget_jev.json) | Forgetting candidate screening. |
| [extract_facts.txt](../src/contexthub/memory/prompts/extract_facts.txt) | Split fact extraction. |
| [extract_rules.txt](../src/contexthub/memory/prompts/extract_rules.txt) | Split structured-rule extraction. |
| [extract_forgetting.txt](../src/contexthub/memory/prompts/extract_forgetting.txt) | Split confirmation of explicit forgetting requests. |
| [verify_rule_adoption.txt](../src/contexthub/memory/prompts/verify_rule_adoption.txt) | Check cited user acceptance of an assistant-proposed rule. |

## Maintenance and retrieval

With Jev intent classification, explicit supported verbatim requests are routed to inform by the program; the other contents receive inform/correction/hold in a single batch. Rules and forgetting requests bypass this classification. Maintenance still executes sequentially against current state. Inform can produce a new fact, update, duplicate no-op or historical record; it does not always create a fact.

| File | Purpose |
| --- | --- |
| [p2_direct.txt](../src/contexthub/memory/prompts/p2_direct.txt) | Direct LLM maintenance without Jev intent classification. |
| [p2_intent_jev.json](../src/contexthub/memory/prompts/p2_intent_jev.json) | Jev inform/correction/hold classification. |
| [p2_inform.txt](../src/contexthub/memory/prompts/p2_inform.txt) | Compare incoming information with old facts. |
| [p2_correction.txt](../src/contexthub/memory/prompts/p2_correction.txt) | Apply supported correction or retraction. |
| [p2_forget_scope.txt](../src/contexthub/memory/prompts/p2_forget_scope.txt) | Select matters and all versions for explicit forgetting. |
| [p1_conditions.txt](../src/contexthub/memory/prompts/p1_conditions.txt) | Bind condition and affected matters for a rule. |
| [p1_jev.txt](../src/contexthub/memory/prompts/p1_jev.txt) | Jev judgments for those bindings. |
| [p2_conditions.txt](../src/contexthub/memory/prompts/p2_conditions.txt) | Evaluate changes along existing bindings. |
| [p2_repair.txt](../src/contexthub/memory/prompts/p2_repair.txt) | Repair existing conclusions using supported premises. |
| [context_selection_jev.txt](../src/contexthub/memory/prompts/context_selection_jev.txt) | Select useful evidence from the retrieved candidate union. |
| [output_retry.txt](../src/contexthub/memory/prompts/output_retry.txt) | Correct invalid structured output. |

Question text selects answer/policy/history retrieval without benchmark labels. Current facts and conditional rules are rendered separately; affected-fact state can accompany a rule. Historical retrieval excludes deleted/invalidated evidence. Optional Jev selection keeps up to 15 items with usefulness at least 0.5. The answer model must not treat a conditional consequence as an established fact.

## Evaluation

[answer_guidance.txt](../integrations/memebench/memory_research/prompts/answer_guidance.txt) is the complete official MEME / MD-Flat answer template, identical to [evaluation/answer.txt](../integrations/memebench/memory_research/prompts/evaluation/answer.txt). The runner formats it once with context and question. The seven official judge prompt files and [official_manifest.json](../integrations/memebench/memory_research/prompts/evaluation/official_manifest.json) record the scoring templates and fingerprints.

Historical prompt experiments and frozen snapshots remain local artifacts; see [the retained MEME result](../docs/memory-research/MEME-32K-RESULTS.md) for its evaluation configuration and reuse scope. A shared answer template alone does not make different systems or saved-material replays a controlled comparison.
