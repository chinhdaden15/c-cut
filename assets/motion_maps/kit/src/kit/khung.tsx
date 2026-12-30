import * as THREE from "three";
import React from "react";
import J from "../khung.json";

/** KHUNG ĐẶT: clip bản đồ / 3D chèn vào Talking Head (thagent.motion_maps clip, clip3d ghi src/khung.json). Mọi thứ vẫn dựng trên khung ảo 1080×1920;
 *  khung ảo được thu và đặt vào vùng trống cạnh ô người nói, còn nền bản đồ / 3D vẽ rộng ra kín khung thật (có thể là 1920×1080).
 *  {} = video Motion Maps bình thường, không đổi gì. */
export type KhungJ = { W: number; H: number; s: number; ox: number; oy: number; chu: boolean; tren: number; duoi: number; nhan: [number, number] };
export const KHUNG: KhungJ | null = (J as unknown as Partial<KhungJ>).s ? (J as unknown as KhungJ) : null;
export const CW = KHUNG?.W ?? 1080, CH = KHUNG?.H ?? 1920;         // khung thật của clip
/** máy quay vẽ kín khung thật mà mọi điểm vẫn rơi đúng chỗ trên khung ảo đã thu */
export const rongMay = (cam: THREE.PerspectiveCamera) => { if (KHUNG) cam.setViewOffset(1080 * KHUNG.s, 1920 * KHUNG.s, -KHUNG.ox, -KHUNG.oy, CW, CH); };
/** lớp chữ / callout / đường vẽ: khung ảo đặt đúng chỗ */
export const KhungAo: React.FC<{ children?: React.ReactNode }> = ({ children }) =>
  KHUNG ? <div style={{ position: "absolute", left: 0, top: 0, width: 1080, height: 1920, transformOrigin: "0 0", transform: `translate(${KHUNG.ox}px, ${KHUNG.oy}px) scale(${KHUNG.s})` }}>{children}</div> : <>{children}</>;
/** mép nhìn thấy được, tính trên khung ảo [trái, phải, trên, dưới]: ghim trôi ra ngoài thì mờ đi */
export const MEP: [number, number, number, number] = KHUNG ? [((KHUNG.W > KHUNG.H ? 690 : 0) - KHUNG.ox) / KHUNG.s, (KHUNG.W - KHUNG.ox) / KHUNG.s, (30 - KHUNG.oy) / KHUNG.s, KHUNG.W > KHUNG.H ? (930 - KHUNG.oy) / KHUNG.s : KHUNG.duoi + 44] : [0, 1080, 100, 1620];
