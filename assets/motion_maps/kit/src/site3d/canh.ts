import { interpolate } from "remotion";
import { INOUT, OUT, prog, win } from "../lib";
import { Cam3, cam3At, FH, hull, P2, Plan, projector3, Site, SiteState, towerPt } from "./engine";
import { CAN, ix, Kieu, MAY, TANG, THAP } from "./kieu";
import { theSize } from "./motion";
// KHUÔN CẢNH: đọc video.json → đường máy quay + trạng thái cảnh 3D + chỗ đặt thẻ. Không cần viết mã cho từng dự án.
export type TheJ = { o: string | [number, number, number]; dan: string; chinh: string; xa?: string; nhan?: boolean; anh?: string };
export type SoJ = { v: number; le?: number; don_vi: string; nhan: string };
export type Canh = { loai: "vi_tri" | "lo_dat" | "thap" | "tien_ich" | "ngay_dem" | "mat_bang" | "can_ho" | "tong_quan"; tu: number; dan?: string[]; chinh?: string; duoi?: string; vang?: boolean; the?: TheJ[]; so?: SoJ[]; toa?: number; tang?: number; can?: string[]; gio?: [number, number]; may?: Partial<Cam3>; goc?: string };
export type VideoJ = { du_an: string; mau: string; kieu: Kieu; dai: number; huong?: number; canh: Canh[]; loi?: { tu: number; den: number; chu: string }[]; ghi_chu?: string; chu_dat?: { chu: string; o: P2; co: number; huong: number }[] };

