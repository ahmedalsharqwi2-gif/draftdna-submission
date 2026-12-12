// Mobile width diagnostic: 390px viewport, every route. Reports document width and the
// elements that push past the viewport, so the fix targets the real cause.
import puppeteer from "puppeteer-core";

const BASE = process.env.BASE ?? "https://ahmedalsharqwi2-gif.github.io/draftdna-submission/";
const ROUTES = ["/", "/radar", "/draft", "/evidence"];

const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox"] });
const p = await b.newPage();
await p.setViewport({ width: 390, height: 844, deviceScaleFactor: 1, isMobile: true, hasTouch: true });

for (const r of ROUTES) {
  await p.goto(`${BASE}#${r}`, { waitUntil: "networkidle2", timeout: 120000 });
  await new Promise((x) => setTimeout(x, 3000));
  const info = await p.evaluate(() => {
    const vw = document.documentElement.clientWidth;
    const wide = [];
    for (const el of document.querySelectorAll("body *")) {
      const rc = el.getBoundingClientRect();
      if (rc.width > vw + 1 || rc.right > vw + 1) {
        wide.push({
          tag: el.tagName.toLowerCase(),
          cls: (el.className || "").toString().slice(0, 70),
          w: Math.round(rc.width),
          right: Math.round(rc.right),
          text: (el.textContent || "").trim().slice(0, 40),
        });
      }
    }
    return {
      docWidth: document.documentElement.scrollWidth,
      vw,
      count: wide.length,
      wide: wide.slice(0, 12),
    };
  });
  console.log(`\n===== ${r} doc=${info.docWidth} vw=${info.vw} offenders=${info.count}`);
  info.wide.forEach((w) => console.log(`  ${w.tag} w=${w.w} right=${w.right} [${w.cls}] "${w.text}"`));
}
await b.close();
