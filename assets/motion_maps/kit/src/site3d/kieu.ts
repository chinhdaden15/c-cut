import mauJ from "./mau.json";
import { GRADS } from "../lib";
import { CUTS, Look, RISE, UNITS } from "./engine";
import { Theme3 } from "./ui";
// DANH MỤC KIỂU — tên dùng trong video.json. Thứ tự mảng = số trong bộ dựng.
export const MO = ["tia_sang", "dong_song", "vong_loang", "rem_sang", "duong_vang", "may_re"] as const;
export const THAP = RISE, TANG = CUTS, CAN = UNITS;
export const CHU = ["tung_chu", "truot_khe", "mo_giua", "lat_chu", "net_to", "nhoe_ro"] as const;
export const THE = ["mo_ngang", "gap_xuong", "ve_vien", "bat_nay", "dai_mau"] as const;
export const SO = ["cay", "luoi_lat", "cot_chong", "thanh_do"] as const;
export const MAY = ["xoay_vong", "luon", "nang_can", "lui_ra", "luot_ngang"] as const;
export type Kieu = { mo: string; thap: string; tang: string; can: string; chu: string; the: string; so: string; may: string };
export const KIEU0: Kieu = { mo: "tia_sang", thap: "lap_khoi", tang: "nhac_len", can: "vien_vang", chu: "tung_chu", the: "mo_ngang", so: "cay", may: "xoay_vong" };
export const ix = (L: readonly string[], v: string) => Math.max(0, L.indexOf(v));

export type Mau = { id: string; ten: string; chinh: string; troi: string; main: string; hi: string; box: [string, string]; box2: [string, string]; g1: string; gl1: string; g2: string; gl2: string; scrim: number[]; panel: [string, string]; look: Look };
export const MAU = mauJ as unknown as Mau[];
export const mau = (id: string) => MAU.find((m) => m.id === id) ?? MAU[0];
export type ThemeX = Theme3 & { box2: [string, string]; g1: string; g2: string; scrim: number[]; panel: [string, string]; look: Look };
/** bộ màu → theme cho cảnh 3D, chữ và thẻ (đăng ký luôn hai gradient chữ) */
export const themeOf = (id: string): ThemeX => { const m = mau(id); GRADS[`${m.id}1`] = [m.g1, m.gl1]; GRADS[`${m.id}2`] = [m.g2, m.gl2]; return { main: m.main, hi: m.hi, box: m.box, box2: m.box2, grad: `${m.id}1`, g1: `${m.id}1`, g2: `${m.id}2`, scrim: m.scrim, panel: m.panel, look: { ...m.look, eve: 0.75 } }; };
