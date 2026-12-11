import puppeteer from "puppeteer-core";
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox"] });
const p = await b.newPage();
await p.setViewport({ width: 390, height: 844, isMobile: true, hasTouch: true });
await p.goto("https://ahmedalsharqwi2-gif.github.io/draftdna/#/radar", { waitUntil: "networkidle2", timeout: 120000 });
await new Promise((x) => setTimeout(x, 3000));
console.log(JSON.stringify(await p.evaluate(() => {
  const out = [];
  for (const sec of document.querySelectorAll("section")) {
    const rc = sec.getBoundingClientRect();
    const scrollers = [...sec.querySelectorAll("div")].filter((d) => d.scrollWidth > d.clientWidth + 1)
      .map((d) => `${Math.round(d.clientWidth)}->${Math.round(d.scrollWidth)}`);
    out.push({ panel: (sec.querySelector("h2")?.textContent || "").slice(0, 28), w: Math.round(rc.width), right: Math.round(rc.right), innerScrollers: scrollers });
  }
  return out;
})));
await b.close();
