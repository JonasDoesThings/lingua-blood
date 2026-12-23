# Benchmarks

The Blood port and lingua-rs 1.9.0 both use all 76 languages with preloaded models. The [600 test texts](dev/bench/texts) cover 12 languages and include 200 subject lines, 200 tickets and 200 emails.

Times are in milliseconds. Each sample measures one call to `computeLanguageConfidenceValues` (native `compute_language_confidence_values`) in high accuracy mode unless otherwise stated. Lower values are faster.

## WebAssembly in Node.js

Node.js 24.15.0. lingua-rs is built with `wasm-pack build --target nodejs`.

| Texts | Engine | p50 | avg | p99 |
|---|---|--:|--:|--:|
| All three kinds | Blood port | 0.55 | 0.62 | 1.78 |
| All three kinds | lingua-rs | 2.33 | 2.69 | 7.51 |
| Subject lines | Blood port | 0.16 | 0.21 | 0.62 |
| Subject lines | lingua-rs | 0.89 | 1.12 | 3.41 |
| Tickets | Blood port | 0.58 | 0.57 | 1.05 |
| Tickets | lingua-rs | 2.35 | 2.37 | 4.52 |
| Emails | Blood port | 1.12 | 1.09 | 1.97 |
| Emails | lingua-rs | 4.68 | 4.59 | 8.21 |

## WebAssembly in the browser

Chromium 161.0.8219.4, headless, driven by Playwright. lingua-rs is built with `wasm-pack build --target web`.

| Texts | Engine | p50 | avg | p99 |
|---|---|--:|--:|--:|
| All three kinds | Blood port | 0.49 | 0.57 | 1.75 |
| All three kinds | lingua-rs | 2.25 | 2.59 | 7.30 |
| Subject lines | Blood port | 0.14 | 0.18 | 0.54 |
| Subject lines | lingua-rs | 0.85 | 1.07 | 3.25 |
| Tickets | Blood port | 0.51 | 0.51 | 0.96 |
| Tickets | lingua-rs | 2.27 | 2.29 | 4.36 |
| Emails | Blood port | 1.04 | 1.03 | 1.99 |
| Emails | lingua-rs | 4.49 | 4.42 | 7.92 |

## Loading and memory in WebAssembly

Each value is the median of 18 runs. Node.js reads the files from the page cache. Chromium fetches them from a local server. Memory is the resident set size (RSS) of the whole Node.js process or the largest Chromium renderer. Only Node.js reports peak RSS. All memory figures use decimal MB.

| | Node.js, Blood port | Node.js, lingua-rs | Chromium, Blood port | Chromium, lingua-rs |
|---|--:|--:|--:|--:|
| Loading the module and models (ms) | 46 | 119 | 141 | 251 |
| Building the detector (ms) | 1 | 2 | 1 | 2 |
| First call (ms) | 6 | 41 | 5 | 25 |
| RSS after the run (MB) | 362 | 672 | 601 | 714 |
| Peak RSS (MB) | 362 | 942 | — | — |

## Native, one thread

Both are release builds for their compiler's default CPU. lingua-rs also gets fat LTO and a single codegen unit.

| Texts | Engine | p50 | avg | p99 |
|---|---|--:|--:|--:|
| All three kinds | Blood port | 0.48 | 0.55 | 1.58 |
| All three kinds | lingua-rs | 2.14 | 2.48 | 7.01 |
| Subject lines | Blood port | 0.14 | 0.18 | 0.57 |
| Subject lines | lingua-rs | 0.80 | 1.02 | 3.22 |
| Tickets | Blood port | 0.50 | 0.50 | 0.93 |
| Tickets | lingua-rs | 2.13 | 2.18 | 4.25 |
| Emails | Blood port | 0.97 | 0.96 | 1.75 |
| Emails | lingua-rs | 4.34 | 4.25 | 7.78 |

## Native, all CPUs

One sample is all 600 texts in one call of the parallel variant, with 8 threads.

