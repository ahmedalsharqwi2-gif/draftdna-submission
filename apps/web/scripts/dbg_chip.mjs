import puppeteer from "puppeteer-core";
const b=await puppeteer.launch({executablePath:"/usr/bin/google-chrome",headless:"new",args:["--no-sandbox"]});
const p=await b.newPage(); await p.setViewport({width:1400,height:900});
await p.goto("https://ahmedalsharqwi2-gif.github.io/draftdna/#/draft",{waitUntil:"networkidle2",timeout:120000});
await new Promise(r=>setTimeout(r,3500));
console.log(JSON.stringify(await p.evaluate(()=>{
  const chips=[...document.querySelectorAll('span[role="group"][aria-label="Choose dataset"] button')].map(b=>({t:b.textContent.trim(), pressed:b.getAttribute("aria-pressed")}));
  const tag=[...document.querySelectorAll("span")].map(s=>s.textContent).find(t=>/DATA:/.test(t||""));
  return {chips, tag};
})));
await b.close();
