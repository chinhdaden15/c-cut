// C-Cut · phụ trợ cho style Hoạt Hình (explainer-video) — nạp font tiếng Việt, lời + mốc từng chữ của giọng đọc app,
// phụ đề 1–3 chữ và tiêu đề theo bộ chữ chung C-Cut (Anton IN HOA gradient + glow, chữ dẫn Playfair nghiêng đứng sát chữ chính).
// Cảnh của dự án (index.html) import:  import { ccutSetup, drawSub, drawHeadline, FONT } from "/ccut/ccut.js";
// App ghi sẵn ./ccut.json cạnh index.html: {dur, words:[{text,start,end}], sentences:[{i,text,start,end}]} (mốc tính từ đầu voice.wav).

export const FONT = {
  title: '"Anton", "Be Vietnam Pro", sans-serif',          // chữ chính, con số
  kicker: '"Playfair Display", serif',                      // chữ dẫn nghiêng
  body: '"Be Vietnam Pro", sans-serif',                     // nhãn, chú thích
  speech: '"Baloo 2", "Be Vietnam Pro", sans-serif',        // bóng thoại / chữ hoạt hình (đủ dấu tiếng Việt — KHÔNG dùng Comic Sans)
};

const FACES = [
  ["Anton", "Anton-Regular.ttf", {}],
  ["Playfair Display", "PlayfairDisplay-Italic-VF.ttf", {style: "italic", weight: "400 900"}],
  ["Be Vietnam Pro", "BeVietnamPro-Medium.ttf", {weight: "500"}],
  ["Be Vietnam Pro", "BeVietnamPro-Bold.ttf", {weight: "700"}],
  ["Be Vietnam Pro", "BeVietnamPro-ExtraBold.ttf", {weight: "800"}],
  ["Baloo 2", "Baloo2-ExtraBold.ttf", {weight: "800"}],
];

let SAT = true;
/** Gọi TRƯỚC st.start(): nạp font + ccut.json. Trả {dur, words, sentences}. */
export async function ccutSetup() {
  await Promise.all(FACES.map(async ([fam, file, d]) => {
    try { const f = new FontFace(fam, `url(/ccut/fonts/${file})`, d); await f.load(); document.fonts.add(f); }
    catch (e) { console.warn("font", file, e); }
  }));
  let data = {dur: 0, words: [], sentences: []};
  try { data = await (await fetch("./ccut.json", {cache: "no-store"})).json(); } catch (e) { console.warn("thiếu ccut.json"); }
  SAT = data.chu === 2;                                    // cảnh làm bằng bản app cũ giữ cách xếp cũ
  return data;
}

const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const easeOutBack = (u) => { const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * (u - 1) ** 3 + c1 * (u - 1) ** 2; };

/** ghi hộp chữ (toạ độ khung hình) để bước soát chữ (readcheck) bắt chữ tràn mép / chồng nhau */
function register(st, text, lx0, ly0, lx1, ly1, alpha, role) {
  const m = st.ctx.getTransform(), pts = [[lx0, ly0], [lx1, ly0], [lx0, ly1], [lx1, ly1]].map(([x, y]) => [m.a * x + m.c * y + m.e, m.b * x + m.d * y + m.f]);
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]);
  st.frameTexts.push({text: String(text).slice(0, 80), role, x0: Math.round(Math.min(...xs)), y0: Math.round(Math.min(...ys)),
    x1: Math.round(Math.max(...xs)), y1: Math.round(Math.max(...ys)), alpha: Number(alpha.toFixed(2))});
}

/** chữ gradient dọc + glow (bộ chữ chung C-Cut). colors = [trên, dưới]; trả bề rộng đã vẽ */
export function gradText(st, text, x, y, {size = 120, colors = ["#FFFFFF", "#FFE9B0"], glow = "rgba(255,190,80,.55)", align = "center",
  font = FONT.title, weight = 400, alpha = 1, maxWidth = null, stroke = "rgba(20,14,10,.55)", role = "title", muc = null} = {}) {
  const c = st.ctx; c.save(); c.globalAlpha *= alpha;
  c.font = `${weight} ${size}px ${font}`;
  let w = c.measureText(text).width;
  if (maxWidth && w > maxWidth) { size *= maxWidth / w; c.font = `${weight} ${size}px ${font}`; w = c.measureText(text).width; }
  c.textAlign = align; c.textBaseline = "alphabetic";
  const top = y - size * 1.08, g = c.createLinearGradient(0, top, 0, y + size * .1);
  g.addColorStop(0, colors[0]); g.addColorStop(1, colors[1]);
  c.lineJoin = "round";
  if (glow) { c.shadowColor = glow; c.shadowBlur = size * .28; c.fillStyle = g; c.fillText(text, x, y); c.shadowBlur = 0; }
  if (stroke) { c.strokeStyle = stroke; c.lineWidth = Math.max(2, size * .05); c.strokeText(text, x, y); }
  c.fillStyle = g; c.fillText(text, x, y);
  const x0 = align === "center" ? x - w / 2 : align === "right" ? x - w : x;
  register(st, text, x0, muc ? y + muc[0] : top, x0 + w, muc ? y + muc[1] : y + size * .12, c.globalAlpha, role);
  c.restore(); return {w, size};
}

