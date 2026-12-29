# V91 direct native fixed POD product C ABI
Install component/product_cabi.py into kit/bind-product-cabi-v91/,
cli_payload/product_cabi_target_cli.py beside active CLI, and apply
PATCH-js_target_cli.py.diff against V90-integrated target dispatcher.
Exact helper hash 672afb4c…; all existing product, recursive, mixed,
scalar, machine-core and original verifier components pinned by module.
No core/source authority/new semantics; no C/assembly implementation
generation, interpreter or runtime loader. Original scalar c-abi-native,
generated C compatibility c-abi and old product executable unchanged.
Actual direct object + pinned objcopy/ld/ar.

## User boundary and scope
Explicit --target c-abi-native-product, ordinary direct-static canonical
Bind 0.1 source, no alternate core or import. Selected public DefIDs
explicit --cabi-export alias=qualifiedDefID. Stable input PortID
ascending numeric order, verified exact bijection to actual checked
carrier formal names/slots/types; mutable display order/names irrelevant.
Existing structural fixed i64/Bool products only (including nested
records, immutable before/after update), fields actual canonical names
and checked shape. No nominal role, generic/transitive foreign ABI
assumption, arbitrary C struct memory layouts, arbitrary pointers,
async/effect/state/atomic/constraints, dynamic callable, mutable product,
heap, dynamic allocation or recursion. Total fixed external input/output
each 1..32 8-byte scalar carriers, ≤16 ports, ≤64 original functions,
original plan max4096B per activation, proven total current acyclic stack
bound ≤16KiB, per-call private 1..10M instruction fuel default10M.
Zero input and pure scalar use other existing target routes (not admitted
here). Linux x86-64 SysV only; Rust/Windows/Android not tested.

Generated header declares exact C POD types, nested records, 8-byte
i64 and uint64 Bool carriers; Bool 0/1. Checked exact type/layout/offset/
8-byte alignment static assertions in both C11/C++17. No padding-dependent
guessing. Unicode/unsafe C field names get deterministic safe field
symbols; manifest maps actual field name/path/type/offset. Structural
field rename changes ABI descriptor and is not silently aliased. Input/
output each a pointer, exact byte length, two 64-bit tag words (128-bit
derived declaration fingerprint, full SHA256 in manifest). Tags include
DefID and stable formal IDs/types/offsets or return shape; not a security
credential. No implicit pointer ownership transfer. The caller MUST provide
valid live accessible memory of specified length, exact alignment and
no concurrent mutation; implementation cannot prove arbitrary nonnull
pointer validity. Machine veneer checks null, lengths, both tag halves,
alignment, unsigned end-address range overflow, no input/output overlap
BEFORE reading. Copies each input leaf into private local buffer, verifies
all Bool carriers, only passes private pointers into original ProductFrame.
Restore original R15, local activation depth context, per-call fuel.
Result is produced in private scratch and Bool result check completes
before any caller output write. On any reported error no output bytes
written; input remains unchanged. Valid disjoint adjacent buffers accepted.
No promise about signal/OOM/invalid non-null storage/concurrent memory races
outside contract. Status names in final header BIND_PRODUCT_*; numeric
0 value,1 E_OVERFLOW,2 E_DIV_ZERO,3 E_TYPE,4 E_OUTPUT,5 E_BUDGET,6 E_RUNTIME
(unexpected internal status),7 E_LAYOUT,8 E_OWNERSHIP,9 E_DEPTH. Existing
scalar numeric statuses unchanged. New header independent guard and shared
structural type guards; final C and C++ single translation unit directly
links actual scalar V90 and two product libraries without macro/enum/type
conflict. No changes to old scalar header.

## Original actual compiler identity
Current standard source check per selected original root plus current
translate/independent check-ir. Current transport genuinely schema1 on
simple record identity, or schema5 with source_schema=1, exact empty
constraints/atomic_regions/imports for complex product ops. The same
exact original canonical-lowered ordinary source is actually translated
by old exact V19 core 5ffbc426… to genuine schema1; require exact source
hash, resolved graph hash, full function table/ports/instructions/paths/
entry/imports, and independently checked original old IR receipt. We
never strip metadata to invent a carrier schema. Actual stable DefID
union merge on each set; exact full checked descriptors must match, both
current and historical carrier union checked separately per root; actual
original legacy IR-only producer verifier independently checks each old
root-entry union. ProductIO plan and ProductFrame exact original machine
renderer used (no semantic modification), original recursive frame R15
private carrier context supplied by new bounded acyclic veneer. Original
historical ProductIO emitter actual separate exact source clone produces
object SHA7b015e489b7d312e7e294c03bdaa79390c2d42761e2f1a6ee7965389bcd40a7c
identical to original internal machine-body object in target evidence.
Historical source unchanged. Initial symlink old build rejected
path-relative proof; corrected small exact source copy allowed actual old
emitter to run without changing verifier/source. Original machine bodies
retained; veneers appended direct machine bytes. Pinned objcopy localizes
all original private carrier symbols, GNU ld directly links no C/ASM/
stdlib, no undefined/NEEDED/init/dynamic relocations; actual readelf/nm/
objdump in manifest. Static .a from same object.

