// Live 390px proof: the DEPLOYED site, measured and screenshotted on a phone viewport.
import puppeteer from "puppeteer-core";
const BASE = "https://ahmedalsharqwi2-gif.github.io/draftdna/";
const OUT = "/downloads";
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox"] });
const p = await b.newPage();
await p.setViewport({ width: 390, height: 844, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
const measure = () => p.evaluate(() => {
  const vw = document.documentElement.clientWidth;
  let wide = 0;
  for (const el of document.querySelectorAll("body *")) {
    const rc = el.getBoundingClientRect();
    if (rc.right > vw + 1 && !el.closest("nav[aria-label='Primary']")) wide++;
  }
  return { docWidth: document.documentElement.scrollWidth, vw, overflowing: wide };
});
for (const r of ["/", "/radar", "/draft", "/evidence"]) {
  await p.goto(`${BASE}#${r}`, { waitUntil: "networkidle2", timeout: 120000 });
  await new Promise((x) => setTimeout(x, 3000));
  console.log(r, JSON.stringify(await measure()));
  if (r === "/radar") {
    const panel = await p.$("section[aria-labelledby='panel-tactical-fingerprint']");
    if (panel) await panel.screenshot({ path: `${OUT}/live-mobile-radar.png` });
  }
  if (r === "/evidence") await p.screenshot({ path: `${OUT}/live-mobile-evidence.png`, fullPage: true });
  if (r === "/draft") {
    const header = await p.$("header");
    if (header) await header.screenshot({ path: `${OUT}/live-mobile-nav.png` });
    await p.evaluate(() => [...document.querySelectorAll("button")].find((e) => /SYNTHETIC/i.test(e.textContent))?.click());
    await new Promise((x) => setTimeout(x, 2000));
    await p.evaluate(() => [...document.querySelectorAll("button")].find((e) => /Create session|Restart session/i.test(e.textContent))?.click());
    await p.waitForFunction(() => /heuristic, not probability/i.test(document.body.innerText), { timeout: 240000 });
    await new Promise((x) => setTimeout(x, 2000));
    console.log("  after session", JSON.stringify(await measure()));
    const sizes = await p.evaluate(() => {
      const out = [];
      for (const btn of document.querySelectorAll("button")) {
        const t = (btn.textContent || "").trim();
        if (!/^(pick|ban|Accept|Reject|Modify)$/.test(t) && !/SYNTHETIC|REAL/i.test(t)) continue;
        const rc = btn.getBoundingClientRect();
        out.push(`${t.slice(0, 18)} ${Math.round(rc.width)}x${Math.round(rc.height)}`);
      }
      return out.slice(0, 8);
    });
    console.log("  taps:", JSON.stringify(sizes));
    const secs = await p.$$("section");
    for (const sec of secs) {
      const t = await sec.evaluate((e) => e.querySelector("h2")?.textContent || "");
      if (/Recommendations/i.test(t)) await sec.screenshot({ path: `${OUT}/live-mobile-recs.png` });
      if (/Session/i.test(t)) await sec.screenshot({ path: `${OUT}/live-mobile-session.png` });
    }
    await p.screenshot({ path: `${OUT}/live-mobile-draft.png`, fullPage: true });
  }
}
await b.close();
