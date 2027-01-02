#!/bin/bash
# Research only, one actual generated C private scalar helper; not whole-graph reimport.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
[[ $# -eq 5 ]]||{ echo 'Usage: replay-generated-scalar.sh KIT EDIT_WORKSPACE CURRENT_PIN GENERATED_C_DIR NEW_OUT' >&2; exit 2; }
D=$(cd "$(dirname "$0")"&&pwd)
B=$(realpath -e -- "$1"); P=$(realpath -e -- "$2"); PIN=$(realpath -e -- "$3"); GDIR=$(realpath -e -- "$4")
python3 -B "$D/generated_scalar_intake.py" "$B" "$P" "$PIN" "$GDIR" "$5"
O=$(realpath -e -- "$5")
T=$(mktemp -d /tmp/bind-generated-scalar-replay.XXXXXX)
printf '%s\n' "$T" >"$O/local-test-build-path.txt"
G=/usr/bin/x86_64-linux-gnu-gcc-14
printf '%s  %s\n' 'a23ecab8ff08f09ad8c80602c2c5df7f49e09c25905cb8975902e101bf72635f' "$G"|sha256sum -c -
# Test-only actual private helper invocation; genuine generated source included unchanged.
for m in gcc ubsan; do
  opts=(); [[ "$m" != ubsan ]]||opts=(-fsanitize=undefined -fno-sanitize-recover=all)
  "$G" -std=c11 -m64 -fsigned-char -O1 "${opts[@]}" -I"$GDIR" "$D/probe_generated_scalar.c" -o "$T/$m" >"$O/$m.build.stdout" 2>"$O/$m.build.stderr"
done
python3 -B "$D/test_generated_scalar.py" "$B" "$O" "$T" >"$O/execution-summary.json" 2>"$O/execution.stderr"
CAP=$(cat "$O/local-capture-path.txt")
python3 -B "$D/generated_scalar_negative.py" "$CAP" "$B" >"$O/synthetic-negative.json" 2>"$O/synthetic-negative.stderr"
# Deliberate provenance negative on separate own source, never execute mutation.
mkdir -m 700 "$T/mutated"; cp "$GDIR/bind_checked_width.h" "$T/mutated/"
sed "s/c>='A'/c>='B'/" "$GDIR/program.c" >"$T/mutated/program.c"
set +e
python3 -B "$D/generated_scalar_intake.py" "$B" "$P" "$PIN" "$T/mutated" "$O/should-not-exist" >"$O/provenance-negative.stdout" 2>"$O/provenance-negative.stderr"
rc=$?
set -e
printf '%s\n' "$rc" >"$O/provenance-negative.rc"
[[ "$rc" -ne 0 && ! -e "$O/should-not-exist" ]]
python3 -B - "$O/provenance-negative.stdout" <<'PY'
import json,sys
x=json.load(open(sys.argv[1]));assert x['ok']is False and x['published']is False and x['error']=='candidate-generated source provenance differs: program.c'
PY
# Raw success capture losslessly compressed only after byte verification by importer;
# all local failures and actual provenance mismatch dir retained.
