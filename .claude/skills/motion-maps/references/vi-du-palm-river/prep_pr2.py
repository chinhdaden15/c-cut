"""Dữ liệu bản đồ video Palm River (bản có giọng đọc) → src/pr2.json
- Ranh KĐT Palm City: dò lại sát mép bờ sông / mép đường trên tấm pr_lot (z18), giữ góc, không làm tròn.
- Tuyến đường: lấy lại lộ trình OSM đã tính trong src/palm.json."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from mapdata import Frame, plates, KIT
from plate import xlon, ylat

LAT0, LON0 = 10.793309, 106.761886          # ghim dự án trên bản đồ của palmrivers.vn
fr = Frame(LAT0, LON0)
M = json.load(open(KIT / "public/plates/pr_lot/meta.json"))["chunks"][0]
from plate import lonx, laty
GX0, GY0, S = lonx(M["west"], 18), laty(M["north"], 18), M["w"] / 1400   # toạ độ dò trên ảnh thu nhỏ 1400 px
def tr(pts): return [fr.loc(ylat(GY0 + y * S, 18), xlon(GX0 + x * S, 18)) for x, y in pts]
PC = [(482.5, 666), (570, 641), (635, 626), (700, 609), (770, 594), (820, 585), (895, 573), (918, 569), (919, 645), (921.5, 710), (922.5, 770), (920, 830), (909, 870), (887.5, 904), (860, 927.5), (820, 942.5), (770, 948), (720, 946), (670, 939), (630, 929), (595, 914), (565, 894), (540, 870), (522.5, 842.5), (507.5, 810), (495, 772.5), (485, 740), (480, 700)]   # dò lại 12/2026: bắc = mép nam đường song hành cao tốc, đông / nam / tây = mép nước sông
old = json.load(open(KIT / "src/palm.json"))
P = {k: fr.loc(*v) for k, v in {
    "pr": (LAT0, LON0), "ga_anphu": (10.80213, 106.74225), "nutgiao": (10.7924, 106.7520), "badat": (10.7934, 106.7547), "thuthiem": (10.7741, 106.7210),
    "q1": (10.7769, 106.7009), "gc": (10.8000, 106.7752), "c_city": (10.787, 106.749), "c_near": (10.7935, 106.7600), "c_mid": (10.7935, 106.7525), "c_ga": (10.7990, 106.7500),
}.items()}
PRA = [(647.5, 839.5), (677.5, 837.0), (702.5, 837.5), (730.0, 839.5), (745.0, 842.5), (758.75, 853.75), (773.75, 871.25), (787.5, 888.75), (798.75, 906.25), (802.5, 916.25), (792.5, 918.0), (760.0, 917.0), (725.0, 913.25), (695.0, 908.0), (671.25, 900.5), (655.0, 892.0), (647.5, 883.75), (646.25, 860.0)]   # ranh phân khu Palm River ~1,9 ha: khu đất trống, dò phía trong mép 3 đường nội khu (không lấn đường chung), phía nam dãy nhà phố (đối chiếu flycam)
P["pr_site"] = tr([(725, 880)])[0]          # công trường Palm River: dải giữa dãy nhà phố và bờ sông (đối chiếu flycam 9/2026)
P["heights"] = tr([(585, 830)])[0]; P["residence"] = tr([(770, 788)])[0]
HW = json.load(open(KIT.parent / "palm_river/osm/hw.json"))["elements"]
hw = [[fr.loc(g["lat"], g["lon"]) for g in w["geometry"]] for w in HW if w["tags"].get("highway") == "motorway"]   # cao tốc TP.HCM – Long Thành – Dầu Giây (OSM)
D = {"hw": hw, "outline": tr(PC), "pr_area": tr(PRA), "places": P, "routes": old["routes"],
     "plates": plates(fr, ["pr_wide", "pr2_city", "pr_mid", "pr2_near", "pr_lot", "pr2_fine"])}
json.dump(D, open(KIT / "src/pr2.json", "w"), separators=(",", ":"))
print("ok", len(json.dumps(D)) // 1024, "KB")
