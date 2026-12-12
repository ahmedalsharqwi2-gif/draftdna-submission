// v5 picture capture: the LIVE build, cut to the approved Charon narration windows.
// Each scene is captured as JPEG frames (~4 fps) for an exact duration, then assembled
// by ffmpeg. Nothing here invents UI: every frame is the deployed page.
import puppeteer from "puppeteer-core";
import fs from "node:fs";

const GROUP = (process.argv[2] ?? "A").toUpperCase();
const BASE = "https://ahmedalsharqwi2-gif.github.io/draftdna/";
const OUT = "/tmp/vid5/frames";
fs.mkdirSync(OUT, { recursive: true });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const b = await puppeteer.launch({
  executablePath: "/usr/bin/google-chrome",
  headless: "new",
  args: ["--no-sandbox", "--disable-dev-shm-usage", "--hide-scrollbars", "--force-device-scale-factor=1.25"],
});
const page = await b.newPage();
await page.setViewport({ width: 1536, height: 864, deviceScaleFactor: 1.25 });
page.on("console", (m) => { const t = m.text(); if (/error/i.test(t)) console.log("CONSOLE:", t.slice(0, 140)); });

const setSeries = (id) => page.evaluate((sid) => {
  const sel = document.querySelector("#series-select");
  const set = Object.getOwnPropertyDescriptor(window.HTMLSelectElement.prototype, "value").set;
  set.call(sel, sid);
  sel.dispatchEvent(new Event("change", { bubbles: true }));
  return sel.selectedOptions[0].textContent;
}, id);
const clickText = (re) => page.evaluate((s) => {
  const el = [...document.querySelectorAll("a,button,summary,span,label")]
    .find((e) => new RegExp(s, "i").test(e.textContent) && e.children.length < 4);
  if (el) { el.scrollIntoView({ block: "center" }); el.click(); return true; }
  return false;
}, re);
const scrollToText = (re, off = 60) => page.evaluate((s, o) => {
  const h = [...document.querySelectorAll("h2,h3,summary,div")]
    .find((e) => new RegExp(s, "i").test(e.textContent) && e.children.length < 3);
  if (h) window.scrollTo({ top: h.getBoundingClientRect().top + window.scrollY - o, behavior: "smooth" });
  return !!h;
}, re, off);

async function record(name, durMs, fn) {
  const dir = `${OUT}/${name}`;
  fs.rmSync(dir, { recursive: true, force: true });
  fs.mkdirSync(dir, { recursive: true });
  await sleep(1200);
  const t0 = Date.now();
  let cap = true;
  const grab = (async () => {
    while (cap) {
      const slot = Math.floor((Date.now() - t0) / 250);
      try {
        await Promise.race([
          page.screenshot({ path: `${dir}/f-${String(slot).padStart(4, "0")}.jpg`, type: "jpeg", quality: 82 }),
          sleep(2000),
        ]);
      } catch { /* keep capturing */ }
    }
  })();
  try { await fn(); } catch (e) { console.log("warn", name, e.message); }
  while (Date.now() - t0 < durMs) await sleep(200);
  cap = false;
  await grab;
  console.log(name, fs.readdirSync(dir).length, "frames", ((Date.now() - t0) / 1000).toFixed(1), "s");
}

// ---- pre-warm: the real dataset + the in-browser engine + a session, so the recorded
//      scenes never sit on a spinner. Nothing is shown from this part.
await page.goto(`${BASE}#/draft`, { waitUntil: "networkidle2", timeout: 120000 });
await page.waitForFunction(() => /Draft Lab/.test(document.body.innerText), { timeout: 60000 });
await sleep(2500);
const PREWARM_SERIES = GROUP === "A" ? "OE-S-2022-01-23-C9-CLG" : "OE-S-2022-04-09-C9-GG";
const PREWARM_OPP = GROUP === "A" ? "Counter Logic Gaming" : "Golden Guardians";
console.log("series:", await setSeries(PREWARM_SERIES));
await clickText("Create session");
await page.waitForFunction((opp) => new RegExp(`Counter: (${opp}|no recorded game of ${opp})`).test(document.body.innerText), { timeout: 300000 }, PREWARM_OPP);
console.log("prewarm done");

