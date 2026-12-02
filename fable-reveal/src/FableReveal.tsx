import React, { useMemo } from "react";
import {
  AbsoluteFill,
  Easing,
  Sequence,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { RevealProps, SCENES, VIDEO } from "./config";
import { GridBackground } from "./components/Grid";
import { LineScene } from "./scenes/LineScene";
import { TitleScene } from "./scenes/TitleScene";
import { VersionScene } from "./scenes/VersionScene";
import { GridPulseScene, OutroScene } from "./scenes/OutroScene";
import { MONO, clamp, getLayout } from "./utils";

export const FableReveal: React.FC<RevealProps> = ({ title, version, tagline, accentColor }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const layout = useMemo(() => getLayout(title, version), [title, version]);

  // When the version arrives, slide the title left so the row stays centered.
  const shift = spring({
    frame: Math.max(0, frame - SCENES.version.from),
    fps,
    config: { damping: 200 },
    durationInFrames: 24,
  });
  const titleLeft = interpolate(shift, [0, 1], [layout.titleLeftCentered, layout.titleLeftFinal]);

  // Scene 4 camera: slow zoom out.
  const camera = interpolate(frame, [SCENES.outro.from, VIDEO.durationInFrames], [1, 0.86], {
    ...clamp,
    easing: Easing.bezier(0.33, 0, 0.2, 1),
  });

  return (
    <AbsoluteFill style={{ backgroundColor: VIDEO.background, fontFamily: MONO }}>
      <AbsoluteFill style={{ transform: `scale(${camera})` }}>
        <GridBackground />

        <Sequence name="4a · Grid pulse" {...SCENES.outro}>
          <GridPulseScene accent={accentColor} />
        </Sequence>

        <Sequence name="1 · Line + particles" {...SCENES.line}>
          <LineScene accent={accentColor} layout={layout} />
        </Sequence>

        <Sequence name="2 · Split + title" {...SCENES.title}>
          <TitleScene title={title} accent={accentColor} layout={layout} titleLeft={titleLeft} />
        </Sequence>

        <Sequence name="3 · Version impact" {...SCENES.version}>
          <VersionScene version={version} accent={accentColor} layout={layout} />
        </Sequence>
      </AbsoluteFill>

      {/* Vignette */}
      <AbsoluteFill
        style={{
          background: "radial-gradient(ellipse at center, transparent 50%, rgba(0,0,0,0.7) 100%)",
        }}
      />

      <Sequence name="4b · Tagline + fade" {...SCENES.outro}>
        <OutroScene tagline={tagline} accent={accentColor} />
      </Sequence>
    </AbsoluteFill>
  );
};
