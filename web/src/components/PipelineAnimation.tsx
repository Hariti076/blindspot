import { AnimatePresence, animate, motion } from "framer-motion";
import { Blend, Camera, Layers, Ruler, ScanLine } from "lucide-react";
import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import type { Example } from "../types";
import "./pipeline.css";

const STAGE_MS = 2000;
const STAGES = ["Compose", "Inject", "Render", "Measure", "Check"] as const;
const STAGE_ICONS = [Layers, Blend, Camera, Ruler, ScanLine] as const;
const SCENARIO_COUNT = 6;
const TAP_SCALE = 32 / 44;
const EASY_CONTRAST_BAND = "2.12-3.28";

const STAGE_COPY = [
  "Compose a legal page from a template, palette, typeface, and copy chosen by seed.",
  "Inject one flaw, or none, and record that intent in manifest.jsonl.",
  "Render a PNG at deviceScaleFactor 1. The HTML sits beside it.",
  "Measure the live DOM. The remeasurement, not the intent, is the answer.",
  "Check the pixels. A flaw outside its difficulty band writes nothing.",
] as const;

type Inject = "contrast" | "shift" | "tap" | "clip" | "clean" | "reject";

type Scenario = {
  id: string;
  label: string;
  intent: string;
  template: string;
  palette: string;
  typeface: string;
  seed: string | null;
  viewport: string;
  inject: Inject;
  taskId: string | null;
  measureCaption: string;
  measureLog: string;
  detail: string;
  count: { kind: "ratio" | "px"; value: number } | null;
  verified: boolean;
};

type Cursor = { scenario: number; stage: number };

function rgb(channels: number[]) {
  return `rgb(${channels.join(", ")})`;
}

function buildScenarios(example: Example): Scenario[] {
  const fg = rgb(example.fg);
  const bg = rgb(example.bg);
  return [
    {
      id: "low-contrast",
      label: "Low contrast",
      intent: "low_contrast",
      template: "pricing",
      palette: "light",
      typeface: "Source Serif 4",
      seed: "2116423141",
      viewport: "390×844",
      inject: "contrast",
      taskId: example.id,
      measureCaption: `${example.target_text} measured at ${example.ratio}:1, ${fg} on ${bg}.`,
      measureLog: `ratio ${example.ratio}:1  ${fg} on ${bg}`,
      detail: `${fg} on ${bg}`,
      count: { kind: "ratio", value: example.ratio },
      verified: true,
    },
    {
      id: "misalignment",
      label: "Misalignment",
      intent: "misalignment",
      template: "pricing",
      palette: "light",
      typeface: "IBM Plex Mono",
      seed: "4258212611",
      viewport: "1280×800",
      inject: "shift",
      taskId: "pricing-misalignment-easy-desktop-0001",
      measureCaption: "Studio is 28px off the shared x edge.",
      measureLog: "offset 28px on the x axis",
      detail: "off the x axis",
      count: { kind: "px", value: 28 },
      verified: true,
    },
    {
      id: "small-target",
      label: "Small target",
      intent: "small_tap_target",
      template: "pricing",
      palette: "light",
      typeface: "Source Serif 4",
      seed: "1934377602",
      viewport: "1280×800",
      inject: "tap",
      taskId: "pricing-small_tap_target-easy-desktop-0001",
      measureCaption: "The Go control is 32 by 32 pixels. The fail line is 44px.",
      measureLog: "32px by 32px, fail line 44px",
      detail: "by 32px, fail line 44px",
      count: { kind: "px", value: 32 },
      verified: true,
    },
    {
      id: "clipped-text",
      label: "Clipped text",
      intent: "text_overflow",
      template: "pricing",
      palette: "light",
      typeface: "IBM Plex Mono",
      seed: "4027665731",
      viewport: "1280×800",
      inject: "clip",
      taskId: "pricing-text_overflow-easy-desktop-0001",
      measureCaption: "96px of Professional workspace runs past the box.",
      measureLog: "overflow 96px, client 115px, scroll 211px",
      detail: "past the box, client 115px, scroll 211px",
      count: { kind: "px", value: 96 },
      verified: true,
    },
    {
      id: "clean",
      label: "No flaw",
      intent: "none",
      template: "pricing",
      palette: "light",
      typeface: "Inter",
      seed: "1577066650",
      viewport: "1280×800",
      inject: "clean",
      taskId: "pricing-none-easy-desktop-0001",
      measureCaption: "This page measured clean. Answer 0. There is no flaw.",
      measureLog: "has_flaw false",
      detail: "",
      count: null,
      verified: true,
    },
    {
      id: "rejected",
      label: "Rejected",
      intent: "low_contrast",
      template: "pricing",
      palette: "light",
      typeface: "Source Serif 4",
      seed: null,
      viewport: "1280×800",
      inject: "reject",
      taskId: null,
      measureCaption: `Measured contrast is outside the easy band ${EASY_CONTRAST_BAND}.`,
      measureLog: `outside the easy band ${EASY_CONTRAST_BAND}`,
      detail: "",
      count: null,
      verified: false,
    },
  ];
}

