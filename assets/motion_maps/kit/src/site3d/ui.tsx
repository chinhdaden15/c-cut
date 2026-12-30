import React from "react";
import { BACK, fitDisplay, FONT, gradText, HO, INOUT, leadText, neo, OUT, prog, SAFE, satDuoi, textW } from "../lib";
import { P2 } from "./engine";

export type Theme3 = { main: string; hi: string; box: [string, string]; grad: string };
type PJ = (x: number, y: number, z?: number) => P2 | null;
const clamp = (v: number, a: number, b: number) => Math.min(b, Math.max(a, v));

/** Thẻ ghim: vòng loang ở chân → que mọc lên → thẻ mở ngang → chữ trượt lên. side: đẩy thẻ lệch để không chồng nhau */
export const PinCard: React.FC<{ pj: PJ; at: [number, number, number]; t: number; a: number; b: number; lead: string; main: string; dist?: string; stem?: number; dx?: number; th: Theme3; gold?: boolean; big?: number }> = ({ pj, at, t, a, b, lead, main, dist, stem = 150, dx = 0, th, gold, big = 40 }) => {
  if (t < a || t > b) return null; const q = pj(...at); if (!q) return null;
  const out = prog(t, b - 0.3, 0.3, INOUT), k1 = prog(t, a, 0.35), k2 = prog(t, a + 0.18, 0.45) * (1 - out), k3 = prog(t, a + 0.38, 0.5) * (1 - out);
  const W = Math.max(textW(main, big, "800"), textW(lead, 25, "500")) + 58, H = big + 74; const cx = clamp(q[0] + dx, SAFE.l + W / 2, SAFE.r - 0 - W / 2), top = clamp(q[1] - stem - H, 640, 1440 - H); const sy = top + H;
  const [g0, g1] = gold ? ["#7a4a06", "#e0a12c"] : th.box;
  return <>
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
      {[0, 0.5].map((o) => { const u = ((t - a) * 0.75 + o) % 1; return <ellipse key={o} cx={q[0]} cy={q[1]} rx={12 + 62 * u} ry={(12 + 62 * u) * 0.5} fill="none" stroke="#fff" strokeWidth={3.4 * (1 - u) + 0.6} opacity={(1 - u) * k1 * (1 - out)} />; })}
      <ellipse cx={q[0]} cy={q[1]} rx={13 * k1} ry={8 * k1} fill="#fff" opacity={1 - out} /><ellipse cx={q[0]} cy={q[1]} rx={7 * k1} ry={4.4 * k1} fill={gold ? "#e0a12c" : th.main} opacity={1 - out} />
      <line x1={q[0]} y1={q[1]} x2={q[0] + (cx - q[0]) * k2 * 0.6} y2={q[1] + (sy - q[1]) * k2} stroke="#fff" strokeWidth={3.5} strokeLinecap="round" opacity={0.95} style={{ filter: "drop-shadow(0 2px 5px rgba(0,0,0,.6))" }} />
    </svg>
    <div style={{ ...neo(cx - W / 2, top), width: W, height: H, clipPath: `inset(-70px ${(1 - k3) * 50}% -20px ${(1 - k3) * 50}%)`, opacity: k3 > 0.01 ? 1 : 0 }}>
      <div style={{ position: "absolute", inset: 0, borderRadius: 14, background: `linear-gradient(165deg, ${g1} 0%, ${g0} 100%)`, border: `2px solid ${gold ? "#ffe6a8" : "rgba(190,220,255,.85)"}`, boxShadow: `0 16px 34px rgba(0,12,40,.5), 0 0 26px ${g1}66, inset 0 1px 0 rgba(255,255,255,.55)`, overflow: "hidden" }}>
        <div style={{ position: "absolute", top: -40, bottom: -40, width: 70, left: -110 + (W + 220) * prog(t, a + 0.7, 0.9, INOUT), transform: "rotate(18deg)", background: "linear-gradient(90deg,transparent,rgba(255,255,255,.35),transparent)" }} />
        <div style={{ position: "absolute", left: 0, right: 0, top: 13, textAlign: "center", fontFamily: FONT, fontWeight: 500, fontSize: 25, lineHeight: "32px", color: "rgba(255,255,255,.92)", transform: `translateY(${(1 - k3) * 18}px)` }}>{lead}</div>
        <div style={{ position: "absolute", left: 0, right: 0, top: 44, textAlign: "center", fontFamily: FONT, fontWeight: 800, fontSize: big, lineHeight: `${big + 14}px`, color: "#fff", whiteSpace: "nowrap", transform: `translateY(${(1 - k3) * 30}px)`, textShadow: "0 2px 6px rgba(0,10,40,.45)" }}>{main}</div>
      </div>
      {dist && <div style={{ position: "absolute", left: "50%", top: -38, transform: `translateX(-50%)`, opacity: prog(t, a + 0.65, 0.4, BACK) * (1 - out), background: "#fff", color: th.box[0], borderRadius: 30, padding: "2px 20px", fontFamily: FONT, fontWeight: 800, fontSize: 28, lineHeight: "40px", whiteSpace: "nowrap", boxShadow: "0 6px 16px rgba(0,0,0,.4)" }}>{dist}</div>}
    </div>
  </>;
};

