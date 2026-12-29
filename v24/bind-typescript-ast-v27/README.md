# V27 TypeScript import using Microsoft's official AST and typechecker

**GitHub源码预览说明：** 本仓库只提供原创AST适配器、已验证官方依赖的文件摘要及对应许可说明，不分发官方 npm 归档。使用维护者已验证的独立安装 kit，或由使用者在明确授权渠道准备精确官方 TypeScript 5.9.3 package 目录，通过 --typescript-dir 指定；程序会严格验证其实际文件，不自动下载。以下离线归档说明为完整 kit 的验证记录。

This independent G11 component consumes a bounded **ordinary TypeScript**
profile from .mts into a checked ordinary Bind source object and an editable
source-locator/semantic-symbol projection. It explicitly does not implement
a JS/TS grammar or parser. The only parser is official TypeScript 5.9.3
createSourceFile / createProgram; the only source-language semantic checker
is that compiler's TypeChecker under strict, noImplicitReturns,
noImplicitAny, NodeNext ES2022. The adapter walks official AST nodes and
semantic symbols; source calls/import aliases and local shadowing resolve
to actual compiler symbol identity, never a name-text heuristic.

## Dependency and reproducibility
Official npm registry metadata and archive were acquired with npm view and
npm pack --ignore-scripts, only temporary cache. No global install or
package scripts. Exact archive (4,377,468 bytes) hash-verified against
official published SHA1 and SHA512 integrity, plus SHA256:
10e108c9cf7d5f2879053dff18515fb405abf2ccef63eaaf017d9c571687a1d3.
Official package Apache-2.0 license and notice included inside archive;
separate copy of license provided. Compiler JS SHA
3ae902c92cc44dace175c0e69e13a4b0899f6983c6121d76b9ab8dd5795e7675.
101 official compiler/lib file hash list preserved; each actually consumed
lib declaration is checked against it. Compiler host reads only exact
source, exact checked arithmetic SDK, and pinned official lib declarations.
No arbitrary imported source, @types, user config, or ambient code discovery.
Unsupported TS diagnostics suppression/ref directives are refused.

From a fresh copy:
  python prepare_vendor.py
  node import_ts.cjs --source inventory.mts --typescript-dir vendor/package \
    --entry inventory --numeric checked-i64-sdk --core /path/to/stable/bind-core \
    --output inventory.bind.json --manifest inventory.source-map.json
  bind run --source inventory.bind.json --args '{"stock":10,"quantity":3,"maxOrders":2,"rate":4}'
  bind compile-target --target js --source inventory.bind.json -o result.mjs
  node result.mjs --args '{"stock":10,"quantity":3,"maxOrders":2,"rate":4}'

This is an independent entry suitable for a future public CLI registration;
the existing public bind and translate-language commands are untouched.
The original .mts and its checked SDK remain unchanged. The Bind output is
a new checked candidate authority, not an automatic commit or conversion of
an existing Bind program. Manifest captures original text hash, exact SDK,
TypeScript compiler/libs, official AST UTF-16 positions, stable DefID/PortID
and local symbol bindings, exact Bind source/IR proof. Declaration names
and local declaration order generate IDs in this first import; arbitrary
rename/reimport stability or bidirectional live syncing are not yet proven.

## Explicit numeric/semantic profile
JS number is not Bind i64. Unbounded JS bigint arithmetic is also not
silently narrowed. This profile requires explicit bigint/boolean annotations,
and bounded bigint inputs under dedicated checked-i64-sdk contract.
Arithmetic is called through exact imported add/sub/mul/div/mod helpers
whose original TypeScript implementation explicitly traps E_OVERFLOW or
E_DIV_ZERO. Raw arithmetic, JS number, coercion, type assertions, implicit
promises/external imports, arbitrary JS/TS, generic types, functions as
values, arrays/objects/classes, for/try/async and unsupported syntax refuse.
Negative bigint literal is admitted only if exact in-range; ordinary checked
arithmetic preserves left-to-right evaluate-once and error priority. Supports
several ordinary named functions, non-exported helpers, aliased checked SDK
calls, typed locals and assignment by semantic binding, nested shadowed locals,
boolean comparisons/short-circuit, if/else, while, explicit return. The source
checker must accept all semantic diagnostics, and the actual stable Bind core
must independently admit the generated source before publishing any artifact.
Resource behavior of arbitrary original TS recursion/loops not claimed; actual
tests use bounded inputs.

## Actual evidence
Two actual original TypeScript programs (synthetic business inventory and
shadowing/error-order) compiled by official TS emit, independently checked
generated Bind, and actual V26 public JS target. 38 finite cases including
i64 min/max, overflow, divide-zero, nested calls, explicit aliased checked SDK,
while/if, lexical shadowing and b-first error-priority all match independent
Python expected values or fatal code, original emitted JavaScript, public Bind
VM, independently checked transported IR and generated Bind JavaScript.
Bind/IR/target tick counts identical. Map paths verified point into real
generated ordinary Bind objects. 14 actual unsupported source cases refused,
no generated Bind or manifest: number, raw unbounded bigint arithmetic,
any, unknown reference, type assertion, conditional expression (lazy vs
select), async, foreign import, suppression, out-of-range literal, for, parse
error. The official source programs are synthetic real executable examples,
not a claim of full arbitrary TypeScript or JavaScript corpus compatibility.
General existing JS/TS ecosystems require additional explicit semantic
mappings including arrays, objects, number/floats, exceptions and dynamic
references. No parser duplication.

Reproduce in a clean copy with vendor prepared and V26 installation:
  python verify27.py /path/to/Bind-V24 /path/to/V26/root /new/evidence
The V24 core version is exact stable pinned, and the V26 public target was
actually exercised. No global dependencies or external fetch on replay.
