import { useState } from "react";
import { useReducedMotion } from "framer-motion";
import { CircleOff, Ruler, TextCursor } from "lucide-react";
import { FlawIcon, ModelBadge } from "../brand";
import { useSite } from "../data";
import { DIFFICULTY_ORDER, FLAW_LABEL, FLAW_ORDER } from "../types";

type Tab = "compare" | "gemini-2.5-flash" | "gemma3:4b";

function Ring({ accuracy, label }: { accuracy: number; label: string }) {
  const radius = 26;
  const length = 2 * Math.PI * radius;
  return (
    <article className="glass kpi">
      <svg className="mini-ring" viewBox="0 0 64 64" aria-hidden="true">
        <circle cx="32" cy="32" r={radius} className="ring-track" />
        <circle
          cx="32"
          cy="32"
          r={radius}
          className="ring-value"
          style={{ strokeDasharray: length, strokeDashoffset: length * (1 - accuracy) }}
        />
      </svg>
      <p className="kpi-num">{accuracy.toFixed(4)}</p>
      <p>{label}</p>
    </article>
  );
}

export function ResultsRoute({ theme }: { theme: "light" | "dark" }) {
  const data = useSite();
  const reduced = useReducedMotion();
  const [tab, setTab] = useState<Tab>("compare");
  const gemini = data.summary["gemini-2.5-flash"];
  const gemma = data.summary["gemma3:4b"];
  const models = tab === "compare" ? data.models : [tab];
  const findings = [
    {
      icon: TextCursor,
      tone: "flaw-icon-text_overflow",
      title: "Clipped text is the easiest",
      body: `Clipped text is the easiest flaw for both models. gemini-2.5-flash scored ${gemini.by_flaw.text_overflow.correct}/${gemini.by_flaw.text_overflow.total}. gemma3:4b scored ${gemma.by_flaw.text_overflow.correct}/${gemma.by_flaw.text_overflow.total}.`,
    },
    {
      icon: CircleOff,
      tone: "flaw-icon-none",
      title: "Clean screens are the hardest",
      body: `Clean screens are the hardest. Both models report a flaw where the measurement found none. gemini-2.5-flash scored ${gemini.by_flaw.none.correct}/${gemini.by_flaw.none.total}. gemma3:4b scored ${gemma.by_flaw.none.correct}/${gemma.by_flaw.none.total}.`,
    },
    {
      icon: Ruler,
      tone: "flaw-icon-misalignment",
      title: "Difficulty barely moves Gemini",
      body: `gemini-2.5-flash scored ${gemini.by_difficulty.easy.correct}/${gemini.by_difficulty.easy.total} easy, ${gemini.by_difficulty.medium.correct}/${gemini.by_difficulty.medium.total} medium, and ${gemini.by_difficulty.hard.correct}/${gemini.by_difficulty.hard.total} hard. Difficulty barely moves the score, so the failure is detection, not fine measurement.`,
    },
  ];

  return (
    <section className={`screen cortex${reduced ? " is-static" : ""}`} aria-labelledby="results-title" data-theme={theme}>
      <svg className="pulse" viewBox="0 0 1200 160" preserveAspectRatio="none" aria-hidden="true">
        <path className="pulse-line" d="M0 90 H140 L168 90 L190 28 L214 132 L236 90 H1200" />
      </svg>
      <header className="cortex-head">
        <div>
          <h1 id="results-title">What the two complete runs scored.</h1>
          <p className="lede">
            {data.scored_tasks}-task subset, seed 270 (12 per flaw, 20 per difficulty). Temperature 0, exact-match
            parsing. Any reply that is not the answer alone scores incorrect. Both models answered every task.
          </p>
        </div>
        <div className="tabs" role="tablist" aria-label="Model">
          {(
            [
              ["compare", "Compare"],
              ["gemini-2.5-flash", "Gemini"],
              ["gemma3:4b", "Gemma"],
            ] as const
          ).map(([id, label]) => (
            <button key={id} type="button" role="tab" aria-selected={tab === id} onClick={() => setTab(id)}>
              {label}
            </button>
          ))}
        </div>
      </header>
      <div className="bento">
        <Ring accuracy={gemini.accuracy} label="gemini-2.5-flash" />
        <Ring accuracy={gemma.accuracy} label="gemma3:4b" />
        <article className="glass kpi">
          <p className="kpi-num">{data.scored_tasks}</p>
          <p>scored tasks</p>
        </article>
        <article className="glass kpi">
          <p className="kpi-num">{data.flaw_types}</p>
          <p>flaw types</p>
        </article>
        <article className="glass bento-chart">
          <h2>By flaw type</h2>
          <p>Correct answers. Each flaw has the same number of scored tasks.</p>
          <ul className="icon-bars">
            {FLAW_ORDER.map((flaw) => (
              <li key={flaw}>
                <span className="flaw-name">
                  <FlawIcon type={flaw} />
                  {FLAW_LABEL[flaw]}
                </span>
                <div className="series">
                  {models.map((model) => {
                    const bucket = data.summary[model].by_flaw[flaw];
                    return (
                      <div className="bar-row" key={model}>
                        <span className="sr">{model}</span>
                        <div className="track">
                          <div
                            className={model.includes("gemma") ? "grow fill fill-coral" : "grow fill"}
                            style={{ width: `${(bucket.correct / bucket.total) * 100}%` }}
                          />
                        </div>
                        <span className="bar-value">
                          {bucket.correct}/{bucket.total}
                        </span>
                      </div>
                    );
                  })}
                </div>
              </li>
            ))}
          </ul>
        </article>
        <article className="glass bento-chart">
          <h2>By difficulty</h2>
          <p>Correct answers. Each difficulty has the same number of scored tasks.</p>
          <ul className="icon-bars">
            {DIFFICULTY_ORDER.map((level) => (
              <li key={level}>
                <span className="flaw-name">{level}</span>
                <div className="series">
                  {models.map((model) => {
                    const bucket = data.summary[model].by_difficulty[level];
                    return (
                      <div className="bar-row" key={model}>
                        <span className="sr">{model}</span>
                        <div className="track">
                          <div
                            className={model.includes("gemma") ? "grow fill fill-coral" : "grow fill"}
                            style={{ width: `${(bucket.correct / bucket.total) * 100}%` }}
                          />
                        </div>
                        <span className="bar-value">
                          {bucket.correct}/{bucket.total}
                        </span>
                      </div>
                    );
                  })}
                </div>
              </li>
            ))}
          </ul>
        </article>
        <article className="glass insight">
          <CircleOff className="flaw-icon-none" size={20} aria-hidden="true" />
          <h2>No flaw is hardest</h2>
          <p>{findings[1].body}</p>
          <p className="model-row">
            <ModelBadge model="gemini-2.5-flash" />
            <ModelBadge model="gemma3:4b" />
          </p>
        </article>
        {findings.map((card) => (
          <article className="glass finding mini" key={card.title}>
            <card.icon className={card.tone} size={18} aria-hidden="true" />
            <h2>{card.title}</h2>
            <p>{card.body}</p>
          </article>
        ))}
      </div>
    </section>
  );
}
