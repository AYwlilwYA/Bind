# Bind V25 incremental source preview

This source tree reuses the V24 source-preview directory name for compatibility; it now carries the V25 increment. The old V24 preview remains in the previous Git commit. This is not the full historical V25 runtime/evidence kit or a production release. The repository's original MITNC-1.0 license remains in effect for original Bind work. Vendored pycparser is under its own accompanying license.

## Build and smoke test (Linux AMD64)

Requires GCC/G++ 14, GNU Make, Python 3, zlib development files (static libz.a), and standard Linux development headers. OpenSSL headers are required by the JVM provider build; its shared SHA implementation uses Bind's digest. SQLite/JVM host profiles remain restricted to independently approved exact platform identities.

    make -C core-source -j2
    python3 smoke_test.py
    python3 smoke_v25.py

The original ordinary core source is unchanged from the V24 preview. The source build has its own actual SHA256 and is intentionally not substituted for the historical default binary pin. The initial smoke test validates ordinary interpretation (28) and direct fixed-width ELF wraparound (0). The V25 smoke checks local exact automatic package-lock creation, Unicode percent encoding, three-way typed map merge, a synthetic multi-cause maintenance example, and bounded Python range/map import, native Python projection and actual Bind interpretation. These run on the independently built core; no historical installation required.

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

The full historical runtime objects/binaries, earlier verifier binaries, alternate Float/JVM/C++ core kits, legacy Std2 compatibility package and provider evidence, and private projects or approved workspaces are not distributed here. The documented Std2 compatibility probe requires the exact old package/core. Optional exact-pin routes may correctly refuse rather than silently weaken a pin. The public source preview does not claim the full V25 integrated package profiles are reproducible from this repository alone.

## Progress

See the unchanged project goal definitions in [LANGUAGE-GOALS.md](bind-selfhost-v2/docs/LANGUAGE-GOALS.md), the current [V25 goal map](bind-public-cli-release-v24-next/GOAL-STATUS.md) and [V25 notes](bind-public-cli-release-v24-next/RELEASE-V25.md). Goal-map evidence describes the full frozen development checkpoint, not proof that every profile is runnable in this smaller source preview.

Neither self-hosting nor a Linux kernel port is the project's final objective. All fourteen language goals are partial.
