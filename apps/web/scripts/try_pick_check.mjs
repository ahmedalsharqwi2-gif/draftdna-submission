// Draft Lab "Try a pick": mark a champion used, check it, expect a Fearless rejection with alternatives.
import puppeteer from "puppeteer-core";
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox"] });
const p = await b.newPage(); await p.setViewport({ width: 1440, height: 1000 });
await p.goto("http://127.0.0.1:4173/#/draft", { waitUntil: "networkidle0" });
const click = (re) => p.evaluate((s) => [...document.querySelectorAll("button")].find((e) => new RegExp(s).test(e.textContent)).click(), re);
await click("Create session"); await new Promise((r) => setTimeout(r, 3500));
await p.evaluate(() => document.querySelectorAll("button[aria-pressed]")[0].click());
await click("Save used champions"); await new Promise((r) => setTimeout(r, 3500));
const opt = await p.$$eval("#try-champion option", (o) => o.find((x) => / - used$/.test(x.textContent))?.value);
await p.select("#try-champion", opt); await click("Check pick");
await p.waitForFunction(() => /pick rejected/.test(document.body.innerText), { timeout: 60000 });
console.log(await p.evaluate(() => [...document.querySelectorAll("[role=status]")].map((e) => e.innerText).filter((t) => /rejected/.test(t)).join(" | ")));
await p.screenshot({ path: process.env.SHOT ?? "/tmp/shots2/trypick.png", fullPage: true });
await b.close();
