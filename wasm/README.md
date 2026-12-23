# lingua-blood

Language detection for 76 languages, for Node.js and browsers. It works offline and suits short text and mixed-language text.

This is a WebAssembly port of [lingua-rs](https://github.com/pemistahl/lingua-rs) 1.9.0 with the same JavaScript API as its `wasm-pack` build. All models are included, so the package takes up about 266 MB on disk. The [benchmarks](https://github.com/JonasDoesThings/lingua-blood/blob/main/BENCHMARK.md) compare both.

```sh
npm install @jonasdoesthings/lingua-blood@rc
```

## Node.js

```js
import { LanguageDetectorBuilder } from "@jonasdoesthings/lingua-blood";
// or: const { LanguageDetectorBuilder } = require("@jonasdoesthings/lingua-blood");

const detector = LanguageDetectorBuilder.fromAllLanguages().build();
detector.detectLanguageOf("languages are awesome"); // "English"
detector.computeLanguageConfidenceValues("languages are awesome"); // [{ language: "English", value: 0.448… }, …]
detector.detectMultipleLanguagesOf("Parlez-vous français? Ich spreche nur ein bisschen."); // [{ startIndex, endIndex, wordCount, language }, …]
```

Importing reads the models synchronously. Each worker thread that imports the package holds its own copy. Set `LINGUA_MODELS` to load the models from another path.

## Browsers

```js
import init, { LanguageDetectorBuilder } from "@jonasdoesthings/lingua-blood/web";

await init(); // or init({ wasm: url, models: url })
const detector = LanguageDetectorBuilder.fromAllLanguages().build();
```

This downloads 266 MB of models. Detection blocks the thread it runs on, so a web worker is the better place for it. Serve `lingua.wasm` as `application/wasm`.

Bundlers such as Vite copy both files into the build. Vite's dev server also needs this in its config:

```js
optimizeDeps: { exclude: ["@jonasdoesthings/lingua-blood"] }
```

## Differences from the wasm-pack build

- `init` takes `{ wasm, models }` instead of `{ module_or_path }`, and there is no `initSync`.
- Tied languages come back in a fixed order, and confidence values don't vary in their last digits between runs.

## License

Apache License 2.0, like lingua-rs by Peter M. Stahl, from which the logic, tables and models come. The model reader follows the [fst](https://github.com/BurntSushi/fst) crate by Andrew Gallant (MIT or Unlicense).
