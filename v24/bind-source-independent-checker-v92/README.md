# V92 explicit source-built independent verifier for native scalar C ABI
Install component/ under kit/bind-source-independent-checker-v92/,
cli_payload/source_native_cabi_target_cli.py beside active CLI, and
PATCH-js_target_cli.py.diff relative to V91-integrated dispatcher.
Exact CLI SHA d3902538…; source checker helper f59af65b…; build lock
d36bfe2a…; the same original V90 direct native emitter component and
exact current standard source-check/lowering/IR core remain required.
New explicit target c-abi-native-source. Old c-abi-native and original
historical verifier pin 055ceacb… remain unchanged and are *not*
silently substituted. Original product target c-abi-native-product
unchanged; it still has authentic original V19 carrier and historical
checker requirements. This increment removes one actual independent
checker binary dependency for scalar development, not all Bind historic
binary/runtime dependencies or a full source bootstrap.

## Historical recovery and source authority
The known original 055ceacbcc28156825a258634bc4f55dc04db3d43cc21e842d6ef5f6d0fe1830
binary ELF contains translation-unit name selfhost_ir_closure.cpp and
an old checked-IR CLI. Original historical source/recipe for its exact
bytes not found: active original project tree contained only its binary;
258 distinct local Bind ZIP central directories checked for source
paths; three plausible public AYwlilwYA/Bind history paths returned no
commits. Eight authorized earlier user Library archive candidates checked;
the public CLI preview archive contains a 1,015,112-byte binary member,
not exact rebuildable source. The other older ELF archives are proof
executables. Do not claim exact reconstruction of that binary.
However two separate user-delivered source archives, 
Bind-Selfhost-Wave1-Source.zip and Bind-Compiler-Maintenance-Preview.zip,
contain exactly byte-identical five original project source files:
src/selfhost_ir.cpp, src/json.cpp, src/frontend_detail.hpp,
include/ir.hpp, include/selfhost_ir.hpp. Original Wave1 loader comments
explicitly say it is independent of lower()/frontend and reads checked
IR, never source authority. Those exact files copied unmodified.
Original archive SHA256, individual source SHA256 in build-lock.json,
archived provenance receipt. New small launcher only performs bounded
regular-file read, original JSON parse, original load_selfhost_ir
independent verifier, and JSON status return. No source parser,
interpreter, lower(), frontend or VM linked. Current author's own
project LICENSE retained verbatim: MIT + NO CLAUDE License (MITNC-1.0,
LicenseRef-MITNC-1.0), actual public repo blob
dc3d1644dcfa31b076f4cac407a6bc2cac9f47af, SHA256
15725ab27c839e1879e8f5d3dfe37d3b4b68998d204c4ba6460b57f128957a1a.
Not standard MIT; preserve actual project license notice/restrictions.
No third-party source/header copies or external code. No historical or
new compiled checker binary is included in this component or freeze.

## Actual source-only build of checker
    python3 bind-source-independent-checker-v92/source_checker_build.py --output new-checker-dir
    ./new-checker-dir/build/checker check-ir tests/actual-primary-ir.json
Exact local GCC14.2 C++20/Linux x86-64 toolchain flags from lock, six
source files (five original + new CLI launcher), independently compiled
three TUs, 281 distinct actual compiler system headers plus precise
tool/link inputs (302 distinct checked dependencies), exact source
and object SHA256, actual dependency set/hash before/after build,
ordered actual GNU linker input trace, expected new checker SHA
5a46dffa0ecfe4dcc8f3472eeb03b3dd604a4227fc7cd27cd3019c83311417c5.
Actual two independent directories with one-shot vs separate TU build
and actual locked build helper all reproduced exact new bytes; repeated
public target builds exact again, private temp fresh every run.
No system headers/libraries shipped, hashes only; installed normal
pinned local GCC/system dependencies required, different environment
fails closed, no implicit tool download/install, no cross-platform
reproducibility claim. The new checker is not the historical binary, has
its own source-kind and explicit root receipts. Current exact standard
core and public checker still required, as with V90; full historical
runtime source-only reproduction not claimed.

