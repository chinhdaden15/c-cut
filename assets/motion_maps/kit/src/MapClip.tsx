import React from "react";
import { measureText } from "@remotion/layout-utils";
import { CH, CW, KHUNG, KhungAo } from "./kit/khung";
import { SoatKhoi } from "./kit/soat";
import { AbsoluteFill, staticFile, useCurrentFrame } from "remotion";
import M from "./mapclip.json";
import { CamKey, H, Pt, W, camAt, makeProjector, measure, pathOf, subPath } from "./kit/geo";
import { CumGhim, MAU_VUNG, MucDuong, MucGhim } from "./kit/ghim";
import { MapStage, Plate, usePlateTextures } from "./kit/MapStage";
import { QuangChu } from "./kit/nen";
import { FONT, INOUT, OUT, SAFE, SERIF, fitDisplay, fitSize, gradText, leadText, prog, textW, win, MEM, neo, HO, MAU_VIDEO, satDuoi } from "./lib";

/** CLIP BẢN ĐỒ NGẮN chèn vào video khác (Talking Head / Voice to Motion) — tông TỐI GIẢN: ảnh vệ tinh hạ màu,
 *  ranh lô nét trắng + nền đỏ nhạt, mũi tên hướng đỏ vẽ dần, nhãn viên than, ghim đỏ; tiêu đề góc trên có gạch đỏ.
 *  Dữ liệu: src/mapclip.json (thagent.motion_maps.clip ghi) — mọi mốc "at" tính bằng giây từ đầu clip, toạ độ mét cục bộ
 *  (x Đông, y Bắc) cùng gốc với plates. Không phụ đề trong clip (video chủ tự chạy phụ đề). */
type Area = { pts: Pt[]; at: number; until?: number; label?: string; label_at?: number; label_until?: number };
type Arrow = { from: Pt; to: Pt; at: number; until?: number; label?: string; label_at?: number; label_pos?: "tip" | "mid"; label_dx?: number };
type Line = { tuyen?: boolean; dan?: string; pts: Pt[]; at: number; until?: number; label?: string; label_at?: number; label_until?: number };
type Pin = { p: Pt; at: number; until?: number; label: string; dan?: string; anh?: string; icon?: string };       // anh: ảnh thật trong public/ → khung ảnh có đuôi chỉ đúng điểm
type Link = { from: Pt; to: Pt; at: number; until?: number; label?: string };                                        // đường cong nối hai điểm, chữ "≈ 12 phút · 5 km" chạy dọc đường
type Spec = {
  dur: number; plates: Plate[]; cam: CamKey[]; waters?: Water[]; areas?: Area[]; arrows?: Arrow[]; pins?: Pin[]; lines?: Line[]; links?: Link[];
  title?: { script?: string; big: string; sub?: string; kick?: string; grad?: string; at?: number; until?: number }; credit?: string;
};
// mặt nước thật (OSM natural=water, đã đổi sang mét cục bộ): tô xanh cả lòng sông / rạch, loang ra từ điểm `from`
type Water = { pts: Pt[]; at: number; until?: number; label?: string; label_p?: Pt; label_at?: number; label_until?: number; from?: Pt };
const S = M as unknown as Spec;
const measureSerif = (text: string, size: number) => measureText({ text, fontFamily: SERIF, fontSize: size, fontWeight: "500", fontStyle: "italic" } as Parameters<typeof measureText>[0]).width;
export const MAPCLIP_SECONDS = S.dur;
const RED = "#FFC233";            // màu nhấn = vàng của gradient (cùng bộ chữ Motion Maps / Talking Head)
const INK = "#FFFFFF";
const MOI = !MAU_VIDEO.cu;          // dự án làm bằng bản app cũ giữ nhãn viên than; mới → bộ ghim chung (kit/ghim.tsx) tự dàn chỗ, không đè nhau
const HET = S.dur + 1;
const giuaTuyen = (pts: Pt[]): Pt => { const m = measure(pts), h = subPath(pts, m, 0, m[m.length - 1] / 2); return h[h.length - 1]; };
const GHIMS: MucGhim[] = !MOI ? [] : [
  ...(S.pins || []).map((q) => ({ p: q.p, a: q.at, b: q.until ?? HET, ten: q.label, dan: q.dan, icon: q.icon ?? "flag", anh: q.anh ? staticFile(q.anh) : undefined })),
  ...(S.areas || []).filter((a) => a.label).map((a) => ({ p: [a.pts.reduce((s, q) => s + q[0], 0) / a.pts.length, Math.max(...a.pts.map((q) => q[1]))] as Pt, a: a.label_at ?? a.at + 0.8, b: a.label_until ?? a.until ?? HET, ten: a.label!, icon: "city" })),
  ...(S.lines || []).filter((l) => l.label).map((l) => ({ p: giuaTuyen(l.pts), a: l.label_at ?? l.at + 0.6, b: l.label_until ?? l.until ?? HET, ten: l.label!, dan: l.dan, icon: "road" })),
  ...(S.arrows || []).filter((a) => a.label).map((a) => ({ p: a.label_pos === "mid" ? ([(a.from[0] + a.to[0]) / 2, (a.from[1] + a.to[1]) / 2] as Pt) : a.to, a: a.label_at ?? a.at + 0.5, b: a.until ?? HET, ten: a.label!, icon: "road" })),
  ...(S.waters || []).filter((w) => w.label && w.label_p).map((w) => ({ p: w.label_p!, a: w.label_at ?? w.at + 0.6, b: w.label_until ?? w.until ?? HET, ten: w.label!, icon: "canal" })),
];
const NOI: MucDuong[] = (S.links || []).map((l, i) => ({ tu: l.from, den: l.to, chu: l.label, mau: MAU_VUNG[i % MAU_VUNG.length], a: l.at, b: l.until ?? HET }));

