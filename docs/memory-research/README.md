# Memory research

Applications, MEME and MemDerive share `contexthub.memory`. This directory keeps
experiment summaries, source checkpoints and configurations needed by the
repository. Dated development diaries and generated validation logs are local
research artifacts.

| Purpose | Entry point |
| --- | --- |
| Application setup and current HTTP/SDK interfaces | [Managed memory](../memory-core.txt) |
| Active extraction, maintenance and evaluation prompts | [Prompt inventory](../../prompts/README.md) |
| MEME setup, pinned data and historical reproduction | [MEME-32k guide](../../experiments/meme32k/README.md) |
| Complete 100-case MEME runs and scoring replays | [MEME-32k experiment index](MEME-32K-EXPERIMENTS.md) |
| Historical baseline accuracy, usage and cost comparison | [Comparison](MEME-32K-COMPARISON-20261122.md) |
| MemDerive setup and official evaluation | [MemDerive adapter](../../integrations/memderive/README.md) |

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

The December 2 documentation cleanup preserved the removed files and the prior
README, including its uncommitted local research links, under the repository-local
`outputs/pr55-docs-cleanup-20261202-r1/before/`, with original relative paths.
`before.json` in that directory's parent records SHA-256 hashes. This archive is
ignored by Git and is not included in a fresh clone. Earlier versions are also
available in Git history before the cleanup commit.

Existing local notes such as `HYBRID-RETRIEVAL-RESEARCH.md` and
`MEMDERIVE-RETRIEVAL-EXPERIMENTS.md` remain local. They distinguish full-world runs,
small probes and offline diagnostics; they do not establish a general retrieval
improvement. Links into `outputs/` or `artifacts/` in experiment records identify
local evidence, not published downloads. Preserve those originals when moving
or sharing an experiment.

The subsequent file-scope audit preserved local instructions, old release-validation
records and one-off experiment/preparation/export scripts under
`outputs/pr55-local-files-20261202-r1/before/`, again with original paths and hashes
in `before.json`. Root `AGENTS.md` remains a locally ignored file. The immutable
historical source manifest still records its old hash; it describes the original
checkpoint and is not a packaging list for the current checkout.
