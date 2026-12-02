import React, { useMemo } from "react";
import { AbsoluteFill, Easing, interpolate, random, useCurrentFrame } from "remotion";
import { VIDEO } from "../config";
import { GlowLine } from "../components/GlowLine";
import { LINE_Y, Layout, clamp, withAlpha } from "../utils";

const PARTICLE_COUNT = 80;
const DRAW_START = 6;
const DRAW_END = 54;

/** Scene 1 (0-3s): a line draws across center while particles drift into it. */
export const LineScene: React.FC<{ accent: string; layout: Layout }> = ({ accent, layout }) => {
  const frame = useCurrentFrame();
  const { lineWidth } = layout;
  const left = (VIDEO.width - lineWidth) / 2;

  const draw = interpolate(frame, [DRAW_START, DRAW_END], [0, 1], {
    ...clamp,
    easing: Easing.bezier(0.65, 0, 0.35, 1),
  });
  // The line "charges up" as particles are absorbed.
  const charge = interpolate(frame, [50, 89], [0, 1], clamp);
  const headOpacity = interpolate(frame, [DRAW_START, DRAW_START + 4, DRAW_END, DRAW_END + 10], [0, 1, 1, 0], clamp);

  const particles = useMemo(
    () =>
      new Array(PARTICLE_COUNT).fill(0).map((_, i) => {
        const r = (k: string) => random(`particle-${i}-${k}`);
        const side = r("side") > 0.5 ? 1 : -1;
        const x0 = r("x") * VIDEO.width;
        const y0 = LINE_Y + side * (70 + r("y") * 470);
        const tx = VIDEO.width / 2 + (x0 - VIDEO.width / 2) * (lineWidth / VIDEO.width) * 0.95;
        const duration = 36 + r("dur") * 24;
        // Don't arrive before the line has been drawn at that x.
        const reach = DRAW_START + (DRAW_END - DRAW_START) * ((tx - left) / lineWidth);
        const delay = Math.max(r("delay") * 28, reach + 6 - duration);
        return {
          x0,
          y0,
          tx,
          delay,
          duration,
          size: 1.5 + r("size") * 3,
          phase: r("phase") * Math.PI * 2,
          white: r("tint") > 0.7,
        };
      }),
    [lineWidth, left],
  );

  return (
    <AbsoluteFill>
      {particles.map((p, i) => {
        const end = p.delay + p.duration;
        const t = interpolate(frame, [p.delay, end], [0, 1], {
          ...clamp,
          easing: Easing.in(Easing.quad),
        });
        const opacity = interpolate(frame, [p.delay, p.delay + 8, end - 6, end], [0, 0.9, 0.9, 0], clamp);
        const x = interpolate(t, [0, 1], [p.x0, p.tx]) + Math.sin(frame * 0.07 + p.phase) * 10 * (1 - t);
        const y = interpolate(t, [0, 1], [p.y0, LINE_Y]);
        const stretch = 1 + 4 * t; // streak as it accelerates into the line
        const color = p.white ? "#ffffff" : accent;
        return (
          <div
            key={i}
            style={{
              position: "absolute",
              left: x - p.size / 2,
              top: y - (p.size * stretch) / 2,
              width: p.size,
              height: p.size * stretch,
              borderRadius: p.size,
              backgroundColor: color,
              opacity,
              boxShadow: `0 0 ${p.size * 3}px ${withAlpha(p.white ? accent : color, 0.8)}`,
            }}
          />
        );
      })}

      <GlowLine left={left} y={LINE_Y} width={lineWidth} reveal={draw} accent={accent} intensity={charge} />

      {/* Bright drawing head */}
      <div
        style={{
          position: "absolute",
          left: left + lineWidth * draw - 6,
          top: LINE_Y - 6,
          width: 12,
          height: 12,
          borderRadius: 12,
          backgroundColor: "#fff",
          opacity: headOpacity,
          boxShadow: `0 0 18px 4px ${accent}, 0 0 60px 12px ${withAlpha(accent, 0.5)}`,
        }}
      />
    </AbsoluteFill>
  );
};
