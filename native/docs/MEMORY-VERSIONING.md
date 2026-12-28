# Native v0: Value / heap / structure revisions

## Native values and heap boundary

`include/value.hpp` uses a C++20 tagged Value (unit, exact signed i64, bool, immutable text/list/record, scoped Ref). Scalar values carry no heap row unless the runtime needs a captured binding or explicit cell. Copying a composite Value copies a shared immutable container handle, O(1). Appending/removing/replacing constructs a new container; no public mutable vector or record is exposed. Heap writes replace a complete immutable snapshot and cached data Ref edges, leaving older views intact. Native runtime/AOT shared operation layer performs logical depth/UTF-8/node/byte/type checks; the internal storage class is deliberately usable for independent nonrecursive destruction stress even beyond valid language values. Public JSON transport cannot fabricate a Ref.

Value's final container release uses an intrusive thread-local deferred-deletion queue: nested last-releases enqueue children while a parent is being destroyed, then drain iteratively. No recursive stack chain of 100,000 host Value containers. Equality on values uses a worklist; Ref equality is identity, not heap dereference. This is not a persistent vector trie: building large modified lists/records still copies their immediate container; sharing prior snapshots/read access does not make every list operation O(1).

`src/heap.cpp` is a distinct native language heap table. Ref = unique heap scope + monotonic local ID; no slot reuse. Closure objects are typed opaque heap rows containing an immutable checked Program pin, dense target index, capture slot→Ref edges, and the original revision. A record with similarly named fields is not a callable closure. External resources are a separate row kind with trusted host cleanup; cleanup failures are reported and cleanup does not imply success of any external action.

Explicit stop-the-world mark/sweep takes a root vector (VM frames, retained results, suspended contexts/events/checkpoints when scheduler calls it). Trace cached data Ref edges and closure-capture edges, remove all unreachable rows from the actual table, then drop captured Program pins and invoke resource cleanup outside the table lock. A C++ variable holding a Ref isn't a root. Heap table locks guard allocation/read/write and sweep; collection must be at a runtime-wide safe point with complete roots, not arbitrarily between VM allocation and publication. Reference-counted immutable Value containers do not replace this language collector: cycles live in Ref edges, and become unreachable/reclaimed by the explicit collector. Resource finalizers are trusted host callbacks, not user code, and may not perform arbitrary heap mutation during destruction.

No claim of incremental/parallel/concurrent collector, moving allocator, exact native object RSS cap, crash-persistent raw Ref handles, or unbounded language recursion/nesting. Heap live-count is logical table size, not process memory.

## Versions

`include/versions.hpp` / `src/versions.cpp`: VersionStore starts from one immutable base graph. A non-null bind creates/replaces exact local path; null removes local overlay subtree and restores the nearest inherited parent replacement/base. Maps use stable ID keys; list positions address existing local execution slots, not stable global definition identities. To change list length/order replace the whole list. Candidate graph uses persistent Value map/list path copies. Unchanged subtrees share container identities; null reconstructs visible graph from retained overlays without altering base. Entire candidate is converted using the same checked native Value transport, validated/lowered by the real frontend, compared against existing function stable port-ID/type/return/exit/generic interfaces, then CAS publishes a monotonically increasing in-process revision; incompatible change requires explicit host approval (not a hidden data migration). A function slot is not identified by pointer or display name.

A pin contains const graph and const Program, with a revision. Old root frames/children select their own Program; a new root uses new pin. Heap closures pin the exact Program they were created from. Versions collection removes non-head snapshots with no external Program/graph owners; language object lifetime is still explicit reachability. Retained prior snapshot can be rolled back via a new revision, not mutation of existing root. Initial base remains retained deliberately to make local unbind semantics meaningful. No durable/distributed version service, persistent hash/signature envelope, automatic old live layout migration or native GUI editor implied by this in-memory implementation.

## Native actual evidence

`tests/test_heap_versions.cpp` builds a standalone C++ test executable linked to real native lower/VM/heap/versions/shared value ops. It tests:
- immutable COW shared storage/read, old snapshot unaffected by overwrite; 100,000 nested component containers released iteratively (logical language resource checker rejects that depth).
- rooted-negative 2-object cycle, unrooted 3-cycle, stale/cross-heap refs, failed write leaves old content, resource cleanup once, actual table allocations/reclamation 20,000/20,000.
- 5,000 real old VMs started and advanced one instruction, then bind shared add helper +1→+2, start 5,000 new VMs. Every root revision/result checked (old 1/v1, new 2/v2) and sum=15,000. Old Program version retained during work, reclaimed after closing pins; null restore base and actual VM return=1; invalid/stale edit rejects. Scalar locals avoid heap table allocations in this case.
- Real native VM creates a closure capturing a cell that contains itself, creator exits; after update old callback still returns itself under old Program, new callback returns new under new Program; explicit GC retains rooted old cycle and sweeps once root removed, releases old Program pin.

`tests/heap_versions_oracle.py` extracts the exact same JSON raw literals from the C++ test, runs the standalone native ELF and frozen Python Bind VR reference separately, checks per-root version/value plus closure identity/capture outcomes, and writes `experiments/heap-versions-differential.json`. This is semantic differential evidence, not proof of every source graph, not an assertion of native AOT closure support, and not a controlled benchmark of all language features. Python is only a test oracle, never called by the native execution engine.

Reproduction (from project root):
```sh
g++ -std=c++20 -O2 -Iinclude tests/test_heap_versions.cpp src/heap.cpp src/versions.cpp \
  src/value_ops.cpp src/frontend.cpp src/json.cpp src/vm.cpp -o /tmp/bind-heap-versions
python3 tests/heap_versions_oracle.py --native /tmp/bind-heap-versions \
  --reference ../bind-vr-frozen-1241 \
  --output experiments/heap-versions-differential.json
```
