#!/bin/sh
# Build V26's interpreter-only invariant joins without replacing V24/V25.
set -eu
if [ "$#" -ne 1 ] || [ -e "$1" ]; then
    printf 'Usage: %s NEW_BUILD_DIRECTORY\n' "$0" >&2
    exit 2
fi
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PARENT=$(CDPATH= cd -- "$(dirname -- "$1")" && pwd)
DEST="$PARENT/$(basename -- "$1")"
case "$DEST/" in "$ROOT/"*) echo "Choose a separate directory outside the preview tree" >&2; exit 2;; esac
mkdir "$DEST"
for p in src include providers test Makefile; do
    cp -R "$ROOT/core-source/$p" "$DEST/$p"
done
cd "$DEST"
for p in bind-v25-product-types bind-v26-invariant-join; do
    patch -p1 < "$ROOT/$p/frontend.diff"
    patch -p1 < "$ROOT/$p/load_v5.diff"
done
make -j2
sha256sum build/bind-core
