import { rongMay } from "../kit/khung";
import * as THREE from "three";
import { EffectComposer } from "three/examples/jsm/postprocessing/EffectComposer.js";
import { RenderPass } from "three/examples/jsm/postprocessing/RenderPass.js";
import { GTAOPass } from "three/examples/jsm/postprocessing/GTAOPass.js";
import { UnrealBloomPass } from "three/examples/jsm/postprocessing/UnrealBloomPass.js";
import { OutputPass } from "three/examples/jsm/postprocessing/OutputPass.js";
import { mergeGeometries } from "three/examples/jsm/utils/BufferGeometryUtils.js";

// ===== MÁY DỰNG KHU ĐẤT 3D theo dữ liệu (site.json + plan.json) — không phụ thuộc dự án nào =====
// Toạ độ: mét cục bộ x = Đông, y = Bắc (dữ liệu) → three: (x, cao, -y).
export type P2 = [number, number];
export type Cam3 = { x: number; y: number; h: number; d: number; pitch: number; bearing: number; fov?: number };
export type Tower = { id: string; c: P2; b: number; floors: number; sx: number; flip: boolean; base: P2[];
  foot?: P2[]; body?: P2[]; bal?: number[][]; // hình riêng của toà (không có thì dùng mặt bằng chung plan.json)
  style?: "glass"; sky?: number; podium?: number; sign?: string; signSide?: number; // kính bo góc · tầng vườn treo · số tầng đế · chữ trên đỉnh
  near?: boolean;                                // toà của dự án bên cạnh: tự mọc cùng cảnh quan
};
export type Bridge = { a: number; b: number; f: number };
export type Site = {
  center: P2; plates: { file: string; x0: number; y0: number; x1: number; y1: number; layer: string }[];
  water: P2[][]; roads: { c: string; w: number; n: string; p: P2[] }[]; buildings: { p: P2[]; f: number }[]; trees: number[][];
  lots: { id: string; pts: P2[] }[]; towers: Tower[]; areas: { k: string; pts: P2[] }[]; drives: { w: number; p: P2[] }[]; zone: P2[];
  chu_dat?: { chu: string; o: P2; co: number; huong: number }[]; lead?: P2[]; wall?: [V3, V3]; bridges?: Bridge[]; marina?: { c: P2; b: number }; flow?: P2[]; flashSize?: number;
};
export type Plan = {
  footprint: P2[]; body: P2[]; size: P2; walls: { o: P2[]; h: P2[][] }[]; wood: { o: P2[]; h: P2[][] }[];
  units: { id: string; name: string; area: number; pts: P2[] }[]; core: P2[][]; balconies: number[][]; furniture: (string | number)[][];
};
/** diện mạo cảnh (bộ màu): trời 3 buổi, nước, sắc bản đồ, lá, tường. Không truyền = đúng clip Palm Heights */
export type V3 = [number, number, number];
export type Look = { sky: { d: [string, string, string]; e: [string, string, string]; n: [string, string, string] }; sun: [string, string, string]; hemi: [string, string, string]; waterMap: [V3, V3]; waterDeep: [V3, V3]; map: V3; leaf: V3; eve?: number };
export const LOOK0: Look = {
  sky: { d: ["#2f79c9", "#cfe6f6", "#fff2d8"], e: ["#4a3f86", "#ff8c48", "#ff8a3c"], n: ["#050a1c", "#1a2850", "#20305c"] }, sun: ["#fff1dc", "#ffa050", "#7f9be0"], hemi: ["#cfe3ff", "#e0b0a0", "#2b3f7a"],
  waterMap: [[0.012, 0.145, 0.15], [0.02, 0.21, 0.2]], waterDeep: [[0.02, 0.19, 0.22], [0.03, 0.25, 0.27]], map: [0.8, 1, 1.12], leaf: [1, 1, 1],
};
export type Theme = { main: string; hi: string; look?: Look };
/** thứ tự = số truyền vào SiteState.rise / cutMode / unitMode */
// chỉ khối lớn (NB khối mỗi tháp), chồi lên hoặc hiện dần — KHÔNG xếp từng tầng rời (người dùng chê rối, 2026-12-23)
export const RISE = ["lap_khoi", "troi_len", "khoi_long", "vach_sang", "ghep_hai_ben", "gom_khoi", "khoi_trang", "hien_dan"] as const;
const NB = 5;
export const CUTS = ["nhac_len", "truot_ngang", "mo_nap", "boc_tung_khoi"] as const;
export const UNITS = ["vien_vang", "vien_chay", "khoi_kinh"] as const;
export type SiteState = {
  t: number; cam: Cam3; w: number; h: number;
  k3: number;            // 0 = bản đồ vệ tinh, 1 = cảnh 3D
  ctx: number;           // nhà + cây quanh khu mọc lên 0..1
  grow: number[];        // từng toà: tiến độ dựng 0..floors+6 (mỗi tầng rơi êm trong 5 nhịp, tầng i yên chỗ khi grow = i+5)
  tod: number;           // 0 ngày · 0.5 hoàng hôn · 1 đêm
  cut?: { tower: number; floor: number; lift: number };  // nhấc các tầng trên lên (lift 0..1)
  unit?: { ids: string[]; k: number; p?: number };                     // căn được chọn, k = 0..1
  band?: { tower: number; f0: number; f1: number; k: number }[]; // tô sáng một khối tầng
  zone?: number; zoneFade?: number; lot?: number; lotFade?: number; flash?: number;
  sparks?: number;       // 0..1 tia sáng chạy viền rồi hút về lô
  bridge?: number[];     // từng cầu nối: 0..1 vươn từ hai tháp ra gặp nhau ở giữa
  flow?: number; flowFade?: number; // dòng sáng chạy dọc sông
  rise?: number; cutMode?: number; unitMode?: number; // kiểu mọc nhà / mở tầng / làm nổi căn
  curtain?: number; curtainFade?: number; // rèm sáng dựng quanh ranh lô
  lead?: number; leadFade?: number;       // đường vàng chạy về dự án (site.lead)
  clouds?: number; fogD?: number; cloudGap?: number; groundText?: { i: number; k: number }[]; dim?: number;
};
export const FH = 3.25;    // cao tầng
const FOV = 30;
const V = (x: number, y: number, h = 0) => new THREE.Vector3(x, h, -y);
const rad = (d: number) => (d * Math.PI) / 180;
const sm = (a: number, b: number, x: number) => { const u = Math.min(1, Math.max(0, (x - a) / (b - a))); return u * u * (3 - 2 * u); };
const mulberry = (a: number) => () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };

export const applyCam3 = (cam: THREE.PerspectiveCamera, s: Cam3, w: number, h: number) => {
  const b = rad(s.bearing), p = rad(s.pitch);
  const fwd = new THREE.Vector3(Math.sin(b), 0, -Math.cos(b));
  const tg = V(s.x, s.y, s.h);
  cam.position.copy(tg).addScaledVector(fwd, -s.d * Math.sin(p)).add(new THREE.Vector3(0, s.d * Math.cos(p), 0));
  cam.up.copy(s.pitch > 60 ? new THREE.Vector3(0, 1, 0) : fwd);
  cam.fov = s.fov ?? FOV; cam.aspect = w / h; cam.near = Math.max(1, s.d * 0.03); cam.far = s.d * 12 + 14000;
  cam.lookAt(tg); cam.updateProjectionMatrix(); cam.updateMatrixWorld(true);
};
/** chiếu điểm thật (mét, cao h) → điểm ảnh, dùng cho thẻ chữ 2D */
export const projector3 = (s: Cam3, w = 1080, h = 1920) => {
  const cam = new THREE.PerspectiveCamera(); applyCam3(cam, s, w, h); const v = new THREE.Vector3();
  return (x: number, y: number, z = 0): P2 | null => {
    v.set(x, z, -y).applyMatrix4(cam.matrixWorldInverse); if (v.z > -cam.near) return null;
    v.applyMatrix4(cam.projectionMatrix); return [((v.x + 1) / 2) * w, ((1 - v.y) / 2) * h];
  };
};
/** điểm trong toạ độ mặt bằng của một toà → mét thật */
export const towerPt = (t: Tower, p: P2): P2 => {
  const b = rad(t.b), ux = Math.sin(b), uy = Math.cos(b); const s = t.flip ? -1 : 1; const x = p[0] * t.sx * s, y = p[1] * s;
  return [t.c[0] + x * ux - y * uy, t.c[1] + x * uy + y * ux];
};

const shapeOf = (o: P2[], h: P2[][] = []) => {
  const s = new THREE.Shape(o.map((p) => new THREE.Vector2(p[0], p[1])));
  s.holes = h.map((r) => new THREE.Path(r.map((p) => new THREE.Vector2(p[0], p[1])))); return s;
};
const flat = (o: P2[], y: number, h: P2[][] = []) => { const g = new THREE.ShapeGeometry(shapeOf(o, h)); g.rotateX(-Math.PI / 2); g.translate(0, y, 0); return g; };
const extr = (o: P2[], y: number, d: number, h: P2[][] = []) => { const g = new THREE.ExtrudeGeometry(shapeOf(o, h), { depth: d, bevelEnabled: false }); g.rotateX(-Math.PI / 2); g.translate(0, y, 0); return g; };
const boxG = (x0: number, y0: number, x1: number, y1: number, z0: number, z1: number) => { const g = new THREE.BoxGeometry(Math.abs(x1 - x0), z1 - z0, Math.abs(y1 - y0)); g.translate((x0 + x1) / 2, (z0 + z1) / 2, -(y0 + y1) / 2); return g; };
const signed = (p: P2[]) => p.reduce((s, q, i) => { const n = p[(i + 1) % p.length]; return s + q[0] * n[1] - n[0] * q[1]; }, 0) / 2;
const ccw = (p: P2[]) => (signed(p) > 0 ? p : [...p].reverse());
const grown = (p: P2[], d: number): P2[] => {
  const q = ccw(p), n = q.length;
  return q.map((c, i) => {
    const a = q[(i + n - 1) % n], b = q[(i + 1) % n]; const l1 = Math.hypot(c[0] - a[0], c[1] - a[1]) || 1, l2 = Math.hypot(b[0] - c[0], b[1] - c[1]) || 1;
    const n1 = [(c[1] - a[1]) / l1, -(c[0] - a[0]) / l1], n2 = [(b[1] - c[1]) / l2, -(b[0] - c[0]) / l2]; const k = Math.max(0.35, 1 + n1[0] * n2[0] + n1[1] * n2[1]);
    return [c[0] + ((n1[0] + n2[0]) / k) * d, c[1] + ((n1[1] + n2[1]) / k) * d] as P2;
  });
};
const hull = (p: P2[]): P2[] => { const q = [...p].sort((a, b) => a[0] - b[0] || a[1] - b[1]); const c = (o: P2, a: P2, b: P2) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]); const half = (l: P2[]) => { const h: P2[] = []; for (const x of l) { while (h.length > 1 && c(h[h.length - 2], h[h.length - 1], x) <= 0.01) h.pop(); h.push(x); } h.pop(); return h; }; return [...half(q), ...half(q.reverse())]; };
const hullDist = (h: P2[], m: P2) => Math.min(...h.map((a, i) => { const b = h[(i + 1) % h.length], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return Math.abs((b[0] - a[0]) * (a[1] - m[1]) - (a[0] - m[0]) * (b[1] - a[1])) / l; }));
/** bụi cây nhỏ: khối cầu méo, không tròn đều */
const leafy = (r: number, k: number) => { const g = new THREE.IcosahedronGeometry(r, 1), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i) / r, y = p.getY(i) / r, z = p.getZ(i) / r, n = 1 + 0.3 * Math.sin(x * 4.1 + k) * Math.sin(y * 3.7 + k * 1.7) + 0.22 * Math.sin(z * 6.3 + k * 2.3); p.setXYZ(i, x * n * r, y * n * r, z * n * r); } g.computeVertexNormals(); return g; };
/** rải điểm đều theo vòng kín */
const along = (p: P2[], step: number): { p: P2; a: number }[] => { const o: { p: P2; a: number }[] = []; let r = 0; p.forEach((a, i) => { const b = p[(i + 1) % p.length], l = Math.hypot(b[0] - a[0], b[1] - a[1]); while (r < l) { o.push({ p: [a[0] + ((b[0] - a[0]) * r) / l, a[1] + ((b[1] - a[1]) * r) / l], a: Math.atan2(b[1] - a[1], b[0] - a[0]) }); r += step; } r -= l; }); return o; };
const attr = (g: THREE.BufferGeometry, name: string, v: number) => { g.setAttribute(name, new THREE.BufferAttribute(new Float32Array(g.attributes.position.count).fill(v), 1)); return g; };
const paint = (g0: THREE.BufferGeometry, c: string) => {
  const g = g0.index ? g0.toNonIndexed() : g0; const k = new THREE.Color(c); const n = g.attributes.position.count, a = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) { a[i * 3] = k.r; a[i * 3 + 1] = k.g; a[i * 3 + 2] = k.b; }
  g.setAttribute("color", new THREE.BufferAttribute(a, 3)); g.deleteAttribute("uv"); return g;
};
/** dải đường: u = mét dọc, v = -1..1 ngang */
const ribbon = (p: P2[], w: number, y: number, closed = false) => {
  const q = closed ? [...p, p[0]] : p; const pos: number[] = [], uv: number[] = [], nor: number[] = [], ix: number[] = []; let s = 0;
  for (let i = 0; i < q.length; i++) {
    const a = i ? q[i - 1] : closed ? q[q.length - 2] : null, b = i < q.length - 1 ? q[i + 1] : closed ? q[1] : null, c = q[i];
    const d1 = a ? [c[0] - a[0], c[1] - a[1]] : [b![0] - c[0], b![1] - c[1]], d2 = b ? [b[0] - c[0], b[1] - c[1]] : d1;
    const l1 = Math.hypot(d1[0], d1[1]) || 1, l2 = Math.hypot(d2[0], d2[1]) || 1; let nx = -(d1[1] / l1 + d2[1] / l2), ny = d1[0] / l1 + d2[0] / l2; const l = Math.hypot(nx, ny) || 1; nx /= l; ny /= l;
    const m = Math.min(1.8, 1 / Math.max(0.3, (nx * -d2[1] + ny * d2[0]) / l2)); if (i) s += l1;
    for (const k of [-1, 1]) { pos.push(c[0] + nx * m * (w / 2) * k, y, -(c[1] + ny * m * (w / 2) * k)); uv.push(s, k); nor.push(0, 1, 0); }
    if (i) { const o = i * 2; ix.push(o - 2, o, o - 1, o - 1, o, o + 1); }
  }
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2)); g.setAttribute("normal", new THREE.Float32BufferAttribute(nor, 3)); g.setIndex(ix); return g;
};

const NOISE = `
float h21(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float s=0.,a=.5;for(int i=0;i<5;i++){s+=a*vn(p);p=p*2.03+17.;a*=.5;}return s;}
`;
const SKY = `
uniform vec3 uWm0,uWm1,uWd0,uWd1,uMapT,uLeaf,uWa,uWb;uniform vec3 uZen;uniform vec3 uHor;uniform vec3 uSunC;uniform vec3 uSunD;uniform float uNight;
vec3 skyc(vec3 d){float y=clamp(d.y,0.,1.);vec3 c=mix(uHor,uZen,pow(y,.8));float s=max(dot(normalize(d),uSunD),0.);c+=uSunC*(pow(s,6.)*.22*smoothstep(.0,.2,d.y)+pow(s,90.)*.5)*(1.-uNight*.8);return c;}
`;

