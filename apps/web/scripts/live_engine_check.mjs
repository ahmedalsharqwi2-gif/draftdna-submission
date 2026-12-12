// Loads the deployed demo and proves the in-browser engine still runs after the zip rebuild.
import puppeteer from "puppeteer-core";
const BASE = process.env.UI_BASE ?? "https://ahmedalsharqwi2-gif.github.io/draftdna-submission";
const b = await puppeteer.launch({ executablePath: process.env.CHROME_BIN ?? "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox"] });
const p = await b.newPage(); await p.setViewport({ width: 1600, height: 1000 });
const failed = [];
p.on("requestfailed", r => failed.push(r.url() + " :: " + (r.failure()?.errorText || "")));
p.on("response", r => { if (r.status() >= 400) failed.push(r.status() + " " + r.url()); });
await p.goto(BASE + "/#/draft", { waitUntil: "networkidle0", timeout: 120000 });
await p.waitForFunction(() => document.body.innerText.length > 500, { timeout: 60000 });
// Start a session on the selected series; the engine then computes the recommendation live.
await p.waitForSelector("button", { timeout: 60000 });
const started = await p.evaluate(() => {
  const btn = [...document.querySelectorAll("button")].find(b => /session|start/i.test(b.innerText));
  if (btn) { btn.click(); return btn.innerText.trim(); }
  return null;
});
let engineLine = "";
for (let i = 0; i < 24; i++) {
  await new Promise(r => setTimeout(r, 5000));
  const t = await p.evaluate(() => document.body.innerText);
  if (/computed just now|in-browser engine/i.test(t)) {
    engineLine = (t.match(/[^\n]*(computed just now|in-browser engine)[^\n]*/i) || [""])[0].slice(0, 220);
    if (/computed just now/i.test(t)) break;
  }
}
const draft = await p.evaluate(() => ({
  historyWindow: (document.body.innerText.match(/History window:[^\n]*/) || [""])[0].slice(0, 260),
  engineLine: (document.body.innerText.match(/[^\n]*(computed just now|in-browser engine|PRECOMPUTED)[^\n]*/i) || [""])[0].slice(0, 240),
  synthBanner: /SYNTHETIC/i.test(document.body.innerText),
  mock: /labelled MOCK fallback/i.test(document.body.innerText),
}));
await p.screenshot({ path: "/tmp/shots/live-draft.png", fullPage: false });
await p.goto(BASE + "/#/", { waitUntil: "networkidle0", timeout: 120000 });
await new Promise(r => setTimeout(r, 3000));
const dash = await p.evaluate(() => ({
  banner: (document.body.innerText.match(/DEMO DATA[^\n]*/i) || [""])[0].slice(0, 260),
}));
await p.screenshot({ path: "/tmp/shots/live-dash.png", fullPage: false });
console.log(JSON.stringify({ started, engineLine, draft, dash, failedCount: failed.length, failed: failed.slice(0, 6) }, null, 1));
await b.close();
