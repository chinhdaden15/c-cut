import React from "react";
import { Img } from "remotion";
import { BACK, FONT, MAU_VIDEO, MEM, OUT, SAFE, fitSize, neo, prog, textW, win } from "../lib";
import { H, Pt, W } from "./geo";
import { BANG, GHIM, KhungAnh } from "./ghim";
import { Icon } from "./ui";

// Pop-up thế hệ 2 (tham khảo thẻ kính mờ / lower-third có nhãn nhỏ của thư viện HyperFrames):
// - GlassPop: thẻ thông tin kính mờ, viền sáng mảnh, huy hiệu icon tròn màu dự án, nhãn nhỏ có gạch chân, vệt sáng lướt khi hiện.
// - PinPhoto: ghim vị trí thả xuống + bóng trên mặt đất, thân dẫn thẳng đứng, ảnh thật viền trắng kiểu "sticker", tag nhãn + tên dạng viên thuốc.

const clamp = (x: number) => Math.min(1, Math.max(0, x));
const hex2 = (n: number) => Math.round(clamp(n) * 255).toString(16).padStart(2, "0");

export type Pop = { a: number; icon: string; text: string; kicker?: string };

/** THẺ THÔNG TIN trên bản đồ, 8 mặt thẻ (app chọn theo video: GHIM.the). Không vệt sáng, không gạch chân, không phóng to thu nhỏ */
const The: React.FC<{ t: number; it: Pop; b: number; accent: string; top: number; mat?: number; bang?: number }> = ({ t, it, b, accent, top, mat: m0 = GHIM.the, bang = GHIM.bang }) => {
  const o = win(t, it.a, b, 0.22, 0.3); if (o <= 0) return null;
  const [c0, c1, c2] = BANG[bang % BANG.length], n = m0 % 8, h = it.kicker ? 146 : 116, ic = 84;
  const max = SAFE.r - SAFE.l - 40, pad = n === 6 ? h + 34 : 26 + ic + 28, fs = Math.min(fitSize(it.text, max - pad - 40, 48, "800"), 48), kf = it.kicker ? fitSize(it.kicker, max - pad - 40, 26, "700", 0.04) : 0;
  const w = Math.min(max, Math.ceil(Math.max(textW(it.text, fs, "800"), it.kicker ? textW(it.kicker, kf, "700", 0.04) : 0) + pad + 44)), k = prog(t, it.a, 0.55, OUT), r = 1 - k, den = `color-mix(in srgb, ${accent} 30%, #0a1020)`;
  const mat: React.CSSProperties[] = [
    { background: "linear-gradient(135deg, rgba(255,255,255,.16), rgba(255,255,255,.05)), rgba(8,14,30,.72)", border: "1.5px solid rgba(255,255,255,.3)", borderRadius: 30, backdropFilter: "blur(18px)" },
    { background: `linear-gradient(90deg, ${c0} 0%, ${c1} 40%, ${c2} 100%)`, borderRadius: 6 }, { background: "rgba(9,13,24,.92)", borderRadius: 20, border: "1.5px solid rgba(255,255,255,.16)" }, { background: "#fbfcff", borderRadius: 22 },
    { background: "rgba(8,12,24,.62)", border: `3px solid ${accent}`, borderRadius: 18 }, { background: den, borderRadius: 999 },
    { background: "rgba(9,13,24,.92)", borderRadius: 0, border: "1.5px solid rgba(255,255,255,.16)" }, { background: "rgba(9,13,24,.9)", clipPath: "polygon(26px 0, 100% 0, 100% calc(100% - 26px), calc(100% - 26px) 100%, 0 100%, 0 26px)" },
  ];
  const vao: React.CSSProperties[] = [{ transform: `translateY(${r * 30}px)` }, { clipPath: `inset(-40px ${r * 50}% -40px ${r * 50}%)` }, { clipPath: `inset(-40px ${r * 100}% -40px -20px)` }, { clipPath: `inset(${r * 100}% -40px -40px -40px)` }, { filter: r > 0.01 ? `blur(${r * 12}px)` : undefined }];
  const sang = n === 3, o_: React.CSSProperties = n === 6 ? { left: 0, top: 0, width: h, height: h, background: accent } : { left: 26, top: (h - ic) / 2, width: ic, height: ic, borderRadius: [42, 14, 20, 18, 42, 42, 0, 0][n], background: n === 1 ? "rgba(255,255,255,.2)" : n === 4 ? "transparent" : accent };
  return (
    <div data-khoi={`thẻ ${it.text}`} style={{ position: "absolute", left: (SAFE.l + SAFE.r - w) / 2, top, width: w, height: h, opacity: o, fontFamily: FONT }}>
      <div style={{ position: "absolute", inset: 0, ...vao[GHIM.vao % 5] }}>
        <div style={{ position: "absolute", inset: 0, boxSizing: "border-box", ...(n === 7 ? {} : { boxShadow: "0 18px 40px rgba(0,6,24,.5)" }), ...mat[n] }} />
        <div style={{ position: "absolute", display: "flex", alignItems: "center", justifyContent: "center", ...o_ }}><div style={{ transform: "scale(2.05)", filter: n === 4 || n === 1 ? undefined : "drop-shadow(0 1px 1px rgba(0,0,0,.35))" }}><Icon kind={it.icon} /></div></div>
        <div style={{ position: "absolute", left: pad, right: 20, top: 0, bottom: 0, display: "flex", flexDirection: "column", justifyContent: "center", whiteSpace: "nowrap" }}>
          {it.kicker ? <div style={{ fontSize: kf, fontWeight: 700, letterSpacing: "0.04em", lineHeight: 1.25, color: sang ? "rgba(12,20,40,.72)" : n === 1 ? "rgba(255,255,255,.9)" : `color-mix(in srgb, ${accent} 62%, #fff)` }}>{it.kicker}</div> : null}
          <div style={{ fontSize: fs, fontWeight: 800, lineHeight: 1.16, color: sang ? "#0c1428" : "#fff" }}>{it.text}</div>
        </div>
      </div>
    </div>
  );
};

