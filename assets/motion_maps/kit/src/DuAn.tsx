import React from "react";
import { AbsoluteFill, Img, getStaticFiles, staticFile, useCurrentFrame } from "remotion";

/** file có trong public/ — ảnh / flycam chưa tải (khuôn mẫu, bộ cài không kèm ảnh báo chí) thì bỏ qua cảnh đó thay vì làm hỏng cả bản dựng */
const HAVE = new Set(getStaticFiles().map((f) => f.name));
import D from "./duan.json";
import TT from "./duan_t.json";
import { CamKey, H, Pt, W, camAt, makeProjector, measure, pathOf, subPath } from "./kit/geo";
import { MapStage, Plate, usePlateTextures } from "./kit/MapStage";
import { MapLabel } from "./kit/callout";
import { GlassPops, PinPhoto } from "./kit/popup";
import { BACK, FONT, INOUT, OUT, SAFE, fitSize, prog, textW, win } from "./lib";

// Demo "Palm River – Palm City": ranh KĐT dò theo mép bờ sông / đường trên ảnh vệ tinh Esri, vị trí công trường Palm River theo flycam 2026;
// lộ trình theo OpenStreetMap; không nói giá bán. Mỗi element chỉ hiện đúng lúc lời đọc nhắc tới.
const C = TT.cue as Record<string, number>;
type Cap = { s: number; e: number; text: string };
const CAPS = TT.caps as Cap[];
export const DUAN_SECONDS = TT.dur + 0.6;

const plates = D.plates as unknown as Plate[];
const PL = D.places as unknown as Record<string, Pt>;
const OUT_ = D.outline as unknown as Pt[];
const PRA = D.pr_area as unknown as Pt[];
const HW = D.hw as unknown as Pt[][];
type Route = { key: string; pts: Pt[] };
const ROUTES = D.routes as unknown as Route[];

/** màu chủ đạo của dự án (Palm City: xanh lá trong nhận diện chủ đầu tư) — thẻ, ranh, nhãn dùng chung màu này */
const BRAND = "#4ade80";
const TECH = "#2fd4ff";
const VIOLET = "#a78bfa";
const MINT = "#5eead4";
const ROAD = "#fbbf24";

const k = (t: number, p: string, d: number, pitch: number, bearing = 0): CamKey => ({ t, x: PL[p][0], y: PL[p][1], d, pitch, bearing });
const CAM: CamKey[] = [
  k(0, "c_near", 7000, 30, 0),
  k(C.rong - 0.2, "c_near", 6200, 34, 0),
  k(C.giaidoan, "c_near", 4600, 40, 6),
  k(C.keppel - 0.2, "c_near", 4400, 42, 10),
  k(C.pr - 0.2, "pr_site", 3400, 42, 10),
  k(C.pr19 + 0.4, "pr_site", 1450, 50, 14),
  k(C.tuvan, "pr_site", 1350, 52, 18),
  k(C.hatang - 0.2, "pr_site", 3600, 44, 12),
  k(C.nutgiao + 0.3, "c_mid", 12500, 36, 0),
  k(C.ga - 0.2, "c_mid", 12000, 38, -2),
  k(C.ga + 0.7, "c_ga", 13000, 36, -4),
  k(C.ga + 2.5, "c_ga", 13500, 34, -4),
  k(C.badat - 0.2, "c_mid", 13000, 36, -4),
  k(C.badat + 0.8, "badat", 6500, 42, 4),
  k(C.xq - 0.3, "badat", 6200, 44, 6),
  k(C.xq + 1.0, "c_city", 33000, 28, 0),
  k(C.theodoi, "c_city", 31000, 30, 0),
  k(TT.dur + 0.6, "c_city", 34000, 26, -4),
];

const GRAD: Record<string, string> = { gold: "linear-gradient(180deg, #fffbe6 0%, #ffe066 35%, #ffb300 70%, #ff7a00 100%)", red: "linear-gradient(180deg, #fff1f2 0%, #ff8fa3 35%, #ff3b5c 70%, #e0003c 100%)", teal: "linear-gradient(180deg, #f0fdfa 0%, #7ff5e0 35%, #22d3c5 70%, #0ea5a0 100%)", violet: "linear-gradient(180deg, #f5f3ff 0%, #c4b5fd 40%, #8b5cf6 100%)" };