/** Tiêu đề: chữ dẫn hai bên trượt vào, chữ chính hiện từng chữ cái có vệt sáng chạy, chữ nghiêng đè mép dưới */
export const Headline: React.FC<{ t: number; a: number; b: number; left?: string; right?: string; main: string; accent?: string; sub?: string; g: string; y?: number; max?: number }> = ({ t, a, b, left, right, main, accent, sub, g, y = 226, max = 168 }) => {
  if (t < a || t > b) return null; const o = prog(t, b - 0.35, 0.35, INOUT); const W = SAFE.r - SAFE.l; const fs = fitDisplay(main, W - 10, max); const ch = [...main]; const kl = prog(t, a, 0.6); const sweep = prog(t, a + 0.75, 1.1, INOUT);
  const dan = [left, right].filter(Boolean).join("  "), M = { text: main, size: fs, phong: "chinh" as const }, A = { text: accent || "", size: 62, phong: "dan" as const };
  const s1 = dan ? satDuoi([{ text: dan, size: 50, phong: "dan" }], 62, [M], fs * 1.42, 50 * HO) : 0, s2 = accent ? satDuoi([M], fs * 1.42, [A], 76, 62 * HO) : 0;
  const s3 = sub ? satDuoi([accent ? A : M], accent ? 76 : fs * 1.42, [{ text: sub, size: 32, phong: "than", dam: 700 }], 44, 32 * HO * 1.4) : 0;
  return <div style={{ position: "absolute", left: SAFE.l, width: W, top: y, textAlign: "center", opacity: 1 - o, transform: `translateY(${-30 * o}px)` }}>
    {(left || right) && <div style={{ display: "flex", justifyContent: "center", gap: 22, height: 62, ...leadText, fontSize: 50, lineHeight: "62px" }}><span style={{ opacity: kl, transform: `translateX(${(1 - kl) * -70}px)`, whiteSpace: "nowrap" }}>{left}</span>{right && <span style={{ opacity: kl, transform: `translateX(${(1 - kl) * 70}px)`, whiteSpace: "nowrap" }}>{right}</span>}</div>}
    <div style={{ position: "relative", height: fs * 1.42, marginTop: s1, whiteSpace: "nowrap" }}>
      {ch.map((c, i) => { const k = prog(t, a + 0.15 + i * 0.028, 0.55); return <span key={i} style={{ ...gradText(g), display: "inline-block", whiteSpace: "pre", fontSize: fs, lineHeight: 1.42, transform: `translateY(${(1 - k) * 60}px)`, opacity: k }}>{c}</span>; })}
      <div style={{ position: "absolute", inset: 0, ...gradText(g), fontSize: fs, lineHeight: 1.42, letterSpacing: "0.012em", filter: "none", backgroundImage: `linear-gradient(105deg, transparent ${sweep * 130 - 30}%, rgba(255,255,255,.95) ${sweep * 130 - 18}%, transparent ${sweep * 130 - 6}%)`, opacity: sweep > 0 && sweep < 1 ? 0.9 : 0 }}>{main}</div>
    </div>
    {accent && <div style={{ ...leadText, fontSize: 62, lineHeight: "76px", marginTop: s2, color: "#fff", opacity: prog(t, a + 0.55, 0.5), transform: `translateX(${(1 - prog(t, a + 0.55, 0.7)) * 50}px)`, textShadow: "0 3px 10px rgba(0,0,0,.9), 0 0 26px rgba(0,0,0,.6)" }}>{accent}</div>}
    {sub && <div style={{ fontFamily: FONT, fontWeight: 700, fontSize: 32, lineHeight: "44px", marginTop: s3, color: "#fff", opacity: prog(t, a + 0.8, 0.5), textShadow: "0 2px 10px rgba(0,0,0,.9)" }}>{sub}</div>}
  </div>;
};

