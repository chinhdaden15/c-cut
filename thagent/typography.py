"""Engine typography theo frame: font, sprite chữ, preset chuyển động, bố cục nhóm.

Chuyển động là hàm thuần của (frame, group) → preview và render luôn trùng nhau.
"""
from __future__ import annotations

import math
import unicodedata
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .schema import TextGroup, TextSpan

from .paths import ROOT
FONT_DIR = ROOT / "assets" / "fonts"

# Vai trò font → (file, trục wght nếu là variable font). Sửa trong config/style.json.
FONT_ROLES = {
    "body": ("BeVietnamPro-Medium.ttf", None),
    "body_bold": ("BeVietnamPro-Bold.ttf", None),
    "number": ("BeVietnamPro-ExtraBold.ttf", None),
    "emphasis": ("PlayfairDisplay-Italic-VF.ttf", 600),
    "decorative": ("DancingScript-VF.ttf", 600),
}


def get_font(role: str, size: int) -> ImageFont.FreeTypeFont:
    from . import fonts as FT
    return _get_font(role, size, FT.current())


@lru_cache(maxsize=256)
def _get_font(role: str, size: int, lang: str) -> ImageFont.FreeTypeFont:
    from . import fonts as FT
    fname, wght = FONT_ROLES[role]
    path, wght = FT.pick(FONT_DIR / fname, wght)
    f = ImageFont.truetype(path, size)
    if wght is not None:
        try:
            f.set_variation_by_axes([wght])
        except Exception:
            pass
    return f


def hex_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _sprite(text: str, role: str, size: int, color: str, spacing: float, shadow: float) -> np.ndarray:
    from . import fonts as FT
    return _sprite_l(text, role, size, color, spacing, shadow, FT.current())


@lru_cache(maxsize=512)
def _sprite_l(text: str, role: str, size: int, color: str, spacing: float, shadow: float, lang: str) -> np.ndarray:
    """RGBA float32 premultiplied, có padding cho dấu tiếng Việt và bóng mềm."""
    from . import fonts as FT
    text = FT.shape_line(unicodedata.normalize("NFC", text))
    if FT.complex_script():
        spacing = 0.0                              # chữ ghép/dấu chồng (Thái, Ả Rập, Hindi…) phải vẽ nguyên cụm
    font = get_font(role, size)
    pad = int(size * 0.6)
    # đo theo từng ký tự để hỗ trợ letter-spacing
    adv = []
    for ch in text:
        adv.append(font.getlength(ch) + spacing)
    width = int(sum(adv) - spacing) + 2 * pad
    asc, desc = font.getmetrics()
    height = asc + desc + 2 * pad
    mask = Image.new("L", (max(width, 1), height), 0)
    d = ImageDraw.Draw(mask)
    if spacing == 0:
        d.text((pad, pad), text, font=font, fill=255)
    else:
        x = pad
        for ch, a in zip(text, adv):
            d.text((x, pad), ch, font=font, fill=255)
            x += a
    m = np.asarray(mask, np.float32) / 255.0
    rgb = np.array(hex_rgb(color), np.float32) / 255.0
    out = np.zeros((height, width, 4), np.float32)
    if shadow > 0:
        sh = np.asarray(mask.filter(ImageFilter.GaussianBlur(size * 0.10)), np.float32) / 255.0
        sh = np.roll(sh, (int(size * 0.04), 0), (0, 1)) * shadow
        out[..., 3] = sh  # bóng đen premultiplied: rgb = 0
    out[..., :3] = out[..., :3] * (1 - m[..., None]) + rgb * m[..., None]
    out[..., 3] = out[..., 3] * (1 - m) + m
    # cắt viền trống nhưng giữ lề an toàn cho dấu
    ys, xs = np.where(out[..., 3] > 0.004)
    if len(ys):
        y0, y1 = max(ys.min() - 4, 0), min(ys.max() + 5, height)
        x0, x1 = max(xs.min() - 4, 0), min(xs.max() + 5, width)
        out = out[y0:y1, x0:x1]
    return out


def span_sprite(s: TextSpan, shadow: float = 0.6) -> np.ndarray:
    if s.style != "classic":
        from . import neon
        if s.style == "neon":
            return neon.text_sprite(s.text, s.neon_role, s.size, s.palette, spacing=s.letter_spacing)
        if s.style == "outline":
            return neon.text_sprite(s.text, s.neon_role, s.size, s.palette, outline=True, spacing=s.letter_spacing)
        if s.style == "pill":
            return neon.pill_sprite(s.text, s.size, s.palette)
        if s.style == "icon":
            return neon.icon_sprite(s.text, s.size, s.palette)
    return _sprite(s.text, s.font_role, s.size, s.color, s.letter_spacing, shadow)


