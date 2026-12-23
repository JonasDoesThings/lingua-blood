// Compares the port with lingua-rs' own wasm-pack build, method by method.
// LINGUA_REFERENCE points to the wasm-pack output; LINGUA_PORT to the port's folder.
import assert from "node:assert/strict";
import fs from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";
import { test } from "node:test";
const root = path.resolve(import.meta.dirname, "..");
const rust = createRequire(import.meta.url)(process.env.LINGUA_REFERENCE ?? `${root}/out/rust-wasm-node/lingua.js`);
const blood = await import(process.env.LINGUA_PORT ?? `${root}/out/blood-wasm/lingua.mjs`);
const texts = ["languages are awesome", "Guten Tag, wie geht es Ihnen?", "prologue", "", " \n", "日本語と中文", "🙂 hello 🙂 Привет, как дела?", "\ud800 lone", "groß", "İstanbul ΟΔΥΣΣΕΥΣ",
  "Parlez-vous français? Ich spreche Französisch nur ein bisschen. A little bit is better than nothing.", "x".repeat(5000), "Der schnelle braune Fuchs springt. ".repeat(300)];
const outcome = (f) => { try { return { value: f() }; } catch (e) { return { error: typeof e === "string" ? e : e.constructor.name }; } };
const sorted = (v) => [...v].sort((a, b) => a.language.localeCompare(b.language));

