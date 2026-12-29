"""Kho kiểu — MÀU và NỀN dùng chung cho mọi skill (người dùng yêu cầu 2026-12-29: khách ghét lặp lại, clip nào cũng một nền một màu là chán).

Nền vẽ bằng numpy MỘT lần rồi dùng cho cả hai đường dựng (khung ô người nói trong layouts.py và cảnh HTML trong minimal.py) → luôn khớp nhau.
Luật cũ vẫn giữ: nền chỉ tối (than / xanh đen / tông rất trầm) hoặc sáng ngà; màu tươi chỉ ở chi tiết nhỏ; không quả cầu gradient, không hai màu chéo,
không lưới sàn phối cảnh, không radar, không tia sáng.
"""
from __future__ import annotations

import math
from functools import lru_cache

import cv2
import numpy as np

# tên: (màu nhấn, nền tối, nền sáng)
# tên · màu nhấn trên nền tối · nền tối · nền sáng · màu nhấn trên nền sáng · hai màu rực cho chữ TO trên nền sáng (do packaging/kho_mau.py tính sẵn — không sửa tay)
BANG_MAU = """
vang_nang F2B632 0C1220 EEF1F5 C13400 EF7C00 E20026
ho_phach F59E0B 101114 F1F1EF D20042 F97500 DB006A
vang_chanh E3D026 0A1518 EAF0F1 B84000 F2A300 E54D00
vang_cat DEB565 0C1220 EEF1F5 CB007C FF6A00 C200B2
dong_co D29252 101114 F1F1EF CC1C23 EA002F E97200
cam_dat EF824C 0A1518 EAF0F1 CB0058 FE4459 C90080
cam_tuoi FF7A1A 0C1220 EEF1F5 C13400 EF7C00 E20026
cam_dao FF9966 101114 F1F1EF D20042 F97500 DB006A
san_ho FF6F61 0A1518 EAF0F1 CD1A25 FF6C5E DB006C
do_co F6423B 0C1220 EEF1F5 CC1D23 FF6C5C DB006A
do_gach DD5D42 101114 F1F1EF C72A14 FF6D4E DE005D
do_ruou E75069 111112 F4F1EA D10047 FE697E E20000
hong_sen F0568C 0B1417 EEF2EF CE0066 FF6599 E00037
hong_phan FF95B8 0E1118 F1F1EC CD006D FF649F E0003F
hong_tim D94FB4 111112 F4F1EA BF119A FF58D3 DB006E
tim_hue A465EE 0B1417 EEF2EF 8348CC BB7FFF CE00B1
tim_lavender B9A2F5 0E1118 F1F1EC 6852D6 A488FE C600CA
tim_than 8A6BFF 111112 F4F1EA 6B51D5 A688FF C600C8
cham_xanh 7676FE 0B1417 EEF2EF 4F58DC 958EFF BC1FDB
xanh_dien 477EFF 140F18 F5EFEC 0062DC 7B95FF 9A3BEC
xanh_troi 45A9F5 0B1416 F2F1EA 006DA8 00A3F7 006CEC
xanh_bien 00A9EE 111112 F4F0E8 006F9E 00A5E8 0073D0
xanh_bang 79D5FF 140F18 F5EFEC 007193 04A8D7 0075B4
xanh_ngoc 08D4C5 0C1120 EEF0F6 00756D 0CC8BB 088F9B
xanh_co_vit 00B2B4 101114 F3EFE7 007476 08C7CA 0090A8
bac_ha 6AE2B5 140F1A F3EEF3 007756 06C894 069189
luc_bao 27B87A 0C1120 EEF0F6 00784B 00CA82 009484
xanh_la 4CC04A 101114 F3EFE7 007A13 00CD2C 00966A
xanh_non A6D83C 140F1A F3EEF3 4D7300 89C200 009633
xanh_reu 87AB59 0C1120 EEF0F6 407500 77C800 009547
o_liu A9A63C 0C1220 EEF1F5 1F7900 81C600 00963E
xanh_thong 3EB284 140F1A F3EEF3 007752 00CC8F 029186
xanh_suong AAD5FE 0B1416 F2F1EA 016EA2 03A4EF 0070DC
kem_vang FED885 101114 F1F1EF B84000 F2A300 E54D00
vang_bo FFEEC3 0A1518 EAF0F1 C50078 FF6A00 C200B2
cam_san 00C5D9 140F1A F3EEF3 00737F 0DC2D5 088CB0
do_cherry F83A57 111112 F4F1EA D2003C FF6A74 D23300
tim_mo D683C4 0B1417 EEF2EF B91EA3 FE53E2 DA0077
dat_nung DF8860 101114 F1F1EF CC1C23 EA002F E97200
mu_tat D6A21E 0A1518 EAF0F1 CB0058 FE4459 C90080
xanh_lam 6C8CFF 111112 F4F0E8 0061DE 7C94FE 9E3DEE
xanh_denim 6AA1F1 140F18 F5EFEC 006ABB 499DFF 575CFE
la_sen 06B59A 0C1120 EEF0F6 007663 01CAAC 049093
hong_dat ED817B 0B1417 EEF2EF D00A2F FF6B68 C64900
vang_kim D4AF37 101114 F1F1EF C13400 EF7C00 E20026
xanh_neon_diu 5FE0A0 101114 F3EFE7 00784B 00CA81 009484
cam_mat_ong E8A03E 0A1518 EAF0F1 CD0040 F97500 DB006A
xanh_ho 06B1A2 101114 F3EFE7 00756B 00C6B5 008F9A
hong_ruou ED7A9C 0E1118 F1F1EC CE0065 FF6598 E10035
xanh_phan 87C8FF 0B1416 F2F1EA 006EA2 00A4EF 0070DC
cam_do F25C2E 0C1220 EEF1F5 C33205 FF6E40 DF0053
la_chuoi 8CCB5E 140F1A F3EEF3 2F7700 5DCB00 009756
nho A669DB 0E1118 F1F1EC 8945C9 C17BFE CF00AB
"""
MAU: dict[str, dict] = {r.split()[0]: dict(zip(("acc", "toi", "sang", "dam", "ruc1", "ruc2"), ("#" + x for x in r.split()[1:]))) for r in BANG_MAU.strip().splitlines()}


