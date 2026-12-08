// Phim Hoạt hình 3D bằng Three.js — đọc plan.full.json (build.py bổ sung mặc định), dựng bối cảnh 3D thật (vân / mô hình CC0 Poly Haven,
// đèn, trời HDRI, mờ hậu cảnh) + nhân vật 2D dán tấm (thiết kế C-Cut) luôn quay về camera. Mỗi khung tính trạng thái thuần từ thời gian
// (không khoá hình) → render.mjs gọi window.renderAt(f) lấy ảnh JPEG.
// Toạ độ trong plan theo quy ước cũ (Blender): x phải, y sâu vào cảnh, z lên. Đổi sang Three (y lên) bằng W(x, y, z) = (x, z, -y).
// Định dạng plan.json: .claude/skills/minh-hoa/SKILL.md (sets · actors · props · emotes · fx · shots).
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {HDRLoader} from 'three/addons/loaders/HDRLoader.js';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
import {EffectComposer} from 'three/addons/postprocessing/EffectComposer.js';
import {RenderPass} from 'three/addons/postprocessing/RenderPass.js';
import {BokehPass} from 'three/addons/postprocessing/BokehPass.js';
import {OutputPass} from 'three/addons/postprocessing/OutputPass.js';

const V3 = THREE.Vector3;
const FILE = (p) => '/f/' + String(p).replace(/\\/g, '/').split('/').map(encodeURIComponent).join('/').replace(/^\//, '');
try {
const PLAN = await (await fetch(new URLSearchParams(location.search).get('plan'))).json();
window.PLAN = PLAN;
const {SET_KINDS, SKIES, SIZES, ANGLES} = PLAN._kinds;
const HAVE = PLAN._have || {tex: [], hdri: [], model: {}};
const FPS = PLAN.fps || 24, NF = Math.round(PLAN.dur * FPS); window.NF = NF;
const PARTS = PLAN.parts_dir, ASSETS = PLAN.assets;
const PJ = (n) => FILE(PARTS + '/' + n + '.png');
const PM = await (await fetch(FILE(PARTS + '/parts.json'))).json();
const LK = PLAN.light_k || 1;                                     // hệ số chung cho mọi đèn (chỉnh sáng / tối cả phim)
const F0 = (t) => Math.max(0, Math.ceil(t * FPS - 1e-6));
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const rad = (d) => d * Math.PI / 180;
const W = (x, y, z) => new V3(x, z, -y);                          // plan (z lên) → Three (y lên)
const Wa = (a) => W(a[0], a[1], a[2] || 0);
const P = (v) => new V3(v.x, -v.z, v.y);                          // Three → plan
function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const RNG = rng(PLAN.seed || 7);
const uni = (r, a, b) => a + (b - a) * r();
// nhiễu 3D (Perlin) cho vách hầm, đồi
const PERM = (() => { const r = rng(99), p = [...Array(256).keys()]; for (let i = 255; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [p[i], p[j]] = [p[j], p[i]]; } return p.concat(p); })();
function noise(x, y, z) {
  const fl = Math.floor, X = fl(x) & 255, Y = fl(y) & 255, Z = fl(z) & 255; x -= fl(x); y -= fl(y); z -= fl(z);
  const f = (t) => t * t * t * (t * (t * 6 - 15) + 10), u = f(x), v = f(y), w = f(z), L = (a, b, t) => a + t * (b - a);
  const g = (h, x, y, z) => { h &= 15; const u = h < 8 ? x : y, v = h < 4 ? y : h === 12 || h === 14 ? x : z; return ((h & 1) ? -u : u) + ((h & 2) ? -v : v); };
  const A = PERM[X] + Y, AA = PERM[A] + Z, AB = PERM[A + 1] + Z, B = PERM[X + 1] + Y, BA = PERM[B] + Z, BB = PERM[B + 1] + Z;
  return L(L(L(g(PERM[AA], x, y, z), g(PERM[BA], x - 1, y, z), u), L(g(PERM[AB], x, y - 1, z), g(PERM[BB], x - 1, y - 1, z), u), v),
           L(L(g(PERM[AA + 1], x, y, z - 1), g(PERM[BA + 1], x - 1, y, z - 1), u), L(g(PERM[AB + 1], x, y - 1, z - 1), g(PERM[BB + 1], x - 1, y - 1, z - 1), u), v), w);
}

// ---------------- máy dựng ----------------
const RW = PLAN.w || 1080, RH = PLAN.h || 1920;
const R = new THREE.WebGLRenderer({antialias: true, preserveDrawingBuffer: true, powerPreference: 'high-performance'});
R.setPixelRatio(1); R.setSize(RW, RH); R.outputColorSpace = THREE.SRGBColorSpace;
R.toneMapping = THREE.NoToneMapping;                                // giữ đúng màu nhân vật 2D như vẽ
R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFShadowMap;
document.body.appendChild(R.domElement);
{ const gl = R.getContext(), e = gl.getExtension('WEBGL_debug_renderer_info'); window.gpu = e ? gl.getParameter(e.UNMASKED_RENDERER_WEBGL) : '?'; }
const S = new THREE.Scene();
const CAM = new THREE.PerspectiveCamera(40, RW / RH, .05, 600); S.add(CAM);
const TL = new THREE.TextureLoader(), GL = new GLTFLoader(), HL = new HDRLoader();
const ANISO = Math.min(8, R.capabilities.getMaxAnisotropy());
const pending = [];
function tex(url, srgb, rep) {
  const t = TL.load(url, undefined, undefined, () => console.log('WARN không tải được ' + url));
  pending.push(new Promise((ok) => { const i = setInterval(() => { if (t.image) { clearInterval(i); ok(); } }, 20); setTimeout(() => { clearInterval(i); ok(); }, 20000); }));
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = ANISO; if (rep) t.repeat.set(rep, rep); return t;
}

// ---------------- vật liệu ----------------
const MATS = {};
function plain(col, rough = .5, metal = 0, emit = null) {
  const k = JSON.stringify([col, rough, metal, emit]); if (MATS[k]) return MATS[k];
  const m = new THREE.MeshStandardMaterial({color: new THREE.Color(col[0], col[1], col[2]), roughness: rough, metalness: metal});
  if (emit) { m.emissive = new THREE.Color(emit[0][0], emit[0][1], emit[0][2]); m.emissiveIntensity = emit[1]; }
  return (MATS[k] = m);
}
// vân PBR (Poly Haven): UV của khối / nền tính theo mét → tile = số mét mỗi lần lặp vân
function pbr(id, tile = 2, tint = [1, 1, 1], roughK = 1) {
  const k = `pbr|${id}|${tile}|${tint}|${roughK}`; if (MATS[k]) return MATS[k];
  if (!HAVE.tex.includes(id)) { console.log('WARN thiếu vân ' + id); return (MATS[k] = plain(tint[0] === 1 && tint[1] === 1 ? [.6, .6, .6] : tint, .7)); }
  const d = ASSETS + '/tex/' + id + '/', have = HAVE.texmaps?.[id] || ['diff', 'rough', 'nor'];
  const m = new THREE.MeshStandardMaterial({map: tex(FILE(d + 'diff.jpg'), true, 1 / tile), color: new THREE.Color(...tint), roughness: roughK});
  if (have.includes('rough')) m.roughnessMap = tex(FILE(d + 'rough.jpg'), false, 1 / tile);
  if (have.includes('nor')) { m.normalMap = tex(FILE(d + 'nor.jpg'), false, 1 / tile); m.normalScale.set(1.2, -1.2); }
  return (MATS[k] = m);
}
function matOf(p, def = [.7, .7, .7]) {
  if (p.tex) return pbr(p.tex, p.tile || 1, p.col || [1, 1, 1]);
  const c = p.col || def; return plain(c, p.rough ?? .6, p.metal || 0, p.glow ? [c, p.glow] : null);
}
// tấm 2D: màu phẳng (không ăn đèn) × ánh cảnh (tint theo shot), cắt theo alpha, khử răng cưa bằng MSAA
const CARDS = [];
function cardMat(url) {
  const k = 'card|' + url; if (MATS[k]) return MATS[k];
  const t = tex(url, true); t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; t.generateMipmaps = true;
  const m = new THREE.MeshBasicMaterial({map: t, alphaTest: .5, alphaToCoverage: true, side: THREE.DoubleSide, toneMapped: false});
  CARDS.push(m); return (MATS[k] = m);
}

// ---------------- hình khối ----------------
// khối hộp theo plan: size = (rộng x, sâu y, cao z), at = tâm, UV mỗi mặt tính theo mét
function boxGeo(sx, sy, sz) {
  const g = new THREE.BoxGeometry(sx, sz, sy), uv = g.attributes.uv, n = g.attributes.normal;
  for (let i = 0; i < uv.count; i++) {
    const ax = Math.abs(n.getX(i)), ay = Math.abs(n.getY(i));
    const [w, h] = ax > .5 ? [sy, sz] : ay > .5 ? [sx, sy] : [sx, sz]; uv.setXY(i, uv.getX(i) * w, uv.getY(i) * h);
  }
  return g;
}
function mesh(g, m, pos, parent = S, shadow = true) {
  const o = new THREE.Mesh(g, m); if (pos) o.position.copy(pos); o.castShadow = shadow; o.receiveShadow = true; parent.add(o); return o;
}
const box = (size, at, m, rotZ = 0, parent = S) => { const o = mesh(boxGeo(size[0], size[1], size[2]), m, Wa(at), parent); o.rotation.y = rad(rotZ); return o; };
function cyl(r, h, at, m, rotDeg = [0, 0, 0], seg = 16, parent = S) {
  const o = mesh(new THREE.CylinderGeometry(r, r, h, seg), m, Wa(at), parent);
  o.quaternion.copy(blQuat(rotDeg)); return o;                       // trục trụ = trục z của plan (= y của Three)
}
function ground(x0, x1, y0, y1, z, m) {
  const g = new THREE.PlaneGeometry(x1 - x0, y1 - y0), uv = g.attributes.uv;
  for (let i = 0; i < uv.count; i++) uv.setXY(i, x0 + uv.getX(i) * (x1 - x0), y0 + uv.getY(i) * (y1 - y0));
  const o = mesh(g, m, W((x0 + x1) / 2, (y0 + y1) / 2, z), S, false); o.rotation.x = -Math.PI / 2; return o;
}
// góc Euler XYZ (độ) theo trục plan → quaternion Three
const B = new THREE.Quaternion().setFromAxisAngle(new V3(1, 0, 0), -Math.PI / 2), Bi = B.clone().invert();
function blQuat(d) { const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(rad(d[0]), rad(d[1]), rad(d[2]), 'XYZ')); return B.clone().multiply(q).multiply(Bi); }
function empty(at = [0, 0, 0], parent = S) { const o = new THREE.Object3D(); o.position.copy(Wa(at)); parent.add(o); return o; }
// tấm w×h đứng (mặt quay về camera), neo (px, pz) theo tỉ lệ tấm; y = lệch theo chiều sâu (âm = gần camera hơn)
function card(url, w, h, px = .5, pz = .5, y = 0, parent = S, at = [0, 0, 0]) {
  const g = new THREE.PlaneGeometry(w, h); g.translate((.5 - px) * w, (.5 - pz) * h, -y);
  const o = new THREE.Mesh(g, cardMat(url)); o.position.copy(Wa(at)); parent.add(o); return o;
}
const TPL = {};
async function loadModel(id) {
  if (id in TPL) return TPL[id];
  const p = HAVE.model[id]; if (!p) { console.log('WARN thiếu mô hình ' + id); return (TPL[id] = null); }
  TPL[id] = GL.loadAsync(FILE(p)).then((g) => { g.scene.traverse((o) => { if (o.isMesh) { o.castShadow = o.receiveShadow = true; if (o.material.map) o.material.map.anisotropy = ANISO; } }); return g.scene; })
    .catch((e) => { console.log('WARN lỗi mô hình ' + id + ' ' + e.message); return null; });
  return TPL[id];
}
const MODEL_JOBS = [];
// mô hình glTF: tải một lần, các bản sau dùng chung lưới / vật liệu
function model(id, at, rot = 0, scale = 1, parent = S) {
  const root = empty(at, parent); root.rotation.y = rad(rot); root.scale.setScalar(scale);
  MODEL_JOBS.push(loadModel(id).then((tpl) => { if (tpl) root.add(tpl.clone()); }));
  return root;
}
function light(kind, at, w, col = [1, .8, .55], o = {}) {
  let L;
  const c = new THREE.Color(col[0], col[1], col[2]), I = w * .1 * LK;
  if (kind === 'SPOT') { L = new THREE.SpotLight(c, I, 0, rad(o.cone || 60) / 2, o.blend ?? .6, 2); L.target.position.copy(Wa(o.to || [at[0], at[1], 0])); S.add(L.target); }
  else L = new THREE.PointLight(c, I, 0, 2);
  L.position.copy(Wa(at)); L.userData.w = w; L.userData.at = at; S.add(L); LAMPS.push(L); return L;
}
const LAMPS = [];

// ---------------- nhân vật: trạng thái theo thời gian (dùng cả khi tính camera) ----------------
const KEYS = {}; for (const a of PLAN.actors || []) KEYS[a.id] = [...a.keys].sort((x, y) => x.t - y.t);
const HOLD = ['eyes', 'brows', 'mouth', 'arms', 'swing', 'talk', 'walk', 'run', 'cheer', 'pose'];
function actorState(aid, t) {
  const keys = KEYS[aid]; let k0 = keys[0], k1 = null;
  keys.forEach((k, i) => { if (k.t <= t) { k0 = k; k1 = keys[i + 1] || null; } });
  const st = {eyes: 'open', brows: 'neutral', mouth: 'closed', arms: [8, 8], pose: 'none'};
  for (const k of keys) if (k.t <= t) { for (const x of HOLD) if (x in k) st[x] = k[x]; if (k.at) st.at = k.at; }
  st.at = st.at || keys[0].at;
  let p = new V3(...st.at.concat([0]).slice(0, 3));
  if (k1 && k1.at && (k1.move || k1.walk || k1.run) && String(k1.at) !== String(st.at)) {
    const b = new V3(...k1.at.concat([0]).slice(0, 3)), u = clamp((t - k0.t) / Math.max(1e-3, k1.t - k0.t), 0, 1);
    p = p.lerp(b, u); st.moving = true; if (k1.run) st.run = true;
  }
  st.pos = p; return st;                                             // pos theo toạ độ plan
}

// ---------------- camera: shot viết theo cỡ cảnh → toạ độ (giống bộ Blender) ----------------
function setBounds(s) {
  const k = s.kind, ox = s.at[0], oy = s.at[1], d = SET_KINDS[k] || {};
  if (k === 'room') { const [w, dd] = s.size || d.size; return [ox - w / 2, ox + w / 2, oy - dd / 2 - 6, oy + dd / 2]; }
  if (k === 'street' || k === 'mine_tunnel') { const L = s.length || d.length || 40; return [ox - 18, ox + 18, oy - 6, oy + L + 6]; }
  if (k === 'nature') { const [sx, sy] = s.size || d.size; return [ox - sx / 2, ox + sx / 2, oy - sy / 2, oy + sy / 2]; }
  return [ox - 20, ox + 20, oy - 15, oy + 25];
}
function setAt(p) {
  for (const s of PLAN.sets) { const [x0, x1, y0, y1] = setBounds(s); if (x0 <= p[0] && p[0] <= x1 && y0 <= p[1] && p[1] <= y1) return s; }
  return PLAN.sets.length ? PLAN.sets.reduce((a, b) => Math.hypot(a.at[0] - p[0], a.at[1] - p[1]) <= Math.hypot(b.at[0] - p[0], b.at[1] - p[1]) ? a : b) : null;
}
function resolveShot(sh) {
  const fr = sh.frame;
  if (!fr) return {...sh, cam_to: sh.cam_to || sh.cam, look_to: sh.look_to || sh.look};
  const ids = fr.actors || (fr.actor ? [fr.actor] : []), sz = SIZES[fr.size || 'medium'], lens = sh.lens || sz.lens;
  const tgt = (t) => {
    if (ids.length) { const ps = ids.map((a) => actorState(a, t).pos), c = ps.reduce((a, b) => a.clone().add(b), new V3()).divideScalar(ps.length);
      let w = 0; for (const a of ps) for (const b of ps) w = Math.max(w, Math.abs(a.x - b.x)); return [c, w]; }
    return [new V3(...fr.at.concat([0]).slice(0, 3)), 0];
  };
  const ta = sh.t0, tb = Math.max(sh.t0, sh.t1 - .05), mv = fr.move || 'static';
  const [c0, w0] = tgt(mv === 'follow' ? ta : (ta + tb) / 2), [c1, w1] = mv === 'follow' ? tgt(tb) : [c0, w0];
  const w = Math.max(w0, w1, fr.span || 0);
  const dist = Math.max(sz.dist, (w / 2 + .55) * lens / 10.125) * (fr.dist_k || 1);
  const yaw = rad(fr.yaw || 0), zl = fr.z ?? sz.z, ang = fr.angle || 'front', hk = clamp(dist / 3, .35, 2);
  const pose = (c, d_, y_, lat = 0, dz = 0) => {
    const dv = new V3(Math.sin(y_), Math.cos(y_), 0), side = new V3(dv.y, -dv.x, 0);
    const look = new V3(c.x, c.y, c.z + zl).add(side.multiplyScalar(lat));
    const cz = look.z + (ang !== 'low' ? (ANGLES[ang] ?? .12) * hk : -(look.z - .45)) + dz;
    const cam = look.clone().sub(dv.multiplyScalar(d_)); cam.z = cz; return [cam, look];
  };
  let a0 = dist, a1 = dist * .97, y0 = yaw, y1 = yaw, l0 = 0, l1 = 0, z0 = 0, z1 = 0;
  if (mv === 'push') [a0, a1] = [dist * 1.32, dist * .92];
  else if (mv === 'pull') [a0, a1] = [dist * .92, dist * 1.32];
  else if (mv === 'orbit_l' || mv === 'orbit_r') { const s = mv === 'orbit_l' ? 1 : -1; [y0, y1] = [yaw + s * rad(16), yaw - s * rad(16)]; }
  else if (mv === 'truck_l' || mv === 'truck_r') { const s = mv === 'truck_l' ? 1 : -1; [l0, l1] = [s * dist * .18, -s * dist * .18]; }
  else if (mv === 'crane_up' || mv === 'crane_down') { const s = mv === 'crane_up' ? 1 : -1; [z0, z1] = [-s * .5 * hk, s * .7 * hk]; }
  else if (mv === 'follow') [a0, a1] = [dist, dist];
  const [cam0, look0] = pose(c0, a0, y0, l0, z0), [cam1, look1] = pose(c1, a1, y1, l1, z1);
  const out = {...sh, cam: cam0.toArray(), cam_to: cam1.toArray(), look: look0.toArray(), look_to: look1.toArray(), lens, fstop: sh.fstop || sz.fstop};
  if (ids.length && !('focus' in sh)) out.focus = ids[0];
  return out;
}
function shotEnv(sh) {
  const s = setAt(sh.look), kind = s ? s.kind : 'studio';
  let tm = sh.sky || (s || {}).time || (SET_KINDS[kind] || {}).time || 'day';
  const indoor = ['room', 'studio', 'mine_tunnel'].includes(kind);
  if (indoor && (tm === 'day' || tm === 'overcast')) tm = 'indoor';
  const sky = SKIES[tm] || SKIES.day, out = {...sh, _sky: tm, _set: s ? s.id : null};
  if (indoor && !('sun' in out)) out.sun = 0;
  for (const k of ['world', 'sun', 'sun_col', 'tint', 'fill']) if (!(k in out)) out[k] = sky[k];
  if (kind === 'mine_tunnel' && !sh.tint) out.tint = [1, .92, .8];
  return out;
}
const shots = [...PLAN.shots].sort((a, b) => a.t0 - b.t0).map((s) => shotEnv(resolveShot(s)));
const shotAt = (t) => { let s = shots[0]; for (const x of shots) if (x.t0 <= t) s = x; return s; };

// ---------------- bối cảnh ----------------
const used = (s) => { const [x0, x1, y0, y1] = setBounds(s); return shots.some((sh) => [sh.look, sh.look_to, sh.cam].some((q) => x0 - 5 <= q[0] && q[0] <= x1 + 5 && y0 - 5 <= q[1] && q[1] <= y1 + 5)); };
function usedSpan(s, pad = 12) {
  const [x0, x1, y0, y1] = setBounds(s), ys = [];
  for (const sh of shots) { const pts = [sh.cam, sh.cam_to, sh.look, sh.look_to];
    if (pts.some((q) => x0 - 5 <= q[0] && q[0] <= x1 + 5 && y0 - 5 <= q[1] && q[1] <= y1 + 5)) ys.push(...pts.map((q) => q[1])); }
  return ys.length ? [Math.min(...ys) - pad, Math.max(...ys) + pad] : null;
}
const TX = (s, key) => s[key] || SET_KINDS[s.kind].tex[key];

function setMineTunnel(s) {
  let [ox, oy, oz] = s.at, Lg = s.length || 40; const Wd = s.width || 4.2, Hh = s.height || 3.1;
  let frames = s.frames || Array.from({length: Math.floor(Lg / 3.5)}, (_, i) => oy + 1.5 + i * 3.5), lanterns = s.lanterns || [];
  const span = usedSpan(s);
  if (span) { const a = Math.max(oy - 1, span[0]), b = Math.min(oy + Lg, span[1]);
    frames = frames.filter((y) => a < y && y < b); lanterns = lanterns.filter((y) => a < y && y < b); oy = a + 1; Lg = b - a; }
  const rock = pbr(TX(s, 'wall'), 2.5, [.92, .86, .78]), floor = pbr(TX(s, 'floor'), 2), wood = pbr(TX(s, 'wood'), 1.2, [.8, .7, .6]);
  ground(ox - Wd, ox + Wd, oy - 1, oy + Lg, oz, floor);
  const NA = 36, step = .35, NY = Math.floor(Lg / step) + 1, pos = [], uvs = [], idx = [];
  for (let j = 0; j < NY; j++) { const y = oy - 1 + j * step;
    for (let i = 0; i <= NA; i++) {
      const a = -.12 + (Math.PI + .24) * i / NA, ca = Math.cos(a), sa = Math.sin(a);
      const x = (Wd / 2) * Math.sign(ca) * Math.abs(ca) ** .55, z = sa > 0 ? Hh * Math.max(-.08, sa) ** .7 : -.25;
      const n = noise(x * .9, y * .9, z * .9) * .32 + noise(x * 2.7, y * 2.7, z * 2.7) * .1;
      let dx = x, dz = z - Hh * .35; const l = Math.hypot(dx, dz) || 1; dx /= l; dz /= l; const k = n * (z > .05 ? 1 : .3);
      const q = W(ox + x + dx * k, y, oz + z + dz * k); pos.push(q.x, q.y, q.z); uvs.push(i * (Math.PI * Wd * .55) / NA, j * step);
    } }
  for (let j = 0; j < NY - 1; j++) for (let i = 0; i < NA; i++) { const a = j * (NA + 1) + i, b = a + 1, c = a + NA + 2, d = a + NA + 1; idx.push(a, d, b, b, d, c); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  g.setIndex(idx); g.computeVertexNormals();
  const rm = rock.clone(); rm.side = THREE.DoubleSide;
  mesh(g, rm, null, S, false);
  for (const yc of [oy - 1, oy + Lg - .4]) box([Wd + 1.5, .6, Hh + 1], [ox, yc, oz + (Hh + 1) / 2 - .3], pbr(TX(s, 'wall'), 2.5, [.7, .65, .6]));
  frames.forEach((y, k) => { for (const sx of [-1, 1]) box([.22, .22, Hh * .86], [ox + sx * (Wd / 2 - .45), y, oz + Hh * .43], wood, (k * 7) % 5 - 2);
    box([Wd - .5, .26, .24], [ox, y, oz + Hh * .86 + .1], wood); });
  const metal = plain([.32, .3, .28], .35, .9);
  for (const sx of [-.42, .42]) box([.06, Lg, .07], [ox + sx, oy + Lg / 2 - 1, oz + .1], metal);
  for (let k = 0; k < Math.floor(Lg / .8); k++) box([1.25, .16, .07], [ox, oy - .6 + k * .8, oz + .035], wood);
  lanterns.forEach((y, k) => { const side = k % 2 ? -1 : 1;
    model('wooden_lantern_01', [ox + side * (Wd / 2 - .7), y - .25, oz + Hh * .86 - .38], k * 40);
    light('POINT', [ox + side * (Wd / 2 - .7), y - .25, oz + Hh * .86 - .12], s.lamp_w || 220); });
}
function setMineEntrance(s) {
  const [ox, oy, oz] = s.at;
  ground(ox - 120, ox + 120, oy - 60, oy + 160, oz, pbr(TX(s, 'floor'), 3));
  const g = new THREE.IcosahedronGeometry(1, 5), p = g.attributes.position;
  for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i), n = noise(x * 1.7, y * 1.7, z * 1.7) * .18 + noise(x * 4.1, y * 4.1, z * 4.1) * .06;
    // hình đồi (plan: 14 × 7 × 6) — Three: x, y lên, z
    p.setXYZ(i, x * 14 * (1 + n), y * 6 * (1 + n), z * 7 * (1 + n)); }
  g.computeVertexNormals();
  const uv = g.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, p.getX(i) / 4, p.getY(i) / 4);
  mesh(g, pbr(TX(s, 'rock'), 1, [1, .92, .8]), W(ox, oy + 11, oz - 1.2));
  const wood = pbr(TX(s, 'wood'), 1.2, [.8, .7, .6]), ex = ox + (s.door_x || 0), ey = oy + 4.4;
  box([2.2, .4, 2.6], [ex, ey + .25, oz + 1.3], plain([.01, .01, .01], 1));
  for (const sx of [-1, 1]) box([.26, .3, 2.9], [ex + sx * 1.25, ey, oz + 1.45], wood);
  box([3, .34, .3], [ex, ey, oz + 3], wood);
  for (const [dx, dy, sc, r] of s.boulders || [[-4.2, 3.2, 1.6, 30], [4.6, 2.6, 1.3, 120], [-6.5, 8, 2.6, 80], [3.2, -1.6, .7, 10]])
    model('boulder_01', [ox + dx, oy + dy, oz], r, sc);
}
function setRoom(s) {
  const [ox, oy, oz] = s.at, [w, d, h] = s.size || SET_KINDS.room.size, night = s.time === 'night';
  ground(ox - w / 2, ox + w / 2, oy - d / 2 - 4, oy + d / 2, oz, pbr(TX(s, 'floor'), s.floor_tile || 1.6));
  const wm = pbr(TX(s, 'wall'), 2.5, s.wall_col || [.96, .9, .8]);
  box([w + .3, .15, h], [ox, oy + d / 2 + .075, oz + h / 2], wm);
  for (const sx of [-1, 1]) if (['both', sx < 0 ? 'left' : 'right'].includes(s.walls || 'both')) box([.15, d + 4, h], [ox + sx * (w / 2 + .075), oy - 2, oz + h / 2], wm);
  const trim = plain(s.trim_col || [.25, .2, .17], .6);
  box([w, .04, .12], [ox, oy + d / 2 - .02, oz + .06], trim);
  if (s.ceiling !== false) box([w + .3, d + 4, .1], [ox, oy - 2, oz + h + .05], plain([.5, .48, .45], .95));
  (s.windows || [-w * .25, w * .25]).forEach((wx) => {
    const gl = night ? [.08, .1, .2] : [.82, .9, 1];
    box([1.3, .04, 1.25], [ox + wx, oy + d / 2 - .01, oz + 1.65], plain(gl, .2, 0, [gl, night ? .4 : 1.2]));
    for (const [dx, dz, a, b] of [[0, .66, 1.45, .1], [0, -.66, 1.45, .1], [-.68, 0, .1, 1.42], [.68, 0, .1, 1.42], [0, 0, .06, 1.3]])
      box([a, .08, b], [ox + wx + dx, oy + d / 2 - .04, oz + 1.65 + dz], trim);
    if (!night) light('POINT', [ox + wx, oy + d / 2 - .8, oz + 1.7], s.window_w || 120, [.9, .95, 1]);
  });
  light('SPOT', [ox, oy - .5, oz + h - .3], s.lamp_w || (night ? 380 : 180), [1, .85, .65], {cone: 130, blend: .6, to: [ox, oy - .5, oz]});
  light('POINT', [ox, oy + d / 2 - 1.2, oz + 1.8], s.bounce_w || (night ? 140 : 60), [1, .88, .72]);
  if (s.rug) box([s.rug.w || 2.6, s.rug.d || 1.8, .015], [ox + (s.rug.x || 0), oy + (s.rug.y || 0), oz + .008], plain(s.rug.col || [.6, .25, .2], .95));
}
function setStreet(s) {
  const [ox, oy, oz] = s.at, L = s.length || 40, rw = s.road || 7, sw = 3, night = s.time === 'night', r = rng(s.seed || 3);
  ground(ox - rw / 2, ox + rw / 2, oy - 6, oy + L + 6, oz, pbr(TX(s, 'road'), 4));
  box([.12, L + 12, .005], [ox, oy + L / 2, oz + .003], plain([.92, .9, .8], .7));
  const walk = pbr(TX(s, 'walk'), 1.5);
  const pal = s.colors || [[.95, .82, .45], [.96, .9, .78], [.93, .7, .66], [.66, .8, .9], [.75, .86, .7], [.98, .96, .92], [.9, .62, .4]];
  const glass = night ? plain([1, .78, .45], .15, 0, [[1, .78, .45], 2.5]) : plain([.12, .14, .18], .15);
  const shop = plain([.05, .05, .06], .5);
  for (const side of [-1, 1]) {
    if (!['both', side < 0 ? 'left' : 'right'].includes(s.side || 'both')) continue;
    box([sw, L + 12, .15], [ox + side * (rw / 2 + sw / 2), oy + L / 2, oz + .075], walk);
    let y = oy - 6;
    while (y < oy + L + 6) {
      const bw = uni(r, 4.5, 8), hgt = [6.5, 9.5, 9.5, 12.5, 15.5][Math.floor(r() * 5)], col = pal[Math.floor(r() * pal.length)], dep = 8;
      const fx = ox + side * (rw / 2 + sw + dep / 2), faceX = ox + side * (rw / 2 + sw) - side * .02;
      box([dep, bw - .15, hgt], [fx, y + bw / 2, oz + hgt / 2], pbr(TX(s, 'wall'), 3, col));
      const gs = [], nf = Math.floor((hgt - 3.5) / 3), nc = Math.max(1, Math.floor(bw / 2.2));
      for (let fi = 0; fi < nf; fi++) for (let ci = 0; ci < nc; ci++) { const g = boxGeo(.06, 1.1, 1.4); const q = W(faceX, y + (ci + .5) * bw / nc, oz + 4.6 + fi * 3); g.translate(q.x, q.y, q.z); gs.push(g); }
      if (gs.length) mesh(mergeGeometries(gs), glass, null, S, false);
      box([.06, bw * .7, 2.4], [faceX, y + bw / 2, oz + 1.35], shop);
      const aw = box([1.4, bw * .78, .08], [faceX - side * .7, y + bw / 2, oz + 2.8], plain(col.map((c) => Math.min(1, c * .8)), .8));
      aw.rotation.z = -side * rad(14);
      y += bw;
    }
    for (let k = 0; k <= Math.floor(L / 12); k++) { const ly = oy + 2 + k * 12;
      model('street_lamp_01', [ox + side * (rw / 2 + .4), ly, oz + .15], side > 0 ? 90 : -90);
      if (night) light('POINT', [ox + side * (rw / 2 + .2), ly, oz + 4.6], 300, [1, .8, .5]); }
  }
}
function setNature(s) {
  const [ox, oy, oz] = s.at, [sx, sy] = s.size || SET_KINDS.nature.size, r = rng(s.seed || 5);
  ground(ox - sx / 2, ox + sx / 2, oy - sy / 2, oy + sy / 2, oz, pbr(TX(s, 'ground'), s.ground_tile || 3));
  const cl = s.clear || [-3.5, 3.5, -sy / 2, 6];
  const groups = [[s.trees || ['island_tree_01', 'jacaranda_tree'], s.n_trees ?? 12, [.8, 1.2]], [s.shrubs || ['shrub_01', 'shrub_02', 'shrub_04'], s.n_shrubs ?? 18, [.8, 1.5]],
                  [s.rocks || ['boulder_01'], s.n_rocks ?? 5, [.4, 1.1]], [s.flowers || ['flower_gazania'], s.n_flowers ?? 14, [1, 1.6]]];
  for (const [grp, n, sc] of groups) for (let i = 0; i < (grp.length ? n : 0); i++) {
    let x, y; for (let k = 0; k < 30; k++) { x = uni(r, -sx / 2 + 1, sx / 2 - 1); y = uni(r, -sy / 2 + 1, sy / 2 - 1); if (!(cl[0] <= x && x <= cl[1] && cl[2] <= y && y <= cl[3])) break; }
    model(grp[Math.floor(r() * grp.length)], [ox + x, oy + y, oz], uni(r, 0, 360), uni(r, ...sc));
  }
}
function setStudio(s) {
  const [ox, oy, oz] = s.at, col = s.col || SET_KINDS.studio.col, prof = [[-10, 0]], Rr = 3;
  for (let i = 0; i < 13; i++) { const a = rad(-90 + i * 7.5); prof.push([4 + Rr * Math.cos(a), Rr + Rr * Math.sin(a)]); }
  prof.push([4 + Rr, 14]);
  const pos = [], idx = [];
  for (const x of [-16, 16]) for (const [y, z] of prof) { const q = W(ox + x, oy + y, oz + z); pos.push(q.x, q.y, q.z); }
  const n = prof.length; for (let j = 0; j < n - 1; j++) idx.push(j, j + 1, n + j, j + 1, n + j + 1, n + j);
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals();
  const m = plain(col, .85).clone(); m.side = THREE.DoubleSide; mesh(g, m, null, S, false);
  light('POINT', [ox - 4, oy - 5, oz + 6], s.key_w || 600, [1, .96, .9]);
  light('POINT', [ox + 3, oy + 3, oz + 3.5], s.rim_w || 400, [1, .9, .8]);
}
const SETS = {mine_tunnel: setMineTunnel, mine_entrance: setMineEntrance, outdoor: setMineEntrance, room: setRoom, street: setStreet, nature: setNature, studio: setStudio};

