# Blindspot

A benchmark of design and accessibility flaws in generated UI screenshots. Reference answers are measured from the rendered page. Validation on this machine passed 270 pages and failed 0. The scored run is a balanced 60-task subset, seed 270: 12 tasks for each flaw and 20 for each difficulty. `data/results.json` records two complete models, gemini-2.5-flash at 40/60 (0.6667) and gemma3:4b at 20/60 (0.3333).

## Image family

The images are screenshots of four product screens:

- a pricing page with three plans
- a mobile dashboard with stats and an activity list
- a login screen
- a settings panel with labeled rows

Each screen is rendered twice, at 1280×800 and at 390×844, with `deviceScaleFactor` 1. Palette, typeface, copy, and spacing change with the seed. The typefaces are vendored OFL files, so the boxes stay stable across machines. Seeds 1 and 2 cover the full grid. Seed 3 adds two extra pages for each flaw and difficulty. The set is 270 PNGs.

Every page carries one flaw, or it is a clean control:

| Flaw | What the page does |
|---|---|
| Low contrast | One text color is below 4.5:1 |
| Misalignment | One item is at least 20px off its aligned group |
| Small tap target | One control is under 44×44px |
| Text overflow | One string is clipped by its box |
| No flaw | The same template with nothing injected |

## The application, and why these errors matter

The screens belong to a small software product: someone compares plans, signs in, checks activity, and edits account settings. Those are the surfaces where a visual miss changes what the person can do.

A price painted below 4.5:1 can be skipped while the neighboring prices stay readable, so the buyer compares the wrong plans. A control under 44px is legal to look at and awkward to hit, especially on the 390px phone. Clipped text hides the plan name or the email address the settings row is supposed to show. A card shifted 20px or more breaks the row the eye uses to compare plans. The clean controls exist so a model cannot treat every screenshot as flawed.

## How the synthetic pages stand in for those problems

The generator builds a legal page, then changes one element. Difficulty is how close that change sits to the pass line.

| | Easy | Medium | Hard |
|---|---|---|---|
| Contrast target | 2.6:1 | 3.5:1 | 4.2:1 |
| Offset | 28px | 22px | 21px |
| Tap size | 32px | 38px | 42px |
| Overflow target | 90px | 48px | 28px |

Hard pages also include a decoy that looks off and still passes: contrast text near 4.8:1, a 10px indent outside the aligned group, and a 48px companion control. The measured answer follows the fail line, so the decoy is not the flaw.

The grid is balanced. Each flaw has 54 tasks. Each difficulty has 90. Each flaw-and-difficulty cell has 18. Question format is chosen from the task id: 93 integer counts, 93 multiple choice, 84 yes/no. The question text is shared across images, so the wording does not name the flaw.

One measured example of each easy pricing flaw:

- `pricing-low_contrast-easy-mobile-0001`: "$48 / month" at 2.5972:1, foreground rgb(163, 159, 159), background rgb(254, 254, 254).
- `pricing-misalignment-easy-desktop-0001`: one item 28px off the shared horizontal edge of the plans.
- `pricing-small_tap_target-easy-desktop-0001`: the control is 32×32px.

A hard contrast example, `pricing-low_contrast-hard-desktop-0001`, measures 4.1882:1.

## Reference answers

The PNG is the stimulus. The HTML file saved next to it is what gets measured. Validation opens that file in headless Chromium and reads `getBoundingClientRect`, `getComputedStyle`, `scrollWidth`, and `clientWidth`. Contrast uses WCAG 2.x relative luminance. Text fails below 4.5:1. A tap target fails when both sides are under 44px. Misalignment fails at an offset of 20px or more from its group. Overflow fails at 24px or more of horizontal clipping.

A second check looks at the PNG pixels and confirms the flaw is in the picture: low-contrast ink is present, the shifted edge matches the DOM offset, the small control's box is under 44px, and clipped text leaves ink in the rightmost columns. `deviceScaleFactor` 1 keeps a CSS pixel equal to a PNG pixel.