## Semantics and genuine difference
18 actual IR witnesses (original/edited 6 scalar roots each, 16-port
wide, actual pure fixed record carrier/identity) accepted by both
original historical binary and freshly source-built checker. Actual
entry/functions/import counts equal. 33 malformed descriptor/JSON
mutation controls both reject (schema, imports, effects, index/order,
types/params, unknown op, ordinal/arity/edges, CFG/stack, uninitialized,
duplicates, invalid UTF8/JSON/overflow). Two actual scope differences:
historical closure-extended checker accepts the valid documented
closure IR and a type_params metadata mutation; original Wave1 source
checker explicitly refuses both. Actual existing V90 native subset
analyzer independently rejects both (nonempty generics/effect signature),
and new public target actual canonical closure fixture refused with
E_TARGET_UNSUPPORTED, no output. These differences are deliberately
outside the admitted target, not an equivalence claim over all old IR.
The product IR scope comparison is a checker test, not authorization
to add product support to this scalar output route. No fallback to old
binary, no replacement of old source/runtime semantics.

## Public use
    mkdir new-dir
    tests/build-target.sh /path/to/bind tests/source.json new-dir
or:
    bind compile-target --target c-abi-native-source --standard bind-0.1 --source tests/source.json --cabi-export 'bind_report=Biz.Report@1::report' --cabi-export 'bind_quote=Biz.Price@1::quote' --cabi-export 'bind_eligible=Biz.Policy@1::eligible' --cabi-export 'bind_triangle=Biz.Math@1::triangle' --cabi-export 'bind_risk=Biz.Policy@1::risk' --cabi-export 'bind_check_divide=Biz.Policy@1::check_div_if' --output new-dir/libsettlement.so
This fresh route builds new original-source independent checker in
private temp after actual current standard root preflight/translation,
independently verifies checked union for each exact root by current
checker and new rebuilt checker, then uses exact original V90 direct
AMD64 native emitter/ABI/ELF restrictions. No C/ASM business code
generation, no VM in output, and no historical binary access to verifier.
Source authority unchanged; source-only preflight not business approval.
Scope V90 pure schema1 i64/Bool, static acyclic calls, ≤64 definitions,
≤16 ports, exact numeric PortID->carrier bijection, old status/fuel/
out-pointer restrictions and existing direct backend. Default10M fuel,
explicit --cabi-fuel bounded 1..10M; old symbols/statuses unchanged.
New checker is independent of current translator yet never broadens
existing native admission. External Linux x86-64 C/C++ only; Rust,
Android, Windows not tested.

Actual small source-only verifier overlay intentionally absent
bind-selfhost-v2-ir-cli-probe/build/bind; historical i386.py module
default VERIFY points to missing path, old historical target actual
E_ENGINE no artifacts. New actual c-abi-native-source successfully
generated artifact with original current standard core still exact.
Old target untouched; return source-checker provenance in manifest.

## Actual outcomes
Original, edited, display-only, wide16 machine .so/.a/.o exact
byte-identical to historical V90 original archives, original SO
ef933ef2b80a2d00c082808ad7b64275e46bba34ad0ebea64efb18fc1c86e462,
edited2b733bbc5768f2ab41f78cc9e3237e3b8c4268e15ed992a491725563c78e25cc,
wide184534593c1cc19fdfb0f02c9148377da7c64568496c189115b5a3a19cd44f81.
Six actual checked roots original/edited/display, one wide root all
independently source-built verified. Old compiled C++ consumer SHA
60ca4288… reused original/edited without recompilation; old C object
97a10dbc… relinked only; actual external original/edited 166×4 +4
ABI controls each, original/edited eight threads each 32k calls zero
failures. Wide16 reversed-PID23 independent oracle/current VM/IR,
C static/C++ shared cases all exact. All original/edited 166 each
actual current source VM/independently checked IR and exact old V90
native ELF re-executed, original outcomes/steps same. V90 prior
fresh original and edited 142-case Gate evidence maintained; no new
authority update or claimed new admission Gate. 14 old scope controls
plus actual canonical closure rejected no output. Four exact source
build tamper/missing input controls (source changed, lock changed,
helper changed, include missing) reject E_ENGINE with no output;
restore own temporary overlay source exact then actual new route
again reproduces original library bytes. No old/new compiled verifier
binary shipped, only source/build files and JSON/text receipts; machine
library example files in private evidence separate from source component.
