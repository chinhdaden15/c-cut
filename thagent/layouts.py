"""Kiểu khung hình cho video một người nói (Talking Head) — ngoài đổi cỡ cảnh (framing.py). Học từ ghost-editor
(Seoul list: cảnh thu vào thẻ; Product page: người nói trên thẻ bo góc; Whiteboard: chia đôi bảng / mặt) và EditAtlas
("ease the camera back from the bottom edge with a blurred fill").

plan.layouts = [{"kind": "card" | "split" | "pullback", "start": frame, "end": frame, …}]
  card      cảnh quay thu vào một THẺ bo góc ở trên (giữ mặt + ngực, ~80% bề ngang), nền là bản mờ tối của chính cảnh → nửa dưới
            trống cho MG / chữ (bento, so sánh, danh sách). y: tâm thẻ 0..1 (mặc định 0.34); scale 0.80; band [0.08, 0.62] dải nguồn giữ lại
  split     chia đôi: TẤM PANEL phía trên (đồ hoạ / bảng), mặt người nói dời xuống nửa dưới. color: màu panel (mặc định kính tối),
            seam: mép dưới panel 0..1 (mặc định 0.47)
  pip       (mẫu talking head Remotion đã duyệt 2026-12) người nói thu vào Ô VUÔNG bo góc / Ô TRÒN ở góc trên, phần còn lại là
            NỀN TỐI (navy | studio) có lưới mảnh trôi chậm → vùng dưới (y ≈ 34–72% khung) trống cho thẻ MG (mg2 kind "pip_cards").
            shape: portrait (chữ nhật dọc 3:4 góc phải trên, x 590–960 / y 250–744) | landscape (chữ nhật ngang 16:9 trên cùng,
            x 120–960 / y 236–708) | square; KHÔNG dùng circle (người dùng chê). corner: tr | tl; src: [cx, cy, rộng] phần khung nguồn
            quanh mặt (bỏ trống → tự canh theo mặt); KHUNG NGANG 1920×1080: portrait = ô dọc bên phải (tl: bên trái), square = ô
            vuông, landscape = ô ngang — phần còn lại là vùng đồ hoạ (VUNG). noi true: ô nhỏ nổi trên cảnh phủ khung (bản đồ). bg: beam | spot | navy | studio | paper — đổi giữa các video (không lặp nền cũ).
  pullback  lùi khung từ mép dưới (thu nhỏ ~82%), lấp phần trên bằng bản mờ của chính cảnh → chừa chỗ TRÊN ĐẦU cho chữ lớn
Vào / ra mượt 10 frame (expo). Trong lúc khung đổi, chữ nhấn / callout / sân khấu (vốn đặt theo khung thường) tạm ẩn,
phụ đề xuống dải dưới; đặt MG2 kiểu chồng (bg "none") vào vùng trống của khung đó.
"""
from __future__ import annotations

import math

import cv2
import numpy as np

KINDS = {"card", "split", "pullback", "pip"}
# x, y, rộng, cao, bo góc (khung 1080 ngang). Người dùng 2026-12-10: KHÔNG dùng ô tròn — ưu tiên chữ nhật DỌC / NGANG.
PIP_BOX = {"square": (600, 300, 340, 340, 42), "portrait": (590, 250, 370, 494, 34), "landscape": (120, 236, 840, 472, 34),
           "circle": (120, 320, 272, 272, 136)}
PIP_BOX.update({"giua": (260, 150, 560, 560, 40), "rong": (110, 158, 860, 520, 36), "nho": (660, 232, 300, 400, 30)})   # ô vuông giữa trên (tự động); ô nhỏ nổi trên bản đồ
# Bố cục người dùng chốt 2026-12-29 (dự án có bộ kiểu): video NGANG = ô dọc luôn bên TRÁI, đồ hoạ bên phải; hoặc ô ngang ở TRÊN, đồ hoạ ở dưới.
# Video DỌC = ô ngang đặt THẤP, đồ hoạ ở trên; hoặc ô dọc trên-trái, đồ hoạ bên phải + bên dưới. Không đặt gì lệch phải (hàng icon TikTok / Reels): x 120–960.
# Ô ngang: NỬA TRÊN đầu nhô ra khỏi ô (đúng mức này, không cắt cao tới cổ — người dùng chốt 2026-12-29), đè lên chữ. "doc" = ô dọc trên-trái to và dài hơn "portrait" cũ. Lớp: người > ô > chữ (noi_len).
PIP_BOX.update({"doc": (120, 110, 440, 620, 38), "noi_nua": (120, 900, 840, 670, 38), "ngang_duoi": (120, 740, 840, 580, 38)})
DAU_NOI = {"noi_nua": (450, 540, .55), "noi_tren": (270, 320, .55)}      # đầu (đỉnh tóc → cằm) cao min, max px; phần đầu nằm ngoài ô
# khung NGANG 1920×1080: x, y, rộng, cao, bo góc (góc "tr"; "tl" = lật ngang)
PIP_BOX_H = {"portrait": (1256, 104, 564, 752, 40), "square": (1140, 130, 680, 680, 40), "landscape": (960, 238, 860, 484, 36),
             "giua": (1140, 130, 680, 680, 40), "rong": (960, 238, 860, 484, 36), "nho": (1450, 92, 370, 494, 32)}
