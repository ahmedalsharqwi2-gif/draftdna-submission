import puppeteer from "puppeteer-core";
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox","--window-size=1920,1080"] });
const p = await b.newPage();
await p.setViewport({ width:1920, height:1080, deviceScaleFactor:1 });
await p.goto("https://ahmedalsharqwi2-gif.github.io/draftdna/#/radar", { waitUntil:"networkidle2", timeout:120000 });
await p.waitForFunction(()=>document.body.innerText.toLowerCase().includes("no precomputed briefing"),{timeout:90000});
const handle = await p.evaluateHandle(() => {
  const panels=[...document.querySelectorAll("section,div")].filter(e=>/^Coaching brief/.test(e.innerText||""));
  return panels.sort((a,b)=>a.innerText.length-b.innerText.length)[0];
});
await handle.asElement().scrollIntoView();
await new Promise(r=>setTimeout(r,1200));
await handle.asElement().screenshot({ path: "/downloads/_verify_v3_panel.png" });
const t = await handle.asElement().evaluate(e=>e.innerText);
console.log(t);
await b.close();
