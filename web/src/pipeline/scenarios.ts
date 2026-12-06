import type { Example } from "../types";

export const STAGE_MS = 2000;
export const STAGES = ["Compose", "Inject", "Render", "Measure", "Check"] as const;
export const EASY_CONTRAST_BAND = "2.12-3.28";

export const STAGE_COPY = [
  "Compose a legal page from a template, palette, typeface, and copy chosen by seed.",
  "Inject one flaw, or none, and record that intent in manifest.jsonl.",
  "Render a PNG at deviceScaleFactor 1. The HTML sits beside it.",
  "Measure the live DOM. The remeasurement, not the intent, is the answer.",
  "Check the pixels. A flaw outside its difficulty band writes nothing.",
] as const;

export type Inject = "contrast" | "shift" | "tap" | "clip" | "clean" | "reject";

export type Scenario = {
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
  count: { kind: "ratio" | "px"; value: number } | null;
  verified: boolean;
};

function rgb(channels: number[]) {
  return `rgb(${channels.join(", ")})`;
}

export function buildScenarios(example: Example): Scenario[] {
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
      count: null,
      verified: false,
    },
  ];
}

export function captionFor(scenario: Scenario, stage: number) {
  if (stage === 0) return STAGE_COPY[0];
  if (stage === 1) {
    const flaw = scenario.intent === "none" ? "no flaw" : "one flaw";
    return `Inject ${flaw}. intent: ${scenario.intent} is written to manifest.jsonl.`;
  }
  if (stage === 2) return `Render at ${scenario.viewport}, deviceScaleFactor 1. The HTML sits beside the PNG.`;
  if (stage === 3) return scenario.measureCaption;
  return scenario.verified ? "Pixel check passed." : "Flaw outside the difficulty band.";
}

export function logFor(scenario: Scenario, stage: number) {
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