`data/manifest.jsonl` stores the generator's intent. The reference answer is the remeasurement in `data/ground_truth.jsonl`. A failing page stops the run before either the ground truth or `data/tasks.jsonl` is written. pytest checks the contrast formula, including the black/white ratio of 21:1, and checks each injector on all four templates.

The latest report is `data/validation_report.json`: 270 pages, 270 passed, 0 failed, 270 tasks.

## Evaluation setup

`eval/run.py` sends the screenshot and a fixed prompt. The prompt asks for the answer alone. Temperature is 0. Parsing is exact: an integer, `yes` or `no`, or one multiple-choice option copied as written. Any extra word is an incorrect answer.

Two ways in:

- API mode reads `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, or `GEMINI_API_KEY` / `GOOGLE_API_KEY`, and calls `openai:gpt-4o`, `anthropic:claude-sonnet-4-5`, or `gemini:gemini-2.5-flash`.
- Manual mode exports `data/manual/images` and `data/manual/template.csv`. A filled CSV or a pasted `id` / answer block imports with `python -m eval import`.

The scorer writes `data/results.json` when at least two models each have a reply, with no error, for every task id. It reports accuracy by model, by flaw type, and by difficulty, plus the tasks the fewest models got right. Fewer than two complete files leaves `results.json` unwritten.

## Results

Both models answered all 60 subset tasks. Temperature was 0, and any reply that was not the answer alone scored incorrect. `make web` loaded `data/results.json`, so the site shows these accuracies.

| Model | Correct | Accuracy | Low contrast | Misalignment | Small target | Clipped text | No flaw |
|---|---|---|---|---|---|---|---|
| gemini-2.5-flash | 40/60 | 0.6667 | 9/12 | 9/12 | 8/12 | 11/12 | 3/12 |
| gemma3:4b | 20/60 | 0.3333 | 5/12 | 2/12 | 5/12 | 7/12 | 1/12 |

By difficulty, gemini-2.5-flash scored 13/20 easy, 14/20 medium, and 13/20 hard. gemma3:4b scored 7/20 easy, 4/20 medium, and 9/20 hard.

## Model strengths and weaknesses

These figures are the 60 scored tasks. They are not a claim about the other 210 pages.

gemini-2.5-flash is strongest on clipped text (11/12) and stays near 9/12 on low contrast and misalignment. Its weak cell is the clean screen: 3/12. Difficulty barely moves its score.

gemma3:4b is also best on clipped text (7/12) and worst on misalignment (2/12) and on clean screens (1/12). Its hard slice, 9/20, is higher than its easy slice, 7/20, and its medium slice, 4/20.

Tasks both models missed:

- `dashboard-low_contrast-hard-mobile-0001`. The measured answer is `$8,420`. gemini-2.5-flash answered `Pay`. gemma3:4b answered `Refunds`, which is not one of the options, so the parser rejected it.
- `dashboard-misalignment-hard-desktop-0002`. The count is 1. gemini-2.5-flash answered 2. gemma3:4b answered 3.
- `dashboard-none-easy-desktop-0002`. The count is 0. gemini-2.5-flash answered 1. gemma3:4b answered 3.

The shared miss is the clean screen. Both models report a flaw where the measurement found none.

The screenshots still contain the measured examples used on the site: `$48 / month` at 2.5972:1, a pricing card 28px off its group, and a 32×32 control.

## Limitations

The pages are synthetic. They use four templates, one flaw or none, and English UI copy. A production screen with several overlapping flaws is outside this set. Hard contrast is authored near 4.2:1, so a small color-management difference would matter. The pixel check is tuned for `deviceScaleFactor` 1 and these fonts.

The model comparison covers the 60-task subset, not all 270 validated pages. Other saved runs, including gpt-4o and several free OpenRouter ids, did not answer this subset and are excluded from `data/results.json`. A Lighthouse pass of an earlier production build scored 98 performance and 100 on accessibility, best practices, and SEO. This results rebuild was not measured again. The repo is https://github.com/Hariti076/blindspot.
