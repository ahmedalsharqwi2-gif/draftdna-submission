// Re-capture the scenes the frozen build changed: s1 dashboard, s4 counter/series switch,
// s5 pick check, s8 evidence. Each scene gets its own page so a navigation cannot detach
// the frame the capture loop is screenshotting.
import puppeteer from "puppeteer-core";
import fs from "node:fs";
const BASE = process.env.BASE_URL ?? "https://ahmedalsharqwi2-gif.github.io/draftdna/";
const OUT = "/tmp/vid5/frames";
const WHICH = (process.argv[2] ?? "s1,s4").split(",");
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new",
  args: ["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1.25", "--js-flags=--max-old-space-size=4096"] });

async function newPage(route) {
  const p = await b.newPage();
  await p.setViewport({ width: 1536, height: 864, deviceScaleFactor: 1.25 });
  for (let i = 0; i < 3; i++) {
    try { await p.goto(`${BASE}#/${route}`, { waitUntil: "networkidle2", timeout: 120000 }); break; }
    catch (e) { console.log("goto retry", i, e.message.slice(0, 80)); await sleep(1500); }
  }
  await sleep(1500);
  return p;
}
const setSeries = (p, id) => p.evaluate((sid) => {
  const sel = document.querySelector("#series-select");
  const set = Object.getOwnPropertyDescriptor(window.HTMLSelectElement.prototype, "value").set;
  set.call(sel, sid); sel.dispatchEvent(new Event("change", { bubbles: true }));
  return sel.selectedOptions[0].textContent;
}, id).catch(() => null);
const clickText = (p, re) => p.evaluate((s) => {
  const el = [...document.querySelectorAll("a,button,summary,span,label")].find((e) => new RegExp(s, "i").test(e.textContent) && e.children.length < 4);
  if (el) { el.scrollIntoView({ block: "center" }); el.click(); return true; } return false;
}, re).catch(() => false);
const scrollToText = (p, re, off = 60) => p.evaluate((s, o) => {
  const h = [...document.querySelectorAll("h2,h3,summary")].find((e) => new RegExp(s, "i").test(e.textContent));
  if (!h) return false;
  h.scrollIntoView({ block: "start", behavior: "instant" }); window.scrollBy(0, -o); return true;
}, re, off).catch(() => false);

async function record(p, name, durMs, fn) {
  const dir = `${OUT}/${name}`;
  fs.rmSync(dir, { recursive: true, force: true });
  fs.mkdirSync(dir, { recursive: true });
  await sleep(1200);
  const t0 = Date.now();
  let cap = true;
  const grab = (async () => {
    while (cap) {
      const slot = Math.floor((Date.now() - t0) / 250);
      try { await Promise.race([p.screenshot({ path: `${dir}/f-${String(slot).padStart(4, "0")}.jpg`, type: "jpeg", quality: 82 }), sleep(2000)]); } catch {}
    }
  })();
  try { await fn(); } catch (e) { console.log("warn", name, e.message.slice(0, 90)); }
  while (Date.now() - t0 < durMs) await sleep(200);
  cap = false;
  await grab;
  console.log(name, fs.readdirSync(dir).length, "frames", ((Date.now() - t0) / 1000).toFixed(1), "s");
}

if (WHICH.includes("s1")) {
  const p = await newPage("");
  await record(p, "s1-dashboard", 17000, async () => {
    await sleep(2200);
    await p.evaluate(() => window.scrollTo({ top: 240, behavior: "smooth" })).catch(() => {});
    await sleep(4200);
    await p.evaluate(() => window.scrollTo({ top: 420, behavior: "smooth" })).catch(() => {});
    await sleep(4200);
    await p.evaluate(() => window.scrollTo({ top: 0, behavior: "smooth" })).catch(() => {});
  });
  await p.close();
}

if (WHICH.includes("s4")) {
  const p = await newPage("draft");
  await p.waitForFunction(() => document.querySelector("#series-select"), { timeout: 120000 }).catch(() => {});
  await setSeries(p, "OE-S-2022-01-23-C9-CLG");
  await clickText(p, "Create session");
  await p.waitForFunction(() => /COUNTER-PICK/i.test(document.body.innerText), { timeout: 60000 }).catch(() => {});
  console.log("s4 warm");
  await record(p, "s4-draft-counter", 21000, async () => {
    await scrollToText(p, "3 · Recommendations", 10); await sleep(7000);
    await scrollToText(p, "1 · Session", 20); await sleep(800);
    await setSeries(p, "OE-S-2022-04-09-C9-GG"); await sleep(4600);
    await scrollToText(p, "3 · Recommendations", 10); await sleep(7000);
  });
  const gg = await p.evaluate(() => /COUNTER-PICK Golden Guardians/i.test(document.body.innerText)).catch(() => false);
  console.log("s4 GG counters visible:", gg);
  await p.close();
}

