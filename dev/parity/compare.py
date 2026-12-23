"""compare.py <texts.json> <rust.jsonl> <blood.jsonl>: strict comparison of two golden files."""
import json, sys
texts = json.load(open(sys.argv[1]))
n = bad_one = bad_multi = bad_order = bad_cv = 0
worst_abs = worst_rel = 0.0; shown = 0
with open(sys.argv[2]) as fa, open(sys.argv[3]) as fb:
    la, lb = fa.read().split("\n")[:-1], fb.read().split("\n")[:-1]
assert len(la) == len(lb) == len(texts), (len(la), len(lb), len(texts))
for t, x, y in zip(texts, la, lb):
    n += 1
    a, b = json.loads(x), json.loads(y)
    why = []
    if a["one"] != b["one"]: bad_one += 1; why.append(f"one {a['one']} {b['one']}")
    if a["multi"] != b["multi"]: bad_multi += 1; why.append(f"multi {a['multi']} {b['multi']}")
    va, vb = dict(map(tuple, a["cv"])), dict(map(tuple, b["cv"]))
    if va.keys() != vb.keys(): bad_cv += 1; why.append(f"keys {len(va)} {len(vb)}")
    else:
        d = max((abs(va[k] - vb[k]) for k in va), default=0.0)
        r = max((abs(va[k] - vb[k]) / max(abs(va[k]), 1e-300) for k in va if va[k] != vb[k]), default=0.0)
        worst_abs = max(worst_abs, d); worst_rel = max(worst_rel, r)
        if d > 1e-12: bad_cv += 1; why.append(f"cv {d}")
        # Rank order must agree wherever neighbouring values really differ.
        if any(p[0] != q[0] and abs(va[p[0]] - va[q[0]]) > 1e-12 for p, q in zip(a["cv"], b["cv"])): bad_order += 1; why.append("order")
        if any(b["cv"][i][1] < b["cv"][i + 1][1] for i in range(len(b["cv"]) - 1)): bad_order += 1; why.append("unsorted")
    if why and shown < 12: shown += 1; print(repr(t[:90]), "|", "; ".join(why)[:300])
print(f"{n} texts: language mismatches {bad_one}, multi {bad_multi}, order {bad_order}, confidence > 1e-12 {bad_cv}; worst diff abs {worst_abs:.2e} rel {worst_rel:.2e}")
sys.exit(1 if bad_one or bad_multi or bad_order or bad_cv else 0)
