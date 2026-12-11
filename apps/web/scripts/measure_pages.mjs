import http from "node:http";
import { readFile } from "node:fs/promises";
import path from "node:path";
import puppeteer from "puppeteer-core";

// No BASE given: measure the production build served from dist (pre-deploy check).
// BASE=... : measure a deployed site.
let BASE = process.env.BASE ?? "";
let srv = null;
if (!BASE) {
  const DIST = "/home/sandbox/draftdna/apps/web/dist";
  const MIME = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".zip": "application/zip", ".png": "image/png", ".svg": "image/svg+xml" };
  srv = http.createServer(async (req, res) => {
    let u = decodeURIComponent(new URL(req.url, "http://x").pathname);
    if (u === "/" || u === "/draftdna/" || u === "/draftdna") u = "/draftdna/index.html";
    let f = path.join(DIST, u.replace(/^\/draftdna/, "") || "/index.html");
    let body;
    try { body = await readFile(f); } catch { body = await readFile(path.join(DIST, "index.html")); f = "index.html"; }
    res.writeHead(200, { "content-type": MIME[path.extname(f)] ?? "application/octet-stream" });
    res.end(body);
  });
  await new Promise((r) => srv.listen(4183, r));
  BASE = "http://127.0.0.1:4183/draftdna/";
}
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox"] });
const p = await b.newPage();
await p.setViewport({ width: 390, height: 844, deviceScaleFactor: 1, isMobile: true, hasTouch: true });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const probe = () => p.evaluate(() => {
  const vw = document.documentElement.clientWidth;
  let widest = null;
  for (const el of document.querySelectorAll("body *")) {
    const rc = el.getBoundingClientRect();
    const w = Math.round(rc.width);
    if (!widest || w > widest.w) widest = { w, tag: el.tagName.toLowerCase(), cls: (el.className || "").toString().slice(0, 46), right: Math.round(rc.right) };
  }
  const cards = [...document.querySelectorAll("section")].map((s) => Math.round(s.getBoundingClientRect().width));
  const sel = document.querySelector("#match-select");
  return { doc: document.documentElement.scrollWidth, vw, widest, widestCard: cards.length ? Math.max(...cards) : null, matchSelect: sel ? Math.round(sel.getBoundingClientRect().width) : null };
});
for (const r of ["/", "/radar", "/draft", "/evidence"]) {
  await p.goto(`${BASE}#${r}`, { waitUntil: "networkidle2", timeout: 120000 });
  await p.waitForFunction(
    () => document.querySelectorAll("section").length > 0 && !/Loading engine data/i.test(document.body.innerText),
    { timeout: 120000 },
  );
  await sleep(2500);
  console.log(r, JSON.stringify(await probe()));
  if (r === "/evidence") {
    await p.evaluate(() => {
      const sel = document.querySelector("#match-select");
      const opt = [...sel.options].find((o) => o.value);
      const set = Object.getOwnPropertyDescriptor(window.HTMLSelectElement.prototype, "value").set;
      set.call(sel, opt.value);
      sel.dispatchEvent(new Event("change", { bubbles: true }));
    });
    await sleep(3000);
    console.log("/evidence (match open)", JSON.stringify(await probe()));
    await p.screenshot({ path: "/tmp/evidence-open-390.png", fullPage: true });
  }
}
await b.close();
if (srv) srv.close();
