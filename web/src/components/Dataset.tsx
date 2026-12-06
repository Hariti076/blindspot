import { useState, type KeyboardEvent } from "react";
import { Database } from "lucide-react";
import { DeviceFrame, FlawIcon, Kicker } from "../brand";
import type { SiteData } from "../types";

const SHOWS = [
  ["pricing", "desktop", "Pricing page"],
  ["dashboard", "mobile", "Mobile dashboard"],
  ["login", "desktop", "Login"],
  ["settings", "mobile", "Settings panel"],
] as const;

const FLAW_KEYS = ["low_contrast", "misalignment", "small_tap_target", "text_overflow", "none"] as const;

const FLAWS: [string, string][] = [
  ["Low contrast", "Text below 4.5:1 (WCAG 2.x relative luminance)"],
  ["Misalignment", "An item 20px or more off its aligned group"],
  ["Small tap target", "A control under 44×44px"],
  ["Text overflow", "A string clipped by its box by 24px or more"],
  ["No flaw", 'Clean control, expected answer is 0 / no / "There is no flaw"'],
];

const AUTHORED = {
  easy: [
    ["Contrast", "2.6:1"],
    ["Offset", "28px"],
    ["Tap size", "32px"],
    ["Overflow", "90px"],
  ],
  medium: [
    ["Contrast", "3.5:1"],
    ["Offset", "22px"],
    ["Tap size", "38px"],
    ["Overflow", "48px"],
  ],
  hard: [
    ["Contrast", "4.2:1"],
    ["Offset", "21px"],
    ["Tap size", "42px"],
    ["Overflow", "28px"],
  ],
} as const;

const LEVELS = ["easy", "medium", "hard"] as const;

export function Dataset({ data }: { data: SiteData }) {
  const [level, setLevel] = useState<(typeof LEVELS)[number]>("easy");

  function onKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    const index = LEVELS.indexOf(level);
    const next =
      event.key === "ArrowRight" ? LEVELS[(index + 1) % LEVELS.length] : event.key === "ArrowLeft" ? LEVELS[(index + LEVELS.length - 1) % LEVELS.length] : null;
    if (!next) return;
    event.preventDefault();
    setLevel(next);
    requestAnimationFrame(() => document.getElementById(`diff-${next}`)?.focus());
  }

  return (
    <section className="section" id="dataset" aria-labelledby="dataset-title">
      <div className="wrap">
        <div className="section-head">
          <Kicker icon={Database}>The dataset</Kicker>
          <h2 id="dataset-title">{data.screenshots} screens, one flaw or none.</h2>
          <p className="lede">
            Four product screens, each rendered at 1280×800 and 390×844, deviceScaleFactor 1. Every page has exactly
            one flaw, or it is a clean control with none.
          </p>
        </div>
        <div className="screen-row">
          {SHOWS.map(([template, device, label]) => {
            const task =
              data.tasks.find((item) => item.template === template && item.device === device && item.box) ??
              data.tasks.find((item) => item.template === template && item.device === device);
            return (
              <article className="screen-card glass" key={template}>
                <h3>{label}</h3>
                {task ? (
                  <DeviceFrame
                    src={task.image}
                    width={task.width}
                    height={task.height}
                    alt={`${label} screenshot ${task.id}`}
                    device={task.device}
                    box={task.box}
                  />
                ) : null}
              </article>
            );
          })}
        </div>
        <p className="viewports">Desktop 1280×800 · Mobile 390×844</p>
        <div className="table-wrap">
          <table>
            <caption>Fail line for each flaw</caption>
            <thead>
              <tr>
                <th scope="col">Flaw</th>
                <th scope="col">Fail line</th>
              </tr>
            </thead>
            <tbody>
              {FLAWS.map(([flaw, line]) => (
                <tr key={flaw}>
                  <th scope="row">
                    <span className="flaw-name">
                      <FlawIcon type={FLAW_KEYS[FLAWS.findIndex(([name]) => name === flaw)] ?? "none"} />
                      {flaw}
                    </span>
                  </th>
                  <td>{line}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="difficulty">
          <h3>Authored targets</h3>
          <p>Difficulty moves the flaw toward the fail line. These are the authored values, not a single measured page.</p>
          <div className="tabs" role="tablist" aria-label="Difficulty" onKeyDown={onKeyDown}>
            {LEVELS.map((item) => (
              <button
                key={item}
                id={`diff-${item}`}
                type="button"
                role="tab"
                aria-selected={level === item}
                aria-controls="difficulty-panel"
                tabIndex={level === item ? 0 : -1}
                onClick={() => setLevel(item)}
              >
                {item}
              </button>
            ))}
          </div>
          <div className="target-grid" role="tabpanel" id="difficulty-panel" aria-labelledby={`diff-${level}`}>
            {AUTHORED[level].map(([name, value]) => (
              <div className="glass" key={name}>
                <span>{name}</span>
                <strong>{value}</strong>
              </div>
            ))}
          </div>
        </div>
        <article className="glass decoy">
          <h3>Decoys on hard pages</h3>
          <p>
            Hard pages also carry a decoy that looks wrong but passes: text at about 4.8:1, a 10px indent outside the
            group, and a 48px companion control. The graded flaw is the one that falls past the fail line. The decoy
            is there so a model can point at something that looks off and still be wrong.
          </p>
        </article>
        <p className="lede balance">
          The grid is balanced: 54 tasks per flaw, 90 per difficulty, 18 per flaw-and-difficulty cell. Question text is
          shared across images, so the wording never names the flaw.
        </p>
      </div>
    </section>
  );
}
