import puppeteer from "puppeteer-core";
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox","--window-size=1920,1080"] });
const p = await b.newPage();
await p.setViewport({ width:1920, height:1080, deviceScaleFactor:1 });
await p.goto("https://ahmedalsharqwi2-gif.github.io/draftdna/#/radar", { waitUntil:"networkidle2", timeout:120000 });
await p.waitForFunction(()=>document.body.innerText.toLowerCase().includes("coaching brief"),{timeout:90000});
for (const t of [10,20,35,50]) {
  await new Promise(r=>setTimeout(r, t===10?10000:15000));
  const txt = await p.evaluate(()=>document.body.innerText);
  const low = txt.toLowerCase();
  const i = low.indexOf("coaching brief");
  const seg = txt.slice(i, i+520).replace(/\n+/g," | ");
  console.log(`t=${t}s ::`, seg.slice(0,430));
  if (low.includes("no precomputed briefing")) { console.log("NOTICE PRESENT at t="+t+"s"); break; }
}
const txt2 = await p.evaluate(()=>document.body.innerText.toLowerCase());
console.log("FINAL has notice:", txt2.includes("no precomputed briefing"));
await p.screenshot({path:"/downloads/_verify_v3_cold.png"});
await b.close();
