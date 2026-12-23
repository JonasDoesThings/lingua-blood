#!/bin/bash
# dev/parity/run.sh <native|node|chromium> <texts.json> <high|low> [languages|all] [minimum distance]
# Lets lingua-rs and the port answer for the same texts and compares every answer.
set -euo pipefail
cd "$(dirname "$0")/../.."
place=$1 texts=$2 mode=$3; shift 3
out=$(mktemp -d); trap 'rm -rf "$out"' EXIT
case $place in
  native)
    out/target/release/golden "$texts" "$out/rust" "$mode" "$@"
    out/lingua-cli golden "${LINGUA_MODELS:-out/indexed.bin}" "$texts" "$out/blood" "$mode" "$@" ;;
  node | chromium)
    for engine in rust blood; do node "dev/bench/$place.mjs" $engine "$texts" "$out/$engine" "$mode" golden "$@"; done ;;
  *) echo "unknown place: $place" >&2; exit 2 ;;
esac
echo -n "$place $texts $mode $*: "
python3 dev/parity/compare.py "$texts" "$out/rust" "$out/blood"
