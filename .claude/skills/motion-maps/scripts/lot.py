"""KHOANH LÔ CHÍNH XÁC trên ảnh vệ tinh gốc (plate z18 của dự án) — dò, soi, đo lấn đường, xuất toạ độ cho duan.json.

Toạ độ dò = PIXEL TOÀN TẤM plate (ghép các mảnh i_j.jpg; mảnh 0_0 ở góc trên trái), đọc trên ảnh `crop` có lưới.

  python lot.py crop  <rmap> <plate> <lat> <lon> <out.jpg> [nửa cạnh m = 220] [roads.json]
      → ảnh GỐC độ phân giải đầy đủ quanh điểm, lưới 25 px ghi toạ độ px toàn tấm, thước 50 m; có roads.json thì vẽ mảnh
        tim đường OSM (tham khảo — OSM có thể lệch ảnh vài mét, tin ảnh vệ tinh). Dò mép lô theo VỈA HÈ / hàng rào thấy trên ảnh.
  python lot.py check <rmap> <plate> <lots.json> <out.jpg> [roads.json] [--khu]
      lots.json = {"Tên lô": [[px, py], …], …}
      → vẽ ranh lên ảnh gốc (mỗi lô một ảnh cắt sát, ghép thành out.jpg) để Read soi TỪNG CẠNH; có roads.json (osm.py, way highway
        `out geom`) thì đo phần lô LẤN LÒNG ĐƯỜNG (theo bề rộng đường từng loại): sâu quá nửa lòng đường + 3 m → LỖI, in vị trí / mét
        (--khu: khu có đường nội bộ, ranh đã snap theo tim đường bao → bỏ đo, chỉ soi); ghi
        lots_local.json (toạ độ mét cục bộ cho duan.json, cùng gốc với plates).
  python lot.py snap  <rmap> <plate> <rough.json> <roads.json> <out_lots.json> [--inset=m]
      KHOANH THEO ĐƯỜNG (như pen tool bám đường): rough.json = {"Tên": [[px,py] ĐIỂM NEO đặt gần các NGÃ GIAO của con đường bao, theo
      vòng]} → mỗi điểm hít vào nút đường OSM gần nhất (≤ 30 m), giữa hai điểm neo ranh chạy THEO ĐÚNG con đường (đường ngắn nhất trên
      lưới đường, giữ đoạn cong), bỏ răng cưa ở nút giao → out_lots.json; rồi chạy check để soi. Dùng cho khu / phân khu bao bởi
      đường (khu nhà phố, block, lô cao tầng). --inset=m: co ranh vào m mét (≈ nửa lòng đường, 6–10) để ranh nằm MÉP VỈA HÈ thay vì tim
      đường — bắt buộc khi hai lô nằm hai bên một con đường (không để chạm nhau giữa đường).
  python lot.py osm   <rmap> <plate> <roads.json>
      → tải đường (highway) trong phạm vi plate bằng osm.py.
"""
import json, math, re, subprocess, sys
from pathlib import Path

import cv2
import numpy as np

ROAD_M = {"motorway": 30, "trunk": 26, "primary": 22, "secondary": 16, "tertiary": 12, "unclassified": 8, "residential": 8,
          "living_street": 6, "service": 5, "motorway_link": 8, "trunk_link": 8, "primary_link": 8, "secondary_link": 7}


