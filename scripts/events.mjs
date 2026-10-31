#!/usr/bin/env node
// Check that every event of the staged composition lands on its word.
//
//   node scripts/stage.mjs <scene-dir>      # first
//   node scripts/events.mjs [--tolerance 1]  # frames; default 1
//
// Loaded with `?events`, a scene writes its event log to
// document.body.dataset.events as JSON:
//   [{ event, word, text, wordStart, t, deliberate? }]
// (see scenes/nobl-film-tutorial/analog-process, `log()`). An entry with
// `deliberate` (the reason) may sit off its word's start; it is listed, never
// failed. Exits non-zero if any other event is further off than the tolerance.
//
// Uses the headless Chrome and puppeteer-core that HyperFrames already
// installed; override with CHROME=<binary> and PUPPETEER=<dir>.

import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import { existsSync, readdirSync } from "node:fs";
import { createRequire } from "node:module";
import { extname, join, normalize } from "node:path";
import { homedir } from "node:os";
import { ROOT } from "./stage.mjs";

const tolerance = Number(process.argv[process.argv.indexOf("--tolerance") + 1]) || 1;

function findPuppeteer() {
  if (process.env.PUPPETEER) return process.env.PUPPETEER;
  const npx = join(homedir(), ".npm", "_npx");
  for (const d of existsSync(npx) ? readdirSync(npx) : []) {
    const p = join(npx, d, "node_modules", "puppeteer-core");
    if (existsSync(join(npx, d, "node_modules", "hyperframes")) && existsSync(p)) return p;
  }
  throw new Error("events: no puppeteer-core in the npx cache; run `npm run check` once, or set PUPPETEER");
}

function findChrome() {
  if (process.env.CHROME) return process.env.CHROME;
  const base = join(homedir(), ".cache", "hyperframes", "chrome", "chrome-headless-shell");
  for (const plat of existsSync(base) ? readdirSync(base).sort().reverse() : []) {
    for (const sub of readdirSync(join(base, plat))) {
      const bin = join(base, plat, sub, "chrome-headless-shell");
      if (existsSync(bin)) return bin;
    }
  }
  throw new Error("events: no HyperFrames headless Chrome; run a snapshot once, or set CHROME");
}

const TYPES = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".json": "application/json",
  ".css": "text/css", ".png": "image/png", ".jpg": "image/jpeg", ".svg": "image/svg+xml", ".wav": "audio/wav",
  ".woff2": "font/woff2", ".woff": "font/woff", ".ttf": "font/ttf" };

const server = createServer(async (req, res) => {
  const path = normalize(decodeURIComponent(new URL(req.url, "http://x").pathname)).replace(/^(\.\.[/\\])+/, "");
  try {
    const body = await readFile(join(ROOT, path === "/" ? "index.html" : path));
    res.writeHead(200, { "content-type": TYPES[extname(path)] || "application/octet-stream" });
    res.end(body);
  } catch {
    res.writeHead(404).end();
  }
});
await new Promise((ok) => server.listen(0, "127.0.0.1", ok));
const url = `http://127.0.0.1:${server.address().port}/index.html?events`;

const puppeteer = createRequire(findPuppeteer() + "/")("puppeteer-core");
const browser = await puppeteer.launch({ executablePath: findChrome(), headless: true });
let failed = false;
try {
  const page = await browser.newPage();
  const html = await readFile(join(ROOT, "index.html"), "utf8");
  const size = (k) => Number(html.match(new RegExp(`data-${k}="(\\d+)"`))?.[1]);
  const fps = Number(html.match(/data-fps="(\d+)"/)?.[1]) || 24;
  await page.setViewport({ width: size("width") || 1920, height: size("height") || 1080 });
  page.on("pageerror", (e) => { console.error("page error:", e.message); failed = true; });
  await page.goto(url, { waitUntil: "load" });
  // poll on a timer: rAF polling stalls in a background headless page
  await page.waitForFunction(() => document.body.dataset.events, { timeout: 120000, polling: 500 });
  const events = JSON.parse(await page.evaluate(() => document.body.dataset.events));
  for (const e of events) {
    const off = Math.round((e.t - e.wordStart) * fps * 100) / 100;
    const bad = !e.deliberate && Math.abs(off) > tolerance;
    if (bad) failed = true;
    const note = e.deliberate ? `  (deliberate: ${e.deliberate})` : bad ? "  <-- OFF" : "";
    console.log(`${e.t.toFixed(3).padStart(7)}s  ${String(off).padStart(6)} fr  "${e.text}"  ${e.event}${note}`);
  }
  console.log(`\n${events.length} events; ${failed ? "FAIL" : "PASS"} (tolerance ${tolerance} frame${tolerance === 1 ? "" : "s"} at ${fps} fps)`);
} finally {
  await browser.close();
  server.close();
}
process.exit(failed ? 1 : 0);
