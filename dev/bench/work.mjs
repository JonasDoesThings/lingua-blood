// What Node.js and the browser page both run, on lingua-rs' wasm-pack build and on the port alike.

function builder(LanguageDetectorBuilder, mode, languages = "all") {
  const b = languages === "all" ? LanguageDetectorBuilder.fromAllLanguages() : LanguageDetectorBuilder.fromLanguages(...languages.split(","));
  return mode === "low" ? b.withLowAccuracyMode() : b;
}

/** Times computeLanguageConfidenceValues() per call: string in, array of { language, value } out, then the top entry. */
export function bench(LanguageDetectorBuilder, texts, mode, warmup, passes) {
  const t0 = performance.now();
  const detector = builder(LanguageDetectorBuilder, mode).withPreloadedLanguageModels().build();
  const t1 = performance.now();
  detector.computeLanguageConfidenceValues(texts[0]);
  const t2 = performance.now();
  const samples = new Float64Array(passes * texts.length);
  const tops = [];
  let n = 0, sink = 0;
  for (let pass = 0; pass < warmup + passes; pass++) {
    for (const text of texts) {
      const start = performance.now();
      const top = detector.computeLanguageConfidenceValues(text)[0];
      const end = performance.now();
      sink += top.value;
      if (pass === 0) tops.push(top.language);
      if (pass >= warmup) samples[n++] = Math.round((end - start) * 1e6);
    }
  }
  return { build_ms: t1 - t0, first_ms: t2 - t1, sink, tops, samples: [...samples] };
}

/** Every answer as one JSON line per text, for dev/parity/compare.py. */
export function golden(LanguageDetectorBuilder, texts, mode, languages, distance) {
  let b = builder(LanguageDetectorBuilder, mode, languages);
  if (distance) b = b.withMinimumRelativeDistance(Number(distance));
  const detector = b.build();
  return texts.map((text) => JSON.stringify({
    cv: detector.computeLanguageConfidenceValues(text).map((v) => [v.language, v.value]),
    one: detector.detectLanguageOf(text) ?? null,
    multi: detector.detectMultipleLanguagesOf(text).map((r) => [r.startIndex, r.endIndex, r.wordCount, r.language]),
  }));
}
