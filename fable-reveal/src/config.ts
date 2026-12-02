/**
 * Single source of truth for the reveal.
 * Everything a marketer would want to change lives in `revealConfig`;
 * these are passed to the composition as props (editable in Studio or via --props).
 */
export type RevealProps = {
  title: string;
  version: string;
  tagline: string;
  accentColor: string;
};

export const revealConfig: RevealProps = {
  title: "FABLE",
  version: "5.2",
  tagline: "Stories, re-engineered.",
  accentColor: "#7C5CFF",
};

export const VIDEO = {
  width: 1920,
  height: 1080,
  fps: 30,
  durationInFrames: 360, // 12s
  background: "#07070a",
} as const;

/** Scene timing in frames (30fps). Scenes overlap so elements persist. */
export const SCENES = {
  line: { from: 0, durationInFrames: 90 }, // 0-3s
  title: { from: 90, durationInFrames: 270 }, // 3s-end
  version: { from: 180, durationInFrames: 180 }, // 6s-end
  outro: { from: 270, durationInFrames: 90 }, // 9-12s
} as const;
