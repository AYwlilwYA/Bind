#!/bin/sh
# Build V29's persistent-map source preview from the verified unified source chain.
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
for f in value.hpp.diff heap.cpp.diff value_ops.cpp.diff value_ops.hpp.diff; do
    patch -p1 < "$ROOT/bind-v31-persistent-map/$f"
done
# All changed source/header identities match the frozen V31 persistent Map core.
printf '%s  %s\n' \
  d8c5fdb127c37f869107343b370921436605ed17360f908f4bdc577da326c7e5 src/heap.cpp \
  33f9cebec637998560c79c2bbad2d09b438b60fcca569a04c463430b57603b5d src/value_ops.cpp \
  fe25ec692b72e4827284fa1b72bf658faf39b2f3071122c1d9e3e8338f8d33f2 include/value.hpp \
  61d54bbc044a1ae9dc3a565a230f84765d4092ebad1bc5b0e85bf7582e19ec07 include/value_ops.hpp | sha256sum -c -
make -j2
sha256sum build/bind-core
