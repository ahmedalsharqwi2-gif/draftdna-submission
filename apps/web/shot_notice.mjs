import puppeteer from "puppeteer-core";
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox","--window-size=1920,1080"] });
const p = await b.newPage();
await p.setViewport({ width:1920, height:1080, deviceScaleFactor:1 });
await p.goto("https://ahmedalsharqwi2-gif.github.io/draftdna/#/radar", { waitUntil:"networkidle2", timeout:120000 });
await p.waitForFunction(()=>document.body.innerText.toLowerCase().includes("no precomputed briefing"),{timeout:90000});
await p.evaluate(() => {
  const el=[...document.querySelectorAll("div,p,span")].find(e=>/^No precomputed briefing/.test(e.innerText||"") && e.children.length===0);
  (el||document.body).scrollIntoView({block:"center"});
});
await new Promise(r=>setTimeout(r,1500));
await p.screenshot({ path: "/downloads/_verify_v3_notice.png" });
const y = await p.evaluate(()=>window.scrollY);
console.log("scrollY", y);
await b.close();
