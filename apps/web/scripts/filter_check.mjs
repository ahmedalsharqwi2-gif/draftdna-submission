import http from "node:http";
import { readFile } from "node:fs/promises";
import path from "node:path";
import puppeteer from "puppeteer-core";
const DIST = "/home/sandbox/draftdna/apps/web/dist";
const MIME = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".zip": "application/zip", ".png": "image/png", ".svg": "image/svg+xml" };
const srv = http.createServer(async (req, res) => {
  let u = decodeURIComponent(new URL(req.url, "http://x").pathname);
  if (u === "/" || u === "/draftdna/" || u === "/draftdna") u = "/draftdna/index.html";
  let f = path.join(DIST, u.replace(/^\/draftdna/, "") || "/index.html");
  let body; try { body = await readFile(f); } catch { body = await readFile(path.join(DIST, "index.html")); f = "index.html"; }
  res.writeHead(200, { "content-type": MIME[path.extname(f)] ?? "application/octet-stream" }); res.end(body);
});
await new Promise((r) => srv.listen(4186, r));
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox"] });
const p = await b.newPage(); await p.setViewport({ width: 390, height: 900 });
// loading state: intercept and delay the bundle to catch it
let sawLoading = false;
p.on("response", () => {});
await p.setRequestInterception(true);
p.on("request", async (req) => {
  if (/data\/.*\.json$|\.zip$/.test(req.url())) { await new Promise((r) => setTimeout(r, 1200)); }
  req.continue();
});
await p.goto("http://127.0.0.1:4186/draftdna/#/draft", { waitUntil: "domcontentloaded" });
await new Promise((r) => setTimeout(r, 900));
sawLoading = await p.evaluate(() => /Loading the draft engine/i.test(document.body.innerText));
console.log("loading panel visible on cold load:", sawLoading);
await p.waitForFunction(() => document.querySelector("#series-select"), { timeout: 120000 });
const total = await p.evaluate(() => document.querySelectorAll("#series-select option").length);
const label = await p.evaluate(() => [...document.querySelectorAll("p")].map((x) => x.textContent).find((t) => /of \d+ series/.test(t || "")) || "");
await p.type('input[aria-label="Filter series"]', "Golden Guardians");
await new Promise((r) => setTimeout(r, 600));
const filtered = await p.evaluate(() => document.querySelectorAll("#series-select option").length);
const label2 = await p.evaluate(() => [...document.querySelectorAll("p")].map((x) => x.textContent).find((t) => /of \d+ series/.test(t || "")) || "");
console.log("options total:", total, "| after filter 'Golden Guardians':", filtered, "| labels:", label, "/", label2);
const opt = await p.evaluate(() => document.querySelector("#series-select option")?.textContent);
console.log("first filtered option:", opt);
await b.close(); srv.close();
