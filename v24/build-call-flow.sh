#!/bin/sh
# Build V31's opt-in interpreted call-flow core from the verified unified source chain.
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
for f in vm.diff vm.hpp.diff core_main.diff; do
    patch -p1 < "$ROOT/bind-v35-call-flow/$f"
done
printf '%s  %s\n' \
  0cedb85a4193c916e228343ac22d51a1203dff82f5f3a9027c06a0b9b040f412 src/vm.cpp \
  571e4a4ad7a8813bc7cac4eb6a1e76dd422774150ebf8062502054fd7de6b79a src/core_main.cpp \
  4e2651b32175e1093f9d0b163c2a6e11f61af2fe7b653e122c23ef1ffd671412 include/vm.hpp | sha256sum -c -
make -j2
sha256sum build/bind-core
