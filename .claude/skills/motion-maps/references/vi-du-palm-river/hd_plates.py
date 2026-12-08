import sys, json
from pathlib import Path
KIT = Path.cwd()   # chạy trong <pdir>/rmap
sys.path.insert(0, str(KIT / "tools"))
from plate import build
from PIL import Image, ImageFilter
JOBS = [("pr2_city", 10.787, 106.749, 9.0, 14.0, 15),   # toàn cảnh khu Đông (c_city)
        ("pr2_near", 10.7950, 106.7580, 3.0, 3.2, 17),  # quanh dự án, nút giao, cầu Bà Dạt
        ("pr2_fine", 10.7915, 106.7620, 0.55, 0.55, 19)] # công trường Palm River
for name, lat, lon, hw, hh, z in JOBS:
    build(name, lat, lon, hw, hh, z)
    for c in json.load(open(KIT / f"public/plates/{name}/meta.json"))["chunks"]:
        p = KIT / "public" / c["file"]
        Image.open(p).filter(ImageFilter.UnsharpMask(radius=1.4, percent=70, threshold=2)).save(p, quality=93)
    print("done", name, flush=True)