/** chân chữ → chân chữ để MỰC hai dòng cách nhau đúng ho px (đo theo từng cột nên dấu không đè nhau, dòng nhỏ vẫn sát) — cùng luật mọi skill */
const _nho = new Map(); let _bang = null;
function vien(text, font, S) {
  const key = font + "|" + text; if (_nho.has(key)) return _nho.get(key);
  _bang = _bang || document.createElement("canvas").getContext("2d", {willReadFrequently: true});
  const c = _bang; c.font = font; const w = Math.ceil(c.measureText(text).width), le = Math.ceil(S), W = w + 2 * le, H = Math.ceil(S * 3), ch = Math.ceil(S * 2);
  c.canvas.width = W; c.canvas.height = H; c.font = font; c.fillStyle = "#fff"; c.fillText(text, le, ch);
  const px = c.getImageData(0, 0, W, H).data, tren = new Array(W).fill(Infinity), duoi = new Array(W).fill(-Infinity);
  for (let x = 0; x < W; x++) for (let y = 0; y < H; y++) if (px[(y * W + x) * 4 + 3] > 110) { tren[x] = Math.min(tren[x], y - ch); duoi[x] = Math.max(duoi[x], y + 1 - ch); }
  const r = {w, W, le, tren, duoi}; _nho.set(key, r); return r;
}
function cachChan(a, b, ho, align) {
  const dx = align === "center" ? (a.W - b.W) / 2 : align === "right" ? (a.le + a.w) - (b.le + b.w) : a.le - b.le; let c = -Infinity;
  for (let x = 0; x < b.W; x++) if (b.tren[x] < Infinity) for (let d = -4; d <= 4; d++) { const v = a.duoi[Math.round(x + dx) + d]; if (v > -Infinity) c = Math.max(c, v - b.tren[x]); }
  return (c === -Infinity ? Math.max(...a.duoi) - Math.min(...b.tren) : c) + ho;
}

/** Tiêu đề: chữ dẫn Playfair nghiêng ĐỨNG SÁT ngay trên chữ chính Anton IN HOA gradient + glow (không gạch chân).
 *  t0 = lúc bật ra (giây). Chữ chính quá rộng một dòng → tự chia 2 dòng cân nhau. */
