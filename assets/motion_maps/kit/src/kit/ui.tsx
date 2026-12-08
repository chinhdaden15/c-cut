import React from "react";
import { Img } from "remotion";
import { FONT, fitSize, textW } from "../lib";
import { Pt } from "./geo";

export const SAFE = { x0: 60, x1: 1020, y0: 280, y1: 1560 };
export const clamp = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v));

export const Icon: React.FC<{ kind: string }> = ({ kind }) => {
  if (kind === "bridge")
    return (
      <svg width={22} height={22} viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth={2.2} strokeLinecap="round">
        <path d="M2 15h20M4 15v4M20 15v4M4 15c2-6 14-6 16 0M9 12v3M15 12v3M12 11v4" />
      </svg>
    );
  if (kind === "tunnel")
    return (
      <svg width={22} height={22} viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth={2.2} strokeLinecap="round">
        <path d="M3 20V12a9 9 0 0 1 18 0v8M7 20v-7a5 5 0 0 1 10 0v7M2 20h20" />
      </svg>
    );
  if (kind === "home")
    return (
      <svg width={22} height={22} viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth={2.2} strokeLinecap="round" strokeLinejoin="round">
        <path d="M4 21V9l8-5 8 5v12M9 21v-6h6v6M2 21h20" />
      </svg>
    );
  const P: Record<string, string> = {
    metro: "M7 3h10a3 3 0 0 1 3 3v8a3 3 0 0 1-3 3H7a3 3 0 0 1-3-3V6a3 3 0 0 1 3-3zM4 10h16M8 14h.01M16 14h.01M8 17l-2 4M16 17l2 4",
    mall: "M5 8h14l-1 13H6L5 8zM9 8V6a3 3 0 0 1 6 0v2",
    school: "M2 9l10-5 10 5-10 5L2 9zM6 11v5c0 1.5 3 3 6 3s6-1.5 6-3v-5M22 9v6",
    hospital: "M4 4h16v16H4zM12 8v8M8 12h8",
    port: "M12 3a2 2 0 1 1 0 4 2 2 0 0 1 0-4zM12 7v14M8 11h8M4 14c0 4 3.5 7 8 7s8-3 8-7M4 14l-1.5 1.5M20 14l1.5 1.5",
    train: "M7 3h10a3 3 0 0 1 3 3v9a3 3 0 0 1-3 3H7a3 3 0 0 1-3-3V6a3 3 0 0 1 3-3zM4 11h16M8 15h.01M16 15h.01M8 18l-2 3M16 18l2 3",
    canal: "M2 8c2.5-2 4.5-2 7 0s4.5 2 7 0 4.5-2 6 0M2 14c2.5-2 4.5-2 7 0s4.5 2 7 0 4.5-2 6 0M2 20c2.5-2 4.5-2 7 0s4.5 2 7 0 4.5-2 6 0",
    dam: "M3 21h18M5 21V9l14-4v16M9 21v-6h6v6M5 13h14",
    power: "M13 2L4 14h7l-1 8 9-12h-7l1-8z",
    city: "M3 21h18M5 21V7l6-3v17M11 21V10h8v11M8 9h.01M8 13h.01M8 17h.01M15 14h.01M15 17h.01",
    road: "M5 21L9 3M19 21L15 3M12 6v3M12 12v3M12 18v2",
    flag: "M5 21V4M5 4h11l-2 4 2 4H5",
    calendar: "M4 6h16v15H4zM4 10h16M8 3v4M16 3v4M8 14h3v3H8z",
    money: "M3 7h18v10H3zM12 9.5a2.5 2.5 0 1 1 0 5 2.5 2.5 0 0 1 0-5zM6 10v4M18 10v4",
    globe: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM3 12h18M12 3c3 3.5 3 14.5 0 18M12 3c-3 3.5-3 14.5 0 18",
  };
  if (P[kind])
    return (
      <svg width={22} height={22} viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth={2.2} strokeLinecap="round" strokeLinejoin="round">
        <path d={P[kind]} />
      </svg>
    );
  return (
    <svg width={22} height={22} viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth={2.2} strokeLinecap="round" strokeLinejoin="round">
      <path d="M5 16h14M6 16l1.5-5h9L18 16M5 16v3M19 16v3M8 13.5h.01M16 13.5h.01" />
    </svg>
  );
};

const GLASS: React.CSSProperties = { background: "linear-gradient(160deg, rgba(22,30,48,0.78) 0%, rgba(8,12,24,0.72) 100%)", backdropFilter: "blur(16px) saturate(1.5)", WebkitBackdropFilter: "blur(16px) saturate(1.5)", border: "1px solid rgba(255,255,255,0.16)", boxShadow: "0 18px 40px rgba(0,0,0,0.45), inset 0 1px 0 rgba(255,255,255,0.12)" };

