"""Mặt bằng tầng (ảnh PNG/JPG, PDF thì xuất ảnh trước) → khối 3D: python tools/plan3d.py plan_cfg.json out.json
cfg: image, crop [x0,y0,x1,y1] (px vùng bản vẽ, bỏ chữ), wall_gray (ngưỡng tường), units [{id,name,area,pts[[x,y]…]}] (px, theo tim tường),
     balconies [[x0,y0,x1,y1]…], furniture [[loại,x0,y0,x1,y1,hướng]…]. Tỷ lệ mét/px TỰ TÍNH từ diện tích công bố của các căn, in sai số từng căn.
Trục ra: x = phải, y = lên trên bản vẽ, gốc = tâm bản vẽ, đơn vị mét."""
import json, math, sys
from pathlib import Path
import cv2, numpy as np
K = 4   # phóng ảnh trước khi tách; ảnh đã nét thì cfg "k": 2
def area(p): return abs(sum(p[i][0]*p[(i+1)%len(p)][1]-p[(i+1)%len(p)][0]*p[i][1] for i in range(len(p))))/2
MINL = 0
def rectify(c):
    """làm vuông góc: cạnh gần ngang / dọc thì ép thẳng"""
    p = [list(map(float, q)) for q in c]; n = len(p)
    for i in range(n):
        a, b = p[i], p[(i+1) % n]; dx, dy = abs(a[0]-b[0]), abs(a[1]-b[1])
        if math.hypot(dx, dy) < MINL: continue      # đoạn ngắn = cung bo góc, giữ nguyên
        if dx < dy*0.25: a[0] = b[0] = (a[0]+b[0])/2
        elif dy < dx*0.25: a[1] = b[1] = (a[1]+b[1])/2
    return p
def polys(mask, eps, amin):
    cs, h = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); out = []
    if h is None: return out
    for i, c in enumerate(cs):
        if h[0][i][3] >= 0 or cv2.contourArea(c) < amin: continue
        holes = []; j = h[0][i][2]
        while j >= 0:
            if cv2.contourArea(cs[j]) > amin: holes.append(rectify(cv2.approxPolyDP(cs[j], eps, True)[:, 0]))
            j = h[0][j][0]
        o = rectify(cv2.approxPolyDP(c, eps, True)[:, 0])
        if len(o) > 2: out.append({"o": o, "h": [x for x in holes if len(x) > 2]})
    return out
