#!/bin/bash
# Builds the port and assembles the npm package in out/blood-wasm: the module, its wrappers and all models.
# Called by prepack when publishing from wasm/. Needs blood, wasm-ld and Git.
# On macOS: `brew install llvm lld`. Set BLOOD_CC to select a different compiler.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p out/blood-wasm

if [[ -z "${BLOOD_CC:-}" && "$(uname -s)" == Darwin ]] && command -v brew >/dev/null; then
  clang="$(brew --prefix llvm)/bin/clang"
  if [[ -x "$clang" ]]; then export BLOOD_CC="$clang"; fi
fi

commit=3fd2c23ef4704cf18bfe58ed55f62c3a77592826  # lingua-rs 1.9.0
if [ ! -d out/lingua-rs/.git ] || [ "$(git -C out/lingua-rs rev-parse HEAD)" != $commit ]; then
  git init -q out/lingua-rs
  git -C out/lingua-rs fetch -q --depth 1 https://github.com/pemistahl/lingua-rs $commit
  git -C out/lingua-rs checkout -q FETCH_HEAD
fi

blood build lingua.cli.main --release -o out/lingua-cli
blood build lingua.wasm --target wasm32-unknown-unknown --emit cdylib --release -o out/blood-wasm/lingua.wasm
out/lingua-cli pack out/lingua-rs/language-models out/models.bin
cp wasm/{lingua,lingua-core,lingua.web,prepack}.mjs wasm/{lingua,lingua.web}.d.mts wasm/{package.json,README.md} LICENSE out/blood-wasm/
# npm leaves symbolic links out of packages.
rm -f out/blood-wasm/models.bin
ln out/models.bin out/blood-wasm/models.bin
