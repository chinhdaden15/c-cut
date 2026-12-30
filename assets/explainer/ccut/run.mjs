#!/usr/bin/env node
// C-Cut · trình chạy bộ dựng explainer cho app (gọi từ thagent/explainer.py — Node + Chrome của HyperFrames, CHROME_PATH do app đặt).
//   node ccut/run.mjs check  <index.html> <thư-mục-ảnh> <t1,t2,…> [aspect]   → JSON {dur, issues[], stills[]}
//   node ccut/run.mjs render <index.html> <việc.json> - [aspect] [fps]   → video câm theo ĐOẠN; JSON {ok}
//     việc = {frames, chunks: [[khung đầu, khung cuối+1, file.mp4]], probes: [khung…], probeDir}: dựng các đoạn (theo thứ tự) và chụp thử
//     các khung soát (jpg) để app so với bản cũ — khung soát chụp TRƯỚC, app đọc sau khi lệnh xong
import fs from "node:fs";
import path from "node:path";
import { startStaticServer, REPO_ROOT } from "../core/render/server.mjs";
import { launchHeadlessBrowser, resolveTargetUrl } from "../core/render/browser.mjs";
import { spawn } from "node:child_process";

const [cmd, target, a2, a3, aspect0, fps0] = process.argv.slice(2);
const aspect = aspect0 || "9:16";
// cảnh cầu kỳ (dựng hoạ tiết / bản đồ bằng code lúc khởi động) có thể mất 20–40 s khi máy bận → chờ đủ lâu, đo thời gian thật
const READY_MS = Number(process.env.CCUT_READY_MS || 120000);

function overlap(a, b) {
  const iw = Math.max(0, Math.min(a.x1, b.x1) - Math.max(a.x0, b.x0)), ih = Math.max(0, Math.min(a.y1, b.y1) - Math.max(a.y0, b.y0));
  const inter = iw * ih; if (!inter) return 0;
  return inter / Math.max(1, Math.min((a.x1 - a.x0) * (a.y1 - a.y0), (b.x1 - b.x0) * (b.y1 - b.y0)));
}

async function check() {
  const outDir = path.resolve(a2); fs.mkdirSync(outDir, {recursive: true});
  const frac = String(a3 || "").startsWith("%");                     // "%0.1,0.5" = tỉ lệ của thời lượng cảnh (ảnh mẫu của demo)
  let times = String(a3 || "").replace("%", "").split(",").map(Number).filter((x) => Number.isFinite(x));
  const res = resolveTargetUrl(path.resolve(target), "", REPO_ROOT);
  const srv = await startStaticServer({rootDir: REPO_ROOT, extraMount: res.extraMount});
  const browser = await launchHeadlessBrowser();
  const W = aspect === "9:16" ? 1080 : 1920, H = aspect === "9:16" ? 1920 : 1080;
  const out = {dur: 0, issues: [], stills: []};
  try {
    const ctx = await browser.newContext({viewport: {width: W, height: H}, deviceScaleFactor: 1});
    const page = await ctx.newPage();
    page.on("pageerror", (e) => out.issues.push(`JS lỗi: ${e.message}`));
    page.on("console", (m) => { if (m.type() === "error") out.issues.push(`console: ${m.text().slice(0, 200)}`); });
    page.on("requestfailed", (r) => out.issues.push(`không tải được ${r.url().replace(srv.baseUrl, "")}`));
    await page.goto(`${srv.baseUrl}${res.urlPath}?aspect=${encodeURIComponent(aspect)}&capture=1`, {waitUntil: "networkidle", timeout: 30000});
    const t0 = Date.now();
    try { await page.waitForFunction(() => window.READY === true && typeof window.__EXPLAINER_READCHECK__ === "function", null, {timeout: READY_MS}); }
    catch (e) {
      const js = out.issues.some((x) => x.startsWith("JS lỗi") || x.startsWith("không tải được"));
      out.issues.push(js ? `cảnh không khởi động được — sửa lỗi JS / đường import ở trên (không có window.READY sau ${READY_MS / 1000}s)`
                         : `cảnh không khởi động sau ${READY_MS / 1000}s mà không có lỗi JS — quên gọi st.start(), hoặc vòng lặp lúc khởi động quá nặng`);
      console.log(JSON.stringify(out)); return; }
    out.ready_s = Math.round((Date.now() - t0) / 100) / 10;
    if (out.ready_s > 20) out.warn = [`khởi động chậm ${out.ready_s}s — giảm vòng lặp dựng hoạ tiết lúc khởi động (ít điểm hơn, vẽ một lần ra canvas phụ rồi dùng lại)`];
    Object.assign(out, await page.evaluate(() => ({dur: window.DUR || 0, events: window.EV || [], bgm: (window.EXPLAINER_META || {}).bgm || null})));
    if (frac) times = times.map((x) => Math.round(x * out.dur * 100) / 100);
    out.times = times;
    const seen = new Set(), daBao = new Set();
    let truoc = null, nay = new Set();                               // truoc != null = đang dò dày: lỗi phải kéo dài 2 mốc liền mới báo (chữ đang trượt vào / ra thì bỏ qua)
    const bao = (khoa, loi) => { nay.add(khoa); if (daBao.has(khoa) || (truoc && !truoc.has(khoa))) return; daBao.add(khoa); out.issues.push(loi); };     // một cặp chữ chỉ báo một lần
    const soat = (t, snap) => {
      const pad = 14;
      for (const b of snap.texts) {
        if (b.alpha < .45) continue;
        if (b.x0 < pad || b.x1 > snap.width - pad || b.y0 < pad || b.y1 > snap.height - pad)
          bao(`mep|${b.text}`, `[t=${t}s] chữ tràn mép: "${b.text.slice(0, 32)}" (${b.x0},${b.y0})-(${b.x1},${b.y1})`);
      }
      for (let i = 0; i < snap.texts.length; i++) for (let j = i + 1; j < snap.texts.length; j++) {
        const p = snap.texts[i], q = snap.texts[j];
        if (p.alpha < .55 || q.alpha < .55 || (p.role === "stamp" && q.role === "stamp")) continue;
        const r = overlap(p, q);
        if (r > .32) { bao(`chong|${p.text}|${q.text}`, `[t=${t}s] chữ chồng nhau ${Math.round(r * 100)}%: "${p.text.slice(0, 24)}" (${p.role}) ↔ "${q.text.slice(0, 24)}" (${q.role})`); continue; }
        const cap = p.role === "caption" ? p : q.role === "caption" ? q : null, o = cap === p ? q : p;   // phụ đề cần khoảng thở
        if (cap && o.role !== "caption") {
          const gapY = Math.max(o.y0 - cap.y1, cap.y0 - o.y1), ovX = Math.min(cap.x1, o.x1) - Math.max(cap.x0, o.x0);
          if (ovX > 0 && gapY < 24) bao(`phude|${o.text}`, `[t=${t}s] chữ "${o.text.slice(0, 24)}" (${o.role}) ${gapY < 0 ? "đè" : "sát"} phụ đề — dời lên / xuống, giữ dải 64–76% chiều cao cho phụ đề`);
        }
      }
    };
    for (const t of times) {
      const snap = await page.evaluate((s) => window.__EXPLAINER_READCHECK__(s), t);
      for (const b of snap.texts) if (b.alpha >= .4 && b.text) seen.add(String(b.text).trim());
      soat(t, snap);
      const f = path.join(outDir, `still_${t.toFixed(2).padStart(6, "0")}.jpg`);
      fs.writeFileSync(f, await page.screenshot({type: "jpeg", quality: 82}));
      out.stills.push(f);
    }
    if (!frac && out.dur) {                                          // nhãn chỉ hiện ~1 giây lọt giữa các mốc chụp ảnh → dò chữ dày trên cả phim (chỉ đo, không chụp)
      const buoc = Math.max(.25, out.dur / 240), het = Date.now() + 60000;
      truoc = new Set();
      for (let t = .1; t < out.dur; t += buoc) {
        if (Date.now() > het) { (out.warn = out.warn || []).push(`cảnh vẽ chậm: mới dò chữ tới giây ${out.do_den}/${out.dur} — chạy lại check với các mốc giây sau đó`); break; }
        const s = Math.round(t * 100) / 100; nay = new Set();
        soat(s, await page.evaluate((x) => window.__EXPLAINER_READCHECK__(x), s));
        truoc = nay; out.do_den = s;
      }
    }
    out.texts = [...seen];
    await ctx.close();
  } finally { await browser.close(); await srv.close(); }
  console.log(JSON.stringify(out));
}

