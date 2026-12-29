# Bind source previews

## Current: V56 / Bind 0.1

[新手、源码核验与当前限定功能](docs/V56-SOURCE-PREVIEW.zh-CN.md) · [图形课程](docs/GRAPH-LESSON.zh-CN.md) · [V56 选定源码身份](SOURCE-LOCK-V56.json)。

V55 内容以下保留作历史记录；如需精确 V55 源码请检出提交 8f5f971ecf54bcc6e92d79d5f0c5d29697fd5982。

## Historical: V55 / Bind 0.1

[中文新手及源码构建说明](docs/V55-SOURCE-PREVIEW.zh-CN.md) · [核对本次原创源码](SOURCE-LOCK-V55.json)。当前目录保留历史源码预览命名；V55 前端、原权威源和选定标准库源码更新不等于完整安装 kit。旧 V31 说明以下保留作历史记录；如需复现当时精确源码请使用其 Git commit。

## Historical: V31 incremental source preview

**New to Bind? [独立入门包及获取渠道](docs/STARTER-KIT.zh-CN.md) · [中文新手从零开始](docs/START-HERE.zh-CN.md) · [语言指南](docs/LANGUAGE-GUIDE.zh-CN.md) · [操作手册](docs/OPERATIONS.zh-CN.md) · [AI指南](docs/AI-GUIDE.md).**

At the V31 commit this source tree reused the V24 directory name for compatibility. V24–V30 previews remain in earlier Git commits. This is not the full historical V31 runtime/evidence kit or a production release. The repository's original MITNC-1.0 license remains in effect for original Bind work. Vendored pycparser is under its own accompanying license.

## Build and smoke test (Linux AMD64)

Requires GCC/G++ 14, GNU Make, Python 3, zlib development files (static libz.a), and standard Linux development headers. OpenSSL headers are required by the JVM provider build; its shared SHA implementation uses Bind's digest. SQLite/JVM host profiles remain restricted to independently approved exact platform identities.

    make -C core-source -j2
    python3 smoke_test.py
    python3 smoke_v25.py

The original ordinary core source is unchanged from the V24 preview. The source build has its own actual SHA256 and is intentionally not substituted for the historical default binary pin. The initial smoke test validates ordinary interpretation (28) and direct fixed-width ELF wraparound (0). The V25 smoke checks local exact automatic package-lock creation, Unicode percent encoding, three-way typed map merge, a synthetic multi-cause maintenance example, and bounded Python range/map import, native Python projection and actual Bind interpretation. These run on the independently built core; no historical installation required.

## V31 known compatibility regression — not fixed

The exact optional typed-exit core (6f6735d0…) presently rejects the existing generic `Bind.Std@9::map.diff` path with independent `E_IR`: incompatible/unknown complete Sum/Map or generic witness at value join. The unchanged old default 5ffbc426… actually returns Modified and Added on the same map input. This is a real compatibility regression in the new alternate, not an unsupported-library illusion or accepted fix. No checks weakened, no silent fallback. Existing programs can continue using their original verified default/profile pin. Optional tiny reproduction with the installed V31 kit and already published Std@9:

    python3 v31-tests/verify_mapdiff_regression.py /path/to/Bind-V31

## V31 additions: typed exits, precise local reads, actual causal repair and libraries

[中文实际操作](docs/V31-OPERATIONS.zh-CN.md) · [new capability supplement](docs/reference/updates-v31.json) · [14 fixed-goal map](docs/GOAL-MAP-V31.zh-CN.md) · [actual synthetic tests](v31-tests/README.md).

The public source chain can independently rebuild the exact new typed-exit core source and the distinct interpreted call-flow core source:

    ./build-typed-exits.sh /path/to/typed-build
    python3 smoke_v31.py --typed-core /path/to/typed-build/build/bind-core
    ./build-call-flow.sh /path/to/flow-build
    python3 smoke_call_flow.py --call-flow-core /path/to/flow-build/build/bind-core

Real independent source build checks typed four-case payloads, exhaustive match, exact legacy wire, and independently malformed wire refusal. The separate interpreted flow profile verifies actual consumed producer identity from checked dispatch traces even when an unused producer returned the same scalar; incomplete/forged evidence is not invented. Neither rebuilt executable substitutes the exact frozen named/profile runtime.

