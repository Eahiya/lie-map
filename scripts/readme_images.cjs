/* Records the README images from the real app. Needs Playwright with Chromium, and ffmpeg.
   usage: build apps/web, serve apps/web/out on port 4173 and the labelling page on 8765, then
          node scripts/readme_images.cjs */
const { chromium } = require("playwright");
const { execFileSync } = require("node:child_process");
const { mkdtempSync } = require("node:fs");
const { tmpdir } = require("node:os");
const { join } = require("node:path");

const OUT = join(__dirname, "../docs/images");
const APP = "http://localhost:4173/";
const HOUR = 36e5;

async function setHour(page, hour) {
  await page.getByLabel("Time", { exact: true }).evaluate((el, h) => {
    Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set.call(el, Number(el.min) + h);
    el.dispatchEvent(new Event("input", { bubbles: true }));
  }, hour * HOUR);
}

async function open(browser, width, height, scale = 2) {
  const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: scale });
  await page.goto(APP, { waitUntil: "networkidle" });
  await page.waitForTimeout(1500);
  return page;
}

async function banner(browser) {
  const page = await open(browser, 1280, 640);
  await setHour(page, 78);
  await page.waitForTimeout(1500);
  await page.addStyleTag({ content: `
    body * { visibility: hidden !important; }
    canvas, #banner, #banner * { visibility: visible !important; }
    #banner { position: fixed; inset: 0; z-index: 99; display: flex; flex-direction: column; justify-content: center; padding: 0 64px 60px;
      background: linear-gradient(90deg, #0b1a2b 28%, transparent 48%); color: #f3eee3; }
    #banner b { font: 400 80px/1 var(--font-serif); letter-spacing: -0.02em; }
    #banner span { font: 400 25px/1.4 var(--font-sans); margin-top: 22px; max-width: 17em; }` });
  await page.evaluate(() => {
    const el = Object.assign(document.createElement("div"), { id: "banner" });
    el.append(Object.assign(document.createElement("b"), { textContent: "The Lie Map" }),
      Object.assign(document.createElement("span"), { textContent: "Replay how a viral claim moved through the world’s news" }));
    document.body.append(el);
  });
  await page.waitForTimeout(300);
  await page.screenshot({ path: join(OUT, "banner.png"), clip: { x: 0, y: 30, width: 1280, height: 520 } });
}

async function stills(browser) {
  const map = await open(browser, 1440, 900);
  await setHour(map, 34);
  await map.waitForTimeout(1500);
  await map.screenshot({ path: join(OUT, "map.png") });
  await map.getByRole("button", { name: "Sources" }).click();
  await map.waitForTimeout(900);
  await map.screenshot({ path: join(OUT, "sources.png") });
}

async function phone(browser) {
  const page = await open(browser, 375, 812);
  await setHour(page, 34);
  await page.waitForTimeout(1500);
  await page.screenshot({ path: join(OUT, "phone.png") });
}

async function labelling(browser) {
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 });
  await page.goto("http://localhost:8765/", { waitUntil: "networkidle" });
  await page.screenshot({ path: join(OUT, "labelling.png") });
}

async function gif(browser) {
  const dir = mkdtempSync(join(tmpdir(), "lie-map-"));
  const size = { width: 1200, height: 750 };
  const context = await browser.newContext({ viewport: size, recordVideo: { dir, size } });
  const page = await context.newPage();
  const started = Date.now();
  await page.goto(APP, { waitUntil: "networkidle" });
  await page.waitForTimeout(1500);
  const skip = (Date.now() - started) / 1000;
  await page.getByRole("button", { name: "Play" }).click();
  await page.waitForTimeout(15000);
  await context.close();
  const filter = "fps=10,scale=900:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=256:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle";
  execFileSync("ffmpeg", ["-v", "error", "-y", "-ss", String(skip), "-i", await page.video().path(), "-vf", filter, join(OUT, "demo.gif")]);
}

(async () => {
  const browser = await chromium.launch();
  await Promise.all([banner(browser), stills(browser), phone(browser), labelling(browser)]);
  await gif(browser); // alone, so the recording stays smooth
  await browser.close();
})().catch((error) => {
  console.error(error);
  process.exit(1);
});
