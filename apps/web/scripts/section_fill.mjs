import puppeteer from "puppeteer-core";
const BASE = "https://ahmedalsharqwi2-gif.github.io/draftdna/";
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox"] });
const p = await b.newPage(); await p.setViewport({ width: 390, height: 1000 });
for (const r of ["radar", "draft"]) {
  await p.goto(BASE + "#/" + r, { waitUntil: "networkidle2", timeout: 180000 });
  await p.waitForFunction(() => document.querySelectorAll("section").length > 0 && !/Loading the draft engine/i.test(document.body.innerText), { timeout: 180000 }).catch(() => {});
  await new Promise((x) => setTimeout(x, 6000));
  const secs = await p.evaluate(() => [...document.querySelectorAll("section")].map((s) => ({ t: (s.querySelector("h2")?.textContent || "?").slice(0, 40), chars: s.innerText.replace(/\s+/g, " ").trim().length })));
  console.log("/" + r, JSON.stringify(secs));
}
await b.close();
