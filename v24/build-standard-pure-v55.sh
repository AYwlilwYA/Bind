#!/bin/sh
# Build the current V55 standard pure V37 flow-fix source from the public V31 chain.
# This is a source build, not a replacement for exact historical installed kit pins.
set -eu
if [ "$#" -lt 1 ] || [ "$#" -gt 2 ] || [ -e "$1" ]; then
    printf 'Usage: %s NEW_BUILD_DIRECTORY [--source-only]\n' "$0" >&2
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
for f in value.hpp.diff heap.cpp.diff value_ops.cpp.diff value_ops.hpp.diff; do
    patch -p1 < "$ROOT/bind-v31-persistent-map/$f"
done
# All changed source/header identities match the frozen V31 persistent Map core.
printf '%s  %s\n' \
  d8c5fdb127c37f869107343b370921436605ed17360f908f4bdc577da326c7e5 src/heap.cpp \
  33f9cebec637998560c79c2bbad2d09b438b60fcca569a04c463430b57603b5d src/value_ops.cpp \
  fe25ec692b72e4827284fa1b72bf658faf39b2f3071122c1d9e3e8338f8d33f2 include/value.hpp \
  61d54bbc044a1ae9dc3a565a230f84765d4092ebad1bc5b0e85bf7582e19ec07 include/value_ops.hpp | sha256sum -c -
for f in value.hpp.diff ffi.cpp.diff value_ops.cpp.diff; do
    patch -p1 < "$ROOT/bind-v32-persistent-collections/$f"
done
# Keep the exact reviewed source hashes explicit, rather than trusting a patched version.
printf '%s  %s\n' \
  d4699e43f083e2e58bc4dc216260248a0fec8791adbac2fffe0e8166e3673396 include/value.hpp \
  d5a98a0ea6c77192af673cdc14617f8672feaaa54c3049a2c23f75daddeb29d7 src/value_ops.cpp \
  eb8a9b53a88bdc8192ba64490b129561ff82d35fbe5dbcb47d9a069d43f0c624 src/ffi.cpp | sha256sum -c -
patch -p1 < "$ROOT/bind-v33-typed-exits/typed-exits.diff"
sha256sum -c "$ROOT/bind-v33-typed-exits/SOURCE-SHA256SUMS"
patch -p1 < "$ROOT/bind-v37-flow-fix/load_v5.diff"
printf '%s  %s\n' f0e8e037ed7b315f2c5308b33c681196e8ac25a44be2ef60579fbf70f6158b91 src/load_v5.cpp | sha256sum -c -
if [ "${2:-}" = "--source-only" ]; then exit 0; fi
if [ -n "${2:-}" ]; then echo 'Unknown build option' >&2; exit 2; fi
make -j2
sha256sum build/bind-core