/** ghim mảnh: chấm sáng + vòng toả (đầu ghim chạm đúng điểm) */
const Dot: React.FC<{ x: number; y: number; accent: string; pop: number }> = ({ x, y, accent, pop }) => (
  <>
    <div style={{ position: "absolute", left: x - 22, top: y - 22, width: 44, height: 44, borderRadius: 22, background: accent, opacity: 0.22 * pop, transform: `scale(${0.6 + 0.4 * pop})` }} />
    <div style={{ position: "absolute", left: x - 9, top: y - 9, width: 18, height: 18, borderRadius: 9, background: accent, border: "3px solid #fff", boxShadow: `0 0 14px ${accent}`, boxSizing: "border-box" }} />
  </>
);

/** Nhãn ghim: thẻ kính mờ (chip biểu tượng + 2 dòng chữ + số km) + chân mảnh + chấm ghim. Neo = chấm ghim chạm điểm p. */
export const PinBadge: React.FC<{ p: Pt; kicker: string; title: string; icon: string; o: number; pop: number; accent?: string; side?: "up" | "down"; minTop?: number; km?: string; free?: boolean }> = ({ p, kicker, title, icon, o, pop, accent = "#60a5fa", side = "up", minTop = SAFE.y0, km, free = false }) => {
  if (o <= 0) return null;
  const T = title;
  const tSize = fitSize(T, 300, 28, "800");
  const kSize = fitSize(kicker, 300, 14, "700", 0.12);
  const textBlock = Math.max(textW(T, tSize, "800"), textW(kicker, kSize, "700", 0.12));
  const kmSize = 24;
  const kmW = km ? Math.ceil(textW(km, kmSize, "800")) + 26 : 0;
  const chip = 48;
  const bw = Math.ceil(textBlock) + chip + 16 + 14 + 22 + (km ? kmW + 12 : 0);
  const bh = 72;
  const stem = 30;
  const dot = 22;
  const total = bh + stem + dot;
  let top = side === "up" ? p[1] - (bh + stem) : p[1];
  if (!free) top = clamp(top, minTop, SAFE.y1 - total);
  const left = free ? p[0] - bw / 2 : clamp(p[0] - bw / 2, SAFE.x0, SAFE.x1 - bw);
  const pinX = clamp(p[0], left + 24, left + bw - 24) - left;
  const s = 0.82 + 0.18 * pop;
  const cardTop = side === "up" ? 0 : stem;
  return (
    <div style={{ position: "absolute", left, top: side === "up" ? top : top - dot / 2, width: bw, height: total, opacity: o, fontFamily: FONT }}>
      <div style={{ position: "absolute", left: pinX - 1, top: side === "up" ? bh : dot / 2, width: 2, height: stem, background: `linear-gradient(${side === "up" ? "180deg" : "0deg"}, rgba(255,255,255,0.85), ${accent})`, transform: `scaleY(${pop})`, transformOrigin: side === "up" ? "50% 100%" : "50% 0%" }} />
      <Dot x={pinX} y={side === "up" ? bh + stem : dot / 2} accent={accent} pop={pop} />
      <div style={{ position: "absolute", top: cardTop + (side === "up" ? 0 : dot / 2), left: 0, width: bw, height: bh, borderRadius: 20, ...GLASS, display: "flex", alignItems: "center", padding: "0 12px 0 12px", boxSizing: "border-box", gap: 14, overflow: "hidden", transform: `translateY(${(1 - pop) * (side === "up" ? 14 : -14)}px) scale(${s})`, transformOrigin: `${pinX}px ${side === "up" ? bh : 0}px` }}>
        <div style={{ width: chip, height: chip, borderRadius: 14, background: `linear-gradient(140deg, ${accent}, rgba(255,255,255,0.08))`, display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0, boxShadow: `0 4px 14px ${accent}55` }}>
          <Icon kind={icon} />
        </div>
        <div style={{ flex: 1, display: "flex", flexDirection: "column", alignItems: "flex-start" }}>
          <div style={{ fontSize: kSize, fontWeight: 700, letterSpacing: "0.12em", color: accent, filter: "brightness(1.35)", whiteSpace: "nowrap", lineHeight: 1.2 }}>{kicker}</div>
          <div style={{ fontSize: tSize, fontWeight: 800, color: "#fff", whiteSpace: "nowrap", lineHeight: 1.12, marginTop: 3 }}>{T}</div>
        </div>
        {km ? <div style={{ width: kmW, height: 46, borderRadius: 14, background: "linear-gradient(140deg,#fde68a,#f59e0b)", color: "#1c1206", fontSize: kmSize, fontWeight: 800, display: "flex", alignItems: "center", justifyContent: "center", whiteSpace: "nowrap", flexShrink: 0 }}>{km}</div> : null}
      </div>
    </div>
  );
};

