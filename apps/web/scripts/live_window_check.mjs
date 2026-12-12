// Proves the deployed Draft Lab names the pre-match window on a series that has earlier games.
import puppeteer from "puppeteer-core";
const BASE = process.env.UI_BASE ?? "https://ahmedalsharqwi2-gif.github.io/draftdna-submission";
const b = await puppeteer.launch({ executablePath: process.env.CHROME_BIN ?? "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox"] });
const p = await b.newPage(); await p.setViewport({ width: 1600, height: 1100 });
const failed = [];
p.on("requestfailed", r => failed.push(r.url()));
p.on("response", r => { if (r.status() >= 400) failed.push(r.status() + " " + r.url()); });
await p.goto(BASE + "/#/draft", { waitUntil: "networkidle0", timeout: 120000 });
await p.waitForSelector("#series-select", { timeout: 60000 });
const opts = await p.$$eval("#series-select option", o => o.map(x => x.value));
const target = opts.find(v => /S013/.test(v)) ?? opts[opts.length - 1];
await p.select("#series-select", target);
await new Promise(r => setTimeout(r, 1500));
await p.evaluate(() => { const btn = [...document.querySelectorAll("button")].find(b => /Create session/i.test(b.innerText)); if (btn) btn.click(); });
let line = "";
for (let i = 0; i < 20; i++) {
  await new Promise(r => setTimeout(r, 4000));
  line = await p.evaluate(() => (document.body.innerText.match(/History window:[^\n]*/) || [""])[0]);
  if (/scored from the \d+ recorded/.test(line)) break;
}
const info = await p.evaluate(() => ({
  historyWindow: (document.body.innerText.match(/History window:[^\n]*/) || [""])[0],
  source: (document.body.innerText.match(/Source: [^\n]*/) || [""])[0].slice(0, 120),
}));
await p.evaluate(() => {
  const el = [...document.querySelectorAll("p")].find(e => e.innerText.startsWith("History window:"));
  if (el) el.scrollIntoView({ block: "center" });
});
await new Promise(r => setTimeout(r, 800));
await p.screenshot({ path: "/tmp/shots/live-window.png", fullPage: false });
console.log(JSON.stringify({ series: target, ...info, failedCount: failed.length }, null, 1));
await b.close();
