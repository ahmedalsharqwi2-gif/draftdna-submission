// 390px proof: serve the production build, measure every page's document width,
// and screenshot Draft Lab (with a session, so the decision buttons are real),
// Evidence, the tactical-fingerprint radar and the nav strip.
import http from "node:http";
import { readFile, mkdir } from "node:fs/promises";
import path from "node:path";
import puppeteer from "puppeteer-core";

const DIST = process.env.DIST ?? "/home/sandbox/draftdna/apps/web/dist";
const OUT = process.env.OUT ?? "/downloads";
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
await new Promise((r) => srv.listen(4179, r));
await mkdir(OUT, { recursive: true });

const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox"] });
const p = await b.newPage();
await p.setViewport({ width: 390, height: 844, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
p.on("console", (m) => { const t = m.text(); if (/error/i.test(t)) console.log("CONSOLE:", t.slice(0, 160)); });

const measure = () => p.evaluate(() => {
  const vw = document.documentElement.clientWidth;
  const wide = [];
  for (const el of document.querySelectorAll("body *")) {
    const rc = el.getBoundingClientRect();
    if (rc.right > vw + 1 || rc.width > vw + 1) {
      wide.push(`${el.tagName.toLowerCase()} w=${Math.round(rc.width)} right=${Math.round(rc.right)} [${(el.className || "").toString().slice(0, 50)}]`);
    }
  }
  return { docWidth: document.documentElement.scrollWidth, vw, offenders: wide.length, sample: wide.slice(0, 6) };
});

const taps = () => p.evaluate(() => {
  const wanted = [/^(pick|ban)$/i, /^(accept|reject|modify)$/i, /REAL|SYNTHETIC/i, /^(Dashboard|Team Radar|Draft Lab|Evidence)$/];
  const seen = [];
  for (const btn of document.querySelectorAll("button, a")) {
    const t = (btn.textContent || "").trim();
    if (!wanted.some((w) => w.test(t))) continue;
    const rc = btn.getBoundingClientRect();
    seen.push(`${t.slice(0, 22)} ${Math.round(rc.width)}x${Math.round(rc.height)}`);
  }
  return seen;
});

const navHeight = () => p.evaluate(() => {
  const nav = document.querySelector('nav[aria-label="Primary"] ul');
  const items = [...nav.querySelectorAll("a")].map((a) => Math.round(a.getBoundingClientRect().height));
  return { strip: Math.round(nav.getBoundingClientRect().height), items, rows: new Set([...nav.querySelectorAll("a")].map((a) => Math.round(a.getBoundingClientRect().top))).size };
});

for (const r of ["/", "/radar", "/draft", "/evidence"]) {
  await p.goto(`http://127.0.0.1:4179/draftdna/#${r}`, { waitUntil: "networkidle2", timeout: 120000 });
  await new Promise((x) => setTimeout(x, 3000));
  const m = await measure();
  console.log(`\n===== ${r} doc=${m.docWidth} vw=${m.vw} offenders=${m.offenders}`);
  m.sample.forEach((s) => console.log("  " + s));
  if (r === "/radar") {
    const panel = await p.$("section[aria-labelledby='panel-tactical-fingerprint']");
    if (panel) await panel.screenshot({ path: `${OUT}/mobile-radar.png` });
    console.log("  nav:", JSON.stringify(await navHeight()));
    await p.screenshot({ path: `${OUT}/mobile-radar-full.png`, fullPage: true });
  }
  if (r === "/evidence") {
    await p.screenshot({ path: `${OUT}/mobile-evidence.png`, fullPage: true });
  }
  if (r === "/draft") {
    // synthetic dataset keeps the in-browser engine small for this screenshot
    await p.evaluate(() => [...document.querySelectorAll("button")].find((e) => /SYNTHETIC/i.test(e.textContent))?.click());
    await new Promise((x) => setTimeout(x, 1500));
    await p.evaluate(() => [...document.querySelectorAll("button")].find((e) => /Create session|Restart session/i.test(e.textContent))?.click());
    await p.waitForFunction(() => /heuristic, not probability/i.test(document.body.innerText), { timeout: 240000 });
    await new Promise((x) => setTimeout(x, 2000));
    const m2 = await measure();
    console.log(`  after session: doc=${m2.docWidth} offenders=${m2.offenders}`);
    m2.sample.forEach((s) => console.log("    " + s));
    console.log("  taps:", JSON.stringify(await taps()));
    const nav = await navHeight();
    console.log("  nav:", JSON.stringify(nav));
    const header = await p.$("header");
    if (header) await header.screenshot({ path: `${OUT}/mobile-nav.png` });
    const sections = await p.$$("section");
    for (const sec of sections) {
      const t = await sec.evaluate((e) => (e.getAttribute("aria-labelledby") || "") + "|" + (e.querySelector("h2")?.textContent || ""));
      if (/Recommendations/i.test(t)) await sec.screenshot({ path: `${OUT}/mobile-draft-recs.png` });
      if (/Session/i.test(t)) await sec.screenshot({ path: `${OUT}/mobile-draft-session.png` });
    }
    await p.screenshot({ path: `${OUT}/mobile-draft.png`, fullPage: true });
  }
}

await b.close();
srv.close();
console.log("\nshots written to", OUT);
