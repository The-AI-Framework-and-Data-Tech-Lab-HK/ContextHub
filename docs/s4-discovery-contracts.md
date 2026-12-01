# S4: dependency adjudication and graph handoff

This document covers the internal knowledge research implementation. Current
application memory uses [contexthub.memory](memory-core.txt). S4 consumes
[S3](s3-discovery-contracts.md) artifacts and prepares graphs for
[S5](s5-maintenance-contracts.md); test configurations are not deployment defaults.

## Configuration and evidence

`DiscoveryService` combines `SearchService` and `AdjudicationService` under an
explicit `DiscoveryConfig`. Model, prompts, rules/aliases, plans, retry policy,
prices and total timeout are caller-supplied. Search and adjudication lambdas
must agree. Compared arms share exact current and prior extraction references.
The caller commits before using the sealed report reference.

Consume every page before pairing batch candidates. Local completion is not full
history, and maximum scope is not success. Missing comparable evidence or required
identity expansion invokes `SearchService.expand` within the fixed manifest.
New evidence starts a new adjudication generation; old traces remain recorded.
`read_evidence` repeats source admission, including during metadata recovery.

`Stage0Config` supplies versioned patterns, scoped aliases and mention locators.
Only explicit supported identities or incompatibilities produce deterministic
judgments; ambiguous positions or aliases remain unresolved. SAME expands
candidates without merging IDs. DIFFERENT does not delete factual-dependency or
explicit-provenance candidates. Rule quality remains the caller's responsibility.

## Adjudication

`AdjudicationService.judge` receives relation kind, both endpoints and admitted
evidence. The normal and challenge weak calls have separate identities and do not
share prior answers. Entity challenges swap endpoints; dependency challenges test
removal, modification and alternative-source counterexamples.

A missing-evidence response requests more reads before another judgment. Missing
premises at maximum scope remain pending. Judgments contain explicit citations,
derivation steps, exclusion grounds, conflicts and missing inputs. Checks bind
source/hash/version/span, read scope and prior-step references. There is no model
confidence field that can bypass these checks.

Two matching supported judgments may enter optional plan selection. Conflicts,
UNKNOWN or invalid support require strong review; call/schema failures remain
pending under the declared retry contract. INDEPENDENT requires explicit non-use
or a complete derivation excluding the upstream. Alternative support alone is
insufficient. Unconfirmed explicit provenance remains pending rather than being
discarded. Program checks validate evidence structure, not arbitrary language logic.

## Plans and graphs

The `s4-mandatory-v1` protocol retains mandatory weak calls, expansion and strong
review. Plans control optional strong work only after stopping conditions hold.
`choose_price` maximizes `q - lambda * c`, breaking ties by higher q, higher c,
then lexical ID; equality at the two-plan threshold upgrades. `solve_mckp` is the
small-menu reference search: one plan per item under budget, maximum q, then lower
cost and lexical order. Neither introduces benchmark labels into core decisions.

`materialize_propositions` creates stable, separate context/version carriers for
propositions, preserving text and source visibility. `NodeMapping` relates sources
to carriers; it is not a dependency edge. Confirmed edges point upstream to
downstream. Unknown or cyclic judgments remain pending. Prior extractions may
expand admitted historical sources into propositions.

`DiscoveryReport` seals configuration, current/prior extraction refs, history,
pages, mappings, adjudication generations, pending reasons and call IDs alongside
the S2 `GraphSnapshot`. A report containing pending entries is not a successful
graph. `read_graph_handoff` returns exact graph/mappings/adjacency for S5; it does
not invalidate or repair content. `assemble_graph_snapshot` rejects conflicting
versions, edges and cycles rather than merging unconfirmed candidates.

Configuration is stored as `canonical-json-text-v1` to preserve numeric identity
through PostgreSQL JSONB. Read it through `configuration_payload()`, which checks
the original configuration hash. Historical payloads and hashes are not rewritten.

## Evaluation and accounting boundaries

The Path A RQ1 runner and offline scorer live under `integrations/memebench/patha`.
Scoring retains failures, missing graphs, reversed paths and pending entries in
the denominator. A frozen path is covered only when actual node/edge versions,
direction, evidence and independent semantic step reviews match the reference.
Model DEPENDS output or reachability alone is not coverage.

The `patha-rq1-s4-v2` scorer binds witness source/turn/role to the original JSON
content-string coordinates. Supported fragments must intersect the correct turn
at valid escape boundaries; matching text in other turns or metadata is insufficient.
Coordinate checks do not replace semantic review.

Costs aggregate S2 attempt records, including failures and retries. Shared
extraction is attributable to each arm but counted once in actual batch cost.
Nested local work must not be double-counted. Unknown usage, prices and unpriced
local operations stay explicit. Mechanism validation with synthetic inputs and
mock transports does not establish live-model path coverage or cost advantages.
