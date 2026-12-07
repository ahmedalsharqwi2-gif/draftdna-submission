// Draft Lab on the REAL dataset: serve the production build, create a session,
// wait for the in-browser engine (Pyodide + real OE payload) and screenshot.
import http from "node:http";
import { readFile } from "node:fs/promises";
import path from "node:path";
import puppeteer from "puppeteer-core";

const DIST = "/home/sandbox/draftdna/apps/web/dist";
const MIME = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".zip": "application/zip", ".png": "image/png", ".svg": "image/svg+xml", ".woff2": "font/woff2" };
const srv = http.createServer(async (req, res) => {
  try {
    let p = decodeURIComponent(new URL(req.url, "http://x").pathname);
    if (p === "/" || p === "/draftdna/" || p === "/draftdna") p = "/draftdna/index.html";
    let f = path.join(DIST, p.replace(/^\/draftdna/, "") || "/index.html");
    let body;
    try { body = await readFile(f); } catch { body = await readFile(path.join(DIST, "index.html")); f = "index.html"; }
    res.writeHead(200, { "content-type": MIME[path.extname(f)] ?? "application/octet-stream" });
    res.end(body);
  } catch (e) { res.writeHead(500); res.end(String(e)); }
});
await new Promise((r) => srv.listen(4178, r));

const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox"] });
const p = await b.newPage(); await p.setViewport({ width: 1440, height: 1100 });
p.on("console", (m) => { const t = m.text(); if (/error|Error/.test(t)) console.log("CONSOLE:", t.slice(0, 200)); });
await p.goto("http://127.0.0.1:4178/draftdna/#/draft", { waitUntil: "networkidle2", timeout: 90000 });
await new Promise((r) => setTimeout(r, 3000));
const state0 = await p.evaluate(() => document.body.innerText.slice(0, 400));
console.log("PAGE:", state0.replace(/\n+/g, " | ").slice(0, 300));
const hasCreate = await p.evaluate(() => [...document.querySelectorAll("button")].some((e) => /Create session/.test(e.textContent)));
console.log("create-session button:", hasCreate);
if (hasCreate) {
  await p.evaluate(() => [...document.querySelectorAll("button")].find((e) => /Create session/.test(e.textContent)).click());
  // engine init on real data can take a while (Pyodide + 17,873 draft rows)
  // wait until scoring finishes: spinner gone and either rec cards or a mock/error text present
  await p.waitForFunction(() => !/Scoring champions/.test(document.body.innerText), { timeout: 240000 });
  await new Promise((r) => setTimeout(r, 2000));
}
console.log("AFTER:", (await p.evaluate(() => document.body.innerText)).replace(/\n+/g, " | ").slice(0, 500));
await p.screenshot({ path: "/tmp/shots3/draftlab-real.png", fullPage: true });
await b.close(); srv.close();
console.log("shot saved");