/** chữ nhấn giữa màn hình: từng chữ bật lên, dòng nhấn đổi màu + vạch sáng */
const Punch: React.FC<{ t: number; a: number; b: number; lines: { text: string; accent?: string; size?: number }[]; y?: number }> = ({ t, a, b, lines, y = 1180 }) => {
  const o = win(t, a, b, 0.25, 0.35);
  if (o <= 0) return null;
  let wi = 0;
  return (
    <div style={{ position: "absolute", left: SAFE.l, width: SAFE.r - SAFE.l, top: y - 260, height: 520, opacity: o, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", fontFamily: FONT }}>
      {lines.map((L, li) => {
        const size = Math.min(L.size ?? 88, fitSize(L.text, SAFE.r - SAFE.l - 30, L.size ?? 88, "800"));
        const words = L.text.split(" ");
        return (
          <div key={li} style={{ position: "relative", display: "flex", gap: size * 0.26, marginTop: li ? 6 : 0 }}>
            {words.map((w, k) => {
              const p = prog(t, a + 0.07 * wi++, 0.45, BACK);
              return (
                <span key={k} style={{ position: "relative", fontSize: size, fontWeight: 800, lineHeight: 1.15, opacity: Math.min(1, p * 1.4), transform: `translateY(${(1 - p) * 40}px) scale(${0.85 + 0.15 * p})`, display: "inline-block", whiteSpace: "nowrap", paddingTop: size * 0.28, marginTop: -size * 0.28, paddingBottom: size * 0.2, marginBottom: -size * 0.14, ...(L.accent ? { backgroundImage: GRAD[L.accent], WebkitBackgroundClip: "text", backgroundClip: "text", color: "transparent", filter: "drop-shadow(0 0 1.5px rgba(0,0,0,0.9)) drop-shadow(0 8px 24px rgba(0,0,0,0.75))" } : { color: "#fff", textShadow: "0 4px 18px rgba(0,0,0,0.7)" }) }}>
                  {w}
                </span>
              );
            })}
          </div>
        );
      })}
    </div>
  );
};

/** chuyển cảnh: vệt sáng quét chéo + loé nhẹ */
const Sweep: React.FC<{ t: number; at: number }> = ({ t, at }) => {
  const p = (t - at + 0.35) / 0.8;
  if (p <= 0 || p >= 1) return null;
  const flash = Math.max(0, 1 - Math.abs(p - 0.45) / 0.25) * 0.35;
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      <AbsoluteFill style={{ background: `rgba(255,255,255,${flash})`, mixBlendMode: "screen" }} />
      <div style={{ position: "absolute", top: -400, left: -900 + p * 2900, width: 520, height: 2800, transform: "rotate(18deg)", background: "linear-gradient(90deg, rgba(255,255,255,0) 0%, rgba(255,236,180,0.35) 50%, rgba(255,255,255,0) 100%)", filter: "blur(10px)" }} />
    </AbsoluteFill>
  );
};


const Caption: React.FC<{ text: string; o: number }> = ({ text, o }) => {
  const size = 46;
  const words = text.split(" ");
  const full = textW(text, size, "700");
  // đánh dấu từ khoá (khớp cụm) — mỗi cụm một mã để không xuống hàng giữa cụm
  const low = words.map((w) => w.toLowerCase().replace(/[.,?!:;]/g, ""));
  const hit = new Array(words.length).fill(false);
  const span = new Array(words.length).fill(-1);
  for (let i = 0; i < words.length; i++)
    for (const k of KEYS) {
      const kw = k.split(" ");
      if (kw.every((x, j) => low[i + j] === x)) for (let j = 0; j < kw.length; j++) { hit[i + j] = true; span[i + j] = i; }
    }
  let lines = [words];
  if (full > SAFE.r - SAFE.l - 40) {
    let best = 1, bd = 1e9;
    for (let i = 1; i < words.length; i++) {
      const top = textW(words.slice(0, i).join(" "), size, "700");
      const bot = textW(words.slice(i).join(" "), size, "700");
      let d = Math.abs(top - bot) + (bot > top ? 40 : 0);
      if (span[i] >= 0 && span[i] === span[i - 1]) d += 5000; // không cắt ngang cụm từ khoá
      if (/[,.:;?!]$/.test(words[i - 1])) d -= 120; // ưu tiên ngắt sau dấu câu
      if (words.length - i < 3 || i < 3) d += 800; // không để dòng 1–2 chữ
      if (d < bd) { bd = d; best = i; }
    }
    lines = [words.slice(0, best), words.slice(best)];
  }
  const fs = Math.min(size, ...lines.map((l) => fitSize(l.join(" "), SAFE.r - SAFE.l - 20, size, "700")));
  let gi = 0;
  return (
    <div style={{ position: "absolute", left: SAFE.l, width: SAFE.r - SAFE.l, top: SAFE.b - 175, height: 170, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", opacity: o, fontFamily: FONT, fontWeight: 700, fontSize: fs, lineHeight: 1.28, color: "#fff", textShadow: "0 3px 14px rgba(0,0,0,0.9)" }}>
      {lines.map((l, li) => (
        <div key={li} style={{ whiteSpace: "nowrap" }}>
          {l.map((w, k) => {
            const h = hit[gi++];
            return (
              <span key={k} style={{ color: h ? "#fcd34d" : "#fff" }}>
                {w}
                {k < l.length - 1 ? " " : ""}
              </span>
            );
          })}
        </div>
      ))}
    </div>
  );
};


/** tiêu đề chủ đề kiểu biên tập: chữ mảnh nghiêng + chữ đậm to gradient dọc + dòng phụ giãn cách (căn trái) */
const TopicTitle: React.FC<{ t: number; a: number; b: number; script: string; big: string; sub: string; grad: string; accent: string }> = ({ t, a, b, script, big, sub, grad, accent }) => {
  const o = win(t, a, b, 0.3, 0.4);
  if (o <= 0) return null;
  const sW = textW(script, 44, "500") + 18;
  const bs = Math.min(108, fitSize(big, (SAFE.r - SAFE.l - 30 - sW) * 0.9, 108, "800"));
  const p1 = prog(t, a, 0.5, OUT);
  const p2 = prog(t, a + 0.12, 0.6, BACK);
  const p3 = prog(t, a + 0.3, 0.6, OUT);
  return (
    <div style={{ position: "absolute", left: SAFE.l + 6, top: SAFE.t + 40, width: SAFE.r - SAFE.l, opacity: o, fontFamily: FONT }}>
      <div style={{ display: "flex", alignItems: "baseline", gap: 18 }}>
        <span style={{ fontSize: 44, fontWeight: 500, fontStyle: "italic", color: "rgba(255,255,255,0.92)", whiteSpace: "nowrap", transform: `translateX(${(1 - p1) * -30}px)`, opacity: p1, textShadow: "0 3px 14px rgba(0,0,0,0.8)" }}>{script}</span>
        <span style={{ fontSize: bs, fontWeight: 800, lineHeight: 1.0, paddingTop: bs * 0.3, marginTop: -bs * 0.3, marginBottom: -bs * 0.22, whiteSpace: "nowrap", display: "inline-block", transform: `scale(${0.7 + 0.3 * p2})`, transformOrigin: "0% 80%", opacity: Math.min(1, p2 * 1.5), backgroundImage: GRAD[grad], WebkitBackgroundClip: "text", backgroundClip: "text", color: "transparent", filter: "drop-shadow(0 0 1.5px rgba(0,0,0,0.9)) drop-shadow(0 8px 24px rgba(0,0,0,0.7))", paddingBottom: bs * 0.24 }}>{big}</span>
      </div>
      <div style={{ display: "flex", alignItems: "center", gap: 14, marginTop: 6, clipPath: `inset(-10px ${(1 - p3) * 100}% -10px 0)` }}>
        <div style={{ width: 46, height: 4, borderRadius: 2, background: accent }} />
        <span style={{ fontSize: 26, fontWeight: 800, letterSpacing: "0.16em", color: "#fff", whiteSpace: "nowrap", textShadow: "0 3px 12px rgba(0,0,0,0.85)" }}>{sub}</span>
      </div>
    </div>
  );
};

/** cảnh quay thật toàn khung (chuỗi ảnh), mờ vào/ra, đẩy nhẹ */
const Footage: React.FC<{ t: number; a: number; b: number; src: string; n: number; credit: string }> = ({ t, a, b, src, n, credit }) => {
  const o = win(t, a, b, 0.35, 0.4);
  if (o <= 0 || !HAVE.has(`${src}/0001.jpg`)) return null;
  const u = (t - a) / (b - a);
  const i = Math.max(1, Math.min(n, Math.floor((t - a) * 30) + 1));
  return (
    <AbsoluteFill style={{ opacity: o }}>
      <AbsoluteFill style={{ transform: `scale(${1.04 + 0.05 * u})` }}>
        <Img src={staticFile(`${src}/${String(i).padStart(4, "0")}.jpg`)} style={{ width: W, height: H, objectFit: "cover" }} />
      </AbsoluteFill>
      <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(4,7,18,0.75) 0%, rgba(4,7,18,0) 26%, rgba(4,7,18,0) 58%, rgba(4,7,18,0.88) 82%, rgba(4,7,18,0.95) 100%)" }} />
      <div style={{ position: "absolute", right: W - SAFE.r, top: SAFE.t + 4, fontFamily: FONT, fontWeight: 700, fontSize: 18, letterSpacing: "0.14em", color: "rgba(255,255,255,0.8)", textShadow: "0 2px 8px rgba(0,0,0,0.9)" }}>{credit}</div>
    </AbsoluteFill>
  );
};

/** ===== thẻ thông tin: một khe duy nhất dưới tiêu đề, TO, hiện từng cái một ===== */
/** ===== nền motion graphic: xanh tím than, lưới mảnh, quầng sáng nhấn ===== */
const MgBg: React.FC<{ o: number; accent: string }> = ({ o, accent }) =>
  o <= 0 ? null : (
    <AbsoluteFill style={{ opacity: o, background: `radial-gradient(ellipse 75% 40% at 50% 42%, ${accent}2e 0%, rgba(0,0,0,0) 70%), radial-gradient(ellipse 90% 50% at 50% 105%, #24135a 0%, rgba(0,0,0,0) 70%), linear-gradient(180deg, #0c1430 0%, #070c1d 100%)` }}>
      <AbsoluteFill style={{ backgroundImage: "linear-gradient(rgba(255,255,255,0.04) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.04) 1px, transparent 1px)", backgroundSize: "60px 60px", maskImage: "radial-gradient(ellipse 80% 60% at 50% 45%, #000 30%, transparent 85%)", WebkitMaskImage: "radial-gradient(ellipse 80% 60% at 50% 45%, #000 30%, transparent 85%)" }} />
    </AbsoluteFill>
  );

const Kicker: React.FC<{ text: string; o: number; y: number; accent: string }> = ({ text, o, y, accent }) =>
  o <= 0 ? null : (
    <div style={{ position: "absolute", left: 0, width: W, top: y, display: "flex", justifyContent: "center", opacity: o }}>
      <div style={{ padding: "12px 30px", borderRadius: 40, border: `2px solid ${accent}`, background: `${accent}1f`, fontFamily: FONT, fontWeight: 800, fontSize: 30, letterSpacing: "0.2em", color: "#fff", boxShadow: `0 0 24px ${accent}55` }}>{text}</div>
    </div>
  );
const BigText: React.FC<{ text: string; o: number; s: number; y: number; size: number; grad?: string; color?: string; sub?: string }> = ({ text, o, s, y, size, grad, color = "#fff", sub }) => {
  if (o <= 0) return null;
  const fs = fitSize(text, SAFE.r - SAFE.l - 120, size, "800");
  return (
    <div style={{ position: "absolute", left: 0, width: W, top: y, textAlign: "center", fontFamily: FONT, opacity: o, transform: `translateY(${(1 - s) * 40}px) scale(${0.85 + 0.15 * s})` }}>
      <div style={{ fontSize: fs, fontWeight: 800, lineHeight: 1.1, paddingTop: fs * 0.2, ...(grad ? { backgroundImage: GRAD[grad], WebkitBackgroundClip: "text", backgroundClip: "text", color: "transparent" } : { color }) }}>{text}</div>
      {sub ? <div style={{ marginTop: 10, fontSize: 32, fontWeight: 700, letterSpacing: "0.16em", color: "rgba(255,255,255,0.75)" }}>{sub}</div> : null}
    </div>
  );
};

/** cảnh MG: thương vụ Keppel */
const DealScene: React.FC<{ t: number; a: number; b: number }> = ({ t, a, b }) => {
  const o = win(t, a, b, 0.4, 0.4);
  if (o <= 0) return null;
  const p3 = C.huongviet - 1.72;                                    // "Dự án chuyển sang…"
  const o1 = win(t, a, p3 + 0.1, 0.3, 0.35);
  const ring = prog(t, C.thoai + 0.3, 1.1, INOUT);
  const R = 150, L = 2 * Math.PI * R;
  const n = Math.round(2612 * prog(t, C.gia + 0.4, 1.3, OUT));
  const o3 = win(t, p3, b, 0.35, 0.3);
  const arr = prog(t, p3 + 0.5, 0.8, INOUT);
  const box = (y: number, k: string, name: string, col: string, at: number) => {
    const q = prog(t, at, 0.55, BACK);
    return (
      <div style={{ position: "absolute", left: 140, width: 800, top: y, height: 170, opacity: Math.min(1, q * 1.5), transform: `scale(${0.85 + 0.15 * q})`, borderRadius: 32, border: `2px solid ${col}`, background: `${col}1a`, boxShadow: `0 0 36px ${col}44`, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", fontFamily: FONT }}>
        <div style={{ fontSize: 26, fontWeight: 800, letterSpacing: "0.2em", color: col }}>{k}</div>
        <div style={{ fontSize: 70, fontWeight: 800, color: "#fff" }}>{name}</div>
      </div>
    );
  };
  return (
    <AbsoluteFill style={{ opacity: o }}>
      <MgBg o={1} accent={BRAND} />
      <Kicker text="THÁNG 4 · 2025" o={o1 * prog(t, a + 0.1, 0.4)} y={300} accent={BRAND} />
      <AbsoluteFill style={{ opacity: o1 }}>
        <BigText text="Keppel" sub="TẬP ĐOÀN SINGAPORE" o={prog(t, C.thoai - 1.9, 0.4)} s={prog(t, C.thoai - 1.9, 0.6, BACK)} y={385} size={120} />
        {t > C.thoai - 0.1 ? (
          <div style={{ position: "absolute", left: W / 2 - 190, top: 600, width: 380, height: 380, opacity: prog(t, C.thoai - 0.1, 0.35), transform: `scale(${0.8 + 0.2 * prog(t, C.thoai - 0.1, 0.5, BACK)})` }}>
            <svg width={380} height={380}>
              <circle cx={190} cy={190} r={R} fill="none" stroke="rgba(255,255,255,0.12)" strokeWidth={44} />
              <circle cx={190} cy={190} r={R} fill="none" stroke={BRAND} strokeWidth={44} strokeLinecap="round" strokeDasharray={`${L * 0.42 * ring} ${L}`} transform="rotate(-90 190 190)" style={{ filter: `drop-shadow(0 0 14px ${BRAND})` }} />
            </svg>
            <div style={{ position: "absolute", inset: 0, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", fontFamily: FONT }}>
              <div style={{ fontSize: 104, fontWeight: 800, color: "#fff", lineHeight: 1 }}>{Math.round(42 * ring)}%</div>
              <div style={{ fontSize: 26, fontWeight: 700, color: "rgba(255,255,255,0.7)", marginTop: 8 }}>thoái toàn bộ</div>
            </div>
          </div>
        ) : null}
        <BigText text={`≈ ${n.toLocaleString("vi-VN")} tỷ đồng`} sub="GIÁ TRỊ THƯƠNG VỤ" o={prog(t, C.gia + 0.3, 0.4)} s={prog(t, C.gia + 0.3, 0.6, BACK)} y={1010} size={92} grad="gold" />
      </AbsoluteFill>
      <AbsoluteFill style={{ opacity: o3 }}>
        <Kicker text="NHÓM PHÁT TRIỂN MỚI" o={1} y={300} accent={BRAND} />
        {box(450, "CHỦ ĐẦU TƯ", "Nam Rạch Chiếc", "rgba(255,255,255,0.75)", p3 + 0.1)}
        <svg width={W} height={200} style={{ position: "absolute", left: 0, top: 640 }}>
          <line x1={540} y1={10} x2={540} y2={10 + 150 * arr} stroke={BRAND} strokeWidth={8} strokeLinecap="round" />
          {arr > 0.95 ? <path d="M510 140 L540 180 L570 140" fill="none" stroke={BRAND} strokeWidth={8} strokeLinecap="round" strokeLinejoin="round" /> : null}
        </svg>
        {box(850, "PHÁT TRIỂN", "Hướng Việt", BRAND, C.huongviet - 0.1)}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

/** cảnh MG: thông số Palm River — 4 tháp × 36 tầng → khởi công → diện tích căn */
const SpecScene: React.FC<{ t: number; a: number; b: number }> = ({ t, a, b }) => {
  const o = win(t, a, b, 0.4, 0.4);
  if (o <= 0) return null;
  const o1 = win(t, a, C.kc + 0.05, 0.3, 0.3), o2 = win(t, C.kc, C.canho + 0.05, 0.3, 0.3), o3 = win(t, C.canho, b, 0.3, 0.3);
  const floors = Math.round(36 * prog(t, C.thap + 0.75, 0.9, OUT));
  const wave = prog(t, C.thap + 1.4, 0.8, INOUT);
  const day = prog(t, C.kc + 0.2, 0.55, BACK);
  const sq = prog(t, C.canho + 0.6, 0.7, BACK), sq2 = prog(t, C.canho + 1.5, 0.8, BACK);
  return (
    <AbsoluteFill style={{ opacity: o }}>
      <MgBg o={1} accent={TECH} />
      <AbsoluteFill style={{ opacity: o1 }}>
        <Kicker text="PHÂN KHU PALM RIVER" o={1} y={300} accent={TECH} />
        <svg width={W} height={760} style={{ position: "absolute", left: 0, top: 420 }}>
          {[0, 1, 2, 3].map((i) => {
            const g = prog(t, C.thap + 0.2 + i * 0.12, 0.7, OUT);
            const x = 150 + i * 205, hh = 520 * g;
            return (
              <g key={i}>
                <rect x={x} y={600 - hh} width={150} height={hh} rx={10} fill="url(#tw)" stroke={TECH} strokeWidth={3} />
                {Array.from({ length: 12 }, (_, k) => 600 - (k + 1) * 43).filter((y) => y > 600 - hh + 8).map((y) => <line key={y} x1={x + 14} x2={x + 136} y1={y} y2={y} stroke="rgba(190,240,255,0.35)" strokeWidth={2} />)}
              </g>
            );
          })}
          <defs><linearGradient id="tw" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#7df3ff" stopOpacity={0.55} /><stop offset="1" stopColor="#0ea5e9" stopOpacity={0.15} /></linearGradient></defs>
          <path d={`M100 640 ${Array.from({ length: 9 }, (_, k) => `Q ${150 + k * 100} ${k % 2 ? 660 : 620} ${200 + k * 100} 640`).join(" ")}`} fill="none" stroke={MINT} strokeWidth={6} strokeLinecap="round" pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - wave} />
          <text x={540} y={715} textAnchor="middle" fontFamily={FONT} fontWeight={800} fontSize={30} letterSpacing="0.2em" fill={MINT} opacity={wave}>VEN SÔNG</text>
        </svg>
        <BigText text={`4 tháp × ${floors} tầng`} o={prog(t, C.thap, 0.35)} s={prog(t, C.thap, 0.6, BACK)} y={1130} size={84} grad="teal" />
      </AbsoluteFill>
      <AbsoluteFill style={{ opacity: o2 }}>
        <Kicker text="KHỞI CÔNG" o={1} y={300} accent={TECH} />
        <div style={{ position: "absolute", left: W / 2 - 230, top: 470, width: 460, height: 520, borderRadius: 40, overflow: "hidden", background: "rgba(10,22,44,0.9)", border: `2px solid ${TECH}`, boxShadow: `0 0 50px ${TECH}44`, transform: `scale(${0.8 + 0.2 * day})`, opacity: Math.min(1, day * 1.5), fontFamily: FONT, textAlign: "center" }}>
          <div style={{ height: 120, background: `linear-gradient(180deg, ${TECH}, #0ea5e9)`, display: "flex", alignItems: "center", justifyContent: "center", fontSize: 44, fontWeight: 800, color: "#04121f", letterSpacing: "0.12em" }}>THÁNG 6</div>
          <div style={{ fontSize: 250, fontWeight: 800, color: "#fff", lineHeight: 1.25 }}>16</div>
          <div style={{ fontSize: 46, fontWeight: 800, color: TECH, letterSpacing: "0.2em" }}>2026</div>
        </div>
      </AbsoluteFill>
      <AbsoluteFill style={{ opacity: o3 }}>
        <Kicker text="DIỆN TÍCH CĂN HỘ" o={1} y={300} accent={TECH} />
        <div style={{ position: "absolute", left: 225, top: 830 - 150, width: 150, height: 150, borderRadius: 16, border: `3px solid ${TECH}`, background: `${TECH}22`, transform: `scale(${sq})`, transformOrigin: "bottom left", display: "flex", alignItems: "center", justifyContent: "center", fontFamily: FONT, fontSize: 40, fontWeight: 800, color: "#fff" }}>35</div>
        <div style={{ position: "absolute", left: 415, top: 830 - 440, width: 440, height: 440, borderRadius: 24, border: `3px solid ${BRAND}`, background: `${BRAND}1c`, transform: `scale(${sq2})`, transformOrigin: "bottom left", display: "flex", alignItems: "center", justifyContent: "center", fontFamily: FONT, fontSize: 96, fontWeight: 800, color: "#fff" }}>300+</div>
        <BigText text="Từ ~35 đến hơn 300 m²" o={prog(t, C.canho + 0.4, 0.35)} s={prog(t, C.canho + 0.4, 0.6, BACK)} y={930} size={68} grad="gold" />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

/** cảnh MG: đội tư vấn quốc tế */
const TeamScene: React.FC<{ t: number; a: number; b: number }> = ({ t, a, b }) => {
  const o = win(t, a, b, 0.4, 0.4);
  if (o <= 0) return null;
  const rows: [string, string, string, number, string][] = [["DPA", "Kiến trúc", "SINGAPORE", C.tuvan + 1.2, TECH], ["Dark Horse", "Nội thất", "ÚC", C.darkhorse, MINT], ["LJ-Group", "Cảnh quan", "BRAZIL", C.lj, BRAND]];
  return (
    <AbsoluteFill style={{ opacity: o }}>
      <MgBg o={1} accent={VIOLET} />
      <Kicker text="ĐỘI TƯ VẤN QUỐC TẾ" o={prog(t, a + 0.1, 0.4)} y={300} accent={VIOLET} />
      {rows.map(([nm, role, ct, at, col], i) => {
        const q = prog(t, at, 0.6, BACK);
        return (
          <div key={nm} style={{ position: "absolute", left: SAFE.l + 20, width: SAFE.r - SAFE.l - 40, top: 460 + i * 250, height: 190, opacity: Math.min(1, q * 1.5), transform: `translateX(${(1 - q) * 80}px)`, borderRadius: 34, background: `linear-gradient(90deg, ${col}26, rgba(10,16,34,0.9) 60%)`, border: `2px solid ${col}88`, boxShadow: `0 0 30px ${col}33`, display: "flex", alignItems: "center", padding: "0 40px", fontFamily: FONT }}>
            <div style={{ flex: 1 }}>
              <div style={{ fontSize: 70, fontWeight: 800, color: "#fff", lineHeight: 1.1 }}>{nm}</div>
              <div style={{ fontSize: 32, fontWeight: 700, color: "rgba(255,255,255,0.72)" }}>{role}</div>
            </div>
            <div style={{ padding: "12px 24px", borderRadius: 20, background: col, color: "#06101e", fontSize: 32, fontWeight: 800, letterSpacing: "0.12em" }}>{ct}</div>
          </div>
        );
      })}
    </AbsoluteFill>
  );
};

const KEYS = ["palm city", "palm river", "palm heights", "palm residence", "keppel", "30,2 héc-ta", "1,9 héc-ta", "2.612 tỷ đồng", "42%", "hướng việt", "36 tầng", "cao tốc tp.hcm – long thành – dầu giây",
  "3.400 tỷ đồng", "nút giao an phú", "ga an phú", "metro số 1", "124 tỷ đồng", "cầu bà dạt 2", "thủ thiêm", "the global city", "tiến độ", "phần móng", "16 tháng 6 năm 2026", "quý 4 năm 2027"];

/** các đoạn: bản đồ (vị trí) xen motion graphic (thông tin không cần bản đồ) */
export const SEG = {
  deal: [C.keppel - 0.2, C.pr - 0.15],
  spec: [C.thap - 0.1, C.tuvan - 0.1],
  team: [C.tuvan - 0.1, C.hatang - 0.15],
  end: [C.ket - 0.1, TT.dur + 1],
};

export const DuAn: React.FC = () => {
  const t = useCurrentFrame() / 30;
  const textures = usePlateTextures(plates);
  const cam = camAt(CAM, t);
  const pj = makeProjector(cam);
  const P = (q: Pt) => pj(q[0], q[1]);

  const route = (key: string) => ROUTES.find((r) => r.key === key)!.pts;
  /** tuyến dạng MẶT ĐƯỜNG theo hình học OSM (không phải 1 nét thẳng): bề rộng theo mét thật, tối thiểu đủ thấy làn */
  const road = (pts: Pt[], p: number, col: string, meters = 24, minPx = 18) => {
    if (p <= 0 || pts.length < 2) return null;
    const M = measure(pts);
    const sp = subPath(pts, M, 0, M[M.length - 1] * p, 400).map(P);
    const d = pathOf(sp);
    const m = pts[Math.floor(pts.length / 2)], a1 = P(m), a2 = P([m[0] + meters, m[1]]);
    const w = Math.max(minPx, a1 && a2 ? Math.hypot(a2[0] - a1[0], a2[1] - a1[1]) : minPx);
    const flow = -(t * 60) % 1000;
    return (
      <>
        <path d={d} fill="none" stroke={col} strokeWidth={w + 26} opacity={0.28} filter="url(#b8)" strokeLinecap="round" strokeLinejoin="round" />
        <path d={d} fill="none" stroke={col} strokeWidth={w + 6} strokeLinecap="round" strokeLinejoin="round" />
        <path d={d} fill="none" stroke="#e8eef7" strokeWidth={w + 2} strokeLinecap="round" strokeLinejoin="round" />
        <path d={d} fill="none" stroke="#1b2233" strokeWidth={w - 3} strokeLinecap="round" strokeLinejoin="round" />
        <path d={d} fill="none" stroke="#f8fafc" strokeWidth={Math.max(1.5, w * 0.07)} strokeDasharray={`${w * 0.9} ${w * 0.8}`} opacity={0.85} />
        <path d={d} fill="none" stroke={col} strokeWidth={Math.max(3, w * 0.28)} strokeLinecap="round" strokeDasharray={`${w * 0.5} ${w * 3.2}`} strokeDashoffset={flow} opacity={0.95} />
      </>
    );
  };
  const cap = CAPS.find((c, i) => t >= c.s - 0.05 && t < (CAPS[i + 1]?.s ?? c.e + 0.6) - 0.05);
  /** callout có ảnh thật + đường chỉ về đúng điểm (kiểu đã duyệt ở các demo trước) */
  const photo = (q: Pt, key: string, kicker: string, name: string, a: number, b: number, accent = BRAND) => {
    const p = HAVE.has(`duan/img/${key}.jpg`) ? P(q) : null;
    return p ? <PinPhoto key={key + a} p={p} src={staticFile(`duan/img/${key}.jpg`)} title={name} kicker={kicker} accent={accent} t={t} a={a} b={b} /> : null;
  };
  const pill = (q: Pt, text: string, a: number, b: number, color: string, size = 26) => {
    const p = P(q);
    return p ? <MapLabel p={p} text={text} accent={color} size={size} o={win(t, a, b, 0.3, 0.4)} /> : null;
  };

  // các đoạn bản đồ có thẻ thông tin → nền bản đồ mất màu, mờ nhẹ
  const mapFx = Math.max(win(t, C.rong - 0.2, C.keppel, 0.5, 0.3), win(t, C.pr19 - 0.2, C.thap, 0.5, 0.3), win(t, C.nutgiao - 0.3, C.theodoi, 0.5, 0.3));
  const pcO = win(t, C.rong - 0.3, TT.dur + 1, 0.4, 0.5);
  const pcP = prog(t, C.rong, 1.6, INOUT);
  const pcDim = 1 - 0.6 * win(t, C.pr - 0.2, C.hatang, 0.5, 0.6);
  const fillO = win(t, C.khuc, C.keppel, 0.4, 0.5) + 0.5 * win(t, C.hatang, TT.dur + 1, 0.4, 0.5);
  const hwO = win(t, C.caotoc - 0.2, C.keppel, 0.3, 0.4);
  const hwP = prog(t, C.caotoc, 1.2, INOUT);
  const praO = win(t, C.pr19 - 0.3, TT.dur + 1, 0.3, 0.5);
  const praP = prog(t, C.pr19 - 0.2, 1.4, INOUT);
  const ngO = win(t, C.nutgiao - 0.2, C.ga - 0.1, 0.3, 0.4);
  const gaP = prog(t, C.ga, 1.6, INOUT);
  const gaO = win(t, C.ga - 0.1, C.badat + 0.3, 0.3, 0.4);
  const ttP = prog(t, C.tt - 0.2, 1.8, INOUT);
  const gcP = prog(t, C.gc - 0.2, 1.2, INOUT);
  const xqO = win(t, C.xq - 0.1, C.theodoi, 0.3, 0.4);

  return (
    <AbsoluteFill style={{ background: "#060a14" }}>
      <AbsoluteFill>
        {textures ? <AbsoluteFill style={{ filter: `saturate(${0.85 - 0.4 * mapFx}) brightness(${1.02 - 0.16 * mapFx}) contrast(${1.08 + 0.04 * mapFx})` }}><MapStage cam={cam} plates={plates} textures={textures} tint="#c6cdd9" /></AbsoluteFill> : null}
        <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(4,7,18,0.92) 0%, rgba(4,7,18,0.35) 24%, rgba(4,7,18,0) 36%, rgba(4,7,18,0) 62%, rgba(4,7,18,0.85) 100%)" }} />
        <AbsoluteFill style={{ background: "radial-gradient(ellipse 80% 60% at 50% 48%, rgba(0,0,0,0) 45%, rgba(2,4,12,0.6) 100%)" }} />
        <svg width={W} height={H} style={{ position: "absolute", inset: 0 }}>
          <defs>
            <filter id="b8" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="8" /></filter>
            <linearGradient id="gP" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#86efac" stopOpacity={0.3} /><stop offset="1" stopColor="#16a34a" stopOpacity={0.08} /></linearGradient>
            <linearGradient id="gR" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#7df3ff" stopOpacity={0.42} /><stop offset="1" stopColor="#0ea5e9" stopOpacity={0.14} /></linearGradient>
          </defs>
          {/* cao tốc TP.HCM – Long Thành – Dầu Giây (OSM) */}
          {hwO > 0 ? <g opacity={hwO}>{HW.map((w, i) => <g key={i}>{road(w, hwP, ROAD, 16, 14)}</g>)}</g> : null}
          {/* ranh KĐT Palm City (dò sát mép bờ sông / mép đường) */}
          {pcO > 0 ? (
            <g opacity={pcO * pcDim}>
              <path d={pathOf(OUT_.map(P), true)} fill="url(#gP)" opacity={Math.min(1, fillO)} />
              <path d={pathOf(OUT_.map(P), true)} fill="none" stroke={BRAND} strokeWidth={26} opacity={0.55 * pcP} filter="url(#b8)" />
              <path d={pathOf(OUT_.map(P), true)} pathLength={1} fill="none" stroke="#dcfce7" strokeWidth={7} strokeLinejoin="round" strokeDasharray="1 1" strokeDashoffset={1 - pcP} />
            </g>
          ) : null}
          {/* phân khu Palm River ~1,9 ha (dò phía trong mép 3 đường nội khu) */}
          {praO > 0 ? (
            <g opacity={praO}>
              <path d={pathOf(PRA.map(P), true)} fill="url(#gR)" opacity={prog(t, C.pr19 + 0.6, 0.8)} />
              <path d={pathOf(PRA.map(P), true)} fill="none" stroke={TECH} strokeWidth={14} opacity={0.5 * praP} filter="url(#b8)" />
              <path d={pathOf(PRA.map(P), true)} pathLength={1} fill="none" stroke="#e6fbff" strokeWidth={5} strokeLinejoin="round" strokeDasharray="1 1" strokeDashoffset={1 - praP} />
            </g>
          ) : null}
          {gaO > 0 ? <g opacity={gaO}>{road(route("metro"), gaP, ROAD, 22, 16)}</g> : null}
          {xqO > 0 ? <g opacity={xqO}>{road(route("tt"), ttP, ROAD, 40, 14)}{road(route("gc"), gcP, ROAD, 30, 14)}</g> : null}
          {ngO > 0 ? (() => {
            const p = P(PL.nutgiao);
            return p ? <circle cx={p[0]} cy={p[1]} r={70} fill={`${BRAND}22`} stroke={BRAND} strokeWidth={6} strokeDasharray="14 10" opacity={ngO} /> : null;
          })() : null}
        </svg>
        {photo(PL.heights, "heights", "ĐÃ BÀN GIAO · CĂN HỘ", "Palm Heights", C.giaidoan + 3.4, C.keppel - 0.2)}
        {photo(PL.residence, "residence", "ĐÃ CÓ CƯ DÂN · NHÀ PHỐ", "Palm Residence", C.giaidoan + 0.8, C.giaidoan + 3.3)}
        {pill(PL.pr_site, "PALM RIVER", C.pr19 + 0.6, C.badat, TECH, 28)}
        {photo(PL.nutgiao, "ng", "HẦM CHUI HC1-02 · 2/2/2026", "Nút giao An Phú", C.nutgiao + 0.2, C.ga - 0.15)}
        {photo(PL.ga_anphu, "ga", "METRO SỐ 1 · BẾN THÀNH – SUỐI TIÊN", "Ga An Phú", C.ga + 1.0, C.badat - 0.1)}
        {photo(PL.badat, "bd", "ĐỘNG THỔ 31/10/2026", "Cầu Bà Dạt 2", C.badat + 0.5, C.xq - 0.15)}
        {photo(PL.thuthiem, "tt", "TRUNG TÂM MỚI CỦA TP.HCM", "Thủ Thiêm", C.tt + 0.4, C.the + 0.6)}
        {pill(PL.thuthiem, "THỦ THIÊM", C.the + 0.6, C.theodoi, MINT, 26)}
        {photo(PL.gc, "gc", "MASTERISE HOMES", "The Global City", C.gc - 0.7, C.theodoi + 0.3)}
      </AbsoluteFill>

      <Footage t={t} a={0} b={C.rong + 0.1} src="duan/v_open" n={138} credit="FLYCAM 2026 · CAN REVIEW POV" />
      <Footage t={t} a={C.theodoi - 0.2} b={C.ket + 0.1} src="duan/v_site" n={150} credit="FLYCAM 2026 · CAN REVIEW POV" />

      {/* tiêu đề + MỘT khe thẻ cho từng đoạn bản đồ */}
      <TopicTitle t={t} a={C.rong - 0.2} b={C.keppel - 0.2} script="Khu đô thị" big="PALM CITY" sub="KHU ĐÔNG TP.HCM" grad="gold" accent={BRAND} />
      <GlassPops t={t} b={C.keppel - 0.25} accent={BRAND} items={[{ a: C.rong, icon: "city", text: "Rộng ~30,2 ha" }, { a: C.khuc, icon: "canal", text: "Trong khúc quanh dòng sông" }, { a: C.caotoc, icon: "road", text: "Sát cao tốc TP.HCM – Long Thành – Dầu Giây" }, { a: C.giaidoan + 2.0, icon: "home", text: "Giai đoạn trước đã có cư dân" }]} />
      <TopicTitle t={t} a={C.pr - 0.1} b={C.thap - 0.15} script="Phân khu" big="PALM RIVER" sub="GIAI ĐOẠN MỚI" grad="teal" accent={TECH} />
      <GlassPops t={t} b={C.thap - 0.15} accent={BRAND} items={[{ a: C.pr19, icon: "city", text: "Rộng ~1,9 ha" }]} />
      <TopicTitle t={t} a={C.hatang - 0.1} b={C.xq - 0.2} script="Kết nối" big="HẠ TẦNG" sub="NÚT GIAO · METRO · CẦU MỚI" grad="gold" accent={BRAND} />
      <GlassPops t={t} b={C.xq - 0.25} accent={BRAND} items={[{ a: C.nutgiao, icon: "road", kicker: "NÚT GIAO AN PHÚ", text: "Vốn hơn 3.400 tỷ đồng" }, { a: C.ham, icon: "tunnel", kicker: "NÚT GIAO AN PHÚ", text: "Hầm chui cuối thông xe 2/2/2026" }, { a: C.nhanh, icon: "calendar", kicker: "NÚT GIAO AN PHÚ", text: "Nhánh còn lại đang thi công" }, { a: C.ga, icon: "train", kicker: "METRO SỐ 1", text: "Ga An Phú cách hơn 2 km" }, { a: C.badat + 0.4, icon: "bridge", kicker: "CẦU BÀ DẠT 2", text: "Vốn ~124 tỷ, vừa động thổ" }, { a: C.badat + 3.6, icon: "calendar", kicker: "CẦU BÀ DẠT 2", text: "Dự kiến xong quý 4/2027" }]} />
      <TopicTitle t={t} a={C.xq - 0.2} b={C.theodoi - 0.2} script="Xung quanh" big="KHU ĐÔNG" sub="THỦ THIÊM · THE GLOBAL CITY" grad="teal" accent={MINT} />
      <GlassPops t={t} b={C.theodoi - 0.25} accent={BRAND} items={[{ a: C.tt + 0.4, icon: "globe", kicker: "THỦ THIÊM", text: "Trung tâm tài chính quốc tế" }, { a: C.the, icon: "flag", kicker: "ĐANG QUY HOẠCH", text: "Khu liên hợp thể thao Rạch Chiếc" }, { a: C.gc, icon: "city", kicker: "LÂN CẬN", text: "Khu đô thị The Global City" }]} />
      <TopicTitle t={t} a={C.theodoi - 0.1} b={C.ket - 0.1} script="Cần theo dõi" big="TIẾN ĐỘ" sub="FLYCAM CÔNG TRƯỜNG PALM RIVER" grad="gold" accent={BRAND} />
      <GlassPops t={t} b={C.ket - 0.15} accent={BRAND} items={[{ a: C.hd, icon: "flag", kicker: "PALM RIVER", text: "Ký HĐMB khi xong phần móng" }, { a: C.ng, icon: "road", kicker: "NÚT GIAO AN PHÚ", text: "Cần xong nhánh cuối cùng" }]} />

      {(() => {
        const o = win(t, C.rong + 0.8, C.keppel - 0.3, 0.4, 0.4);
        return o > 0 ? <div style={{ position: "absolute", left: SAFE.l, width: SAFE.r - SAFE.l, top: SAFE.b - 225, textAlign: "center", fontFamily: FONT, fontWeight: 700, fontSize: 20, letterSpacing: "0.12em", color: "rgba(210,255,225,0.85)", opacity: o, textShadow: "0 2px 10px rgba(0,0,0,0.9)" }}>— RANH DÒ THEO MÉP BỜ SÔNG &amp; ĐƯỜNG TRÊN ẢNH VỆ TINH —</div> : null;
      })()}

      {/* motion graphic toàn màn cho thông tin không cần bản đồ */}
      <DealScene t={t} a={SEG.deal[0]} b={SEG.deal[1]} />
      <SpecScene t={t} a={SEG.spec[0]} b={SEG.spec[1]} />
      <TeamScene t={t} a={SEG.team[0]} b={SEG.team[1]} />
      {(() => {
        const o = win(t, SEG.end[0], SEG.end[1], 0.4, 0.3);
        return o > 0 ? <AbsoluteFill style={{ opacity: o }}><MgBg o={1} accent={MINT} /></AbsoluteFill> : null;
      })()}
      <Punch t={t} a={0.15} b={C.rong - 0.2} lines={[{ text: "Palm City", size: 104, accent: "gold" }, { text: "bước sang giai đoạn mới", size: 60 }]} y={900} />
      <Punch t={t} a={C.ket} b={TT.dur + 1} lines={[{ text: "Hạ tầng xong đến đâu", size: 66 }, { text: "giá trị thể hiện đến đó", accent: "teal", size: 82 }]} y={820} />

      <Sweep t={t} at={SEG.deal[0] + 0.1} />
      <Sweep t={t} at={C.hatang} />
      <Sweep t={t} at={C.xq} />

      {cap ? <Caption text={cap.text} o={1} /> : null}
      <div style={{ position: "absolute", left: 0, width: W, top: 1842, textAlign: "center", fontFamily: FONT, fontSize: 15, lineHeight: 1.4, color: "rgba(255,255,255,0.55)" }}>
        Ảnh vệ tinh: Esri, Maxar · Đường: OpenStreetMap · Flycam: CAN REVIEW POV · Ảnh: VOH, Tiền Phong, VnEconomy, Wikimedia Commons<br />Số liệu: VnExpress, Tuổi Trẻ, Tiền Phong, VIR, báo chí tổng hợp — mang tính tham khảo
      </div>
    </AbsoluteFill>
  );
};
