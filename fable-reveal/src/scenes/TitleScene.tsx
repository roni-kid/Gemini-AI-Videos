import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { VIDEO } from "../config";
import { GlowLine } from "../components/GlowLine";
import { LINE_Y, Layout, clamp, withAlpha } from "../utils";

const LETTER_DELAY = 12;
const LETTER_STAGGER = 4;

/** Scene 2 (3-6s): the line splits open and the title rises out of the gap. */
export const TitleScene: React.FC<{
  title: string;
  accent: string;
  layout: Layout;
  titleLeft: number;
}> = ({ title, accent, layout, titleLeft }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const { lineWidth, splitGap, fontSize } = layout;
  const lineLeft = (VIDEO.width - lineWidth) / 2;

  const open = spring({ frame: Math.max(0, frame - 4), fps, config: { damping: 200 }, durationInFrames: 34 });
  const half = (splitGap / 2) * open;
  const burst = interpolate(frame, [0, 5, 28], [0, 1, 0], clamp);
  const lineIntensity = interpolate(open, [0, 1], [1, 0.3]);
  const lineOpacity = interpolate(open, [0, 1], [1, 0.55]);

  const chars = [...title];

  return (
    <AbsoluteFill>
      {/* Ambient accent haze behind the title */}
      <AbsoluteFill
        style={{
          background: `radial-gradient(ellipse ${lineWidth * 0.55}px ${splitGap}px at 50% 50%, ${withAlpha(accent, 0.16 * open)}, transparent 70%)`,
        }}
      />

      {/* Title is only visible inside the opened gap */}
      <AbsoluteFill
        style={{
          clipPath: `inset(${LINE_Y - half}px 0px ${VIDEO.height - (LINE_Y + half)}px 0px)`,
        }}
      >
        {chars.map((ch, i) => {
          const s = spring({
            frame: Math.max(0, frame - LETTER_DELAY - i * LETTER_STAGGER),
            fps,
            config: { damping: 13, stiffness: 110, mass: 0.9 },
          });
          const y = interpolate(s, [0, 1], [fontSize * 0.95, 0]);
          const blur = interpolate(s, [0, 1], [8, 0], clamp);
          const glow = interpolate(s, [0, 0.6, 1], [0, 1, 0.55], clamp);
          return (
            <div
              key={i}
              style={{
                position: "absolute",
                left: titleLeft + i * layout.slot,
                top: layout.top,
                width: layout.charWidth,
                height: fontSize,
                lineHeight: `${fontSize}px`,
                fontSize,
                fontWeight: 800,
                textAlign: "center",
                color: "#f5f5f7",
                transform: `translateY(${y}px)`,
                filter: `blur(${blur}px)`,
                textShadow: `0 0 ${6 + 18 * glow}px ${withAlpha(accent, 0.9 * glow)}, 0 0 ${10 + 60 * glow}px ${withAlpha(accent, 0.5 * glow)}`,
              }}
            >
              {ch}
            </div>
          );
        })}
      </AbsoluteFill>

      <GlowLine left={lineLeft} y={LINE_Y - half} width={lineWidth} accent={accent} intensity={lineIntensity} opacity={lineOpacity} />
      <GlowLine left={lineLeft} y={LINE_Y + half} width={lineWidth} accent={accent} intensity={lineIntensity} opacity={lineOpacity} />

      {/* Light burst at the moment of the split */}
      <div
        style={{
          position: "absolute",
          left: VIDEO.width / 2 - lineWidth / 2,
          top: LINE_Y - 60,
          width: lineWidth,
          height: 120,
          borderRadius: "50%",
          background: `radial-gradient(ellipse at center, ${withAlpha("#ffffff", 0.7)}, ${withAlpha(accent, 0.4)} 30%, transparent 70%)`,
          opacity: burst,
          filter: "blur(12px)",
        }}
      />
    </AbsoluteFill>
  );
};
