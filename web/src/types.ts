export type Measured = Record<string, string | number | boolean | number[] | null>;

export type Task = {
  id: string;
  thumb: string;
  flaw_type: string;
  difficulty: string;
  question: string;
  options: string[] | null;
  answer: string | number;
  measured_values: Measured;
  format: string;
};

export type Prediction = {
  raw: string;
  parsed: string | number | null;
  correct: boolean;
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

export type SiteData = {
  placeholder: boolean;
  validation: { pages: number; passed: number; failed: number };
  hero: {
    image: string;
    id: string;
    callouts: { kicker: string; label: string }[];
  };
  pipeline: {
    id: string;
    price: string;
    fg: number[];
    bg: number[];
    json_text: string;
  };
  findings: { id: string; image: string; title: string; body: string }[];
  counts: { by_flaw: Record<string, number>; by_difficulty: Record<string, number> };
  tasks: Task[];
  results: {
    placeholder: boolean;
    models: string[];
    summary: Record<string, ModelSummary> | null;
    answers: Record<string, Record<string, Prediction>>;
  };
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
