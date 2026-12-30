import React from "react";
import { Img } from "remotion";
import { FONT, INOUT, MAU_VIDEO, MEM, OUT, SAFE, fitSize, neo, prog, textW, win } from "../lib";
import { H, Pt, W } from "./geo";
import { KHUNG, MEP } from "./khung";
import { Icon } from "./ui";

// CALLOUT trên bản đồ (người dùng chốt 2026-12-30, theo mẫu Đình Văn Media): khung ảnh thật có đuôi nhọn chạm đúng điểm trên đất, tên nằm TRONG ảnh;
// nhãn chuyển màu ngọc → xanh đậm đứng trên ghim tròn có biểu tượng; đường cong nối điểm có "≈ 20 phút · 11 km" chạy dọc đường; vùng tô màu viền sáng.
// Mỗi video một kiểu (app ghi src/mau.json "ghim"); mọi kiểu: các khối KHÔNG đè nhau, luôn hở nhau (CumGhim tự dàn chỗ).
export type Ghim = { khung: number; vien: number; nhan: number; huy: number; vao: number; bang: number; the: number };
export const GHIM: Ghim = { khung: 0, vien: 0, nhan: 0, huy: 0, vao: 0, bang: 0, the: 0, ...(MAU_VIDEO.ghim ?? {}) };
/** bảng màu nhãn: [mép trái sáng, giữa, mép phải đậm, viền sáng, màu ghim] — 0 là màu của mẫu */
export const BANG: [string, string, string, string, string][] = [
  ["#1f9fb8", "#1a56b0", "#1b2f86", "#9fd4ff", "#1c2f7c"], ["#12b3a0", "#0c7a80", "#0a3f56", "#9ff5e4", "#0b4456"], ["#6d7cff", "#4338ca", "#26206f", "#c3caff", "#2a2478"],
  ["#22a36a", "#0f6f52", "#0a3d35", "#a8f5cd", "#0c453a"], ["#e0982b", "#a8551c", "#5a2715", "#ffdf9e", "#5d2a16"], ["#d84f78", "#97295f", "#4e1743", "#ffc0d6", "#531a47"],
  ["#4aa3e0", "#2b5f9e", "#14284d", "#cde8ff", "#162c54"], ["#8a63e8", "#5a2fa8", "#2c1660", "#dccbff", "#30196a"],
];
/** màu cho các vùng / tuyến khác nhau trong cùng một cảnh (mẫu: ngọc, vàng, tím, xanh lá) */
export const MAU_VUNG = ["#4fd8e8", "#f2a93b", "#c46be0", "#5fe08a", "#ff7f7f"];
const bang = (i = GHIM.bang) => BANG[((i % BANG.length) + BANG.length) % BANG.length];

/** vào cảnh: chỉ mờ, trượt nhẹ, mở mép — không phóng to thu nhỏ */
const vao = (k: number, mode = GHIM.vao): React.CSSProperties => {
  const m = ((mode % 5) + 5) % 5, r = 1 - k;
  if (m === 0) return { opacity: k, transform: `translateY(${r * 30}px)` };
  if (m === 1) return { opacity: Math.min(1, k * 3), clipPath: `inset(-60px ${r * 50}% -90px ${r * 50}%)` };
  if (m === 2) return { opacity: Math.min(1, k * 3), clipPath: `inset(-60px ${r * 100}% -90px -40px)` };
  if (m === 3) return { opacity: Math.min(1, k * 3), clipPath: `inset(${r * 100}% -60px -90px -60px)` };
  return { opacity: k, filter: r > 0.01 ? `blur(${r * 12}px)` : undefined };
};

/** đường viền một khung có đuôi: khung (0,0)–(w,h), đuôi từ mép dưới (hoặc trên) nhọn tới đúng điểm (tx, ty) */
const hinh = (kind: number, w: number, h: number, tx: number, ty: number) => {
  const duoi = ty > h / 2, c = 25, m = Math.max(c + 34, Math.min(w - c - 34, tx));
  const tail = duoi ? `L${m + c} ${h} L${tx} ${ty} L${m - c} ${h}` : "", top = duoi ? "" : `L${m - c} 0 L${tx} ${ty} L${m + c} 0`;
  const R = [26, 5, 0, 0, 26, 22, 0, 14][kind] ?? 26;
  if (kind === 2) { const k = 34; return `M${k} 0 ${top} L${w} 0 L${w} ${h - k} L${w - k} ${h} ${tail} L0 ${h} L0 ${k} Z`; }                 // vát hai góc chéo
  if (kind === 3) { const k = 62; return `M${k} 0 ${top} L${w} 0 L${w} ${h - k} Q${w} ${h} ${w - k} ${h} ${tail} L0 ${h} L0 ${k} Q0 0 ${k} 0 Z`; }   // lá: hai góc bo lớn
  if (kind === 6 && duoi) { const k = w / 2, v = h * 0.42; return `M0 ${v} C0 ${v * 0.36} ${k * 0.42} 0 ${k} 0 C${w - k * 0.42} 0 ${w} ${v * 0.36} ${w} ${v} L${w} ${h - 8} Q${w} ${h} ${w - 8} ${h} ${tail} L8 ${h} Q0 ${h} 0 ${h - 8} Z`; }  // vòm
  const r = R || 14;
  return `M${r} 0 ${top} L${w - r} 0 Q${w} 0 ${w} ${r} L${w} ${h - r} Q${w} ${h} ${w - r} ${h} ${tail} L${r} ${h} Q0 ${h} 0 ${h - r} L0 ${r} Q0 0 ${r} 0 Z`;
};