// ---------------- nhân vật 2D ----------------
let BLOB = null;
function blobMat() {
  if (BLOB) return BLOB;
  const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'), gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  const k = PLAN.blob ?? .8; gr.addColorStop(0, `rgba(0,0,0,${k})`); gr.addColorStop(.4, `rgba(0,0,0,${k})`); gr.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
  BLOB = new THREE.MeshBasicMaterial({map: new THREE.CanvasTexture(c), transparent: true, depthWrite: false, toneMapped: false}); return BLOB;
}
const faceCam = (o) => { const p = o.getWorldPosition(new V3()), c = CAM.position; o.rotation.y = Math.atan2(c.x - p.x, c.z - p.z); };
class Actor {
  constructor(a) {
    this.id = a.id; this.outfit = a.outfit; const s = a.scale || 1, hd = .62 / .9, has = (n) => (HAVE.parts || []).includes(n);
    this.root = empty(); this.root.scale.setScalar(s); const Rt = this.root;
    this.hips = empty([0, 0, 0], Rt); this.legs = []; this.arms = [];
    for (const sx of [-1, 1]) { const pv = empty([sx * .075, 0, .64], this.hips); card(PJ('leg'), .17, .69, .5, 1, .012, pv); this.legs.push(pv); }
    this.body = empty([0, 0, 0], this.hips);
    for (const sx of [-1, 1]) { const pv = empty([sx * .19, 0, 1.06], this.body); card(PJ('arm'), .15, .58, .5, 1, .008, pv); this.arms.push(pv); }
    card(PJ('torso_' + this.outfit), .56, .7, .5, .5, 0, this.body, [0, 0, .87]);
    this.headp = empty([0, 0, 1.42], this.body);
    if (has(`hairb_${this.outfit}`)) card(PJ('hairb_' + this.outfit), hd, hd * 1.75, .5, .5714, -.002, this.headp);
    card(PJ('head'), hd, hd, .5, .5, -.006, this.headp);
    this.layers = [];
    for (const [grp, names, y] of [['eyes', PM.eyes, -.009], ['brows', PM.brows, -.010], ['mouth', PM.mouths, -.009]])
      for (const n of names) { const o = card(PJ(`${grp}_${n}`), hd, hd, .5, .5, y, this.headp); o.visible = false; this.layers.push([grp, n, o]); }
    for (const [nm, y] of [['facc', -.0085], ['hairf', -.0108]]) if (has(`${nm}_${this.outfit}`)) card(PJ(`${nm}_${this.outfit}`), hd, hd, .5, .5, y, this.headp);
    if (has(`hat_${this.outfit}`)) card(PJ('hat_' + this.outfit), .86, .54, .5, .22, -.012, this.headp, [0, 0, .2]);
    this.hand_r = empty([0, -.02, -.52], this.arms[1]); this.hand_l = empty([0, -.02, -.52], this.arms[0]);
    const bl = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), blobMat()); bl.rotation.x = -Math.PI / 2; bl.scale.set(.85, .4, 1);
    bl.position.y = PLAN.blob_z ?? .045; bl.renderOrder = -1; Rt.add(bl);
    this.seed = [...this.id].reduce((a, c) => a + c.charCodeAt(0), 0) % 7;
  }
  update(f, amp) {
    const t = f / FPS, st = actorState(this.id, t), pose = st.pose || 'none', seed = this.seed;
    const moving = st.moving || st.walk || st.run, ph = t * (st.run ? 11 : 7);
    let bob = moving ? Math.abs(Math.sin(ph)) * (st.run ? .07 : .035) : Math.sin(t * 2.1 + seed) * .006;
    if (pose === 'jump') bob = Math.abs(Math.sin(t * 6.5 + seed)) * .28; else if (pose === 'dance') bob = Math.abs(Math.sin(t * 8 + seed)) * .08;
    const sit = pose === 'sit';
    this.root.position.copy(W(st.pos.x, st.pos.y, st.pos.z + bob)); faceCam(this.root);
    this.hips.position.set(pose === 'shake' ? Math.sin(t * 55) * .018 : 0, sit ? -.4 : 0, 0);
    this.body.rotation.z = -(pose === 'dance' ? Math.sin(t * 8 + seed) * .12 : 0);
    this.legs.forEach((pv, i) => { pv.rotation.z = -(moving ? Math.sin(ph + i * Math.PI) * (st.run ? .55 : .38) : pose === 'dance' ? Math.sin(t * 8 + i * Math.PI) * .3 : 0);
      pv.scale.y = sit ? .42 : 1; });
    let [al, ar] = st.arms;
    if (st.swing) ar = 40 + 110 * (.5 + .5 * Math.sin(t * 6.5 + seed));
    if (st.cheer || pose === 'cheer') [al, ar] = [150 + 12 * Math.sin(t * 9), 150 + 12 * Math.sin(t * 9 + 1.3)];
    else if (pose === 'point') ar = 95; else if (pose === 'wave') ar = 145 + 22 * Math.sin(t * 11);
    else if (pose === 'shrug') [al, ar] = [58, 58]; else if (pose === 'think') [al, ar] = [25, 150];
    else if (pose === 'hands_up') [al, ar] = [165, 165]; else if (pose === 'facepalm') ar = 168; else if (pose === 'hold') ar = 55;
    else if (pose === 'dance') [al, ar] = [120 + 40 * Math.sin(t * 8), 120 + 40 * Math.sin(t * 8 + Math.PI)];
    if (moving && !(st.cheer || ['cheer', 'point', 'wave', 'hold', 'hands_up'].includes(pose))) { al += Math.sin(ph) * (st.run ? 35 : 18); ar += Math.sin(ph + Math.PI) * (st.run ? 35 : 18); }
    this.arms[0].rotation.z = -rad(al); this.arms[1].rotation.z = rad(ar);
    this.headp.rotation.z = -(pose === 'think' ? rad(10) : pose === 'dance' ? Math.sin(t * 8) * .12 : 0);
    let eyes = st.eyes;
    if (['open', 'half', 'wide'].includes(eyes) && [0, 1, 2].includes((f + seed * 11) % Math.floor(FPS * 3.3)) && f > 3) eyes = 'closed';
    let mouth = st.mouth;
    if (st.talk) { const a = amp[f] || 0; mouth = a > .55 ? 'open_l' : a > .2 ? 'open_s' : 'closed'; }
    for (const [g, n, o] of this.layers) o.visible = (g === 'eyes' && n === eyes) || (g === 'brows' && n === st.brows) || (g === 'mouth' && n === mouth);
    return st;
  }
}

