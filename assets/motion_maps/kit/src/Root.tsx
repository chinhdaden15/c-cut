import React from "react";
import { Composition } from "remotion";
import { DuAn, DUAN_SECONDS } from "./DuAn";
import { SelfTest } from "./SelfTest";
import { MapClip, MAPCLIP_SECONDS } from "./MapClip";

export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="DuAn" component={DuAn} durationInFrames={Math.round(DUAN_SECONDS * 30)} fps={30} width={1080} height={1920} />
    <Composition id="MapClip" component={MapClip} durationInFrames={Math.max(30, Math.round(MAPCLIP_SECONDS * 30))} fps={30} width={1080} height={1920} />
    <Composition id="SelfTest" component={SelfTest} durationInFrames={90} fps={30} width={1080} height={1920} />
  </>
);
