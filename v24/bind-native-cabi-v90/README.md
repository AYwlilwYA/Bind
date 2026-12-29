# V90 direct native AMD64 C ABI library (not C code generation)
Install component/*.py into root bind-native-cabi-v90/; CLI payload
native_cabi_target_cli.py beside active bind, apply PATCH-js_target_cli.py.diff
relative to V89-integrated js_target_cli.py. No old target replacement.
Existing exact historical dependencies pinned by CLI: original
bind-native-scalar-next/src/{direct_legacy_amd64.py,legacy_admission.py,abi64.py},
bind-freestanding-i386-probe/src/{i386.py,x86_64.py},
bind-selfhost-v2-ir-cli-probe/build/bind (original independent scalar checker),
bind-v35-bounded-large-native/component/stable_module_build.py and existing
standard_multi_image_linker.py (same verified DefID union logic), actual
standard current core direct translation. Exact active helper pin a0b1ec98….
No new language primitive, runtime grant, alternative authority, or old
core/standalone mutation. Current schema1 direct-static ordinary pure
i64/Bool only, no roles, imports, constraints, async/atomic/dynamic closure,
narrow/unsigned, heap or arbitrary FFI. Finite bounded acyclic call stack;
64 functions, 16 scalar ports max, 64 locals/operand depth, old 4096B
static carrier stack bound plus known veneer frame. User ABI is fixed-width
System V Linux x86-64, Rust/Android/Windows not tested.

Current standard public preflight per explicitly selected actual exported
DefID, original root-only source projection of identical graph and exact
lowered transport, current actual translate+independent check-ir. Then
existing verified DefID descriptor merge checks exact overlapping semantics
and rooted closure. Each entry of merged IR independently checked by
current real checker and old independent IR-only carrier checker (actual
root-only entry copy) before emission. No fabricated source or workspace
Gate; source check is not business approval. Separate fresh real ordinary
workspace Gate and real prior shared native single-image tests.

Original direct AMD64 scalar emitter from historical native-scalar-next
already emits genuine ELF64 ET_REL and has actual value/fuel checked
carrier convention, direct machine IMUL/CQO/IDIV and exact ordered calls.
V90 copies only its emit function and its exact subset analyzer, with one
semantic-coverage addition to each: already existing eager IR select
(cond,then-value,else-value), where all operands have been evaluated
before selecting a value slot. No source lowering or new IR opcode,
no hidden laziness. Direct machine branch chooses slot with one original
instruction fuel tick. Actual 18/19 non-select functions have byte-exact
original emitter and identical relocations; historical source unchanged.

Actual direct AMD64 ABI veneer emits native instructions only: preserves
public caller values, checked PortID->wire-name bijection, saves explicit
output pointer, normalizes bool from low ABI byte, validates 0/1, pushes
caller-supplied values to exact checked carrier argument slots (register
and stack). No source C/assembly generated or compiled by target, no
interpreter/runtime/external dependency. The only generated textual
interface is C declarations in .h. Each call has private scratch result
and fresh fuel, original machine carrier decrements once per actually
executed checked instruction and returns local status. Public output
written iff success. Existing V89 C ABI status0=value,1 E_OVERFLOW,
2 E_DIV_ZERO,3 E_TYPE (invalid bool),4 E_OUTPUT (null pointer) preserved.
New explicit native-only bounded resource status5=E_BUDGET; status6
E_RUNTIME reserved unexpected internal status fail closed. Invalid
non-null/unaligned/retired pointer remains caller responsibility/UB.
Default fuel10,000,000, optional 1..10,000,000 at build time, no arbitrary
global mutation; actual exact limited resource behavior proven separately.
Existing compatibility target --target c-abi still same original behavior
and byte-exact GCC-produced library; new target explicitly
--target c-abi-native.

Actual object is existing direct ELF writer, native emitter + machine
veneers. Trusted pinned objcopy localizes every internal DefID symbol
to prevent external calls/interposition; pinned GNU ld directly links
one ET_REL to shared ELF with --no-undefined, no startup/standard library,
no assembler or compiler, nonexecuting stack, SONAME; pinned ar archives
same direct object. Actual nm verifies .o/.a/.so all exact public symbol
set, no object or dynamic unknown references, actual readelf verifies
ELF64 AMD64 DYN, no NEEDED/init/fini/relocations, actual objdump retained.
No executed unknown DSO, no code path fallback to C or interpreted.

Public reproduce:
    mkdir new-dir
    tests/build-target.sh /path/to/bind tests/source.json new-dir
or:
    bind compile-target --target c-abi-native --standard bind-0.1 --source tests/source.json --cabi-export 'bind_report=Biz.Report@1::report' --cabi-export 'bind_quote=Biz.Price@1::quote' --cabi-export 'bind_eligible=Biz.Policy@1::eligible' --cabi-export 'bind_triangle=Biz.Math@1::triangle' --cabi-export 'bind_risk=Biz.Policy@1::risk' --cabi-export 'bind_check_divide=Biz.Policy@1::check_div_if' --output new-dir/libsettlement.so
Outputs libsettlement.so/.a/.o and bind_cabi.h + manifest; no .c.
    gcc -std=c11 -O2 -Inew-dir tests/Consumer.c new-dir/libsettlement.a -o consumer-c
    g++ -std=c++17 -O2 -Inew-dir -x c++ tests/Consumer.c -x none -Lnew-dir -lsettlement -o consumer-cpp
Use archived static.input/shared.input for actual original 166+4 controls:
    ./consumer-c < static.input
    LD_LIBRARY_PATH="$PWD/new-dir" ./consumer-cpp < shared.input
Actual old V89 consumer-shared binary SHA60ca4288… and object97a10dbc…
included in binary evidence; run same old dynamic binary without recompiling
against original and edited native library; static consumer needs relink
only against new archive. Original/edited/detached display project source
included. Actual new per-call fuel control: same command with --cabi-fuel 7,
8,32, new output directory per artifact. Actual fuel-matrix.py verifies
original source VM/independent IR and external old consumer same statuses.
For 16-port ABI: 
    mkdir wide-new
    bind compile-target --target c-abi-native --standard bind-0.1 --source tests/wide-source.json --cabi-export 'bind_wide=Demo.Wide@1::main' --output wide-new/libwide.so
    gcc -std=c11 -O2 -Iwide-new tests/WideConsumer.c wide-new/libwide.a -o wide-consumer
Use evidence wide-input.txt. Wide source is a new detached canonical
fixture using exact old authored wide-call graph with reversed new main
PortIDs (never an existing workspace migration); real direct decoder
proves same original compatibility wire. Actual checked carrier order
[15..0] vs public PortID, 16 external params with uint8 Bool and 17th
out pointer on stack, two nested reordered calls. 23 cases independent
numeric expected, actual source VM and independent IR for admitted Bool,
actual separate C static and C++ shared consumption. Invalid ABI bool
checked at veneer; null control checked.

Actual 4 packages/5 modules19 defs46 PortIDs original V89 authored
business example. Six roots, all actual current & legacy merged IR
checks, main union c610485e… original direct library SHAef933ef2…,
edited fee5->7 library2b733bbc…, display-only rename/order .so/.a/.o/.h
all same bytes. Fresh original/edited independent synthetic business
policy 142 cases per version accepted by actual original Gate and
native single image; original native SHA475ef2f1… edited cc68834a…,
all original166/edited166 actual source VM + exact independent IR +
original shared native ELF same results/errors and respective Bind steps.
Direct library external static/dynamic each same independent166 plus4
ABI controls; exact old C++ binary reused original+edited and old C
object relink. Real two eight-thread tests 32,000 calls each no failures.
Actual low fuel7,8,32: 18+18+166=202 cases cross old external binary,
current VM and independent IR. Budget7 preempts deliberate arithmetic
traps before execution, same exact case at8 returns original overflow/
div-zero, 32 exact-step successes retained, actual budget errors and
post-trap recovery no output overwrite. Actual old V89 --target c-abi
still produces c9317efc… identical original artifact. Fourteen negative
attempts no derived outputs. Existing independently authored fixtures,
not external project migration. No public writes.