// ---------------- hoạt cảnh theo khoá (bật / thu) ----------------
function popK(f, t0, t1) {                                          // hệ số cỡ khi hiện ra bằng cú bật (0 → 1.15 → 1) và thu lại
  const f0 = F0(t0), seg = (ks) => { if (f <= ks[0][0]) return ks[0][1]; for (let i = 1; i < ks.length; i++) if (f <= ks[i][0]) { const [a, va] = ks[i - 1], [b, vb] = ks[i]; return va + (vb - va) * (f - a) / (b - a); } return ks[ks.length - 1][1]; };
  let k = seg([[Math.max(0, f0 - 1), 0], [f0, .05], [f0 + 4, 1.15], [f0 + 7, 1]]);
  if (f0 === 0 && f < 1) k = .05;
  if (t1 != null && t1 < PLAN.dur) { const f1 = F0(t1); if (f >= f1 - 4) k = seg([[f1 - 4, 1], [f1, 0]]); }
  return k;
}

// ---------------- dựng cảnh ----------------
for (const s of PLAN.sets) { if (!used(s)) { console.log(`BUDGET bối cảnh ${s.id}: không shot nào nhìn tới → bỏ`); continue; } SETS[s.kind](s); }
const actors = {}; for (const a of PLAN.actors || []) actors[a.id] = new Actor(a);
const amp = PLAN.amp || [];
function place(p, o) {
  const at = p.attach; if (!at) return false;
  const A = actors[at.actor], where = at.to || 'hand';
  const par = where === 'hand' ? A.hand_r : where === 'hand_l' ? A.hand_l : where === 'head' ? A.headp : A.root;
  par.add(o); o.position.copy(Wa(at.off || (where === 'hand' || where === 'hand_l' ? [0, -.03, 0] : where === 'head' ? [0, -.02, .5] : [0, 0, 0])));
  return true;
}
const PROPS = [], SIGNS = [], FACING = [];
(PLAN.props || []).forEach((p, i) => {
  let o = null;
  if (p.model) { o = model(p.model, p.at || [0, 0, 0], p.rot || 0, p.scale || 1); if (place(p, o)) o.quaternion.copy(blQuat(p.attach.rot || [180, 0, 0])); }
  else if (p.box || p.cyl) { o = p.box ? box(p.box, p.at || [0, 0, 0], matOf(p), p.rot || 0) : cyl(p.cyl[0], p.cyl[1], p.at || [0, 0, 0], matOf(p)); place(p, o); }
  else if (p.icon || p.sign) {
    const hgt = p.size || (p.icon ? .45 : .55); let wid = hgt;
    if (p.sign) { const [a, b] = (PM.signs || {})[p.sign] || [400, 160]; wid = hgt * a / b; }
    const holder = empty(p.at || [0, 0, 0]);
    const ground_ = p.ground ?? !p.attach;
    if (p.sign && p.keep !== false) {                               // bảng chữ: tấm hiển thị riêng (canh vào khung mỗi khung hình)
      const disp = empty(); const c = card(PJ('sign_' + p.sign), wid, hgt, .5, ground_ ? 0 : .5, 0, disp); c.castShadow = false;
      SIGNS.push({p, holder, disp, c});
    } else {
      const c = card(PJ(p.icon ? 'icon_' + p.icon : 'sign_' + p.sign), wid, hgt, .5, ground_ ? 0 : .5, 0, holder); c.castShadow = !!p.shadow;
      if (p.face_cam !== false) FACING.push(holder); else holder.rotation.y = rad(p.rot || 0);
    }
    place(p, holder); o = holder;
  }
  let lamp = null;
  if (p.light) { const L = p.light, b = p.at || [0, 0, 0], off = L.off || [0, 0, .3]; lamp = light(L.kind || 'POINT', b.map((v, k) => v + off[k]), L.w || 40, L.col || [1, .8, .55]); }
  if (o) PROPS.push({p, o, i, base: o.position.clone(), s0: o.scale.x, lamp, I0: lamp ? lamp.intensity : 0});
});
const EMOTES = (PLAN.emotes || []).map((e) => {
  const A = actors[e.actor], hol = empty([e.x ?? .34, -.03, e.z ?? 2.02], A.root), sz = e.size || .34;
  card(PJ('icon_' + e.icon), sz, sz, .5, .5, 0, hol); return {e, hol};
});
// lồng chim hoàng yến (đạo cụ riêng của phim mẫu — vẫn dùng được: "cage")
let CAGE = null;
if (PLAN.cage) {
  const CG = empty(), brass = plain([.78, .58, .26], .3, 1);
  cyl(.2, .05, [0, 0, .025], brass, [0, 0, 0], 16, CG);
  for (let i = 0; i < 14; i++) { const a = i / 14 * Math.PI * 2; cyl(.007, .42, [Math.cos(a) * .19, Math.sin(a) * .19, .26], brass, [0, 0, 0], 6, CG); }
  for (const z of [.2, .47]) { const tr = mesh(new THREE.TorusGeometry(.19, .008, 6, 24), brass, Wa([0, 0, z]), CG); tr.rotation.x = Math.PI / 2; }
  cyl(.05, .06, [0, 0, .5], brass, [0, 0, 0], 16, CG); cyl(.008, .34, [0, 0, .16], plain([.45, .3, .15], .7), [0, 90, 0], 8, CG);
  const BIRD = empty([0, 0, .17], CG), birds = {};
  for (const s_ of ['sit', 'sing', 'faint']) birds[s_] = card(PJ('canary_' + s_), .26, .26, .48, .18, 0, BIRD);
  CAGE = {CG, BIRD, birds, keys: [...PLAN.cage.keys].sort((a, b) => a.t - b.t)};
}
// hiệu ứng: khí / mây / khói (tấm nhiễu trôi), nốt nhạc bay
const FX = [];
function cloudTex(seed) {
  const c = document.createElement('canvas'); c.width = 256; c.height = 128; const g = c.getContext('2d'), im = g.createImageData(256, 128);
  for (let y = 0; y < 128; y++) for (let x = 0; x < 256; x++) {
    const n = noise(x / 40 + seed, y / 40, seed * 3) * .6 + noise(x / 16, y / 16 + seed, 1) * .3, v = clamp((n + .1) * 2.2, 0, 1) * (1 - y / 128) ** .6 * Math.min(1, x / 40, (255 - x) / 40);
    const i = (y * 256 + x) * 4; im.data[i] = im.data[i + 1] = im.data[i + 2] = 255; im.data[i + 3] = v * 255; }
  g.putImageData(im, 0, 0); const t = new THREE.CanvasTexture(c); t.wrapS = THREE.RepeatWrapping; return t;
}
(PLAN.fx || []).forEach((fx, fi) => {
  if (['gas', 'cloud', 'smoke'].includes(fx.kind)) {
    const col = fx.col || (fx.kind === 'gas' ? [.45, .85, .3] : [.85, .85, .88]), [x, y, z] = fx.at, [sx, sy] = fx.size || [4, 8], nl = fx.layers || 6, gh = fx.height || 1.6;
    for (let i = 0; i < nl; i++) {
      const t = cloudTex(fi * 7 + i), m = new THREE.MeshBasicMaterial({map: t, color: new THREE.Color(...col), transparent: true, opacity: fx.density ?? .55, depthWrite: false, side: THREE.DoubleSide});
      const g = new THREE.PlaneGeometry(sx, gh); g.translate(0, gh / 2, 0);
      const o = mesh(g, m, W(x + Math.sin(i) * .3, y + i * sy / nl, z), S, false); o.renderOrder = 2;
      FX.push({fx, o, t, i});
    }
  } else if (fx.kind === 'notes') {
    for (let i = 0; i < (fx.n || 4); i++) { const m = cardMat(PJ('note')).clone(); m.transparent = true; m.alphaTest = .05; m.alphaToCoverage = false;
      const o = new THREE.Mesh(new THREE.PlaneGeometry(.16, .16), m); S.add(o); FX.push({fx, o, i, note: true}); }
  }
});

