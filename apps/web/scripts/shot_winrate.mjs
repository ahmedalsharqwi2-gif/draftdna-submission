import puppeteer from "puppeteer-core";
const BASE = "https://ahmedalsharqwi2-gif.github.io/draftdna/";
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox"] });
for (const [w, h, name] of [[1280, 900, "1280"], [390, 844, "390"]]) {
  const p = await b.newPage(); await p.setViewport({ width: w, height: h });
  await p.goto(BASE, { waitUntil: "networkidle2", timeout: 120000 });
  await new Promise((r) => setTimeout(r, 5000));
  await p.evaluate(() => { const s = [...document.querySelectorAll("section")].find((x) => /Team win rates/i.test(x.innerText.slice(0, 40))); s?.scrollIntoView({ block: "start" }); });
  await new Promise((r) => setTimeout(r, 1500));
  await p.screenshot({ path: `/downloads/winrate-after-${name}.png` });
  const cap = await p.evaluate(() => [...document.querySelectorAll("p")].map((x) => x.textContent).find((t) => /Top \d+ of \d+ teams/.test(t || "")) || "");
  console.log(name, "caption:", cap);
  await p.close();
}
await b.close();