The full separately verified V31 includes typed native, precise stable node/subtree/signature/call index, stronger finite goal repair using authentic cross-activation data dependency, visual stable-node signature editing, bounded C++ Bool/local/pre-test loop reimport and ordinary UTC/Args local libraries. Advanced new structural text is a read-only projection, exact unchanged roundtrip only; stable authoritative modification remains scoped. New local test scripts verify actual public entry without private goals, existing workspaces, token, private cache keys or huge historical receipts. Old default core/legacy history and goal approval remain unchanged.

[Large-native independent source experiment](bind-v35-bounded-large-native/README.md) reconstructs exact 25 driver inputs from already published sources plus two changed patches, not repeating old code. The complete installed experiment actually executes 115/117 reachable functions of Bind's own compiler under a new strictly bounded pure 128-function profile. This is not the default compiler, unrestricted large-app support or proof of mature language. Old profile refusals, whole-source check and independent IR/native link verification remain. Large repeated original project fixtures and exact compiled runtime objects are not distributed here.

The goal map explicitly uses original G01–G14 definitions; original LANGUAGE-GOALS.md and original LICENSE remain unchanged.

## V30 additions: persistent collections, sparse versioned index, independent repair and C++ reverse

[Chinese actual operations](docs/V30-OPERATIONS.zh-CN.md) · [V30 machine-readable supplement](docs/reference/updates-v30.json) · [small actual test entry points](v30-tests/README.md).

The public source chain rebuilds the exact changed immutable collection implementation:

    ./build-persistent-collections.sh /path/to/new-collections-build
    python3 smoke_v30.py --collections-core /path/to/new-collections-build/build/bind-core

Actual independent old/new checked values/steps/IR agree in a 10,000-element update program (5443 steps), a typed record and a slice example; old aliases and bounds/type refusals retained. The separately verified original named pure-collections-v32 profile requires exact matching runtime/native dependencies; a rebuilt source digest is not silently substituted. New operations/permissions are not inferred from the storage change.

V30 includes the original sparse versioned index, independent finite goal repair and actual reverse concrete C++ projection. Sparse index inherits authenticated immutable old records and writes only changed records for an adjacent exact pin; no current-head or business proof, no published cache keys/databases. Repair tests only finite explicitly authorized one-field alternatives against an independently approved exact target, retaining original Project gate and explicit commit; unknown or ambiguous means no proposal. C++ reverse projection must independently GCC-reimport the byte-identical current supported graph and checked IR; generated C++ requires exact explicit GCC+UBSan execution contract, not general C++ compatibility.

The [stable-ID module AOT research source](bind-v30-module-aot/README.md) is opt-in and preserves all original whole-program check/reload/link verification, not the default compiler. Its historical standalone verification uses exact matching kits and large fixture set not redistributed here.

## V29 additions: persistent Map, named profiles, local graph index and scoped editing

[Chinese operations](docs/V29-OPERATIONS.zh-CN.md) · [machine capability supplement](docs/reference/updates-v29.json) · [actual test entry points](v29-tests/README.md).

The public source chain independently rebuilds the persistent homogeneous Map implementation, preserving ordered immutable aliases and logical resource bounds:

    ./build-persistent-map.sh /path/to/new-persistent-build
    python3 smoke_v29.py --persistent-core /path/to/new-persistent-build/build/bind-core

The independently rebuilt original/new VM agrees for the synthetic 1,000-row/300-update program (same 5,440 logical steps and checked IR), ordered UTF-8 keys and invalid types/bounds. The actual exact named `pure-persistent-v31` profile requires the separately verified full native/core kit; do not replace its digest with a source build. Old default unchanged. New persistent List/Record is not part of V29.

The integrated public CLI includes named pure profiles, authenticated exact local graph index, scoped bundle node/signature adapters, ordinary scalar extraction and bounded C++ semantic inbound. Tests use synthetic fixtures, actual ProgramPins, independent gate and native/IR where appropriate; no user-private data. Graph index is a derived cache, not a second program or claim of current authority. Locked callers are refused; no automatically guessed parameters or approval rewrite. C++ input maps actual compiler symbols and exact typed ports; cannot translate full C++ or infer arbitrary ABI compatibility.

Complete V29 installed kit uses its versioned directory; public source preview remains in v24 as a stable path. Some earlier recorded exact dependencies are not distributed here; [test entry points](v29-tests/README.md) clearly distinguish source rebuild from exact installed-kit tests.

## V28 additions: stable nodes and unified language rules