// ---------------- trời, đèn, camera ----------------
const SKY = {}; const pmrem = new THREE.PMREMGenerator(R);
for (const k of [...new Set(shots.map((s) => s._sky))]) {
  const sk = SKIES[k];
  if (sk.hdri && HAVE.hdri.includes(sk.hdri)) {
    const t = await HL.loadAsync(FILE(ASSETS + '/hdri/' + sk.hdri + '.hdr')); t.mapping = THREE.EquirectangularReflectionMapping;
    SKY[k] = {bg: t, env: pmrem.fromEquirectangular(t).texture};
  } else { const c = sk.bg || [.4, .5, .7]; SKY[k] = {bg: new THREE.Color(c[0], c[1], c[2]), env: null}; }
}
const SUN = new THREE.DirectionalLight(0xffffff, 0); SUN.castShadow = true; SUN.shadow.mapSize.set(2048, 2048);
Object.assign(SUN.shadow.camera, {left: -14, right: 14, top: 14, bottom: -14, near: 1, far: 120}); SUN.shadow.bias = -.0004; SUN.shadow.normalBias = .02;
S.add(SUN, SUN.target);
const FILL = new THREE.PointLight(0xffdbb3, 0, 0, 2); CAM.add(FILL); FILL.position.set(0, .9, .3);
const ELEV = {day: 48, overcast: 60, dusk: 11, night: 35, indoor: 45};

