// Regression test for the stale-series defect: changing the series selector alone must
// move the session, the recommendation list and the counter labels onto the new series.
// Runs against the production build in a real browser. Exit code 1 on failure.
import http from "node:http";
import { readFile } from "node:fs/promises";
import path from "node:path";
import puppeteer from "puppeteer-core";

const DIST = process.env.DIST ?? "/home/sandbox/draftdna/apps/web/dist";
const MIME = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".zip": "application/zip", ".png": "image/png", ".svg": "image/svg+xml" };
const srv = http.createServer(async (req, res) => {
  let p = decodeURIComponent(new URL(req.url, "http://x").pathname);
  if (p === "/" || p === "/draftdna/" || p === "/draftdna") p = "/draftdna/index.html";
  let f = path.join(DIST, p.replace(/^\/draftdna/, "") || "/index.html");
  let body;
  try { body = await readFile(f); } catch { body = await readFile(path.join(DIST, "index.html")); f = "index.html"; }
  res.writeHead(200, { "content-type": MIME[path.extname(f)] ?? "application/octet-stream" });
  res.end(body);
});
await new Promise((r) => srv.listen(4181, r));
const BASE = process.env.BASE_URL ?? "http://127.0.0.1:4181/draftdna/";

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox"] });
const p = await b.newPage();
await p.setViewport({ width: 1500, height: 1000 });

const setSeries = (id) => p.evaluate((sid) => {
  const sel = document.querySelector("#series-select");
  const set = Object.getOwnPropertyDescriptor(window.HTMLSelectElement.prototype, "value").set;
  set.call(sel, sid);
  sel.dispatchEvent(new Event("change", { bubbles: true }));
}, id);

const readState = () => p.evaluate(() => {
  const txt = document.body.innerText;
  const session = (txt.match(/Session\s+(local-\S+|sess-\S+)/) || [])[1] || null;
  const rows = [...document.querySelectorAll("ol > li")]
    .map((li) => li.innerText.split("\n").filter(Boolean))
    .filter((l) => /heuristic, not probability/i.test(l.join(" ")))
    .slice(0, 3)
    .map((l) => `${l[1]}:${(l[3] || "").trim()}`);
  const counters = [...new Set([...txt.matchAll(/Counter: ([A-Za-z' ]+?) (?:are|—)/g)].map((m) => m[1].trim()))];
  const neutral = [...new Set([...txt.matchAll(/no recorded game of ([A-Za-z' ]+?) against/g)].map((m) => m[1].trim()))];
  const header = (txt.match(/Draft for [^\n]*/) || [])[0] || "";
  return { session, rows, opponents: [...new Set([...counters, ...neutral])], header: header.slice(0, 80) };
});

let failures = 0;
const check = (ok, label, extra = "") => {
  console.log(`${ok ? "PASS" : "FAIL"} ${label}${extra ? ` - ${extra}` : ""}`);
  if (!ok) failures++;
};

await p.goto(BASE + "#/draft", { waitUntil: "networkidle2", timeout: 120000 });
await p.waitForFunction(() => /Draft Lab/.test(document.body.innerText), { timeout: 60000 });
await sleep(2500);
await setSeries("OE-S-2022-01-23-C9-CLG");
await sleep(600);
await p.evaluate(() => [...document.querySelectorAll("button")].find((e) => /Create session/i.test(e.textContent))?.click());
await p.waitForFunction(() => /Counter: Counter Logic Gaming|no recorded game of Counter Logic Gaming/.test(document.body.innerText), { timeout: 300000 });
await sleep(2000);
const before = await readState();
console.log("BEFORE", JSON.stringify(before));

// the whole point: change the selector and nothing else
await setSeries("OE-S-2022-04-09-C9-GG");
await p.waitForFunction(() => /Golden Guardians/.test(document.body.innerText), { timeout: 120000 }).catch(() => {});
await sleep(2500);
const after = await readState();
console.log("AFTER ", JSON.stringify(after));

check(!!before.session && !!after.session, "both states expose a session id");
check(before.session !== after.session, "session id moves on a series switch", `${before.session} -> ${after.session}`);
check(JSON.stringify(before.rows) !== JSON.stringify(after.rows), "recommendation list moves", `${JSON.stringify(before.rows)} -> ${JSON.stringify(after.rows)}`);
check(after.opponents.includes("Golden Guardians"), "counter labels name the new opponent", JSON.stringify(after.opponents));
check(!after.opponents.includes("Counter Logic Gaming"), "no stale opponent label left", JSON.stringify(after.opponents));
check(/Golden Guardians/.test(after.header), "recommendations header names the session's own series", after.header);

await b.close();
srv.close();
console.log(failures === 0 ? "ALL CHECKS PASSED" : `${failures} CHECK(S) FAILED`);
process.exit(failures === 0 ? 0 : 1);
