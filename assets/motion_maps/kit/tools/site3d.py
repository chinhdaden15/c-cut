"""Dựng dữ liệu cảnh 3D: python tools/site3d.py input/site_cfg.json src/site.json
Lấy tự động: sông / đường / nhà (OSM), nhà quanh khu (Overture), cây (chỗ ảnh vệ tinh có tán xanh). Lấy từ cfg: ranh lô, toà tháp, hồ bơi, sân… (dò trên mặt bằng tổng thể / ảnh vệ tinh)."""
import json, math, random, sys
from pathlib import Path
import cv2, numpy as np
sys.path.insert(0, str(Path(__file__).parent))
from mapdata import Frame, plates, KIT, rdp
import overture
random.seed(7)
cfgp = Path(sys.argv[1]); C = json.loads(cfgp.read_text(encoding='utf-8')); fr = Frame(*C["origin"]); R = C.get("radius", 900); cx, cy = C["center"]
def inside(p, g):
    r = False; j = len(g)-1
    for i in range(len(g)):
        if (g[i][1] > p[1]) != (g[j][1] > p[1]) and p[0] < (g[j][0]-g[i][0])*(p[1]-g[i][1])/(g[j][1]-g[i][1])+g[i][0]: r = not r
        j = i
    return r
area = lambda p: abs(sum(p[i-1][0]*p[i][1]-p[i][0]*p[i-1][1] for i in range(len(p))))/2
mid = lambda g: [sum(p[0] for p in g)/len(g), sum(p[1] for p in g)/len(g)]
near = lambda p, r=R: math.hypot(p[0]-cx, p[1]-cy) < r
ring = lambda g: rdp(g[:len(g)//2+1], .4)[:-1] + rdp(g[len(g)//2:] + [g[0]], .4)[:-1]
L = lambda g: [fr.loc(q["lat"], q["lon"]) for q in g]
of = cfgp.parent/"osm.json"
if not of.exists():      # tự tải đường / sông / nhà có tên quanh khu, thử lần lượt 3 máy chủ công cộng
    import urllib.parse, urllib.request
    la, lo = C["origin"]; bb = f"({la-.008},{lo-.009},{la+.008},{lo+.009})"
    q = "[out:json][timeout:90];(" + "".join(f"{k}{bb};" for k in ('way["building"]', 'way["highway"]', 'way["natural"="water"]', 'relation["natural"="water"]', 'way["leisure"]')) + ");out geom;"
    for u in ("https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter", "https://overpass.private.coffee/api/interpreter"):
        try: b = urllib.request.urlopen(urllib.request.Request(u, data=urllib.parse.urlencode({"data": q}).encode(), headers={"User-Agent": "map-kit/1.0"}), timeout=100).read(); json.loads(b); of.write_bytes(b); break
        except Exception as e: print("OSM lỗi", u, e)
    else: sys.exit("không tải được dữ liệu OSM — thử lại sau")
osm = json.loads(of.read_text(encoding='utf-8'))["elements"]
# ---- nước: nối các đoạn viền của relation thành vòng kín
water = []
for e in osm:
    if e.get("tags", {}).get("natural") != "water": continue
    if e["type"] == "way": water.append(L(e["geometry"])); continue
    seg = [L(m["geometry"]) for m in e["members"] if m.get("geometry") and m["role"] == "outer"]
    while seg:
        s = seg.pop(0)
        while math.dist(s[0], s[-1]) > 1:
            k = next((i for i, q in enumerate(seg) if min(math.dist(s[-1], q[0]), math.dist(s[-1], q[-1])) < 1), None)
            if k is None: break
            q = seg.pop(k); s += (q if math.dist(s[-1], q[0]) < 1 else q[::-1])[1:]
        water.append(s)
water = [rdp(w[:-1] if w[0] == w[-1] else w, .8) for w in water]
# ---- đường
WID = {"motorway": 13, "motorway_link": 7, "trunk": 13, "primary": 12, "secondary": 9, "tertiary": 8, "residential": 6, "service": 4.5, "footway": 2.4, "pedestrian": 3, "path": 2, "living_street": 5}
roads = [{"c": e["tags"]["highway"], "w": WID[e["tags"]["highway"]], "n": e["tags"].get("name", ""), "p": rdp(L(e["geometry"]), .3)} for e in osm if e.get("tags", {}).get("highway") in WID and e["tags"].get("name") not in C.get("skip_roads", []) and e["id"] not in C.get("skip_ids", [])]
lots = [l["pts"] for l in C["lots"]]
# ---- nhà quanh khu
bf = cfgp.parent/"bld.json"
if not bf.exists():
    la, lo = C["origin"]; json.dump(overture.buildings(la-.009, lo-.011, la+.008, lo+.011), open(bf, "w",encoding='utf-8'))
named = {}
for e in osm:
    t = e.get("tags", {})
    if "building" in t and "geometry" in e: named[tuple(round(v/8) for v in mid(L(e["geometry"])[:-1]))] = t
bld = []
for b in json.loads(bf.read_text(encoding='utf-8')):
    g = [fr.loc(*q) for q in b["g"]]
    if g[0] == g[-1]: g = g[:-1]
    if len(g) < 3: continue
    m = mid(g); a = area(g)
    if not near(m) or a < 18 or any(inside(m, l) for l in lots) or any(inside(m, w) for w in water): continue
    t = named.get(tuple(round(v/8) for v in m), {}); f = b["f"] or (int(t["building:levels"]) if t.get("building:levels", "").isdigit() else None) or (round(b["h"]/3.3) if b["h"] else None)
    if not f: f = random.choice([1, 2, 2, 3, 3, 4]) if a < 200 else random.choice([1, 2, 3]) if a < 700 else 3
    bld.append({"p": ring(g), "f": int(f)})
bld = [b for b in bld if len(b["p"]) > 2]
# ---- cây theo ảnh vệ tinh
S = 1.0; N = int(2*R/S); sat = np.zeros((N, N, 3), np.uint8)
for p in plates(fr, C["plates"]):
    im = cv2.imread(str(KIT/"public"/p["file"])); w, h = int((p["x1"]-p["x0"])/S), int((p["y0"]-p["y1"])/S); im = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA)
    X, Y = int((p["x0"]-cx+R)/S), int((cy+R-p["y0"])/S); a0, b0, a1, b1 = max(0, X), max(0, Y), min(N, X+w), min(N, Y+h)
    if a1 > a0 and b1 > b0: sat[b0:b1, a0:a1] = im[b0-Y:b1-Y, a0-X:a1-X]
block = np.zeros((N, N), np.uint8); px = lambda g: np.array([[(q[0]-cx+R)/S, (cy+R-q[1])/S] for q in g], np.int32)
for r in roads: cv2.polylines(block, [px(r["p"])], False, 255, int(r["w"]/S)+5)
for g in water + [b["p"] for b in bld] + lots: cv2.fillPoly(block, [px(g)], 255)
block = cv2.dilate(block, np.ones((3, 3), np.uint8))
f = sat.astype(int); veg = (f[..., 1] > f[..., 2]+2) & (f[..., 1] > f[..., 0]+2) & (f.sum(2) < 210) & (f.sum(2) > 20)
veg = cv2.blur(veg.astype(np.float32), (5, 5))
trees = []
def tree(x, y, s, k=0): trees.append([round(x, 1), round(y, 1), round(s, 2), k])
step = C.get("tree_step", 8)
for i in range(int(2*R/step)):
    for j in range(int(2*R/step)):
        x, y = cx-R+(i+random.random())*step, cy-R+(j+random.random())*step
        u, v = int((x-cx+R)/S), int((cy+R-y)/S)
        if 0 <= u < N and 0 <= v < N and not block[v, u] and veg[v, u] > .55 and near((x, y), C.get("tree_radius", 620)): tree(x, y, random.uniform(.7, 1.25))
# hàng cây hai bên đường chính
for r in roads:
    if r["c"] not in ("secondary", "primary", "tertiary", "residential") or r["c"] == "residential" and r["n"] == "": continue
    acc = 0
    for a, b in zip(r["p"], r["p"][1:]):
        d = math.dist(a, b) or 1; nx, ny = -(b[1]-a[1])/d, (b[0]-a[0])/d
        while acc < d:
            for sd in (-1, 1):
                x, y = a[0]+(b[0]-a[0])*acc/d+nx*sd*(r["w"]/2+2.6), a[1]+(b[1]-a[1])*acc/d+ny*sd*(r["w"]/2+2.6); u, v = int((x-cx+R)/S), int((cy+R-y)/S)
                if near((x, y), 500) and not any(inside((x, y), w) for w in water) and all(min(math.dist((x, y), q) for q in t["p"])>1 for t in ()): tree(x, y, random.uniform(.6, .85), 2)
            acc += 9
        acc -= d
# cây trong lô dự án: né toà nhà, hồ, sân, đường nội bộ
hard = [t["base"] for t in C["towers"]] + [a["pts"] for a in C.get("areas", []) if a["k"] != "lawn"]
hm = np.zeros((N, N), np.uint8)
for g in hard: cv2.fillPoly(hm, [px(g)], 255)
for r in C.get("drives", []): cv2.polylines(hm, [px(r["p"])], False, 255, int(r["w"])+2)
for r in roads: cv2.polylines(hm, [px(r["p"])], False, 255, int(r["w"])+2)
hm = cv2.dilate(hm, np.ones((5, 5), np.uint8))
for l in lots:
    x0, x1, y0, y1 = min(p[0] for p in l), max(p[0] for p in l), min(p[1] for p in l), max(p[1] for p in l); got = []
    for _ in range(4000):
        x, y = random.uniform(x0, x1), random.uniform(y0, y1)
        if inside((x, y), l) and not hm[int((cy+R-y)/S), int((x-cx+R)/S)] and all(math.dist((x, y), q) > 4.6 for q in got): got.append((x, y)); tree(x, y, random.uniform(.5, .85), 1 if random.random() < .35 else 0)
for x, y in C.get("palms", []): tree(x, y, random.uniform(.55, .72), 1)      # cây trồng đúng chỗ
out = {"origin": C["origin"], "center": C["center"], "plates": plates(fr, C["plates_show"]), "water": water, "roads": roads, "buildings": bld, "trees": trees, "lots": C["lots"], "towers": [{k: v for k, v in t.items()} for t in C["towers"]], "areas": C.get("areas", []), "drives": C.get("drives", []), "zone": C.get("zone", []), **C.get("extra", {})}
Path(sys.argv[2]).write_text(json.dumps(out, separators=(",", ":"), ensure_ascii=False),encoding='utf-8')
print("nước", len(water), "· đường", len(roads), "· nhà", len(bld), "· cây", len(trees), "· lô", [round(area(l)) for l in lots], "m²")
