# V28 source preview verification

These are synthetic program/goal fixtures and reproduction scripts, not a second editable program or approved real business requirements.

## Independent source rebuild (no historical binary)
In the v24 directory:

    ./build-unified.sh /path/to/new-unified-build
    python3 smoke_v28.py --unified-core /path/to/new-unified-build/build/bind-core

The source build is checked against exact unified frontend and independent loader source identities, then run by actual CLI. No claim of identity with the historical integrated executable.

## Exact-kit tests
With a separately verified complete V28 kit (or the source directory with its separately prepared matching exact dependencies):

    python3 v28-tests/smoke_node_starter.py /path/to/Bind-V28
    python3 v28-tests/node-studio/verify.py /path/to/Bind-V28

First creates ordinary hello and a new node-edit-v1 add example, exercises explicit policy, stable node insertion and replacement, rejection of business-wrong content, delete/retirement, and unchanged approved row. The latter creates a fresh synthetic 17-definition workspace against the exact unified core and runs genuine Studio JavaScript with loopback HTTP and minimal Node DOM, not a claim of rendered browser UI. The tests create temporary workspaces and never modify an existing workspace or history.