def main():
    global K, MINL
    cfgp = Path(sys.argv[1]); cfg = json.loads(cfgp.read_text(encoding='utf-8')); im = cv2.imread(str(cfgp.parent / cfg["image"]))
    K = cfg.get("k", 4); x0, y0, x1, y1 = cfg.get("crop", [0, 0, im.shape[1], im.shape[0]])
    s = math.sqrt(sum(u["area"] for u in cfg["units"]) / sum(area(u["pts"]) for u in cfg["units"]))
    px = lambda m: max(1, round(m/s*K))      # mét → điểm ảnh đã phóng; mọi cỡ lọc tính theo mét nên dùng được cho ảnh to nhỏ khác nhau
    odd = lambda m: np.ones((px(m)|1, px(m)|1), np.uint8)
    MINL = px(cfg.get("arc", 0)) if cfg.get("arc") else 0
    for a0, b0, a1, b1 in cfg.get("erase", []): cv2.rectangle(im, (int(a0), int(b0)), (int(a1), int(b1)), (255, 255, 255), -1)
    x0, y0, x1, y1 = [int(v) for v in (x0, y0, x1, y1)]; im = im[y0:y1, x0:x1]
    a = cv2.resize(im, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC)
    g = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY); hsv = cv2.cvtColor(a, cv2.COLOR_BGR2HSV)
    dark = g < cfg.get("wall_gray", 135)
    if cfg.get("neutral"): dark &= (a.max(2) < 115) | ((a[..., 1] < 60) & (a[..., 2] > 60) & (a[..., 0] > 60) & (a.max(2) < 170))   # bản vẽ tô màu: chỉ nhận nét đen (và viền tím lõi thang)
    wall = cv2.morphologyEx(dark.astype(np.uint8)*255, cv2.MORPH_OPEN, odd(cfg.get("wall_min", .15)))
    wall = cv2.morphologyEx(wall, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    fp = np.zeros(g.shape, np.uint8)
    for u in cfg["units"] + [{"pts": p} for p in cfg.get("core", [])]:
        cv2.fillPoly(fp, [np.array([[(x-x0)*K, (y-y0)*K] for x, y in u["pts"]], np.int32)], 255)
    wall[cv2.dilate(fp, odd(.68)) == 0] = 0
    wood = ((hsv[..., 0] > 8) & (hsv[..., 0] < 28) & (hsv[..., 1] > 30) & (hsv[..., 2] > 190)).astype(np.uint8)*255
    room = cv2.morphologyEx(wood, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    cx, cy = (x0+x1)/2, (y0+y1)/2
    M = lambda p: [round((p[0]/K+x0-cx)*s, 3), round((cy-p[1]/K-y0)*s, 3)]; N = lambda p: [round((p[0]-cx)*s, 3), round((cy-p[1])*s, 3)]
    # đồ đạc trong phòng sàn gỗ: mảng trắng kín bên trong → giường (đủ to) / tủ
    solid = np.zeros(g.shape, np.uint8); cs, _ = cv2.findContours(room, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE); cv2.drawContours(solid, cs, -1, 255, -1)
    solid = cv2.morphologyEx(solid, cv2.MORPH_CLOSE, odd(1.)); solid[wall > 0] = 0
    if cfg.get("wood"):                       # phòng sàn gỗ khai tay, cắt theo viền nhà
        solid[:] = 0
        for w in cfg["wood"]: cv2.rectangle(solid, (int((w[0]-x0)*K), int((w[1]-y0)*K)), (int((w[2]-x0)*K), int((w[3]-y0)*K)), 255, -1)
        solid[fp == 0] = 0
    inner = cv2.bitwise_and(cv2.morphologyEx((g > 238).astype(np.uint8)*255, cv2.MORPH_CLOSE, np.ones((13, 13), np.uint8)), solid)
    inner = cv2.morphologyEx(inner, cv2.MORPH_OPEN, np.ones((25, 25), np.uint8))
    beds = []
    for c in cv2.findContours(inner, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]:
        x, y, w, h = cv2.boundingRect(c); wm, hm = w/K*s, h/K*s
        if 1.0 < min(wm, hm) < 2.6 and 1.5 < max(wm, hm) < 3 and cv2.contourArea(c) > .6*w*h:
            d = [("l", wall[y:y+h, max(0, x-45):x+4].mean()), ("r", wall[y:y+h, x+w-4:x+w+45].mean()), ("u", wall[max(0, y-45):y+4, x:x+w].mean()), ("d", wall[y+h-4:y+h+45, x:x+w].mean())]
            beds.append(["bed", *N((x/K+x0, y/K+y0)), *N(((x+w)/K+x0, (y+h)/K+y0)), max(d, key=lambda q: q[1])[0]])
    # viền ngoài cả tầng (căn hộ + lõi) để dựng khối toà nhà đúng dáng thật; bcut = trừ phần ban công lùi vào
    body = fp.copy()
    for b in cfg.get("balconies", []): cv2.rectangle(body, tuple(int((v-o)*K) for v, o in zip(b[:2], (x0, y0))), tuple(int((v-o)*K) for v, o in zip(b[2:], (x0, y0))), 0, -1)
    big = lambda m: max(polys(cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)), px(.04) if MINL else 5, 9000), key=lambda q: area(q["o"]))["o"]
    out = {"footprint": [M(p) for p in big(fp)], "body": [M(p) for p in big(body)], "scale": s, "size": [(x1-x0)*s, (y1-y0)*s],
           "walls": [{"o": [M(p) for p in w["o"]], "h": [[M(p) for p in h] for h in w["h"]]} for w in polys(wall, px(.035) if MINL else 3.2, px(.27)**2)],
           "wood": [{"o": [M(p) for p in w["o"]], "h": []} for w in polys(cv2.dilate(solid, np.ones((9, 9), np.uint8)), 4, 3000)],
           "units": [{**{k: v for k, v in u.items() if k != "pts"}, "pts": [N(p) for p in u["pts"]]} for u in cfg["units"]],
           "core": [[N(p) for p in c] for c in cfg.get("core", [])],
           "balconies": [[*N(b[:2]), *N(b[2:])] for b in cfg.get("balconies", [])],
           "furniture": (beds if cfg.get("auto_beds", True) else []) + [[f[0], *N(f[1:3]), *N(f[3:5]), f[5] if len(f) > 5 else "d"] for f in cfg.get("furniture", [])]}
    Path(sys.argv[2]).write_text(json.dumps(out, separators=(",", ":")),encoding='utf-8')
    print(f"tỷ lệ {s:.4f} m/px · {out['size'][0]:.1f} × {out['size'][1]:.1f} m · tường {len(out['walls'])} · giường {len(beds)}")
    for u in cfg["units"]: m = area(u["pts"])*s*s; print(f"  {u['name']}: vẽ {m:.1f} m² / công bố {u['area']} ({(m/u['area']-1)*100:+.1f}%)")
    v = np.full((*g.shape, 3), 245, np.uint8)
    q = lambda p: (int(((p[0]/s)+cx-x0)*K), int((cy-p[1]/s-y0)*K))
    for w in out["wood"]: cv2.fillPoly(v, [np.array([q(p) for p in w["o"]])], (150, 200, 235))
    for w in out["walls"]: cv2.fillPoly(v, [np.array([q(p) for p in r]) for r in [w["o"], *w["h"]]], (50, 50, 50))
    for f in out["furniture"]: cv2.rectangle(v, q(f[1:3]), q(f[3:5]), (200, 90, 30) if f[0] == "bed" else (60, 60, 220), 5)
    for i, u in enumerate(out["units"]): cv2.polylines(v, [np.array([q(p) for p in u["pts"]])], True, (0, 160, 0), 5)
    cv2.imwrite(str(Path(sys.argv[2]).with_suffix(".check.jpg")), cv2.addWeighted(v, .75, a, .25, 0)[::2, ::2])
main()
