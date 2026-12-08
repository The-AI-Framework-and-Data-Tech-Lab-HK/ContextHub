# December 7 shared evidence pipeline

This experiment runs the same memory writer, candidate retrieval and evidence selection policy on MEME-32k and MemDerive. The offline example reproduces a scored ShopOps reader request. The live drivers start with public events, preserve the memory visible at each question cutoff and produce packets for each benchmark's reader and scorer.

## Replay one real question

From the repository root, use Python 3.12 or later. The installation and the first tokenizer download require internet access. Subsequent replay uses the cached vocabulary and the checked-in receipts.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -e . 'tiktoken==0.14.0'
export TIKTOKEN_CACHE_DIR="$VIRTUAL_ENV/tiktoken-cache"
python -c 'import tiktoken; tiktoken.get_encoding("o200k_base")'

replay_dir="$(mktemp -d)"
python -m experiments.confirmed_evidence.run_panel \
  experiments/confirmed_evidence/example "$replay_dir" --verify
python -m unittest experiments.confirmed_evidence.test_replay
```

Expect one `strict` selection. Verification compares the ranking input, initial packet, review request and complete final packet (including the reader request) to the archive. Inspect `$replay_dir/confirmed/q057.json` and `$replay_dir/ranking-manifest.json`. For a prepared phase, the same command accepts its directory in place of the example. With `--live`, a missing decision is requested from Jev and cached by the hash of the complete request.

The example contains a subset of the **DeriveMem** authors' synthetic **ShopOps W1**, formal-set-v1.16, question q057. Adaptations include ContextHub's event and memory representations, model decisions and packed prompts. Only atoms referenced by this question and the model/decision fields used for replay are included. [DeriveMem source](https://anonymous.4open.science/r/DeriveMem-67C6/) · [Data license (CC BY 4.0)](example/DATA-LICENSE.md)

## Run from public inputs

For live runs, install PostgreSQL with pgvector and use a **fresh database and output directory per episode or world**. A MEME run processes its before phase completely, then continues writing the same memory to the after cutoff. MemDerive processes one end-of-world panel. A full run uses metered chat, embedding and Jev requests. The scoring command defaults to replaying saved answer and judge receipts, and accepts `--live` for missing responses.

The historical engine was built on commit `1e04331b9e4a670465e62406cc7ea748ffa98bc1` with local changes. The [source patch](frozen-engine.patch) reproduces that version from Git history, including its prompts and SQL. Both datasets use the session-level BM25 implementation from the [DerivEval release](https://anonymous.4open.science/r/DerivEval-6799/). Set `DERIVEVAL_ROOT` to its unpacked directory. The following commands put the frozen ContextHub source in a temporary directory. The live runner verifies the entire engine source tree before opening the database. [Memory configuration](memory-config.json)

```sh
repo="$PWD"
engine="$(mktemp -d)"
git archive 1e04331b9e4a670465e62406cc7ea748ffa98bc1 src | tar -x -C "$engine"
(cd "$engine" && patch -p1 < "$repo/experiments/confirmed_evidence/frozen-engine.patch")
export PYTHONPATH="$engine/src:$DERIVEVAL_ROOT/src"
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
  --case pl_001 --writer deepseek --data "$data" --output outputs/shared-pl001
python -m experiments.confirmed_evidence.evaluate \
  --run outputs/shared-pl001 --data "$data" \
  --official-judge outputs/MEME-public/code/eval/judge.py --live
```

## Reuse on another benchmark

| Stage | Input and output |
| --- | --- |
| [Adapt and write](datasets.py) | Supply ordered sessions, stable source event IDs, writer messages, public questions, their cutoffs and a reader prompt. Keep each independent case in its own database. [Write driver](run.py) |
| [Retrieve](retrieve.py) | Compute both question-specific reader token budgets from retrieved memory. Add uncovered raw events from the top 15 BM25 sessions. Save atoms, candidate requests and caps. The historical retrieval path includes a dated currency lookup and an indexed-owner lookup. |
| [Select](selector.py) | Rank candidates, pack 15 distinct evidence positions, review missing rows, then build the reader prompt. Each applicable rule carries its affected-fact state through review and reading. Jev input overflow or initial packet budget overflow triggers memory-only reranking with the two caps lifted. Fewer than 15 feasible positions produces an explicit delivery failure. |
| [Answer and score](evaluate.py) | Feed the selected request to the benchmark-specific reader. MEME sends its messages through the Luna Responses API and uses the official pre/post judge. MemDerive uses the packet's chat model and the official answer-and-witness scorer. Undelivered items stay in the denominator. |

For a document benchmark, preserve the document and passage identifiers needed for citations. The overflow route consumes written memories; a raw-passage-only collection can run out of eligible positions. Record each new run's source revision, corpus, writer and scoring configuration alongside its results.

## Historical evidence

| Experiment | Coverage | Recorded result |
| --- | --- | --- |
| MEME-32k, Dec 7–8 shared pipeline | 84 episodes, 589 official items across six task types | DeepSeek writer 422/589, Luna writer 395/589. The Dec 1 k60 reference scored 457/589 on the same items. The writer settings also differ between shared and reference runs. [Cohort and original code hashes](meme-cohort.json) |
| MemDerive, Dec 4 end-to-end runs | TripOps W1, TripOps W2, ShopOps W1, EduOps W1 | Correct answers / joint answer-and-citation passes: 103/140 and 90/140, 100/140 and 86/140, 124/149 and 113/149, 121/151 and 111/151, respectively. |
| MemDerive, Dec 7 selection check | 440 archived questions across TripOps W2, ShopOps W1 and EduOps W1 | All 149 ShopOps packets matched exactly. Changed budgets or review requests on the other worlds require fresh decisions for a new end-to-end score. |
