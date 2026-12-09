# Managed memory benchmarks for MEME and MemDerive

Both adapters call the same `MemoryEngine.ingest()` and `MemoryEngine.context()` methods as applications. The [core library](../../src/contexthub/memory/confirmed_evidence/) groups related memories, retrieves evidence from original messages and reviews the context returned to the reader. This directory contains the dataset adapters, reader prompts, scoring commands and [verification report](migration-check.md). For service configuration, see the [application guide](../../docs/memory-core.txt).

New benchmark runs record their pipeline identifier, Git revision, writer and reader in `run.json`. The retained MEME baseline is PR #55 (merge `89f5f1714`).

## Test evidence selection

From the repository root, install the project with Python 3.12 or later. The first tokenizer download requires internet access. Once cached, the [synthetic library example](../../tests/memory/test_evidence_selection.py) runs without a database or model service.

```sh
python -m pip install -e '.[dev]'
python -c 'import tiktoken; tiktoken.get_encoding("o200k_base")'
python -m pytest -q tests/memory/test_evidence_selection.py
```

### Replay the archived ShopOps question

The [original q057 inputs, model decisions and expected outputs](https://github.com/heathersherry/ContextHub/tree/b106cebd4a4c939663b37aa8bd9e1f871cfb3290/experiments/confirmed_evidence/example) are preserved with their dataset attribution at the experiment-only revision. To check the current selector against those records, extract just the example into a temporary directory. If your clone lacks the archived commit, fetch it first with `git fetch https://github.com/heathersherry/ContextHub.git b106cebd4a4c939663b37aa8bd9e1f871cfb3290`.

```sh
archive_dir="$(mktemp -d)"
replay_dir="$(mktemp -d)"
git archive b106cebd4a4c939663b37aa8bd9e1f871cfb3290:experiments/confirmed_evidence/example | tar -x -C "$archive_dir"
python -m experiments.confirmed_evidence.run_panel "$archive_dir" "$replay_dir" --verify
```

Expect one `strict` selection. Verification compares the ranking input, initial evidence, review request and final reader request with the archive, without making model calls.

## Run from public inputs

For live runs, install PostgreSQL with pgvector and use a **fresh database and output directory per episode or world**. A MEME run processes its before phase completely, then continues writing the same memory to the after cutoff. MemDerive processes one end-of-world panel. A full run uses metered chat, embedding and Jev requests. The scoring command defaults to replaying saved answer and judge receipts, and accepts `--live` for missing responses.

Install the current checkout. Set `DERIVEVAL_ROOT` to the unpacked [DerivEval release](https://anonymous.4open.science/r/DerivEval-6799/) for dataset conversion and scoring. The application core has no DerivEval dependency. The driver uses the [benchmark configuration](memory-config.json).

```sh
export PYTHONPATH="$DERIVEVAL_ROOT/src"
```

For MemDerive, set `DERIVEMEM_ROOT` to the matching [benchmark release](https://anonymous.4open.science/r/DeriveMem-67C6/). The runner verifies the evaluator source and the selected world's public input hashes. Gold data is opened during scoring. [Release and hashes](derivemem-release.json)

Supply `CONFIRMED_EVIDENCE_DSN` for the dedicated database, `OPENAI_API_KEY`, `DASHSCOPE_API_KEY` and `TYPESAFE_API_KEY` in the environment. The DeepSeek writer also uses `DEEPSEEK_API_KEY`. For example, these commands run the entire ShopOps W1 panel.

```sh
world="$DERIVEMEM_ROOT/benchmark/data/shopops_w1"
python -m experiments.confirmed_evidence.run memderive --data "$world" --output outputs/shared-shopops
python -m experiments.confirmed_evidence.evaluate \
  --run outputs/shared-shopops --data "$world" --live
```

For MEME, obtain the pinned `meme_filler32k.json` and official `judge.py` following the [MEME input guide](../meme32k/README.md#2-obtain-the-exact-data-and-official-scorer). Point `CONFIRMED_EVIDENCE_DSN` to another fresh database. Choose `deepseek` for Flash with thinking disabled or `luna` for GPT-6 Luna with reasoning disabled.

```sh
data=outputs/meme-inputs/meme_filler32k.json
python -m experiments.confirmed_evidence.run meme \
  --case pl_001 --writer luna --data "$data" --output outputs/shared-pl001
python -m experiments.confirmed_evidence.evaluate \
  --run outputs/shared-pl001 --data "$data" \
  --official-judge outputs/MEME-public/code/eval/judge.py --live
```

## Reuse on another benchmark

| Stage | Input and output |
| --- | --- |
| [Adapt and write](datasets.py) | Supply ordered sessions, stable source event IDs, writer messages, public questions, their cutoffs and a reader prompt. Keep each independent case in its own database. [Write driver](run.py) |
| [Retrieve and select](../../src/contexthub/memory/confirmed_evidence/runtime.py) | Call `engine.context(scope, question, reader_prompt=..., as_of=...)` on the memory at the question cutoff. The core computes the reference budget, adds uncovered events from up to 15 BM25 sessions, ranks and reviews 15 evidence positions, and returns the evidence and its sources. An overlong ranking input or initial packet takes the memory-only route. |
| [Answer and score](evaluate.py) | Send the saved GPT-6 Luna Responses request with reasoning disabled. MEME uses its official pre/post judge. MemDerive uses its official answer-and-witness scorer. Undelivered items stay in the denominator. |

For a document benchmark, preserve the document and passage identifiers needed for citations. The overflow route consumes written memories; a raw-passage-only collection can run out of eligible positions. Record each new run's source revision, corpus, writer and scoring configuration alongside its results.

## Historical evidence

| Experiment | Coverage | Recorded result |
| --- | --- | --- |
| MEME-32k, Dec 7–8 shared pipeline | 84 episodes, 589 official items across six task types | DeepSeek writer 422/589, Luna writer 395/589. The Dec 1 k60 reference scored 457/589 on the same items. The writer settings also differ between shared and reference runs. [Cohort and original code hashes](meme-cohort.json) |
| MemDerive, Dec 4 end-to-end runs | TripOps W1, TripOps W2, ShopOps W1, EduOps W1 | Correct answers / joint answer-and-citation passes: 103/140 and 90/140, 100/140 and 86/140, 124/149 and 113/149, 121/151 and 111/151, respectively. |
| MemDerive, Dec 7 selection check | 440 archived questions across TripOps W2, ShopOps W1 and EduOps W1 | All 149 ShopOps packets matched exactly. Changed budgets or review requests on the other worlds require fresh decisions for a new end-to-end score. |