def rgb(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def tron(a: str, b: str, k: float) -> str:
    c = rgb(a) * (1 - k) + rgb(b) * k
    return "#" + "".join(f"{int(round(float(x) * 255)):02X}" for x in c)


def _choi(h: str) -> float:
    v = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]


def tuong_phan(a: str, b: str) -> float:
    a, b = sorted((_choi(a), _choi(b)), reverse=True)
    return (a + .05) / (b + .05)


def grad(mau: str) -> list:
    """gradient dọc của chữ chính theo màu nhấn (cùng công thức 4 nấc đang dùng trong neon.GRADS)."""
    a = MAU[mau]["acc"]
    return [(0, tron(a, "#FFFFFF", .94)), (.35, tron(a, "#FFFFFF", .55)), (.72, a), (1, a)]          # chân chữ KHÔNG tô tối: chìm vào nền


def dam(mau: str) -> str:
    """màu nhấn dùng TRÊN NỀN SÁNG / thẻ giấy."""
    return MAU[mau]["dam"]


# ---------------------------------------------------------------- nền: mỗi hàm trả nét 0..1 (H×W) trên lưới toạ độ px của khung 1080
def _soc(u, buoc, day):
    d = np.abs((u / buoc + .5) % 1 - .5) * buoc
    return np.clip(day / 2 + .6 - d, 0, 1)


def _cell(x, y, a, b=None):
    b = b or a
    return np.floor(x / a), np.floor(y / b), x % a - a / 2, y % b - b / 2


def _hash(i, j, k=0):
    v = np.sin(i * 127.1 + j * 311.7 + k * 74.7) * 43758.5453
    return v - np.floor(v)


def _nhieu(H, W, s, seed=3, oct=3):
    r, out, a, t = np.random.RandomState(seed), 0, 1., 0
    for o in range(oct):
        n = max(2, int(max(H, W) / s * 2 ** o))
        g = cv2.resize(r.rand(n + 3, n + 3).astype(np.float32), (max(H, W),) * 2, interpolation=cv2.INTER_CUBIC)[:H, :W]
        out, t, a = out + g * a, t + a, a * .5
    return out / t


