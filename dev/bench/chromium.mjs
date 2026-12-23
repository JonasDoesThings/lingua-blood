// chromium.mjs <blood|rust> <texts.json> <out.json> <high|low> <warmup passes> <passes>
// chromium.mjs <blood|rust> <texts.json> <out.jsonl> <high|low> golden [languages|all] [minimum distance]
// Like node.mjs, in a page of a freshly started Chromium.
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import http from "node:http";
import { createRequire } from "node:module";
import path from "node:path";

const root = path.resolve(import.meta.dirname, "../..");
const { chromium } = createRequire(import.meta.url)("../../out/tools/playwright/node_modules/playwright-core");
const [engine, input, output, mode, ...rest] = process.argv.slice(2);
const texts = JSON.parse(fs.readFileSync(input, "utf8"));

const TYPES = { ".mjs": "text/javascript", ".js": "text/javascript", ".wasm": "application/wasm", ".bin": "application/octet-stream" };
const files = http.createServer((request, response) => {
  // Cross-origin isolation gives performance.now() steps of 5 µs instead of 100 µs.
  const headers = { "Cross-Origin-Opener-Policy": "same-origin", "Cross-Origin-Embedder-Policy": "require-corp", "Cache-Control": "no-store" };
  const pathname = path.normalize(new URL(request.url, "http://localhost").pathname);
  if (pathname === "/") {
    response.writeHead(200, { ...headers, "Content-Type": "text/html" }).end('<!doctype html><meta charset="utf-8"><script type="module" src="/dev/bench/chromium-page.mjs"></script>');
    return;
  }
  const file = path.join(root, pathname);
  if (!/^\/(dev\/bench|out)\//.test(pathname) || !fs.existsSync(file)) {
    response.writeHead(404, headers).end();
    return;
  }
  response.writeHead(200, { ...headers, "Content-Type": TYPES[path.extname(file)] ?? "text/plain", "Content-Length": fs.statSync(file).size });
  fs.createReadStream(file, { highWaterMark: 1 << 20 }).pipe(response);
});
await new Promise((done) => files.listen(0, "127.0.0.1", done));

/** Resident memory in MB of the browser's largest renderer process: the one that runs the page. */
function rendererMemory(browserPid) {
  const processes = execFileSync("ps", ["-axo", "pid=,ppid=,rss=,command="], { encoding: "utf8", maxBuffer: 1 << 26 }).trim().split("\n").map((line) => {
    const [pid, parent, rss, ...command] = line.trim().split(/\s+/);
    return { pid: Number(pid), parent: Number(parent), rss: Number(rss), command };
  });
  const parents = new Map(processes.map((p) => [p.pid, p.parent]));
  const isOurs = (pid) => { for (; pid > 1; pid = parents.get(pid) ?? 0) if (pid === browserPid) return true; return false; };
  return Math.max(...processes.filter((p) => p.command.includes("--type=renderer") && isOurs(p.pid)).map((p) => p.rss)) * 1024 / 1e6;
}

const server = await chromium.launchServer({ headless: true });
try {
  const browser = await chromium.connect(server.wsEndpoint());
  const page = await browser.newPage();
  page.on("pageerror", (e) => console.error("page error:", e.message));
  page.on("crash", () => { console.error("the page crashed"); process.exit(1); });
  page.setDefaultTimeout(0);
  await page.goto(`http://127.0.0.1:${files.address().port}/`);
  await page.waitForFunction(() => window.golden);
  const load_ms = await page.evaluate((name) => window.start(name), engine);
  if (rest[0] === "golden") {
    const lines = [];
    for (let i = 0; i < texts.length; i += 100) lines.push(...await page.evaluate((a) => window.golden(...a), [texts.slice(i, i + 100), mode, ...rest.slice(1)]));
    fs.writeFileSync(output, lines.join("\n") + "\n");
  } else {
    if (!await page.evaluate(() => window.crossOriginIsolated)) throw new Error("the page isn't isolated, so its clock is too coarse");
    const result = await page.evaluate((a) => window.bench(...a), [texts, mode, Number(rest[0]), Number(rest[1])]);
    fs.writeFileSync(output, JSON.stringify({ version: browser.version(), load_ms, rss_mb: rendererMemory(server.process().pid), ...result }));
  }
} finally {
  await server.close();
  files.close();
}