def lonx(lon, z): return (lon + 180) / 360 * 2 ** z * 256
def laty(lat, z):
    s = math.sin(math.radians(lat)); return (0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * 2 ** z * 256


class Plate:
    """plate ghép từ các mảnh; px toàn tấm ↔ lat/lon ↔ mét cục bộ (duan.json)."""
    def __init__(self, rmap, name):
        self.rmap = Path(rmap); self.dir = self.rmap / "public" / "plates" / name
        self.meta = json.loads((self.dir / "meta.json").read_text(encoding="utf-8"))
        self.z = self.meta["zoom"]
        ch = {tuple(map(int, re.findall(r"(\d+)_(\d+)", Path(c["file"]).name)[0])): c for c in self.meta["chunks"]}
        self.ch = ch
        self.off = {}
        for (i, j), c in ch.items():
            self.off[(i, j)] = (sum(ch[(k, j)]["w"] for k in range(i)), sum(ch[(i, k)]["h"] for k in range(j)))
        c0 = ch[(0, 0)]
        self.X0, self.Y0 = lonx(c0["west"], self.z), laty(c0["north"], self.z)
        self.W = sum(ch[(k, 0)]["w"] for k in range(max(i for i, _ in ch) + 1))
        self.H = sum(ch[(0, k)]["h"] for k in range(max(j for _, j in ch) + 1))
        lat0 = (c0["north"] + c0["south"]) / 2
        self.mpp = 156543.03392 * math.cos(math.radians(lat0)) / 2 ** self.z     # mét / px
        self._img = None
        # mét cục bộ: duan.json → plates (x0,y0,x1,y1 của mảnh 0_0) — Web Mercator nên tuyến tính theo px
        dj = json.loads((self.rmap / "src" / "duan.json").read_text(encoding="utf-8"))
        e = next((p for p in dj.get("plates", []) if p["file"].endswith(f"{name}/0_0.jpg")), None)
        self.loc = None
        if e:
            sx, sy = (e["x1"] - e["x0"]) / c0["w"], (e["y1"] - e["y0"]) / c0["h"]
            self.loc = lambda px, py: [round(e["x0"] + px * sx, 1), round(e["y0"] + py * sy, 1)]

    def px(self, lat, lon): return lonx(lon, self.z) - self.X0, laty(lat, self.z) - self.Y0

    def img(self):
        if self._img is None:
            big = np.zeros((self.H, self.W, 3), np.uint8)
            for k, c in self.ch.items():
                im = cv2.imread(str(self.dir / Path(c["file"]).name))
                ox, oy = self.off[k]; big[oy:oy + im.shape[0], ox:ox + im.shape[1]] = im
            self._img = big
        return self._img


def roads(pl, f):
    out = []
    if not f:
        return out
    for e in json.loads(Path(f).read_text(encoding="utf-8")).get("elements", []):
        hw = e.get("tags", {}).get("highway")
        if e["type"] == "way" and hw in ROAD_M and e.get("geometry"):
            out.append((e["tags"].get("name", hw), ROAD_M[hw], np.array([pl.px(g["lat"], g["lon"]) for g in e["geometry"]], np.float32)))
    return out


def grid(im, x0, y0, step=25):
    h, w = im.shape[:2]
    for g in range((-x0) % step, w, step):
        big = (g + x0) % 100 == 0
        cv2.line(im, (g, 0), (g, h), (0, 255, 255) if big else (0, 160, 160), 1)
        if big: cv2.putText(im, str(g + x0), (g + 2, 12), 0, .38, (0, 255, 255), 1)
    for g in range((-y0) % step, h, step):
        big = (g + y0) % 100 == 0
        cv2.line(im, (0, g), (w, g), (0, 255, 255) if big else (0, 160, 160), 1)
        if big: cv2.putText(im, str(g + y0), (2, g + 12), 0, .38, (0, 255, 255), 1)


def crop(rmap, name, lat, lon, out, half=220, rf=None):
    pl = Plate(rmap, name)
    cx, cy = pl.px(lat, lon); r = int(half / pl.mpp)
    x0, y0 = max(0, int(cx - r)), max(0, int(cy - r)); x1, y1 = min(pl.W, int(cx + r)), min(pl.H, int(cy + r))
    im = pl.img()[y0:y1, x0:x1].copy()
    for nm, wm, pts in roads(pl, rf):
        cv2.polylines(im, [(pts - [x0, y0]).astype(np.int32)], False, (255, 120, 0), 1, cv2.LINE_AA)
    grid(im, x0, y0)
    L = int(50 / pl.mpp); cv2.line(im, (12, im.shape[0] - 16), (12 + L, im.shape[0] - 16), (255, 255, 255), 4)
    cv2.putText(im, "50 m", (14, im.shape[0] - 24), 0, .5, (255, 255, 255), 1)
    k = 1.0 if im.shape[1] >= 900 else 900 / im.shape[1]
    cv2.imwrite(out, cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC) if k != 1 else im)
    print(f"{out}  vùng px {x0},{y0} → {x1},{y1}  ({pl.mpp:.2f} m/px)" + (f"  — ảnh phóng ×{k:.2f}: toạ độ đọc theo NHÃN lưới" if k != 1 else ""))


