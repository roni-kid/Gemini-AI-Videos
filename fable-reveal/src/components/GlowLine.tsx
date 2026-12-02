import React from "react";
import { withAlpha } from "../utils";

/** A thin glowing horizontal line, optionally revealed left-to-right. */
export const GlowLine: React.FC<{
  left: number;
  y: number;
  width: number;
  accent: string;
  intensity: number; // 0..1 glow strength
  reveal?: number; // 0..1 how much is drawn
  opacity?: number;
}> = ({ left, y, width, accent, intensity, reveal = 1, opacity = 1 }) => {
  const thickness = 2 + intensity;
  return (
    <div
      style={{
        position: "absolute",
        left,
        top: y - 100,
        width: width * reveal,
        height: 200,
        overflow: "hidden",
        opacity,
      }}
    >
      <div
        style={{
          position: "absolute",
          left: 0,
          top: 100 - thickness / 2,
          width,
          height: thickness,
          borderRadius: thickness,
          background: `linear-gradient(90deg, ${withAlpha(accent, 0)} 0%, ${accent} 14%, #ffffff 50%, ${accent} 86%, ${withAlpha(accent, 0)} 100%)`,
          boxShadow: `0 0 ${8 + 16 * intensity}px ${withAlpha(accent, 0.5 + 0.4 * intensity)}, 0 0 ${30 + 50 * intensity}px ${withAlpha(accent, 0.2 + 0.3 * intensity)}`,
        }}
      />
    </div>
  );
};
