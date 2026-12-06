import type { CSSProperties } from "react";
import type { Box } from "../types";

export function Shot({
  src,
  width,
  height,
  alt,
  box,
  wide = false,
  fill = false,
}: {
  src: string;
  width: number;
  height: number;
  alt: string;
  box: Box | null;
  wide?: boolean;
  fill?: boolean;
}) {
  const style = { "--aw": width, "--ah": height } as CSSProperties;
  const frame = `shot${wide ? " shot-wide" : ""}${fill ? " shot-fill" : ""}`;
  return (
    <div className={frame} style={style}>
      <img src={src} width={width} height={height} alt={alt} />
      {box ? (
        <span
          className="flaw-box"
          aria-hidden="true"
          style={{
            left: `${(box.x / width) * 100}%`,
            top: `${(box.y / height) * 100}%`,
            width: `${(box.width / width) * 100}%`,
            height: `${(box.height / height) * 100}%`,
          }}
        />
      ) : null}
    </div>
  );
}
