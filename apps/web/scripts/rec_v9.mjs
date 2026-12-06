import puppeteer from "puppeteer-core";
import fs from "node:fs";
const BASE="http://127.0.0.1:4173", OUT="/tmp/draftdna-video9";
fs.mkdirSync(OUT,{recursive:true});
const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
const b=await puppeteer.launch({executablePath:"/usr/bin/google-chrome",headless:"new",args:["--no-sandbox","--disable-dev-shm-usage","--hide-scrollbars","--force-device-scale-factor=1"]});
const page=await b.newPage(); await page.setViewport({width:1280,height:720});
const zoom=(z)=>page.evaluate((v)=>{document.body.style.zoom=String(v);},z);
const click=(re)=>page.evaluate((s)=>{const el=[...document.querySelectorAll("a,button,summary,span")].find((e)=>new RegExp(s,"i").test(e.textContent)&&e.children.length<4);if(el){el.scrollIntoView({block:"center"});el.click();return true;}return false;},re);
const scrollToText=(re,off)=>page.evaluate((s,o)=>{const h=[...document.querySelectorAll("h2,h3,summary,div")].find(e=>new RegExp(s,"i").test(e.textContent)&&e.children.length<3);if(h)window.scrollTo({top:h.getBoundingClientRect().top+window.scrollY-o,behavior:"smooth"});return !!h;},re,off);
async function record(name,minMs,fn){
  const dir=`${OUT}/${name}`; fs.rmSync(dir,{recursive:true,force:true}); fs.mkdirSync(dir,{recursive:true});
  await sleep(2200);
  const t0=Date.now(); let cap=true;
  const g=(async()=>{while(cap){const slot=Math.floor((Date.now()-t0)/250);try{await Promise.race([page.screenshot({path:`${dir}/f-${String(slot).padStart(4,"0")}.jpg`,type:"jpeg",quality:82}),sleep(2000)]);}catch(e){}}})();
  try{await fn();}catch(e){console.log("warn",e.message)}
  while(Date.now()-t0<minMs) await sleep(250);
  cap=false; await g; console.log(name,fs.readdirSync(dir).length);
}
// Radar, zoomed: chart fills the frame, axes readable at 720p
await page.goto(`${BASE}/#/radar`,{waitUntil:"networkidle0"});
await record("radar-zoom",13500,async()=>{
  await zoom(1.5); await sleep(1800);
  await scrollToText("Tactical fingerprint",60); await sleep(4200);   // dwell on the radar chart
  await scrollToText("Patch splits",80); await sleep(2600);                 // patch splits row
  await scrollToText("Weakness detector",60); await sleep(2800);            // weakness detector panel
});
// Evidence chips, zoomed: ids readable, then the click on M0001
await page.goto(`${BASE}/#/evidence`,{waitUntil:"networkidle0"});
await record("evidence-zoom",11125,async()=>{
  await zoom(1.5); await sleep(1500);
  await scrollToText("Evidence ids",70); await sleep(4200);              // dwell on the id chips
  await click("M0001"); await sleep(2600);                            // the click, match loads
  await scrollToText("MATCH M0001",80); await sleep(2200);            // match header + panels
});
await Promise.race([b.close(),sleep(4000)]); process.exit(0);
