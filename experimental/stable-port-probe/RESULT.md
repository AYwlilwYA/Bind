# Native stable PortID multi-definition signature edit transaction

Independent staging; no edits to the frozen Wave3/Wave4 source or previously
verified checked-version implementation. This continues the existing typed
object graph and immutable VersionStore, not an AST text replacement service.

## Actual fixture/provenance

A real two-package bundle (math/app), with four source modules
(numeric/orders/shipping/effects) is the data argument to the actual Bind-written
linker graph. The recorded linker run takes43,917 dispatches and emits14
reachable qualified DefIDs. The resolved executable graph is the
authoritative source **for this transaction**. The package bundle is the
fixture input; this component does not implement reverse package projection
or claim that the package inputs were rewritten. A future package/editor
integration must route affected qualified DefIDs back through package source
objects transactionally before relinking, rather than maintain two authorities.

The native editor and VersionStore use the existing host-pinned trusted
Bind-written Wave4 compiler loaded as independently verified seed IR
(canonical descriptor SHA-256:
`6a7e1caf9defcaff48d6fdf365f6623287e9b2afb03359b1bc7cc11f5734112f`).
Each preview and publication compiles the actual source candidate with this
compiler and independently verifies the produced IR; the checked version
receipt contains exact source/compiler/IR digest. No C++ target source lower
or package linker symbol exists in the native editor test binary. This is
a real Bind-author compiler-runtime component path, not a statement that the
entire native compiler self-host fixed-point is proven by this test alone.

## UI/API contract

`include/port_editor.hpp` exports:

- `parse_port_edit(Json)`, `encode_port_edit(PortEdit)`: strict request
  transport, unknown fields/bad flags rejected, explicit null default distinct
  from a missing required value.
- `StablePortEditor.references(VersionPin, DefID)`: exact base protected
  store/graph/revision, all local executable direct call/closure/spawn and
  immediate known literal-closure invoke reference rows. All other invokes
  separately listed as possible dynamic targets, never asserted to resolve.
- `preview(VersionPin, PortEdit)`: structural plan, old/new stable ports,
  old/new caller bindings and evaluation orders, unresolved reasons, candidate
  definitions, actual Bind compiler result/IR checksum, frozen preview token.
  It explicitly marks independent validator status as not-run-at-preview.
- `commit(VersionStore, expected_revision, preview_token, PortEdit)`:
  reconstructs the exact plan under the same compiler/store/base, verifies
  token, and submits one checked structural batch. Existing original
  validator and final expected-parent+next-revision CAS run again. No
  publication if a binding is missing, type check rejects, validator denies,
  token/store mismatches, or concurrent HEAD changed.

Example request for added parameter, actual source edit:
```json
{
  "definition_id": "math@1::add",
  "operation": "add",
  "port_id": "a1",
  "type_from": "a",
  "default_literal": 10,
  "capture_added_in_closures": true
}
```
If the extra value is used by the function, supply a checked
`replacement_body` activation block (as the actual fixture does). Request
`site_values` is a map from exact queried site_id to explicit expression,
allowing exceptions to the global literal default. New bindings append in
the existing expression evaluation sequence; the callee's stable named
port map, not argument order, determines parameter identity.

`site_id` is scoped to protected store + base revision + owner DefID +
exact source route + node fingerprint. It is **not** falsely claimed to
survive arbitrary AST edits. The whole preview token includes the protected
store and source revision, so even an identical source in another protected
store cannot reuse it. PortID remains the stable semantic identity.
A display-only port label or display order belongs to the separate
presentation/annotation sidecar and is not this semantic RenameId operation.

Actual JSON examples (not illustrative mocks):
- `evidence/call-table-v1.json`, `call-table-v2.json`
- `ui-request-add.json`, `preview-add.json`
- `preview-missing.json`, `preview-wrong-type.json`,
  `preview-escaping-open-closure.json`
- `preview-retype.json`, `preview-rename.json`, `preview-remove.json`

The `affected_sites` row contains `site_id,owner_def,kind,target,path,
node_hash,eval_order,port_bindings,new_eval_order,new_port_bindings,status`.
Each binding records stable port ID, declared type, actual expression and
fingerprint. `potential_dynamic_invokes` contains unproven targets;
`unresolved` contains concrete site/path/port/reason. UI must distinguish
`static_check=passed` from business validation and publication.

## Operation semantics / conservative boundaries

- Add: new type must be explicit or copied automatically from a specifically
  named old PortID. Old expressions not replaced and remain in exact order.
  Global default is a constant value specified by the caller; otherwise each
  missing site needs an explicit expression. Closure creation needs explicitly
  supplied capture or explicit global-default capture policy; doing so keeps
  its previous unbound invocation interface. The editor does not invent a
  new parameter to an escaping unknown dynamic invocation.
- Retype: retain existing expressions for actual Bind type check unless mapped
  to explicit new expressions; no implicit type conversion guessed. A matching
  new target body/explicit conversions can make the candidate legal.
