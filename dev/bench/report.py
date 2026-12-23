"""Writes BENCHMARK.md and the results in README.md from out/results.json, after checking the runs."""
import json, pathlib, re, statistics as st
W = pathlib.Path(__file__).resolve().parents[2]
data = json.load(open(W / "out/results.json")); machine, runs = data["machine"], data["runs"]
pack = data.get("pack", "original per-language pack")
KINDS = {"subject": "Subject lines", "ticket": "Tickets", "email": "Emails"}

for r in runs:  # Compare top confidence sums, plus top language names when available.
    first = next(x for x in runs if (x["group"], x["texts"], x["mode"]) == (r["group"], r["texts"], r["mode"]))
    assert r.get("tops") == first.get("tops") and abs(r["sink"] / first["sink"] - 1) < 1e-9, (r["engine"], r["texts"])
wasm = [r for r in runs if r["group"] == "wasm"]

def numbers(group, engine, texts, mode="high"):
    """p50, avg and p99 in ms over all samples. texts=None pools the three kinds with equal weight."""
    rs = [r for r in runs if (r["group"], r["engine"], r["mode"]) == (group, engine, mode) and r["texts"] in ([texts] if texts else KINDS)]
    for kind in ([texts] if texts else KINDS):
        rounds = sorted(r["round"] for r in rs if r["texts"] == kind)
        assert rounds == list(range(6)), (group, engine, kind, rounds)
    expected = 8 if group == "parallel" else 1200 if mode == "low" else 800
    assert all(len(r["samples"]) == expected for r in rs), (group, engine, texts, mode)
    s = sorted(x / 1e6 for r in rs for x in r["samples"])
    return dict(n=len(s), p50=s[len(s) // 2], avg=sum(s) / len(s), p99=s[int(len(s) * .99)])
def median(engine, key): return st.median(r[key] for r in wasm if r["engine"] == engine)

o = []
def table(head, rows): o.extend(["", "| " + " | ".join(head) + " |", "|---" * (len(head) - 3) + "|--:" * 3 + "|"] + ["| " + " | ".join(r) + " |" for r in rows] + [""])
def latency(title, group, engines, inputs, text, digits=3):
    o.extend([f"## {title}", "", text])
    rows = [(label, name, numbers(group, e, t, mode)) for label, t, mode in inputs for name, e in engines]
    several = len(inputs) > 1
    table((["Texts"] if several else []) + ["Engine", "p50", "avg", "p99"], [([l] if several else []) + [name] + [f"{v[k]:.{digits}f}" for k in ("p50", "avg", "p99")] for l, name, v in rows])

ALL = [("All three kinds", None, "high")] + [(l, t, "high") for t, l in KINDS.items()]
NATIVE = [("Blood port", "blood"), ("lingua-rs", "rust")]
version = lambda place: next(r["version"] for r in wasm if r["engine"].startswith(place)).lstrip("v")
o += ["# Benchmarks", "",
      f"The Blood port uses the {pack}. Both the port and lingua-rs 1.9.0 use all 76 languages with preloaded models. The [600 test texts](dev/bench/texts) cover 12 Latin-script languages and include 200 subject lines, 200 tickets and 200 emails.", "",
      "Times are in milliseconds. Each sample measures one call to `computeLanguageConfidenceValues` (native `compute_language_confidence_values`) in high accuracy mode unless otherwise stated. Lower values are faster.", ""]
latency("WebAssembly in Node.js", "wasm", [("Blood port", "node blood"), ("lingua-rs", "node rust")], ALL, f"Node.js {version('node')}. lingua-rs is built with `wasm-pack build --target nodejs`.")
latency("WebAssembly in the browser", "wasm", [("Blood port", "chromium blood"), ("lingua-rs", "chromium rust")], ALL, f"Chromium {version('chromium')}, headless, driven by Playwright. lingua-rs is built with `wasm-pack build --target web`.")
o += ["## Loading and memory in WebAssembly", "",
      "Each value is the median of 18 runs. Node.js reads the files from the page cache. Chromium fetches them from a local server. Memory is the resident set size (RSS) of the whole Node.js process or the largest Chromium renderer. Only Node.js reports peak RSS. All memory figures use decimal MB.", "",
      "| | Node.js, Blood port | Node.js, lingua-rs | Chromium, Blood port | Chromium, lingua-rs |", "|---|--:|--:|--:|--:|"]
for label, key in [("Loading the module and models (ms)", "load_ms"), ("Building the detector (ms)", "build_ms"), ("First call (ms)", "first_ms"), ("RSS after the run (MB)", "rss_mb"), ("Peak RSS (MB)", "peak_rss_mb")]:
    digits = 2 if key == "build_ms" else 0
    cells = ["—" if key == "peak_rss_mb" and e.startswith("chromium") else f"{median(e, key):.{digits}f}" for e in ("node blood", "node rust", "chromium blood", "chromium rust")]
    o.append(f"| {label} | " + " | ".join(cells) + " |")
o.append("")
latency("Native, one thread", "native", NATIVE, ALL, "Both are release builds for their compiler's default CPU. lingua-rs also gets fat LTO and a single codegen unit.")
latency("Native, all CPUs", "parallel", NATIVE, [("", "all", "high")], f"One sample is all 600 texts in one call of the parallel variant, with {machine['cpus']} threads.", 2)
latency("Native, low accuracy mode", "native", NATIVE, [("", "all", "low")], "One thread, all 600 texts.")
huge = machine["huge_pages"]
pages = {None: "", "always": "transparent huge pages on (the default on Debian)"}.get(huge, f"transparent huge pages set to `{huge}`")
o += ["## How it's measured", "",
      f"- We ran six rounds on a machine with {machine['cpu']}, {machine['cpus']} CPUs and {machine['system']}. Each run used a fresh process or browser.",
      "- The high accuracy tests used four warmup passes and four measured passes per category, giving 14,400 samples per engine and runtime. Low accuracy used two of each across all 600 texts, giving 7,200 samples per engine. The parallel tests used three warmup and eight measured passes per round, giving 48 batch timings per engine.",
      "- The harness compares the sum of top confidence values across runs and the top language per text in WebAssembly. Use `dev/parity/run.sh` to compare individual predictions and confidence values.",
      "- Other programs shared the machine and may have affected tail latencies."] + ([f"- Measured with {pages}."] if pages else []) + ["",
      "To reproduce the full comparison, run `dev/bench/setup.sh`, `python3 dev/bench/run.py` and `python3 dev/bench/report.py`.", ""]
# Keep the separate before/after study when regenerating the Rust comparison.
report = W / "BENCHMARK.md"
marker = "<!-- Paired measurements -->"
paired = ""
if report.exists():
    _, divider, rest = report.read_text().partition(marker)
    if divider:
        paired = "\n" + divider + rest
report.write_text(re.sub(r"\n{3,}", "\n\n", "\n".join(o)) + paired)

a, b = numbers("wasm", "node blood", None), numbers("wasm", "node rust", None)
row = lambda label, x, y: f"| {label} | {x} | {y} |"
ms = lambda key: [f"{median(e, key):.0f} ms" for e in ("node blood", "node rust")]
mb = lambda key: [f"{median(e, key):.0f} MB" for e in ("node blood", "node rust")]
section = [f"We compared Blood with lingua-rs 1.9.0 on 600 subject lines, tickets and emails in 12 Latin-script languages. Both engines preloaded all 76 languages in high accuracy mode. Blood used the {pack}. Times are in milliseconds per confidence call. Speedup is the ratio of the unrounded medians.", "",
           "| Runtime | Blood median | Rust median | Speedup | Blood p99 | Rust p99 |", "|---|--:|--:|--:|--:|--:|"]
for label, group, prefix in [(f"Node.js {version('node')} · WebAssembly", "wasm", "node "), (f"Chromium {version('chromium')} · WebAssembly", "wasm", "chromium "), ("Native · one thread", "native", "")]:
    blood, rust = [numbers(group, prefix + name, None) for name in ("blood", "rust")]
    speedup = rust["p50"] / blood["p50"]
    section.append(f"| {label} | {blood['p50']:.3f} | {rust['p50']:.3f} | {speedup:.1f}× | {blood['p99']:.3f} | {rust['p99']:.3f} |")
section += ["", "| Node.js | Blood port | lingua-rs (`wasm-pack`) |", "|---|--:|--:|",
            row("Average latency per text", f"{a['avg']:.3f} ms", f"{b['avg']:.3f} ms"),
            row("Loading the module and models", *ms("load_ms")), row("First call", *ms("first_ms")),
            row("Process RSS after the run", *mb("rss_mb")), row("Peak process RSS", *mb("peak_rss_mb"))]
section += ["", f"Measured on {machine['cpu']} with {machine['system']}{', ' + pages if pages else ''}. [Full results](BENCHMARK.md) include parallel and low accuracy tests, loading times and memory use."]
if "## Shared ngram index" in paired:
    section.append("\nThe [separate comparison of the two Blood packs](BENCHMARK.md#shared-ngram-index) shows how the index affects latency and memory. For small language sets such as English and German, the original pack can be faster.")
readme = (W / "README.md").read_text()
readme, n = re.subn(r"(<!-- dev/bench/report.py -->\n).*?(<!-- end -->)", lambda m: m[1] + "\n".join(section) + "\n" + m[2], readme, flags=re.S)
assert n == 1
(W / "README.md").write_text(readme)
