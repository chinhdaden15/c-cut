import { loadFont } from "@remotion/fonts";
import { measureText } from "@remotion/layout-utils";
import React from "react";
import { Easing, interpolate, staticFile } from "remotion";
import mauJ from "./mau.json";

export const FPS = 30;
export const FONT = "Be Vietnam Pro";
/** vùng an toàn chung TikTok + Facebook/Instagram Reels (khung 1080×1920): né thanh trên, cột nút phải, chú thích + nút dưới */
export const SAFE = { l: 60, r: 960, t: 210, b: 1480 };
export const f = (s: number) => Math.round(s * FPS);

loadFont({ family: FONT, url: staticFile("fonts/BeVietnamPro-Medium.ttf"), weight: "500" });
loadFont({ family: FONT, url: staticFile("fonts/BeVietnamPro-Bold.ttf"), weight: "700" });
loadFont({ family: FONT, url: staticFile("fonts/BeVietnamPro-ExtraBold.ttf"), weight: "800" });

/** BỘ CHỮ TIÊU ĐỀ chung mọi skill: chữ chính ANTON in hoa gradient dọc + glow mềm cùng tông, chữ dẫn PLAYFAIR nghiêng — không vạch ngắn */
export const DISPLAY = "Anton";
export const SERIF = "Playfair Display";
loadFont({ family: DISPLAY, url: staticFile("fonts/Anton-Regular.ttf"), weight: "400" });
loadFont({ family: SERIF, url: staticFile("fonts/PlayfairDisplay-Italic-VF.ttf"), weight: "400 900", style: "italic" });
export const GRADS: Record<string, [string, string]> = {          // [gradient, màu glow]
  gold: ["linear-gradient(180deg, #fffbe6 6%, #ffe066 38%, #ffb300 72%, #ff7a00 100%)", "rgba(255,179,0,0.55)"],
  red: ["linear-gradient(180deg, #fff1f2 6%, #ff8fa3 38%, #ff3b5c 72%, #e0003c 100%)", "rgba(255,59,92,0.55)"],
  teal: ["linear-gradient(180deg, #f0fdfa 6%, #7ff5e0 38%, #22d3c5 72%, #0ea5a0 100%)", "rgba(34,211,197,0.5)"],
  violet: ["linear-gradient(180deg, #f5f3ff 6%, #c4b5fd 40%, #8b5cf6 100%)", "rgba(139,92,246,0.55)"],
  blue: ["linear-gradient(180deg, #F4F7FF 6%, #B3CBFF 38%, #5B8CFF 72%, #2A5CF0 100%)", "rgba(91,140,255,0.55)"],
  green: ["linear-gradient(180deg, #f0fdf4 6%, #a7f3c0 38%, #4ade80 72%, #16a34a 100%)", "rgba(74,222,128,0.5)"],
};
/** màu chữ tiêu đề của video này do app ghi (src/mau.json, từ bộ kiểu của dự án): "gold" mặc định đổi theo màu đó; "vang" luôn là vàng */
export const MAU_VIDEO = mauJ as { acc?: string; grad?: string; glow?: string; cu?: boolean; ghim?: Record<string, number> };
GRADS.vang = GRADS.gold;
if (MAU_VIDEO.grad) GRADS.gold = [MAU_VIDEO.grad, MAU_VIDEO.glow ?? "rgba(255,179,0,0.55)"];
/** style chữ chính: Anton IN HOA, gradient dọc, glow cùng tông + bóng tối để nổi trên bản đồ */
export const gradText = (g = "gold"): React.CSSProperties => {
  const [bg, gl] = GRADS[g] ?? GRADS.gold;
  return { fontFamily: DISPLAY, fontWeight: 400, textTransform: "uppercase", letterSpacing: "0.012em", paddingTop: "0.36em", marginTop: "-0.36em", paddingBottom: "0.32em", marginBottom: "-0.32em" /* hộp tô màu trùm hết dấu tiếng Việt */, backgroundImage: bg.replace(/([\d.]+)%/g, (_, p) => `${(0.36 + (Number(p) / 100) * 1.42).toFixed(3)}em`) /* mốc theo cỡ chữ: hộp nới cho dấu mà dải màu đứng yên */, WebkitBackgroundClip: "text", backgroundClip: "text", color: "transparent", textShadow: "none", filter: `drop-shadow(0 0 8px ${gl}) drop-shadow(0 8px 24px rgba(0,0,0,0.7))` };
};
/** chữ dẫn: Playfair nghiêng trắng */
export const leadText: React.CSSProperties = { fontFamily: SERIF, fontStyle: "italic", fontWeight: 500, color: "rgba(255,255,255,0.94)", textShadow: "0 3px 14px rgba(0,0,0,0.8)" };
/** cỡ lớn nhất ≤ max để chữ Anton IN HOA lọt width */
export const fitDisplay = (text: string, width: number, max: number) => {
  const w = measureText({ text: text.toUpperCase(), fontFamily: DISPLAY, fontSize: max, fontWeight: "400", letterSpacing: "0.012em" }).width;
  return w <= width ? max : Math.floor((max * width) / w);
};