function captionFor(scenario: Scenario, stage: number) {
  if (stage === 0) return STAGE_COPY[0];
  if (stage === 1) {
    const flaw = scenario.intent === "none" ? "no flaw" : "one flaw";
    return `Inject ${flaw}. intent: ${scenario.intent} is written to manifest.jsonl.`;
  }
  if (stage === 2) return `Render at ${scenario.viewport}, deviceScaleFactor 1. The HTML sits beside the PNG.`;
  if (stage === 3) return scenario.measureCaption;
  return scenario.verified
    ? "Pixel check passed. ground_truth written."
    : "Flaw outside the difficulty band. Nothing written.";
}

function logFor(scenario: Scenario, stage: number) {
  if (stage === 0) {
    return scenario.seed
      ? `{"seed":1,"child_seed":${scenario.seed},"template":"${scenario.template}","font":"${scenario.typeface}"}`
      : `{"seed":1,"template":"${scenario.template}","difficulty":"easy"}`;
  }
  if (stage === 1) return `intent: ${scenario.intent}`;
  if (stage === 2) return "page.png  page.html";
  if (stage === 3) return scenario.measureLog;
  return scenario.verified ? "ground_truth written" : "flaw outside difficulty band, nothing written";
}

function useReducedMotion() {
  const [reduced, setReduced] = useState(
    () => window.matchMedia("(prefers-reduced-motion: reduce)").matches,
  );
  useEffect(() => {
    const media = window.matchMedia("(prefers-reduced-motion: reduce)");
    const onChange = () => setReduced(media.matches);
    media.addEventListener("change", onChange);
    return () => media.removeEventListener("change", onChange);
  }, []);
  return reduced;
}

function CountReadout({ kind, value }: { kind: "ratio" | "px"; value: number }) {
  const format = (latest: number) => (kind === "ratio" ? `${latest.toFixed(4)}:1` : `${Math.round(latest)}px`);
  const [label, setLabel] = useState(() => format(0));
  useEffect(() => {
    const controls = animate(0, value, {
      duration: 1.15,
      ease: "easeOut",
      onUpdate: (latest) => setLabel(format(latest)),
      onComplete: () => setLabel(format(value)),
    });
    return () => controls.stop();
  }, [kind, value]);
  return <span className="tabular-nums">{label}</span>;
}

