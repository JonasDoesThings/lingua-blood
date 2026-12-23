// The part of the wrapper that Node.js and browsers share. `lingua.mjs` and `lingua.web.mjs` load
// the module and the models, then call this.

const MISSING_LANGUAGE = "LanguageDetector needs at least 1 language to choose from";
const BAD_DISTANCE = "Minimum relative distance must lie in between 0.0 and 0.99";
const MAX_LANGUAGES = 76;

/**
 * Takes a fresh instance of `lingua.wasm`. Reserve room for the model pack with `alloc`, write the
 * pack to `memory()` at that address, then call `connect` for the two public classes.
 */
export function attach(instance) {
  const wasm = instance.exports;
  wasm.__wasm_call_ctors?.();

  let bytes = new Uint8Array(wasm.memory.buffer);
  let view = new DataView(wasm.memory.buffer);

  /** Memory growth detaches the old buffer, so every use after a call goes through here. */
  function refresh() {
    if (view.buffer !== wasm.memory.buffer) {
      bytes = new Uint8Array(wasm.memory.buffer);
      view = new DataView(wasm.memory.buffer);
    }
  }

  function alloc(size) {
    const at = wasm.blood_alloc(size, 16) >>> 0;
    if (at === 0) throw new Error(`out of WebAssembly memory (${size} bytes)`);
    refresh();
    return at;
  }

  /** A region of linear memory that is reused and only ever grows. */
  class Scratch {
    at = 0;
    size = 0;
    reserve(size) {
      if (size > this.size) {
        if (this.at) wasm.blood_free(this.at, this.size);
        const next = Math.max(size, this.size * 2, 1024);
        this.at = 0;
        this.size = 0;
        this.at = alloc(next);
        this.size = next;
      }
      return this.at;
    }
  }
  const input = new Scratch();
  const output = new Scratch();

  function connect(models) {
    const error = wasm.lingua_check_models(models.at, models.size);
    if (error) throw new Error(`not a usable model pack for this version (error ${error}); create one with "lingua-cli pack"`);

    /** `[{ name, iso1, iso3, groups }]`, indexed by language number. */
    const languages = (() => {
      const at = output.reserve(4096);
      const length = wasm.lingua_languages(at, output.size);
      refresh();
      const text = new TextDecoder().decode(bytes.subarray(at, at + length));
      return text.trimEnd().split("\n").map((line) => {
        const [name, iso1, iso3, groups] = line.split(" ");
        return { name, iso1, iso3, groups: Number(groups) };
      });
    })();
    const names = languages.map((l) => l.name);

    const asciiLower = (s) => s.replace(/[A-Z]/g, (c) => c.toLowerCase());
    const indexBy = (key) => new Map(languages.map((l, i) => [asciiLower(l[key]), i]));
    const byName = indexBy("name");
    const byIso1 = indexBy("iso1");
    const byIso3 = indexBy("iso3");
    const everyLanguage = names.map((_, i) => i);
    const inGroup = (bit) => everyLanguage.filter((i) => (languages[i].groups >> bit) & 1);
    /** Like lingua-rs, values that name no language are skipped. */
    const lookUp = (table, values) =>
      values.filter((v) => typeof v === "string").map((v) => table.get(asciiLower(v))).filter((i) => i !== undefined);

    const encoder = new TextEncoder();
    let inputLength = 0;

    /** Copies `text` into linear memory as UTF-8 and returns its address; `inputLength` is its size. */
    function pass(text) {
      if (typeof text !== "string") throw new TypeError(`expected a string argument, found ${typeof text}`);
      const at = input.reserve(text.length * 3);
      refresh();
      inputLength = encoder.encodeInto(text, bytes.subarray(at, at + input.size)).written;
      return at;
    }

    const TOKEN = Symbol("internal");
    const DETECTOR_STATE_BYTES = 74;
    const registry = new FinalizationRegistry((statePtr) => wasm.blood_free(statePtr, DETECTOR_STATE_BYTES));

    /** Configures and creates a `LanguageDetector`. */
    class LanguageDetectorBuilder {
      #languages;
      #distance = 0;
      #isLowAccuracy = false;

      constructor(token, selected) {
        if (token !== TOKEN) throw new TypeError("use one of the static from… methods");
        if (selected.length === 0) throw MISSING_LANGUAGE;
        this.#languages = selected;
      }

      static fromAllLanguages() { return new LanguageDetectorBuilder(TOKEN, everyLanguage); }
      static fromAllSpokenLanguages() { return new LanguageDetectorBuilder(TOKEN, inGroup(0)); }
      static fromAllLanguagesWithArabicScript() { return new LanguageDetectorBuilder(TOKEN, inGroup(1)); }
      static fromAllLanguagesWithCyrillicScript() { return new LanguageDetectorBuilder(TOKEN, inGroup(2)); }
      static fromAllLanguagesWithDevanagariScript() { return new LanguageDetectorBuilder(TOKEN, inGroup(3)); }
      static fromAllLanguagesWithLatinScript() { return new LanguageDetectorBuilder(TOKEN, inGroup(4)); }
      static fromAllLanguagesWithout(...languages) {
        const without = new Set(lookUp(byName, languages));
        return new LanguageDetectorBuilder(TOKEN, everyLanguage.filter((i) => !without.has(i)));
      }
      static fromLanguages(...languages) { return new LanguageDetectorBuilder(TOKEN, lookUp(byName, languages)); }
      static fromISOCodes6391(...isoCodes) { return new LanguageDetectorBuilder(TOKEN, lookUp(byIso1, isoCodes)); }
      static fromISOCodes6393(...isoCodes) { return new LanguageDetectorBuilder(TOKEN, lookUp(byIso3, isoCodes)); }

      get #liveLanguages() {
        if (!this.#languages) throw new Error("this builder has been freed");
        return this.#languages;
      }

      free() {
        this.#languages = undefined;
      }

      // lingua-rs changes the builder itself and returns a copy of it.
      #copy() {
        const copy = new LanguageDetectorBuilder(TOKEN, this.#liveLanguages);
        copy.#distance = this.#distance;
        copy.#isLowAccuracy = this.#isLowAccuracy;
        return copy;
      }

      withMinimumRelativeDistance(distance) {
        if (!(distance >= 0 && distance <= 0.99)) throw BAD_DISTANCE;
        this.#distance = distance;
        return this.#copy();
      }

      /** Does nothing extra here: every model is in memory already. */
      withPreloadedLanguageModels() { return this.#copy(); }

      withLowAccuracyMode() {
        this.#isLowAccuracy = true;
        return this.#copy();
      }

      build() {
        let lo = 0n;
        let hi = 0n;
        for (const i of this.#liveLanguages) {
          if (i < 64) lo |= 1n << BigInt(i);
          else hi |= 1n << BigInt(i - 64);
        }
        const statePtr = alloc(DETECTOR_STATE_BYTES);
        const ok = wasm.lingua_detector_new(models.at, models.size, lo, hi, this.#distance, this.#isLowAccuracy ? 1 : 0, statePtr, DETECTOR_STATE_BYTES);
        if (ok === 0) {
          wasm.blood_free(statePtr, DETECTOR_STATE_BYTES);
          throw new Error("the detector could not be built");
        }
        return new LanguageDetector(TOKEN, statePtr);
      }
    }

    /** Detects the language of text. */
    class LanguageDetector {
      #statePtr;

      constructor(token, statePtr) {
        if (token !== TOKEN) throw new TypeError("use LanguageDetectorBuilder to create a detector");
        this.#statePtr = statePtr;
        registry.register(this, statePtr, this);
      }

      get #live() {
        if (this.#statePtr === 0) throw new Error("this detector has been freed");
        return this.#statePtr;
      }

      /** Releases the detector's memory now instead of when it is garbage-collected. */
      free() {
        if (this.#statePtr === 0) return;
        registry.unregister(this);
        wasm.blood_free(this.#statePtr, DETECTOR_STATE_BYTES);
        this.#statePtr = 0;
      }

      /** The most likely language, or `undefined` when it can't be told reliably. */
      detectLanguageOf(text) {
        const at = pass(text);
        const found = wasm.lingua_detect(this.#live, DETECTOR_STATE_BYTES, models.at, models.size, at, inputLength);
        return found < 0 ? undefined : names[found];
      }

      /** Splits mixed-language text into sections: `[{ startIndex, endIndex, wordCount, language }]`. */
      detectMultipleLanguagesOf(text) {
        const at = pass(text);
        const to = output.reserve((inputLength + 1) * 16);
        const count = wasm.lingua_detect_multiple(this.#live, DETECTOR_STATE_BYTES, models.at, models.size, at, inputLength, to, output.size);
        refresh();
        const sections = new Array(count);
        for (let i = 0, p = to; i < count; i++, p += 16) {
          sections[i] = {
            startIndex: view.getUint32(p, true),
            endIndex: view.getUint32(p + 4, true),
            wordCount: view.getUint32(p + 8, true),
            language: names[view.getUint32(p + 12, true)],
          };
        }
        return sections;
      }

      /** Every language with its confidence, highest first: `[{ language, value }]`. */
      computeLanguageConfidenceValues(text) {
        const at = pass(text);
        const to = output.reserve(MAX_LANGUAGES * 9);
        const count = wasm.lingua_confidence_values(this.#live, DETECTOR_STATE_BYTES, models.at, models.size, at, inputLength, to, output.size);
        refresh();
        const values = new Array(count);
        for (let i = 0; i < count; i++) {
          values[i] = { language: names[bytes[to + MAX_LANGUAGES * 8 + i]], value: view.getFloat64(to + i * 8, true) };
        }
        return values;
      }

      /** The confidence for one language, 0 when the detector wasn't built with it. */
      computeLanguageConfidence(text, language) {
        const index = byName.get(asciiLower(language));
        if (index === undefined) throw `Language '${language}' is not supported`;
        const at = pass(text);
        return wasm.lingua_confidence_of(this.#live, DETECTOR_STATE_BYTES, models.at, models.size, at, inputLength, index);
      }
    }
    if (Symbol.dispose) {
      LanguageDetectorBuilder.prototype[Symbol.dispose] = LanguageDetectorBuilder.prototype.free;
      LanguageDetector.prototype[Symbol.dispose] = LanguageDetector.prototype.free;
    }

    return { LanguageDetectorBuilder, LanguageDetector };
  }

  return { alloc, connect, memory: () => (refresh(), bytes) };
}
