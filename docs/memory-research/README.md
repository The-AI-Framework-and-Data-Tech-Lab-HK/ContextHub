# Memory research

Applications and MEME share `contexthub.memory`. This directory publishes the selected MEME result and documents configurations needed by the repository. Earlier results, comparisons, development diaries and generated validation logs remain local research artifacts.

| Purpose | Entry point |
| --- | --- |
| Application setup and current HTTP/SDK interfaces | [Managed memory](../memory-core.txt) |
| Active extraction, maintenance and evaluation prompts | [Prompt inventory](../../prompts/README.md) |
| MEME setup, pinned data and batch execution | [MEME-32k guide](../../experiments/meme32k/README.md) |
| Selected 100-case result, scoring and evaluation configuration | [MEME-32k retained result](MEME-32K-RESULTS.md) |

## Retained MEME checkpoint

`meme32k-k60-full100-20261130-r1` scored **538/694 (77.52%)**, with a **77.29%** six-task mean. It combines 32 reused cases and 68 fresh end-to-end cases. Commit `79f108b7e167e7a8f5d520cbea8698f5df853447` contains its frozen source. The [result page](MEME-32K-RESULTS.md) records the task scores, evaluation configuration and pinned inputs. Subsequent upstream merges or documentation changes do not constitute another benchmark run.

## Configurations

- [MEME batch configuration](../../experiments/meme32k/config.json): embedding index settings for the tracked runner.
- [Application configuration example](../../examples/memory-config.json): managed-memory server and client settings.
- [validation-config.json](validation-config.json): deterministic three-dimensional test embeddings, read by the test suite; not a live-model configuration.

The retained result's configuration is documented separately in [the result page](MEME-32K-RESULTS.md#configuration). Runner and application defaults can differ from that experiment.

## Local experiment records

The complete experiment index remains locally at `MEME-32K-EXPERIMENTS.md`, excluded from Git, so experiment registration can continue without publishing earlier scores.

Raw reports, traces, detailed checkpoint metadata, source hash inventories, dated provider prices and earlier research implementations remain in ignored local archives under `outputs/`. They are not included in a fresh clone. Preserve these originals when sharing an experiment; the published source version is identified by its Git commit.
