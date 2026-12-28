# V1 shared activation kernel

The bytecode interpreter and generated resumable CPU code share the same
activation stack, operand/local slots, closure pins, type checks, errors,
foreign-capability boundary, checkpoints and scheduler. Each compiled
function has a NativeEntry; a resume switch selects a saved native label,
then statically generated branches and arithmetic execute, not an instruction
fetch/decode loop. NativeFrame only exposes kernel primitives; it does not
accept an Instruction or source AST. Call, End, explicit Pause and scheduling
quantum exhaustion return to the kernel. In a native-only build
BIND_NATIVE_ONLY excludes VM::Impl::step entirely. A generated artifact may
omit all Function.code instructions and retains only checked metadata and
static constant values. A NativeResolver must return a code table pinned to
the exact immutable Program object; absent/mismatched entry is an explicit
error, never interpreter fallback. Existing frames retain their code-table
and definition pin. The standalone artifact does not on its own load
arbitrary replacement code modules.

Default scheduler quantum=1 preserves the bytecode dispatch interleaving
used for exact comparisons. Larger explicitly chosen quanta allow a compiled
region to execute consecutive instructions and reduce scheduling overhead;
task interleaving and conflicts can change. The scheduler reports actual
native entry count, longest native region and selected quantum. The dispatch
budget belongs to each root execution tree, including spawned workers and
transaction retries, not a fresh allowance for every child. Issued commits
are retained even if a later budget/other failure terminates the root.
Timeout of an ordinary nested call propagates cancellation to the calling
root, rather than pretending the root itself was the expired activation.

An imported ForeignCall is an external capability boundary. The graph
references a stable import ID with checked signature, package/version/ABI and
operation; it cannot name a native address, file path or arbitrary symbol.
Both native code and bytecode issue the same request, validate declared
input types, and resolve only through a host-provided HostRegistry. The
registry must independently admit the exact import contract and authorized
operation. Public VM.resume cannot counterfeit a foreign result; the
one-shot pending request is consumed before calling C, the return Value and
runtime type are checked, and failures are terminal. With no explicit
registry the call is rejected. The scheduler and direct heap-mutating kernel
operations check current/ancestor activation eligibility and cancellation;
an expired activation may reconcile an authorized late event but may not
initiate a foreign operation or mutate a data cell through a newly opened
helper. Atomic transactions reject host effects and cannot commit after
expiration. The real OS-thread worker adapter intentionally does not dispatch
event/foreign pauses; its transactions have their own cancellation gates.

The built-in C provider is compiled from C11 source as a statically linked
capability implementation. No dynamic library is automatically loaded and no
pointer may enter Bind JSON. The registry owns bounded marshalling and typed
opaque resource lifecycle; returned handles are traced by Heap. Native C is
trusted, explicitly registered, and cannot be forcibly interrupted halfway
through by this in-process runtime. An adapter failure after a real external
effect does not prove the external effect was rolled back and must not be
automatically retried. Persistent external-outbox/reconciliation and process
recovery are separate from this in-memory invocation boundary.

The V0 native VM resource limits and strong dynamic closure/generic checks
remain. Added typed resource identities match the actual registered heap kind,
not a forgeable record. Scheduler event payloads also reject foreign/stale heap
handles at admission. All old JSON transport/code paths remain explicit:
runtime handles are inspection-only symbols, not import authority.

Testing is through the checked JSON graph and public VM/Scheduler APIs.
The small static continuation in test_vm.cpp is an ABI unit test, distinct
from the independent generated-ELF tests in test_async_aot.py.
