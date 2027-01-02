#!/bin/bash
# Research-only exact own public V95 source compiler replay; not a generic hosted C importer.
set -euo pipefail
if [[ $# -ne 3 ]]; then
  printf '%s\n' 'Usage: replay-local-bool.sh PUBLIC_SOURCE_ROOT EXACT_KIT_ROOT NEW_EXTERNAL_OUTPUT_DIR' >&2
  exit 2
fi
S=$(realpath -e -- "$1")
B=$(realpath -e -- "$2")
[[ -d "$S" && -d "$B" && "$S" != "$B" ]] || { echo 'Expected distinct real source and kit directories' >&2; exit 2; }
# New output only, outside both protected trees. Validate raw ancestor components
# before resolving any path; reject links, missing/non-directory parents, unsafe
# ownership or group/world-write without sticky bit. No filesystem sandbox claim.
OUT=$(python3 -B - "$S" "$B" "$3" <<'PY_PATH'
import os, pathlib, stat, sys
def fail(msg):
    print("E_OUTPUT: " + msg, file=sys.stderr)
    raise SystemExit(2)
s, b, raw = sys.argv[1:]
if not raw or any(c in raw for c in ('\n', '\r', '\x00')):
    fail("ordinary nonempty output path required")
p = pathlib.Path(raw)
if '..' in p.parts:
    fail("parent traversal not admitted")
if not p.is_absolute():
    p = pathlib.Path.cwd() / p
if os.path.lexists(p):
    fail("output must not exist")
for root in (pathlib.Path(s), pathlib.Path(b)):
    if p == root or root in p.parents:
        fail("output inside protected source or kit")
for q in reversed(p.parents):
    try:
        m = q.lstat()
    except OSError:
        fail("every output ancestor must exist")
    if not stat.S_ISDIR(m.st_mode):
        fail("symlink or non-directory output ancestor")
    if m.st_uid not in (0, os.geteuid()) or ((m.st_mode & 0o022) and not (m.st_mode & stat.S_ISVTX)):
        fail("unsafe output ancestor ownership or mode")
# Resolve the checked ancestor chain as a second boundary check (including
# platform spelling variants such as a double leading slash).
canonical = pathlib.Path(os.path.realpath(p))
for root in (pathlib.Path(s), pathlib.Path(b)):
    if canonical == root or root in canonical.parents:
        fail("canonical output inside protected source or kit")
if os.path.lexists(canonical):
    fail("canonical output must not exist")
print(canonical)
PY_PATH
)
SELF=$(cd "$(dirname "$0")" && pwd)
I="$S/v24/bind-v95-http-sqlite-snapshot"
G=/usr/bin/x86_64-linux-gnu-gcc-14
CC1=/usr/libexec/gcc/x86_64-linux-gnu/14/cc1
C="$B/bind-v37-flow-fix/bind-core-flow-fix"
printf '%s  %s\n' \
 'a23ecab8ff08f09ad8c80602c2c5df7f49e09c25905cb8975902e101bf72635f' "$G" \
 '02675980109a4a5496cddf67d5286de57942759edc830deaa525e36f9a2a0291' "$CC1" \
 '72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8' "$C" \
 'd833c521a403bc93f8c390f838d8fe97a704493c261e7b6dddcfe5685509cc64' "$I/src/sqlite_provider.c" \
 '7455c880f1e9a782f1c98201ddd4fcb29d16b7cb74736dd33add36f2bf48b0ab' "$I/include/sqlite_snapshot_session.h" \
 '9944ebb946df81b8f0aa59aa2839714cb9c315c1955b62df38715cd38f5f0853' "$I/include/sqlite3_opaque_api_cut.h" \
 '27166496c4e894fa9acd13a2fc02a0b45c3b3d324f48b082b6db2d5e73cb0704' "$S/native/include/bind_c_abi.h"|sha256sum -c -
# mkdir fails if another writer created the path after validation; never remove OUT.
mkdir -m 700 -- "$OUT"
T=$(mktemp -d /tmp/bind-le-replay.XXXXXX)
cleanup() {
  # Only the unique mktemp directory made for this invocation.
  [[ "$T" == /tmp/bind-le-replay.?????? && -d "$T" && ! -L "$T" ]] && rm -rf -- "$T"
}
trap cleanup EXIT
"$G" -std=c11 -m64 -fsigned-char -I"$I/include" -I"$S/native/include" -O1 -fdump-tree-original-raw="$T/sqlite_provider.ast" -fdump-tree-ssa-raw="$T/sqlite_provider.ssa" -c "$I/src/sqlite_provider.c" -o "$T/sqlite_provider.o"
sha256sum "$T/sqlite_provider.ast" "$T/sqlite_provider.ssa" > "$OUT/fresh-raw-sha.txt"
export PYTHONDONTWRITEBYTECODE=1
for entry in utf8 le; do
  limit=8; [[ "$entry" != utf8 ]] || limit=64
  python3 -B "$SELF/local_bool_candidate.py" "$B" "$T/sqlite_provider.ast" "$T/sqlite_provider.ssa" "$entry" "$limit" "$OUT/$entry.json" > "$OUT/$entry.proof.json"
  "$C" check "$OUT/$entry.json" > "$OUT/$entry.check.json"
  "$C" translate "$OUT/$entry.json" > "$OUT/$entry.translate.json"
done
python3 -B "$SELF/local_bool_negative.py" "$B" "$T/sqlite_provider.ast" "$T/sqlite_provider.ssa" utf8 > "$OUT/negative.json"
for mode in gcc ubsan; do
  opts=(); [[ "$mode" != ubsan ]] || opts=(-fsanitize=undefined -fno-sanitize-recover=all)
  "$G" -std=c11 -m64 -fsigned-char -I"$I/src" -I"$I/include" -I"$S/native/include" -O1 -ffunction-sections -fdata-sections "${opts[@]}" -Wl,--gc-sections "$SELF/probe.c" -o "$T/$mode.elf"
done
python3 -B "$SELF/run-local-bool.py" "$C" "$OUT" "$T"
