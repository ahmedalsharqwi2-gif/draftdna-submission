import puppeteer from "puppeteer-core";
const BASE = "https://ahmedalsharqwi2-gif.github.io/draftdna/";
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox"] });
for (const w of [1280, 1536]) {
  const p = await b.newPage(); await p.setViewport({ width: w, height: 900 });
  await p.goto(BASE + "#/radar", { waitUntil: "networkidle2", timeout: 120000 });
  await new Promise((x) => setTimeout(x, 6000));
  const brief = await p.evaluate(() => {
    const s = [...document.querySelectorAll("section")].find((x) => /Coaching brief/i.test(x.innerText.slice(0, 60)));
    return s ? s.innerText.replace(/\s+/g, " ").slice(0, 400) : "NOT FOUND";
  });
  console.log(w, "COACHING:", brief);
  // clipping: element left less than its scroll container's left
  const clip = await p.evaluate(() => {
    const bad = [];
    for (const el of document.querySelectorAll("table,div,section,ul")) {
      const rc = el.getBoundingClientRect();
      if (rc.width < 60) continue;
      let par = el.parentElement;
      while (par && par !== document.body) {
        const pr = par.getBoundingClientRect();
        const st = getComputedStyle(par);
        if (/auto|scroll/.test(st.overflowX) && rc.left < pr.left - 1) { bad.push({ tag: el.tagName.toLowerCase(), cls: String(el.className).slice(0, 40), left: Math.round(rc.left), parentLeft: Math.round(pr.left), parentCls: String(par.className).slice(0, 40) }); break; }
        par = par.parentElement;
      }
    }
    return bad.slice(0, 5);
  });
  console.log(w, "CLIPPED-IN-SCROLLER:", JSON.stringify(clip));
  await p.goto(BASE + "#/", { waitUntil: "networkidle2", timeout: 120000 });
  await new Promise((x) => setTimeout(x, 5000));
  const chart = await p.evaluate(() => {
    const s = [...document.querySelectorAll("section")].find((x) => /Team win rates/i.test(x.innerText.slice(0, 60)));
    if (!s) return "no section";
    const labels = [...s.querySelectorAll("*")].filter((e) => e.children.length === 0 && /%|Blue|Red|rate/i.test(e.textContent || "")).map((e) => { const rc = e.getBoundingClientRect(); return { t: e.textContent.trim().slice(0, 22), x: Math.round(rc.left), y: Math.round(rc.top), w: Math.round(rc.width) }; });
    return { text: s.innerText.replace(/\s+/g, " ").slice(0, 260), labels: labels.slice(0, 20) };
  });
  console.log(w, "WINRATE:", JSON.stringify(chart));
  await p.goto(BASE + "#/evidence", { waitUntil: "networkidle2", timeout: 120000 });
  await new Promise((x) => setTimeout(x, 5000));
  const ev = await p.evaluate(() => {
    const sel = document.querySelector("#match-select");
    return { options: sel ? sel.options.length : 0, filterInputs: [...document.querySelectorAll("input[type=search],input[type=text]")].map((i) => i.getAttribute("aria-label") || i.id || i.placeholder), section: [...document.querySelectorAll("section")].map((s) => (s.querySelector("h2")?.textContent || "?").slice(0, 24) + ":" + s.innerText.replace(/\s+/g, " ").trim().length) };
  });
  console.log(w, "EVIDENCE:", JSON.stringify(ev));
  await p.close();
}
await b.close();
