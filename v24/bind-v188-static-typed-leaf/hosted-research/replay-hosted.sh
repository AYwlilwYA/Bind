#!/bin/bash
# Research-only second independent source and positive/negative replay.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
[[ $# -eq 2 ]] || { echo 'Usage: replay-hosted.sh EXACT_KIT NEW_EXTERNAL_OUTPUT_DIR' >&2; exit 2; }
D=$(cd "$(dirname "$0")" && pwd)
B=$(realpath -e -- "$1")
# Importer itself validates original output path and protected source/kit boundary.
python3 -B "$D/hosted_leaf.py" "$B" "$D/second.c" tally 64 "$2"
O=$(realpath -e -- "$2")
T=$(mktemp -d /tmp/bind-hosted-replay.XXXXXX)
cleanup(){ if [[ "$T" == /tmp/bind-hosted-replay.?????? && -d "$T" && ! -L "$T" ]]; then rm -rf -- "$T"; fi; }
trap cleanup EXIT
for mode in gcc ubsan; do
  opts=(); [[ "$mode" != ubsan ]] || opts=(-fsanitize=undefined -fno-sanitize-recover=all)
  /usr/bin/x86_64-linux-gnu-gcc-14 -std=c11 -m64 -fsigned-char -O1 "${opts[@]}" "$D/probe_second.c" -o "$T/$mode.elf"
done
python3 -B "$D/test_second.py" "$B" "$O" "$T" >"$O/execution-summary.json"
python3 -B "$D/test_negative.py" "$B" "$T" >"$O/negative-summary.json"