const GIU: Pt[][] = (S.areas || []).map((a) => { const n = a.pts.length, c: Pt = [a.pts.reduce((s, q) => s + q[0], 0) / n, a.pts.reduce((s, q) => s + q[1], 0) / n]; return [c, ...a.pts, ...a.pts.map((q) => [(q[0] + c[0]) / 2, (q[1] + c[1]) / 2] as Pt)]; });      // lô đất / vùng khoanh: callout không che

/** nhãn viên than DÍNH CỨNG vào một điểm mặt đất: p = vị trí khung hiện tại, p0 = lúc nhãn hiện (kẹp vùng an toàn chốt một lần theo p0) */
const Label: React.FC<{ p: [number, number] | null; p0?: [number, number] | null; text: string; o: number; dy?: number }> = ({ p, p0, text, o, dy = -70 }) => {
  if (!p || o <= 0) return null;
  const size = Math.min(30, fitSize(text, 640, 30, "800", 0.06));
  const w = Math.min(SAFE.r - SAFE.l, textW(text, size, "800", 0.06) + 90);
  const q = p0 ?? p;
  const x = Math.max(SAFE.l, Math.min(SAFE.r - w, q[0] - w / 2)) + (p[0] - q[0]);
  return (
    <div style={{ ...neo(x, p[1] + dy - 34), width: w, display: "flex", justifyContent: "center", opacity: o }}>
      <div style={{ display: "flex", alignItems: "center", gap: 14, padding: "14px 26px", borderRadius: 999, background: "linear-gradient(160deg, rgba(22,30,48,0.88), rgba(8,12,24,0.82))", border: "1.5px solid rgba(255,255,255,0.18)", boxShadow: "0 14px 34px rgba(0,0,0,0.45)", fontFamily: FONT, fontWeight: 800, fontSize: size, letterSpacing: "0.06em", color: INK, whiteSpace: "nowrap" }}>
        <span style={{ width: 12, height: 12, borderRadius: 6, background: RED }} />
        {text}
      </div>
    </div>
  );
};

