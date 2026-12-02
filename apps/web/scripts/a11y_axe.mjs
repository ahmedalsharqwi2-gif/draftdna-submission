// WCAG 2.0/2.1 A+AA scan of the built UI with axe-core. Setup: npm i --no-save axe-core; serve a build at UI_BASE.
// Usage: UI_BASE=http://127.0.0.1:4180/draftdna/ node scripts/a11y_axe.mjs
import puppeteer from "puppeteer-core"; import fs from "node:fs";
const BASE = process.env.UI_BASE ?? "http://127.0.0.1:4173/";
const axe = fs.readFileSync("node_modules/axe-core/axe.min.js", "utf8");
const b = await puppeteer.launch({ executablePath: process.env.CHROME_BIN ?? "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox", "--disable-dev-shm-usage"] });
const p = await b.newPage(); await p.setViewport({ width: 1280, height: 900 });
let bad = 0;
for (const h of ["#/", "#/radar", "#/draft", "#/evidence"]) {
  await p.goto(BASE + h, { waitUntil: "networkidle0" }); await new Promise((r) => setTimeout(r, 1500));
  if (h === "#/draft") {
    await p.evaluate(() => [...document.querySelectorAll("button")].find((x) => /Create session/.test(x.textContent)).click());
    await p.waitForFunction(() => /HEURISTIC|heuristic score/i.test(document.body.innerText), { timeout: 60000 });
  }
  await p.evaluate(axe);
  const v = await p.evaluate(async () => (await axe.run(document, { runOnly: ["wcag2a", "wcag2aa", "wcag21aa"] })).violations.map((x) => `${x.id}:${x.nodes.length}`));
  console.log(h, v.length ? v.join(",") : "no violations"); bad += v.length;
}
await b.close(); process.exit(bad ? 1 : 0);