const caoAnh = (w: number, khung = GHIM.khung) => Math.round(w * (khung === 6 ? 0.92 : khung === 4 || khung === 5 ? 0.9 : 0.68));
export const DUOI = 54;                                                 // đuôi dài tối thiểu (khung → điểm trên đất)

/** KHUNG ẢNH có đuôi. Bố cục chốt một lần theo p0 (vị trí ghim lúc hiện) rồi dính cứng theo ghim. o: ô đã dàn sẵn (CumGhim) */
export const KhungAnh: React.FC<{ p: Pt; p0?: Pt | null; o0?: { x: number; y: number } | null; src: string; kicker?: string; title: string; accent?: string; t: number; a: number; b: number; w?: number; minTop?: number; kieu?: Partial<Ghim> }> =
({ p, p0, o0, src, kicker, title, accent, t, a, b, w = 380, minTop = SAFE.t + 360, kieu }) => {
  const o = win(t, a, b, 0.2, 0.35); if (o <= 0) return null;
  const G = { ...GHIM, ...kieu }, [c0, c1, c2, sang] = bang(G.bang), vien = accent ? `color-mix(in srgb, ${accent} 62%, #fff)` : sang;
  const h = caoAnh(w, G.khung), q = p0 ?? p; let x: number, y: number;
  if (o0) { x = o0.x; y = o0.y; } else { x = Math.max(SAFE.l, Math.min(SAFE.r - w, q[0] - w / 2)); y = q[1] - DUOI - h; if (y < minTop) y = Math.max(minTop, q[1] + DUOI); }
  const L = x + (p[0] - q[0]), T = y + (p[1] - q[1]), tx = p[0] - L, ty = p[1] - T;
  const d = hinh(G.khung, w, h, tx, ty), id = `ka${Math.round(a * 100)}_${title.replace(/[^\w]/g, "")}`;
  const k = prog(t, a + 0.1, 0.6, OUT), kc = prog(t, a + 0.4, 0.5, OUT), song = ((t - a) * 0.55) % 1;
  const tach = G.khung === 4 || G.khung === 5, B = 104;                 // 4: dải tên dưới ảnh, 5: dải tên trên ảnh (cùng MỘT khung)
  const ts = fitSize(title.toUpperCase(), w - 44, 44, "800"), ks = kicker ? fitSize(kicker, w - 48, 23, "700", 0.02) : 0;
  const ten = (
    <div style={{ opacity: kc, transform: `translateY(${(1 - kc) * 16}px)`, textAlign: "center", fontFamily: FONT, color: "#fff", whiteSpace: "nowrap", textShadow: "0 2px 10px rgba(0,0,0,.75)" }}>
      {kicker ? <div style={{ fontSize: ks, fontWeight: 700, lineHeight: 1.2, letterSpacing: "0.02em", opacity: 0.95 }}>{kicker}</div> : null}
      <div style={{ fontSize: ts, fontWeight: 800, lineHeight: 1.16, textTransform: "uppercase" }}>{title}</div>
    </div>
  );
  return (
    <>
      <svg width={W} height={H} style={{ position: "absolute", inset: 0, overflow: "visible" }}>
        {[0, 0.5].map((z) => { const u = (song + z) % 1; return <ellipse key={z} cx={p[0]} cy={p[1]} rx={10 + 48 * u} ry={(10 + 48 * u) * 0.42} fill="none" stroke={vien} strokeWidth={3} opacity={(1 - u) * 0.8 * o} />; })}
      </svg>
      <div data-khoi={`ảnh ${title}`} data-w={w} data-h={h} style={{ ...neo(L, T), width: w, height: h, opacity: o }}>
        <div style={{ position: "absolute", inset: 0, ...vao(k, G.vao) }}>
          <svg width={w} height={h} style={{ position: "absolute", left: 0, top: 0, overflow: "visible", filter: "drop-shadow(0 18px 26px rgba(0,0,0,.55))" }}>
            <defs>
              <clipPath id={id}><path d={d} /></clipPath>
              <linearGradient id={`${id}n`} x1="0" y1="0" x2="1" y2="0"><stop offset="0" stopColor={c0} /><stop offset="0.5" stopColor={c1} /><stop offset="1" stopColor={c2} /></linearGradient>
              <linearGradient id={`${id}v`} x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#fff" /><stop offset="1" stopColor={accent ?? c0} /></linearGradient>
            </defs>
            <g clipPath={`url(#${id})`}><rect x={-600} y={-600} width={1800} height={1800} fill={`url(#${id}n)`} />
              <foreignObject x={0} y={G.khung === 5 ? B : 0} width={w} height={tach ? h - B : h + DUOI * 0}>
                <div style={{ width: w, height: tach ? h - B : h, overflow: "hidden", position: "relative" }}>
                  <Img src={src} style={{ width: "100%", height: "100%", objectFit: "cover", transform: `scale(${1.04 + 0.012 * Math.min(6, t - a)})` }} />
                  {tach ? null : <div style={{ position: "absolute", inset: 0, background: `linear-gradient(180deg, rgba(4,10,26,0) 46%, rgba(4,10,26,.86) 100%)` }} />}
                </div>
              </foreignObject>
            </g>
            <path d={d} fill="none" stroke={G.vien === 3 ? `url(#${id}v)` : vien} strokeWidth={G.vien === 1 ? 6 : G.vien === 2 ? 3 : 5} strokeLinejoin="round" style={G.vien === 2 ? { filter: `drop-shadow(0 0 12px ${accent ?? c0})` } : undefined} />
            {G.vien === 1 ? <path d={d} fill="none" stroke={c2} strokeWidth={2} strokeLinejoin="round" /> : null}
          </svg>
          <div style={{ position: "absolute", left: 0, right: 0, ...(G.khung === 5 ? { top: 0, height: B } : { bottom: 0, height: tach ? B : 118 }), display: "flex", alignItems: tach ? "center" : "flex-end", justifyContent: "center", paddingBottom: tach ? 0 : 14, boxSizing: "border-box" }}>{ten}</div>
        </div>
      </div>
    </>
  );
};

