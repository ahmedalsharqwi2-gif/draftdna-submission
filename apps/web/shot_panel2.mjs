import puppeteer from "puppeteer-core";
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox","--window-size=1920,1080"] });
const p = await b.newPage();
await p.setViewport({ width:1920, height:1080, deviceScaleFactor:1 });
await p.goto("https://ahmedalsharqwi2-gif.github.io/draftdna/#/radar", { waitUntil:"networkidle2", timeout:120000 });
await p.waitForFunction(()=>document.body.innerText.toLowerCase().includes("no precomputed briefing"),{timeout:90000});
const ok = await p.evaluate(() => {
  const panels=[...document.querySelectorAll("div")].filter(e=>/^coaching brief/i.test(e.innerText||""));
  const el=panels.sort((a,b)=>a.innerText.length-b.innerText.length)[0];
  if(!el) return false;
  el.id="briefpanel"; el.scrollIntoView({block:"center"}); return true;
});
console.log("tagged:", ok);
await new Promise(r=>setTimeout(r,1500));
const el = await p.$("#briefpanel");
if (el) { await el.screenshot({ path: "/downloads/_verify_v3_panel.png" }); console.log("panel text:", (await el.evaluate(e=>e.innerText)).replace(/\n+/g," | ")); }
await p.screenshot({ path: "/downloads/_verify_v3_scrolled.png" });
await b.close();