PIP_BOX_H["noi_tren"] = (460, 232, 1000, 290, 36)
# vùng đồ hoạ cạnh ô người nói (x0, y0, x1, y1) — trên dải phụ đề, trong vùng an toàn
VUNG = {"v": {"doc": (110, 800, 970, 1284), "noi_nua": (120, 110, 960, 660), "ngang_duoi": (120, 110, 960, 692), "landscape": (110, 756, 970, 1306), "giua": (110, 776, 970, 1300), "rong": (110, 776, 970, 1300), "portrait": (110, 800, 970, 1306), "square": (110, 700, 970, 1306)},
        "h": {"noi_tren": (120, 580, 1800, 848), "portrait": (100, 112, 1186, 848), "square": (100, 120, 1076, 836), "giua": (100, 120, 1076, 836), "landscape": (100, 130, 896, 836)}}
TU_DONG = {"v": [("rong", "tr"), ("giua", "tr")], "h": [("portrait", "tr"), ("square", "tl"), ("portrait", "tl"), ("square", "tr")]}   # xoay vòng cho đỡ lặp
PIP_SHAPES = ("portrait", "landscape", "square")


def hop(shape: str, corner: str | None, ngang: bool) -> tuple[float, float, float, float, float]:
    """ô người nói (px theo khung 1080 cạnh ngắn)."""
    box = PIP_BOX_H if ngang else PIP_BOX
    shape = "portrait" if shape == "circle" or shape not in box else shape
    x, y, w, h, r = box[shape]
    if corner == "tl" and not (not ngang and shape in ("landscape", "giua", "rong", "ngang_duoi", "noi_nua", "doc")):
        x = (1920 if ngang else 1080) - x - w
    return x, y, w, h, r


def vung(shape: str, corner: str | None, ngang: bool) -> tuple[float, float, float, float]:
    """vùng đặt đồ hoạ khi người nói ở trong ô."""
    v = VUNG["h" if ngang else "v"]
    x0, y0, x1, y1 = v.get(shape) or v["portrait"]
    if ngang and corner == "tl":
        x0, x1 = 1920 - x1, 1920 - x0
    return x0, y0, x1, y1
_FACE: dict = {}
_DUONG: dict = {}          # (start, end) của ô → vị trí mặt từng frame
_BG: dict = {}
EASE_F = 10


def _ease(u: float) -> float:
    u = min(max(u, 0.0), 1.0)
    return 1 - math.pow(2, -10 * u) if u < 1 else 1.0


def _ease2(u: float) -> float:
    """in-out mạnh (bezier .87,0,.13,1 xấp xỉ) — khung thu / bung dứt khoát như mẫu."""
    u = min(max(u, 0.0), 1.0)
    return 16 * u ** 5 if u < 0.5 else 1 - (-2 * u + 2) ** 5 / 2


def _cong(L, u: float) -> float:
    """đường cong thu / bung ô: dự án mới ("em", khung_yen.py) trôi êm, dự án cũ giữ đường cong gắt."""
    if not L.get("em"):
        return _ease2(u)
    u = min(max(u, 0.0), 1.0)
    return u * u * u * (u * (6 * u - 15) + 10)


def _truot(L, f: int) -> float:
    """0..1: ô liền trước đã trượt sang ô L tới đâu."""
    return _cong(L, (f - int(L["start"]) + 1) / (int(L.get("ease_f", TRUOT)) if L.get("em") else TRUOT))


KE = 24                                    # hai ô người nói cách nhau ít hơn chừng này frame → trượt thẳng ô cũ sang ô mới (không bung ra rồi thu vào)
TRUOT = 18


def _ke(plan, L) -> tuple[dict | None, dict | None]:
    """ô người nói liền trước / liền sau của L (sát nhau)."""
    ps = sorted((x for x in getattr(plan, "layouts", None) or [] if x.get("enabled", True) and x.get("kind") == "pip"), key=lambda x: int(x["start"]))
    i = next((j for j, x in enumerate(ps) if x is L), -1)
    if i < 0:
        return None, None
    t = ps[i - 1] if i > 0 and int(L["start"]) - int(ps[i - 1]["end"]) <= KE else None
    n = ps[i + 1] if i + 1 < len(ps) and int(ps[i + 1]["start"]) - int(L["end"]) <= KE else None
    return t, n


def at(plan, f: int):
    """(layout, k 0..1) đang hiệu lực ở frame f, hoặc (None, 0)."""
    for L in getattr(plan, "layouts", None) or []:
        if not L.get("enabled", True) or L.get("kind") not in KINDS:
            continue
        a, b = int(L["start"]), int(L["end"])
        if L.get("kind") == "pip":
            tr, sau = _ke(plan, L)
            b = int(sau["start"]) if sau else b
            if a <= f < b:
                n = int(L.get("ease_f", 16))
                return L, min(1.0 if tr else _cong(L, (f - a + 1) / n), 1.0 if sau else _cong(L, (b - f) / n))
            continue
        if a <= f < b:
            return L, min(_ease((f - a + 1) / EASE_F), _ease((b - f) / EASE_F))
    return None, 0.0