const GlassPopCu: React.FC<{ t: number; it: Pop; b: number; accent: string; top?: number }> = ({ t, it, b, accent, top = SAFE.t + 200 }) => {
  const o = win(t, it.a, b, 0.22, 0.3);
  if (o <= 0) return null;
  const s = prog(t, it.a, 0.6, BACK);
  const out = clamp((t - (b - 0.3)) / 0.3);
  const w = SAFE.r - SAFE.l - 60;
  const textMax = w - 190;
  const fs = fitSize(it.text, textMax, 50, "800");
  const kw = it.kicker ? textW(it.kicker, 22, "800", 0.2) : 0;
  const ul = prog(t, it.a + 0.25, 0.5);
  const sheen = prog(t, it.a + 0.15, 0.9);
  const ic = prog(t, it.a + 0.05, 0.55, BACK);
  const h = it.kicker ? 150 : 124;
  return (
    <div style={{ position: "absolute", left: (W - w) / 2, top, width: w, height: h, opacity: o, transform: `translateY(${(1 - s) * 34 - out * 24}px)`, filter: `blur(${(1 - clamp(s * 1.4)) * 8}px)`, fontFamily: FONT }}>
      {/* quầng màu dự án phía sau */}
      <div style={{ position: "absolute", inset: "10px 40px -16px", borderRadius: 40, background: accent, opacity: 0.16, filter: "blur(34px)" }} />
      <div style={{ position: "absolute", inset: 0, borderRadius: 34, overflow: "hidden", background: "linear-gradient(135deg, rgba(255,255,255,0.16) 0%, rgba(255,255,255,0.06) 45%, rgba(255,255,255,0.03) 100%), rgba(8,14,26,0.55)", backdropFilter: "blur(26px) saturate(1.6)", WebkitBackdropFilter: "blur(26px) saturate(1.6)", border: "1.5px solid rgba(255,255,255,0.22)", boxShadow: "inset 0 1.5px 0 rgba(255,255,255,0.4), inset 0 -1px 0 rgba(255,255,255,0.06), 0 24px 60px rgba(0,0,0,0.5)" }}>
        {/* vệt sáng lướt */}
        <div style={{ position: "absolute", top: -40, bottom: -40, width: 160, left: -220 + sheen * (w + 440), transform: "skewX(-20deg)", background: "linear-gradient(90deg, rgba(255,255,255,0), rgba(255,255,255,0.22), rgba(255,255,255,0))", opacity: 1 - sheen }} />
        {/* mép màu dự án dưới đáy */}
        <div style={{ position: "absolute", left: 34, right: 34, bottom: 0, height: 3, borderRadius: 2, background: `linear-gradient(90deg, ${accent}00, ${accent}, ${accent}00)`, opacity: 0.9 }} />
      </div>
      {/* huy hiệu icon */}
      <div style={{ position: "absolute", left: 26, top: (h - 96) / 2, width: 96, height: 96, transform: `scale(${0.8 + 0.2 * ic})`, opacity: ic }}>
        <div style={{ position: "absolute", inset: -6, borderRadius: "50%", border: `2px solid ${accent}`, opacity: 0.45 }} />
        <div style={{ position: "absolute", inset: 0, borderRadius: "50%", background: `radial-gradient(circle at 35% 30%, #ffffff66 0%, ${accent} 42%, ${accent}aa 100%)`, boxShadow: `0 0 28px ${accent}99, inset 0 -6px 14px rgba(0,0,0,0.25)`, display: "flex", alignItems: "center", justifyContent: "center" }}>
          <div style={{ transform: "scale(2.1)", filter: "drop-shadow(0 1px 1px rgba(0,0,0,0.35))" }}><Icon kind={it.icon} /></div>
        </div>
      </div>
      <div style={{ position: "absolute", left: 150, right: 30, top: 0, bottom: 0, display: "flex", flexDirection: "column", justifyContent: "center" }}>
        {it.kicker ? (
          <div style={{ position: "relative", alignSelf: "flex-start", marginBottom: 8 }}>
            <div style={{ fontSize: 22, fontWeight: 800, letterSpacing: "0.2em", color: accent, whiteSpace: "nowrap", textShadow: `0 0 14px ${accent}66` }}>{it.kicker}</div>
            <div style={{ height: 3, width: kw * ul, borderRadius: 2, background: accent, marginTop: 4 }} />
          </div>
        ) : null}
        <div style={{ fontSize: fs, fontWeight: 800, lineHeight: 1.12, color: "#ffffff", whiteSpace: "nowrap", textShadow: "0 2px 10px rgba(0,0,0,0.35)" }}>{it.text}</div>
      </div>
    </div>
  );
};

