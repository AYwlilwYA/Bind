# V31 persistent homogeneous Map: real storage sharing, no source/IR change

One new versioned ordinary runtime based on the V30 unified compiler and independent checked-IR verifier. The Map storage is an immutable, deterministic, ordered AVL tree with path copying on put/drop_key. A single changed key allocates only the root-to-key path and any balancing rotation nodes, shares all unaffected subtrees with prior values, and preserves complete TypeSpec witness. Record and List representations intentionally remain unchanged, and the program object and primitive names/operands are unchanged. A missing-key drop reuses the old identity; actual old aliases remain unchanged. The ordered iterator preserves the old std::map byte-lexical key order, including UTF-8.

Each node caches exact logical entry metrics (nodes, bytes, depth; keys and every nested payload occurrence). They are derived from trusted internal measure_value, never a wire claim, and are recalculated on each new node. Physical shared subtrees do not discount logical resource bounds. get/has use O(log n) tree lookup; len and old Map logical size O(1) apart from complete witness-size work; put/drop O(log n) tree slots plus replacement validation and witness costs. keys, equality between distinct trees, type/host boundary validation, serialization, and GC traversal still O(n) where required; input construction and flat List/Record optimization are separate future work. The tree allocation counter is diagnostic, not source authority or budget input. No second Map model/primitive.

## Actual physical allocation and real elapsed time

The C++ benchmark links the exact actual old V30/new V31 shared `apply_primitive` runtime objects. 300 single-key operations on 1,000 and 10,000 values; actual `operator new` counts/bytes allocated inside the operations, excluding initial construction, and actual node constructor counts for persistence. Three repetitions median wall time, not artificial VM ticks. All output logical nodes/bytes/depth equal old/new.

| Map size / 300 ops | Old total C++ allocation calls | New total C++ allocation calls | New actual tree slots (max per op) | Old/new cumulative allocated bytes | Old/new median ms |
|---|---:|---:|---:|---:|---:|
| 1,000 put | 301,500 | 4,195 | 2,695 (10) | 26,476,800 / 519,960 | 19.279 / 0.549 |
| 1,000 drop | 255,750 | 3,295 | 2,695 (9) | 22,484,400 / 474,360 | 8.423 / 0.441 |
| 10,000 put | 3,001,500 | 5,234 | 3,734 (14) | 264,076,800 / 694,512 | 214.683 / 0.991 |
| 10,000 drop | 2,955,750 | 4,526 | 3,926 (14) | 260,084,400 / 681,168 | 124.599 / 0.908 |

The old implementation copied all std::map nodes on every real key update; old total allocation counts above include other runtime allocations. New tree-slot counters count all allocations including intermediate rotations, not just live slots. Cumulative requested bytes are **not** RSS or peak memory. Measurements are local, scalar-Map operation workloads, not all language/large-software performance. Four thousand actual randomized update/remove operations matched independent std::map key/value/order, original aliases, same-value/different-tree equality, absent-drop exact identity/no allocation, UTF-8 ordering and wrong-witness refusal. Initial balanced tree height 10/14 for 1k/10k.

Actual ordinary Bind source update-batch (300 updates + comparison of unchanged original and changed value, insert/drop): 5 interleaved whole-process wall-time samples; both variants exact same 5,440 logical steps. Public command includes Python startup/compiler check, JSON arguments, admission and result; direct core excludes public wrapper but still checks source and handles input/output. No old native time comparison asserted.

| Size | Old public ms | New public ms | Old direct core ms | New direct core ms | New direct native ms |
|---|---:|---:|---:|---:|---:|
| 1,000 | 173.464 | 137.278 | 33.293 | 7.659 | 6.462 |
| 10,000 | 428.674 | 201.275 | 316.470 | 35.106 | 26.646 |

