#!/bin/bash
# Independent received value-span graph inverse test, from actual accepted editable workspace.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
[[ $# -eq 5 ]] || { echo 'Usage: replay-span-reverse.sh EXACT_KIT WORKSPACE PIN tally|early NEW_EXTERNAL_OUTPUT_DIR' >&2; exit 2; }
D=$(cd "$(dirname "$0")" && pwd)
B=$(realpath -e -- "$1"); P=$(realpath -e -- "$2"); PIN=$(realpath -e -- "$3"); mode="$4"
case "$mode" in tally) src="$D/probe_second.c";; early) src="$D/probe_early.c";; *) exit 2;; esac
G=/usr/bin/x86_64-linux-gnu-gcc-14
printf '%s  %s\n' 'a23ecab8ff08f09ad8c80602c2c5df7f49e09c25905cb8975902e101bf72635f' "$G"|sha256sum -c -
python3 -B "$D/span_reverse.py" "$B" "$P" "$PIN" "$5"
O=$(realpath -e -- "$5")
T=$(mktemp -d /tmp/bind-span-c-replay.XXXXXX)
printf '%s\n' "$T" > "$O/local-test-build-path.txt"
# Keep test binaries and raw failure evidence locally; never overwrite or dispose failed artifacts.
for m in gcc ubsan; do
  opts=(); [[ "$m" != ubsan ]] || opts=(-fsanitize=undefined -fno-sanitize-recover=all)
  "$G" -std=c11 -m64 -fsigned-char -O1 "${opts[@]}" "$src" -o "$T/original-$m" >"$O/original-$m.build.stdout" 2>"$O/original-$m.build.stderr"
  "$G" -std=c11 -m64 -fsigned-char -O1 "${opts[@]}" "$O/program.c" -o "$T/derived-$m" >"$O/derived-$m.build.stdout" 2>"$O/derived-$m.build.stderr"
done
python3 -B "$D/test_span_reverse.py" "$B" "$O" "$mode" "$T" > "$O/execution-summary.json" 2>"$O/execution.stderr"
# Current strict hosted inbound is intentionally not widened. Record fresh refusal.
set +e
python3 -B "$D/hosted_leaf.py" "$B" "$O/program.c" main 64 "$T/reimport-should-not-exist" >"$O/reimport.stdout" 2>"$O/reimport.stderr"
rc=$?
set -e
printf '%s\n' "$rc" >"$O/reimport.rc"
[[ "$rc" -ne 0 && ! -e "$T/reimport-should-not-exist" ]]
python3 -B - "$O/reimport.stdout" <<'PY'
import sys,json
x=json.load(open(sys.argv[1]));assert x['ok']is False and x['published']is False and x['error']=='alternate preprocessing or non-ASCII source outside research scope'
PY
