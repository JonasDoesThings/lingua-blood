# Benchmarks

The Blood port and lingua-rs 1.9.0 both use all 76 languages with preloaded models. The [600 test texts](dev/bench/texts) cover 12 Latin-script languages and include 200 subject lines, 200 tickets and 200 emails.

Times are in milliseconds. Each sample measures one call to `computeLanguageConfidenceValues` (native `compute_language_confidence_values`) in high accuracy mode unless otherwise stated. Lower values are faster.

## WebAssembly in Node.js

Node.js 24.15.0. lingua-rs is built with `wasm-pack build --target nodejs`.

| Texts | Engine | p50 | avg | p99 |
|---|---|--:|--:|--:|
| All three kinds | Blood port | 0.026 | 0.030 | 0.085 |
| All three kinds | lingua-rs | 2.332 | 2.658 | 7.340 |
| Subject lines | Blood port | 0.012 | 0.015 | 0.050 |
| Subject lines | lingua-rs | 0.893 | 1.125 | 3.393 |
| Tickets | Blood port | 0.025 | 0.028 | 0.072 |
| Tickets | lingua-rs | 2.344 | 2.369 | 4.677 |
| Emails | Blood port | 0.046 | 0.048 | 0.095 |
| Emails | lingua-rs | 4.572 | 4.480 | 8.046 |

## WebAssembly in the browser

Chromium 161.0.8219.4, headless, driven by Playwright. lingua-rs is built with `wasm-pack build --target web`.

Chromium’s clock advances in 5 µs steps. For 63 of the 4,800 subject line calls in Blood, the start and end times fell within the same step. We kept those zero readings in the results.

| Texts | Engine | p50 | avg | p99 |
|---|---|--:|--:|--:|
| All three kinds | Blood port | 0.025 | 0.028 | 0.075 |
| All three kinds | lingua-rs | 2.160 | 2.501 | 7.170 |
| Subject lines | Blood port | 0.010 | 0.013 | 0.035 |
| Subject lines | lingua-rs | 0.840 | 1.067 | 3.280 |
| Tickets | Blood port | 0.025 | 0.025 | 0.055 |
| Tickets | lingua-rs | 2.150 | 2.182 | 4.230 |
| Emails | Blood port | 0.045 | 0.045 | 0.080 |
| Emails | lingua-rs | 4.310 | 4.255 | 7.895 |

## Loading and memory in WebAssembly

Each value is the median of 18 runs. Node.js reads the files from the page cache. Chromium fetches them from a local server. Memory is the resident set size (RSS) of the whole Node.js process or the largest Chromium renderer. Only Node.js reports peak RSS. All memory figures use decimal MB.

| | Node.js, Blood port | Node.js, lingua-rs | Chromium, Blood port | Chromium, lingua-rs |
|---|--:|--:|--:|--:|
| Loading the module and models (ms) | 41 | 114 | 142 | 241 |
| Building the detector (ms) | 0.33 | 2.22 | 0.33 | 1.92 |
| First call (ms) | 2 | 37 | 1 | 25 |
| RSS after the run (MB) | 332 | 672 | 534 | 715 |
| Peak RSS (MB) | 332 | 943 | — | — |

## Native, one thread

Both are release builds for their compiler's default CPU. lingua-rs also gets fat LTO and a single codegen unit.

| Texts | Engine | p50 | avg | p99 |
|---|---|--:|--:|--:|
| All three kinds | Blood port | 0.017 | 0.020 | 0.055 |
| All three kinds | lingua-rs | 2.099 | 2.431 | 6.792 |
| Subject lines | Blood port | 0.007 | 0.008 | 0.022 |
| Subject lines | lingua-rs | 0.793 | 1.012 | 3.167 |
| Tickets | Blood port | 0.017 | 0.018 | 0.040 |
| Tickets | lingua-rs | 2.089 | 2.140 | 4.238 |
| Emails | Blood port | 0.033 | 0.034 | 0.062 |
| Emails | lingua-rs | 4.228 | 4.140 | 7.509 |

## Native, all CPUs

One sample is all 600 texts in one call of the parallel variant, with 8 threads.

| Engine | p50 | avg | p99 |
|---|--:|--:|--:|
| Blood port | 1.98 | 2.02 | 2.54 |
| lingua-rs | 243.04 | 244.20 | 276.64 |

## Native, low accuracy mode

One thread, all 600 texts.

| Engine | p50 | avg | p99 |
|---|--:|--:|--:|
| Blood port | 0.016 | 0.019 | 0.061 |
| lingua-rs | 2.188 | 2.676 | 9.875 |

## Why the port is faster

lingua-rs looks up each ngram in the model of every candidate language, one language after another. The port stores all languages in one index, so a single lookup returns the score of every language that knows the ngram. The scores are the same.

The gain depends on how many languages are left after the rules have looked at the alphabet and characters. Many languages share the Latin script, so expect a smaller gain for other scripts and for detectors built with few languages.

## How it's measured

- We ran six rounds on a machine with Apple M1 Pro, 8 CPUs and macOS 15.8.5. Each run used a fresh process or browser.
- The high accuracy tests used four warmup passes and four measured passes per category, giving 14,400 samples per engine and runtime. Low accuracy used two of each across all 600 texts, giving 7,200 samples per engine. The parallel tests used three warmup and eight measured passes per round, giving 48 batch timings per engine.
- The harness compares the sum of top confidence values across runs and the top language per text in WebAssembly. Use `dev/parity/run.sh` to compare individual predictions and confidence values.
- Other programs shared the machine and may have affected tail latencies.

To reproduce the full comparison, run `dev/bench/setup.sh`, `python3 dev/bench/run.py` and `python3 dev/bench/report.py`.