function ShuffleValue({ options, finalValue }: { options: readonly string[]; finalValue: string }) {
  const sequence = [...options.filter((item) => item !== finalValue).slice(0, 2), finalValue];
  return (
    <span className="relative block h-4 overflow-hidden">
      {sequence.map((value, index) => {
        const last = index === sequence.length - 1;
        const start = 0.08 + index * 0.28;
        return (
          <motion.span
            key={value}
            className="absolute top-0 left-0 text-[11px] whitespace-nowrap text-[var(--text)]"
            initial={{ opacity: 0 }}
            animate={{ opacity: last ? [0, 0, 1] : [0, 1, 1, 0] }}
            transition={{
              duration: 1.5,
              times: last ? [0, 0.68, 0.86] : [start, start + 0.08, start + 0.2, start + 0.28],
            }}
          >
            {value}
          </motion.span>
        );
      })}
    </span>
  );
}

function Chip({ label, children }: { label: string; children: ReactNode }) {
  return (
    <span className="flex h-8 shrink-0 items-center gap-1 border border-[var(--line)] bg-[var(--surface)] px-1.5">
      <span className="text-[10px] tracking-wide text-[var(--muted)] uppercase">{label}</span>
      {children}
    </span>
  );
}

function boxMotion(show: boolean) {
  return {
    opacity: show ? 1 : 0,
    scale: show ? 1 : 0.94,
  };
}

function ProductScreen({
  scenario,
  stage,
  fg,
  price,
}: {
  scenario: Scenario;
  stage: number;
  fg: string;
  price: string;
}) {
  const shown = stage > 0;
  const inject = scenario.inject;
  const checking = stage >= 3;
  return (
    <div className="absolute top-[18%] left-[8%] h-[64%] w-[84%] overflow-hidden border border-[#3a3f6e] bg-[#fefefe]">
      {["12% / 6% / 34% / 10%", "30% / 6% / 28% / 16%", "54% / 6% / 18% / 16%", "12% / 52% / 42% / 76%"].map(
        (box, index) => {
          const [top, left, width, height] = box.split(" / ");
          return (
            <motion.span
              key={box}
              className="absolute border border-[#3a3f6e] bg-[#fff7c4]"
              style={{ top, left, width, height, originY: 0 }}
              initial={{ opacity: 0, scaleY: 0.4 }}
              animate={{ opacity: stage === 0 ? 1 : 0, scaleY: stage === 0 ? 1 : 0.4 }}
              transition={{ duration: 0.45, delay: stage === 0 ? index * 0.12 : 0 }}
            />
          );
        },
      )}
      <motion.div
        className="absolute inset-0"
        initial={false}
        animate={{ opacity: shown ? 1 : 0 }}
        transition={{ duration: 0.35 }}
      >
        <motion.div
          className="absolute top-[8%] left-[4%] h-[84%] w-[44%] border border-[#3a3f6e] bg-[#fefefe]"
          initial={false}
          animate={{ x: shown && inject === "shift" ? 28 : 0 }}
          transition={{ duration: 0.9, ease: "easeOut" }}
        >
          <p className="absolute top-[6%] left-[8%] text-xs text-[#0d0f3a]">Studio</p>
          <div className="absolute top-[24%] right-[8%] left-[8%] h-[20%]">
            <motion.p
              className="absolute inset-0 text-lg leading-none text-[#0d0f3a]"
              style={{ fontFamily: '"Bricolage Grotesque", sans-serif' }}
              initial={false}
              animate={{ opacity: shown && (inject === "contrast" || inject === "reject") ? 0 : 1 }}
              transition={{ duration: 0.9 }}
              aria-hidden="true"
            >
              {price}
            </motion.p>
            <motion.p
              className="absolute inset-0 text-lg leading-none"
              style={{ fontFamily: '"Bricolage Grotesque", sans-serif', color: fg }}
              initial={false}
              animate={{ opacity: shown && inject === "contrast" ? 1 : 0 }}
              transition={{ duration: 0.9 }}
              aria-hidden="true"
            >
              {price}
            </motion.p>
            <motion.p
              className="absolute inset-0 text-lg leading-none text-[#0d0f3a]"
              style={{ fontFamily: '"Bricolage Grotesque", sans-serif' }}
              initial={false}
              animate={{ opacity: shown && inject === "reject" ? 0.32 : 0 }}
              transition={{ duration: 0.9 }}
              aria-hidden="true"
            >
              {price}
            </motion.p>
            <motion.span
              className="pointer-events-none absolute -inset-1 border-2 border-dashed border-[#ff4d9a] shadow-[0_0_0_1px_#0b1020]"
              initial={false}
              animate={boxMotion(checking && (inject === "contrast" || inject === "reject"))}
              transition={{ duration: 0.6 }}
            />
          </div>
          <motion.div
            className="absolute top-[50%] left-[8%] flex h-11 w-11 items-center justify-center bg-[#1d4ed8] text-sm text-white"
            initial={false}
            animate={{ scale: shown && inject === "tap" ? TAP_SCALE : 1 }}
            transition={{ duration: 0.8, ease: "easeOut" }}
            style={{ originX: 0.5, originY: 0.5 }}
          >
            Go
            <motion.span
              className="pointer-events-none absolute inset-0 border-2 border-dashed border-[#ff4d9a] shadow-[0_0_0_1px_#0b1020]"
              initial={false}
              animate={boxMotion(checking && inject === "tap")}
              transition={{ duration: 0.6 }}
            />
          </motion.div>
          <div
            className={`absolute bottom-[8%] left-[8%] w-24 overflow-hidden ${shown && inject === "clip" ? "opacity-100" : "opacity-0"}`}
          >
            <motion.p
              className="text-[13px] whitespace-nowrap text-[#0d0f3a]"
              initial={false}
              animate={{ x: shown && inject === "clip" ? -24 : 0 }}
              transition={{ duration: 0.9, ease: "easeOut" }}
            >
              Professional workspace
            </motion.p>
            <motion.span
              className="pointer-events-none absolute inset-0 border-2 border-dashed border-[#ff4d9a] shadow-[0_0_0_1px_#0b1020]"
              initial={false}
              animate={boxMotion(checking && inject === "clip")}
              transition={{ duration: 0.6 }}
            />
          </div>
          <motion.span
            className="pointer-events-none absolute inset-0 border-2 border-dashed border-[#ff4d9a] shadow-[0_0_0_1px_#0b1020]"
            initial={false}
            animate={boxMotion(checking && inject === "shift")}
            transition={{ duration: 0.6 }}
          />
        </motion.div>
        <div className="absolute top-[8%] right-[4%] h-[84%] w-[44%] border border-[#3a3f6e] bg-[#fefefe]">
          <p className="absolute top-[6%] left-[8%] text-xs text-[#0d0f3a]">Team</p>
          <p className="absolute top-[28%] left-[8%] text-sm text-[#0d0f3a]">Plan</p>
        </div>
      </motion.div>
    </div>
  );
}

