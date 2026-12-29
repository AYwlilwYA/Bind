# V33 typed exhaustive multi-exit functions, same V32 persistent runtime

## One source fact, existing ordinary match

Old multi-exit declaration is a list of reason IDs and one common `returns` type. A call then returns legacy `{reason:text,value:payload}`. Its consumer must compare reason strings; the compiler cannot derive exhaustiveness, and old schema5 explicitly did not verify multiple exits. Genuine gap, not a missing example.

New ordinary source declaration defines a map from stable exit ID to case-specific payload type; no separate `returns` field:

```json
{"params":{"stock":{"map":"i64"},"sku":"text","qty":"i64"},
 "exits":{"Invalid":"i64","Missing":"text",
          "Insufficient":{"record":{"sku":"text","requested":"i64","available":"i64"}},
          "Reserved":{"record":{"sku":"text","remaining":"i64"}}},
 "body":[ /* ordinary existing checked steps, end(reason,value) */ ]}
```

A normal `call` returns the complete finite Sum derived from that table. Ordinary existing exhaustive `match` binds the selected case's payload with its exact type; no new matching opcode, no manual reason comparison, no second authoritative result-type table. A declaration needs at least 2 cases; single value functions keep ordinary returns. Stable map keys are canonical sorted IDs, not display order. Adding an exit invalidates existing nonexhaustive consumers even if the new case is not yet emitted; actual adding Backorder to existing declaration without match case produced E_MATCH and no executable. Root return Value is typed Sum, `reason` metadata is the actual selected stable exit, and raw trace return observes the selected payload separately. Source End still supplies reason+payload exactly once. The existing schema5 `End.a` is the canonical exit index; independent loader derives the mode and checks the case table equals the complete Sum, validates the index and the actual typed payload for that case. Source and IR use the same rule; no wire-asserted operand proof or textual reason heuristic. Native shared End gate already carries the reason index; ordinary new emitter gate admits independently checked exact pure typed exit tables only, no new machine gate or C business-source generation.

Payload proof: declared Any is open, but actual Any cannot masquerade as concrete expected payload. Same complete Sum/Map invariants as V32; ordinary lists/records check constituents and a proven empty list may adopt expected element shape. Rebinding a typed-exit local to unknown now loses its type proof in frontend and independent CFG (old ordinary functions retain old dynamic behavior). Real pre-fix intermediate accepted `bind v=1; bind v=untrusted:any; end Ok(v)` then actual E_TYPE on bad input. Exact old intermediate wire retained; final source E_TYPE, independently loading same raw wire E_IR, and native helper given actual previous checked receipt rejects at independent loader before emitting object/ELF. Matching is exhaustive; unknown reason, wrong payload, extra/missing match arm, weak Any, generic role mismatch, redundant returns, single typed exit map and mixed legacy exits rejected statically. Existing legacy reason array remains exact old schema1 Record, checked wire/values preserved. Generic typed exits work with resolved case payloads and complete witness. Initial typed profile is ordinary synchronous pure, no new host/SDK/closure/scheduler effect expansion. Optional interpreted scheduler wrapper of a pure program actually retains top Sum and outcome raw reason/payload; old pure native scheduler scope still explicitly rejects. Protected return constraints on a multi-exit raw subject are not expanded. Text projection/editor adapters not newly updated here.

## Actual evidence

