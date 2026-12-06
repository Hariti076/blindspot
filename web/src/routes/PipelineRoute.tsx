import { animate, useReducedMotion } from "framer-motion";
import Lenis from "lenis";
import { Blend, Camera, Check, Layers, Pause, Play, Ruler, ScanLine, X } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { useSite } from "../data";
import {
  STAGE_MS,
  STAGES,
  buildScenarios,
  captionFor,
  logFor,
  type Scenario,
} from "../pipeline/scenarios";

const ICONS = [Layers, Blend, Camera, Ruler, ScanLine] as const;

function Readout({ scenario, active }: { scenario: Scenario; active: boolean }) {
  const reduced = useReducedMotion();
  const count = scenario.count;
  const [label, setLabel] = useState(() => {
    if (!count) return scenario.verified ? "clean" : "reject";
    return count.kind === "ratio" ? "0.0000:1" : "0px";
  });
  useEffect(() => {
    if (!count || !active) return;
    if (reduced) {
      setLabel(count.kind === "ratio" ? `${count.value.toFixed(4)}:1` : `${count.value}px`);
      return;
    }
    const controls = animate(0, count.value, {
      duration: 0.9,
      ease: "easeOut",
      onUpdate: (latest) => setLabel(count.kind === "ratio" ? `${latest.toFixed(4)}:1` : `${Math.round(latest)}px`),
      onComplete: () => setLabel(count.kind === "ratio" ? `${count.value.toFixed(4)}:1` : `${count.value}px`),
    });
    return () => controls.stop();
  }, [active, count, reduced, scenario.id]);
  return <span className="explode-readout">{label}</span>;
}

