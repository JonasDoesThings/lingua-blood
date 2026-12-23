// Runs inside the page. Both engines are loaded the way lingua-rs' readme shows: init(), then the classes.
import { bench, golden } from "./work.mjs";
const ENGINES = { blood: "/out/blood-wasm/lingua.web.mjs", rust: "/out/rust-wasm-web/lingua.js" };
let engine;
window.start = async (name) => {
  const start = performance.now();
  engine = await import(ENGINES[name]);
  await engine.default();
  return performance.now() - start;
};
window.bench = (...a) => bench(engine.LanguageDetectorBuilder, ...a);
window.golden = (...a) => golden(engine.LanguageDetectorBuilder, ...a);
