# Bind.Merge@1 — typed three-way merge as a composable ordinary language construct

This new ordinary generic function is absent from the V24 Std9 map exports.
It complements map.diff with conflict-aware reconciliation:

  merge.three_way<T>(base: Map<T>, left: Map<T>, right: Map<T>, limit: i64)
      -> Result<Map<T>, MergeError<T>>

For each key: if both edits agree, take the shared value; if one branch
remains equal to base, take the other; otherwise report a conflict including
the base, left and right value as Option<T>. A missing key is None, separate
from a present value containing any union case (even an explicitly Absent
variant). A deletion-vs-modification is a conflict. Independent edits and
identical simultaneous additions/deletions compose. An Error contains only
conflict witnesses or a limit error, not any tentative merged map.
This does not grant approval, commit a workspace, or claim equivalence of
business intent. The caller still owns an independent business rule/gate.
The operation is pure over immutable values, no arbitrary host effects,
no new syntax, core opcodes, or fallback.

The implementation uses ordinary generic functions, Map<T>, explicit tagged
Option<T>, nested Result and record witnesses, exhaustive match, local loops
and ordinary key operations. Generic equality works on the actual typed
payload, not its textual spelling. The limit bounds the number of entries
summed across three inputs (0..4096), not deep payload sizes; VM instruction
and memory limits still apply. Error order is deterministic over the
sorted keys of base then unseen left/right keys. This is key-wise value merge,
not recursive per-field merge or general version-control semantics.

## Evidence

53 cases were precomputed using an independent Python reference over immutable
dicts, with a unique missing sentinel. Every case ran on unmodified V24
public package CLI, independently admitted exact checked IR, and directly
generated native AMD64 ELF (3 separately compiled application entry points,
53 actual native executions). All 53 source/native/IR results and instruction
counts match; all 53 also match independent expected outcomes. Includes all
27 single-key three-state combinations, multi-key simultaneous changes,
unicode keys, independent edits and conflicts, nested Sum/record values and
nested Sum/Map values; explicit input bound and resource errors. Six negative
controls (three type errors, three budget traps) confirmed equal fatal refusal
in source/native. No dynamic closure or unverified SDK gates, no changed
compiler runtime, no claim of general concurrency safety or arbitrary
automatic merge. Existing native toolchain is unchanged.

Example: in the config fixture, one branch changes editor.threshold from
50 to 70 while another changes sync.enabled to false; the sandbox entry
remains unchanged. Altering the same editor key differently yields typed
Conflict witnesses without returning a candidate. These are synthetic
business-shaped inputs, not approval to apply actual user data.

Separate observed engineering gap: archived original mother bundle translates
under exact default core to schema1 with 115 reachable functions and 20,815 IR
instructions; current public native compile refused E_PIN because the exact
IR exceeds 1 MiB. The archived mother remained unchanged and no attempt was
made to relax or bypass any cap. This is a future compiler-scale task, not
evidence that this new library resolves that gap.

## Reproduce
From a fresh copy, rename the shipped evidence directory out of the way,
then run `python verify.py /path/to/Bind-V24`. To re-create the ordinary
source objects use `python build.py new-generated` and create its exact
local lock with V24 library_lock.py. No old source or approvals are modified.
