# S2: shared knowledge research contracts

These contracts describe the internal knowledge research implementation used by
Path A and related experiments. Application setup for the current managed-memory
API is in [Managed memory](memory-core.txt). S2 stores evidence and execution
records; S3-S6 add discovery and maintenance. These components do not read MEME
gold answers, question types or scoring labels.

## Immutable objects and references

DTOs use Pydantic `extra=forbid`, frozen objects and tuple collections.
`schema_version=1` is explicit. Canonical payload hashes are SHA-256 over UTF-8
JSON with sorted keys, compact separators, no ASCII escaping and no NaN.
Text hashes use original UTF-8 without trimming or normalization.

`SealRef(account_id, id, kind, sha256)` binds tenant, identity, type and payload.
Reusing an ID with identical content is idempotent; different content raises
`artifact_hash_mismatch`. Sealed records reject UPDATE/DELETE. Administrative
DDL is outside that immutability contract.

| Object | Contract |
| --- | --- |
| `SourceSnapshot` | Exact context/version/content level, ingestion and cutoff times, and content hash; text stays in `context_versions`. |
| `EvidenceRef` | Sealed source, zero-based Unicode code-point `[start,end)` span, exact excerpt/hash and provenance. |
| `PropositionArtifact` | Sources, propositions/evidence, extraction configuration and complete/pending state; failure is distinct from an empty successful extraction. |
| `GraphSnapshot` | Versioned nodes and upstream-to-downstream dependencies; duplicate, dangling, self and cyclic edges are rejected. |
| `MaintenanceSnapshot` | Event, target version, necessary upstreams, causes, graph, allowed sources, cutoff and policy. |
| `EvidenceBundle` | Required/read manifests, ordering, pages/chunks and completion state; complete excludes omitted or truncated inputs. |
| `Candidate` | Proposed content and evidence plus generator identity; no verification or commit authority. |
| `HardCheckResult` / `VerificationResult` | Program checks and independent semantic verdicts with their identities and reasons. |
| `CommitProof` | Audit receipt for a commit; `authority=audit_only` does not grant freshness. |
| `WorkState` | CAS revision and pending/running/updated/unchanged/unresolved progress, separate from content validity. |

Only an empty pending `PropositionArtifact` may preserve unresolved attempted
source references. Tenant, kind and failure reason remain checked; complete or
nonempty artifacts still require valid evidence. See [S3](s3-discovery-contracts.md).

## Storage and transaction boundaries

`ArtifactService.seal/get` validates explicit references without substituting the
latest version. `EvidenceService.snapshot/reference/resolve/read_source` checks
exact source versions, spans and hashes. Source reads join `contexts` for tenant
filtering because `context_versions` has no independent RLS policy.

These operations use the caller's `PgRepository.session(account_id)` transaction.
`create_work/get_work/update_work` manage CAS progress; terminal work cannot be
reopened. Generic `update_work` cannot create successful maintenance outcomes.
`archive_commit_proof` stores an audit record without changing context validity;
[S6](s6-maintenance-contracts.md) owns guarded commit.

Alembic revision 010 introduced `knowledge_artifacts`, `maintenance_work_items`,
`execution_attempts` and `context_refresh_proofs`, with FORCE RLS. Sealed tables
have immutable-record triggers; work items allow controlled CAS updates.
Revision 011 is upstream document chunk storage; revision 012 adds the S5 event
barrier. Downgrading 010 removes its four tables, not earlier context state.

## Calls, retries and accounting

`RecordedCall` requires explicit identity, retry policy and recorder; model clients
require an explicit model. `RetryPolicy` allows one to three attempts, a request
timeout, matching backoff intervals and declared retryable HTTP/transport errors.
Parsing, schema, refusal and deterministic validation failures do not become
transport retries. Callers must not wrap the same logical call in another retry loop.

`ExecutionLedger.append` commits independently of business transactions. Each
physical attempt writes `started` before sending and `finished` afterward, keyed
by account/call/attempt/phase. A duplicate start or changed call/input/configuration
is rejected before the network request. Only a scheduled retry admits the next
attempt. If recording fails, further sends stop; an unfinished start is not a
successful or free call.

Records include identities and hashes, requested/actual model, provider request
ID, timing, classified errors, per-attempt usage/prices and local work. Unknown
usage is not zero. Exact Decimal estimates require complete compatible usage and
rates; otherwise amount remains unknown with a reason. Estimates are not verified
invoices. Secrets and raw error messages are excluded from the ledger. Local work
is distinct from model tokens. Legacy unrecorded client counters are not a
concurrent execution ledger.

## Validation

Unit coverage includes `tests/test_knowledge_contracts.py`,
`tests/test_knowledge_artifacts.py`, `tests/test_knowledge_ledger.py`,
`tests/test_knowledge_retry.py` and `tests/test_chat_client_retry_usage.py`.
Database coverage is in `tests/test_integration_knowledge_storage.py` and requires
a dedicated migrated PostgreSQL/pgvector database via `S2_TEST_DATABASE_URL`.
Follow the fixture's isolated-database and non-superuser checks; do not use an
application database. Mechanism tests do not establish live-model accuracy.
