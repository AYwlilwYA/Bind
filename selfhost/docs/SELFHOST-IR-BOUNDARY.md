# Independent schema-1 IR loading boundary (first self-host milestone)

The loader is deliberately not a source Bind compiler. Its only input is the
complete describe(Program) schema-1 JSON object produced by a compiler.
It does not accept a source graph or call lower(), describe(), or any source
checker. It uses generic JSON/Unicode/size utilities and its own closed
instruction/primitive-number tables. Its resulting Program runs in the
existing native VM and can be passed to the native artifact generator.

For the first milestone, admitted code consists of dense local values,
constants, lists/records, pure primitives, stable-slot calls, branches,
loops, explicit exits (including wrapped multiple exit reasons), and stack
operations. Imports, resources, context-dependent operations, closures,
invoke, generic type parameters, waits/events/tasks, mutation/heap
primitives and shared transactions are explicitly rejected until their
independent IR proofs are implemented. Effect mask must be zero and
requires_atomic/may_pause false, but those metadata claims are not trusted:
every instruction, including unreachable instructions, is checked against
the actual closed pure subset before execution.

Validation checks exact descriptor and opcode-specific fields; canonical
sorted definition and parameter IDs, dense definition/port/PC indices,
parameter-local alignment, unique local/exit identities, valid finite data
type descriptors and source-location metadata; all jump targets, call
edge permutations, enum/name/arity pairs, slot and exit indices. A finite
CFG worklist computes definite initialization (intersection at every merge),
stack height/category consistency and known data categories. It rejects
reachable stack underflow, wrong merged heights, possibly uninitialized
loads, reachable falloff, absent explicit exit, and known incompatible
primitive/call/return/condition categories. Multi-exit calls return the
explicit reason/value record, as in the V1.1 VM. Dead jumps to one-past-end
that Stage0 can emit after an explicit exit are structurally permitted only
when unreachable; reachable control cannot leave the definition.

This is a runtime safety gate, not a proof of source-level language
validity or business equivalence. An IR local does not carry source-level
type annotations, so source rebinding constraints belong to the actual Bind
checker. Equality is well-defined across runtime value categories. Dynamic
any and nested record/list element checks remain runtime properties and
normal VM call/primitive/return traps continue to apply. IR source paths
are preserved metadata, not independently authenticated source evidence.
Pure infinite loops may be admitted but cannot bypass dispatch budgets.

Resource boundaries: existing 64 MiB/2M-node/160-depth JSON envelope;
4096 definitions/locals per definition, 20k instructions per definition,
200k total instructions, 16k operand stack, 16M stored abstract categories
per function, 200M analysis category-work budget. Each type descriptor is
bounded to 16384 nodes and 1 MiB. Explicit limits prevent accidentally
accepting giant verifier allocations as normal compilation.

## Common added pure primitives

- keys(record): sorted UTF-8/binary key order, immutable list of text keys;
  has(record,text): existence, independent of stored unit/false.
- put(record,text,value): insert or replace; put(list,i64,value): replace
  at existing in-range index. Neither mutates its input; drop_key is
  persistent deletion and is idempotent for an absent record key.
- is_i64/is_bool/is_text/is_unit/is_ref: exact runtime category predicates.
- slice(text|list,start,end): strict nonnegative half-open indices; text
  indices count Unicode scalar values, not bytes.
- i64_text: decimal; text_i64: exact signed i64, optional minus, no plus or
  whitespace, leading zeroes permitted, overflow explicit.
- text_bytes/bytes_text: UTF-8 conversion, exact i64 bytes 0..255, strict UTF-8
  on decoding. No pointer/handle conversions.
- json_text/text_json: generic deterministic JSON serialization/parsing,
  Ref rejected at serialization. No Bind source meaning.
- join_text(list<text>,separator): linear construction after logical output
  byte preflight; useful for large generated source artifacts.

These are ordinary operations shared by the VM and AOT. The old numeric
primitive positions are unchanged; additions are appended. Value growth
and JSON byte expansion are checked before materializing the expanded
result. They do not implement checker/lowerer/linker/codegen semantics.

The independent unit tests/test_selfhost_ir.cpp is also built in a minimal
binary with json/selfhost_ir/vm/value_ops/heap/ffi and its existing trusted
C provider, without frontend.cpp. nm confirms no bind::lower symbol in that
binary. Stage0 compiler-seed translation and later Stage1/2 compiler output
checks are distinct tests, not substitutions for actual fixed-point builds.
