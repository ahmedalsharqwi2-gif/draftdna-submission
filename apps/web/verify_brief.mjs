import puppeteer from "puppeteer-core";
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox","--window-size=1920,1080"] });
const p = await b.newPage();
await p.setViewport({ width:1920, height:1080, deviceScaleFactor:1 });
await p.goto("https://ahmedalsharqwi2-gif.github.io/draftdna/", { waitUntil:"networkidle2", timeout:120000 });
await p.waitForFunction(()=>document.body.innerText.includes("DATA: REAL"),{timeout:90000});
await p.evaluate(()=>{const el=[...document.querySelectorAll("a,button")].find(e=>/team\s*radar/i.test(e.innerText||"")); if(el) el.click();});
await new Promise(r=>setTimeout(r,4000));
const out = await p.evaluate(() => {
  const panels=[...document.querySelectorAll("div")].filter(e=>/^Coaching brief/.test(e.innerText||""));
  const el=panels.sort((a,b)=>a.innerText.length-b.innerText.length)[0];
  return el ? el.innerText.replace(/\n+/g," | ") : "PANEL NOT FOUND";
});
console.log("COACHING BRIEF PANEL:", out);
const html = await p.evaluate(() => {
  const panels=[...document.querySelectorAll("div")].filter(e=>/^Coaching brief/.test(e.innerText||""));
  const el=panels.sort((a,b)=>a.innerText.length-b.innerText.length)[0];
  return el ? el.innerHTML.length : -1;
});
console.log("innerHTML chars:", html);
await b.close();
