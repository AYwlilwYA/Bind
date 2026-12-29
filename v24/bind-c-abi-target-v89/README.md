# V89 derived C ABI libraries from ordinary Bind 0.1
Install component/cabi_codegen.py at kit root bind-c-abi-target-v89/,
cli_payload/cabi_target_cli.py beside active CLI, and apply
PATCH-js_target_cli.py.diff (against the exact V85 Java-integrated
js_target_cli.py; does not touch existing JS/C/Java semantic paths).
Retain exact already installed bind-java-execution-target-v85/java_codegen.py
967c68d1… for shared structured ordering and validation, and the current
ordinary standard source/transport/IR interfaces. No language primitive,
runtime grant, new authority, or core change.

Actual local official GCC14.2 C11 machine library target. Source remains
ordinary Bind, generated C is a derived artifact, not the Bind direct-native
path; output is true ELF x86-64 dynamic .so and static .a (independent C/C++
callers, no embedded VM or runtime link). Current implementation uses
explicit pure i64/Bool and static acyclic functions only. Each public alias
must be an explicit bind_NAME and an actual public qualified DefID;
all original DefIDs must be checked by selected root projections. Exact
PortID order is ascending numeric PortID, not mutable display order.
Each source argument is evaluated in original ordered edge order before
calling the chosen static target. Structured activate once/keep, local bind,
eager select, logical short circuit and checked arithmetic preserve actual
semantics, with no unchecked C signed overflow; GCC overflow builtins,
truncation, explicit checked divide and min/-1 mod=0. Internal failure
propagates a per-call local status immediately; no longjmp, process exit,
thread-global status or output write on trap. Actual external ABI uses
int64_t or uint8_t parameters, int32_t status, caller-owned output pointer
only written on success. Bool must be 0/1, null output rejected, invalid
non-null storage/unaligned/dangling pointers remain caller UB. Status code
0 success,1 E_OVERFLOW,2 E_DIV_ZERO,3 E_TYPE,4 E_OUTPUT (ABI null output).
No unsigned/narrow values, generic role/product/sum data, dynamic target,
recursion, effects, arbitrary resources, host grants, arbitrary callback,
ABI version migration or runtime budget claim. Real source/IR check for
each exported root with exact entry-only detached projection of *same*
authority, actual independent check-ir and exact lower digest. Source
preflight is not business accepted, no workspace created.

    mkdir new-dir
    bind compile-target --target c-abi --standard bind-0.1 --source tests/source.json --cabi-export 'bind_report=Biz.Report@1::report' --cabi-export 'bind_quote=Biz.Price@1::quote' --cabi-export 'bind_eligible=Biz.Policy@1::eligible' --cabi-export 'bind_triangle=Biz.Math@1::triangle' --cabi-export 'bind_risk=Biz.Policy@1::risk' --cabi-export 'bind_check_divide=Biz.Policy@1::check_div_if' --output new-dir/libsettlement.so
    gcc -std=c11 -O2 -Inew-dir tests/Consumer.c new-dir/libsettlement.a -o consumer-c
    g++ -std=c++17 -O2 -Inew-dir -x c++ tests/Consumer.c -x none -Lnew-dir -lsettlement -o consumer-cpp
    python tests/oracle.py > oracle.json
Use archived static.input/shared.input for all independent matrix calls.
    ./consumer-c < static.input
    LD_LIBRARY_PATH="$PWD/new-dir" ./consumer-cpp < shared.input
To compare edited graph regenerate in another new directory, keep same
library basename/explicit ABI and run the exact old shared consumer with
LD_LIBRARY_PATH set to new library. Static archive callers need re-link (old
consumer object unchanged). Compare edited matrix from archived inputs.
Separate business/native validation:
    tests/native-gate.sh /path/to/bind tests/source.json tests/policy.json native-original
    tests/native-gate.sh /path/to/bind tests/edited-source.json tests/edited-policy.json native-edited
Use tests/native-matrix.py and archived oracle files for all independent VM,
IR and true Bind native ELF tests. See source receipts archive for exact
preflight/root/transport/independent check receipts and output statuses.

Actual 4 packages/5 modules19 definitions46 ports, six exported C symbols
verified exact in real .so and archive, no dynamic undefined references,
NEEDED or initializer. Preflight/call mapping actual same standard
semantic graph (ordinary source, not migrated from an external language).
Fresh accepted synthetic business policy each 142 cases and original native
single image (original 475ef2f1… edited cc68834a…) actual full original
Gate and native verification; these native ELF files unrelated to GCC's
derived machine code library. All 166 cases per original/edited source VM,
independent IR and native same respective results/error and exact steps.
External C static, C++ dynamic, UBSan-generated source (test only) each
166 cases per variant plus 4 ABI controls incl invalid bool/null out and
success after traps. Consumer output unchanged on traps actual assertion.
Edited fee5→7, old dynamic consumer binary unmodified 60ca4288…, original
static consumer object 97a10dbc… reused/relinked against edited archive.
Dynamic shared consumer 166 exact outcomes after swap, no recompilation.
C++ 8 threads per variant ×1000×4 calls, 32,000 per variant zero failures,
competing trap order, short-circuit skipping, successful post-trap call
and caller output checked. Display-only rename/port reorder .so/.a/.h
identical; previous public JS/C generated source identical to V85 receipt,
actual Node/GCC output42; old Java JAR exactly SHA11b6248a… and original
consumer.class executes166 rows. Twelve negative target attempts refuse
without creating derived artifacts. Original legacy test first omitted
required a,b and rejected E_PORT; corrected input40,2 returns42.
Official rustc/cargo not present on known executable paths; no installation
or tool workaround. C ABI is usable integration design for a future Rust
extern C consumer, but real Rust, Android, Windows, other architectures
or foreign toolchain availability are not verified. Rust library import not
implemented in this component. Linux x86-64 GCC14 actual external C/C++
consumer tested only. Compiler/tool pins are exact local GCC/cc1/as/ld/
collect2/ar/nm/readelf; no arbitrary toolchain selection.
No user's data or external source copied; independent authored fixture
from own V85, no public writes.