/** kích thước nhãn (cụm nhãn + ghim đứng dưới) để dàn chỗ */
export const coNhan = (ten: string, dan?: string) => { const w = Math.ceil(Math.max(textW(ten.toUpperCase(), 34, "800", 0.01), dan ? textW(dan, 22, "700") : 0) + 64); return { w, h: dan ? 88 : 62 }; };
const HUY = 58, KH = 12;                                                // huy hiệu trên ghim, khoảng hở nhãn – huy hiệu
export const CAO_GHIM = HUY + 30 + KH;                                  // đáy nhãn → điểm trên đất

/** NHÃN + GHIM: nhãn chuyển màu, dưới là ghim tròn có biểu tượng nhọn xuống đúng điểm */
export const NhanGhim: React.FC<{ p: Pt; p0?: Pt | null; o0?: { x: number; y: number } | null; ten: string; dan?: string; icon?: string; t: number; a: number; b: number; accent?: string; kieu?: Partial<Ghim> }> =
({ p, p0, o0, ten, dan, icon = "city", t, a, b, accent, kieu }) => {
  const o = win(t, a, b, 0.2, 0.35); if (o <= 0) return null;
  const G = { ...GHIM, ...kieu }, [c0, c1, c2, sang, g] = bang(G.bang), { w, h } = coNhan(ten, dan), q = p0 ?? p;
  const x = (o0 ? o0.x : Math.max(SAFE.l, Math.min(SAFE.r - w, q[0] - w / 2))) + (p[0] - q[0]), y = (o0 ? o0.y : q[1] - CAO_GHIM - h) + (p[1] - q[1]);
  const k = prog(t, a + 0.22, 0.55, OUT), kg = prog(t, a, 0.5, OUT), n = ((G.nhan % 6) + 6) % 6, hv = ((G.huy % 5) + 5) % 5, vv = accent ?? sang;
  const nen: React.CSSProperties[] = [
    { background: `linear-gradient(90deg, ${c0}cc 0%, ${c1} 38%, ${c2} 100%)`, borderRadius: 3 },
    { background: `linear-gradient(100deg, ${c1}, ${c2})`, borderRadius: 18, border: `2px solid ${sang}aa` },
    { background: `linear-gradient(90deg, ${c1}, ${c2})`, clipPath: "polygon(18px 0, 100% 0, 100% calc(100% - 18px), calc(100% - 18px) 100%, 0 100%, 0 18px)" },
    { background: `linear-gradient(90deg, ${c0}, ${c2})`, borderRadius: 999 },
    { background: "rgba(7,13,30,.92)", borderRadius: 6, borderLeft: `8px solid ${c0}` },
    { background: "#fbfcff", borderRadius: 10 },
  ];
  const chu = n === 5 ? c2 : "#fff", cy = p[1] - 30 - HUY / 2 - (1 - kg) * 26, cx = p[0], R = HUY / 2;
  const than = hv === 1 ? `M${cx} ${p[1]} C ${cx - 8} ${p[1] - 20} ${cx - R} ${cy + 22} ${cx - R} ${cy} A ${R} ${R} 0 1 1 ${cx + R} ${cy} C ${cx + R} ${cy + 22} ${cx + 8} ${p[1] - 20} ${cx} ${p[1]} Z`
    : hv === 2 ? `M${cx} ${cy - R - 2} L${cx + R + 2} ${cy} L${cx} ${p[1]} L${cx - R - 2} ${cy} Z` : `M${cx - 17} ${cy + R - 7} L${cx + 17} ${cy + R - 7} L${cx} ${p[1]} Z`;
  // nhãn dời sang bên (dàn chỗ) → dây nối ngắn từ nhãn tới ghim
  const lech = Math.abs(x + w / 2 - cx) > w / 2 - 20 || Math.abs(y + h + CAO_GHIM - p[1]) > 16, dx = Math.max(x + 18, Math.min(x + w - 18, cx)), dy = y + h < cy ? y + h : y > cy ? y : y + h / 2;
  return (
    <>
      <svg width={W} height={H} style={{ position: "absolute", inset: 0, overflow: "visible", opacity: o }}>
        <ellipse cx={cx} cy={p[1]} rx={15 * kg} ry={6 * kg} fill="rgba(0,0,0,.5)" />
        {lech ? <path d={`M${cx} ${cy} L${dx} ${dy}`} stroke={sang} strokeWidth={3} strokeDasharray={400} strokeDashoffset={400 * (1 - prog(t, a + 0.1, 0.5, INOUT))} opacity={0.9} /> : null}
        <g opacity={kg}>
          <path d={than} fill={g} stroke={hv === 2 || hv === 1 ? sang : "none"} strokeWidth={4} strokeLinejoin="round" />
          {hv === 0 ? <><circle cx={cx} cy={cy} r={R} fill="#f3e6cf" /><circle cx={cx} cy={cy} r={R - 6} fill={g} /></> : null}
          {hv === 3 ? <rect x={cx - R} y={cy - R} width={HUY} height={HUY} rx={15} fill={g} stroke={sang} strokeWidth={4} /> : null}
          {hv === 4 ? <><circle cx={cx} cy={cy} r={R} fill={vv} /><circle cx={cx} cy={cy} r={R - 9} fill={g} /></> : null}
        </g>
      </svg>
      <div style={{ ...neo(cx - 11, cy - 11), width: 22, height: 22, opacity: o * kg }}><div style={{ transform: "scale(1.35)" }}><Icon kind={icon} /></div></div>
      <div data-khoi={`nhãn ${ten}`} style={{ ...neo(x, y), width: w, height: h, opacity: o }}>
        <div style={{ position: "absolute", inset: 0, ...vao(k, G.vao) }}>
          <div style={{ position: "absolute", inset: 0, boxSizing: "border-box", boxShadow: n === 2 ? undefined : "0 12px 24px rgba(0,6,24,.45)", ...nen[n] }} />
          <div style={{ position: "absolute", inset: 0, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", fontFamily: FONT, color: chu, whiteSpace: "nowrap" }}>
            {dan ? <div style={{ fontSize: 22, fontWeight: 700, lineHeight: "26px", opacity: 0.92 }}>{dan}</div> : null}
            <div style={{ fontSize: 34, fontWeight: 800, lineHeight: "42px", letterSpacing: "0.01em" }}>{ten.toUpperCase()}</div>
          </div>
        </div>
      </div>
    </>
  );
};

/** chữ đủ chỗ chạy dọc đường (chừa ghim hai đầu); không đủ → viên chữ nằm ngang trên đường */
const docDuong = (tw: number, D: number) => tw + 230 < D;

/** ĐƯỜNG CONG nối hai điểm, vẽ dần, chữ "≈ 20 phút · 11 km" nằm DỌC theo đường trong viên màu. cong: độ cong (+ / − đổi phía) */
export const DuongNoi: React.FC<{ tu: Pt; den: Pt; chu?: string; mau?: string; t: number; a: number; b: number; cong?: number; vi?: number; day?: number; dt?: number }> = ({ tu, den, chu, mau = MAU_VUNG[0], t, a, b, cong = 0.22, vi = 0.5, day = 9, dt = 1.3 }) => {
  const o = win(t, a, b, 0.15, 0.35); if (o <= 0) return null;
  const [, , , , g] = bang(), vx = den[0] - tu[0], vy = den[1] - tu[1], m: Pt = [(tu[0] + den[0]) / 2 - vy * cong, (tu[1] + den[1]) / 2 + vx * cong];
  const at = (u: number): Pt => [(1 - u) ** 2 * tu[0] + 2 * u * (1 - u) * m[0] + u * u * den[0], (1 - u) ** 2 * tu[1] + 2 * u * (1 - u) * m[1] + u * u * den[1]];
  const pts = Array.from({ length: 61 }, (_, i) => at(i / 60)), cd = [0]; pts.slice(1).forEach((q, i) => cd.push(cd[i] + Math.hypot(q[0] - pts[i][0], q[1] - pts[i][1])));
  const D = cd[60], k = prog(t, a, dt, INOUT), fs = 27, tw = chu ? textW(chu, fs, "800") : 0, vua = docDuong(tw, D);   // đường ngắn hơn chữ → viên chữ nằm ngang
  const d = `M${tu[0]} ${tu[1]} Q${m[0]} ${m[1]} ${den[0]} ${den[1]}`, kc = prog(t, a + dt * 0.7, 0.5, MEM), id = `dn${Math.round(a * 100)}_${(chu ?? "").replace(/[^\w]/g, "")}`;
  const doc = (l: number) => { let i = 0; while (i < 59 && cd[i + 1] < l) i++; const u = (l - cd[i]) / (cd[i + 1] - cd[i] || 1); return [pts[i][0] + (pts[i + 1][0] - pts[i][0]) * u, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * u] as Pt; };
  const g0 = Math.max(tw / 2 + 30, Math.min(D - tw / 2 - 30, D * vi)), s0 = g0 - tw / 2 - 26, s1 = g0 + tw / 2 + 26, khuc = Array.from({ length: 25 }, (_, i) => doc(s0 + ((s1 - s0) * i) / 24)), xuoi = khuc[24][0] >= khuc[0][0], kq = xuoi ? khuc : [...khuc].reverse();
  const giua = doc(D * vi);
  return (
    <svg width={W} height={H} style={{ position: "absolute", inset: 0, overflow: "visible", opacity: o }}>
      <path d={d} fill="none" stroke={mau} strokeWidth={day * 2.6} strokeLinecap="round" opacity={0.22} strokeDasharray={D} strokeDashoffset={D * (1 - k)} />
      <path d={d} fill="none" stroke={mau} strokeWidth={day} strokeLinecap="round" strokeDasharray={D} strokeDashoffset={D * (1 - k)} style={{ filter: "drop-shadow(0 3px 5px rgba(0,0,0,.5))" }} />
      {k >= 1 ? <circle {...(() => { const q = at(((t - a - dt) * 0.35) % 1); return { cx: q[0], cy: q[1] }; })()} r={day * 0.8} fill="#fff" /> : null}
      {chu && vua ? <g opacity={kc}>
        <path id={id} d={`M${kq.map((q) => `${q[0].toFixed(1)} ${q[1].toFixed(1)}`).join("L")}`} fill="none" stroke={g} strokeWidth={48} strokeLinecap="round" strokeLinejoin="round" />
        <text fontFamily={FONT} fontWeight={800} fontSize={fs} fill="#fff" dy={fs * 0.36}><textPath href={`#${id}`} startOffset="50%" textAnchor="middle">{chu}</textPath></text>
      </g> : null}
      {chu && !vua ? <g opacity={kc}><rect x={giua[0] - tw / 2 - 24} y={giua[1] - 25} width={tw + 48} height={50} rx={25} fill={g} stroke={mau} strokeWidth={2} /><text x={giua[0]} y={giua[1] + fs * 0.36} textAnchor="middle" fontFamily={FONT} fontWeight={800} fontSize={fs} fill="#fff">{chu}</text></g> : null}
    </svg>
  );
};

/** VÙNG tô màu viền sáng (quận, phân khu, khu lân cận): nền loang + viền vẽ dần */
export const VungMau: React.FC<{ d: string; mau?: string; t: number; a: number; b: number; o?: number }> = ({ d, mau = MAU_VUNG[0], t, a, b, o = 0.42 }) => {
  const k = win(t, a, b, 0.3, 0.4); if (k <= 0) return null;
  return <g opacity={k}><path d={d} fill={mau} opacity={o * prog(t, a + 0.5, 0.7, MEM)} /><path d={d} pathLength={1} fill="none" stroke={`color-mix(in srgb, ${mau} 60%, #fff)`} strokeWidth={5} strokeLinejoin="round" strokeDasharray="1 1" strokeDashoffset={1 - prog(t, a, 1.1, INOUT)} style={{ filter: `drop-shadow(0 0 9px ${mau})` }} /></g>;
};

/** VÒNG BÁN KÍNH — chỉ dùng khi LỜI nói "bán kính … km". c, r: tâm + bán kính ngang / dọc trên màn */
export const VongBan: React.FC<{ c: Pt; r: [number, number]; chu: string; mau?: string; t: number; a: number; b: number }> = ({ c, r, chu, mau = MAU_VUNG[0], t, a, b }) => {
  const o = win(t, a, b, 0.2, 0.4); if (o <= 0) return null; const k = prog(t, a, 1.2, INOUT), w = textW(chu, 30, "800") + 56, kc = prog(t, a + 0.8, 0.5, MEM);
  return <><svg width={W} height={H} style={{ position: "absolute", inset: 0, overflow: "visible", opacity: o }}><ellipse cx={c[0]} cy={c[1]} rx={r[0] * k} ry={r[1] * k} fill={mau} fillOpacity={0.13} stroke={`color-mix(in srgb, ${mau} 60%, #fff)`} strokeWidth={4} /></svg>
    <div data-khoi={`bán kính ${chu}`} style={{ ...neo(c[0] - w / 2, Math.min(1230, c[1] + r[1] + 14)), width: w, height: 58, borderRadius: 29, background: bang()[4], opacity: o * kc, display: "flex", alignItems: "center", justifyContent: "center", fontFamily: FONT, fontWeight: 800, fontSize: 30, color: "#fff", whiteSpace: "nowrap" }}>{chu}</div></>;
};

export type MucGhim = { p: Pt; a: number; b: number; ten: string; dan?: string; anh?: string; icon?: string; accent?: string; w?: number };
type O = { x: number; y: number; w: number; h: number };
const de = (a: O, b: O, ho = 16) => Math.max(0, Math.min(a.x + a.w + ho, b.x + b.w) - Math.max(a.x - ho, b.x)) * Math.max(0, Math.min(a.y + a.h + ho, b.y + b.h) - Math.max(a.y - ho, b.y));
export type MucDuong = { tu: Pt; den: Pt; chu?: string; mau?: string; a: number; b: number; cong?: number };
type Xep = { o: (O | null)[]; d: { cong: number; vi: number }[] };
const SO = new Map<string, Xep>();
const cat = (p: O, q: O) => p.x < q.x + q.w && q.x < p.x + p.w && p.y < q.y + q.h && q.y < p.y + p.h;
const bez = (tu: Pt, den: Pt, cong: number, u: number): Pt => { const m: Pt = [(tu[0] + den[0]) / 2 - (den[1] - tu[1]) * cong, (tu[1] + den[1]) / 2 + (den[0] - tu[0]) * cong]; return [(1 - u) ** 2 * tu[0] + 2 * u * (1 - u) * m[0] + u * u * den[0], (1 - u) ** 2 * tu[1] + 2 * u * (1 - u) * m[1] + u * u * den[1]]; };
/** dàn chỗ cả nhóm: mỗi khối đứng trên ghim nếu trống, không thì dời; không đè nhau, không che ghim nào, hở ≥ 16 px, nằm trong [tren, duoi] suốt lúc hiện
 *  (máy quay trượt cũng không ra mép); chữ trên đường nối trượt dọc đường tới chỗ trống. chieu(p, t): chiếu điểm đất lên màn tại giây t */
export const danGhim = (ds: MucGhim[], duong: MucDuong[], chieu0: (p: Pt, t: number) => Pt | null, tren: number, duoi: number, giu: Pt[][] = []): Xep => {
  const nho = new Map<string, Pt | null>(), chieu = (p: Pt, t: number) => { const k = `${p[0]},${p[1]},${t}`; let v = nho.get(k); if (v === undefined) nho.set(k, (v = chieu0(p, t))); return v; };      // chiếu mỗi điểm mỗi lúc MỘT lần
  const key = JSON.stringify([ds, duong, tren, duoi, giu, ds.map((m) => chieu(m.p, m.a)), duong.map((m) => chieu(m.den, m.a))]), co = SO.get(key); if (co) return co;
  type Da = { o: O; q: Pt; m: MucGhim }; let xong: Da[] = [], R: (O | null)[] = ds.map(() => null), tong = 0; const U = [0.02, 0.5, 0.98];
  const nhoLuc = new Map<string, number[]>(), luc = (m: { a: number; b: number }, z: { a: number; b: number }) => { const k = `${m.a},${m.b},${z.a},${z.b}`; let v = nhoLuc.get(k); if (!v) nhoLuc.set(k, (v = tinhLuc(m, z))); return v; };
  const tinhLuc = (m: { a: number; b: number }, z: { a: number; b: number }) => { const t0 = Math.max(m.a, z.a), t1 = Math.min(m.b, z.b); return t1 <= t0 ? [] : U.map((u) => t0 + (t1 - t0) * u); };
  const oGhim = (g: Pt, an?: string): O => ({ x: g[0] - 34, y: g[1] - (an ? 12 : CAO_GHIM), w: 68, h: an ? 22 : CAO_GHIM });
  const thu = ds.map((_, i) => i).sort((i, j) => (ds[j].anh ? 1 : 0) - (ds[i].anh ? 1 : 0) || ds[i].a - ds[j].a);     // khung ảnh lớn xếp trước
  // chữ trên đường nối = chuỗi ô vuông nhỏ bám theo đường (chữ nghiêng không bị tính thành một hộp lớn)
  const nhoChu = new Map<string, O[]>();
  const oChu = (m: MucDuong, cong: number, vi: number, t: number): O[] => { const k = `${duong.indexOf(m)},${cong},${vi},${t}`; let v = nhoChu.get(k); if (!v) nhoChu.set(k, (v = tinhChu(m, cong, vi, t))); return v; };
  const tinhChu = (m: MucDuong, cong: number, vi: number, t: number): O[] => {
    const p = chieu(m.tu, t), q = chieu(m.den, t); if (!p || !q || !m.chu) return []; const tw = textW(m.chu, 27, "800"), P = Array.from({ length: 41 }, (_, i) => bez(p, q, cong, i / 40)); let D = 0; const cd = [0]; for (let i = 1; i < 41; i++) { D += Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]); cd.push(D); }
    const g = bez(p, q, cong, vi); if (!docDuong(tw, D)) return [{ x: g[0] - tw / 2 - 24, y: g[1] - 25, w: tw + 48, h: 50 }];
    const g0 = Math.max(tw / 2 + 30, Math.min(D - tw / 2 - 30, D * vi)), n = Math.ceil(tw / 40) + 1; return Array.from({ length: n + 1 }, (_, k) => { const l = g0 - tw / 2 - 10 + ((tw + 20) * k) / n; let i = 0; while (i < 39 && cd[i + 1] < l) i++; const u = (l - cd[i]) / (cd[i + 1] - cd[i] || 1); return { x: P[i][0] + (P[i + 1][0] - P[i][0]) * u - 27, y: P[i][1] + (P[i + 1][1] - P[i][1]) * u - 27, w: 54, h: 54 }; });
  };
  const oDuoi = (z: { o: O; q: Pt; m: MucGhim }, g: Pt): O | null => (z.m.anh && z.o.y + z.o.h < z.q[1] ? { x: g[0] - 24, y: g[1] - (z.q[1] - z.o.y - z.o.h), w: 48, h: z.q[1] - z.o.y - z.o.h } : null);     // đuôi khung ảnh cũng là vật cản
  let d: Xep["d"] = duong.map((m) => ({ cong: m.cong ?? 0.2, vi: 0.5 })), datDuong: number[] = [];
  const xepDuong = () => duong.forEach((m, i) => {
    const c0 = m.cong ?? 0.2; if (m.chu) { let best = 1e15; for (const cong of [c0, -c0, c0 * 1.8, -c0 * 1.8]) for (const vi of [0.5, 0.42, 0.58, 0.34, 0.66, 0.27, 0.73]) {
      let c = Math.abs(vi - 0.5) * 60 + (cong === c0 ? 0 : 25);
      for (const t of luc(m, m)) for (const o of oChu(m, cong, vi, t)) {
        c += (Math.max(0, SAFE.l - 20 - o.x) + Math.max(0, o.x + o.w - SAFE.r - 20) + Math.max(0, tren - o.y) + Math.max(0, o.y + o.h - duoi)) * 20;
        ds.forEach((z) => { if (z.b <= t || z.a > t) return; const g = chieu(z.p, t); if (g) { const v = de(o, oGhim(g, z.anh), 6); if (v > 0) c += 700 + v; } });
        for (const z of xong) { if (z.m.b <= t || z.m.a > t) continue; const g = chieu(z.m.p, t); if (!g) continue; const v = de(o, { ...z.o, x: z.o.x + g[0] - z.q[0], y: z.o.y + g[1] - z.q[1] }, 10); if (v > 0) c += 1200 + v; }
        for (const k of datDuong) if (duong[k].b > t && duong[k].a <= t && oChu(duong[k], d[k].cong, d[k].vi, t).some((z) => cat(o, z))) c += 900;
      }
      if (c < best) { best = c; d[i] = { cong, vi }; } } }
    datDuong.push(i);
  });
  const xep = (thuTu: number[]) => {                                    // xếp một lượt theo thứ tự cho trước
  xong = []; R = ds.map(() => null); tong = 0; d = duong.map((m) => ({ cong: m.cong ?? 0.2, vi: 0.5 })); datDuong = []; let daDuong = false;
  for (const i of thuTu) {
    if (!daDuong && !ds[i].anh) { daDuong = true; xepDuong(); }          // khung ảnh → chữ trên đường nối → nhãn
    const m = ds[i], q = chieu(m.p, m.a); if (!q || q[0] < MEP[0] + 20 || q[0] > MEP[1] - 20 || q[1] < MEP[2] + 20 || q[1] > (KHUNG ? MEP[3] : H - 420)) continue;      // điểm ngoài khung lúc hiện → không đặt callout lơ lửng
    const s = m.anh ? { w: m.w ?? 340, h: caoAnh(m.w ?? 340) } : coNhan(m.ten, m.dan), cach = m.anh ? DUOI : CAO_GHIM; let tot: O | null = null, best = 1e15;
    const cua = luc(m, m).map((t) => chieu(m.p, t)).filter(Boolean) as Pt[];
    for (const dy of [0, 34, 74, 120, 180, 250, 330, 420, -1, -40, -90, -160, -240]) for (const dx of [0, -30, 30, -60, 60, -95, 95, -130, 130, -210, 210, -300, 300, -400, 400]) {
      const o: O = { x: Math.max(SAFE.l, Math.min(SAFE.r - s.w, q[0] - s.w / 2 + dx)), y: dy >= 0 ? q[1] - cach - s.h - dy : q[1] + (m.anh ? DUOI : 26) - dy, w: s.w, h: s.h };
      let c = Math.abs(o.x + s.w / 2 - q[0]) * 0.6 + Math.abs(dy) * 1.1 + (dy < 0 ? 90 : 0);
      if (m.anh && (q[0] < o.x + 30 || q[0] > o.x + s.w - 30)) c += 900;                      // đuôi khung ảnh phải chỉ xuống gần thẳng
      for (const g of cua) { const x = o.x + g[0] - q[0], y = o.y + g[1] - q[1]; c += (Math.max(0, SAFE.l - 20 - x) + Math.max(0, x + s.w - SAFE.r - 20) + Math.max(0, tren - y) + Math.max(0, y + s.h - duoi)) * 40; }
      if (c >= best) continue;                                         // đã tệ hơn cách đang có → khỏi tính tiếp
      for (const V of giu) { let n = 0; for (const z of V) { const g = chieu(z, m.a); if (g && g[0] > o.x - 6 && g[0] < o.x + o.w + 6 && g[1] > o.y - 6 && g[1] < o.y + o.h + 6) n++; } c += (n / V.length) * 1300; }      // không che lô đất / vùng đang khoanh
      ds.forEach((n, j) => { if (j === i) return; for (const t of luc(m, n)) { const g = chieu(m.p, t), h = chieu(n.p, t); if (!g || !h) continue; const A = { ...o, x: o.x + g[0] - q[0], y: o.y + g[1] - q[1] }; const v = de(A, oGhim(h, n.anh), 8); if (v > 0) c += 2500 + v; } });
      for (const z of xong) for (const t of luc(m, z.m)) {
        const a1 = chieu(m.p, t), b1 = chieu(z.m.p, t); if (!a1 || !b1) continue;
        const A = { ...o, x: o.x + a1[0] - q[0], y: o.y + a1[1] - q[1] }, B = { ...z.o, x: z.o.x + b1[0] - z.q[0], y: z.o.y + b1[1] - z.q[1] }, v = de(A, B); if (v > 0) c += 6000 + v;
        const v2 = de(B, oGhim(a1, m.anh), 8); if (v2 > 0) c += 1500 + v2 * 0.2;
        const D1 = oDuoi(z, b1); if (D1) { const v3 = de(A, D1, 6); if (v3 > 0) c += 5000 + v3; }
      }
      if (c >= best) continue;
      if (daDuong) datDuong.forEach((k) => { for (const t of luc(m, duong[k])) { const g = chieu(m.p, t); if (!g) continue; const A = { ...o, x: o.x + g[0] - q[0], y: o.y + g[1] - q[1] }; for (const z of oChu(duong[k], d[k].cong, d[k].vi, t)) { const v = de(A, z, 8); if (v > 0) c += 1500 + v; }
        const p1 = chieu(duong[k].tu, t), p2 = chieu(duong[k].den, t); if (p1 && p2) for (let u = 0.04; u < 0.97; u += 0.04) { const e = bez(p1, p2, d[k].cong, u); if (e[0] > A.x && e[0] < A.x + A.w && e[1] > A.y && e[1] < A.y + A.h) c += 45; } } });
      if (!m.anh) {                                                   // dây nối nhãn – ghim không băng qua khối khác / chữ trên đường
        const px = q[0], py = q[1] - 59, ex = Math.max(o.x + 18, Math.min(o.x + o.w - 18, px)), ey = o.y + o.h < py ? o.y + o.h : o.y > py ? o.y : o.y + o.h / 2, can: O[] = [...xong.map((z) => z.o), ...datDuong.flatMap((k) => (duong[k].b > m.a && m.b > duong[k].a ? oChu(duong[k], d[k].cong, d[k].vi, m.a) : [])), ...ds.flatMap((z, j) => { const g = j !== i && z.b > m.a && m.b > z.a ? chieu(z.p, m.a) : null; return g ? [oGhim(g, z.anh)] : []; })];
        if (Math.hypot(ex - px, ey - py) > 50) for (const z of can) if ([0.15, 0.3, 0.45, 0.6, 0.75, 0.9].some((u) => { const x = px + (ex - px) * u, y = py + (ey - py) * u; return x > z.x - 6 && x < z.x + z.w + 6 && y > z.y - 6 && y < z.y + z.h + 6; })) c += 2300;
      }
      if (c < best) { best = c; tot = o; }
    }
    if (tot) { R[i] = tot; tong += best; xong.push({ o: tot, q, m }); }
  }
  if (!daDuong) xepDuong();
  };
  // nhãn xếp trước hay giành chỗ của nhãn xếp sau → thử nhiều thứ tự, giữ cách ít va chạm nhất
  const anh = thu.filter((i) => ds[i].anh), nhan = thu.filter((i) => !ds[i].anh), thuTu: number[][] = []; let r: Xep = { o: R, d }, it = 1e15;
  for (const g of [nhan, [...nhan].reverse()]) for (let k = 0; k < Math.max(1, Math.min(6, nhan.length)); k++) thuTu.push([...(k % 2 ? [...anh].reverse() : anh), ...g.slice(k), ...g.slice(0, k)]);
  for (const g of thuTu) { xep(g); if (tong < it - 1) { it = tong; r = { o: R, d }; } if (it < 60 * ds.length) break; } SO.set(key, r); return r;
};
/** NHÓM callout hiện cùng cảnh: khung ảnh (có `anh`) + nhãn ghim + đường nối, tự dàn chỗ. tren / duoi: vùng được đặt (dưới tiêu đề / thẻ, trên phụ đề) */
export const CumGhim: React.FC<{ t: number; ds: MucGhim[]; duong?: MucDuong[]; chieu: (p: Pt, t: number) => Pt | null; tren?: number; duoi?: number; accent?: string; giu?: Pt[][] }> = ({ t, ds, duong = [], chieu, tren = SAFE.t + 200, duoi = 1270, accent, giu }) => {
  const X = danGhim(ds, duong, chieu, tren, duoi, giu);
  return <>
    {duong.map((m, i) => { const p = chieu(m.tu, t), q = chieu(m.den, t); return p && q && t >= m.a && t <= m.b ? <DuongNoi key={`d${i}`} tu={p} den={q} chu={m.chu} mau={m.mau ?? MAU_VUNG[i % MAU_VUNG.length]} t={t} a={m.a} b={m.b} cong={X.d[i].cong} vi={X.d[i].vi} /> : null; })}
    {ds.map((m, i) => { if (t < m.a || t > m.b) return null; const p = chieu(m.p, t), p0 = chieu(m.p, m.a), o0 = X.o[i]; if (!p || !p0 || !o0) return <i key={i} data-ghim-mat={m.ten} />;      // điểm ngoài vùng nhìn thấy → bước soát báo tên
      const mep = Math.max(0, Math.min(1, Math.min(p[0] - MEP[0] - 6, MEP[1] - 6 - p[0], p[1] - MEP[2], MEP[3] - p[1]) / 44)); if (mep <= 0) return null;   // ghim trôi ra mép khung → cả cụm mờ đi, không để nhãn lơ lửng
      return <div key={i} style={{ position: "absolute", inset: 0, opacity: mep }}>{m.anh ? <KhungAnh p={p} p0={p0} o0={o0} src={m.anh} title={m.ten} kicker={m.dan} accent={m.accent ?? accent} t={t} a={m.a} b={m.b} w={m.w ?? 340} /> : <NhanGhim p={p} p0={p0} o0={o0} ten={m.ten} dan={m.dan} icon={m.icon} accent={m.accent} t={t} a={m.a} b={m.b} />}</div>; })}
  </>;
};
