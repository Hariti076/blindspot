# Blindspot

Blindspot tests whether a multimodal model can see a design or accessibility flaw in a generated UI screenshot. The answer key is measured from the page. A model never writes it.

The current set has 270 tasks. Validation passed 270 and failed 0. The scored run is 60 tasks: gemini-2.5-flash 40/60 (0.6667) and gemma3:4b 20/60 (0.3333). `make web` has loaded those accuracies into the site.

Designed and built by Hariti.

## Quick start

Use Python 3.11. On this machine the system `python` is newer, so the Makefile calls `.venv/Scripts/python.exe`.

```powershell
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m playwright install chromium
make generate
make validate
```

`make generate` renders the pages. `make validate` runs pytest, remeasures every page, and writes `data/tasks.jsonl` only when every page passes.

The site needs Node. Install once, then build:

```powershell
cd web
npm install
cd ..
make web
```

`make web` writes WebP thumbnails and `web/public/data/site.json`, then builds `web/dist`. Preview it with:

```powershell
cd web
npm run preview -- --host 127.0.0.1 --port 4173
```

## Regenerate the tasks

```powershell
make generate
make validate
```

`make generate` replaces `data/raw`, `data/manifest.jsonl`, and the previous ground truth and task files. Run `make validate` afterward so the answer key and `data/tasks.jsonl` match the new screenshots.

A 20-page smoke set, covering every flaw and difficulty, is:

```powershell
.venv\Scripts\python.exe -m generator --smoke
make validate
```

Full generation is 4 templates × 5 cases × 3 difficulties × 2 viewports for seeds 1 and 2, plus 30 extra pages from seed 3. That is 270 pages. Desktop is 1280×800. Mobile is 390×844. `deviceScaleFactor` is 1.

## How answers are verified

Each PNG has a saved HTML file beside it. Validation opens that file in headless Chromium and measures the live DOM:

- `getBoundingClientRect` and `getComputedStyle` for position, size, and color
- `scrollWidth` and `clientWidth` for clipped text
- WCAG 2.x relative luminance, with a fail line below 4.5:1
- a pixel check of the PNG, so the flaw is visible in the image the model sees

A page passes only when the measured flaw is the single expected one, the measurement sits in that difficulty's band, and the PNG shows it. `data/manifest.jsonl` records what the generator intended. The reference answer is the remeasurement, written to `data/ground_truth.jsonl`. If any page fails, validation does not write the ground truth or the task file.

Questions are then built from those measurements. The same question text is used across images, so the wording does not reveal the flaw. Formats are an integer count, yes or no, or multiple choice. The verified answer is 0, no, or "There is no flaw" on the clean controls.

## Score models

`make eval` scores the saved replies when at least two models each have a parsed answer for every task. Until then it leaves `data/results.json` unwritten and exports `data/manual/`.

Paste each screenshot into a chat model with the question from `data/manual/template.csv`. The reply must be the answer alone. Import one filled file per model, then score:

```powershell
.venv\Scripts\python.exe -m eval import --model "ChatGPT" --file filled-chatgpt.csv
.venv\Scripts\python.exe -m eval import --model "Claude" --file filled-claude.csv
.venv\Scripts\python.exe -m eval score
```

API mode uses `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, or `GEMINI_API_KEY` / `GOOGLE_API_KEY`. Temperature is 0. A reply that adds any extra words scores incorrect.

One Gemini key can score two free models:

```powershell
$env:GEMINI_API_KEY = "paste-gemini-key"
.venv\Scripts\python.exe -m eval api --model gemini:gemini-3.8-flash --model gemini:gemini-3.5-flash-lite
.venv\Scripts\python.exe -m eval score
make web
```

Paid keys use the same shape:

```powershell
.venv\Scripts\python.exe -m eval api --model openai:gpt-4o --model anthropic:claude-sonnet-4-5
```

After a real `data/results.json` exists, run `make web` again. The site then shows each model's accuracy.

## Layout

| Path | Role |
|---|---|
| `generator/` | Templates, flaw injection, measurement, validation |
| `data/` | Screenshots, manifest, ground truth, tasks, manual packet |
| `eval/` | API calls, CSV import, scorer |
| `web/` | Results site |
| `submission/` | Report and deck outline |
| `tests/` | Contrast formula and injector checks |

The written report is `submission/report.md`. The slide outline is `submission/deck-outline.md`.
