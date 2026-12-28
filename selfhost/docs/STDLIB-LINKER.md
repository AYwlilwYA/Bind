# Independent package linker in Bind

`compiler/linker.json` contains 17 ordinary Bind definitions implementing
package data linking; the mechanical `compiler/stdlib_linker_graph.py`
only constructs those source objects. Entry `link(source:any)->any` returns
the linked graph or structured `{ok:false,code,path,error}`. Nothing in the
graph calls the native linker/checker, reads files, invokes shell/provider
capabilities, or embeds generated graph outputs. Generic primitives are used
for maps/lists/text and scalar comparisons; the package algorithms are
ordinary Bind calls, loops and branches.

- Strict top-level/package/module/reference shape, ASCII exact package IDs/
  versions, rejection of latest/head/stable, duplicate coordinate/definition/
  import/export, explicit visibility and exact stable references.
- Modules are storage partitions; local definitions and imports share one
  package namespace. Cross-package call cannot directly bypass a wrapper and
  invoke private imports. Local and qualified closure references remain
  unambiguous; stable argument/capture port order is preserved.
- Reachability queue, one shared linked definition per qualified identity.
  Only known semantic expression, statement and type positions are rewritten,
  including calls/closures/invokes, arrays/records, closure type targets,
  activation blocks, wait/spawn/join. Constants remain opaque JSON data.
- Existing native/static admission checker remains a separate semantic gate
  for the resulting graph. In selfhost pipeline this should be the independent
  Bind checker/lowerer. The linker does not claim to prove types/effects or
  return exactly all native diagnostic text; malformed expressions can be
  rejected by the next checker. Runtime resource bounds also apply; no
  incremental graph linking or production-scale package performance claim.

Actual independent C++ native VM test `stdlib/test_bind_linker.cpp` uses the
seed compiler only to compile the *linker source* to executable instructions.
It runs said Bind linker on supplied bundles and compares its output with a
separate original native linker oracle. Native oracle is never consulted inside
the linker. Actual exact graph equality on five bundle roots (36/6/4/9/2
reachable definitions respectively for Std/native/C++/IO/virtual), actual
execution of resulting linked application, missing version/non-exported
target/duplicate package/dynamic latest/duplicate module definition failures,
opaque apparent call target in constant unchanged. Console log
`stage2-evidence/linker-result.log`.

An independent CLI seed separately ran the Bind linker and original C++ link
command and obtained identical linked graph for real Bind.Native@1 fixture.
Actual `compiler/checker.json` running as Bind returned `{ok:true}` when
checking the entire independent linker source (1,190,447 dispatch steps in this
run). This is source/VM evidence and foundational package selfhost work, **not**
a claim that the complete linker has already been independently self-compiled
to native machine code or that every V1.1 package error is equivalent.

Native backend additionally emitted and independently linked a real native
ELF from the independent Bind linker compiler source's Stage0-verified IR
using its **Bind-native code generation component**, not the frozen C++ AOT
emitter. Actual execution of this ELF with JSON arguments returned all five
exact linked package graphs above and all five rejection results (10/10).
`stage2-evidence/stdlib-linker-native-elf-regression.json` records ELF/source
hashes, result labels and native dispatch counts. This is native component
evidence with explicit Stage0 IR seed; later complete Stage1/Stage2 compiler
fixed-point gate remains distinct.

Supplemental exact cross-package closure metadata and real cross-package
spawn fixtures (`stdlib/linker-semantic-fixture.json`) were linked by the
independent VM linker and generated native linker ELF; both exact equals
native linker. Resulting actual closure invocation returned9; resulting
actual scheduler child status returned, value9. Linker VM vs native
dispatch counts exactly 9044 and 7836 respectively. Raw
`stage2-evidence/stdlib-linker-closure-spawn.json`.
