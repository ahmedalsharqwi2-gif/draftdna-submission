#!/usr/bin/env node
/**
 * Record the demo-video walkthrough scenes (dev-only capture tool).
 * Requires: API on :8000, `vite preview` on :4173, system Chrome.
 * Run from apps/web:  node scripts/record_walkthrough.mjs [outDir] [scene,scene,...]
 * Scenes: title,dashboard,radar,evidence,draftlab,analyst,report,end (default: all)
 * The JetBrains scene is NOT captured here: it must come from a real PyCharm session.
 */
import puppeteer from "puppeteer-core";
import fs from "node:fs";

const BASE = process.env.UI_BASE ?? "http://127.0.0.1:4173";
const API = process.env.API_BASE ?? "http://127.0.0.1:8000";
const OUT = process.argv[2] ?? "/tmp/draftdna-video";
const ONLY = process.argv[3] ? process.argv[3].split(",") : null;
fs.mkdirSync(OUT, { recursive: true });

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const browser = await puppeteer.launch({
  executablePath: process.env.CHROME_BIN ?? "/usr/bin/google-chrome",
  headless: "new",
  args: ["--no-sandbox", "--disable-dev-shm-usage", "--hide-scrollbars", "--force-device-scale-factor=1"],
});
const page = await browser.newPage();
await page.setViewport({ width: 1280, height: 720 });

// Frame-sequence capture: screencast webm timing proved unreliable headless,
// so grab JPEG frames into 250ms wall-clock slots; assembly fills gaps by
// duplicating the previous frame, keeping true-time pacing at 4 fps.
// nav() runs BEFORE capturing starts: a page.goto with an in-flight
// screenshot can deadlock in headless Chrome, so never overlap them.
async function record(name, minMs, nav, fn) {
  if (ONLY && !ONLY.includes(name)) return;
  const dir = `${OUT}/${name}`;
  fs.rmSync(dir, { recursive: true, force: true });
  fs.mkdirSync(dir, { recursive: true });
  await nav();
  await sleep(1500);
  const t0 = Date.now();
  let capturing = true;
  let logged = false;
  const grabber = (async () => {
    while (capturing) {
      const slot = Math.floor((Date.now() - t0) / 250);
      try {
        await Promise.race([
          page.screenshot({ path: `${dir}/f-${String(slot).padStart(4, "0")}.jpg`, type: "jpeg", quality: 78 }),
          sleep(2000),
        ]);
      } catch (e) {
        if (!logged) { console.log(`scene ${name}: grab warning: ${String(e.message).split("\n")[0]}`); logged = true; }
      }
    }
  })();
  try {
    await fn();
  } catch (e) {
    console.log(`scene ${name}: action warning: ${String(e.message).split("\n")[0]}`);
  }
  while (Date.now() - t0 < minMs) await sleep(250);
  capturing = false;
  await grabber;
  const frames = fs.readdirSync(dir).length;
  console.log(`scene ${name} recorded (${Math.round((Date.now() - t0) / 1000)}s, ${frames} frames)`);
}

const click = (re) =>
  page.evaluate((s) => {
    const el = [...document.querySelectorAll("button, a")].find((e) => new RegExp(s).test(e.textContent));
    if (el) el.click();
    return !!el;
  }, re);

async function slowScroll(steps, pauseMs) {
  for (const y of steps) {
    await page.evaluate((v) => window.scrollTo({ top: v, behavior: "smooth" }), y);
    await sleep(pauseMs);
  }
}

const card = (title, sub, foot) =>
  "data:text/html," +
  encodeURIComponent(
    `<body style="margin:0;background:#0d1326;color:#e8eefc;display:flex;flex-direction:column;align-items:center;justify-content:center;height:100vh;font-family:system-ui,sans-serif">
     <div style="font-size:64px;font-weight:700">${title}</div>
     <div style="font-size:26px;color:#22d3ee;margin-top:18px">${sub}</div>
     <div style="font-size:15px;color:#8b96b8;margin-top:60px;max-width:900px;text-align:center">${foot}</div></body>`,
  );

await record("01-title", 6000,
  () => page.goto(card("DraftDNA", "Read the opponent. Rewrite the game.", ""), { waitUntil: "load" }),
  async () => {});

await record("02-dashboard", 11000,
  () => page.goto(`${BASE}/#/`, { waitUntil: "networkidle0" }),
  () => slowScroll([260, 0], 4000));

await record("03-radar", 17000,
  () => page.goto(`${BASE}/#/radar`, { waitUntil: "networkidle0" }),
  () => slowScroll([500, 1050, 1650, 0], 3500));

await record("04-evidence", 14000,
  () => page.goto(`${BASE}/#/evidence`, { waitUntil: "networkidle0" }),
  async () => {
    await sleep(1500);
    await click("M0001");
    await sleep(2500);
    await slowScroll([420, 0], 2500);
  });

await record("05-draftlab", 24000,
  () => page.goto(`${BASE}/#/draft`, { waitUntil: "networkidle0" }),
  async () => {
  await click("Create session");
  await sleep(3500);
  await page.evaluate(() => document.querySelectorAll("button[aria-pressed]")[0]?.click());
  await sleep(900);
  await page.evaluate(() => document.querySelectorAll("button[aria-pressed]")[1]?.click());
  await sleep(900);
  await click("Save used champions");
  await sleep(3000);
  const used = await page.evaluate(() => document.body.innerText.match(/(\d+) used/)?.[1]);
  console.log(`scene 05-draftlab: ${used} used before Try a pick`);
  const opt = await page.$$eval("#try-champion option", (o) => o.find((x) => / - used$/.test(x.textContent))?.value);
  if (opt) {
    await page.select("#try-champion", opt);
    await page.evaluate(() => document.querySelector("#try-champion")?.scrollIntoView({ behavior: "smooth", block: "center" }));
    await sleep(1200);
    await click("Check pick");
    await page.waitForFunction(() => /pick rejected/i.test(document.body.innerText), { timeout: 30000 }).catch(() => {});
    await sleep(4000);
  }
  });

await record("06-analyst", 9000,
  () => page.goto(`${BASE}/#/radar`, { waitUntil: "networkidle0" }),
  async () => {
    await page.evaluate(() => {
      const el = [...document.querySelectorAll("*")].find((e) => /ANALYST \(RULE-BASED\)/i.test(e.textContent) && e.children.length < 4);
      el?.scrollIntoView({ behavior: "smooth", block: "start" });
    });
    await sleep(4000);
  });

await record("07-report", 9000,
  () => page.goto(`${API}/teams/TM1/report?format=html`, { waitUntil: "networkidle0" }),
  () => slowScroll([600, 0], 3000));

await record("08-end", 6000,
  () => page.goto(
    card("DraftDNA", "Read the opponent. Rewrite the game.", "Independent hackathon project. Not affiliated with or endorsed by Cloud9, JetBrains or Riot Games. All data shown is synthetic and fictional."),
    { waitUntil: "load" },
  ),
  async () => {});

await Promise.race([browser.close(), sleep(5000)]);
console.log("done ->", OUT);
process.exit(0);