# ---------------- easing ----------------
def clamp01(x):
    return max(0.0, min(1.0, x))


def ease_out_cubic(t):
    return 1 - (1 - t) ** 3


def ease_out_quart(t):
    return 1 - (1 - t) ** 4


def ease_in_cubic(t):
    return t ** 3


def _mz() -> bool:
    from . import neon
    return neon.minimal()


def ease_out_expo(t):
    t = clamp01(t)
    return 1.0 if t >= 1 else 1 - 2 ** (-10 * t)


def ease_out_back(t, s=1.7):
    t -= 1
    return t * t * ((s + 1) * t + s) + 1


VAO_CHU = {"v": ""}
_VEN = {"quet_trai", "go_may", "mo_giua", "mo_ngang", "dung_len", ""}                 # vén trái → phải
_HUONG = {"troi_len": (0, .75), "mat_na_len": (0, .75), "lat_len": (0, .55), "nghieng_len": (0, .6), "roi_xuong": (0, -.75), "mat_na_xuong": (0, -.75),
          "truot_trai": (-1.1, 0), "xien": (-.9, 0), "nhoe_ngang": (-1.4, 0), "truot_phai": (1.1, 0), "quet_phai": (1.1, 0), "lat_ngang": (.8, 0),
          "mo_net": (0, .1), "hien_dan": (0, 0), "xen_ke": (0, .5), "tu_giua_bung": (0, .25), "tu_ngoai_vao": (0, -.25)}


VAO, VAO_DAN = 15, 11                 # khung hình để chữ chính / chữ dẫn hiện xong