/** nhãn viên thuốc kính mờ: chấm màu + chữ trắng (bg = màu chấm nhận diện) */
export const Pill: React.FC<{ p: Pt; text: string; o: number; bg: string; color?: string; size?: number; free?: boolean }> = ({ p, text, o, bg, size = 26, free = false }) => {
  if (o <= 0) return null;
  const fs = fitSize(text, 300, size * 0.92, "700");
  const dot = Math.round(fs * 0.45);
  const w = Math.ceil(textW(text, fs, "700")) + 40 + dot;
  const h = fs + 22;
  const left = free ? p[0] - w / 2 : clamp(p[0] - w / 2, SAFE.x0, SAFE.x1 - w);
  const top = free ? p[1] - h / 2 : clamp(p[1] - h / 2, SAFE.y0, SAFE.y1 - h);
  return (
    <div style={{ position: "absolute", left, top, width: w, height: h, borderRadius: h / 2, ...GLASS, opacity: o, transform: `translateY(${(1 - o) * 10}px)`, display: "flex", alignItems: "center", justifyContent: "center", gap: 10, fontFamily: FONT, fontWeight: 700, fontSize: fs, color: "#fff", whiteSpace: "nowrap", boxSizing: "border-box" }}>
      <div style={{ width: dot, height: dot, borderRadius: dot / 2, background: bg, boxShadow: `0 0 10px ${bg}`, flexShrink: 0 }} />
      {text}
    </div>
  );
};

/** tiêu đề từng phần (trên cùng) */
export const SectionTitle: React.FC<{ kicker: string; title: string; o: number; p: number; accent: string }> = ({ kicker, title, o, p, accent }) => {
  if (o <= 0) return null;
  const size = fitSize(title, 900, 76, "800");
  return (
    <div style={{ position: "absolute", left: 90, top: 300, width: 900, textAlign: "center", opacity: o, fontFamily: FONT }}>
      <div style={{ fontSize: fitSize(kicker, 900, 28, "700", 0.24), fontWeight: 700, letterSpacing: "0.24em", color: accent, transform: `translateY(${(1 - p) * 16}px)`, whiteSpace: "nowrap" }}>{kicker}</div>
      <div style={{ fontSize: size, fontWeight: 800, color: "#fff", lineHeight: 1.15, marginTop: 8, whiteSpace: "nowrap", textShadow: "0 6px 26px rgba(0,0,0,0.75)", clipPath: `inset(-20px ${(1 - p) * 100}% -20px 0)` }}>{title}</div>
    </div>
  );
};

/** ghim ảnh thật của dự án + tên (thay cho toà nhà minh hoạ) — thẻ ảnh bo lớn, chữ đè gradient, chân mảnh + chấm ghim */
export const PhotoPin: React.FC<{ p: Pt; src: string; name: string; kicker: string; o: number; pop: number; scale?: number; free?: boolean; accent?: string }> = ({ p, src, name, kicker, o, pop, scale = 1, free = false, accent = "#fde047" }) => {
  if (o <= 0) return null;
  const w = 300 * scale;
  const ih = 210 * scale;
  const stem = 46 * scale;
  const total = ih + stem;
  const left = free ? p[0] - w / 2 : clamp(p[0] - w / 2, SAFE.x0, SAFE.x1 - w);
  const top = free ? p[1] - total : clamp(p[1] - total, 470, SAFE.y1 - total);
  const s = 0.8 + 0.2 * pop;
  const px = clamp(p[0] - left, 24, w - 24);
  return (
    <div style={{ position: "absolute", left, top, width: w, height: total, opacity: o, fontFamily: FONT }}>
      <div style={{ position: "absolute", left: px - 1, top: ih, width: 2, height: stem, background: `linear-gradient(180deg, rgba(255,255,255,0.9), ${accent})`, transform: `scaleY(${pop})`, transformOrigin: "50% 0%" }} />
      <Dot x={px} y={total} accent={accent} pop={pop} />
      <div style={{ position: "absolute", left: 0, top: 0, width: w, height: ih, borderRadius: 26 * scale, overflow: "hidden", border: "1.5px solid rgba(255,255,255,0.35)", boxShadow: `0 22px 50px rgba(0,0,0,0.55), 0 0 0 6px rgba(255,255,255,0.06)`, background: "#0b1224", transform: `translateY(${(1 - pop) * 18}px) scale(${s})`, transformOrigin: `${px}px ${ih}px` }}>
        <Img src={src} style={{ width: w, height: ih, objectFit: "cover", display: "block", transform: `scale(${1.12 - 0.12 * pop})` }} />
        <div style={{ position: "absolute", left: 0, right: 0, bottom: 0, height: ih * 0.62, background: "linear-gradient(180deg, rgba(5,8,18,0) 0%, rgba(5,8,18,0.88) 100%)" }} />
        <div style={{ position: "absolute", left: 18 * scale, bottom: 14 * scale, right: 18 * scale }}>
          <div style={{ display: "inline-block", padding: `${4 * scale}px ${10 * scale}px`, borderRadius: 999, background: accent, color: "#1c1206", fontSize: fitSize(kicker, w - 60, 12 * scale, "800", 0.1), fontWeight: 800, letterSpacing: "0.1em", whiteSpace: "nowrap" }}>{kicker}</div>
          <div style={{ fontSize: fitSize(name, w - 40, 34 * scale, "800"), fontWeight: 800, color: "#fff", whiteSpace: "nowrap", lineHeight: 1.1, marginTop: 6 * scale, textShadow: "0 2px 10px rgba(0,0,0,0.6)" }}>{name}</div>
        </div>
      </div>
    </div>
  );
};
