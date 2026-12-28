# Checked compiler authority through native VersionStore and SQLite durability

**Independent staging, no changes to the shared Wave3/Wave4 source.**
The migration reuses the existing implementation of VersionStore and
DurableRuntime: overlays, immutable graph/program pins, compatible signature
checks, reentry/validator handling, optimistic CAS, root/version indexing,
SQLite transactions, inbox/outbox, provider reconciliation and lease
algorithms are not replaced by a toy store or new interpreter.

## Proof boundary

The application host chooses a compiler identity and expected **canonical**
compiler-descriptor SHA-256. The provided policy runs the actual pure
Bind-written Wave4 compiler graph in an independent verified IR VM, with a
20-million-dispatch budget and cooperative deadline/stop checks every 4,096
dispatches. This is the *bootstrap compiler itself*, seeded by the previous
Stage0 compiler once:
```text
source: ../bind-selfhost-v2/compiler/wave4-drafts/lowerer.json
compiler ID: bind-wave4-bootstrap-v1
seed raw descriptor SHA-256:
  c1090df51124ecb2ddb47c483bf764c54c5533bb9bd350f6472e99affad6ee59
pinned canonical descriptor SHA-256:
  6a7e1caf9defcaff48d6fdf365f6623287e9b2afb03359b1bc7cc11f5734112f
72 functions, 11,424 checked instructions, zero effects/imports
```
This seed is independently checked before use. The runtime never uses
Stage0 source lowering of the **target** graph. The targets are source data
arguments to the Bind-authored compiler. The compiler callback returns
descriptor JSON, not a self-certified Program. The independent expanded
`load_selfhost_ir` validates it and constructs the only executable target.
The two checked-only test executables have **no** C++ `bind::lower`,
package linker or Stage0 AOT compiler symbols; legacy fallback is explicitly
compiled out using `-DBIND_CHECKED_IR_ONLY`.

Actual outputs of live compilation of original/revised legacy closure graphs
and original payment graph match previously independently generated
Bind-authored IR descriptors exactly. This is not by itself proof of a
complete native self-host compiler fixed point.

## Authority and persistence contract

A new optional host `CompilerPolicy` activates schema2 snapshots:
```
schema: 2
store_id, revision, parent, base, graph, overlays, content_hash
compilation:
  id                 # host-pinned compiler version identity
  compiler_hash      # host-pinned canonical compiler descriptor digest
  source_hash        # canonical resolved source graph digest
  ir_hash            # canonical checked descriptor digest
  ir                 # actual emitted descriptor
validator:
  id,status,store_id,parent,revision,content_hash,snapshot_hash
transport_hash
```
The host supplies compiler callback+identity, independent validator and, on
restore, the intended protected store_id. The independent validator runs
against the actual loaded candidate Program, never the historical claim,
and its snapshot_hash covers compiler evidence and original existing
base/overlay semantics. Checked mode requires this protected independent
validator policy. Source/IR/compiler hashes cannot install new authority.
The metadata in the separate annotation sidecar is not source graph, source
hash, compiler input, IR digest, or executable revision data. The snapshot
content/source hashes therefore refer to the canonical executable source,
not note text/anchors.

Restore verifies complete transport digest and source digest, reconstructs
the source from base+overlays, recompiles with the host-pinned compiler,
independently validates IR and compares **the complete resulting descriptor
and evidence**, then runs the independent validator again. For checked
snapshots, both matching compiler and host-supplied protected store pin are
mandatory. Coherently rehashed unrelated valid IR, authentic forbidden
programs, missing independent validator, wrong compiler/store and schema1
downgrades all fail closed. No rollback or stale competing candidate is
admitted without the original final CAS.

The checked SQLite journal is additionally pinned to exact protected store
and compiler/validator identities in host-supplied policy. Raw source or
legacy snapshots cannot enter it; a checked journal cannot open using the
legacy/default policy. The journal must begin at revision1, and later
publication follows the exact parent revision and monotonic increment
(idempotent publish of exact head is allowed). Every stored version is
recompiled and validated on process reopen **before dispatch of pending
outbox or provider action**, with explicit 256 versions / 128 MiB aggregate
stored snapshot bound (logical/storage bound, not exact RSS). The full
content-addressed accepted snapshot is the cache key; active/incomplete
work must have a retained version. Existing version pinning and GC semantics
are preserved. The whole checked snapshot is also transport-size validated
before admission so no oversized unrestorable snapshot is published.

The current implementation trusts the configured host compiler and
validator callback and the local SQLite database for journal integrity.
Hash/recompile protects *source/IR/snapshot correspondence*, not arbitrary
malicious filesystem rollback or an adversary with permission to rewrite all
host policy and journal data. Compiler callback/deadline control is
cooperative; the provided binder VM has bounded dispatch, arbitrary trusted
host callbacks are not forcibly terminated. Runtime engine binary upgrades
must be explicitly managed; the record pins compiler descriptor/version and
target IR, not every possible future VM semantic implementation. The normal
OS files/permissions and old writer-lock/durable WAL/FULL semantics remain.

