import puppeteer from "puppeteer-core";
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox", "--disable-dev-shm-usage"] });
const p = await b.newPage(); await p.setViewport({ width: 1536, height: 864 });
const fetched = [];
p.on("response", (r) => { const u = r.url(); if (/precomputed|engine\/|draft-engine/.test(u)) fetched.push(u.split("/").pop()); });
await p.goto("https://ahmedalsharqwi2-gif.github.io/draftdna/#/draft", { waitUntil: "domcontentloaded", timeout: 40000 });
await p.waitForFunction(() => document.querySelector("#series-select"), { timeout: 60000 });
const pre = await p.evaluate(() => ({
  series: document.querySelector("#series-select").value,
  realPressed: [...document.querySelectorAll("button")].filter((e) => /REAL|SYNTHETIC/i.test(e.textContent)).map((e) => e.textContent.trim().slice(0, 22) + ":" + (e.getAttribute("aria-pressed") ?? "-")),
}));
await p.evaluate(() => [...document.querySelectorAll("button")].find(e => /Create session/i.test(e.textContent))?.click());
await new Promise((r) => setTimeout(r, 5000));
const after = await p.evaluate(() => {
  const t = document.body.innerText.replace(/\s+/g, " ");
  const notice = (t.match(/Static demo build:[^.]{0,200}/) || ["NO NOTICE"])[0];
  const li = document.querySelector("ol > li");
  return { notice, firstRow: li ? li.innerText.replace(/\s+/g, " ").slice(0, 220) : "no rows", rows: document.querySelectorAll("ol > li").length };
});
console.log("pre:", JSON.stringify(pre));
console.log("after:", JSON.stringify(after));
console.log("fetched:", fetched.slice(0, 6).join(" "));
await b.close();
