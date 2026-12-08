import React from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import S from "./selftest.json";
import { camAt, makeProjector } from "./kit/geo";
import { MapStage, Plate, usePlateTextures } from "./kit/MapStage";
import { GlassPop } from "./kit/popup";

// Bài dựng thử của scripts/setup.py --selftest: bản đồ nền TP.HCM + thẻ kính + ghim. Không dùng cho video.
const plates = S.plates as unknown as Plate[];
export const SelfTest: React.FC = () => {
  const t = useCurrentFrame() / 30;
  const textures = usePlateTextures(plates);
  const cam = camAt([{ t: 0, x: S.pin[0], y: S.pin[1], d: 60000, pitch: 30, bearing: 0 }, { t: 2, x: S.pin[0], y: S.pin[1], d: 40000, pitch: 36, bearing: 0 }], t);
  const p = makeProjector(cam)(S.pin[0], S.pin[1]);
  return (
    <AbsoluteFill style={{ background: "#0b1220" }}>
      {textures ? <MapStage cam={cam} plates={plates} textures={textures} tint="#c6cdd9" /> : null}
      {p ? <svg width={1080} height={1920} style={{ position: "absolute" }}><circle cx={p[0]} cy={p[1]} r={14} fill="#4ade80" stroke="#fff" strokeWidth={4} /></svg> : null}
      <GlassPop t={t} it={{ a: 0.2, icon: "city", kicker: "MOTION MAPS", text: "Kiểm tra bản đồ TP.HCM" }} b={5} accent="#4ade80" />
    </AbsoluteFill>
  );
};
