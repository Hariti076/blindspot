import {
  AlignHorizontalSpaceAround,
  CircleCheck,
  Contrast,
  Pointer,
  TextCursor,
  type LucideIcon,
} from "lucide-react";
import type { CSSProperties, ReactNode } from "react";
import type { Box } from "./types";
import { Shot } from "./components/Shot";

export const FLAW_TONE: Record<string, { icon: LucideIcon; label: string }> = {
  low_contrast: { icon: Contrast, label: "Low contrast" },
  misalignment: { icon: AlignHorizontalSpaceAround, label: "Misalignment" },
  small_tap_target: { icon: Pointer, label: "Small target" },
  text_overflow: { icon: TextCursor, label: "Clipped text" },
  none: { icon: CircleCheck, label: "No flaw" },
};

export function FlawIcon({ type, size = 16 }: { type: string; size?: number }) {
  const tone = FLAW_TONE[type];
  if (!tone) return null;
  const Icon = tone.icon;
  return <Icon className={`flaw-icon flaw-icon-${type}`} size={size} strokeWidth={2.2} aria-hidden="true" />;
}

export function Kicker({ icon: Icon, children }: { icon: LucideIcon; children: ReactNode }) {
  return (
    <p className="kicker">
      <Icon size={15} strokeWidth={2.2} aria-hidden="true" />
      {children}
    </p>
  );
}

export function ModelBadge({ model }: { model: string }) {
  const gemini = model.includes("gemini");
  return (
    <span className={gemini ? "model-badge model-gemini" : "model-badge model-gemma"}>
      <svg viewBox="0 0 24 24" aria-hidden="true">
        {gemini ? (
          <path d="M12 2.5 13.8 9.2 20.5 11 13.8 12.8 12 19.5 10.2 12.8 3.5 11 10.2 9.2Z" />
        ) : (
          <path d="M12 3.2 18.2 7.1 18.2 14.9 12 18.8 5.8 14.9 5.8 7.1Z" />
        )}
      </svg>
      {model}
    </span>
  );
}

export function DeviceFrame({
  src,
  width,
  height,
  alt,
  box = null,
  device,
  tip,
}: {
  src: string;
  width: number;
  height: number;
  alt: string;
  box?: Box | null;
  device: string;
  tip?: string | null;
}) {
  const phone = device === "mobile";
  const tipStyle: CSSProperties | undefined = box
    ? {
        left: `${((box.x + box.width) / width) * 100}%`,
        top: `${(box.y / height) * 100}%`,
      }
    : undefined;
  return (
    <figure className={phone ? "device device-phone" : "device device-browser"}>
      <div className="device-bar" aria-hidden="true">
        {phone ? (
          <span className="device-island" />
        ) : (
          <>
            <span className="device-dots">
              <i />
              <i />
              <i />
            </span>
            <span className="device-url">blindspot</span>
          </>
        )}
      </div>
      <div className="device-screen">
        <Shot src={src} width={width} height={height} alt={alt} box={box} fill />
        {tip ? (
          <span className="ratio-tip" style={tipStyle}>
            {tip}
          </span>
        ) : null}
      </div>
    </figure>
  );
}
