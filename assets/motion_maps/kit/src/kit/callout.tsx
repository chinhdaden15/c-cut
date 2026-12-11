import React from "react";
import { Img } from "remotion";
import { FONT, fitSize, textW, SAFE } from "../lib";
import { H, Pt, W } from "./geo";

// Callout kiểu "đường dẫn gấp khúc": chấm vị trí có sóng toả, đường dẫn chéo + ngang, nhãn kính mờ có vạch màu.
// Tự đổi hướng trái / phải để nhãn nằm trong khung. Neo luôn đúng điểm p (camera đi đâu nhãn theo đó).

const ease = (x: number) => 1 - Math.pow(1 - Math.min(1, Math.max(0, x)), 3);

const Marker: React.FC<{ p: Pt; accent: string; t: number; o: number }> = ({ p, accent, t, o }) => (
  <>
    {[0, 0.5].map((k) => {
      const ph = (t * 0.7 + k) % 1;
      return <circle key={k} cx={p[0]} cy={p[1]} r={9 + 30 * ph} fill="none" stroke={accent} strokeWidth={2} opacity={(1 - ph) * 0.8 * o} />;
    })}
    <circle cx={p[0]} cy={p[1]} r={9} fill={accent} stroke="#fff" strokeWidth={3} opacity={o} />
  </>
);

type Geo = { dir: 1 | -1; e: Pt; d: Pt };
const leader = (p: Pt, rise: number, run: number, need: number): Geo => {
  const fits = (dir: 1 | -1) => {
    const ex = p[0] + dir * (rise + run);
    return dir > 0 ? ex + need < SAFE.r : ex - need > SAFE.l;
  };
  const dir: 1 | -1 = p[0] > W * 0.55 ? (fits(-1) ? -1 : 1) : fits(1) ? 1 : -1;
  return { dir, d: [p[0] + dir * rise, p[1] - rise], e: [p[0] + dir * (rise + run), p[1] - rise] };
};

export const Callout: React.FC<{ p: Pt; kicker: string; title: string; accent: string; o: number; draw: number; t: number }> = ({ p, kicker, title, accent, o, draw, t }) => {
  if (o <= 0) return null;
  const tSize = fitSize(title, 420, 36, "800");
  const kSize = 14;
  const bw = Math.ceil(Math.max(textW(title, tSize, "800"), textW(kicker, kSize, "700", 0.18))) + 46;
  const bh = 84;
  const g = leader(p, 64, 44, bw + 12);
  const l1 = ease(draw / 0.5);
  const l2 = ease((draw - 0.4) / 0.3);
  const lb = ease((draw - 0.6) / 0.4);
  const d1: Pt = [p[0] + (g.d[0] - p[0]) * l1, p[1] + (g.d[1] - p[1]) * l1];
    const left = Math.max(SAFE.l, Math.min(SAFE.r - bw, g.dir > 0 ? g.e[0] + 10 : g.e[0] - 10 - bw));
  const ex = g.dir > 0 ? Math.max(g.d[0], left - 10) : Math.min(g.d[0], left + bw + 10);
  const d2b: Pt = [g.d[0] + (ex - g.d[0]) * l2, g.e[1]];
  return (
    <>
      <svg width={W} height={H} style={{ position: "absolute", inset: 0, overflow: "visible" }}>
        <Marker p={p} accent={accent} t={t} o={o} />
        <path d={`M${p[0]} ${p[1]}L${d1[0]} ${d1[1]}${l2 > 0 ? `L${d2b[0]} ${d2b[1]}` : ""}`} fill="none" stroke="#fff" strokeOpacity={0.9 * o} strokeWidth={2} />
      </svg>
      {lb > 0 ? (
        <div style={{ position: "absolute", left, top: g.e[1] - bh / 2, width: bw, height: bh, opacity: o * lb, transform: `translateX(${(1 - lb) * -16 * g.dir}px)`, fontFamily: FONT, borderRadius: 16, overflow: "hidden", background: "linear-gradient(135deg, rgba(14,20,36,0.82), rgba(6,9,20,0.7))", backdropFilter: "blur(14px) saturate(1.4)", border: "1px solid rgba(255,255,255,0.14)", boxShadow: "0 16px 36px rgba(0,0,0,0.45)" }}>
          <div style={{ position: "absolute", [g.dir > 0 ? "left" : "right"]: 0, top: 0, bottom: 0, width: 4, background: accent }} />
          <div style={{ position: "absolute", left: 22, right: 18, top: 14 }}>
            <div style={{ fontSize: kSize, fontWeight: 700, letterSpacing: "0.18em", color: accent, whiteSpace: "nowrap" }}>{kicker}</div>
            <div style={{ fontSize: tSize, fontWeight: 800, color: "#fff", whiteSpace: "nowrap", lineHeight: 1.15, marginTop: 4 }}>{title}</div>
          </div>
        </div>
      ) : null}
    </>
  );
};

