import puppeteer from "puppeteer-core";
const BASE = "https://ahmedalsharqwi2-gif.github.io/draftdna/";
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox"] });
const p = await b.newPage();
await p.setViewport({ width: 390, height: 900, isMobile: true, hasTouch: true });
const settle = async () => { await p.waitForFunction(() => document.querySelectorAll("section").length > 0 && !/Loading the draft engine/i.test(document.body.innerText), { timeout: 180000 }).catch(() => {}); await new Promise((r) => setTimeout(r, 2500)); };
for (const r of ["", "radar", "draft", "evidence"]) {
  await p.goto(BASE + "#/" + r, { waitUntil: "networkidle2", timeout: 180000 });
  await settle();
  const m = await p.evaluate(() => {
    const vw = window.innerWidth, doc = document.documentElement.scrollWidth;
    let widest = { w: 0, tag: "", cls: "" };
    for (const el of document.querySelectorAll("body *")) { const rc = el.getBoundingClientRect(); if (rc.width > widest.w) widest = { w: Math.round(rc.width), tag: el.tagName.toLowerCase(), cls: String(el.className).slice(0, 40) }; }
    const controls = [...document.querySelectorAll("a[href],button,select,input:not([type=hidden]),summary,[role=button]")].filter((e) => e.offsetParent !== null || e.getClientRects().length);
    const small = controls.filter((e) => { const rc = e.getBoundingClientRect(); return rc.width > 0 && (rc.width < 44 || rc.height < 44); }).map((e) => `${e.tagName.toLowerCase()} ${Math.round(e.getBoundingClientRect().width)}x${Math.round(e.getBoundingClientRect().height)} "${(e.innerText || e.getAttribute("aria-label") || "").slice(0, 28)}"`);
    const ms = document.querySelector("#match-select") || document.querySelector("select");
    return { vw, doc, widest, controls: controls.length, small, matchSelect: ms ? Math.round(ms.getBoundingClientRect().width) : null };
  });
  console.log(("/" + r) || "/", JSON.stringify(m));
  await p.screenshot({ path: `/downloads/live-after-${r || "dashboard"}-390.png`, fullPage: false });
}
// series filter + switch on the live Draft Lab
await p.goto(BASE + "#/draft", { waitUntil: "networkidle2", timeout: 180000 });
await settle();
const total = await p.evaluate(() => document.querySelectorAll("#series-select option").length);
await p.type('input[aria-label="Filter series"]', "Golden Guardians");
await new Promise((r) => setTimeout(r, 500));
const filtered = await p.evaluate(() => document.querySelectorAll("#series-select option").length);
console.log("series options:", total, "-> after filter:", filtered);
const before = await p.evaluate(() => ({
  session: document.body.innerText.match(/local-[a-z0-9]+LOCAL/)?.[0] ?? null,
  rows: [...document.querySelectorAll("[data-testid=rec-row], li")].map((x) => x.innerText.replace(/\s+/g, " ").slice(0, 40)).filter((t) => /\d\d\.\d/.test(t)).slice(0, 3),
  header: [...document.querySelectorAll("h2,h3,p")].map((x) => x.textContent).find((t) => /^Draft for /.test(t || "")) ?? null,
}));
const opts = await p.evaluate(() => [...document.querySelectorAll("#series-select option")].map((o) => ({ v: o.value, t: o.textContent })));
const target = opts.find((o) => /Golden Guardians/.test(o.t));
await p.select("#series-select", target.v);
await new Promise((r) => setTimeout(r, 4000));
const after = await p.evaluate(() => ({
  session: document.body.innerText.match(/local-[a-z0-9]+LOCAL/)?.[0] ?? null,
  rows: [...document.querySelectorAll("[data-testid=rec-row], li")].map((x) => x.innerText.replace(/\s+/g, " ").slice(0, 40)).filter((t) => /\d\d\.\d/.test(t)).slice(0, 3),
  header: [...document.querySelectorAll("h2,h3,p")].map((x) => x.textContent).find((t) => /^Draft for /.test(t || "")) ?? null,
}));
console.log("BEFORE", JSON.stringify(before));
console.log("AFTER ", JSON.stringify(after));
await p.screenshot({ path: "/downloads/live-after-draft-switched-390.png", fullPage: false });
await b.close();
