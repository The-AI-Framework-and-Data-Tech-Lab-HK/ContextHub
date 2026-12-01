# S6: candidate generation, verification and guarded commit

This document describes internal knowledge research maintenance, following
[S5 evidence preparation](s5-maintenance-contracts.md). The current application
memory interface is documented in [Managed memory](memory-core.txt). Neither a
ready receipt nor an archived PASS result grants permission to mark content fresh.

## Entry points and profiles

`MaintenanceRunner(executor, config, base=..., strong=..., verifier=..., rules=...)`
runs a sealed frame. Models, endpoints, a single `{input_json}` prompt placeholder,
decoding, token limits, retry policies, prices, rules and deadlines are explicit.
All profiles share the same independent `FixedVerifier` configuration.

| Profile | Semantic actions after the common rule step |
| --- | --- |
| local/base-only | M1 with the base generator. |
| full/strong-only | Full-history M2 evidence with the strong generator. |
| adaptive | M1/base, then M2/base, then M3/strong reusing the exact M2 bundle; stop on success. |

The planner uses explicit cost identity and `targets/currency` units.
`single-target-count-v1` sets `U_max=1`, not a success probability or downstream
count. Eligible M2/M3 actions run when `1 - lambda_p2 * estimated_cost >= 0`.
Unknown cost remains `cost_unknown`. M1 and fixed controls bypass that price gate.
Mandatory evidence and state checks always precede price selection.

## Binding and proposals

Before each action, verification and commit, reread the frame/snapshot/receipt/
bundle/work, validate the actual evidence layout and recheck versions, causes,
permissions, registrations and deadline. Local omission may admit expansion;
missing evidence, unresolved upstreams/conflicts, drift or timeout stop work.
Invalid proposals or semantic FAIL/UNKNOWN may advance through the finite menu;
a verifier transport/parse failure does not justify bypassing verification by
upgrading the generator.

Work is claimed by CAS from pending to running. Only guarded commit can record
updated/unchanged; stopped work is unresolved. Event/target locking prevents a
new frame from replaying an exhausted menu or extending the earliest deadline.

| Sealed record | Binding |
| --- | --- |
| `ActionBinding` | Frame, receipt, snapshot, bundle, work revision, profile/action/config, original content and exact causes. |
| `Proposal` | S2 candidate, action, full `ProposalData`, model/rule identity and inputs. |
| `Verdict` | Proposal, hard checks, independent verification and reasons/citations. |
| `Continuation` | Prior/new frame and actual committed upstream proofs. |

`ProposalData` explicitly supplies l0/l1/l2, including null/empty values. Claims
cover each nonempty layer with contiguous nonoverlapping spans and supporting
evidence. S2 proposed content binds the same fields that will be written.
An unchanged proposal must match original content exactly and still justify all
claims and causes from current evidence; old target text alone is insufficient.

`DeterministicRule` supplies ID/version, required inputs, applicability and
execution. Inputs must be registered and read before execution. The first
applicable rule runs twice on immutable inputs under a deadline; mismatches stop.
Rules must have no model calls or external side effects. Timed-out Python threads
cannot be forcibly killed. A rule only proposes content and still requires the
same checks, verifier and commit path.

## Checks and independent verifier

`s6-hard-checks-v1` requires binding, manifest, current_state, sources, conclusions,
causes and rule checks. Missing/FAIL/UNKNOWN entries prevent commit. Sources bind
exact versions, content levels, spans, hashes and ACLs. Current evidence cannot
use stale intermediates; historical comparison evidence is distinguished explicitly.

The verifier receives the proposal, frozen bundle, allowed source metadata and
checks, without strategy tier, generator self-assessment, gold answers or labels.
Its call identity is independent from the generator. Applicability,
complete_support and conflicts_resolved each require PASS with valid citations;
support covers every claim and conflict resolution covers every cause.

`FixedVerifier.verify(..., frame=frame, binding=binding)` uses supplied identities
to start its independent `verifier-local` ledger entry before the first business
read. Database objects are still reread and compared; caller hints do not replace
validation. All local reads/writes belong to one metered owner. A failed start
prevents reads; a failed finish prevents issuing a commit permit. HTTP attempts
remain separately accounted, without duplicated local work or nested retries.

Three valid PASS results create a one-use in-process permit bound to the exact
verdict/proposal/check/action. `GuardedCommit.commit(verdict_ref)` consumes it.
Copied verdicts, archived proofs and old PASS objects cannot issue permits.
Permit loss leaves non-fresh state; it is not a persistent recovery queue.

## Commit transaction

Generation, verifier HTTP and retry delays occur outside the commit transaction.
Commit takes ordered SHARE ROW EXCLUSIVE locks on content/version/cause/relation,
permission, artifact, work and event tables, then repeats checks before writing.
These short table locks coordinate with existing writers that do not share an
advisory-lock protocol and also protect newly inserted causes/ACL entries. They
can serialize other tenants' writes; this is not a production throughput claim.
Lock waits and the final database-clock check obey the original deadline.

Updated content uses `ContextService.apply_system_content_change`, versioning and
modified events, including downstream protection from Alembic revision 012.
Verified unchanged content preserves its version and emits no artificial change
event. Both outcomes require exact support for every resolved cause. Only eligible
`s5:source_changed` causes from the root or actual upstream commits in the same
execution can be cleared; new or unknown causes block freshness.

Proof, CAS work outcome, content, causes and validity commit atomically.
`GuardedProof` schema v2 records actual expected upstreams, frame/receipt/proposal/
verdict, work revision and the real commit event for updates. Proofs remain audit
records in the existing table; S6 adds no migration. Business failure rolls back
and retains non-fresh state; independent attempt accounting retains incurred costs.
A later ledger failure must not falsely report a committed transaction as rolled back.

## Bounded continuation

`continue_after_commits(old_frame_ref, proof_refs)` can replace a waiting downstream
frame once, before its model menu has run. Proofs must be referenced by actual
successful work, match exact hashes and versions, share execution/root/watch/graph,
and belong to ancestors that remain fresh without unresolved causes. Updated
proofs also bind the actual modified event and its proposal/execution metadata.
An audit-only copy or unrelated graph's success does not authorize continuation.

Only changes explained by those committed ancestors may enter the new frame;
other version/cause drift is rejected. The old frame and topology remain sealed,
the new frame retains the original deadline, and the replacement cannot itself
roll forward again. This is not unbounded DAG scheduling or crash recovery.

## Validation and limits

Coverage includes `tests/test_maintenance_{candidate,hard_checks,verifier,planner,profiles,rules}.py`,
`tests/test_integration_maintenance_commit.py`, `tests/test_integration_s6_revision.py`
and `tests/test_integration_s6_bootstrap.py`. Use the explicitly isolated ordinary-role
database required by their fixtures. Tests cover real transaction boundaries and
mock-model outcomes, not live semantic accuracy or benchmark cost advantages.
All retry, unknown-usage and audit-only proof rules from
[S2](s2-core-contracts.md) continue to apply.
