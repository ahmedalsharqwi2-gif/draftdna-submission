// LIVE proof for the opponent-aware counter-pick component.
// Loads the DEPLOYED site (GitHub Pages), picks two series with the same team
// (Cloud9) and two different opponents, and screenshots the recommendations for
// each. No local server, no local build: this is the live page.
import puppeteer from "puppeteer-core";

const URL = "https://ahmedalsharqwi2-gif.github.io/draftdna-submission/#/draft";
const OUT = "/tmp/opp-shots";
import { mkdir } from "node:fs/promises";
await mkdir(OUT, { recursive: true });

const SERIES = [
  { id: "OE-S-2019-02-03-C9-CLG", tag: "clg", name: "Counter Logic Gaming" },
  { id: "OE-S-2019-02-02-C9-GG", tag: "gg", name: "Golden Guardians" },
];

const b = await puppeteer.launch({
  executablePath: "/usr/bin/google-chrome",
  headless: "new",
  args: ["--no-sandbox"],
});
const p = await b.newPage();
await p.setViewport({ width: 1500, height: 1200 });
p.on("console", (m) => {
  const t = m.text();
  if (/error|Error/i.test(t)) console.log("CONSOLE:", t.slice(0, 200));
});

await p.goto(URL, { waitUntil: "networkidle2", timeout: 120000 });
await p.waitForFunction(() => /Draft Lab/.test(document.body.innerText), { timeout: 60000 });
await new Promise((r) => setTimeout(r, 2500));
console.log("SERVED-JS:", await p.evaluate(() =>
  [...document.querySelectorAll("script[src]")].map((s) => s.src).join(" ")));

async function pickSeries(id) {
  await p.evaluate((seriesId) => {
    const sel = document.querySelector("#series-select");
    const setter = Object.getOwnPropertyDescriptor(window.HTMLSelectElement.prototype, "value").set;
    setter.call(sel, seriesId);
    sel.dispatchEvent(new Event("change", { bubbles: true }));
  }, id);
  await new Promise((r) => setTimeout(r, 600));
  const shown = await p.evaluate(() => document.querySelector("#series-select").selectedOptions[0].textContent);
  console.log("SELECTED:", shown);
}

async function createSession(expectName) {
  const clicked = await p.evaluate(() => {
    const btn = [...document.querySelectorAll("button")].find((e) => /Create session|Restart session|New session|Reset session/i.test(e.textContent));
    if (btn) btn.click();
    return btn ? btn.textContent.trim() : null;
  });
  console.log("CLICKED:", clicked);
  await p.waitForFunction(() => !/Scoring champions|Loading the in-browser draft engine/i.test(document.body.innerText), { timeout: 300000 });
  await p.waitForFunction(
    (name) => new RegExp(`Counter: (${name}|no recorded game of ${name})`).test(document.body.innerText),
    { timeout: 300000 },
    expectName,
  );
  await new Promise((r) => setTimeout(r, 1500));
}

function recRows() {
  return p.evaluate(() => {
    const out = [];
    for (const li of document.querySelectorAll("ol > li")) {
      const t = li.innerText.replace(/\n+/g, " | ");
      if (!/heuristic, not probability/i.test(t)) continue;
      const counters = (li.innerText.match(/Counter:[^\n]*/g) || []).join(" ;; ");
      const head = t.split(" | ").slice(0, 4).join(" | ");
      out.push(head + "  >>> " + counters);
    }
    return out;
  });
}

for (const s of SERIES) {
  await pickSeries(s.id);
  await createSession(s.name);
  const rows = await recRows();
  console.log(`\n===== ${s.id} =====`);
  rows.forEach((r, i) => console.log(`${i + 1}. ${r.slice(0, 600)}`));
  const panel = await p.evaluateHandle(() => {
    const h = [...document.querySelectorAll("h2, h3, div")].find((e) => /3 · Recommendations/.test(e.textContent) && e.closest("section,div"));
    return (h && (h.closest("section") || h.parentElement)) || document.body;
  });
  const file = `${OUT}/live-${s.tag}.png`;
  try {
    await panel.asElement().screenshot({ path: file });
  } catch {
    await p.screenshot({ path: file, fullPage: true });
  }
  console.log("SHOT:", file);
  await p.screenshot({ path: `${OUT}/live-${s.tag}-full.png`, fullPage: true });
}

await b.close();
console.log("done");