async function render() {                                           // khung → JPEG → ffmpeg (video câm; app nối đoạn + ghép tiếng sau). In "FRAME n/N" để app báo tiến độ.
  const res = resolveTargetUrl(path.resolve(target), "", REPO_ROOT);
  const srv = await startStaticServer({rootDir: REPO_ROOT, extraMount: res.extraMount});
  const browser = await launchHeadlessBrowser();
  const W = aspect === "9:16" ? 1080 : 1920, H = aspect === "9:16" ? 1920 : 1080, fps = Number(fps0 || 30);
  const job = JSON.parse(fs.readFileSync(path.resolve(a2), "utf8"));
  try {
    const ctx = await browser.newContext({viewport: {width: W, height: H}, deviceScaleFactor: 1});
    const page = await ctx.newPage();
    await page.goto(`${srv.baseUrl}${res.urlPath}?aspect=${encodeURIComponent(aspect)}&capture=1`, {waitUntil: "networkidle", timeout: 30000});
    await page.waitForFunction(() => window.READY === true && typeof window.seekTo === "function", null, {timeout: READY_MS});
    const shot = async (f) => { await page.evaluate((s) => window.seekTo(s), f / fps); return page.screenshot({type: "jpeg", quality: 92}); };
    const N = (job.probes || []).length + job.chunks.reduce((a, c) => a + c[1] - c[0], 0);
    let n = 0;
    const tick = () => { if (n++ % 15 === 0 || n === N) console.log(`FRAME ${n}/${N}`); };
    for (const f of job.probes || []) { fs.writeFileSync(path.join(job.probeDir, `${f}.jpg`), await shot(f)); tick(); }
    for (const [a, b, out] of job.chunks) {
      const ff = spawn(process.env.FFMPEG || "ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", String(fps), "-i", "-",
        "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], {stdio: ["pipe", "ignore", "pipe"]});
      let err = ""; ff.stderr.on("data", (d) => (err += d));
      const done = new Promise((ok, no) => { ff.on("error", no); ff.on("close", (c) => (c === 0 ? ok() : no(new Error("ffmpeg " + c + ": " + err.slice(-400))))); });
      for (let f = a; f < b; f++) {
        const buf = await shot(f);
        if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once("drain", r));
        tick();
      }
      ff.stdin.end(); await done;
    }
    await ctx.close();
    console.log(JSON.stringify({ok: true, frames: N}));
  } finally { await browser.close(); await srv.close(); }
}

(cmd === "check" ? check() : cmd === "render" ? render() : Promise.reject(new Error("lệnh: check | render")))
  .catch((e) => { console.error("Lỗi: " + (e && e.stack || e)); process.exit(1); });
