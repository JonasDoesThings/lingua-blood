// Language detection for Node.js: the Blood port of lingua-rs, with the API of its wasm-pack build.
//
// Importing this module compiles `lingua.wasm` and reads `models.bin` into WebAssembly memory,
// synchronously, as `require("./pkg/lingua.js")` does. LINGUA_MODELS overrides the models' path.
import fs from "node:fs";
import { randomFillSync } from "node:crypto";
import { fileURLToPath } from "node:url";
import { attach } from "./lingua-core.mjs";

const module = new WebAssembly.Module(fs.readFileSync(new URL("./lingua.wasm", import.meta.url)));
const lingua = attach(new WebAssembly.Instance(module, {}));

function readModels(path) {
  const fd = fs.openSync(path, "r");
  try {
    const { size } = fs.fstatSync(fd);
    const at = lingua.alloc(size);
    for (let done = 0; done < size; ) {
      const n = fs.readSync(fd, lingua.memory(), at + done, Math.min(size - done, 1 << 30), done);
      if (n === 0) throw new Error(`${path} ended early`);
      done += n;
    }
    return { at, size };
  } finally {
    fs.closeSync(fd);
  }
}

const models = readModels(process.env.LINGUA_MODELS ?? fileURLToPath(new URL("./models.bin", import.meta.url)));
export const { LanguageDetectorBuilder, LanguageDetector } = lingua.connect(models, randomFillSync);
