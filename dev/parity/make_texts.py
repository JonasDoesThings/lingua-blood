"""Creates out/texts/ from lingua-rs' accuracy test data, the same on every run. Needs dev/bench/setup.sh.

  edge   hand-picked: empty, one letter, odd case mappings, around 120 characters, mixed scripts
  small  10 random lines from each test data file
  full   every line of the test data (14 MB)
  mini   edge and a sixth of small
  mixed  2 to 4 lines from different languages, joined
  fuzz   random characters, scripts and shuffled words
  wasm   the benchmark texts and a third of small
"""
import json, pathlib, random
root = pathlib.Path(__file__).resolve().parents[2]
out_dir = root / "out/texts"
out_dir.mkdir(exist_ok=True)

def save(name, texts):
    (out_dir / f"{name}.json").write_text(json.dumps(texts, ensure_ascii=False), encoding="utf8")
    print(f"{name:5} {len(texts)} texts")

edge=["", " ", "\n\t ", "!", "123", "1234 567", "?!.,", "a", "ß", "İ", "İstanbul", "ΑΣ", "ΟΔΥΣΣΕΥΣ ΣΑΣ", "Σ", "aΣ.b", "Ǆ", "ﬁ", "groß", "mein Haus ist groß",
"Parlez-vous français? Ich spreche Französisch nur ein bisschen. A little bit is better than nothing.",
"prologue", "ab", "abc", "日本語", "中文字", "上海大学是一个好大学", "かな", "カタカナ", "한국어", "ไทย", "עברית", "العربية", "aaaa aaaa", "x"*119, "x"*120, "x"*121,
"hello world "*9, "hello world "*10, "hello world "*11, "a1b2c3", "don't", "e-mail", "http://example.com/abc?x=1", "user@example.com", "🙂🙂", "hello 🙂 world", "\u200b", "a\u0301b", "ı", "Iı", "Å", "ﬀ", "Ω", "K", "ẞ",
"This is English. これは日本語です。 Это русский.", "Hello. 你好. Bonjour.", "\ufeffhello", "\u00a0hello\u00a0", "\x00", "abc\x00def", "Ünïcödé", "ქართული", "ᲥᲐᲠᲗᲣᲚᲘ", "Հայերեն", "ਪੰਜਾਬੀ", "ગુજરાતી", "தமிழ்", "తెలుగు", "বাংলা", "हिन्दी मराठी"]
save("edge", edge)

random.seed(7)
small, full = [], []
for language in sorted((root / "out/lingua-rs/language-models").iterdir()):
    for kind in ("sentences", "single-words", "word-pairs"):
        path = language / f"testdata/{kind}.txt"
        if not path.exists(): continue
        lines = [l for l in path.read_text(encoding="utf8").split("\n") if l.strip()]
        full += lines
        small += random.sample(lines, min(10, len(lines)))
save("small", small)
save("full", full)
save("mini", edge + small[::6])
save("wasm", json.loads((root / "dev/bench/texts/all.json").read_text(encoding="utf8")) + small[::3])

random.seed(3)
save("mixed", [random.choice([" ", "\n", ". ", "? "]).join(random.sample(small, random.randint(2, 4))) for _ in range(600)])

random.seed(11)
R = json.loads((root / "dev/gen/tables.json").read_text())["ranges"]
P={k:[c for a,b in v for c in range(a,b+1) if not 0xD800<=c<=0xDFFF] for k,v in R.items()}
seps=[" "," "," ","\n","\t","-","'",".",",","!","? ","\u00a0","\u2003","1","22","٣","。","\u200d","\u0301","\"","_","İ","Σ","ς"]
out=[]
for i in range(6000):
    k=i%4; s=""
    if k==0:   # any scalars at all
        while len(s)<random.randint(1,30):
            c=random.randrange(0x110000)
            if not 0xD800<=c<=0xDFFF: s+=chr(c)
    elif k==1: # letters from scripts, mixed with separators
        ks=random.sample([x for x in P if x[:3] in("cs_","re_")],random.randint(1,4))
        for _ in range(random.randint(1,40)): s+=chr(random.choice(P[random.choice(ks)])) if random.random()<.8 else random.choice(seps)
    elif k==2: # real words shuffled, random case, stray separators
        w=(random.choice(small)+" "+random.choice(small)).split(); random.shuffle(w)
        for x in w[:random.randint(1,25)]: s+=random.choice([x,x.upper(),x.title(),x[::-1]])+random.choice(seps)
    else:      # around the 120 character limit
        t=" ".join(random.sample(small,4)); a=random.randrange(max(1,len(t)-130)); s=t[a:a+random.randint(115,124)]
    out.append(s)
save("fuzz", out)