export const PhotoCallout: React.FC<{ p: Pt; src: string; kicker: string; title: string; accent: string; o: number; draw: number; t: number; w?: number; minTop?: number }> = ({ p, src, kicker, title, accent, o, draw, t, w = 340, minTop = SAFE.t }) => {
  if (o <= 0) return null;
  const ih = Math.round(w * 0.62);
  const tSize = fitSize(title, w - 36, 30, "800");
  const bh = ih + 86;
  const g = leader(p, 90, 40, w + 12);
  const l1 = ease(draw / 0.45);
  const l2 = ease((draw - 0.35) / 0.25);
  const lb = ease((draw - 0.5) / 0.5);
  const d1: Pt = [p[0] + (g.d[0] - p[0]) * l1, p[1] + (g.d[1] - p[1]) * l1];
    const left = Math.max(SAFE.l, Math.min(SAFE.r - w, g.dir > 0 ? g.e[0] + 10 : g.e[0] - 10 - w));
  const top = Math.max(minTop, g.e[1] - bh + 40); // đáy thẻ luôn trên chấm vị trí, không lên quá vùng an toàn
  const ex = g.dir > 0 ? Math.max(g.d[0], left - 10) : Math.min(g.d[0], left + w + 10);
  const over = left - 10 < p[0] && p[0] < left + w + 10; // thẻ phủ ngang qua điểm: dẫn thẳng lên đáy thẻ
  const d2b: Pt = over ? [g.d[0], g.e[1]] : [g.d[0] + (ex - g.d[0]) * l2, g.e[1]];
  return (
    <>
      <svg width={W} height={H} style={{ position: "absolute", inset: 0, overflow: "visible" }}>
        <Marker p={p} accent={accent} t={t} o={o} />
        <path d={`M${p[0]} ${p[1]}L${d1[0]} ${d1[1]}${l2 > 0 && !over ? `L${d2b[0]} ${d2b[1]}` : ""}`} fill="none" stroke="#fff" strokeOpacity={0.9 * o} strokeWidth={2} />
      </svg>
      {lb > 0 ? (
        <div style={{ position: "absolute", left, top, width: w, height: bh, opacity: o * Math.min(1, lb * 1.5), fontFamily: FONT, borderRadius: 22, overflow: "hidden", background: "linear-gradient(160deg, rgba(14,20,36,0.86), rgba(6,9,20,0.78))", backdropFilter: "blur(14px)", border: "1px solid rgba(255,255,255,0.16)", boxShadow: "0 24px 50px rgba(0,0,0,0.55)", clipPath: `inset(0 ${g.dir > 0 ? (1 - lb) * 100 : 0}% 0 ${g.dir < 0 ? (1 - lb) * 100 : 0}% round 22px)` }}>
          <div style={{ position: "absolute", left: 8, top: 8, width: w - 16, height: ih - 8, borderRadius: 16, overflow: "hidden" }}>
            <Img src={src} style={{ width: "100%", height: "100%", objectFit: "cover", transform: `scale(${1.15 - 0.15 * lb})` }} />
          </div>
          <div style={{ position: "absolute", left: 20, right: 16, top: ih + 12 }}>
            <div style={{ fontSize: 13, fontWeight: 700, letterSpacing: "0.18em", color: accent, whiteSpace: "nowrap" }}>{kicker}</div>
            <div style={{ fontSize: tSize, fontWeight: 800, color: "#fff", whiteSpace: "nowrap", lineHeight: 1.15, marginTop: 4 }}>{title}</div>
          </div>
        </div>
      ) : null}
    </>
  );
};

/** nhãn chữ kiểu bản đồ (vùng, quốc gia): chữ hoa giãn cách, bóng mờ — không khung */
export const MapLabel: React.FC<{ p: Pt; p0?: Pt | null; text: string; o: number; accent?: string; size?: number }> = ({ p, p0, text, o, accent, size = 26 }) => {
  if (o <= 0) return null;
  const T = text.toUpperCase();
  const w = textW(T, size, "800", 0.22) + 30;
  const q = p0 ?? p;                                   // kẹp vùng an toàn chốt theo lúc hiện, rồi dính cứng theo điểm
  const left = Math.max(SAFE.l, Math.min(SAFE.r - w, q[0] - w / 2)) + (p[0] - q[0]);
  return (
    <div style={{ position: "absolute", left, top: p[1] - size, width: w, textAlign: "center", opacity: o, fontFamily: FONT, fontWeight: 800, fontSize: size, letterSpacing: "0.22em", color: "#fff", whiteSpace: "nowrap", textShadow: "0 0 18px rgba(0,0,0,0.95), 0 2px 6px rgba(0,0,0,0.9)" }}>
      {T}
      {accent ? <div style={{ margin: "6px auto 0", width: 36 * o, height: 3, borderRadius: 2, background: accent }} /> : null}
    </div>
  );
};
