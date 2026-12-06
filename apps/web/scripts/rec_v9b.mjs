import puppeteer from "puppeteer-core";
import fs from "node:fs";
const BASE="http://127.0.0.1:4173", OUT="/tmp/draftdna-video9";
const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
const b=await puppeteer.launch({executablePath:"/usr/bin/google-chrome",headless:"new",args:["--no-sandbox","--disable-dev-shm-usage","--hide-scrollbars","--force-device-scale-factor=1"]});
const page=await b.newPage(); await page.setViewport({width:1280,height:720});
const showPanel=(id)=>page.evaluate((i)=>{document.getElementById(i)?.scrollIntoView({block:"start",behavior:"smooth"});},id);
await page.goto(`${BASE}/#/radar`,{waitUntil:"networkidle0"});
const dir=`${OUT}/radar-zoom`; fs.rmSync(dir,{recursive:true,force:true}); fs.mkdirSync(dir,{recursive:true});
await sleep(2200);
await page.evaluate(()=>{document.body.style.zoom="1.35";});
const t0=Date.now(); let cap=true;
const g=(async()=>{while(cap){const slot=Math.floor((Date.now()-t0)/250);try{await Promise.race([page.screenshot({path:`${dir}/f-${String(slot).padStart(4,"0")}.jpg`,type:"jpeg",quality:82}),sleep(2000)]);}catch(e){}}})();
await sleep(2200);                                   // readable page top
await showPanel("panel-tactical-fingerprint"); await sleep(4800);   // radar chart fills the frame
await showPanel("panel-pick-style"); await sleep(2800);             // pick style bars
await showPanel("panel-weakness-detector"); await sleep(3200);      // weakness flags
while(Date.now()-t0<13500) await sleep(250);
cap=false; await g; console.log("radar-zoom",fs.readdirSync(dir).length);
await Promise.race([b.close(),sleep(4000)]); process.exit(0);
