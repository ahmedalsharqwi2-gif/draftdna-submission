import puppeteer from "puppeteer-core";
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox","--window-size=1920,1080"] });
const p = await b.newPage();
await p.setViewport({ width: 1920, height: 1080, deviceScaleFactor: 1 });
await p.goto("https://ahmedalsharqwi2-gif.github.io/draftdna/", { waitUntil: "networkidle2", timeout: 120000 });
await p.waitForFunction(() => document.body.innerText.includes("Dashboard"), { timeout: 60000 });
await p.evaluate(() => { const el=[...document.querySelectorAll("a,button")].find(e=>/draft\s*lab/i.test(e.innerText||"")); if(el) el.click(); });
const grab = async (tag) => {
  const lines = await p.evaluate(() => document.body.innerText.split("\n").map(s=>s.trim()).filter(s=>/MOCK|SESSION|SNAPSHOT|ENGINE|snapshot/i.test(s)));
  console.log(tag, JSON.stringify(lines.slice(0,6)));
};
await new Promise(r=>setTimeout(r,3000));
await grab("t=3s (before session)");
await p.evaluate(() => { const b=[...document.querySelectorAll("button")].find(e=>/create session/i.test(e.innerText||"")); if(b) b.click(); });
const t0=Date.now();
for (let k=0;k<12;k++){ await new Promise(r=>setTimeout(r,3000)); await grab("t="+Math.round((Date.now()-t0)/1000)+"s"); }
await b.close();
