import { animate, useReducedMotion } from "framer-motion";
import { Component, useEffect, useMemo, useState, type ReactNode } from "react";
import { useSearchParams } from "react-router";
import { DeviceFrame, FlawIcon } from "../brand";
import { formatMeasured } from "../format";
import { DIFFICULTY_ORDER, FLAW_LABEL, FLAW_ORDER, type Task } from "../types";
import { useSite } from "../data";
import { Rotunda } from "./Rotunda";

function hasWebGL() {
  try {
    const canvas = document.createElement("canvas");
    return Boolean(canvas.getContext("webgl2") || canvas.getContext("webgl"));
  } catch {
    return false;
  }
}

class WallBoundary extends Component<{ children: ReactNode; fallback: ReactNode }, { failed: boolean }> {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  render() {
    return this.state.failed ? this.props.fallback : this.props.children;
  }
}

function metric(task: Task) {
  const measured = task.measured_values;
  if (task.flaw_type === "low_contrast" && typeof measured.ratio === "number") {
    return { value: measured.ratio, text: (latest: number) => `${latest.toFixed(4)}:1` };
  }
  if (task.flaw_type === "misalignment" && typeof measured.offset_px === "number") {
    return { value: measured.offset_px, text: (latest: number) => `${Math.round(latest)}px` };
  }
  if (task.flaw_type === "small_tap_target" && typeof measured.width_px === "number") {
    return { value: measured.width_px, text: (latest: number) => `${Math.round(latest)}px wide` };
  }
  if (task.flaw_type === "text_overflow" && typeof measured.overflow_px === "number") {
    return { value: measured.overflow_px, text: (latest: number) => `${Math.round(latest)}px` };
  }
  return null;
}

function CountLine({ task }: { task: Task }) {
  const reduced = useReducedMotion();
  const item = metric(task);
  const [label, setLabel] = useState(item ? item.text(0) : "");
  useEffect(() => {
    const item = metric(task);
    if (!item) return;
    if (reduced) {
      setLabel(item.text(item.value));
      return;
    }
    const controls = animate(0, item.value, {
      duration: 0.9,
      ease: "easeOut",
      onUpdate: (latest) => setLabel(item.text(latest)),
      onComplete: () => setLabel(item.text(item.value)),
    });
    return () => controls.stop();
  }, [reduced, task]);
  if (!item) return null;
  return <p className="count-up">{label}</p>;
}

function matches(task: Task, flaw: string, difficulty: string, device: string) {
  if (flaw !== "all" && task.flaw_type !== flaw) return false;
  if (difficulty !== "all" && task.difficulty !== difficulty) return false;
  if (device !== "all" && task.device !== device) return false;
  return true;
}

