import { useEffect, useState } from "react";
import { useInView, useReducedMotion } from "framer-motion";
import { useRef } from "react";
import type { SiteData } from "../types";

const STEPS = [
  { no: "01", title: "Compose", body: "A pricing card with legal contrast, type, and spacing." },
  { no: "02", title: "Inject flaw", body: "One price is painted in the measured failing color. Nothing else changes." },
  { no: "03", title: "Render", body: "The page is captured at deviceScaleFactor 1, so a CSS pixel is a PNG pixel." },
  { no: "04", title: "Measure", body: "getComputedStyle and the WCAG ratio become the reference answer." },
];

function StepButton({
  index,
  active,
  onActive,
  no,
  title,
  body,
}: {
  index: number;
  active: boolean;
  onActive: (index: number) => void;
  no: string;
  title: string;
  body: string;
}) {
  const ref = useRef<HTMLButtonElement>(null);
  const reduce = useReducedMotion();
  const inView = useInView(ref, { margin: "-45% 0px -45% 0px" });
  useEffect(() => {
    if (inView) onActive(index);
  }, [inView, index, onActive]);
  return (
    <button
      ref={ref}
      className="step"
      type="button"
      aria-pressed={active}
      onClick={() => {
        onActive(index);
        ref.current?.scrollIntoView({ block: "center", behavior: reduce ? "auto" : "smooth" });
      }}
    >
      <div className="step-no">{no}</div>
      <h3>{title}</h3>
      <p>{body}</p>
    </button>
  );
}

export function Pipeline({ pipeline }: { pipeline: SiteData["pipeline"] }) {
  const reduce = useReducedMotion();
  const [step, setStep] = useState(0);
  const [shown, setShown] = useState(reduce ? pipeline.json_text.length : 0);
  const ink = step === 0 ? "#0d0f3a" : `rgb(${pipeline.fg.join(",")})`;
  const paper = `rgb(${pipeline.bg.join(",")})`;

  useEffect(() => {
    if (step < 3) {
      setShown(0);
      return;
    }
    if (reduce) {
      setShown(pipeline.json_text.length);
      return;
    }
    let count = 0;
    const timer = window.setInterval(() => {
      count = Math.min(pipeline.json_text.length, count + 3);
      setShown(count);
      if (count >= pipeline.json_text.length) window.clearInterval(timer);
    }, 16);
    return () => window.clearInterval(timer);
  }, [step, pipeline.json_text, reduce]);

  return (
    <section className="section wrap" id="pipeline" aria-labelledby="pipeline-title">
      <div className="section-head">
        <p className="kicker">Pipeline</p>
        <h2 id="pipeline-title">One screen, changed on purpose.</h2>
      </div>
      <div className="pipeline">
        <div className="stage-card">
          <div className={step >= 2 ? "mini frame" : "mini"}>
            <p>Studio</p>
            <p className="price" style={{ color: ink, background: paper }}>
              {pipeline.price}
            </p>
            <p>per month</p>
          </div>
          <pre className="json" aria-live="polite">
            {step === 3 ? pipeline.json_text.slice(0, shown) : " "}
          </pre>
        </div>
        <div className="steps">
          {STEPS.map((item, index) => (
            <StepButton key={item.title} index={index} active={step === index} onActive={setStep} {...item} />
          ))}
        </div>
      </div>
    </section>
  );
}