if (GROUP === "A") {
// 1) Dashboard 8.75s
await page.goto(`${BASE}#/`, { waitUntil: "networkidle2" });
await sleep(2000);
await record("s1-dashboard", 8750, async () => {
  await sleep(2500);
  await page.evaluate(() => window.scrollTo({ top: 260, behavior: "smooth" }));
  await sleep(2500);
  await page.evaluate(() => window.scrollTo({ top: 0, behavior: "smooth" }));
});

// 2) Radar 16.74s
await page.goto(`${BASE}#/radar`, { waitUntil: "networkidle2" });
await sleep(2500);
await record("s2-radar", 16740, async () => {
  await scrollToText("Tactical fingerprint", 40);
  await sleep(9000);
  await page.evaluate(() => window.scrollBy({ top: 300, behavior: "smooth" }));
  await sleep(6000);
});

// 3) Macro 7.60s
await record("s3-macro", 7600, async () => {
  await scrollToText("Macro tendencies", 60);
  await sleep(6000);
});

}

if (GROUP === "B") {
// 5) Mark Aatrox used, then the pick is rejected 9.70s
await record("s5-pickcheck", 9700, async () => {
  await scrollToText("2 · Used champions", 20);
  await sleep(500);
  await page.evaluate(() => {
    const s = document.querySelector("#champ-search");
    s.focus();
    const set = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value").set;
    set.call(s, "Aatrox");
    s.dispatchEvent(new Event("input", { bubbles: true }));
  });
  await sleep(1200);
  await page.evaluate(() => {
    const el = [...document.querySelectorAll("button")].find((e) => /^Aatrox/.test(e.textContent.trim()));
    if (el) { el.scrollIntoView({ block: "center" }); el.click(); }
  });
  await sleep(1500);
  await clickText("Save used champions");
  await sleep(1500);
  await page.evaluate(() => {
    const sel = document.querySelector("#try-champion");
    const opt = [...sel.options].find((o) => /aatrox/i.test(o.textContent));
    const set = Object.getOwnPropertyDescriptor(window.HTMLSelectElement.prototype, "value").set;
    set.call(sel, opt.value);
    sel.dispatchEvent(new Event("change", { bubbles: true }));
    sel.scrollIntoView({ block: "center" });
  });
  await sleep(1200);
  await clickText("Check pick");
  await page.waitForFunction(() => /pick rejected/i.test(document.body.innerText), { timeout: 60000 }).catch(() => {});
  await sleep(2000);
});

// 6) Win forecast panel, EXPERIMENTAL + Elo-only ablation 12.00s
await record("s6-winprob", 12000, async () => {
  await scrollToText("Win probability", 40);
  await sleep(4500);
  await page.evaluate(() => window.scrollBy({ top: 380, behavior: "smooth" }));
  await sleep(6500);
});

// 7) Dataset switch, both datasets labelled 11.00s
await record("s7-datasets", 11000, async () => {
  await page.evaluate(() => window.scrollTo({ top: 0, behavior: "smooth" }));
  await sleep(1500);
  await page.evaluate(() => {
    const el = [...document.querySelectorAll("button")].find((e) => /SYNTHETIC/i.test(e.textContent));
    if (el) el.click();
  });
  await sleep(2500);
  await scrollToText("Draft Lab", 30);
  await sleep(1500);
  await page.evaluate(() => {
    const el = [...document.querySelectorAll("button")].find((e) => /^REAL/i.test(e.textContent));
    if (el) el.click();
  });
  await sleep(2500);
  await page.evaluate(() => window.scrollTo({ top: 0, behavior: "smooth" }));
  await sleep(2000);
});

// 8) Evidence drill-down on a real match 10.00s
await page.goto(`${BASE}#/evidence`, { waitUntil: "networkidle2" });
await sleep(2500);
await record("s8-evidence", 10000, async () => {
  await scrollToText("Match selector", 40);
  await sleep(1200);
  const picked = await page.evaluate(() => {
    const sel = document.querySelector("#match-select");
    const opt = [...sel.options].find((o) => o.value);
    const set = Object.getOwnPropertyDescriptor(window.HTMLSelectElement.prototype, "value").set;
    set.call(sel, opt.value);
    sel.dispatchEvent(new Event("change", { bubbles: true }));
    return opt.value;
  });
  console.log("match:", picked);
  await sleep(3000);
  await page.evaluate(() => window.scrollBy({ top: 320, behavior: "smooth" }));
  await sleep(4000);
});

}

await Promise.race([b.close(), sleep(4000)]);
console.log("capture complete", GROUP);
