import React from "react";
import { AbsoluteFill } from "remotion";
import { MEM, prog } from "../lib";

// Chuyển cảnh BẢN ĐỒ ↔ MOTION GRAPHIC (2026-12-28, thay kiểu loé trắng + cắt thẳng bị chê "giật", "vội"):
// bản đồ tiến nhẹ + mờ + tối dần TRONG LÚC cảnh MG hiện lên; ra thì ngược lại. Không loé, không vệt sáng.

export const T_CHUYEN = 0.7;
/** ảnh / nhãn cuối trên bản đồ hiện trọn vẹn ít nhất chừng này giây rồi mới sang MG */
export const GIU = 1.6;

/** mốc vào cảnh MG: không sớm hơn lúc ảnh (PinPhoto hiện từ `hien`) đã xem được đủ GIU giây */
export const sauAnh = (moc: number, hien: number, giu = GIU) => Math.max(moc, hien + 0.6 + giu);

/** độ hiện của cảnh MG trong [a, b]: mờ dần thật (0,7 giây vào, 0,6 giây ra) */
export const moMG = (t: number, a: number, b: number) => Math.min(prog(t, a, T_CHUYEN, MEM), 1 - prog(t, b - 0.1, 0.6, MEM));

/** bọc TOÀN BỘ lớp bản đồ (ảnh vệ tinh, đường, nhãn, tiêu đề, thẻ): lùi vào trong khi một cảnh MG đang lên */
export const NenMap: React.FC<{ t: number; mg: [number, number][]; children: React.ReactNode }> = ({ t, mg, children }) => {
  // hai cảnh MG liền nhau gộp làm một khoảng, bản đồ không hé ra ở chỗ nối
  const lien = [...mg].sort((x, y) => x[0] - y[0]).reduce<[number, number][]>((r, [a, b]) => {
    const c = r[r.length - 1];
    if (c && a - c[1] < 0.5) c[1] = Math.max(c[1], b); else r.push([a, b]);
    return r;
  }, []);
  const k = Math.max(0, ...lien.map(([a, b]) => moMG(t, a, b)));
  // MG che kín thì chỉ ẩn, KHÔNG gỡ ra: gỡ rồi gắn lại làm bản đồ trống ở khung đầu lúc quay về
  if (k >= 1) return <AbsoluteFill style={{ visibility: "hidden" }}>{children}</AbsoluteFill>;
  return <AbsoluteFill style={k > 0 ? { transform: `scale(${1 + 0.06 * k})`, filter: `blur(${(12 * k).toFixed(2)}px) brightness(${(1 - 0.45 * k).toFixed(3)})` } : undefined}>{children}</AbsoluteFill>;
};

/** cảnh MG toàn màn: đặt SAU NenMap. noi = ngay sau là một cảnh MG khác (cảnh này nằm yên cho cảnh sau mờ lên đè, không mờ ra) */
export const CanhMG: React.FC<{ t: number; a: number; b: number; noi?: boolean; children: React.ReactNode }> = ({ t, a, b, noi, children }) => {
  const o = noi ? (t < b + T_CHUYEN ? prog(t, a, T_CHUYEN, MEM) : 0) : moMG(t, a, b);
  if (o <= 0) return null;
  // lúc rời đi: chữ cũ nhoè + tối nhanh, không chồng rõ nét lên chữ của cảnh sau / bản đồ
  const ra = Math.min(1, 1.7 * prog(t, noi ? b : b - 0.1, noi ? T_CHUYEN : 0.6, MEM));
  return <AbsoluteFill style={{ opacity: o, ...(ra > 0 ? { filter: `blur(${(16 * ra).toFixed(2)}px) brightness(${(1 - (noi ? 0.6 : 0.2) * ra).toFixed(3)})` } : {}) }}>{children}</AbsoluteFill>;
};
