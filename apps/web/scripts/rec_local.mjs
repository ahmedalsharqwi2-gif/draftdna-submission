// Record s4 (series switch moves the opponent rows) and s5 (used champion rejects a pick)
// against the frozen dist, served from disk so the engine warm does not wait on the network.
import http from "node:http";
import { readFile } from "node:fs/promises";
import path from "node:path";
import fs from "node:fs";
import puppeteer from "puppeteer-core";
const DIST = "/home/sandbox/draftdna/apps/web/dist";
const OUT = "/tmp/vid5/frames";
const MIME = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".zip": "application/zip", ".png": "image/png", ".svg": "image/svg+xml" };
const srv = http.createServer(async (req, res) => {
  let u = decodeURIComponent(new URL(req.url, "http://x").pathname);
  if (u === "/" || u === "/draftdna/" || u === "/draftdna") u = "/draftdna/index.html";
  let f = path.join(DIST, u.replace(/^\/draftdna/, "") || "/index.html");
  let body; try { body = await readFile(f); } catch { body = await readFile(path.join(DIST, "index.html")); f = "index.html"; }
  res.writeHead(200, { "content-type": MIME[path.extname(f)] ?? "application/octet-stream" }); res.end(body);
});
await new Promise((r) => srv.listen(4193, r));
const BASE = "http://127.0.0.1:4193/draftdna/";
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const T0 = Date.now(); const T = (m) => console.log(((Date.now() - T0) / 1000).toFixed(1), m);
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox", "--disable-dev-shm-usage", "--hide-scrollbars", "--force-device-scale-factor=1.25", "--js-flags=--max-old-space-size=4096"] });
const p = await b.newPage();
await p.setViewport({ width: 1536, height: 864, deviceScaleFactor: 1.25 });
const setSeries = (id) => p.evaluate((sid) => {
  const sel = document.querySelector("#series-select");
  const set = Object.getOwnPropertyDescriptor(window.HTMLSelectElement.prototype, "value").set;
  set.call(sel, sid); sel.dispatchEvent(new Event("change", { bubbles: true }));
  return sel.selectedOptions[0].textContent;
}, id);
const clickText = (re) => p.evaluate((s) => {
  const el = [...document.querySelectorAll("a,button,summary,span,label")].find((e) => new RegExp(s, "i").test(e.textContent) && e.children.length < 4);
  if (el) { el.scrollIntoView({ block: "center" }); el.click(); return true; } return false;
}, re);
const scrollToText = (re, off = 60) => p.evaluate((s, o) => {
  const h = [...document.querySelectorAll("h2,h3,summary")].find((e) => new RegExp(s, "i").test(e.textContent));
  if (!h) return false; h.scrollIntoView({ block: "start", behavior: "instant" }); window.scrollBy(0, -o); return true;
}, re, off);
async function record(name, durMs, fn) {
  const dir = `${OUT}/${name}`;
  fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir, { recursive: true });
  await sleep(800);
  const t0 = Date.now(); let cap = true;
  const grab = (async () => { while (cap) { const slot = Math.floor((Date.now() - t0) / 250); try { await Promise.race([p.screenshot({ path: `${dir}/f-${String(slot).padStart(4, "0")}.jpg`, type: "jpeg", quality: 82 }), sleep(2000)]); } catch {} } })();
  try { await fn(); } catch (e) { console.log("warn", e.message.slice(0, 80)); }
  while (Date.now() - t0 < durMs) await sleep(150);
  cap = false; await grab;
  console.log(name, fs.readdirSync(dir).length, "frames", ((Date.now() - t0) / 1000).toFixed(1), "s");
}
await p.goto(BASE + "#/draft", { waitUntil: "networkidle2", timeout: 60000 });
T("goto");
await p.waitForFunction(() => document.querySelector("#series-select"), { timeout: 60000 });
T("engine ready");
await setSeries("OE-S-2022-01-23-C9-CLG");
await clickText("Create session");
await p.waitForFunction(() => /Counter: (Counter Logic Gaming|no recorded game of Counter Logic Gaming)/.test(document.body.innerText), { timeout: 60000 });
T("session warm");
await record("s4-draft-counter", 15500, async () => {
  await scrollToText("3 · Recommendations", 10); await sleep(3400);
  await scrollToText("1 · Session", 20); await sleep(800);
  await setSeries("OE-S-2022-04-09-C9-GG"); await sleep(4600);
  await scrollToText("3 · Recommendations", 10); await sleep(3600);
});
console.log("GG counters visible:", await p.evaluate(() => /Counter: Golden Guardians/.test(document.body.innerText)));
T("s4 done");
await Promise.resolve(); await record("s5-pickcheck", 9700, async () => {
  await scrollToText("2 · Used champions", 20); await sleep(400);
  await p.evaluate(() => { const s = document.querySelector("#champ-search"); s.focus(); const set = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value").set; set.call(s, "Aatrox"); s.dispatchEvent(new Event("input", { bubbles: true })); });
  await sleep(1000);
  await p.evaluate(() => { const el = [...document.querySelectorAll("button")].find((e) => /^Aatrox/.test(e.textContent.trim())); if (el) { el.scrollIntoView({ block: "center" }); el.click(); } });
  await sleep(1300);
  await clickText("Save used champions"); await sleep(1300);
  await p.evaluate(() => { const sel = document.querySelector("#try-champion"); const opt = [...sel.options].find((o) => /aatrox/i.test(o.textContent)); const set = Object.getOwnPropertyDescriptor(window.HTMLSelectElement.prototype, "value").set; set.call(sel, opt.value); sel.dispatchEvent(new Event("change", { bubbles: true })); sel.scrollIntoView({ block: "center" }); });
  await sleep(1000);
  await clickText("Check pick");
  await p.waitForFunction(() => /pick rejected/i.test(document.body.innerText), { timeout: 30000 }).catch(() => {});
  await sleep(1400);
});
T("s5 done");
await Promise.race([b.close(), sleep(3000)]);
srv.close();
console.log("all done");
