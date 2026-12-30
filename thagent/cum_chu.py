"""Cụm chữ chung của app, vẽ bằng ảnh (Review và lớp dựng cũ): chữ chính Anton IN HOA tô gradient + quầng sáng, dòng dẫn / dòng phụ
Playfair nghiêng đứng SÁT chữ chính thành một cụm — cùng luật khoảng cách với minimal.sat_js (đo mực thật, không đo hộp chữ).
Người dùng 2026-12-29: bố cục, vị trí, khoảng cách, màu chữ phải giống nhau ở MỌI skill (ô người nói, tách nền chỉ của Talking Head)."""
from __future__ import annotations

from functools import lru_cache

import numpy as np

HO = .24                  # khoảng hở giữa dòng nhỏ và chữ chính, theo cỡ chữ dòng nhỏ (= minimal.HO)
NHO = .40                 # cỡ dòng nhỏ so với chữ chính


def bang_mau(mau: str) -> str:
    """tên màu trong kho hoặc mã "#RRGGBB" người dùng xin → tên bảng gradient của neon."""
    from . import kho_nen as KN, neon as N
    if mau in N.GRADS:
        return mau
    for k, v in KN.MAU.items():
        if v["acc"].lower() == str(mau).lower():
            return k
    a = str(mau) if str(mau).startswith("#") and len(str(mau)) == 7 else "#FFD061"
    if sum(int(a[i:i + 2], 16) for i in (1, 3, 5)) > 720:      # trắng: giữ vàng mặc định, chữ trắng trơn không nổi
        return "gold"
    N.GRADS[a] = [(0, KN.tron(a, "#FFFFFF", .94)), (.35, KN.tron(a, "#FFFFFF", .55)), (.72, a), (1, a)]
    return a


def don_vi(u: str) -> tuple[str, str]:
    """đơn vị của con số → (dính liền số: %, +, x, đ; đứng cạnh, chữ nghiêng: tỷ, mAh, m²…)."""
    u = str(u or "").strip()
    return (u, "") if u in ("%", "+", "x", "đ", "°", "$") else ("", u)


def _rieng() -> str | None:
    """phông người dùng TỰ CHỌN. Phông mặc định của giao diện tối giản (Voice to Motion / Text to Video tự đặt CCUT_FONT) không tính là chọn."""
    from . import fonts as FT
    f = FT.display()
    if f:
        from .v2m import looks as LK
        mac = LK.font_file(LK.MINIMAL[0])
        if mac and str(mac) == str(f):
            return None
    return f


def _phong(role: str, size: int):
    """phông của dòng: người dùng tự chọn phông (Review, options.json) → cả cụm dùng đúng phông đó; không chọn → Anton + Playfair nghiêng."""
    from . import neon as N
    if _rieng():
        from .v2m import draw as D
        return D.font("black" if role == "display" else "bold", size)
    return N.nfont(role, size)


def _mat_na(text: str, role: str, size: int) -> np.ndarray:
    from . import neon as N
    if not _rieng():
        return N._mask(text, role, size, .012 * size if role == "display" else 0)
    from PIL import Image, ImageDraw
    f, pad = _phong(role, size), int(size * .7)
    asc, desc = f.getmetrics()
    im = Image.new("L", (int(f.getlength(text)) + 2 * pad, asc + desc + 2 * pad), 0)
    ImageDraw.Draw(im).text((pad, pad), text, font=f, fill=255)
    return np.asarray(im, np.float32) / 255


def _dong(text: str, role: str, size: int, pal: str):
    """một dòng: (ảnh nhân sẵn alpha, mặt nạ mực)."""
    from . import neon as N
    chinh = role == "display"
    m = _mat_na(text, role, size)
    if chinh:
        chan = int(size * .7) + _phong(role, size).getmetrics()[0]         # chân chữ
        return N._compose(N.grad_fill(*m.shape, pal, chan - size * 1.056, chan - size * .176), m, N.GRADS[pal][2][1], .55, size, shadow=.6), m
    return N._compose(np.ones((*m.shape, 3), np.float32), m, None, 0, size, shadow=.85), m


def rong(text: str, role: str, size: int) -> float:
    return _phong(role, size).getlength(text) + (.012 * size * len(text) if role == "display" and not _rieng() else 0)


def chia(main: str, size: int, max_w: float) -> tuple[list[str], int]:
    """chữ chính vào bề rộng: co nhẹ thì giữ một dòng, dài quá thì hai dòng cân nhau rồi co cho vừa."""
    if "\n" in main:                                          # người viết đã tự ngắt dòng
        d = [" ".join(x.split()) for x in main.split("\n") if x.strip()]
        w = max(rong(x, "display", size) for x in d)
        return d, size if not max_w or w <= max_w else max(24, int(size * max_w / w))
    main = " ".join(main.split())
    w = rong(main, "display", size)
    if not max_w or w <= max_w:
        return [main], size
    if w <= max_w * 1.3 or " " not in main:
        return [main], max(24, int(size * max_w / w))
    t = main.split()
    i = min(range(1, len(t)), key=lambda i: max(rong(" ".join(t[:i]), "display", size), rong(" ".join(t[i:]), "display", size)))
    d = [" ".join(t[:i]), " ".join(t[i:])]
    return d, max(24, int(size * min(1.0, max_w / max(rong(x, "display", size) for x in d))))