def check(rmap, name, lots_f, out, rf=None, khu=False):
    pl = Plate(rmap, name)
    lots = json.loads(Path(lots_f).read_text(encoding="utf-8"))
    rs = [] if khu else roads(pl, rf)          # KHU (có đường nội bộ, ranh theo tim đường bao — snap): không đo lấn, chỉ soi
    if khu:
        print("khu có đường nội bộ: ranh theo tim đường bao (snap) — không đo lấn đường, soi bằng mắt")
    tiles, bad, local = [], 0, {}
    for nm, pts in lots.items():
        P = np.array(pts, np.int32)
        x0, y0 = P.min(0) - int(40 / pl.mpp); x1, y1 = P.max(0) + int(40 / pl.mpp)
        x0, y0 = max(0, x0), max(0, y0); x1, y1 = min(pl.W, x1), min(pl.H, y1)
        im = pl.img()[y0:y1, x0:x1].copy()
        Q = P - [x0, y0]
        msg = []
        if rs:
            lot = np.zeros(im.shape[:2], np.uint8); cv2.fillPoly(lot, [Q], 255)
            dist = cv2.distanceTransform(lot, cv2.DIST_L2, 5) * pl.mpp          # độ sâu vào trong lô (m)
            for rn, wm, rp in rs:
                rm = np.zeros_like(lot)
                cv2.polylines(rm, [(rp - [x0, y0]).astype(np.int32)], False, 255, max(1, int(wm / pl.mpp)))
                ov = (rm > 0) & (lot > 0)
                if ov.any():
                    depth = float(dist[ov].max())
                    ys, xs = np.nonzero(ov)
                    lim = wm / 2 + 3                 # ranh nằm trên tim đường = lấn nửa lòng đường; quá nửa + 3 m mới là lỗi
                    if depth > lim:
                        bad += 1
                        msg.append(f"  LỖI  lấn lòng đường {rn} sâu ~{depth:.0f} m quanh px {int(xs.mean()) + x0},{int(ys.mean()) + y0}")
                        im[ov] = (im[ov] * 0.4 + np.array([0, 0, 255]) * 0.6).astype(np.uint8)
                    elif depth > 2.5:
                        msg.append(f"  chú ý chạm mép {rn} ~{depth:.0f} m (OSM có thể lệch ảnh — soi bằng mắt)")
                cv2.polylines(im, [(rp - [x0, y0]).astype(np.int32)], False, (255, 120, 0), 1, cv2.LINE_AA)
        cv2.polylines(im, [Q], True, (0, 255, 255), 2, cv2.LINE_AA)
        for k, q in enumerate(Q):
            cv2.circle(im, tuple(int(v) for v in q), 4, (0, 0, 255), -1)
            cv2.putText(im, str(k), (int(q[0]) + 5, int(q[1]) - 5), 0, .45, (255, 255, 255), 1)
        grid(im, x0, y0, 50)
        cv2.putText(im, nm, (8, im.shape[0] - 10), 0, .7, (255, 255, 255), 2)
        area = cv2.contourArea(P.astype(np.float32)) * pl.mpp ** 2
        print(f"{nm}: {len(P)} đỉnh · ~{area / 1e4:.2f} ha" + ("" if msg else (" · không lấn đường" if rs else "")))
        for m in msg: print(m)
        k = 520 / max(im.shape[:2]); tiles.append(cv2.resize(im, None, fx=max(1.0, k), fy=max(1.0, k)))
        if pl.loc: local[nm] = [pl.loc(*q) for q in pts]
    h = max(t.shape[0] for t in tiles)
    cv2.imwrite(out, np.hstack([cv2.copyMakeBorder(t, 0, h - t.shape[0], 0, 6, cv2.BORDER_CONSTANT) for t in tiles]))
    if local:
        lf = Path(lots_f).with_name("lots_local.json"); lf.write_text(json.dumps(local, ensure_ascii=False), encoding="utf-8")
        print("→", lf, "(toạ độ mét cục bộ cho duan.json)")
    print(out, "— Read soi từng cạnh: theo vỉa hè / hàng rào, không cắt dãy nhà, không ôm đất trống")
    if bad:
        sys.exit(f"{bad} chỗ lấn lòng đường — sửa đỉnh rồi chạy lại check")