type U = Record<string, { value: any }>;
export class SiteEngine {
  fades: { o: THREE.Mesh; p: THREE.Mesh; u: U }[] = [];
  r: THREE.WebGLRenderer; sc = new THREE.Scene(); cam = new THREE.PerspectiveCamera(); comp: EffectComposer; ao: GTAOPass; bloom: UnrealBloomPass;
  sun = new THREE.DirectionalLight("#fff", 3); hemi = new THREE.HemisphereLight("#cfe3ff", "#5a6b50", 1);
  U: U = {
    uZen: { value: new THREE.Color() }, uHor: { value: new THREE.Color() }, uSunC: { value: new THREE.Color() }, uSunD: { value: new THREE.Vector3(0, 1, 0) }, uNight: { value: 0 },
    uT: { value: 0 }, uK3: { value: 0 }, uCtx: { value: 0 }, uDim: { value: 1 }, uLit: { value: 0 }, uEve: { value: 0 }, uEvK: { value: 0 },
    uWm0: { value: new THREE.Vector3() }, uWm1: { value: new THREE.Vector3() }, uWd0: { value: new THREE.Vector3() }, uWd1: { value: new THREE.Vector3() }, uMapT: { value: new THREE.Vector3() }, uLeaf: { value: new THREE.Vector3() }, uWa: { value: new THREE.Vector3(0.86, 0.87, 0.88) }, uWb: { value: new THREE.Vector3(0.74, 0.6, 0.44) },
  };
  look: Look = LOOK0;
  /** đổi bộ màu (gọi được giữa chừng: bảng mẫu dùng một máy cho nhiều bộ màu) */
  setLook(k: Look = LOOK0, main = this.theme.main, hi = this.theme.hi) {
    this.look = k; const U = this.U; U.uWm0.value.set(...k.waterMap[0]); U.uWm1.value.set(...k.waterMap[1]); U.uWd0.value.set(...k.waterDeep[0]); U.uWd1.value.set(...k.waterDeep[1]); U.uMapT.value.set(...k.map); U.uLeaf.value.set(...k.leaf); U.uEvK.value = k.eve ?? 0;
    this.cMain.set(main); this.cHi.set(hi);
  }
  cMain = new THREE.Color(); cHi = new THREE.Color();
  tw: { g: THREE.Group; u: U; sign?: THREE.Mesh }[] = []; br: { g: THREE.Mesh; u: U; b: Bridge; mid: [number, number, number] }[] = []; boats: THREE.Group[] = []; flowM?: THREE.Mesh; flowCum: number[] = []; plan!: THREE.Group; planU: U = {}; unitM: { id: string; fill: THREE.Mesh; line: THREE.Mesh; box: THREE.Mesh; run: THREE.Mesh }[] = [];
  cars!: THREE.InstancedMesh; carPath: { p: P2[]; cum: number[]; off: number; v: number; dir: number; w: number }[] = [];
  zone!: THREE.Mesh; zoneL!: THREE.Mesh; lotL!: THREE.Mesh; lotF!: THREE.Mesh; ring!: THREE.Mesh; curt!: THREE.Mesh; leadM?: THREE.Mesh; spark!: THREE.Points; clouds!: THREE.InstancedMesh; lamps!: THREE.InstancedMesh; vector = new THREE.Group(); sky!: THREE.Mesh; texts: THREE.Mesh[] = []; paths: P2[][] = [];

