// Scene 4 only, with fixed timing (engine pre-warmed), so the clip is exactly the
// two-opponent counter-pick window: 15.5 s.
import puppeteer from "puppeteer-core";
import fs from "node:fs";
const BASE = "https://ahmedalsharqwi2-gif.github.io/draftdna/";
const OUT = "/tmp/vid5/frames/s4-draft-counter";
fs.rmSync(OUT, { recursive: true, force: true });
fs.mkdirSync(OUT, { recursive: true });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new",
  args: ["--no-sandbox", "--disable-dev-shm-usage", "--hide-scrollbars", "--force-device-scale-factor=1.25"] });
const page = await b.newPage();
await page.setViewport({ width: 1536, height: 864, deviceScaleFactor: 1.25 });
const setSeries = (id) => page.evaluate((sid) => {
  const sel = document.querySelector("#series-select");
  const set = Object.getOwnPropertyDescriptor(window.HTMLSelectElement.prototype, "value").set;
  set.call(sel, sid); sel.dispatchEvent(new Event("change", { bubbles: true }));
  return sel.selectedOptions[0].textContent;
}, id);
const clickText = (re) => page.evaluate((s) => {
  const el = [...document.querySelectorAll("a,button,summary,span,label")].find((e) => new RegExp(s, "i").test(e.textContent) && e.children.length < 4);
  if (el) { el.scrollIntoView({ block: "center" }); el.click(); return true; } return false;
}, re);
const scrollToText = (re, off = 60) => page.evaluate((s, o) => {
  const h = [...document.querySelectorAll("h2,h3,summary")].find((e) => new RegExp(s, "i").test(e.textContent));
  if (!h) return false;
  h.scrollIntoView({ block: "start", behavior: "instant" });
  window.scrollBy(0, -o);
  return true;
}, re, off);

await page.goto(`${BASE}#/draft`, { waitUntil: "networkidle2", timeout: 120000 });
await page.waitForFunction(() => /Draft Lab/.test(document.body.innerText), { timeout: 60000 });
await sleep(2500);
console.log(await setSeries("OE-S-2022-01-23-C9-CLG"));
await clickText("Create session");
await page.waitForFunction(() => /Counter: (Counter Logic Gaming|no recorded game of Counter Logic Gaming)/.test(document.body.innerText), { timeout: 300000 });
console.log("warm");

const t0 = Date.now();
let cap = true;
const grab = (async () => {
  while (cap) {
    const slot = Math.floor((Date.now() - t0) / 250);
    try { await Promise.race([page.screenshot({ path: `${OUT}/f-${String(slot).padStart(4, "0")}.jpg`, type: "jpeg", quality: 82 }), sleep(2000)]); } catch {}
  }
})();
await scrollToText("3 · Recommendations", 10); await sleep(3600);
await scrollToText("1 · Session", 20); await sleep(900);
await setSeries("OE-S-2022-04-09-C9-GG"); await sleep(700);
await clickText("Restart session"); await sleep(4200);
await scrollToText("3 · Recommendations", 10); await sleep(3600);
const shown = await page.evaluate(() => /Counter: Golden Guardians/.test(document.body.innerText));
while (Date.now() - t0 < 15500) await sleep(200);
cap = false; await grab;
console.log("frames", fs.readdirSync(OUT).length, "GG counters visible:", shown);
await Promise.race([b.close(), sleep(4000)]);