def _clean(pts, eps):
    """vòng kín: bỏ đỉnh mà bỏ đi ranh lệch < eps px (RDP từng đỉnh, lặp tới khi hết), bỏ đỉnh trùng."""
    P = [p for i, p in enumerate(pts) if math.dist(p, pts[i - 1]) > 1]
    changed = True
    while changed and len(P) > 3:
        changed = False
        for i in range(len(P)):
            a, b, c = P[i - 1], P[i], P[(i + 1) % len(P)]
            ab = math.dist(a, c) or 1e-9
            d = abs((c[0] - a[0]) * (a[1] - b[1]) - (a[0] - b[0]) * (c[1] - a[1])) / ab
            short = min(math.dist(a, b), math.dist(b, c)) < eps * 26 / 4   # cạnh kề < 26 m: răng cưa ở nút giao (nhánh rẽ, hai làn nhập)
            if d < eps or (short and d < eps * 9 / 4):
                P.pop(i); changed = True; break
    return P


def _inset(P, d):
    """co vòng kín vào trong d px: dời từng cạnh song song vào trong rồi giao hai cạnh kề (góc giữ vuông vức)."""
    n = len(P)
    area = sum(P[i][0] * P[(i + 1) % n][1] - P[(i + 1) % n][0] * P[i][1] for i in range(n)) / 2
    sg = 1 if area > 0 else -1                          # hướng vòng (trục y hướng xuống)
    L = []
    for i in range(n):
        (x1, y1), (x2, y2) = P[i], P[(i + 1) % n]
        dx, dy = x2 - x1, y2 - y1; m = math.hypot(dx, dy) or 1e-9
        nx, ny = -dy / m * sg, dx / m * sg               # pháp tuyến hướng vào trong
        L.append(((x1 + nx * d, y1 + ny * d), (dx, dy)))
    out = []
    for i in range(n):
        (p1, r1), (p2, r2) = L[i - 1], L[i]
        den = r1[0] * r2[1] - r1[1] * r2[0]
        if abs(den) < 1e-6:
            out.append(list(p2)); continue
        t = ((p2[0] - p1[0]) * r2[1] - (p2[1] - p1[1]) * r2[0]) / den
        out.append([p1[0] + r1[0] * t, p1[1] + r1[1] * t])
    return out