  constructor(canvas: HTMLCanvasElement, public site: Site, public pl: Plan, tex: THREE.Texture[], public theme: Theme, texts: { text: string; at: P2; size: number; bearing: number; color?: string; map?: boolean }[] = [], w = 1080, h = 1920) {
    const r = (this.r = new THREE.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true, powerPreference: "high-performance" })); r.debug.onShaderError = (gl, _p, v, f) => { throw new Error("shader hỏng: " + (gl.getShaderInfoLog(v) || "") + (gl.getShaderInfoLog(f) || "")); };
    r.setPixelRatio(1); r.setSize(w, h, false); r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFSoftShadowMap; r.toneMapping = THREE.ACESFilmicToneMapping;
    const rt = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, samples: 4 }); rt.depthTexture = new THREE.DepthTexture(w, h, THREE.UnsignedIntType);
    this.comp = new EffectComposer(r, rt); this.comp.addPass(new RenderPass(this.sc, this.cam));
    this.ao = new GTAOPass(this.sc, this.cam, w, h); this.ao.updateGtaoMaterial({ radius: 5, distanceExponent: 1.4, thickness: 6, scale: 1.15, samples: 12 } as any); this.ao.updatePdMaterial({ radius: 6, samples: 12 } as any);
    this.ao.setGBuffer(this.comp.renderTarget2.depthTexture!, undefined as any); this.comp.addPass(this.ao); this.bloom = new UnrealBloomPass(new THREE.Vector2(w / 2, h / 2), 0.25, 0.6, 0.9); this.comp.addPass(this.bloom); this.comp.addPass(new OutputPass());
    const s = this.sun; s.castShadow = true; s.shadow.mapSize.set(4096, 4096); s.shadow.bias = -0.0006; s.shadow.normalBias = 0.6; this.sc.add(s, s.target, this.hemi, this.vector);
    this.sc.fog = new THREE.Fog("#cfe0f0", 1000, 6000); this.setLook(theme.look); if (site.wall) { this.U.uWa.value.set(...site.wall[0]); this.U.uWb.value.set(...site.wall[1]); }
    this.buildGround(tex); this.buildSky(); this.buildWater(); this.buildRoads(); this.buildLot(); this.buildContext(); this.buildTrees();
    site.towers.forEach((t) => this.buildTower(t)); this.buildBridges(); this.buildMarina(); this.buildPlan(); this.buildCars(); this.buildFx(); this.buildTexts(texts);
  }
  std(o: THREE.MeshStandardMaterialParameters, vert = "", frag = "", extra: U = {}, head = "", key = "") {
    const m = new THREE.MeshStandardMaterial(o); m.onBeforeCompile = (sh) => {
      Object.assign(sh.uniforms, this.U, extra);
      sh.vertexShader = sh.vertexShader.replace("#include <common>", `#include <common>\n${head}`).replace("#include <begin_vertex>", `#include <begin_vertex>\n${vert}`);
      sh.fragmentShader = sh.fragmentShader.replace("#include <common>", `#include <common>\n${NOISE}${SKY}uniform float uT,uK3,uCtx,uLit,uEve;\n${head.replace(/attribute[^;]+;/g, "")}`).replace("#include <roughnessmap_fragment>", `#include <roughnessmap_fragment>\n${frag}`);
    }; m.customProgramCacheKey = () => key + vert.length + "_" + frag.length + head.length; return m;
  }
  depth(vert: string, head: string, extra: U, disc = "") {
    const m = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }); m.onBeforeCompile = (sh) => {
      Object.assign(sh.uniforms, this.U, extra); sh.vertexShader = head + "\n" + sh.vertexShader.replace("#include <begin_vertex>", `#include <begin_vertex>\n${vert}`);
      sh.fragmentShader = head.replace(/attribute[^;]+;/g, "") + "\n" + sh.fragmentShader.replace("void main() {", `void main() {\n${disc}`);
    }; m.customProgramCacheKey = () => "d" + vert.length + disc.length; return m;
  }
  mesh(g: THREE.BufferGeometry, m: THREE.Material, cast = true, recv = true, parent: THREE.Object3D = this.vector) { const o = new THREE.Mesh(g, m); o.castShadow = cast; o.receiveShadow = recv; o.frustumCulled = false; parent.add(o); return o; }

  buildGround(tex: THREE.Texture[]) {
    const ord: Record<string, number> = { base: -5, wide: -4, city: -3, mid: -2, near: -2, lot: -1 };
    this.site.plates.forEach((p, i) => {
      const g = new THREE.PlaneGeometry(p.x1 - p.x0, p.y0 - p.y1); g.rotateX(-Math.PI / 2); g.translate((p.x0 + p.x1) / 2, 0, -(p.y0 + p.y1) / 2);
      const m = this.std({ map: tex[i], roughness: 1, polygonOffset: true, polygonOffsetFactor: -(ord[p.layer] ?? 0) * 1, polygonOffsetUnits: -(ord[p.layer] ?? 0) * 4 }, "", `
        {vec3 c=diffuseColor.rgb;float l=dot(c,vec3(.3,.59,.11));vec3 g=mix(vec3(l),c,1.15);
        vec3 day=pow(max(g,0.),vec3(.8))*1.5/(1.+l*1.1);diffuseColor.rgb=day;}`, {}, "", "gr");
      const old = m.onBeforeCompile; m.onBeforeCompile = (sh, r) => { old(sh, r); sh.uniforms.uDim = this.U.uDim; // chế độ bản đồ: giữ nguyên ảnh vệ tinh, hơi xanh lạnh, không bị đèn 3D làm đổi màu
        sh.fragmentShader = sh.fragmentShader.replace("uniform float uT,", "uniform float uDim,uT,").replace("#include <opaque_fragment>", `{vec4 s0=texture2D(map,vMapUv);float l=dot(s0.rgb,vec3(.3,.59,.11));vec3 mp=mix(vec3(l),s0.rgb,1.1);mp=mp*1.25/(1.+l*2.6);mp*=uMapT;mp=mp*uDim*1.5+vec3(.0,.006,.012);outgoingLight=mix(mp,outgoingLight,uK3);}\n#include <opaque_fragment>`); };
      this.mesh(g, m, false, true, this.sc).renderOrder = ord[p.layer];
    });
    const c = this.site.center; const far = new THREE.CircleGeometry(30000, 48); far.rotateX(-Math.PI / 2); far.translate(c[0], -6, -c[1]); this.mesh(far, new THREE.MeshStandardMaterial({ color: "#5c7353", roughness: 1 }), false, false, this.sc);
  }
  buildSky() {
    const m = new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false, uniforms: { ...this.U }, vertexShader: "varying vec3 vD;void main(){vD=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}",
      fragmentShader: `${NOISE}${SKY}uniform float uT;varying vec3 vD;void main(){vec3 d=normalize(vD);vec3 c=skyc(d);float y=max(d.y,.02);vec2 q=d.xz/y*.55;float n=fbm(q*1.1+uT*.012);float k=smoothstep(.5,.78,n)*smoothstep(.015,.16,d.y);
      vec3 cl=mix(vec3(1.),uSunC*1.15+uHor*.3,.42);cl=mix(cl,vec3(.09,.12,.2),uNight);c=mix(c,cl,k*.8);float st=step(.9975,h21(floor(d.xz/y*160.)))*uNight*smoothstep(.1,.4,d.y);c+=st*(1.-k)*.7;gl_FragColor=vec4(c,1.);}` });
    this.sky = this.mesh(new THREE.SphereGeometry(1, 48, 24), m, false, false, this.sc); this.sky.renderOrder = -20;
  }
  buildWater() {
    if (!this.site.water.length) return; // dự án xa sông / hồ
    const g = mergeGeometries(this.site.water.map((w) => flat(w, 0.12)))!;
    const m = new THREE.ShaderMaterial({ transparent: true, uniforms: { ...this.U, ...THREE.UniformsUtils.clone(THREE.UniformsLib.fog) }, fog: true,
      vertexShader: "varying vec3 vW;\n#include <fog_pars_vertex>\nvoid main(){vec4 w=modelMatrix*vec4(position,1.);vW=w.xyz;vec4 mvPosition=viewMatrix*w;gl_Position=projectionMatrix*mvPosition;\n#include <fog_vertex>\n}",
      fragmentShader: `${NOISE}${SKY}uniform float uT,uK3,uDim,uEve,uEvK;varying vec3 vW;\n#include <common>\n#include <fog_pars_fragment>\nfloat H(vec2 p){return fbm(p*.055+vec2(uT*.05,uT*.03))+.45*fbm(p*.21-vec2(uT*.13,-uT*.08));}
      void main(){vec2 p=vW.xz;float e=.8;float h0=H(p);vec3 v=normalize(cameraPosition-vW);float far=clamp(300./distance(cameraPosition,vW),.12,1.);float am=1.1+1.5*uEve;vec3 n=normalize(vec3((h0-H(p+vec2(e,0.)))*am*far,1.,(h0-H(p+vec2(0.,e)))*am*far));
      vec3 r=reflect(-v,n);r.y=abs(r.y);float f=.03+.97*pow(1.-max(dot(n,v),0.),5.);vec3 deep=mix(uWd0,uWd1,fbm(p*.008));deep=mix(deep,vec3(.008,.02,.05),uNight);deep=mix(deep,deep*.55+uHor*.07,uEve);deep*=.95+.1*smoothstep(.3,.8,h0*.7);
      vec3 rf=skyc(r);rf=mix(rf,rf*vec3(.20,.36,.42)+deep*1.5,uEve*uEvK);vec3 c=mix(deep,rf,min(1.,f*.85+.06+.12*uEve));c+=uSunC*(pow(max(dot(r,uSunD),0.),220.)*1.4+uEve*(pow(max(dot(r,uSunD),0.),26.)*.30+smoothstep(.93,.99,dot(r,uSunD))*smoothstep(.45,.75,h0)*1.1)*(1.-.7*uEvK))*(1.-uNight);
      vec3 mp=mix(uWm0,uWm1,fbm(p*.012+uT*.02))*(.75+h0*.45)*uDim;c=mix(mp,c,uK3);gl_FragColor=vec4(c,mix(.9,1.,uK3));\n#include <fog_fragment>\n}` });
    const o = this.mesh(g, m, false, false, this.sc); o.renderOrder = 1;
  }
  buildRoads() {
    const lay: Record<string, number> = { footway: 0.14, path: 0.14, pedestrian: 0.14, service: 0.18, living_street: 0.2, residential: 0.24, tertiary: 0.3, secondary: 0.34, primary: 0.36, motorway_link: 0.4, trunk: 0.44, motorway: 0.48 };
    const big = ["tertiary", "secondary", "primary", "motorway", "trunk", "motorway_link"]; const G: Record<string, THREE.BufferGeometry[]> = { walk: [], curb: [], small: [], big: [], mot: [] };
    for (const r of [...this.site.roads, ...this.site.drives.map((d) => ({ c: "service", n: "", ...d }))]) {
      const y = lay[r.c] ?? 0.2; const wk = r.c === "footway" || r.c === "path" || r.c === "pedestrian";
      if (!wk && !r.c.startsWith("motor")) G.curb.push(ribbon(r.p, r.w + 3.2, 0.13)); (wk ? G.walk : r.c === "motorway" ? G.mot : big.includes(r.c) ? G.big : G.small).push(ribbon(r.p, r.w, y));
    }
    const fade = { transparent: true, opacity: 1 };
    const road = (lanes: number) => `float A=abs(vUv.y);float e=fwidth(vUv.y);diffuseColor.rgb*=.86+.22*fbm(vUv*vec2(.35,3.));${lanes ? `float L=smoothstep(e,0.,abs(A-.93)-.012);float dsh=step(fract(vUv.x/9.),.45);${lanes === 3 ? "float M=smoothstep(e,0.,abs(A-.32)-.012)*dsh;" : "float M=smoothstep(e,0.,A-.016)*dsh;"}diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.92),max(L,M)*.85);` : ""}`;
    const mk = (g: THREE.BufferGeometry[], c: string, f: string, k: string) => { if (!g.length) return; const m = this.std({ color: c, roughness: 0.95, ...fade }, "vUv=uv;", f, {}, "varying vec2 vUv;", k); m.userData.fade = true; this.mesh(mergeGeometries(g)!, m, false, true); };
    mk(G.curb, "#c9c6bd", "", "cu"); mk(G.walk, "#e0d8c8", "", "wk"); mk(G.small, "#6d7178", road(0), "sm"); mk(G.big, "#555a63", road(2), "bg"); mk(G.mot, "#4d525b", road(3), "mt");
  }
  buildLot() {
    const T = (m: THREE.MeshStandardMaterial) => { m.transparent = true; m.userData.fade = true; return m; };
    const noise = (a: string, b: string) => `{float n=fbm(vP.xz*.35)*.6+fbm(vP.xz*2.1)*.4;diffuseColor.rgb=mix(vec3(${a}),vec3(${b}),n)*uLeaf;}`; const vp = ["vP=position;", "varying vec3 vP;"];
    for (const l of this.site.lots) this.mesh(flat(l.pts, 0.16), T(this.std({ roughness: 1 }, vp[0], noise(".13,.27,.06", ".30,.47,.14"), {}, vp[1], "lt")), false);
    for (const a of this.site.areas) {
      const y = { deck: 0.3, lawn: 0.24, plaza: 0.27, prom: 0.34, pool: 0.36, play: 0.32, court: 0.3 }[a.k] ?? 0.25;
      if (a.k === "pool") {
        this.mesh(ribbon(a.pts, 1.1, 0.42, true), T(new THREE.MeshStandardMaterial({ color: "#f3efe6", roughness: 0.6 })), false);
        const m = this.std({ roughness: 0.08 }, vp[0], `{vec2 q=vP.xz*.55;float w=fbm(q+vec2(uT*.35,uT*.2));float c=pow(1.-abs(fbm(q*1.7+w*1.3-uT*.25)*2.-1.),7.);diffuseColor.rgb=mix(vec3(.01,.30,.46),vec3(.06,.62,.74),w)+c*.32;}`, {}, vp[1], "po"); this.mesh(flat(a.pts, y), T(m), false);
      } else if (a.k === "deck") this.mesh(flat(a.pts, y), T(this.std({ roughness: 0.8 }, vp[0], `{float p=fract(vP.x*2.2+vP.z*.9);diffuseColor.rgb=mix(vec3(.42,.27,.15),vec3(.62,.43,.26),fbm(vP.xz*vec2(1.,3.)))*(.72+.28*smoothstep(0.,.12,p));}`, {}, vp[1], "dk")), false);
      else if (a.k === "plaza") this.mesh(flat(a.pts, y), T(this.std({ roughness: 0.8 }, vp[0], `{vec2 c=vec2(${(a.pts.reduce((s, q) => s + q[0], 0) / a.pts.length).toFixed(1)},${(-a.pts.reduce((s, q) => s + q[1], 0) / a.pts.length).toFixed(1)});float r=length(vP.xz-c);diffuseColor.rgb=mix(vec3(.80,.74,.64),vec3(.60,.47,.34),smoothstep(.12,.0,abs(fract(r/3.2)-.5)-.12));}`, {}, vp[1], "pz" + Math.round(a.pts[0][0]))), false);
      else if (a.k === "prom") { const q = a.pts, ang = Math.atan2(q[1][1] - q[0][1], q[1][0] - q[0][0]); // quảng trường ven sông lát sọc chéo
        this.mesh(extr(ccw(q), 0.05, 0.28), T(this.std({ roughness: 0.85 }, vp[0], `{vec2 p=vec2(vP.x,-vP.z);vec2 r=vec2(dot(p,vec2(${Math.cos(ang).toFixed(3)},${Math.sin(ang).toFixed(3)})),dot(p,vec2(${(-Math.sin(ang)).toFixed(3)},${Math.cos(ang).toFixed(3)})));float z=abs(fract(r.y/6.)-.5)*6.;float e=fract((r.x+z*1.1)/2.6);float k=smoothstep(.0,.06,e)*smoothstep(.52,.46,e);diffuseColor.rgb=mix(vec3(.78,.70,.60),vec3(.62,.40,.33),k*.8)*(.93+.1*h21(floor(r/.6)));}`, {}, vp[1], "pm")), false); }
      else if (a.k === "court") { this.mesh(flat(grown(a.pts, 3), y - 0.05), T(new THREE.MeshStandardMaterial({ color: "#b4583f", roughness: 0.9 })), false); this.mesh(flat(a.pts, y), T(new THREE.MeshStandardMaterial({ color: "#2f8a5f", roughness: 0.9 })), false); this.mesh(ribbon(a.pts, 0.35, y + 0.04, true), T(new THREE.MeshStandardMaterial({ color: "#fff" })), false); }
      else if (a.k === "play") this.mesh(flat(a.pts, y), T(this.std({ roughness: 0.9 }, vp[0], `{float r=length(vP.xz-vec2(${(a.pts.reduce((s, q) => s + q[0], 0) / a.pts.length).toFixed(1)},${(-a.pts.reduce((s, q) => s + q[1], 0) / a.pts.length).toFixed(1)}));diffuseColor.rgb=mix(vec3(.10,.28,.62),vec3(.95,.62,.16),smoothstep(.1,.0,abs(r-3.4)-.35));}`, {}, vp[1], "pl" + Math.round(a.pts[0][0]))), false);
      else this.mesh(flat(a.pts, y), T(this.std({ roughness: 1 }, vp[0], noise(".28,.52,.12", ".42,.66,.2"), {}, vp[1], "lw")), false);
    }
    // ghế nằm + dù quanh hồ
    for (const pool of this.site.areas.filter((a) => a.k === "pool")) {
      const o = grown(pool.pts, 2.6), gs: THREE.BufferGeometry[] = []; const cols = ["#fff7ea", "#f4d9a8"];
      for (let i = 0; i < o.length; i++) { const a = o[i], b = o[(i + 1) % o.length], n = Math.floor(Math.hypot(b[0] - a[0], b[1] - a[1]) / 3.6); for (let k = 0; k < n; k++) { const x = a[0] + ((b[0] - a[0]) * (k + 0.5)) / n, y = a[1] + ((b[1] - a[1]) * (k + 0.5)) / n; if (k % 2) { const c = new THREE.ConeGeometry(1.5, 0.7, 10); c.translate(x, 2.9, -y); gs.push(paint(c, cols[(i + k) % 2])); const s = new THREE.CylinderGeometry(0.05, 0.05, 2.6, 5); s.translate(x, 1.5, -y); gs.push(paint(s, "#8d7a62")); } else gs.push(paint(boxG(x - 0.35, y - 0.95, x + 0.35, y + 0.95, 0.4, 0.75), "#fffdf7")); } }
      const m = this.std({ vertexColors: true, roughness: 0.8 }, "transformed*=1.;transformed.y*=uCtx;", "if(uCtx<.02)discard;", {}, "uniform float uCtx;".replace("uniform float uCtx;", "") , "sb"); const om = m.onBeforeCompile; m.onBeforeCompile = (s, r) => { om(s, r); s.vertexShader = "uniform float uCtx;\n" + s.vertexShader; }; this.mesh(mergeGeometries(gs)!, m);
    }
  }
  /** mặt tiền: ô cửa sổ theo mét, đèn trong nhà bật dần theo từng cửa, kính phản chiếu trời */
  facade(tower: boolean, glass = false) {
    if (glass) return `
    {float kd=vD;float shop=step(2.5,kd);float bw=mix(1.55,2.9,shop);float fu=vUv.x/bw,fv=vUv.y;float ex=fwidth(vUv.x),ey=fwidth(vUv.y);float a=fract(fu)*bw;vec2 id=vec2(floor(fu*.5),vF);
    float lod=clamp(1.25-max(ex/.8,ey/1.3),0.,1.);float m=smoothstep(.035,.035+ex,a)*(1.-smoothstep(bw-.035-ex,bw-.035,a));float gy=smoothstep(.30-ey,.30+ey,fv)*(1.-smoothstep(3.02-ey,3.02+ey,fv));float tr=1.-smoothstep(0.,ey+.03,abs(fv-2.35));
    float g=mix(.80,m*gy*(1.-tr*.7*(1.-shop)),lod);float dark=step(.75,kd)*(1.-step(1.5,kd)),brz=step(.25,kd)*(1.-step(.75,kd)),sky=step(1.5,kd)*(1.-shop);
    float rr=h21(id+vS*7.3);vec3 dirv=normalize(vWp-cameraPosition);vec3 nn=normalize(vN);vec3 rf=reflect(dirv,nn);rf.y=abs(rf.y)*.9+.05;rf.xz+=(vec2(h21(vec2(floor(fu),vF)),h21(vec2(vF,floor(fu))))-.5)*.05;vec3 sk=skyc(rf);
    float cf=fbm(rf.xz*3.+vec2(vF*.012,0.));sk=mix(sk,sk*1.35,smoothstep(.45,.7,cf)*.5);float fr=.20+.72*pow(1.-abs(dot(dirv,nn)),2.2);
    float hh=clamp(vWp.y/125.,0.,1.);vec3 gl=mix(mix(vec3(.018,.075,.115),vec3(.055,.17,.225),rr),sk*vec3(.74,.95,1.06)*(.72+.45*hh),fr);float cur=step(.84,h21(id+91.));gl=mix(gl,vec3(.50,.50,.47),cur*.20);
    vec3 fr0=vec3(.80,.79,.76);vec3 wall=mix(fr0,vec3(.085,.092,.105)*(.8+.4*step(.5,fract(vUv.x/.9))),dark);wall=mix(wall,vec3(.46,.29,.15),brz);wall=mix(wall,vec3(.34,.21,.11),sky);
    g*=1.-brz;g*=1.-dark*(1.-step(.86,h21(vec2(floor(vUv.x/2.2),vS)))*gy);g=mix(g,g*.75,sky);glassK=g;diffuseColor.rgb=mix(wall,vec3(.02),g);roughnessFactor=mix(.7,.07,g);
    float on=smoothstep(0.,.05,uLit*1.05-h21(id*1.7+vS*3.1+5.));vec3 warm=mix(vec3(1.,.60,.26),vec3(1.,.83,.58),h21(id+33.));float up=.35+.65*smoothstep(.3,2.9,fv);
    glow=gl*g*(1.-uNight*.82)+warm*on*g*up*(.10+.60*rr*rr)*1.5;float am=max(sky,shop);glow+=vec3(1.,.66,.32)*am*g*(.06+uEve*.30+uNight*.42)*(.35+.65*up)*(.55+.9*rr*rr);glow+=vec3(1.,.62,.28)*brz*(uEve*.05+uNight*.10);}`;
    return `
    {float bw=${tower ? "3.1" : "3.4"};float fu=vUv.x/bw,fv=vUv.y;vec2 id=vec2(floor(fu),vF);float a=fract(fu)*bw;float ex=fwidth(vUv.x),ey=fwidth(vUv.y);
    float side=step(abs(vN.y),.5);float rr=h21(id+vS*7.3);
    float x0=${tower ? "mix(.35,.75,step(.62,h21(vec2(id.x,vS))))" : ".7"},x1=bw-x0;float y0=${tower ? ".55" : "1."},y1=${tower ? "2.75" : "2.5"};
    float gx=smoothstep(x0-ex,x0+ex,a)*(1.-smoothstep(x1-ex,x1+ex,a));float gy=smoothstep(y0-ey,y0+ey,fv)*(1.-smoothstep(y1-ey,y1+ey,fv));float g=gx*gy*side;
    float mu=1.-smoothstep(0.,ex+.05,abs(a-bw*.5));float lod=clamp(1.2-max(ex/1.6,ey/1.6),0.,1.);
    vec3 wall=diffuseColor.rgb;${tower ? "float tan_=step(.72,h21(vec2(floor(fu/2.),vS+3.)));wall=mix(uWa,uWb,tan_);wall*=.94+.06*vn(vUv*3.);" : ""}
    vec3 dirv=normalize(vWp-cameraPosition);vec3 rf=reflect(dirv,normalize(vN));rf.y=abs(rf.y);vec3 sk=skyc(rf);float fr=.10+.6*pow(1.-abs(dot(dirv,normalize(vN))),2.5);
    vec3 gl=mix(vec3(.05,.10,.15)*(.7+.6*rr),sk,fr);float curtain=step(.72,h21(id+91.))*step(1.9,fv+rr);gl=mix(gl,vec3(.6,.58,.54),curtain*.45);
    g=mix(.5*side,g,lod);glassK=g;diffuseColor.rgb=mix(wall,vec3(.02),g);roughnessFactor=mix(.85,.12,g);
    float on=smoothstep(0.,.05,uLit-h21(id*1.7+vS*3.1+5.));vec3 warm=mix(vec3(1.,.55,.20),vec3(1.,.80,.52),h21(id+33.));
    glow=gl*g*(1.-uNight*.8)*(1.-mu*.45*gx)+warm*on*g*(.12+.62*rr*rr)*1.5;}`;
  }
  buildContext() {
    const pos: number[] = [], uv: number[] = [], nor: number[] = [], aF: number[] = [], aS: number[] = [], col: number[] = []; const rnd = mulberry(5); const c = this.site.center;
    const pal = ["#eeeae2", "#e6dfd2", "#d9d6d0", "#f2eee6", "#dccdb6", "#cfd6db"].map((x) => new THREE.Color(x)), roof = ["#b8b4ac", "#a24f38", "#8e9aa3", "#c9c4ba", "#7d5a49", "#a9a59d"].map((x) => new THREE.Color(x));
    const push = (p: number[], u: number[], n: number[], f: number, s: number, k: THREE.Color) => { pos.push(...p); uv.push(...u); nor.push(...n); aF.push(f); aS.push(s); col.push(k.r, k.g, k.b); };
    for (const b of this.site.buildings) {
      const p = ccw(b.p), H = b.f * 3.3 + 0.8, s = rnd(), k = pal[Math.floor(rnd() * 6)], rk = roof[Math.floor(rnd() * 6)]; const dl = s;
      for (let i = 0; i < p.length; i++) {
        const a = p[i], q = p[(i + 1) % p.length], L = Math.hypot(q[0] - a[0], q[1] - a[1]) || 1, n = [(q[1] - a[1]) / L, 0, (q[0] - a[0]) / L];
        for (let f = 0; f < b.f; f++) { const y0 = f * 3.3, y1 = f === b.f - 1 ? H : y0 + 3.3, h = y1 - y0; for (const [x, y, u, v] of [[a, y0, 0, 0], [q, y0, L, 0], [q, y1, L, h], [a, y0, 0, 0], [q, y1, L, h], [a, y1, 0, h]] as [P2, number, number, number][]) push([x[0], y, -x[1]], [u, v], n, f, dl, k); }
      }
      const tri = THREE.ShapeUtils.triangulateShape(p.map((q) => new THREE.Vector2(q[0], q[1])), []); for (const t of tri) for (const i of t) push([p[i][0], H, -p[i][1]], [0, 0], [0, 1, 0], b.f, dl, rk);
    }
    const g = new THREE.BufferGeometry(); const A = (n: string, a: number[], k: number) => g.setAttribute(n, new THREE.Float32BufferAttribute(a, k)); A("position", pos, 3); A("uv", uv, 2); A("normal", nor, 3); A("aF", aF, 1); A("aS", aS, 1); A("color", col, 3);
    const head = "attribute float aF;attribute float aS;varying vec2 vUv;varying float vF;varying float vS;varying vec3 vN;varying vec3 vWp;";
    const rise = `{float d=length(position.xz-vec2(${c[0].toFixed(1)},${(-c[1]).toFixed(1)}))/900.;float k=clamp(uCtx*2.-d*.8-aS*.2,0.,1.);k=1.-pow(1.-k,3.);transformed.y*=k;transformed.y-=(1.-k)*.4;}`;
    const m = this.std({ vertexColors: true, roughness: 0.85 }, rise + "vUv=uv;vF=aF;vS=aS;vN=normal;vWp=transformed;", "vec3 glow=vec3(0.);float glassK=0.;" + this.facade(false), {}, head, "ctx"); const o = m.onBeforeCompile;
    m.onBeforeCompile = (s, r) => { o(s, r); s.vertexShader = "uniform float uCtx;\n" + s.vertexShader; s.fragmentShader = s.fragmentShader.replace("#include <opaque_fragment>", "outgoingLight+=glow;\n#include <opaque_fragment>"); };
    const mesh = this.mesh(g, m); mesh.customDepthMaterial = this.depth(rise, "uniform float uCtx;attribute float aS;", {}); mesh.name = "ctx";
  }
  buildTrees() {
    const rnd = mulberry(11); const blob = (r: number, x: number, y: number, z: number) => { const g = new THREE.IcosahedronGeometry(r, 2); const p = g.attributes.position; for (let i = 0; i < p.count; i++) { const v = new THREE.Vector3().fromBufferAttribute(p, i); const n = 1 + 0.2 * Math.sin(v.x * 3.1 + v.y * 5.7 + v.z * 4.3 + x * 9); p.setXYZ(i, v.x * n + x, v.y * n * 0.9 + y, v.z * n + z); } const nn = g.attributes.normal; for (let i = 0; i < p.count; i++) { const v = new THREE.Vector3(p.getX(i) - x, p.getY(i) - y, p.getZ(i) - z).normalize(); nn.setXYZ(i, v.x, v.y, v.z); } return g; };
    const shade = (g0: THREE.BufferGeometry, lo: string, hi: string, y0: number, y1: number) => { const g = g0.index ? g0.toNonIndexed() : g0; g.deleteAttribute("uv"); const a = new THREE.Color(lo), b = new THREE.Color(hi), p = g.attributes.position, c = new Float32Array(p.count * 3); for (let i = 0; i < p.count; i++) { const k = sm(y0, y1, p.getY(i)); c[i * 3] = a.r + (b.r - a.r) * k; c[i * 3 + 1] = a.g + (b.g - a.g) * k; c[i * 3 + 2] = a.b + (b.b - a.b) * k; } g.setAttribute("color", new THREE.BufferAttribute(c, 3)); return g; };
    const trunk = (h: number, r: number) => { const g = new THREE.CylinderGeometry(r * 0.7, r, h, 5); g.translate(0, h / 2, 0); return paint(g, "#6b5340"); };
    const round = mergeGeometries([trunk(3.4, 0.24), ...[blob(2.6, 0, 5.4, 0), blob(1.9, 1.7, 4.7, 0.7), blob(1.8, -1.4, 4.9, 1.1), blob(1.7, 0.1, 6.9, -0.9)].map((g) => shade(g, "#16300f", "#5c8a35", 3, 8.2))])!;
    const fr: THREE.BufferGeometry[] = [trunk(7.6, 0.2)]; for (let i = 0; i < 9; i++) { const g = new THREE.PlaneGeometry(0.95, 3.6, 1, 4); g.translate(0, 1.8, 0); const p = g.attributes.position; for (let k = 0; k < p.count; k++) { const y = p.getY(k), u = y / 3.6; p.setXYZ(k, p.getX(k) * (1 - u * 0.7), 7.6 + Math.sin(u * 2.3) * 1.1 - u * u * 1.4, y * 0.92); } g.computeVertexNormals(); g.rotateY((i / 9) * Math.PI * 2); fr.push(shade(g, "#25441a", "#6f9a3e", 6, 8.8)); }
    const palm = mergeGeometries(fr)!; const street = mergeGeometries([trunk(3.2, 0.18), ...[blob(1.9, 0, 5, 0), blob(1.4, 0.6, 6.5, 0.3)].map((g) => shade(g, "#1a3813", "#64933a", 3.2, 7.6))])!;
    const grow = "{float hh=fract(sin(dot(instanceMatrix[3].xz,vec2(12.98,78.23)))*43758.5);float k=clamp(uCtx*1.9-hh*.8,0.,1.);k=k<1.?1.-pow(1.-k,3.)*(1.+k*2.):1.;transformed*=max(k,0.);}";
    const tint = [new THREE.Color("#ffffff"), new THREE.Color("#e6f2c8"), new THREE.Color("#c9dfb8"), new THREE.Color("#fff3c4")];
    [round, palm, street].forEach((g, kind) => {
      const L = this.site.trees.filter((t) => t[3] === kind); if (!L.length) return; const m = this.std({ vertexColors: true, roughness: 0.95, side: kind === 1 ? THREE.DoubleSide : THREE.FrontSide, flatShading: false }, "vP=position*1.+vec3(instanceMatrix[3].xz,0.);" + grow, "{float n=vn(vP.xy*2.6+vP.z*2.1)*.6+vn(vP.zy*5.3+vP.x*3.)*.4;diffuseColor.rgb*=(.45+1.15*n)*uLeaf;}", {}, "varying vec3 vP;", "tr" + kind); const o = m.onBeforeCompile; m.onBeforeCompile = (s, r) => { o(s, r); s.vertexShader = "uniform float uCtx;\n" + s.vertexShader; };
      const im = new THREE.InstancedMesh(g, m, L.length); const M = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0); L.forEach((t, i) => { q.setFromAxisAngle(up, rnd() * 6.28); const s = t[2]; im.setMatrixAt(i, M.compose(V(t[0], t[1]), q, new THREE.Vector3(s, s * (0.85 + rnd() * 0.35), s))); im.setColorAt(i, tint[Math.floor(rnd() * 4)]); });
      im.castShadow = im.receiveShadow = true; im.frustumCulled = false; im.name = "tree"; im.customDepthMaterial = this.depth(grow, "uniform float uCtx;", {}); this.vector.add(im);
    });
  }
  buildTower(t: Tower) {
    if (t.style === "glass") return this.buildGlass(t);
    const F0 = t.foot ?? this.pl.footprint, B0 = t.body ?? this.pl.body, R0 = t.bal ?? this.pl.balconies;
    const grp = new THREE.Group(); const u: U = { uGrow: { value: 0 }, uCut: { value: 999 }, uLift: { value: 0 }, uB0: { value: -1 }, uB1: { value: -1 }, uBk: { value: 0 }, uBc: { value: this.cHi }, ...this.axis(t) };
    const loc = (p: P2): P2 => towerPt(t, p); const body = ccw(B0.map(loc)), foot = ccw(F0.map(loc)), slab = grown(foot, 0.35); const seed = t.id.charCodeAt(t.id.length - 1) * 0.37;
    const pos: number[] = [], uv: number[] = [], nor: number[] = [], aF: number[] = []; const N = t.floors;
    for (let f = 0; f < N; f++) { let acc = 0; for (let i = 0; i < body.length; i++) { const a = body[i], q = body[(i + 1) % body.length], L = Math.hypot(q[0] - a[0], q[1] - a[1]) || 1, n = [(q[1] - a[1]) / L, 0, (q[0] - a[0]) / L]; for (const [x, y, uu, v] of [[a, 0, 0, 0], [q, 0, L, 0], [q, 1, L, 1], [a, 0, 0, 0], [q, 1, L, 1], [a, 1, 0, 1]] as [P2, number, number, number][]) { pos.push(x[0], f * FH + y * FH, -x[1]); uv.push(acc + uu, v * FH); nor.push(...n); aF.push(f); } acc += L; } }
    const wall = new THREE.BufferGeometry(); wall.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); wall.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2)); wall.setAttribute("normal", new THREE.Float32BufferAttribute(nor, 3)); wall.setAttribute("aF", new THREE.Float32BufferAttribute(aF, 1));
    const { head, drop, fin } = this.towerShader();
    const add = (g: THREE.BufferGeometry, m: THREE.MeshStandardMaterial) => { const o = this.mesh(g, m, true, true, grp); o.customDepthMaterial = this.depth(drop, head.replace("varying vec2 vUv;varying float vS;varying vec3 vN;varying vec3 vWp;", ""), u, "if(vK<=.02||vR>0.)discard;"); this.preDepth(g, o, u, grp); };
    add(wall, fin(this.std({ color: "#eceff1", roughness: 0.8, side: THREE.DoubleSide }, drop + `vUv=uv;vS=${seed.toFixed(3)};vN=normal;vWp=transformed;`, "vec3 glow=vec3(0.);float glassK=0.;" + this.facade(true), u, head, "tw" + t.id)));
    const gs: THREE.BufferGeometry[] = []; const put = (g: THREE.BufferGeometry, c: string, f: number) => gs.push(attr(paint(g, c), "aF", f));
    const rail = R0.map((b) => [loc([b[0], b[1]]), loc([b[2], b[1]]), loc([b[2], b[3]]), loc([b[0], b[3]])] as P2[]);
    for (let f = 0; f <= N; f++) { put(extr(slab, f * FH - 0.18, f === N ? 0.5 : 0.36), f === N ? "#d9dcde" : "#f7f8f8", Math.min(f, N)); if (f < N && f > 0) for (const r of rail) { put(extr(r, f * FH + 0.2, 0.9, [ccw(grown(r, -0.09))]), "#9fb4c2", f); put(extr(grown(r, 0.04), f * FH + 1.1, 0.07, [grown(r, -0.1)]), "#f4f6f7", f); } }
    for (const b of this.blockTops(N)) put(extr(slab, b * FH - 0.2, 0.36), "#eceeef", b - 0.75);
    // mái: lan can, khối kỹ thuật, khung vương miện
    const top = N * FH + 0.3; put(extr(slab, top, 1.3, [grown(foot, -0.1)]), "#eef0f1", N); const bx = (a: number, b: number, c: number, d: number, z0: number, z1: number, k: string) => put(extr([loc([a, b]), loc([c, b]), loc([c, d]), loc([a, d])], z0, z1 - z0), k, N);
    bx(-9.5, -7, 9.5, 7, top, top + 4.2, "#e4e6e8"); bx(-6.5, -5, 3, 5, top + 4.2, top + 7, "#cfd4d8"); for (const x of [-20, -16, 14, 18]) bx(x, -3.2, x + 2.6, 0.4, top, top + 1.7, "#b9c0c5"); bx(-10.6, -8, 10.6, -7.5, top + 4.8, top + 5.4, "#c79a62"); bx(-10.6, 7.3, 10.6, 7.8, top + 4.8, top + 5.4, "#c79a62"); for (const x of [-10.6, -5.2, 0, 5.2, 10]) { bx(x, -8, x + 0.6, -7.5, top, top + 4.8, "#c79a62"); bx(x, 7.3, x + 0.6, 7.8, top, top + 4.8, "#c79a62"); }
    // sảnh dưới
    put(extr(grown(foot, 1.6), 0.1, 0.35), "#cdc6ba", 0);
    add(mergeGeometries(gs)!, fin(this.std({ vertexColors: true, roughness: 0.75 }, drop, "vec3 glow=vec3(0.);", u, head, "sl" + t.id)));
    this.vector.add(grp); this.tw.push({ g: grp, u });
  }
  /** toà kính bo góc: khối đế, thân kính có khe tối, tầng vườn treo, vương miện sáng, chữ trên đỉnh */
  buildGlass(t: Tower) {
    const grp = new THREE.Group(); const u: U = { uGrow: { value: 0 }, uCut: { value: 999 }, uLift: { value: 0 }, uB0: { value: -1 }, uB1: { value: -1 }, uBk: { value: 0 }, uBc: { value: this.cHi }, ...this.axis(t) };
    const loc = (p: P2): P2 => towerPt(t, p); const F0 = t.foot ?? this.pl.footprint, B0 = t.body ?? this.pl.body, R0 = t.bal ?? this.pl.balconies; const body = ccw(B0.map(loc)), foot = ccw(F0.map(loc)), H = hull(foot), N = t.floors, SK = t.sky ?? -1, PO = t.podium ?? 0; const seed = t.id.charCodeAt(t.id.length - 1) * 0.37;
    const pos: number[] = [], uv: number[] = [], nor: number[] = [], aF: number[] = [], aD: number[] = [];
    const walls = (P: P2[], f0: number, f1: number, kind: (i: number, L: number, m: P2) => number) => { const n = P.length; const seg = P.map((a, i) => { const q = P[(i + 1) % n], L = Math.hypot(q[0] - a[0], q[1] - a[1]) || 1; return { a, q, L, n: [(q[1] - a[1]) / L, (q[0] - a[0]) / L] as P2, k: kind(i, L, [(a[0] + q[0]) / 2, (a[1] + q[1]) / 2]) }; }); const sm2 = (i: number, j: number): P2 => { const a = seg[i].n, b = seg[j].n; if (a[0] * b[0] + a[1] * b[1] < 0.8) return a; const x = a[0] + b[0], y = a[1] + b[1], l = Math.hypot(x, y); return [x / l, y / l]; };
      for (let f = f0; f < f1; f++) { let acc = 0; seg.forEach((s, i) => { const n0 = sm2(i, (i + n - 1) % n), n1 = sm2(i, (i + 1) % n); for (const [x, y, uu, nn] of [[s.a, 0, 0, n0], [s.q, 0, s.L, n1], [s.q, 1, s.L, n1], [s.a, 0, 0, n0], [s.q, 1, s.L, n1], [s.a, 1, 0, n0]] as [P2, number, number, P2][]) { pos.push(x[0], (f + y) * FH, -x[1]); uv.push(acc + uu, y * FH); nor.push(nn[0], 0, nn[1]); aF.push(f); aD.push(f === SK && s.k < 2.5 ? 2 : s.k); } acc += s.L; }); } };
    walls(body, 0, N, (_, L, m) => { const d = hullDist(H, m); return d > 2.7 ? 1 : d > 0.35 && L < 2 ? 0.5 : 0; }); const pod = grown(H, 2.6); if (PO) walls(pod, 0, PO, () => 3);
    const wall = new THREE.BufferGeometry(); const A = (n: string, a: number[], k: number) => wall.setAttribute(n, new THREE.Float32BufferAttribute(a, k)); A("position", pos, 3); A("uv", uv, 2); A("normal", nor, 3); A("aF", aF, 1); A("aD", aD, 1);
    const { head, drop, fin } = this.towerShader(); const h2 = "attribute float aD;varying float vD;" + head, dv = drop + `vD=aD;`, dw = dv, ds = dv;
    const add = (g: THREE.BufferGeometry, m: THREE.MeshStandardMaterial) => { const o = this.mesh(g, m, true, true, grp); o.customDepthMaterial = this.depth(drop, head.replace("varying vec2 vUv;varying float vS;varying vec3 vN;varying vec3 vWp;", ""), u, "if(vK<=.02||vR>0.)discard;"); this.preDepth(g, o, u, grp); };
    add(wall, fin(this.std({ color: "#ffffff", roughness: 0.5, side: THREE.DoubleSide }, dw + `vUv=uv;vS=${seed.toFixed(3)};vN=normal;vWp=transformed;`, "vec3 glow=vec3(0.);float glassK=0.;" + this.facade(true, true), u, h2, "gw" + t.id)));
    const gs: THREE.BufferGeometry[] = []; const put = (g: THREE.BufferGeometry, c: string, f: number, e = 0) => gs.push(attr(attr(paint(g, c), "aF", f), "aD", e)); const rnd = mulberry(Math.round(seed * 1000));
    const slab = grown(foot, 0.42), rail = R0.map((b) => ccw([loc([b[0], b[1]]), loc([b[2], b[1]]), loc([b[2], b[3]]), loc([b[0], b[3]])] as P2[]));
    for (let f = PO; f <= N; f++) { put(extr(slab, f * FH - 0.2, 0.34), "#f3eee4", Math.min(f, N)); if (f < N && f !== SK) for (const r of rail) put(extr(grown(r, 0.12), f * FH + 0.14, 1.0, [grown(r, -0.05)]), "#a9c3cf", f); }
    for (const b of this.blockTops(N)) put(extr(slab, b * FH - 0.22, 0.34), "#ece7dc", b - 0.75);
    const bush = (P: P2, z: number, r: number, f: number) => { const g = leafy(r, rnd() * 9); g.scale(1, 0.75 + rnd() * 0.4, 1); g.translate(P[0], z + r * 0.45, -P[1]); put(g, ["#3f7a2e", "#5a9138", "#2f6427", "#79a845"][Math.floor(rnd() * 4)], f); };
    if (PO) { put(extr(pod, PO * FH - 0.15, 0.55), "#e9dfcc", PO); for (const f of [1, 2]) put(extr(grown(H, 3.0), f * FH - 0.14, 0.3), "#c9a06a", f, 0.25); put(extr(grown(H, 4.2), 0.1, 0.3), "#d8cfbf", 0); for (const q of along(grown(H, 1.7), 2.1)) bush(q.p, PO * FH + 0.4, 0.55 + rnd() * 0.5, PO); }
    if (SK > 0) { const z = SK * FH; put(extr(grown(H, 1.9), z - 0.7, 0.75), "#d9c3a0", SK, 0.12); put(extr(grown(H, 1.95), z - 0.86, 0.16), "#ffcf8a", SK, 0.9); put(extr(grown(H, 1.35), z + FH - 0.35, 0.55), "#c08a50", SK + 1, 0.2); const R = grown(H, 1.75); put(extr(R, z + 0.05, 0.75, [grown(H, 1.62)]), "#b8d3dc", SK); for (const q of along(grown(H, 1.0), 1.5)) { bush(q.p, z + 0.05, 0.5 + rnd() * 0.55, SK); if (rnd() < 0.55) bush([q.p[0] + Math.sin(q.a) * 0.8, q.p[1] - Math.cos(q.a) * 0.8], z - 0.75, 0.45 + rnd() * 0.3, SK); } }
    // vương miện: tường kính mái + khung champagne vát, dải sáng
    const top = N * FH; put(extr(grown(H, 0.35), top - 0.1, 0.5), "#efe9dd", N); put(extr(grown(H, 0.25), top + 0.4, 2.3, [grown(H, 0.05)]), "#9fb9c6", N); put(extr(grown(H, 1.0), top + 4.6, 0.55, [grown(H, -2.6)]), "#d2a469", N, 0.35); put(extr(grown(H, 1.05), top + 4.42, 0.18, [grown(H, -0.6)]), "#ffd79a", N, 1.2); for (const q of along(grown(H, 0.1), 3.4)) { const g = new THREE.BoxGeometry(0.34, 4.4, 0.34); g.translate(q.p[0], top + 2.4, -q.p[1]); put(g, "#cda06a", N, 0.15); }
    put(extr(grown(H, -5.2), top + 0.4, 3.4), "#c7ccd0", N); 
    add(mergeGeometries(gs)!, fin(this.std({ vertexColors: true, roughness: 0.62 }, ds, "vec3 glow=diffuseColor.rgb*vec3(1.,.80,.55)*vD*(.06+uEve*.8+uNight*1.5);", u, h2, "gs" + t.id)));
    // chữ trên đỉnh, quay ra phía sông (cạnh y âm của mặt bằng, signSide = 1 để đổi bên)
    let sign: THREE.Mesh | undefined; if (t.sign) { const sd = t.signSide ?? -1; const ys = F0.map((q) => q[1]), y = sd < 0 ? Math.min(...ys) : Math.max(...ys); const xs = F0.filter((q) => Math.abs(q[1] - y) < 0.3).map((q) => q[0]); const xm = (Math.min(...xs) + Math.max(...xs)) / 2, wd = Math.min(15, (Math.max(...xs) - Math.min(...xs)) * 0.8);
      const c = document.createElement("canvas"); c.width = 1024; c.height = 150; const g = c.getContext("2d")!; g.font = "700 120px 'Be Vietnam Pro'"; g.textAlign = "center"; g.textBaseline = "middle"; const k = Math.min(1, 980 / g.measureText(t.sign).width); g.translate(512, 80); g.scale(k, k); g.fillStyle = "#fff"; g.fillText(t.sign, 0, 0); const x = new THREE.CanvasTexture(c); x.anisotropy = 16; const G = new THREE.PlaneGeometry(wd, (wd * 150) / 1024); const m = new THREE.MeshBasicMaterial({ map: x, transparent: true, toneMapped: false, depthWrite: false, side: THREE.FrontSide }); sign = new THREE.Mesh(G, m); const P = loc([xm, y + sd * 0.75]); sign.position.set(P[0], top + 1.75, -P[1]); const b = rad(t.b); const nx = -Math.cos(b) * sd * (t.flip ? -1 : 1), ny = Math.sin(b) * sd * (t.flip ? -1 : 1); sign.rotation.y = Math.atan2(nx, -ny); sign.frustumCulled = false; sign.renderOrder = 7; grp.add(sign); }
    this.vector.add(grp); this.tw.push({ g: grp, u, sign });
  }
  /** cầu nối giữa hai tháp: vươn từ hai đầu ra gặp nhau, có bồn cây, lan can kính, dải sáng dưới bụng */
  buildBridges() {
    const T = this.site.towers; const pts = (t: Tower) => { const H = grown(hull((t.foot ?? this.pl.footprint).map((q) => towerPt(t, q))), 1.4); return along(H, 0.7).map((q) => q.p); };
    for (const b of this.site.bridges ?? []) {
      const A = pts(T[b.a]), B = pts(T[b.b]); let best = 1e9, p = A[0], q = B[0]; for (const x of A) for (const y of B) { const d = Math.hypot(x[0] - y[0], x[1] - y[1]); if (d < best) { best = d; p = x; q = y; } }
      const ux = (q[0] - p[0]) / best, uy = (q[1] - p[1]) / best; p = [p[0] - ux * 2, p[1] - uy * 2]; q = [q[0] + ux * 2, q[1] + uy * 2]; const L = Math.hypot(q[0] - p[0], q[1] - p[1]), z = b.f * FH; const at = (s: number, w: number): P2 => [p[0] + ux * s - uy * w, p[1] + uy * s + ux * w];
      const gs: THREE.BufferGeometry[] = []; const put = (g: THREE.BufferGeometry, c: string, e = 0) => { const h = attr(attr(paint(g, c), "aF", b.f), "aD", e); const P = h.attributes.position, S = new Float32Array(P.count); for (let i = 0; i < P.count; i++) S[i] = ((P.getX(i) - p[0]) * ux + (-P.getZ(i) - p[1]) * uy) / L; h.setAttribute("aL", new THREE.BufferAttribute(S, 1)); gs.push(h); };
      const n = Math.max(6, Math.round(L / 1.5)), rnd = mulberry(b.a * 7 + 3); const bar = (w0: number, w1: number, z0: number, d: number, c: string, e = 0) => { for (let i = 0; i < n; i++) put(extr(ccw([at((i * L) / n, w0), at(((i + 1) * L) / n, w0), at(((i + 1) * L) / n, w1), at((i * L) / n, w1)]), z0, d), c, e); };
      bar(-2.6, 2.6, z - 0.7, 0.75, "#dcc6a2", 0.12); bar(-2.4, 2.4, z - 0.86, 0.16, "#ffcf8a", 1.0); bar(-1.3, 1.3, z + 0.05, 0.05, "#a7794b"); for (const s of [-1, 1]) { bar(s * 2.5, s * 2.58, z + 0.05, 1.15, "#b8d3dc"); bar(s * 1.5, s * 2.3, z + 0.05, 0.45, "#efe7d8"); }
      for (let s = 1; s < L - 1; s += 0.95) for (const w of [-1.9, 1.9]) { const r = 0.42 + rnd() * 0.4, g = leafy(r, rnd() * 9); const P = at(s, w); g.translate(P[0], z + 0.6 + r * 0.4, -P[1]); put(g, ["#3f7a2e", "#5a9138", "#2f6427", "#79a845"][Math.floor(rnd() * 4)]); }
      const u: U = { uGrow: { value: 0 }, uCut: { value: 999 }, uLift: { value: 0 }, uB0: { value: -1 }, uB1: { value: -1 }, uBk: { value: 0 }, uBc: { value: this.cHi }, uJ: { value: 0 } }; const { head, drop, fin } = this.towerShader(); const h2 = "attribute float aD;varying float vD;attribute float aL;varying float vL;uniform float uJ;" + head, dv = drop + "vD=aD;vL=aL;", cut = "if(1.-abs(vL-.5)*2.>uJ*1.02)discard;";
      const m = fin(this.std({ vertexColors: true, roughness: 0.62 }, dv, `${cut}vec3 glow=diffuseColor.rgb*vec3(1.,.80,.55)*vD*(.06+uEve*.8+uNight*1.5)+vec3(1.,.8,.45)*smoothstep(.10,0.,uJ*1.02-(1.-abs(vL-.5)*2.))*step(uJ,.999)*1.4;`, u, h2, "br"));
      const o = this.mesh(mergeGeometries(gs)!, m); o.customDepthMaterial = this.depth(drop + "vL=aL;", "attribute float aL;varying float vL;uniform float uJ;" + head.replace("varying vec2 vUv;varying float vS;varying vec3 vN;varying vec3 vWp;", ""), u, "if(vK<=.02||vR>0.)discard;" + cut); this.br.push({ g: o, u, b, mid: [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z] });
    }
  }
  /** tầng đầu tiên của từng khối (trừ khối đáy) — khớp công thức b trong towerShader */
  blockTops(N: number) { return Array.from({ length: NB - 1 }, (_, i) => Math.ceil(((i + 1) * (N + 1)) / NB)); }
  /** trục cạnh dài + nửa bề ngang của toà, cho các kiểu mọc nhà / mở tầng */
  axis(t: Tower): U { const P = (t.foot ?? this.pl.footprint).map((q) => towerPt(t, q)); const c = [0, 1].map((i) => (Math.min(...P.map((q) => q[i])) + Math.max(...P.map((q) => q[i]))) / 2); const b = rad(t.b), A = [[Math.sin(b), Math.cos(b)], [Math.cos(b), -Math.sin(b)]].map((v) => { const d = P.map((q) => (q[0] - c[0]) * v[0] + (q[1] - c[1]) * v[1]); return { v, w: Math.max(...d) - Math.min(...d) }; }).sort((x, y) => y.w - x.w);
    return { uFa: { value: 0 }, uMode: { value: 0 }, uCutM: { value: 0 }, uN: { value: t.floors }, uHw: { value: A[1].w / 2 }, uAx: { value: new THREE.Vector4(c[0], -c[1], A[0].v[0], -A[0].v[1]) } }; }
  /** hiện dần: ghi độ sâu trước rồi mới tô mờ, nhờ vậy không nhìn xuyên vào ruột nhà */
  preDepth(g: THREE.BufferGeometry, o: THREE.Mesh, u: U, grp: THREE.Object3D) {
    const { head, drop } = this.towerShader(); const m = this.depth(drop, head.replace("varying vec2 vUv;varying float vS;varying vec3 vN;varying vec3 vWp;", ""), u, "if(vK<=.001||vR>0.)discard; ");
    m.colorWrite = false; m.transparent = true; m.side = THREE.DoubleSide; m.polygonOffset = true; m.polygonOffsetFactor = 1; m.polygonOffsetUnits = 2; const p = this.mesh(g, m, false, false, grp); p.renderOrder = 5; p.visible = false; this.fades.push({ o, p, u });
  }
  towerShader() {
    const head = "attribute float aF;varying float vF;varying vec2 vUv;varying float vS;varying vec3 vN;varying vec3 vWp;varying float vK;varying float vR;varying float vB;varying float vNy;uniform float uGrow,uCut,uLift,uB0,uB1,uBk,uMode,uCutM,uN,uHw,uFa;uniform vec4 uAx;uniform vec3 uBc;";
    // uMode theo RISE, uCutM theo CUTS; uAx = tâm toà (xz) + hướng cạnh dài; vR > 0: chưa hiện tới; vB > 0: còn là khối trắng; aF lẻ .25 = nắp khối (chỉ hiện lúc đang ghép)
    const drop = `{float y0=transformed.y,w=clamp(uGrow/(uN+6.),0.,1.),top=uN*${FH}+14.,fl=floor(aF+.01),b=min(${NB - 1}.,floor(fl*${NB}./(uN+1.))),hb=(uN+1.)*${FH}/${NB}.;vec2 c0=uAx.xy,ax=uAx.zw;vK=step(.001,w);vR=-99.;vB=-1.;vNy=abs(normal.y);
    if(uMode<.5){float j=clamp((w-b*.16)/.36,0.,1.);transformed.y+=pow(1.-j,2.6)*62.;vK=min(1.,j*5.);}
    else if(uMode<1.5){float e=w*w*(3.-2.*w);transformed.y-=(1.-e)*(top+2.);}
    else if(uMode<2.5){float off=0.,low=0.,e=1.;for(int i=0;i<${NB};i++){float m=float(i);if(m>b+.5)break;e=clamp((w-m*.185)/.26,0.,1.);e=e*e*(3.-2.*e);low=off;off+=(1.-e)*hb;}transformed.y-=off;vK=step(.001,e);if(e<.999&&b>.5)vR=b*hb-low-transformed.y;}
    else if(uMode<3.5){vK=1.;vR=y0-w*top;}
    else if(uMode<4.5){float j=clamp((w-b*.16)/.36,0.,1.),q=pow(1.-j,2.6);transformed.xz+=ax*(mod(b,2.)*2.-1.)*q*46.;transformed.y+=smoothstep(0.,.3,q)*2.6;vK=min(1.,j*4.);}
    else if(uMode<5.5){float off=0.;for(int i=1;i<${NB};i++){float m=float(i);if(m>b+.5)break;float e=clamp((w-.12-m*.1)/.44,0.,1.);off+=1.-e*e*(3.-2.*e);}transformed.y+=off*6.;vK=clamp((w-b*.04)/.16,0.,1.);}
    else if(uMode<6.5){float e=clamp(w/.5,0.,1.);e=e*e*(3.-2.*e);transformed.y-=(1.-e)*(top+2.);vB=y0-clamp((w-.44)/.56,0.,1.)*top;}
    else {vK=smoothstep(0.,1.,(w*(top+34.)-y0)/34.);}
    if(fract(aF+.01)>.1&&(w>.999||(uMode>.5&&uMode<1.5)||(uMode>2.5&&uMode<3.5)||uMode>5.5))vK=0.;
    float up=step(uCut,aF),n=uLift;
    if(up>.5&&n>0.){float e=n*n*(3.-2.*n);
      if(uCutM<.5){transformed.y+=n*n*150.+n*(aF-uCut)*2.2;vK=min(vK,1.-smoothstep(.45,1.,n));}
      else if(uCutM<1.5){transformed.y+=smoothstep(0.,.22,n)*5.;transformed.xz+=ax*e*130.;vK=min(vK,1.-smoothstep(.62,1.,n));}
      else if(uCutM<2.5){vec2 pr=vec2(-ax.y,ax.x)*sign(uHw);float s=dot(transformed.xz-c0,pr)-abs(uHw),yy=transformed.y-uCut*${FH},a=e*1.75;transformed.xz+=pr*(s*cos(a)+yy*sin(a)-s);transformed.y=uCut*${FH}-s*sin(a)+yy*cos(a);vK=min(vK,1.-smoothstep(.6,1.,n));}
      else{float id=floor((uN-aF)/max(1.,uN-uCut)*3.99)/3.,j=clamp(n*2.1-id*1.1,0.,1.);transformed.y+=j*j*64.;vK=min(vK,1.-smoothstep(.3,.95,j));}}
    vF=aF;}`;
    const disc = "if(vK<=.001||vR>0.)discard;if(uFa<.5&&vK<.98&&fract(sin(dot(floor(gl_FragCoord.xy),vec2(12.9898,78.233)))*43758.5453)>vK*1.2)discard;";
    const fin = (m: THREE.MeshStandardMaterial) => { const o = m.onBeforeCompile; m.onBeforeCompile = (s, r) => { o(s, r); s.fragmentShader = s.fragmentShader.replace("#include <clipping_planes_fragment>", `#include <clipping_planes_fragment>\n${disc}`).replace("#include <opaque_fragment>", "outgoingLight+=glow;{float b=step(uB0-.01,vF)*step(vF,uB1+.01)*uBk;outgoingLight=mix(outgoingLight,outgoingLight*.45+uBc*.75,b*.75);}outgoingLight+=uBc*(exp(min(vR,0.)/1.5)*2.2+(vB>0.?exp(-vB/.7)*1.6:0.));if(uFa>.5)diffuseColor.a=vK;\n#include <opaque_fragment>").replace("#include <lights_physical_fragment>", "if(vB>0.){diffuseColor.rgb=vec3(.74,.77,.80);roughnessFactor=.9;glow=vec3(0.);}\n#include <lights_physical_fragment>"); }; return m; };
    return { head, drop, disc, fin };
  }
  /** bến thuyền: mái cong xếp lớp, cầu tàu, thuyền neo; thêm hai thuyền chạy dọc sông có vệt nước */
  buildMarina() {
    const boat = (s: number) => { const g: THREE.BufferGeometry[] = []; const hl: P2[] = [[-5.2, -1.5], [2.5, -1.6], [5, -0.9], [6.8, 0], [5, 0.9], [2.5, 1.6], [-5.2, 1.5]]; g.push(paint(extr(hl, 0.15, 1.0), "#fdfdfb"), paint(extr(grown(hl, -0.25), 1.15, 0.08), "#b98a58"), paint(extr([[-2.6, -1.1], [1.8, -1.1], [2.8, 0], [1.8, 1.1], [-2.6, 1.1]], 1.2, 0.95), "#24333f"), paint(extr([[-3.2, -1.25], [1.6, -1.2], [2.4, 0], [1.6, 1.2], [-3.2, 1.25]], 2.15, 0.14), "#ffffff")); const o = mergeGeometries(g)!; o.scale(s, s, s); return o; };
    const bm = () => { const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.4, transparent: true }); m.userData.fade = true; return m; };
    const mr = this.site.marina; if (mr) { const b = rad(mr.b), ux = Math.sin(b), uy = Math.cos(b), vx = uy, vy = -ux; const at = (a: number, d: number): P2 => [mr.c[0] + ux * a + vx * d, mr.c[1] + uy * a + vy * d]; // a dọc bờ, d ra sông
      const gs: THREE.BufferGeometry[] = []; const bx = (a0: number, d0: number, a1: number, d1: number, z0: number, h: number, c: string) => gs.push(paint(extr(ccw([at(a0, d0), at(a1, d0), at(a1, d1), at(a0, d1)]), z0, h), c));
      const canopy = (a: number, d: number, R: number, w: number, z: number, h0: number, h1: number) => { const N = 22, I: P2[] = [], O: P2[] = []; for (let i = 0; i <= N; i++) { const th = h0 + ((h1 - h0) * i) / N, wd = w * Math.pow(Math.sin(((i + 0.8) / (N + 1.6)) * Math.PI), 0.45); O.push(at(a + Math.sin(th) * (R + wd / 2), d + Math.cos(th) * (R + wd / 2))); I.unshift(at(a + Math.sin(th) * (R - wd / 2), d + Math.cos(th) * (R - wd / 2))); } gs.push(paint(extr(ccw([...O, ...I]), z, 0.28), "#fffdf8")); for (const i of [4, 11, 18]) { const th = h0 + ((h1 - h0) * i) / N; const P = at(a + Math.sin(th) * R, d + Math.cos(th) * R), c = new THREE.CylinderGeometry(0.1, 0.12, z, 6); c.translate(P[0], z / 2, -P[1]); gs.push(paint(c, "#d8c7a8")); } };
      bx(-22, 13, 22, 16.5, 0.55, 0.3, "#b58a5c"); bx(-2, -4, 2, 13.2, 0.5, 0.3, "#b58a5c"); for (const a of [-20, -8, 4, 16]) bx(a, 16, a + 1.6, 29, 0.5, 0.28, "#b58a5c");
      canopy(0, -16, 14, 4.6, 5.2, -0.95, -0.05); canopy(3, -16, 14, 4.6, 4.7, 0.1, 1.0); canopy(-2, -14, 20, 4.8, 4.2, -0.85, -0.12); canopy(4, -14, 20, 4.8, 3.9, 0.0, 0.8); canopy(0, -13, 26, 5, 3.4, -0.72, 0.02); canopy(5, -13, 26, 5, 3.2, 0.12, 0.66);
      this.mesh(mergeGeometries(gs)!, bm()).renderOrder = 2; [-15.5, -3.2, 8.8, 20.6].forEach((a, i) => { const g = boat(0.95 + (i % 2) * 0.25); g.rotateY(Math.atan2(vy, vx)); const P = at(a, 23); g.translate(P[0], 0, -P[1]); this.mesh(g, bm()).renderOrder = 2; }); }
    if (this.site.flow) { const wk = new THREE.PlaneGeometry(46, 17, 1, 1); wk.rotateX(-Math.PI / 2); wk.translate(-21, 0.3, 0);
      for (let i = 0; i < 3; i++) { const g = new THREE.Group(); this.mesh(boat(1.25), bm(), true, true, g).renderOrder = 3; const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { ...this.U }, vertexShader: "varying vec2 vU;void main(){vU=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}", fragmentShader: `${NOISE}uniform float uT,uK3,uNight;varying vec2 vU;void main(){float x=1.-vU.x;float y=abs(vU.y-.5)*2.;float n=fbm(vec2(vU.x*22.+uT*2.,vU.y*12.));float arm=exp(-pow((y-x*.92)*(9.-5.*x),2.));float core=exp(-pow(y*7.,2.))*exp(-x*3.);float a=(arm*.8+core*.9)*(.35+.9*n)*pow(1.-x,1.1)*smoothstep(0.,.05,x+.03);gl_FragColor=vec4(mix(vec3(.93,.98,1.),vec3(.4,.5,.7),uNight),a*uK3);}` }); const o = new THREE.Mesh(wk, m); o.frustumCulled = false; o.renderOrder = 2; g.add(o); this.vector.add(g); this.boats.push(g); } }
  }
  /** một tầng thật theo bản vẽ: sàn gạch, sàn gỗ phòng ngủ, tường, nội thất, lớp phủ căn không chọn */
  buildPlan() {
    const G = (this.plan = new THREE.Group()); const p = this.pl; const M = (c: string, r = 0.8, o: any = {}) => new THREE.MeshStandardMaterial({ color: c, roughness: r, ...o });
    this.mesh(extr(grown(p.footprint, 0.35), -0.2, 0.36), this.std({ roughness: 0.45 }, "vP=position;", `{vec2 q=fract(vP.xz/.9);float l=min(min(q.x,1.-q.x),min(q.y,1.-q.y));diffuseColor.rgb=vec3(.80,.79,.77)*(.88+.12*smoothstep(0.,.035,l))*(.95+.08*h21(floor(vP.xz/.9)));}`, {}, "varying vec3 vP;", "ti"), true, true, G);
    this.mesh(mergeGeometries(p.wood.map((w) => flat(w.o, 0.19)))!, this.std({ roughness: 0.5 }, "vP=position;", `{float r=floor(vP.z/.2);vec2 q=vec2(vP.x/1.5+h21(vec2(r,3.))*5.,r);float t=h21(floor(q));diffuseColor.rgb=mix(vec3(.50,.29,.14),vec3(.72,.47,.25),t)*(.9+.2*fbm(vP.xz*vec2(2.,22.)));}`, {}, "varying vec3 vP;", "wo"), false, true, G);
    const wl: THREE.BufferGeometry[] = []; for (const w of p.walls) { wl.push(paint(extr(w.o, 0.16, 2.35, w.h), "#f6f3ee")); wl.push(paint(flat(w.o, 2.53, w.h), "#2e3640")); } this.mesh(mergeGeometries(wl)!, M("#fff", 0.9, { vertexColors: true, side: THREE.DoubleSide }), true, true, G);
    const gl: THREE.BufferGeometry[] = [], fu: THREE.BufferGeometry[] = []; for (const b of p.balconies) { const r: P2[] = [[b[0], b[1]], [b[2], b[1]], [b[2], b[3]], [b[0], b[3]]]; gl.push(paint(extr(ccw(r), 0.16, 1.05, [grown(r, -0.07)]), "#bfe3f2")); fu.push(paint(flat(ccw(r), 0.2), "#9b7a57")); const x = Math.max(b[0], b[2]) - 0.6, y = (b[1] + b[3]) / 2; const s = new THREE.IcosahedronGeometry(0.5, 1); s.translate(x, 0.8, -y); fu.push(paint(s, "#4f8a3a"), paint(boxG(x - 0.35, y - 0.35, x + 0.35, y + 0.35, 0.2, 0.55), "#e9e4da")); }
    this.mesh(mergeGeometries(gl)!, M("#fff", 0.1, { vertexColors: true, transparent: true, opacity: 0.45 }), false, false, G);
    const B = (a: number, b: number, c: number, d: number, z0: number, z1: number, k: string) => { if (Math.abs(c - a) > 0.02 && Math.abs(d - b) > 0.02) fu.push(paint(boxG(a, b, c, d, z0 + 0.18, z1 + 0.18), k)); }; const acc = ["#2f5d8a", "#b5793e", "#5f7f6b", "#8b5a6b"];
    p.furniture.forEach((f, i) => {
      const k = f[0] as string; let [x0, y1, x1, y0] = f.slice(1, 5) as number[]; if (x0 > x1) [x0, x1] = [x1, x0]; if (y0 > y1) [y0, y1] = [y1, y0]; const o = f[5] as string; const w = x1 - x0, h = y1 - y0, c = acc[i % 4];
      if (k === "bed") { // đầu giường ở phía o; chăn phủ 60% phía chân
        const s = (a: number, b: number, q0: number, q1: number, z0: number, z1: number, col: string) => { const X = (u: number) => (o === "l" ? x0 + u * w : o === "r" ? x1 - u * w : 0), Y = (u: number) => (o === "u" ? y1 - u * h : o === "d" ? y0 + u * h : 0); if (o === "l" || o === "r") B(X(a), y0 + q0 * h, X(b), y0 + q1 * h, z0, z1, col); else B(x0 + q0 * w, Y(a), x0 + q1 * w, Y(b), z0, z1, col); };
        s(-0.05, 1, 0, 1, 0, 0.3, "#7a5638"); s(0, 0.99, 0.02, 0.98, 0.3, 0.56, "#fbfaf7"); s(0.38, 1, 0, 1, 0.5, 0.62, c); s(0.3, 0.4, 0, 1, 0.52, 0.64, "#efe7da"); s(0.05, 0.24, 0.08, 0.46, 0.56, 0.72, "#ffffff"); s(0.05, 0.24, 0.54, 0.92, 0.56, 0.72, "#ffffff"); s(-0.09, -0.02, -0.12, 1.12, 0, 1.05, "#8a6242"); s(0, 0.2, -0.3, -0.06, 0, 0.45, "#a67c52"); s(0, 0.2, 1.06, 1.3, 0, 0.45, "#a67c52");
      } else if (k === "sofa") { const D = 0.85; const lft = o === "l"; if (w > 2.4) { B(x0, y0, x1, y1, 0, 0.03, "#d8cdbb"); } const sx = lft ? x0 : x1 - D; B(sx, y0, sx + D, y1, 0.05, 0.42, "#c9b79c"); B(lft ? x0 : x1 - 0.22, y0, lft ? x0 + 0.22 : x1, y1, 0.4, 0.82, "#b9a588"); if (w > 2.4) { B(lft ? x0 + D : x0 + w * 0.35, y1 - D, lft ? x0 + w * 0.65 : x1 - D, y1, 0.05, 0.42, "#c9b79c"); B(x0 + w * 0.48, y0 + h * 0.25, x0 + w * 0.74, y0 + h * 0.6, 0.25, 0.34, "#5a4636"); } else B(lft ? x1 + 0.5 : x0 - 1.1, y0 + h * 0.2, lft ? x1 + 1.1 : x0 - 0.5, y0 + h * 0.8, 0.25, 0.34, "#5a4636"); for (const u of [0.18, 0.5, 0.78]) B(lft ? x0 + 0.2 : x1 - 0.4, y0 + u * h - 0.2, lft ? x0 + 0.4 : x1 - 0.2, y0 + u * h + 0.2, 0.42, 0.78, c);
      } else if (k === "table") { const hz = w > h; const m = hz ? [0.02, 0.24] : [0.24, 0.02]; B(x0 + w * m[0], y0 + h * m[1], x1 - w * m[0], y1 - h * m[1], 0.68, 0.76, "#8a5f3b"); B(x0 + w * 0.42, y0 + h * 0.42, x1 - w * 0.42, y1 - h * 0.42, 0, 0.68, "#5e4330"); const n = Math.max(2, Math.round((hz ? w : h) / 0.8)); for (let q = 0; q < n; q++) { const u = (q + 0.5) / n; for (const e of [0, 1]) { const cx = hz ? x0 + u * w : e ? x1 - 0.22 : x0 + 0.22, cy = hz ? (e ? y1 - 0.22 : y0 + 0.22) : y0 + u * h; B(cx - 0.22, cy - 0.22, cx + 0.22, cy + 0.22, 0.38, 0.47, "#e9dfcf"); if (hz) B(cx - 0.22, e ? cy + 0.18 : cy - 0.24, cx + 0.22, e ? cy + 0.24 : cy - 0.18, 0.4, 0.92, "#d8cab4"); else B(e ? cx + 0.18 : cx - 0.24, cy - 0.22, e ? cx + 0.24 : cx - 0.18, cy + 0.22, 0.4, 0.92, "#d8cab4"); } }
      } else { B(x0, y0, x1, y1, 0, 0.86, k === "island" ? "#3d4a57" : "#dcd3c4"); B(x0 - 0.04, y0 - 0.04, x1 + 0.04, y1 + 0.04, 0.86, 0.92, "#fdfcfa"); if (w > h) B(x0 + w * 0.15, y0 + h * 0.25, x0 + w * 0.32, y1 - h * 0.25, 0.9, 0.94, "#22272c"); else B(x0 + w * 0.25, y0 + h * 0.4, x1 - w * 0.25, y0 + h * 0.52, 0.9, 0.94, "#22272c"); }
    });
    this.mesh(mergeGeometries(fu)!, M("#fff", 0.75, { vertexColors: true }), true, true, G);
    for (const un of p.units) { const o = ccw(un.pts); const fill = this.mesh(extr(o, 0.2, 2.42), new THREE.MeshStandardMaterial({ color: "#f3f6fa", transparent: true, opacity: 0, roughness: 1, depthWrite: false }), false, false, G); const line = this.mesh(ribbon(o, 0.42, 2.62, true), new THREE.MeshBasicMaterial({ color: this.theme.hi, transparent: true, opacity: 0, toneMapped: false, side: THREE.DoubleSide }), false, false, G); fill.renderOrder = 5; line.renderOrder = 6; const len = o.reduce((s, a, i) => { const b = o[(i + 1) % o.length]; return s + Math.hypot(b[0] - a[0], b[1] - a[1]); }, 0);
      const um = (g: THREE.BufferGeometry, f: string, u: U, side: THREE.Side) => { const m = this.mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side, uniforms: { uT: this.U.uT, uP: { value: 0 }, uA: { value: 1 }, uC: { value: this.cMain }, uH: { value: this.cHi }, ...u }, vertexShader: "varying vec2 vU;varying vec3 vP;varying vec3 vN;uniform float uP;uniform float uUp;void main(){vU=uv;vP=position;vN=normal;vec3 q=position;if(uUp>.5)q.y=.2+(q.y-.2)*uP;gl_Position=projectionMatrix*modelViewMatrix*vec4(q,1.);}", fragmentShader: `uniform float uT,uP,uA,uL;uniform vec3 uC,uH;varying vec2 vU;varying vec3 vP;varying vec3 vN;void main(){${f}}` }), false, false, G); return m; };
      const run = um(ribbon(o, 0.55, 2.66, true), "float s=vU.x/uL,d=(uP*1.02-s);if(d<0.)discard;float hd=exp(-pow(d*uL/1.6,2.)),r=exp(-pow((fract(s-uT*.22)-.5)*16.,2.));gl_FragColor=vec4(uH*(1.+hd*2.5+r*1.6),uA);", { uL: { value: len }, uUp: { value: 0 } }, THREE.DoubleSide); run.renderOrder = 7;
      const box = um(extr(grown(o, 0.05), 0.2, 2.5), "float e=smoothstep(.55,1.,vP.y/2.7);float t=abs(vN.y);gl_FragColor=vec4(mix(uC,uH,e*.25*(1.-t))*1.05,(mix(.80,.62,t)+e*.12*(1.-t))*uA);", { uUp: { value: 1 } }, THREE.DoubleSide); box.renderOrder = 6;
      this.unitM.push({ id: un.id, fill, line, box, run }); }
    this.vector.add(G); G.visible = false;
  }
  placePlan(t: Tower, floor: number) { const b = rad(t.b), s = t.flip ? -1 : 1, ux = Math.sin(b) * s, uy = Math.cos(b) * s; this.plan.matrixAutoUpdate = false; this.plan.matrix.set(ux * t.sx, 0, uy, t.c[0], 0, 1, 0, floor * FH, -uy * t.sx, 0, ux, -t.c[1], 0, 0, 0, 1); this.plan.matrixWorldNeedsUpdate = true; }
  buildCars() {
    const rnd = mulberry(3), c = this.site.center; const cum = (p: P2[]) => { const o = [0]; for (let i = 1; i < p.length; i++) o.push(o[i - 1] + Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1])); return o; };
    for (const r of this.site.roads) { const v = { motorway: 20, secondary: 11, tertiary: 9, residential: 7 }[r.c]; if (!v || r.p.every((q) => Math.hypot(q[0] - c[0], q[1] - c[1]) > 800)) continue; const k = cum(r.p), L = k[k.length - 1]; if (L < 60) continue; const n = Math.ceil(L / (r.c === "motorway" ? 42 : 90)); for (let i = 0; i < n; i++) this.carPath.push({ p: r.p, cum: k, off: rnd() * L, v: v * (0.85 + rnd() * 0.3), dir: r.c === "residential" && rnd() < 0.5 ? -1 : 1, w: r.w }); }
    const lo = boxG(-2.1, -0.9, 2.1, 0.9, 0.3, 0.95), hi = boxG(-1.3, -0.8, 0.9, 0.8, 0.95, 1.5); const g = mergeGeometries([paint(lo, "#ffffff"), paint(hi, "#2b3440"), paint(boxG(2.08, -0.8, 2.16, -0.4, 0.55, 0.8), "#fffbe0"), paint(boxG(2.08, 0.4, 2.16, 0.8, 0.55, 0.8), "#fffbe0")])!;
    const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.35, metalness: 0.2 }); const im = (this.cars = new THREE.InstancedMesh(g, m, Math.max(1, this.carPath.length))); const col = ["#ffffff", "#e8e8e8", "#c0392b", "#2c3e50", "#95a5a6", "#f1c40f", "#34495e", "#ffffff"]; this.carPath.forEach((_, i) => im.setColorAt(i, new THREE.Color(col[Math.floor(rnd() * 8)]))); im.castShadow = true; im.frustumCulled = false; this.vector.add(im);
    // đèn đường: quầng sáng cộng màu trên mặt đường
    const spots: THREE.Vector3[] = []; for (const r of this.site.roads) { if (!["secondary", "motorway", "tertiary", "residential"].includes(r.c)) continue; const k = cum(r.p), L = k[k.length - 1]; for (let s = 10; s < L; s += 26) { let i = 1; while (k[i] < s) i++; const u = (s - k[i - 1]) / (k[i] - k[i - 1]); const x = r.p[i - 1][0] + (r.p[i][0] - r.p[i - 1][0]) * u, y = r.p[i - 1][1] + (r.p[i][1] - r.p[i - 1][1]) * u; if (Math.hypot(x - c[0], y - c[1]) < 900) spots.push(V(x, y, 0.62)); } }
    const q = new THREE.PlaneGeometry(26, 26); q.rotateX(-Math.PI / 2); const lm = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: this.U, vertexShader: "varying vec2 vU;void main(){vU=uv*2.-1.;gl_Position=projectionMatrix*modelViewMatrix*instanceMatrix*vec4(position,1.);}", fragmentShader: "uniform float uNight,uCtx;varying vec2 vU;void main(){float r=length(vU);float a=pow(max(0.,1.-r),2.2)*.55+smoothstep(.07,.0,r)*2.;gl_FragColor=vec4(vec3(1.,.68,.34)*a*uNight*uCtx,1.);}" });
    this.lamps = new THREE.InstancedMesh(q, lm, spots.length); spots.forEach((s, i) => this.lamps.setMatrixAt(i, new THREE.Matrix4().makeTranslation(s.x, s.y, s.z))); this.lamps.frustumCulled = false; this.lamps.renderOrder = 3; this.vector.add(this.lamps);
  }
  buildFx() {
    const z = this.site.zone, lot = this.site.lots[0].pts, c = this.site.center; const hi = this.cHi, mn = this.cMain;
    const mk = (g: THREE.BufferGeometry, frag: string, u: U, add = false) => { const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, depthTest: true, toneMapped: false, side: THREE.DoubleSide, blending: add ? THREE.AdditiveBlending : THREE.NormalBlending, uniforms: { uT: this.U.uT, uP: { value: 0 }, uA: { value: 1 }, uC: { value: mn }, uH: { value: hi }, ...u }, vertexShader: "varying vec2 vU;varying vec3 vW;void main(){vU=uv;vW=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}", fragmentShader: `${NOISE}uniform float uT,uP,uA,uL,uW;uniform vec3 uC,uH;varying vec2 vU;varying vec3 vW;void main(){${frag}}` }); const o = this.mesh(g, m, false, false, this.sc); o.renderOrder = 4; return o; };
    const len = (p: P2[]) => p.reduce((s, q, i) => { const n = p[(i + 1) % p.length]; return s + Math.hypot(n[0] - q[0], n[1] - q[1]); }, 0);
    if (z.length) {
      const R = Math.max(...z.map((q) => Math.hypot(q[0] - c[0], q[1] - c[1])));
      this.zone = mk(flat(z, 0.9), `vec2 q=vW.xz-vec2(${c[0].toFixed(1)},${(-c[1]).toFixed(1)});float d=length(q)/${R.toFixed(1)}+(fbm(vW.xz*.018)-.5)*.35;float k=smoothstep(uP*1.35,uP*1.35-.10,d);float ed=smoothstep(.12,0.,abs(d-uP*1.35))*step(uP,.99);float g=fbm(vW.xz*.03+uT*.1);float sp=step(.93,h21(floor(vW.xz/3.)))*(.5+.5*sin(uT*4.+h21(floor(vW.xz/3.))*40.));gl_FragColor=vec4(mix(uC*.8,uC*1.5,g)+uH*ed*1.2+sp*.25,(k*(.46+.1*g)+ed*.4)*uA);`, {});
      this.zoneL = mk(ribbon(z, 17, 1.2, true), `float s=vU.x/uL;float a=step(s,uP);float w=abs(vU.y);float core=smoothstep(.34,.26,w),gl=pow(max(0.,1.-w),2.);float hd=exp(-pow((s-uP)*uL/40.,2.));float run=exp(-pow(fract(s*2.-uT*.35)-.5,2.)*220.);gl_FragColor=vec4(mix(uH,vec3(1.),core*.45+run*.6)*(1.2+hd*3.),(core+gl*.5+hd*gl)*a*uA);`, { uL: { value: len(z) } });
    }
    this.lotF = mk(flat(lot, 0.95), `float n=fract((vW.x+vW.z)/9.-uT*.25);gl_FragColor=vec4(mix(uC,uH,smoothstep(.45,.5,n)*.25),(.34+.12*smoothstep(.45,.5,n))*uA*uP);`, {});
    this.lotL = mk(ribbon(lot, 4.2, 1.3, true), `float s=vU.x/uL;float d=smoothstep(.0,.06,fract(vU.x/14.-uT*.5))*smoothstep(.68,.62,fract(vU.x/14.-uT*.5));float w=abs(vU.y);float core=smoothstep(.55,.42,w);gl_FragColor=vec4(uH*(1.5+pow(max(0.,1.-w),2.)),(core*d+pow(max(0.,1.-w),2.)*.35)*step(s,uP)*uA);`, { uL: { value: len(lot) } });
    const rg = new THREE.PlaneGeometry(this.site.flashSize ?? 1200, this.site.flashSize ?? 1200); rg.rotateX(-Math.PI / 2); rg.translate(c[0], 1.6, -c[1]); this.ring = mk(rg, `float r=length(vU*2.-1.);float k=uP;float a=exp(-pow((r-k)*60.,2.))*(1.-k)*1.1+exp(-pow(max(0.,k-r)*7.,2.))*step(r,k)*(1.-k)*.28+exp(-r*r*140.)*(1.-smoothstep(0.,.45,k))*1.6*step(.001,k);gl_FragColor=vec4(mix(uH,vec3(1.),.25)*a*1.5,a*uA);`, {}, true);
    // rèm sáng: vách ánh sáng dựng đứng quanh ranh lô, tan dần lên cao
    { const q = ccw(lot), pos: number[] = [], uv: number[] = [], ix: number[] = []; let acc = 0; const HC = Math.max(70, Math.sqrt(Math.abs(signed(lot))) * 0.9); q.forEach((a, i) => { const b = q[(i + 1) % q.length], L = Math.hypot(b[0] - a[0], b[1] - a[1]), o = pos.length / 3; pos.push(a[0], 0.5, -a[1], b[0], 0.5, -b[1], b[0], HC, -b[1], a[0], HC, -a[1]); uv.push(acc, 0, acc + L, 0, acc + L, 1, acc, 1); ix.push(o, o + 1, o + 2, o, o + 2, o + 3); acc += L; });
      const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(ix);
      this.curt = mk(g, `float y=vU.y/max(uP,.001);if(y>1.)discard;float st=.55+.45*vn(vec2(vU.x*.35,uT*.5))+.5*pow(vn(vec2(vU.x*1.3+3.,uT*.9)),4.);float a=pow(1.-y,1.7)*st;float ed=exp(-pow((1.-y)*14.,2.));gl_FragColor=vec4(mix(uC*1.2,uH*1.5,pow(1.-y,3.))+uH*ed*.8,(a*.62+ed*.5)*uA);`, {}); this.curt.renderOrder = 5; }
    // đường lớn sáng vàng chạy về dự án
    if (this.site.lead) { const p = this.site.lead, L = p.reduce((s, q, i) => s + (i ? Math.hypot(q[0] - p[i - 1][0], q[1] - p[i - 1][1]) : 0), 0); this.leadM = mk(ribbon(p, 26, 1.1), `float s=vU.x/uL,w=abs(vU.y),d=(uP*1.03-s)*uL;float on=smoothstep(0.,10.,d);float core=smoothstep(.36,.28,w),gl=pow(max(0.,1.-w),2.2),hd=exp(-pow(d/34.,2.)),run=exp(-pow((fract(vU.x/260.-uT*.75)-.5)*9.,2.));gl_FragColor=vec4(mix(vec3(1.,.72,.10),vec3(1.,.95,.72),core*.45+run*.4*core)*(1.15+hd*2.2),(core+gl*.5+hd*gl)*on*uA);`, { uL: { value: L } }); }
    if (this.site.flow) { const p = this.site.flow; const L = p.reduce((s, q, i) => s + (i ? Math.hypot(q[0] - p[i - 1][0], q[1] - p[i - 1][1]) : 0), 0);
      this.flowM = mk(ribbon(p, 58, 1.0), `float s=vU.x/uL;float w=abs(vU.y);float bend=vU.y+.16*sin(vU.x*.021-uT*1.6)+.08*sin(vU.x*.055-uT*2.9);float d=(uP*1.12-s)*uL;float on=smoothstep(0.,14.,d);float tail=mix(.42,1.,exp(-max(d,0.)/420.));float hd=exp(-pow(d/38.,2.));
      float st=0.;for(int i=0;i<4;i++){float fi=float(i);float y=(fi-1.5)*.36+.07*sin(vU.x*.03+fi*2.1-uT*1.2);float k=exp(-pow((bend-y)*(13.+fi*3.),2.));float dash=smoothstep(.15,.6,fbm(vec2(vU.x*.02-uT*(1.6+fi*.35)+fi*9.,fi*3.7)));st+=k*dash;}
      float body=pow(max(0.,1.-w),1.3);float sp=step(.985,h21(floor(vec2(vU.x*.5-uT*14.,vU.y*22.))))*body;vec3 c=mix(uC*1.15,uH,clamp(st*.75+hd,0.,1.));gl_FragColor=vec4(c*(1.+hd*2.2+st*.8+sp*2.),(body*.40+st*.75*body+hd*body*1.3+sp*.6)*on*tail*uA);`, { uL: { value: L } }); }
    // tia sáng: chạy theo viền vùng rồi rời viền, uốn cong hút về tâm lô
    if (z.length) { const N = 5200, K = 26, p = new Float32Array(N * 3), a = new Float32Array(N * 4); const cum = [0], q = [...z, z[0]]; for (let i = 1; i < q.length; i++) cum.push(cum[i - 1] + Math.hypot(q[i][0] - q[i - 1][0], q[i][1] - q[i - 1][1])); const rnd = mulberry(9);
      for (let i = 0; i < N; i++) { const s = (i % K) / K, L = (s + 0.002) * cum[cum.length - 1]; let j = 1; while (j < cum.length - 1 && cum[j] < L) j++; const u = (L - cum[j - 1]) / (cum[j] - cum[j - 1]); p.set([q[j - 1][0] + (q[j][0] - q[j - 1][0]) * u, 0, -(q[j - 1][1] + (q[j][1] - q[j - 1][1]) * u)], i * 3); a.set([s, Math.floor(i / K) / (N / K), rnd(), rnd()], i * 4); }
      const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(p, 3)); g.setAttribute("a", new THREE.BufferAttribute(a, 4));
      const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending, uniforms: { uP: { value: 0 }, uC: { value: hi }, uO: { value: V(c[0], c[1], 6) }, uS: { value: 4.2 } }, vertexShader: `attribute vec4 a;uniform float uP,uS;uniform vec3 uO;varying float vA;void main(){float st=a.x*.28;float hd=clamp((uP-st)/.62,0.,1.12);float k=hd-a.y*.20*(1.-smoothstep(.0,.1,.0));k=clamp(k,0.,1.);float e=k*k*(3.-2.*k);vec3 d=uO-position;vec3 s=vec3(-d.z,0.,d.x);vec3 q=position+d*e+s*sin(e*3.1416)*(.28+.18*sin(a.x*47.));q.y=8.+sin(e*3.1416)*90.;q+=(vec3(a.z,a.w,fract(a.z*7.3))-.5)*(5.+16.*a.y);vA=(1.-a.y)*step(.001,hd)*step(k,.995)*step(.0001,k)*(1.-smoothstep(1.,1.12,hd));vec4 mv=modelViewMatrix*vec4(q,1.);gl_Position=projectionMatrix*mv;gl_PointSize=uS*(2600./-mv.z)*(.55+(1.-a.y)*2.2)*(a.z*.7+.6);}`, fragmentShader: "uniform vec3 uC;varying float vA;void main(){float r=length(gl_PointCoord*2.-1.);float k=pow(max(0.,1.-r),2.);gl_FragColor=vec4(mix(uC,vec3(1.),k*.7)*k*vA*1.8,1.);}" });
      this.spark = new THREE.Points(g, m); this.spark.frustumCulled = false; this.spark.renderOrder = 8; this.sc.add(this.spark); }
    // mây trôi
    const cg = new THREE.PlaneGeometry(1, 1); cg.rotateX(-Math.PI / 2); const cm = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { uT: this.U.uT, uA: { value: 0 } }, vertexShader: "varying vec2 vU;varying float vI;void main(){vU=uv*2.-1.;vI=float(gl_InstanceID);gl_Position=projectionMatrix*modelViewMatrix*instanceMatrix*vec4(position,1.);}", fragmentShader: `${NOISE}uniform float uT,uA;varying vec2 vU;varying float vI;void main(){float r=length(vU);float n=fbm(vU*2.2+vI*13.7+uT*.03);float a=smoothstep(.38,.85,n+(1.-r)*.42-.12)*smoothstep(1.,.45,r);float sh=fbm(vU*2.2+vI*13.7+uT*.03+vec2(.12,.1));gl_FragColor=vec4(vec3(.80,.87,.95)*(1.05+(n-sh)*1.8),min(.97,a*.85*uA));}` });
    this.clouds = new THREE.InstancedMesh(cg, cm, 12); this.clouds.frustumCulled = false; this.clouds.renderOrder = 10; this.sc.add(this.clouds);
  }
  buildTexts(L: { text: string; at: P2; size: number; bearing: number; color?: string }[]) {
    for (const t of L) { const c = document.createElement("canvas"), g = c.getContext("2d")!; const F = "800 200px 'Be Vietnam Pro'"; g.font = F; const w = Math.ceil(g.measureText(t.text).width) + 80; c.width = w; c.height = 300; g.font = F; g.textBaseline = "middle"; g.textAlign = "center"; g.shadowColor = "rgba(0,10,30,.85)"; g.shadowBlur = 26; g.fillStyle = t.color ?? "#fff"; g.fillText(t.text, w / 2, 158); g.fillText(t.text, w / 2, 158);
      const x = new THREE.CanvasTexture(c); x.colorSpace = THREE.SRGBColorSpace; x.anisotropy = 16; const h = t.size, W2 = (h * w) / 300; const p = new THREE.PlaneGeometry(W2, h); p.rotateX(-Math.PI / 2); p.rotateY(-rad(t.bearing - 90)); p.translate(t.at[0], 2.2, -t.at[1]); const o = this.mesh(p, new THREE.MeshBasicMaterial({ map: x, transparent: true, depthWrite: false, toneMapped: false, opacity: 0, fog: false }), false, false, this.sc); o.renderOrder = 6; this.texts.push(o); }
  }

  render(s: SiteState) {
    const U = this.U, k3 = s.k3; applyCam3(this.cam, s.cam, s.w, s.h); rongMay(this.cam); U.uT.value = s.t; U.uK3.value = k3; U.uCtx.value = s.ctx; U.uDim.value = s.dim ?? 1;
    // --- ánh sáng theo giờ
    const K = this.look, td = s.tod, C = (a: string, b: string, c: string) => { const o = new THREE.Color(a), m = new THREE.Color(b), n = new THREE.Color(c); return td < 0.5 ? o.lerp(m, sm(0.05, 0.5, td)) : m.lerp(n, sm(0.5, 0.95, td)); };
    U.uZen.value.copy(C(K.sky.d[0], K.sky.e[0], K.sky.n[0])); U.uHor.value.copy(C(K.sky.d[1], K.sky.e[1], K.sky.n[1])).multiplyScalar(1 + 0.35 * sm(0.15, 0.5, td) * (1 - sm(0.55, 0.9, td))); U.uSunC.value.copy(C(K.sky.d[2], K.sky.e[2], K.sky.n[2])); const night = sm(0.55, 0.92, td); U.uNight.value = night; U.uEve.value = sm(0.15, 0.5, td) * (1 - night); U.uLit.value = sm(0.4, 0.95, td) * 0.5;
    const el = 50 - 41 * sm(0, 0.55, td), az = 215 + 55 * sm(0, 0.6, td); const sd = new THREE.Vector3(Math.sin(rad(az)) * Math.cos(rad(el)), Math.sin(rad(el)), -Math.cos(rad(az)) * Math.cos(rad(el))); U.uSunD.value.copy(sd);
    const mo = night > 0.02 ? sd.clone().lerp(new THREE.Vector3(-0.35, 0.8, 0.45), sm(0, 0.6, night)).normalize() : sd; const ct = V(s.cam.x, s.cam.y); const span = Math.min(620, Math.max(130, s.cam.d * 0.55));
    this.sun.position.copy(ct).addScaledVector(mo, 900); this.sun.target.position.copy(ct); this.sun.color.copy(C(...K.sun)); this.sun.intensity = 3.6 * (1 - 0.05 * sm(0.2, 0.55, td)) * (1 - 0.86 * night); const sc = this.sun.shadow.camera; sc.left = sc.bottom = -span; sc.right = sc.top = span; sc.near = 10; sc.far = 2200; sc.updateProjectionMatrix();
    this.hemi.color.copy(C(...K.hemi)); this.hemi.groundColor.copy(C("#7d8468", "#6b4a45", "#0d1428")); this.hemi.intensity = 1.1 - 0.2 * night;
    const fog = this.sc.fog as THREE.Fog; fog.color.copy(U.uHor.value); const fd = s.fogD ?? 0; fog.near = k3 < 0.05 ? 1e6 : Math.max(700 / Math.max(0.05, k3), fd * 1.15); fog.far = k3 < 0.05 ? 2e6 : Math.max(5200 / Math.max(0.05, k3), fd * 1.15 + 4500);
    this.sky.position.copy(this.cam.position); this.sky.scale.setScalar(this.cam.far * 0.9); this.r.toneMappingExposure = 0.86 + 0.25 * night;
    // --- lớp 3D
    this.vector.visible = k3 > 0.002 || s.ctx > 0.002; this.vector.traverse((o: any) => { if (o.material?.userData?.fade) o.material.opacity = k3; if (o.name === "ctx" || o.name === "tree") o.visible = s.ctx > 0.002; }); this.cars.visible = s.ctx > 0.4; this.lamps.visible = night > 0.01;
    this.tw.forEach((t, i) => { const T0 = this.site.towers[i]; const g = s.grow[i] ?? (T0.near ? (T0.floors + 6) * sm(0.15, 1, s.ctx) : 0); if (t.sign) { t.sign.visible = g >= T0.floors + 5 && !(s.cut && s.cut.tower === i && s.cut.lift > 0); const k = 0.95 + 0.5 * night + 0.25 * U.uEve.value; (t.sign.material as THREE.MeshBasicMaterial).color.setRGB(k, k * 0.95, k * 0.84); } t.g.visible = g > 0.001; t.u.uGrow.value = g; const c = s.cut && s.cut.tower === i && s.cut.lift > 0 ? s.cut : null; t.u.uCut.value = c ? c.floor : 999; t.u.uLift.value = c ? c.lift : 0; t.u.uMode.value = s.rise ?? 0; { const f = ([0, 4, 5, 7].includes(s.rise ?? 0) && g > 0 && g < T0.floors + 6) || (!!c && c.lift < 0.995); t.u.uFa.value = f ? 1 : 0; for (const q of this.fades) if (q.u === t.u) { q.p.visible = f; const m = q.o.material as THREE.Material; if (m.transparent !== f) { m.transparent = f; m.needsUpdate = true; } q.o.renderOrder = f ? 6 : 0; } } t.u.uCutM.value = s.cutMode ?? 0; { const a = t.u.uAx.value, f = rad(s.cam.bearing), hw = Math.abs(t.u.uHw.value); t.u.uHw.value = -a.w * Math.sin(f) - a.z * Math.cos(f) >= 0 ? hw : -hw; } const b = (s.band ?? []).find((q) => q.tower === i && q.k > 0); t.u.uB0.value = b ? b.f0 : -9; t.u.uB1.value = b ? b.f1 : -9; t.u.uBk.value = b ? b.k : 0; });
    this.br.forEach((q, i) => { const j = s.bridge?.[i] ?? 0; const c = s.cut && s.cut.lift > 0 && (s.cut.tower === q.b.a || s.cut.tower === q.b.b) && s.cut.floor <= q.b.f ? s.cut : null; q.g.visible = j > 0.001 && !(c && c.lift > 0.98); q.u.uGrow.value = 99; q.u.uJ.value = j; q.u.uCut.value = c ? c.floor : 999; q.u.uLift.value = c ? c.lift : 0; const b = (s.band ?? []).find((x) => x.tower < 0 && x.k > 0); q.u.uB0.value = b ? b.f0 : -9; q.u.uB1.value = b ? b.f1 : -9; q.u.uBk.value = b ? b.k : 0; });
    if (this.boats.length && this.site.flow) { const p = this.site.flow; if (!this.flowCum.length) { this.flowCum = [0]; for (let i = 1; i < p.length; i++) this.flowCum.push(this.flowCum[i - 1] + Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1])); } const C2 = this.flowCum, L = C2[C2.length - 1]; const P = (d: number): P2 => { d = Math.min(L - 0.01, Math.max(0, d)); let j = 1; while (j < C2.length - 1 && C2[j] < d) j++; const u = (d - C2[j - 1]) / (C2[j] - C2[j - 1]); return [p[j - 1][0] + (p[j][0] - p[j - 1][0]) * u, p[j - 1][1] + (p[j][1] - p[j - 1][1]) * u]; };
      this.boats.forEach((g, i) => { const dir = i === 1 ? -1 : 1, d = (((L * [0.36, 0.86, 0.02][i] + dir * s.t * [8.5, 7, 9][i]) % L) + L) % L; const a = P(d - 14), b = P(d + 14), m = [0, 0]; for (const k of [-14, -7, 0, 7, 14]) { const q = P(d + k); m[0] += q[0] / 5; m[1] += q[1] / 5; } const h = Math.atan2((b[1] - a[1]) * dir, (b[0] - a[0]) * dir); const of = [-7, 9, 4][i]; g.position.set(m[0] - Math.sin(h) * of, 0.1 + Math.sin(s.t * 1.7 + i) * 0.06, -(m[1] + Math.cos(h) * of)); g.rotation.set(0, h, Math.sin(s.t * 1.3 + i * 2) * 0.012); }); }
    this.plan.visible = !!s.cut && s.cut.lift > 0.001; if (this.plan.visible) { this.placePlan(this.site.towers[s.cut!.tower], s.cut!.floor); const u = s.unit; for (const m of this.unitM) { const on = !!u && u.ids.includes(m.id); (m.fill.material as any).opacity = u && !on ? 0.55 * u.k : 0; m.fill.visible = !!u && !on && u.k > 0; const md = s.unitMode ?? 0, kk = on ? u!.k : 0; (m.line.material as any).opacity = md === 0 ? kk : 0; m.line.visible = on && md === 0; (m.line.material as any).color.copy(this.cHi);
      const U1 = (o: THREE.Mesh, v: boolean, p: number, a: number) => { o.visible = v; const q = (o.material as THREE.ShaderMaterial).uniforms; q.uP.value = p; q.uA.value = a; }; U1(m.run, on && md > 0, sm(md === 2 ? 0.45 : 0, 1, u?.p ?? kk), Math.min(1, kk * 4)); U1(m.box, on && md === 2, sm(0, 0.6, u?.p ?? kk), kk * (1 - 0.62 * sm(0.62, 1, u?.p ?? kk))); } }
    if (this.cars.visible) { const M = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0); this.carPath.forEach((c, i) => { const L = c.cum[c.cum.length - 1]; let d = (c.off + c.v * s.t * c.dir) % L; if (d < 0) d += L; let j = 1; while (j < c.cum.length - 1 && c.cum[j] < d) j++; const u = (d - c.cum[j - 1]) / (c.cum[j] - c.cum[j - 1] || 1), a = c.p[j - 1], b = c.p[j]; const ang = Math.atan2(b[1] - a[1], b[0] - a[0]) + (c.dir < 0 ? Math.PI : 0); const off = c.w > 11 ? ((i % 3) - 1) * 3.6 : c.w * 0.22; q.setFromAxisAngle(up, ang); this.cars.setMatrixAt(i, M.compose(V(a[0] + (b[0] - a[0]) * u + Math.sin(ang) * off, a[1] + (b[1] - a[1]) * u - Math.cos(ang) * off, 0.35), q, new THREE.Vector3(1, 1, 1))); }); this.cars.instanceMatrix.needsUpdate = true; }
    // --- hiệu ứng mặt đất
    const set = (m: THREE.Mesh | undefined, p: number, a = 1) => { if (!m) return; m.visible = p > 0.001 && a > 0.001; const u = (m.material as THREE.ShaderMaterial).uniforms; u.uP.value = p; u.uA.value = a; };
    set(this.flowM, s.flow ?? 0, s.flowFade ?? 1); set(this.zone, sm(0.25, 1, s.zone ?? 0), s.zoneFade ?? 1); set(this.zoneL, Math.min(1, (s.zone ?? 0) * 1.6), s.zoneFade ?? 1); set(this.lotL, s.lot ?? 0, s.lotFade ?? 1); set(this.lotF, sm(0.5, 1, s.lot ?? 0), (s.lotFade ?? 1) * (1 - k3 * 0.8)); set(this.curt, s.curtain ?? 0, s.curtainFade ?? 1); set(this.leadM, s.lead ?? 0, s.leadFade ?? 1); set(this.ring, s.flash ?? 0, (s.flash ?? 0) < 1 ? 1 : 0);
    if (this.spark) { const p = s.sparks ?? 0; this.spark.visible = p > 0.001 && p < 0.999; (this.spark.material as THREE.ShaderMaterial).uniforms.uP.value = p; }
    this.texts.forEach((t, i) => { const k = (s.groundText ?? []).find((g) => g.i === i)?.k ?? 0; t.visible = k > 0.001; (t.material as any).opacity = k; });
    const cl = s.clouds ?? 0; this.clouds.visible = cl > 0.001; if (cl > 0.001) { (this.clouds.material as THREE.ShaderMaterial).uniforms.uA.value = cl; const rnd = mulberry(21), M = new THREE.Matrix4(), c = this.site.center; for (let i = 0; i < 12; i++) { const a = rnd() * 6.28, d = (350 + rnd() * 1500) * (s.cloudGap === undefined ? 1 : 0.3 + 3 * s.cloudGap), z = 500 + rnd() * 1500, sz = 700 + rnd() * 900; this.clouds.setMatrixAt(i, M.compose(V(c[0] + Math.cos(a) * d + s.t * (18 + rnd() * 16), c[1] + Math.sin(a) * d * 1.5, z), new THREE.Quaternion(), new THREE.Vector3(sz, 1, sz * 0.62))); } this.clouds.instanceMatrix.needsUpdate = true; }
    this.ao.enabled = k3 > 0.5; this.bloom.strength = 0.16 + 0.42 * night + (k3 < 0.5 ? 0.18 : 0); this.bloom.threshold = 0.95 - 0.35 * night;
    this.comp.writeBuffer = this.comp.renderTarget1; this.comp.readBuffer = this.comp.renderTarget2; // AO đọc độ sâu của đúng vùng đệm này
    this.comp.render();
  }
}

