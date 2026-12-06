export type FieldTarget = {
  hue: number;
  density: number;
  cameraZ: number;
};

export const field = {
  hue: 0.76,
  density: 0.9,
  cameraZ: 8.4,
  swirl: 0,
  targetHue: 0.76,
  targetDensity: 0.9,
  targetZ: 8.4,
};

const BY_PATH: Record<string, FieldTarget> = {
  "/": { hue: 0.76, density: 1, cameraZ: 8.2 },
  "/pipeline": { hue: 0.58, density: 0.72, cameraZ: 6.6 },
  "/explorer": { hue: 0.9, density: 1.05, cameraZ: 9.2 },
  "/play": { hue: 0.66, density: 0.62, cameraZ: 7.4 },
  "/results": { hue: 0.6, density: 0.8, cameraZ: 7.6 },
  "/run": { hue: 0.82, density: 0.55, cameraZ: 8.8 },
  "/login": { hue: 0.76, density: 0.7, cameraZ: 8.2 },
  "/signup": { hue: 0.76, density: 0.7, cameraZ: 8.2 },
  "/audit": { hue: 0.66, density: 0.85, cameraZ: 7.2 },
  "/history": { hue: 0.6, density: 0.6, cameraZ: 8.6 },
};

export function retargetField(pathname: string, swirl: boolean) {
  const next = BY_PATH[pathname] ?? BY_PATH["/"];
  field.targetHue = next.hue;
  field.targetDensity = next.density;
  field.targetZ = next.cameraZ;
  if (swirl) field.swirl = 1;
}
