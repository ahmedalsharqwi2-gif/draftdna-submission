import puppeteer from "puppeteer-core";
import fs from "node:fs";
const BASE="http://127.0.0.1:4173", API="http://127.0.0.1:8000", OUT="/tmp/draftdna-video2";
fs.mkdirSync(OUT,{recursive:true});
const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
const b=await puppeteer.launch({executablePath:"/usr/bin/google-chrome",headless:"new",args:["--no-sandbox","--disable-dev-shm-usage","--hide-scrollbars","--force-device-scale-factor=1"]});
const page=await b.newPage(); await page.setViewport({width:1280,height:720});
async function record(name,minMs,nav,fn){
  const dir=`${OUT}/${name}`; fs.rmSync(dir,{recursive:true,force:true}); fs.mkdirSync(dir,{recursive:true});
  await nav(); await sleep(2000);
  const t0=Date.now(); let cap=true;
  const g=(async()=>{while(cap){const slot=Math.floor((Date.now()-t0)/250);try{await Promise.race([page.screenshot({path:`${dir}/f-${String(slot).padStart(4,"0")}.jpg`,type:"jpeg",quality:80}),sleep(2000)]);}catch(e){}}})();
  try{await fn();}catch(e){console.log("warn",e.message)}
  while(Date.now()-t0<minMs) await sleep(250);
  cap=false; await g; console.log(name,fs.readdirSync(dir).length);
}
const scrollToH=(re,off)=>page.evaluate((s,o)=>{const h=[...document.querySelectorAll("h2")].find(e=>new RegExp(s,"i").test(e.textContent));if(h)window.scrollTo({top:h.getBoundingClientRect().top+window.scrollY-o,behavior:"smooth"});return !!h;},re,off);
await record("a-analyst",7500,()=>page.goto(`${BASE}/#/radar`,{waitUntil:"networkidle0"}),async()=>{
  await sleep(300); await scrollToH("Analyst \\(rule",90); await sleep(3800);
  await page.evaluate(()=>window.scrollBy({top:260,behavior:"smooth"})); await sleep(3000);});
await record("b-links",3750,()=>page.goto(`${BASE}/#/radar`,{waitUntil:"networkidle0"}),async()=>{
  await scrollToH("Coaching brief",70); await sleep(3000);});
await record("c-report",4000,()=>page.goto(`${API}/teams/TM1/report?format=html`,{waitUntil:"networkidle0"}),async()=>{
  await sleep(1500); await page.evaluate(()=>window.scrollTo({top:500,behavior:"smooth"})); await sleep(2000);});
await Promise.race([b.close(),sleep(4000)]); process.exit(0);