NET = {
    "tron": lambda x, y, k: x * 0,
    "luoi": lambda x, y, k: np.maximum(_soc(x, 72 * k, 1.6), _soc(y, 72 * k, 1.6)),
    "luoi_net_dut": lambda x, y, k: np.maximum(_soc(x, 96 * k, 1.8) * ((y % 18) < 9), _soc(y, 96 * k, 1.8) * ((x % 18) < 9)),
    "ban_ve": lambda x, y, k: np.maximum(np.maximum(_soc(x, 40 * k, 1) * .4, _soc(y, 40 * k, 1) * .4), np.maximum(_soc(x, 200 * k, 2.4), _soc(y, 200 * k, 2.4))),
    "cham": lambda x, y, k: np.clip(2.6 * k ** 1.2 + .6 - np.hypot(*_cell(x, y, 40 * k)[2:]), 0, 1),
    "cham_so_le": lambda x, y, k: np.clip(4.4 * k - np.hypot((x + (np.floor(y / (52 * k)) % 2) * 45 * k) % (90 * k) - 45 * k, y % (52 * k) - 26 * k), 0, 1),
    "cham_to_dan": lambda x, y, k: np.clip(np.clip(y / 1300, 0, 1) * 13 * k - np.hypot(*_cell(x, y, 34 * k)[2:]), 0, 1),
    "cham_to_dan_ngang": lambda x, y, k: np.clip(np.clip(1 - x / 1300, 0, 1) * 13 * k - np.hypot(*_cell(x, y, 34 * k)[2:]), 0, 1),
    "vong_nho": lambda x, y, k: np.clip(1.8 - np.abs(np.hypot(*_cell(x, y, 84 * k)[2:]) - 20 * k), 0, 1),
    "soc_dung": lambda x, y, k: _soc(x, 54 * k, 1.8),
    "soc_ngang": lambda x, y, k: _soc(y, 44 * k, 1.8),
    "soc_cheo": lambda x, y, k: _soc((x + y) * .7071, 40 * k, 1.8),
    "soc_cheo_nguoc": lambda x, y, k: _soc((x - y * .5) * .9, 64 * k, 2.2),
    "cot_lon": lambda x, y, k: ((np.floor(x / (180 * k)) % 2) * .55).astype(np.float32),
    "bac_ngang": lambda x, y, k: ((y / (240 * k)) % 1) * .7,
    "la_cot": lambda x, y, k: ((x / (150 * k)) % 1) * .75,
    "caro": lambda x, y, k: ((np.floor(x / (90 * k)) + np.floor(y / (90 * k))) % 2) * .42,
    "caro_lon": lambda x, y, k: _hash(np.floor(x / (216 * k)), np.floor(y / (216 * k))) * .6,
    "gach": lambda x, y, k: np.maximum(_soc(y, 70 * k, 2), _soc(x + (np.floor(y / (70 * k) + .5) % 2) * 85 * k, 170 * k, 2)),
    "mat_cao": lambda x, y, k: np.maximum(_soc((x + y * .6), 110 * k, 2), _soc((x - y * .6), 110 * k, 2)),
    "zigzag": lambda x, y, k: _soc(y + np.abs((x / (90 * k)) % 1 - .5) * 70 * k, 58 * k, 2.4),
    "song": lambda x, y, k: _soc(y + np.sin(x / (95 * k)) * 26 * k, 50 * k, 2),
    "song_lon": lambda x, y, k: _soc(y + np.sin(x / (260 * k)) * 120 * k + np.sin(x / (120 * k) + 1) * 26 * k, 62 * k, 2),
    "dau_cong": lambda x, y, k: (lambda c: np.maximum((np.abs(c[2]) < 2) & (np.abs(c[3]) < 13 * k), (np.abs(c[3]) < 2) & (np.abs(c[2]) < 13 * k)))(_cell(x, y, 92 * k)).astype(np.float32),
    "dau_cheo": lambda x, y, k: (lambda c: ((np.abs(np.abs(c[2]) - np.abs(c[3])) < 2) & (np.abs(c[2]) < 9)))(_cell(x, y, 78 * k)).astype(np.float32),
    "net_ngan": lambda x, y, k: (lambda c: ((np.abs(c[2]) < 1.7) & (np.abs(c[3]) < 20 * k * _hash(c[0], c[1])))) (_cell(x, y, 46 * k, 62 * k)).astype(np.float32),
    "cung_tron": lambda x, y, k: (lambda c: (lambda f, a: np.clip(2.1 - np.minimum(np.abs(np.hypot(c[2] * f + a, c[3] + a) - a), np.abs(np.hypot(c[2] * f - a, c[3] - a) - a)), 0, 1))
                                  (np.where(_hash(c[0], c[1]) > .5, 1, -1), 55 * k))(_cell(x, y, 110 * k)),
    "gap_giay": lambda x, y, k: (lambda c: np.where(c[2] * np.where(_hash(c[0], c[1]) > .5, 1, -1) > c[3], .6, .1) * (.5 + .5 * _hash(c[0], c[1], 2)))(_cell(x, y, 150 * k)),
    "vay": lambda x, y, k: (lambda r, yy: np.clip(2 - np.abs(np.hypot((x + (r % 2) * 60 * k) % (120 * k) - 60 * k, yy) - 58 * k), 0, 1))(np.floor(y / (60 * k)), y % (60 * k)),
    "to_ong": lambda x, y, k: _ong(x, y, 62 * k),
    "tam_giac": lambda x, y, k: np.maximum(np.maximum(_soc(y, 86.6 * k, 2), _soc(x * .866 + y * .5, 86.6 * k, 2)), _soc(x * .866 - y * .5, 86.6 * k, 2)),
    "dong_muc": lambda x, y, k: _muc(x, y, k),
    "mach_dien": lambda x, y, k: (lambda c, h: np.maximum(np.where(h > .5, (np.abs(c[2]) < 1.4), (np.abs(c[3]) < 1.4)) * 1., np.clip(6 - np.hypot(c[2], c[3]), 0, 1) * (h > .78)))
                                  (_cell(x, y, 80 * k), _hash(*_cell(x, y, 80 * k)[:2])),
    "kim_loai": lambda x, y, k: cv2.GaussianBlur(np.random.RandomState(4).rand(*x.shape).astype(np.float32), (0, 0), sigmaX=60 * k, sigmaY=.8) * 5 % 1 * .5,
    "van_go": lambda x, y, k: _soc(x + (_nhieu(*x.shape, 700, 9, 2) - .5) * 520 * k + np.sin(y / 420) * 30, 34 * k, 2) * .8,
    "be_tong": lambda x, y, k: np.clip((_nhieu(*x.shape, 260 * k, 5, 5) - .32) * 1.9, 0, 1) * .75,
    "khung_vien": lambda x, y, k: _vien(x, y, 40 * k),
    "goc_ngam": lambda x, y, k: _goc(x, y, 56, 120 * k),
    "thuoc_canh": lambda x, y, k: np.maximum(_soc(y, 18 * k, 1.8) * (x < np.where((np.floor(y / (18 * k) + .5) % 5) == 0, 54, 28)), _soc(y, 18 * k, 1.8) * (x > x.max() - np.where((np.floor(y / (18 * k) + .5) % 5) == 0, 54, 28))),
    "bong_cua_so": lambda x, y, k: _cua(x, y, k),
    "bong_rem": lambda x, y, k: _rem(x, y, k),
}
NHO_LON = {"luoi", "cham", "cham_so_le", "soc_dung", "soc_ngang", "soc_cheo", "cot_lon", "gach", "mat_cao", "song", "dau_cong", "cung_tron", "gap_giay", "vay",
           "to_ong", "tam_giac", "caro_lon", "song_lon", "zigzag"}      # hoạ tiết đổi cỡ thì nhìn khác hẳn → có thêm bản lớn