[Beginner NodeID workspace guide](docs/NODE-WORKSPACE.zh-CN.md) · [P0 verified progress and limits](docs/P0-LANGUAGE-PROGRESS.zh-CN.md).

A fresh explicitly selected node-edit-v1 workspace supports stable identities for statements, expressions and blocks; use local bounded queries with a precise version pin, then scoped replacement/insertion/deletion and actual checked CAS submission. It does not silently migrate prior workspace formats. Compact local text and Studio graph cards remain projections of one program authority.

Rebuild the unified optional interpreter from the same published source chain:

    ./build-unified.sh /path/to/new-unified-build
    python3 smoke_v28.py --unified-core /path/to/new-unified-build/build/bind-core

The independent source build has its own actual SHA, not the historical exact unified runtime. A real inventory filter with lexical break/continue and static record projection returns count 1, first B, qty 9, scanned 2, natural false in 89 steps. Unknown literal field and removed field refuse E_TYPE; an empty-list fatal lookup and attempted lookup retain different trap/Result behavior. [V28 capability supplement](docs/reference/updates-v28.json) describes the explicit new profile. The full exact unified kit also includes a separate native profile; the source build is not automatically admitted to that exact native linker.

For actual exact-kit NodeID regression, see [V28 tests](v28-tests/README.md). The [module experiment source notes](bind-v28-module-experiments/README.md) distinguish independent bounded experiments from default compilation.

## V27 additions: new project, compact text, local distribution, interop

The V27 preview keeps the beginner guides and separately usable V26 Starter instructions. For an actual installed V27 kit, [beginner project creation](docs/BEGINNER-NEW-PROJECT.md) uses the new-project command without writing JSON first. The machine capability reference lives at [docs/reference](docs/reference/README.zh-CN.md).

    python3 smoke_v27.py

This source-only smoke describes the hello template, checks an exact read-only compact structural text roundtrip and inspects synthetic C++ overload declarations using G++ 14.2's actual semantic dumps. The C++ tool is declaration/observed symbol mapping, not general C++ behavior translation, callbacks or execution.

With the separately installed exact stable core at its original default pin:

    python3 smoke_v27.py --exact-core-tests

This creates fresh beginner hello and add projects, shows and modifies a compact local text view through the original independent demo policy (wrong subtraction rejected, revision advances only after the correct edit), checks local package pack/install and ordinary generic immutable update. It requires a matching core; the source build with a different digest is not silently substituted for the historical exact pin.

For TypeScript import, this source preview includes the original adapter and checked SDK, not the third-party npm archive. Supply a separately prepared official TypeScript 5.9.3 package directory (verified actual compiler/lib hashes); no automatic downloads:

    python3 smoke_v27.py --typescript-dir /path/to/verified/typescript/package

The smoke translates an explicit checked-i64 SDK example and actually runs the new candidate. See [interop notes](bind-public-cli-release-v24-next/INTEROP-TYPESCRIPT.md). The separate TypeScript number/f64 interpretation profile requires its exact alternate Float core, not the default core or V27 native. C++ semantic inspection is similarly bounded and never grants FFI.

V27 also carries source and exact dependency manifest for the new invariant-type pure-value shared-native target. Using the existing V26 alternate type core with its original precise digest, the full V27 runtime kit emits true AMD64 machine code, including supported nested generic product/Sum/Map cases. This repository does not redistribute those historical compiled dependencies; use the verified full kit for that optional profile. The existing independently source-built core and earlier direct ELF smoke remain available. No claims of native Float, guarded/async/foreign execution in the new pure-value profile. Actual larger-project maintenance remains scoped; no third-party project changes or private evidence are included here.

## V26 additions and public reproducibility

    python3 smoke_v26.py

This basic smoke inspects the synthetic C function-pointer declaration using the pinned vendored pycparser. The display is signal(sig: i32, handler: CFn(i32)->unit)->CFn(i32)->unit; no C library is loaded, called, or granted callback authority. C declarations do not by themselves enable calling foreign function pointers.

JS code generation now supports closed Sum/Result/Map values and nested combinations, and C one-way code generation supports the admitted scalar, fixed-width and Boolean subset with explicit overflow, traps and evaluation order. Both routes still require the exact original 5ffbc... core at the default pinned location (see below). They produce derived code, not another program authority. With that separately installed executable, and Node/GCC available:

    python3 smoke_v26.py --target-tests