def preset_state(g: TextGroup, si: int, f: int) -> dict | None:
    """Trạng thái của span si tại frame f: opacity, dx, dy, scale, blur. None = ẩn."""
    span = g.spans[si]
    start = g.start + span.delay_frames
    if f < start or f >= g.end:
        return None
    e = clamp01((f - start + 1) / max(g.enter_frames, 1))
    x = clamp01((f - (g.end - g.exit_frames) + 1) / max(g.exit_frames, 1))
    st = {"o": 1.0, "dx": 0.0, "dy": 0.0, "s": 1.0, "b": 0.0, "wipe": 1.0}
    p = g.preset
    if _mz() and span.style != "icon" and span.motion not in ("words", "float") and p != "caption":
        # 2026-12-28: MỘT kiểu vào cho mọi chữ nhấn — vén mềm trái → phải + trồi nhẹ lên khỏi nền, chữ đúng cỡ từ đầu
        # (không phóng to / co lại, không nảy); ra: mờ dần + trôi lên rất ít.
        dan = span.neon_role in ("script", "serif") or span.size < 80
        u = clamp01((f - start + 1) / (VAO_DAN if dan else VAO))
        k = ease_out_quart(u)
        kv = VAO_CHU["v"]
        if kv in _HUONG:                                  # bộ kiểu của video: hướng vào khác nhau, vẫn đúng cỡ từ đầu (không phóng / co)
            hx, hy = _HUONG[kv]
            st.update(o=clamp01(u * (1.3 if kv == "hien_dan" else 2.2)), dx=(1 - k) * span.size * hx, dy=(1 - k) * span.size * hy,
                      b=0 if kv == "hien_dan" else (1 - k) * (14 if kv in ("mo_net", "nhoe_ngang") else 6))
        else:
            st.update(wipe=k, o=clamp01(u * 3), dy=(1 - k) * span.size * (0.12 if dan else 0.2), b=(1 - k) * (3 if dan else 6))
        if x > 0:
            e_ = x * x * (3 - 2 * x)
            st["o"] *= 1 - e_
            st["dy"] -= e_ * span.size * 0.06
            st["b"] += e_ * 4
        return st
    if span.motion:
        e2 = clamp01((f - start + 1) / max(_enter(g, span), 1))
        m = span.motion
        if m == "pop" and _mz():                       # tối giản: đập vào (to → vừa) mờ → nét, không nảy
            k = ease_out_expo(e2); st["s"] = 1.08 - 0.08 * k; st["o"] = clamp01(e2 * 2.5); st["b"] = (1 - k) * 12   # nhoè → nét, trồi lên nhẹ
            st["dy"] = (1 - k) * span.size * 0.22
        elif m == "pop":
            st["s"] = 0.6 + 0.4 * ease_out_back(e2, 2.0); st["o"] = clamp01(e2 * 2.5); st["b"] = (1 - e2) * 8
        elif m == "icon" and _mz():
            k = ease_out_expo(e2); st["s"] = 0.85 + 0.15 * k; st["o"] = clamp01(e2 * 3); st["b"] = (1 - k) * 8
        elif m == "icon":
            st["s"] = 0.2 + 0.8 * ease_out_back(e2, 2.6); st["o"] = clamp01(e2 * 3)
        elif m == "write":
            st["wipe"] = ease_out_cubic(e2); st["o"] = clamp01(e2 * 3)
        elif m == "wipe":
            st["wipe"] = ease_out_quart(e2); st["dx"] = -(1 - ease_out_quart(e2)) * 30
        elif m == "slide":
            k = ease_out_cubic(e2); st["dy"] = (1 - k) * 40; st["o"] = e2 ** 0.7; st["b"] = (1 - k) * 8
        else:
            st["o"] = e2
        if x > 0:
            k = ease_in_cubic(x); st["o"] *= 1 - x; st["b"] += k * 8; st["s"] *= 1 - 0.06 * k
        return st
    main_pop = p == "keyword_pop" or (p == "number_callout" and span.font_role == "number")
    if p == "caption":
        st["o"] = e
        st["dy"] = (1 - ease_out_cubic(e)) * 14
    elif (main_pop or (p == "staggered_phrase" and span.font_role in ("emphasis", "decorative"))) and _mz():
        k = ease_out_expo(e)
        st["s"] = 1.35 - 0.35 * k
        st["o"] = clamp01(e * 2.5)
        st["b"] = (1 - k) * 16
    elif main_pop or (p == "staggered_phrase" and span.font_role in ("emphasis", "decorative")):
        st["s"] = 0.55 + 0.45 * ease_out_back(e)
        st["o"] = clamp01(e * 2.2)
        st["b"] = (1 - e) * 6
    elif p == "behind_head_title":
        k = ease_out_quart(e)
        st["s"] = 1.22 - 0.22 * k
        st["o"] = clamp01(e * 1.6)
        st["b"] = (1 - k) * 16
        st["dy"] = (1 - k) * 30
    elif p == "staggered_phrase" or p == "number_callout":
        k = ease_out_cubic(e)
        st["dy"] = (1 - k) * 46
        st["o"] = e ** 0.7
        st["b"] = (1 - k) * 8
    else:  # phrase_slide
        k = ease_out_cubic(e)
        direction = -1 if g.align == "right" else 1
        st["dx"] = (1 - k) * 90 * -direction
        st["o"] = e ** 0.7
        st["b"] = (1 - k) * 10
    if x > 0:
        k = ease_in_cubic(x)
        st["o"] *= 1 - x
        st["dy"] -= k * 24
        st["b"] += k * 8
        st["s"] *= 1 - 0.05 * k
    return st


def _enter(g: TextGroup, s: TextSpan) -> int:
    return {"write": int(g.enter_frames * 1.8), "wipe": g.enter_frames, "icon": g.enter_frames}.get(s.motion, g.enter_frames)


def hit_frame(g: TextGroup) -> int:
    """Frame đạt điểm nhấn: khi span chính chạm vị trí (pop: đỉnh overshoot)."""
    main = max(range(len(g.spans)), key=lambda i: g.spans[i].size)
    d = g.spans[main].delay_frames
    if g.preset in ("keyword_pop", "number_callout") or g.spans[main].font_role in ("emphasis", "decorative") \
            and g.preset == "staggered_phrase":
        return g.start + d + int(round(g.enter_frames * 0.55))
    return g.start + d + g.enter_frames - 1


def group_extent(g: TextGroup, skip_icons: bool = False) -> tuple[float, float, float, float]:
    """bbox (x0,y0,x1,y1) của nhóm quanh điểm neo (0,0) ở trạng thái nghỉ."""
    xs0, ys0, xs1, ys1 = [], [], [], []
    g = _two_tier(g)
    mi = _main_idx(g) if _mz() else None
    for k, s in enumerate(g.spans):
        if skip_icons and s.style == "icon":
            continue
        h, w = span_sprite(s).shape[:2]
        cx = s.dx + _align_offset(g, w)
        xs0.append(cx - w / 2); xs1.append(cx + w / 2)
        ys0.append(s.dy - h / 2); ys1.append(s.dy + h / 2 + (s.size * 0.13 if k == mi else 0))   # chừa gạch đỏ
    return min(xs0), min(ys0), max(xs1), max(ys1)


