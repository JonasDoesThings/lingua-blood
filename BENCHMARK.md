# Benchmarks

The Blood port and lingua-rs 1.9.0 both use all 76 languages with preloaded models. The [600 test texts](dev/bench/texts) cover 12 Latin-script languages and include 200 subject lines, 200 tickets and 200 emails.

Times are in milliseconds. Each sample measures one call to `computeLanguageConfidenceValues` (native `compute_language_confidence_values`) in high accuracy mode unless otherwise stated. Lower values are faster.

## WebAssembly in Node.js

Node.js 24.15.0. lingua-rs is built with `wasm-pack build --target nodejs`.

| Texts | Engine | p50 | avg | p99 |
|---|---|--:|--:|--:|
| All three kinds | Blood port | 0.025 | 0.029 | 0.082 |
| All three kinds | lingua-rs | 2.318 | 2.629 | 7.436 |
| Subject lines | Blood port | 0.012 | 0.015 | 0.046 |
| Subject lines | lingua-rs | 0.902 | 1.155 | 3.591 |
| Tickets | Blood port | 0.024 | 0.027 | 0.068 |
| Tickets | lingua-rs | 2.328 | 2.358 | 4.540 |
| Emails | Blood port | 0.044 | 0.046 | 0.095 |
| Emails | lingua-rs | 4.386 | 4.375 | 8.301 |

## WebAssembly in the browser

Chromium 161.0.8219.4, headless, driven by Playwright. lingua-rs is built with `wasm-pack build --target web`.

| Texts | Engine | p50 | avg | p99 |
|---|---|--:|--:|--:|
| All three kinds | Blood port | 0.025 | 0.027 | 0.070 |
| All three kinds | lingua-rs | 2.285 | 2.655 | 7.350 |
| Subject lines | Blood port | 0.010 | 0.014 | 0.040 |
| Subject lines | lingua-rs | 0.875 | 1.104 | 3.335 |
| Tickets | Blood port | 0.025 | 0.024 | 0.055 |
| Tickets | lingua-rs | 2.300 | 2.322 | 4.390 |
| Emails | Blood port | 0.040 | 0.042 | 0.075 |
| Emails | lingua-rs | 4.655 | 4.541 | 7.900 |

## Loading and memory in WebAssembly

Each value is the median of 18 runs. Node.js reads the files from the page cache. Chromium fetches them from a local server. Memory is the resident set size (RSS) of the whole Node.js process or the largest Chromium renderer. Only Node.js reports peak RSS. All memory figures use decimal MB.

| | Node.js, Blood port | Node.js, lingua-rs | Chromium, Blood port | Chromium, lingua-rs |
|---|--:|--:|--:|--:|
| Loading the module and models (ms) | 42 | 121 | 144 | 275 |
| Building the detector (ms) | 0.26 | 2.21 | 0.28 | 1.99 |
| First call (ms) | 2 | 41 | 2 | 26 |
| RSS after the run (MB) | 333 | 673 | 534 | 713 |
| Peak RSS (MB) | 333 | 943 | — | — |

## Native, one thread

Both are release builds for their compiler's default CPU. lingua-rs also gets fat LTO and a single codegen unit.

| Texts | Engine | p50 | avg | p99 |
|---|---|--:|--:|--:|
| All three kinds | Blood port | 0.017 | 0.021 | 0.074 |
| All three kinds | lingua-rs | 2.398 | 2.755 | 7.915 |
| Subject lines | Blood port | 0.006 | 0.008 | 0.025 |
| Subject lines | lingua-rs | 0.851 | 1.092 | 3.524 |
| Tickets | Blood port | 0.017 | 0.019 | 0.053 |
| Tickets | lingua-rs | 2.448 | 2.519 | 5.559 |
| Emails | Blood port | 0.033 | 0.037 | 0.103 |
| Emails | lingua-rs | 4.685 | 4.655 | 8.920 |

## Native, all CPUs

One sample is all 600 texts in one call of the parallel variant, with 8 threads.

| Engine | p50 | avg | p99 |
|---|--:|--:|--:|
| Blood port | 1.98 | 2.05 | 2.52 |
| lingua-rs | 292.62 | 296.27 | 368.81 |

## Native, low accuracy mode

One thread, all 600 texts.

| Engine | p50 | avg | p99 |
|---|--:|--:|--:|
| Blood port | 0.017 | 0.020 | 0.076 |
| lingua-rs | 2.437 | 3.032 | 11.534 |

## Why the port is faster

lingua-rs looks up each ngram in the model of every candidate language, one language after another. The port stores all languages in one index, so a single lookup returns the score of every language that knows the ngram. The scores are the same.

The gain depends on how many languages are left after the rules have looked at the alphabet and characters. Many languages share the Latin script, so expect a smaller gain for other scripts and for detectors built with few languages.

## How it's measured

- We ran six rounds with Blood 0.0.28 on a machine with Apple M1 Pro, 8 CPUs and macOS 15.8.5. Each run used a fresh process or browser.
- The high accuracy tests used four warmup passes and four measured passes per category, giving 14,400 samples per engine and runtime. Low accuracy used two of each across all 600 texts, giving 7,200 samples per engine. The parallel tests used three warmup and eight measured passes per round, giving 48 batch timings per engine.
- The harness compares the sum of top confidence values across runs and the top language per text in WebAssembly. Use `dev/parity/run.sh` to compare individual predictions and confidence values.
- Other programs shared the machine and may have affected tail latencies.

To reproduce the full comparison, run `dev/bench/setup.sh`, `python3 dev/bench/run.py` and `python3 dev/bench/report.py`.