def _ong(x, y, s):
    a, b = np.array([1.5 * s, .866 * s]), 1.732 * s
    best = [np.full(x.shape, 1e9, np.float32), np.full(x.shape, 1e9, np.float32)]
    q = np.floor(x / a[0])
    for dq in (0, 1):
        cx = (q + dq) * a[0]
        for dr in (0, 1):
            off = ((q + dq) % 2) * a[1]
            cy = (np.floor((y - off) / b) + dr) * b + off
            d = np.maximum(np.abs(y - cy), np.abs(x - cx) * .866 + np.abs(y - cy) * .5)
            best = [np.minimum(best[0], d), np.where(d < best[0], best[0], np.minimum(best[1], d))]
    return np.clip(2.6 - (best[1] - best[0]), 0, 1)


def _muc(x, y, k):
    n = cv2.GaussianBlur(_nhieu(*x.shape, 620 * k, 11, 2), (0, 0), 6) * 16
    gy, gx = np.gradient(n)
    d = np.abs((n + .5) % 1 - .5) / np.maximum(np.hypot(gx, gy), 1e-4)
    return np.clip(1.6 - d, 0, 1)


def _vien(x, y, m):
    W, H = x.max(), y.max()
    d = np.minimum(np.minimum(x, W - x), np.minimum(y, H - y))
    return np.maximum(np.clip(1.8 - np.abs(d - m), 0, 1), np.clip(1.2 - np.abs(d - m - 14), 0, 1) * .6)


