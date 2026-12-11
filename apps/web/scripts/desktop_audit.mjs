import puppeteer from "puppeteer-core";
const BASE = "https://ahmedalsharqwi2-gif.github.io/draftdna/";
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox"] });
const p = await b.newPage(); await p.setViewport({ width: 1536, height: 864 });
for (const r of ["", "radar", "draft", "evidence"]) {
  await p.goto(BASE + "#/" + r, { waitUntil: "networkidle2", timeout: 120000 });
  await p.waitForFunction(() => document.querySelectorAll("section").length > 0 && !/Loading the draft engine/i.test(document.body.innerText), { timeout: 120000 }).catch(() => {});
  await new Promise((x) => setTimeout(x, 4000));
  const out = await p.evaluate(() => {
    const clipped = [];
    for (const el of document.querySelectorAll("body *")) {
      const rc = el.getBoundingClientRect();
      if (rc.width < 40 || rc.height < 8) continue;
      if (rc.left < -1) clipped.push({ tag: el.tagName.toLowerCase(), cls: String(el.className).slice(0, 45), left: Math.round(rc.left), w: Math.round(rc.width), txt: (el.innerText || "").slice(0, 24).replace(/\s+/g, " ") });
    }
    const scrolled = [...document.querySelectorAll("*")].filter((e) => e.scrollLeft > 0).map((e) => ({ tag: e.tagName.toLowerCase(), cls: String(e.className).slice(0, 40), sl: Math.round(e.scrollLeft) }));
    const secs = [...document.querySelectorAll("section")].map((s) => ({ t: (s.querySelector("h2")?.textContent || "?").slice(0, 30), chars: s.innerText.replace(/\s+/g, " ").trim().length }));
    const texts = [...document.querySelectorAll("svg text")].map((t) => { const rc = t.getBoundingClientRect(); return { s: t.textContent, x: Math.round(rc.left), y: Math.round(rc.top), w: Math.round(rc.width) }; });
    return { clipped: clipped.slice(0, 6), clippedCount: clipped.length, scrolled, secs, svgTexts: texts.slice(0, 24), svgCount: texts.length };
  });
  console.log("/" + r, JSON.stringify(out));
}
await b.close();
