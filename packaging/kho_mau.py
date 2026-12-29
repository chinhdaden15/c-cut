"""Tính bảng màu của kho kiểu (thagent/kho_nen.py BANG_MAU). Chạy tay khi thêm / đổi màu: python packaging/kho_mau.py → ghi lại khối BANG_MAU.
KHÔNG tính lúc mở app (hàng chục giây)."""
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from thagent.kho_nen import rgb, tron, tuong_phan  # noqa: E402

_DAT = {"than": ("#101114", "#EFEDE8"), "muc": ("#0C1420", "#EDF0F4"), "reu": ("#0E1512", "#ECF0EA"), "nau": ("#15110E", "#F3ECE2"),
        "man": ("#151015", "#F3ECF0"), "co_vit": ("#0B1517", "#E8F0F0"), "cham": ("#0F111F", "#EDEDF6"), "thep": ("#14181C", "#ECEEF0"), "o_liu": ("#13140F", "#F1F0E3")}
_MAU = """vang_nang F2B632 than|ho_phach F59E0B nau|vang_chanh E3D026 o_liu|vang_cat D9B676 nau|dong_co C98A4B nau|cam_dat D9703B nau|cam_tuoi FF7A1A than|cam_dao FF9966 man
san_ho FF6F61 man|do_co EF3B36 than|do_gach C4482F nau|do_ruou C22B4C man|hong_sen F0568C man|hong_phan F29CB7 man|hong_tim D94FB4 man|tim_hue 9B5DE5 cham
tim_lavender B9A2F5 cham|tim_than 7257E8 cham|cham_xanh 5661F2 cham|xanh_dien 3D7BFF muc|xanh_troi 45A9F5 muc|xanh_bien 1E90C8 muc|xanh_bang 8FD3F4 muc|xanh_ngoc 22D3C5 co_vit
xanh_co_vit 159A9C co_vit|bac_ha 7BE0B8 reu|luc_bao 27B87A reu|xanh_la 4CC04A reu|xanh_non A6D83C o_liu|xanh_reu 7F9F55 reu|o_liu A9A63C o_liu|xanh_thong 3E8E6C reu
xanh_suong C9D1DA thep|xam_xanh 8FA6BC thep|kem_vang EADBC0 nau|vang_bo F4EFE4 than|xanh_thep 5B8DB0 thep|cam_san 2EC4D6 than|do_cherry E8274B than|tim_mo A9709C man
dat_nung C77B58 nau|mu_tat D6A21E o_liu|xanh_lam 6C8CFF cham|xanh_denim 4C77B5 muc|la_sen 58B09C co_vit|hong_dat D48A84 man|vang_kim D4AF37 than|do_son FF4B3E nau
xanh_neon_diu 5FE0A0 than|tim_oai_huong 8E7CC3 thep|cam_mat_ong E8A03E nau|xanh_ho 3BA99C reu|hong_ruou B5476B man|xanh_phan A8C5E2 thep|cam_do F25C2E than|la_chuoi 8CCB5E reu
be_am D8C3A5 nau|xanh_duong_dam 2F6BD8 muc|nho 8A4FBF man|ca_cao B07B56 nau"""
MAU: dict[str, dict] = {}
for _r in _MAU.replace("\n", "|").split("|"):
    _n, _h, _d = _r.split()
    MAU[_n] = dict(acc="#" + _h, dat=_d, toi=_DAT[_d][0], sang=_DAT[_d][1])



# ---------------- chỉnh cả kho cho NỔI (2026-12-29, người dùng: "chữ nâu xám trên nền nâu đâu thấy gì"):
#   nền tối ngả tông NGƯỢC với chữ, không còn nền nâu; màu nhấn đủ tươi (độ tươi ≥ 46) và đủ sáng; trên nền sáng thì đậm mà vẫn tươi, không pha đen thành nâu bùn.
def _lin(x): return x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4
def _f(t): return t ** (1 / 3) if t > .008856 else 7.787 * t + 16 / 116
def _lch(h: str) -> tuple:
    r, g, b = (_lin(int(h[i:i + 2], 16) / 255) for i in (1, 3, 5))
    x, y, z = _f((.412453 * r + .357580 * g + .180423 * b) / .950456), _f(.212671 * r + .715160 * g + .072169 * b), _f((.019334 * r + .119193 * g + .950227 * b) / 1.088754)
    a, b = 500 * (x - y), 200 * (y - z)
    return 116 * y - 16, math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360


def _hex(L: float, C: float, H: float) -> str:
    """Lab → hex; ngoài dải màu màn hình thì bớt độ tươi (không cắt cụt làm lệch tông)."""
    n = lambda t: t ** 3 if t > .206893 else (t - 16 / 116) / 7.787
    while True:
        fy = (L + 16) / 116
        x, y, z = .950456 * n(fy + C * math.cos(math.radians(H)) / 500), n(fy), 1.088754 * n(fy - C * math.sin(math.radians(H)) / 200)
        v = (3.240479 * x - 1.53715 * y - .498535 * z, -.969256 * x + 1.875991 * y + .041556 * z, .055648 * x - .204043 * y + 1.057311 * z)
        if C <= 4 or all(-.004 <= c <= 1.004 for c in v):
            return "#" + "".join(f"{int(round(255 * (12.92 * c if c <= .0031308 else 1.055 * c ** (1 / 2.4) - .055))):02X}" for c in (min(1, max(0, c)) for c in v))
        C -= 1.


