import puppeteer from "puppeteer-core";
import fs from "node:fs";
const BASE="http://127.0.0.1:4173", API="http://127.0.0.1:8000", OUT="/tmp/draftdna-video3";
fs.mkdirSync(OUT,{recursive:true});
const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
const b=await puppeteer.launch({executablePath:"/usr/bin/google-chrome",headless:"new",args:["--no-sandbox","--disable-dev-shm-usage","--hide-scrollbars","--force-device-scale-factor=1"]});
const page=await b.newPage(); await page.setViewport({width:1280,height:720});
const click=(re)=>page.evaluate((s)=>{const el=[...document.querySelectorAll("a,button,summary,span")].find((e)=>new RegExp(s,"i").test(e.textContent)&&e.children.length<4);if(el){el.scrollIntoView({block:"center"});el.click();return true;}return false;},re);
async function record(name,minMs,nav,fn){
  const dir=`${OUT}/${name}`; fs.rmSync(dir,{recursive:true,force:true}); fs.mkdirSync(dir,{recursive:true});
  await nav(); await sleep(2000);
  const t0=Date.now(); let cap=true;
  const g=(async()=>{while(cap){const slot=Math.floor((Date.now()-t0)/250);try{await Promise.race([page.screenshot({path:`${dir}/f-${String(slot).padStart(4,"0")}.jpg`,type:"jpeg",quality:80}),sleep(2000)]);}catch(e){}}})();
  try{await fn();}catch(e){console.log("warn",e.message)}
  while(Date.now()-t0<minMs) await sleep(250);
  cap=false; await g; console.log(name,fs.readdirSync(dir).length);
}
const scrollToText=(re,off)=>page.evaluate((s,o)=>{const h=[...document.querySelectorAll("h2,h3,div")].find(e=>new RegExp(s,"i").test(e.textContent)&&e.children.length<3);if(h)window.scrollTo({top:h.getBoundingClientRect().top+window.scrollY-o,behavior:"smooth"});return !!h;},re,off);

// Scene 4: evidence list -> visible click on M0001 -> match panels incl. draft sequence + player stat lines
await record("s4-evidence",15500,()=>page.goto(`${BASE}/#/evidence`,{waitUntil:"networkidle0"}),async()=>{
  await scrollToText("EVIDENCE IDS",80); await sleep(2500);          // dwell on the id chips
  await click("M0001"); await sleep(3000);                            // the click, then match loads
  await scrollToText("MATCH M0001",70); await sleep(1500);
  await scrollToText("Objective timeline",70); await sleep(1800);
  await scrollToText("Gold difference",70); await sleep(1500);
  await scrollToText("Draft sequence",70); await sleep(2200);
  await scrollToText("Player stat lines",70); await sleep(2500);
});

// Scene 5: draft lab flow (same as record_walkthrough 05) - now with 1-decimal scores
await record("s5-draftlab",24000,()=>page.goto(`${BASE}/#/draft`,{waitUntil:"networkidle0"}),async()=>{
  await click("Create session"); await sleep(3500);
  await page.evaluate(()=>document.querySelectorAll("button[aria-pressed]")[0]?.click()); await sleep(900);
  await page.evaluate(()=>document.querySelectorAll("button[aria-pressed]")[1]?.click()); await sleep(900);
  await click("Save used champions"); await sleep(3000);
  const used=await page.evaluate(()=>document.body.innerText.match(/(\d+) used/)?.[1]);
  console.log(`s5-draftlab: ${used} used before Try a pick`);
  const opt=await page.$$eval("#try-champion option",(o)=>o.find((x)=>/ - used$/.test(x.textContent))?.value);
  if(opt){
    await page.select("#try-champion",opt);
    await page.evaluate(()=>document.querySelector("#try-champion")?.scrollIntoView({behavior:"smooth",block:"center"}));
    await sleep(1200);
    await click("Check pick");
    await page.waitForFunction(()=>/pick rejected/i.test(document.body.innerText),{timeout:30000}).catch(()=>{});
    await sleep(4000);
  }
});

// Scene 6c: report with explicit opponent TM6 (Quillstone) so title matches the demo session
await record("s6-report",5000,()=>page.goto(`${API}/teams/TM1/report?format=html&opponent_id=TM6`,{waitUntil:"networkidle0"}),async()=>{
  await sleep(1500); await page.evaluate(()=>window.scrollTo({top:500,behavior:"smooth"})); await sleep(2500);
});
await Promise.race([b.close(),sleep(4000)]); process.exit(0);
