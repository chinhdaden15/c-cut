"""Kho bản đồ: tải ảnh vệ tinh Esri World Imagery (lưu đệm từng ô trong cache/), ghép thành tấm "plate"
cắt thành mảnh ≤4096 px, chỉnh tông tối, ghi public/plates/<name>/ + meta.json.
Dùng: python plate.py <name> <lat> <lon> <nửa_rộng_km> <nửa_cao_km> <zoom>"""
import json, math, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageEnhance

KIT = Path(__file__).resolve().parents[1]
CACHE = KIT / "cache" / "esri"
URL = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
UA = "Mozilla/5.0 (map-kit demo)"
CHUNK = 4096

def lonx(lon, z): return (lon + 180) / 360 * 2 ** z * 256
def laty(lat, z):
    s = math.sin(math.radians(lat)); return (0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * 2 ** z * 256
def xlon(x, z): return x / (2 ** z * 256) * 360 - 180
def ylat(y, z): n = math.pi - 2 * math.pi * y / (2 ** z * 256); return math.degrees(math.atan(math.sinh(n)))

def tile(z, x, y):
    p = CACHE / str(z) / str(x) / f"{y}.jpg"
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        for k in range(4):
            try:
                req = urllib.request.Request(URL.format(z=z, x=x, y=y), headers={"User-Agent": UA})
                data = urllib.request.urlopen(req, timeout=30).read(); p.write_bytes(data); break
            except Exception as e:
                time.sleep(1 + k)
        else:
            raise RuntimeError(f"tile {z}/{x}/{y}")
    return p

def build(name, lat, lon, hw_km, hh_km, z):
    dlat = hh_km / 110.574; dlon = hw_km / (111.320 * math.cos(math.radians(lat)))
    x0, x1 = int(lonx(lon - dlon, z)), int(lonx(lon + dlon, z))
    y0, y1 = int(laty(lat + dlat, z)), int(laty(lat - dlat, z))
    tx = range(x0 // 256, x1 // 256 + 1); ty = range(y0 // 256, y1 // 256 + 1)
    jobs = [(z, a, b) for a in tx for b in ty]
    print(name, "tiles", len(jobs), flush=True)
    with ThreadPoolExecutor(6) as ex: paths = list(ex.map(lambda j: tile(*j), jobs))
    W, H = x1 - x0, y1 - y0
    im = Image.new("RGB", (W, H))
    for (zz, a, b), p in zip(jobs, paths):
        im.paste(Image.open(p).convert("RGB"), (a * 256 - x0, b * 256 - y0))
    # tông tối, giảm màu, hơi lạnh (giống mẫu) — độ tối còn chỉnh thêm trong Remotion
    im = ImageEnhance.Color(im).enhance(0.55)
    im = ImageEnhance.Contrast(im).enhance(1.12)
    r, g, b = im.split(); b = b.point(lambda v: min(255, int(v * 1.06 + 4))); r = r.point(lambda v: int(v * 0.94))
    im = Image.merge("RGB", (r, g, b))
    out = KIT / "public" / "plates" / name; out.mkdir(parents=True, exist_ok=True)
    chunks = []
    for cy in range(0, H, CHUNK):
        for cx in range(0, W, CHUNK):
            w, h = min(CHUNK, W - cx), min(CHUNK, H - cy)
            fn = f"{cx // CHUNK}_{cy // CHUNK}.jpg"
            im.crop((cx, cy, cx + w, cy + h)).save(out / fn, quality=90)
            chunks.append({"file": f"plates/{name}/{fn}", "west": xlon(x0 + cx, z), "east": xlon(x0 + cx + w, z),
                           "north": ylat(y0 + cy, z), "south": ylat(y0 + cy + h, z), "w": w, "h": h})
    meta = {"name": name, "zoom": z, "size": [W, H], "chunks": chunks,
            "attribution": "Esri, Maxar, Earthstar Geographics, and the GIS User Community"}
    json.dump(meta, open(out / "meta.json", "w"), indent=1)
    print(name, W, "x", H, "chunks", len(chunks), flush=True)

if __name__ == "__main__":
    a = sys.argv[1:]; build(a[0], float(a[1]), float(a[2]), float(a[3]), float(a[4]), int(a[5]))
