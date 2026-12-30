# V129: declaration-only C data pointer / nested callback type inspection

This is the original Bind 0.1 compatibility edge, not another language or runtime. Same inspect-c-declaration command, same pinned pycparser3.00 C AST, explicit LP64 signed/unsigned char. Previously admitted declaration descriptors retain identical v1 bytes. Extended descriptors use bind-c-foreign-type-descriptor-v2 with foreign_data_ref, explicit pointee qualifiers, selected ABI pointer width, and namespace-qualified incomplete opaque struct tags. CPtr is a readable type description only, not a Bind managed resource or authorized address. TypeID reflects exact C scalar distinction and nominal tag; DefID/PortID are stable by explicit namespace / external symbol / ordered argument port; display labels can rename without changing type signature/identity.

Examples:
    typedef unsigned long size_t;
    typedef int (*comparator)(const void *, const void *);
    extern void qsort(void *base, size_t count, size_t size, comparator compare);

    qsort(base: CPtr<void>, count: u64, size: u64, compare: CFn(CPtr<const void>, CPtr<const void>)->i32)->unit

    typedef struct search_ctx SearchCtx;
    struct metadata;
    typedef const struct metadata *(*Resolve)(SearchCtx *, const char *);
    extern Resolve select_resolver(SearchCtx *ctx, int mode);

Works on closed, preprocessed declaration input only. Direct data pointers to void/known scalars/explicit named incomplete outer-scope structs, exact const pointee qualifiers, nested supported callback signatures and function-pointer objects. No actual data pointer object declaration, arbitrary C object layout, aggregate-by-value, arrays, pointer-to-pointer, top-level pointer const, volatile/restrict, variadics/unprototyped syntax, arbitrary attributes, code bodies, unknown tag identity, or arbitrary source preprocessing. Compiler attributes such as actual local libc qsort nonnull are not stripped or inferred; an authored declaration-only cut is compared against the real compiler's type, not a full header contract. No ownership, validity, nullability, alias, bounds, write grant, resource role, calling, registration, execution, dynamic host or FFI permissions are inferred.

Install this component under bind-c-data-pointer-types-v129. Replace only active c_declaration_cli.py with exact payload; preserve historical bind-c-function-types/declare.py (V105 restoration) and existing exact pycparser vendor/manifest/license. No additional vendor/toolchain. Use:
    bind inspect-c-declaration --source header-cut.c --namespace demo.sort --abi lp64-signed-char
Optional --output writes a new descriptor only; optional --expect-input-sha256 pins source.

Actual independent source proof: 5 old V26 admitted descriptors byte-identical including signal. Real qsort C declaration-only cut and 4 authored opaque pointer functions + one callback object mapped through actual AST and emitted canonical C; independent actual GCC -std=c11 -Werror -fsyntax-only checked actual system stdlib.h qsort type + 7 explicit static assertions over opaque fixture signatures, const/nominal pointer distinctions. Canonical emitted C reparse preserves exact TypeIDs and PortIDs. 16 actual negative source declarations, stable display rename and namespace/char ABI/const controls. Candidate real source CLI entrypoint (local isolated new c_declaration_cli and original V105 CLI, not full installed V106) returned legacy signal and both new descriptors exact; wrong source pin/overwrite refused. No runtime/code execution or C call was performed; no claims about arbitrary headers or ability to invoke qsort/signal. The old signal handler FFI remains declaration-only.