def _align_offset(g: TextGroup, w: float) -> float:
    if g.align == "left":
        return w / 2
    if g.align == "right":
        return -w / 2
    return 0.0


def _baseline(spr: np.ndarray) -> float:
    """dòng chân chữ trong sprite: phần lớn cột có nét kết thúc ở đây (bỏ dấu nặng / chân g, y)."""
    a = spr[..., 3] if spr.ndim == 3 else spr
    cols = np.where(a.max(0) > 0.6)[0]
    if not len(cols):
        return a.shape[0] * 0.75
    low = np.array([np.where(a[:, c] > 0.6)[0].max() for c in cols])
    return float(np.percentile(low, 70)) + 1


def _two_tier(g: TextGroup) -> TextGroup:
    """tiêu đề hai tầng: nhóm 2 dòng chữ CÙNG cỡ ("Dự án / Palm River", "View / Vĩnh viễn") → dòng đầu thành chữ dẫn NGHIÊNG trắng
    (~0.42 cỡ) nằm sát TRÊN, căn giữa; dòng sau IN HOA đậm gradient. Nhóm đã thiết kế cỡ khác giữ nguyên."""
    if not _mz() or len(g.spans) != 2 or any(s.style != "neon" or s.motion == "words" for s in g.spans):
        return g
    a, b = g.spans
    if a.size < b.size * 0.65 or a.dy >= b.dy:             # đã thiết kế chữ dẫn nhỏ / thứ tự khác → giữ
        return g
    from . import neon
    pal = b.palette if b.palette in neon.GRADS else neon.ACCENT["v"]
    b = b.model_copy(update=dict(text=b.text.upper(), neon_role="display", palette=pal, size=int(b.size * 1.22)))   # Anton hẹp → to hơn
    lead = a.model_copy(update=dict(size=max(34, int(b.size * 0.40)), neon_role="script", palette="white"))
    sb, sl = span_sprite(b), span_sprite(lead)
    hb, wb = sb.shape[:2]
    hl, wl = sl.shape[:2]
    yb0, yb1, xb0, xb1 = _ink_box(sb)
    yl0, yl1, xl0, xl1 = _ink_box(sl)
    # 2026-12-28: chữ dẫn LUÔN nằm trên, sát chữ chính, căn giữa cùng trục — không lúc cùng hàng lúc khác hàng
    cx_b = b.dx + _align_offset(g, wb)                     # tâm sprite chữ chính (so với neo nhóm)
    top_b = b.dy - hb / 2 + yb0
    mid_b = cx_b - wb / 2 + (xb0 + xb1) / 2
    lead = lead.model_copy(update=dict(dy=top_b - lead.size * 0.24 - (yl1 - hl / 2),
                                       dx=mid_b - (xl0 + xl1) / 2 + wl / 2 - _align_offset(g, wl)))
    return g.model_copy(update=dict(spans=[lead, b]))


def _ink_box(spr: np.ndarray, thr: float = 0.6) -> tuple[int, int, int, int]:
    """khung NÉT chữ (bỏ bóng mờ): y0, y1, x0, x1 trong sprite."""
    a = spr[..., 3] if spr.ndim == 3 else spr
    ys, xs = np.where(a > thr)
    if not len(ys):
        return 0, a.shape[0], 0, a.shape[1]
    return int(ys.min()), int(ys.max()) + 1, int(xs.min()), int(xs.max()) + 1


def _main_idx(g: TextGroup) -> int | None:
    idx = [i for i, s in enumerate(g.spans) if s.style == "neon" and s.motion != "words"]
    return max(idx, key=lambda i: g.spans[i].size) if idx else None


