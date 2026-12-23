# lingua-blood

Language detection for 76 languages, for Blood, Node.js and browsers.

A port of [lingua-rs](https://github.com/pemistahl/lingua-rs) 1.9.0 (commit 3fd2c23) to
[Blood](https://github.com/anomalyco/blood) 0.0.19. It answers with the same languages, text ranges and
word counts; confidence values agree to within 1e-12.

| Folder | What it is |
|---|---|
| `lingua/` | The engine: tokenizer, rules, ngram models, FST reader and writer |
| `writer/` | Creates model and test data files (`LanguageModelFilesWriter` and its siblings) |
| `cli/` | `lingua.cli`: pack models, detect, parity and timing jobs |
| `wasm/` | The WebAssembly build, with the API of lingua-rs' wasm-pack build: `lingua.mjs` for Node.js, `lingua.web.mjs` for browsers |
| `dev/bench/` | Benchmarks against lingua-rs |
| `dev/parity/` | Compares every answer with lingua-rs |
| `dev/gen/` | Generates the engine's lookup tables and rule tests from the lingua-rs source |
| `dev/reference/` | Rust programs that run lingua-rs for the three above |

## Results

<!-- dev/bench/report.py -->
WebAssembly in Node.js 24.15.0, with all 76 languages and 600 support tickets, emails and subject lines:

| | Blood port | lingua-rs (`wasm-pack`) |
|---|--:|--:|
| Latency per text, p50 | 0.73 ms | 2.40 ms |
| Latency per text, avg | 0.79 ms | 2.79 ms |
| Latency per text, p99 | 2.1 ms | 7.8 ms |
| Loading the module and the models | 47 ms | 122 ms |
| First call | 6 ms | 41 ms |
| Memory of the process | 362 MB | 676 MB |
| Peak memory | 362 MB | 944 MB |

Measured on Apple M1 Pro with macOS 15.8.3. [BENCHMARK.md](BENCHMARK.md) has the full results, also for Chromium and native builds.
<!-- end -->

## Build

```sh
git clone --depth 1 https://github.com/pemistahl/lingua-rs out/lingua-rs
blood build lingua.cli.main --release -o out/lingua-cli
out/lingua-cli pack out/lingua-rs/language-models out/models.bin     # 290 MB, the original files behind an index
out/lingua-cli detect out/models.bin "languages are awesome"

# Needs wasm-ld. On macOS: brew install llvm lld, and export BLOOD_CC="$(brew --prefix llvm)/bin/clang"
blood build lingua.wasm --target wasm32-unknown-unknown --emit cdylib --release -o out/lingua.wasm
```

## Use from Node.js

Put `lingua.mjs` and `lingua-core.mjs` from `wasm/`, `lingua.wasm` and `models.bin` in one folder (or point `LINGUA_MODELS` at the pack).

```js
import { LanguageDetectorBuilder } from "./lingua.mjs";
const detector = LanguageDetectorBuilder.fromAllLanguages().build();
const [best] = detector.computeLanguageConfidenceValues("languages are awesome");
```

Importing reads the models synchronously. Each worker thread that imports the module holds its own copy.

## Use in a browser

Serve `lingua.web.mjs`, `lingua-core.mjs`, `lingua.wasm` (as `application/wasm`) and `models.bin`. As with
`wasm-pack --target web`, call the default export first:

```js
import init, { LanguageDetectorBuilder } from "./lingua.web.mjs";
await init();       // or init({ wasm: url, models: url })
const detector = LanguageDetectorBuilder.fromAllLanguages().build();
```

This downloads 290 MB of models. Detection blocks the thread it runs on, so a web worker is the better place for it.

## Use from Blood

```sh
blood pkg add github:JonasDoesThings/lingua-blood@v1.9.0 --path lingua --caps Fs,Scheduler,Random
```

```blood
let file = lingua.ModelFile.open("models.bin")?
defer lingua.ModelFile.close(move file)
let models = file.models()?
let detector = lingua.DetectorBuilder.from_all_languages().build(models)
let language = detector.detect_language_of(models, "languages are awesome")
```

## Where it differs from lingua-rs

- Blood can't embed files, so models come from `models.bin`, and every call takes the `Models` to read from.
- Languages with equal confidence come in declaration order. lingua-rs orders them by hash, so differently on each run.
- The last digits of confidence values vary between runs in lingua-rs, because it adds floats in hash order. Here they don't.
- The ngram hash table's key is random in Node.js, browsers and the CLI. Blood programs should pass one with `with_hash_key`.
- Writers fail with an error where lingua-rs panics. Asking for more test lines than the input has
  takes all lines; lingua-rs never returns. Trained probabilities can differ in the last bit (`ln`).
- Not ported: the Python bindings and the accuracy report tool.

## Test

```sh
blood test                          # includes lingua-rs' own tokenizer and rule tables

dev/bench/setup.sh                  # fetches and builds lingua-rs; needed by everything below
node --test wasm/lingua.test.mjs    # compares every method with the wasm-pack build
python3 dev/parity/make_texts.py
dev/parity/run.sh native out/texts/full.json high    # all 225,790 lines of lingua-rs' test data
dev/parity/run.sh <native|node|chromium> <texts.json> <high|low> [languages|all] [minimum distance]
dev/parity/writers.sh               # compares the files both writers create
```

## Regenerate the tables

After `dev/bench/setup.sh`:

```sh
out/target/release/tables > dev/gen/tables.json
python3 dev/gen/gen_tables.py out/lingua-rs dev/gen/tables.json ~/.cargo/registry/src/*/fst-0.4.7 lingua/tables
python3 dev/gen/gen_tests.py out/lingua-rs/src/detector.rs lingua/rules_tests.blood
```

## License

Apache License 2.0, like lingua-rs by Peter M. Stahl, from which the logic, tables, tests and models come.
`lingua/fst/` follows the [fst](https://github.com/BurntSushi/fst) crate by Andrew Gallant (MIT or Unlicense).
