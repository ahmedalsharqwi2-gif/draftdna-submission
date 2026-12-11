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
await new Promise((r) => srv.listen(4185, r));
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox"] });
const p = await b.newPage(); await p.setViewport({ width: 1400, height: 1000 });
for (const r of ["/radar", "/draft", "/evidence", "/"]) {
  await p.goto(`http://127.0.0.1:4185/draftdna/#${r}`, { waitUntil: "networkidle2", timeout: 120000 });
  await p.waitForFunction(() => document.querySelectorAll("section").length > 0 && !/Loading engine data/i.test(document.body.innerText), { timeout: 120000 }).catch(() => {});
  await new Promise((x) => setTimeout(x, 3000));
  const res = await p.evaluate(() => [...document.querySelectorAll("section")].map((s) => ({
    title: (s.querySelector("h2")?.textContent || "?").slice(0, 34),
    chars: s.innerText.replace(/\s+/g, " ").trim().length,
  })));
  console.log(r, JSON.stringify(res.filter((x) => x.chars < 160)));
}
await b.close(); srv.close();
