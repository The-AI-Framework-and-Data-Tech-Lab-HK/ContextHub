# S3: shared extraction and candidate search

This is the internal knowledge research path, not the extractor used by
`client.memory`. See [Managed memory](memory-core.txt) for the application API.
S3 uses [S2 storage and accounting](s2-core-contracts.md); it produces candidates,
while [S4](s4-discovery-contracts.md) adjudicates dependencies.

## Extract once and share the sealed artifact

`ExtractionConfig` explicitly supplies model, endpoint, temperature, token limit,
retry policy and a prompt containing exactly one `{sources_json}` placeholder.
API keys are injected separately. `ExtractionService.extract` reads exact sealed
`SourceSnapshot` references and preserves original text and Unicode coordinates.
The response is a strict JSON object with a `propositions` array. Each proposition
contains text and source spans, excerpts and provenance.

The response validator checks declared sources and exact spans before sealing.
Proposition IDs derive from artifact identity and ordinal; equal text is not
merged. A valid empty array is successful; failed extraction is pending with a
classified failure reason. Only empty pending artifacts may preserve unresolved
attempted source references. Storage failures may propagate rather than pretending
a failure artifact was saved. Model retries belong only to `RecordedCall`.

Both discovery strategies receive the same artifact ID and hash. Historical
extractions must also be shared when comparing strategies; independent extractions
with equal-looking text are not the same input.

## Explicit history and search policy

`HistorySnapshot` fixes tenant, allowed sealed sources, ingestion ordinals, time
and ordinal cutoffs, and optional typed `ExplicitProvenance` references. Both time
and logical-order limits apply. Arbitrary provenance text is not interpreted as a
source identifier. Invalid or out-of-scope entries generate issues, not extra reads.

`SearchPolicy` explicitly selects full-history/selective, initial source count,
expansion factor, page size, ordering and `lambda_p1`. Ordering is ingestion order
with UUID tie-breaking. `lambda_p1` does not cancel mandatory reads or expansion.

- Full-history scans the complete allowed manifest without an optional index.
- Selective starts with the configured window plus batch and explicit-provenance
  sources, expanding by `min(total, max(size + 1, size * factor))`.
- A `CandidateIndex` may enumerate the admitted range; it cannot silently discard
  unread sources. Missing, duplicate, out-of-range or incomplete index output
  triggers expansion. At maximum scope, one direct-source fallback is allowed.
- Each range includes batch propositions in ordinal order followed by source
  candidates. Cursors retain emitted/read identities to avoid duplicates.
  S4 must consume all pages before pairing the complete batch.

The built-in window is deterministic; it is not a validated semantic ranking model.

## Admission and completion

`SearchService.search` returns `CandidatePage` objects bound to artifact, history
and policy hashes. `scope_sources` are manifest slots to check; they do not grant
read access. `allowed_sources` passed admission, and `read_sources` were read.
`_admit_source` checks tenant, exact reference, type, ordinal and time before body
reads, recovery or index exposure. Metadata failures cannot bypass the cutoff.

| Result | Meaning |
| --- | --- |
| Cursor, no issues | Normal next page; continue. |
| Cursor with issues/expansion reasons | Recovery or expansion remains mandatory. |
| No cursor, complete | Declared scope was read; selective scope may still be local. |
| No cursor, incomplete | Maximum scope/fallback was exhausted; preserve issues for S4 pending. |

`at_max_scope` means all allowed manifest slots were considered, not that evidence
or a graph is complete. Old failure reasons remain auditable after recovery.
Scope size and cursor offsets do not shift when metadata reads temporarily fail.
The one direct-source recovery also applies to metadata failures in full-history.

## Handoff and accounting

S4 receives the shared artifact and all candidate pages, including unresolved
issues and exact evidence. S3 does not write dependency edges or restore freshness.
`ConversationExtractionService.extract_snapshot` delegates explicitly to this
path; it does not also execute legacy string extraction.

Each model attempt uses S2 accounting. Local extraction and each search page have
separate call identities. `MeteredDB` records actual returned rows, logical UTF-8
JSON bytes and SQL work, not network traffic or inferred model costs. Local work
must not be counted as an API call or billed as zero when unpriced.
