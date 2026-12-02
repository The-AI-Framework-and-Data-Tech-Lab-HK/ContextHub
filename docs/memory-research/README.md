# Memory research

Applications and MEME share `contexthub.memory`. This directory publishes the
selected MEME result, its source checkpoint and configurations needed by the
repository. Earlier results, comparisons, development diaries and generated
validation logs remain local research artifacts.

| Purpose | Entry point |
| --- | --- |
| Application setup and current HTTP/SDK interfaces | [Managed memory](../memory-core.txt) |
| Active extraction, maintenance and evaluation prompts | [Prompt inventory](../../prompts/README.md) |
| MEME setup, pinned data and batch execution | [MEME-32k guide](../../experiments/meme32k/README.md) |
| Selected 100-case result, scoring and evaluation configuration | [MEME-32k retained result](MEME-32K-RESULTS.md) |

## Retained MEME checkpoint

`meme32k-k60-full100-20261130-r1` scored **538/694 (77.52%)**, with a **77.29%**
six-task mean. It combines 32 reused cases and 68 fresh end-to-end cases.
Commit `79f108b7e167e7a8f5d520cbea8698f5df853447` contains its frozen source.
The [checkpoint record](checkpoints/meme32k-k60-full100-20261130-r1/checkpoint.json)
and [286-file manifest](checkpoints/meme32k-k60-full100-20261130-r1/source-sha256.json)
preserve that historical identity. Subsequent upstream merges or documentation
changes do not constitute another benchmark run.

## Configurations

- [runtime-config.json](runtime-config.json): basic index configuration for the research CLI.
- [runtime-jev-config.json](runtime-jev-config.json): index configuration with a dated Jev price estimate; also used by embedding configuration tests.
- [validation-config.json](validation-config.json): deterministic three-dimensional test embeddings, read by tests and validation scripts; not a live-model configuration.

Application deployment uses [examples/memory-config.json](../../examples/memory-config.json).
A configuration's presence here does not imply that it matches every recorded
experiment; use each run's frozen configuration.

## Historical artifacts

Development diaries, generated reports, S3-S8 implementations, Path A/session
runners, and the separate MemDerive adapter and probes are preserved in ignored
local archives under `outputs/pr55-*-20261202-r1/`. Each archive records original
paths and hashes in `before.json`; the implementation archive also has a
`plan.json` listing removals and files restored to upstream. Previously committed
versions remain available in Git history. Shared S2 execution records, retry and
validation contracts remain dependencies of the current core.

The complete experiment index remains locally at `MEME-32K-EXPERIMENTS.md`,
excluded from Git, so experiment registration can continue without publishing
earlier scores. Historical comparisons and case-selection records are archived
under `outputs/pr55-latest-result-20261202-r1/before/`.

Local archives and experiment links into `outputs/` or `artifacts/` are not
included in a fresh clone. Preserve the original evidence when sharing a run.
The immutable source manifest describes the historical checkpoint, including
files now kept only locally; it is not the current checkout's packaging list.
