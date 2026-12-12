import puppeteer from "puppeteer-core";
const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox", "--force-device-scale-factor=1"] });
const p = await b.newPage();
await p.setViewport({ width: 1920, height: 1080, deviceScaleFactor: 1 });
await p.goto("file:///tmp/vid5/phone.html", { waitUntil: "networkidle0" });
await new Promise((r) => setTimeout(r, 600));
await p.screenshot({ path: "/tmp/vid5/phone-card.png", clip: { x: 0, y: 0, width: 1920, height: 1080 } });
await b.close();
