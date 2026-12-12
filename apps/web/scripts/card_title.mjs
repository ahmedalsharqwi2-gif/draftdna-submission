import puppeteer from "puppeteer-core";
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox"] });
const p = await b.newPage(); await p.setViewport({ width: 1920, height: 1080, deviceScaleFactor: 1 });
await p.goto("file:///tmp/vid5/title.html", { waitUntil: "networkidle0" });
await new Promise((r) => setTimeout(r, 400));
await p.screenshot({ path: "/tmp/vid5/title-card.png" });
await b.close();