def _ho(tren: np.ndarray, duoi: np.ndarray, x_t: int, x_d: int, le: int) -> int:
    """dời mặt nạ dưới xuống bao nhiêu px (gốc 0 của hai ảnh trùng nhau) để mực hai dòng vừa chạm: đo theo từng cột, dấu không đè nhau."""
    W = max(x_t + tren.shape[1], x_d + duoi.shape[1]) + 2 * le
    a, b = np.full(W, -10 ** 6), np.full(W, 10 ** 6)
    c = tren > .5
    cot = np.where(c.any(0))[0]
    day = tren.shape[0] - 1 - c[::-1].argmax(0)
    for x in cot:                                             # nới ngang vài px: chữ không chui vào khe giữa hai dấu
        s = x + x_t + le
        a[max(0, s - le):s + le + 1] = np.maximum(a[max(0, s - le):s + le + 1], day[x])
    d = duoi > .5
    for x in np.where(d.any(0))[0]:
        b[x + x_d + le] = d[:, x].argmax()
    return int((a - b).max()) + 1


def cum(main: str, dan: str = "", phu: str = "", size: int = 120, mau: str = "gold", max_w: float = 0, don_vi: str = "", cuoi: str = "", nho: float = NHO):
    from . import fonts as FT
    return _cum(main, dan, phu, size, mau, max_w, don_vi, cuoi, nho, f"{_rieng()}|{FT.current()}")


@lru_cache(maxsize=160)
def _cum(main, dan, phu, size, mau, max_w, don_vi, cuoi, nho, _khoa):
    """→ (ảnh nhân sẵn alpha, hộp mực (x0, y0, x1, y1) trong ảnh, cỡ chữ chính, các dòng [(tên, x0, y0, x1, y1)]).
    don_vi: đơn vị nghiêng đứng cạnh con số, cùng chân chữ. cuoi: chữ chính lúc số chạy xong — bố cục theo nó để số chạy không xô lệch."""
    pal = bang_mau(mau)
    chot = (cuoi or main).upper()
    dv = int(size * .5)
    w_dv = (rong(don_vi, "script", dv) + size * .1) if don_vi else 0
    if don_vi and max_w and rong(chot, "display", size) + w_dv > max_w:
        k = max_w / (rong(chot, "display", size) + w_dv)
        size, dv, w_dv = int(size * k), int(dv * k), w_dv * k
    dong, size = chia(chot, size, max_w - w_dv if max_w else 0)
    be = max(28, int(size * nho))
    if max_w:
        for t in (dan, phu):
            if t and rong(t, "script", be) > max_w:
                be = max(24, int(be * max_w / rong(t, "script", be)))
    hang = []                                                # (tên, ảnh, mặt nạ, khoảng hở phía trên)
    if dan:
        hang.append(("dan", *_dong(dan, "script", be, pal), 0))
    for i, t in enumerate(dong):
        im, m = _dong(t, "display", size, pal)
        if cuoi and len(dong) == 1 and main.upper() != chot:      # số đang chạy: vẽ giữa chỗ của số cuối
            im1, m1 = _dong(main.upper(), "display", size, pal)
            im2, x = np.zeros_like(im), (im.shape[1] - im1.shape[1]) // 2
            if x >= 0:
                im2[:, x:x + im1.shape[1]] = im1
                im = im2
        if don_vi and i == len(dong) - 1:
            iu, mu = _dong(don_vi, "script", dv, pal)
            f = lambda c, r: _phong(r, c).getmetrics()[0] + int(c * .7)
            dy = f(size, "display") - f(dv, "script")               # cùng chân chữ
            x = m.shape[1] - int(size * .7) + int(size * .1) - int(dv * .7)
            h, w = max(im.shape[0], dy + iu.shape[0]), x + iu.shape[1]
            I, M = np.zeros((h, w, 4), np.float32), np.zeros((h, w), np.float32)
            I[:im.shape[0], :im.shape[1]] = im; M[:m.shape[0], :m.shape[1]] = m
            v = I[dy:dy + iu.shape[0], x:x + iu.shape[1]]
            v[:] = iu + v * (1 - iu[..., 3:4])
            u = M[dy:dy + mu.shape[0], x:x + mu.shape[1]]; np.maximum(u, mu, out=u)
            im, m = I, M
        hang.append(("chinh", im, m, be * HO if i == 0 else size * .1))
    if phu:
        hang.append(("phu", *_dong(phu, "script", be, pal), be * HO))
    rm = max(h[1].shape[1] for h in hang)
    xs = []
    for _, im, m, _g in hang:                                # canh giữa theo MỰC
        c = np.where((m > .5).any(0))[0]
        xs.append(int(rm / 2 - (c[0] + c[-1]) / 2))
    x0 = min(xs); xs = [x - x0 for x in xs]
    ys = [0]
    for i in range(1, len(hang)):
        ys.append(ys[-1] + _ho(hang[i - 1][2], hang[i][2], xs[i - 1], xs[i], max(6, int(size * .06))) + int(round(hang[i][3])))
    y0 = min(ys); ys = [y - y0 for y in ys]
    H, W = max(y + h[1].shape[0] for y, h in zip(ys, hang)), max(x + h[1].shape[1] for x, h in zip(xs, hang))
    out, hop = np.zeros((H, W, 4), np.float32), []
    for (ten, im, m, _g), x, y in sorted(zip(hang, xs, ys), key=lambda h: h[0][0] != "chinh"):      # dòng nhỏ vẽ sau: bóng của chữ chính không phủ lên
        v = out[y:y + im.shape[0], x:x + im.shape[1]]
        v[:] = im + v * (1 - im[..., 3:4])
        yy, xx = np.where(m > .5)
        hop.append((ten, x + int(xx.min()), y + int(yy.min()), x + int(xx.max()) + 1, y + int(yy.max()) + 1))
    hop.sort(key=lambda h: h[2])
    muc = (min(h[1] for h in hop), min(h[2] for h in hop), max(h[3] for h in hop), max(h[4] for h in hop))
    return out, muc, size, hop
