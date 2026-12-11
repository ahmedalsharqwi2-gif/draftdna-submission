import puppeteer from "puppeteer-core";
const BASE = "https://ahmedalsharqwi2-gif.github.io/draftdna/";
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox", "--disable-dev-shm-usage"] });
const p = await b.newPage();
await p.setViewport({ width: 390, height: 844, isMobile: true, hasTouch: true, deviceScaleFactor: 2 });
const shots = [
  ["draft", "p-draft.png", async () => { await p.evaluate(() => [...document.querySelectorAll("button")].find(e => /Create session/i.test(e.textContent))?.click()); await new Promise(r => setTimeout(r, 3000)); await p.evaluate(() => { const h = [...document.querySelectorAll("h2")].find(x => /3 · Recommendations/i.test(x.textContent)); h?.scrollIntoView({ block: "start" }); }); await new Promise(r => setTimeout(r, 800)); }],
  ["radar", "p-radar.png", async () => { await p.evaluate(() => { const h = [...document.querySelectorAll("h2")].find(x => /Tactical fingerprint/i.test(x.textContent)); h?.scrollIntoView({ block: "start" }); }); await new Promise(r => setTimeout(r, 800)); }],
  ["evidence", "p-evid.png", async () => { await p.evaluate(() => window.scrollTo({ top: 420, behavior: "instant" })); await new Promise(r => setTimeout(r, 600)); }],
];
for (const [route, file, fn] of shots) {
  await p.goto(BASE + "#/" + route, { waitUntil: "networkidle2", timeout: 90000 });
  await p.waitForFunction(() => !/Loading the draft engine|Loading engine data/i.test(document.body.innerText), { timeout: 60000 }).catch(() => {});
  await new Promise(r => setTimeout(r, 2500));
  await fn();
  await p.screenshot({ path: "/tmp/vid5/" + file });
  console.log(file, "ok");
}
await b.close();
