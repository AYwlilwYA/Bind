# Resumable native AOT (v1)

Explicit opt in: `bind compile GRAPH OUTPUT --scheduler`. The old synchronous
`bind compile GRAPH OUTPUT` keeps its direct native call stack and rejects
scheduler/foreign instructions. Neither mode falls back to another backend.

The asynchronous backend compiles the **same checked lowered Program** to C++
functions `bind_resume_fn_N`. Every function uses one resume-label switch at
entry and static labels/branches thereafter; checked integer operations are
emitted as native `checked_binary` with constant operation. The generated
metadata contains only stable definition/port IDs, types, locals, imports and
derived effect summaries; **all Function.code arrays are empty**. A distinct
immutable resolver pins the exact Program and generated function table. No
source JSON, bytecode image, instruction decoder, or frontend is needed in the
artifact. The explicit activation/frame/heap kernel is reused to avoid a second
inconsistent implementation of closures, calls, type checking, atomic rollback,
resume and resource accounting. It is compiled with `BIND_NATIVE_ONLY`, excluding
its bytecode dispatcher. At Call/End/Pause the native function returns control
to that shared kernel; resumes enter the saved native label. No instruction
is passed to `VM::step`. All scheduling/transaction effects go to the same
scheduler as translated mode. Foreign calls are routed through the trusted,
explicitly granted C ABI adapter, never raw pointer reinterpretation or dynamic
loader supplied by the graph. Default denies them. The exact Makefile-built
`build/c_provider.o` linked into the compiler/VM is reused in the standalone
artifact: its build-time SHA-256 is embedded in the compiler, compared against
the actual provider bytes read, copied unchanged to the private linker input,
and recorded as `provider.object_sha256` with ABI/version in the artifact
receipt. Missing or mismatched object is `E_BUILD`, not a silent source
rebuild. This is exact object reuse, not a claim of equal final relocated ELF
bytes; addresses/relocations and linker dead stripping may differ.

Artifact flags: `--entry ID`, `--args JSON` or `--args-file PATH` (regular file <=64 MiB), `--cells JSON`, `--post JSON`,
`--cancel JSON` (root cancellation envelopes with delay/optional priority),
`--until MS`, `--budget N`, `--max-turns N`, `--revision N`, `--quantum N`,
`--allow-host builtin-c`. Flags have explicit values. Initial cells are named
JSON values; posts have event/value and optional delay/priority/allow_expired.
Default version is 1, default quantum is 1 (preserves existing scheduler's
exact instruction-level interleaving). A larger explicit quantum runs
continuous compiled regions until credit, calls, returns or scheduler pauses;
this changes the interleaving domain and is **not a promise of identical
outcomes under different quantum settings**. Runtime result includes actual
native callback entries, successful instruction ticks and maximum region
length. Distinguish this from translated VM step counts; native compiled ticks
are comparable to translated instructions, not frozen Python AST tick counts.
`--revision` labels execution of this immutable program, including nested
closures/spawn/commit receipts. One independent ELF has one compiled program;
there is no automatic hot compilation or arbitrary new-revision fallback.

Supported: pure computation, typed stable calls/closures/generic erasure,
container values, heap values in the same supported runtime, conditional/loop
control, waits/emits, group create/spawn/seal/join/cancel, virtual time, shared
cell reads/writes and atomic checkpoints. External effects cannot be retried in
atomic regions. Foreign adapter compatibility is restricted to the registered
BindC manifest and explicit grant. No generic DSO auto-import, arbitrary native
pointer exposure, persistent operation journal re-entry, or OS-thread async
scheduler claim. Old sync AOT remains the direct-stack baseline. Frames limited
1..256 as the current public compile interface; async runtime uses explicit
frames but has not yet exposed a higher independently validated bound. Generator
rejects >200k instructions total, >20k per function, >16MiB aggregate metadata,
>128MiB emitted C++; GCC time/RSS are not a language guarantee. Native artifact
runs an isolated local program, not an untrusted-code sandbox.

### Large receipt boundary

`experiments/async_aot_pressure.py` generates the unchanged ordinary/waiting
frozen VR graphs (1493/1574 bytes; their SHA-256 matches the original
translated pressure experiment) and compiles each through the real CLI. Both
execution and complete JSON receipt are constrained to 768 MiB address space
and 120 seconds per run. Every row is independently checked after receiving
the complete artifact output. Initial unoptimized transport attempted to
retain several copies of the 100k-row JSON tree and failed with `E_RESOURCE`
after the expected native ticks; that failed evidence is retained in
`experiments/async-aot-pressure-before-transport-fix.jsonl`. The revised
transport serializes one field at a time, releases each intermediate tree and
retains only the complete output string, including the distinct raw outcome
and portable wrapped value. It emits no success prefix before the entire
receipt validates; a write failure returns nonzero. The repro's corrected
results are in `experiments/async-aot-pressure-results.jsonl`. These figures
include actual exported JSON, unlike v0's internal row-check-only benchmark.

## V1.1: authenticated C-origin callback events

A new explicitly granted event capability is mediated by the same checked
`ForeignCall` instruction and scheduler in translated and native-compiled
modes. No dynamic native function-pointer resolution or new interpretation
loop is introduced. The actual C11 event provider executes the checked input
computation, invokes the trusted typed mailbox sink on a real C thread and
joins that producer; virtual delay, authority deadline and delivery remain
scheduler decisions. The native artifact accepts `--allow-callback
builtin-c.i64` independently of `--allow-host builtin-c`. The reserved event
namespace cannot be forged by ordinary Bind emit or ordinary host post.
A callback request can only target its issued context/version/event identity;
the sink validates ticket, exact payload type, deadline and one-shot state.
A timeout or cancellation does not impersonate successful callback delivery.
A callback return/receipt is not an arbitrary untrusted raw function pointer
or transparent cross-process continuation recovery.

As with the original synchronous C provider, the async artifact now links the
**exact trusted precompiled `event_provider.o`** used by the CLI. Both provider
object digests are embedded at CLI build, checked against bytes on disk, and
those identical bytes are privately staged as linker inputs; missing/altered
objects fail closed with E_BUILD. The actual callback provider machine code is
not recompiled from source at artifact construction. The compile receipt
records `trusted_event_provider_sha256` and the artifact records
`callback_provider.object_sha256`/grant plus the common scheduler's `callback`
statistics when granted. Existing `provider` receipt and default-denied policy
are unchanged. The ordinary synchronous AOT path retains explicit foreign
boundary rejection, so callback-capable graphs must use `compile --scheduler`.

Reproduce after clean build:

```
build/bind compile examples/native_callback.json /tmp/bind-callback-elf --scheduler
/tmp/bind-callback-elf --args '{"input":7,"timeout":8}' --allow-callback builtin-c.i64
python -m unittest discover -s tests -p test_aot_v11.py -v
```

The same example includes `cross`, where a real callback belongs to the
inner frame and a separate outer frame waiting for the same reserved event
must time out. The tests exercise unauthorized requests, cancellation,
expired/timed-out subscription, arithmetic overflow, wrong argument type,
forged origin, atomic effect prohibition and both provider hash gates.
The separate CellStore SDK savepoint API does not make source-language nested
`atomic` legal. Compiled helper calls share the actual enclosing transaction,
and a failing outer activation publishes no part of those writes. Nested
language syntax remains rejected by the common frontend.
