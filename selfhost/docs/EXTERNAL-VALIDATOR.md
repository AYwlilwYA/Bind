# Independent publication validator (V1.1)

The program's type checker answers whether the graph is structurally legal.
The independent validator answers a separately specified question about the
candidate. They are sequential gates, not interchangeable declarations.

## Host API

```cpp
ValidatorPolicy approved = {
  "approved-rules-v1",
  [](const ValidationCandidate& candidate, const ValidationControl& control) {
      control.checkpoint();
      // Inspect candidate.graph (shared_ptr<const Json>) or actually run
      // candidate.program (shared_ptr<const Program>) in an isolated VM.
      // Return true only when the independent checks pass.
      return independent_check(candidate, control);
  },
  std::chrono::milliseconds(5000)
};
VersionStore store(graph, approved);
auto revision = store.bind(path, replacement, expected_revision, false, stop_token);
auto receipt = store.validation_receipt(revision);
```

Policy registration is **host authority**, not a field in a Bind source graph.
The callback receives immutable graph and checked executable pointers, store ID,
parent revision, candidate revision, canonical graph SHA-256, exact snapshot
SHA-256. It cannot supply its own receipt. Wrong types, invalid source, interface
compatibility and other structural checks still run; `allow_incompatible` does not
disable business validation. A policy cannot be changed on a live store.

Constructor, candidate bind (including null unbinding), rollback and protected
restore invoke the configured validator. A null unbind with no matching overlay
is a no-op, not a new publication. Every actual revision takes a snapshot of the
current parent and next revision under lock; whole graph lower and independent
checks run **outside** the lock. Final admission rechecks deadline/cancellation
and compares parent/next under lock, even if the caller omitted expected
revision. The accepted immutable snapshot and receipt are inserted together;
any rejection, exception, stale candidate, cancellation or expired deadline
leaves HEAD unaffected by *that candidate*. Competing successful publications
remain legitimate. Rejected drafts do not consume revision numbers.

Same-thread read-only reentry (pin/current/export) is allowed. Nested mutation
of the same store (bind/rollback/collect) from a validator is rejected, even if
the callback catches that error. Cross-thread concurrent candidates may execute
the callback concurrently; host validators must be read-only and thread safe.
Cross-thread side effects, malicious native memory writes, a self-deadlocking
callback or callback-created threads are outside this trusted SDK contract.

Stable errors: `E_VALIDATOR_REJECT` (false result), `E_VALIDATOR_THROW` (callback
exception), `E_VALIDATOR_TIMEOUT`, `E_VALIDATOR_CANCELLED`,
`E_VALIDATOR_REENTRY`, `E_VALIDATOR` (bad/unknown/missing policy or receipt),
`E_VERSION` (stale structure); normal lowering errors remain their own codes.

Timeout uses a steady-clock deadline for independent validation and publication
admission, starting after structural lower. Cancellation takes std::stop_token;
`control.checkpoint()` is cooperative, with checks also before/after callback and
immediately before CAS. A late success cannot publish. Stop/deadline observed
before final admission rejects; a request racing after that point cannot undo
a completed publication. A noncooperative native callback is not killed, and
the call itself need not return promptly. No abandoned worker, uncontrolled
thread detachment or preemptive cancellation is implied. An untrusted or
possibly hung validator requires process isolation, not this SDK.

## Snapshot and restore

For an unconfigured store the old nine-field schema-1 envelope is unchanged.
A protected snapshot has one additional field `validator` whose value is the
host-generated receipt: id, accepted status, store ID, parent and revision,
content hash, snapshot hash. The snapshot hash covers the canonical original
eight-field envelope (excluding transport hash and validator receipt), including
base and exact overlays so equal resolved graphs with different future unbind
semantics do not share an identity. The transport hash covers the receipt too.

Protected store identities use `p:<SHA256(policy id)>:<random 128-bit
nonce>`; an ordinary legacy identity remains the original 32 hexadecimal
digits. The marker itself makes a receipt mandatory; removing the receipt and
recomputing the unkeyed transport hash cannot restore the same protected store
as unprotected. Matching explicit trusted policy ID is required by both marker
and receipt. Restore always freshly validates the reconstructed graph/version
and checks that the resulting receipt matches the transport receipt.

An unprotected legacy envelope can be explicitly adopted into a **new protected
identity**, with a fresh nonce and successful validation of that exact graph
and revision. It is not an in-place policy change. When restoring an existing
authoritative store, the host can supply its independently pinned expected
identity as the fourth argument of `restore_snapshot(envelope, policy, stop,
expected_store_id)`; a different identity is rejected. A legacy adoption must
not use the old identity as an expected identity.

The policy identity is a trusted versioned registration, not a signature;
source bytes, hashes and receipts are not cryptographic authentication against
an actor able to replace/re-hash an entire file. A relabelled file may present
a different unprotected store, not the same pinned protected identity. An
application that requires business policy and identity must configure both
independently at its authoritative publication boundary, not trust an
unverified source to declare whether checks are mandatory. This does not
authenticate source authorship or prevent replay/rollback of a valid older
snapshot with the same identity; the embedding application must pin an
expected revision/hash or maintain its own monotonic durable head.

This is the in-process VersionStore/CLI publication gate, not a new durable
distributed CAS service. Existing unprotected durable version transport is
compatible. The separate DurableRuntime does not yet expose a protected-policy
registry; protected envelope restore is rejected rather than silently dropping
validation. A caller with arbitrary native SDK access can instantiate a
separate unprotected store, not bypass the fixed policy of an existing one.

## Real independent inventory rule

The CLI-registered `inventory-capacity-v1` is an independent C++ finite-domain
oracle, not a Bind function the implementation can overwrite. It checks the
actual native VM `reserve(stock, requested)` for stock 0..10 and requested
-2..10 (143 input pairs), using small deterministic step/frame budgets and no
host registry, scheduler, imports, shared mutable state or external effects.
A valid small request (1..4) must be accepted if stock suffices. Requests 5..8
are discretionary. No request above 8, nonpositive, or above stock may be
accepted; accepted and rejected outputs must have exact held and available
values. The oracle does not inspect the implementation's cap constant to
derive expected behavior.

Example graph `examples/validator_inventory.json` starts with cap6. Cap4 is
a legitimate change. Cap9 or cap3 is well-typed but independently rejected.
The graph and policy are separate. This is evidence over the **143 enumerated
inputs**, not a proof over arbitrary i64, arbitrary policies or arbitrary
business systems. The actual check may stop at the first counterexample.

CLI (explicit host registration):
```sh
build/bind snapshot examples/validator_inventory.json --validator inventory-capacity-v1
build/bind bind examples/validator_inventory.json --path '["defs","reserve","body",0,"value","value"]' --value 4 --expect 1 --validator inventory-capacity-v1
# same command with --value 9 -> E_VALIDATOR_REJECT, no candidate snapshot
```
