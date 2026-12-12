import puppeteer from "puppeteer-core";
const BASE = "https://ahmedalsharqwi2-gif.github.io/draftdna/";
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox", "--disable-application-cache"], userDataDir: "/tmp/coldprofile-" + Date.now() });
const p = await b.newPage();
await p.setCacheEnabled(false);
await p.setViewport({ width: 390, height: 844 });
const t0 = Date.now();
let sawNa = false, firstNumber = null;
const seen = [];
await p.goto(BASE, { waitUntil: "domcontentloaded", timeout: 120000 });
for (let i = 0; i < 40; i++) {
  const st = await p.evaluate(() => {
    const txt = document.body.innerText;
    const cards = [...document.querySelectorAll("p")].map((x) => x.textContent || "");
    const m = [...document.querySelectorAll("p")].find((x) => /^Matches$/.test((x.textContent || "").trim()));
    const val = m && m.nextElementSibling ? (m.nextElementSibling.textContent || "").trim() : "";
    const hasNumber = /^[\d,]+$/.test(val);
    return { na: /(^|\s)n\/a(\s|$)/.test(txt), hasNumber, t: txt.slice(0, 0) };
  });
  if (st.na) sawNa = true;
  if (st.hasNumber && firstNumber === null) firstNumber = (Date.now() - t0) / 1000;
  seen.push(st.na ? "na" : st.hasNumber ? "num" : "skel");
  if (firstNumber !== null && i > 3) break;
  await new Promise((r) => setTimeout(r, 400));
}
console.log(JSON.stringify({ sawNa, firstNumberSeconds: firstNumber, sequence: seen.join(",") }));
await p.screenshot({ path: "/downloads/coldload-390.png" });
await b.close();
