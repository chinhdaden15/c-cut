import React, { useEffect, useLayoutEffect, useRef, useState } from "react";
import { cancelRender, continueRender, delayRender, staticFile } from "remotion";
import * as THREE from "three";
import { CH, CW } from "../kit/khung";
import { Plan, Site, SiteEngine, SiteState, Theme } from "./engine";

export type GroundText = { text: string; at: [number, number]; size: number; bearing: number; color?: string };
/** Khung 3D: nạp ảnh vệ tinh + font, dựng máy một lần, mỗi khung hình vẽ lại theo state (tất định) */
export const SiteStage: React.FC<{ site: Site; plan: Plan; state: SiteState; theme: Theme; texts?: GroundText[] }> = ({ site, plan, state, theme, texts }) => {
  const ref = useRef<HTMLCanvasElement>(null); const eng = useRef<SiteEngine | null>(null); const [ok, setOk] = useState(false); const [h] = useState(() => delayRender("Dựng khu đất 3D", { timeoutInMilliseconds: 170000 }));
  useEffect(() => {
    (async () => {
      const L = new THREE.TextureLoader(); const tex = await Promise.all(site.plates.map((p) => L.loadAsync(staticFile(p.file)))); tex.forEach((t) => { t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 16; });
      await document.fonts.load("800 100px 'Be Vietnam Pro'", "Ấ"); eng.current = new SiteEngine(ref.current!, site, plan, tex, theme, texts); (window as any).__eng = eng.current; setOk(true);
    })().catch((e) => cancelRender(e));
    return () => { eng.current?.r.dispose(); };
  }, []);
  useLayoutEffect(() => { if (ok && eng.current) { if (eng.current.look !== theme.look && theme.look) eng.current.setLook(theme.look, theme.main, theme.hi); eng.current.render(state); eng.current.r.getContext().finish(); continueRender(h); } });
  return <canvas ref={ref} width={CW} height={CH} style={{ position: "absolute", inset: 0, width: CW, height: CH }} />;
};
