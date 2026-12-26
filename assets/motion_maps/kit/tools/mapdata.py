"""Thư viện dữ liệu bản đồ dùng chung: toạ độ cục bộ (Web Mercator × cos vĩ độ gốc), mạng đường OSM, tìm lộ trình, làm mượt viền."""
import heapq, json, math
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
R = 6378137.0

class Frame:
    def __init__(self, lat0, lon0):
        self.lat0, self.lon0 = lat0, lon0; self.k = math.cos(math.radians(lat0)); self.m0 = self.merc(lat0, lon0)
    @staticmethod
    def merc(lat, lon): return R * math.radians(lon), R * math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))
    def loc(self, lat, lon):
        x, y = self.merc(lat, lon); return [round((x - self.m0[0]) * self.k, 1), round((y - self.m0[1]) * self.k, 1)]

def rdp(p, eps):
    if len(p) < 3: return p
    (x1, y1), (x2, y2) = p[0], p[-1]; dx, dy = x2 - x1, y2 - y1; n = math.hypot(dx, dy) or 1e-9
    i, d = max(((i, abs(dy * p[i][0] - dx * p[i][1] + x2 * y1 - y2 * x1) / n) for i in range(1, len(p) - 1)), key=lambda t: t[1])
    return rdp(p[:i + 1], eps)[:-1] + rdp(p[i:], eps) if d > eps else [p[0], p[-1]]

def chaikin(p, it=3, closed=True):
    """bo tròn góc (không còn góc nhọn)"""
    for _ in range(it):
        q = []; n = len(p); rng = range(n) if closed else range(n - 1)
        if not closed: q.append(p[0])
        for i in rng:
            a, b = p[i], p[(i + 1) % n]
            q += [[round(.75 * a[0] + .25 * b[0], 1), round(.75 * a[1] + .25 * b[1], 1)], [round(.25 * a[0] + .75 * b[0], 1), round(.25 * a[1] + .75 * b[1], 1)]]
        if not closed: q.append(p[-1])
        p = q
    return p

class Roads:
    def __init__(self, fr, path=KIT / "cache/osm/roads_hcm_east.json"):
        self.fr = fr; self.ways = json.load(open(path, encoding="utf-8"))["elements"]; self.G = {}; self.P = {}
        for w in self.ways:
            pts = [(round(g["lat"], 7), round(g["lon"], 7)) for g in w["geometry"]]
            for a, b in zip(pts, pts[1:]):
                A, B = fr.loc(*a), fr.loc(*b); d = math.dist(A, B); self.P[a], self.P[b] = A, B
                self.G.setdefault(a, []).append((b, d)); self.G.setdefault(b, []).append((a, d))
    def nearest(self, lat, lon, name=None):
        c = self.P.keys()
        if name: c = {(round(g["lat"], 7), round(g["lon"], 7)) for w in self.ways if w["tags"].get("name", "").startswith(name) for g in w["geometry"]}
        T = self.fr.loc(lat, lon); return min(c, key=lambda k: math.dist(self.P[k], T))
    def route(self, a, b):
        dist = {a: 0}; prev = {}; q = [(0, a)]
        while q:
            d, u = heapq.heappop(q)
            if u == b: break
            if d > dist[u]: continue
            for v, w in self.G[u]:
                if d + w < dist.get(v, 1e18): dist[v] = d + w; prev[v] = u; heapq.heappush(q, (d + w, v))
        path = [b]
        while path[-1] != a: path.append(prev[path[-1]])
        return rdp([self.P[k] for k in reversed(path)], 2.0), round(dist[b] / 1000, 1)
    def network(self, classes=("motorway", "trunk", "primary", "secondary"), reach=14000):
        out = []
        for w in self.ways:
            if w["tags"]["highway"] in classes:
                pts = rdp([self.fr.loc(g["lat"], g["lon"]) for g in w["geometry"]], 3.0)
                if max(abs(c) for p in pts for c in p) < reach: out.append(pts)
        return out

def plates(fr, names):
    out = []
    for name in names:
        m = json.load(open(KIT / f"public/plates/{name}/meta.json", encoding="utf-8"))
        for c in m["chunks"]:
            a = fr.loc(c["north"], c["west"]); b = fr.loc(c["south"], c["east"])
            out.append({"file": c["file"], "x0": a[0], "y0": a[1], "x1": b[0], "y1": b[1], "layer": name.split("_")[-1]})
    return out

def traced(fr, pts, X0, Y0, SC, Z):
    import sys; sys.path.insert(0, str(Path(__file__).parent))
    from plate import xlon, ylat
    return [fr.loc(ylat(Y0 + y / SC, Z), xlon(X0 + x / SC, Z)) for x, y in pts]
