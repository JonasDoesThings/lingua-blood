#!/bin/bash
# Fetches lingua-rs and builds what the benchmarks, the parity check, the generators and the Node.js tests need:
# the port (native and WebAssembly), lingua-rs (native and with wasm-pack) and Playwright. Everything goes to out/.
# Needs blood, wasm-ld, Rust with the wasm32-unknown-unknown target, Node.js and about 5 GB of disk space.
# On macOS: `brew install llvm lld`, then `export BLOOD_CC="$(brew --prefix llvm)/bin/clang"`, as Apple's clang can't compile to WebAssembly.
set -euo pipefail
cd "$(dirname "$0")/../.."
export PATH="$PWD/out/tools/bin:$PATH" CARGO_TARGET_DIR="$PWD/out/target"

dev/npm.sh

cargo build --release --manifest-path dev/reference/Cargo.toml
command -v wasm-pack > /dev/null || cargo install wasm-pack --version 0.15.2 --locked --root out/tools
wasm-pack build out/lingua-rs --target nodejs --out-dir "$PWD/out/rust-wasm-node"
wasm-pack build out/lingua-rs --target web --out-dir "$PWD/out/rust-wasm-web"

npm install --prefix out/tools/playwright --no-audit --no-fund playwright-core@1.66.1
node out/tools/playwright/node_modules/playwright-core/cli.js install chromium
