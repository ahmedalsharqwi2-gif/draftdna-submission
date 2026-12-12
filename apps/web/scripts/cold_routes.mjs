// Cold-load each route as the FIRST navigation in a fresh browser, at 390x844 and 1280x900.
// Prints page text length and any console error. This is the repro for React error #310.
import http from "node:http";
import { readFile } from "node:fs/promises";
import path from "node:path";
import puppeteer from "puppeteer-core";
const LIVE = process.argv[2] === "live";
const BASE = LIVE ? "https://ahmedalsharqwi2-gif.github.io/draftdna-submission/" : "http://127.0.0.1:4191/draftdna/";
const DIST = "/home/sandbox/draftdna/apps/web/dist";
const MIME = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".zip": "application/zip", ".png": "image/png", ".svg": "image/svg+xml" };
let srv;
if (!LIVE) {
  srv = http.createServer(async (req, res) => {
    let u = decodeURIComponent(new URL(req.url, "http://x").pathname);
    if (u === "/" || u === "/draftdna/" || u === "/draftdna") u = "/draftdna/index.html";
    let f = path.join(DIST, u.replace(/^\/draftdna/, "") || "/index.html");
    let body; try { body = await readFile(f); } catch { body = await readFile(path.join(DIST, "index.html")); f = "index.html"; }
    res.writeHead(200, { "content-type": MIME[path.extname(f)] ?? "application/octet-stream" }); res.end(body);
  });
  await new Promise((r) => srv.listen(4191, r));
}
const routes = ["", "radar", "draft", "evidence"];
for (const [w, h] of [[390, 844], [1280, 900]]) {
  for (const r of routes) {
    const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox"], userDataDir: `/tmp/cold-${w}-${r || "root"}-${Date.now()}` });
    const p = await b.newPage();
    const errs = [];
    p.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 90)); });
    p.on("pageerror", (e) => errs.push("pageerror: " + String(e).slice(0, 90)));
    await p.setViewport({ width: w, height: h });
    await p.goto(BASE + "#/" + r, { waitUntil: "networkidle2", timeout: 120000 });
    await new Promise((x) => setTimeout(x, 6000));
    const txt = await p.evaluate(() => document.body.innerText.replace(/\s+/g, " ").trim().length);
    console.log(`${w}px #/${r || "(dashboard)"} textChars=${txt} errors=${errs.length ? JSON.stringify(errs.slice(0, 2)) : "none"}`);
    await b.close();
  }
}
if (srv) srv.close();
