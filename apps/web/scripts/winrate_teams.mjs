import puppeteer from "puppeteer-core";
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox"] });
const p = await b.newPage(); await p.setViewport({ width: 1280, height: 900 });
await p.goto("https://ahmedalsharqwi2-gif.github.io/draftdna/", { waitUntil: "networkidle2", timeout: 90000 });
await new Promise((r) => setTimeout(r, 5000));
const out = await p.evaluate(() => {
  const labels = [...document.querySelectorAll("canvas")].length;
  const caption = [...document.querySelectorAll("p")].map((x) => x.textContent).find((t) => /teams with at least/.test(t || "")) || "";
  return { labels, caption };
});
console.log(JSON.stringify(out));
await p.evaluate(() => { const s = [...document.querySelectorAll("section")].find((x) => /Team win rates/i.test(x.innerText.slice(0, 40))); s?.scrollIntoView({ block: "start" }); });
await new Promise((r) => setTimeout(r, 1200));
await p.screenshot({ path: "/downloads/winrate-final-1280.png" });
await b.close();
