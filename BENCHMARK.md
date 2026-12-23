# Benchmarks

The Blood port and lingua-rs 1.9.0 both use all 76 languages with preloaded models. The [600 test texts](dev/bench/texts) cover 12 Latin-script languages and include 200 subject lines, 200 tickets and 200 emails.

Times are in milliseconds. Each sample measures one call to `computeLanguageConfidenceValues` (native `compute_language_confidence_values`) in high accuracy mode unless otherwise stated. Lower values are faster.

## WebAssembly in Node.js

Node.js 24.15.0. lingua-rs is built with `wasm-pack build --target nodejs`.

| Texts | Engine | p50 | avg | p99 |
|---|---|--:|--:|--:|
| All three kinds | Blood port | 0.025 | 0.030 | 0.089 |
| All three kinds | lingua-rs | 2.180 | 2.551 | 7.422 |
| Subject lines | Blood port | 0.011 | 0.014 | 0.040 |
| Subject lines | lingua-rs | 0.853 | 1.074 | 3.260 |
| Tickets | Blood port | 0.025 | 0.028 | 0.075 |
| Tickets | lingua-rs | 2.184 | 2.228 | 4.429 |
| Emails | Blood port | 0.045 | 0.048 | 0.107 |
| Emails | lingua-rs | 4.375 | 4.352 | 8.353 |

## WebAssembly in the browser

Chromium 161.0.8219.4, headless, driven by Playwright. lingua-rs is built with `wasm-pack build --target web`.

| Texts | Engine | p50 | avg | p99 |
|---|---|--:|--:|--:|
| All three kinds | Blood port | 0.025 | 0.028 | 0.070 |
| All three kinds | lingua-rs | 2.215 | 2.466 | 7.085 |
| Subject lines | Blood port | 0.010 | 0.014 | 0.035 |
| Subject lines | lingua-rs | 0.815 | 1.019 | 3.040 |
| Tickets | Blood port | 0.025 | 0.026 | 0.060 |
| Tickets | lingua-rs | 2.300 | 2.340 | 4.895 |
| Emails | Blood port | 0.045 | 0.044 | 0.075 |
| Emails | lingua-rs | 4.010 | 4.038 | 7.835 |

## Loading and memory in WebAssembly

Each value is the median of 18 runs. Node.js reads the files from the page cache. Chromium fetches them from a local server. Memory is the resident set size (RSS) of the whole Node.js process or the largest Chromium renderer. Only Node.js reports peak RSS. All memory figures use decimal MB.

| | Node.js, Blood port | Node.js, lingua-rs | Chromium, Blood port | Chromium, lingua-rs |
|---|--:|--:|--:|--:|
| Loading the module and models (ms) | 42 | 133 | 136 | 280 |
| Building the detector (ms) | 0.30 | 2.57 | 0.31 | 1.99 |
| First call (ms) | 2 | 41 | 2 | 26 |
| RSS after the run (MB) | 332 | 673 | 543 | 694 |
| Peak RSS (MB) | 332 | 943 | — | — |

## Native, one thread

Both are release builds for their compiler's default CPU. lingua-rs also gets fat LTO and a single codegen unit.

| Texts | Engine | p50 | avg | p99 |
|---|---|--:|--:|--:|
| All three kinds | Blood port | 0.018 | 0.020 | 0.060 |
| All three kinds | lingua-rs | 2.155 | 2.597 | 7.892 |
| Subject lines | Blood port | 0.007 | 0.009 | 0.031 |
| Subject lines | lingua-rs | 0.806 | 1.107 | 3.606 |
| Tickets | Blood port | 0.017 | 0.018 | 0.042 |
| Tickets | lingua-rs | 2.147 | 2.237 | 5.044 |
| Emails | Blood port | 0.032 | 0.034 | 0.080 |
| Emails | lingua-rs | 4.395 | 4.447 | 8.964 |

## Native, all CPUs

One sample is all 600 texts in one call of the parallel variant, with 8 threads.

| Engine | p50 | avg | p99 |
|---|--:|--:|--:|
| Blood port | 2.06 | 2.28 | 4.11 |
| lingua-rs | 251.63 | 276.22 | 537.39 |

## Native, low accuracy mode

One thread, all 600 texts.

| Engine | p50 | avg | p99 |
|---|--:|--:|--:|
| Blood port | 0.017 | 0.021 | 0.084 |
| lingua-rs | 2.181 | 2.675 | 10.233 |

## Why the port is faster

lingua-rs looks up each ngram in the model of every candidate language, one language after another. The port stores all languages in one index, so a single lookup returns the score of every language that knows the ngram. The scores are the same.

The gain depends on how many languages are left after the rules have looked at the alphabet and characters. Many languages share the Latin script, so expect a smaller gain for other scripts and for detectors built with few languages.

## How it's measured

- We ran six rounds on a machine with Apple M1 Pro, 8 CPUs and macOS 15.8.3. Each run used a fresh process or browser.
- The high accuracy tests used four warmup passes and four measured passes per category, giving 14,400 samples per engine and runtime. Low accuracy used two of each across all 600 texts, giving 7,200 samples per engine. The parallel tests used three warmup and eight measured passes per round, giving 48 batch timings per engine.
- The harness compares the sum of top confidence values across runs and the top language per text in WebAssembly. Use `dev/parity/run.sh` to compare individual predictions and confidence values.
- Other programs shared the machine and may have affected tail latencies.

To reproduce the full comparison, run `dev/bench/setup.sh`, `python3 dev/bench/run.py` and `python3 dev/bench/report.py`.
