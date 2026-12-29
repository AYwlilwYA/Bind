# V27 official TypeScript AST public translator integration

**当前源码预览：** 这是原组件整合时的记录，文中旧哈希不是当前统一 V27 CLI 的身份。GitHub 不带官方 npm 归档；使用明确核验的官方 TypeScript 5.9.3 目录和 --typescript-dir。Float64 profile 需要另行安装精确 Float 解释核心；不自动当 i64 或声称 native/JS 支持。

Adds TypeScript -> Bind to the existing public translate-language command,
with explicit checked-i64 SDK profile and entry. Existing C/Python routes
and exact dependency policies unchanged. The public bind executable is not
part of this delta and must not be replaced. The baseline language_translation.py
SHA is 964d345f81e3335ff44a187332b217f43e52ea8bd3cbaa556f03d911105e8f86,
candidate SHA 4de35bd7ff29d6d630bd68bf4ddf7d36b63c6730b539d1db3b223d1ba0dd67c0.
New public wrapper SHA 80e3da9b997f000a360b21dff73b3e85f134bd97c10a0d634ecbb9f78ec70a02.

Install into fresh V27 candidate copying delta files to matching root
locations. If public directory renamed bind-public-cli-release-v27-next,
place the two public files there, leaving all other hunks untouched.
For a different baseline apply language-registration.patch onto the latest
copy and rerun checks, never overwrite incompatible concurrent changes.
The independent bind-typescript-ast-v27 directory includes exact pinned
component sources, official Apache-2.0 license and private offline npm
archive. No external/public repository submission authorized.

Example:
  bind translate-language --from typescript --to bind \
      --profile typescript-checked-i64-sdk --entry inventory \
      --source inventory.mts --output inventory.bind.json
  bind compile-target --target js --source inventory.bind.json -o inventory.mjs
  node inventory.mjs --args '{"stock":10,"quantity":3,"maxOrders":2,"rate":4}'

The .mts source must have its exact checked SDK bind_i64.mts sibling (the
template in the component is provided, not silently injected). By default
the command checks the exact official archive and extracts into a fresh
private temporary directory. No npm install, network, install scripts or
global modification. Optional --typescript-dir accepts explicitly prepared
official 5.9.3 library root and checks compiler/actual libs. A source-only
distribution can omit typescript-5.9.3.tgz and require --typescript-dir
(actual tested), so no third-party npm archive needs to be pushed to GitHub.
The provided private offline dependency is licensed and SHA-verified.

Only new candidate source and AST identity map (default OUTPUT.map.json,
optional --map output path) are emitted. No existing Bind object overwrite,
apply-to, workspace commit, notes mutation, implicit JS/C/Python conversion.
Exact source/SDK bytes frozen in scratch, hash verified before/after,
optional input pin, checked candidate re-admitted at common public boundary,
two-file exclusive publication and post-write verification. Ordinary TS
source and SDK remain unmodified. Explicit bigint checked-i64 helper
contract, JS number/raw unbounded bigint arithmetic rejected. Mature official
TypeScript compiler API, not custom parser. Current supported subset and
scope limits unchanged from independently frozen V27 AST component.

## Verification
Public entry actual offline default and explicit prepared TS path produce
byte-identical graph to original V27 checked candidate. Original TS compiled
via exact official compiler emission, JS target generated through actual
public compile-target, 28 original inventory finite cases match source TS,
VM, generated JS (VM/target exact steps) and original independent expected
values/errors. TS source and SDK file bytes unchanged. New public source-only
test without bundled archive succeeds with explicit locally prepared vendor;
derived graph identical. 10 public refusal controls: number/raw bigint/any/
unknown reference/foreign import/semantic suppression/parse, stale source
pin, output collision, missing explicit profile; no output on refusal, old
artifact/map unchanged. Baseline/new actual C and Python import source and
notes byte-identical; both actual export source/maps/runtime adapters
byte-identical. No claim that old C/Python all profiles tested.

Independent earlier V27 AST component 38 four-way cases and 14 AST refusal
controls remain an unchanged separate evidence package. Public reproduction:
python public_verify27.py /path/to/new/V27-root /path/to/v27-ast-import /new/evidence
uses private bundled exact archive for the default/prepared checks and
does not perform external fetch. Root V26 overlay untouched.