This verifies actual GNU C11 output under UBSan (28), and a synthetic nested Map/Sum update and unknown-key typed Error on Node against the real interpreted result and step counts. The C target emits source, local checked arithmetic header, and manifest; the caller then builds the C program. Not all Bind programs/constraints/resources are admitted.

The invariant-join alternate interpreter builds from the committed ordinary core plus the V25 product-shape and V26 invariant diffs:

    ./build-invariant.sh /path/to/new-invariant-build
    python3 smoke_v26.py --invariant-core /path/to/new-invariant-build/build/bind-core

The separate source-built executable's own digest is explicit. Positive synthetic tests preserve complete business roles in both select branches and independent checked IR; the old invalid role-source and its old independently encoded IR are now rejected with E_TYPE and E_IR. The default core and V25 alternate are unchanged; native support for this alternate is not claimed.

Cross-version goal diff is a read-only check of actual finite observations under one independent target, retaining unknown observations rather than inventing proof. The full V26 kit retains a synthetic fixture; to repeat the 3 regressions, 4 retained matches, 6 unknown check without publishing that historical trace archive:

    python3 smoke_v26.py --installed-kit /path/to/verified-v26-installed-root

Studio now exposes a single pure user-specified derivation for a new stable port and reuses the actual signature planner, independent gate and CAS. A separately runnable synthetic HTTP/Node DOM test lives in v26-tests/derived-ui; it uses the already-published signature fixtures, an isolated fresh work directory and exact guarded historical core. See its README. Real Chromium visual rendering remains unverified.

### Immutable product-shape alternate interpreter

V25 adds compositional typed static field replacement/extension and independent checked-IR enforcement. Its two source diffs apply directly to the unchanged published core sources:

    ./build-product.sh /path/to/new-product-build
    python3 smoke_v25.py --product-core /path/to/new-product-build/build/bind-core

The rebuilt alternate is explicitly pinned by its actual SHA. The public synthetic generic field-transform source/independent IR result is the two records {item:true,tag:1} and {item:"hello",tag:2}, 22 steps. This is not the historical pinned alternate's byte identity, not the default runtime, and not a verified native profile.

### Exact-kit dependent features

The published JavaScript target source and public CLI route retain the independently verified original 5ffbc core pin, do not accept an arbitrary replacement checker, and generate actual independent JavaScript executable modules. To repeat a narrow smoke case, supply the previously installed exact V24 executable and Node:

    python3 smoke_v25.py --exact-core /path/to/exact-v24-core

For local Studio and terminal IDE, the integrated CLI/Studio code is included but the pinned default executable is not redistributed in this repository. Place the exact installed historical core at its own documented default location under the preview root; never copy a different build into the frozen pin. Browser rendering, full desktop GUI and touch support are not established. The new IDE source is only local catalog/project navigation and loopback Studio; it does not grant commits, host capabilities, or another program authority.

Automatic derived signature migration and finite data-leaf correction sources are included. Exact historical guarded workspace/core and independent target artifacts are required for their specialized original tests. The synthetic signature migration regression is included at v25-tests/signature/test_actual.py:

    python3 v25-tests/signature/test_actual.py /path/to/installed-v24-root bind-public-cli-release-v24-next/bind /path/to/new-test-output

This creates new synthetic Project databases only, runs the old independent gate and verifies wrong and stale updates are rejected, never modifies historical or user workspaces. It needs the exact earlier guard-core (41cdf8...) in the installed V24 tree. The derived signature script exercises the actual shared body/call migration, not an unrestricted higher-order transform.

The full historical runtime objects/binaries, earlier verifier binaries, alternate Float/JVM/C++ core kits, legacy Std2 compatibility package and provider evidence, and private projects or approved workspaces are not distributed here. The documented Std2 compatibility probe requires the exact old package/core. Optional exact-pin routes may correctly refuse rather than silently weaken a pin. The public source preview does not claim the full V31 integrated package profiles are reproducible from this repository alone.

## Progress

See the unchanged project goal definitions in [LANGUAGE-GOALS.md](bind-selfhost-v2/docs/LANGUAGE-GOALS.md), the current [V31 goal map](docs/GOAL-MAP-V31.zh-CN.md) and [V31 notes](bind-public-cli-release-v24-next/RELEASE-V31.md). Goal-map evidence describes the full frozen development checkpoint, not proof that every profile is runnable in this smaller source preview.

Neither self-hosting nor a Linux kernel port is the project's final objective. All fourteen language goals are partial.
