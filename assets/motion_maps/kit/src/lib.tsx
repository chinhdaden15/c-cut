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

export const OUT = Easing.bezier(0.16, 1, 0.3, 1);
export const INOUT = Easing.bezier(0.87, 0, 0.13, 1);
export const BACK = Easing.bezier(0.34, 1.56, 0.64, 1);

const C = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

/** 0→1 trong [a, a+d] giây */
export const prog = (t: number, a: number, d: number, ease = OUT) =>
  interpolate(t, [a, a + d], [0, 1], { ...C, easing: ease });

/** hiện trong cửa sổ [a,b] với fade vào/ra */
export const win = (t: number, a: number, b: number, fi = 0.25, fo = 0.25) =>
  Math.min(prog(t, a, fi, OUT), 1 - prog(t, b - fo, fo, INOUT));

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
