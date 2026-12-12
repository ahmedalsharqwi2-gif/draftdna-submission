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
await new Promise(r => setTimeout(r, 8000));
const draft = await p.evaluate(() => ({
  engine: (document.body.innerText.match(/in-browser engine|computed just now|precomputed/gi) || []).slice(0, 4),
  synthBanner: /SYNTHETIC/i.test(document.body.innerText),
  len: document.body.innerText.length,
}));
await p.screenshot({ path: "/tmp/shots/live-draft.png", fullPage: false });
await p.goto(BASE + "/#/", { waitUntil: "networkidle0", timeout: 120000 });
await new Promise(r => setTimeout(r, 4000));
const dash = await p.evaluate(() => ({
  banner: (document.body.innerText.match(/DEMO DATA[^\n]*/i) || [""])[0].slice(0, 200),
  title: document.title,
}));
await p.screenshot({ path: "/tmp/shots/live-dash.png", fullPage: false });
console.log(JSON.stringify({ draft, dash, failed: failed.slice(0, 8), failedCount: failed.length }, null, 1));
await b.close();
