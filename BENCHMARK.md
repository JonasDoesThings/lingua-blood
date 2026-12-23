# Benchmarks

The Blood port against lingua-rs 1.9.0. Both detect among all 76 languages in high accuracy mode, with the models preloaded.
The input is 600 made-up texts in 12 languages: 200 subject lines, 200 tickets and 200 emails ([dev/bench/texts](dev/bench/texts)).
Both engines gave the same answers in every run.

One sample is one call of `computeLanguageConfidenceValues` (natively `compute_language_confidence_values`). Times are in milliseconds.

## WebAssembly in Node.js

Node.js 24.15.0. lingua-rs is built with `wasm-pack build --target nodejs`.

| Texts | Engine | p50 | avg | p99 |
|---|---|--:|--:|--:|
| All three kinds | Blood port | 0.73 | 0.79 | 2.10 |
| All three kinds | lingua-rs | 2.40 | 2.79 | 7.80 |
| Subject lines | Blood port | 0.27 | 0.35 | 1.04 |
| Subject lines | lingua-rs | 0.88 | 1.12 | 3.42 |
| Tickets | Blood port | 0.74 | 0.75 | 1.47 |
| Tickets | lingua-rs | 2.45 | 2.46 | 4.68 |
| Emails | Blood port | 1.31 | 1.28 | 2.29 |
| Emails | lingua-rs | 4.90 | 4.78 | 8.37 |

## WebAssembly in the browser

Chromium 161.0.8219.4, headless, driven by Playwright. lingua-rs is built with `wasm-pack build --target web`.

| Texts | Engine | p50 | avg | p99 |
|---|---|--:|--:|--:|
| All three kinds | Blood port | 0.69 | 0.77 | 2.12 |
| All three kinds | lingua-rs | 2.31 | 2.67 | 7.50 |
| Subject lines | Blood port | 0.26 | 0.32 | 0.94 |
| Subject lines | lingua-rs | 0.86 | 1.08 | 3.27 |
| Tickets | Blood port | 0.71 | 0.72 | 1.36 |
| Tickets | lingua-rs | 2.35 | 2.35 | 4.42 |
| Emails | Blood port | 1.29 | 1.27 | 2.33 |
| Emails | lingua-rs | 4.67 | 4.56 | 8.11 |

## Loading and memory in WebAssembly

Medians over all runs. Node.js reads the files from the page cache, Chromium gets them from a server on the same machine.
Memory is that of the Node.js process, or of the process that runs the page.

| | Node.js, Blood port | Node.js, lingua-rs | Chromium, Blood port | Chromium, lingua-rs |
|---|--:|--:|--:|--:|
| Loading the module and the models (ms) | 47 | 122 | 148 | 249 |
| Building the detector (ms) | 1 | 2 | 1 | 2 |
| First call (ms) | 6 | 41 | 6 | 26 |
| Memory after the run (MB) | 362 | 676 | 600 | 713 |

## Native, one thread

Both are release builds for their compiler's default CPU. lingua-rs also gets fat LTO and a single codegen unit.

| Texts | Engine | p50 | avg | p99 |
|---|---|--:|--:|--:|
| All three kinds | Blood port | 0.61 | 0.66 | 1.76 |
| All three kinds | lingua-rs | 2.22 | 2.61 | 7.42 |
| Subject lines | Blood port | 0.24 | 0.30 | 0.92 |
| Subject lines | lingua-rs | 0.81 | 1.03 | 3.23 |
| Tickets | Blood port | 0.60 | 0.61 | 1.19 |
| Tickets | lingua-rs | 2.24 | 2.28 | 4.33 |
| Emails | Blood port | 1.10 | 1.07 | 1.95 |
| Emails | lingua-rs | 4.64 | 4.53 | 8.07 |

## Native, all CPUs

One sample is all 600 texts in one call of the parallel variant, with 8 threads.

| Engine | p50 | avg | p99 |
|---|--:|--:|--:|
| Blood port | 62 | 62 | 65 |
| lingua-rs | 260 | 261 | 282 |

## Native, low accuracy mode

One thread, all 600 texts.

| Engine | p50 | avg | p99 |
|---|--:|--:|--:|
| Blood port | 0.81 | 0.92 | 3.03 |
| lingua-rs | 2.24 | 2.78 | 10.36 |

## How it's measured

- Machine: Apple M1 Pro, 8 CPUs, macOS 15.8.3.
- Six rounds, each run in a fresh process or browser. Warmup passes over all texts come before the measured ones.
- The machine wasn't reserved for the benchmark, so p99 also contains interruptions by other programs.

To run it yourself: `dev/bench/setup.sh`, `python3 dev/bench/run.py`, `python3 dev/bench/report.py`.