Real public source/VM, independent checked IR and direct AMD64 native: 9 actual cases including 1k and 10k input maps, UTF-8 sorted keys, wrong static type rejects no artifact, missing key real E_BOUNDS. All old V30 VM results, wire and steps exact. New matching native driver links direct regions, not interpreter fallback. Actual old/new shared resource tests agree: 19 aliases to the same 100k-element list count 1,900,022 logical nodes, 15,200,407 bytes depth2; adding 20th alias exceeds logical node limit E_RESOURCE despite physical sharing. GC with both old/new Map roots reclaims zero; with only new root reclaims precisely one removed Ref while keeping retained sibling. Existing host boundary validation and exact Map witness retained.

Full actual regression from final new runtime: V30 27 public VM/IR/native/oracle, 12 negative cases, old11 regression families, 31 reference examples; V29 42 public VM/IR/oracle and 41 native, 12 negatives and 18 existing type-control regressions; ordinary generic Bind.Merge 53 frozen independent business expected cases (nested Sum/Map/product, conflicts/edits/Unicode, same exact prior value, steps and wire as V30), 6 bad-type/budget true refusals; all passed. Std7 binary, Std9 JSON lines and Std3 inventory old values/steps preserved. No Float native, closure SDK, new foreign/resource, arbitrary platform or List/Record sharing claim.

## Versioned runtime / integration

New exact core SHA cba78d0a71328c3b036f55ec5f647837f3e7ffa0106c34f4de973444561e5c0e. Because the private C++ Value storage changed, all 18 normal existing C++ TUs including host_driver rebuilt under strict g++14 flags, no linking old C++ objects with new Value layout. The V30 frontend/load_v5 source bytes (and generated objects, after rebuild) remain exact. All native C++ link input objects from these actual new compiles are in delta/ and pinned, including separately rebuilt driver; old C-only provider objects hash-identical and reused. Same direct gate machine ABI/pure scope with stricter new exact runtime pins. New native manifest 9ae661cd892f3596b72cdb4cc8bb02cb98cbbcba1dabd27238c72ac591274ef4, helper 804ad27e1be7645240d9d824e82052709d0f54cec7c736fb47c827c938ea36e6. New internal C++ consumers must rebuild, not mix old map header/object layout. Original cores/old kits/SDK/Float untouched; explicit alternate until whole release convergence.

Copy delta/ according to DELTA.sha256 into same root with frozen V27/V30 dependencies. Apply additive 3-line PATCH-bind.diff before V18 branch, keep all prior branches. Four source patches from the unchanged V30 runtime headers/sources (V30 frontend and loader not changed); full edited sources under src/include. Actual build receipt in evidence/build.json, preparation/link scripts in verification. Two representative actual ELF retained, all others reproducible from exact fixture/receipts. No new API for old user Bind, no default pin replacement, no user workspace mutation or public push.

```sh
CORE=RELEASE/bind-v31-persistent-map/bind-core-persistent-map
SHA=cba78d0a71328c3b036f55ec5f647837f3e7ffa0106c34f4de973444561e5c0e
bind compile --source fixtures/update-batch.json --core "$CORE" --core-sha256 "$SHA" --emit shared-native-executable --target x86_64 --output NEW.elf
./NEW.elf --args '{"stock":{"k0":9,"k1":1},"key":"k0","rounds":3,"insert_key":"new"}'
python verification/verify31.py RELEASE/PUBLIC/bind "$CORE" OLD_V30_CORE fixtures NEW_EVIDENCE_DIR
```

本目录只是上游冻结组件的可读源码/精选证据；完整运行时放在当前安装根同名 delta 子目录，通过 PACK-MANIFEST 验真。UPSTREAM-COMPONENT-MANIFEST 对应上游完整归档，不是本精选子目录的自校验清单。

## Public source-preview note

The public source preview provides the four exact source diffs and independent rebuild `../build-persistent-map.sh`. Run `../smoke_v29.py --persistent-core ...` with its own actual core digest; source build is not silently substituted for the exact historical native profile. The named `pure-persistent-v31` selector requires the full exact kit. Synthetic fixture JSON is shared in `../v29-tests/persistent-map/`; compiled runtime objects, historical output evidence and third-party archive are not redistributed.
