import React from "react";
import { AbsoluteFill } from "remotion";
import type * as THREE from "three";
import { MapStage } from "./MapStage";
// NỀN BẢN ĐỒ VỆ TINH CHUNG (người dùng chốt: ban ngày sáng, cây tươi, sông xanh; KHÔNG phủ tối cả khung, không dải đen trên / dưới).
// Mọi cảnh bản đồ dùng <NenVeTinh>, không tự viết filter / gradient: mo 0..1 = có thẻ to đè lên (chỉ dịu nhẹ), tieuDe / phuDe 0..1 = quầng dịu ngay sau chữ.
type P = React.ComponentProps<typeof MapStage>;
/** quầng dịu cục bộ sau tiêu đề (y ≈ 330) và phụ đề (y ≈ 1390), mép tan hẳn vào ảnh */
export const QuangChu: React.FC<{ tieuDe?: number; phuDe?: number; mau?: string; y?: number; cao?: number }> = ({ tieuDe = 1, phuDe = 1, mau = "4,14,30", y = 330, cao = 330 }) => (
  <>
    {tieuDe > 0 ? <AbsoluteFill style={{ opacity: tieuDe, background: `radial-gradient(ellipse 640px ${cao}px at 500px ${y}px, rgba(${mau},.6) 0%, rgba(${mau},.46) 38%, rgba(${mau},.16) 72%, rgba(${mau},0) 100%)` }} /> : null}
    {phuDe > 0 ? <AbsoluteFill style={{ opacity: phuDe, background: `radial-gradient(ellipse 600px 190px at 500px 1390px, rgba(${mau},.56) 0%, rgba(${mau},.4) 42%, rgba(${mau},.12) 76%, rgba(${mau},0) 100%)` }} /> : null}
  </>
);
export const NenVeTinh: React.FC<{ cam: P["cam"]; plates: P["plates"]; textures?: THREE.Texture[] | null; mo?: number; tieuDe?: number; phuDe?: number }> = ({ cam, plates, textures, mo = 0, tieuDe = 1, phuDe = 1 }) => (
  <>
    {textures ? <AbsoluteFill style={{ filter: `saturate(${1.34 - 0.24 * mo}) brightness(${1.2 - 0.14 * mo}) contrast(1.04)` }}><MapStage cam={cam} plates={plates} textures={textures} tint="#ffffff" /></AbsoluteFill> : null}
    <QuangChu tieuDe={tieuDe} phuDe={phuDe} />
  </>
);