## Actual independent results

`./build.sh` rebuilds checked-only tests using previously frozen audited
runtime/loader objects (from `../bind-selfhost-v2-ir-cli-probe/build`).
`./build/test_checked_versions` and
`python3 tests/test_checked_durability.py NEW_EMPTY_OUTPUT_DIR` perform the
actual tests. Recorded final evidence is under `evidence/`.

**37 VersionStore assertions PASS**:
- Actual existing registered inventory-capacity-v1 independent validator,
  same original 143 pairs per candidate, accepts cap6→4; cap3 and cap9
  rejected despite successful Bind compilation. Authentic denied IR plus
  forged accepted receipt still rejected. Correct protected transport
  recompile succeeds; wrong compiler/store, missing validator, coherent
  unrelated-IR forgery and schema downgrade rejected. Invalid/stale/cancelled
  candidates leave head unchanged.
- Two real concurrent compilation+validation candidates both reach the
  original validation barrier, exactly one CAS succeeds, one E_VERSION.
- Real source hot-binding of legacy F base +1: descriptors for both
  exact source snapshots match the independent actual prior Bind outputs.
  Old already-paused closure returns1285; previously created old closure
  returns16; new version returns17. Program pointer+revision pin exact;
  GC live0 and old store revision reclaimed only when unused.

**73 SQLite/process assertions PASS**:
- Actual Bind compiler emits both original payment graph and approved
  one-attempt revision; independent finite payment oracle rejects limit4.
- Two real independent SQLite databases (journal + local synthetic
  provider). Old pinned root begins before hot publish; new root begins
  under new revision. After external submit and before acknowledgement
  a child process exits71; independently observed pending outbox while
  simulated provider request/debit already durable. Restart recompiles
  three source candidates (base + two graphs) and validates two protected
  versions, then resumes from event boundaries.
- Second actual child exits71 before local event transaction commit; direct
  SQLite check shows two pending inputs, no durable intents, no provider
  effect. Recovery runs event from committed state, not a fabricated stack.
- Both failures recover to exact version-dependent outputs: old requests
  0/3000/6000 and unknown9000; new request0 and unknown3000. Completed root
  state released/null, one set of front/reconcile outputs per root, two
  simulated debits only and independent balance997600. Additional reopen
  preserves exact output and provider ledger.
- Whole coherent DB snapshot mutation negative: replace valid new-source
  IR with valid old IR, recompute IR digest, snapshot hash, accepted validator
  receipt, transport digest, version ID and references/current head. Reopen
  still rejects E_COMPILER before any additional local provider effect.
- Wrong compiler/default authority startup reject; stale publication and
  raw source publish reject; unresolved old unknown operation retains exact
  version. Independent direct SQLite integrity/table assertions, no hidden
  source lower and no reconstruction of arbitrary live coroutine/task stacks.

Payment provider was the *existing separate local synthetic provider*;
all currency operations are fictitious. No network or real payment action.

## Migration path

`patches/checked-version-durable.patch` is an unapplied text patch for
`include/{versions,durability,checked_compiler}.hpp` and
`src/{versions,durability,checked_compiler}.cpp`. In the normal build the old
schema1 constructor/source path remains the default; explicit checked
policy enables schema2. The checked-only build excludes source lower from
all new entry points. Existing protected validation semantics remain
stronger, not optional. Migrating an old source project into checked mode is
an explicit new authorized protected VersionStore created from its approved
resolved source graph, recompiled and independently validated; it receives
a new store identity. Do not relabel an old snapshot or invent an omitted
IR/compiler receipt. This probe does not migrate existing live legacy
journal rows/unknown operations to a new compiler: keep their old trusted
runtime/store running to reconcile, or perform a future explicit verified
migration. Only new checked journals created from revision1 are admitted.

## Unmodified legacy default regression

The same staging versions/durability source was separately built **without**
`BIND_CHECKED_IR_ONLY`, linked with the original Stage0 frontend for the
existing legacy route only. Original unchanged `test_validators`,
`test_heap_versions` and `test_bindc_versions` native suites all passed;
this covers original validator rejection/receipt/timeout/reentry/CAS,
100,000 nested values, 20,000 cyclic heap objects, 5,000+5,000 old/new roots,
real C ABI and historical snapshot restore. The unchanged full
`test_native_durability.py` suite ran **19/19 tests in 10.221s**, including
200 key-order permutations, old timing oracle, actual process kills,
leases, outbox/ingress replay and old version export/recovery. The old
unchanged example worker contains an unused helper warning under -Werror;
only that warning was demoted for the legacy regression build. New checked
sources were built with -Wall -Wextra -Werror. Logs:
`evidence/legacy-default-regression.log` and
`evidence/legacy-durability-regression.log`.
