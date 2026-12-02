import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "playwright-core";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REMOTION_DIR = path.resolve(__dirname, "..");
const CLIPS_DIR = path.join(REMOTION_DIR, "public", "clips");
const RAW_DIR = path.join(REMOTION_DIR, "out", "raw_recordings");
const TIMINGS_PATH = path.join(REMOTION_DIR, "src", "audioTimings.json");

const APP_URL = "http://127.0.0.1:8091";
const CHROME_PATH =
  "C:\\Users\\Al-Qema\\AppData\\Local\\ms-playwright\\chromium-1255\\chrome-win64\\chrome.exe";
const FFMPEG_PATH = path.join(
  REMOTION_DIR,
  "node_modules",
  "@remotion",
  "compositor-win32-x64-msvc",
  "ffmpeg.exe"
);

function loadTargets() {
  if (!fs.existsSync(TIMINGS_PATH)) {
    return { clip1_scenario_a: 29, clip2_scenario_c: 13, clip3_eval_roi: 15 };
  }
  const data = JSON.parse(fs.readFileSync(TIMINGS_PATH, "utf-8"));
  const map = {};
  for (const seg of data.segments) {
    map[seg.id] = seg.durationInFrames / data.fps;
  }
  return map;
}

async function injectCursor(page) {
  await page.addInitScript(() => {
    window.addEventListener("DOMContentLoaded", () => {
      const dot = document.createElement("div");
      dot.id = "__demo_cursor";
      Object.assign(dot.style, {
        position: "fixed",
        width: "18px",
        height: "18px",
        borderRadius: "9999px",
        background: "rgba(79, 70, 229, 0.88)",
        border: "3px solid rgba(255, 255, 255, 0.96)",
        boxShadow: "0 2px 10px rgba(15, 23, 42, 0.35)",
        pointerEvents: "none",
        zIndex: "999999",
        transform: "translate(-50%, -50%)",
        transition: "transform 110ms ease-out",
        left: "960px",
        top: "540px",
      });
      document.body.appendChild(dot);
      window.addEventListener("mousemove", (e) => {
        dot.style.left = `${e.clientX}px`;
        dot.style.top = `${e.clientY}px`;
      });
      window.addEventListener("mousedown", () => {
        dot.style.transform = "translate(-50%, -50%) scale(0.75)";
      });
      window.addEventListener("mouseup", () => {
        dot.style.transform = "translate(-50%, -50%) scale(1)";
      });
    });
  });
}

async function humanClick(page, selector, pauseMs = 500) {
  const loc = page.locator(selector).first();
  await loc.scrollIntoViewIfNeeded();
  const box = await loc.boundingBox();
  if (box) {
    const x = box.x + box.width / 2;
    const y = box.y + box.height / 2;
    await page.mouse.move(x, y, { steps: 24 });
    await page.waitForTimeout(180);
    await page.mouse.click(x, y);
  } else {
    await loc.click();
  }
  await page.waitForTimeout(pauseMs);
}

async function smoothScroll(page, deltaY, steps = 22, stepMs = 38) {
  const perStep = deltaY / steps;
  for (let i = 0; i < steps; i++) {
    await page.mouse.wheel(0, perStep);
    await page.waitForTimeout(stepMs);
  }
}

function getDurationSec(filePath) {
  try {
    execFileSync(FFMPEG_PATH, ["-i", filePath], { stdio: "pipe" });
  } catch (err) {
    const stderr = err.stderr?.toString() || "";
    const match = stderr.match(/Duration:\s+(\d+):(\d+):(\d+\.\d+)/);
    if (match) {
      return Number(match[1]) * 3600 + Number(match[2]) * 60 + Number(match[3]);
    }
  }
  return 0;
}

function convertToMp4(srcWebm, dstMp4, targetSec) {
  const rawDur = getDurationSec(srcWebm);
  const args = [
    "-y",
    "-i",
    srcWebm,
    "-c:v",
    "libx264",
    "-crf",
    "15",
    "-pix_fmt",
    "yuv420p",
    "-r",
    "30",
    "-an",
    dstMp4,
  ];
  execFileSync(FFMPEG_PATH, args, { stdio: "inherit" });
  console.log(
    `Converted ${path.basename(srcWebm)} (${rawDur.toFixed(2)}s) -> ${path.basename(dstMp4)} (target >= ${targetSec.toFixed(2)}s)`
  );
}