export const MapClip: React.FC = () => {
  const t = useCurrentFrame() / 30;
  const textures = usePlateTextures(S.plates);
  const cam = camAt(S.cam, t);
  const pj = makeProjector(cam);
  const P = (q: Pt) => pj(q[0], q[1]);
  const P0 = (q: Pt, at: number) => makeProjector(camAt(S.cam, Math.max(0, at)))(q[0], q[1]);   // vị trí lúc nhãn hiện
  const end = S.dur + 1;
  const ttl = KHUNG && !KHUNG.chu ? undefined : S.title;
  const ta = ttl?.at ?? 0.15;
  return (
    <AbsoluteFill style={{ background: "#0a0c12" }}>
      {textures ? (
        <AbsoluteFill style={{ filter: MOI ? "saturate(1.34) brightness(1.2) contrast(1.04)" : "saturate(0.78) brightness(0.98) contrast(1.06)" }}>
          <MapStage cam={cam} plates={S.plates} textures={textures} tint={MOI ? "#ffffff" : "#c6cdd9"} />
        </AbsoluteFill>
      ) : null}
      {MOI ? <QuangChu tieuDe={!KHUNG && ttl ? win(t, ta, ttl.until ?? end, 0.3, 0.35) : 0} phuDe={KHUNG ? 0 : 1} y={SAFE.t + 110} cao={300} /> :
      <AbsoluteFill style={{ background: KHUNG ? "linear-gradient(180deg, rgba(8,9,13,0.3) 0%, rgba(8,9,13,0) 16%, rgba(8,9,13,0) 62%, rgba(8,9,13,0.55) 100%)" : "linear-gradient(180deg, rgba(8,9,13,0.82) 0%, rgba(8,9,13,0.2) 20%, rgba(8,9,13,0) 30%, rgba(8,9,13,0) 70%, rgba(8,9,13,0.7) 100%)" }} />}
      <KhungAo>
      <svg width={W} height={H} style={{ position: "absolute", inset: 0, overflow: KHUNG ? "visible" : undefined }}>
        <defs>
          <filter id="sh" x="-50%" y="-50%" width="200%" height="200%"><feDropShadow dx="0" dy="6" stdDeviation="8" floodColor="#000" floodOpacity="0.55" /></filter>
          <marker id="hd" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="4.2" markerHeight="4.2" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill={RED} /></marker>
        </defs>
        <defs>
          <linearGradient id="wg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#5fd4ff" /><stop offset="1" stopColor="#1a7fe0" /></linearGradient>
        </defs>
        {(() => {                                                 // mọi mặt nước gộp MỘT path (chỗ rạch giao nhau không đậm gấp đôi)
          const ws = S.waters || [];
          if (!ws.length) return null;
          const w = ws[0];
          const o = win(t, w.at, w.until ?? end, 0.2, 0.4);
          if (o <= 0) return null;
          const d = ws.map((x) => x.pts.map(P)).filter((q) => q.filter(Boolean).length >= 3).map((q) => pathOf(q, true)).join(" ");
          const r = prog(t, w.at, 1.4, OUT);                       // loang ra từ điểm gần dự án
          const c0 = (w.from ? P(w.from) : null) ?? [W / 2, H / 2];
          return (
            <g opacity={o}>
              <clipPath id="wc"><circle cx={c0[0]} cy={c0[1]} r={2600 * r} /></clipPath>
              <g clipPath="url(#wc)">
                <path d={d} fill="url(#wg)" opacity={0.62} style={{ mixBlendMode: "screen" }} />
                <path d={d} fill="#2aa8ff" opacity={0.28} />
              </g>
            </g>
          );
        })()}
        {(S.areas || []).map((a, i) => {
          const o = win(t, a.at - 0.1, a.until ?? end, 0.3, 0.35);
          if (o <= 0) return null;
          const d = pathOf(a.pts.map(P), true);
          const p = prog(t, a.at, 1.2, INOUT);
          return (
            <g key={`a${i}`} opacity={o}>
              <path d={d} fill={RED} opacity={0.16 * prog(t, a.at + 0.7, 0.6)} />
              <path d={d} pathLength={1} fill="none" stroke={INK} strokeWidth={6} strokeLinejoin="round" strokeDasharray="1 1" strokeDashoffset={1 - p} filter="url(#sh)" />
            </g>
          );
        })}
        {(S.lines || []).map((l, i) => {
          const o = win(t, l.at - 0.1, l.until ?? end, 0.2, 0.35);
          if (o <= 0) return null;
          const p = prog(t, l.at, 1.1, INOUT);
          const Mm = measure(l.pts);
          const L = Mm[Mm.length - 1];
          if (l.tuyen) {                                          // tuyến đường đi thật: vàng, viền tối, chạy từ điểm đi tới điểm đến + chấm dẫn đầu
            const k = prog(t, l.at, 1.8, INOUT), T = subPath(l.pts, Mm, 0, Math.max(1, L * k), 80).map(P), z = T[T.length - 1], d = pathOf(T);
            return (
              <g key={`l${i}`} opacity={o}>
                <path d={d} fill="none" stroke="#0b1a3a" strokeWidth={17} strokeLinecap="round" strokeLinejoin="round" opacity={0.6} />
                <path d={d} fill="none" stroke={RED} strokeWidth={9.5} strokeLinecap="round" strokeLinejoin="round" />
                {z ? <circle cx={z[0]} cy={z[1]} r={11} fill="#fff" stroke={RED} strokeWidth={5} /> : null}
              </g>
            );
          }
          const sp = subPath(l.pts, Mm, L * (0.5 - 0.5 * p), L * (0.5 + 0.5 * p), 30).map(P);   // vẽ từ giữa toả ra hai đầu
          return (
            <g key={`l${i}`} opacity={o}>
              <path d={pathOf(sp)} fill="none" stroke={INK} strokeWidth={22} strokeLinecap="round" strokeLinejoin="round" opacity={0.22} />
              <path d={pathOf(sp)} fill="none" stroke={INK} strokeWidth={7} strokeLinecap="round" strokeLinejoin="round" filter="url(#sh)" />
            </g>
          );
        })}
        {(S.arrows || []).map((a, i) => {
          const o = win(t, a.at - 0.1, a.until ?? end, 0.2, 0.35);
          if (o <= 0) return null;
          const p = prog(t, a.at, 0.9, OUT);
          const pts: Pt[] = [a.from, a.to];
          const Mm = measure(pts);
          const sp = subPath(pts, Mm, 0, Mm[Mm.length - 1] * Math.max(0.02, p), 40).map(P);
          return <path key={`r${i}`} d={pathOf(sp)} fill="none" stroke={RED} strokeWidth={14} strokeLinecap="round" markerEnd="url(#hd)" opacity={o} filter="url(#sh)" />;
        })}
        {(MOI ? [] : S.pins || []).map((q, i) => {
          const o = win(t, q.at - 0.1, q.until ?? end, 0.2, 0.35);
          const p = P(q.p);
          if (o <= 0 || !p) return null;
          const r = prog(t, q.at, 1.0, OUT);
          return (
            <g key={`p${i}`} opacity={o}>
              <circle cx={p[0]} cy={p[1]} r={16 + 60 * r} fill="none" stroke={RED} strokeWidth={3} opacity={1 - r} />
              <circle cx={p[0]} cy={p[1]} r={14} fill={RED} stroke={INK} strokeWidth={4} filter="url(#sh)" />
            </g>
          );
        })}
      </svg>
      <CumGhim t={t} ds={GHIMS} duong={NOI} chieu={(q, u) => makeProjector(camAt(S.cam, Math.max(0, u)))(q[0], q[1])} tren={ttl ? SAFE.t + 280 : KHUNG && !KHUNG.chu ? KHUNG.tren : SAFE.t + 40} duoi={KHUNG?.duoi ?? 1290} giu={GIU} />
      {(MOI ? [] : S.areas || []).map((a, i) => {
        if (!a.label) return null;
        // neo = MỘT điểm mặt đất cố định (giữa theo Đông–Tây, mép Bắc của lô) — không lấy đỉnh cao nhất trên màn (đổi đỉnh khi camera xoay → nhảy)
        const gx = a.pts.reduce((s, q) => s + q[0], 0) / a.pts.length;
        const g: Pt = [gx, Math.max(...a.pts.map((q) => q[1]))];
        const la = a.label_at ?? a.at + 0.8;
        return <Label key={`al${i}`} p={P(g)} p0={P0(g, la)} text={a.label} o={win(t, la, a.label_until ?? a.until ?? end, 0.3, 0.35)} dy={-50} />;
      })}
      {(MOI ? [] : S.waters || []).map((w, i) => (w.label && w.label_p ? <Label key={`wl${i}`} p={P(w.label_p)} p0={P0(w.label_p, w.label_at ?? w.at + 0.6)} text={w.label} o={win(t, w.label_at ?? w.at + 0.6, w.label_until ?? w.until ?? end, 0.3, 0.35)} dy={0} /> : null))}
      {(MOI ? [] : S.lines || []).map((l, i) => {
        if (!l.label) return null;
        // neo = điểm giữa tuyến theo CHIỀU DÀI trên mặt đất (cố định), không lấy phần tử giữa của mảng điểm đã chiếu
        const Mm = measure(l.pts);
        const half = subPath(l.pts, Mm, 0, Mm[Mm.length - 1] / 2);
        const g = half[half.length - 1];
        const la = l.label_at ?? l.at + 0.6;
        return <Label key={`ll${i}`} p={P(g)} p0={P0(g, la)} text={l.label} o={win(t, la, l.label_until ?? l.until ?? end, 0.3, 0.35)} dy={72} />;
      })}
      {(MOI ? [] : S.arrows || []).map((a, i) => {
        if (!a.label) return null;
        const mid = a.label_pos === "mid";
        const q: Pt = mid ? [(a.from[0] + a.to[0]) / 2, (a.from[1] + a.to[1]) / 2] : a.to;
        const la = a.label_at ?? a.at + 0.5;
        const dx = a.label_dx ?? 0;
        const sh = (z: [number, number] | null): [number, number] | null => (z ? [z[0] + dx, z[1]] : null);
        return <Label key={`rl${i}`} p={sh(P(q))} p0={sh(P0(q, la))} text={a.label} o={win(t, a.label_at ?? a.at + 0.5, a.until ?? end, 0.3, 0.35)} dy={mid ? 0 : a.to[1] > a.from[1] ? -96 : 100} />;
      })}
      {(MOI ? [] : S.pins || []).map((q, i) => <Label key={`pl${i}`} p={P(q.p)} p0={P0(q.p, q.at + 0.3)} text={q.label} o={win(t, q.at + 0.3, q.until ?? end, 0.3, 0.35)} />)}
      {ttl ? (() => {
        // tiêu đề: chữ dẫn Playfair nghiêng + chữ chính ANTON IN HOA gradient dọc + glow (bộ chữ chung mọi skill), dòng phụ giãn chữ — không vạch
        const o = win(t, ta, ttl.until ?? end, 0.3, 0.35);
        const script = ttl.script ?? "";
        const sub = ttl.sub ?? ttl.kick ?? "";
        const bigT = ttl.big.toUpperCase();
        const ss = 52;
        const sW = script ? measureSerif(script, ss) + 22 : 0;
        const bs = Math.min(150, fitDisplay(bigT, (SAFE.r - SAFE.l - 30 - sW) * 0.94, 150));
        const p1 = prog(t, ta, 0.5, OUT), p2 = prog(t, ta + 0.12, 0.6, OUT), p3 = prog(t, ta + 0.3, 0.6, OUT);
        const cu = !!MAU_VIDEO.cu;                              // dự án làm bằng bản app cũ: giữ cách xếp cũ
        const subS = Math.min(28, fitSize(sub || " ", SAFE.r - SAFE.l - 20, 28, "800", 0.16)), subL = Math.ceil(subS * 1.3);
        const sat = cu || !sub ? 2 : satDuoi([...(script ? [{ text: script, size: ss, phong: "dan" as const }] : []), { text: bigT, size: bs, phong: "chinh" as const, x: sW }], bs * 1.04, [{ text: sub, size: subS, phong: "than", gian: 0.16 }], subL, subS * HO * 1.6, "trai");
        return (
          <div style={{ position: "absolute", left: SAFE.l + 6, top: SAFE.t + 20, width: SAFE.r - SAFE.l, opacity: o, fontFamily: FONT }}>
            <div style={{ display: "flex", alignItems: "baseline", gap: 22, ...(cu ? {} : { height: bs * 1.18 }) }}>
              {script ? <span style={{ ...leadText, fontSize: ss, whiteSpace: "nowrap", transform: `translateX(${(1 - p1) * -30}px)`, opacity: p1 }}>{script}</span> : null}
              <span style={{ ...gradText(ttl.grad ?? "gold"), fontSize: bs, lineHeight: 1.04, paddingTop: bs * 0.62, marginTop: -bs * 0.48, paddingBottom: bs * 0.32, marginBottom: -bs * 0.32, whiteSpace: "nowrap", display: "inline-block", transform: `translateY(${(1 - p2) * 26}px)`, opacity: prog(t, ta + 0.12, 0.4, MEM) }}>{bigT}</span>
            </div>
            {sub ? (
              <div style={{ marginTop: sat, ...(cu ? {} : { fontSize: subS, lineHeight: `${subL}px` }), clipPath: `inset(-30px ${(1 - p3) * 100}% -30px 0)` }}>
                <span style={{ fontSize: subS, fontWeight: 800, letterSpacing: "0.16em", color: "#fff", whiteSpace: "nowrap", textShadow: "0 3px 12px rgba(0,0,0,0.85)" }}>{sub}</span>
              </div>
            ) : null}
          </div>
        );
      })() : null}
      </KhungAo>
      <SoatKhoi />
      {S.credit ? <div style={{ position: "absolute", left: 0, width: CW, top: CH - 78, textAlign: "center", fontFamily: FONT, fontSize: 16, color: MOI ? "rgba(255,255,255,0.86)" : "rgba(255,255,255,0.5)", textShadow: MOI ? "0 1px 6px rgba(0,0,0,0.9)" : undefined }}>{S.credit}</div> : null}
    </AbsoluteFill>
  );
};