def _blur_bg(img: np.ndarray, dim: float = 0.45) -> np.ndarray:
    h, w = img.shape[:2]
    small = cv2.resize(img, (w // 8, h // 8), interpolation=cv2.INTER_AREA)
    small = cv2.GaussianBlur(small, (0, 0), 6)
    return cv2.resize(small, (w, h), interpolation=cv2.INTER_LINEAR) * (1 - dim)


def _round_mask(w: int, h: int, r: int) -> np.ndarray:
    m = np.zeros((h, w), np.float32)
    r = max(1, min(r, w // 2, h // 2))
    cv2.rectangle(m, (r, 0), (w - r, h), 1.0, -1)
    cv2.rectangle(m, (0, r), (w, h - r), 1.0, -1)
    for cx, cy in ((r, r), (w - r, r), (r, h - r), (w - r, h - r)):
        cv2.circle(m, (cx, cy), r, 1.0, -1, cv2.LINE_AA)
    return cv2.GaussianBlur(m, (0, 0), 1.0)


def _duong_mat(fr: list, fps: float, ti_le: float):
    """[cx, cy, bề rộng vùng lấy] cho TỪNG frame của một ô: mỗi cảnh quay (chỗ cắt trong clip) canh riêng theo mặt; trong một cảnh thì đứng yên,
    chỉ khi người đi lại xa mới trôi êm theo mặt. Trước đây lấy một vị trí chung cho cả ô → cảnh sau bị cắt mất mặt. None: không có mặt nào."""
    ok = [i for i, x in enumerate(fr) if x.get("mat")]
    if len(ok) < 3:
        return None
    v = np.array([[m[0] + m[2] / 2, m[1] + m[3] / 2, m[3]] for m in (fr[i]["mat"] for i in ok)], float)
    p = np.pad(v, ((2, 2), (0, 0)), mode="edge")
    v = np.stack([np.median(p[i:i + 5], axis=0) for i in range(len(v))])                     # bỏ khung nhận mặt sai lẻ tẻ
    cat = [0] + [i for i in range(1, len(v)) if max(abs(v[i, 0] - v[i - 1, 0]), abs(v[i, 1] - v[i - 1, 1])) > .035 * max(1, ok[i] - ok[i - 1]) ** .5
                 or max(v[i, 2], v[i - 1, 2]) > 1.25 * min(v[i, 2], v[i - 1, 2])] + [len(v)]
    out = np.zeros((len(fr), 3), np.float32)
    for n, (a, b) in enumerate(zip(cat, cat[1:])):
        t0, t1 = (0 if n == 0 else ok[a]), (len(fr) if n == len(cat) - 2 else ok[b])
        q, h = v[a:b], float(np.median(v[a:b, 2]))
        g = np.median(q, axis=0)
        x, y = np.full(t1 - t0, g[0]), np.full(t1 - t0, g[1])
        if max(np.ptp(np.percentile(q[:, 0], (3, 97))) * ti_le, np.ptp(np.percentile(q[:, 1], (3, 97)))) > .8 * h:      # đi lại xa hơn gần một khuôn mặt → theo mặt
            s = max(3, int(.35 * fps))
            k = np.exp(-.5 * (np.arange(-3 * s, 3 * s + 1) / s) ** 2); k /= k.sum()
            t = np.arange(t0, t1)
            x, y = (np.convolve(np.pad(np.interp(t, np.array(ok[a:b]), q[:, j]), 3 * s, mode="edge"), k, "valid") for j in (0, 1))
        out[t0:t1, 0], out[t0:t1, 1], out[t0:t1, 2] = x, y + .18 * h, min(.95, h * 2.6 / ti_le)
    return out


def set_anchors(plan, anchors_tl):
    """mặt người nói trong từng khung pip (tự canh ô vuông / tròn quanh mặt khi plan không ghi src)."""
    _FACE.clear(); _DUONG.clear()
    for L in getattr(plan, "layouts", None) or []:
        if L.get("kind") != "pip" or L.get("src"):
            continue
        a, b = int(L["start"]), int(L["end"])
        fr = [x for x in (anchors_tl or [])[a:b] if x.get("face_cx") is not None and x.get("face_bottom") is not None]
        if fr:
            cx = float(np.median([x["face_cx"] for x in fr]))
            fb = float(np.median([x["face_bottom"] for x in fr]))
            fh = float(np.median([x["face_h"] for x in fr]))
            if L.get("tu_dong") and L.get("shape") == "rong" and plan.height > plan.width and fh * plan.height * 2.0 > plan.width * 0.6:
                L["shape"] = "giua"                                  # mặt to trong khung: ô ngang sẽ cắt mất tóc / cằm → ô vuông (cùng vùng đồ hoạ)
            _FACE[(a, b)] = [cx, fb - fh * 0.42, min(0.95, fh * 2.6 * plan.height / max(1, plan.width))]
            d = _duong_mat(anchors_tl[a:b], plan.fps, plan.width / max(1, plan.height)) if L.get("can") or L.get("kk") else None    # chỉ dự án mới; dự án cũ giữ cách cắt đã chốt
            if d is not None:
                _DUONG[(a, b)] = d


def _grain(H: int, W: int, f: int) -> np.ndarray:
    """hạt phim (đổi mỗi 2 frame, 4 mẫu xoay vòng) — nền tối có sự sống mà không thành hoạ tiết."""
    key = ("grain", H, W)
    if key not in _BG:
        rs = np.random.RandomState(7)
        _BG[key] = [cv2.GaussianBlur(rs.randn(H // 2, W // 2).astype(np.float32), (0, 0), 0.6) for _ in range(4)]
    g = _BG[key][(f // 2) % 4]
    return cv2.resize(g, (W, H), interpolation=cv2.INTER_NEAREST)


def _light_bg(H: int, W: int, kind: str, f: int) -> np.ndarray:
    """nền ÁNH SÁNG kiểu minimalism (người dùng 2026-12-09/10): than gần đen + đèn rọi mềm từ trên 'thở' chậm;
    beam: thêm vệt sáng chéo như nắng qua cửa sổ lướt chậm qua khung; paper: giấy trắng ngà sáng giữa, tối góc."""
    key = ("light", H, W, kind)
    q = 4                                                             # dải sáng rất mềm: tính ở 1/4 cỡ rồi phóng lên (nhanh ~10 lần, mắt không thấy khác); hạt phim vẫn đủ cỡ
    if key not in _BG:
        yy, xx = np.mgrid[0:H // q, 0:W // q].astype(np.float32) * q + (q - 1) / 2
        spot = np.exp(-(((xx - W * 0.5) / (W * 0.75)) ** 2 + ((yy - H * 0.08) / (H * 0.42)) ** 2))
        vig = np.clip(1 - 0.55 * (((xx - W / 2) / (W * 0.8)) ** 2 + ((yy - H * 0.45) / (H * 0.75)) ** 2), 0, 1)
        _BG[key] = (xx, yy, spot, vig)
    xx, yy, spot, vig = _BG[key]
    t = f / 30.0
    breathe = 0.85 + 0.15 * math.sin(t * 2 * math.pi / 6.0)
    if kind == "paper":
        base = np.array([0.93, 0.91, 0.87], np.float32)
        img = base[None, None] * (0.86 + 0.14 * vig)[..., None] * (0.97 + 0.03 * breathe)
    else:
        col = np.array([0.043, 0.047, 0.058], np.float32) if kind != "navy_beam" else np.array([0.035, 0.05, 0.10], np.float32)
        img = col[None, None] + (spot * 0.11 * breathe)[..., None] * np.array([0.85, 0.9, 1.0], np.float32)
        if kind in ("beam", "navy_beam"):
            ph = (t / 9.0) % 1.0                                      # vệt sáng chéo đi qua khung mỗi ~9 s
            u = (xx * 0.8 + yy * 0.6) / (W * 0.8 + H * 0.6)
            beam = np.exp(-((u - (-0.25 + 1.5 * ph)) / 0.07) ** 2) * 0.07
            img = img + beam[..., None] * np.array([0.8, 0.88, 1.0], np.float32)
        img = img * (0.6 + 0.4 * vig)[..., None]
    img = cv2.resize(img.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
    g = _grain(H, W, f) * np.float32(0.012 if kind == "paper" else 0.018)
    return np.clip(cv2.add(img, cv2.merge([g, g, g])), 0, 1)


def _grid_bg(H: int, W: int, kind: str, f: int) -> np.ndarray:
    """nền tối của khung pip: navy / than + lưới mảnh quanh giữa khung (trôi chậm theo frame) — không màu chói.
    beam / spot / navy_beam / paper → nền ánh sáng (_light_bg)."""
    if kind in ("beam", "spot", "navy_beam", "paper"):
        return _light_bg(H, W, kind, f)
    key = (H, W, kind)
    if key not in _BG:
        col = np.array([0.039, 0.063, 0.133] if kind == "navy" else [0.067, 0.067, 0.075], np.float32)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        glow = np.exp(-(((xx - W * 0.5) / (W * 0.7)) ** 2 + ((yy - H * 0.42) / (H * 0.38)) ** 2)) * 0.05
        mask = np.clip(1.25 - np.hypot((xx - W * 0.5) / (W * 0.62), (yy - H * 0.48) / (H * 0.42)), 0, 1)
        _BG[key] = (col[None, None] + glow[..., None], mask)
    bg, mask = _BG[key]
    s = int(60 * W / 1080)
    off = int(f * 0.4) % s
    g = np.zeros((H, W), np.float32)
    g[(np.arange(H) + off) % s == 0, :] = 1
    g[:, (np.arange(W) + off) % s == 0] = 1
    return bg + (g * mask * 0.045)[..., None]


def _khung(L) -> tuple[str, str]:
    """(hoàn thiện mép, cỡ ô) theo bộ kiểu của video (L["kk"], thagent/kho_kieu.py); không có bộ → như mẫu đã duyệt."""
    if not L.get("kk"):
        return "", "vua"
    from . import kho_kieu as KK
    v, c, _ = KK.KHUNG[L["kk"]["khung"]]
    return v, c


def _nen(L, H: int, W: int, f: int) -> np.ndarray:
    """nền sau ô người nói: theo bộ kiểu (trôi rất chậm + hạt phim), hoặc nền cũ."""
    kk = L.get("kk")
    if not kk:
        return _grid_bg(H, W, L.get("bg", "beam"), f)
    key = ("kk", H, W, kk["nen"], kk["mau"])
    if key not in _BG:
        from . import kho_nen as KN
        _BG[key] = cv2.resize(KN.ve(kk["nen"], kk["mau"], W, H), (int(W * 1.04), int(H * 1.04)), interpolation=cv2.INTER_LINEAR)
    im = _BG[key]
    t = f / 30.0
    dx, dy = W * (.02 + .018 * math.sin(t / 9)), H * (.02 + .018 * math.cos(t / 11))
    bg = cv2.warpAffine(im, np.float32([[1, 0, -dx], [0, 1, -dy]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    g = _grain(H, W, f) * np.float32(.012)
    return np.clip(cv2.add(bg, cv2.merge([g, g, g])), 0, 1)


def _trang_tri(bg: np.ndarray, kieu: str, acc, x: int, y: int, w: int, h: int, r: int, sx: float, k: float) -> np.ndarray:
    """nét trang trí NGOÀI ô người nói (khung lệch, góc ngoặc) vẽ lên nền, nằm dưới ô."""
    if kieu not in ("lech", "ngoac") or k < 0.6:
        return bg
    m = np.zeros(bg.shape[:2], np.uint8)
    d, day = int(20 * sx), max(2, int(round((3 if kieu == "lech" else 5) * sx)))
    if kieu == "lech":
        to, trong = _round_mask(w, h, max(1, r)), _round_mask(max(2, w - 2 * day), max(2, h - 2 * day), max(1, r - day))
        vien = to.copy(); vien[day:day + trong.shape[0], day:day + trong.shape[1]] -= trong
        X, Y = x + d, y + d
        xa, xb, ya, yb = max(0, X), min(m.shape[1], X + w), max(0, Y), min(m.shape[0], Y + h)
        if xb > xa and yb > ya:
            m[ya:yb, xa:xb] = (np.clip(vien[ya - Y:yb - Y, xa - X:xb - X], 0, 1) * 255).astype(np.uint8)
    else:
        L_ = int(64 * sx)
        for cx, cy, ux, uy in ((x - d, y - d, 1, 1), (x + w + d, y - d, -1, 1), (x - d, y + h + d, 1, -1), (x + w + d, y + h + d, -1, -1)):
            cv2.line(m, (cx, cy), (cx + ux * L_, cy), 255, day, cv2.LINE_AA)
            cv2.line(m, (cx, cy), (cx, cy + uy * L_), 255, day, cv2.LINE_AA)
    a = (m.astype(np.float32) / 255 * min(1.0, (k - .6) / .4))[..., None]
    return bg * (1 - a) + np.float32(acc) * a


def noi_dau(shape: str, dau, W: int, H: int):
    """ô ngang nhô đầu. dau = (đỉnh tóc, cằm, tâm mặt x) tỉ lệ khung nguồn → (vùng nguồn, ô đích, (y đỉnh đầu, mép trái, mép phải của đầu)) px."""
    sx = min(W, H) / 1080
    x, y, bw, bh, _ = (v * sx for v in (PIP_BOX_H if W > H else PIP_BOX)[shape])
    nho_nhat, to_nhat, nho = DAU_NOI[shape]
    tren, cam, cx = (float(v) for v in dau)
    cao = max(1.0, (cam - tren) * H)
    s = min(max(nho_nhat * sx / cao, bw / W), to_nhat * sx / cao)
    s = max(s, (nho * cao * s + bh) / (H * (1 - tren)))             # nguồn phải đủ tới đáy ô
    bw = min(bw, s * W)
    x = (W - bw) / 2
    tx = min(max(W / 2 - cx * W * s, x + bw - s * W), x)            # mặt vào giữa ô, không hở mép nguồn
    dinh = y - nho * cao * s
    ty = dinh - tren * H * s
    g, nua = tx + cx * W * s, .43 * cao * s
    return ((x - tx) / s, (y - ty) / s, bw / s, bh / s), (x, y, bw, bh), (dinh, g - nua, g + nua, y)


def _o_dich(L, W: int, H: int, f: int | None = None):
    """→ (vùng nguồn quanh mặt, ô đích, bo góc) của một ô người nói, px."""
    ngang = W > H
    sx = min(W, H) / 1080
    shape = L.get("shape", "portrait")
    if H > W and L.get("can") and shape == "portrait":
        shape = "doc"
    if L.get("dau"):
        c, d, _ = noi_dau(shape, L["dau"], W, H)
        v = _khung(L)[0]
        return np.array(c, np.float32), np.array(d, np.float32), 2 * sx if v in ("vuong", "ngoac") else 96 * sx if v == "bo_to" else 38 * sx
    x, y, bw0, bh0, rad = (v * sx for v in hop(shape, L.get("corner"), ngang))
    kv, kc = _khung(L)
    if kv:                                                          # bộ kiểu: cỡ ô (cùng tâm, vùng đồ hoạ không đổi) + độ bo góc
        from . import kho_kieu as KK
        a, b = KK.CO[kc] if shape not in ("ngang_duoi", "doc") else (1.0, 1.0)
        x, y, bw0, bh0 = x + bw0 * (1 - a) / 2, y + bh0 * (1 - b) / 2, bw0 * a, bh0 * b
        rad = 2 * sx if kv in ("vuong", "ngoac") else 96 * sx if kv == "bo_to" else rad
    kh = (int(L["start"]), int(L["end"]))
    cx, cy, cs = L.get("src") or _FACE.get(kh) or [0.5, 0.3, 0.62]
    if f is not None and not L.get("src") and kh in _DUONG:
        cx, cy, cs = (float(q) for q in _DUONG[kh][min(max(f - kh[0], 0), len(_DUONG[kh]) - 1)])
    asp = bh0 / bw0                                                 # cao / rộng của ô đích
    cw = cs * W * (1.55 if shape in ("landscape", "rong", "ngang_duoi") else 1.18 if shape in ("giua", "square") else 1.0)   # ngang: lấy rộng hơn (thấy cả không gian quanh người)
    if ngang:
        cw = max(cw, H * 0.62 / asp)                                # khung ngang: không cắt quá sát mặt
    cw = min(cw, W, H / asp)
    ch = cw * asp
    cx0 = min(max(cx * W, cw / 2), W - cw / 2)
    cy0 = min(max(cy * H, ch / 2 * 0.9), H - ch / 2)
    return (np.array([cx0 - cw / 2, cy0 - ch * 0.45, cw, ch], np.float32), np.array([x, y, bw0, bh0], np.float32), rad)


def _pip(L, k: float, f: int, base: np.ndarray, alpha: np.ndarray, truoc=None):
    """truoc: ô liền trước (sát nhau) → trượt từ ô đó sang ô này trong TRUOT frame đầu."""
    H, W = base.shape[:2]
    ngang, sx = W > H, min(W, H) / 1080
    c1, d1, rad = _o_dich(L, W, H, f)
    m = 1.0
    if truoc is not None:
        m = _truot(L, f)
        c9, d9, r9 = _o_dich(truoc, W, H, f)
        c1, d1, rad = c9 + (c1 - c9) * m, d9 + (d1 - d9) * m, r9 + (rad - r9) * m
        c1[3] = c1[2] * d1[3] / d1[2]                                # giữ đúng tỉ lệ hình suốt lúc trượt
        c1[1] = min(max(float(c1[1]), 0.0), H - float(c1[3]))
    c0 = np.array([0, 0, W, H], np.float32)
    c = c0 + (c1 - c0) * k
    d = c0 + (d1 - c0) * k
    s = d[2] / c[2]
    M = np.float32([[s, 0, d[0] - c[0] * s], [0, s, d[1] - c[1] * s]])
    fg = cv2.warpAffine(base, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    a2 = cv2.warpAffine(alpha, M, (W, H), flags=cv2.INTER_LINEAR)
    dh = c[3] * s
    dh = min(dh, d[3]) if k >= 0.999 else dh
    r = int(rad * k)
    bx, by, bw, bh = int(round(d[0])), int(round(d[1])), max(2, int(round(d[2]))), max(2, int(round(dh)))
    pad = int(24 * sx * 4) + int(18 * sx) + 6                        # chỉ tính quanh ô (bóng đổ lan tới đâu tính tới đó), ngoài ra là nền
    X0, Y0, X1, Y1 = max(0, bx - pad), max(0, by - pad), min(W, bx + bw + pad), min(H, by + bh + pad)
    kv, _ = _khung(L)
    acc = None
    if kv:
        from . import kho_kieu as KK, kho_nen as KN
        acc = KN.rgb(KK.MAU[L["kk"]["mau"]]["acc"])
    key = ("o", W, H, bx, by, bw, bh, r, kv, str(acc))
    yen = k >= 0.999 and m >= 0.999                                  # ô đã đứng yên → mặt nạ, bóng, viền không đổi, dùng lại
    if yen and key in _BG:
        rm, sh, ring, A, B, C = _BG[key]
    else:
        rm = np.zeros((Y1 - Y0, X1 - X0), np.float32)
        mm = _round_mask(bw, bh, max(1, r))
        ya, yb, xa, xb = max(0, by), min(H, by + bh), max(0, bx), min(W, bx + bw)
        if yb > ya and xb > xa:
            rm[ya - Y0:yb - Y0, xa - X0:xb - X0] = mm[ya - by:yb - by, xa - bx:xb - bx]
        dy = int(18 * sx)
        lech = np.zeros_like(rm)
        lech[dy:] = rm[:rm.shape[0] - dy]
        sh = cv2.GaussianBlur(lech, (0, 0), 24 * sx) * np.float32(0.5 * k)
        day = 13 if kv == "nhan" else 3
        ring = np.clip(cv2.dilate(rm, np.ones((max(3, int(day * sx) | 1),) * 2, np.uint8)) - rm, 0, 1) * np.float32((0.6 if not ngang else 0.32) * k)   # viền trắng mảnh
        if kv == "nhan":                                             # viền màu nhấn dày
            ring = np.clip(ring / max(1e-3, (0.6 if not ngang else 0.32)), 0, 1)
        elif kv in ("khong", "lech", "ngoac"):
            ring = ring * 0
        A, B, C = (cv2.merge([v, v, v]) for v in ((1 - sh) * (1 - rm) * (1 - ring), rm * (1 - ring), ring))
        if kv == "nhan":
            C = C * acc
        if yen:
            for old in [q for q in _BG if q[0] == "o"][:-7]:
                del _BG[old]
            _BG[key] = (rm, sh, ring, A, B, C)
    bg = _nen(L, H, W, f)
    if m < 0.999 and (truoc.get("bg", "beam"), (truoc.get("kk") or {}).get("nen")) != (L.get("bg", "beam"), (L.get("kk") or {}).get("nen")):
        bg = _nen(truoc, H, W, f) * (1 - m) + bg * m
    if kv:
        bg = _trang_tri(bg, kv, acc, bx, by, bw, bh, r, sx, k)
    out = np.array(bg, np.float32)
    vung_ = (slice(Y0, Y1), slice(X0, X1))
    out[vung_] = cv2.add(cv2.add(cv2.multiply(out[vung_], A), cv2.multiply(np.ascontiguousarray(fg[vung_], np.float32), B)), C)
    al = np.zeros((H, W), np.float32)
    al[vung_] = a2[vung_] * rm
    O_NOI.clear()
    if L.get("dau"):                                                # đầu nhô khỏi ô: người (nền đã tách) vẽ phía TRÊN mép ô, đè lên cả chữ (noi_len)
        ng = np.zeros((H, W), np.float32)
        tren = max(0, min(H, by + 2))
        xa, xb = max(0, bx + r // 2), min(W, bx + bw - r // 2)
        ng[:tren, xa:xb] = np.clip((a2[:tren, xa:xb] - .3) / .55, 0, 1) * min(1.0, max(0.0, (k * m - .55) / .3))
        out = out * (1 - ng[..., None]) + fg * ng[..., None]
        al = np.maximum(al, ng)
        r_ = np.zeros((H, W), np.float32)
        r_[vung_] = np.clip(rm + ring, 0, 1)
        O_NOI.update(rm=np.maximum(r_, ng), bong=np.zeros((H, W), np.float32))
    if L.get("noi"):                                                # ô nổi trên bản đồ / clip phủ khung: render dán lại ô này lên trên cùng
        r_, s_ = np.zeros((H, W), np.float32), np.zeros((H, W), np.float32)
        r_[vung_], s_[vung_] = np.clip(rm + ring, 0, 1), sh
        O_NOI.update(rm=r_, bong=s_)
    return out, al


O_NOI: dict = {}


def hien_do_hoa(plan, f: int, L, k: float) -> float:
    """0..1: độ hiện của đồ hoạ cạnh ô người nói — chỉ hiện khi ô đã gần về chỗ, tắt trước khi ô bung ra (không bao giờ lướt ngang mặt)."""
    if not L or L.get("kind") != "pip" or L.get("noi"):
        return 1.0
    x = _ease2((k - 0.8) / 0.18)
    tr = _ke(plan, L)[0]
    if tr is not None:                                                # ô cũ đang trượt sang chỗ mới
        x = min(x, _ease2((_truot(L, f) - 0.8) / 0.18))
    return float(x)


def noi_len(L, out: np.ndarray, base: np.ndarray) -> np.ndarray:
    """cảnh phủ khung (bản đồ, clip) đã vẽ xong → dán ô người nói lên trên (base = khung đã thu người vào ô)."""
    if not L or not (L.get("noi") or L.get("dau")) or not O_NOI:
        return out
    rm = O_NOI["rm"][..., None]
    return out * (1 - O_NOI["bong"][..., None]) * (1 - rm) + base * rm


def apply(plan, f: int, base: np.ndarray, alpha: np.ndarray):
    """→ (base, alpha, layout | None, k). base float RGB 0..1, alpha float 0..1, cùng kích thước khung xuất."""
    L, k = at(plan, f)
    if L is None or k <= 0.001:
        return base, alpha, None, 0.0
    H, W = base.shape[:2]
    kind = L["kind"]
    if kind == "pip":
        o, a2 = _pip(L, k, f, base, alpha, _ke(plan, L)[0])
        return o, a2, L, k
    if kind == "pullback":
        s = 1 - (1 - float(L.get("scale", 0.82))) * k
        M = np.float32([[s, 0, (1 - s) * W / 2], [0, s, (1 - s) * H]])        # neo mép DƯỚI giữa
        bg = _blur_bg(base, 0.5)
        fg = cv2.warpAffine(base, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        m = cv2.warpAffine(np.ones((H, W), np.float32), M, (W, H), flags=cv2.INTER_LINEAR)[..., None]
        return bg * (1 - m) + fg * m, cv2.warpAffine(alpha, M, (W, H), flags=cv2.INTER_LINEAR), L, k
    if kind == "card":
        # thẻ giữ phần MẶT + NGỰC (dải nguồn y 8%–62%, ~4:5) thu còn ~80% bề ngang, đặt ở trên; vào / ra nội suy từ khung đầy
        s = 1 - (1 - float(L.get("scale", 0.80))) * k
        b0, b1 = float(L.get("band", [0.08, 0.62])[0]) * k, 1 - (1 - float(L.get("band", [0.08, 0.62])[1])) * k
        cy = 0.5 + (float(L.get("y", 0.34)) - 0.5) * k
        tx = (1 - s) * W / 2
        ty = cy * H - s * (b0 + b1) / 2 * H
        M = np.float32([[s, 0, tx], [0, s, ty]])
        bg = _blur_bg(base, 0.55)
        fg = cv2.warpAffine(base, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        x0, y0 = int(round(tx)), int(round(ty + s * b0 * H))
        cw, ch = int(round(s * W)), int(round(s * (b1 - b0) * H))
        rm = np.zeros((H, W), np.float32)
        r = int(56 * k * W / 1080)
        mm = _round_mask(max(2, cw), max(2, ch), r)
        ya, yb, xa, xb = max(0, y0), min(H, y0 + ch), max(0, x0), min(W, x0 + cw)
        if yb > ya and xb > xa:
            rm[ya:yb, xa:xb] = mm[ya - y0:yb - y0, xa - x0:xb - x0]
        sh = cv2.GaussianBlur(np.roll(rm, int(24 * W / 1080), axis=0), (0, 0), 28 * W / 1080) * 0.55 * k   # bóng đổ mềm
        bg = bg * (1 - sh[..., None])
        out = bg * (1 - rm[..., None]) + fg * rm[..., None]
        edge = np.clip(cv2.dilate(rm, np.ones((3, 3), np.uint8)) - rm, 0, 1)[..., None] * 0.25 * k      # viền sáng mảnh
        out = out + (1 - out) * edge
        a2 = cv2.warpAffine(alpha, M, (W, H), flags=cv2.INTER_LINEAR) * rm
        return out, a2, L, k
    if kind == "split":
        seam = float(L.get("seam", 0.47))
        ty = seam * H * 0.72 * k                       # dời cảnh xuống để mặt nằm dưới mép panel
        M = np.float32([[1, 0, 0], [0, 1, ty]])
        fg = cv2.warpAffine(base, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        a2 = cv2.warpAffine(alpha, M, (W, H), flags=cv2.INTER_LINEAR)
        ph = int(round(seam * H * k))
        col = L.get("color")
        if col:
            c = np.array([int(col.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)
            panel = np.broadcast_to(c, (ph, W, 3)).copy()
        else:                                          # kính tối: bản mờ của cảnh + phủ tối
            panel = _blur_bg(base, 0.7)[:ph] if ph else np.zeros((0, W, 3), np.float32)
        out = fg.copy()
        if ph > 0:
            out[:ph] = panel
            g = min(ph, int(6 * W / 1080))
            out[ph - g:ph] = out[ph - g:ph] * 0.6 + 0.4               # đường seam sáng mảnh
            a2[:ph] = 0
        return out, a2, L, k
    return base, alpha, None, 0.0


def check(plan, fps: int) -> list[tuple[str, str]]:
    out = []
    for L in getattr(plan, "layouts", None) or []:
        if L.get("kind") not in KINDS:
            out.append(("error", f"layout {L.get('kind')}: không có (card | split | pullback)")); continue
        d = (int(L["end"]) - int(L["start"])) / fps
        if L.get("tu_dong"):
            continue
        if L.get("kind") == "pip" and L.get("shape", "portrait") not in PIP_SHAPES:
            out.append(("warn" if L.get("shape") == "circle" else "error",
                        f"layout pip {L['start']}: shape {L.get('shape')} — dùng portrait | landscape | square (không dùng ô tròn)"))
        if d < 1.2:
            out.append(("warn", f"layout {L['kind']} {L['start']}: chỉ {d:.1f}s — đổi khung quá nhanh"))
    Ls = getattr(plan, "layouts", None) or []
    tot = sum((int(L["end"]) - int(L["start"])) for L in Ls if L.get("kind") != "pip")
    if plan.duration_frames and tot / plan.duration_frames > 0.35:
        out.append(("warn", f"khung card / split / pullback chiếm {tot / plan.duration_frames:.0%} thời lượng — mặt người nói nên giữ khung thường ≥ 65%"))
    tp = sum((int(L["end"]) - int(L["start"])) for L in Ls if L.get("kind") == "pip")
    if plan.duration_frames and tp / plan.duration_frames > 0.8:      # mẫu đã duyệt: pip nhiều nhưng vẫn có đoạn toàn khung xen kẽ
        out.append(("warn", f"khung pip chiếm {tp / plan.duration_frames:.0%} — xen đoạn toàn khung (mở đầu, câu chốt) cho người xem thấy mặt"))
    return out