/** Mũi tên vòng cung nổi: dải trắng → màu, đầu mũi tên bám hướng */
export const ArcArrow: React.FC<{ pj: PJ; from: [number, number, number]; to: [number, number, number]; t: number; a: number; b: number; lift?: number; th: Theme3 }> = ({ pj, from, to, t, a, b, lift = 90, th }) => {
  if (t < a || t > b) return null; const k = prog(t, a, 0.8, INOUT), o = prog(t, b - 0.3, 0.3); const N = 40; const P: P2[] = [];
  for (let i = 0; i <= N * k * 0.93; i++) { const u = i / N; const q = pj(from[0] + (to[0] - from[0]) * u, from[1] + (to[1] - from[1]) * u, from[2] + (to[2] - from[2]) * u + Math.sin(u * Math.PI) * lift); if (q) P.push(q); } if (P.length < 4) return null;
  const e = P[P.length - 1], p = P[P.length - 4], an = (Math.atan2(e[1] - p[1], e[0] - p[0]) * 180) / Math.PI; const L: string[] = [], R: string[] = []; P.forEach((q, i) => { const n = P[Math.min(P.length - 1, i + 1)], m = P[Math.max(0, i - 1)]; const dx = n[0] - m[0], dy = n[1] - m[1], l = Math.hypot(dx, dy) || 1, w = 3 + (i / N) * 10; L.push(`${q[0] - (dy / l) * w} ${q[1] + (dx / l) * w}`); R.unshift(`${q[0] + (dy / l) * w} ${q[1] - (dx / l) * w}`); });
  const id = `ar${Math.round(from[0] + to[0] * 7 + to[1])}`;
  return <svg width={1080} height={1920} style={{ position: "absolute", inset: 0, opacity: 1 - o, filter: "drop-shadow(0 8px 10px rgba(0,10,40,.45))" }}><defs><linearGradient id={id} gradientUnits="userSpaceOnUse" x1={P[0][0]} y1={P[0][1]} x2={e[0]} y2={e[1]}><stop offset="0" stopColor="#fff" stopOpacity="0.1" /><stop offset=".45" stopColor="#dcecff" /><stop offset="1" stopColor={th.main} /></linearGradient></defs>
    <path d={`M${L.join("L")}L${R.join("L")}Z`} fill={`url(#${id})`} stroke="rgba(255,255,255,.85)" strokeWidth={1.6} /><path d="M-6 -27L38 0L-6 27L4 0Z" transform={`translate(${e[0]} ${e[1]}) rotate(${an})`} fill={th.main} stroke="#fff" strokeWidth={3} strokeLinejoin="round" /></svg>;
};

