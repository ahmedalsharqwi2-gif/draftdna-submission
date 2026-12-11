// Reproduce, as a user would: create a session, read the list, change ONLY the series
// selector (no restart), read again. Two cases: opponent changes; opponent stays.
import puppeteer from "puppeteer-core";
const BASE = "https://ahmedalsharqwi2-gif.github.io/draftdna/";
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox"] });
const p = await b.newPage();
await p.setViewport({ width: 1500, height: 1000 });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const setSeries = (id) => p.evaluate((sid) => {
  const sel = document.querySelector("#series-select");
  const set = Object.getOwnPropertyDescriptor(window.HTMLSelectElement.prototype, "value").set;
  set.call(sel, sid);
  sel.dispatchEvent(new Event("change", { bubbles: true }));
  return sel.selectedOptions[0].textContent.trim();
}, id);

const read = () => p.evaluate(() => {
  const txt = document.body.innerText;
  const session = (txt.match(/Session\s+(\S+)/) || [])[1] || null;
  const winpanel = (txt.match(/Pre-game win probability[^]*?Cloud9[^%]*?([\d.]+)%[^]*?([\d.]+)%/) || []).slice(1);
  const seriesLine = (document.querySelector("#series-select")?.selectedOptions[0].textContent || "").trim();
  const rows = [...document.querySelectorAll("ol > li")]
    .map((li) => li.innerText.split("\n").filter(Boolean))
    .filter((l) => /heuristic, not probability/i.test(l.join(" ")))
    .slice(0, 5)
    .map((l) => `${l[1]} ${l[l.length - 4] ?? ""}`.trim());
  const counters = [...txt.matchAll(/Counter: ([A-Za-z' ]+?) are (\d+-\d+) in (\d+) recorded/g)].slice(0, 5)
    .map((m) => `${m[1]} ${m[2]}/${m[3]}`);
  const neutral = [...txt.matchAll(/no recorded game of ([A-Za-z' ]+?) against/g)].slice(0, 3).map((m) => m[1]);
  const banner = (txt.match(/Static demo build[^\n]*/) || [])[0] || "";
  return { session, seriesLine, winpanel, rows, counters, neutral, banner: banner.slice(0, 90) };
});

async function caseRun(label, firstSeries, secondSeries) {
  console.log(`\n===== ${label}`);
  await p.goto(`${BASE}#/draft`, { waitUntil: "networkidle2", timeout: 120000 });
  await p.waitForFunction(() => /Draft Lab/.test(document.body.innerText), { timeout: 60000 });
  await sleep(2500);
  console.log("select:", await setSeries(firstSeries));
  await p.evaluate(() => [...document.querySelectorAll("button")].find((e) => /Create session/i.test(e.textContent))?.click());
  await p.waitForFunction(() => /Counter:|no recorded game of/.test(document.body.innerText), { timeout: 300000 });
  await sleep(2500);
  const before = await read();
  console.log("BEFORE:", JSON.stringify(before));
  console.log("switch:", await setSeries(secondSeries));
  await sleep(3000);
  const after = await read();
  console.log("AFTER :", JSON.stringify(after));
  const restarted = after.session !== before.session;
  console.log("session id changed without restart?", restarted);
  console.log("list changed?", JSON.stringify(after.rows) !== JSON.stringify(before.rows));
  console.log("counter labels after:", JSON.stringify(after.counters));
  await p.screenshot({ path: `/tmp/stale-${label.replace(/\W+/g, "-")}.png`, fullPage: false });
}

await caseRun("opponent-changes", "OE-S-2022-01-23-C9-CLG", "OE-S-2022-04-09-C9-GG");
await caseRun("opponent-same", "OE-S-2022-01-23-C9-CLG", "OE-S-2021-02-05-C9-CLG");
await b.close();