/** ===== khoảng cách chữ đo theo MỰC thật (cùng luật mọi skill): dòng nhỏ đứng sát chữ chính thành một cụm, dấu không đè nhau ===== */
type Phong = "chinh" | "dan" | "than";                                // Anton IN HOA | Playfair nghiêng | Be Vietnam
export type Manh = { text: string; size: number; phong: Phong; dam?: number; gian?: number; x?: number };
const PH: Record<Phong, (m: Manh) => string> = {
  chinh: (m) => `400 ${m.size}px ${DISPLAY}`, dan: (m) => `italic ${m.dam ?? 500} ${m.size}px "${SERIF}"`, than: (m) => `${m.dam ?? 800} ${m.size}px "${FONT}"`,
};
const Q = 0.5;                                                        // đo ở nửa cỡ cho nhanh
let bang: CanvasRenderingContext2D | null = null;
const nho = new Map<string, { w: number; tren: number[]; duoi: number[] }>();
const but = (m: Manh, q = 1) => {
  bang = bang ?? document.createElement("canvas").getContext("2d", { willReadFrequently: true })!;
  bang.font = PH[m.phong]({ ...m, size: m.size * q });
  (bang as unknown as { letterSpacing: string }).letterSpacing = `${(m.gian ?? (m.phong === "chinh" ? 0.012 : 0)) * m.size * q}px`;
  return bang;
};
/** đường viền mực trên / dưới của một hàng chữ theo từng cột, gốc = chân chữ, dương = xuống */
const vien = (hang: Manh[]) => {
  const key = JSON.stringify(hang); const co = nho.get(key); if (co) return co;
  const ms = hang.map((m) => ({ ...m, text: m.phong === "chinh" ? m.text.toUpperCase() : m.text }));
  const S = Math.max(...ms.map((m) => m.size)) * Q, le = Math.ceil(S);
  const w = Math.max(...ms.map((m) => (m.x ?? 0) * Q + but(m, Q).measureText(m.text).width)), W = Math.ceil(w) + 2 * le, H = Math.ceil(S * 3), ch = Math.ceil(S * 2);
  const c = but(ms[0], Q); c.canvas.width = W; c.canvas.height = H;
  ms.forEach((m) => { const d = but(m, Q); d.fillStyle = "#fff"; d.textBaseline = "alphabetic"; d.fillText(m.text, le + (m.x ?? 0) * Q, ch); });
  const px = c.getImageData(0, 0, W, H).data, tren = new Array(W).fill(Infinity), duoi = new Array(W).fill(-Infinity);
  for (let x = 0; x < W; x++) for (let y = 0; y < H; y++) if (px[(y * W + x) * 4 + 3] > 110) { tren[x] = Math.min(tren[x], (y - ch) / Q); duoi[x] = Math.max(duoi[x], (y + 1 - ch) / Q); }
  const r = { w: W, tren, duoi }; nho.set(key, r); return r;
};
/** chân chữ nằm cách mép trên hộp dòng cao lh px bao nhiêu */
const chan = (m: Manh, lh: number) => { const k = but(m).measureText("H"); return (lh - k.fontBoundingBoxAscent - k.fontBoundingBoxDescent) / 2 + k.fontBoundingBoxAscent; };
/** marginTop của hàng dưới để mực hai hàng cách nhau đúng ho px. lhTren / lhDuoi: chiều cao hộp dòng (px) */
export const satDuoi = (tren: Manh[], lhTren: number, duoi: Manh[], lhDuoi: number, ho: number, canh: "giua" | "trai" = "giua") => {
  const a = vien(tren), b = vien(duoi), dx = canh === "giua" ? Math.round((a.w - b.w) / 2) : Math.round((Math.max(...tren.map((m) => m.size)) - Math.max(...duoi.map((m) => m.size))) * Q);
  const noi = Math.max(3, Math.round(Math.max(...tren.map((m) => m.size)) * 0.04 * Q)); let c = -Infinity;
  for (let x = 0; x < b.w; x++) if (b.tren[x] < Infinity) for (let d = -noi; d <= noi; d++) { const v = a.duoi[x + dx + d]; if (v > -Infinity) c = Math.max(c, v - b.tren[x]); }
  if (c === -Infinity) c = Math.max(...a.duoi) - Math.min(...b.tren);     // hai hàng không cột nào trùng nhau
  return Math.round(c + ho - (lhTren - chan(tren.reduce((p, m) => (m.size > p.size ? m : p)), lhTren)) - chan(duoi[0], lhDuoi));
};
export const HO = 0.24;                                               // khoảng hở = 0,24 cỡ chữ của dòng nhỏ