/** nội suy máy quay êm qua mọi khoá (PCHIP), khoảng cách theo log */
export const cam3At = (K: (Cam3 & { t: number })[], t: number): Cam3 => {
  const ts = K.map((k) => k.t), n = K.length; const f = (v: number[]) => {
    if (t <= ts[0]) return v[0]; if (t >= ts[n - 1]) return v[n - 1]; const h = ts.slice(1).map((x, i) => x - ts[i]), D = h.map((q, i) => (v[i + 1] - v[i]) / q);
    const m = v.map((_, i) => { if (!i || i === n - 1) return 0; const a = D[i - 1], b = D[i]; if (a * b <= 0) return 0; const w1 = 2 * h[i] + h[i - 1], w2 = h[i] + 2 * h[i - 1]; return (w1 + w2) / (w1 / a + w2 / b); });
    let i = 0; while (t > ts[i + 1]) i++; const u = (t - ts[i]) / h[i], u2 = u * u, u3 = u2 * u; return (2 * u3 - 3 * u2 + 1) * v[i] + (u3 - 2 * u2 + u) * h[i] * m[i] + (-2 * u3 + 3 * u2) * v[i + 1] + (u3 - u2) * h[i] * m[i + 1]; };
  return { x: f(K.map((k) => k.x)), y: f(K.map((k) => k.y)), h: f(K.map((k) => k.h)), d: Math.exp(f(K.map((k) => Math.log(k.d)))), pitch: f(K.map((k) => k.pitch)), bearing: f(K.map((k) => k.bearing)), fov: f(K.map((k) => k.fov ?? FOV)) };
};

/** bộ hình dùng chung cho các bộ dựng khác (sa bàn…) */
export { V, rad, sm, mulberry, flat, extr, boxG, ccw, grown, hull, along, leafy, attr, paint, ribbon, NOISE };
