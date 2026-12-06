function channel(value: number): number {
  const srgb = value / 255;
  if (srgb <= 0.04045) return srgb / 12.92;
  return ((srgb + 0.055) / 1.055) ** 2.4;
}

function luminance(rgb: [number, number, number]): number {
  return 0.2126 * channel(rgb[0]) + 0.7152 * channel(rgb[1]) + 0.0722 * channel(rgb[2]);
}

/** WCAG 2.x contrast, the same formula as generator/contrast.py. */
export function contrastRatio(foreground: [number, number, number], background: [number, number, number]): number {
  const lighter = luminance(foreground);
  const darker = luminance(background);
  const high = Math.max(lighter, darker);
  const low = Math.min(lighter, darker);
  return (high + 0.05) / (low + 0.05);
}

export function mixRgb(
  start: [number, number, number],
  end: [number, number, number],
  amount: number,
): [number, number, number] {
  return [
    Math.round(start[0] + (end[0] - start[0]) * amount),
    Math.round(start[1] + (end[1] - start[1]) * amount),
    Math.round(start[2] + (end[2] - start[2]) * amount),
  ];
}
