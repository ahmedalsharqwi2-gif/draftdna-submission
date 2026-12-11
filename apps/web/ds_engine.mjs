import puppeteer from "puppeteer-core";
import fs from "fs";
const OUT = "/tmp/vid5/frames/s5-engine";
fs.rmSync(OUT, { recursive: true, force: true });
fs.mkdirSync(OUT, { recursive: true });
const URL = "https://ahmedalsharqwi2-gif.github.io/draftdna/#/draft-lab";
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox", "--window-size=1920,1080"] });
const p = await b.newPage();
await p.setViewport({ width: 1920, height: 1080, deviceScaleFactor: 1 });
await p.goto(URL, { waitUntil: "networkidle2", timeout: 120000 });
await p.waitForFunction(() => document.body.innerText.includes("SESSION"), { timeout: 90000 });
await new Promise(r => setTimeout(r, 1200));
// create a session so the engine is asked for work
const made = await p.evaluate(() => {
  const btn = [...document.querySelectorAll("button")].find(b => /create session/i.test(b.innerText || ""));
  if (btn) { btn.click(); return true; } return false;
});
const t0 = Date.now();
const states = [];
const frames = [];
while (Date.now() - t0 < 78000) {
  const el = Date.now() - t0;
  const txt = await p.evaluate(() => document.body.innerText);
  const st = /in-browser engine|real Python draft engine running in your browser/i.test(txt) ? "in-browser"
    : /PRECOMPUTED SNAPSHOT/i.test(txt) ? "snapshot"
    : /MOCK/i.test(txt) ? "mock" : "other";
  const name = `${OUT}/f-${String(frames.length).padStart(4, "0")}.jpg`;
  await p.screenshot({ path: name, type: "jpeg", quality: 92 });
  frames.push({ i: frames.length, t: Date.now() - t0, st });
  if (frames.length % 10 === 1) states.push({ t: Date.now() - t0, st });
  if (st === "in-browser" && frames.filter(f => f.st === "in-browser").length > 90) break;
}
fs.writeFileSync("/tmp/vid5/s5-log.json", JSON.stringify({ made, frames }, null, 0));
console.log("session clicked:", made, "frames:", frames.length);
console.log(JSON.stringify(states.slice(0, 40)));
console.log("last:", JSON.stringify(frames.slice(-3)));
await b.close();
