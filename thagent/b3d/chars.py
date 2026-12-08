"""Nhân vật 2D (thiết kế riêng C-Cut) cho style Hoạt hình 3D: vẽ từng LỚP thành PNG trong suốt bằng PIL,
bộ dựng 3D (assets/b3d/scene.js) dán lên tấm phẳng đứng trong cảnh 3D (có bóng đổ), cử động bằng xoay / ẩn hiện lớp.

Đầu tròn trắng viền đen; mọi lớp mặt (mắt, mày, miệng) cùng khung với đầu → xếp chồng là khớp.
Toạ độ vẽ: khung vuông S×S, tâm (0.5, 0.5), đơn vị = tỉ lệ cạnh.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from PIL import Image, ImageDraw

from ..paths import ROOT

SS = 4                      # vẽ to gấp 4 rồi thu nhỏ → nét mượt
INK = (22, 20, 20, 255)
SKIN = (248, 246, 240, 255)

EYES = ("open", "closed", "wide", "half", "happy", "dead")
BROWS = ("none", "neutral", "angry", "sad", "raised")
MOUTHS = ("closed", "smile", "grin", "open_s", "open_l", "frown", "o", "smug")


class Pen:
    def __init__(self, w: int, h: int | None = None):
        self.W, self.H = w * SS, (h or w) * SS
        self.im = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def p(self, x, y):
        return (x * self.W, y * self.H)

    def lw(self, k):                    # bề dày nét theo cạnh ngắn
        return max(1, int(k * min(self.W, self.H)))

    def ell(self, cx, cy, rx, ry, fill=None, out=INK, w=.03):
        box = [self.p(cx - rx, cy - ry), self.p(cx + rx, cy + ry)]
        self.d.ellipse([box[0], box[1]], fill=fill, outline=out if w else None, width=self.lw(w) if w else 0)

    def line(self, pts, w=.03, col=INK):
        P = [self.p(*q) for q in pts]
        self.d.line(P, fill=col, width=self.lw(w), joint="curve")
        r = self.lw(w) / 2
        for q in (P[0], P[-1]):
            self.d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=col)

    def arc(self, cx, cy, rx, ry, a0, a1, w=.03, col=INK, n=24):
        pts = [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
        self.line(pts, w, col)

    def poly(self, pts, fill, out=INK, w=.03):
        P = [self.p(*q) for q in pts]
        self.d.polygon(P, fill=fill)
        if w:
            self.d.line(P + [P[0]], fill=out, width=self.lw(w), joint="curve")

    def save(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.im.resize((self.W // SS, self.H // SS), Image.LANCZOS).save(path)


# ---------------- đầu + mặt (cùng khung 512) ----------------
HEAD_R = .45


def head(out: Path):
    q = Pen(512); q.ell(.5, .5, HEAD_R, HEAD_R, fill=SKIN, w=.028); q.save(out)


def eyes(kind: str, out: Path):
    q = Pen(512); ex, ey, r = .17, .44, .045
    for s in (-1, 1):
        x = .5 + s * ex
        if kind == "open":
            q.ell(x, ey, r * .8, r, fill=INK, w=0)
        elif kind == "closed":
            q.arc(x, ey + .005, r * 1.1, r * .55, 200, 340, w=.022)
        elif kind == "wide":
            q.ell(x, ey, r * 1.9, r * 2.1, fill=(255, 255, 255, 255), w=.02); q.ell(x, ey + .01, r * .7, r * .75, fill=INK, w=0)
        elif kind == "half":
            q.ell(x, ey + .012, r * .8, r * .7, fill=INK, w=0); q.line([(x - r * 1.4, ey - .005), (x + r * 1.4, ey - .005)], w=.02)
        elif kind == "happy":
            q.arc(x, ey + .02, r * 1.1, r * .9, 200, 340, w=.024)
        elif kind == "dead":
            q.line([(x - r, ey - r), (x + r, ey + r)], w=.022); q.line([(x - r, ey + r), (x + r, ey - r)], w=.022)
    q.save(out)


def brows(kind: str, out: Path):
    q = Pen(512)
    if kind == "none":
        q.save(out); return
    for s in (-1, 1):
        x, y = .5 + s * .17, .345
        if kind == "neutral":
            q.line([(x - .055, y), (x + .055, y)], w=.022)
        elif kind == "angry":
            q.line([(x - s * .06, y - .03), (x + s * .06, y + .025)], w=.026)
        elif kind == "sad":
            q.line([(x - s * .06, y + .02), (x + s * .06, y - .03)], w=.022)
        elif kind == "raised":
            q.arc(x, y - .01, .06, .03, 200, 340, w=.022)
    q.save(out)


def mouth(kind: str, out: Path):
    q = Pen(512); cx, cy = .5, .63
    RED, TONG = (120, 30, 30, 255), (220, 90, 90, 255)
    if kind == "closed":
        q.arc(cx, cy - .03, .07, .035, 30, 150, w=.022)
    elif kind == "smile":
        q.arc(cx, cy - .05, .12, .07, 20, 160, w=.024)
    elif kind == "grin":
        q.poly([(cx - .13, cy - .02)] + [(cx + .13 * math.cos(math.radians(a)), cy - .02 + .11 * math.sin(math.radians(a))) for a in range(0, 181, 10)], fill=RED, w=.022)
        q.poly([(cx - .1, cy - .015), (cx + .1, cy - .015), (cx + .08, cy + .02), (cx - .08, cy + .02)], fill=(255, 255, 255, 255), w=0)
    elif kind == "open_s":
        q.ell(cx, cy, .045, .035, fill=RED, w=.02)
    elif kind == "open_l":
        q.ell(cx, cy + .01, .07, .075, fill=RED, w=.022); q.ell(cx, cy + .05, .045, .025, fill=TONG, w=0)
    elif kind == "frown":
        q.arc(cx, cy + .04, .09, .05, 200, 340, w=.024)
    elif kind == "o":
        q.ell(cx, cy + .01, .035, .045, fill=RED, w=.02)
    elif kind == "smug":
        q.line([(cx - .08, cy), (cx + .03, cy), (cx + .09, cy - .035)], w=.022)
    q.save(out)


# ---------------- thân, tay chân, mũ, tóc ----------------
TORSOS = ("shirt", "tshirt", "overall", "coat", "suit", "dress", "uniform", "apron", "robe")
HATS = ("none", "cap", "miner", "helmet", "conical", "top", "beanie", "chef", "crown", "grad")
HAIRS = ("none", "short", "spiky", "long", "bun", "ponytail", "bald_side")


def _dk(col, k=.7):
    return tuple(int(c * k) for c in col[:3]) + (255,)


def torso(col, out: Path, kind: str = "shirt", acc=None):
    """thân hình hạt đậu (512×640). kind: shirt · tshirt · overall · coat · suit · dress · uniform · apron · robe
    acc = màu phụ (áo trong / cà vạt / thắt lưng / tạp dề)"""
    q = Pen(512, 640); C = tuple(col[:3]) + (255,); A = tuple((acc or (240, 240, 235))[:3]) + (255,)
    if kind in ("dress", "robe"):        # chân váy loe / áo dài: dưới rộng hơn
        wb = .46 if kind == "dress" else .4
        shape = [(.5 + (.3 + (wb - .3) * max(0, math.sin(math.radians(a)))) * math.cos(math.radians(a)), .5 + .46 * math.sin(math.radians(a))) for a in range(0, 360, 6)]
    else:
        shape = [(.5 + .36 * math.cos(math.radians(a)) * (1 if math.sin(math.radians(a)) > 0 else .86), .52 + .44 * math.sin(math.radians(a))) for a in range(0, 360, 6)]
    q.poly(shape, fill=C, w=.035)
    if kind == "overall":
        q.poly([(.28, .08), (.72, .08), (.7, .3), (.3, .3)], fill=A, w=0)
        for x in (.36, .64):
            q.line([(x, .1), (x, .38)], w=.04, col=_dk(col))
            q.ell(x, .38, .03, .025, fill=(210, 190, 120, 255), w=.012)
        q.line([(.25, .4), (.75, .4)], w=.02, col=_dk(col))
    elif kind == "coat":
        q.line([(.5, .1), (.5, .92)], w=.02)
        for y in (.3, .5, .7):
            q.ell(.54, y, .02, .02, fill=INK, w=0)
    elif kind == "tshirt":
        q.arc(.5, .08, .12, .08, 20, 160, w=.022)
    elif kind == "suit":                 # vest: áo sơ mi trắng chữ V + cà vạt (acc) + ve áo
        q.poly([(.36, .08), (.64, .08), (.5, .5)], fill=(250, 250, 248, 255), w=.02)
        q.poly([(.47, .12), (.53, .12), (.55, .42), (.5, .5), (.45, .42)], fill=A, w=.015)
        q.line([(.36, .08), (.46, .55)], w=.02); q.line([(.64, .08), (.54, .55)], w=.02)
        for y in (.62, .74):
            q.ell(.5, y, .018, .018, fill=INK, w=0)
    elif kind == "dress":
        q.line([(.22, .45), (.78, .45)], w=.05, col=A)
    elif kind == "uniform":
        q.line([(.5, .1), (.5, .9)], w=.018)
        for y in (.24, .4, .56, .72):
            q.ell(.5, y, .02, .02, fill=(220, 190, 90, 255), w=.01)
        q.line([(.16, .62), (.84, .62)], w=.045, col=A)
        for x in (.3, .7):
            q.poly([(x - .08, .2), (x + .08, .2), (x + .08, .3), (x - .08, .3)], fill=_dk(col, .85), w=.014)
    elif kind == "apron":
        q.poly([(.32, .18), (.68, .18), (.74, .9), (.26, .9)], fill=A, w=.02)
        q.line([(.32, .18), (.4, .04)], w=.015); q.line([(.68, .18), (.6, .04)], w=.015)
    elif kind == "robe":
        q.poly([(.42, .06), (.58, .06), (.5, .2)], fill=A, w=.015)
        q.line([(.5, .2), (.72, .4)], w=.018)
        for y in (.24, .3, .36):
            q.ell(.5 + (y - .2) * 1.1, y, .012, .012, fill=INK, w=0)
    q.save(out)


def limb(out: Path, length=.5, hand=None, shoe=False):
    """que tay / chân (128×512, trục giữa từ trên xuống) + bàn tay tròn hoặc chiếc giày ở cuối"""
    q = Pen(128, 512)
    q.line([(.5, .03), (.5, .9)], w=.11)
    if hand:
        q.ell(.5, .92, .3, .075, fill=SKIN, w=.07)
    if shoe:
        q.poly([(.2, .9), (.95, .9), (.95, .97), (.2, .97)], fill=INK, w=0)
    q.save(out)


def hat(kind: str, out: Path, col=(230, 190, 40)):
    """mũ (640×400), đáy mũ ở y≈.78 trùng đỉnh đầu"""
    q = Pen(640, 400); C = tuple(col[:3]) + (255,)
    if kind == "miner":
        q.poly([(.5 + .33 * math.cos(math.radians(a)), .8 - .62 * math.sin(math.radians(a))) for a in range(0, 181, 6)], fill=C, w=.03)
        q.poly([(.08, .74), (.92, .74), (.95, .84), (.05, .84)], fill=C, w=.03)
        q.line([(.5, .2), (.5, .74)], w=.02, col=_dk(col, .75))
        q.ell(.5, .48, .085, .13, fill=(90, 90, 96, 255), w=.025); q.ell(.5, .48, .055, .085, fill=(255, 244, 190, 255), w=0)
    elif kind == "helmet":               # mũ bảo hộ công trường
        q.poly([(.5 + .32 * math.cos(math.radians(a)), .8 - .58 * math.sin(math.radians(a))) for a in range(0, 181, 6)], fill=C, w=.03)
        q.poly([(.1, .74), (.9, .74), (.93, .84), (.07, .84)], fill=C, w=.03)
        q.line([(.5, .24), (.5, .74)], w=.05, col=_dk(col, .8))
    elif kind == "cap":
        q.poly([(.5 + .3 * math.cos(math.radians(a)), .82 - .45 * math.sin(math.radians(a))) for a in range(0, 181, 6)], fill=C, w=.03)
        q.poly([(.5, .74), (.98, .76), (.98, .84), (.5, .84)], fill=C, w=.03)
    elif kind == "conical":              # nón lá
        q.poly([(.5, .05), (.99, .86), (.01, .86)], fill=C, w=.025)
        for k in (.3, .5, .7):
            q.line([(.5 - .49 * k * 1.2, .05 + .81 * k * 1.2 - .02), (.5 + .49 * k * 1.2, .05 + .81 * k * 1.2 - .02)], w=.008, col=_dk(col, .8))
    elif kind == "top":
        q.poly([(.3, .02), (.7, .02), (.7, .78), (.3, .78)], fill=C, w=.03)
        q.poly([(.3, .62), (.7, .62), (.7, .7), (.3, .7)], fill=(170, 40, 40, 255), w=0)
        q.poly([(.12, .76), (.88, .76), (.88, .86), (.12, .86)], fill=C, w=.03)
    elif kind == "beanie":
        q.poly([(.5 + .31 * math.cos(math.radians(a)), .84 - .5 * math.sin(math.radians(a))) for a in range(0, 181, 6)], fill=C, w=.03)
        q.poly([(.17, .72), (.83, .72), (.83, .86), (.17, .86)], fill=_dk(col, .8), w=.025)
        q.ell(.5, .3, .07, .1, fill=_dk(col, .85), w=.025)
    elif kind == "chef":
        for cx, cy, r in ((.36, .32, .16), (.64, .32, .16), (.5, .2, .19)):
            q.ell(cx, cy, r, r * 1.5, fill=(250, 250, 250, 255), w=.025)
        q.poly([(.3, .42), (.7, .42), (.7, .84), (.3, .84)], fill=(250, 250, 250, 255), w=.025)
    elif kind == "crown":
        q.poly([(.28, .84), (.28, .4), (.39, .58), (.5, .3), (.61, .58), (.72, .4), (.72, .84)], fill=(240, 196, 50, 255), w=.025)
        for x in (.39, .5, .61):
            q.ell(x, .72, .03, .045, fill=(200, 40, 50, 255), w=.012)
    elif kind == "grad":                 # mũ tốt nghiệp
        q.poly([(.5, .3), (.97, .48), (.5, .66), (.03, .48)], fill=C, w=.025)
        q.poly([(.3, .58), (.7, .58), (.68, .84), (.32, .84)], fill=C, w=.025)
        q.line([(.5, .48), (.86, .56), (.86, .8)], w=.012, col=(240, 196, 50, 255))
    q.save(out)


# khung tóc phía sau đầu: 512×896, tâm đầu ở (.5, .4286), bán kính đầu .45 (x) / .2571 (y) → tóc dài / búi / đuôi ngựa vượt khỏi đầu
HB = (.4286, .2571)


def hair_back(kind: str, out: Path, col=(40, 30, 25)):
    q = Pen(512, 896); C = tuple(col[:3]) + (255,); cy, ry = HB
    if kind == "long":
        pts = [(.5 + .53 * math.cos(math.radians(a)), cy - ry * 1.08 * math.sin(math.radians(a))) for a in range(0, 181, 6)]
        q.poly(pts + [(.0, cy + .2), (.12, cy + .34), (.88, cy + .34), (1.0, cy + .2)], fill=C, w=.025)
    elif kind == "bun":
        q.ell(.5, cy - ry * 1.08, .17, .1, fill=C, w=.025)
    elif kind == "ponytail":
        q.poly([(.8, cy - .12), (.98, cy + .02), (.95, cy + .24), (.86, cy + .3), (.84, cy + .05)], fill=C, w=.025)
    q.save(out)


def hair_front(kind: str, out: Path, col=(40, 30, 25)):
    """tóc trước (khung đầu 512): mái phủ nửa trên đầu, đuôi tóc trên lông mày"""
    q = Pen(512); C = tuple(col[:3]) + (255,)
    if kind in ("short", "long", "bun", "ponytail"):
        top = [(.5 + .462 * math.cos(math.radians(a)), .5 - .462 * math.sin(math.radians(a))) for a in range(-8, 189, 6)]
        if kind == "short":
            fr = [(.06, .42), (.2, .3), (.34, .34), (.5, .27), (.66, .33), (.8, .29), (.94, .42)]
        else:                            # rẽ ngôi lệch, mái dài hai bên
            fr = [(.05, .6), (.12, .38), (.3, .26), (.44, .3), (.58, .22), (.78, .3), (.9, .42), (.95, .6)]
        q.poly(top + fr, fill=C, w=.024)
    elif kind == "spiky":
        pts = [(.06, .45)]
        for i in range(9):
            a = math.radians(180 - i * 22.5); r = .5 if i % 2 else .62
            pts.append((.5 + r * math.cos(a) * .92, .52 - r * math.sin(a) * .92))
        pts += [(.94, .45), (.75, .32), (.5, .3), (.25, .32)]
        q.poly(pts, fill=C, w=.024)
    elif kind == "bald_side":            # hói giữa, hai mảng tóc hai bên
        for s in (-1, 1):
            q.poly([(.5 + s * .45, .42), (.5 + s * .38, .28), (.5 + s * .3, .4), (.5 + s * .38, .55)], fill=C, w=.02)
    q.save(out)


def face_acc(o: dict, out: Path):
    """râu / ria / kính (khung đầu 512) — chỉ vẽ khi trang phục có"""
    q = Pen(512); col = tuple(o.get("hair_col", (60, 50, 45))[:3]) + (255,)
    if o.get("beard") == "beard":
        outer = [(.5 + .43 * math.cos(math.radians(a)), .5 + .44 * math.sin(math.radians(a))) for a in range(5, 176, 6)]
        inner = [(.5 + .16 * math.cos(math.radians(a)), .63 + .09 * math.sin(math.radians(a))) for a in range(180, -1, -12)]
        q.poly(outer + inner, fill=col, w=.022)
    if o.get("beard") in ("beard", "mustache"):
        q.poly([(.36, .6), (.5, .56), (.64, .6), (.6, .63), (.5, .6), (.4, .63)], fill=col, w=.016)
    if o.get("glasses"):
        for s in (-1, 1):
            q.ell(.5 + s * .17, .44, .09, .075, fill=None, w=.02)
        q.line([(.41, .43), (.59, .43)], w=.016)
    q.save(out)


# ---------------- biểu tượng 2D (cảm xúc / đồ vật), 256×256 ----------------
ICONS = ("exclaim", "question", "heart", "anger", "sweat", "idea", "zzz", "star", "sparkle", "money", "coin", "check", "cross",
         "arrow_up", "arrow_down", "chart_up", "chart_down", "clock", "phone", "house", "fire", "music", "speech", "warning")


def icon(kind: str, out: Path):
    q = Pen(256); R, Y, G, B_, W_ = (220, 50, 50, 255), (250, 200, 40, 255), (60, 170, 80, 255), (60, 120, 220, 255), (255, 255, 255, 255)
    if kind == "exclaim":
        q.poly([(.42, .08), (.58, .08), (.55, .64), (.45, .64)], fill=R, w=.03); q.ell(.5, .82, .08, .08, fill=R, w=.03)
    elif kind == "question":
        q.arc(.5, .32, .2, .2, 180, 400, w=.11, col=INK); q.arc(.5, .32, .2, .2, 180, 400, w=.07, col=B_)
        q.line([(.53, .5), (.5, .62)], w=.11); q.line([(.53, .5), (.5, .62)], w=.07, col=B_); q.ell(.5, .84, .07, .07, fill=B_, w=.03)
    elif kind == "heart":
        q.poly([(.5, .88)] + [(.5 + .2 * math.cos(math.radians(a)) - .17, .38 + .2 * math.sin(math.radians(a))) for a in range(150, 361, 15)]
               + [(.5 + .2 * math.cos(math.radians(a)) + .17, .38 + .2 * math.sin(math.radians(a))) for a in range(180, 391, 15)], fill=R, w=.03)
    elif kind == "anger":
        for a in range(0, 360, 90):
            c, s_ = math.cos(math.radians(a + 45)), math.sin(math.radians(a + 45))
            q.arc(.5 + c * .26, .5 + s_ * .26, .16, .16, a + 45 + 100, a + 45 + 260, w=.07, col=R)
    elif kind == "sweat":
        q.poly([(.5, .1)] + [(.5 + .22 * math.cos(math.radians(a)), .64 + .22 * math.sin(math.radians(a))) for a in range(-20, 201, 12)], fill=(120, 190, 250, 255), w=.03)
    elif kind == "idea":
        q.ell(.5, .4, .26, .28, fill=Y, w=.035); q.poly([(.38, .66), (.62, .66), (.6, .86), (.4, .86)], fill=(170, 170, 175, 255), w=.03)
        for a in (200, 240, 270, 300, 340):
            c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a)); q.line([(.5 + c * .34, .4 + s_ * .36), (.5 + c * .44, .4 + s_ * .46)], w=.03)
    elif kind == "zzz":
        for (x, y, k) in ((.3, .7, .22), (.55, .45, .17), (.75, .22, .12)):
            q.line([(x - k / 2, y - k / 2), (x + k / 2, y - k / 2), (x - k / 2, y + k / 2), (x + k / 2, y + k / 2)], w=.045, col=B_)
    elif kind in ("star", "sparkle"):
        n, r0, r1 = (5, .42, .18) if kind == "star" else (4, .44, .1)
        pts = [(.5 + (r0 if i % 2 == 0 else r1) * math.cos(math.radians(-90 + i * 180 / n)), .52 + (r0 if i % 2 == 0 else r1) * math.sin(math.radians(-90 + i * 180 / n))) for i in range(2 * n)]
        q.poly(pts, fill=Y, w=.03)
    elif kind == "money":
        q.poly([(.08, .28), (.92, .28), (.92, .72), (.08, .72)], fill=(120, 190, 110, 255), w=.03)
        q.ell(.5, .5, .14, .14, fill=(90, 160, 80, 255), w=.025); q.line([(.5, .4), (.5, .6)], w=.03)
    elif kind == "coin":
        q.ell(.5, .5, .4, .4, fill=Y, w=.035); q.ell(.5, .5, .28, .28, fill=None, w=.025, out=(200, 150, 20, 255))
    elif kind == "check":
        q.ell(.5, .5, .42, .42, fill=G, w=.035); q.line([(.3, .52), (.45, .67), (.72, .36)], w=.09, col=W_)
    elif kind == "cross":
        q.ell(.5, .5, .42, .42, fill=R, w=.035); q.line([(.34, .34), (.66, .66)], w=.09, col=W_); q.line([(.66, .34), (.34, .66)], w=.09, col=W_)
    elif kind in ("arrow_up", "arrow_down"):
        up = kind == "arrow_up"; f = (lambda y: y) if up else (lambda y: 1 - y); c = G if up else R
        q.poly([(.5, f(.06)), (.88, f(.48)), (.64, f(.48)), (.64, f(.94)), (.36, f(.94)), (.36, f(.48)), (.12, f(.48))], fill=c, w=.035)
    elif kind in ("chart_up", "chart_down"):
        q.poly([(.08, .1), (.92, .1), (.92, .9), (.08, .9)], fill=W_, w=.03)
        ys = (.78, .62, .66, .4, .22) if kind == "chart_up" else (.22, .36, .32, .58, .78)
        q.line([(.16 + i * .17, y) for i, y in enumerate(ys)], w=.05, col=G if kind == "chart_up" else R)
    elif kind == "clock":
        q.ell(.5, .5, .42, .42, fill=W_, w=.04); q.line([(.5, .5), (.5, .24)], w=.04); q.line([(.5, .5), (.68, .58)], w=.04)
    elif kind == "phone":
        q.poly([(.3, .06), (.7, .06), (.7, .94), (.3, .94)], fill=(40, 40, 50, 255), w=.03)
        q.poly([(.34, .14), (.66, .14), (.66, .8), (.34, .8)], fill=(120, 190, 250, 255), w=0); q.ell(.5, .87, .03, .03, fill=W_, w=0)
    elif kind == "house":
        q.poly([(.5, .08), (.92, .46), (.08, .46)], fill=R, w=.03); q.poly([(.18, .46), (.82, .46), (.82, .92), (.18, .92)], fill=(245, 230, 200, 255), w=.03)
        q.poly([(.42, .62), (.58, .62), (.58, .92), (.42, .92)], fill=(140, 90, 50, 255), w=.025)
    elif kind == "fire":
        q.poly([(.5, .04), (.78, .44), (.82, .7), (.66, .92), (.34, .92), (.18, .7), (.28, .42), (.4, .56)], fill=(245, 120, 30, 255), w=.03)
        q.poly([(.5, .4), (.64, .64), (.6, .86), (.4, .86), (.38, .66)], fill=Y, w=0)
    elif kind == "music":
        q.line([(.62, .14), (.62, .7)], w=.06); q.ell(.48, .74, .14, .1, fill=INK, w=0); q.line([(.62, .14), (.84, .28)], w=.06)
    elif kind == "speech":
        q.ell(.5, .44, .42, .32, fill=W_, w=.035); q.poly([(.3, .68), (.22, .92), (.44, .74)], fill=W_, w=.03)
        for x in (.34, .5, .66):
            q.ell(x, .44, .045, .045, fill=INK, w=0)
    elif kind == "warning":
        q.poly([(.5, .06), (.95, .9), (.05, .9)], fill=Y, w=.04); q.line([(.5, .34), (.5, .64)], w=.07); q.ell(.5, .77, .04, .04, fill=INK, w=0)
    q.save(out)


def sign(text: str, out: Path, bg=(250, 246, 235), fg=(25, 25, 30), size=96) -> tuple[int, int]:
    """bảng chữ (tiếng Việt đủ dấu, phông Be Vietnam Pro) — giá tiền, tên quán, con số… Trả (rộng, cao) px"""
    from PIL import ImageFont
    font = ImageFont.truetype(str(ROOT / "assets" / "fonts" / "BeVietnamPro-ExtraBold.ttf"), size * SS)   # ROOT: bản cài đã biên dịch không có __file__ cạnh assets
    lines = text.split("\n"); d0 = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    ws = [d0.textbbox((0, 0), ln, font=font) for ln in lines]
    tw = max(b[2] - b[0] for b in ws); lh = int(size * SS * 1.22); pad = int(size * SS * .45)
    W, H = tw + pad * 2, lh * len(lines) + pad * 2 - int(size * SS * .2)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, W - 1, H - 1], radius=int(size * SS * .35), fill=tuple(bg[:3]) + (255,), outline=INK, width=int(size * SS * .09))
    for i, (ln, b) in enumerate(zip(lines, ws)):
        d.text(((W - (b[2] - b[0])) / 2 - b[0], pad + i * lh - b[1] + int(size * SS * .05)), ln, font=font, fill=tuple(fg[:3]) + (255,))
    out.parent.mkdir(parents=True, exist_ok=True)
    im.resize((W // SS, H // SS), Image.LANCZOS).save(out)
    return W // SS, H // SS


def canary(state: str, out: Path):
    """chim hoàng yến 2D (512): sit · sing · faint"""
    q = Pen(512); Y, O = (250, 212, 40, 255), (240, 140, 30, 255)
    q.poly([(.32, .55), (.04, .6), (.07, .7), (.05, .8), (.34, .7)], fill=(230, 185, 30, 255), w=.02)            # đuôi xoè
    q.ell(.48, .6, .2, .16, fill=Y, w=.024)                                                            # thân
    q.poly([(.4, .58), (.6, .54), (.56, .68), (.42, .68)], fill=(235, 190, 30, 255), w=.018)          # cánh
    q.ell(.66, .4, .13, .13, fill=Y, w=.024)                                                           # đầu
    if state == "sing":
        q.poly([(.77, .37), (.9, .33), (.79, .4)], fill=O, w=.014); q.poly([(.77, .42), (.9, .47), (.79, .43)], fill=O, w=.014)
    else:
        q.poly([(.77, .38), (.88, .41), (.77, .44)], fill=O, w=.014)
    if state == "faint":
        for a, b in (((.66, .35), (.72, .41)), ((.66, .41), (.72, .35))):
            q.line([a, b], w=.014)
    else:
        q.ell(.7, .38, .022, .026, fill=INK, w=0)
    for x in (.44, .52):
        q.line([(x, .75), (x, .82)], w=.014, col=O)
    q.save(out)


def note(out: Path):
    q = Pen(256); q.line([(.6, .15), (.6, .7)], w=.06); q.ell(.48, .72, .14, .1, fill=INK, w=0); q.line([(.6, .15), (.82, .28)], w=.06); q.save(out)


# ---------------- bộ nhân vật ----------------
def build_parts(out_dir: Path, outfits: dict, signs: list | None = None) -> dict:
    """vẽ mọi lớp vào out_dir.
    outfits = {mã: {"col": [r,g,b], "kind": TORSOS, "acc": [...], "hat": HATS, "hat_col": [...], "hair": HAIRS, "hair_col": [...],
                    "beard": "beard"|"mustache", "glasses": true}}
    signs = [{"id": "gia", "text": "50.000đ", "bg": [...], "fg": [...]}]"""
    out_dir = Path(out_dir); man = {}
    head(out_dir / "head.png")
    for e in EYES:
        eyes(e, out_dir / f"eyes_{e}.png")
    for b in BROWS:
        brows(b, out_dir / f"brows_{b}.png")
    for m in MOUTHS:
        mouth(m, out_dir / f"mouth_{m}.png")
    limb(out_dir / "arm.png", hand=True)
    limb(out_dir / "leg.png", shoe=True)
    for k, o in outfits.items():
        torso(o.get("col", (90, 110, 150)), out_dir / f"torso_{k}.png", o.get("kind", "shirt"), o.get("acc"))
        if o.get("hat") and o["hat"] != "none":
            hat(o["hat"], out_dir / f"hat_{k}.png", o.get("hat_col", (230, 190, 40)))
        hr = o.get("hair", "none")
        if hr != "none":
            hair_front(hr, out_dir / f"hairf_{k}.png", o.get("hair_col", (40, 30, 25)))
            if hr in ("long", "bun", "ponytail"):
                hair_back(hr, out_dir / f"hairb_{k}.png", o.get("hair_col", (40, 30, 25)))
        if o.get("beard") or o.get("glasses"):
            face_acc(o, out_dir / f"facc_{k}.png")
    for i in ICONS:
        icon(i, out_dir / f"icon_{i}.png")
    sz = {}
    for sg in signs or []:
        sz[sg["id"]] = sign(sg["text"], out_dir / f"sign_{sg['id']}.png", sg.get("bg", (250, 246, 235)), sg.get("fg", (25, 25, 30)))
    for s in ("sit", "sing", "faint"):
        canary(s, out_dir / f"canary_{s}.png")
    note(out_dir / "note.png")
    man.update(eyes=list(EYES), brows=list(BROWS), mouths=list(MOUTHS), outfits=outfits, icons=list(ICONS), signs=sz)
    (out_dir / "parts.json").write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
    return man


if __name__ == "__main__":                 # xem nhanh mọi kiểu: python -m thagent.b3d.chars <thư mục>
    import sys
    d = Path(sys.argv[1])
    of = {f"t_{k}": {"col": [60 + i * 20, 90, 140 - i * 8], "kind": k, "acc": [200, 60, 60], "hat": HATS[i % len(HATS)],
                     "hair": HAIRS[i % len(HAIRS)], "beard": "beard" if i == 4 else None, "glasses": i == 2} for i, k in enumerate(TORSOS)}
    build_parts(d, of, [{"id": "demo", "text": "Tiết kiệm 10%"}])
    print("ok", d)