// mờ hậu cảnh (DOF) + khử răng cưa MSAA
const RT = new THREE.WebGLRenderTarget(RW, RH, {samples: 4, type: THREE.HalfFloatType});
const COMP = new EffectComposer(R, RT); COMP.setPixelRatio(1); COMP.setSize(RW, RH);
COMP.addPass(new RenderPass(S, CAM));
const BOKEH = new BokehPass(S, CAM, {focus: 3, aperture: .002, maxblur: .006}); BOKEH.enabled = PLAN.dof !== false; COMP.addPass(BOKEH);
COMP.addPass(new OutputPass());

// ---------------- bảng chữ luôn đọc đủ ----------------
// Mỗi khung: chiếu bảng lên màn hình; tràn mép / lọt vùng phụ đề → dời vào và thu vừa vùng an toàn; nhỏ quá ở cảnh rộng → phóng tới cỡ đọc
// được; tia từ camera tới bảng vướng vật → kéo bảng lại gần camera (cỡ trên màn hình giữ nguyên). Chỉ áp khi bảng thuộc bối cảnh shot đang
// quay. Plan tắt riêng từng bảng bằng "keep": false.
const SAFE = {x: .05, top: .06, bottom: .64, min_h: .05, ...(PLAN.sign_safe || {})};
const RAY = new THREE.Raycaster(); const OWN = new Set();
for (const s of SIGNS) s.disp.traverse((o) => OWN.add(o));
const visibleChain = (o) => { for (let x = o; x; x = x.parent) if (!x.visible) return false; return true; };
// Vật nặng (cây, vách đá… hàng trăm nghìn tam giác) dò bằng hộp bao (tĩnh, tính 1 lần) — dò từng tam giác làm 1 khung mất vài giây.
let OCC = null; const HEAVY_TRI = 4000, _hit = new V3(), _box = new THREE.Box3();
function occluders() {
  OCC = [];
  S.traverse((o) => {
    if (!o.isMesh || OWN.has(o) || o.material === BLOB || o.material?.transparent && o.material.opacity < .3) return;
    const g = o.geometry, n = (g.index ? g.index.count : g.attributes.position.count) / 3;
    if (n > HEAVY_TRI && !g.boundingBox) g.computeBoundingBox();
    OCC.push({o, heavy: n > HEAVY_TRI});
  });
}
function blocked(from, to) {
  if (!OCC) occluders();
  const dir = to.clone().sub(from), L = dir.length(); dir.normalize(); RAY.set(from, dir); RAY.far = L;
  let best = null;
  for (const {o, heavy} of OCC) {
    if (!visibleChain(o)) continue;
    if (heavy) { const box = _box.copy(o.geometry.boundingBox).applyMatrix4(o.matrixWorld); if (box.isEmpty() || box.containsPoint(from)) continue; if (RAY.ray.intersectBox(box, _hit)) { const d = _hit.distanceTo(from); if (d <= L && (best === null || d < best)) best = d; } continue; }
    const h = RAY.intersectObject(o, false)[0]; if (h && (best === null || h.distance < best)) best = h.distance;
  }
  return best;
}
const STATS = SIGNS.map(() => [0, 0, 0]);
function fitSign(si, sh) {
  const {holder, disp, c, p} = SIGNS[si];
  holder.updateWorldMatrix(true, false);
  const Hw = holder.getWorldPosition(new V3()); let ws = 1; for (let x = holder; x; x = x.parent) ws *= x.scale.x;   // (getWorldScale trả 1 khi cỡ = 0)
  disp.position.copy(Hw); disp.scale.setScalar(ws); disp.quaternion.identity();
  if (p.face_cam !== false) faceCam(disp); else disp.rotation.y = rad(p.rot || 0);
  disp.visible = ws > 1e-3; if (!disp.visible) return;
  SIGNS[si].home ??= setAt(P(Hw).toArray());
  if (!SIGNS[si].home || SIGNS[si].home.id !== sh._set) return;
  disp.updateMatrixWorld(true);
  const vs = []; const pa = c.geometry.attributes.position;
  for (let i = 0; i < pa.count; i++) vs.push(new V3().fromBufferAttribute(pa, i).applyMatrix4(c.matrixWorld));
  const Mi = CAM.matrixWorldInverse, cs = vs.map((v) => v.clone().applyMatrix4(Mi));
  if (Math.min(...cs.map((q) => -q.z)) < .15) return;
  const ty = Math.tan(rad(CAM.fov) / 2), tx = ty * CAM.aspect;
  const us = cs.map((q) => .5 + q.x / (-q.z * 2 * tx)), vv = cs.map((q) => .5 - q.y / (-q.z * 2 * ty));
  const u0 = Math.min(...us), u1 = Math.max(...us), v0 = Math.min(...vv), v1 = Math.max(...vv);
  STATS[si][2]++;
  const Cw = vs.reduce((a, b) => a.add(b), new V3()).divideScalar(vs.length), d = -Cw.clone().applyMatrix4(Mi).z;
  const Wd = u1 - u0, Hd = v1 - v0;
  let k = Math.max(1, SAFE.min_h / Math.max(Hd, 1e-6)); k = Math.min(k, (1 - 2 * SAFE.x) / Math.max(Wd, 1e-6), (SAFE.bottom - SAFE.top) / Math.max(Hd, 1e-6));
  const uc = (u0 + u1) / 2, vc = (v0 + v1) / 2, w2 = Wd * k / 2, h2 = Hd * k / 2;
  const uc2 = clamp(uc, SAFE.x + w2, 1 - SAFE.x - w2), vc2 = clamp(vc, SAFE.top + h2, SAFE.bottom - h2);
  const moved = Math.abs(k - 1) > 1e-3 || Math.abs(uc2 - uc) > 1e-4 || Math.abs(vc2 - vc) > 1e-4;
  const at = (u, v, dd) => new V3((u - .5) * 2 * tx * dd, (.5 - v) * 2 * ty * dd, -dd).applyMatrix4(CAM.matrixWorld);
  let d2 = d; const C0 = CAM.position.clone(), floor_ = Math.max(.8, d * .35);
  for (let it = 0; it < 3; it++) {                                   // vật che → kéo bảng về phía camera
    const hits = [];
    for (const a of [.03, .25, .5, .75, .97]) for (const b of [.1, .5, .9]) {
      const u = uc2 + (u0 + (u1 - u0) * a - uc) * k, v = vc2 + (v0 + (v1 - v0) * b - vc) * k, Pt = at(u, v, d2), L = Pt.distanceTo(C0), h = blocked(C0, Pt);
      if (h != null && h < L - .03) hits.push(h / L);
    }
    if (!hits.length) break;
    d2 = Math.max(floor_, d2 * Math.min(...hits) * .9); if (d2 <= floor_ + 1e-6) break;
  }
  if (d2 < d - 1e-3) STATS[si][1]++;
  if (moved) STATS[si][0]++;
  if (!moved && d2 >= d - 1e-3) return;
  const r = k * d2 / d, Cn = at(uc2, vc2, d2);
  disp.position.copy(Cn.add(Hw.clone().sub(Cw).multiplyScalar(r))); disp.scale.setScalar(ws * r);
  if (p.face_cam !== false) faceCam(disp);                           // quay lại về camera từ chỗ mới (không thì bảng bị nghiêng)
}