_NGUOC = {"am": (("#0C1220", "#EEF1F5"), ("#101114", "#F1F1EF"), ("#0A1518", "#EAF0F1")),              # chữ vàng / cam / đỏ cam → nền ngả lạnh
          "luc": (("#101114", "#F3EFE7"), ("#140F1A", "#F3EEF3"), ("#0C1120", "#EEF0F6")),             # lục / ngọc → than, mận, chàm
          "lam": (("#111112", "#F4F0E8"), ("#140F18", "#F5EFEC"), ("#0B1416", "#F2F1EA")),             # lam / chàm → than, mận, cổ vịt
          "tim": (("#0B1417", "#EEF2EF"), ("#0E1118", "#F1F1EC"), ("#111112", "#F4F1EA"))}             # tím / hồng / đỏ sen → cổ vịt, chàm than
# (tông màu nhấn nhỏ, (tông trên, tương phản), (tông dưới, tương phản)) — mỗi cặp nhìn ra khác hẳn nhau
_CAP_NONG = [(46., (62., 2.6), (32., 4.6)),                           # cam → đỏ
             (20., (58., 2.6), (4., 4.6)),                            # cam → hồng sen
             (52., (76., 2.0), (50., 3.6)),                           # hổ phách → cam cháy
             (352., (54., 2.7), (332., 5.0)),                         # hoàng hôn: cam → tím hồng
             (34., (30., 4.4), (60., 2.9)),                           # đỏ → cam
             (8., (24., 3.2), (350., 5.2))]                           # san hô → đỏ mận
_CAP_LUC = (132., (122., 2.0), (146., 3.6))
_dem = 0

for _i, (_n, _m) in enumerate(MAU.items()):
    _L, _C, _H = _lch(_m["acc"])
    _nh = "am" if 32 <= _H < 112 else "luc" if 112 <= _H < 215 else "lam" if 215 <= _H < 298 else "tim"
    _m["toi"], _m["sang"] = _NGUOC[_nh][_i % 3]
    _C = max(_C, 46.)
    _dich = 5. if _C >= 60 else 7.                                    # màu rực: 5:1 đã nổi; màu dịu phải sáng hơn mới nổi
    _a = _hex(_L, _C, _H)
    while tuong_phan(_a, _m["toi"]) < _dich and _L < 92:
        _L += 1.
        _a = _hex(_L, _C, _H)
    _m["acc"] = _a
    _nong = 50 <= _H <= 118                                           # vàng / ô liu làm đậm thành nâu bùn → chuyển sang họ cam – đỏ – hồng (ngả lục thì sang lục), chia nhiều cặp kẻo màu vàng nào cũng ra cùng một kiểu
    if _nong:
        _H2, *_cap = _CAP_LUC if _H >= 100 else _CAP_NONG[_dem % len(_CAP_NONG)]
        _dem += _H < 100
    else:
        _H2 = _H
    _l = 56.
    while tuong_phan(_hex(_l, 78., _H2), _m["sang"]) < 4.8 and _l > 20:
        _l -= 1.
    _m["dam"] = _hex(_l, 78., _H2)
    # chữ TO trên nền sáng: hai màu RỰC chuyển tông (lam → chàm, cam → đỏ, lục → ngọc), không pha đen — pha đen ra chữ đục, bệt (người dùng chê 2026-12-29)
    _t = _H2
    _xoay = -30 if 30 <= _t < 112 else 24
    for _k, _hh, _muc in ([("ruc1", *_cap[0]), ("ruc2", *_cap[1])] if _nong else [("ruc1", _t, 2.0 if 112 <= _t < 225 else 2.6), ("ruc2", _t + _xoay, 3.6 if 112 <= _t < 225 else 4.6)]):
        _l = 74.
        while tuong_phan(_hex(_l, 100., _hh), "#FAFAF8") < _muc and _l > 25:
            _l -= 1.
        _m[_k] = _hex(_l, 100., _hh)

_giu: list = []                                                       # màu sau khi chỉnh gần trùng nhau thì bỏ bớt: kho chỉ đếm kiểu nhìn ra khác
for _n in list(MAU):
    _L, _C, _H = _lch(MAU[_n]["acc"]); _v = np.array([_L, _C * math.cos(math.radians(_H)), _C * math.sin(math.radians(_H))])
    if any(float(np.linalg.norm(_v - _w)) < 6.5 for _w in _giu):
        del MAU[_n]
    else:
        _giu.append(_v)




if __name__ == "__main__":
    f = ROOT / "thagent" / "kho_nen.py"
    s = f.read_text(encoding="utf-8")
    a, b = s.index('BANG_MAU = """'), s.index('"""', s.index('BANG_MAU = """') + 15)
    cot = ("acc", "toi", "sang", "dam", "ruc1", "ruc2")
    f.write_text(s[:a] + 'BANG_MAU = """\n' + "\n".join(n + " " + " ".join(m[c][1:] for c in cot) for n, m in MAU.items()) + "\n" + s[b:], encoding="utf-8")
    print(len(MAU), "màu")
