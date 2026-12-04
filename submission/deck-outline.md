# Blindspot deck outline

Slide-by-slide. Scores below are the 60-task subset in `data/results.json`.

## 1. Title

Blindspot. AI can build a screen. Can it see what's wrong with one?

Show the hero: tilted phone, coral scan, callouts for "$48 / month", "2.5972:1", "Below 4.5:1". Credit: Designed and built by Hariti.

## 2. Problem

Frontier models generate interfaces. A generated screen can still hide a price, clip an email, shift a card, or ship a control under 44px. A screenshot benchmark has to grade what is visible, and the grader cannot be another model.

## 3. Approach

Four product screens: pricing, dashboard, login, settings. Each image has exactly one flaw, or it is a clean control. Flaws are low contrast below 4.5:1, misalignment of at least 20px, a tap target under 44px, and text clipped by its box. Difficulty moves the flaw toward the pass line. Hard pages add a decoy that looks wrong and still passes.

270 tasks. 54 per flaw. 90 per difficulty. 18 in each flaw-and-difficulty cell.

## 4. Pipeline

Four steps, matching the site:

1. Compose a legal card.
2. Inject one flaw. On the sample, the Studio price becomes rgb(163, 159, 159) on rgb(254, 254, 254).
3. Render a PNG at `deviceScaleFactor` 1, desktop 1280×800 or mobile 390×844.
4. Measure. `getComputedStyle` and the WCAG ratio become the reference answer. The sample JSON records ratio 2.5972 and `below_4_5: true`.

## 5. Validation

Validation opens the saved HTML and measures it again. The manifest is the generator's intent. The answer is the remeasurement. A PNG pixel check confirms the flaw is visible. Any failure blocks `data/ground_truth.jsonl` and `data/tasks.jsonl`.

On-screen stat: 270 passed, 0 failed. pytest covers the contrast formula and each injector.

## 6. Results

The scored set is 60 tasks, seed 270, with 12 per flaw and 20 per difficulty. Both models answered every one. Temperature was 0.

Show the site's results bars:

- gemini-2.5-flash: 40/60, accuracy 0.6667.
- gemma3:4b: 20/60, accuracy 0.3333.

Toggle to difficulty. Gemini is 13/20 easy, 14/20 medium, 13/20 hard. Gemma is 7/20 easy, 4/20 medium, 9/20 hard.

## 7. Insights

Three comparisons from `data/results.json`:

- Clipped text is the best cell for both: gemini 11/12, gemma 7/12.
- Clean screens are the worst cell for both: gemini 3/12, gemma 1/12. On `dashboard-none-easy-desktop-0002` the count is 0. Gemini answered 1. Gemma answered 3.
- On `dashboard-low_contrast-hard-mobile-0001` the measured text is `$8,420`. Gemini answered `Pay`. Gemma answered `Refunds`, which the parser rejected.

The hero callouts stay measured facts: `$48 / month` at 2.5972:1, a 28px offset, and a 32×32 control.

## 8. Demo

Live site, in this order:

1. Hero scan and the three callouts.
2. Pipeline: Inject flaw recolors the price, Measure types the JSON.
3. Task explorer: open `dashboard-low_contrast-hard-mobile-0001`. Verified answer `$8,420`. Gemini said `Pay`. Gemma said `Refunds`.
4. Open `dashboard-none-easy-desktop-0002`. Verified answer 0. Gemini said 1. Gemma said 3.
5. Toggle results between flaw type and difficulty. The bars are the accuracies in slide 6.
6. Theme toggle. Narrow the window to 360px.

## 9. Impact

A team can regenerate the set with `make generate` and `make validate`, then score two models without letting either model touch the answer key. This run already did that for 60 tasks: gemini-2.5-flash at 0.6667 and gemma3:4b at 0.3333. The same measured pages are the public demo. The remaining gap is the other 210 validated pages, which these two models have not been scored on.
