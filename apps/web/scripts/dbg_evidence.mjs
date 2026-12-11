import http from "node:http";
import { readFile } from "node:fs/promises";
import path from "node:path";
import puppeteer from "puppeteer-core";
const DIST="/home/sandbox/draftdna/apps/web/dist";
const MIME={".html":"text/html",".js":"text/javascript",".css":"text/css",".json":"application/json",".zip":"application/zip",".png":"image/png",".svg":"image/svg+xml"};
const srv=http.createServer(async(req,res)=>{let u=decodeURIComponent(new URL(req.url,"http://x").pathname);if(u==="/"||u==="/draftdna/"||u==="/draftdna")u="/draftdna/index.html";let f=path.join(DIST,u.replace(/^\/draftdna/,"")||"/index.html");let body;try{body=await readFile(f);}catch{body=await readFile(path.join(DIST,"index.html"));f="index.html";}res.writeHead(200,{"content-type":MIME[path.extname(f)]??"application/octet-stream"});res.end(body);});
await new Promise(r=>srv.listen(4182,r));
const b=await puppeteer.launch({executablePath:"/usr/bin/google-chrome",headless:"new",args:["--no-sandbox"]});
const p=await b.newPage(); await p.setViewport({width:390,height:844,isMobile:true,hasTouch:true});
await p.goto("http://127.0.0.1:4182/draftdna/#/evidence",{waitUntil:"networkidle2",timeout:120000});
await new Promise(r=>setTimeout(r,4000));
console.log(JSON.stringify(await p.evaluate(()=>{
  const sec=[...document.querySelectorAll("section")].sort((a,b)=>b.getBoundingClientRect().width-a.getBoundingClientRect().width)[0];
  const chain=[];
  let el=sec;
  const walk=(node,depth)=>{
    for(const c of node.children){
      const rc=c.getBoundingClientRect();
      if(rc.width>380) chain.push(`${" ".repeat(depth)}${c.tagName.toLowerCase()}.${(c.className||"").toString().slice(0,40)} w=${Math.round(rc.width)} minW=${getComputedStyle(c).minWidth}`);
      if(depth<6) walk(c,depth+1);
    }
  };
  walk(sec,0);
  return {secW:Math.round(sec.getBoundingClientRect().width), secMinW:getComputedStyle(sec).minWidth, chain:chain.slice(0,14)};
}),null,1));
await b.close(); srv.close();
