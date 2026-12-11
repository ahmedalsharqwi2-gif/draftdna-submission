import puppeteer from "puppeteer-core";
import fs from "fs";
const BASE="https://ahmedalsharqwi2-gif.github.io/draftdna/";
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox","--window-size=1920,1080"] });
const cap = async (dir, seconds, act) => {
  fs.rmSync(dir,{recursive:true,force:true}); fs.mkdirSync(dir,{recursive:true});
  const t0=Date.now(); let i=0; const marks=[];
  while (Date.now()-t0 < seconds*1000) {
    if (act) await act(Date.now()-t0, i);
    await p.screenshot({ path: `${dir}/f-${String(i).padStart(4,"0")}.jpg`, type:"jpeg", quality:92 });
    i++;
  }
  console.log(dir, "frames", i, "span", (Date.now()-t0));
};
const p = await b.newPage();
await p.setViewport({ width:1920, height:1080, deviceScaleFactor:1 });

// scene 2: dashboard
await p.goto(BASE, { waitUntil:"networkidle2", timeout:120000 });
await p.waitForFunction(()=>document.body.innerText.includes("DATA: REAL"),{timeout:90000});
await new Promise(r=>setTimeout(r,1500));
await cap("/tmp/vid5/frames/n2-dashboard", 17);

// scene 5: draft lab, snapshot -> in-browser transition
await p.goto(BASE, { waitUntil:"networkidle2", timeout:120000 });
await p.waitForFunction(()=>document.body.innerText.includes("Dashboard"),{timeout:60000});
await p.evaluate(()=>{const el=[...document.querySelectorAll("a,button")].find(e=>/draft\s*lab/i.test(e.innerText||"")); if(el) el.click();});
await new Promise(r=>setTimeout(r,3000));
await cap("/tmp/vid5/frames/n5-draftlab", 21, async (el) => {
  if (el > 2900 && el < 3200) {
    await p.evaluate(()=>{const b=[...document.querySelectorAll("button")].find(e=>/create session/i.test(e.innerText||"")); if(b) b.click();});
    await new Promise(r=>setTimeout(r,200));
  }
});

// scene 7: win probability panel with the source line
await p.evaluate(()=>{
  const els=[...document.querySelectorAll("div")].filter(e=>/PRE-GAME WIN PROBABILITY/i.test(e.innerText||""));
  const el=els.sort((a,b)=>a.innerText.length-b.innerText.length)[0];
  if(el) el.scrollIntoView({block:"start"});
  window.scrollBy(0,-90);
});
await new Promise(r=>setTimeout(r,800));
await cap("/tmp/vid5/frames/n7-winprob", 10);
await b.close();
