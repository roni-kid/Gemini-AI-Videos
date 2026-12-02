import { loadFont } from "@remotion/google-fonts/JetBrainsMono";
import { VIDEO } from "./config";

export const { fontFamily: MONO } = loadFont("normal", {
  weights: ["400", "500", "800"],
  subsets: ["latin"],
});

export const clamp = {
  extrapolateLeft: "clamp",
  extrapolateRight: "clamp",
} as const;

/** "#7C5CFF" / "#fff" -> rgba(...) with the given alpha. */
export const withAlpha = (hex: string, alpha: number): string => {
  let h = hex.replace("#", "").trim();
  if (h.length === 3) h = h.split("").map((c) => c + c).join("");
  const n = parseInt(h.slice(0, 6), 16);
  if (Number.isNaN(n)) return hex;
  const a = Math.max(0, Math.min(1, alpha));
  return `rgba(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}, ${a})`;
};

export const LINE_Y = VIDEO.height / 2;

// JetBrains Mono has a fixed 0.6em advance, so layout is fully deterministic.
const ADVANCE = 0.6;
const TRACKING = 0.04;
const GAP = 0.3;
const MAX_FONT = 240;
const MAX_ROW = 1560;

export type Layout = ReturnType<typeof getLayout>;

export const getLayout = (title: string, version: string) => {
  const n = Math.max(1, [...title].length);
  const m = Math.max(1, [...version].length);
  const titleEm = n * ADVANCE + (n - 1) * TRACKING;
  const versionEm = m * ADVANCE;
  const fontSize = Math.min(MAX_FONT, MAX_ROW / (titleEm + GAP + versionEm));

  const titleWidth = titleEm * fontSize;
  const versionWidth = versionEm * fontSize;
  const gap = GAP * fontSize;
  const rowWidth = titleWidth + gap + versionWidth;
  const cx = VIDEO.width / 2;
  const titleLeftFinal = cx - rowWidth / 2;

  return {
    fontSize,
    charWidth: ADVANCE * fontSize,
    slot: (ADVANCE + TRACKING) * fontSize,
    top: LINE_Y - fontSize / 2,
    titleLeftCentered: cx - titleWidth / 2,
    titleLeftFinal,
    versionLeft: titleLeftFinal + titleWidth + gap,
    versionWidth,
    splitGap: fontSize * 1.45,
    lineWidth: Math.max(1400, rowWidth + 160),
  };
};