if (WHICH.includes("s5")) {
  const p = await newPage("draft");
  await p.waitForFunction(() => document.querySelector("#series-select"), { timeout: 120000 }).catch(() => {});
  await setSeries(p, "OE-S-2022-01-23-C9-CLG");
  await clickText(p, "Create session");
  await sleep(6000);
  await record(p, "s5-pickcheck", 10700, async () => {
    await scrollToText(p, "2 · Used champions", 20); await sleep(500);
    await p.evaluate(() => {
      const s = document.querySelector("#champ-search"); s.focus();
      const set = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value").set;
      set.call(s, "Aatrox"); s.dispatchEvent(new Event("input", { bubbles: true }));
    }).catch(() => {});
    await sleep(1200);
    await p.evaluate(() => { const el = [...document.querySelectorAll("button")].find((e) => /^Aatrox/.test(e.textContent.trim())); if (el) { el.scrollIntoView({ block: "center" }); el.click(); } }).catch(() => {});
    await sleep(1500);
    await clickText(p, "Save used champions"); await sleep(1500);
    await p.evaluate(() => {
      const sel = document.querySelector("#try-champion");
      const opt = [...sel.options].find((o) => /aatrox/i.test(o.textContent));
      const set = Object.getOwnPropertyDescriptor(window.HTMLSelectElement.prototype, "value").set;
      set.call(sel, opt.value); sel.dispatchEvent(new Event("change", { bubbles: true }));
      sel.scrollIntoView({ block: "center" });
    }).catch(() => {});
    await sleep(1200);
    await clickText(p, "Check pick");
    await p.waitForFunction(() => /pick rejected/i.test(document.body.innerText), { timeout: 60000 }).catch(() => {});
    await sleep(1600);
  });
  await p.close();
}

if (WHICH.includes("s8")) {
  const p = await newPage("evidence");
  await sleep(2000);
  await record(p, "s8-evidence", 13400, async () => {
    await scrollToText(p, "Match selector", 40); await sleep(1200);
    const picked = await p.evaluate(() => {
      const sel = document.querySelector("#match-select");
      const opt = [...sel.options].find((o) => o.value);
      const set = Object.getOwnPropertyDescriptor(window.HTMLSelectElement.prototype, "value").set;
      set.call(sel, opt.value); sel.dispatchEvent(new Event("change", { bubbles: true }));
      return opt.value;
    }).catch(() => null);
    console.log("match:", picked);
    await sleep(3000);
    await p.evaluate(() => window.scrollBy({ top: 320, behavior: "smooth" })).catch(() => {});
    await sleep(7000);
  });
  await p.close();
}

if (WHICH.includes("s2")) {
  const p = await newPage("radar");
  await sleep(2000);
  await record(p, "s2-radar", 16740, async () => {
    await scrollToText(p, "Tactical fingerprint", 40); await sleep(9000);
    await p.evaluate(() => window.scrollBy({ top: 300, behavior: "smooth" })).catch(() => {});
    await sleep(6000);
  });
  await p.close();
}
if (WHICH.includes("s3")) {
  const p = await newPage("radar");
  await sleep(1500);
  await record(p, "s3-macro", 12000, async () => { await scrollToText(p, "Macro tendencies", 60); await sleep(5000); await p.evaluate(() => window.scrollBy({ top: 300, behavior: "smooth" })).catch(() => {}); await sleep(6000); });
  await p.close();
}
if (WHICH.includes("s7")) {
  const p = await newPage("draft");
  await sleep(2000);
  await record(p, "s7-datasets", 14000, async () => {
    await p.evaluate(() => window.scrollTo({ top: 0, behavior: "smooth" })).catch(() => {});
    await sleep(1200);
    await p.evaluate(() => { const el = [...document.querySelectorAll("button")].find((e) => /SYNTHETIC/i.test(e.textContent)); if (el) el.click(); }).catch(() => {});
    await sleep(2200);
    await scrollToText(p, "Draft Lab", 30); await sleep(1200);
    await p.evaluate(() => { const el = [...document.querySelectorAll("button")].find((e) => /^REAL/i.test(e.textContent)); if (el) el.click(); }).catch(() => {});
    await sleep(2200);
    await p.evaluate(() => window.scrollTo({ top: 0, behavior: "smooth" })).catch(() => {});
    await sleep(1400);
  });
  await p.close();
}

if (WHICH.includes("s6")) {
  const p = await newPage("draft");
  await sleep(2500);
  await record(p, "s6-winprob", 12000, async () => {
    await scrollToText(p, "Win probability", 40); await sleep(4500);
    await p.evaluate(() => window.scrollBy({ top: 380, behavior: "smooth" })).catch(() => {});
    await sleep(6000);
  });
  await p.close();
}

await Promise.race([b.close(), sleep(5000)]);
console.log("done", WHICH.join(","));
