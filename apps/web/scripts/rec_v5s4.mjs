import puppeteer from "puppeteer-core";
import fs from "node:fs";
const BASE="http://127.0.0.1:4173", OUT="/tmp/draftdna-video3";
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
const scrollToH=(re,off)=>page.evaluate((s,o)=>{const h=[...document.querySelectorAll("h2,h3")].find(e=>new RegExp(s,"i").test(e.textContent));if(h)window.scrollTo({top:h.getBoundingClientRect().top+window.scrollY-o,behavior:"smooth"});return !!h;},re,off);
await record("s4-evidence",15500,()=>page.goto(`${BASE}/#/evidence`,{waitUntil:"networkidle0"}),async()=>{
  await scrollToH("EVIDENCE IDS",80); await sleep(2500);
  await click("M0001"); await sleep(3000);
  await scrollToH("MATCH M0001",70); await sleep(1500);
  await scrollToH("Objective timeline",70); await sleep(1800);
  await scrollToH("Gold difference",70); await sleep(1500);
  await scrollToH("Draft sequence",70); await sleep(2200);
  await scrollToH("Player stat lines",70); await sleep(2500);
});
await Promise.race([b.close(),sleep(4000)]); process.exit(0);
