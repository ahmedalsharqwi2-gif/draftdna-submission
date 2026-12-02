#!/usr/bin/env node
/**
 * Screenshot the built UI against the live API (dev-only verification tool).
 * Requires: API on :8000, `vite preview` on :4173, system Chrome.
 * Run from apps/web:  node scripts/screenshot.mjs [outDir]
 */
import puppeteer from "puppeteer-core";

const BASE = process.env.UI_BASE ?? "http://127.0.0.1:4173";
const OUT = process.argv[2] ?? "/tmp/draftdna-shots";

const browser = await puppeteer.launch({
  executablePath: process.env.CHROME_BIN ?? "/usr/bin/google-chrome",
  headless: "new",
  args: ["--no-sandbox", "--disable-dev-shm-usage", "--hide-scrollbars", "--force-device-scale-factor=1"],
});

const page = await browser.newPage();
await page.setViewport({ width: 1440, height: 1000 });
const errors = [];
page.on("console", (m) => {
  if (m.type() === "error") errors.push(`[console] ${m.text()}`);
});
page.on("pageerror", (e) => errors.push(`[pageerror] ${e.message}`));

async function shot(name, url, { fullPage = true, after } = {}) {
  await page.goto(url, { waitUntil: "networkidle0", timeout: 30000 });
  await new Promise((r) => setTimeout(r, 1200));
  if (after) await after();
  await new Promise((r) => setTimeout(r, 600));
  await page.screenshot({ path: `${OUT}/${name}.png`, fullPage });
  console.log(`shot ${name}`);
}

await shot("ui-dashboard", `${BASE}/#/`);
await shot("ui-radar", `${BASE}/#/radar`);
await shot("ui-draft", `${BASE}/#/draft`, {
  after: async () => {
    // Walk the real flow: create a session, mark two champions used, save.
    const btn = await page.$("button::-p-text(Create session)");
    if (btn) {
      await btn.click();
      await page.waitForFunction(
        () => document.body.innerText.includes("local-") || /[0-9a-f]{12}/.test(document.body.innerText),
        { timeout: 10000 },
      );
      await new Promise((r) => setTimeout(r, 800));
      const champs = await page.$$("button[aria-pressed]");
      if (champs[0]) await champs[0].click();
      if (champs[1]) await champs[1].click();
      const save = await page.$("button::-p-text(Save used champions)");
      if (save) {
        await save.click();
        await new Promise((r) => setTimeout(r, 1500));
      }
    }
  },
});
await shot("ui-evidence", `${BASE}/#/evidence`, {
  after: async () => {
    // Open the first match in the drill-down.
    await page.select("#match-select", "M0001").catch(() => {});
    await new Promise((r) => setTimeout(r, 1000));
  },
});

await browser.close();
if (errors.length) {
  console.log("PAGE ERRORS:");
  for (const e of errors) console.log(" ", e);
  process.exit(2);
}
console.log("no page errors");
