#!/bin/sh
# Build the V25 interpreter-only immutable product-shape increment in a
# new directory from the committed ordinary core source, not a frozen binary.
set -eu
if [ "$#" -ne 1 ] || [ -e "$1" ]; then
    printf 'Usage: %s NEW_BUILD_DIRECTORY\n' "$0" >&2
    exit 2
fi
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
mkdir "$1"
DEST=$(CDPATH= cd -- "$1" && pwd)
# Refuse an output inside the source tree; never recursively copy ourselves.
case "$DEST/" in "$ROOT/"*) echo "Choose a separate directory outside the preview tree" >&2; exit 2;; esac
for p in src include providers test Makefile; do
    cp -R "$ROOT/core-source/$p" "$DEST/$p"
done
cd "$DEST"
patch -p1 < "$ROOT/bind-v25-product-types/frontend.diff"
patch -p1 < "$ROOT/bind-v25-product-types/load_v5.diff"
make -j2
sha256sum build/bind-core