def snap(rmap, name, rough_f, rf, out_f, inset_m=0.0):
    import heapq
    pl = Plate(rmap, name)
    nodes, adj = {}, {}
    def nid(p):
        k = (round(float(p[0]), 1), round(float(p[1]), 1))
        if k not in nodes: nodes[k] = len(nodes); adj[nodes[k]] = []
        return nodes[k]
    for _, _, pts in roads(pl, rf):
        ids = [nid(p) for p in pts]
        for a, b in zip(ids, ids[1:]):
            if a != b:
                pa, pb = pts[ids.index(a)], pts[ids.index(b)]
                d = float(np.hypot(*(pa - pb))); adj[a].append((b, d)); adj[b].append((a, d))
    xy = np.array(list(nodes.keys()), np.float32); deg = np.array([len(adj[i]) for i in range(len(xy))])
    def near(p):
        d = np.hypot(*(xy - p).T); d2 = d + np.where(deg >= 3, 0, 8 / pl.mpp)     # ưu tiên NÚT GIAO (≥ 3 nhánh)
        i = int(d2.argmin())
        if d[i] * pl.mpp > 30: sys.exit(f"điểm neo {p.tolist()} cách đường gần nhất {d[i] * pl.mpp:.0f} m — đặt lại gần ngã giao")
        return i
    def path(a, b):
        dist, prev, q = {a: 0}, {}, [(0, a)]
        while q:
            du, u = heapq.heappop(q)
            if u == b: break
            if du > dist.get(u, 1e18): continue
            for v, w in adj[u]:
                if du + w < dist.get(v, 1e18): dist[v] = du + w; prev[v] = u; heapq.heappush(q, (du + w, v))
        if b not in dist: sys.exit("hai điểm neo không nối được bằng đường — thêm điểm neo")
        out = [b]
        while out[-1] != a: out.append(prev[out[-1]])
        return out[::-1]
    res = {}
    for nm, pts in json.loads(Path(rough_f).read_text(encoding="utf-8")).items():
        ids = [near(np.array(p, np.float32)) for p in pts]
        ring = []
        for a, b in zip(ids, ids[1:] + ids[:1]):
            seg = path(a, b); ring += seg[:-1]
        pts_ = [[float(xy[i][0]), float(xy[i][1])] for i in ring]
        pts_ = _clean(pts_, 4 / pl.mpp)                    # bỏ răng cưa / đỉnh thừa < 4 m (nhánh rẽ ngắn ở ngã giao)
        if inset_m:
            pts_ = _inset(pts_, inset_m / pl.mpp)          # tim đường → mép vỉa hè (lô hai bên một con đường không chạm nhau)
        res[nm] = [[round(x, 1), round(y, 1)] for x, y in pts_]
        L = sum(float(np.hypot(*(xy[a] - xy[b]))) for a, b in zip(ring, ring[1:] + ring[:1])) * pl.mpp
        print(f"{nm}: {len(pts)} điểm neo → {len(ring)} đỉnh theo đường · chu vi ~{L:.0f} m")
    Path(out_f).write_text(json.dumps(res), encoding="utf-8"); print("→", out_f, "— chạy check để soi")


def osm(rmap, name, out):
    pl = Plate(rmap, name); c = pl.ch[(0, 0)]
    s = min(x["south"] for x in pl.meta["chunks"]); e = max(x["east"] for x in pl.meta["chunks"])
    q = f'way["highway"]({s:.5f},{c["west"]:.5f},{c["north"]:.5f},{e:.5f});out tags geom;'
    subprocess.run([sys.executable, str(Path(__file__).with_name("osm.py")), out, q], check=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] not in ("crop", "check", "osm", "snap"):
        sys.exit(__doc__)
    if a[0] == "crop":
        crop(a[1], a[2], float(a[3]), float(a[4]), a[5], float(a[6]) if len(a) > 6 and not a[6].endswith(".json") else 220,
             next((x for x in a[6:] if x.endswith(".json")), None))
    elif a[0] == "check":
        b = [x for x in a if x != "--khu"]
        check(b[1], b[2], b[3], b[4], b[5] if len(b) > 5 else None, "--khu" in a)
    elif a[0] == "snap":
        ins = next((float(x.split("=")[1]) for x in a if x.startswith("--inset=")), 0.0)
        b = [x for x in a if not x.startswith("--")]
        snap(b[1], b[2], b[3], b[4], b[5], ins)
    else:
        osm(a[1], a[2], a[3])