| Engine | p50 | avg | p99 |
|---|--:|--:|--:|
| Blood port | 52 | 53 | 71 |
| lingua-rs | 255 | 274 | 522 |

## Native, low accuracy mode

One thread, all 600 texts.

| Engine | p50 | avg | p99 |
|---|--:|--:|--:|
| Blood port | 0.39 | 0.52 | 2.06 |
| lingua-rs | 2.23 | 2.72 | 10.15 |

## How it's measured

- We ran six rounds on a machine with Apple M1 Pro, 8 CPUs and macOS 15.8.3. Each run used a fresh process or browser.
- The high accuracy tests used four warmup passes and four measured passes per category, giving 14,400 samples per engine and runtime. Low accuracy used two of each across all 600 texts, giving 7,200 samples per engine. The parallel tests used three warmup and eight measured passes per round, giving 48 batch timings per engine.
- The harness compares the sum of top confidence values across runs and the top language per text in WebAssembly. Use `dev/parity/run.sh` to compare individual predictions and confidence values.
- Other programs shared the machine and may have affected tail latencies.

To reproduce the full comparison, run `dev/bench/setup.sh`, `python3 dev/bench/run.py` and `python3 dev/bench/report.py`.

<!-- Paired measurements -->

## Ngram optimization

We compared release builds of `de20abc` and the optimized port on the same Apple M1 Pro with Blood 0.0.19 and Node.js 24.15.0. The detector now visits each distinct ngram prefix once per model. The largest gains came from low accuracy mode and short texts. For native high accuracy, the mean time for subject lines fell from 0.318 to 0.215 ms. Emails mostly use the existing trigram path and averaged 1.134 ms before and 1.141 ms after.

| Runtime and mode | Median before → after (ms) | Mean before → after (ms) | p99 before → after (ms) |
|---|---:|---:|---:|
| Native high | 0.619 → 0.562 | 0.693 → 0.648 | 1.795 → 1.817 |
| Native low | 0.792 → 0.395 | 0.902 → 0.531 | 2.939 → 2.162 |
| Node.js WebAssembly high | 0.732 → 0.639 | 0.818 → 0.727 | 2.144 → 2.018 |
| Node.js WebAssembly low | 0.868 → 0.459 | 1.004 → 0.615 | 3.374 → 2.483 |

Each row measures confidence values for all 76 languages on [the 600 texts](dev/bench/texts/all.json). We alternated build order across four paired rounds in fresh processes, with two warmup passes and three measured passes each, giving 7,200 calls per build per row. The parallel native benchmark used eight measured passes per round. Its median time for the whole batch fell from 61.08 to 57.23 ms. The machine was shared, so small differences and tail latencies may reflect other activity.

For a native run use `out/lingua-cli bench out/models.bin dev/bench/texts/all.json out/bench.json high single 2 3`. For WebAssembly use `node dev/bench/node.mjs blood dev/bench/texts/all.json out/bench.json high 2 3`. Substitute `low` for `high` to test low accuracy.

### Node.js memory before and after

The optimization showed no consistent reduction in Node.js memory use. Both builds load the same 290 MB model pack into WebAssembly memory. High accuracy peak RSS was lower in 6 of 18 pairs and low accuracy peak RSS was lower in 7 of 18 pairs.

| Mode | Median RSS after the run, before → after (MB) | Median peak RSS, before → after (MB) |
|---|---:|---:|
| High accuracy | 361.3 → 362.2 | 361.3 → 362.2 |
| Low accuracy | 361.9 → 361.8 | 362.1 → 361.8 |

We ran the Node.js harness in fresh processes and alternated which build ran first. High accuracy used six pairs per text category with four warmup and four measured passes. Low accuracy used 18 pairs over all 600 texts with two warmup and two measured passes. Every pair agreed on the top languages and the sum of their confidence values.

### Native model packing

Packing now writes the index into the same buffer as the model data. Across four paired CLI runs, median peak resident memory fell from 629 MB to 333 MB. The 290,279,570-byte output matched the old pack byte for byte.
