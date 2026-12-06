export type Measured = Record<string, string | number | boolean | number[] | null>;

export type Box = {
  x: number;
  y: number;
  width: number;
  height: number;
};

export type Task = {
  id: string;
  image: string;
  flaw_type: string;
  difficulty: string;
  device: string;
  width: number;
  height: number;
  template: string;
  question: string;
  options: string[] | null;
  format: string;
  answer: string | number;
  measured_values: Measured;
  box: Box | null;
};

export type ScoreBucket = {
  correct: number;
  total: number;
  accuracy: number;
};

export type ModelSummary = {
  correct: number;
  total: number;
  accuracy: number;
  by_flaw: Record<string, ScoreBucket>;
  by_difficulty: Record<string, ScoreBucket>;
};

export type Example = {
  id: string;
  image: string;
  target_text: string;
  ratio: number;
  fg: number[];
  bg: number[];
  width: number;
  height: number;
  device: string;
  box: Box | null;
};

export type SiteData = {
  screenshots: number;
  validation_passed: number;
  validation_failed: number;
  flaw_types: number;
  scored_tasks: number;
  example: Example;
  models: string[];
  summary: Record<string, ModelSummary>;
  tasks: Task[];
};

export const FLAW_ORDER = [
  "low_contrast",
  "misalignment",
  "small_tap_target",
  "text_overflow",
  "none",
] as const;

export const DIFFICULTY_ORDER = ["easy", "medium", "hard"] as const;

export const FLAW_LABEL: Record<string, string> = {
  low_contrast: "Low contrast",
  misalignment: "Misalignment",
  small_tap_target: "Small target",
  text_overflow: "Clipped text",
  none: "No flaw",
};

export const LINKS = [
  ["why", "Why"],
  ["how", "How"],
  ["dataset", "Dataset"],
  ["tasks", "Tasks"],
  ["quiz", "Quiz"],
  ["results", "Results"],
  ["findings", "Findings"],
  ["score", "Score"],
  ["limits", "Limits"],
] as const;
