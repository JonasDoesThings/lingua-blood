# Benchmarks

The Blood port uses the shared index. Both the port and lingua-rs 1.9.0 use all 76 languages with preloaded models. The [600 test texts](dev/bench/texts) cover 12 Latin-script languages and include 200 subject lines, 200 tickets and 200 emails.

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

## How it's measured

- We ran six rounds on a machine with Apple M1 Pro, 8 CPUs and macOS 15.8.3. Each run used a fresh process or browser.
- The high accuracy tests used four warmup passes and four measured passes per category, giving 14,400 samples per engine and runtime. Low accuracy used two of each across all 600 texts, giving 7,200 samples per engine. The parallel tests used three warmup and eight measured passes per round, giving 48 batch timings per engine.
- The harness compares the sum of top confidence values across runs and the top language per text in WebAssembly. Use `dev/parity/run.sh` to compare individual predictions and confidence values.
- Other programs shared the machine and may have affected tail latencies.

To reproduce the full comparison, run `dev/bench/setup.sh`, `python3 dev/bench/run.py` and `python3 dev/bench/report.py`.

<!-- Paired measurements -->

## Shared ngram index

The original detector looked up each text prefix in every candidate language's finite state transducer (FST). The indexed pack uses one FST for all languages. A lookup returns the languages that know the prefix and their original 64-bit scores. Each language inherits its own longest known prefix when a longer match is missing. SIMD adds scores for two languages at a time, keeping the order of additions within each language unchanged.

We compared release builds of `817e109` with the original pack and the updated detector with the shared index. Each row measures confidence values for all 76 languages on the same [600 texts](dev/bench/texts/all.json). Times are **microseconds per text**. Memory is the median peak process RSS in decimal MB, except Chromium, which reports the largest renderer's RSS after the run.

| Runtime and mode | Median before → after | Speedup | Mean before → after | p99 before → after | RSS before → after |
|---|---:|---:|---:|---:|---:|
| Native high | 542.0 → 40.8 | 13.3× | 647.8 → 50.4 | 2024 → 174 | 273 → 243 |
| Native low | 353.2 → 33.0 | 10.7× | 453.0 → 44.5 | 1760 → 178 | 282 → 255 |
| Node.js WebAssembly high | 500.8 → 49.4 | 10.1× | 583.7 → 59.9 | 1645 → 184 | 363 → 337 |
| Node.js WebAssembly low | 449.4 → 47.1 | 9.5× | 576.9 → 62.1 | 2236 → 245 | 361 → 337 |
| Chromium WebAssembly high | 530 → 50 | 10.6× | 619.4 → 58.2 | 1820 → 185 | 608 → 547 |

Native high-accuracy medians fell from 172 to 13 µs for subjects, 566 to 40 µs for tickets and 1101 to 83 µs for emails. With eight native threads, the median for a batch of all 600 texts fell from 49.83 to 4.47 ms. Node.js median load time fell from 45.5 to 42.2 ms and the first call from 4.35 to 1.94 ms.

We ran six paired rounds in fresh processes, alternating which build ran first. Two warmup passes and three measured passes gave 10,800 calls per build per row. Parallel runs used eight measured passes per round. The shared machine ran macOS 15.8.3 on an Apple M1 Pro with Blood 0.0.19, Node.js 24.15.0 and headless Chromium 161.0.8219.4. The mix covers 12 Latin-script languages. Speedups depend on how many languages the rules leave to score, and the browser clock has 5 µs resolution.

The native golden output matched the old build byte for byte in both modes on 225,790 upstream texts and 6,671 edge, mixed and fuzz cases. This covers all confidence values, their order, language choices, section boundaries and word counts. The WebAssembly builds also matched on 1,360 texts in both modes.

### Choosing and measuring a pack

The one-time `index` conversion took 5.6 seconds and peaked at 348 MB RSS in one run. It writes a 265,828,222-byte detection pack from the 290,279,570-byte original. Only one pack is needed at runtime. The original remains useful for writer commands and small language sets. In two additional Node.js runs with English and German only, median latency went from about 28 µs to 41–44 µs. The shared index processes all languages together even when the detector only needs two.

After [building both packs](README.md#build), compare the layouts with the same executable or substitute a release build of `817e109` for the first command. Use `low` for low accuracy. For Node.js, run `dev/bench/setup.sh` first and select the pack with `LINGUA_MODELS`.

```sh
out/lingua-cli bench out/models.bin dev/bench/texts/all.json out/original.json high single 2 3
out/lingua-cli bench out/indexed.bin dev/bench/texts/all.json out/indexed.json high single 2 3
LINGUA_MODELS=out/models.bin node dev/bench/node.mjs blood dev/bench/texts/all.json out/node-original.json high 2 3
LINGUA_MODELS=out/indexed.bin node dev/bench/node.mjs blood dev/bench/texts/all.json out/node-indexed.json high 2 3
```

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
