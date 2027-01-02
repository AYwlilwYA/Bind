#!/bin/bash
# Third independent hosted source replay; preserve failure control source and receipts.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
[[ $# -eq 2 ]] || { echo 'Usage: replay-early.sh EXACT_KIT NEW_EXTERNAL_OUTPUT_DIR' >&2; exit 2; }
D=$(cd "$(dirname "$0")" && pwd)
B=$(realpath -e -- "$1")
python3 -B "$D/hosted_leaf.py" "$B" "$D/early.c" prefix_score 64 "$2"
O=$(realpath -e -- "$2")
T=$(mktemp -d /tmp/bind-early-replay.XXXXXX)
cleanup(){ if [[ "$T" == /tmp/bind-early-replay.?????? && -d "$T" && ! -L "$T" ]]; then rm -rf -- "$T"; fi; }
trap cleanup EXIT
for mode in gcc ubsan; do
  opts=(); [[ "$mode" != ubsan ]] || opts=(-fsanitize=undefined -fno-sanitize-recover=all)
  /usr/bin/x86_64-linux-gnu-gcc-14 -std=c11 -m64 -fsigned-char -O1 "${opts[@]}" "$D/probe_early.c" -o "$T/$mode.elf"
done
python3 -B "$D/test_early.py" "$B" "$O" "$T" > "$O/execution-summary.json"
# This mutation is a separate actual C compiler admission negative; never executed as C.
mkdir -m 700 "$O/negative-input"
sed 's/if(x==255) return total;/if(x==255) return p[i+1];/' "$D/early.c" > "$O/negative-input/overread.c"
set +e
python3 -B "$D/hosted_leaf.py" "$B" "$O/negative-input/overread.c" prefix_score 64 "$O/negative-output" > "$O/negative-input/raw.stdout" 2> "$O/negative-input/raw.stderr"
rc=$?
set -e
printf '%s\n' "$rc" >"$O/negative-input/rc"
[[ "$rc" -ne 0 && ! -e "$O/negative-output" ]]
python3 -B - "$O/negative-input/raw.stdout" <<'PY'
import sys,json
x=json.load(open(sys.argv[1]));assert x['ok']is False and x['published']is False and x['error']=='actual canonical induction phi required'
PY
(cd "$O/negative-input" && sha256sum overread.c raw.stdout raw.stderr rc > manifest.sha256)
