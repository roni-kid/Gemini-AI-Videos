import React, { useMemo } from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { Layout, clamp, withAlpha } from "../utils";

const DELAY = 6;
const VERSION_SPRING = { damping: 9, stiffness: 170, mass: 1 };
const FLASH_FRAMES = 4;

/** Scene 3 (6-9s): the version springs in with overshoot + RGB-split impact flash. */
export const VersionScene: React.FC<{ version: string; accent: string; layout: Layout }> = ({
  version,
  accent,
  layout,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const { fontSize, versionLeft, versionWidth, top } = layout;

  // Impact = first frame the spring reaches its target (start of overshoot).
  const impact = useMemo(() => {
    for (let f = 0; f < 90; f++) {
      if (spring({ frame: f, fps, config: VERSION_SPRING }) >= 1) return DELAY + f;
    }
    return DELAY + 10;
  }, [fps]);

  const s = spring({ frame: Math.max(0, frame - DELAY), fps, config: VERSION_SPRING });
  const y = interpolate(s, [0, 1], [-90, 0]);
  const rotate = interpolate(s, [0, 1], [-12, 0]);
  const opacity = interpolate(s, [0, 0.15], [0, 1], clamp);

  const sinceImpact = frame - impact;
  const flashing = sinceImpact >= 0 && sinceImpact < FLASH_FRAMES;
  const split = flashing ? interpolate(sinceImpact, [0, FLASH_FRAMES - 1], [18, 3]) : 0;
  const flash = flashing ? interpolate(sinceImpact, [0, FLASH_FRAMES - 1], [0.22, 0.03]) : 0;
  const glow = interpolate(frame, [DELAY, impact, impact + 24], [0.4, 1.6, 0.7], clamp);

  const ring = interpolate(sinceImpact, [0, 22], [0, 1], clamp);
  const ringOpacity = sinceImpact < 0 ? 0 : interpolate(ring, [0, 1], [0.9, 0]);
  const ringSize = interpolate(ring, [0, 1], [fontSize * 0.6, fontSize * 3.2]);

  const base: React.CSSProperties = {
    position: "absolute",
    left: versionLeft,
    top,
    width: versionWidth,
    height: fontSize,
    lineHeight: `${fontSize}px`,
    fontSize,
    fontWeight: 800,
    whiteSpace: "nowrap",
    transformOrigin: "50% 60%",
    opacity,
  };
  const transform = (dx: number, dy: number) =>
    `translate(${dx}px, ${y + dy}px) rotate(${rotate}deg) scale(${s})`;

  return (
    <AbsoluteFill>
      {/* Shockwave ring */}
      <div
        style={{
          position: "absolute",
          left: versionLeft + versionWidth / 2 - ringSize / 2,
          top: top + fontSize / 2 - ringSize / 2,
          width: ringSize,
          height: ringSize,
          borderRadius: "50%",
          border: `2px solid ${accent}`,
          boxShadow: `0 0 30px ${withAlpha(accent, 0.6)}`,
          opacity: ringOpacity,
        }}
      />

      <div
        style={{
          ...base,
          color: accent,
          transform: transform(0, 0),
          textShadow: `0 0 ${20 * glow}px ${withAlpha(accent, 0.9)}, 0 0 ${70 * glow}px ${withAlpha(accent, 0.45)}`,
        }}
      >
        {version}
      </div>

      {flashing ? (
        <>
          <div style={{ ...base, color: "#ff2448", mixBlendMode: "screen", transform: transform(-split, split * 0.25) }}>
            {version}
          </div>
          <div style={{ ...base, color: "#00e1ff", mixBlendMode: "screen", transform: transform(split, -split * 0.25) }}>
            {version}
          </div>
          <AbsoluteFill style={{ backgroundColor: accent, opacity: flash, mixBlendMode: "screen" }} />
        </>
      ) : null}
    </AbsoluteFill>
  );
};
