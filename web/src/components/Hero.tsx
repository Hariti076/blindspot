import { useState, type PointerEvent } from "react";
import { Eye, GitBranch } from "lucide-react";
import { DeviceFrame, Kicker } from "../brand";
import { contrastRatio, mixRgb } from "../contrast";
import type { SiteData } from "../types";

const INK: [number, number, number] = [13, 15, 58];
const PAPER: [number, number, number] = [254, 254, 254];
const FAIL_LINE = 4.5;

function measuredRatio(value: unknown) {
  return typeof value === "number" ? `${value}:1` : null;
}

export function Hero({ data }: { data: SiteData }) {
  const [amount, setAmount] = useState(72);
  const fg = mixRgb(INK, PAPER, amount / 100);
  const ratio = contrastRatio(fg, PAPER);
  const pass = ratio >= FAIL_LINE;
  const desktop =
    data.tasks.find((task) => task.id === "pricing-low_contrast-easy-desktop-0001") ?? data.example;
  const desktopRatio =
    "measured_values" in desktop ? measuredRatio(desktop.measured_values.ratio) : `${data.example.ratio}:1`;
  const stats = [
    [data.screenshots, "screenshots"],
    [data.validation_failed, "validation failures"],
    [data.flaw_types, "flaw types"],
    [data.scored_tasks, "scored tasks"],
  ] as const;

  function spotlight(event: PointerEvent<HTMLElement>) {
    const rect = event.currentTarget.getBoundingClientRect();
    event.currentTarget.style.setProperty("--sx", `${event.clientX - rect.left}px`);
    event.currentTarget.style.setProperty("--sy", `${event.clientY - rect.top}px`);
  }

  return (
    <section className="hero-stage" id="hero" aria-labelledby="hero-title" onPointerMove={spotlight}>
      <div className="hero-mesh" aria-hidden="true" />
      <div className="hero-dots" aria-hidden="true" />
      <div className="hero-spot" aria-hidden="true" />
      <div className="wrap hero-grid">
        <div className="copy">
          <Kicker icon={Eye}>Benchmark</Kicker>
          <h1 id="hero-title">Can an AI that builds a screen also see what's wrong with one?</h1>
          <p className="lede">Measured from the live page, never written by a model.</p>
          <div className="actions">
            <a className="button button-solid" href="#results">
              See the scores
            </a>
            <a className="button" href="https://github.com/Hariti076/blindspot">
              <GitBranch size={16} aria-hidden="true" />
              GitHub
            </a>
          </div>
        </div>
        <div className="hero-mock float">
          {"image" in desktop ? (
            <DeviceFrame
              src={desktop.image}
              width={desktop.width}
              height={desktop.height}
              alt={`Pricing screenshot ${desktop.id}`}
              device={desktop.device}
              box={desktop.box}
              tip={desktopRatio}
            />
          ) : null}
          <DeviceFrame
            src={data.example.image}
            width={data.example.width}
            height={data.example.height}
            alt={`Pricing screenshot ${data.example.id}`}
            device={data.example.device}
            box={data.example.box}
            tip={`${data.example.ratio}:1`}
          />
        </div>
        <dl className="stats">
          {stats.map(([value, label]) => (
            <div className="stat glass" key={label}>
              <dd>{value}</dd>
              <dt>{label}</dt>
            </div>
          ))}
        </dl>
        <article className="demo glass" aria-labelledby="demo-title">
          <Kicker icon={Eye}>Live contrast</Kicker>
          <div className="demo-card">
            <p>Studio</p>
            <p className="price" style={{ color: `rgb(${fg.join(",")})` }} aria-hidden="true">
              $36 / month
            </p>
            <p>$36 / month, painted in the color from the slider. This card is a demo, not a scored task.</p>
          </div>
          <label className="slider" htmlFor="contrast-slider">
            Text color
            <input
              id="contrast-slider"
              type="range"
              min={0}
              max={100}
              value={amount}
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={amount}
              aria-valuetext={`${ratio.toFixed(2)} to 1, ${pass ? "pass" : "fail"}`}
              onChange={(event) => setAmount(Number(event.target.value))}
            />
          </label>
          <p className="ratio-row">
            <span className="ratio">{ratio.toFixed(2)}:1</span>
            <span className="pill" data-pass={pass ? "true" : "false"}>
              {pass ? "Pass" : "Fail"}
            </span>
          </p>
          <p>
            Fail line {FAIL_LINE}:1. rgb({fg.join(", ")}) on rgb({PAPER.join(", ")}).
          </p>
        </article>
      </div>
    </section>
  );
}