const setups = {
  "all languages": (B) => B.fromAllLanguages(),
  "spoken languages": (B) => B.fromAllSpokenLanguages(),
  "Arabic script": (B) => B.fromAllLanguagesWithArabicScript(),
  "Cyrillic script": (B) => B.fromAllLanguagesWithCyrillicScript(),
  "Devanagari script": (B) => B.fromAllLanguagesWithDevanagariScript(),
  "Latin script": (B) => B.fromAllLanguagesWithLatinScript(),
  without: (B) => B.fromAllLanguagesWithout("english", "GERMAN", "Klingon", 7),
  "by name": (B) => B.fromLanguages("english", "GERMAN", "Klingon", "French"),
  "one language": (B) => B.fromLanguages("German"),
  "ISO 639-1": (B) => B.fromISOCodes6391("EN", "de", "xx", "ja", "zh"),
  "ISO 639-3": (B) => B.fromISOCodes6393("ENG", "deu", "xxx", "rus"),
  "low accuracy": (B) => B.fromAllLanguages().withLowAccuracyMode(),
  "minimum distance": (B) => B.fromAllLanguages().withMinimumRelativeDistance(0.3).withPreloadedLanguageModels(),
  "a builder changes itself": (B) => { const b = B.fromAllLanguages(); b.withMinimumRelativeDistance(0.5); b.withLowAccuracyMode(); return b; },
};
for (const [name, setup] of Object.entries(setups)) {
  test(name, () => {
    const a = setup(rust.LanguageDetectorBuilder).build();
    const b = setup(blood.LanguageDetectorBuilder).build();
    for (const text of texts) {
      assert.equal(b.detectLanguageOf(text), a.detectLanguageOf(text), text.slice(0, 40));
      assert.deepEqual(b.detectMultipleLanguagesOf(text), a.detectMultipleLanguagesOf(text));
      const x = sorted(a.computeLanguageConfidenceValues(text)), y = b.computeLanguageConfidenceValues(text);
      assert.ok(y.every((v, i) => i === 0 || y[i - 1].value >= v.value));
      sorted(y).forEach((v, i) => { assert.equal(v.language, x[i].language); assert.ok(Math.abs(v.value - x[i].value) < 1e-12); });
      assert.equal(y.length, x.length);
      assert.ok(Math.abs(a.computeLanguageConfidence(text, "gErMaN") - b.computeLanguageConfidence(text, "gErMaN")) < 1e-12);
    }
    a.free(); b.free();
  });
}
// Above 64 KB the port removes repeated ngrams in chunks. No text in dev/parity is that long.
// A giant word is left to `blood test`: lingua-rs needs minutes for it.
test("texts far above 64 KB", () => {
  // The first words come only once, so the port has to keep their ngrams through all chunks.
  const long = {
    "a phrase": "Pizza quizzes! " + "languages are awesome. ".repeat(20000),
    "a phrase with letters far apart": "Pizza quizzes! " + "languages are awesome 𐐨𐐩𐐪. ".repeat(15000),
    "different texts": JSON.parse(fs.readFileSync(`${root}/dev/bench/texts/all.json`, "utf8")).join(" ").repeat(2),
  };
  for (const [name, text] of Object.entries(long)) {
    assert.ok(Buffer.byteLength(text) > 6 * 65536, name);
    for (const setup of [setups["all languages"], setups["low accuracy"]]) {
      const a = setup(rust.LanguageDetectorBuilder).build();
      const b = setup(blood.LanguageDetectorBuilder).build();
      const x = sorted(a.computeLanguageConfidenceValues(text)), y = sorted(b.computeLanguageConfidenceValues(text));
      assert.equal(b.detectLanguageOf(text), a.detectLanguageOf(text), name);
      assert.equal(y.length, x.length);
      y.forEach((v, i) => { assert.equal(v.language, x[i].language); assert.ok(Math.abs(v.value - x[i].value) < 1e-12, name); });
      // A missing ngram shows only while several languages share the confidence.
      if (name !== "different texts") assert.ok(y.filter((v) => v.value > 0.01).length > 1, name);
      a.free(); b.free();
    }
  }
});
const failures = {
  "no languages": (m) => m.LanguageDetectorBuilder.fromLanguages(),
  "unknown languages only": (m) => m.LanguageDetectorBuilder.fromLanguages("Klingon"),
  "unknown codes": (m) => m.LanguageDetectorBuilder.fromISOCodes6391("xx"),
  "distance too large": (m) => m.LanguageDetectorBuilder.fromAllLanguages().withMinimumRelativeDistance(1),
  "distance below zero": (m) => m.LanguageDetectorBuilder.fromAllLanguages().withMinimumRelativeDistance(-0.1),
  "distance NaN": (m) => m.LanguageDetectorBuilder.fromAllLanguages().withMinimumRelativeDistance(NaN),
  "unknown language": (m) => m.LanguageDetectorBuilder.fromAllLanguages().build().computeLanguageConfidence("text", "Klingon"),
};
test("disposing a builder leaves its copies and detectors usable", () => {
  for (const { LanguageDetectorBuilder } of [rust, blood]) {
    const builder = LanguageDetectorBuilder.fromLanguages("German", "English");
    const copy = builder.withMinimumRelativeDistance(0.1);
    const detector = builder.build();
    builder.free();
    assert.throws(() => builder.build());
    assert.throws(() => builder.withPreloadedLanguageModels());
    const other = copy.build();
    if (Symbol.dispose) copy[Symbol.dispose]();
    else copy.free();
    assert.throws(() => copy.build());
    for (const d of [detector, other]) {
      assert.equal(d.detectLanguageOf("Guten Morgen zusammen"), "German");
      d.free();
    }
  }
});
test("errors match", () => {
  for (const [name, f] of Object.entries(failures)) {
    const a = outcome(() => f(rust)), b = outcome(() => f(blood));
    assert.ok(a.error, name);
    assert.deepEqual(b, a, name);
  }
});
test("many detectors and long texts grow memory safely", () => {
  const made = Array.from({ length: 200 }, () => blood.LanguageDetectorBuilder.fromLanguages("English", "German").build());
  const long = "Das ist ein langer Text. This is a long text. ".repeat(4000);
  for (const d of made) assert.equal(d.detectLanguageOf("Guten Morgen zusammen"), "German");
  const reference = rust.LanguageDetectorBuilder.fromLanguages("English", "German").build();
  for (const text of [long, "Hallo zusammen, wie geht es euch? ".repeat(3) + "Thank you very much for your help, see you tomorrow. ".repeat(3)]) {
    assert.deepEqual(made[0].detectMultipleLanguagesOf(text), reference.detectMultipleLanguagesOf(text));
  }
  made.forEach((d) => d.free());
  assert.throws(() => made[0].detectLanguageOf("x"), /freed/);
});
