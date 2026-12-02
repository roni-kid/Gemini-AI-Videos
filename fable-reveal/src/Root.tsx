import React from "react";
import { Composition } from "remotion";
import { FableReveal } from "./FableReveal";
import { VIDEO, revealConfig } from "./config";

export const RemotionRoot: React.FC = () => (
  <Composition
    id="FableReveal"
    component={FableReveal}
    durationInFrames={VIDEO.durationInFrames}
    fps={VIDEO.fps}
    width={VIDEO.width}
    height={VIDEO.height}
    defaultProps={revealConfig}
  />
);
