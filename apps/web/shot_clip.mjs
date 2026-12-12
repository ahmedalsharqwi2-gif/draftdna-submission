import puppeteer from "puppeteer-core";
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox","--window-size=1920,1080"] });
const p = await b.newPage();
await p.setViewport({ width:1920, height:1080, deviceScaleFactor:1 });
await p.goto("https://ahmedalsharqwi2-gif.github.io/draftdna/#/radar", { waitUntil:"networkidle2", timeout:120000 });
await p.waitForFunction(()=>document.body.innerText.toLowerCase().includes("no precomputed briefing"),{timeout:90000});
const box = await p.evaluate(() => {
  const all=[...document.querySelectorAll("div,section")].filter(e=>/coaching brief/i.test(e.innerText||"") && /no precomputed briefing/i.test(e.innerText||""));
  const el=all.sort((a,b)=>a.innerText.length-b.innerText.length)[0];
  if(!el) return null;
  el.scrollIntoView({block:"center"});
  const r=el.getBoundingClientRect();
  return {x:Math.max(0,r.x-8), y:Math.max(0,r.y-8+window.scrollY), width:Math.min(1900,r.width+16), height:Math.min(1000,r.height+16), text:el.innerText};
});
console.log(JSON.stringify(box ? {x:box.x,y:box.y,width:box.width,height:box.height} : null));
if(box){ console.log("TEXT:", box.text.replace(/\n+/g," | ")); await p.screenshot({path:"/downloads/_verify_v3_notice.png", clip:{x:box.x,y:box.y,width:box.width,height:box.height}}); }
await b.close();
