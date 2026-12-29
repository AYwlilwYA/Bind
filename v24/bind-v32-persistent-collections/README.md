# V32 persistent List and Record in the same V31 Map runtime

A single ordinary language core, checked-IR and matching native kit. Source grammar, primitive IDs, compiler frontend and independent loader are unchanged from exact V31/V30. Physical representation changes only; no second source authority or new operation. All three immutable collections now share unchanged physical substructures.

- List: balanced immutable sequence tree, leaf ≤32 Values with exact per-element logical metrics. Indexed get O(log leaves); existing ordinary put (list_set) copies only path + a single leaf, not a flat vector. Append and remove update path and rebalance; slice reuses complete subtrees and copies only boundary leaves. Empty/full slices and exact List witness behavior preserved. Adding a proven complete witness to a compatible untyped list creates metadata only, not new tree/element slots. Sequence order and index/length semantics unchanged. No new list opcode.
- Record: uses the exact V31 ordered immutable AVL physical tree, but remains separate ordinary Record kind, no homogeneous Map witness or semantic conflation. Literal put/drop_key/get field-shape, typed/generic and invariant rules remain unchanged (V30 frontend/independent IR). Map retains existing representation, type and determinism. Single-key Record changes path-copy instead of flat std::map copies. Field names and UTF-8 byte order preserved.
- Metrics remain exact logical nodes, bytes and depth including repeated alias occurrences, never discounted for sharing. Full equality/traversal, JSON serialization, type/boundary/GC checks still inspect necessary values. Rebuilt all normal C++ consumers and native driver; no old C++ representation mixing. Existing ABI adapter field access changed only to equivalent named Record lookup; local existing C ABI exact pair_adjust and bytes_reverse each 3 steps same old/new wire/value, without grant actual E_FFI_DENIED. No new permission/capability, SDK or Float change.

## Actual physical allocation and local time

The shared actual apply_primitive microbench uses exact old V31/new V32 runtime objects, same inputs, actual C++ allocation calls/request bytes and actual persistent node/leaf-slot constructor counters. 300 operations each, three repetitions median. Logical size exactly old/new for every sampled operation. Values below are cumulative bytes requested to allocator, not RSS/peak.

| 10k input / 300 operations | Old median ms | New median ms | Old cumulative bytes | New cumulative bytes | New max physical tree nodes / element slots per op |
|---|---:|---:|---:|---:|---:|
| List put/set | 45.771 | 0.566 | 72,069,600 | 841,504 | 10 / 32 |
| List append | 55.364 | 0.678 | 219,298,800 | 1,106,448 | 13 / 32 |
| List remove | 21.132 | 0.425 | 70,947,600 | 787,120 | 10 / 31 |
| List slice | 11.837 | 0.191 | 70,940,400 | 532,128 | 9 / 31 |
| Record put | 216.292 | 0.925 | 264,069,600 | 687,312 | 14 / 14 |

List 10k put old flat vector copied 10k element slots per update; new actually constructs 9,584 leaf element slots for all 300 operations (max32 per op), 2,806 tree nodes. Raw C++ calls increase 1,800→4,606 due to small node allocations; bytes and time reduce drastically. Tiny 4-element list has 98,400→158,400 cumulative allocated bytes (metadata overhead) and comparable local elapsed time 0.146→0.140ms. Small records remain comparable. The 10k-field Record microbenchmark directly tests runtime storage, not a claim that static Bind product descriptor limit changed; public typed Record tests reach 4k fields, within current 4096 rule. 1k series and all raw samples in evidence/bench-summary.json.

8,000 actual randomized list changes/slices vs independent std::vector, 4,000 actual randomized Record changes vs independent std::map, 10,000 sorted list appends (height10), old aliases, field replacement kind/text, wrong witness, whole slice identity. Additional large (10k input) 6,000 mixed operations vs independently updated std::vector, full and sampled indexing/order, exact logical counts every operation, max height10, max19 tree nodes / 61 leaf slots for mixed operation including slicing two boundaries. Complete List witness attachment real zero tree/element allocations, original untyped alias unchanged. Separate old/new exact shared-resource/GC test: 19 references to 100k-element shared list count 1,900,020 logical nodes in both List and Record; adding twentieth E_RESOURCE in both. Both old aliases rooted reclaim zero; only new roots after remove/drop reclaim exactly 2 while both retained sibling refs survive.

