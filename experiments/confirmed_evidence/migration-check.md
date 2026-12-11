# Managed memory verification

The reference was PR #56 at `b106cebd4`, running the December 7 frozen engine. The application path was the core factory with the default configuration, called through `MemoryEngine.ingest()` and `MemoryEngine.context()`. PR #55 remains identifiable by its merge commit `89f5f1714`.

## Reading the same checkpoint

Each pair used the same question-visible PostgreSQL checkpoint and reader template. On a disposable copy, the adapter attached the public source IDs and original text to the existing session messages, checking each stored message against the input first. The reference made live planning, embedding, ranking, review and answer calls. The core reran retrieval and selection with provider responses matched by a SHA-256 digest of the complete JSON request. A missing match failed the check. Chat planning and answering used GPT-6 Luna with reasoning disabled. Both sides used text-embedding-v4 and Jev 1.13.0 in their usual roles. There were no DeepSeek calls.

| Case | Route on both paths | Positions | Distinct source events | Independent answers (reference / core) | Expected |
| --- | --- | ---: | ---: | --- | --- |
| MEME-32k pl_001, before q000 | Full ranking input exceeded Jev's limit. Both reranked written memories. | 15 | 20 | Quelmithin / Quelmithin | Quelmithin |
| MemDerive ShopOps W1 q057 | Mixed memory and raw-event ranking, followed by review | 15 | 33 | 600 / 925 CR | 445 CR |

The ordered positions and their members, source IDs, rendered evidence and complete Responses request matched in both pairs. The same saved reader response produced the same answer in replay. An additional independent reader call on each verified request produced the answers above. Both independent ShopOps answers failed the official answer and joint citation metrics. The MEME result is a direct comparison with the reference answer for this before-phase question. An official MEME item score would require the corresponding after phase.

| Case | Ordered evidence slots SHA-256 | Reader request SHA-256 |
| --- | --- | --- |
| MEME | `44c8e11206d038c1462014b39eea6a9dc6a721610a6ddcd58053570fdc58a18e` | `2adfccbac58b171b0201b963bec924e6bc3f000050862948aaf5e07b84346c74` |
| MemDerive | `8f1fd1ae162493bed92eccf87eda3f0c89ca34994bb86b166fe27bc5827d76ef` | `daadd4550d2b5d90b8e57028878b0788bc31caecc2783deeb1c734314677a396` |

Digests use UTF-8 JSON with sorted keys, no separator whitespace and ASCII escaping. The MEME checkpoint had been written by GPT-6 Luna. The ShopOps checkpoint had been written by GPT-5.6 Luna. Reading kept those histories fixed.

## Writing into an empty database

One real source message from each case was also ingested in isolation using GPT-6 Luna with reasoning disabled. For comparison, the core reused the reference run's provider responses and newly allocated memory UUIDs. This keeps UUID ordering from changing the group-assignment prompt. MEME message `s15m01` produced the same fact, conditional rule and complementary group. ShopOps event `s1_e238` produced the same single fact without a group. The core also persisted each external source ID. These checks did not rewrite either benchmark's full history or estimate benchmark-wide accuracy.

## End-to-end ShopOps check

A separate run at `5f253c506` started with an empty database and ingested all 459 ShopOps W1 events across 77 sessions. Question q004 was selected in advance from cases where the reference run had passed both official metrics. Extraction and answering used GPT-6 Luna with reasoning disabled. The reader answered once. It returned 445 CR for the Mirelight turntable and cited `s1_e195`, matching the historical answer and citation. Both the official answer and joint answer-and-citation scores were 1/1. This run evaluated only q004.
