import { loadFont } from "@remotion/fonts";
import { measureText } from "@remotion/layout-utils";
import React from "react";
import { Easing, interpolate, staticFile } from "remotion";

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