export const GlassPop: React.FC<{ t: number; it: Pop; b: number; accent: string; top?: number; mat?: number; bang?: number }> = (q) => (MAU_VIDEO.cu ? <GlassPopCu {...q} /> : <The {...q} top={q.top ?? SAFE.t + 200} />);

export const GlassPops: React.FC<{ t: number; items: Pop[]; b: number; accent: string; top?: number }> = ({ t, items, b, accent, top }) => (
  <>{items.map((it, i) => <GlassPop key={it.text} t={t} it={it} b={i + 1 < items.length ? items[i + 1].a + 0.05 : b} accent={accent} top={top} />)}</>
);

/** ghim bản đồ hình giọt nước + bóng elip + sóng toả dẹt theo mặt đất */
const Pin: React.FC<{ p: Pt; accent: string; t: number; a: number; o: number }> = ({ p, accent, t, a, o }) => {
  const d = prog(t, a, 0.55, BACK);
  const y = p[1] - (1 - d) * 60;
  return (
    <g opacity={o}>
      {[0, 0.5].map((k) => {
        const ph = ((t - a) * 0.6 + k) % 1;
        return t > a + 0.3 ? <ellipse key={k} cx={p[0]} cy={p[1]} rx={10 + 46 * ph} ry={(10 + 46 * ph) * 0.42} fill="none" stroke={accent} strokeWidth={2.5} opacity={(1 - ph) * 0.9} /> : null;
      })}
      <ellipse cx={p[0]} cy={p[1]} rx={14 * d} ry={6 * d} fill="rgba(0,0,0,0.55)" />
      <g transform={`translate(${p[0]} ${y}) scale(${0.4 + 0.6 * d})`}>
        <path d="M0 0 C -6 -14 -22 -26 -22 -42 A 22 22 0 1 1 22 -42 C 22 -26 6 -14 0 0 Z" fill={accent} stroke="#fff" strokeWidth={3} />
        <circle cx={0} cy={-42} r={8.5} fill="#fff" />
      </g>
    </g>
  );
};

