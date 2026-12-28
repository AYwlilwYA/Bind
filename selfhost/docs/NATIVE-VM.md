# Native translated execution

The C++20 frontend produces one checked Program with stable IDs and dense native
instruction/slot indices. VM construction prepares literal values, ordered
record/invocation keys and runtime type descriptors once. Pending and active
VMs share these immutable prepared tables for the identical Program object;
the shared cache is weak, not an extra revision pin. No source JSON AST is
interpreted at dispatch. Each Bind call has independent locals, operand stack,
PC, generic witnesses, context identity and revision pin. Calls are iterative
in an explicit frame vector, not C++ recursive calls.

A normal uncaptured local is a direct immutable Value. Capturing a local
promotes it to an explicit heap binding cell; reassignment changes that cell,
whereas unbind detaches the slot and later bind creates a new one. Closures
pin the Program/revision and capture cells, independently of subsequent
versions. Record/list Values share immutable snapshots; get/read do not copy
entire containers. roots() exposes roots for a stopped machine, including
aliases, operands, pending scheduler requests and retained result. A global
safe-point collection must also include all other VM/queue/checkpoint/cell
roots. A host-retained Ref needs an explicit root; exported symbolic handle
JSON is inspection only, never importable authority.

The synchronous call driver is VM::call, or start/run_slice/resume for
the same resumable machine. Native scheduler operations yield Pause requests
to the separate scheduler; synchronous call cannot pretend a missing
scheduler resolved them. Checkpoint is at AtomicBegin, retry restores
continuations and local values but does not restore consumed steps or context
IDs. Lexical aliased reads are snapshotted before retry; changing or unbinding
an aliased heap slot inside a shared CellStore transaction is conservatively
rejected. Shared transaction commit and scheduling belong to the scheduler,
not the interpreter. No external side effect rollback is claimed.

Shared value operations (src/value_ops.cpp, include/value_ops.hpp) are also
linked into the AOT artifact, without VM dispatch. Integer arithmetic is exact
i64, with widened checked intermediate results, truncating div/mod, explicit
zero/overflow/bounds/type traps and UTF-8 codepoint text length. The step count
is native bytecode dispatch including the trapping instruction; it is not the
frozen Python interpreter's source Tick count. Default VM frame limit 65,536,
dispatch limit 10,000,000; AOT native stack can use a narrower explicit frame
limit. Values are capped by logical 2,000,000 nodes, 64 MiB estimated bytes,
192 nesting; the runtime type witness limit is 16,384 nodes, approximate
1 MiB, 160 nesting and 1,024 generic bindings. Logical limits are not exact RSS
or elapsed-time guarantees. Append/concat/type substitution check predicted
logical growth before the expanded copy. Host boundary inputs and resumed
values are validated, including foreign/reclaimed heap handles.

Native runtime closure signatures check concrete remaining argument types
and return types (including explicit exit wrapping), not only port identity.
Captures infer generic types; known erased incompatible closures reject.
Erased data-cell generic witnesses include their current content type, not
arbitrary any. This intentionally rejects known mismatches accepted by the
frozen Python reference. Explicit dynamic any remains compatible, not a
proof of a concrete contract. Fully erased closure generic inference is
opaque closure-kind, and nested higher-rank dynamic quantification is
conservatively exact; no unrestricted polymorphic guarantee.

Test: compile tests/test_vm.cpp with src/vm.cpp, src/value_ops.cpp,
src/heap.cpp, src/json.cpp, src/frontend.cpp and -Iinclude -pthread. Run with
the frozen VR examples directory as its optional argument to exercise the
unchanged legacy closure and scanner JSON graphs.
