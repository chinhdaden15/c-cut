/* C-Cut · Skill Minh họa — chế độ PHIM HOẠT HÌNH (filmkit), vẽ trên engine isometric LEMO (lemo_engine.js, MIT).
 * Một thế giới liên tục, camera bay liên tục, ánh sáng theo giờ trong ngày (trời, nắng, đèn cửa sổ ban đêm), người đi bộ có bước chân.
 * film.js của từng video:  FILM(function (K) { …dựng sẵn…; return function (t) { …vẽ khung tại giây t… }; });
 * Mọi thứ phải TẤT ĐỊNH theo t (không Math.random, không Date) — dùng K.hash(n) khi cần ngẫu nhiên.
 * Thứ tự trong 1 khung: K.light(giờ) → K.sky(t) → K.camera(keys, t) → vẽ thế giới (tự xếp chiều sâu) → kit tự flush, vẽ quầng sáng, rồi K.over(...) */
(function () {
  const L = window.LEMO, { C30, TAU, clamp, lerp, seg, ss, eo, eio, back, hash, rgb, css, mix, hex, tri, Iso } = L;
  let FILMFN = null;
  window.FILM = fn => { FILMFN = fn; };

  window.FILMRUN = function (cv, CUE) {
    const g = cv.getContext('2d'), W = cv.width, H = cv.height, iso = new Iso(g, W, H);
    const K = Object.assign({}, L, { g, W, H, iso, CUE, dur: CUE.dur, N: 0, D: 0, hour: 12, t: 0 });
    let glows = [], overs = [];
    const norm = s => s.normalize('NFC').toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
    const WN = CUE.words.map(w => norm(w.w));

    // ---------- thời gian theo lời ----------
    K.at = function (phrase, from = 0) {          // giây bắt đầu của cụm từ trong lời đọc (tìm từ giây `from`)
      const q = norm(String(phrase)).split(' ');
      for (let i = 0; i < WN.length; i++) {
        if (CUE.words[i].t < from - .01) continue;
        let ok = true; for (let j = 0; j < q.length; j++) if (WN[i + j] !== q[j]) { ok = false; break; }
        if (ok) return CUE.words[i].t;
      }
      return from;
    };
    K.end = function (phrase, from = 0) {         // giây KẾT THÚC của cụm từ
      const q = norm(String(phrase)).split(' '), s = K.at(phrase, from);
      const i = CUE.words.findIndex(w => Math.abs(w.t - s) < 1e-6);
      return i >= 0 ? CUE.words[Math.min(CUE.words.length - 1, i + q.length - 1)].e : s;
    };
    K.sent = i => CUE.sents[Math.max(0, Math.min(CUE.sents.length - 1, i))];   // {s, e, text}
    K.u = (t, a, b) => clamp((t - a) / (b - a));                              // 0→1 trong [a,b]
    K.inout = (t, a, b, f = .4) => Math.min(ss(seg(t, a, a + f)), 1 - ss(seg(t, b - f, b)));   // hiện trong [a,b]

    // ---------- ánh sáng theo giờ ----------
    const NIGHT = '#1C2448', DUSK = '#F0895A';
    K.light = function (h) {                      // h = giờ (0–24). 7–17 ngày · 18–19 hoàng hôn · 20–5 đêm
      h = ((h % 24) + 24) % 24; K.hour = h;
      const day = ss(seg(h, 4.5, 7.5)) * (1 - ss(seg(h, 17.3, 20.2)));
      K.N = 1 - day;
      K.D = clamp(Math.max(1 - Math.abs(h - 18.4) / 1.7, (1 - Math.abs(h - 5.8) / 1.4) * .75));
    };
    const cache = new Map();
    K.tint = function (c) {                       // màu gốc → màu dưới ánh sáng hiện tại
      const key = c + '|' + K.N.toFixed(2) + '|' + K.D.toFixed(2);
      let r = cache.get(key); if (r) return r;
      let v = mix(c, NIGHT, K.N * .62); v = mix(hex(v), DUSK, K.D * .2 * (1 - K.N * .5));
      r = hex(v); if (cache.size > 4000) cache.clear(); cache.set(key, r); return r;
    };
    K.T = c => { const k = 'T' + c + '|' + K.N.toFixed(2) + '|' + K.D.toFixed(2); let r = cache.get(k); if (!r) { r = tri(K.tint(c)); cache.set(k, r); } return r; };

    // ---------- bầu trời (vẽ ngay, nằm sau thế giới) ----------
    K.sky = function (t, o = {}) {
      const top = hex(mix(hex(mix('#86C1E6', '#0D1330', K.N)), '#5E6CA6', K.D * .6));
      const bot = hex(mix(hex(mix('#EAF3EE', '#2B3765', K.N)), '#F7B47C', K.D * .85));
      const gr = g.createLinearGradient(0, 0, 0, H); gr.addColorStop(0, top); gr.addColorStop(.75, bot); gr.addColorStop(1, bot);
      g.fillStyle = gr; g.fillRect(0, 0, W, H);
      if (K.N > .05) for (let i = 0; i < 90; i++) {         // sao
        const a = K.N * (.4 + .6 * (.5 + .5 * Math.sin(t * (1 + hash(i) * 3) + i))) * (1 - hash(i + 7) * .4);
        g.fillStyle = `rgba(255,248,225,${a * .9})`; g.beginPath(); g.arc(hash(i + 1) * W, hash(i + 2) * H * .55, 1 + hash(i + 3) * 2.2, 0, TAU); g.fill();
      }
      const h = K.hour;
      if (h > 5 && h < 19.5) {                     // mặt trời đi theo giờ
        const u = (h - 5.5) / 13.5, sx = W * (.08 + .84 * u), sy = H * (.5 - Math.sin(clamp(u) * Math.PI) * .38);
        const sc = K.D > .2 ? '#FFB46A' : '#FFE9A8', R = 54;
        const hg = g.createRadialGradient(sx, sy, 0, sx, sy, R * 5); hg.addColorStop(0, css(rgb(sc), .55)); hg.addColorStop(1, css(rgb(sc), 0));
        g.fillStyle = hg; g.fillRect(sx - R * 5, sy - R * 5, R * 10, R * 10);
        g.fillStyle = sc; g.beginPath(); g.arc(sx, sy, R, 0, TAU); g.fill();
      }
      if (K.N > .3) {                              // trăng
        const a = ss(seg(K.N, .3, .8)), mx = W * .78, my = H * .12;
        g.globalAlpha = a; g.fillStyle = '#F4ECD6'; g.beginPath(); g.arc(mx, my, 44, 0, TAU); g.fill();
        g.fillStyle = top; g.beginPath(); g.arc(mx + 20, my - 12, 38, 0, TAU); g.fill(); g.globalAlpha = 1;
      }
      const nc = o.clouds ?? 6;                     // mây trôi
      for (let i = 0; i < nc; i++) {
        const sp = 12 + hash(i + 20) * 18, y = H * (.06 + hash(i + 21) * .4), s = .7 + hash(i + 22) * .9;
        const x = ((hash(i + 23) * (W + 600) + t * sp) % (W + 600)) - 300;
        K.cloud(x, y, s, .85 - K.N * .45);
      }
    };
    K.cloud = function (x, y, s, a = .9) {      // mây: một hình liền (không chồng lớp trong suốt)
      g.save(); g.translate(x, y); g.scale(s, s); g.globalAlpha = a; g.fillStyle = K.tint('#FFFFFF');
      g.beginPath(); g.moveTo(-40, 30); g.arc(-10, 10, 32, Math.PI * .75, Math.PI * 1.5); g.arc(40, -8, 46, Math.PI * 1.1, Math.PI * 1.85);
      g.arc(92, 8, 34, Math.PI * 1.35, Math.PI * .25); g.lineTo(-40, 34); g.closePath(); g.fill();
      g.fillStyle = K.tint('#DCE6EE'); g.globalAlpha = a * .6; g.fillRect(-36, 26, 150, 8); g.restore();
    };

    // ---------- camera ----------
    K.camera = function (keys, t) {               // keys: [{t, at:[x,y,z], k}] — đi mượt (eio) giữa các mốc, zoom theo log
      let a = keys[0], b = keys[0], u = 0;
      if (t >= keys[keys.length - 1].t) a = b = keys[keys.length - 1];
      else for (let i = 0; i < keys.length - 1; i++) if (t >= keys[i].t && t < keys[i + 1].t) { a = keys[i]; b = keys[i + 1]; u = (b.ease || eio)(seg(t, a.t, b.t)); break; }
      const c = iso.cam;
      c.x = lerp(a.at[0], b.at[0], u); c.y = lerp(a.at[1], b.at[1], u); c.z = lerp(a.at[2] || 0, b.at[2] || 0, u);
      c.k = Math.exp(lerp(Math.log(a.k), Math.log(b.k), u));
      return c;
    };

    // ---------- hiệu ứng mọc / rơi ----------
    K.pop = (t, t0, d = .55) => t0 == null ? 1 : back(seg(t, t0, t0 + d), 1.6);      // 0→1 có nảy
    K.grow = function (x, y, s, fn, z = 0) {      // vẽ fn() với gốc toạ độ ở (x,y,z), co giãn s (mọc từ đất)
      if (s <= .002) return; iso.push(x, y, z, 0, s); fn(); iso.pop();
    };
    K.drop = function (x, y, t, t0, fn, hgt = 6) { // rơi từ trên xuống, nảy nhẹ
      if (t0 != null && t < t0) return;
      const u = t0 == null ? 1 : clamp((t - t0) / .7), b = 1 - (u < .6 ? (u / .6) ** 2 : 1 - Math.sin((u - .6) / .4 * Math.PI) * .12) ;
      iso.push(x, y, hgt * Math.max(0, b), 0, 1); fn(); iso.pop();
    };

    // ---------- đảo / mặt đất ----------
    K.island = function (x, y, w, d, o = {}) {    // tấm đất nổi (mặt cỏ + thân đất), rise 0→1 = trồi lên
      const r = o.rise ?? 1; if (r <= 0) return; const dz = (1 - r) * -6, dep = o.depth ?? 1.6;
      iso.push(0, 0, dz, 0, 1);
      iso.box(x, y, -dep, w, d, dep - .25, K.T(o.soil || '#9B7653'), { layer: -1 });
      iso.box(x, y, -.25, w, d, .25, K.T(o.top || '#9CC069'), { layer: -1, bias: 1 });
      iso.pop();
    };
    K.tiles = function (x, y, w, d, s, c, a = .25) { // kẻ ô lát nền
      for (let i = 1; i < w / s; i++) iso.line3([[x + i * s, y, .01], [x + i * s, y + d, .01]], K.tint(c), 1, { a, layer: 0, depth: -100 });
      for (let j = 1; j < d / s; j++) iso.line3([[x, y + j * s, .01], [x + w, y + j * s, .01]], K.tint(c), 1, { a, layer: 0, depth: -100 });
    };
    K.road = (pts, c = '#E3D2AE', wdt = 1.6) => iso.line3(pts.map(p => [p[0], p[1], .005]), K.tint(c), wdt, { world: 1, layer: 0, depth: -1e4 });

    // ---------- nhà, cửa sổ sáng đèn ----------
    K.house = function (x, y, w, d, h, o = {}) {
      const lit = o.lit ?? ss(seg(K.N, .35, .8)), wall = o.wall || '#E8D7B5', nwx = o.winX ?? Math.max(1, Math.round(d / 1.4)), nwy = o.winY ?? Math.max(1, Math.round(w / 1.4));
      const floors = o.floors || 1, fh = h / floors;
      const dec = iso2 => {
        const X = x + w, Y = y + d, glass = hex(mix(K.tint('#6E8496'), '#FFC964', lit)), fr = K.tint(o.frame || '#5B4636');
        for (let f = 0; f < floors; f++) {
          const z0 = f * fh + fh * .38, z1 = f * fh + fh * .78;
          for (let i = 0; i < nwy; i++) {          // mặt +y (trái-trước)
            const a0 = x + (i + .3) * w / nwy, a1 = x + (i + .7) * w / nwy;
            if (o.door && f === 0 && i === (nwy >> 1)) continue;
            iso2.face3([[a0, Y + .01, z0], [a1, Y + .01, z0], [a1, Y + .01, z1], [a0, Y + .01, z1]], null, { both: 1, color: glass });
            iso2.line3([[a0, Y + .012, z0], [a1, Y + .012, z0], [a1, Y + .012, z1], [a0, Y + .012, z1], [a0, Y + .012, z0]], fr, 1.5, { now: 1 });
            if (lit > .05) glows.push([...iso2.w((a0 + a1) / 2, Y, (z0 + z1) / 2), .9 * (z1 - z0) + .4, '#FFC964', lit * .5]);
          }
          for (let i = 0; i < nwx; i++) {          // mặt +x (phải-trước)
            const a0 = y + (i + .3) * d / nwx, a1 = y + (i + .7) * d / nwx;
            iso2.face3([[X + .01, a0, z0], [X + .01, a1, z0], [X + .01, a1, z1], [X + .01, a0, z1]], null, { both: 1, color: hex(mix(glass, '#231A2C', .12)) });
            iso2.line3([[X + .012, a0, z0], [X + .012, a1, z0], [X + .012, a1, z1], [X + .012, a0, z1], [X + .012, a0, z0]], fr, 1.5, { now: 1 });
            if (lit > .05) glows.push([...iso2.w(X, (a0 + a1) / 2, (z0 + z1) / 2), .9 * (z1 - z0) + .4, '#FFC964', lit * .45]);
          }
        }
        if (o.door) { const m = x + w / 2; iso2.face3([[m - .3, Y + .01, 0], [m + .3, Y + .01, 0], [m + .3, Y + .01, Math.min(1.5, fh * .8)], [m - .3, Y + .01, Math.min(1.5, fh * .8)]], null, { both: 1, color: K.tint(o.doorColor || '#6B4A33') }); }
        if (o.decal) o.decal(iso2);
      };
      iso.box(x, y, 0, w, d, h, K.T(wall), { decal: dec });
      if (o.roof === 'gable' || o.roof === undefined) iso.roof(x, y, h, w, d, o.roofH ?? Math.min(w, d) * .45, K.T(o.roofColor || '#B4573A'), { ridge: o.ridge || (w > d ? 'x' : 'y'), over: .15 });
      else if (o.roof === 'flat') iso.box(x - .1, y - .1, h, w + .2, d + .2, .18, K.T(o.roofColor || wall));
    };

    // ---------- cây, đèn, khói, nước ----------
    K.tree = function (x, y, s = 1, o = {}) {
      const sw = Math.sin(K.t * 1.3 + x * .7 + y) * .06 * s, leaf = o.leaf || '#5E8C4A';
      iso.cyl(x, y, 0, .12 * s, 1.1 * s, K.T(o.trunk || '#8A5E3B'), { n: 8 });
      if (o.kind === 'pine') { iso.cone(x + sw, y, .7 * s, .8 * s, 1.6 * s, K.T(leaf), { n: 9 }); iso.cone(x + sw, y, 1.4 * s, .6 * s, 1.2 * s, K.T(leaf), { n: 9 }); }
      else if (o.kind === 'palm') { for (let i = 0; i < 6; i++) { const a = i / 6 * TAU; iso.line3([[x, y, 1.1 * s], [x + Math.cos(a) * .9 * s + sw, y + Math.sin(a) * .9 * s, .75 * s]], K.tint(leaf), 7, {}); } }
      else iso.sphere(x + sw, y, 1.55 * s, .75 * s, K.T(leaf));
    };
    K.glow = (x, y, z, r, c = '#FFC964', a = 1) => glows.push([x, y, z, r, c, a]);
    K.torch = function (x, y, h = 1.6) {
      iso.cyl(x, y, 0, .05, h, K.T('#5B4636'), { n: 6 });
      const f = .8 + .2 * Math.sin(K.t * 17 + x) * Math.sin(K.t * 5.3 + y), on = .35 + K.N * .65;
      iso.sphere(x, y, h + .12, .13 * f, ['#FFE7A0', '#FFB347', '#E8742C']);
      glows.push([x, y, h + .1, 1.6 * f, '#FFB347', on]);
    };
    K.smoke = function (x, y, z, t, c = '#E8E4DC', n = 5) {
      for (let k = 0; k < n; k++) {
        const ph = (t * .4 + k / n) % 1, r = .15 + ph * .45;
        iso.sphere(x + ph * .6 + Math.sin(ph * 6 + k) * .1, y - ph * .3, z + ph * 2.2, r, tri(K.tint(c)), { hi: false, bias: 50 });
      }
    };
    K.flow = function (pts, t, o = {}) {          // dòng nước / chất lỏng chạy theo đường
      const c = o.color || '#6FA8C9', wd = o.w || 10;
      iso.line3(pts, K.tint(c), wd, { layer: o.layer ?? 1, bias: o.bias || 0, a: o.a ?? 1 });
      iso.line3(pts, hex(mix(K.tint(c), '#FFFFFF', .55)), wd * .35, { layer: o.layer ?? 1, bias: (o.bias || 0) + .01, dash: [wd * 1.2, wd * 2.4], off: -t * (o.speed || 60), a: o.a ?? 1 });
    };
    K.water = function (x, y, w, d, t, c = '#7DB6D3') {
      iso.flat([[x, y], [x + w, y], [x + w, y + d], [x, y + d]], 0.02, K.tint(c), { layer: 0 });
      for (let i = 0; i < 6; i++) { const u = hash(i + x) * w, v = ((hash(i + y) * d + t * .3) % d); iso.line3([[x + u, y + v, .03], [x + Math.min(w, u + .6), y + v, .03]], hex(mix(K.tint(c), '#FFFFFF', .5)), 2, { layer: 0, depth: -9e3, a: .5 + .5 * Math.sin(t * 2 + i) }); }
    };
    K.wisp = function (x, y, z, t, o = {}) {      // làn mùi / hơi bốc lên (đường lượn sóng)
      const c = o.color || '#8DAA4A', h = o.h || 2, a = o.a ?? 1;
      for (let k = 0; k < (o.n || 3); k++) {
        const pts = [], ph = t * 2 + k * 2.1;
        for (let i = 0; i <= 12; i++) { const u = i / 12; pts.push([x + Math.sin(ph + u * 7) * .22 + k * .25 - .25, y, z + u * h]); }
        iso.line3(pts, c, 4, { a: a * (.5 + .5 * Math.sin(t * 3 + k)), bias: 60 });
      }
    };
    K.splash = function (p0, p1, u, c = '#8B7A3A', n = 7) {   // chất lỏng bay theo đường cong từ p0 tới p1 (u 0→1)
      for (let i = 0; i < n; i++) {
        const v = clamp(u * 1.3 - i * .05); if (v <= 0 || v >= 1) continue;
        const x = lerp(p0[0], p1[0], v), y = lerp(p0[1], p1[1], v), z = lerp(p0[2], p1[2], v) + Math.sin(v * Math.PI) * 1.2 - v * v * .5;
        iso.sphere(x + (hash(i) - .5) * .3, y, z, .12 - i * .008, tri(K.tint(c)), { hi: false, bias: 80 });
      }
    };

    // ---------- người (bước chân thật) ----------
    K.walk = function (pts, t, t0, speed = 1.2, o = {}) {   // đi theo đường: → {x, y, ph (pha bước), f (hướng), moving}
      let L = 0; const seg2 = []; for (let i = 1; i < pts.length; i++) { const l = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); seg2.push(l); L += l; }
      let s = Math.max(0, t - t0) * speed; const moving = s > 0 && (o.loop || s < L);
      if (o.loop) s = s % (2 * L), s = s > L ? 2 * L - s : s; else s = Math.min(s, L);
      let i = 0; while (i < seg2.length - 1 && s > seg2[i]) { s -= seg2[i]; i++; }
      const p = pts[i], q = pts[i + 1] || p, u = seg2[i] ? s / seg2[i] : 0;
      let dx = q[0] - p[0], dy = q[1] - p[1];
      if (o.loop && Math.floor(Math.max(0, t - t0) * speed / L) % 2) { dx = -dx; dy = -dy; }
      return { x: lerp(p[0], q[0], u), y: lerp(p[1], q[1], u), ph: moving ? Math.max(0, t - t0) * speed * 5.2 : 0, f: (dx - dy) >= 0 ? 1 : -1, moving };
    };
    K.person = function (x, y, z, o = {}) {
      const h = o.h || 1.6, body = K.tint(o.body || '#C8552F'), skin = K.tint(o.skin || '#D9A07A'), legs = K.tint(o.legs || '#4A3A36');
      const hair = o.hair && K.tint(o.hair), dark = hex(mix(body, '#231A2C', .25));
      iso.bill(x, y, z, gg => {
        const f = o.f || 1, ph = o.ph || 0, sit = o.sit, bob = sit ? 0 : Math.abs(Math.sin(ph)) * .03 * h;
        if (!sit && o.shadow !== false) { gg.fillStyle = 'rgba(30,25,40,.18)'; gg.beginPath(); gg.ellipse(0, 0, .3 * h, .1 * h, 0, 0, TAU); gg.fill(); }
        gg.scale(f, 1); gg.translate(0, -bob); gg.lineCap = 'round'; gg.lineJoin = 'round';
        const hip = sit ? -.05 * h : -.45 * h, sh = hip - .36 * h;
        gg.strokeStyle = legs; gg.lineWidth = .11 * h;
        if (sit) { gg.beginPath(); gg.moveTo(0, hip); gg.lineTo(.24 * h, hip); gg.lineTo(.26 * h, hip + .32 * h); gg.stroke(); }
        else for (const s of [1, -1]) { const a = Math.sin(ph) * .5 * s, kn = Math.max(0, -Math.sin(ph) * s) * .5; gg.beginPath(); gg.moveTo(0, hip); const kx = Math.sin(a) * .23 * h, ky = hip + Math.cos(a) * .23 * h; gg.lineTo(kx, ky); gg.lineTo(kx + Math.sin(a - kn) * .23 * h, ky + Math.cos(a - kn) * .23 * h); gg.stroke(); }
        if (o.robe) { gg.fillStyle = body; gg.beginPath(); gg.moveTo(-.2 * h, sh + .02 * h); gg.lineTo(.2 * h, sh + .02 * h); gg.lineTo(.27 * h, sit ? hip + .05 * h : -.08 * h); gg.lineTo(-.27 * h, sit ? hip + .05 * h : -.08 * h); gg.closePath(); gg.fill(); }
        gg.fillStyle = body; gg.beginPath(); gg.moveTo(-.17 * h, hip + .04 * h); gg.lineTo(-.15 * h, sh); gg.quadraticCurveTo(0, sh - .05 * h, .15 * h, sh); gg.lineTo(.17 * h, hip + .04 * h); gg.closePath(); gg.fill();
        gg.fillStyle = dark; gg.beginPath(); gg.moveTo(.03 * h, hip + .04 * h); gg.lineTo(.03 * h, sh - .02 * h); gg.lineTo(.15 * h, sh); gg.lineTo(.17 * h, hip + .04 * h); gg.closePath(); gg.fill();
        const arm = o.arm != null ? o.arm : (sit ? .5 + Math.sin(K.t * 3 + x) * (o.talk ? .25 : 0) : Math.sin(ph + Math.PI) * .55);
        gg.strokeStyle = dark; gg.lineWidth = .085 * h; const ax = .1 * h, ay = sh + .05 * h, ex = ax + Math.sin(arm) * .34 * h, ey = ay + Math.cos(arm) * .34 * h;
        gg.beginPath(); gg.moveTo(ax, ay); gg.lineTo(ex, ey); gg.stroke(); gg.fillStyle = skin; gg.beginPath(); gg.arc(ex, ey, .045 * h, 0, TAU); gg.fill();
        if (o.hold) o.hold(gg, ex, ey, h);
        const hy = sh - .14 * h + (o.talk ? Math.sin(K.t * 6 + x) * .008 * h : 0);
        gg.fillStyle = skin; gg.beginPath(); gg.arc(0, hy, .12 * h, 0, TAU); gg.fill();
        gg.fillStyle = '#2B211A'; gg.beginPath(); gg.arc(.07 * h, hy - .01 * h, .016 * h, 0, TAU); gg.fill();
        if (hair) { gg.fillStyle = hair; gg.beginPath(); gg.arc(-.01 * h, hy - .02 * h, .125 * h, Math.PI * .95, TAU * .97); gg.fill(); if (o.long) gg.fillRect(-.13 * h, hy - .02 * h, .09 * h, .2 * h); }
        if (o.hat === 'crown') { gg.fillStyle = '#E9BE5C'; gg.beginPath(); gg.moveTo(-.1 * h, hy - .1 * h); gg.lineTo(-.11 * h, hy - .22 * h); gg.lineTo(-.05 * h, hy - .15 * h); gg.lineTo(0, hy - .24 * h); gg.lineTo(.05 * h, hy - .15 * h); gg.lineTo(.11 * h, hy - .22 * h); gg.lineTo(.1 * h, hy - .1 * h); gg.closePath(); gg.fill(); }
        else if (o.hat === 'laurel') { gg.strokeStyle = '#6E9A4A'; gg.lineWidth = .03 * h; gg.beginPath(); gg.arc(0, hy, .13 * h, Math.PI * 1.1, Math.PI * 1.9); gg.stroke(); }
        else if (o.hat === 'hood') { gg.fillStyle = dark; gg.beginPath(); gg.arc(0, hy - .01 * h, .14 * h, Math.PI * .8, TAU * 1.02); gg.fill(); }
        else if (o.hat === 'cap') { gg.fillStyle = K.tint(o.hatColor || '#3C7FB1'); gg.beginPath(); gg.arc(0, hy - .02 * h, .125 * h, Math.PI, TAU); gg.fill(); gg.fillRect(0, hy - .03 * h, .19 * h, .03 * h); }
        else if (o.hat === 'nonla') { gg.fillStyle = K.tint(o.hatColor || '#E8D49A'); gg.beginPath(); gg.moveTo(-.26 * h, hy - .01 * h); gg.lineTo(0, hy - .24 * h); gg.lineTo(.26 * h, hy - .01 * h); gg.closePath(); gg.fill(); }
        else if (o.hat === 'khandong') { gg.fillStyle = K.tint(o.hatColor || '#2A2A30'); gg.beginPath(); gg.roundRect(-.13 * h, hy - .14 * h, .26 * h, .08 * h, .03 * h); gg.fill(); }
        else if (o.hat === 'ruff') { gg.fillStyle = '#F4F1EA'; gg.beginPath(); gg.ellipse(0, sh + .01 * h, .15 * h, .045 * h, 0, 0, TAU); gg.fill(); }
        if (o.say) { const sa = o.say; gg.globalAlpha = sa; gg.fillStyle = '#FFFFFF'; gg.beginPath(); gg.ellipse(.22 * h, hy - .3 * h, .16 * h, .1 * h, 0, 0, TAU); gg.fill(); gg.beginPath(); gg.moveTo(.12 * h, hy - .24 * h); gg.lineTo(.08 * h, hy - .15 * h); gg.lineTo(.18 * h, hy - .22 * h); gg.fill(); gg.fillStyle = '#2B211A'; for (let i = 0; i < 3; i++) { gg.beginPath(); gg.arc(.15 * h + i * .07 * h, hy - .3 * h - Math.abs(Math.sin(K.t * 6 + i + x)) * .02 * h, .018 * h, 0, TAU); gg.fill(); } gg.globalAlpha = 1; }
      }, { r: h, bias: o.bias || .5 });
    };
    K.birds = function (t, n = 5, o = {}) {        // đàn chim bay ngang trời (màn hình)
      if (K.N > .7) return;
      for (let i = 0; i < n; i++) {
        const x = ((o.x || 0) + t * (o.speed || 70) + i * 38) % (W + 200) - 100, y = (o.y || H * .16) + Math.sin(i * 1.7) * 26 + Math.sin(t + i) * 6, f = Math.sin(t * 9 + i * 1.3) * 7;
        g.strokeStyle = 'rgba(40,40,60,.7)'; g.lineWidth = 3; g.beginPath(); g.moveTo(x - 12, y - f); g.quadraticCurveTo(x - 5, y - 4, x, y); g.quadraticCurveTo(x + 5, y - 4, x + 12, y - f); g.stroke();
      }
    };

    // ---------- chữ ----------
    K.FONT = 'Be Vietnam Pro';            // chữ không chân, vuông vắn (800)
    // BẢN ĐỒ VIỆT NAM THẬT (Natural Earth, góc nhìn Việt Nam — assets/iso/vnmap.js): đất liền + đảo + quần đảo HOÀNG SA, TRƯỜNG SA.
    // K.mapVN(cx, top, h, a, {fill, edge, panel:true, panelColor, labels:true, cities:true, cut}) — cx = tâm ngang, top = mép trên, h = chiều cao (toạ độ đang vẽ).
    // CHỈ là lãnh thổ HIỆN NAY (có nhãn «Việt Nam ngày nay») — KHÔNG dùng cho một thời kỳ lịch sử (lãnh thổ mỗi thời mỗi khác). Bản đồ nước khác: KHÔNG tự vẽ tay.
    K.mapVN = function (cx, top, h, a = 1, o = {}) {
      const M = window.VNMAP; if (!M || a <= .01) return;
      const w = M.w * h, x0 = cx - w / 2, P = p => [x0 + p[0] * h, top + p[1] * h];
      const fill = o.fill || '#C8281E', edge = o.edge || '#7A1410', ink = o.ink || '#2A1D12';
      const path = pts => () => { g.beginPath(); pts.forEach((p, i) => { const [x, y] = P(p); i ? g.lineTo(x, y) : g.moveTo(x, y); }); g.closePath(); };
      const cut = o.cut || ((pf, col) => { pf(); g.fillStyle = K.tint(col); g.fill(); g.lineWidth = Math.max(1.5, h * .0025); g.strokeStyle = K.tint(edge); g.stroke(); });
      g.save(); g.globalAlpha *= Math.min(1, a * 1.4);
      if (o.panel !== false) {                       // tấm giấy sáng phía sau để bản đồ / chữ luôn rõ
        const pad = h * .07; cut(() => { g.beginPath(); g.roundRect(x0 - pad, top - pad, w + pad * 2, h + pad * 3.4, h * .04); }, o.panelColor || '#F6EBD2');
      }
      cut(path(M.main), fill); M.isl.forEach(r => cut(path(r), fill));
      const r = Math.max(2.5, h * .007), fs = Math.max(14, h * .046);
      [[M.hs, 'QĐ. Hoàng Sa'], [M.ts, 'QĐ. Trường Sa']].forEach(([pts, name]) => {
        const xs = pts.map(p => P(p)[0]), ys = pts.map(p => P(p)[1]), mx = (Math.min(...xs) + Math.max(...xs)) / 2, my = (Math.min(...ys) + Math.max(...ys)) / 2;
        const rx = (Math.max(...xs) - Math.min(...xs)) / 2 + r * 4, ry = (Math.max(...ys) - Math.min(...ys)) / 2 + r * 4;
        g.save(); g.setLineDash([r * 1.6, r * 1.2]); g.lineWidth = Math.max(1.2, h * .002); g.strokeStyle = K.tint(edge); g.beginPath(); g.ellipse(mx, my, rx, ry, 0, 0, TAU); g.stroke(); g.restore();
        pts.forEach(p => { const [x, y] = P(p); g.fillStyle = K.tint(fill); g.beginPath(); g.arc(x, y, r, 0, TAU); g.fill(); });
        if (o.labels !== false) { g.font = `800 ${fs}px "${K.FONT}"`; g.fillStyle = K.tint(ink); g.textAlign = 'center'; g.textBaseline = 'top'; g.fillText(name, mx, my + ry + fs * .3); }
      });
      if (o.cities !== false) [[M.hn, 'Hà Nội', 1], [M.hcm, 'TP.HCM', 0]].forEach(([p, name, star]) => {
        const [x, y] = P(p); g.fillStyle = star ? '#FFDD00' : '#FFF6DC'; g.beginPath();
        if (star) for (let i = 0; i < 10; i++) { const an = -Math.PI / 2 + i * Math.PI / 5, R = i % 2 ? r * .9 : r * 2.2; g.lineTo(x + Math.cos(an) * R, y + Math.sin(an) * R); } else g.arc(x, y, r * 1.2, 0, TAU);
        g.fill(); g.font = `800 ${fs * .9}px "${K.FONT}"`; g.fillStyle = K.tint(ink); g.textAlign = 'left'; g.textBaseline = 'middle'; g.fillText(name, x + r * 3, y);
      });
      if (o.caption !== false) {                     // luôn ghi rõ: đây là lãnh thổ HIỆN NAY, không phải của một thời kỳ lịch sử
        g.font = `800 ${fs * 1.15}px "${K.FONT}"`; g.fillStyle = K.tint(ink); g.textAlign = 'center'; g.textBaseline = 'top'; g.fillText(o.caption || 'Việt Nam ngày nay', cx, top + h + h * .045);
      }
      g.restore();
    };
    K.over = fn => overs.push(fn);              // vẽ màn hình (sau thế giới): chữ, mưa, iris…
    function pill(x, y, txt, font, bg, fg, a, pad = 22) {
      g.save(); g.globalAlpha = a; g.font = font; const w = g.measureText(txt).width + pad * 2, hh = parseInt(font.match(/(\d+)px/)[1]) * 1.45;
      g.fillStyle = bg; g.beginPath(); g.roundRect(x - w / 2, y - hh / 2, w, hh, hh / 2); g.fill();
      g.fillStyle = fg; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(txt, x, y + 2); g.restore();
    }
    K.stamp = function (big, small, a, o = {}) { // nhãn thời đại phía trên: dòng nhỏ + số / tên to
      if (a <= 0) return;
      overs.push(() => {
        const y = o.y || 250, dy = (1 - eo(a)) * -40;
        g.save(); g.globalAlpha = clamp(a * 1.5); g.translate(0, dy); g.textAlign = 'center';
        if (small) pill(W / 2, y - 112, small, `800 50px "${K.FONT}"`, o.tag || '#2B211A', '#FFF6E4', 1);
        g.font = `800 ${o.size || 120}px "${K.FONT}"`; g.lineJoin = 'round'; g.lineWidth = 16; g.strokeStyle = o.stroke || '#2B211A'; g.strokeText(big, W / 2, y + 40);
        g.fillStyle = o.color || '#FFE9A8'; g.fillText(big, W / 2, y + 40); g.restore();
      });
    };
    K.title = function (lines, a, o = {}) {      // tiêu đề lớn giữa khung (mở / kết)
      if (a <= 0) return;
      overs.push(() => {
        g.save(); g.textAlign = 'center'; g.lineJoin = 'round'; const sz = o.size || 104, y0 = o.y || 520;
        lines.forEach((s, i) => {
          const ai = clamp(a * 1.6 - i * .25), sc = back(ai, 1.8);
          if (ai <= 0) return; g.save(); g.translate(W / 2, y0 + i * sz * 1.05); g.scale(sc, sc); g.globalAlpha = clamp(ai * 2);
          g.font = `800 ${sz}px "${K.FONT}"`; g.lineWidth = 18; g.strokeStyle = '#2B211A'; g.strokeText(s, 0, 0);
          g.fillStyle = i === (o.hi ?? lines.length - 1) ? (o.hiColor || '#FFC964') : '#FFF6E4'; g.fillText(s, 0, 0); g.restore();
        });
        g.restore();
      });
    };
    K.tag = function (x, y, z, txt, a, o = {}) {  // nhãn bám vật (đi theo camera)
      if (a <= 0) return;
      overs.push(() => {
        const [sx, sy] = iso.P(x, y, z), up = (o.up ?? 120) * eo(a), dir = o.dir ?? 1;
        g.save(); g.globalAlpha = clamp(a * 2); g.strokeStyle = '#2B211A'; g.lineWidth = 3;
        g.beginPath(); g.moveTo(sx, sy); g.lineTo(sx + dir * up * .35, sy - up); g.stroke();
        g.fillStyle = '#FFF6E4'; g.beginPath(); g.arc(sx, sy, 8, 0, TAU); g.fill(); g.stroke();
        g.font = `800 ${o.size || 50}px "${K.FONT}"`; const w = g.measureText(txt).width + 44, bx = sx + dir * up * .35 - (dir > 0 ? 0 : w), by = sy - up - 40;
        g.fillStyle = o.bg || '#2B211A'; g.beginPath(); g.roundRect(bx, by, w, 76, 38); g.fill();
        g.fillStyle = o.fg || '#FFF6E4'; g.textBaseline = 'middle'; g.fillText(txt, bx + 22, by + 40); g.restore();
      });
    };

    K.floor = function (str, x, y, z, a, o = {}) {   // CHỮ NHẤN Ý in nằm trên mặt sàn (đi theo camera), hiện dần từng chữ; o.hi = đoạn tô màu nhấn
      if (a <= 0) return;
      const size = o.size || 1.2, font = o.font || K.FONT, n = str.length, show = Math.max(1, Math.ceil(n * clamp(a * 1.6)));
      g.save(); g.font = `800 100px "${font}"`; const wid = s2 => g.measureText(s2).width / 100 * size; g.restore();
      const s = str.slice(0, show), hi = o.hi && str.indexOf(o.hi) >= 0 ? [str.indexOf(o.hi), str.indexOf(o.hi) + o.hi.length] : null;
      const parts = hi ? [[s.slice(0, hi[0]), o.color || '#2B211A'], [s.slice(hi[0], hi[1]), o.hiColor || '#C8462F'], [s.slice(hi[1]), o.color || '#2B211A']] : [[s, o.color || '#2B211A']];
      let off = o.center ? -wid(str) / 2 : 0;
      for (const [p2, col] of parts) { if (!p2) continue; iso.text3(p2, x, y - off, z + .005, { plane: 'xy', size, tri: K.T(col), face: K.tint(col), weight: 800, font, layer: 0, depth: -400, a: clamp(a * 3) }); off += wid(p2); }
    };

    // ---------- chuyển cảnh / màu ----------
    K.iris = function (u, cx = W / 2, cy = H / 2, c = '#120E1C') {   // u: 0 = đóng kín · 1 = mở hết
      if (u >= 1) return;
      overs.push(() => { const R = Math.hypot(W, H) * eio(u); g.save(); g.fillStyle = c; g.beginPath(); g.rect(0, 0, W, H); g.arc(cx, cy, Math.max(0, R), 0, TAU, true); g.fill('evenodd'); g.restore(); });
    };
    K.flash = function (a, c = '#FFF6E4') { if (a > 0) overs.push(() => { g.fillStyle = css(rgb(c), a); g.fillRect(0, 0, W, H); }); };
    K.rain = function (t, a = 1) {
      if (a <= 0) return;
      overs.push(() => { g.strokeStyle = `rgba(200,220,240,${.45 * a})`; g.lineWidth = 2; g.beginPath();
        for (let i = 0; i < 140; i++) { const x = hash(i) * (W + 200) - 100, y = ((hash(i + 9) * H + t * 1400) % (H + 80)) - 40; g.moveTo(x, y); g.lineTo(x - 10, y + 34); } g.stroke(); });
    };
    K.vignette = function (a = .35) { overs.push(() => { const r = g.createRadialGradient(W / 2, H * .45, H * .3, W / 2, H * .45, H * .8); r.addColorStop(0, 'rgba(10,8,20,0)'); r.addColorStop(1, `rgba(10,8,20,${a})`); g.fillStyle = r; g.fillRect(0, 0, W, H); }); };

    const frame = FILMFN ? FILMFN(K) : (() => {});
    return function (t) {
      K.t = t; glows = []; overs = []; iso.items = []; iso.T = null; iso.stack = [];
      g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.globalCompositeOperation = 'source-over'; g.clearRect(0, 0, W, H);
      frame(t);
      iso.flush();
      if (glows.length) {                          // quầng sáng cộng màu (đèn, cửa sổ, đuốc)
        g.save(); g.globalCompositeOperation = 'lighter';
        for (const [x, y, z, r, c, a] of glows) { if (a <= 0) continue; const [sx, sy] = iso.P(x, y, z), R = r * iso.cam.k; if (R < 1) continue; const q = g.createRadialGradient(sx, sy, 0, sx, sy, R); q.addColorStop(0, css(rgb(c), .55 * a)); q.addColorStop(1, css(rgb(c), 0)); g.fillStyle = q; g.fillRect(sx - R, sy - R, R * 2, R * 2); }
        g.restore();
      }
      for (const f of overs) f();
    };
  };
})();
