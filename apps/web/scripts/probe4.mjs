import puppeteer from "puppeteer-core";
const t0 = Date.now(); const T = () => ((Date.now() - t0) / 1000).toFixed(1);
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox", "--disable-dev-shm-usage"] });
const p = await b.newPage(); await p.setViewport({ width: 1536, height: 864 });
const logs = [];
p.on("console", (m) => logs.push(m.text().slice(0, 100)));
await p.goto("https://ahmedalsharqwi2-gif.github.io/draftdna/#/draft", { waitUntil: "networkidle2", timeout: 60000 });
await new Promise((r) => setTimeout(r, 2000));
await p.evaluate(() => [...document.querySelectorAll("button")].find((e) => /Create session|Restart session/i.test(e.textContent))?.click());
console.log(T(), "clicked create");
let ready = null;
for (let i = 0; i < 45; i++) {
  const st = await p.evaluate(() => {
    const txt = document.body.innerText.replace(/\s+/g, " ");
    return { counter: /Counter: /.test(txt), spinner: /Scoring champions|Loading engine|Composing/i.test(txt) };
  });
  if (st.counter) { ready = T(); console.log(ready, "FIRST COUNTER ROW"); break; }
  if (i % 5 === 0) console.log(T(), "waiting, spinner:", st.spinner);
  await new Promise((r) => setTimeout(r, 2000));
}
if (!ready) console.log("not ready by", T());
console.log("worker logs:", logs.slice(-4).join(" | "));
await b.close();
