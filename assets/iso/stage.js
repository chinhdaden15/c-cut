/* C-Cut · Skill Minh họa — sân khấu isometric trên canvas, vẽ bằng LEMO (lemo_engine.js, MIT).
 * ISOSTAGE(canvas, SC) → draw(t): vẽ khung tại giây t của cảnh (tất định — gọi lại bao nhiêu lần cũng ra cùng hình).
 * SC (thagent/iso/scene3d.py dựng): {W, H, dur, base:{x,y,z,k}, els:[…], cam:[…], pins:[…], focus:[…], enter, exit, exitAt:{x,y,z}}
 * Mọi thời điểm t0 đã tính sẵn (giây từ đầu cảnh). */
(function () {
  const K = window.LEMO, { clamp, lerp, eo, eio, back, tri, TAU } = K;
  const INK = '#2E2522';
  const bounce = t => { t = clamp(t); const n = 7.5625, d = 2.75;
    if (t < 1 / d) return n * t * t; if (t < 2 / d) return n * (t -= 1.5 / d) * t + .75;
    if (t < 2.5 / d) return n * (t -= 2.25 / d) * t + .9375; return n * (t -= 2.625 / d) * t + .984375; };
  const ein = t => clamp(t) ** 3;
  const SOLID = new Set(['box', 'slab', 'cyl', 'cone', 'roof', 'sphere', 'prism', 'person', 'text3', 'coins']);

  function T3(c) { return typeof c === 'string' ? tri(c) : (c || tri('#D9CBB4')); }

  // ---------- phần tử ----------
  function partial(pts, a) {               // polyline 3D cắt tới tỉ lệ a
    if (a >= 1) return pts;
    const d = []; let L = 0;
    for (let i = 1; i < pts.length; i++) { const l = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1], pts[i][2] - pts[i - 1][2]); d.push(l); L += l; }
    let rem = L * a; const out = [pts[0]];
    for (let i = 1; i < pts.length && rem > 0; i++) {
      const f = Math.min(1, rem / (d[i - 1] || 1e-6)); const p = pts[i - 1], q = pts[i];
      out.push([lerp(p[0], q[0], f), lerp(p[1], q[1], f), lerp(p[2], q[2], f)]); rem -= d[i - 1];
    }
    return out;
  }

  function boxDecal(e) {
    return (iso, b) => {
      const { x, y, z, w, d, h } = b, X = x + w, Y = y + d, Z = z + h, t3 = T3(e.fill);
      const ink = { a: .55 };
      if (e.doors) {                                     // cánh cửa trên mặt trước-trái (+y)
        const n = e.doors, m = .05;
        for (let i = 0; i < n; i++) {
          const a0 = x + i * w / n + m, a1 = x + (i + 1) * w / n - m;
          iso.line3([[a0, Y + .002, z + m * 2], [a1, Y + .002, z + m * 2], [a1, Y + .002, Z - m], [a0, Y + .002, Z - m], [a0, Y + .002, z + m * 2]], INK, 1.2, { now: 1, ...ink });
          const hx = i % 2 ? a0 + .07 : a1 - .07;
          iso.line3([[hx, Y + .004, Z - h * .3], [hx, Y + .004, Z - h * .3 - .12]], INK, 2.4, { now: 1 });
        }
      }
      if (e.drawers) {
        const n = e.drawers;
        for (let i = 1; i < n; i++) iso.line3([[x + .04, Y + .002, z + i * h / n], [X - .04, Y + .002, z + i * h / n]], INK, 1.2, { now: 1, ...ink });
      }
      if (e.inset) {                                     // lòng trũng (bồn, chậu, bể)
        const p = e.inset.pad ?? .15, dp = e.inset.depth ?? .3, f = T3(e.inset.fill || '#A9CBDD');
        const ix0 = x + p, iy0 = y + p, ix1 = X - p, iy1 = Y - p, zb = Z - dp;
        iso.face3([[ix0, iy0, zb], [ix1, iy0, zb], [ix1, iy1, zb], [ix0, iy1, zb]], t3, { both: 1, color: f[0] });
        iso.face3([[ix0, iy0, zb], [ix0, iy1, zb], [ix0, iy1, Z], [ix0, iy0, Z]], t3, { both: 1, color: t3[2] });
        iso.face3([[ix0, iy0, zb], [ix1, iy0, zb], [ix1, iy0, Z], [ix0, iy0, Z]], t3, { both: 1, color: t3[1] });
      }
      if (e.label3) iso.text3Now(e.label3, x + w * .5, Y + .01, z + h * .62, { plane: 'xz', size: Math.min(h * .35, .5), tri: INK, align: 'center', weight: 800 });
    };
  }

  function drawEl(iso, e, t, ctx) {
    const g = iso.g, a = clamp((t - e.t0) / (e.dur || .6));
    if (a <= 0 && !(e.t0 < 0)) return;
    const A = e.t0 < 0 ? 1 : a;
    const dz = SOLID.has(e.type) && !e.still ? (1 - bounce(A)) * (e.drop ?? 1.4) : 0;
    iso.keep = ctx.keep(e);
    const z = (e.z || 0) + dz, fill = e.fill;
    switch (e.type) {
      case 'room': {
        const { w, d, h } = e, th = e.t ?? .12, gh = h * eo(clamp(A * 1.6 - .3)), fl = T3(e.floor || '#EDE3CF'), wl = T3(e.wall || '#F6F0E4');
        iso.box(0, 0, -th, w, d, th, fl, { layer: 0, cull: false });
        if (gh > .01) {
          if (e.walls !== 'right') iso.box(-th, -th, -th, th, d + th, gh + th, wl, { layer: 0, cull: false });
          if (e.walls !== 'left') iso.box(0, -th, -th, w, th, gh + th, wl, { layer: 0, cull: false });
        }
        const s = e.tiles || e.floor_tiles, al = .16 * clamp(A * 2 - 1);
        if (s && al > 0) {
          const o = { layer: 0, depth: 1e6, a: al };
          for (let i = s; i < w - 1e-6; i += s) iso.line3([[i, 0, .001], [i, d, .001]], INK, 1, o);
          for (let j = s; j < d - 1e-6; j += s) iso.line3([[0, j, .001], [w, j, .001]], INK, 1, o);
          if (e.tiles) {
            for (let zz = s; zz < gh - 1e-6; zz += s) { iso.line3([[.001, 0, zz], [.001, d, zz]], INK, 1, o); iso.line3([[0, .001, zz], [w, .001, zz]], INK, 1, o); }
            for (let i = s; i < w - 1e-6; i += s) iso.line3([[i, .001, 0], [i, .001, gh]], INK, 1, o);
            for (let j = s; j < d - 1e-6; j += s) iso.line3([[.001, j, 0], [.001, j, gh]], INK, 1, o);
          }
        }
        break;
      }
      case 'box': case 'slab': {
        const o = { decal: boxDecal(e), bias: e.bias || 0 };
        if (e.cut != null) {                             // mặt cắt: nắp + 2 mặt trước trượt ra rồi biến mất, lộ ruột
          const c = clamp((t - e.cut) / .7);
          if (c > 0) {
            o.skip = [0, 1, 2]; o.bias = (o.bias || 0) - 50;
            const X = e.x + e.w, Y = e.y + e.d, Z = z + e.h, t3 = T3(fill);
            iso.add(e.x + e.y + z - 60, () => {
              iso.face3([[e.x, e.y, z], [X, e.y, z], [X, Y, z], [e.x, Y, z]], t3, { both: 1, color: t3[2] });
              iso.face3([[e.x, e.y, z], [e.x, e.y, Z], [X, e.y, Z], [X, e.y, z]], t3, { both: 1, color: t3[1] });
              iso.face3([[e.x, e.y, z], [e.x, Y, z], [e.x, Y, Z], [e.x, e.y, Z]], t3, { both: 1, color: t3[2] });
            });
            if (c < 1) {
              const s = eo(c) * .8, al = 1 - c;
              iso.add(1e5, () => { iso.alpha = al;
                iso.face3([[e.x, Y + s, z], [X, Y + s, z], [X, Y + s, Z], [e.x, Y + s, Z]], t3, { both: 1, color: t3[1] });
                iso.face3([[X + s, e.y, z], [X + s, Y, z], [X + s, Y, Z], [X + s, e.y, Z]], t3, { both: 1, color: t3[2] });
                iso.face3([[e.x, e.y, Z + s], [X, e.y, Z + s], [X, Y, Z + s], [e.x, Y, Z + s]], t3, { both: 1, color: t3[0] });
                iso.alpha = 1; }, 2);
            }
          }
        }
        iso.box(e.x, e.y, z, e.w, e.d, e.h, T3(fill), o);
        break;
      }
      case 'cyl': iso.cyl(e.x, e.y, z, e.r, e.h, T3(fill), { axis: e.axis, bias: e.bias || 0 }); break;
      case 'cone': iso.cone(e.x, e.y, z, e.r, e.h, T3(fill), { n: e.sides || 20 }); break;
      case 'sphere': iso.sphere(e.x, e.y, z + e.r, e.r, T3(fill)); break;
      case 'roof': iso.roof(e.x, e.y, z, e.w, e.d, e.h, T3(fill), { ridge: e.ridge || 'x', over: e.over || .08 }); break;
      case 'prism': iso.prism(e.pts, z, e.h, T3(fill)); break;
      case 'coins': {
        const n = e.n || 5, r = e.r || .22;
        for (let i = 0; i < n; i++) { const ai = clamp(A * n - i); if (ai <= 0) break;
          iso.cyl(e.x, e.y, (e.z || 0) + i * .07 + (1 - bounce(ai)) * .8, r, .06, T3(fill || '#E2B04A')); }
        break;
      }
      case 'poly': {
        const pts = e.pts.map(p => [p[0], p[1], (p[2] || 0)]);
        const W = pts.reduce((s, p) => s + p[0] + p[1] + p[2], 0) / pts.length;
        iso.add(W + (e.bias || 0), () => { iso.alpha = eo(A); iso.face3(pts, T3(fill), { both: 1 }); iso.alpha = 1; }, e.layer ?? 1);
        break;
      }
      case 'line': case 'arrow': {
        const pts = e.type === 'arrow' ? [e.from, e.to] : e.pts.map(p => [p[0], p[1], p[2] || 0]);
        const q = partial(pts, eio(A)), c = e.color || INK, w = (e.w || (e.type === 'arrow' ? 3 : 2.4)) * (ctx.zk || 1);
        const o = { bias: e.bias || 0, layer: e.layer ?? (e.type === 'arrow' ? 2 : 1) };
        if (e.dash) o.dash = [w * 3, w * 2.4], o.off = -t * 30 * (e.flow ? 1 : 0);
        iso.line3(q, c, w, o);
        if (e.type === 'arrow' && A > .85) {
          const p = iso.L(...e.to), b = iso.L(...e.from), an = Math.atan2(p[1] - b[1], p[0] - b[0]), L = 9 + w * 2.2, s = back(clamp((A - .85) / .15), 2);
          iso.add(1e5, () => { g.beginPath(); g.moveTo(p[0], p[1]); g.lineTo(p[0] - L * s * Math.cos(an - .45), p[1] - L * s * Math.sin(an - .45));
            g.lineTo(p[0] - L * s * Math.cos(an + .45), p[1] - L * s * Math.sin(an + .45)); g.closePath(); g.fillStyle = iso.col(c); g.fill(); }, 2);
        }
        break;
      }
      case 'wall_rect': {
        const a0 = e.a0, a1 = e.a1, z0 = e.z0, z1 = e.z1, L = e.wall === 'left';
        const P = (a, zz, eps = .006) => L ? [eps, a, zz] : [a, eps, zz];
        const st = e.style || 'frame', c = e.color || (st === 'door' ? '#C9A47A' : st === 'window' || st === 'glass' ? '#CFE3EC' : '#C9A47A');
        iso.add(1e6, () => {
          iso.alpha = eo(A);
          const pts = [P(a0, z0), P(a1, z0), P(a1, z1), P(a0, z1)];
          if (st !== 'frame') iso.face3(pts, T3(c), { both: 1, color: st === 'fill' ? c : T3(c)[0] });
          iso.line3([...pts, pts[0]], INK, 1.6, { now: 1 });
          if (st === 'window') { const am = (a0 + a1) / 2, zm = (z0 + z1) / 2;
            iso.line3([P(am, z0), P(am, z1)], INK, 1.4, { now: 1 }); iso.line3([P(a0, zm), P(a1, zm)], INK, 1.4, { now: 1 }); }
          if (st === 'frame') { const k = Math.min(a1 - a0, z1 - z0) * .12; const q = [P(a0 + k, z0 + k), P(a1 - k, z0 + k), P(a1 - k, z1 - k), P(a0 + k, z1 - k)];
            iso.line3([...q, q[0]], e.color || '#A97C45', 1.4, { now: 1 }); }
          iso.alpha = 1;
        }, 0);
        break;
      }
      case 'person': {                                   // người tối giản; "path" = đi theo các điểm
        let x = e.x, y = e.y, face = e.face || 1, bob = 0;
        if (e.path && e.mt != null) {
          const m = eio(clamp((t - e.mt) / (e.md || 2))), pts = [[e.x, e.y], ...e.path];
          const seg = Math.min(pts.length - 2, Math.floor(m * (pts.length - 1))), f = m * (pts.length - 1) - seg;
          x = lerp(pts[seg][0], pts[seg + 1][0], f); y = lerp(pts[seg][1], pts[seg + 1][1], f);
          const dx = (pts[seg + 1][0] - pts[seg][0]) - (pts[seg + 1][1] - pts[seg][1]); if (Math.abs(dx) > 1e-3) face = dx > 0 ? 1 : -1;
          if (m > 0 && m < 1) bob = Math.abs(Math.sin(t * 9)) * .04;
        }
        const h = e.h || 1.7;
        iso.bill(x, y, z, (gg) => K.person(gg, { h, body: e.body || '#3C7FB1', hair: e.hair || '#3A2A22', hat: e.hat, face, bob: bob * h, arm: e.arm ?? .2, skin: e.skin }), { r: h });
        break;
      }
      case 'text3': iso.text3(e.text, e.x, e.y, z, { plane: e.plane || 'xy', size: e.size || 1, extrude: e.extrude ?? .15, tri: T3(fill || '#C8552F'), weight: 800, align: e.align || 'left' }); break;
      case 'glow': {
        const [sx, sy] = iso.L(e.x, e.y, e.z || 0), R = (e.r || .7) * iso.cam.k * (1 + .05 * Math.sin(t * 3));
        iso.add(1e5, () => { const gr = g.createRadialGradient(sx, sy, 0, sx, sy, R); gr.addColorStop(0, `rgba(246,211,126,${.8 * eo(A)})`); gr.addColorStop(1, 'rgba(246,211,126,0)');
          g.save(); g.translate(sx, sy); g.scale(1, .55); g.translate(-sx, -sy); g.fillStyle = gr; g.beginPath(); g.arc(sx, sy, R, 0, TAU); g.fill(); g.restore(); }, 2);
        break;
      }
      case 'stain': {
        const n = 18, r = e.r || .4, pts = [];
        for (let i = 0; i < n; i++) { const an = i / n * TAU, rr = r * (1 + .18 * Math.sin(i * 2.7)) * eo(A); pts.push([e.x + Math.cos(an) * rr, e.y + Math.sin(an) * rr]); }
        iso.flat(pts, (e.z || 0) + .003, e.color || '#B9A57E', { a: .55, layer: 0, depth: 1e6 });
        break;
      }
      case 'drops': case 'rain': {
        const n = e.n || (e.type === 'rain' ? 14 : 4), c = e.color || '#5A9BCB';
        iso.add(1e5, () => {
          for (let i = 0; i < n; i++) {
            const ph = (t * (e.type === 'rain' ? 1.6 : .9) + i / n + (i * .37) % 1) % 1;
            const px = e.type === 'rain' ? lerp(e.x0, e.x1, (i * .61) % 1) : e.x + (i % 2) * .08, py = e.y;
            const pz = (e.z || 1.5) - ph * (e.fall || 1.4);
            const [sx, sy] = iso.L(px, py, pz), s = iso.cam.k * .07 * eo(A);
            g.save(); g.globalAlpha = (1 - ph) * eo(A);
            if (e.type === 'rain') { g.strokeStyle = c; g.lineWidth = 2; g.beginPath(); g.moveTo(sx, sy); g.lineTo(sx - s * .8, sy + s * 3); g.stroke(); }
            else { g.fillStyle = c; g.beginPath(); g.moveTo(sx, sy - s * 2); g.bezierCurveTo(sx + s * 1.2, sy - s * .6, sx + s, sy + s, sx, sy + s); g.bezierCurveTo(sx - s, sy + s, sx - s * 1.2, sy - s * .6, sx, sy - s * 2); g.fill(); }
            g.restore();
          }
        }, 2);
        break;
      }
      case 'mark': {
        const [sx, sy] = iso.L(e.x, e.y, e.z || 0), s = back(A, 2.4), R = 17 * s;
        const c = e.color || (e.kind === 'check' ? '#5E8C4E' : '#C8552F');
        iso.add(1e7, () => {
          g.save(); g.beginPath(); g.arc(sx, sy, R + 6 + 4 * Math.sin(t * 5), 0, TAU); g.fillStyle = 'rgba(200,85,47,.18)'; g.fill();
          g.beginPath(); g.arc(sx, sy, R, 0, TAU); g.fillStyle = c; g.fill(); g.lineWidth = 2; g.strokeStyle = INK; g.stroke();
          g.strokeStyle = '#FFF'; g.fillStyle = '#FFF'; g.lineWidth = 3.4 * s; g.lineCap = 'round'; const q = R * .42;
          if (e.kind === 'x') { g.beginPath(); g.moveTo(sx - q, sy - q); g.lineTo(sx + q, sy + q); g.moveTo(sx + q, sy - q); g.lineTo(sx - q, sy + q); g.stroke(); }
          else if (e.kind === 'check') { g.beginPath(); g.moveTo(sx - q, sy); g.lineTo(sx - q * .2, sy + q * .8); g.lineTo(sx + q, sy - q * .7); g.stroke(); }
          else if (e.kind === 'warn') { g.font = `800 ${R * 1.3}px Montserrat`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('!', sx, sy + 1); }
          g.restore();
        }, 3);
        break;
      }
    }
    iso.keep = false;
  }

  // ---------- lớp màn hình: ghim nhãn, vòng bám, lưới biểu tượng ----------
  const ICONS = {
    cube: (g, x, y, s, on) => K.ICON.box(g, x, y, s, on ? K.PAL.red : K.PAL.stone, on),
    box: (g, x, y, s, on) => K.ICON.box(g, x, y, s, on ? K.PAL.blue : K.PAL.stone, on),
    sack: (g, x, y, s, on) => K.ICON.sack(g, x, y, s, on), sun: (g, x, y, s, on) => K.ICON.sun(g, x, y, s, on),
    moon: (g, x, y, s, on) => K.ICON.moon(g, x, y, s, on), bean: (g, x, y, s, on) => K.ICON.bean(g, x, y, s, undefined, on),
    cherry: (g, x, y, s, on) => K.ICON.cherry(g, x, y, s, on),
    coin: (g, x, y, s, on) => { g.save(); g.fillStyle = on ? '#B0832A' : '#D8CCB6'; g.beginPath(); g.ellipse(x, y + s * .06, s * .36, s * .2, 0, 0, TAU); g.fill();
      g.fillStyle = on ? '#E9BE5C' : '#E6DCC8'; g.beginPath(); g.ellipse(x, y - s * .04, s * .36, s * .2, 0, 0, TAU); g.fill(); g.restore(); },
    drop: (g, x, y, s, on) => { g.save(); g.fillStyle = on ? '#3C7FB1' : '#D8CCB6'; g.beginPath(); g.moveTo(x, y - s * .42); g.bezierCurveTo(x + s * .34, y - s * .05, x + s * .3, y + s * .32, x, y + s * .32);
      g.bezierCurveTo(x - s * .3, y + s * .32, x - s * .34, y - s * .05, x, y - s * .42); g.fill(); g.restore(); },
    person: (g, x, y, s, on) => { g.save(); g.translate(x, y + s * .42); g.scale(s / 3.4 * 3, s / 3.4 * 3); K.person(g, { h: .3, body: on ? '#3C7FB1' : '#CFC2AA', skin: on ? '#C98B62' : '#DCD0BA', hair: on ? '#3A2A22' : '#CFC2AA' }); g.restore(); },
  };

  window.ISOSTAGE = function (cv, SC) {
    const g = cv.getContext('2d'), W = SC.W, H = SC.H, iso = new K.Iso(g, W, H), D = SC.dur, base = SC.base;
    const keepSet = new Set();
    const ctx = { keep: e => keepSet.size > 0 && !!e.id && keepSet.has(e.id), zk: 1 };
    const keys = (SC.cam || []).slice().sort((a, b) => a.t - b.t);

    function camAt(t) {
      let c = { x: base.x, y: base.y, z: base.z, k: base.k };
      for (const kf of keys) {                          // mỗi khoá: chuyển từ trạng thái hiện tại tới đích trong kf.dur
        if (t <= kf.t) break;
        const e = eio(clamp((t - kf.t) / (kf.dur || 1.2)));
        c = { x: lerp(c.x, kf.x, e), y: lerp(c.y, kf.y, e), z: lerp(c.z, kf.z, e), k: Math.exp(lerp(Math.log(c.k), Math.log(kf.k), e)) };
      }
      c.k *= 1 + .045 * t / Math.max(D, 1);             // trôi nhẹ suốt cảnh: không bao giờ đứng hình
      if (SC.enter === 'push') {                         // vào cảnh: từ cận cảnh lùi ra
        const e = eo(clamp(t / .9)); c.k *= Math.exp(lerp(Math.log(1.8), 0, e));
      } else if (SC.enter === 'rise') {
        const e = eo(clamp(t / 1.6)); c.k *= Math.exp(lerp(Math.log(1.12), 0, e));
      }
      if (SC.exit === 'push' && t > D - .55) {          // rời cảnh: lao vào vật đang nói
        const e = ein((t - (D - .55)) / .55), f = SC.exitAt || c;
        c = { x: lerp(c.x, f.x, e), y: lerp(c.y, f.y, e), z: lerp(c.z, f.z, e), k: c.k * Math.exp(lerp(0, Math.log(2.4), e)) };
      }
      return c;
    }

    function draw(t) {
      g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, W, H);
      iso.cam = camAt(t); ctx.zk = Math.sqrt(iso.cam.k / base.k);       // nét dày (ống, dây) to theo zoom
      let dx = 0, al = 1;
      if (SC.enter === 'pan') dx += (1 - eo(clamp(t / .65))) * W * .95;
      if (SC.exit === 'pan' && t > D - .5) dx -= ein((t - (D - .5)) / .5) * W * .95;
      if (SC.enter === 'push') al *= clamp(t / .15);
      if (SC.exit === 'push') al *= clamp((D - t) / .14);
      keepSet.clear(); let ds = 0;
      for (const f of SC.focus || []) { const v = eo(clamp((t - f.t) / .5)); if (v > 0) { ds = Math.max(ds, v); f.ids.forEach(i => keepSet.add(i)); } }
      iso.desat = ds;
      g.save(); g.translate(dx, 0); g.globalAlpha = al;
      for (const e of SC.els) drawEl(iso, e, t, ctx);
      iso.flush();
      for (const r of SC.rings || []) { const a = clamp((t - r.t0) / .6); if (a <= 0) continue; const [sx, sy] = iso.P(r.x, r.y, r.z); K.ring(g, sx, sy, r.r || 46, a, t, r.tag, { ts: 26 }); }
      for (const ic of SC.icons || []) {
        const a = clamp((t - ic.t0) / (ic.dur || 1.2)); if (a <= 0) continue;
        let [sx, sy] = ic.pos ? iso.P(...ic.pos) : [W / 2, H / 2]; sx += ic.dx || 0; sy += ic.dy || 0;
        const n = ic.n, cols = ic.cols || Math.min(n, 10), s = ic.size || 34, wv = cols * s;
        K.iconGrid(g, sx - wv / 2, sy, n, n * a, cols, s, ICONS[ic.icon] || ICONS.cube);
        if (ic.label) K.haloText(g, ic.label, sx, sy - 12, { font: '800 26px Montserrat', align: 'center', track: 2 });
      }
      for (const p of SC.pins || []) {
        const a = clamp((t - p.t0) / 1.3); if (a <= 0) continue;
        K.pin(iso, p.x, p.y, p.z, { a, title: p.text, dir: p.dir, up: p.up ?? 110, len: p.len ?? 46, num: p.num, unit: p.unit, ts: 27, ns: 50, dot: '#C8552F' });
      }
      for (const n of SC.insets || []) {
        const a = clamp((t - n.t0) / 1.1); if (a <= 0) continue;
        const [ax, ay] = iso.P(n.ax, n.ay, n.az);
        K.inset(iso, ax, ay, n.cx, n.cy, n.r, a, (gg, cx, cy, R) => {
          const sub = new K.Iso(gg, W, H); sub.cam = { x: n.cam.x, y: n.cam.y, z: n.cam.z, k: n.cam.k * (R / n.r) };
          gg.save(); gg.translate(cx - W / 2, cy - H / 2);
          for (const e of n.els) drawEl(sub, e, t, { keep: () => false });
          sub.flush(); gg.restore();
        }, { bg: '#FBF4E6' });
      }
      g.restore();
    }
    return draw;
  };
})();
