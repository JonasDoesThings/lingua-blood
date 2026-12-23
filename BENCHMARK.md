# Benchmarks

The Blood port and lingua-rs 1.9.0 both use all 76 languages with preloaded models. The [600 test texts](dev/bench/texts) cover 12 Latin-script languages and include 200 subject lines, 200 tickets and 200 emails.

Times are in milliseconds. Each sample measures one call to `computeLanguageConfidenceValues` (native `compute_language_confidence_values`) in high accuracy mode unless otherwise stated. Lower values are faster.

## WebAssembly in Node.js

Node.js 24.15.0. lingua-rs is built with `wasm-pack build --target nodejs`.

| Texts | Engine | p50 | avg | p99 |
|---|---|--:|--:|--:|
| All three kinds | Blood port | 0.054 | 0.075 | 0.309 |
| All three kinds | lingua-rs | 2.487 | 2.895 | 8.210 |
| Subject lines | Blood port | 0.016 | 0.021 | 0.067 |
| Subject lines | lingua-rs | 0.989 | 1.464 | 7.048 |
| Tickets | Blood port | 0.053 | 0.060 | 0.163 |
| Tickets | lingua-rs | 2.451 | 2.508 | 5.174 |
| Emails | Blood port | 0.110 | 0.143 | 0.643 |
| Emails | lingua-rs | 4.745 | 4.712 | 8.777 |

## WebAssembly in the browser

Chromium 161.0.8219.4, headless, driven by Playwright. lingua-rs is built with `wasm-pack build --target web`.

| Texts | Engine | p50 | avg | p99 |
|---|---|--:|--:|--:|
| All three kinds | Blood port | 0.055 | 0.061 | 0.200 |
| All three kinds | lingua-rs | 2.385 | 2.721 | 7.715 |
| Subject lines | Blood port | 0.015 | 0.018 | 0.055 |
| Subject lines | lingua-rs | 0.900 | 1.133 | 3.410 |
| Tickets | Blood port | 0.055 | 0.059 | 0.145 |
| Tickets | lingua-rs | 2.410 | 2.421 | 4.695 |
| Emails | Blood port | 0.100 | 0.105 | 0.235 |
| Emails | lingua-rs | 4.670 | 4.609 | 8.515 |

## Loading and memory in WebAssembly

Each value is the median of 18 runs. Node.js reads the files from the page cache. Chromium fetches them from a local server. Memory is the resident set size (RSS) of the whole Node.js process or the largest Chromium renderer. Only Node.js reports peak RSS. All memory figures use decimal MB.

| | Node.js, Blood port | Node.js, lingua-rs | Chromium, Blood port | Chromium, lingua-rs |
|---|--:|--:|--:|--:|
| Loading the module and models (ms) | 45 | 134 | 138 | 321 |
| Building the detector (ms) | 0.77 | 2.53 | 0.50 | 2.09 |
| First call (ms) | 2 | 42 | 2 | 28 |
| RSS after the run (MB) | 336 | 671 | 534 | 702 |
| Peak RSS (MB) | 336 | 944 | — | — |

## Native, one thread

Both are release builds for their compiler's default CPU. lingua-rs also gets fat LTO and a single codegen unit.

| Texts | Engine | p50 | avg | p99 |
|---|---|--:|--:|--:|
| All three kinds | Blood port | 0.040 | 0.048 | 0.164 |
| All three kinds | lingua-rs | 2.230 | 2.591 | 7.357 |
| Subject lines | Blood port | 0.010 | 0.014 | 0.043 |
| Subject lines | lingua-rs | 0.830 | 1.059 | 3.287 |
| Tickets | Blood port | 0.039 | 0.044 | 0.100 |
| Tickets | lingua-rs | 2.228 | 2.264 | 4.414 |
| Emails | Blood port | 0.082 | 0.088 | 0.199 |
| Emails | lingua-rs | 4.526 | 4.452 | 8.279 |

## Native, all CPUs

One sample is all 600 texts in one call of the parallel variant, with 8 threads.

| Engine | p50 | avg | p99 |
|---|--:|--:|--:|
| Blood port | 4.60 | 4.70 | 5.60 |
| lingua-rs | 252.63 | 262.85 | 346.36 |

## Native, low accuracy mode

One thread, all 600 texts.

| Engine | p50 | avg | p99 |
|---|--:|--:|--:|
| Blood port | 0.035 | 0.047 | 0.199 |
| lingua-rs | 2.303 | 2.832 | 10.579 |

## Why the port is faster

lingua-rs looks up each ngram in the model of every candidate language, one language after another. The port stores all languages in one index, so a single lookup returns the score of every language that knows the ngram. The scores are the same.

The gain depends on how many languages are left after the rules have looked at the alphabet and characters. Many languages share the Latin script, so expect a smaller gain for other scripts and for detectors built with few languages.

## How it's measured

- We ran six rounds on a machine with Apple M1 Pro, 8 CPUs and macOS 15.8.3. Each run used a fresh process or browser.
- The high accuracy tests used four warmup passes and four measured passes per category, giving 14,400 samples per engine and runtime. Low accuracy used two of each across all 600 texts, giving 7,200 samples per engine. The parallel tests used three warmup and eight measured passes per round, giving 48 batch timings per engine.
- The harness compares the sum of top confidence values across runs and the top language per text in WebAssembly. Use `dev/parity/run.sh` to compare individual predictions and confidence values.
- Other programs shared the machine and may have affected tail latencies.

To reproduce the full comparison, run `dev/bench/setup.sh`, `python3 dev/bench/run.py` and `python3 dev/bench/report.py`.
