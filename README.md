# Blindspot

**Can an AI that builds a screen also see what is wrong with one?**

Blindspot is a benchmark that tests whether a multimodal model can spot a design or accessibility flaw in a generated UI screenshot. The reference answer is **measured from the live page, never written by a model**, so the grader cannot share the blindspots of the model it grades.

Built for the Innodata AI Hackathon. Designed and built by Hariti.

| | |
|---|---|
| Tasks | **270** screenshots, each with a question and a verified answer |
| Validation | **270 passed, 0 failed** |
| Scored run | 60-task balanced subset, temperature 0, exact-match parsing |
| gemini-2.5-flash | **40/60 (0.6667)** |
| gemma3:4b | **20/60 (0.3333)** |

## Why this exists

Models now generate interfaces. A generated screen can still hide a price, clip an email address, shift a card out of its row, or ship a control smaller than a thumb. Judging screenshots by asking another model to look at them is circular. Blindspot grades them by measurement instead.

## What is in the set

Four product screens (pricing page, mobile dashboard, login, settings panel), each rendered at **1280×800** (desktop) and **390×844** (mobile), `deviceScaleFactor` 1. Every page has exactly one flaw, or is a clean control with none.

| Flaw | Fail line |
|---|---|
| Low contrast | Text below 4.5:1 (WCAG 2.x relative luminance) |
| Misalignment | An item 20px or more off its aligned group |
| Small tap target | A control under 44×44px |
| Text overflow | A string clipped by its box by 24px or more |
| No flaw | Clean control, expected answer is 0 / no / "There is no flaw" |

Difficulty moves the flaw toward the fail line. Hard pages also carry a **decoy** that looks wrong but passes (text at about 4.8:1, a 10px indent outside the group, a 48px companion control).

| | Easy | Medium | Hard |
|---|---|---|---|
| Contrast | 2.6:1 | 3.5:1 | 4.2:1 |
| Offset | 28px | 22px | 21px |
| Tap size | 32px | 38px | 42px |
| Overflow | 90px | 48px | 28px |

The grid is balanced: 54 tasks per flaw, 90 per difficulty, 18 per flaw-and-difficulty cell. Question formats are an integer count, yes/no, or multiple choice. Question text is shared across images, so the wording never names the flaw.

## How answers are verified

```
Compose  ->  Inject one flaw  ->  Render PNG  ->  Measure live DOM  ->  Reference answer
```

1. **Compose** a legal page from a template, palette, typeface and copy chosen by seed.
2. **Inject** one flaw (or none) and record the generator's intent in `data/manifest.jsonl`.
3. **Render** with headless Chromium. The saved HTML sits beside each PNG.
4. **Measure** the saved HTML: `getBoundingClientRect`, `getComputedStyle`, `scrollWidth` / `clientWidth`, and the WCAG ratio. The remeasurement, not the intent, becomes the answer in `data/ground_truth.jsonl`.
5. **Check the picture.** A pixel check of the PNG confirms the flaw is visible in the image the model actually sees.

A page passes only if the measured flaw is the single expected one, it falls in that difficulty's band, and the PNG shows it. If any page fails, validation writes neither the ground truth nor `data/tasks.jsonl`.

Example (`pricing-low_contrast-easy-mobile-0001`): "$48 / month" measured at **2.5972:1**, foreground rgb(163, 159, 159) on rgb(254, 254, 254).

## Results

60-task subset, seed 270 (12 per flaw, 20 per difficulty). Both models answered every task. Any reply that is not the answer alone scores incorrect.

| Model | Correct | Accuracy | Low contrast | Misalignment | Small target | Clipped text | No flaw |
|---|---|---|---|---|---|---|---|
| gemini-2.5-flash | 40/60 | 0.6667 | 9/12 | 9/12 | 8/12 | 11/12 | 3/12 |
| gemma3:4b | 20/60 | 0.3333 | 5/12 | 2/12 | 5/12 | 7/12 | 1/12 |

By difficulty: gemini-2.5-flash 13/20 easy, 14/20 medium, 13/20 hard. gemma3:4b 7/20 easy, 4/20 medium, 9/20 hard.

**Takeaways**

- Clipped text is the easiest flaw for both models.
- **Clean screens are the hardest**: both models report a flaw where the measurement found none (gemini 3/12, gemma 1/12).
- Difficulty barely moves gemini's score, so the failure is detection, not fine measurement.

These figures cover the 60 scored tasks, not the other 210 validated pages. See `submission/report.md` for the full write-up and limitations.

## Quick start

