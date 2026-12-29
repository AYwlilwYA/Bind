# V88 one reviewed C library catalog (same Bind 0.1)
Install component/ as bind-c-library-catalog-v88 at kit root; the three
cli_payload files in the active CLI directory. Apply PATCH-bind.diff to the
V87-integrated CLI (only its two exact helper pins change; no other hunk).
Retain V87 bind-c-library-v87 and dependencies exactly. Required existing
historical kit components: bind-c-structured-switch-project-v81/clang_meta.py,
bind-v42-db-snapshot/{src,include,bind-core-db-snapshot},
bind-v42-stdlib-db/library/Bind.DB{,.Snapshot}.Typed@1.json,
bind-sqlite-memory-runtime-kit/shared/bind-core.
The actual complete six reviewed source pins, exact package and cores, exact
trusted DSO and local metadata tool pins are enforced in the new module.
No core/runtime change, no new primitive, no automatic permission.

    bind c-library list
    bind c-library inspect --library sqlite-memory --symbol sqlite3_open_v2
    bind c-library inspect --library sqlite-snapshot
    bind c-library inspect --library zlib --symbol crc32
    bind c-library prepare --library sqlite-memory --output mem
    bind c-library prepare --library sqlite-snapshot --output snap

Inspection uses genuine libclang19 AST of original reviewed provider function
pointer declarations (35 memory fields and 4 additional snapshot fields),
plus readelf of the exact local SQLite DSO. The official system sqlite3.h
is absent; the old reviewed opaque API cut is not represented as an
official header. DSO symbol data outside reviewed APIs is metadata only.
Preparation copies the original exact typed ordinary package/core and emits
the locking/interface/lifecycle receipt; never runs the DSO or grants access.
Original zlib backend is preserved byte-for-byte under a new private module
name. The three selected capabilities are a fixed pinned catalog, not a
generic untrusted dlopen interface.

## Running the actual test application
see tests/ and evidence/actual-source-receipts.tar.gz for source/receipts.
For memory, use the new empty directory 'mem' prepared above:
    bind package-lock --package tests/memory-app.json --package-entry main --library-dir mem --core mem/binding-core --core-sha256 665d6ecb7c70e0f0441e3557288d5349322076b96899c53fbd38938771aabe33 --output memory.lock.json
    bind run --package tests/memory-app.json --package-entry main --library-dir mem --library-lock memory.lock.json --core mem/binding-core --core-sha256 665d6ecb7c70e0f0441e3557288d5349322076b96899c53fbd38938771aabe33 --allow-host sqlite-memory --args '{"sku":"A","qty":10,"delta":3,"payload":[0,255,65],"memo":"hello"}'
Snapshot grants require explicit organizer-owned paths. Use new absolute
synthetic outputs only, never an actual user database:
    bind package-lock --package tests/snapshot-app.json --package-entry seed --library-dir snap --core snap/binding-core --core-sha256 201aa4aa98c9600cb08b6487451c5aecb19088d9a961da9437c7b212ed6ead75 --output snapshot.lock.json
    bind run --package tests/snapshot-app.json --package-entry seed --library-dir snap --library-lock snapshot.lock.json --core snap/binding-core --core-sha256 201aa4aa98c9600cb08b6487451c5aecb19088d9a961da9437c7b212ed6ead75 --allow-host sqlite-snapshot-local --sqlite-output /absolute/new/seed.sqlite --args '{}'
    bind run --package tests/snapshot-app.json --package-entry transfer --library-dir snap --library-lock snapshot.lock.json --core snap/binding-core --core-sha256 201aa4aa98c9600cb08b6487451c5aecb19088d9a961da9437c7b212ed6ead75 --allow-host sqlite-snapshot-local --sqlite-input /absolute/new/seed.sqlite --sqlite-output /absolute/new/next.sqlite --args '{"quantity":3,"sku":"B"}'
    bind run --package tests/snapshot-app.json --package-entry read --library-dir snap --library-lock snapshot.lock.json --core snap/binding-core --core-sha256 201aa4aa98c9600cb08b6487451c5aecb19088d9a961da9437c7b212ed6ead75 --allow-host sqlite-snapshot-local --sqlite-input /absolute/new/next.sqlite --args '{}'
Use actual valid existing directory instead of /absolute/new. All input
snapshots were authored synthetic fixtures created by the actual provider.
Seed/transfer outputs compare byte-identical with separately executed
independently checked IR. Original seed remains unchanged. Oracle uses
direct C DSO calls with the exact reviewed opaque API cut and verified DSO
origin; it is independent of Bind package and protocol. Memory eight cases
compare values exactly; checked-IR/source steps and sealed-image resource
counts also equal. Matrix includes rollback CHECK275, duplicate1555, embedded
NUL and UTF-8, empty text/blob distinct from NULL and signed maximum.
The first negative test setup attempted two endpoint cases without actual
required transfer arguments; those preliminary E_BIND receipts preserved in
negative-initial-setup-correction.json do not count as endpoint proof.
The corrected negative matrix has valid transfer arguments; actual in-place
E_IO / publish-without-output E_FFI_DENIED are in actual-source-receipts.

## Boundaries
Existing exact SQLite 3.46.1 machine code is dynamically loaded only through
the already reviewed sealed-image provider after explicit user grants. This
is not a rewrite/recompile of SQLite. The original provider verifies
immutable memfd/hash, backing inode/symbols, version/source ID/thread safety.
SQLite ordinary typed synchronous interpreted host effect only; explicit
native, pure standard workspace host admission, arbitrary symbols, raw
pointers, arbitrary graph file paths, no-grant, in-place, symlink and existing
destination are rejected. Memory and snapshot are distinct resource roles;
four or five reviewed native operations under one explicit profile grant.
Snapshot is bounded standalone 1MiB, not a generic live-file DB; close does not
publish. No generic ORM, Android, Windows, arbitrary DSO or production DB claim.
zlib remains original static archive provider; its DSO is inspection/oracle
only. Package inputs and outputs are exact; old frozen core binaries not
duplicated in evidence. No public writes.
