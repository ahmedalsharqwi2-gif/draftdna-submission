// Static build, no API: checks briefing/analyst/champion-fit panels in the browser. BLOCK_CDN=1 forces the precomputed path.
import puppeteer from "puppeteer-core";
const b = await puppeteer.launch({ executablePath: process.env.CHROME_BIN ?? "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox"] });
const p = await b.newPage(); await p.setViewport({ width: 1440, height: 1000 });
if (process.env.BLOCK_CDN) { await p.setRequestInterception(true); p.on("request", (r) => (r.url().includes("jsdelivr") ? r.abort() : r.continue())); }
await p.goto((process.env.UI_BASE ?? "http://127.0.0.1:4173") + "/#/radar", { waitUntil: "networkidle0" });
await p.waitForFunction(() => /Coaching brief/i.test(document.body.innerText) && /Possible weaknesses/i.test(document.body.innerText) && /Analyst \(rule-based\)/i.test(document.body.innerText), { timeout: 90000 });
await new Promise((r) => setTimeout(r, 1500));
const sel = await p.$("#fit-champion"); const opts = await p.$$eval("#fit-champion option", (o) => o.map((x) => x.value).filter(Boolean));
await p.select("#fit-champion", opts[0]);
await p.waitForFunction(() => /fit index/i.test(document.body.innerText), { timeout: 90000 });
const info = await p.evaluate(() => ({
  needsApi: /needs the live API/i.test(document.body.innerText),
  claimsWeak: (document.body.innerText.match(/POSSIBLE WEAKNESSES/gi) || []).length,
  tags: [...document.body.innerText.matchAll(/(in-browser engine|precomputed)/gi)].map((m) => m[0]).slice(0, 4),
  fitSource: (document.body.innerText.match(/source: [^\n]+/) || [""])[0],
}));
console.log(JSON.stringify(info));
await p.screenshot({ path: process.env.SHOT ?? "/tmp/shots2/offline.png", fullPage: true });
await b.close();
