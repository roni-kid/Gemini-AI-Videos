import React, { CSSProperties } from "react";
import {
  AbsoluteFill,
  Easing,
  interpolate,
  useCurrentFrame,
} from "remotion";
import { VIDEO } from "../config";
import { MONO, clamp } from "../utils";

const CELL = 60;
const MAJOR = CELL * 4;
const PAD = 240; // oversize so the zoom-out never reveals edges

const LAYER_W = VIDEO.width + PAD * 2;
const LAYER_H = VIDEO.height + PAD * 2;
// Offset so a major line crosses the exact frame center.
const OFFSET_Y = (LAYER_H / 2) % MAJOR;
const OFFSET_X = (LAYER_W / 2) % MAJOR;

export const GridLayer: React.FC<{
  minor: string;
  major: string;
  labelColor?: string;
  style?: CSSProperties;
}> = ({ minor, major, labelColor, style }) => {
  const labels: React.ReactNode[] = [];
  if (labelColor) {
    for (let x = OFFSET_X; x < LAYER_W; x += MAJOR) {
      for (let y = OFFSET_Y; y < LAYER_H; y += MAJOR) {
        const col = Math.round((x - LAYER_W / 2) / MAJOR);
        const row = Math.round((y - LAYER_H / 2) / MAJOR);
        const hex = (v: number) =>
          (v < 0 ? "-" : "+") + Math.abs(v).toString(16).toUpperCase().padStart(2, "0");
        labels.push(
          <div
            key={`${x}-${y}`}
            style={{
              position: "absolute",
              left: x + 6,
              top: y + 4,
              fontFamily: MONO,
              fontSize: 13,
              letterSpacing: "0.08em",
              color: labelColor,
              whiteSpace: "nowrap",
            }}
          >
            {`${hex(col)}:${hex(row)}`}
          </div>,
        );
      }
    }
  }

  const line = (dir: string, c: string) =>
    `linear-gradient(${dir}, ${c} 1px, transparent 1px)`;

  return (
    <div
      style={{
        position: "absolute",
        left: -PAD,
        top: -PAD,
        width: LAYER_W,
        height: LAYER_H,
        backgroundImage: [
          line("to right", major),
          line("to bottom", major),
          line("to right", minor),
          line("to bottom", minor),
        ].join(", "),
        backgroundSize: `${MAJOR}px ${MAJOR}px, ${MAJOR}px ${MAJOR}px, ${CELL}px ${CELL}px, ${CELL}px ${CELL}px`,
        backgroundPosition: `${OFFSET_X}px ${OFFSET_Y}px`,
        ...style,
      }}
    >
      {labels}
    </div>
  );
};

/** Always-on monospace grid. */
export const GridBackground: React.FC = () => {
  const frame = useCurrentFrame();
  const opacity = interpolate(frame, [0, 24], [0, 1], clamp);
  return (
    <AbsoluteFill style={{ opacity }}>
      <GridLayer
        minor="rgba(255,255,255,0.045)"
        major="rgba(255,255,255,0.09)"
        labelColor="rgba(255,255,255,0.13)"
      />
    </AbsoluteFill>
  );
};

/** Expanding accent-colored ring that lights up the grid (scene 4). */
export const GridPulse: React.FC<{ start: number; minor: string; major: string }> = ({
  start,
  minor,
  major,
}) => {
  const frame = useCurrentFrame() - start;
  const r = interpolate(frame, [0, 70], [0, 1500], {
    ...clamp,
    easing: Easing.out(Easing.quad),
  });
  const opacity = interpolate(frame, [0, 6, 70], [0, 1, 0], clamp);
  const mask = `radial-gradient(circle at 50% 50%, transparent ${Math.max(0, r - 220)}px, black ${r}px, transparent ${r + 60}px)`;
  return (
    <AbsoluteFill style={{ opacity }}>
      <GridLayer
        minor={minor}
        major={major}
        style={{ WebkitMaskImage: mask, maskImage: mask }}
      />
    </AbsoluteFill>
  );
};
