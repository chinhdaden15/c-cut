import React, { useEffect, useMemo, useState } from "react";
import { KHUNG, KhungAo } from "./kit/khung";
import { QuangChu } from "./kit/nen";
import { SoatKhoi } from "./kit/soat";
import { AbsoluteFill, getInputProps, cancelRender, continueRender, delayRender, staticFile, useCurrentFrame } from "remotion";
import { FONT, INOUT, prog } from "./lib";
import { Plan, projector3, Site } from "./site3d/engine";
import { Canh, Kich, VideoJ } from "./site3d/canh";
import { CHU, ix, SO, THE, themeOf } from "./site3d/kieu";
import { Theghim, Thongso, Tieude } from "./site3d/motion";
import { SiteStage } from "./site3d/SiteStage";
import macDinh from "./video3d.json";
// MỘT KHUÔN CHO MỌI DỰ ÁN: chỉ đọc video.json (skill motion-maps, references/3d/). `m3d.py chot` chép video.json vào src/video3d.json để app xuất không cần props. Không sửa tệp này cho từng video.
const SOAT = !!(getInputProps() as { soat?: boolean }).soat;
export const KHU3D_MAU = macDinh as unknown as VideoJ;
const NHAN = /\{([\d.,]+)\}/;
/** "{35} TẦNG" → số chạy từ 0 tới 35 trong 1 giây */
const chay = (s: string, t: number, a: number) => s.replace(NHAN, (_, q: string) => { const le = (q.split(",")[1] ?? "").length, v = parseFloat(q.replace(/\./g, "").replace(",", ".")); const x = v * prog(t, a + 0.15, 1.0); return x.toFixed(le).replace(".", ","); });
const Loi: React.FC<{ L: NonNullable<VideoJ["loi"]>; t: number; hi: string }> = ({ L, t, hi }) => { const s = L.find((q) => t >= q.tu && t < q.den); if (!s) return null; const k = prog(t, s.tu, 0.18); return <div style={{ position: "absolute", left: 80, right: 140, top: 1310, height: 160, display: "flex", alignItems: "center", justifyContent: "center" }}><div style={{ textAlign: "center", textWrap: "balance", fontFamily: FONT, fontWeight: 700, fontSize: 46, lineHeight: "62px", color: "#fff", opacity: k, transform: `translateY(${(1 - k) * 10}px)`, textShadow: "0 0 4px rgba(0,0,0,.9), 0 3px 14px rgba(0,0,0,.85)" } as React.CSSProperties}>{s.chu.split(/(\*[^*]+\*)/).map((x, i) => x.startsWith("*") ? <span key={i} style={{ color: hi }}>{x.slice(1, -1)}</span> : x)}</div></div>; };

