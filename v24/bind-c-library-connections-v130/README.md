# V130: an exact, read-only existing C library connection view

Same Bind 0.1, existing C library catalog and existing original precompiled library provider. No FFI call, host grant, library rewrite, dynamic loader, new language primitive or accepted ProgramPin. This first bounded view supports only crc32 of reviewed zlib 1.3.1. Default c-library inspect without the new flag retains the same output.

    bind c-library inspect --library zlib --symbol crc32 --connections

The actual old backend verifies official libclang C header metadata, exact existing static archive/provider/core and binding policy. The pinned V129 C declaration AST inspector derives external DefID/TypeID/PortID from attributed canonical C carriers—not from symbol name guesses. The view verifies the actual inspected binding row against its exact original binding manifest, named typed package and host policy files and emits only a compact cross-reference.

    C:    crc32(crc: u64, buf: CPtr<const u8>, len: u32)->u64
    Bind: crc32(seed:i64, bytes:list<i64>)->i64

    seed  --> crc   (existing reviewed 0..4294967295)
    bytes --> buf   (existing readonly-call-duration, < =1MiB)
          --> len   (existing derived length; not user-supplied independent port)
    result         (existing checked 0..4294967295)
    empty bytes use nonnull pointer, explicitly specified by existing policy

The external three PortIDs represent C declaration positions. The two Bind port names are the exact existing legacy typed package ports, not invented direct PortIDs or a user's current graph. Type compatibility alone does not grant permissions or infer ownership, alias, address validity or mutation. The existing grant zlib-crc32 is metadata only; default grants empty, permission_granted false, foreign_execution false.

If checking one's own equivalent declaration cut, supply --connection-source and its exact raw SHA via --expect-connection-source-sha256. Explicit namespace/ABI assertions, if supplied, must be zlib.1.3.1 and lp64-signed-char respectively. Different display labels are allowed when actual AST signature/ordered types/identity are identical; wrong signedness, const, arity, symbol or order reject. Unknown qsort absent from reviewed zlib header is NOT_ADMITTED; declared unreviewed crc32_z is NOT_ADMITTED; existing reviewed adler32 is outside this first connection-view scope and NOT_ADMITTED by this view only. The original runtime/c-library route remains unchanged.

Product installation: bind-c-library-connections-v130/{connections.py,README.md}, active c_library_cli.py replacement and precisely two existing bind outer pins updated. Requires V129 exact declaration component and active c_declaration_cli.py; keep prior bind-c-function-types declaration source and existing vendor/old library catalog, providers and packages exact, no new vendor. Actual candidate tested through independent argparse registration/invocation using original V105 actual source CLI helpers and unchanged genuine V105 backend, isolated candidate modules, not a full installed V106. Two positive views, thirteen actual CLI refusals, seven internal corruption controls (including wrong PortID/TypeID, derived length collision, forged in-range policy, fake grant/execution), old default byte-identical, no foreign execution. Wait official V106 replay.
