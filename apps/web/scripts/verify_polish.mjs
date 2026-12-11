import puppeteer from "puppeteer-core";
const BASE = "https://ahmedalsharqwi2-gif.github.io/draftdna/";
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox"] });
const p = await b.newPage(); await p.setViewport({ width: 1280, height: 900 });
for (const r of ["radar", "evidence", ""]) {
  await p.goto(BASE + "#/" + r, { waitUntil: "networkidle2", timeout: 120000 });
  await new Promise((x) => setTimeout(x, 6000));
  const out = await p.evaluate(() => {
    const clip = [];
    for (const el of document.querySelectorAll("table,div")) {
      const rc = el.getBoundingClientRect();
      if (rc.width < 60) continue;
      let par = el.parentElement;
      while (par && par !== document.body) {
        const pr = par.getBoundingClientRect();
        if (/auto|scroll/.test(getComputedStyle(par).overflowX) && rc.left < pr.left - 1) { clip.push(el.tagName.toLowerCase() + "@" + Math.round(rc.left) + "<" + Math.round(pr.left)); break; }
        par = par.parentElement;
      }
    }
    const brief = [...document.querySelectorAll("section")].find((s) => /Coaching brief/i.test(s.innerText.slice(0, 40)));
    return { clipped: clip.slice(0, 4), briefText: brief ? brief.innerText.replace(/\s+/g, " ").slice(80, 300) : "n/a" };
  });
  console.log("/" + r, JSON.stringify(out));
}
await p.goto(BASE + "#/evidence", { waitUntil: "networkidle2" });
await new Promise((x) => setTimeout(x, 5000));
const ev = await p.evaluate(() => ({ filter: !!document.querySelector("#match-filter"), count: [...document.querySelectorAll("p")].map((x) => x.textContent).find((t) => /of \d+ matches/.test(t || "")) || "" }));
console.log("evidence:", JSON.stringify(ev));
await p.type("#match-filter", "Cloud9");
await new Promise((x) => setTimeout(x, 800));
console.log("after filter:", await p.evaluate(() => [...document.querySelectorAll("p")].map((x) => x.textContent).find((t) => /of \d+ matches/.test(t || "")) || ""));
await p.evaluate(() => { const s = [...document.querySelectorAll("section")].find((x) => /Team win rates/i.test(x.innerText.slice(0, 40))); s?.scrollIntoView({ block: "center" }); });
await p.goto(BASE + "#/", { waitUntil: "networkidle2" });
await new Promise((x) => setTimeout(x, 5000));
await p.evaluate(() => { const s = [...document.querySelectorAll("section")].find((x) => /Team win rates/i.test(x.innerText.slice(0, 40))); s?.scrollIntoView({ block: "start" }); });
await new Promise((x) => setTimeout(x, 1200));
await p.screenshot({ path: "/downloads/winrate-1280.png" });
await b.close();
