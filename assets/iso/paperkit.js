/* C-Cut · Skill Minh họa — phong cách GIẤY CẮT 2D cuộn ngang (rối giấy, nhiều lớp thị sai). Dùng trong film.js:
 *   FILM(function (K) { const P = PAPER(K); …; return function (t) { K.light(h); P.camera(keys, t); P.sky(t); P.layer(.3, () => …); … }; });
 * Toạ độ thế giới: x sang phải, y xuống dưới, mặt đất chính y = 0 (vật đứng có y âm). Lớp xa có hệ số thị sai f < 1 (trôi chậm hơn). */
(function () {
  // mode: 'paper' Giấy Cắt (mặc định) · 'shadow' Bóng Rối · 'chalk' Phấn Bảng · 'blueprint' Bản Vẽ — cùng một bộ hình, khác cách vẽ
  window.PAPER = function (K, opt = {}) {
    const { g, W, H, clamp, lerp, seg, ss, eo, eio, back, hash, mix, hex, rgb, css, TAU } = K;
    const MODE = opt.mode || 'paper';
    const P = { cam: { x: 0, y: 0, z: 1 }, sh: .3, mode: MODE, f: 1 };
    const c = x => K.tint(x);
    const dark = (x, a = .25) => hex(mix(c(x), '#1E1410', a));

    // ---------- camera + lớp ----------
    P.camera = function (keys, t) {               // keys: [{t, x, y, z}] — x,y = điểm thế giới ở giữa khung, z = zoom
      let a = keys[0], b = keys[0], u = 0;
      if (t >= keys[keys.length - 1].t) a = b = keys[keys.length - 1];
      else for (let i = 0; i < keys.length - 1; i++) if (t >= keys[i].t && t < keys[i + 1].t) { a = keys[i]; b = keys[i + 1]; u = (b.ease || eio)(seg(t, a.t, b.t)); break; }
      P.cam = { x: lerp(a.x, b.x, u), y: lerp(a.y, b.y, u), z: Math.exp(lerp(Math.log(a.z || 1), Math.log(b.z || 1), u)) };
      return P.cam;
    };
    P.layer = function (f, fn, o = {}) {           // vẽ fn() trong lớp thị sai f (1 = lớp chính)
      const s = lerp(1, P.cam.z, f) * (o.scale || 1);
      g.save(); g.setTransform(s, 0, 0, s, W / 2 - P.cam.x * f * s, H * (o.hy ?? .5) - (P.cam.y * f + (o.dy || 0)) * s);
      P.s = s; P.f = f; fn(); g.restore(); P.f = 1;
    };
    P.toScreen = (x, y, f = 1) => { const s = lerp(1, P.cam.z, f); return [W / 2 + (x - P.cam.x * f) * s, H / 2 + (y - P.cam.y * f) * s]; };

    // ---------- giấy: hình có bóng đổ ----------
    const silh = () => { const f = P.f; const night = K.N; return f >= .95 ? hex(mix('#140C12', '#0A0E1C', night)) : hex(mix(hex(mix('#140C12', '#0A0E1C', night)), hex(mix('#9A4A4A', '#3A4A72', night)), clamp((1 - f) * 1.25))); };
    const lineCol = (fill, o) => MODE === 'blueprint' ? (o.raw ? fill : '#EAF2FF') : (o.raw ? fill : hex(mix(c(fill), '#FFFFFF', .42)));
    function stroke(path, fill, o) {
      const tr = g.getTransform(), k = Math.hypot(tr.a, tr.b) || 1, col = lineCol(fill, o), A = g.globalAlpha;
      g.lineJoin = 'round'; g.lineCap = 'round';
      if (!o.noFill) { path(); g.globalAlpha = A * (MODE === 'blueprint' ? .1 : .16); g.fillStyle = col; g.fill(); g.globalAlpha = A; }
      g.strokeStyle = col;
      if (MODE === 'chalk') {
        for (let q = 0; q < 2; q++) { g.save(); g.translate((q ? 1.6 : -1.2) / k, (q ? -1.1 : 1.4) / k); path(); g.globalAlpha = A * (q ? .55 : .9); g.lineWidth = (q ? 2.4 : 4.4) / k; g.setLineDash([22 / k, 3 / k]); g.stroke(); g.restore(); }
      } else { path(); g.lineWidth = 2.6 / k; g.stroke(); }
      g.globalAlpha = A;
    }
    P.cut = function (path, fill, o = {}) {        // path(g) vẽ đường; tô màu + bóng giấy lệch xuống
      if (MODE === 'shadow') { path(); g.fillStyle = o.raw ? fill : silh(); g.fill(); return; }
      if (MODE === 'chalk' || MODE === 'blueprint') return stroke(path, fill, o);
      const d = o.shadow ?? 6;
      if (d) { g.save(); g.translate(d * .4, d); path(); g.fillStyle = `rgba(30,18,10,${o.sa ?? P.sh})`; g.fill(); g.restore(); }
      path(); g.fillStyle = o.raw ? fill : c(fill); g.fill();
      if (o.edge) { g.strokeStyle = o.edge; g.lineWidth = o.ew || 2; g.stroke(); }
    };
    const poly = pts => () => { g.beginPath(); pts.forEach((p, i) => i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])); g.closePath(); };
    P.poly = (pts, fill, o) => P.cut(poly(pts), fill, o);
    P.rect = (x, y, w, h, fill, o) => P.cut(() => { g.beginPath(); g.rect(x, y, w, h); }, fill, o);
    P.circle = (x, y, r, fill, o) => P.cut(() => { g.beginPath(); g.arc(x, y, Math.max(.1, r), 0, TAU); }, fill, o);
    P.ellipse = (x, y, rx, ry, fill, o) => P.cut(() => { g.beginPath(); g.ellipse(x, y, Math.max(.1, rx), Math.max(.1, ry), 0, 0, TAU); }, fill, o);

    // ---------- trời ----------
    P.sky = function (t, o = {}) {
      if (MODE !== 'paper') return skyAlt(t, o);
      g.save(); g.setTransform(1, 0, 0, 1, 0, 0);
      const st = o.storm || 0;
      const top = hex(mix(hex(mix(hex(mix('#9CC7DD', '#152038', K.N)), '#6E6A9A', K.D * .5)), '#5A6270', st * .7));
      const bot = hex(mix(hex(mix(hex(mix('#F3E7C9', '#34406A', K.N)), '#F2A46E', K.D * .8)), '#8C8F92', st * .7));
      for (let i = 0; i < 7; i++) {                  // dải giấy ngang, mép lượn
        const y0 = H * i / 7 - 10, col = hex(mix(top, bot, i / 6));
        g.beginPath(); g.moveTo(0, H); g.lineTo(0, y0);
        for (let x = 0; x <= W; x += 60) g.lineTo(x, y0 + Math.sin(x * .01 + i * 1.7) * 10 + (hash(i * 31 + x) - .5) * 4);
        g.lineTo(W, H); g.closePath(); g.fillStyle = col; g.fill();
      }
      if (K.N > .1) for (let i = 0; i < 60; i++) { const a = K.N * (.5 + .5 * Math.sin(t * 2 + i * 3)); g.fillStyle = `rgba(255,244,210,${a * (1 - st)})`; star(hash(i) * W, hash(i + 5) * H * .55, 3 + hash(i + 9) * 4); }
      const h = K.hour;
      if (h > 5.5 && h < 19.5 && st < .8) {
        const u = (h - 5.5) / 14, sx = W * (.12 + .76 * u), sy = H * (.42 - Math.sin(clamp(u) * Math.PI) * .3);
        g.globalAlpha = 1 - st; P.circle(sx, sy, 70, K.D > .2 ? '#F28C4E' : '#F6D36B', { shadow: 8 }); g.globalAlpha = 1;
      }
      if (K.N > .4 && st < .8) { const mx = W * .76, my = H * .13; g.globalAlpha = ss(seg(K.N, .4, .8)) * (1 - st); P.circle(mx, my, 50, '#F4ECD6'); g.fillStyle = top; g.beginPath(); g.arc(mx + 24, my - 14, 44, 0, TAU); g.fill(); g.globalAlpha = 1; }
      const n = o.clouds ?? 5;
      for (let i = 0; i < n + Math.round(st * 6); i++) {
        const sp = 10 + hash(i + 40) * 14, y = H * (.05 + hash(i + 41) * .33), s = .8 + hash(i + 42) * .8 + st * .5;
        const x = ((hash(i + 43) * (W + 700) + t * sp - P.cam.x * .08) % (W + 700) + W + 700) % (W + 700) - 350;
        P.cloud(x, y, s, st > .3 ? hex(mix('#FFFFFF', '#5C6068', st)) : '#FFFFFF');
      }
      g.restore();
    };
    function skyAlt(t, o) {
      g.save(); g.setTransform(1, 0, 0, 1, 0, 0); const st = o.storm || 0, h = K.hour;
      if (MODE === 'shadow') {                     // trời hoàng hôn rực + mặt trời / trăng khổng lồ sau màn rối
        const gr = g.createLinearGradient(0, 0, 0, H);
        gr.addColorStop(0, hex(mix(hex(mix('#5A2A4A', '#0E1430', K.N)), '#3A3A44', st * .6)));
        gr.addColorStop(.45, hex(mix(hex(mix('#D9573A', '#2A3A6A', K.N)), '#6A6A70', st * .6)));
        gr.addColorStop(.8, hex(mix(hex(mix('#F6B25A', '#4A5A8A', K.N)), '#9A9A9A', st * .6)));
        g.fillStyle = gr; g.fillRect(0, 0, W, H);
        if (K.N > .2) for (let i = 0; i < 70; i++) { g.fillStyle = `rgba(255,240,220,${K.N * (.5 + .5 * Math.sin(t * 2 + i))})`; star(hash(i) * W, hash(i + 5) * H * .5, 3 + hash(i + 9) * 3); }
        const R = 300, cx = W * .5, cy = H * .42;
        g.globalAlpha = 1 - st * .8; g.fillStyle = K.N > .5 ? '#E8E4F0' : '#FCD98E'; g.beginPath(); g.arc(cx, cy, R, 0, TAU); g.fill();
        g.globalAlpha = .25 * (1 - st); g.beginPath(); g.arc(cx, cy, R * 1.25, 0, TAU); g.fill(); g.globalAlpha = 1;
        for (let i = 0; i < 4 + st * 6; i++) { const y = H * (.12 + hash(i + 3) * .3), x = ((hash(i) * (W + 800) + t * (12 + i * 3)) % (W + 800)) - 400; g.fillStyle = `rgba(40,20,40,${.35 + st * .4})`; g.beginPath(); g.ellipse(x, y, 220, 18, 0, 0, TAU); g.fill(); }
      } else if (MODE === 'chalk') {               // bảng xanh, vết lau phấn, mặt trời phấn
        g.fillStyle = hex(mix('#26392F', '#141E19', K.N * .7)); g.fillRect(0, 0, W, H);
        for (let i = 0; i < 14; i++) { const x = hash(i) * W, y = hash(i + 3) * H, r = 160 + hash(i + 6) * 260, q = g.createRadialGradient(x, y, 0, x, y, r); q.addColorStop(0, 'rgba(255,255,255,.05)'); q.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = q; g.fillRect(x - r, y - r, r * 2, r * 2); }
        g.strokeStyle = 'rgba(255,255,255,.12)'; g.lineWidth = 2; g.strokeRect(24, 24, W - 48, H - 48);
        if (h > 5.5 && h < 19.5 && st < .8) { const u = (h - 5.5) / 14, sx = W * (.15 + .7 * u), sy = H * (.36 - Math.sin(clamp(u) * Math.PI) * .22); P.circle(sx, sy, 60, '#F6D36B'); for (let i = 0; i < 10; i++) { const a = i / 10 * TAU + t * .2; P.poly([[sx + Math.cos(a) * 84, sy + Math.sin(a) * 84], [sx + Math.cos(a) * 120, sy + Math.sin(a) * 120]], '#F6D36B', { noFill: 1 }); } }
        if (K.N > .4) { P.circle(W * .76, H * .13, 48, '#F4ECD6'); for (let i = 0; i < 30; i++) { g.fillStyle = 'rgba(255,255,255,.7)'; star(hash(i) * W, hash(i + 5) * H * .5, 4); } }
      } else {                                      // bản vẽ kỹ thuật: nền xanh + lưới trôi theo camera
        g.fillStyle = hex(mix('#1D4A86', '#0F2748', K.N * .7)); g.fillRect(0, 0, W, H);
        const ox = ((-P.cam.x * .3) % 60 + 60) % 60;
        for (let x = ox; x < W; x += 60) { g.fillStyle = `rgba(234,242,255,${Math.round((x - ox) / 60) % 5 ? .07 : .16})`; g.fillRect(x, 0, 1.5, H); }
        for (let y = 0; y < H; y += 60) { g.fillStyle = `rgba(234,242,255,${(y / 60) % 5 ? .07 : .16})`; g.fillRect(0, y, W, 1.5); }
        if (h > 5.5 && h < 19.5 && st < .8) { const u = (h - 5.5) / 14, sx = W * (.15 + .7 * u), sy = H * (.36 - Math.sin(clamp(u) * Math.PI) * .22); P.circle(sx, sy, 60, '#EAF2FF'); P.poly([[sx - 100, sy], [sx + 100, sy]], '#EAF2FF', { noFill: 1 }); P.poly([[sx, sy - 100], [sx, sy + 100]], '#EAF2FF', { noFill: 1 }); }
      }
      const n = MODE === 'shadow' ? 0 : (o.clouds ?? 4);
      for (let i = 0; i < n + Math.round(st * 5); i++) { const sp = 10 + hash(i + 40) * 14, y = H * (.05 + hash(i + 41) * .3), s = .8 + hash(i + 42) * .7; const x = ((hash(i + 43) * (W + 700) + t * sp - P.cam.x * .08) % (W + 700) + W + 700) % (W + 700) - 350; P.cloud(x, y, s); }
      g.restore();
    }
    function star(x, y, r) { g.beginPath(); for (let i = 0; i < 10; i++) { const a = i / 10 * TAU - Math.PI / 2, R = i % 2 ? r * .45 : r; g.lineTo(x + Math.cos(a) * R, y + Math.sin(a) * R); } g.closePath(); g.fill(); }
    P.cloud = function (x, y, s = 1, col = '#FFFFFF') {
      P.cut(() => { g.beginPath(); g.moveTo(x - 90 * s, y + 30 * s); g.arc(x - 50 * s, y + 6 * s, 40 * s, Math.PI * .8, Math.PI * 1.55); g.arc(x + 10 * s, y - 14 * s, 56 * s, Math.PI * 1.15, Math.PI * 1.85);
        g.arc(x + 70 * s, y + 6 * s, 40 * s, Math.PI * 1.4, Math.PI * .2); g.lineTo(x - 90 * s, y + 46 * s); g.closePath(); }, col, { shadow: 7 });
    };

    // ---------- địa hình ----------
    P.hills = function (x0, x1, y, amp, col, seed = 1, o = {}) {    // dãy đồi / núi (cắt giấy), nền kéo xuống sâu
      const pts = [[x0, y + 3000]], st = o.step || 70;
      for (let x = x0; x <= x1 + st; x += st) {
        const n = Math.sin(x * (o.freq || .0016) + seed) * .55 + Math.sin(x * (o.freq || .0016) * 2.7 + seed * 3) * .3 + (hash(Math.floor(x / st) + seed * 99) - .5) * (o.rough ?? .12);
        pts.push([x, y - amp * (.5 + n * .5) - (o.peak ? Math.max(0, Math.sin(x * .004 + seed)) ** 4 * o.peak : 0)]);
      }
      pts.push([x1 + st, y + 3000]); P.poly(pts, col, { shadow: o.shadow ?? 8 });
      if (o.snow) { g.save(); g.beginPath(); pts.forEach((p, i) => i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])); g.clip(); g.fillStyle = c('#F4F1EA'); g.fillRect(x0, y - amp * 2 - (o.peak || 0), x1 - x0 + st, amp * .55 + (o.peak || 0) * .7); g.restore(); }
    };
    P.ground = function (x0, x1, y, col, o = {}) {
      P.rect(x0, y, x1 - x0, 3000, col, { shadow: 0, noFill: MODE === 'chalk' || MODE === 'blueprint' });
      if (o.tufts !== false && MODE !== 'paper') { for (let x = x0; x < x1; x += 140) { const xx = x + hash(x) * 80; P.poly([[xx, y + 4], [xx + 8, y - 16], [xx + 16, y + 4]], col, { shadow: 0 }); } }
      else if (o.tufts !== false) { g.fillStyle = dark(col, .18); for (let x = x0; x < x1; x += 90) { const xx = x + hash(x) * 60; g.beginPath(); g.moveTo(xx, y + 4); g.lineTo(xx + 6, y - 14); g.lineTo(xx + 12, y + 4); g.fill(); } }
    };
    P.sea = function (x0, x1, y, t, o = {}) {      // biển: 3 dải sóng giấy chạy
      const cols = o.cols || ['#4E7FA6', '#3F6E95', '#335E84'];
      cols.forEach((col, i) => {
        const yy = y + i * (o.gap || 60), pts = [[x0, yy + 3000]];
        for (let x = x0; x <= x1; x += 40) pts.push([x, yy + Math.sin(x * .012 + t * (1.4 + i * .3) + i) * 12]);
        pts.push([x1, yy + 3000]); P.poly(pts, col, { shadow: 6 });
      });
    };
    P.tree = function (x, y, s = 1, o = {}) {
      const sw = Math.sin(K.t * 1.4 + x * .01) * 4 * s;
      P.rect(x - 7 * s, y - 70 * s, 14 * s, 70 * s, o.trunk || '#6B4A33');
      if (o.kind === 'pine') { for (let i = 0; i < 3; i++) P.poly([[x - (55 - i * 12) * s + sw, y - (40 + i * 45) * s], [x + sw * 1.4, y - (120 + i * 45) * s], [x + (55 - i * 12) * s + sw, y - (40 + i * 45) * s]], o.leaf || '#3E6B4A'); }
      else P.circle(x + sw, y - 110 * s, 60 * s, o.leaf || '#5E8C4A');
    };
    P.house = function (x, y, s = 1, o = {}) {     // nhà quê / nông trại, cửa sổ sáng đèn ban đêm
      const w = (o.w || 220) * s, h = (o.h || 150) * s, lit = o.lit ?? ss(seg(K.N, .35, .8));
      P.rect(x, y - h, w, h, o.wall || '#E6D6B4');
      P.poly([[x - 16 * s, y - h], [x + w / 2, y - h - (o.roofH || 90) * s], [x + w + 16 * s, y - h]], o.roof || '#9C4A32');
      const win = hex(mix(c('#5B6B78'), '#FFC964', lit));
      for (let i = 0; i < (o.win || 2); i++) { const wx = x + w * (i + .5) / (o.win || 2) - 18 * s; P.rect(wx, y - h * .7, 36 * s, 44 * s, win, { raw: 1, shadow: 3 }); if (lit > .05) glow(wx + 18 * s, y - h * .7 + 22 * s, 70 * s, lit * .6); }
      if (o.door !== false) P.rect(x + w / 2 - 22 * s, y - 70 * s, 44 * s, 70 * s, '#6B4A33', { shadow: 3 });
      if (o.smoke) P.smoke(x + w * .75, y - h - 60 * s, s, K.t, 4);
    };
    P.smoke = function (x, y, s, t, n = 5, col = '#E9E4DA') {   // khói bốc lên (giấy tròn nở dần)
      for (let k = 0; k < n; k++) { const ph = (t * .35 + k / n) % 1; g.globalAlpha = (1 - ph) * .9; P.circle(x + ph * 50 * s + Math.sin(ph * 6 + k) * 8 * s, y - ph * 160 * s, (14 + ph * 34) * s, col, { shadow: 3 }); }
      g.globalAlpha = 1;
    };
    P.puff = function (x, y, s, age, col = '#EFEAE0') {   // một cụm khói súng / pháo (age giây sau khi bắn)
      if (age < 0 || age > 3) return;
      const a = 1 - age / 3;
      for (let k = 0; k < 5; k++) { g.globalAlpha = a * .95; P.circle(x + (k - 2) * 22 * s + age * 30 * s, y - age * 26 * s - Math.abs(k - 2) * 6 * s, (22 + age * 22 - Math.abs(k - 2) * 4) * s, col, { shadow: 4 }); }
      g.globalAlpha = 1;
      if (age < .12) { glow(x, y, 120 * s, 1 - age / .12, '#FFD27A'); P.circle(x, y, 26 * s * (1 - age / .12), '#FFE7A0', { shadow: 0 }); }
    };
    let glows = [];
    function glow(x, y, r, a, col = '#FFC964') { const tr = g.getTransform(); glows.push([tr.a * x + tr.e, tr.d * y + tr.f, r * tr.a, a, col]); }
    P.glow = glow;
    P.flushGlow = function () {
      if (MODE === 'blueprint') { glows = []; return; }
      g.save(); g.setTransform(1, 0, 0, 1, 0, 0); g.globalCompositeOperation = 'lighter';
      for (const [x, y, r, a, col] of glows) { if (a <= 0 || r < 1) continue; const q = g.createRadialGradient(x, y, 0, x, y, r); q.addColorStop(0, css(rgb(col), .5 * a)); q.addColorStop(1, css(rgb(col), 0)); g.fillStyle = q; g.fillRect(x - r, y - r, r * 2, r * 2); }
      g.restore(); glows = [];
    };

    // ---------- cờ ----------
    const FLAGS = { fr: ['v', '#2F4E8C', '#F4F1EA', '#C23B30'], bourbon: ['v', '#F4F1EA', '#F4F1EA', '#F4F1EA'], uk: ['uk'], prussia: ['h', '#1E1E22', '#F4F1EA', '#1E1E22'],
      austria: ['h', '#C23B30', '#F4F1EA', '#C23B30'], russia: ['h', '#F4F1EA', '#2F4E8C', '#C23B30'] };
    P.flag = function (x, y, s, kind, o = {}) {      // cột cờ + lá cờ bay (y = chân cột)
      const ph = (o.ph ?? x * .01) + K.t * 5, hgt = (o.h || 260) * s, fw = (o.w || 140) * s, fh = fw * .64, rise = o.rise ?? 1;
      P.rect(x - 4 * s, y - hgt, 8 * s, hgt, '#4A3A2E', { shadow: 3 });
      const top = y - hgt + (1 - rise) * (hgt - fh - 10 * s), F = FLAGS[kind] || FLAGS.fr;
      const wave = (u, v) => [x + u * fw, top + v * fh + Math.sin(ph - u * 4) * 8 * s * u];
      const quad = (u0, u1, v0, v1, col) => P.poly([wave(u0, v0), wave(u1, v0), wave(u1, v1), wave(u0, v1)], col, { shadow: 0 });
      g.save(); g.translate(5 * s, 6 * s); g.globalAlpha = .25; quad(0, 1, 0, 1, '#1E1410'); g.restore();
      if (F[0] === 'v') for (let i = 0; i < 3; i++) quad(i / 3, (i + 1) / 3, 0, 1, F[i + 1]);
      else if (F[0] === 'h') for (let i = 0; i < 3; i++) quad(0, 1, i / 3, (i + 1) / 3, F[i + 1]);
      else { quad(0, 1, 0, 1, '#2A3F7A'); for (let k = 0; k <= 1; k++) { const w2 = k ? .07 : .14, col = k ? '#C23B30' : '#F4F1EA'; quad(.5 - w2 / 2, .5 + w2 / 2, 0, 1, col); quad(0, 1, .5 - w2 * .8, .5 + w2 * .8, col); } }
    };

    // ---------- rối giấy: người ----------
    function limb(x, y, len, ang, w, col) { g.save(); g.translate(x, y); g.rotate(ang); P.cut(() => { g.beginPath(); g.roundRect(-w / 2, 0, w, len, w / 2); }, col, { shadow: 3 }); g.restore(); }
    P.soldier = function (x, y, s = 1, o = {}) {   // lính đứng / đi / ngắm (chân tại x,y; cao ≈ 150·s)
      const f = o.face ?? 1, ph = o.ph || 0, coat = o.coat || '#2F4E8C', pants = o.pants || '#EDE6D6', skin = o.skin || '#E4B48C';
      g.save(); g.translate(x, y); g.scale(f * s, s);
      const bob = o.ph != null ? -Math.abs(Math.sin(ph)) * 4 : 0; g.translate(0, bob + (o.kneel ? 22 : 0));
      if (o.kneel) { limb(-4, -64, 34, -1.4, 13, pants); limb(26, -34, 34, .1, 13, pants); limb(4, -64, 40, .3, 13, pants); }
      else { limb(-3, -66, 66, Math.sin(ph) * .45, 13, pants); limb(3, -66, 66, -Math.sin(ph) * .45, 13, pants); }
      P.cut(() => { g.beginPath(); g.moveTo(-17, -62); g.lineTo(-15, -118); g.quadraticCurveTo(0, -124, 15, -118); g.lineTo(19, -62); g.lineTo(-6, -50); g.closePath(); }, coat, { shadow: 4 });
      g.strokeStyle = c('#F4F1EA'); g.lineWidth = 4; g.beginPath(); g.moveTo(-14, -116); g.lineTo(16, -66); g.moveTo(14, -116); g.lineTo(-14, -66); g.stroke();
      P.circle(0, -134, 15, skin, { shadow: 3 });
      const hat = o.hat || 'shako';
      if (hat === 'shako') { P.rect(-14, -170, 28, 30, '#1E1E22', { shadow: 2 }); P.rect(-17, -144, 34, 5, '#1E1E22', { shadow: 0 }); P.circle(0, -173, 5, o.plume || '#C23B30', { shadow: 0 }); }
      else if (hat === 'bearskin') P.cut(() => { g.beginPath(); g.ellipse(0, -164, 18, 32, 0, 0, TAU); }, '#1E1A18', { shadow: 3 });
      else if (hat === 'helmet') { P.cut(() => { g.beginPath(); g.arc(0, -140, 17, Math.PI, TAU); g.closePath(); }, '#C9CED3', { shadow: 2 }); P.poly([[-4, -156], [4, -156], [-10, -128], [-18, -130]], '#1E1E22', { shadow: 0 }); }
      else if (hat === 'bicorne') P.cut(() => { g.beginPath(); g.ellipse(0, -150, 30, 11, 0, Math.PI, TAU); g.closePath(); }, '#1E1A18', { shadow: 2 });
      else if (hat === 'cap') P.rect(-14, -158, 28, 16, o.capColor || '#2B3244', { shadow: 2 });
      // tay + súng: aim 0 = vác vai · 1 = ngắm ngang
      const aim = o.aim || 0, cheer = o.cheer || 0;
      const arm = lerp(lerp(.3, -1.5, aim), -2.9, cheer), gA = lerp(lerp(Math.PI - .2, Math.PI * 1.5, aim), Math.PI, cheer);
      g.save(); g.translate(6, -112); g.rotate(arm);
      if (o.gun !== false) { g.save(); g.translate(0, 46); g.rotate(gA - arm); P.rect(-4, -40, 8, 150, '#5B3E2A', { shadow: 3 }); P.rect(-2, 108, 4, 40, '#C9CED3', { shadow: 0 }); if (cheer > .5) P.rect(-16, 140, 32, 20, '#1E1E22', { shadow: 2 }); g.restore(); }
      P.cut(() => { g.beginPath(); g.roundRect(-6, 0, 12, 50, 6); }, dark(coat, .15), { shadow: 2 }); P.circle(0, 50, 7, skin, { shadow: 0 });
      g.restore();
      g.restore();
      if (o.fire != null) P.puff(x + f * 150 * s, y - 110 * s, s * .8, o.fire);
    };
    P.napoleon = function (x, y, s = 1, o = {}) {  // Napoleon: áo choàng xám, mũ hai sừng đội ngang, tay trong áo
      const f = o.face ?? 1, ph = o.ph || 0, open = o.open || 0;
      g.save(); g.translate(x, y); g.scale(f * s, s); g.translate(0, o.ph != null ? -Math.abs(Math.sin(ph)) * 4 : 0);
      limb(-4, -64, 64, Math.sin(ph) * .4, 14, '#EDE6D6'); limb(4, -64, 64, -Math.sin(ph) * .4, 14, '#EDE6D6');
      P.rect(-12, -12, 14, 12, '#1E1A18', { shadow: 0 }); P.rect(2, -12, 14, 12, '#1E1A18', { shadow: 0 });
      P.cut(() => { g.beginPath(); g.moveTo(-16, -60); g.lineTo(-14, -118); g.quadraticCurveTo(0, -124, 14, -118); g.lineTo(16, -60); g.closePath(); }, '#3A5A3E');
      P.poly([[-6, -116], [6, -116], [7, -64], [-7, -64]], '#F4F1EA', { shadow: 0 });
      const L = lerp(0, 34, eo(open)), R = lerp(0, 30, eo(open));          // hai vạt áo choàng mở ra
      P.poly([[-4, -120], [-20 - L, -122], [-30 - L, -30], [-4 - L * .4, -36]], '#8E8A80', { shadow: 5 });
      P.poly([[4, -120], [22 + R, -122], [30 + R, -30], [4 + R * .4, -36]], '#7E7A70', { shadow: 5 });
      P.circle(0, -134, 15, '#E4B48C', { shadow: 3 });
      P.cut(() => { g.beginPath(); g.ellipse(2, -149, 34, 13, 0, Math.PI, TAU); g.closePath(); }, '#1E1A18', { shadow: 3 });
      P.circle(-14, -152, 4, '#2F4E8C', { shadow: 0 }); P.circle(-14, -152, 2, '#C23B30', { shadow: 0 });
      if (open > .1) { limb(-20 - L * .6, -114, 52, lerp(0, .9, open), 12, '#8E8A80'); limb(20 + R * .6, -114, 52, lerp(0, -.9, open), 12, '#7E7A70'); }
      else if (o.point) limb(8, -112, 56, -1.8, 12, '#7E7A70');
      g.restore();
    };
    P.rider = function (x, y, s = 1, o = {}) {      // kỵ binh (ngựa phi + người cưỡi giơ kiếm)
      const f = o.face ?? 1, ph = o.ph || 0, horse = o.horse || '#6B4A33', bob = Math.sin(ph * 2) * 5;
      g.save(); g.translate(x, y); g.scale(f * s, s);
      [[-50, 1], [-38, -1], [42, 1.3], [54, -.7]].forEach(([lx, k]) => limb(lx, -88 + bob, 86, Math.sin(ph + k) * .6, 12, dark(horse, .12)));
      P.ellipse(0, -100 + bob, 72, 34, horse);
      P.poly([[50, -118 + bob], [84, -170 + bob], [104, -166 + bob], [80, -110 + bob]], horse, { shadow: 3 });
      P.ellipse(100, -160 + bob, 22, 13, horse, { shadow: 3 });
      P.poly([[-66, -110 + bob], [-96, -84 + bob + Math.sin(ph * 2) * 8], [-86, -72 + bob]], '#2B1E16', { shadow: 2 });
      g.translate(0, bob - 110);
      P.cut(() => { g.beginPath(); g.moveTo(-14, 0); g.lineTo(-12, -54); g.quadraticCurveTo(0, -60, 12, -54); g.lineTo(16, 0); g.closePath(); }, o.coat || '#2F4E8C');
      P.rect(-12, -54, 26, 36, '#C9CED3', { shadow: 0 });
      P.circle(0, -70, 13, '#E4B48C', { shadow: 2 });
      P.cut(() => { g.beginPath(); g.arc(0, -74, 15, Math.PI, TAU); g.closePath(); }, '#C9CED3', { shadow: 2 });
      P.poly([[-2, -88], [4, -88], [-16, -58], [-24, -60]], '#1E1E22', { shadow: 0 });
      g.save(); g.translate(8, -46); g.rotate(-2.3 + Math.sin(ph) * .3); P.cut(() => { g.beginPath(); g.roundRect(-5, 0, 10, 38, 5); }, dark(o.coat || '#2F4E8C', .1), { shadow: 2 }); P.rect(-2, 36, 4, 70, '#DDE2E6', { shadow: 2 }); g.restore();
      g.restore();
    };
    P.cannon = function (x, y, s = 1, o = {}) {     // đại bác; o.fire = giây kể từ lúc bắn (giật lùi + khói)
      const f = o.face ?? 1, age = o.fire ?? 9, rc = age >= 0 && age < .5 ? Math.sin(age / .5 * Math.PI) * 14 : 0;
      g.save(); g.translate(x - f * rc * s, y); g.scale(f * s, s);
      g.save(); g.translate(-10, -52); g.rotate(-.12); P.cut(() => { g.beginPath(); g.roundRect(-40, -13, 120, 26, 12); }, '#3B3836', { shadow: 4 }); g.restore();
      P.poly([[-60, -20], [20, -50], [30, -36], [-50, 0]], '#7A5236', { shadow: 3 });
      P.circle(-6, -28, 28, '#5B3E2A', { shadow: 4 }); P.circle(-6, -28, 8, '#3B2A1E', { shadow: 0 });
      g.restore();
      if (age >= 0) P.puff(x + f * 100 * s, y - 64 * s, s, age);
    };
    P.boat = function (x, y, s, t, o = {}) {
      const r = Math.sin(t * 1.6) * .05, bob = Math.sin(t * 2) * 6;
      g.save(); g.translate(x, y + bob); g.rotate(r); g.scale(s, s);
      P.poly([[-120, -30], [130, -30], [100, 20], [-96, 20]], '#6B4A33');
      P.rect(-4, -230, 8, 200, '#4A3A2E', { shadow: 3 });
      P.poly([[8, -220], [110, -60], [8, -50]], '#F4F1EA'); P.poly([[-8, -200], [-100, -60], [-8, -55]], '#E9E2D2');
      P.flag(0, -226, .4, 'fr', { h: 20 });
      if (o.men) for (let i = 0; i < o.men; i++) P.circle(-80 + i * 26, -40, 10, '#2F4E8C', { shadow: 0 });
      g.restore();
    };
    P.paris = function (x, y, s = 1) {              // đường chân trời Paris (Đức Bà, mái vòm, phố mái xám)
      for (let i = 0; i < 9; i++) { const hx = x + i * 110 * s, hh = (120 + hash(i + 3) * 80) * s; P.rect(hx, y - hh, 100 * s, hh, i % 2 ? '#E2D3B6' : '#D7C6A6', { shadow: 5 }); P.poly([[hx - 6 * s, y - hh], [hx + 50 * s, y - hh - 40 * s], [hx + 106 * s, y - hh]], '#6E7480', { shadow: 3 }); }
      const nx = x + 300 * s; P.rect(nx, y - 420 * s, 80 * s, 420 * s, '#CFC2A6'); P.rect(nx + 150 * s, y - 420 * s, 80 * s, 420 * s, '#CFC2A6'); P.rect(nx + 70 * s, y - 300 * s, 90 * s, 300 * s, '#D8CCB2');
      P.circle(nx + 115 * s, y - 230 * s, 30 * s, '#7E6A8A', { shadow: 2 });
      const dx = x + 760 * s; P.rect(dx, y - 260 * s, 150 * s, 260 * s, '#E2D3B6'); P.cut(() => { g.beginPath(); g.arc(dx + 75 * s, y - 260 * s, 70 * s, Math.PI, TAU); g.closePath(); }, '#C9A64A'); P.rect(dx + 70 * s, y - 380 * s, 10 * s, 60 * s, '#C9A64A');
    };
    P.rock = function (x, y, w, h, col = '#6E665E', seed = 1) {  // đảo đá / vách
      const pts = [[x, y]]; for (let i = 0; i <= 10; i++) { const u = i / 10; pts.push([x + u * w, y - h * Math.sin(u * Math.PI) ** .7 * (.75 + hash(i + seed) * .35)]); } pts.push([x + w, y]); P.poly(pts, col, { shadow: 8 });
    };

    P.word = function (x, y, txt, a, o = {}) {      // CHỮ NHẤN Ý bằng giấy cắt dựng trong thế giới (trôi theo camera), bật lên từng chữ cái
      if (a <= 0) return;
      let size = o.size || 110; const font = o.font || K.FONT, chars = [...txt], hi = o.hi && txt.indexOf(o.hi) >= 0 ? [txt.indexOf(o.hi), txt.indexOf(o.hi) + o.hi.length] : null;
      g.save(); g.font = `800 ${size}px "${font}"`; g.textBaseline = 'alphabetic'; g.textAlign = 'left'; g.lineJoin = 'round';
      let ws = chars.map(ch => g.measureText(ch).width), tot = ws.reduce((p, q) => p + q, 0);
      const maxw = (o.maxw || 920) / (P.s || 1);                 // vừa khung: tự thu nhỏ khi cụm dài
      if (tot > maxw) { size *= maxw / tot; g.font = `800 ${size}px "${font}"`; ws = chars.map(ch => g.measureText(ch).width); tot = ws.reduce((p, q) => p + q, 0); }
      let cx = x - tot / 2;
      chars.forEach((ch, i) => {
        const ai = back(clamp(a * 1.8 - i / chars.length * .8), 1.8); const w = ws[i];
        if (ai > 0 && ch.trim()) {
          const isHi = hi && i >= hi[0] && i < hi[1], col = isHi ? (o.hiColor || '#D9482F') : (o.color || '#F6EBD2');
          g.save(); g.translate(cx + w / 2, y); g.scale(1, ai); g.translate(-w / 2, 0);
          if (MODE === 'paper') { g.fillStyle = 'rgba(30,18,10,.32)'; g.fillText(ch, 5, 8); }
          if (MODE === 'shadow') { g.fillStyle = isHi ? col : silh(); g.fillText(ch, 0, 0); }
          else if (MODE === 'chalk' || MODE === 'blueprint') { g.strokeStyle = isHi ? col : lineCol('#FFFFFF', {}); g.lineWidth = 4 / P.s; g.strokeText(ch, 0, 0); }
          else { g.strokeStyle = '#2B211A'; g.lineWidth = size * .1; g.strokeText(ch, 0, 0); g.fillStyle = col; g.fillText(ch, 0, 0); }   // không nhuộm theo đêm: chữ nhấn luôn rõ
          g.restore();
        }
        cx += w;
      });
      g.restore();
    };

    // ---------- chữ & lớp phủ ----------
    P.quote = function (txt, a, o = {}) {           // thẻ trích lời (giấy, nghiêng nhẹ)
      if (a <= 0) return;
      K.over(() => {
        g.save(); g.setTransform(1, 0, 0, 1, 0, 0); g.translate(W / 2, o.y || 330); g.rotate(-.03); const sc = back(clamp(a * 1.4), 1.5); g.scale(sc, sc); g.globalAlpha = clamp(a * 2);
        g.font = `700 ${o.size || 54}px "${o.font || K.FONT}"`; const lines = txt.split('\n'), lw = Math.max(...lines.map(l => g.measureText(l).width)) + 90, lh = (o.size || 54) * 1.3, bh = lines.length * lh + 70;
        g.fillStyle = 'rgba(30,18,10,.3)'; g.fillRect(-lw / 2 + 8, -bh / 2 + 10, lw, bh); g.fillStyle = '#F6EBD2'; g.fillRect(-lw / 2, -bh / 2, lw, bh);
        g.strokeStyle = '#8C6A42'; g.lineWidth = 3; g.strokeRect(-lw / 2 + 12, -bh / 2 + 12, lw - 24, bh - 24);
        g.fillStyle = '#3A2A1E'; g.textAlign = 'center'; g.textBaseline = 'middle'; lines.forEach((l, i) => g.fillText(l, 0, -bh / 2 + 35 + lh * (i + .5)));
        g.restore();
      });
    };
    let grain = null;
    P.grain = function (a = .1) {                   // vân giấy phủ toàn khung (tất định)
      if (typeof document === 'undefined') return;
      if (!grain) { grain = document.createElement('canvas'); grain.width = grain.height = 256; const q = grain.getContext('2d'), im = q.createImageData(256, 256); for (let i = 0; i < 256 * 256; i++) { const v = 128 + (hash(i * .37) - .5) * 120; im.data[i * 4] = im.data[i * 4 + 1] = im.data[i * 4 + 2] = v; im.data[i * 4 + 3] = 255; } q.putImageData(im, 0, 0); }
      K.over(() => { g.save(); g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = a; g.globalCompositeOperation = 'overlay'; g.fillStyle = g.createPattern(grain, 'repeat'); g.fillRect(0, 0, W, H); g.restore(); });
    };
    return P;
  };
})();