export const Khu3D: React.FC<{ video?: VideoJ; frames?: number[]; doi?: { mau?: string; kieu?: Partial<VideoJ["kieu"]>; nhan?: string }[] }> = ({ video = KHU3D_MAU, frames, doi }) => {
  const f0 = useCurrentFrame(); const t = (frames ? frames[Math.min(f0, frames.length - 1)] : f0) / 30; const [D, setD] = useState<{ site: Site; plan: Plan } | null>(null); const [h] = useState(() => delayRender("Đọc dữ liệu dự án", { timeoutInMilliseconds: 170000 }));
  useEffect(() => { Promise.all(["site", "plan"].map((n) => fetch(staticFile(`khu3d/${video.du_an}/${n}.json`)).then((r) => { if (!r.ok) throw new Error(`thiếu public/khu3d/${video.du_an}/${n}.json`); return r.json(); }))).then(([site, plan]) => { setD({ site, plan }); continueRender(h); }).catch((e) => cancelRender(e)); }, []);
  const dd = doi?.[Math.min(f0, doi.length - 1)]; const v = useMemo(() => (dd ? { ...video, mau: dd.mau ?? video.mau, kieu: { ...video.kieu, ...dd.kieu } } : video), [video, dd]); const K = useMemo(() => (D ? new Kich(v, D.site, D.plan) : null), [D, v]); const th = useMemo(() => themeOf(v.mau), [v.mau]);
  if (!D || !K) return <AbsoluteFill style={{ background: "#04121a" }} />;
  const s = K.state(t), pj = projector3(s.cam); const mc = ix(CHU, v.kieu.chu), mt = ix(THE, v.kieu.the), ms = ix(SO, v.kieu.so); const iQ = v.canh.findIndex((c) => c.loai === "tong_quan"), fin = iQ >= 0 ? prog(t, v.canh[iQ].tu + 0.1, 0.8) * (iQ < v.canh.length - 1 ? 1 - prog(t, K.end[iQ] - 0.4, 0.5) : 1) : 0;
  const co = (c: Canh, i: number) => { const a = c.tu + (i ? 0.25 : 0.5), b = i === v.canh.length - 1 ? 1e6 : K.end[i] - 0.05; const main = c.chinh ?? (c.loai === "can_ho" && c.can?.[0] ? `{${(D.plan.units.find((u) => u.id === c.can![0])?.area ?? 0).toFixed(1).replace(".", ",")}} M²` : ""); return { a, b, main }; };
  let dark = 0; v.canh.forEach((c, i) => { const { a, b, main } = co(c, i); if (!main) return; const u = Math.min(1, Math.max(0, Math.min((t - a + 0.4) / 0.75, (b + 0.4 - t) / 0.75))); dark = Math.max(dark, u * u * (3 - 2 * u)); });
  return <AbsoluteFill style={{ background: "#04121a" }}>
    <div style={{ position: "absolute", inset: 0, filter: fin > 0 ? `blur(${fin * 7}px) brightness(${1 - fin * 0.32})` : undefined }}>{SOAT ? null : <SiteStage site={D.site} plan={D.plan} state={s} theme={th} texts={K.chuDat().map((c) => ({ text: c.chu, at: c.o, size: c.co, bearing: c.huong }))} />}</div>
    {KHUNG ? null : <QuangChu tieuDe={dark} mau="8,13,22" />}
    {KHUNG && <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(4,10,20,.28) 0%, rgba(4,10,20,0) 14%, rgba(4,10,20,0) 64%, rgba(4,10,20,.62) 100%)" }} />}
    <KhungAo>
    {KHUNG && !KHUNG.chu ? null : v.canh.map((c, i) => { const { a, b, main } = co(c, i); if (!main || t < a || t > b) return null; return <Tieude key={i} t={t} a={a} b={b} mode={mc} left={c.dan?.[0]} right={c.dan?.[1]} main={chay(main, t, a)} accent={c.duoi} g={c.vang ?? i % 2 === 1 ? th.g2 : th.g1} />; })}
    {K.cards.map((c, i) => { if (t < c.a || t > c.b) return null; const q = pj(...c.at); if (!q) return null; return <Theghim key={i} pj={pj} t={t} at={c.at} a={c.a} b={c.b} mode={mt} th={th} lead={c.c.dan} main={c.c.chinh} dist={c.c.xa} gold={c.c.nhan} anh={c.c.anh} big={c.big} rect={{ x: q[0] + c.dx, y: q[1] + c.dy }} />; })}
    {v.canh.map((c, i) => { if (!c.so?.length) return null; const T = K.end[i] - c.tu, st = Math.min(1, (T - 1) / (c.so.length + 1)); return <Thongso key={i} t={t} a={c.tu + 0.5} b={i === v.canh.length - 1 ? 1e6 : K.end[i]} mode={ms} root={c.goc} th={th} y={v.kieu.so === "cot_chong" ? 560 : 590} items={c.so.map((q, n) => ({ v: q.v, dec: q.le, unit: q.don_vi, label: q.nhan, at: c.tu + 0.9 + n * st }))} />; })}
    </KhungAo>
    <SoatKhoi />
    {v.loi && !KHUNG && <Loi L={v.loi} t={t} hi={th.hi} />}
    <div style={{ position: "absolute", ...(KHUNG ? { left: KHUNG.nhan[0] - 400, width: 800, top: KHUNG.nhan[1] } : { left: 60, right: 120, top: 1492 }), textAlign: "center", fontFamily: FONT, fontWeight: 500, fontSize: 20, whiteSpace: "nowrap", color: "rgba(255,255,255,.86)", textShadow: "0 0 3px rgba(0,0,0,.95), 0 1px 6px rgba(0,0,0,.9)", opacity: prog(t, 0, 0.6, INOUT) }}>{v.ghi_chu ?? "Mô hình 3D minh hoạ · Ảnh © Esri · Dữ liệu © OpenStreetMap, Overture"}</div>
    {dd?.nhan && <div style={{ position: "absolute", left: 0, right: 0, top: 92, textAlign: "center" }}><span style={{ display: "inline-block", padding: "10px 34px", borderRadius: 40, background: "rgba(0,0,0,.55)", border: "2px solid rgba(255,255,255,.5)", fontFamily: FONT, fontWeight: 700, fontSize: 36, lineHeight: "50px", color: "#fff" }}>{dd.nhan}</span></div>}
  </AbsoluteFill>;
};