function StageLayers({ scenario, stage }: { scenario: Scenario; stage: number }) {
  return (
    <AnimatePresence initial={false}>
      {stage === 0 ? (
        <motion.div
          key="compose"
          className="pointer-events-none absolute inset-x-2 top-2 flex gap-1.5 overflow-hidden"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.25 }}
        >
          <Chip label="Template">
            <span className="relative block w-[4.6rem]">
              <ShuffleValue options={["login", "dashboard", "settings", "pricing"]} finalValue={scenario.template} />
            </span>
          </Chip>
          <Chip label="Palette">
            <span className="relative block w-[2.6rem]">
              <ShuffleValue options={["dark", "light"]} finalValue={scenario.palette} />
            </span>
          </Chip>
          <Chip label="Type">
            <span className="relative block w-[6.2rem]">
              <ShuffleValue options={["Inter", "IBM Plex Mono", "Source Serif 4"]} finalValue={scenario.typeface} />
            </span>
          </Chip>
          <Chip label="Seed">
            {scenario.seed ? (
              <span className="font-mono text-[11px] text-[var(--text)] tabular-nums">
                {scenario.seed.split("").map((digit, index) => (
                  <motion.span
                    key={`${scenario.seed}-${index}`}
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    transition={{ delay: index * 0.1, duration: 0.15 }}
                  >
                    {digit}
                  </motion.span>
                ))}
              </span>
            ) : (
              <span className="font-mono text-[11px] text-[var(--text)]">1</span>
            )}
          </Chip>
        </motion.div>
      ) : null}
      {stage === 2 ? (
        <motion.div
          key="render"
          className="pointer-events-none absolute inset-0"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.2 }}
        >
          <motion.div
            className="absolute inset-0 bg-white"
            initial={{ opacity: 0 }}
            animate={{ opacity: [0, 0.9, 0] }}
            transition={{ duration: 0.45, times: [0, 0.18, 1] }}
          />
          <div className="absolute top-[18%] left-[8%] h-[64%] w-[84%]">
            {(
              [
                "top-0 left-0 border-t-2 border-l-2",
                "top-0 right-0 border-t-2 border-r-2",
                "bottom-0 left-0 border-b-2 border-l-2",
                "bottom-0 right-0 border-r-2 border-b-2",
              ] as const
            ).map((place, index) => (
              <motion.span
                key={place}
                className={`absolute h-4 w-4 border-[#0d0f3a] ${place}`}
                initial={{ opacity: 0, scale: 0.5 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ duration: 0.3, delay: index * 0.05 }}
              />
            ))}
            <motion.span
              className="absolute top-2 left-2 bg-[#0b1020] px-2 py-1 font-mono text-[11px] text-[#f4f7fb]"
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.35, delay: 0.15 }}
            >
              {scenario.viewport}
            </motion.span>
          </div>
          <motion.div
            className="absolute top-3 right-3 flex gap-2"
            initial={{ opacity: 0, y: -12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.4, delay: 0.4 }}
          >
            <span className="bg-[#0b1020] px-2 py-1 font-mono text-[11px] text-[#f4f7fb]">page.png</span>
            <span className="bg-[#0b1020] px-2 py-1 font-mono text-[11px] text-[#f4f7fb]">page.html</span>
          </motion.div>
        </motion.div>
      ) : null}
      {stage >= 3 ? (
        <motion.p
          key={`readout-${scenario.id}`}
          className="absolute right-2 bottom-2 left-2 truncate bg-[#0b1020] px-2 py-1 font-mono text-[11px] text-[#f4f7fb]"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.25 }}
        >
          {scenario.count ? (
            <>
              <CountReadout kind={scenario.count.kind} value={scenario.count.value} />
              <span>{` ${scenario.detail}`}</span>
            </>
          ) : (
            scenario.measureLog
          )}
        </motion.p>
      ) : null}
      {stage === 4 ? (
        <motion.div
          key="check"
          className="pointer-events-none absolute inset-0"
          initial={{ opacity: 1 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.2 }}
        >
          <div className="absolute top-[18%] left-[8%] h-[64%] w-[84%] overflow-hidden">
            <motion.div
              className="absolute inset-x-0 top-0 h-full"
              initial={{ y: "-100%" }}
              animate={{ y: "0%" }}
              transition={{ duration: 1.2, ease: "linear" }}
            >
              <div className="absolute inset-x-0 bottom-0 h-0.5 bg-[#4c8dff] shadow-[0_0_10px_#4c8dff]" />
            </motion.div>
          </div>
          <motion.div
            className={`absolute top-[34%] left-1/2 w-[min(78%,280px)] rounded-2xl px-3 py-2 text-center ${scenario.verified ? "bg-[#3ddc97] text-[#0b1020]" : "bg-[#ff4d9a] text-[#0b1020]"}`}
            initial={{ opacity: 0, scale: 1.2, rotate: -8, x: "-50%" }}
            animate={{ opacity: 1, scale: 1, rotate: -6, x: "-50%" }}
            transition={{ delay: 1.05, duration: 0.35, ease: "easeOut" }}
          >
            <p className="text-sm tracking-wide" style={{ fontFamily: '"Bricolage Grotesque", sans-serif' }}>
              {scenario.verified ? "VERIFIED" : "REJECTED"}
            </p>
            <p className="text-[11px] leading-snug">
              {scenario.verified ? "ground_truth written" : "flaw outside difficulty band, nothing written"}
            </p>
          </motion.div>
        </motion.div>
      ) : null}
    </AnimatePresence>
  );
}

