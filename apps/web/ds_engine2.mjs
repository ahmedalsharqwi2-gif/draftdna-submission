import puppeteer from "puppeteer-core";
import fs from "fs";
const OUT = "/tmp/vid5/frames/s5-engine";
fs.rmSync(OUT, { recursive: true, force: true });
fs.mkdirSync(OUT, { recursive: true });
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox", "--window-size=1920,1080"] });
const p = await b.newPage();
await p.setViewport({ width: 1920, height: 1080, deviceScaleFactor: 1 });
await p.goto("https://ahmedalsharqwi2-gif.github.io/draftdna/", { waitUntil: "networkidle2", timeout: 120000 });
await p.waitForFunction(() => document.body.innerText.includes("Dashboard"), { timeout: 60000 });
// click the Draft Lab nav
await p.evaluate(() => {
  const el = [...document.querySelectorAll("a, button")].find(e => /draft\s*lab/i.test(e.innerText || ""));
  if (el) el.click();
});
await new Promise(r => setTimeout(r, 2500));
const btn = await p.evaluate(() => {
  const b = [...document.querySelectorAll("button")].find(e => /create session/i.test(e.innerText || ""));
  if (b) { b.click(); return true; } return false;
});
const t0 = Date.now();
const frames = []; const states = [];
while (Date.now() - t0 < 72000) {
  const txt = await p.evaluate(() => document.body.innerText);
  const st = /LOCAL SESSION|IN-BROWSER ENGINE/i.test(txt) ? "inbrowser"
    : /PRECOMPUTED SNAPSHOT/i.test(txt) ? "snapshot"
    : /LOCAL MOCK/i.test(txt) ? "mock" : "other";
  await p.screenshot({ path: `${OUT}/f-${String(frames.length).padStart(4,"0")}.jpg`, type: "jpeg", quality: 92 });
  frames.push({ i: frames.length, t: Date.now() - t0, st });
  if (frames.length % 10 === 1) states.push([Date.now() - t0, st]);
  if (frames.filter(f => f.st === "inbrowser").length > 30) break;
}
fs.writeFileSync("/tmp/vid5/s5-log.json", JSON.stringify({ btn, frames }));
console.log("create-session clicked:", btn, "frames:", frames.length);
console.log("states:", JSON.stringify(states));
await b.close();
