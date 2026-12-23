#!/bin/bash
# Fetches lingua-rs and builds what the benchmarks, the parity check, the generators and the Node.js tests need:
# the port (native and WebAssembly), lingua-rs (native and with wasm-pack) and Playwright. Everything goes to out/.
# Needs blood, wasm-ld, Rust with the wasm32-unknown-unknown target, Node.js and about 5 GB of disk space.
# On macOS: `brew install llvm lld`, then `export BLOOD_CC="$(brew --prefix llvm)/bin/clang"`, as Apple's clang can't compile to WebAssembly.
set -euo pipefail
cd "$(dirname "$0")/../.."
export PATH="$PWD/out/tools/bin:$PATH" CARGO_TARGET_DIR="$PWD/out/target"
mkdir -p out/blood-wasm

commit=3fd2c23ef4704cf18bfe58ed55f62c3a77592826  # 1.9.0
if [ ! -d out/lingua-rs/.git ] || [ "$(git -C out/lingua-rs rev-parse HEAD)" != $commit ]; then
  git init -q out/lingua-rs
  git -C out/lingua-rs fetch -q --depth 1 https://github.com/pemistahl/lingua-rs $commit
  git -C out/lingua-rs checkout -q FETCH_HEAD
fi

blood build lingua.cli.main --release -o out/lingua-cli
blood build lingua.wasm --target wasm32-unknown-unknown --emit cdylib --release -o out/blood-wasm/lingua.wasm
[ -f out/models.bin ] || out/lingua-cli pack out/lingua-rs/language-models out/models.bin
out/lingua-cli index out/models.bin out/indexed.bin
cp wasm/{lingua,lingua-core,lingua.web}.mjs wasm/{lingua,lingua.web}.d.mts out/blood-wasm/
ln -sf ../indexed.bin out/blood-wasm/models.bin

cargo build --release --manifest-path dev/reference/Cargo.toml
command -v wasm-pack > /dev/null || cargo install wasm-pack --version 0.15.2 --locked --root out/tools
wasm-pack build out/lingua-rs --target nodejs --out-dir "$PWD/out/rust-wasm-node"
wasm-pack build out/lingua-rs --target web --out-dir "$PWD/out/rust-wasm-web"

npm install --prefix out/tools/playwright --no-audit --no-fund playwright-core@1.66.1
node out/tools/playwright/node_modules/playwright-core/cli.js install chromium