/** p = vị trí ghim trên màn ở khung hiện tại; p0 = vị trí ghim lúc thẻ XUẤT HIỆN (mốc a). Bố cục (trên ghim / sang bên, kẹp vùng an toàn)
 *  chốt MỘT lần theo p0 rồi cả thẻ dính cứng theo ghim — không đổi bên / kẹp lại mỗi khung (lỗi "chữ chạy lung tung"). */
const PinPhotoCu: React.FC<{ p: Pt; p0?: Pt | null; src: string; kicker: string; title: string; accent: string; t: number; a: number; b: number; w?: number; minTop?: number }> = ({ p, p0, src, kicker, title, accent, t, a, b, w = 430, minTop = SAFE.t + 370 }) => {
  const o = win(t, a, b, 0.2, 0.35);
  if (o <= 0) return null;
  const ih = Math.round(w * 0.66);
  const tagH = 64;
  const cardH = ih + tagH / 2 + 6;
  const PIN_H = 62;
  // ưu tiên: thẻ nằm thẳng phía trên ghim; không đủ chỗ thì đặt sang bên
  const q = p0 ?? p;
  let top0 = q[1] - PIN_H - 70 - cardH;
  let side = 0;
  if (top0 < minTop) {
    top0 = Math.max(minTop, Math.min(SAFE.b - 140 - cardH, q[1] - cardH * 0.55));
    side = q[0] > W / 2 ? -1 : 1;
  }
  const cx0 = side === 0 ? q[0] : q[0] + side * (60 + w / 2);
  const left0 = Math.max(SAFE.l, Math.min(SAFE.r - w, cx0 - w / 2));
  const top = top0 + (p[1] - q[1]);          // dời đúng bằng ghim
  const left = left0 + (p[0] - q[0]);
  const stem = prog(t, a + 0.25, 0.4);
  const pop = prog(t, a + 0.45, 0.6, BACK);
  const tag = prog(t, a + 0.75, 0.5, OUT);
  const kick = prog(t, a + 0.9, 0.5, BACK);
  // điểm nối dây dẫn với thẻ
  const anchor: Pt = side === 0 ? [Math.max(left + 40, Math.min(left + w - 40, p[0])), top + cardH] : [side > 0 ? left : left + w, top + cardH * 0.6];
  const pinTop: Pt = [p[0], p[1] - PIN_H];
  const elbow: Pt = side === 0 ? [p[0], anchor[1]] : [p[0], anchor[1]];
  const pts: Pt[] = side === 0 ? [pinTop, elbow, anchor] : [pinTop, elbow, anchor];
  const L = pts.slice(1).reduce((s, q, i) => s + Math.hypot(q[0] - pts[i][0], q[1] - pts[i][1]), 0);
  const tName = fitSize(title, w - 70, 36, "800");
  const nameW = Math.min(w - 20, textW(title, tName, "800") + 64);
  const kSize = Math.min(19, fitSize(kicker, (w - 70) / 1.15, 19, "800"));
  const kW = textW(kicker, kSize, "800", 0.14) + 34;
  const rot = side === 0 ? -1.5 : side * 1.5;
  return (
    <>
      <svg width={W} height={H} style={{ position: "absolute", inset: 0, overflow: "visible" }}>
        <defs>
          <linearGradient id={`st${Math.round(p[0])}`} gradientUnits="userSpaceOnUse" x1={pinTop[0]} y1={pinTop[1]} x2={anchor[0]} y2={anchor[1]}>
            <stop offset="0" stopColor={accent} />
            <stop offset="1" stopColor="#ffffff" />
          </linearGradient>
        </defs>
        {stem > 0 ? <path d={`M${pts.map((q) => q.join(" ")).join("L")}`} fill="none" stroke={`url(#st${Math.round(p[0])})`} strokeWidth={3} strokeLinecap="round" strokeLinejoin="round" strokeDasharray={L} strokeDashoffset={L * (1 - stem)} opacity={o} /> : null}
        {stem > 0.95 ? <circle cx={anchor[0]} cy={anchor[1]} r={6} fill="#fff" opacity={o} /> : null}
        <Pin p={p} accent={accent} t={t} a={a} o={o} />
      </svg>
      {pop > 0 ? (
        <div style={{ ...neo(left, top + (1 - pop) * 46, `translate(${w / 2}px, ${cardH / 2}px) rotate(${rot}deg) translate(${-w / 2}px, ${-cardH / 2}px)`), width: w, height: cardH, opacity: o * prog(t, a + 0.45, 0.35, MEM), fontFamily: FONT }}>
          {/* ảnh viền trắng kiểu sticker */}
          <div style={{ position: "absolute", left: 0, top: 0, width: w, height: ih, borderRadius: 26, background: "#fff", padding: 7, boxShadow: `0 30px 60px rgba(0,0,0,0.6), 0 0 0 1px rgba(0,0,0,0.2), 0 0 40px ${accent}${hex2(0.25)}` }}>
            <div style={{ width: "100%", height: "100%", borderRadius: 20, overflow: "hidden", position: "relative" }}>
              <Img src={src} style={{ width: "100%", height: "100%", objectFit: "cover", transform: `scale(${1.18 - 0.1 * pop + 0.02 * (t - a)})` }} />
              <div style={{ position: "absolute", inset: 0, background: "linear-gradient(180deg, rgba(0,0,0,0) 55%, rgba(0,0,0,0.35) 100%)" }} />
            </div>
          </div>
          {/* tag nhãn nhỏ góc trên */}
          {kick > 0 ? (
            <div style={{ position: "absolute", left: 18, top: -18, height: 40, width: kW, borderRadius: 20, background: accent, color: "#062012", fontSize: kSize, fontWeight: 800, letterSpacing: "0.14em", display: "flex", alignItems: "center", justifyContent: "center", whiteSpace: "nowrap", boxShadow: `0 8px 20px rgba(0,0,0,0.4), 0 0 18px ${accent}88`, opacity: kick, transform: `translateX(${(1 - kick) * -18}px)` }}>{kicker}</div>
          ) : null}
          {/* tên dạng viên thuốc đè mép dưới ảnh */}
          {tag > 0 ? (
            <div style={{ position: "absolute", left: (w - nameW) / 2, top: ih - tagH / 2, height: tagH, width: nameW, borderRadius: tagH / 2, background: "linear-gradient(180deg, #16233a, #0a1222)", border: `2px solid ${accent}`, boxShadow: `0 14px 30px rgba(0,0,0,0.55), 0 0 22px ${accent}66`, display: "flex", alignItems: "center", justifyContent: "center", gap: 12, color: "#fff", fontSize: tName, fontWeight: 800, whiteSpace: "nowrap", opacity: tag, transform: `translateY(${(1 - tag) * 16}px)` }}>
              <div style={{ width: 12, height: 12, borderRadius: 6, background: accent, boxShadow: `0 0 10px ${accent}` }} />
              {title}
            </div>
          ) : null}
        </div>
      ) : null}
    </>
  );
};

/** Callout ẢNH THẬT cho một điểm (khung có đuôi chỉ đúng điểm, tên trong ảnh). Nhiều điểm hiện cùng lúc → dùng CumGhim (kit/ghim.tsx) để tự dàn chỗ */
export const PinPhoto: typeof PinPhotoCu = (q) => (MAU_VIDEO.cu ? <PinPhotoCu {...q} /> : <KhungAnh p={q.p} p0={q.p0} src={q.src} kicker={q.kicker} title={q.title} accent={q.accent} t={q.t} a={q.a} b={q.b} w={q.w ?? 400} minTop={q.minTop} />);
