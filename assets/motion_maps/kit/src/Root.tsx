import React from "react";
import { Composition } from "remotion";
import { DuAn, DUAN_SECONDS } from "./DuAn";
import { SelfTest } from "./SelfTest";
import { MapClip, MAPCLIP_SECONDS } from "./MapClip";
import { Khu3D, KHU3D_MAU } from "./Khu3D";
import { VideoJ } from "./site3d/canh";
import { CH, CW } from "./kit/khung";

const dai = (p: unknown) => Math.round(((p as { video?: VideoJ }).video ?? KHU3D_MAU).dai * 30);
const pick = (p: unknown) => Math.max(1, ((p as { frames?: number[] }).frames ?? [0]).length);

export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="DuAn" component={DuAn} durationInFrames={Math.round(DUAN_SECONDS * 30)} fps={30} width={1080} height={1920} />
    <Composition id="MapClip" component={MapClip} durationInFrames={Math.max(30, Math.round(MAPCLIP_SECONDS * 30))} fps={30} width={CW} height={CH} />
    <Composition id="SelfTest" component={SelfTest} durationInFrames={90} fps={30} width={1080} height={1920} />
    {/* Motion Maps 3D: khuôn điền video.json (src/video3d.json khi app xuất), xem references/3d/ */}
    <Composition id="Khu3D" component={Khu3D} defaultProps={{ video: KHU3D_MAU }} calculateMetadata={({ props }) => ({ durationInFrames: dai(props) })} durationInFrames={30} fps={30} width={CW} height={CH} />
    <Composition id="Khu3DPick" component={Khu3D} defaultProps={{ video: KHU3D_MAU, frames: [0] }} calculateMetadata={({ props }) => ({ durationInFrames: pick(props) })} durationInFrames={1} fps={30} width={1080} height={1920} />
  </>
);
