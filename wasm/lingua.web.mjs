// Language detection for browsers: the Blood port of lingua-rs, used like `wasm-pack --target web`:
//
//   import init, { LanguageDetectorBuilder } from "./lingua.web.mjs";
//   await init();
//   const detector = LanguageDetectorBuilder.fromAllLanguages().build();
import { attach } from "./lingua-core.mjs";

export let LanguageDetectorBuilder;
export let LanguageDetector;
let started;

/** Fetches the module and the models (290 MB) once; more calls return the same promise. */
export default function init({ wasm = new URL("./lingua.wasm", import.meta.url), models = new URL("./models.bin", import.meta.url) } = {}) {
  started ??= load(wasm, models).catch((error) => {
    started = undefined; // so that a failed download can be tried again
    throw error;
  });
  return started;
}

async function get(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url}: HTTP ${response.status}`);
  return response;
}

async function load(wasmUrl, modelsUrl) {
  const pack = get(modelsUrl);
  pack.catch(() => {}); // reported by the `await` below, even if the module fails first
  const { instance } = await WebAssembly.instantiateStreaming(get(wasmUrl), {});
  const lingua = attach(instance);
  const models = await receive(lingua, await pack);
  ({ LanguageDetectorBuilder, LanguageDetector } = lingua.connect(models, (bytes) => crypto.getRandomValues(bytes)));
}

/** Streams the pack straight into linear memory when its size is known, so it's never held twice. */
async function receive(lingua, response) {
  const size = response.headers.has("content-encoding") ? 0 : Number(response.headers.get("content-length"));
  if (!size) {
    const pack = new Uint8Array(await response.arrayBuffer());
    const at = lingua.alloc(pack.length);
    lingua.memory().set(pack, at);
    return { at, size: pack.length };
  }
  const at = lingua.alloc(size);
  let done = 0;
  for (const reader = response.body.getReader(); ; ) {
    const { value, done: isOver } = await reader.read();
    if (isOver) break;
    if (done + value.length > size) throw new Error("the model pack is longer than announced");
    lingua.memory().set(value, at + done);
    done += value.length;
  }
  if (done !== size) throw new Error("the model pack ended early");
  return { at, size };
}