def _underline(layer, g: TextGroup, f: int, ax: float, ay: float):
    """vạch nhấn vàng ngắn dưới mép trái chữ chính, chạy ra ngay sau khi chữ đậu; nằm DƯỚI dấu nặng / chân chữ."""
    i = _main_idx(g)
    if i is None:
        return
    s = g.spans[i]
    st = preset_state(g, i, f)
    if st is None:
        return
    from . import neon
    t0 = g.start + s.delay_frames + int(g.enter_frames * 0.7)
    u = ease_out_expo((f - t0 + 1) / 9)
    if u <= 0.01:
        return
    spr = span_sprite(s)
    h, w = spr.shape[:2]
    iy0, iy1, ix0, ix1 = _ink_box(spr)
    bw, bh = max(8, int(s.size * 0.42 * u)), max(4, int(s.size * 0.045))   # vạch ngắn màu nhấn dưới mép trái (kiểu TopicTitle)
    left = ax + s.dx + _align_offset(g, w) - w / 2
    x0 = int(round(left + ix0))
    y0 = int(round(ay + s.dy - h / 2 + iy1 + s.size * 0.12))   # khe dưới nét thấp nhất (dấu nặng, chân g/y)
    c = np.array(hex_rgb(neon.MIN_ACC), np.float32) / 255.0
    bar = np.zeros((bh, bw, 4), np.float32)
    bar[..., :3] = c
    bar[..., 3] = 1
    _blend(layer, bar * st["o"], x0, y0)


def draw_group(layer: np.ndarray, g: TextGroup, f: int, ax: float, ay: float):
    """Vẽ nhóm g vào layer RGBA premultiplied (float32), neo tại (ax, ay) px."""
    H, W = layer.shape[:2]
    g = _two_tier(g)
    # vạch ngắn dưới chữ chính: bỏ (người dùng chê 2026-12-10)
    for i, s in enumerate(g.spans):
        if s.motion == "words":
            _draw_words(layer, g, s, f, ax, ay)
            continue
        st = preset_state(g, i, f)
        if st is None or st["o"] <= 0.003:
            continue
        if s.motion == "float":   # element trôi nhẹ liên tục
            st["dy"] += 6 * math.sin((f - g.start) / 9.0 + i)
        spr = span_sprite(s)
        rest = spr
        if st.get("wipe", 1.0) < 0.999:
            w0 = spr.shape[1]
            edge = max(int(w0 * 0.12), 4)
            pos = st["wipe"] * (w0 + edge)
            ramp = np.clip((pos - np.arange(w0)) / edge, 0, 1).astype(np.float32)
            spr = spr * ramp[None, :, None]
        if s.echo and not _mz():                      # tối giản: bỏ viền rỗng lan ra (echo)
            # viền rỗng lan ra từ điểm nhấn của span (≈ lúc chạm vị trí)
            t0 = g.start + s.delay_frames + int(_enter(g, s) * 0.5)
            k = (f - t0) / 16
            if 0 <= k <= 1:
                from . import neon
                ol = neon.text_sprite(s.text, s.neon_role, s.size, s.palette, outline=True)
                sc = 1 + 0.5 * ease_out_cubic(k)
                ol = cv2.resize(ol, None, fx=sc, fy=sc, interpolation=cv2.INTER_LINEAR)
                oh, ow = ol.shape[:2]
                ecx = ax + s.dx + _align_offset(g, rest.shape[1])
                _blend(layer, ol * (0.85 * (1 - k)), int(ecx - ow / 2), int(ay + s.dy - oh / 2))
        if abs(st["s"] - 1) > 0.002:
            spr = cv2.resize(spr, None, fx=st["s"], fy=st["s"], interpolation=cv2.INTER_LINEAR)
        if st["b"] > 0.6:
            k = int(st["b"]) * 2 + 1
            pad = k
            spr = cv2.copyMakeBorder(spr, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=0)
            spr = cv2.GaussianBlur(spr, (k, k), st["b"] / 2)
        h, w = spr.shape[:2]
        rest_w = span_sprite(s).shape[1]
        cx = ax + s.dx + _align_offset(g, rest_w) + st["dx"]
        cy = ay + s.dy + st["dy"]
        fx, fy = cx - w / 2, cy - h / 2
        x0, y0 = math.floor(fx), math.floor(fy)
        if abs(st["dy"]) > 0.01 or abs(st["dx"]) > 0.01:        # đang chuyển động: dịch dưới một điểm ảnh → trôi mượt, không giật từng nấc
            spr = cv2.warpAffine(spr, np.float32([[1, 0, fx - x0], [0, 1, fy - y0]]), (w + 1, h + 1), flags=cv2.INTER_LINEAR)
        else:
            x0, y0 = int(round(fx)), int(round(fy))
        _blend(layer, spr * st["o"], x0, y0)