- RenameId: explicitly migrates the semantic ID and direct edge IDs and exact
  target-function parameter references/rebindings, preserving old expression
  order. Collision with an existing local is unresolved. No unrelated text,
  event, record key or literal payload is edited.
- Remove: dropping an expression can remove side effects/traps. It requires
  explicit `permit_drop_evaluation`, and an old target-body reference needs
  a supplied replacement body. Then remove only selected stable edge IDs,
  leaving relative ordering of all other expressions unchanged.
- Direct literal-closure invoke is identifiable; other dynamic invokes are
  potential targets, not assumed target matches. Changing an escaping open
  closure's remaining signature or an explicit callable type contract without
  migration blocks the plan. A public entry signature has unenumerated
  external callers and is conservatively blocked. The add operation supports
  explicit new closure captures rather than arbitrary open higher-order
  signature migration. External deployed callers are outside this graph;
  this component does not guarantee unknown external consumer compatibility.
- Strict grammar-aware traversal skips `const` payloads, even if the data
  itself resembles a call instruction. Resource limits cap traversal at
  300k nodes / depth192, 20k site rows / 16 MiB aggregate site subtree
  transport and existing bounded source/IR/preview values. No partial
  reference list is reported as complete after resource refusal.

The VersionStore extension `bind_batch` applies only disjoint non-null
structural paths, requiring explicit expected revision, retains original
overlay/base semantics, and invokes one actual compiler and validator for the
entire candidate. All affected definitions are replaced in a single draft
snapshot; unchanged definitions retain COW identity. Public source graph and
runtime heads never expose half-edited signatures or call sites.

This patch introduces a store identity in VersionPin so preview tokens cannot
authorize an identical-source different store; callers must be recompiled
when integrating this changed C++ DTO. It is additive at source level, not a
mixed-binary ABI compatibility claim.

## Reproduction

```sh
./prepare-fixture.sh       # real Bind linker, preserved actual source data input
./build.sh                 # uses previously frozen checked compiler/loader/runtime objects
./build/test_port_editor   # actual complete integration test
```

The staged code patch is `patches/stable-port-editor.patch` relative to the
previous `bind-selfhost-v2-checked-version-probe` source; apply after that
stage's patch, clean-build all dependent units. Never apply to frozen
production snapshots by assuming compatible binary layouts.

## Final measured evidence

**108 assertions PASS**, clean C++20 build with -Wall -Wextra -Werror and
no C++ source lower/linker/AOT symbols. Full result `evidence/test-final.log`.

The actual table identifies nine statically resolved executable sites
(four calls, three closures, one spawn, one known immediate closure invoke)
and two potential dynamic invokes. A constant record containing fake
call-shaped data remains untouched. Actual source uses distinct package
qualified stable identities; unrelated same-name-suffix Other.add and
literal-data function preserve original COW container identity.

- Original revision1 `add(a,b)`, quote9, nested7, closure9, inline7,
  Other.add4, group7; trace expression order b,a.
- Revision2 adds `a1`, copying type i64 from existing PortID a.
  Global explicitly specified default10, per-site trace value20 and explicit
  closure capture10. One checked multi-definition transaction yields quote19,
  nested27, closure19, inline17, group17, parallel/unknown dynamic closure
  callers remain structurally aligned. Old retained closure still revision1
  returns9; new revision2 closure returns19; exact original/new Program pins
  and GC live0. Existing b,a expression order does not become positional
  sorting; actual new trace b,a,a1 returns29.
- Revision3 changes a1 to text with explicit per-site values/conversions
  and checked target-body text_i64. Quote19 and trace29 remain; type-only
  attempt with old i64 bindings actually rejects in Bind compiler.
- Revision4 explicitly migrates stable ID a1→bonus, updates lexical target
  references and resolved caller/capture/spawn edges, still quote19,
  trace b,a,a1 and value29. Local-name collision rejects.
- Revision5 removes bonus after explicit replacement body and explicit
  approval to drop old argument evaluation. Quote9 and b,a trace9 restored;
  deleted effect disappears only on that authorized remove, other expression
  relative order never changes. Old snapshots and exact revision2 restore
  tested under independently recompiled checked compiler+validator; no
  partial edit ever becomes a version.

Negative evidence includes missing required values, missing closure capture,
wrong actual type, unmatched site mapping, escaped open closure port change,
implicit effect dropping, target-body reference to removed port, local
rename collision, authenticated preview-token mismatch, foreign-store token
against identical graph/revision, stale CAS and overlapping structural batch.
A well-typed default999 compiles successfully but the separate business
validator denies it; old head/receipt unchanged. Two actual concurrent
compile+validator transactions both reach the original barrier; exactly one
CAS wins, and its published IR digest is the *whole* winning plan, not a
mixture of caller changes. UI JSON roundtrip yields the same token and is
used for actual commit; incorrect flags/extra fields reject and an explicit
unit default is not treated as omitted.

All inputs and output snapshots, literal/actual trace receipts, UI call tables,
and candidate previews are preserved under `evidence/`. Hash manifest covers
source inputs and staged implementation. Root package system and UI adapter
may consume this API without changing the underlying semantic representation.