export function drawHeadline(st, t, {main, kicker = "", x = st.W / 2, y = st.H * .3, size = null, t0 = 0, t1 = null,
  colors = ["#FFFFFF", "#FFD27A"], glow = "rgba(255,170,60,.55)", kickerColor = "#FFF3DA", align = "center"} = {}) {
  if (t < t0 || (t1 != null && t > t1)) return;
  const u = clamp((t - t0) / .45, 0, 1), out = t1 != null ? clamp((t1 - t) / .25, 0, 1) : 1, k = easeOutBack(u);
  const S = size || (st.isPortrait ? 132 : 120), maxW = st.safe.w - 20;
  const words = String(main).toUpperCase().split(/\s+/), lines = [];
  st.ctx.save(); st.ctx.font = `400 ${S}px ${FONT.title}`; const w1 = st.ctx.measureText(words.join(" ")).width; st.ctx.restore();
  if (w1 > maxW * 1.04 && words.length > 1) { let best = 1, bd = 1e9;           // vừa một dòng (co ≤ 4%) thì giữ một dòng
    for (let i = 1; i < words.length; i++) { const d = Math.abs(words.slice(0, i).join(" ").length - words.slice(i).join(" ").length); if (d < bd) { bd = d; best = i; } }
    lines.push(words.slice(0, best).join(" "), words.slice(best).join(" ")); } else lines.push(words.join(" "));
  const c = st.ctx; c.save();
  if (SAT) c.translate(0, (1 - (1 - (1 - u) ** 3)) * S * .3);      // vào bằng trượt lên + hiện dần, chữ không phóng to thu nhỏ
  else { c.translate(x, y); c.scale(.6 + .4 * k, .6 + .4 * k); c.translate(-x, -y); }
  const ks = S * .36, F = `400 ${S}px ${FONT.title}`;
  const co = lines.map((ln) => { c.save(); c.font = F; const w = c.measureText(ln).width; c.restore(); return w > maxW ? S * maxW / w : S; });    // cỡ thật của từng dòng (dòng quá rộng tự co)
  const V = SAT ? lines.map((ln, i) => vien(ln, `400 ${co[i]}px ${FONT.title}`, co[i])) : [];
  const cach = SAT && lines[1] ? cachChan(V[0], V[1], S * .12, align) : S * 1.02;
  const KV = SAT && kicker ? vien(kicker, `italic 600 ${ks}px ${FONT.kicker}`, ks) : null;
  const len = KV ? cachChan(KV, V[0], ks * .24 + S * .025, align) : S * 1.13;
  const a = Math.min(u * 1.6, 1) * out;
  if (kicker) { c.save(); c.globalAlpha *= a; c.font = `italic 600 ${ks}px ${FONT.kicker}`; c.textAlign = align; c.fillStyle = kickerColor;
    c.shadowColor = "rgba(0,0,0,.45)"; c.shadowBlur = 10; if (SAT) { c.lineJoin = "round"; c.strokeStyle = "rgba(20,14,10,.6)"; c.lineWidth = Math.max(2, ks * .07); c.strokeText(kicker, x, y - len); }     // viền tối: nổi cả trên nền sáng
    c.fillText(kicker, x, y - len);   // chừa chỗ cho dấu tiếng Việt trên chữ IN HOA (Ễ, Ấ…)
    const w = c.measureText(kicker).width, kx = align === "center" ? x - w / 2 : x; register(st, kicker, kx, y - len - ks * .85, kx + w, y - len + (KV ? Math.max(...KV.duoi) : ks * .2), c.globalAlpha, "kicker"); c.restore(); }
  lines.forEach((ln, i) => gradText(st, ln, x, y + i * cach, {size: S, colors, glow, align, alpha: a, maxWidth: maxW, /* đã đo theo từng cột: dòng nhỏ lọt giữa hai dấu mũ không phải là chồng nhau */ muc: SAT ? [Math.max(Math.min(...V[i].tren), i ? Math.max(...V[0].duoi) - cach + 1 : KV ? Math.max(...KV.duoi) - len + 1 : -1e9), Math.max(...V[i].duoi)] : null}));
  c.restore();
}

/** nhóm 1–3 chữ theo mốc giọng (ngắt ở dấu câu / khoảng lặng) */
export function chunkWords(words, n = 3) {
  const out = []; let cur = [];
  words.forEach((w, i) => { cur.push(w); const nx = words[i + 1];
    if (cur.length >= n || /[.,!?;:…]$/.test(w.text) || !nx || nx.start - w.end > .35) { out.push({text: cur.map((x) => x.text).join(" "), start: cur[0].start, end: nx ? Math.max(cur.at(-1).end, Math.min(nx.start, cur.at(-1).end + .5)) : cur.at(-1).end + .4, n: cur.length}); cur = []; } });
  return out;
}

/** Phụ đề 1–3 chữ Anton IN HOA gradient + glow ở phần dưới vùng an toàn (cao ~70% khung dọc). hot = mảng từ khoá tô vàng cam. */
export function drawSub(st, t, words, {y = null, size = null, hot = [], colors = ["#FFFFFF", "#FFF1D0"], hotColors = ["#FFE36E", "#FF9A3D"]} = {}) {
  const ch = (drawSub._c && drawSub._w === words) ? drawSub._c : (drawSub._w = words, drawSub._c = chunkWords(words));
  const a = ch.find((q) => t >= q.start && t < q.end); if (!a) return;
  const u = clamp((t - a.start) / .14, 0, 1), k = SAT ? 1 : .82 + .18 * easeOutBack(u), txt = a.text.replace(/[.,!?;:…]+$/, "").toUpperCase();
  const isHot = hot.some((h) => txt.includes(String(h).toUpperCase())) || /\d/.test(txt);
  const Y = y ?? (st.isPortrait ? st.H * .70 : st.H * .86), S = size || (st.isPortrait ? 86 : 72);
  const c = st.ctx; c.save(); c.translate(st.W / 2, Y); c.scale(k, k); c.translate(-st.W / 2, -Y);
  gradText(st, txt, st.W / 2, Y, {size: S, colors: isHot ? hotColors : colors, glow: isHot ? "rgba(255,150,40,.6)" : "rgba(0,0,0,.6)", stroke: "rgba(10,8,6,.85)",
    maxWidth: st.safe.w - 40, alpha: Math.min(1, u * 2), role: "caption"});
  c.restore();
}

/** câu đang đọc tại t (để cảnh đổi theo câu) */
export const sentenceAt = (sentences, t) => sentences.find((s) => t >= s.start && t < s.end) || null;