export function ExplorerRoute() {
  const data = useSite();
  const reduced = useReducedMotion();
  const [params, setParams] = useSearchParams();
  const flaw = params.get("flaw") ?? "all";
  const difficulty = params.get("difficulty") ?? "all";
  const device = params.get("device") ?? "all";
  const [narrow, setNarrow] = useState(() => window.matchMedia("(max-width: 800px)").matches);
  const [webgl] = useState(hasWebGL);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [revealed, setRevealed] = useState(false);
  const fallback = narrow || reduced || !webgl;
  const matched = useMemo(
    () => data.tasks.map((task) => matches(task, flaw, difficulty, device)),
    [data.tasks, device, difficulty, flaw],
  );
  const visible = data.tasks.filter((_, index) => matched[index]);
  const selectedIndex = Math.max(0, data.tasks.findIndex((task) => task.id === selectedId));
  const selected = data.tasks[selectedIndex] ?? null;

  useEffect(() => {
    const media = window.matchMedia("(max-width: 800px)");
    const onChange = () => setNarrow(media.matches);
    media.addEventListener("change", onChange);
    return () => media.removeEventListener("change", onChange);
  }, []);

  useEffect(() => {
    setRevealed(false);
  }, [selectedId]);

  function setFilter(key: "flaw" | "difficulty" | "device", value: string) {
    const next = new URLSearchParams(params);
    if (value === "all") next.delete(key);
    else next.set(key, value);
    setParams(next);
  }

  function pick(index: number) {
    const task = data.tasks[index];
    if (task) setSelectedId(task.id);
  }

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if (event.key !== "ArrowRight" && event.key !== "ArrowLeft") return;
      const target = event.target;
      if (target instanceof HTMLInputElement || target instanceof HTMLTextAreaElement) return;
      const pool = visible.length ? visible : data.tasks;
      const current = pool.findIndex((task) => task.id === selectedId);
      const step = event.key === "ArrowRight" ? 1 : -1;
      const next = pool[(current + step + pool.length) % pool.length];
      if (!next) return;
      event.preventDefault();
      setSelectedId(next.id);
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [data.tasks, selectedId, visible]);

  const grid = (
    <div className="flat-grid">
      {visible.map((task) => (
        <button
          key={task.id}
          type="button"
          className={task.id === selected?.id ? "flat-card on" : "flat-card"}
          onClick={() => setSelectedId(task.id)}
        >
          <img src={task.image} alt="" width={320} height={task.device === "mobile" ? 200 : 180} loading="lazy" />
          <span>
            <FlawIcon type={task.flaw_type} />
            {FLAW_LABEL[task.flaw_type]} · {task.difficulty}
          </span>
        </button>
      ))}
    </div>
  );

  return (
    <section className="screen explorer" aria-labelledby="explorer-title">
      <div className="explorer-bar">
        <h1 id="explorer-title">Explorer</h1>
        <p>
          {visible.length} of {data.tasks.length}
        </p>
        <div className="pills" role="group" aria-label="Flaw">
          <Filter label="All flaws" pressed={flaw === "all"} onClick={() => setFilter("flaw", "all")} />
          {FLAW_ORDER.map((item) => (
            <Filter key={item} flaw={item} label={FLAW_LABEL[item]} pressed={flaw === item} onClick={() => setFilter("flaw", item)} />
          ))}
        </div>
        <div className="pills" role="group" aria-label="Difficulty">
          <Filter label="All difficulties" pressed={difficulty === "all"} onClick={() => setFilter("difficulty", "all")} />
          {DIFFICULTY_ORDER.map((item) => (
            <Filter key={item} label={item} pressed={difficulty === item} onClick={() => setFilter("difficulty", item)} />
          ))}
        </div>
        <div className="pills" role="group" aria-label="Device">
          <Filter label="All devices" pressed={device === "all"} onClick={() => setFilter("device", "all")} />
          <Filter label="Desktop" pressed={device === "desktop"} onClick={() => setFilter("device", "desktop")} />
          <Filter label="Mobile" pressed={device === "mobile"} onClick={() => setFilter("device", "mobile")} />
        </div>
      </div>
      <div className="explorer-body">
        <div className="explorer-stage">
          {fallback ? (
            grid
          ) : (
            <WallBoundary fallback={grid}>
              <Rotunda tasks={data.tasks} matched={matched} selected={selected && selectedId ? selectedIndex : -1} onSelect={pick} />
            </WallBoundary>
          )}
          <p className="wall-hint">{fallback ? "Grid fallback." : "Drag or scroll the wall. Arrows move the selection."}</p>
        </div>
        <aside className="explorer-detail glass">
          {selected && selectedId ? (
            <Detail task={selected} revealed={revealed} onReveal={() => setRevealed(true)} />
          ) : (
            <p>Choose a screen. The question stays here. The measurement waits until you reveal it.</p>
          )}
        </aside>
      </div>
    </section>
  );
}

function Filter({
  label,
  pressed,
  onClick,
  flaw,
}: {
  label: string;
  pressed: boolean;
  onClick: () => void;
  flaw?: string;
}) {
  return (
    <button type="button" className="button" aria-pressed={pressed} onClick={onClick}>
      {flaw ? <FlawIcon type={flaw} /> : null}
      {label}
    </button>
  );
}

function Detail({ task, revealed, onReveal }: { task: Task; revealed: boolean; onReveal: () => void }) {
  const box = revealed && task.flaw_type !== "none" ? task.box : null;
  return (
    <div>
      <h2>
        {revealed ? (
          <>
            <FlawIcon type={task.flaw_type} /> {FLAW_LABEL[task.flaw_type]}
          </>
        ) : (
          "Screen"
        )}
      </h2>
      <p className="mono-line">
        {task.template} · {task.device} · {task.width}×{task.height}
      </p>
      <DeviceFrame src={task.image} width={task.width} height={task.height} alt="" device={task.device} box={box} />
      <p className="question">{task.question}</p>
      {task.options ? (
        <ul className="options">
          {task.options.map((option) => (
            <li key={option}>{option}</li>
          ))}
        </ul>
      ) : (
        <p>Answer format: an integer count.</p>
      )}
      {revealed ? (
        <div className="reveal" aria-live="polite">
          <CountLine task={task} />
          <p>
            <strong>Answer.</strong> {String(task.answer)}
          </p>
          <p>
            <strong>Measurement.</strong> {formatMeasured(task)}
          </p>
          {task.flaw_type !== "none" && !task.box ? <p>No bounding box was recorded for this page.</p> : null}
        </div>
      ) : (
        <button type="button" className="button button-solid" onClick={onReveal}>
          Reveal measurement
        </button>
      )}
    </div>
  );
}