function ProgressRing({ stage }: { stage: number }) {
  const radius = 9;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference * (1 - (stage + 1) / STAGES.length);
  return (
    <svg width="28" height="28" viewBox="0 0 28 28" aria-hidden="true" className="shrink-0">
      <circle cx="14" cy="14" r={radius} fill="none" stroke="var(--line)" strokeWidth="3" />
      <circle
        cx="14"
        cy="14"
        r={radius}
        fill="none"
        stroke="var(--text)"
        strokeWidth="3"
        strokeDasharray={circumference}
        strokeDashoffset={offset}
        transform="rotate(-90 14 14)"
      />
    </svg>
  );
}

function StaticPipeline({ scenarios }: { scenarios: Scenario[] }) {
  return (
    <div>
      <p className="mb-4 text-xs tracking-[0.14em] text-[var(--muted)] uppercase">Illustration of the pipeline</p>
      <ol className="m-0 flex list-none flex-col gap-4 p-0">
        {STAGES.map((title, index) => (
          <li key={title} className="border-t border-[var(--line)] pt-3">
            <h3 className="text-2xl text-[var(--text)]" style={{ fontFamily: '"Bricolage Grotesque", sans-serif' }}>
              {title}
            </h3>
            <p className="mt-1 text-[var(--text)]">{STAGE_COPY[index]}</p>
          </li>
        ))}
      </ol>
      <h3 className="mt-8 mb-3 text-2xl text-[var(--text)]" style={{ fontFamily: '"Bricolage Grotesque", sans-serif' }}>
        Measured examples
      </h3>
      <ul className="m-0 flex list-none flex-col gap-3 p-0">
        {scenarios.map((scenario) => (
          <li key={scenario.id} className="text-[var(--text)]">
            <span className="font-medium">{scenario.label}. </span>
            {scenario.measureCaption}{" "}
            {scenario.verified ? "ground_truth written." : "flaw outside difficulty band, nothing written."}
          </li>
        ))}
      </ul>
    </div>
  );
}