def nen_chu(out: np.ndarray, items, f: int, ngang: bool, cache: dict) -> np.ndarray:
    """nền tối MỀM sau chữ nhấn để chữ luôn đọc rõ (áo sáng màu, phòng nhiều chi tiết) — không phải khối, không viền.
    ngang: dải tối dần từ giữa ngực xuống đáy khung (chữ + phụ đề cùng nằm trên đó); dọc: quầng mờ quanh khối chữ, đậm theo độ sáng
    của hình phía sau. items = [(nhóm, x0, y0, x1, y1 của khối chữ px)]."""
    H, W = out.shape[:2]
    for g, x0, y0, x1, y1 in items:
        k = min(1.0, (f - g.start + 1) / 12, (g.end - f) / max(4, g.exit_frames))
        k = clamp01(k); k = k * k * (3 - 2 * k)
        if k <= 0.004:
            continue
        if ngang:
            key = ("ngang", H)
            if key not in cache:
                u = np.clip((np.arange(H, dtype=np.float32) / H - 0.46) / 0.40, 0, 1)
                cache[key] = (u * u * (3 - 2 * u) * 0.74)[:, None, None]
            out = out * (1 - cache[key] * k)
            break                                              # nhiều nhóm cùng lúc: một dải là đủ
        key = (g.id, "sang")
        if key not in cache:
            ya, yb, xa, xb = max(0, int(y0)), min(H, int(y1)), max(0, int(x0)), min(W, int(x1))
            lum = float(out[ya:yb:4, xa:xb:4].mean()) if yb > ya and xb > xa else 0.3
            cache[key] = 0.22 + 0.34 * clamp01((lum - 0.25) / 0.4)
            m = np.zeros((H // 8, W // 8), np.float32)
            px, py = (x1 - x0) * 0.06, (y1 - y0) * 0.10
            cv2.ellipse(m, (int((x0 + x1) / 16), int((y0 + y1) / 16)), (max(4, int((x1 - x0) / 16 + px / 8)), max(4, int((y1 - y0) / 16 + py / 8))), 0, 0, 360, 1.0, -1)
            m = cv2.GaussianBlur(m, (0, 0), max(6, (y1 - y0) / 26))
            cache[(g.id, "nen")] = cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
        out = out * (1 - cache[(g.id, "nen")] * cache[key] * k)
    return out


def _draw_words(layer, g: TextGroup, s: TextSpan, f: int, ax: float, ay: float):
    """Chữ trượt xuống từng từ: mỗi từ rơi từ trên xuống + rõ dần, đúng frame từ được nói."""
    from . import neon
    if f < g.start or f >= g.end:
        return
    words = s.text.split()
    font = neon.nfont(s.neon_role, s.size)
    space = font.getlength(" ")
    sprites = [neon.text_sprite(w, s.neon_role, s.size, s.palette) for w in words]
    advs = [font.getlength(w) for w in words]
    total = sum(advs) + space * (len(words) - 1)
    full_w = span_sprite(s).shape[1]
    cx0 = ax + s.dx + _align_offset(g, full_w) - total / 2
    x = clamp01((f - (g.end - g.exit_frames) + 1) / max(g.exit_frames, 1))
    pos = cx0
    for k, (w, spr, a) in enumerate(zip(words, sprites, advs)):
        d = s.word_delays[k] if k < len(s.word_delays) else s.delay_frames + 3 * k
        e = clamp01((f - g.start - d + 1) / 7)
        if e <= 0:
            pos += a + space
            continue
        kk = ease_out_cubic(e)
        o = clamp01(e * 1.6) * (1 - x)
        dy = -(1 - kk) * 46 - ease_in_cubic(x) * 20
        sp = spr
        b = (1 - kk) * 6 + ease_in_cubic(x) * 6
        if b > 0.6:
            sp = cv2.GaussianBlur(np.pad(sp, ((8, 8), (8, 8), (0, 0))), (0, 0), b / 2)
        h, wd = sp.shape[:2]
        _blend(layer, sp * o, int(pos + a / 2 - wd / 2), int(ay + s.dy + dy - h / 2))
        pos += a + space


def _blend(dst: np.ndarray, src: np.ndarray, x0: int, y0: int):
    H, W = dst.shape[:2]
    h, w = src.shape[:2]
    sx0, sy0 = max(0, -x0), max(0, -y0)
    dx0, dy0 = max(0, x0), max(0, y0)
    dx1, dy1 = min(W, x0 + w), min(H, y0 + h)
    if dx1 <= dx0 or dy1 <= dy0:
        return
    s = src[sy0:sy0 + (dy1 - dy0), sx0:sx0 + (dx1 - dx0)]
    d = dst[dy0:dy1, dx0:dx1]
    d *= (1 - s[..., 3:4])
    d += s