## Real public reproduce
    mkdir new-dir
    tests/build-target.sh /path/to/bind tests/source.json new-dir
Equivalent:
    bind compile-target --target c-abi-native-product --standard bind-0.1 --source tests/source.json --cabi-export 'bind_invoice=Demo.Invoice@1::main' --cabi-export 'bind_update=Demo.Invoice@1::update' --output new-dir/libinvoice.so
Outputs .so/.a/.o/header/manifest, no implementation .c. Real C/C++ consumer:
    gcc -std=c11 -O2 -Inew-dir tests/Consumer.c new-dir/libinvoice.a -o consumer-c
    g++ -std=c++17 -O2 -Inew-dir -x c++ tests/Consumer.c -x none -Lnew-dir -linvoice -o consumer-cpp
    ./consumer-c < static.input
    LD_LIBRARY_PATH="$PWD/new-dir" ./consumer-cpp < shared.input
Inputs archived in actual-source-receipts. Regenerate edited in separate
new directory with same library basename/exported layout. Reuse exact
old dynamic consumer binary with edited directory in LD_LIBRARY_PATH,
static consumer original .o re-link only. Current final new-header
consumer source uses BIND_PRODUCT names. Old consumer binary compiled
from pre-header test source retained; new header spelling does not
change ABI/machine bytes. Both actual old and final new consumer runs
produce same exact matrices.
For scope schema1 identity:
    mkdir id-new
    bind compile-target --target c-abi-native-product --standard bind-0.1 --source tests/schema1-product-source.json --cabi-export 'bind_identity=Demo.Identity@1::main' --output id-new/libidentity.so
    gcc -std=c11 -Iid-new tests/Identity.c id-new/libidentity.a -o identity
    ./identity
Actual 8 min/max/-1/0, bool pairs source VM/current IR/actual old IR/
C consumer match.
Actual root tests native-root-gate.sh uses same graph explicitly projected
root-only entry. Four original/edited x main/update canonical sources
and synthetic independently authored policies included. Use original
physical installed CLI for native compile, not symlink-only source
overlay. Real existing standard multi-entry workspace currently rejects
record roots E_SCOPE multi-entry explicitly supported scalar root only
(kept negative); do NOT claim unified multi-entry business Gate supported.
Each root-only projection same definition graph except entry, separately
actual approved synthetic policy + fresh Gate/current original native.
No user business approval represented here. First single-root setup
omitted required case entry field, actual E_POLICY retained; corrected
same-root policy includes exact entry. Symlink-only overlay native
compile refused exact physical component E_ENGINE; unchanged physical
installed CLI native runs succeeded. Old original root policy against
edited root rejects actual E_VALIDATOR case0; new synthetic independent
policy selected explicitly, no old store mutation.

## Actual results
Own historical invoice-json fixture current ordinary canonical two
modules/two exports, nested before/after value semantics, UTF-8 field
name containing quote/backslash, exact 48B input, main88B/update40B output.
Original schema5 union2e6e33ff… / actual old schema1 carrier59d85292…;
original .so ab5ddb8b… -> edited quantity+1 .so7459f01e…; display-only
names/order .o/.so/.a/header exact same final bytes. Original and edited
identical external header. Original/edited 104 cases each independent
Python oracle; current source VM/current independently checked IR,
actual old carrier checked IR, original current native ELF all exact
results/status and same observed native/IR steps. Original root Gates
48+48 approved cases with actual native d5e12788…/ef04de2d…,
edited 47+47 actual bb60c931…/c9465307…. Each C static and C++ dynamic
104 outcomes+17 ABI controls incl bad lengths, tag halves, wrong root,
null, bool2, misaligned, unsigned address wrap, overlap, legitimate
adjacent views, actual nonvolatile R15 preservation, trap no-write,
input unchanged. Old C++ ce1cd8dc… no recompile edited, old C object
4d8b1784… relink; final C and C++ headers include all three libraries
in one process with actual scalar triangle15/invoice35/identity9 true.
Eight-thread per variant 16000 actual calls, zero failures. Packed
header compilation actual rejects wrong layout alignment. Fuel limits
8,9,37,38×104=416 original source/current IR/old carrier IR/original
native/direct external C ABI exact outcomes; fuel8 preempts overflow,
9 reaches actual original overflow; fuel37 preempts main normal result;
38 exact main operation count succeeds. Caller output untouched on
budget/error (explicit tested).
17 negative target commands refuse without output incl genuine
33-field valid current source preflight but product target resource
rejection, pure scalar directs to existing c-abi-native. Final direct
native scalar and GCC C compatibility actual previous artifact bytes
unchanged ef933ef2… and c9317efc…. No external source/shared user data,
no public writes.
