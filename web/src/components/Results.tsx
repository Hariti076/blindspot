import { useEffect, useState } from "react";
import { motion, useInView, useReducedMotion } from "framer-motion";
import { useRef } from "react";
import { DIFFICULTY_ORDER, FLAW_LABEL, FLAW_ORDER, type SiteData } from "../types";

function CountUp({ value }: { value: number }) {
  const reduce = useReducedMotion();
  const ref = useRef<HTMLSpanElement>(null);
  const inView = useInView(ref, { once: true, amount: 0.6 });
  const [shown, setShown] = useState(reduce ? value : 0);
  useEffect(() => {
    if (!inView) return;
    if (reduce) {
      setShown(value);
      return;
    }
    const start = performance.now();
    let frame = 0;
    const tick = (now: number) => {
      const t = Math.min(1, (now - start) / 700);
      setShown(Math.round(value * t));
      if (t < 1) frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [inView, reduce, value]);
  return <span ref={ref}>{shown}</span>;
}

export function Results({ data }: { data: SiteData }) {
  const reduce = useReducedMotion();
  const [mode, setMode] = useState<"flaw" | "difficulty">("flaw");
  const real = !data.results.placeholder && data.results.summary;
  const keys = mode === "flaw" ? [...FLAW_ORDER] : [...DIFFICULTY_ORDER];
  const counts = mode === "flaw" ? data.counts.by_flaw : data.counts.by_difficulty;
  const maxCount = Math.max(...keys.map((key) => counts[key] ?? 0), 1);

  return (
    <section className="section wrap" id="results" aria-labelledby="results-title">
      <div className="section-head">
        <p className="kicker">Results</p>
        <h2 id="results-title">{real ? "What the models scored." : "Scores wait on a real run."}</h2>
      </div>
      {real ? null : (
        <p className="banner">Placeholder. No model has been scored. These bars count tasks in the set, not accuracy.</p>
      )}
      <div className="toggle" role="group" aria-label="Result grouping">
        <button type="button" aria-pressed={mode === "flaw"} onClick={() => setMode("flaw")}>
          By flaw type
        </button>
        <button type="button" aria-pressed={mode === "difficulty"} onClick={() => setMode("difficulty")}>
          By difficulty
        </button>
      </div>
      {real && data.results.summary
        ? data.results.models.map((model) => {
            const summary = data.results.summary?.[model];
            return (
              <div key={model}>
                <h3>
                  {model} · <CountUp value={Math.round((summary?.accuracy ?? 0) * 100)} />%
                </h3>
                <BarList
                  rows={keys.map((key) => {
                    const bucket = mode === "flaw" ? summary?.by_flaw[key] : summary?.by_difficulty[key];
                    return {
                      label: FLAW_LABEL[key] ?? key,
                      value: Math.round((bucket?.accuracy ?? 0) * 100),
                      width: (bucket?.accuracy ?? 0) * 100,
                    };
                  })}
                  reduce={Boolean(reduce)}
                />
              </div>
            );
          })
        : (
            <BarList
              rows={keys.map((key) => ({
                label: FLAW_LABEL[key] ?? key,
                value: counts[key] ?? 0,
                width: ((counts[key] ?? 0) / maxCount) * 100,
              }))}
              reduce={reduce ?? false}
            />
          )}
    </section>
  );
}

function BarList({
  rows,
  reduce,
}: {
  rows: { label: string; value: number; width: number }[];
  reduce: boolean;
}) {
  return (
    <div className="bars">
      {rows.map((row) => (
        <div className="bar-row" key={row.label}>
          <span>{row.label}</span>
          <div className="track">
            <motion.div
              className="fill"
              initial={{ scaleX: reduce ? row.width / 100 : 0 }}
              whileInView={{ scaleX: row.width / 100 }}
              viewport={{ once: true, amount: 0.6 }}
              transition={{ duration: reduce ? 0 : 0.7, ease: "easeOut" }}
            />
          </div>
          <span className="bar-value">
            <CountUp value={row.value} />
          </span>
        </div>
      ))}
    </div>
  );
}
