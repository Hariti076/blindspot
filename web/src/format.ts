import type { Measured, Task } from "./types";

function rgb(value: Measured[string]): string {
  return Array.isArray(value) ? value.join(", ") : String(value ?? "");
}

export function formatMeasured(task: Pick<Task, "flaw_type" | "measured_values">): string {
  const measured = task.measured_values;
  if (task.flaw_type === "low_contrast") {
    return `${measured.target_text} measured at ${measured.ratio}:1, rgb(${rgb(measured.fg)}) on rgb(${rgb(measured.bg)}).`;
  }
  if (task.flaw_type === "misalignment") {
    return `${measured.target_text} is ${measured.offset_px}px off the shared ${measured.axis} edge.`;
  }
  if (task.flaw_type === "small_tap_target") {
    return `The control is ${measured.width_px} by ${measured.height_px} pixels. The fail line is 44px.`;
  }
  if (task.flaw_type === "text_overflow") {
    return `${measured.overflow_px}px of ${measured.target_text} runs past the box.`;
  }
  return "This page measured clean. No counted flaw.";
}

export function answersMatch(task: Pick<Task, "answer">, given: string): boolean {
  return given.trim() === String(task.answer);
}
