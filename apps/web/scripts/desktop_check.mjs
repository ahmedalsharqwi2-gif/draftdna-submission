// Desktop regression guard: the mobile work must not move the wide layout.
import http from "node:http";
import { readFile } from "node:fs/promises";
import path from "node:path";
import puppeteer from "puppeteer-core";
const DIST = "/home/sandbox/draftdna/apps/web/dist";
const MIME = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".zip": "application/zip", ".png": "image/png", ".svg": "image/svg+xml" };
const srv = http.createServer(async (req, res) => {
  let p = decodeURIComponent(new URL(req.url, "http://x").pathname);
  if (p === "/" || p === "/draftdna/" || p === "/draftdna") p = "/draftdna/index.html";
  let f = path.join(DIST, p.replace(/^\/draftdna/, "") || "/index.html");
  let body; try { body = await readFile(f); } catch { body = await readFile(path.join(DIST, "index.html")); f = "index.html"; }
  res.writeHead(200, { "content-type": MIME[path.extname(f)] ?? "application/octet-stream" }); res.end(body);
});
await new Promise((r) => srv.listen(4180, r));
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox"] });
const p = await b.newPage();
await p.setViewport({ width: 1440, height: 1000 });
for (const r of ["/", "/radar", "/draft", "/evidence"]) {
  await p.goto(`http://127.0.0.1:4180/draftdna/#${r}`, { waitUntil: "networkidle2", timeout: 120000 });
  await new Promise((x) => setTimeout(x, 2500));
  const m = await p.evaluate(() => {
    const nav = document.querySelector('nav[aria-label="Primary"] ul');
    const btn = [...document.querySelectorAll("button")].find((e) => /^(pick|ban)$/i.test(e.textContent.trim()));
    const radar = document.querySelector("section[aria-labelledby='panel-tactical-fingerprint'] div[role='img']");
    return {
      docWidth: document.documentElement.scrollWidth,
      navItemH: Math.round(nav.querySelector("a").getBoundingClientRect().height),
      navRows: new Set([...nav.querySelectorAll("a")].map((a) => Math.round(a.getBoundingClientRect().top))).size,
      pickBanH: btn ? Math.round(btn.getBoundingClientRect().height) : null,
      radarH: radar ? Math.round(radar.getBoundingClientRect().height) : null,
    };
  });
  console.log(r, JSON.stringify(m));
}
await p.screenshot({ path: "/downloads/desktop-radar.png" });
await b.close(); srv.close();