- 43 real public VM/source, independently checked IR and actual direct AMD64 executable cases (8 independently compiled ELFs), independent Python business oracle, identical results or traps and ticks. Includes ordinary package ExitInventory@1 (`batch`, `decide`), four-case inventory reserve, an actual 60-request batch (3918 steps, 241 native regions), 24 direct outcomes, generic Map<i64>/Map<Money> same function, known-empty list case, and exact first argument evaluation error (div0 vs bounds). All 4 old legacy root/caller cases exact prior wire/result/steps.
- Actual complete VM / independently checked IR / native event stream for short batch shows actual `decide` return reason and subsequent same matched case: Reserved, Insufficient, Missing, Invalid; exact same step/context/raw payload observations, not inferred diagram. Generic result complete witness and selected payload observed.
- 16 actual negative controls in final main suite: 10 static source+native-no-artifact refusals (including rebound Any), 5 independently malformed schema5 controls (wrong selected reason/payload, unknown exit index, noncanonical reason order, nonexhaustive match), and exact formerly accepted rebound Any IR now E_IR. Additional added Backorder unmatched source/compile no artifact and the same pre-fix genuine checked receipt passed into new native helper independently refused before emitter. Pure native scheduler scope refusal retained.
- Full actual parent regressions: V32 18 VM/IR/native/oracle plus 2 refusals; V30 27 VM/IR/native+12 negative+11 legacy source families+31 reference; V29 42 source/IR and 41 direct native, 12 negative+18 old invariants; frozen real Bind.Merge generic Map library 53 prior exact expected/steps and 6 refusals. Prior V31 Map full 9 VM/IR/native cases plus static refusal also pass after clearing only disposable ELF reserve; exact old wire/values/steps. No user project mutation or external push.

## Integration

Final core SHA 6f6735d00c0423e9ef81f1e1a275c0e05e773a4ffa88be1cff62bdbc8bdc89d3; exact matching native kit manifest 961e2d053769a20dc05c4ca6871a9c48ce473eef4f763d0d0f451efd73ae631f and helper f1d1c47866811669a8cb1676dcfeb3e5108a6bf5341211e472a337fd9c838bd9. `Function` internal typed-exit flag requires ABI-coherent rebuild: all existing 18 ordinary C++ TUs including actual driver rebuilt with strict g++14 flags, final stricter proof frontend/loader recompiled again with same header. Native 16 runtime C++ objects all newly built, unchanged exact C object inputs re-used; same V32 persistent Value storage, same machine gate ABI. New versioned direct_host emitter included as actual pinned kit member; old emitter untouched. No old/new C++ layout mixture or default silent replacement. Source compiler, independent checker and runtime full changed sources in src/include. Manifest/rebind carries precise hashes. Copy all exact delta/ paths using DELTA.sha256, insert additive 3-line PATCH-bind.diff before V18 exact branch, retain other versions. Parent can make this single updated explicit core with V32 storage + V30 constraints + V29 loop exits + V33 typed exits (not mutually exclusive language fragments).

```sh
CORE=RELEASE/bind-v33-typed-exits/bind-core-typed-exits
SHA=6f6735d00c0423e9ef81f1e1a275c0e05e773a4ffa88be1cff62bdbc8bdc89d3
bind compile --source fixtures/batch.json --core "$CORE" --core-sha256 "$SHA" --emit shared-native-executable --target x86_64 --output NEW.elf
./NEW.elf --args '{"stock":{"A":5,"B":2},"requests":[{"sku":"A","qty":3},{"sku":"A","qty":3},{"sku":"X","qty":1},{"sku":"B","qty":0}]}'
python verification/verify33.py RELEASE/PUBLIC/bind "$CORE" OLD_V32_CORE fixtures NEW_EVIDENCE_DIR
```

Source-only package example `fixtures/ExitInventory@1.json` and empty exact library lock are included. Test scripts use independent expected values, direct actual core wire check, public compiler and actual fresh ELF. Fixture IDs/ports submitted in original edge order. Two representative actual executables retained; other native receipts/checked wires fully retained and reproducible. No physical dependency on old V29 temporary root; stage switched to V30 history. The earlier intermediate and disk-reserve refusal receipts are retained honestly, not final language failures.

## Public source-preview note

The source preview reconstructs the seven exact changed source/header files from the previously published persistent collection source chain using `../build-typed-exits.sh`, the generated exact diff and SOURCE-SHA256SUMS. It uses its own actual core digest. Verify with `../smoke_v31.py --typed-core ...` and synthetic fixtures in `../v31-tests/typed-exits/`. The matching exact native selector requires separately verified historical kit objects; no rebuilt SHA substitution, historical ELF or approved data reproduced here.
