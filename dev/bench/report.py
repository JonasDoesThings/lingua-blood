"""Writes BENCHMARK.md and the results in README.md from out/results.json, after checking the runs."""
import json, pathlib, re, statistics as st
W = pathlib.Path(__file__).resolve().parents[2]
data = json.load(open(W / "out/results.json")); machine, runs = data["machine"], data["runs"]
KINDS = {"subject": "Subject lines", "ticket": "Tickets", "email": "Emails"}

for r in runs:  # every engine must have found the same languages with the same confidence
    first = next(x for x in runs if (x["group"], x["texts"], x["mode"]) == (r["group"], r["texts"], r["mode"]))
    assert r.get("tops") == first.get("tops") and abs(r["sink"] / first["sink"] - 1) < 1e-9, (r["engine"], r["texts"])
wasm = [r for r in runs if r["group"] == "wasm"]

def numbers(group, engine, texts, mode="high"):
    """p50, avg and p99 in ms over all samples. texts=None pools the three kinds with equal weight."""
    rs = [r for r in runs if (r["group"], r["engine"], r["mode"]) == (group, engine, mode) and r["texts"] in ([texts] if texts else KINDS)]
    n = min(len(r["samples"]) for r in rs)
    s = sorted(x / 1e6 for r in rs for x in r["samples"][:n])
    return dict(n=len(s), p50=s[len(s) // 2], avg=sum(s) / len(s), p99=s[int(len(s) * .99)])
def median(engine, key): return st.median(r[key] for r in wasm if r["engine"] == engine)

o = []
def table(head, rows): o.extend(["", "| " + " | ".join(head) + " |", "|---" * (len(head) - 3) + "|--:" * 3 + "|"] + ["| " + " | ".join(r) + " |" for r in rows] + [""])
def latency(title, group, engines, inputs, text, digits=2):
    o.extend([f"## {title}", "", text])
    rows = [(label, name, numbers(group, e, t, mode)) for label, t, mode in inputs for name, e in engines]
    several = len(inputs) > 1
    table((["Texts"] if several else []) + ["Engine", "p50", "avg", "p99"], [([l] if several else []) + [name] + [f"{v[k]:.{digits}f}" for k in ("p50", "avg", "p99")] for l, name, v in rows])

ALL = [("All three kinds", None, "high")] + [(l, t, "high") for t, l in KINDS.items()]
NATIVE = [("Blood port", "blood"), ("lingua-rs", "rust")]
version = lambda place: next(r["version"] for r in wasm if r["engine"].startswith(place)).lstrip("v")
o += ["# Benchmarks", "",
      "The Blood port against lingua-rs 1.9.0. Both detect among all 76 languages in high accuracy mode, with the models preloaded.",
      "The input is 600 made-up texts in 12 languages: 200 subject lines, 200 tickets and 200 emails ([dev/bench/texts](dev/bench/texts)).",
      "Both engines gave the same answers in every run.", "",
      "One sample is one call of `computeLanguageConfidenceValues` (natively `compute_language_confidence_values`). Times are in milliseconds.", ""]
latency("WebAssembly in Node.js", "wasm", [("Blood port", "node blood"), ("lingua-rs", "node rust")], ALL, f"Node.js {version('node')}. lingua-rs is built with `wasm-pack build --target nodejs`.")
latency("WebAssembly in the browser", "wasm", [("Blood port", "chromium blood"), ("lingua-rs", "chromium rust")], ALL, f"Chromium {version('chromium')}, headless, driven by Playwright. lingua-rs is built with `wasm-pack build --target web`.")
o += ["## Loading and memory in WebAssembly", "", "Medians over all runs. Node.js reads the files from the page cache, Chromium gets them from a server on the same machine.",
      "Memory is that of the Node.js process, or of the process that runs the page.", "",
      "| | Node.js, Blood port | Node.js, lingua-rs | Chromium, Blood port | Chromium, lingua-rs |", "|---|--:|--:|--:|--:|"]
for label, key in [("Loading the module and the models (ms)", "load_ms"), ("Building the detector (ms)", "build_ms"), ("First call (ms)", "first_ms"), ("Memory after the run (MB)", "rss_mb")]:
    o.append(f"| {label} | " + " | ".join(f"{median(e, key):.0f}" for e in ("node blood", "node rust", "chromium blood", "chromium rust")) + " |")
o.append("")
latency("Native, one thread", "native", NATIVE, ALL, "Both are release builds for their compiler's default CPU. lingua-rs also gets fat LTO and a single codegen unit.")
latency("Native, all CPUs", "parallel", NATIVE, [("", "all", "high")], f"One sample is all 600 texts in one call of the parallel variant, with {machine['cpus']} threads.", 0)
latency("Native, low accuracy mode", "native", NATIVE, [("", "all", "low")], "One thread, all 600 texts.")
huge = machine["huge_pages"]
pages = {None: "", "always": "transparent huge pages on (the default on Debian)"}.get(huge, f"transparent huge pages set to `{huge}`")
o += ["## How it's measured", "",
      f"- Machine: {machine['cpu']}, {machine['cpus']} CPUs, {machine['system']}.",
      "- Six rounds, each run in a fresh process or browser. Warmup passes over all texts come before the measured ones.",
      "- The machine wasn't reserved for the benchmark, so p99 also contains interruptions by other programs."] + ([f"- Measured with {pages}. Huge pages make the lookups in WebAssembly faster, for both engines."] if pages else []) + ["",
      "To run it yourself: `dev/bench/setup.sh`, `python3 dev/bench/run.py`, `python3 dev/bench/report.py`.", ""]
(W / "BENCHMARK.md").write_text(re.sub(r"\n{3,}", "\n\n", "\n".join(o)))

a, b = numbers("wasm", "node blood", None), numbers("wasm", "node rust", None)
row = lambda label, x, y: f"| {label} | {x} | {y} |"
ms = lambda key: [f"{median(e, key):.0f} ms" for e in ("node blood", "node rust")]
mb = lambda key: [f"{median(e, key):.0f} MB" for e in ("node blood", "node rust")]
section = [f"WebAssembly in Node.js {version('node')}, with all 76 languages and 600 support tickets, emails and subject lines:", "",
           "| | Blood port | lingua-rs (`wasm-pack`) |", "|---|--:|--:|"]
section += [row(f"Latency per text, {k}", f"{a[k]:.{d}f} ms", f"{b[k]:.{d}f} ms") for k, d in (("p50", 2), ("avg", 2), ("p99", 1))]
section += [row("Loading the module and the models", *ms("load_ms")), row("First call", *ms("first_ms")), row("Memory of the process", *mb("rss_mb")), row("Peak memory", *mb("peak_rss_mb"))]
section += ["", f"Measured on {machine['cpu']} with {machine['system']}{', ' + pages if pages else ''}. [BENCHMARK.md](BENCHMARK.md) has the full results, also for Chromium and native builds."]
readme = (W / "README.md").read_text()
readme, n = re.subn(r"(<!-- dev/bench/report.py -->\n).*?(<!-- end -->)", lambda m: m[1] + "\n".join(section) + "\n" + m[2], readme, flags=re.S)
assert n == 1
(W / "README.md").write_text(readme)