def _goc(x, y, m, L):
    W, H = x.max(), y.max()
    dx, dy = np.minimum(x, W - x), np.minimum(y, H - y)
    return (((np.abs(dx - m) < 2) & (dy >= m) & (dy < m + L)) | ((np.abs(dy - m) < 2) & (dx >= m) & (dx < m + L))).astype(np.float32)


def _cua(x, y, k):
    u, v = x + y * .42, y - x * .1
    m = ((u % (330 * k)) > 34) & ((v % (430 * k)) > 34) & (u > 420) & (u < 420 + 990 * k)
    return cv2.GaussianBlur(m.astype(np.float32), (0, 0), 13) * .62


def _rem(x, y, k):
    m = (((y + x * .35) % (74 * k)) > 36 * k) & (x > 150)
    return cv2.GaussianBlur(m.astype(np.float32), (0, 0), 8) * np.clip(1.25 - x / 1500, 0.15, 1) * .6


NEN: dict[str, dict] = {}
for _k in NET:
    for _t in ("toi", "sang"):
        NEN[f"{_k}.{_t}"] = dict(net=_k, tong=_t, k=1.0)
        if _k in NHO_LON:
            NEN[f"{_k}.lon.{_t}"] = dict(net=_k, tong=_t, k=2.2)
_DEN = {"tren": (.5, .02, .8, .45), "trai": (.05, .2, .6, .7), "phai": (.95, .2, .6, .7), "duoi": (.5, 1.0, .85, .4), "giua": (.5, .45, .55, .5)}
for _d in _DEN:                                             # ánh đèn mềm, không hoạ tiết
    if _d != "tren":
        NEN[f"den_{_d}.toi"] = dict(net="tron", tong="toi", k=1.0, den=_d)


@lru_cache(maxsize=12)
def ve(nen: str, mau: str, W: int, H: int) -> np.ndarray:
    """ảnh nền H×W×3 float 0..1 RGB (tĩnh). Chuyển động (trôi rất chậm) do nơi dùng thêm."""
    n, c = NEN[nen], MAU[mau]
    s = min(W, H) / 1080
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32) / s
    net = np.asarray(NET[n["net"]](xx, yy, n["k"]), np.float32)
    u, v = xx / xx.max(), yy / yy.max()
    toi = n["tong"] == "toi"
    base = rgb(c["toi"] if toi else c["sang"])
    cx, cy, rx, ry = _DEN[n.get("den", "tren")]
    den = np.exp(-(((u - cx) / rx) ** 2 + ((v - cy) / ry) ** 2))
    vig = np.clip(1 - .5 * ((u - .5) ** 2 / .5 + (v - .47) ** 2 / .5), 0, 1)
    if toi:
        sang = np.clip(base * 2.2 + .05, 0, 1)
        img = base[None, None] * (.55 + .45 * vig)[..., None] + (den * (.17 if "den" in n else .085))[..., None] * (sang * .8 + .25)
        img = img + (net * (.45 + .55 * vig) * .15)[..., None] * (np.float32(.5) + rgb(c["acc"]) * .45)
    else:
        # nền sáng = trắng sạch, chỉ ngả rất nhẹ ở rìa; hoa văn tan dần về giữa để sau chữ luôn trống
        ria = np.clip(np.hypot((u - .5) / .62, (v - .47) / .58), 0, 1) ** 2
        img = np.float32(.985) * (1 - .6 * ria)[..., None] + base[None, None] * (.6 * ria)[..., None]
        img = img - (net * .11 * (.12 + .88 * ria))[..., None] * (1.1 - rgb(c["dam"]) * .75)
    return np.clip(img, 0, 1).astype(np.float32)
