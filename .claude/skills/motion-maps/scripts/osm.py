"""Truy vấn OpenStreetMap (Overpass) có thử nhiều máy chủ + User-Agent, lưu JSON thô.
Dùng: python osm.py <out.json> "<truy vấn Overpass QL không có [out:json];>"
Ví dụ cao tốc / đường lớn quanh dự án:
  python osm.py hw.json 'way["highway"~"motorway|trunk"](10.785,106.735,10.80,106.765);out tags geom;'"""
import sys, time, urllib.parse, urllib.request
MIRRORS = ["https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter", "https://maps.mail.ru/osm/tools/overpass/api/interpreter"]
q = "[out:json][timeout:90];" + sys.argv[2]
for it in range(3):
    for m in MIRRORS:
        try:
            r = urllib.request.urlopen(urllib.request.Request(m, data=urllib.parse.urlencode({"data": q}).encode(), headers={"User-Agent": "map-kit-demo/1.0"}), timeout=120)
            b = r.read()
            if b.lstrip().startswith(b"{"):
                open(sys.argv[1], "wb").write(b); print("ok", m, len(b)); sys.exit(0)
        except Exception as e:
            print("lỗi", m, e)
    time.sleep(5)
sys.exit("Overpass không trả lời")
