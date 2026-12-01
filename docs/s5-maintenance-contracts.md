# S5: invalidate before preparing maintenance evidence

This is the internal knowledge research path described by
[S2-S4](s4-discovery-contracts.md), not the managed-memory schema used by
[client.memory](memory-core.txt). S5 installs the event barrier and freezes
maintenance inputs. [S6](s6-maintenance-contracts.md) generates, verifies and commits.

## Register before changing sources

`MaintenanceExecutor.register_graph(db, report_ref, policy, ctx)` accepts a sealed
`DiscoveryReport`. It locks and checks exact source versions before creating an
immutable `MaintenanceWatch`, and must commit before the source changes. The watch
binds graph/report hashes, sources, carrier seeds, affected set, policy and reader.
It does not create another content store or edge table.

Traversal follows confirmed upstream-to-downstream edges. Source carriers and
reachable pending endpoints receive conservative protection; pending relations
are not promoted to confirmed edges and a pending report prevents readiness.
Unknown missing paths cannot be filled from benchmark labels.

## Barrier and transactions

Alembic **revision 012**, following upstream's document-chunk revision 011, adds
`maintenance_watch_sources` and the `zz_s5_bind_event` / `s5_protect_event` triggers.
It creates no content, event or graph tables.

The source modification and its event transaction bind the watch and protect its
known affected set plus the existing structural closure. They save unresolved
invalidation causes and barrier traces. Once the transaction is visible, those
targets are already protected, even if the worker has not started or initialization
later fails. Rolling back the source transaction rolls back its event and barrier.

Events carrying `s5_watches` never fall back to the legacy propagation branch.
`delivery_status=succeeded` means initialization was delivered, not that maintenance
succeeded or content became fresh. Existing invalid/superseded states are preserved.
Normal reads and final retrieval materialization check current validity and
unresolved causes; L2 text, version and status are read in the same SQL snapshot.

The worker validates protection before preparing each target in a separate bounded
transaction. Evidence attempts use short transactions; retry backoff holds none.
The final receipt transaction rechecks state. No transaction spans model execution.

## Frames and required inputs

`begin_maintenance(event_id, watch_ref)` creates per-target `MaintenanceFrame`s.
Each combines an unchanged S2 snapshot with event/root/watch identity, expected
current upstream versions, required inputs, history manifest, registrations,
provenance and deadline. Historical graph versions remain topology evidence; the
frame explicitly records the changed source's expected new version. Other drift
is rejected instead of silently substituting latest versions.

`recheck(db, frame)` detects version, cause, provenance, registration or permission
changes. It does not grant commit authority. Preparation keeps work pending or
unresolved; S6 controls successful outcomes and bounded continuation.

`RequiredInput` describes a required context/version/content-level/span and role
before evidence exists. It is preserved independently of successful reads in the
frame, manifest trace and receipt. It is not a fabricated `EvidenceRef`.

M1 includes before/after source, target, direct upstreams, exact provenance and
registered rule/conflict/alternative inputs. `register_rule_inputs` and immutable
input registrations declare those dependencies. Missing a known source locally
can justify M2 expansion. Missing/inaccessible sources, corrupt spans/hashes,
unresolved upstreams or registered conflicts cannot be bypassed with a stronger model.

## Evidence receipts and full history

`EvidenceBuilder.build_evidence(frame_ref, scope)` returns an `EvidenceReceipt`.
Only fully read and validated inputs produce a sealed S2 bundle. Failure retains
required/read manifests and issues with `bundle=null`. `complete` and `ready` are
separate: complete evidence can remain unusable while upstream state is unresolved.

M2 freezes the visible version manifest at preparation, including filler and empty
text, ordered by creation time, context ID, version and content level. Later
commits or backdated rows cannot enter that frame. Every read checks source seal,
manifest membership, ordinal/time, version/content level, ACL, hash, length and span.
Metadata recovery uses the same admission checks.

Pages contain required slots; chunks use Unicode code-point spans. Duplicated,
missing or reordered pages/chunks prevent completion. `validate_maintenance_receipt`
reconstructs the expected layout from the frame/watch and compares actual bundle
entries, rather than trusting two equally damaged lists. Sealing and consumption
both use this validation. Empty text still requires a successful read.

`reuse_m2_for_m3` validates and returns the exact M2 bundle reference without
rereading text or rechunking. Completion proves the declared scope was read, not
that no other relevant facts exist.

## Failures, accounting and downgrade

Local read retries are explicitly limited to supported connection, timeout and
serialization failures under the S2 retry policy, at most three attempts.
Missing sources, ACL or version/hash/span errors do not retry. Initialization does
not add an outer retry loop. New preparation has a new identity and retains failures.

Execution records and traces connect watch/report/graph/frame/snapshot/bundle,
versions, causes, required/allowed/read inputs, timing and actual local work.
Unpriced work and absent API usage remain unknown rather than zero.

Downgrading **012 to 011** removes the S5 triggers/index without deleting existing
causes, artifacts or ledger entries and without restoring freshness. Stop new S5
work and writes to watched sources before a downgrade. Historical sealed records
must not be rewritten to make old code understand newer kinds.

Regression coverage includes event-transaction visibility, partial initialization,
pending protection, cause/permission/version drift, complete evidence layouts,
retry recovery, unchanged M3 references and ordinary-role RLS. These contracts do
not establish live-model correctness or production throughput.
