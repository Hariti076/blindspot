# Blindspot

**Can an AI that builds a screen also see what is wrong with one?**

Blindspot is a benchmark, a website, and an audit tool. It tests whether a multimodal model can spot design and accessibility flaws in UI screenshots. Every correct answer is **measured from the live page, never written by a model**, so the grader cannot share the blind spots of the model it grades.

### [Open the live website](https://blindspot-indol-one.vercel.app/)

![Blindspot overview](docs/screenshots/01-overview.png)

![Tasks](https://img.shields.io/badge/tasks-270-6d4aff) ![Validation](https://img.shields.io/badge/validation-270%20passed%2C%200%20failed-12805c) ![Flaw types](https://img.shields.io/badge/flaw%20types-4%20%2B%20clean-d4195f) ![Web](https://img.shields.io/badge/web-React%20%2B%20Vite-61dafb) ![API](https://img.shields.io/badge/api-FastAPI-009688)

Built for the Innodata AI Hackathon by Hariti.

---

## What you can do on the website

| I want to... | Go to |
| --- | --- |
| Understand the idea in 30 seconds | [Overview](#1-overview) |
| See how an answer key is produced | [Pipeline](#2-pipeline) |
| Browse the 270 screenshots and see the measurements | [Explorer](#3-explorer) |
| Test myself against the models | [Play](#4-play) |
| Compare Gemini and Gemma | [Results](#5-results) |
| Find flaws in my own screen and get fixes | [Audit](#6-audit) |
| Keep my past audits | [History](#7-history) |

Live site: <https://blindspot-indol-one.vercel.app/>

---

## A tour of the website

### 1. Overview

The landing screen sets up the problem: models now build interfaces, but can they review them? A live contrast demo lets you drag a slider and watch the WCAG ratio change, with a Pass or Fail verdict at 4.5:1. The headline numbers (270 screenshots, 0 validation failures, 4 flaw types, 60 scored tasks) count up on load.

![Overview](docs/screenshots/01-overview.png)

### 2. Pipeline

A looping animation shows exactly how one benchmark page is produced, in five steps: **Compose, Inject, Render, Measure, Check**. It cycles through six scenarios (low contrast, misalignment, small tap target, text overflow, a clean control, and a rejected page) and uses real values from the dataset, for example "$48 / month" measured at 2.5972:1. You can play, pause, scrub, change speed, jump to a step, or pick a scenario.

![Pipeline, Measure stage](docs/screenshots/02-pipeline.png)

At the Check stage a page is either **VERIFIED** (ground truth written) or **REJECTED** (flaw outside the difficulty band, nothing written).

![Pipeline, Check stage](docs/screenshots/03-pipeline-check.png)

### 3. Explorer

Browse all 270 screenshots. Filter by flaw type, difficulty and device (desktop 1280×800 or mobile 390×844). Open any task to see the question and options, then press **Reveal measurement** to see the measured value and the bounding box drawn on the flaw. On small screens or without WebGL the 3D wall falls back to a plain grid.

![Explorer](docs/screenshots/04-explorer.png)

### 4. Play

Answer five random tasks yourself. After you answer, the screen shows the checking steps (looking at the layout, checking contrast, comparing to the rule) and then the verdict with the real measurement. Your final score is compared with gemini-2.5-flash and gemma3:4b.

![Play](docs/screenshots/05-play.png)

### 5. Results

Accuracy rings, by-flaw and by-difficulty charts, and key findings. Switch between Gemini, Gemma, and Compare.

![Results](docs/screenshots/06-results.png)

### 6. Audit

Bring your own screen and get flaws plus better options. Three inputs: upload a **screenshot**, paste a **public URL**, or upload an **HTML file**.

- **URL and HTML** are rendered in a sandboxed browser and measured from the DOM. The result is labelled **Measured** (exact).
- **Screenshots** are analysed by a vision model and then verified with pixel checks. The result is labelled **Estimated**, and unsupported guesses are dropped.

Numbered boxes mark each issue. Each issue comes with two or three concrete fixes and a copy-ready CSS snippet.

![Audit](docs/screenshots/07-audit.png)

In Measured mode a fix is applied, re-measured, and shown as a Before / After slider. It is marked **Verified** only if the new measurement passes.

![Before and after](docs/screenshots/08-audit-fix.png)

Detected: low contrast (4.5:1, 3:1 for large text), tap targets under 44×44px, text overflow, misalignment of 20px or more, and missing alt text or form labels.

### 7. History

Sign up or log in to save audits. Re-open any audit, compare two audits to see your score improve, download a Markdown or PDF report, and delete audits or your whole account at any time.

![History](docs/screenshots/09-history.png)

### Works on mobile

On narrow screens the sidebar becomes a bottom tab bar and heavy 3D scenes fall back to simple layouts. With `prefers-reduced-motion` enabled, animation loops are replaced by static views.

<img src="docs/screenshots/10-mobile.png" alt="Mobile layout" width="320">

---

## Why this exists

A generated screen can hide a price, clip an email address, shift a card out of its row, or ship a control smaller than a thumb. Judging screenshots by asking another model is circular, because the judge may share the same blind spots. Blindspot grades with **measurement**: `getBoundingClientRect`, `getComputedStyle` and the WCAG formula run on the real page.

## The dataset

Four product screens (pricing, mobile dashboard, login, settings) at 1280×800 and 390×844. Each page has one flaw or none.

| Flaw | Fails when |
| --- | --- |
| Low contrast | Text below 4.5:1 |
| Misalignment | An item 20px or more off its group |
| Small tap target | A control under 44×44px |
| Text overflow | Text clipped by 24px or more |
| No flaw | Clean control |

Difficulty moves the flaw toward the line (contrast 2.6, 3.5, 4.2; offset 28, 22, 21px; tap size 32, 38, 42px; overflow 90, 48, 28px). Hard pages add a decoy that looks wrong but passes.

## How answers are verified

1. **Compose** a page from a template, palette, typeface and copy chosen by seed.
2. **Inject** one flaw (or none) and record the intent.
3. **Render** a PNG and the saved HTML with headless Chromium.
4. **Measure** the live DOM. The measurement becomes the answer.
5. **Check** the PNG with a pixel check so the flaw is visible to the model.

A page that fails any check is rejected and nothing is written. Result: 270 passed, 0 failed.

## Results

60-task balanced subset, temperature 0, exact-match parsing.

| Model | Correct | Low contrast | Misalignment | Small target | Clipped text | No flaw |
| --- | --- | --- | --- | --- | --- | --- |
| gemini-2.5-flash | **40/60 (0.6667)** | 9/12 | 9/12 | 8/12 | 11/12 | 3/12 |
| gemma3:4b | **20/60 (0.3333)** | 5/12 | 2/12 | 5/12 | 7/12 | 1/12 |

- Clipped text is the easiest flaw for both models.
- **Clean screens are the hardest.** Both models report flaws that are not there.
- Difficulty barely moves Gemini's score (13, 14, 13 of 20): the failure is detection, not fine measurement.

## Run it locally

Requires Python 3.11 and Node 18+.

```bash
# Benchmark
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt     # Windows: .venv\Scripts\python.exe
.venv/bin/python -m playwright install chromium
make generate        # render 270 pages
make validate        # remeasure every page, write data/tasks.jsonl

# Website
cd web && npm install && npm run dev
```

Score your own model:

```bash
export GEMINI_API_KEY="paste-key"
python -m eval api --model gemini:gemini-2.5-flash
python -m eval score
```

Or export the screenshots, answer them in any chat model, and import the CSV with `python -m eval import --model "Name" --file filled.csv`.

## Live deployment

| Part | Host |
| --- | --- |
| Website | Vercel, <https://blindspot-indol-one.vercel.app/> |
| API (FastAPI + Playwright, Docker) | Render free web service |
| Database | Render Postgres (free) |

The site calls `/api` on its own domain and Vercel forwards it to the API, so login cookies stay first-party. Overview, Pipeline, Explorer, Play, Results and Run work without the API. Accounts, Audit and History need it.

**Free tier notes:** after about 15 minutes idle the API sleeps and the first request can take 30 to 60 seconds. Uploaded files are temporary and are removed on restart. Account data and audit results stay in Postgres.

## Security

Passwords are hashed with argon2. Sessions use httpOnly cookies with rate limiting. Every audit is scoped to its owner. URL audits block private and local addresses (SSRF protection), run in a sandbox, and have time and size limits. API keys are never stored or logged.

## Limitations

- Pages are synthetic: four templates, one flaw or none, English copy.
- Only 60 tasks and two models were scored, and gemma3:4b is far smaller than gemini-2.5-flash, so the gap is not like-for-like.
- Screenshot audits are estimates. Exact results need the page's DOM (URL or HTML mode).
- URL mode cannot reach pages that block automated browsers or need a login.

## Roadmap

More models across all 270 tasks with confidence intervals, a hand-labelled real-world set, a Hugging Face dataset release, and combined DOM-plus-vision checks.

## Repository layout

| Path | Role |
| --- | --- |
| `generator/` | Templates, flaw injection, measurement, validation |
| `data/` | Screenshots, ground truth, tasks, results |
| `eval/` | Model calls, CSV import, scorer |
| `backend/` | FastAPI: auth, audit engine, fix verification, reports |
| `web/` | React + Vite website |
| `docs/screenshots/` | Images used in this README |
| `submission/` | Report and deck outline |

---

Designed and built by Hariti for the Innodata AI Hackathon.
Repository: <https://github.com/Hariti076/blindspot> · Live site: <https://blindspot-indol-one.vercel.app/>