## Actual whole Bind programs and unchanged language behavior

18 actual public checked source/VM, independently checked IR, direct AMD64 native and independent business cases, all original V31 VM value/error, steps and checked wire identical. Six real native executables. Two source negatives (wrong typed List replacement, previously removed Record literal field) E_TYPE, no ELF. Bound errors E_BOUNDS, same steps and wire. 5 interleaved process timing samples for same ordinary 300-update programs (including input/output and prior/new alias checks):

| Program | Old public ms | New public ms | Old direct core ms | New direct core ms | New native ms | Same logical steps |
|---|---:|---:|---:|---:|---:|---:|
| List 1k | 156.366 | 143.033 | 9.302 | 4.426 | 4.817 | 5443 |
| List 10k | 192.670 | 150.781 | 64.035 | 12.562 | 11.852 | 5443 |
| typed Record 1k | 162.495 | 172.638 | 35.196 | 19.344 | 9.171 | 5441 |
| typed Record 4k | 276.677 | 193.947 | 170.836 | 58.816 | 26.914 | 5441 |

Public overhead can dominate (1k Record public median slightly slower); direct interpreter and local operation gains are not all-software throughput claims, no old native wall timing comparison. Every positive native actual machine-region count >0. Real public Map V31 9/9 and exact old wire/bounds/type checks; V30 27 source/IR/native and 12 negative, 11 old regressions, 31 non-Float reference examples; V29 42/41 native and 12 negative, 18 old regressions; real generic Bind.Merge 53 original expected results/steps and 6 type/budget negatives. Old Std7/Std9/Std3 cases pass, no new grammar/IR weakened. Current pure native scope not expanded; no claim arbitrary resources/native Float/FFI. Existing C ABI interpreter local synthetic cases above use existing explicit grants only.

## Exact versioned integration

Final core SHA 83e4f4ec51eb9be8456561c6fe7731907ff6a025ddbbc64ba7ca24f31ca71969. Matching native manifest 3187a0572f23c4e6a0b2e1c45be129694af916763b6f3326197ebfe5444bf732, helper bbb2e71ad443e8241266e59f52013ebc4c413160e6a62d65a6c1053b8a885c8f. All normal 18 C++ TUs including separately rebuilt driver compiled under g++14 strict flags; inherited C-only objects are exact pinned and reused. New native runtime contains all 16 actual rebuilt runtime C++ objects + driver. Existing assembly gate semantics/pure scope unchanged but internal header/object compatibility changed; never mix V31 C++ consumer objects with V32 containers. Source changes: value.hpp, value_ops.cpp, ffi.cpp, exact previous value_ops.hpp preserved. V31 frontend/load_v5 sources byte-exact and rebuilt object SHA unchanged. Copy verified delta/ paths plus additive PATCH-bind.diff before existing V18 branch, keep prior exact profiles/default until root review. No old files/authority overwritten. Full records/bench evidence plus two representative ELFs in archive, other ELFs reproducible. Source/kit construction documented in verification; exact build/link receipt in evidence/build.json.

Reproduce public native (example):

```sh
CORE=RELEASE/bind-v32-persistent-collections/bind-core-persistent-collections
SHA=83e4f4ec51eb9be8456561c6fe7731907ff6a025ddbbc64ba7ca24f31ca71969
bind compile --source fixtures/list-batch.json --core "$CORE" --core-sha256 "$SHA" --emit shared-native-executable --target x86_64 --output NEW.elf
./NEW.elf --args '{"data":[0,1,2,3],"index":2,"rounds":3}'
python verification/verify32.py RELEASE/PUBLIC/bind "$CORE" OLD_V31_CORE fixtures NEW_EVIDENCE_DIR
```

No external deployment/public push. Verification source paths refer to the existing frozen parent source and release payloads. No root temporary V27 dependency.

## Public source-preview note

The public source diff chain builds these exact changed sources with `../build-persistent-collections.sh` and exercises the actual independently rebuilt core using `../smoke_v30.py --collections-core ...`. Old optional `--old-map-core` can compare the prior source-built implementation. The historical exact native profile and optional module experiments require their full matching installed kit; no compiled runtime objects, original large repeated JSON fixtures, private evidence or historical archive is shipped here. Shared synthetic fixtures are in `../v30-tests/collections/`.