Requires Python 3.11 and Node. The Makefile calls `.venv/Scripts/python.exe` (Windows layout); override with `make PYTHON=.venv/bin/python ...` on macOS or Linux.

```powershell
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m playwright install chromium

make generate     # render the 270 pages
make validate     # pytest, remeasure every page, write data/tasks.jsonl
```

Build the results site:

```powershell
cd web
npm install
cd ..
make web          # thumbnails + web/public/data/site.json, then web/dist
cd web
npm run preview -- --host 127.0.0.1 --port 4173
```

A 20-page smoke set covering every flaw and difficulty: `python -m generator --smoke`, then `make validate`.

## Score a model

`make eval` scores saved replies once at least two models each have a parsed answer for every task, then writes `data/results.json`.

**API mode** (temperature 0) reads `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, or `GEMINI_API_KEY` / `GOOGLE_API_KEY`:

```powershell
$env:GEMINI_API_KEY = "paste-key"
.venv\Scripts\python.exe -m eval api --model gemini:gemini-2.5-flash --model openai:gpt-4o
.venv\Scripts\python.exe -m eval score
make web
```

**Manual mode** exports screenshots and `data/manual/template.csv`. Paste each image into any chat model with the question, then import one filled file per model:

```powershell
.venv\Scripts\python.exe -m eval import --model "ChatGPT" --file filled-chatgpt.csv
.venv\Scripts\python.exe -m eval score
```

Parsing is exact: an integer, `yes` / `no`, or one multiple-choice option copied as written. Extra words score incorrect.

## Repository layout

| Path | Role |
|---|---|
| `generator/` | Templates, flaw injection, measurement, validation |
| `data/` | Screenshots, manifest, ground truth, tasks, manual packet, results |
| `eval/` | API calls, CSV import, scorer |
| `web/` | Results site (React + Vite) |
| `submission/` | Report and deck outline |
| `tests/` | Contrast formula and injector checks |

## Deploy

The public site is the Vite app in `web/`. Screenshots and scores are already in `web/public`, so `/`, `/pipeline`, `/explorer`, `/play`, `/results`, and `/run` work with no API.

Vercel project settings: root directory `web`, framework Vite, build command `npm run build`, output directory `dist`. `web/vercel.json` rewrites unknown routes to `/index.html`, so a refresh on `/pipeline` or `/audit` stays in the app.

`/api/*` is rewritten to the Render service. The destination in `web/vercel.json` is the placeholder `https://YOUR_RENDER_SERVICE.onrender.com`. Replace `YOUR_RENDER_SERVICE` with the real host after the API is up (same change in the root `vercel.json` if the project root is the repository). Until then leave `VITE_BACKEND_URL` empty. Sign-in and `/audit` show “Backend not connected” and do not call the API. Set `VITE_BACKEND_URL` to the Render origin, with no trailing slash, and redeploy once the rewrite host is real. That keeps auth cookies on the Vercel domain.

The API is not deployed on Vercel. `render.yaml` and `backend/Dockerfile` (Playwright’s Python image) are for Render. Production uses Postgres. Paste these on the Render service:

| Variable | Value |
|---|---|
| `DATABASE_URL` | Render Postgres connection string (`render.yaml` wires this from the `blindspot-db` database) |
| `JWT_SECRET` | Long random string (`render.yaml` can generate it) |
| `COOKIE_SECURE` | `true` |
| `CORS_ORIGIN` | The Vercel production origin, for example `https://your-app.vercel.app`, with no trailing slash |
| `UPLOAD_DIR` | `/tmp/uploads` |

The free web plan has no persistent disk. Uploaded audit files live in `/tmp/uploads`, which the API creates on startup, and Render deletes them whenever the service restarts, redeploys, or spins down. Accounts and audit rows stay in Postgres. The screenshots in `web/public/screens` are part of the frontend and are not affected.

After Render assigns a URL, paste that origin into Vercel as `BACKEND_URL`’s stand-in: replace `YOUR_RENDER_SERVICE` in `web/vercel.json`, set `VITE_BACKEND_URL` to the same origin, and redeploy. Do not put `JWT_SECRET` or database URLs in the frontend.

## Limitations

- Pages are synthetic: four templates, one flaw or none, English copy. Real screens with several overlapping flaws are out of scope.
- Hard contrast is authored near 4.2:1, so a color-management difference would matter. The pixel check is tuned for `deviceScaleFactor` 1 and the vendored OFL fonts.
- The model comparison covers the 60-task subset, not all 270 pages.

## Credit

Designed and built by Hariti. Fonts are vendored OFL files. Repository: https://github.com/Hariti076/blindspot
