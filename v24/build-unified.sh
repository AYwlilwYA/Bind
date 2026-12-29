#!/bin/sh
# Build V28's unified source preview in a new independent directory.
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
for p in bind-v25-product-types bind-v26-invariant-join bind-v30-unified-core; do
    patch -p1 < "$ROOT/$p/frontend.diff"
    patch -p1 < "$ROOT/$p/load_v5.diff"
done
# The two changed translation units have exact source identity with the
# verified integrated release. This source build has its own binary pin.
printf '%s  %s\n' \
  233de68dfc5dd12a27e014cdad39f6fa5985150fba72d08b97bc0a8347a84b9d src/frontend.cpp \
  def485b2e18508e795908813dac3371e38481264cac5b14eff5efa4928b29655 src/load_v5.cpp | sha256sum -c -
make -j2
sha256sum build/bind-core
