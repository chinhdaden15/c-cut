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
            quanh mặt (bỏ trống → tự canh theo mặt); bg: beam | spot | navy | studio | paper — đổi giữa các video (không lặp nền cũ).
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
PIP_SHAPES = ("portrait", "landscape", "square")
_FACE: dict = {}
_BG: dict = {}
EASE_F = 10


def _ease(u: float) -> float:
    u = min(max(u, 0.0), 1.0)
    return 1 - math.pow(2, -10 * u) if u < 1 else 1.0


def _ease2(u: float) -> float:
    """in-out mạnh (bezier .87,0,.13,1 xấp xỉ) — khung thu / bung dứt khoát như mẫu."""
    u = min(max(u, 0.0), 1.0)
    return 16 * u ** 5 if u < 0.5 else 1 - (-2 * u + 2) ** 5 / 2


def at(plan, f: int):
    """(layout, k 0..1) đang hiệu lực ở frame f, hoặc (None, 0)."""
    for L in getattr(plan, "layouts", None) or []:
        if not L.get("enabled", True) or L.get("kind") not in KINDS:
            continue
        a, b = int(L["start"]), int(L["end"])
        if a <= f < b:
            n = int(L.get("ease_f", 16 if L.get("kind") == "pip" else EASE_F))   # pip: thu / bung 16 frame (~0.5s, như mẫu 0.8s)
            k = min(_ease2((f - a + 1) / n), _ease2((b - f) / n)) if L.get("kind") == "pip" else \
                min(_ease((f - a + 1) / EASE_F), _ease((b - f) / EASE_F))
            return L, k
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


def set_anchors(plan, anchors_tl):
    """mặt người nói trong từng khung pip (tự canh ô vuông / tròn quanh mặt khi plan không ghi src)."""
    _FACE.clear()
    for L in getattr(plan, "layouts", None) or []:
        if L.get("kind") != "pip" or L.get("src"):
            continue
        a, b = int(L["start"]), int(L["end"])
        fr = [x for x in (anchors_tl or [])[a:b] if x.get("face_cx") is not None and x.get("face_bottom") is not None]
        if fr:
            cx = float(np.median([x["face_cx"] for x in fr]))
            fb = float(np.median([x["face_bottom"] for x in fr]))
            fh = float(np.median([x["face_h"] for x in fr]))
            _FACE[(a, b)] = [cx, fb - fh * 0.42, min(0.95, fh * 2.6 * 1920 / 1080)]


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
    if key not in _BG:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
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
    return np.clip(img + (_grain(H, W, f) * (0.012 if kind == "paper" else 0.018))[..., None], 0, 1)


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


def _pip(L, k: float, f: int, base: np.ndarray, alpha: np.ndarray):
    H, W = base.shape[:2]
    sx = W / 1080
    shape = L.get("shape", "portrait")
    shape = "portrait" if shape == "circle" else shape if shape in PIP_BOX else "portrait"
    x, y, bw0, bh0, rad = PIP_BOX[shape]
    corner = L.get("corner") or "tr"
    if corner == "tl" and shape != "landscape":
        x = 1080 - x - bw0
    x, y, bw0, bh0, rad = x * sx, y * sx, bw0 * sx, bh0 * sx, rad * sx
    cx, cy, cs = L.get("src") or _FACE.get((int(L["start"]), int(L["end"]))) or [0.5, 0.3, 0.62]
    asp = bh0 / bw0                                                 # cao / rộng của ô đích
    cw = cs * W * (1.55 if shape == "landscape" else 1.0)           # ngang: lấy rộng hơn (thấy cả không gian quanh người)
    cw = min(cw, W, H / asp)
    ch = cw * asp
    cx0 = min(max(cx * W, cw / 2), W - cw / 2)
    cy0 = min(max(cy * H, ch / 2 * 0.9), H - ch / 2)
    c0 = np.array([0, 0, W, H], np.float32)
    c1 = np.array([cx0 - cw / 2, cy0 - ch * 0.45, cw, ch], np.float32)
    d1 = np.array([x, y, bw0, bh0], np.float32)
    c = c0 + (c1 - c0) * k
    d = c0 + (d1 - c0) * k
    s = d[2] / c[2]
    M = np.float32([[s, 0, d[0] - c[0] * s], [0, s, d[1] - c[1] * s]])
    fg = cv2.warpAffine(base, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    a2 = cv2.warpAffine(alpha, M, (W, H), flags=cv2.INTER_LINEAR)
    dh = c[3] * s
    dh = min(dh, d[3]) if k >= 0.999 else dh
    r = int(rad * k)
    rm = np.zeros((H, W), np.float32)
    bx, by, bw, bh = int(round(d[0])), int(round(d[1])), max(2, int(round(d[2]))), max(2, int(round(dh)))
    mm = _round_mask(bw, bh, max(1, r))
    ya, yb, xa, xb = max(0, by), min(H, by + bh), max(0, bx), min(W, bx + bw)
    if yb > ya and xb > xa:
        rm[ya:yb, xa:xb] = mm[ya - by:yb - by, xa - bx:xb - bx]
    bg = _grid_bg(H, W, L.get("bg", "beam"), f)
    sh = cv2.GaussianBlur(np.roll(rm, int(18 * sx), axis=0), (0, 0), 24 * sx) * 0.5 * k
    bg = bg * (1 - sh[..., None])
    out = bg * (1 - rm[..., None]) + fg * rm[..., None]
    ring = np.clip(cv2.dilate(rm, np.ones((int(5 * sx) | 1,) * 2, np.uint8)) - rm, 0, 1)[..., None] * 0.6 * k   # viền trắng mảnh
    out = out * (1 - ring) + ring
    return out, a2 * rm


def apply(plan, f: int, base: np.ndarray, alpha: np.ndarray):
    """→ (base, alpha, layout | None, k). base float RGB 0..1, alpha float 0..1, cùng kích thước khung xuất."""
    L, k = at(plan, f)
    if L is None or k <= 0.001:
        return base, alpha, None, 0.0
    H, W = base.shape[:2]
    kind = L["kind"]
    if kind == "pip":
        o, a2 = _pip(L, k, f, base, alpha)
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
    if plan.duration_frames and tp / plan.duration_frames > 0.75:      # mẫu đã duyệt: pip nhiều nhưng vẫn có đoạn toàn khung xen kẽ
        out.append(("warn", f"khung pip chiếm {tp / plan.duration_frames:.0%} — xen đoạn toàn khung (mở đầu, câu chốt) cho người xem thấy mặt"))
    return out