async function recordScenarioA(browser, targetSec) {
  const rawDir = path.join(RAW_DIR, "scenario_a");
  fs.mkdirSync(rawDir, { recursive: true });
  const context = await browser.newContext({
    viewport: { width: 1920, height: 1080 },
    recordVideo: { dir: rawDir, size: { width: 1920, height: 1080 } },
  });
  const page = await context.newPage();
  await injectCursor(page);
  const start = Date.now();

  await page.goto(APP_URL, { waitUntil: "networkidle" });
  await page.waitForTimeout(1200);

  await humanClick(page, '[data-testid="scenario-btn-scenario_a"]', 700);
  await humanClick(page, '[data-testid="run-qa-btn"]', 350);
  await page.getByText("Post-Rewrite Guardrail Check").first().waitFor({ state: "visible", timeout: 30000 });
  await page.waitForTimeout(2200);

  // Scroll to 8 deterministic guardrails
  await smoothScroll(page, 460, 22, 40);
  await page.waitForTimeout(3000);

  // Scroll to Original vs Compliant Rewrite + Post-Rewrite PASSED
  await smoothScroll(page, 540, 22, 40);
  await page.waitForTimeout(3400);

  // Scroll to Human Approval Gate and click Approve & Queue to Asana (Mock)
  await smoothScroll(page, 420, 20, 35);
  await page.waitForTimeout(700);
  await humanClick(page, '[data-testid="approve-asana-btn"]', 900);
  await page.locator('[data-testid="asana-json-payload"]').waitFor({ state: "visible", timeout: 10000 });
  await page.waitForTimeout(2600);

  // Scroll to Live Execution Trace Panel
  await smoothScroll(page, 580, 24, 35);
  const elapsedSec = (Date.now() - start) / 1000;
  const remainingMs = Math.max(2500, (targetSec + 1.5 - elapsedSec) * 1000);
  await page.waitForTimeout(remainingMs);

  const videoPath = await page.video().path();
  await context.close();
  convertToMp4(videoPath, path.join(CLIPS_DIR, "clip_scenario_a.mp4"), targetSec);
}

async function recordScenarioC(browser, targetSec) {
  const rawDir = path.join(RAW_DIR, "scenario_c");
  fs.mkdirSync(rawDir, { recursive: true });
  const context = await browser.newContext({
    viewport: { width: 1920, height: 1080 },
    recordVideo: { dir: rawDir, size: { width: 1920, height: 1080 } },
  });
  const page = await context.newPage();
  await injectCursor(page);
  const start = Date.now();

  await page.goto(APP_URL, { waitUntil: "networkidle" });
  await page.waitForTimeout(1000);

  await humanClick(page, '[data-testid="scenario-btn-scenario_c"]', 800);
  await humanClick(page, '[data-testid="run-qa-btn"]', 350);
  await page.getByText("READY FOR APPROVAL").first().waitFor({ state: "visible", timeout: 30000 });
  await page.waitForTimeout(2000);

  await smoothScroll(page, 430, 20, 40);
  const elapsedSec = (Date.now() - start) / 1000;
  const remainingMs = Math.max(2500, (targetSec + 1.5 - elapsedSec) * 1000);
  await page.waitForTimeout(remainingMs);

  const videoPath = await page.video().path();
  await context.close();
  convertToMp4(videoPath, path.join(CLIPS_DIR, "clip_scenario_c.mp4"), targetSec);
}

async function recordEvalAndRoi(browser, targetSec) {
  const rawDir = path.join(RAW_DIR, "eval_roi");
  fs.mkdirSync(rawDir, { recursive: true });
  const context = await browser.newContext({
    viewport: { width: 1920, height: 1080 },
    recordVideo: { dir: rawDir, size: { width: 1920, height: 1080 } },
  });
  const page = await context.newPage();
  await injectCursor(page);
  const start = Date.now();

  await page.goto(APP_URL, { waitUntil: "networkidle" });
  await page.waitForTimeout(800);

  // Tab 2: Evaluation Suite
  await humanClick(page, '[data-testid="tab-evals"]', 600);
  await humanClick(page, '[data-testid="run-eval-suite-btn"]', 350);
  await page.getByText("PASS (18/18)").first().waitFor({ state: "visible", timeout: 15000 });
  await page.waitForTimeout(2600);
  await smoothScroll(page, 240, 16, 35);
  await page.waitForTimeout(2200);

  // Tab 3: Effort & ROI Model
  await page.evaluate(() => window.scrollTo({ top: 0, behavior: "smooth" }));
  await page.waitForTimeout(500);
  await humanClick(page, '[data-testid="tab-roi"]', 900);

  const slider = page.locator('[data-testid="slider-weekly-ads"]');
  const box = await slider.boundingBox();
  if (box) {
    const sx = box.x + box.width * 0.25;
    const y = box.y + box.height / 2;
    const ex = box.x + box.width * 0.72;
    await page.mouse.move(sx, y, { steps: 18 });
    await page.mouse.down();
    await page.mouse.move(ex, y, { steps: 30 });
    await page.mouse.up();
  }
  const elapsedSec = (Date.now() - start) / 1000;
  const remainingMs = Math.max(2500, (targetSec + 1.5 - elapsedSec) * 1000);
  await page.waitForTimeout(remainingMs);

  const videoPath = await page.video().path();
  await context.close();
  convertToMp4(videoPath, path.join(CLIPS_DIR, "clip_eval_and_roi.mp4"), targetSec);
}

async function main() {
  fs.mkdirSync(CLIPS_DIR, { recursive: true });
  fs.rmSync(RAW_DIR, { recursive: true, force: true });
  fs.mkdirSync(RAW_DIR, { recursive: true });

  const targets = loadTargets();
  const launchOpts = fs.existsSync(CHROME_PATH)
    ? { headless: true, executablePath: CHROME_PATH }
    : { headless: true };
  const browser = await chromium.launch(launchOpts);

  try {
    await recordScenarioA(browser, targets.clip1_scenario_a || 29);
    await recordScenarioC(browser, targets.clip2_scenario_c || 13);
    await recordEvalAndRoi(browser, targets.clip3_eval_roi || 15);
  } finally {
    await browser.close();
  }
  console.log("All live interactive 1080p clips recorded and converted!");
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