export function PipelineRoute() {
  const data = useSite();
  const reduced = useReducedMotion();
  const scenarios = useMemo(() => buildScenarios(data.example), [data.example]);
  const [cursor, setCursor] = useState({ scenario: 0, stage: 0 });
  const [playing, setPlaying] = useState(!reduced);
  const [speed, setSpeed] = useState(1);
  const [hovering, setHovering] = useState(false);
  const playingRef = useRef(playing);
  const hoveringRef = useRef(false);
  const wrapRef = useRef<HTMLDivElement>(null);
  const contentRef = useRef<HTMLDivElement>(null);
  const pillsRef = useRef<HTMLDivElement>(null);
  const lenisRef = useRef<Lenis | null>(null);
  playingRef.current = playing;
  hoveringRef.current = hovering;
  const scenario = scenarios[cursor.scenario];

  const [hidden, setHidden] = useState(false);
  useEffect(() => {
    const sync = () => setHidden(document.hidden);
    document.addEventListener("visibilitychange", sync);
    return () => document.removeEventListener("visibilitychange", sync);
  }, []);

  useEffect(() => {
    if (reduced || !playing || hovering || hidden) return;
    const timer = window.setTimeout(() => {
      setCursor((current) => {
        if (current.stage < STAGES.length - 1) return { scenario: current.scenario, stage: current.stage + 1 };
        return { scenario: (current.scenario + 1) % scenarios.length, stage: 0 };
      });
    }, STAGE_MS / speed);
    return () => window.clearTimeout(timer);
  }, [cursor, hidden, hovering, playing, reduced, scenarios.length, speed]);

  useEffect(() => {
    if (reduced) return;
    const wrapper = wrapRef.current;
    const content = contentRef.current;
    if (!wrapper || !content) return;
    const lenis = new Lenis({
      wrapper,
      content,
      eventsTarget: wrapper.parentElement ?? wrapper,
      autoRaf: true,
    });
    lenisRef.current = lenis;
    lenis.on("virtual-scroll", () => {
      if (playingRef.current) setPlaying(false);
    });
    lenis.on("scroll", () => {
      if (playingRef.current || hoveringRef.current) return;
      const stage = Math.round(lenis.progress * (STAGES.length - 1));
      setCursor((current) => (current.stage === stage ? current : { ...current, stage }));
    });
    return () => {
      lenis.destroy();
      lenisRef.current = null;
    };
  }, [reduced]);

  useEffect(() => {
    const strip = pillsRef.current;
    if (!strip) return;
    const mark = () => {
      const more = strip.scrollLeft + strip.clientWidth < strip.scrollWidth - 1;
      strip.classList.toggle("more", more);
    };
    mark();
    strip.addEventListener("scroll", mark, { passive: true });
    const observer = new ResizeObserver(mark);
    observer.observe(strip);
    return () => {
      strip.removeEventListener("scroll", mark);
      observer.disconnect();
    };
  }, []);

  useEffect(() => {
    const strip = pillsRef.current;
    const active = strip?.querySelector<HTMLButtonElement>('[aria-pressed="true"]');
    if (!strip || !active) return;
    const left = active.offsetLeft - strip.offsetLeft;
    strip.scrollTo({ left: Math.max(0, left), behavior: reduced ? "auto" : "smooth" });
  }, [cursor.scenario, reduced]);

  function chooseStage(stage: number) {
    setPlaying(false);
    setCursor((current) => ({ ...current, stage }));
    const lenis = lenisRef.current;
    if (lenis) lenis.scrollTo((stage / (STAGES.length - 1)) * lenis.limit, { immediate: true });
  }

  const image = scenario.taskId ? `/screens/${scenario.taskId}.png` : data.example.image;
  const caption = captionFor(scenario, cursor.stage);
  const entry = logFor(scenario, cursor.stage);
  const mono = scenario.taskId
    ? entry.includes(scenario.taskId)
      ? entry
      : `${entry} · ${scenario.taskId}`
    : `${entry} · validation gate, 0 pages failed`;
  const logKey = `${scenario.id}:${cursor.stage}`;
  const StampIcon = scenario.verified ? Check : X;

  return (
    <section className="screen pipeline" aria-labelledby="pipeline-title">
      <div className="pipeline-rail" role="group" aria-label="Pipeline stages">
        <h1 id="pipeline-title">How it works</h1>
        {STAGES.map((title, index) => {
          const Icon = ICONS[index];
          const active = index === cursor.stage;
          return (
            <button
              key={title}
              type="button"
              className={active ? "step on" : "step"}
              aria-current={active ? "step" : undefined}
              onClick={() => chooseStage(index)}
            >
              <Icon size={16} aria-hidden="true" />
              {title}
            </button>
          );
        })}
      </div>
      <div
        className="explode-wrap"
        onPointerEnter={(event) => {
          if (event.pointerType === "mouse") setHovering(true);
        }}
        onPointerLeave={() => setHovering(false)}
      >
        <div className="scrub explode-scrub" ref={wrapRef}>
          <div className="scrub-space pipeline-space" ref={contentRef} />
        </div>
        <div className="explode" style={{ ["--slot" as string]: cursor.stage }} aria-hidden="true">
          <div className="station-track">
            {STAGES.map((title, index) => {
              const Icon = ICONS[index];
              const distance = Math.abs(index - cursor.stage);
              return (
                <div key={title} className={`station glass${index === cursor.stage ? " on" : ""}${distance <= 1 ? " near" : ""}`}>
                  <Icon size={16} aria-hidden="true" />
                  <span>{title}</span>
                </div>
              );
            })}
          </div>
          <div className="shot-card">
            <img src={image} alt="" />
            <span className={`measure-box${cursor.stage >= 3 ? " on" : ""}`} />
            <span className={`readout-tip${cursor.stage >= 3 ? " on" : ""}`}>
              <Readout scenario={scenario} active={cursor.stage >= 3} />
            </span>
            {cursor.stage === 4 ? (
              <span key={`${scenario.id}-stamp`} className={`stamp ${scenario.verified ? "pass" : "fail"}${reduced ? " is-static" : " show"}`}>
                <StampIcon size={16} aria-hidden="true" />
                {scenario.verified ? "VERIFIED" : "REJECTED"}
              </span>
            ) : null}
          </div>
        </div>
      </div>
      <aside className="pipeline-log glass">
        <p className="kicker">Illustration of the pipeline</p>
        <p key={`${logKey}:caption`}>{caption}</p>
        {mono !== caption ? (
          <p key={`${logKey}:entry`} className="mono-line">
            {mono}
          </p>
        ) : null}
      </aside>
      <div className="pipeline-controls">
        {reduced ? null : (
          <button type="button" className="button button-solid" aria-pressed={playing} onClick={() => setPlaying((value) => !value)}>
            {playing ? <Pause size={16} aria-hidden="true" /> : <Play size={16} aria-hidden="true" />}
            {playing ? "Pause" : "Play"}
          </button>
        )}
        <input
          className="scrubber"
          type="range"
          min={0}
          max={STAGES.length - 1}
          step={1}
          value={cursor.stage}
          aria-label="Stage"
          aria-valuetext={STAGES[cursor.stage]}
          onChange={(event) => chooseStage(Number(event.target.value))}
        />
        {reduced ? null : (
          <button
            type="button"
            className="button"
            aria-label="Speed"
            onClick={() => setSpeed((value) => (value === 0.5 ? 1 : value === 1 ? 2 : 0.5))}
          >
            {speed}×
          </button>
        )}
        <div className="pills" role="group" aria-label="Scenarios" ref={pillsRef}>
          {scenarios.map((item, index) => (
            <button
              key={item.id}
              type="button"
              className="button"
              aria-pressed={index === cursor.scenario}
              onClick={() => {
                setPlaying(false);
                setCursor({ scenario: index, stage: cursor.stage });
              }}
            >
              {item.label}
            </button>
          ))}
        </div>
      </div>
    </section>
  );
}
