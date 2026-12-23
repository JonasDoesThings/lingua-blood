# lingua-blood

Language detection for 76 languages, for Blood, Node.js and browsers.

A port of [lingua-rs](https://github.com/pemistahl/lingua-rs) 1.9.0 (commit 3fd2c23) to [Blood](https://github.com/anomalyco/blood) 0.0.19. On all 225,790 texts from the upstream test data, both accuracy modes returned the same languages, text ranges and word counts as Rust. Confidence values agreed within 1e-12.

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
We compared Blood with lingua-rs 1.9.0 on 600 subject lines, tickets and emails in 12 Latin-script languages. Both engines preloaded all 76 languages in high accuracy mode. Blood used the shared index. Times are in milliseconds per confidence call. Speedup is the ratio of the unrounded medians.

| Runtime | Blood median | Rust median | Speedup | Blood p99 | Rust p99 |
|---|--:|--:|--:|--:|--:|
| Node.js 24.15.0 · WebAssembly | 0.054 | 2.487 | 46.1× | 0.309 | 8.210 |
| Chromium 161.0.8219.4 · WebAssembly | 0.055 | 2.385 | 43.4× | 0.200 | 7.715 |
| Native · one thread | 0.040 | 2.230 | 56.4× | 0.164 | 7.357 |

| Node.js | Blood port | lingua-rs (`wasm-pack`) |
|---|--:|--:|
| Average latency per text | 0.075 ms | 2.895 ms |
| Loading the module and models | 45 ms | 134 ms |
| First call | 2 ms | 42 ms |
| Process RSS after the run | 336 MB | 671 MB |
| Peak process RSS | 336 MB | 944 MB |

Measured on Apple M1 Pro with macOS 15.8.3. [Full results](BENCHMARK.md) include parallel and low accuracy tests, loading times and memory use.

The [separate comparison of the two Blood packs](BENCHMARK.md#shared-ngram-index) shows how the index affects latency and memory. For small language sets such as English and German, the original pack can be faster.
<!-- end -->

## Build

```sh
git clone --depth 1 https://github.com/pemistahl/lingua-rs out/lingua-rs
blood build lingua.cli.main --release -o out/lingua-cli
out/lingua-cli pack out/lingua-rs/language-models out/models.bin     # 290 MB, the original files behind an index
out/lingua-cli index out/models.bin out/indexed.bin                  # 266 MB, shared across languages
out/lingua-cli detect out/indexed.bin "languages are awesome"

# Needs wasm-ld. On macOS: brew install llvm lld, and export BLOOD_CC="$(brew --prefix llvm)/bin/clang"
blood build lingua.wasm --target wasm32-unknown-unknown --emit cdylib --release -o out/lingua.wasm
```

### Choosing a pack

For detection across many languages, deploy just `indexed.bin` (266 MB). The detector recognizes either format. The index stores exact scores for all languages together, so preloading reads the entire scoring model even if the detector enables only a few languages.

Keep the original `models.bin` for direct access to per-language files, `unique` and `rebuild`. It can also be faster for a small language set such as English and German. Run `index` again after changing the source models.

## Use from Node.js

Put `lingua.mjs` and `lingua-core.mjs` from `wasm/`, `lingua.wasm` and your chosen pack named `models.bin` in one folder. Alternatively, set `LINGUA_MODELS` to the pack path, for example `out/indexed.bin`.

```js
import { LanguageDetectorBuilder } from "./lingua.mjs";
const detector = LanguageDetectorBuilder.fromAllLanguages().build();
const [best] = detector.computeLanguageConfidenceValues("languages are awesome");
```

Importing reads the models synchronously. Each worker thread that imports the module holds its own copy.

## Use in a browser

Serve `lingua.web.mjs`, `lingua-core.mjs`, `lingua.wasm` (as `application/wasm`) and `models.bin`. Call the default export first, as with `wasm-pack --target web`.

```js
import init, { LanguageDetectorBuilder } from "./lingua.web.mjs";
await init();       // or init({ wasm: url, models: url })
const detector = LanguageDetectorBuilder.fromAllLanguages().build();
```

For the 266 MB shared index, serve it as `models.bin` or pass `{ models: "indexed.bin" }` to `init`. Detection blocks the thread it runs on, so a web worker is the better place for it.

## Use from Blood

```sh
blood pkg add github:JonasDoesThings/lingua-blood@v1.9.0 --path lingua --caps Fs,Scheduler,Random
```

```blood
let file = lingua.ModelFile.open("indexed.bin")?
defer lingua.ModelFile.close(move file)
let models = file.models()?
let detector = lingua.DetectorBuilder.from_all_languages().build(models)
let language = detector.detect_language_of(models, "languages are awesome")
```

## Where it differs from lingua-rs

- Blood can't embed files, so models come from a pack, and every call takes the `Models` to read from.
- Blood returns tied languages in declaration order. Rust also sorts by declaration order when it ranks results, but some early returns such as empty input preserve hash iteration order. When all probabilities underflow and several languages tie for the best score, Rust may pick a different winner across runs.
- The last digits of confidence values vary between runs in lingua-rs, because it adds floats in hash order. Here they don't.
- The ngram hash table's key is random in Node.js, browsers and the CLI. Blood programs should pass one with `with_hash_key`.
- Writers fail with an error where lingua-rs panics. If you request more test lines than the input contains, Blood takes all lines and lingua-rs never returns. Trained probabilities can differ in the last bit (`ln`).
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

Apache License 2.0, like lingua-rs by Peter M. Stahl, from which the logic, tables, tests and models come. `lingua/fst/` follows the [fst](https://github.com/BurntSushi/fst) crate by Andrew Gallant (MIT or Unlicense).
