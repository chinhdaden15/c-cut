"""Ảnh xem trước một vùng (lat, lon, nửa cạnh km) từ ô đệm Esri, có lưới để dò toạ độ. In ra hệ số đổi điểm ảnh → lat/lon."""
import sys, math
sys.path.insert(0, __import__("os").path.dirname(__file__))
from plate import lonx, laty, xlon, ylat, tile
from PIL import Image, ImageDraw
lat, lon, hk, z, out = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
dlat = hk / 110.574; dlon = hk / (111.320 * math.cos(math.radians(lat)))
x0, x1 = int(lonx(lon - dlon, z)), int(lonx(lon + dlon, z)); y0, y1 = int(laty(lat + dlat, z)), int(laty(lat - dlat, z))
im = Image.new("RGB", (x1 - x0, y1 - y0))
for a in range(x0 // 256, x1 // 256 + 1):
    for b in range(y0 // 256, y1 // 256 + 1):
        im.paste(Image.open(tile(z, a, b)), (a * 256 - x0, b * 256 - y0))
S = 1000 / im.size[0]; im = im.resize((1000, int(im.size[1] * S))); d = ImageDraw.Draw(im)
for g in range(0, 1001, 100):
    d.line([(g, 0), (g, im.size[1])], fill=(255, 0, 0)); d.line([(0, g), (1000, g)], fill=(255, 0, 0))
    for h in range(0, 1001, 200): d.text((g + 2, h + 2), f"{g},{h}", fill="yellow")
im.save(out, quality=85)
print("px->", x0, y0, S, z)
