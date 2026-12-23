// node.mjs <blood|rust> <texts.json> <out.json> <high|low> <warmup passes> <passes>
// node.mjs <blood|rust> <texts.json> <out.jsonl> <high|low> golden [languages|all] [minimum distance]
import fs from "node:fs";
import { createRequire } from "node:module";
import { bench, golden } from "./work.mjs";

const ENGINES = {
  blood: () => import("../../out/blood-wasm/lingua.mjs"),
  rust: () => createRequire(import.meta.url)("../../out/rust-wasm-node/lingua.js"),
};
const [engine, input, output, mode, ...rest] = process.argv.slice(2);
const texts = JSON.parse(fs.readFileSync(input, "utf8"));
const start = performance.now();
const { LanguageDetectorBuilder } = await ENGINES[engine]();
const load_ms = performance.now() - start;
if (rest[0] === "golden") {
  fs.writeFileSync(output, golden(LanguageDetectorBuilder, texts, mode, ...rest.slice(1)).join("\n") + "\n");
} else {
  const result = bench(LanguageDetectorBuilder, texts, mode, Number(rest[0]), Number(rest[1]));
  fs.writeFileSync(output, JSON.stringify({ version: process.version, load_ms, ...result, rss_mb: process.memoryUsage().rss / 1e6, peak_rss_mb: process.resourceUsage().maxRSS * 1024 / 1e6 }));
}
