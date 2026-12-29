# V33 genuine stable-ID function extraction

Human/AI selects an explicit contiguous segment of pure, fresh root scalar bindings by stable NodeID and content digest, not array indices. Actual dependencies determine exact live-ins and exactly one live-out; caller explicitly declares same proven local names/types and new DefID. If proof cannot establish a scalar type, free reference, direct callee, one live-out, exact structural mapping, or side-effect boundary, reject rather than invent an equivalent transformation.

## Usage in an existing node-edit-v1 ordinary workspace

Query actual stable nodes with pinned program as usual. A request describes exact root BlockID, ordered statement NodeIDs and their current digests, new DefID, stable port names and types, and sole output local/type. For example fixtures/extract-request.json was derived from actual order workspace query (do not reuse its exact pin/IDs across stores).

    bind extract-function preview --workspace WORKSPACE.json --pin PIN.json --request-file request.json
    bind extract-function commit --workspace WORKSPACE.json --pin PIN.json --request-file request.json --preview-token TOKEN --candidate-sha256 SHA

No source is published by preview. The original Project actual checker and independent approved gate/CAS apply to commit. This uses the same stable node profile (exact previous component SHA unchanged), with the same scoped exact planner technique as V30 signature. No duplicate database, no source replacement or approval change.

Underlying transformation: old three ordered bind statements become the exact three original statements in a new function, followed by an explicit return of the last bound scalar. Old caller binds its same output local from a new direct call to extracted definition. Added inputs are reads of previously definitely bound immutable scalar locals; the extracted ordered computation is not duplicated or speculative. Each original selected statement/descendant NodeID moves to new definition with same node content; caller and new function block/terminal/argument refs receive fresh IDs. Unselected statements shift by a known explicit positional delta; their original IDs and content remain. All source fields reconstruct the exact old canonical source when reversing only the explicit extracted block/call. Registry validates exact new semantic structure and unchanged mapped nodes by digest. Runtime function frame/step cost and error paths may differ; no general proof of equal resource budgets.

## Actual public CLI + actual V30 unified core
- Real synthetic 17-definition order system, pinned core 626cea87…; main uses freight, handling, shipping_total. Three contiguous pure statements extracted as shipping_quote(net:i64,qty:i64)->shipping:i64. 17→18 defs, 147 original stable node IDs all preserved, 10 moved to new DefID, 7 newly allocated, none retired. Original downstream statement path body/6→body/4; queries verified every moved node hash matches original historical content.
- Three independent actual order outputs 116,46,121 before and after, original approved row and exact historical bytes preserved. Two simultaneous actual public CLI commits based on same pin: one committed, one E_STALE. Repeat preview same deterministic token. Tampered candidate commit rejected.
- Post-extraction same original moved statement ID edits new function directly; invalid shipping=999 passed static preview but actual independent gate E_VALIDATOR with source/history/policy unchanged, equivalent arithmetic replacement committed. Missing live-in, wrong declared port type, two live-outs, noncontiguous selection, wrong hash refuse.
- Separate actual trap-order function: old/new MAX+1 and denominator zero both E_OVERFLOW, ordinary addition followed by denominator zero both E_DIV_ZERO; valid case independently returns4. Real otherwise-unused effectful function alloc/read exists in valid checked original root workspace; trying to extract it actual E_SCOPE, no mutable authority change.
- Audit snapshot copies are immutable evidence, not a second authority. Synthetic case policies are explicitly not user-approved real business.

## Boundaries
Only 2..32 contiguous root bind statements, fresh scalar locals, exact i64/bool/text/unit, direct ordinary nonrecursive scalar calls and small explicitly known pure primitive table. Single live-out must be last selected binding and used later. Caller prefix and suffix lexical scalar facts are conservatively checked. No branch-local extraction, arbitrary movement across control flow/atomic, aggregate/nominal/generic extraction, multiple outputs, unknown dynamic invocation, resource/effectful access, recursion, free-variable guessing, or all-input business proof. The original VM gate is actual; no claim that Project native compilation is supported.

Integrate PATCH-bind-extract.diff (3 additive import/register/dispatch hunks) and src/node_extract.py beside CLI; do not overwrite root's integrated CLI with src/bind test copy. Original node profile hash and CAS/gate bytes in SOURCE-LOCK.json. verify.py takes merged CLI, new test directory, exact compatible core; evidence from V28 complete installed tree with V30 unified core exact pin. No user workspace modified nor external publishing.

## Public source-preview note

The integrated public CLI includes this original implementation; historical component patch/receipt and exact runtime paths described above refer to the matching verified installed kit, not another mutable program or standalone source-preview bundle. See [V29 actual test entry points](../v29-tests/README.md) for small synthetic regression scripts. No historical caches, keys, large run logs, private program evidence, or compiled runtime objects are redistributed.
