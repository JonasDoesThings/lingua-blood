"""Runs all benchmarks after dev/bench/setup.sh and writes out/results.json. report.py turns it into BENCHMARK.md.

Six rounds. In each, every engine runs once per input, in a fresh process. Warmup passes aren't recorded.
"""
import json, os, pathlib, platform, re, subprocess
W = pathlib.Path(__file__).resolve().parents[2]
OUT = "out/bench.json"

# group: engines, then (texts, mode, warmup passes, measured passes)
WASM = {"node blood": ["node", "dev/bench/node.mjs", "blood"], "node rust": ["node", "dev/bench/node.mjs", "rust"],
        "chromium blood": ["node", "dev/bench/chromium.mjs", "blood"], "chromium rust": ["node", "dev/bench/chromium.mjs", "rust"]}
NATIVE = {"blood": ["out/lingua-cli", "bench", "out/indexed.bin"], "rust": ["out/target/release/bench"]}
PLAN = {"wasm": (WASM, [], [("subject", "high", 4, 4), ("ticket", "high", 4, 4), ("email", "high", 4, 4)]),
        "native": (NATIVE, ["single"], [("subject", "high", 4, 4), ("ticket", "high", 4, 4), ("email", "high", 4, 4), ("all", "low", 2, 2)]),
        "parallel": (NATIVE, ["parallel"], [("all", "high", 3, 8)])}

runs = []
for group, (engines, kind, inputs) in PLAN.items():
    for r in range(6):
        for texts, mode, warmup, passes in inputs:
            for engine, command in engines.items():
                subprocess.run([*command, f"dev/bench/texts/{texts}.json", OUT, mode, *kind, str(warmup), str(passes)], cwd=W, check=True)
                run = dict(group=group, engine=engine, texts=texts, mode=mode, round=r) | json.load(open(W / OUT))
                runs.append(run)
                s = sorted(run["samples"])
                print(f"{group:9}{r} {mode:5}{texts:8}{engine:15} p50 {s[len(s) // 2] / 1e6:8.3f} ms  avg {sum(s) / len(s) / 1e6:8.3f}  p99 {s[int(len(s) * .99)] / 1e6:8.3f}", flush=True)

if platform.system() == "Darwin":
    cpu = subprocess.check_output(["sysctl", "-n", "machdep.cpu.brand_string"], text=True).strip()
    system, huge_pages = f"macOS {platform.mac_ver()[0]}", None
else:
    cpu = next(l.split(":")[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name"))
    system, huge_pages = f"Linux {platform.release()}", re.search(r"\[(\w+)\]", open("/sys/kernel/mm/transparent_hugepage/enabled").read())[1]
machine = dict(cpu=cpu, cpus=os.cpu_count(), system=system, huge_pages=huge_pages)
json.dump(dict(machine=machine, runs=runs, pack="shared index"), open(W / "out/results.json", "w"))
