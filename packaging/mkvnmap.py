import json, math, sys
src, out = sys.argv[1], sys.argv[2]
d = json.load(open(src))
f = next(f for f in d['features'] if f['properties'].get('ADM0_A3') == 'VNM')
polys = f['geometry']['coordinates']
K = math.cos(math.radians(16))
def P(c): return (c[0] * K, -c[1])
def dp(pts, eps):
    if len(pts) < 3: return pts
    a, b = pts[0], pts[-1]; dx, dy = b[0]-a[0], b[1]-a[1]; L = math.hypot(dx, dy) or 1e-12
    i, dm = 0, -1
    for j in range(1, len(pts)-1):
        p = pts[j]; dd = abs(dy*p[0] - dx*p[1] + b[0]*a[1] - b[1]*a[0]) / L
        if dd > dm: i, dm = j, dd
    if dm > eps: return dp(pts[:i+1], eps)[:-1] + dp(pts[i:], eps)
    return [a, b]
def dpr(r, eps):          # vòng kín: tách tại điểm xa điểm đầu nhất rồi rút gọn hai nửa
    a = r[0]; k = max(range(len(r)), key=lambda j: (r[j][0]-a[0])**2 + (r[j][1]-a[1])**2)
    return dp(r[:k+1], eps)[:-1] + dp(r[k:] + [r[0]], eps)[:-1]
def area(r): return abs(sum(r[i][0]*r[i-1][1] - r[i-1][0]*r[i][1] for i in range(len(r)))) / 2
rings = sorted([[P(c) for c in poly[0]] for poly in polys], key=area, reverse=True)
main, others = rings[0], rings[1:]
hs, ts, isl = [], [], []
for r in others:
    lon = sum(p[0] for p in r) / len(r) / K; lat = -sum(p[1] for p in r) / len(r)
    cx, cy = sum(p[0] for p in r)/len(r), sum(p[1] for p in r)/len(r)
    if lon > 110.5 and lat > 15: hs.append((cx, cy))
    elif lon > 113 and lat < 12.5: ts.append((cx, cy))
    else: isl.append(r)
mainS = dpr(main, .008)
islS = [s for s in (dpr(r, .004) for r in isl if area(r) > 1.5e-5) if len(s) >= 3]
allp = mainS + [p for r in islS for p in r] + hs + ts
x0, x1 = min(p[0] for p in allp), max(p[0] for p in allp); y0, y1 = min(p[1] for p in allp), max(p[1] for p in allp)
S = 1 / (y1 - y0)       # chuẩn hoá: cao = 1, rộng = (x1-x0)/(y1-y0)
n = lambda p: [round((p[0]-x0)*S, 4), round((p[1]-y0)*S, 4)]
data = {"w": round((x1-x0)*S, 4), "h": 1, "main": [n(p) for p in mainS], "isl": [[n(p) for p in r] for r in islS],
        "hs": [n(p) for p in hs], "ts": [n(p) for p in ts],
        "hn": n(P((105.85, 21.03))), "hcm": n(P((106.70, 10.78)))}
js = ("/* Bản đồ Việt Nam — dữ liệu Natural Earth 1:10m, bản góc nhìn Việt Nam (ne_10m_admin_0_countries_vnm), MIỀN CÔNG CỘNG\n"
      " * https://www.naturalearthdata.com — gồm đất liền, đảo ven bờ, quần đảo Hoàng Sa (hs) và quần đảo Trường Sa (ts).\n"
      " * Toạ độ chuẩn hoá: kinh độ·cos16°, vĩ độ đảo dấu; cao = 1. Sinh bởi script, KHÔNG sửa tay. */\n"
      "window.VNMAP = " + json.dumps(data, separators=(',', ':')) + ";\n")
open(out, 'w').write(js)
print(len(mainS), len(islS), len(hs), len(ts), data['w'], len(js))
