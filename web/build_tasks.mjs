/**
 * Build web/public/data/tasks.json and copy screenshots into web/public/screens.
 * Numbers come from data/tasks.jsonl, data/ground_truth.jsonl, data/results.json,
 * and data/validation_report.json. Bounding boxes are getBoundingClientRect on
 * #flaw-target in the saved HTML, the same measurement the benchmark uses.
 */
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import puppeteer from "puppeteer-core";

const ROOT = path.resolve(import.meta.dirname, "..");
const PUBLIC = path.join(ROOT, "web", "public");
const SCREENS = path.join(PUBLIC, "screens");
const OUT = path.join(PUBLIC, "data", "tasks.json");
const EXAMPLE_ID = "pricing-low_contrast-easy-mobile-0001";
const CHROME = [
  "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
  "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
].find((candidate) => fs.existsSync(candidate));

function loadJsonl(file) {
  return fs
    .readFileSync(file, "utf8")
    .split(/\r?\n/)
    .filter((line) => line.trim())
    .map((line) => JSON.parse(line));
}

function roundBox(box) {
  if (!box) return null;
  return {
    x: Math.round(box.x * 10) / 10,
    y: Math.round(box.y * 10) / 10,
    width: Math.round(box.width * 10) / 10,
    height: Math.round(box.height * 10) / 10,
  };
}

async function mapPool(items, limit, fn) {
  const out = new Array(items.length);
  let next = 0;
  async function run() {
    for (;;) {
      const index = next;
      next += 1;
      if (index >= items.length) return;
      out[index] = await fn(items[index], index);
    }
  }
  await Promise.all(Array.from({ length: Math.min(limit, items.length) }, () => run()));
  return out;
}

async function measureBox(browser, task) {
  if (task.flaw_type === "none") return null;
  const page = await browser.newPage();
  try {
    await page.setViewport({ width: task.width, height: task.height, deviceScaleFactor: 1 });
    const htmlPath = path.join(ROOT, "data", "raw", `${task.id}.html`);
    await page.goto(pathToFileURL(htmlPath).href, { waitUntil: "load", timeout: 20000 });
    await page.addStyleTag({ content: "html,body{overflow:hidden!important}" });
    await page.evaluate(
      () =>
        Promise.race([
          document.fonts.ready,
          new Promise((resolve) => setTimeout(resolve, 2000)),
        ]),
    );
    const box = await page.evaluate(() => {
      const el = document.getElementById("flaw-target");
      if (!el) return null;
      const rect = el.getBoundingClientRect();
      if (rect.width < 0.5 || rect.height < 0.5) return null;
      return { x: rect.x, y: rect.y, width: rect.width, height: rect.height };
    });
    return roundBox(box);
  } catch (error) {
    console.error("box failed", task.id, error instanceof Error ? error.message : error);
    return null;
  } finally {
    await page.close();
  }
}

const tasks = loadJsonl(path.join(ROOT, "data", "tasks.jsonl"));
const truthRows = loadJsonl(path.join(ROOT, "data", "ground_truth.jsonl"));
const truth = new Map(truthRows.map((row) => [row.id, row]));
const validation = JSON.parse(fs.readFileSync(path.join(ROOT, "data", "validation_report.json"), "utf8"));
const results = JSON.parse(fs.readFileSync(path.join(ROOT, "data", "results.json"), "utf8"));

fs.mkdirSync(SCREENS, { recursive: true });
for (const task of tasks) {
  const source = path.join(ROOT, "data", "raw", `${task.id}.png`);
  const target = path.join(SCREENS, `${task.id}.png`);
  if (!fs.existsSync(source)) throw new Error(`missing screenshot ${source}`);
  if (!fs.existsSync(target) || fs.statSync(target).size !== fs.statSync(source).size) {
    fs.copyFileSync(source, target);
  }
}

const joined = tasks.map((task) => {
  const row = truth.get(task.id);
  const device = row?.viewport ?? (task.id.includes("-mobile-") ? "mobile" : "desktop");
  const measured = { ...task.measured_values };
  delete measured.labels;
  return {
    id: task.id,
    image: `/screens/${task.id}.png`,
    flaw_type: task.flaw_type,
    difficulty: task.difficulty,
    device,
    width: row?.width ?? (device === "mobile" ? 390 : 1280),
    height: row?.height ?? (device === "mobile" ? 844 : 800),
    template: row?.template ?? task.id.split("-")[0],
    question: task.question,
    options: task.options,
    format: task.format,
    answer: task.answer,
    measured_values: measured,
    box: null,
  };
});

if (!CHROME) throw new Error("Chrome or Edge is required to measure flaw boxes");
const browser = await puppeteer.launch({
  executablePath: CHROME,
  headless: true,
  args: ["--disable-gpu", "--allow-file-access-from-files"],
});

try {
  let done = 0;
  const boxes = await mapPool(joined, 3, async (task) => {
    const box = await measureBox(browser, task);
    done += 1;
    if (done % 30 === 0 || done === joined.length) console.log(`measured ${done}/${joined.length}`);
    return box;
  });
  joined.forEach((task, index) => {
    task.box = boxes[index];
  });
} finally {
  await browser.close();
}

const missing = joined.filter((task) => task.flaw_type !== "none" && !task.box);
if (missing.length) {
  console.error(`missing boxes ${missing.length}: ${missing.slice(0, 8).map((task) => task.id).join(", ")}`);
}

const exampleTask = joined.find((task) => task.id === EXAMPLE_ID);
if (!exampleTask) throw new Error(`missing example ${EXAMPLE_ID}`);
const flawTypes = new Set(joined.map((task) => task.flaw_type).filter((flaw) => flaw !== "none"));

const payload = {
  screenshots: joined.length,
  validation_passed: validation.passed,
  validation_failed: validation.failed,
  flaw_types: flawTypes.size,
  scored_tasks: results.task_count,
  example: {
    id: exampleTask.id,
    image: exampleTask.image,
    target_text: exampleTask.measured_values.target_text,
    ratio: exampleTask.measured_values.ratio,
    fg: exampleTask.measured_values.fg,
    bg: exampleTask.measured_values.bg,
    width: exampleTask.width,
    height: exampleTask.height,
    device: exampleTask.device,
    box: exampleTask.box,
  },
  models: results.models,
  summary: results.summary,
  tasks: joined,
};

fs.mkdirSync(path.dirname(OUT), { recursive: true });
fs.writeFileSync(OUT, JSON.stringify(payload));
console.log(
  `tasks ${joined.length}  failed ${validation.failed}  example ${exampleTask.measured_values.ratio}  boxes ${joined.filter((task) => task.box).length}`,
);