/** Cây thông số: gốc → nhánh vẽ dần → từng ô bật lên, ô mới nhất viền vàng, số đếm chạy xong trước khi sang ô sau */
export const SpecTree: React.FC<{ t: number; a: number; b: number; root: string; items: { v: number; dec?: number; unit: string; label: string; at: number }[]; th: Theme3; y?: number }> = ({ t, a, b, root, items, th, y = 760 }) => {
  if (t < a || t > b) return null; const o = prog(t, b - 0.3, 0.3); const kr = prog(t, a, 0.5, BACK); const X0 = 128, bx = 250, bw = SAFE.r - bx, bh = 172, gap = 34; const rw = textW(root, 44) + 70; const last = items.reduce((m, it, i) => (t >= it.at ? i : m), -1);
  return <div style={{ position: "absolute", inset: 0, opacity: 1 - o }}>
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>{items.map((it, i) => { const yy = y + 130 + i * (bh + gap) + bh / 2; const k = prog(t, it.at - 0.3, 0.45, INOUT); const len = yy - y - 86 + bx - X0; return <path key={i} d={`M${X0} ${y + 86}V${yy - 26}Q${X0} ${yy} ${X0 + 26} ${yy}H${bx}`} fill="none" stroke={i === last ? th.hi : "rgba(255,255,255,.8)"} strokeWidth={5} strokeDasharray={len} strokeDashoffset={len * (1 - k)} opacity={k > 0 ? 1 : 0} />; })}</svg>
    <div style={{ position: "absolute", left: SAFE.l, top: y, height: 86, width: rw, borderRadius: 16, background: `linear-gradient(165deg, ${th.box[1]}, ${th.box[0]})`, border: "2px solid rgba(200,225,255,.9)", boxShadow: "0 14px 34px rgba(0,10,40,.5)", opacity: kr, transform: `translateX(${(1 - kr) * -40}px)`, fontFamily: FONT, fontWeight: 800, fontSize: 44, lineHeight: "82px", color: "#fff", textAlign: "center" }}>{root}</div>
    {items.map((it, i) => { const k = prog(t, it.at, 0.5), c = prog(t, it.at + 0.05, 0.75); const on = i === last; const v = (it.v * c).toFixed(it.dec ?? 0).replace(".", ","); return k > 0 && <div key={i} style={{ position: "absolute", left: bx, top: y + 130 + i * (bh + gap), width: bw, height: bh, borderRadius: 20, overflow: "hidden", background: "linear-gradient(120deg, rgba(8,28,72,.90), rgba(14,52,120,.74))", border: `3px solid ${on ? th.hi : "rgba(170,205,255,.5)"}`, boxShadow: on ? `0 0 34px ${th.hi}77, 0 18px 40px rgba(0,8,30,.5)` : "0 14px 30px rgba(0,8,30,.4)", transform: `translateX(${(1 - k) * 90}px)`, opacity: k, display: "flex", alignItems: "center", justifyContent: "space-between", padding: "0 38px", boxSizing: "border-box" }}>
      <span style={{ fontFamily: FONT, fontWeight: 700, fontSize: 36, lineHeight: "48px", color: "rgba(255,255,255,.95)" }}>{it.label}</span><span style={{ ...gradText(on ? "gold" : "blue"), fontSize: 106, lineHeight: 1.4, whiteSpace: "nowrap" }}>{v}<span style={{ fontSize: 58 }}> {it.unit}</span></span></div>; })}
  </div>;
};
/** Lưới thông số 2×2: từng ô lật xuống như bảng tàu, số chạy xong mới tới ô sau, ô mới nhất sáng viền */
export const SpecGrid: React.FC<{ t: number; b?: number; items: { v: number; dec?: number; unit: string; label: string; at: number }[]; th: Theme3; y?: number; g?: string }> = ({ t, b = 99, items, th, y = 600, g = "green" }) => {
  const o = prog(t, b - 0.3, 0.3); const W = 435, H = 356, G = 30; const last = items.reduce((m, it, i) => (t >= it.at ? i : m), -1); const fs = Math.min(...items.map((it) => fitDisplay(`${it.v.toFixed(it.dec ?? 0).replace(".", ",")} ${it.unit}`, W - 20, 168))); // cùng một cỡ số cho cả lưới
  return <div style={{ position: "absolute", inset: 0, opacity: 1 - o, perspective: 1500 }}>{items.map((it, i) => { const k = prog(t, it.at, 0.6), c = prog(t, it.at + 0.08, 0.62), on = i === last; if (k <= 0) return null; const v = (it.v * c).toFixed(it.dec ?? 0).replace(".", ","); const us = Math.round(fs * 0.52);
    return <div key={i} style={{ position: "absolute", left: SAFE.l + (i % 2) * (W + G), top: y + Math.floor(i / 2) * (H + G), width: W, height: H, borderRadius: 28, overflow: "hidden", boxSizing: "border-box", transformOrigin: "50% 0%", transform: `rotateX(${(1 - k) * -88}deg)`, opacity: Math.min(1, k * 3), background: `linear-gradient(160deg, ${th.box[1]}e6 0%, ${th.box[0]}f2 62%)`, border: `3px solid ${on ? th.hi : "rgba(255,255,255,.28)"}`, boxShadow: on ? `0 0 38px ${th.hi}66, 0 22px 44px rgba(0,0,0,.5)` : "0 18px 36px rgba(0,0,0,.42)" }}>
      <div style={{ position: "absolute", left: 0, right: 0, top: 0, height: "50%", background: "linear-gradient(180deg, rgba(255,255,255,.16), rgba(255,255,255,.02))" }} />
      <div style={{ position: "absolute", left: 0, right: 0, top: 34, textAlign: "center", fontFamily: FONT, fontWeight: 700, fontSize: 33, lineHeight: "46px", color: "rgba(255,255,255,.94)" }}>{it.label}</div>
      <div style={{ position: "absolute", left: 0, right: 0, top: 92, height: 232, display: "flex", alignItems: "center", justifyContent: "center", whiteSpace: "nowrap" }}><span style={{ ...gradText(on ? "gold" : g), fontSize: fs, lineHeight: 1.42 }}>{v}<span style={{ fontSize: us }}> {it.unit}</span></span></div>
    </div>; })}</div>;
};
export { OUT };