// ---------------- mỗi khung ----------------
const ease = (u) => u * u * (3 - 2 * u);
let curShot = null;
function update(f) {
  const t = f / FPS, s = shotAt(t), u = ease(clamp((t - s.t0) / Math.max(1e-3, s.t1 - s.t0), 0, 1));
  const cp = new V3(...s.cam).lerp(new V3(...s.cam_to), u), lk = new V3(...s.look).lerp(new V3(...s.look_to), u);
  CAM.position.copy(W(cp.x, cp.y, cp.z)); CAM.fov = 2 * Math.atan(18 / s.lens) * 180 / Math.PI; CAM.updateProjectionMatrix();
  CAM.lookAt(W(lk.x, lk.y, lk.z)); CAM.updateMatrixWorld(true);
  for (const A of Object.values(actors)) A.update(f, amp);
  const fo = s.focus;
  const fp = typeof fo === 'string' && actors[fo] ? (() => { const q = actorState(fo, t).pos; return W(q.x, q.y, q.z + 1.3); })() : Array.isArray(fo) ? Wa(fo) : W(lk.x, lk.y, lk.z);
  BOKEH.uniforms.focus.value = Math.max(.3, fp.distanceTo(CAM.position));
  BOKEH.uniforms.aperture.value = (PLAN.dof_k ?? .0045) / (s.fstop || 2.8);
  if (s !== curShot) {                                               // trời / đèn đổi theo shot
    curShot = s; const sk = SKY[s._sky];
    for (const L of LAMPS) L.visible = (L.userData.home ??= setAt(L.userData.at)?.id ?? null) === s._set;   // chỉ bật đèn của bối cảnh đang quay
    S.background = sk.bg; S.environment = sk.env; S.backgroundIntensity = s.world; S.environmentIntensity = s.world;
    SUN.intensity = s.sun * .9 * LK; SUN.color.setRGB(...s.sun_col.slice(0, 3)); SUN.visible = s.sun > 0;
    FILL.intensity = s.fill * .1 * LK; FILL.visible = s.fill > 0;
    for (const m of CARDS) m.color.setRGB(...s.tint.slice(0, 3));
    const el = rad(ELEV[s._sky] ?? 45), az = rad(s.sun_az ?? PLAN.sun_az ?? 150), a = Math.PI / 2 - el;
    s._sunDir = W(-Math.sin(az) * Math.sin(a), Math.cos(az) * Math.sin(a), -Math.cos(a));
  }
  const lw = W(lk.x, lk.y, lk.z); SUN.target.position.copy(lw); SUN.position.copy(lw.clone().sub(s._sunDir.clone().multiplyScalar(60)));
  for (const o of FACING) faceCam(o);
  for (const {p, o, i, base, s0, lamp, I0} of PROPS) {
    if (p.show) { const k = popK(f, p.show[0], p.show.length > 1 ? p.show[1] : null); o.scale.setScalar(s0 * k);
      if (lamp) { lamp.intensity = I0 * Math.min(1, k); } }           // đèn kèm vật tắt theo vật
    if (p.bob) o.position.copy(base).add(new V3(0, Math.sin(t * 3 + i) * p.bob, 0));
    if (p.spin) o.rotation.y = rad(p.spin * t);
  }
  for (const {e, hol} of EMOTES) { hol.scale.setScalar(popK(f, e.t0, e.t1 ?? e.t0 + 1.6)); }
  if (CAGE) {
    let k = CAGE.keys[0]; for (const kk of CAGE.keys) if (kk.t <= t) k = kk;
    let pos;
    if (k.attach) { const st = actorState(k.attach.actor, t), off = k.attach.off || [.42, -.05, .55]; pos = new V3(st.pos.x + off[0], st.pos.y + off[1], st.pos.z + off[2]);
      if (st.moving || st.run || st.walk) pos.z += Math.abs(Math.sin(t * (st.run ? 11 : 7))) * .05; }
    else pos = new V3(...k.at);
    CAGE.CG.position.copy(W(pos.x, pos.y, pos.z));
    let state = k.state || 'sit'; if (state === 'sit' && k.sing_t) state = Math.floor(t * 6) % 2 ? 'sing' : 'sit';
    const fall = k.fall; let ang = 0;
    if (fall != null) { const uu = clamp((t - fall) / .5, 0, 1); ang = -78 * uu * uu; if (t >= fall) state = 'faint'; }
    CAGE.BIRD.position.y = .17 - .12 * (fall != null ? clamp((t - fall) / .4, 0, 1) : 0); faceCam(CAGE.BIRD);
    for (const [s_, o] of Object.entries(CAGE.birds)) { o.visible = s_ === state; o.rotation.z = rad(ang); }
  }
  for (const x of FX) {
    const fx = x.fx;
    if (x.note) { const t0 = fx.t0 + x.i * .45, on = fx.t0 <= t && t <= fx.t1 && t >= t0, uu = on ? ((t - t0) % 1.8) / 1.8 : -1, [nx, ny, nz] = fx.at;
      x.o.position.copy(W(nx + Math.sin(uu * 6 + x.i) * .08 + x.i * .05, ny, nz + Math.max(0, uu) * .55)); x.o.material.opacity = uu >= 0 ? Math.sin(uu * Math.PI) : 0; faceCam(x.o); }
    else { x.t.offset.x = t * .05 + x.i * .13; const sh_ = fx.show; x.o.scale.setScalar(sh_ ? Math.max(1e-3, popK(f, sh_[0], sh_.length > 1 ? sh_[1] : null)) : 1); }
  }
  S.updateMatrixWorld(true);
  const _t = performance.now(); SIGNS.forEach((_, i) => fitSign(i, s)); PROF.fit += performance.now() - _t;
}
await Promise.all(MODEL_JOBS); await Promise.all(pending);
const PROF = {update: 0, fit: 0, render: 0, encode: 0, n: 0}; window.prof = () => PROF;
window.renderAt = (f) => {
  const a = performance.now(); update(f); const b = performance.now(); COMP.render(); R.getContext().finish(); const c = performance.now();
  const u = R.domElement.toDataURL('image/jpeg', .92); const d = performance.now();
  PROF.update += b - a; PROF.render += c - b; PROF.encode += d - c; PROF.n++; return u;
};
// nén thẳng H.264 trong trình duyệt (WebCodecs, ưu tiên phần cứng) — nhanh hơn xuất JPEG từng khung nhiều lần
let ENC = null, CHUNKS = [];
window.encStart = async () => {
  if (!('VideoEncoder' in window)) return false;
  const cfg = {codec: 'avc1.640033', width: RW, height: RH, bitrate: PLAN.bitrate || 24e6, framerate: FPS, avc: {format: 'annexb'}, latencyMode: 'quality'};
  for (const hw of ['prefer-hardware', 'no-preference']) {
    const ok = await VideoEncoder.isConfigSupported({...cfg, hardwareAcceleration: hw}).then((r) => r.supported).catch(() => false);
    if (!ok) continue;
    ENC = new VideoEncoder({output: (c) => { const b = new Uint8Array(c.byteLength); c.copyTo(b); CHUNKS.push(b); }, error: (e) => { window.encErr = e.message; }});
    ENC.configure({...cfg, hardwareAcceleration: hw}); return hw;
  }
  return false;
};
const take = () => {
  let n = 0; for (const c of CHUNKS) n += c.length; const out = new Uint8Array(n); let o = 0; for (const c of CHUNKS) { out.set(c, o); o += c.length; } CHUNKS = [];
  let s = ''; for (let i = 0; i < out.length; i += 0x8000) s += String.fromCharCode.apply(null, out.subarray(i, i + 0x8000)); return btoa(s);
};
window.encFrame = async (f) => {
  const a = performance.now(); update(f); const b = performance.now(); COMP.render();
  const vf = new VideoFrame(R.domElement, {timestamp: Math.round(f * 1e6 / FPS), duration: Math.round(1e6 / FPS)}); const c = performance.now();
  ENC.encode(vf, {keyFrame: f % (FPS * 2) === 0}); vf.close();
  while (ENC.encodeQueueSize > 4) await new Promise((r) => setTimeout(r, 2));
  PROF.update += b - a; PROF.render += c - b; PROF.encode += performance.now() - c; PROF.n++;
  if (window.encErr) throw new Error('VideoEncoder: ' + window.encErr);
  return take();
};
window.encEnd = async () => { await ENC.flush(); ENC.close(); return take(); };
window.signStats = () => SIGNS.map((s, i) => `SIGNFIT ${s.p.sign}: ${STATS[i][2]} khung hiện, ${STATS[i][0]} khung dời/thu vào vùng an toàn, ${STATS[i][1]} khung kéo ra trước vật che`);
R.compile(S, CAM);
window.ready = true;
} catch (e) { console.log('Error: ' + e.message + '\n' + e.stack); window.fail = String(e && e.message || e); }
