# Benchmarks

The Blood port and lingua-rs 1.9.0 both use all 76 languages with preloaded models. The [600 test texts](dev/bench/texts) cover 12 Latin-script languages and include 200 subject lines, 200 tickets and 200 emails.

Times are in milliseconds. Each sample measures one call to `computeLanguageConfidenceValues` (native `compute_language_confidence_values`) in high accuracy mode unless otherwise stated. Lower values are faster.

## WebAssembly in Node.js

Node.js 24.15.0. lingua-rs is built with `wasm-pack build --target nodejs`.

| Texts | Engine | p50 | avg | p99 |
|---|---|--:|--:|--:|
| All three kinds | Blood port | 0.025 | 0.030 | 0.084 |
| All three kinds | lingua-rs | 2.267 | 2.645 | 7.566 |
| Subject lines | Blood port | 0.012 | 0.015 | 0.045 |
| Subject lines | lingua-rs | 0.876 | 1.107 | 3.387 |
| Tickets | Blood port | 0.024 | 0.027 | 0.065 |
| Tickets | lingua-rs | 2.279 | 2.313 | 4.454 |
| Emails | Blood port | 0.046 | 0.048 | 0.092 |
| Emails | lingua-rs | 4.580 | 4.514 | 8.320 |

## WebAssembly in the browser

Chromium 161.0.8219.4, headless, driven by Playwright. lingua-rs is built with `wasm-pack build --target web`.

| Texts | Engine | p50 | avg | p99 |
|---|---|--:|--:|--:|
| All three kinds | Blood port | 0.025 | 0.028 | 0.080 |
| All three kinds | lingua-rs | 2.065 | 2.473 | 7.575 |
| Subject lines | Blood port | 0.010 | 0.014 | 0.040 |
| Subject lines | lingua-rs | 0.815 | 1.020 | 3.095 |
| Tickets | Blood port | 0.025 | 0.025 | 0.055 |
| Tickets | lingua-rs | 2.065 | 2.115 | 4.270 |
| Emails | Blood port | 0.045 | 0.046 | 0.090 |
| Emails | lingua-rs | 4.245 | 4.283 | 8.395 |

## Loading and memory in WebAssembly

Each value is the median of 18 runs. Node.js reads the files from the page cache. Chromium fetches them from a local server. Memory is the resident set size (RSS) of the whole Node.js process or the largest Chromium renderer. Only Node.js reports peak RSS. All memory figures use decimal MB.

| | Node.js, Blood port | Node.js, lingua-rs | Chromium, Blood port | Chromium, lingua-rs |
|---|--:|--:|--:|--:|
| Loading the module and models (ms) | 43 | 128 | 129 | 240 |
| Building the detector (ms) | 0.51 | 2.10 | 0.36 | 1.92 |
| First call (ms) | 2 | 39 | 2 | 25 |
| RSS after the run (MB) | 329 | 673 | 540 | 713 |
| Peak RSS (MB) | 329 | 935 | — | — |

## Native, one thread

Both are release builds for their compiler's default CPU. lingua-rs also gets fat LTO and a single codegen unit.

| Texts | Engine | p50 | avg | p99 |
|---|---|--:|--:|--:|
| All three kinds | Blood port | 0.017 | 0.020 | 0.057 |
| All three kinds | lingua-rs | 2.142 | 2.473 | 6.969 |
| Subject lines | Blood port | 0.006 | 0.008 | 0.029 |
| Subject lines | lingua-rs | 0.802 | 1.026 | 3.271 |
| Tickets | Blood port | 0.017 | 0.018 | 0.037 |
| Tickets | lingua-rs | 2.165 | 2.251 | 5.078 |
| Emails | Blood port | 0.032 | 0.034 | 0.073 |
| Emails | lingua-rs | 4.176 | 4.143 | 7.743 |

## Native, all CPUs

One sample is all 600 texts in one call of the parallel variant, with 8 threads.

| Engine | p50 | avg | p99 |
|---|--:|--:|--:|
| Blood port | 1.99 | 2.00 | 2.30 |
| lingua-rs | 242.87 | 259.41 | 446.95 |

## Native, low accuracy mode

One thread, all 600 texts.

| Engine | p50 | avg | p99 |
|---|--:|--:|--:|
| Blood port | 0.016 | 0.018 | 0.067 |
| lingua-rs | 2.188 | 2.708 | 10.370 |

## Why the port is faster

lingua-rs looks up each ngram in the model of every candidate language, one language after another. The port stores all languages in one index, so a single lookup returns the score of every language that knows the ngram. The scores are the same.

The gain depends on how many languages are left after the rules have looked at the alphabet and characters. Many languages share the Latin script, so expect a smaller gain for other scripts and for detectors built with few languages.

## How it's measured

- We ran six rounds on a machine with Apple M1 Pro, 8 CPUs and macOS 15.8.3. Each run used a fresh process or browser.
- The high accuracy tests used four warmup passes and four measured passes per category, giving 14,400 samples per engine and runtime. Low accuracy used two of each across all 600 texts, giving 7,200 samples per engine. The parallel tests used three warmup and eight measured passes per round, giving 48 batch timings per engine.
- The harness compares the sum of top confidence values across runs and the top language per text in WebAssembly. Use `dev/parity/run.sh` to compare individual predictions and confidence values.
- Other programs shared the machine and may have affected tail latencies.

To reproduce the full comparison, run `dev/bench/setup.sh`, `python3 dev/bench/run.py` and `python3 dev/bench/report.py`.
