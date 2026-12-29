# Bind V24 source preview

This is a small, independently built **source preview** of the V24 development checkpoint, not the complete V24 historical evidence bundle or a production release. The repository's original MITNC-1.0 license remains in effect for original Bind work. Vendored pycparser is under its own accompanying license.

The graph-oriented public command, default V19 shared core sources used by V24, build recipe, selected ordinary library sources, translators, studio and supporting source modules are included. The source core is reconstructed from 73 files matching the V24 runtime source-lock, together with the exact SQLite manifest and JVM provider sources from the corresponding checkpoints.

## Build and smoke test (Linux AMD64)

Requires GCC/G++ 14, GNU Make, Python 3, zlib development files (static libz.a), and standard Linux development headers. OpenSSL headers are required by the JVM provider build; its shared SHA implementation uses Bind's digest. SQLite and JVM host profiles remain restricted to separately approved exact platform identities; this preview does not claim they have been independently exercised here.

    make -C core-source -j2
    python3 smoke_test.py

The source build has its own actual SHA256 and is intentionally not substituted for the historical V24 default binary pin. The smoke test explicitly pins the rebuilt executable, validates the ordinary program, runs it, and compiles an explicit fixed-width integer program to a native standalone ELF. The full historical kit (including the old verifier binary, earlier runtime objects, alternate Float/JVM/C++ cores and original evidence/approved workspaces) is not published in this source preview. Commands needing files from that kit can correctly refuse rather than silently weaken a pin. The actual source-build arithmetic result is 28; the native and interpreted unsigned 32-bit wraparound both produce zero. The original release remains separately preserved.

## Progress

See the unchanged project goals in [LANGUAGE-GOALS.md](bind-selfhost-v2/docs/LANGUAGE-GOALS.md) and the independent [V24 goal map](bind-public-cli-release-v24-next/GOAL-STATUS.md). Goal-map evidence describes the full frozen checkpoint, not proof that every profile is runnable in this smaller source preview.

Neither self-hosting nor a Linux kernel port is the project's final objective. All fourteen language goals are partial.
