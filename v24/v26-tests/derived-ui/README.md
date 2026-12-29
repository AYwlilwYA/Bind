# Actual synthetic derived-signature Studio regression

Requires Python, Node, the published V26 source preview, and the exact prior
guarded core at bind-unified-generics-next/build-combined/bind-core in a
separately installed historical V26 kit. The independent approvals in the
published signature fixture are synthetic, not actual user approval.

In an otherwise empty temporary working directory, create these local
symlinks (replace both absolute example paths with existing local directories):

    ln -s /path/to/preview/v24/bind-public-cli-release-v24-next studio
    ln -s /path/to/preview/v24/v25-tests/signature/fixtures fixtures
    mkdir -p bind-unified-generics-next/build-combined
    ln -s /path/to/verified-v26/bind-unified-generics-next/build-combined/bind-core bind-unified-generics-next/build-combined/bind-core
    cp /path/to/preview/v24/v26-tests/derived-ui/dom_derived.js .
    python3 /path/to/preview/v24/v26-tests/derived-ui/test_derived.py

Only this new working directory's databases and output are modified. Do not
run it in an actual user project. The script creates fresh synthetic
workspaces, exercises actual localhost HTTP through a minimal Node DOM test,
runs the original gate, verifies old snapshots and approved policy bytes,
rejects stale/CSRF and indirect references, and exits the preview listeners.
This is not a real Chromium rendering test.
