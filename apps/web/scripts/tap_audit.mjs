// Every interactive control at 390px: how many are under 44x44, and which.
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
await new Promise((r) => srv.listen(4184, r));
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox"] });
const p = await b.newPage();
await p.setViewport({ width: 390, height: 844, isMobile: true, hasTouch: true });
let total = 0, small = [];
for (const r of ["/", "/radar", "/draft", "/evidence"]) {
  await p.goto(`http://127.0.0.1:4184/draftdna/#${r}`, { waitUntil: "networkidle2", timeout: 120000 });
  await p.waitForFunction(() => document.querySelectorAll("section").length > 0 && !/Loading engine data/i.test(document.body.innerText), { timeout: 120000 }).catch(() => {});
  await new Promise((x) => setTimeout(x, 2500));
  const res = await p.evaluate(() => {
    const els = [...document.querySelectorAll("button, a[href], select, summary, input[type=checkbox], input[type=search], textarea, [role=button]")];
    const out = [];
    for (const el of els) {
      const rc = el.getBoundingClientRect();
      if (rc.width === 0 && rc.height === 0) continue;
      if (rc.height < 44 || rc.width < 44) {
        out.push(`${el.tagName.toLowerCase()} ${Math.round(rc.width)}x${Math.round(rc.height)} "${(el.textContent || el.getAttribute("aria-label") || el.id || "").trim().slice(0, 24)}"`);
      }
    }
    return { total: els.length, small: out };
  });
  total += res.total;
  small = small.concat(res.small.map((s) => `${r} ${s}`));
  console.log(r, "controls", res.total, "under 44:", res.small.length);
}
console.log("TOTAL controls", total, "under 44:", small.length);
small.slice(0, 20).forEach((s) => console.log("  " + s));
await b.close(); srv.close();
