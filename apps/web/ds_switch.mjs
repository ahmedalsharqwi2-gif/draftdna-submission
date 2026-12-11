import puppeteer from "puppeteer-core";
import fs from "fs";
const OUT = "/tmp/vid5/frames/s8-switch";
fs.rmSync(OUT, { recursive: true, force: true });
fs.mkdirSync(OUT, { recursive: true });
const URL = "https://ahmedalsharqwi2-gif.github.io/draftdna/";
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox", "--force-device-scale-factor=1", "--window-size=1920,1080"] });
const p = await b.newPage();
await p.setViewport({ width: 1920, height: 1080, deviceScaleFactor: 1 });
await p.goto(URL, { waitUntil: "networkidle2", timeout: 120000 });
// wait for the real-data badge
await p.waitForFunction(() => document.body.innerText.includes("DATA: REAL"), { timeout: 90000 });
await new Promise(r => setTimeout(r, 1500));
const stamp = () => Date.now();
function fp() {
  const m = document.body.innerText.match(/fp\s+([0-9a-f]{8})/i);
  return m ? m[1] : "none";
}
const log = [];
async function clickText(txt) {
  const ok = await p.evaluate((t) => {
    const els = [...document.querySelectorAll("button, [role=button], a, label, div, span")];
    const hits = els.filter(e => (e.innerText || "").trim().toUpperCase().includes(t.toUpperCase()));
    const el = hits.sort((a,b) => a.innerText.length - b.innerText.length)[0];
    if (!el) return false;
    el.click();
    return true;
  }, txt);
  return ok;
}
const t0 = stamp();
log.push({ t: 0, event: "start", fp: await p.evaluate(fp), badge: await p.evaluate(() => (document.body.innerText.match(/DATA: [A-Z]+[^\n]*/) || [""])[0]) });
const frames = [];
const CAP_MS = 100;      // 10 fps
const DUR_MS = 14000;
let clickedA = false, clickedB = false;
while (true) {
  const el = stamp() - t0;
  if (el > DUR_MS) break;
  if (!clickedA && el >= 2600) {
    clickedA = await clickText("SYNTHETIC");
    log.push({ t: el, event: "click synthetic -> " + clickedA });
  }
  if (!clickedB && el >= 8200) {
    clickedB = await clickText("REAL");
    log.push({ t: el, event: "click real -> " + clickedB });
  }
  const name = `${OUT}/f-${String(frames.length).padStart(4, "0")}.jpg`;
  await p.screenshot({ path: name, type: "jpeg", quality: 92 });
  frames.push({ i: frames.length, t: stamp() - t0 });
}
log.push({ t: stamp() - t0, event: "end", fp: await p.evaluate(fp), badge: await p.evaluate(() => (document.body.innerText.match(/DATA: [A-Z]+[^\n]*/) || [""])[0]) });
fs.writeFileSync("/tmp/vid5/s8-log.json", JSON.stringify({ log, frames }, null, 1));
console.log(JSON.stringify(log, null, 1));
console.log("frames", frames.length, "span", frames[frames.length-1].t);
await b.close();