export const OUT = Easing.bezier(0.16, 1, 0.3, 1);
export const INOUT = Easing.bezier(0.87, 0, 0.13, 1);
/** vào nhanh rồi dừng êm, KHÔNG nảy quá đích (trước đây nảy 1.56 → chữ / thẻ to nhỏ giật; giữ tên cũ để bản dựng cũ dùng được) */
export const BACK = Easing.bezier(0.22, 1, 0.36, 1);
/** mờ dần đều tay (OUT / INOUT đổi gần hết trong 2–3 khung → nhìn như bật tắt) */
export const MEM = Easing.bezier(0.4, 0, 0.3, 1);

/** neo chữ / thẻ bám bản đồ tại (x, y) px: dời bằng transform có góc xoay cực nhỏ → trình duyệt không làm tròn chân chữ theo từng px
 *  (dùng left / top thì nhãn rung 4–5–4–5 px khi máy quay trượt) */
export const neo = (x: number, y: number, them = ""): React.CSSProperties => ({ position: "absolute", left: 0, top: 0, transform: `translate(${x.toFixed(3)}px, ${y.toFixed(3)}px) rotate(0.02deg) ${them}`, transformOrigin: "0 0", willChange: "transform" });

const C = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

/** 0→1 trong [a, a+d] giây */
export const prog = (t: number, a: number, d: number, ease = OUT) =>
  interpolate(t, [a, a + d], [0, 1], { ...C, easing: ease });

/** hiện trong cửa sổ [a,b] với fade vào/ra */
export const win = (t: number, a: number, b: number, fi = 0.25, fo = 0.25) =>
  Math.min(prog(t, a, fi >= 0.1 ? Math.max(0.3, fi) : fi, MEM), 1 - prog(t, b - fo, fo, MEM));

export const lerp = (a: number, b: number, p: number) => a + (b - a) * p;

/** Cỡ chữ lớn nhất ≤ max sao cho text nằm gọn trong width (không bao giờ tràn khung) */
export const fitSize = (text: string, width: number, max: number, weight: "500" | "700" | "800" = "800", letterSpacing = 0) => {
  const w = measureText({ text, fontFamily: FONT, fontSize: max, fontWeight: weight, letterSpacing: `${letterSpacing}em` }).width;
  return w <= width ? max : Math.floor((max * width) / w);
};

export const glass: React.CSSProperties = {
  background: "linear-gradient(135deg, rgba(255,255,255,0.15), rgba(255,255,255,0.04))",
  border: "2px solid rgba(255,255,255,0.22)",
  boxShadow: "0 30px 60px rgba(4,4,20,0.45), inset 0 1px 0 rgba(255,255,255,0.35)",
  backdropFilter: "blur(22px)",
};

/** bề rộng thật của chữ (đo bằng font) */
export const textW = (text: string, size: number, weight: "500" | "700" | "800" = "800", letterSpacing = 0) =>
  measureText({ text, fontFamily: FONT, fontSize: size, fontWeight: weight, letterSpacing: `${letterSpacing}em` }).width;
