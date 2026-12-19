"""Truy vấn OpenStreetMap (Overpass) có thử nhiều máy chủ + User-Agent, lưu JSON thô.
Dùng: python osm.py <out.json> "<truy vấn Overpass QL không có [out:json];>"
Ví dụ cao tốc / đường lớn quanh dự án:
  python osm.py hw.json 'way["highway"~"motorway|trunk"](10.785,106.735,10.80,106.765);out tags geom;'
TÌM ĐỊA DANH THEO TÊN quanh dự án (phân khu, phố thương mại, trường, sân vận động… — kể cả trạm xe buýt / điểm mang tên nó):
  python osm.py find <out.json> "<tên 1>|<tên 2>" <lat> <lon> [bán kính m, mặc định 3000]
  vd: python osm.py find soho.json "SOHO|Grand View|Grandview|King's College" 10.8024 106.7740
  → in danh sách ứng viên (loại, tên, toạ độ, cách tâm bao nhiêu m); out.json có hình học (way/relation: geom) để vẽ ranh."""
import json, math, re, sys, time, urllib.parse, urllib.request
MIRRORS = ["https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter", "https://maps.mail.ru/osm/tools/overpass/api/interpreter"]
CORNER = sys.argv[1] == "corner"
if CORNER:
    # GÓC GIAO hai đường theo tên (bài báo / Google ghi "nằm ở góc đường X và Y") → toạ độ giao lộ thật
    #   python osm.py corner <out.json> "<đường X>" "<đường Y>" <lat> <lon> [bán kính m, mặc định 3000]
    out, ra, rb, lat, lon = sys.argv[2], sys.argv[3], sys.argv[4], float(sys.argv[5]), float(sys.argv[6])
    rad = float(sys.argv[7]) if len(sys.argv) > 7 else 3000
    dy, dx = rad / 111320, rad / (111320 * math.cos(math.radians(lat)))
    bb = f"{lat - dy:.5f},{lon - dx:.5f},{lat + dy:.5f},{lon + dx:.5f}"
    q = (f'[out:json][timeout:90];way["highway"]["name"~"{ra}",i]({bb})->.a;way["highway"]["name"~"{rb}",i]({bb})->.b;'
         f'node(w.a)->.na;node(w.b)->.nb;node.na.nb;out;.a out tags geom;.b out tags geom;')
    sys.argv[1:] = [out]
FIND = sys.argv[1] == "find"
if FIND:
    out, names, lat, lon = sys.argv[2], sys.argv[3], float(sys.argv[4]), float(sys.argv[5])
    rad = float(sys.argv[6]) if len(sys.argv) > 6 else 3000
    pat = names.replace('"', "").replace("'", ".")
    dy, dx = rad / 111320, rad / (111320 * math.cos(math.radians(lat)))   # khung vuông (nhanh hơn around + regex, hay quá giờ)
    bb = f"{lat - dy:.5f},{lon - dx:.5f},{lat + dy:.5f},{lon + dx:.5f}"
    q = f'[out:json][timeout:90];(nwr["name"~"{pat}",i]({bb});nwr["name:en"~"{pat}",i]({bb}););out tags geom;'
    sys.argv[1:] = [out]
elif not CORNER:
    q = "[out:json][timeout:90];" + sys.argv[2]


def _corner(path):
    d = json.load(open(path, encoding="utf-8"))
    nodes = [e for e in d.get("elements", []) if e["type"] == "node"]
    ways = [e for e in d.get("elements", []) if e["type"] == "way"]
    if nodes:
        for n in nodes:
            print(f"GIAO LỘ  {n['lat']:.6f},{n['lon']:.6f}  (node {n['id']})")
        return
    # hai đường không chung nút (đường đôi / có dải phân cách) → cặp điểm gần nhau nhất
    A = [g for w in ways if re.search(ra, w["tags"].get("name", ""), re.I) for g in w.get("geometry", [])]
    B = [g for w in ways if re.search(rb, w["tags"].get("name", ""), re.I) for g in w.get("geometry", [])]
    if not A or not B:
        print(f"không thấy đường: {ra if not A else rb}"); return
    k = math.cos(math.radians(lat))
    best = min(((p, q) for p in A for q in B), key=lambda pq: (pq[0]["lat"] - pq[1]["lat"]) ** 2 + ((pq[0]["lon"] - pq[1]["lon"]) * k) ** 2)
    p, q = best
    gap = math.hypot((p["lat"] - q["lat"]) * 111320, (p["lon"] - q["lon"]) * 111320 * k)
    print(f"GẦN GIAO NHẤT  {(p['lat'] + q['lat']) / 2:.6f},{(p['lon'] + q['lon']) / 2:.6f}  (hai đường cách {gap:.0f} m)")


def _report(path):
    d = json.load(open(path, encoding="utf-8"))
    rows = []
    for e in d.get("elements", []):
        t = e.get("tags", {})
        if "lat" in e:
            la, lo = e["lat"], e["lon"]
        elif e.get("geometry"):
            la = sum(g["lat"] for g in e["geometry"]) / len(e["geometry"]); lo = sum(g["lon"] for g in e["geometry"]) / len(e["geometry"])
        elif e.get("bounds"):
            b = e["bounds"]; la, lo = (b["minlat"] + b["maxlat"]) / 2, (b["minlon"] + b["maxlon"]) / 2
        else:
            continue
        dist = math.hypot((la - lat) * 111320, (lo - lon) * 111320 * math.cos(math.radians(lat)))
        kind = next((f"{k}={t[k]}" for k in ("landuse", "building", "leisure", "amenity", "shop", "highway", "public_transport", "place", "tourism") if k in t), "")
        rows.append((dist, f"{e['type']} {e['id']:>11}  {round(la, 6)},{round(lon if False else lo, 6)}  {dist:6.0f} m  {kind:28} {t.get('name', '')}"))
    for _, r in sorted(rows):
        print(r)
    if not rows:
        print("KHÔNG thấy trên OSM — thử tên khác (tiếng Anh / viết liền / tên thương mại), rồi tới mặt bằng tổng thể của chủ đầu tư (SKILL.md §Địa danh)")
for it in range(3):
    for m in MIRRORS:
        try:
            r = urllib.request.urlopen(urllib.request.Request(m, data=urllib.parse.urlencode({"data": q}).encode(), headers={"User-Agent": "map-kit-demo/1.0"}), timeout=120)
            b = r.read()
            if b.lstrip().startswith(b"{") and b'"remark": "runtime error' not in b:   # quá giờ → thử máy chủ khác
                open(sys.argv[1], "wb").write(b); print("ok", m, len(b))
                if FIND:
                    _report(sys.argv[1])
                if CORNER:
                    _corner(sys.argv[1])
                sys.exit(0)
        except Exception as e:
            print("lỗi", m, e)
    time.sleep(5)
sys.exit("Overpass không trả lời")
