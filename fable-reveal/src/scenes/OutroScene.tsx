import React from "react";
import { AbsoluteFill, Easing, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { GridPulse } from "../components/Grid";
import { SCENES } from "../config";
import { clamp, withAlpha } from "../utils";

/** Scene 4a: grid pulses (rendered beneath the title, inside the zooming camera). */
export const GridPulseScene: React.FC<{ accent: string }> = ({ accent }) => (
  <AbsoluteFill>
    <GridPulse start={0} minor={withAlpha(accent, 0.22)} major={withAlpha(accent, 0.6)} />
    <GridPulse start={26} minor={withAlpha(accent, 0.12)} major={withAlpha(accent, 0.35)} />
  </AbsoluteFill>
);

/** Scene 4b: tagline fades in at the bottom, then everything fades to black. */
export const OutroScene: React.FC<{ tagline: string; accent: string }> = ({ tagline, accent }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const durationInFrames = SCENES.outro.durationInFrames;

  const t = spring({ frame: Math.max(0, frame - 16), fps, config: { damping: 200 }, durationInFrames: 36 });
  const y = interpolate(t, [0, 1], [24, 0]);
  const spacing = interpolate(t, [0, 1], [0.5, 0.28]);
  const caretOn = Math.floor(frame / 12) % 2 === 0;
  const fade = interpolate(frame, [durationInFrames - 32, durationInFrames - 1], [0, 1], {
    ...clamp,
    easing: Easing.in(Easing.quad),
  });

  return (
    <AbsoluteFill>
      <AbsoluteFill style={{ justifyContent: "flex-end", alignItems: "center", paddingBottom: 130 }}>
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 18,
            opacity: t,
            transform: `translateY(${y}px)`,
            fontSize: 30,
            fontWeight: 500,
            color: "#b4b4be",
            letterSpacing: `${spacing}em`,
            textTransform: "uppercase",
          }}
        >
          <span style={{ color: accent }}>{"//"}</span>
          <span>{tagline}</span>
          <span style={{ width: 14, height: 32, backgroundColor: accent, opacity: caretOn ? 1 : 0 }} />
        </div>
      </AbsoluteFill>

      <AbsoluteFill style={{ backgroundColor: "#000", opacity: fade }} />
    </AbsoluteFill>
  );
};
