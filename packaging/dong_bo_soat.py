"""Chép bộ đo khối + đo dấu (assets/kiem/do_khoi.js, do_dau.js) vào khuôn Motion Maps (kit/src/kit/soat.tsx).  python packaging/dong_bo_soat.py [--kiem]"""
import re
import sys
from pathlib import Path
R = Path(__file__).resolve().parents[1]
f = R / "assets" / "motion_maps" / "kit" / "src" / "kit" / "soat.tsx"
s = m = f.read_text(encoding="utf-8")
for ten, tep in (("DO", "do_khoi.js"), ("DAU", "do_dau.js")):
    js = (R / "assets" / "kiem" / tep).read_text(encoding="utf-8")
    js = js[js.index("()=>"):].strip()
    if "`" in js or "${" in js:                # nằm trong chuỗi mẫu của soat.tsx, có hai dấu này là hỏng cả khuôn
        sys.exit(f"{tep} không được có dấu ` hoặc ${{ — nối chuỗi bằng + / join")
    m = re.sub(r"(export const " + ten + r" = String\.raw`).*?(`\.trim\(\))", lambda x: x[1] + js + x[2], m, flags=re.S)
if "--kiem" in sys.argv:
    sys.exit(0 if m == s else "bộ đo trong khuôn Motion Maps cũ hơn assets/kiem — chạy packaging/dong_bo_soat.py")
f.write_text(m, encoding="utf-8")
