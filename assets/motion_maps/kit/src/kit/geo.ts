import * as THREE from "three";

// ---------- Bộ bản đồ dựng sẵn: camera + chiếu điểm mặt đất (mét cục bộ: x = Đông, y = Bắc) ----------
export const W = 1080;
export const H = 1920;
export const FOV = 30;

export type Pt = [number, number];
export type CamKey = { t: number; x: number; y: number; d: number; pitch: number; bearing: number };
export type CamState = Omit<CamKey, "t">;

/** Hermite đơn điệu (PCHIP) theo thời gian thật của từng khoá: vận tốc liên tục qua mọi khoá (không khựng),
 *  không vọt lố / giật lùi giữa hai khoá; đứng yên êm ở khoá đầu, cuối và các đoạn giữ. Khoảng cách nội suy theo log. */
const pchip = (ts: number[], vs: number[], t: number) => {
  const n = ts.length;
  if (t <= ts[0]) return vs[0];
  if (t >= ts[n - 1]) return vs[n - 1];
  const h = ts.slice(1).map((x, i) => x - ts[i]);
  const dl = h.map((hi, i) => (vs[i + 1] - vs[i]) / hi);
  const m = vs.map((_, i) => {
    if (i === 0 || i === n - 1) return 0;
    const a = dl[i - 1];
    const b = dl[i];
    if (a * b <= 0) return 0;
    const w1 = 2 * h[i] + h[i - 1];
    const w2 = h[i] + 2 * h[i - 1];
    return (w1 + w2) / (w1 / a + w2 / b);
  });
  let i = 0;
  while (t > ts[i + 1]) i++;
  const u = (t - ts[i]) / h[i];
  const u2 = u * u;
  const u3 = u2 * u;
  return (2 * u3 - 3 * u2 + 1) * vs[i] + (u3 - 2 * u2 + u) * h[i] * m[i] + (-2 * u3 + 3 * u2) * vs[i + 1] + (u3 - u2) * h[i] * m[i + 1];
};

export const camAt = (keys: CamKey[], t: number): CamState => {
  const ts = keys.map((k) => k.t);
  const f = (g: (k: CamKey) => number) => pchip(ts, keys.map(g), t);
  return { x: f((k) => k.x), y: f((k) => k.y), d: Math.exp(f((k) => Math.log(k.d))), pitch: f((k) => k.pitch), bearing: f((k) => k.bearing) };
};

const rad = (d: number) => (d * Math.PI) / 180;

/** Đặt camera Three.js theo trạng thái (dùng chung cho cảnh 3D và lớp SVG) */
export const applyCam = (cam: THREE.PerspectiveCamera, s: CamState) => {
  const b = rad(s.bearing);
  const p = rad(s.pitch);
  const fwd = new THREE.Vector3(Math.sin(b), 0, -Math.cos(b));
  const target = new THREE.Vector3(s.x, 0, -s.y);
  cam.position.copy(target).addScaledVector(fwd, -s.d * Math.sin(p)).add(new THREE.Vector3(0, s.d * Math.cos(p), 0));
  cam.up.copy(fwd);
  cam.fov = FOV;
  cam.aspect = W / H;
  cam.near = Math.max(1, s.d * 0.02);
  cam.far = s.d * 40 + 60000;
  cam.lookAt(target);
  cam.updateProjectionMatrix();
  cam.updateMatrixWorld(true);
};

export const makeProjector = (s: CamState) => {
  const cam = new THREE.PerspectiveCamera();
  applyCam(cam, s);
  const v = new THREE.Vector3();
  const pj = (x: number, y: number, h = 0): Pt | null => {
    v.set(x, h, -y).applyMatrix4(cam.matrixWorldInverse);
    if (v.z > -cam.near) return null;
    v.applyMatrix4(cam.projectionMatrix);
    return [((v.x + 1) / 2) * W, ((1 - v.y) / 2) * H];
  };
  return pj;
};
export type Proj = ReturnType<typeof makeProjector>;

export const pathOf = (pts: (Pt | null)[], close = false) => {
  let s = "";
  let pen = false;
  for (const p of pts) {
    if (!p) {
      pen = false;
      continue;
    }
    s += `${pen ? "L" : "M"}${p[0].toFixed(1)} ${p[1].toFixed(1)}`;
    pen = true;
  }
  return close && s ? s + "Z" : s;
};

export const circlePts = (r: number, n = 128, cx = 0, cy = 0): Pt[] =>
  Array.from({ length: n + 1 }, (_, k) => {
    const a = (k / n) * 2 * Math.PI;
    return [cx + r * Math.sin(a), cy + r * Math.cos(a)];
  });

/** đường gấp khúc mặt đất: độ dài tích luỹ + lấy đoạn con [s0, s1] (mét) */
export const measure = (pts: Pt[]) => {
  const cum = [0];
  for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  return cum;
};
export const subPath = (pts: Pt[], cum: number[], s0: number, s1: number, step = 0): Pt[] => {
  const L = cum[cum.length - 1];
  s0 = Math.max(0, s0);
  s1 = Math.min(L, s1);
  if (s1 <= s0) return [];
  const at = (s: number): Pt => {
    let i = 1;
    while (i < cum.length - 1 && cum[i] < s) i++;
    const u = (s - cum[i - 1]) / (cum[i] - cum[i - 1] || 1);
    return [pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * u, pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * u];
  };
  const out: Pt[] = [at(s0)];
  for (let i = 0; i < pts.length; i++) if (cum[i] > s0 && cum[i] < s1) out.push(pts[i]);
  out.push(at(s1));
  if (!step) return out;
  // chia nhỏ để đường cong phối cảnh mượt
  const fine: Pt[] = [];
  for (let i = 0; i < out.length - 1; i++) {
    const n = Math.max(1, Math.ceil(Math.hypot(out[i + 1][0] - out[i][0], out[i + 1][1] - out[i][1]) / step));
    for (let k = 0; k < n; k++) fine.push([out[i][0] + ((out[i + 1][0] - out[i][0]) * k) / n, out[i][1] + ((out[i + 1][1] - out[i][1]) * k) / n]);
  }
  fine.push(out[out.length - 1]);
  return fine;
};
