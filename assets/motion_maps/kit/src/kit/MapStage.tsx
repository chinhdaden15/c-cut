import { useThree } from "@react-three/fiber";
import { ThreeCanvas } from "@remotion/three";
import React, { useEffect, useMemo, useState } from "react";
import { getInputProps, cancelRender, continueRender, delayRender, staticFile } from "remotion";
import * as THREE from "three";
import { applyCam, CamState } from "./geo";
import { CH, CW, rongMay } from "./khung";

export type Plate = { file: string; x0: number; y0: number; x1: number; y1: number; layer: string };
const ORDER: Record<string, number> = { base: -1, wide: 0, city: 0.5, mid: 1, near: 1.5, lot: 2, fine: 3 };

// mặt nạ mờ mép cho tấm chi tiết (ghép êm vào tấm rộng hơn)
const featherMask = (() => {
  let tex: THREE.CanvasTexture | null = null;
  return () => {
    if (tex) return tex;
    const c = document.createElement("canvas");
    c.width = c.height = 256;
    const g = c.getContext("2d")!;
    const img = g.createImageData(256, 256);
    for (let y = 0; y < 256; y++)
      for (let x = 0; x < 256; x++) {
        const e = Math.min(x, y, 255 - x, 255 - y) / 255;
        const a = Math.min(1, e / 0.1);
        const v = Math.round(255 * a * a * (3 - 2 * a));
        const i = (y * 256 + x) * 4;
        img.data[i] = img.data[i + 1] = img.data[i + 2] = v;
        img.data[i + 3] = 255;
      }
    g.putImageData(img, 0, 0);
    tex = new THREE.CanvasTexture(c);
    return tex;
  };
})();

/** tải mọi tấm ảnh vệ tinh trước khi dựng khung */
const SOAT = !!(getInputProps() as { soat?: boolean }).soat;      // đang đo khối (render.py --soat): không cần nền bản đồ, bỏ qua cho nhanh
export const usePlateTextures = (plates: Plate[]) => {
  const [tex, setTex] = useState<THREE.Texture[] | null>(null);
  const [handle] = useState(() => delayRender("Tải ảnh vệ tinh"));
  useEffect(() => {
    if (SOAT) { setTex([]); continueRender(handle); return; }
    const loader = new THREE.TextureLoader();
    Promise.all(plates.map((p) => loader.loadAsync(staticFile(p.file)).catch(() => { throw new Error(`Thiếu ảnh vệ tinh public/${p.file} — tải bằng tools/plate.py (xem SKILL.md §4)`); }))).then((ts) => {
      ts.forEach((t) => {
        t.colorSpace = THREE.SRGBColorSpace;
        t.generateMipmaps = true;
        t.minFilter = THREE.LinearMipmapLinearFilter;
        t.magFilter = THREE.LinearFilter;
        t.anisotropy = 16;
      });
      setTex(ts);
      continueRender(handle);
    }, (e) => cancelRender(e));
  }, [plates, handle]);
  return tex;
};

const CamSync: React.FC<{ s: CamState }> = ({ s }) => {
  const camera = useThree((st) => st.camera) as THREE.PerspectiveCamera;
  applyCam(camera, s);
  rongMay(camera);
  return null;
};

const MapStage3: React.FC<{ cam: CamState; plates: Plate[]; textures: THREE.Texture[]; tint: string }> = ({ cam, plates, textures, tint }) => {
  const meshes = useMemo(
    () =>
      plates.map((p, i) => ({
        p,
        i,
        w: p.x1 - p.x0,
        h: p.y0 - p.y1,
        cx: (p.x0 + p.x1) / 2,
        cy: (p.y0 + p.y1) / 2,
        feather: p.layer !== "wide" && p.layer !== "base",
      })),
    [plates],
  );
  return (
    <ThreeCanvas width={CW} height={CH} style={{ position: "absolute", inset: 0 }} gl={{ antialias: true, alpha: true }} camera={{ fov: 30 }}>
      <CamSync s={cam} />
      {meshes.map(({ p, i, w, h, cx, cy, feather }) => (
        <mesh key={p.file} position={[cx, 0, -cy]} rotation={[-Math.PI / 2, 0, 0]} renderOrder={ORDER[p.layer]}>
          <planeGeometry args={[w, h]} />
          <meshBasicMaterial map={textures[i]} color={tint} depthWrite={false} depthTest={p.layer === "lot"} transparent={feather} alphaMap={feather ? featherMask() : null} toneMapped={false} />
        </mesh>
      ))}
    </ThreeCanvas>
  );
};

/** lớp vật thể 3D (toà nhà…) vẽ TRÊN lớp hiệu ứng mặt đất, cùng camera với bản đồ */
export const ObjectStage: React.FC<{ cam: CamState; children?: React.ReactNode }> = ({ cam, children }) => (
  <ThreeCanvas width={CW} height={CH} style={{ position: "absolute", inset: 0 }} gl={{ antialias: true, alpha: true }} camera={{ fov: 30 }}>
    <CamSync s={cam} />
    <ambientLight intensity={0.75} />
    <hemisphereLight args={["#cfe3ff", "#2b3140", 0.7]} />
    <directionalLight position={[-500, 900, 400]} intensity={2.4} />
    {children}
  </ThreeCanvas>
);

export const MapStage: typeof MapStage3 = (p) => (SOAT ? null : <MapStage3 {...p} />);
