#!/usr/bin/env bash
set -euo pipefail
D="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
B="$(realpath -- "${1:?provide exact Bind V26 release root}")"
W="${2:?provide a non-existing output directory}"
mkdir -- "$W"
W="$(realpath -- "$W")"
cp -r -- "$D/component" "$W/component"
cp -- "$D"/fixtures/*.json "$W/"
python "$W/component/module_build.py" --release-root "$B" --public-cli "$B/bind-public-cli-release-v26-next/bind" --source "$W/full.json" --source "$W/full.json" --source "$W/changed-stock.json" --source "$W/changed-tag.json" --output "$W/builds" > "$W/batch.json"
python "$D/verify.py" "$W" "$B"