const controlClass =
  "min-h-11 min-w-11 gap-1.5 rounded-full border border-[var(--line)] bg-[var(--surface)] px-3 text-sm text-[var(--text)]";
const controlOnClass = "min-h-11 min-w-11 gap-1.5 rounded-full border border-[#1d4ed8] bg-[#1d4ed8] px-3 text-sm text-white";

export function PipelineAnimation({ example }: { example: Example }) {
  const scenarios = useMemo(() => buildScenarios(example), [example]);
  const reduced = useReducedMotion();
  const rootRef = useRef<HTMLDivElement>(null);
  const [cursor, setCursor] = useState<Cursor>({ scenario: 0, stage: 0 });
  const [playing, setPlaying] = useState(true);
  const [hovering, setHovering] = useState(false);
  const [inView, setInView] = useState(false);

  useEffect(() => {
    const node = rootRef.current;
    if (!node) return undefined;
    const observer = new IntersectionObserver(([entry]) => setInView(entry.isIntersecting));
    observer.observe(node);
    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    if (reduced || !playing || hovering || !inView) return undefined;
    const id = window.setTimeout(() => {
      setCursor((current) =>
        current.stage >= STAGES.length - 1
          ? { scenario: (current.scenario + 1) % SCENARIO_COUNT, stage: 0 }
          : { scenario: current.scenario, stage: current.stage + 1 },
      );
    }, STAGE_MS);
    return () => window.clearTimeout(id);
  }, [cursor, playing, hovering, inView, reduced]);

  if (reduced) return <StaticPipeline scenarios={scenarios} />;

  const scenario = scenarios[cursor.scenario];
  const held = playing && (hovering || !inView);
  const status = !playing ? "Paused" : hovering ? "Paused while hovering" : !inView ? "Paused off screen" : "Playing";
  const fg = rgb(example.fg);

  return (
    <div
      ref={rootRef}
      data-scenario={scenario.id}
      data-stage={cursor.stage}
      data-playing={playing ? "true" : "false"}
      data-held={held ? "true" : "false"}
      onPointerEnter={(event) => {
        if (event.pointerType === "mouse") setHovering(true);
      }}
      onPointerLeave={() => setHovering(false)}
    >
      <p className="mb-3 text-xs tracking-[0.14em] text-[var(--muted)] uppercase">Illustration of the pipeline</p>
      <div className="max-w-full overflow-x-auto pb-3" role="group" aria-label="Pipeline stages">
        <div className="relative flex min-w-max gap-2 pr-1">
          <div className="pointer-events-none absolute top-5 right-4 left-4 h-0.5 bg-[var(--line)]" />
          <motion.div
            className="pointer-events-none absolute top-5 right-4 left-4 h-0.5 bg-[var(--text)]"
            initial={false}
            animate={{ scaleX: cursor.stage / 4 }}
            style={{ originX: 0 }}
            transition={{ duration: 0.35 }}
          />
          {STAGES.map((title, index) => {
            const Icon = STAGE_ICONS[index];
            return (
              <button
                key={title}
                type="button"
                className={`relative z-[1] inline-flex items-center ${index === cursor.stage ? controlOnClass : controlClass} ${index === cursor.stage ? "shadow-[0_0_0_3px_var(--focus)]" : ""}`}
                aria-current={index === cursor.stage ? "step" : undefined}
                onClick={() => setCursor((current) => ({ scenario: current.scenario, stage: index }))}
              >
                <Icon size={14} aria-hidden="true" />
                {title}
              </button>
            );
          })}
        </div>
      </div>
      <div className="relative w-full overflow-hidden rounded-[18px] border border-[var(--line)] bg-[var(--surface)] aspect-[4/5] min-[861px]:aspect-video" aria-hidden="true">
        <ProductScreen scenario={scenario} stage={cursor.stage} fg={fg} price={example.target_text} />
        <StageLayers scenario={scenario} stage={cursor.stage} />
      </div>
      <p className="mt-4 min-h-[5.25rem] text-[var(--text)]" aria-live="polite">
        {captionFor(scenario, cursor.stage)}
      </p>
      <p className="relative mt-2 h-6 overflow-hidden font-mono text-xs text-[var(--text)]" aria-hidden="true">
        <span className="block truncate">{logFor(scenario, cursor.stage)}</span>
        <motion.span
          key={logFor(scenario, cursor.stage)}
          className="absolute inset-0 origin-right bg-[var(--bg)]"
          initial={{ scaleX: 1 }}
          animate={{ scaleX: 0 }}
          transition={{ duration: 1.05, ease: "linear" }}
        />
      </p>
      <div className="mt-4 flex flex-wrap items-center gap-2">
        <button type="button" className={controlClass} aria-pressed={playing} onClick={() => setPlaying((value) => !value)}>
          {playing ? "Pause" : "Play"}
        </button>
        <ProgressRing stage={cursor.stage} />
        <p className="min-w-11 text-sm text-[var(--muted)]">{status}</p>
        <div className="flex flex-wrap gap-2" role="group" aria-label="Flaw scenarios">
          {scenarios.map((item, index) => (
            <button
              key={item.id}
              type="button"
              className={index === cursor.scenario ? controlOnClass : controlClass}
              aria-pressed={index === cursor.scenario}
              onClick={() => setCursor({ scenario: index, stage: 0 })}
            >
              {item.label}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