const lk = (t: number, a: number[], b: number[]) => interpolate(t, a, b, { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
const D2R = Math.PI / 180; const box = (P: P2[]) => { const f = (i: number) => [Math.min(...P.map((q) => q[i])), Math.max(...P.map((q) => q[i]))]; const [x0, x1] = f(0), [y0, y1] = f(1); const c: P2 = [(x0 + x1) / 2, (y0 + y1) / 2]; return { c, r: Math.max(...P.map((q) => Math.hypot(q[0] - c[0], q[1] - c[1]))) }; };
const VW = 0.3015; // bề ngang thấy được / khoảng cách máy (ống kính 30°, khung 9:16)

/** khung bao mặt bằng trên màn hình: thẻ căn hộ ưu tiên đứng ngoài, không che mặt bằng */
const PJBox = (K: Kich, toa: number[], z0: number, z1: number) => (t: number) => { const pj = projector3(K.camAt(t)); const Q = toa.flatMap((i) => { const T = K.site.towers[i]; return (T.foot ?? K.plan.footprint).flatMap((q) => { const w = towerPt(T, q); return [pj(w[0], w[1], z0 * FH), pj(w[0], w[1], z1 * FH)]; }); }).filter(Boolean) as P2[]; if (!Q.length) return [0, 0, 0, 0]; return [Math.min(...Q.map((q) => q[0])), Math.max(...Q.map((q) => q[0])), Math.min(...Q.map((q) => q[1])), Math.max(...Q.map((q) => q[1]))]; };
const trong = (p: P2[], x: number, y: number) => { let c = false; for (let i = 0, j = p.length - 1; i < p.length; j = i++) if (p[i][1] > y !== p[j][1] > y && x < ((p[j][0] - p[i][0]) * (y - p[i][1])) / (p[j][1] - p[i][1]) + p[i][0]) c = !c; return c; };
export class Kich {
  cam: (Cam3 & { t: number })[] = []; end: number[]; ours: number[]; lot; twr; H: number; beta: number; zone; tk: number; iTh: number; cards: { c: TheJ; at: [number, number, number]; a: number; b: number; big: number; dx: number; dy: number }[] = [];
  constructor(public v: VideoJ, public site: Site, public plan: Plan) {
    const C = v.canh; this.end = C.map((_, i) => C[i + 1]?.tu ?? v.dai); this.ours = site.towers.map((t, i) => (t.near ? -1 : i)).filter((i) => i >= 0);
    this.lot = box(site.lots[0].pts); const TP = this.ours.flatMap((i) => (site.towers[i].foot ?? plan.footprint).map((q) => towerPt(site.towers[i], q))); this.twr = TP.length ? box(TP) : this.lot; this.H = Math.max(20, ...this.ours.map((i) => site.towers[i].floors * FH)); this.zone = site.zone.length ? box(site.zone) : { c: this.lot.c, r: Math.max(this.lot.r * 2.6, 420) };
    this.beta = v.huong ?? this.nhinRo(this.nhinTuNuoc()); this.iTh = C.findIndex((c) => c.loai !== "vi_tri" && c.loai !== "lo_dat"); this.tk = this.iTh < 0 ? 1e9 : Math.max(0, C[this.iTh].tu - 1.3); if (this.iTh === 0) this.tk = -9;
    C.forEach((c, i) => this.may(c, i)); this.cam.sort((a, b) => a.t - b.t); this.dan();
  }
  /** hướng nhìn mặc định: đứng phía mặt nước gần nhất nhìn vào dự án */
  nhinTuNuoc() { const c = this.lot.c; let sx = 0, sy = 0, sw = 0; for (const w of this.site.water) for (const q of w) { const d = Math.hypot(q[0] - c[0], q[1] - c[1]); if (d > 700) continue; const k = 1 / (d * d + 900); sx += (c[0] - q[0]) * k; sy += (c[1] - q[1]) * k; sw += k; } return sw ? Math.atan2(sx, sy) / D2R : 15; }
  /** lệch khỏi hướng nhìn từ mặt nước vừa đủ để các tháp của dự án không che nhau */
  nhinRo(b0: number) { const T = this.ours.map((i) => (this.site.towers[i].foot ?? this.plan.footprint).map((q) => towerPt(this.site.towers[i], q))); if (T.length < 2) return b0; let best = { s: 1e9, b: b0 };
    const che = (b: number) => { const c = Math.cos(b * D2R), s = -Math.sin(b * D2R), I = T.map((f) => { const x = f.map((q) => q[0] * c + q[1] * s); return [Math.min(...x), Math.max(...x)]; }); let o = 0; for (let i = 0; i < I.length; i++) for (let j = 0; j < i; j++) o += Math.max(0, Math.min(I[i][1], I[j][1]) - Math.max(I[i][0], I[j][0])) / Math.min(I[i][1] - I[i][0], I[j][1] - I[j][0]); return o; };
    for (let d = -70; d <= 70; d += 5) { const s = Math.max(che(b0 + d - 8), che(b0 + d + 8)) + che(b0 + d) + Math.abs(d) / 110; if (s < best.s - 1e-6) best = { s, b: b0 + d }; } return best.b; }
  /** số điểm bị toà nhà che khi nhìn từ máy */
  khuat(cam: [number, number, number], P: [number, number, number][]) { const B = this.site.towers.map((t) => ({ h: t.floors * FH + 4, p: hull((t.foot ?? this.plan.footprint).map((q) => towerPt(t, q))) })); let n = 0;
    for (const q of P) { let hit = false; for (const o of B) { for (let u = 0.02; u < 0.985 && !hit; u += 0.02) { const x = cam[0] + (q[0] - cam[0]) * u, y = cam[1] + (q[1] - cam[1]) * u, h = cam[2] + (q[2] - cam[2]) * u; if (h < o.h && trong(o.p, x, y)) hit = true; } if (hit) break; } if (hit) n++; } return n; }
  /** giữ mọi tháp của dự án nằm gọn bề ngang khung */
  vuaNgang(c: Cam3): Cam3 { let k = c; for (let n = 0; n < 24; n++) { const pj = projector3(k); const X = this.ours.flatMap((i) => (this.site.towers[i].foot ?? this.plan.footprint).flatMap((q) => { const w = towerPt(this.site.towers[i], q); return [pj(w[0], w[1], 0), pj(w[0], w[1], this.site.towers[i].floors * FH)]; })).filter(Boolean) as P2[]; if (!X.length || (Math.min(...X.map((q) => q[0])) >= 36 && Math.max(...X.map((q) => q[0])) <= 1044)) break; k = { ...k, x: k.x + (this.twr.c[0] - k.x) * 0.25, y: k.y + (this.twr.c[1] - k.y) * 0.25, d: k.d * 1.012 }; } return k; }
  unitAt(toa: number, id: string, tang: number) { const u = this.plan.units.find((x) => x.id === id); if (!u) return null; const b = box(u.pts), w = towerPt(this.site.towers[toa], b.c); return { at: [w[0], w[1], tang * FH + 1] as [number, number, number], r: b.r, u }; }
  toaTang(i: number) { for (let j = i; j >= 0; j--) if (this.v.canh[j].loai === "mat_bang") return { toa: this.v.canh[j].toa ?? this.ours[0], tang: this.v.canh[j].tang !== undefined ? this.v.canh[j].tang! - 1 : Math.round(this.site.towers[this.ours[0]].floors / 2) }; return { toa: this.ours[0], tang: 12 }; }
  may(c: Canh, i: number) {
    const a = c.tu, b = this.end[i], T = Math.max(0.5, b - a), go = this.go(i); const L = this.lot, W = this.twr, H = this.H, B = this.beta; let s: Cam3, e: Cam3; const mode = ix(MAY, this.v.kieu.may); let big = true;
    const dT = Math.max(H * 4.5, (W.r * 2) / (VW * 0.82), 380); const h0 = H * 0.62;
    if (c.loai === "vi_tri") { const Z = this.zone, d = (2 * Z.r) / (VW * 0.9); s = { x: Z.c[0], y: Z.c[1], h: 0, d: d * 1.75, pitch: 6, bearing: B - 22 }; e = { x: Z.c[0] + (L.c[0] - Z.c[0]) * 0.35, y: Z.c[1] + (L.c[1] - Z.c[1]) * 0.35, h: 0, d: d * 0.86, pitch: 31, bearing: B - 2 }; big = false; this.cam.push({ t: a + T * 0.62, x: Z.c[0], y: Z.c[1], h: 0, d, pitch: 27, bearing: B - 10 }); }
    else if (c.loai === "lo_dat") { const d = Math.max(360, (2 * L.r) / (VW * 0.74)); s = { x: L.c[0], y: L.c[1], h: 0, d: d * 1.05, pitch: 36, bearing: B }; e = { x: L.c[0], y: L.c[1], h: 4, d: d * 0.95, pitch: 47, bearing: B + 6 }; }
    else if (c.loai === "thap") { s = { x: W.c[0], y: W.c[1], h: H * 0.22, d: dT * 0.98, pitch: 65, bearing: B + 6 }; e = { x: W.c[0], y: W.c[1], h: h0, d: dT, pitch: 75, bearing: B - 8 }; }
    else if (c.loai === "tien_ich") { const P = [...(c.the ?? []).map((x) => this.diem(x, i)).filter(Boolean).map((q) => [q![0], q![1]] as P2), W.c]; const m = box(P); const ex = (x: number, y: number) => { const q = P.map((p) => p[0] * x + p[1] * y); return Math.max(...q) - Math.min(...q); }; const xa = (vb: number) => Math.min(1750, Math.max(620, (ex(Math.cos(vb), -Math.sin(vb)) + 40) / (VW * 0.66), (ex(Math.sin(vb), Math.cos(vb)) * 0.54 + 40) / 0.19));
      const G = (c.the ?? []).map((x) => this.diem(x, i)).filter(Boolean) as [number, number, number][]; let best = { s: 1e9, g: B + 15 }; for (let o = -60; o <= 60; o += 10) { let s0 = Math.abs(o) / 60; for (const g of [B + 15 + o - 5, B + 15 + o + 5]) { const r = g * D2R, d = xa(r), sp = Math.sin(58 * D2R); s0 += this.khuat([m.c[0] - Math.sin(r) * d * sp, m.c[1] - Math.cos(r) * d * sp, d * Math.cos(58 * D2R)], G.map((q) => [q[0], q[1], q[2] + 1])); } if (s0 < best.s - 1e-6) best = { s: s0, g: B + 15 + o }; }      // xoay tới khi không điểm nào bị toà che
      const d = xa(best.g * D2R); s = { x: m.c[0], y: m.c[1], h: 0, d, pitch: 57, bearing: best.g - 5 }; e = { ...s, d: d * 0.95, pitch: 59, bearing: best.g + 5 }; big = false; }
    else if (c.loai === "mat_bang" || c.loai === "can_ho") { const { toa, tang } = this.toaTang(i), t = this.site.towers[toa], F = (t.foot ?? this.plan.footprint).map((q) => towerPt(t, q)), z = tang * FH; let P = F, k = 0.76, close = false;
      if (c.loai === "can_ho") { const U = (c.can ?? []).flatMap((id) => (this.plan.units.find((x) => x.id === id)?.pts ?? []).map((q) => towerPt(t, q))); if (U.length) { P = U; k = 0.74; close = true; } }
      const v = this.gocThoang(toa, P, z, k, close); const m = box(P); s = { x: m.c[0], y: m.c[1], h: z, d: v.d * 1.04, pitch: v.pitch + (close ? 0 : 2), bearing: v.g - (close ? 2 : 5) }; e = { ...s, d: v.d * 0.95, pitch: v.pitch - (close ? -2 : 1), bearing: v.g + (close ? -7 : 3) }; big = false; }
    else { const d = dT * (c.loai === "ngay_dem" ? 0.9 : 0.94); s = { x: W.c[0], y: W.c[1], h: H * 0.6, d, pitch: 83, bearing: B + (i % 2 ? 8 : -8) }; e = { ...s, d: d * 0.96, pitch: 84.5, bearing: s.bearing + (i % 2 ? -14 : 14) }; }
    const nx = Math.cos(e.bearing * D2R), ny = -Math.sin(e.bearing * D2R), am = big ? 1 : 0.5; // năm kiểu máy quay
    if (mode === 1) { const k = 0.05 * s.d * am; s = { ...s, x: s.x - nx * k, y: s.y - ny * k, bearing: s.bearing - 9 * am, pitch: s.pitch - 5 * am }; this.cam.push({ t: a + go + (b - a - go) * 0.5, x: (s.x + e.x) / 2 + nx * k * 0.6, y: (s.y + e.y) / 2 + ny * k * 0.6, h: (s.h + e.h) / 2, d: Math.sqrt(s.d * e.d) * 0.97, pitch: (s.pitch + e.pitch) / 2 + 2 * am, bearing: (s.bearing + e.bearing) / 2 + 6 * am }); }
    else if (mode === 2) { s = { ...s, pitch: Math.max(4, s.pitch - 16 * am), h: c.loai === "mat_bang" || c.loai === "can_ho" ? s.h : s.h * 0.6, bearing: e.bearing - 3 }; }
    else if (mode === 3) { s = { ...s, d: s.d * (1 - 0.14 * am) }; e = { ...e, d: e.d * (1 + 0.08 * am), bearing: s.bearing + (e.bearing - s.bearing) * 0.4 }; }
    else if (mode === 4) { const gan = c.loai === "mat_bang" || c.loai === "can_ho", k = 0.055 * s.d * am, k2 = gan ? k * 0.2 : k; s = { ...s, x: s.x - nx * k, y: s.y - ny * k, bearing: e.bearing }; e = { ...e, x: e.x + nx * k2, y: e.y + ny * k2 }; }
    if (c.may) { s = { ...s, ...c.may }; e = { ...e, ...c.may, bearing: (c.may.bearing ?? e.bearing) + (c.may.bearing !== undefined ? 8 : 0) }; }
    const tuTay = c.may && Object.keys(c.may).some((k) => k !== "bearing");      // chỉ đổi hướng thì vẫn tự canh khung
    if (!tuTay && (c.loai === "thap" || c.loai === "ngay_dem")) { s = this.vuaNgang(s); e = this.vuaNgang(e); }
    if (!tuTay && (c.loai === "thap" || c.loai === "ngay_dem")) { const y = c.duoi ? 640 : 550; s = this.haNoc(s, c.loai === "thap" ? y - 90 : y); e = this.haNoc(e, y); }
    this.cam.push({ t: a + go, ...s }, { t: b - (i < this.v.canh.length - 1 ? 0.06 : 0), ...e });
  }
  /** hạ nóc tháp xuống dưới tiêu đề (y tối thiểu trên khung 1920) */
  haNoc(c: Cam3, y: number): Cam3 { let k = c; for (let n = 0; n < 24; n++) { const pj = projector3(k); const Q = this.ours.flatMap((i) => (this.site.towers[i].foot ?? this.plan.footprint).map((q) => { const w = towerPt(this.site.towers[i], q); return pj(w[0], w[1], this.site.towers[i].floors * FH + 6); })).filter(Boolean) as P2[]; if (!Q.length || Math.min(...Q.map((q) => q[1])) >= y) break; k = { ...k, h: k.h + this.H * 0.03, d: k.d * 1.012 }; } return k; }
  /** góc nhìn xuống một tầng: vừa khung, không bị toà nào chắn, ưu tiên cạnh dài đứng dọc khung và gần hướng nhìn chung */
  gocThoang(toa: number, P: P2[], z: number, k: number, close: boolean) {
    const T = this.site.towers, m = box(P).c, blk = T.map((t, i) => (i === toa ? null : { h: t.floors * FH + 9, p: hull((t.foot ?? this.plan.footprint).map((q) => towerPt(t, q))) })).filter(Boolean) as { h: number; p: P2[] }[];
    const inside = (p: P2[], x: number, y: number) => { let c = false; for (let i = 0, j = p.length - 1; i < p.length; j = i++) if (p[i][1] > y !== p[j][1] > y && x < ((p[j][0] - p[i][0]) * (y - p[i][1])) / (p[j][1] - p[i][1]) + p[i][0]) c = !c; return c; };
    let best = { s: 1e9, g: this.beta, d: 200, pitch: 33 }; const b0 = T[toa].b;
    for (let off = 0; off < 360; off += 10) for (const pitch of close ? [39, 33, 27] : [33, 27, 21]) { const g = b0 + off, r = g * D2R, fx = Math.sin(r), fy = Math.cos(r); const ext = (x: number, y: number) => { const q = P.map((p) => p[0] * x + p[1] * y); return Math.max(...q) - Math.min(...q); }; const w = ext(fy, -fx), dp = ext(fx, fy) * Math.cos(pitch * D2R); const d = Math.max(w / (VW * k), dp / (0.536 * (close ? 0.3 : 0.34)), close ? 56 : 90);
      const cam = [m[0] - fx * d * Math.sin(pitch * D2R), m[1] - fy * d * Math.sin(pitch * D2R), z + d * Math.cos(pitch * D2R)]; let hit = 0; const tg = [m, ...P.filter((_, i) => i % Math.max(1, Math.floor(P.length / 10)) === 0)]; for (const q of tg) for (const o of blk) { for (let u = 0; u < 0.98; u += 0.04) { const x = cam[0] + (q[0] - cam[0]) * u, y = cam[1] + (q[1] - cam[1]) * u, h = cam[2] + (z - cam[2]) * u; if (h < o.h && inside(o.p, x, y)) { hit++; break; } } }
      const dv = Math.abs(((g - this.beta + 540) % 360) - 180), sq = Math.abs(Math.sin((off * Math.PI) / 90)); const sc = hit * 40 + dv * 0.12 + sq * 7 + (d / 90) * 6 + (close ? Math.abs(39 - pitch) : Math.abs(33 - pitch)) * 0.8; if (sc < best.s) best = { s: sc, g, d, pitch }; }
    let g = best.g; while (g - this.beta > 180) g -= 360; while (g - this.beta < -180) g += 360; return { ...best, g };
  }
  /** tên vùng lớn nằm trên đất. Không có tên thì KHÔNG tô vùng: người xem dễ tưởng cả vùng là dự án */
  chuDat() { return (this.v.chu_dat ?? this.site.chu_dat ?? []).map((c) => ({ ...c, huong: this.v.chu_dat ? c.huong : 90 + this.beta })); }
  /** giây bay tới cảnh i */
  go(i: number) { return i === 0 ? 0 : Math.min(1.6, Math.max(0.9, (this.end[i] - this.v.canh[i].tu) * 0.32)); }
  camAt(t: number) { return cam3At(this.cam, t); }
  diem(c: TheJ, i: number): [number, number, number] | null { if (Array.isArray(c.o)) return c.o as [number, number, number]; const { toa, tang } = this.toaTang(i); const m = /^can:(.+)$/.exec(c.o); if (m) return this.unitAt(toa, m[1], tang)?.at ?? null; const w = /^toa:(\d+)$/.exec(c.o); if (w) { const t = this.site.towers[+w[1]]; return [t.c[0], t.c[1], t.floors * FH + 6]; } return null; }
  /** hai đường ghim (điểm → thẻ) có cắt nhau không */
  private cheo(a: P2, b: P2, c: P2, d: P2) { const o = (p: P2, q: P2, r: P2) => (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]); return o(a, b, c) * o(a, b, d) < 0 && o(c, d, a) * o(c, d, b) < 0; }
  /** dàn thẻ: thử nhiều chỗ quanh ghim, chọn chỗ không đè nhau / tiêu đề / phụ đề suốt thời gian thẻ hiện */
  dan() {
    this.v.canh.forEach((c, i) => {
      const a0 = c.tu, b = this.end[i]; let L = c.the ?? []; const { toa, tang } = this.toaTang(i);
      if (!L.length && c.loai === "mat_bang") L = (c.can ?? this.plan.units.map((u) => u.id)).slice(0, 6).map((id) => { const u = this.unitAt(toa, id, tang)?.u; return { o: `can:${id}`, dan: `Căn số ${id.replace(/^0+/, "")}`, chinh: u ? `${u.area.toFixed(1).replace(".", ",")} m²` : "" }; });
      if (!L.length) return; const T = b - a0, st = Math.min(c.loai === "mat_bang" ? this.go(i) + 0.7 : 1.4, T * 0.48), gap = Math.min(0.75, (T - st - 1.4) / Math.max(1, L.length)); const big = c.loai === "tien_ich" ? 34 : 40; const keep = c.loai === "mat_bang" ? PJBox(this, [toa], tang, tang) : c.loai === "tien_ich" ? PJBox(this, this.ours, 0, this.H / FH) : null;
      const pins = L.map((x) => this.diem(x, i)); const ts = [0.45, 0.7, 1].map((k) => a0 + T * k - 0.35); const PJ = ts.map((t) => projector3(this.camAt(t)));
      const Z = keep ? ts.map((t) => keep(t)) : null;
      const vat = c.loai === "tien_ich" ? this.site.areas.filter((a) => ["pool", "play", "court", "plaza"].includes(a.k)).map((a) => PJ.map((p) => { const R = a.pts.map((q) => p(q[0], q[1], 1)).filter(Boolean) as P2[]; const X = R.map((q) => q[0]), Y = R.map((q) => q[1]); return R.length ? [Math.min(...X), Math.max(...X), Math.min(...Y), Math.max(...Y)] : null; })) : [];      // khung từng tiện ích trên hình: thẻ tránh che đúng thứ đang giới thiệu
      type Cho = { dx: number; dy: number; r: { x: number; y: number; w: number; h: number }[]; g: [P2, P2][] }; let D: (Cho | null)[] = L.map(() => null);
      const lap = (a: { x: number; y: number; w: number; h: number }, x0: number, x1: number, y0: number, y1: number) => Math.max(0, Math.min(a.x + a.w, x1) - Math.max(a.x, x0)) * Math.max(0, Math.min(a.y + a.h, y1) - Math.max(a.y, y0));
      const xuyen = (g: [P2, P2], r: { x: number; y: number; w: number; h: number }) => [0.15, 0.3, 0.45, 0.6, 0.75, 0.9].some((u) => { const x = g[0][0] + (g[1][0] - g[0][0]) * u, y = g[0][1] + (g[1][1] - g[0][1]) * u; return x > r.x && x < r.x + r.w && y > r.y && y < r.y + r.h; });
      const cach = (q: P2, [a, b]: [P2, P2]) => { const vx = b[0] - a[0], vy = b[1] - a[1], u = Math.min(1, Math.max(0, ((q[0] - a[0]) * vx + (q[1] - a[1]) * vy) / (vx * vx + vy * vy || 1))); return Math.hypot(q[0] - a[0] - vx * u, q[1] - a[1] - vy * u); };
      const xep = (thu: number[]) => { let tong = 0; for (let v = 0; v < 3; v++) { tong = 0; for (const n of thu) { const x = L[n], at = pins[n]; if (!at) continue; const { W, H } = theSize({ lead: x.dan, main: x.chinh, big, anh: x.anh }), up = x.xa ? 62 : 0; const Q = PJ.map((p) => p(...at) ?? ([540, 900] as P2)); let best = 1e9;      // vòng sau: xếp lại từng thẻ khi đã biết chỗ mọi thẻ khác
        for (const dx of [0, -80, 80, -160, 160, -250, 250, -340, 340]) for (const gy of [56, 96, 140, 190, 250, 320, -60, -110, -170]) { const dy = gy > 0 ? -gy - H : -gy; let sc = Math.abs(dx) * 0.35 + Math.abs(gy) * 0.5 + (gy < 0 ? 60 : 0); const R: Cho["r"] = [], G: Cho["g"] = [];
          Q.forEach((q, k) => { const cx = Math.min(960 - W / 2, Math.max(60 + W / 2, q[0] + dx)), y = Math.min(1286 - H, Math.max(640, q[1] + dy)); sc += Math.abs(cx - q[0] - dx) * 0.6 + Math.abs(y - q[1] - dy) * 0.9; const r = { x: cx - W / 2 - 12, y: y - up - 12, w: W + 24, h: H + up + 24 }, g: [P2, P2] = [[q[0], q[1]], [Math.min(cx + W / 2 - 26, Math.max(cx - W / 2 + 26, q[0])), y + H > q[1] ? y : y + H]]; R.push(r); G.push(g);
            if (Z) sc += lap(r, Z[k][0], Z[k][1], Z[k][2], Z[k][3]) * 0.012;
            for (const V of vat) { const z = V[k]; if (z) sc += 260 * Math.min(1, lap(r, z[0], z[1], z[2], z[3]) / Math.max(900, (z[1] - z[0]) * (z[3] - z[2]))); }
            D.forEach((o, m) => { if (!o || m === n) return; const ov = lap(r, o.r[k].x, o.r[k].x + o.r[k].w, o.r[k].y, o.r[k].y + o.r[k].h); if (ov > 0) sc += 900 + ov * 0.02; if (this.cheo(g[0], g[1], o.g[k][0], o.g[k][1])) sc += 420; if (xuyen(g, o.r[k])) sc += 420; if (xuyen(o.g[k], r)) sc += 420; if (cach(q as P2, o.g[k]) < 30) sc += 300; });
            pins.forEach((pp, m) => { if (!pp) return; const z = PJ[k](...pp); if (!z) return; if (z[0] > r.x && z[0] < r.x + r.w && z[1] > r.y && z[1] < r.y + r.h) sc += m === n ? 500 : 260; if (m !== n && cach([z[0], z[1]], g) < 30) sc += 300; }); }); if (sc < best) { best = sc; D[n] = { dx, dy, r: R, g: G }; } } tong += best; } } return tong; };
      { const n = L.length, tt = L.map((_, k) => k); let tot = { s: 1e9, D }; for (const g of [tt, [...tt].reverse()]) for (let k = 0; k < n; k++) { D = L.map(() => null); const q = xep([...g.slice(k), ...g.slice(0, k)]); if (q < tot.s - 1) tot = { s: q, D }; } D = tot.D; }      // thẻ xếp trước hay giành chỗ của thẻ sau → thử nhiều thứ tự, lấy cách tốt nhất
      L.forEach((x, n) => { const at = pins[n], o = D[n]; if (at && o) this.cards.push({ c: x, at, a: a0 + st + n * gap, b: b - 0.1, big, dx: o.dx, dy: o.dy }); });
    });
  }
  state(t: number): SiteState {
    const v = this.v, C = v.canh, K = v.kieu, S = this.site; let mo = K.mo; if (mo === "tia_sang" && !S.zone.length) mo = "vong_loang"; if (mo === "dong_song" && !S.flow) mo = "vong_loang"; if (mo === "duong_vang" && !S.lead) mo = "vong_loang";
    const iV = C.findIndex((c) => c.loai === "vi_tri"), iL = C.findIndex((c) => c.loai === "lo_dat"); const v0 = iV >= 0 ? C[iV].tu : -9, l0 = iL >= 0 ? C[iL].tu : iV >= 0 ? Math.max(v0 + 1.5, this.tk - 0.8) : -9, tk = this.tk, k3 = prog(t, tk, 1.25, INOUT);
    const th = C.find((c) => c.loai === "thap"), g0 = th ? th.tu + 0.35 : tk + 0.3, n = this.ours.length, gT = th ? Math.min(4.4, Math.max(2.2, this.end[C.indexOf(th)] - th.tu - 1.3)) : 0.6; const grow = S.towers.map((tw, i) => { const j = this.ours.indexOf(i); if (j < 0) return undefined as unknown as number; const dl = n > 1 ? (gT * 0.32 * j) / (n - 1) : 0; return lk(t, [g0 + dl, g0 + dl + gT * (n > 1 ? 0.68 : 1)], [0, tw.floors + 6]); });
    let cut: SiteState["cut"], unit: SiteState["unit"]; let i = C.findIndex((c, j) => t >= c.tu && t < this.end[j]); if (i < 0) i = C.length - 1; const first = C.findIndex((c, j) => (c.loai === "mat_bang" || c.loai === "can_ho") && (j === 0 || !["mat_bang", "can_ho"].includes(C[j - 1].loai)));
    if (first >= 0) { let last = first; while (C[last + 1] && ["mat_bang", "can_ho"].includes(C[last + 1].loai)) last++; const { toa, tang } = this.toaTang(last), gf = this.go(first), l = lk(t, [C[first].tu + gf * 0.5, C[first].tu + gf + 0.55], [0, 1]) * (last < C.length - 1 ? 1 - lk(t, [this.end[last] - 0.1, this.end[last] + 1.1], [0, 1]) : 1); cut = { tower: toa, floor: tang, lift: l }; }
    const c = C[i], e = this.end[i]; if (c.loai === "can_ho" && c.can?.length) unit = { ids: c.can, k: win(t, c.tu + 0.35, e, 0.4, 0.3), p: lk(t, [c.tu + 0.35, c.tu + 1.75], [0, 1]) }; else if (c.loai === "mat_bang" && c.can?.length) unit = { ids: c.can, k: win(t, c.tu + this.go(i) + 0.5, e, 0.35, 0.25), p: lk(t, [c.tu + this.go(i) + 0.5, c.tu + this.go(i) + 1.6], [0, 1]) };
    let tod = 0; C.forEach((q, j) => { const g = q.gio ?? (q.loai === "ngay_dem" ? ([0, 1] as [number, number]) : null); if (!g || t < q.tu) return; tod = lk(t, [q.tu + 0.2, this.end[j] - 0.5], g); });
    const nhan = this.chuDat(); const zoneF = 1 - prog(t, l0 + 0.25, 0.8); const lead = mo === "duong_vang";
    return {
      t, cam: this.camAt(t), w: 1080, h: 1920, k3, ctx: lk(t, [tk + 0.35, tk + 3.2], [0, 1]), grow, bridge: (S.bridges ?? []).map((_, j) => { const u = lk(t, [g0 + gT + j * 0.4, g0 + gT + 0.8 + j * 0.4], [0, 1]); return u * u * (3 - 2 * u); }), tod, cut, unit, rise: ix(THAP, K.thap), cutMode: ix(TANG, K.tang), unitMode: ix(CAN, K.can),
      fogD: this.camAt(t).d, zone: S.zone.length && nhan.length && iV >= 0 ? lk(t, [v0 + 0.5, v0 + 0.5 + Math.min(2.5, (l0 - v0) * 0.5)], [0, 1]) : 0, zoneFade: zoneF, lot: iV >= 0 && !(S.zone.length && nhan.length) ? lk(t, [v0 + 0.9, v0 + 2.6], [0, 1]) : iL >= 0 || iV >= 0 ? lk(t, [l0 - 0.05, l0 + 1.15], [0, 1]) : 0, lotFade: 1 - prog(t, (th?.tu ?? tk) + 3.4, 1),
      sparks: mo === "tia_sang" ? lk(t, [l0 - 2.35, l0 + 0.15], [0, 1]) : 0, flash: mo === "vong_loang" ? (t < l0 - 0.3 ? lk(t, [v0 + 1.3, v0 + 3.1], [0, 1]) : lk(t, [l0 - 0.1, l0 + 1.7], [0, 1])) : ["rem_sang", "duong_vang", "may_re"].includes(mo) ? 0 : lk(t, [l0 - 0.1, l0 + 1.35], [0, 1]),
      flow: mo === "dong_song" ? lk(t, [v0 + 0.1, l0 + 0.3], [0.05, 1]) : 0, flowFade: 1 - prog(t, tk - 0.3, 1), curtain: mo === "rem_sang" ? prog(t, l0 - 0.35, 1.3, OUT) : 0, curtainFade: 1 - prog(t, (th?.tu ?? tk) + 0.6, 1.2), lead: lead ? lk(t, [v0 + 0.4, l0 + 0.25], [0, 1]) : 0, leadFade: 1 - prog(t, tk, 0.9),
      clouds: iV < 0 ? 0 : mo === "may_re" ? 1.3 * (1 - prog(t, l0 - 0.6, 1.1)) : 0.9 * (1 - prog(t, l0 - 1.1, 1.3)), cloudGap: mo === "may_re" ? lk(t, [v0 + 0.3, l0 + 0.2], [0, 1]) ** 1.6 : undefined, groundText: nhan.map((_, j) => ({ i: j, k: iV >= 0 ? win(t, v0 + 1.6, l0 + 0.5, 0.6, 0.5) : 0 })),
    };
  }
}
