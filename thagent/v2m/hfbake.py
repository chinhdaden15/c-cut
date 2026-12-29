"""Voice to Motion / Text to Video: lớp chữ, khung, icon, số, đường trên màn hình → HyperFrames (HTML + GSAP).

Bộ vẽ Python cũ (render.py d_text / d_rect / d_circle / d_icon / d_counter / d_line) chỉ còn dùng để ĐO (QA va chạm, tương
phản, chữ tràn — Renderer.skip_hf) và cho các lớp bám bản đồ. Khi xuất video / ảnh tĩnh, mỗi cảnh gom các lớp màn hình liền
nhau (cùng dải lớp, không xen ảnh / video / bản đồ) thành MỘT clip HyperFrames có alpha:
- bố cục giữ NGUYÊN như timeline (ngắt dòng, toạ độ từng chữ, cỡ, màu — đo bằng đúng font của bộ vẽ cũ) → kiểm tra bố cục /
  vùng an toàn / phụ đề không che thẻ vẫn đúng;
- phần nhìn và chuyển động làm mới: chữ có bóng mềm, cụm nhấn đổ màu dọc, thẻ / viên nhấn gradient dọc + viền sáng + bóng mềm,
  vào cảnh bằng GSAP (expo / back, nhoè → nét, mặt nạ), số đếm mượt, đường tự vẽ, icon nhịp thở nhẹ.
"""
from __future__ import annotations

import base64
import hashlib
import html
import io
import json
import math

import numpy as np

BAKE = {"text", "rect", "circle", "icon", "counter", "line"}
VERSION = "3"            # đổi cách dựng HTML → mã băm clip đổi → clip cũ tự hết hạn
TAG = "Q9Z"              # tên tạm của phần tử trong lúc dựng HTML
CHUNK = 20.0             # giây tối đa của một clip lớp trên cùng

EASE = {"out": "power3.out", "inout": "power2.inOut", "in": "power2.in", "back": "back.out(1.7)", "linear": "none",
        "elastic": "elastic.out(1,0.55)", "expo": "expo.out", "sine": "sine.inOut", None: "power2.inOut"}


def _e(s) -> str:
    return html.escape(str(s), quote=True)


def _rgb(c) -> tuple[int, int, int]:
    c = str(c or "#FFFFFF").lstrip("#")
    if len(c) == 3:
        c = "".join(x * 2 for x in c)
    try:
        return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)
    except ValueError:
        return 255, 255, 255


def _shade(c, k: float) -> str:
    """k > 0 sáng lên (pha trắng), k < 0 tối đi (pha đen)."""
    r, g, b = _rgb(c)
    if k >= 0:
        r, g, b = (int(v + (255 - v) * k) for v in (r, g, b))
    else:
        r, g, b = (int(v * (1 + k)) for v in (r, g, b))
    return f"#{r:02X}{g:02X}{b:02X}"


def _lum(c) -> float:
    r, g, b = (v / 255 for v in _rgb(c))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _num(v, d=0.0) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return d


# ---------------- chọn lớp ----------------
def bakeable(tl, o: dict) -> bool:
    if o["type"] not in BAKE or o.get("space") != "screen":
        return False
    if o.get("avoid") or o.get("inside") or o.get("plate") == "auto" or o.get("color") == "auto" or o.get("lod"):
        return False                       # cần đọc nền thật phía sau / né nhãn khác từng frame → bộ vẽ cũ
    if o["type"] == "line":
        refs = o.get("points") or [o.get("from"), o.get("to")]
        if any(not isinstance(r, (list, tuple)) for r in refs):
            return False                   # đầu mút bám object khác → bộ vẽ cũ (vị trí đổi theo object)
    par = tl.objs.get(o.get("parent") or "")
    if par is not None and not bakeable(tl, par):
        return False
    return True


def groups(tl) -> list[list[str]]:
    """mỗi cảnh: các lớp màn hình nướng được, liền nhau theo thứ tự vẽ (không xen lớp không nướng được đang hiện cùng lúc)."""
    pos = {oid: i for i, oid in enumerate(tl.order)}
    out = []
    for sc in tl.scenes:
        ids = [o["id"] for o in sc.get("objects", []) if o["id"] in tl.objs and tl.objs[o["id"]].get("space") == "screen"
               and tl.objs[o["id"]]["type"] != "hf"]
        ids.sort(key=lambda i: pos[i])
        run = []
        for oid in ids:
            o = tl.objs[oid]
            if bakeable(tl, o):
                run.append(oid)
            elif _overlaps(tl, o, run):
                out.append(run) if run else None
                run = []
        if run:
            out.append(run)
    return [g for g in out if g]


def _settle(tl, ids, v0: float, v1: float) -> float:
    """giây (trên timeline) từ đó cả nhóm ĐỨNG YÊN tới hết v1. Chỉ rút ngắn khi chắc chắn: lớp còn lại tới cuối phải là khung / chữ trơn
    không nhịp thở, không chữ chạy theo lời; ngoài ra trả v1 (chụp đủ như cũ)."""
    end = v0
    for i in ids:
        o = tl.objs[i]
        a, b = float(o["_vis"][0]), float(o["_vis"][1])
        if b < v1 - 1e-3:
            end = max(end, b)                          # lớp tắt trước cuối nhóm: mọi chuyển động nằm trong lúc nó hiện
            continue
        idle = o.get("idle", tl.theme.get("idle", False))
        if o["type"] not in ("rect", "circle", "text") or (idle and o["type"] != "text") or o.get("_kw") or o.get("kstyle") \
                or any(o.get(k) for k in ("word_times", "highlight", "highlight_t", "karaoke")):
            return v1
        end = max([end, a] + [float(e.get("end_s", e["start_s"] + 0.4)) for e in tl.events.get(i, [])])
    return min(end + 0.6, v1)


def _overlaps(tl, o, run) -> bool:
    v0, v1 = o["_vis"]
    return any(tl.objs[r]["_vis"][0] < v1 and v0 < tl.objs[r]["_vis"][1] for r in run)


# ---------------- dựng HTML ----------------
class _Scene:
    def __init__(self, tl, ids: list[str], t0: float, t1: float, tag: str = ""):
        self.tl, self.ids, self.t0, self.t1 = tl, set(ids), t0, t1
        self.tag = tag            # tiền tố id riêng từng clip: nhiều clip chung một trang → '#b1' của clip này không ẩn nhầm chữ clip khác
        self.js: list[str] = []
        self.css: list[str] = []
        self.n = 0
        self.order = ids

    def t(self, x) -> float:
        return round(min(max(float(x) - self.t0, 0.0), self.t1 - self.t0), 3)

    # ----- cây cha/con -----
    def build(self) -> str:
        kids: dict[str, list[str]] = {}
        roots = []
        for oid in self.order:
            par = self.tl.objs[oid].get("parent")
            if par in self.ids:
                kids.setdefault(par, []).append(oid)
            else:
                roots.append(oid)
        self.kids = kids
        return "".join(self.node(oid, None) for oid in roots)

    def node(self, oid: str, parent: dict | None) -> str:
        o = self.tl.objs[oid]
        base = self.tl.props(oid, o["_vis"][0] - 1)                  # thuộc tính gốc (trước mọi sự kiện)
        x, y = _num(base.get("x"), self.tl.W / 2 if parent is None else 0), _num(base.get("y"), self.tl.H / 2 if parent is None else 0)
        if parent is not None:
            ox, oy = parent["_ox"], parent["_oy"]                       # gốc toạ độ con = điểm neo của cha
            x, y = ox + x, oy + y
        if o["type"] == "line":
            x = y = 0.0                                                 # đường: điểm màn hình tuyệt đối
        pid = f"b{self.tag}_{self.n}" if self.tag else f"b{self.n}"; self.n += 1
        body, ox, oy = getattr(self, "e_" + o["type"])(o, base, pid)
        inner = "".join(self.node(k, {"_ox": ox, "_oy": oy}) for k in self.kids.get(oid, []))
        # trục: điểm neo (x, y), xoay / phóng quanh điểm neo — như bộ vẽ cũ
        tf = []
        if _num(base.get("rot")):
            tf.append(f"rotate({_num(base.get('rot')):.2f}deg)")
        if _num(base.get("scale"), 1) != 1:
            tf.append(f"scale({_num(base.get('scale'), 1):.4f})")
        st = f"left:{x:.1f}px;top:{y:.1f}px" + (f";transform:{' '.join(tf)}" if tf else "")
        self.anim(oid, o, base, pid)
        return f'<div class="pv" id="{pid}" style="{st}">{body}{inner}</div>'

    # ----- phần tử -----
    def e_rect(self, o, p, pid):
        w, h = _num(p.get("w"), 300), _num(p.get("h"), 200)
        r = min(_num(p.get("r"), 24), w / 2, h / 2)
        fill, fill2, stroke = p.get("fill", "#FFFFFF"), p.get("fill2"), p.get("stroke")
        sh = _num(p.get("shadow"))
        bg = "none"
        if fill:
            a, b = (fill, fill2) if fill2 else (_shade(fill, 0.14), _shade(fill, -0.10))
            bg = f"linear-gradient(180deg,{a},{b})"                    # gradient dọc (trên sáng → dưới đậm), tách khỏi nền
        bs = []
        if sh > 0:
            bs.append(f"0 {8 + 22 * sh:.0f}px {24 + 46 * sh:.0f}px rgba(0,0,0,{0.22 + 0.33 * sh:.2f})")
        if fill and _lum(fill) < 0.85:
            bs.append("inset 0 1.5px 0 rgba(255,255,255,.28)")         # mép sáng trên: khối nổi, hiện đại
        bd = f"border:{_num(p.get('stroke_w'), 2):.1f}px solid {stroke};" if stroke and _num(p.get("stroke_w"), 2) > 0 else ""
        if self.tl.theme.get("glass") and fill and _lum(fill) < 0.3 and not fill2:      # look aurora: thẻ tối → kính mờ
            rr, gg, bb = _rgb(fill)
            bg = (f"linear-gradient(180deg,rgba(255,255,255,.16),rgba(255,255,255,.05)),"
                  f"linear-gradient(180deg,rgba({rr},{gg},{bb},.55),rgba({rr},{gg},{bb},.75))")
            bd = "border:1.5px solid rgba(255,255,255,.22);"
            bs = [f"0 {14 + 16 * sh:.0f}px {36 + 30 * sh:.0f}px rgba(0,0,0,.38)", "inset 0 1.5px 0 rgba(255,255,255,.3)"]
        ks = o.get("kstyle")
        if ks and ks != "pill":
            return self._kw_deco(o, ks, w, h, pid), 0.0, 0.0
        st = (f"position:absolute;left:{-w / 2:.1f}px;top:{-h / 2:.1f}px;width:{w:.1f}px;height:{h:.1f}px;border-radius:{r:.1f}px;"
              f"background:{bg};{bd}" + (f"box-shadow:{','.join(bs)};" if bs else ""))
        return f'<div class="sk" style="{st}"></div>', 0.0, 0.0

    def _kw_deco(self, o, ks, w, h, pid):
        """chữ nhấn kiểu khác viên vàng (đổi theo video): marker quét, gạch chân tay, khoanh tay, thẻ kính vạch màu, ngoặc góc,
        viền vẽ — nét vẽ chạy ra đúng lúc chữ bật."""
        ac = self.tl.theme.get("accent", "#FFC94D")
        rev = [e for e in self.tl.events.get(o["id"], []) if e["action"] == "reveal"]
        a = self.t(rev[0]["start_s"]) + 0.12 if rev else 0.1
        box = f"position:absolute;left:{-w / 2:.1f}px;top:{-h / 2:.1f}px;width:{w:.1f}px;height:{h:.1f}px;"
        svg = (f'<svg style="{box}overflow:visible" viewBox="0 0 {w:.0f} {h:.0f}" fill="none" stroke="{ac}" '
               f'stroke-linecap="round" stroke-linejoin="round">')
        draw = lambda sel, d=0.55: self.js.append(        # noqa: E731
            f"(function(){{const p=document.querySelector('{sel}');if(!p)return;const L=p.getTotalLength();p.style.strokeDasharray=L;"
            f"p.style.strokeDashoffset=L;tl.to(p,{{strokeDashoffset:0,duration:{d},ease:'power2.inOut'}},{a:.3f});}})();")
        if ks == "marker":
            self.js.append(f"tl.fromTo('#{pid}m',{{scaleX:0}},{{scaleX:1,duration:.45,ease:'power3.out',immediateRender:false}},{a:.3f});")
            return (f'<div id="{pid}m" style="position:absolute;left:{-w * 0.46:.1f}px;top:{-h * 0.30:.1f}px;width:{w * 0.92:.1f}px;'
                    f'height:{h * 0.62:.1f}px;background:linear-gradient(180deg,{_shade(ac, 0.12)},{ac});border-radius:4px 14px 6px 12px;'
                    f'transform-origin:0 50%;transform:skewX(-8deg) rotate(-1.2deg);box-shadow:0 10px 26px rgba(0,0,0,.3)"></div>')
        if ks == "underline":
            y = h * 0.86
            if str(self.tl.theme.get("look", "")).startswith("toi_gian"):     # tối giản: gạch thẳng mảnh, sắc (kiểu Kallaway)
                d = f"M{w * 0.04:.0f},{y:.0f} L{w * 0.96:.0f},{y:.0f}"
                draw(f"#{pid}u", 0.5)
                return svg + f'<path id="{pid}u" d="{d}" stroke-width="{max(4, h * 0.05):.1f}" stroke-linecap="butt"/></svg>'
            d = f"M{w * 0.06:.0f},{y:.0f} C{w * 0.3:.0f},{y - 10:.0f} {w * 0.6:.0f},{y + 8:.0f} {w * 0.95:.0f},{y - 6:.0f}"
            draw(f"#{pid}u")
            return svg + f'<path id="{pid}u" d="{d}" stroke-width="{max(5, h * 0.07):.1f}"/></svg>'
        if ks == "circle":
            rx, ry, cx, cy = w * 0.55, h * 0.62, w / 2, h / 2
            d = (f"M{cx + rx * 0.9:.0f},{cy - ry * 0.55:.0f} C{cx + rx * 1.05:.0f},{cy + ry * 0.9:.0f} {cx - rx * 1.1:.0f},{cy + ry * 1.05:.0f} "
                 f"{cx - rx:.0f},{cy:.0f} C{cx - rx * 0.95:.0f},{cy - ry * 1.1:.0f} {cx + rx * 0.8:.0f},{cy - ry * 1.15:.0f} "
                 f"{cx + rx * 1.02:.0f},{cy - ry * 0.2:.0f}")
            draw(f"#{pid}c", 0.7)
            return svg + f'<path id="{pid}c" d="{d}" stroke-width="{max(4, h * 0.05):.1f}"/></svg>'
        if ks == "tag":
            self.js.append(f"tl.fromTo('#{pid}b',{{scaleY:0}},{{scaleY:1,duration:.35,ease:'power3.out',immediateRender:false}},{a:.3f});")
            return (f'<div style="{box}border-radius:14px;background:linear-gradient(180deg,rgba(255,255,255,.14),rgba(255,255,255,.04)),'
                    f'rgba(12,12,30,.62);border:1.5px solid rgba(255,255,255,.18);box-shadow:0 18px 40px rgba(0,0,0,.35)"></div>'
                    f'<div id="{pid}b" style="position:absolute;left:{-w / 2:.1f}px;top:{-h / 2:.1f}px;width:8px;height:{h:.1f}px;'
                    f'border-radius:8px 0 0 8px;background:linear-gradient(180deg,{_shade(ac, 0.2)},{ac})"></div>')
        if ks == "bracket":
            k = min(w, h) * 0.45
            cs = [(0, 0, 1, 1), (w, 0, -1, 1), (0, h, 1, -1), (w, h, -1, -1)]
            ps = "".join(f'<path class="{pid}k" d="M{x0 + sx * k:.0f},{y0:.0f} L{x0:.0f},{y0:.0f} L{x0:.0f},{y0 + sy * k:.0f}" '
                         f'stroke-width="{max(4, h * 0.05):.1f}"/>' for x0, y0, sx, sy in cs)
            self.js.append(f"tl.fromTo('#{pid}g',{{scale:.6,opacity:0}},{{scale:1,opacity:1,duration:.45,ease:'back.out(2)',"
                           f"immediateRender:false}},{a:.3f});")
            return f'<div id="{pid}g" style="position:absolute;left:0;top:0">{svg}{ps}</svg></div>'
        if ks == "outline":
            d = (f"M{h / 2:.0f},2 H{w - h / 2:.0f} A{h / 2 - 2:.0f},{h / 2 - 2:.0f} 0 0 1 {w - h / 2:.0f},{h - 2:.0f} "
                 f"H{h / 2:.0f} A{h / 2 - 2:.0f},{h / 2 - 2:.0f} 0 0 1 {h / 2:.0f},2 Z")
            draw(f"#{pid}o", 0.65)
            return svg + f'<path id="{pid}o" d="{d}" stroke-width="3.5"/></svg>'
        return ""

    def e_circle(self, o, p, pid):
        r = _num(p.get("r"), 80)
        fill, stroke = p.get("fill"), p.get("stroke")
        sh = _num(p.get("shadow"))
        bg = f"radial-gradient(circle at 50% 30%,{_shade(fill, 0.18)},{fill} 70%)" if fill else "none"
        bd = f"border:{_num(p.get('stroke_w'), 2):.1f}px solid {stroke};" if stroke and _num(p.get("stroke_w"), 2) > 0 else ""
        glow = f"box-shadow:0 {6 + 16 * sh:.0f}px {20 + 36 * sh:.0f}px rgba(0,0,0,{0.2 + 0.3 * sh:.2f})" + \
               (f",0 0 {18:.0f}px {stroke}55;" if stroke else ";")
        st = (f"position:absolute;left:{-r:.1f}px;top:{-r:.1f}px;width:{2 * r:.1f}px;height:{2 * r:.1f}px;border-radius:50%;"
              f"background:{bg};{bd}{glow}")
        return f'<div class="sk" style="{st}"></div>', 0.0, 0.0

    def e_icon(self, o, p, pid):
        from . import draw as D
        th = self.tl.theme
        size = _num(p.get("size"), 96)
        out = ""
        if p.get("tile") == "glass":
            s = size * 1.5
            ac = th.get("accent", "#F2C14E")
            out += (f'<div class="sk" style="position:absolute;left:{-s / 2:.1f}px;top:{-s / 2:.1f}px;width:{s:.1f}px;height:{s:.1f}px;'
                    f'border-radius:{s * 0.28:.1f}px;background:linear-gradient(180deg,rgba(255,255,255,.22),rgba(255,255,255,.06));'
                    f'border:1.5px solid rgba(255,255,255,.35);box-shadow:0 18px 40px rgba(0,0,0,.35),0 0 34px {p.get("glow", "#38E1FF")}55,'
                    f'inset 0 1.5px 0 rgba(255,255,255,.4)"></div>')
        elif p.get("bg"):
            r = _num(p.get("bg_r"), size * 0.95)
            ring = p.get("ring")
            rw = _num(p.get("ring_w"), 0)
            out += (f'<div class="sk" style="position:absolute;left:{-r:.1f}px;top:{-r:.1f}px;width:{2 * r:.1f}px;height:{2 * r:.1f}px;'
                    f'border-radius:50%;background:radial-gradient(circle at 50% 28%,{_shade(p["bg"], 0.2)},{p["bg"]} 72%);'
                    + (f"border:{rw:.1f}px solid {ring};" if ring and rw else "")
                    + f'box-shadow:0 14px 34px rgba(0,0,0,.32),inset 0 1.5px 0 rgba(255,255,255,.3)"></div>')
        spr = D.icon_sprite(p["name"], int(size), p.get("color", th["text"]))
        uri = _png_uri(spr)
        h, w = spr.shape[:2]
        out += (f'<img class="ic" src="{uri}" style="position:absolute;left:{-w / 2:.1f}px;top:{-h / 2:.1f}px;width:{w}px;height:{h}px;'
                f'filter:drop-shadow(0 6px 14px rgba(0,0,0,.28))">')
        if p.get("label"):
            off = (size * 0.75 if p.get("tile") == "glass" else _num(p.get("bg_r"), size)) + 40
            q = {"text": p["label"], "font": "bold", "size": p.get("label_size", 34), "color": p.get("label_color", th["text"]),
                 "shadow": 0.3, "anchor": "center", "align": "center"}
            if p.get("label_stroke"):
                q.update(stroke=p["label_stroke"], stroke_color=p.get("label_stroke_color", "#0E141B"))
            lab, _, _ = self._text_block(q, f"{pid}l")
            out += f'<div style="position:absolute;left:0;top:{off:.1f}px">{lab}</div>'
        return out, 0.0, 0.0

    def e_counter(self, o, p, pid):
        from .render import _fmt_num
        dec, grp = int(p.get("decimals", 0)), p.get("group", True)
        evs = [e for e in self.tl.events.get(o["id"], []) if e["action"] in ("count", "animate") and "value" in (e.get("to") or {})]
        v0 = _num(p.get("value"))
        vend = max([_num((e.get("to") or {}).get("value"), v0) for e in evs] + [v0], key=abs)
        fmt = lambda v: p.get("prefix", "") + _fmt_num(v, dec, grp) + p.get("suffix", "")
        q = {**p, "text": fmt(vend)}
        body, ox, oy = self._text_block(q, pid, single=True)            # khung đo theo số cuối (không nhảy bố cục khi đếm)
        cur = v0
        for e in evs:
            to = _num(e["to"]["value"], cur)
            a, b = self.t(e["start_s"]), self.t(e.get("end_s", e["start_s"] + 0.9))
            self.js.append(f"(function(){{const o={{v:{cur}}};const el=document.querySelector('#{pid}t');"
                           f"tl.to(o,{{v:{to},duration:{max(b - a, 0.05):.3f},ease:'{EASE.get(e.get('ease'), 'power2.out') if e.get('ease') else 'power3.out'}',"
                           f"onUpdate:()=>{{el.textContent={json.dumps(p.get('prefix', ''))}+fmt(o.v,{dec},{str(bool(grp)).lower()})+{json.dumps(p.get('suffix', ''))};}}}},{a});}})();")
            cur = to
        self.js.append(f"document.querySelector('#{pid}t').textContent={json.dumps(fmt(v0))};")
        return body, ox, oy

    def e_line(self, o, p, pid):
        th = self.tl.theme
        pts = [tuple(map(float, r)) for r in (p.get("points") or [p["from"], p["to"]])]
        x0 = y0 = 0.0                                     # đường dùng toạ độ màn hình tuyệt đối → pivot đặt ở 0
        if len(pts) == 2 and _num(p.get("bend")):
            (ax, ay), (bx, by) = pts
            L = math.hypot(bx - ax, by - ay) or 1
            ux, uy = (bx - ax) / L, (by - ay) / L
            bend = _num(p.get("bend"))
            mx, my = (ax + bx) / 2 - uy * bend, (ay + by) / 2 + ux * bend
            d = f"M{ax:.1f},{ay:.1f} Q{mx:.1f},{my:.1f} {bx:.1f},{by:.1f}"
        else:
            d = "M" + " L".join(f"{a:.1f},{b:.1f}" for a, b in pts)
        w = max(_num(p.get("width"), 4) * _num(p.get("scale"), 1), 1)
        col = p.get("color", th["muted"])
        dash = f'stroke-dasharray="{_num(p["dash"]):.0f} {_num(p.get("gap", p["dash"])):.0f}"' if p.get("dash") else ""
        mk = ""
        if p.get("arrow"):
            mk = f'<defs><marker id="{pid}m" markerWidth="5" markerHeight="5" refX="2.6" refY="2.5" orient="auto"><path d="M0,0 L5,2.5 L0,5 z" fill="{col}"/></marker></defs>'
        svg = (f'<svg style="position:absolute;left:{-x0:.1f}px;top:{-y0:.1f}px;overflow:visible" width="{self.tl.W}" height="{self.tl.H}">{mk}'
               f'<path id="{pid}p" d="{d}" fill="none" stroke="{col}" stroke-width="{w:.1f}" stroke-linecap="round" stroke-linejoin="round" '
               f'{dash} {"marker-end=" + chr(34) + "url(#" + pid + "m)" + chr(34) if mk else ""} '
               f'style="filter:drop-shadow(0 0 {w * 1.5:.0f}px {col}66)"/></svg>')
        draws = [e for e in self.tl.events.get(o["id"], []) if e["action"] in ("draw", "animate") and
                 (e["action"] == "draw" or "progress" in (e.get("to") or {}))]
        prog0 = _num(o.get("progress"), 0.0 if draws else 1.0)
        if draws or prog0 < 1:
            js = (f"(function(){{const pa=document.querySelector('#{pid}p');const L=pa.getTotalLength();"
                  + ("pa.style.strokeDasharray=L+' '+L;" if not p.get("dash") else "")
                  + f"const o={{k:{prog0}}};const up=()=>{{" + ("pa.style.strokeDashoffset=L*(1-o.k);" if not p.get("dash") else
                                                              "pa.style.clipPath='none';pa.style.opacity=o.k>0?1:0;") + "};up();")
            for e in draws:
                to = _num((e.get("to") or {}).get("progress"), 1.0)
                a, b = self.t(e["start_s"]), self.t(e.get("end_s", e["start_s"] + 0.6))
                js += f"tl.to(o,{{k:{to},duration:{max(b - a, 0.05):.3f},ease:'power2.inOut',onUpdate:up}},{a});"
            self.js.append(js + "})();")
        return svg, 0.0, 0.0

    def e_text(self, o, p, pid):
        return self._text_block(p, pid, events=self.tl.events.get(o["id"], []))

    def _text_block(self, p, pid, single=False, events=()):
        """khối chữ: ngắt dòng + toạ độ từng chữ đo bằng đúng font bộ vẽ cũ → mỗi chữ một span đặt tuyệt đối."""
        from . import draw as D, vtext as VT
        th = self.tl.theme
        size = _num(p.get("size"), 64)
        role = p.get("font", "display")
        txt = str(p["text"])
        if p.get("upper"):
            txt = txt.upper()
        hl = p.get("highlight") or {}
        keep = tuple(p.get("keep", [])) + ((hl["match"],) if hl.get("match") else ())
        lines = [txt] if single else VT.break_lines(txt, role, int(size), _num(p.get("max_w")), keep, bool(p.get("allow_orphan", False)))
        rs = int(round(size))
        words, bw, bh = D.text_layout("\n".join(lines), role, rs, 0.0, p.get("align", "center"), _num(p.get("line_h"), 1.15),
                                      _num(p.get("spacing")))
        f = D.font(role, rs)
        asc, desc = f.getmetrics()
        anchor = p.get("anchor", "center")
        ax = {"left": 0, "right": bw}.get(anchor.split("-")[-1] if "-" in anchor else anchor, bw / 2)
        ay = 0 if anchor.startswith("top") else bh / 2
        hl_idx = set(hl.get("words", []))
        if hl.get("match"):
            keys = [w.lower() for w in hl["match"].split()]
            ws = [w[0].lower().strip(".,!?:;“”\"") for w in words]
            for i in range(len(ws) - len(keys) + 1):
                if ws[i:i + len(keys)] == keys:
                    hl_idx.update(range(i, i + len(keys)))
        base = p.get("color", th["text"])
        hcol = hl.get("color", th["accent"])
        fam, wt = _family(role)
        sh = _num(p.get("shadow"), 0.25)
        stroke = int(_num(p.get("stroke")))
        sc_ = p.get("stroke_color", "#000000")
        ts = []
        if sh > 0:
            ts.append(f"0 {3 + 6 * sh:.0f}px {10 + 26 * sh:.0f}px rgba(0,0,0,{0.25 + 0.45 * sh:.2f})")
        if sh >= 0.6:
            ts.append(f"0 0 {2 + 4 * sh:.0f}px rgba(0,0,0,{0.35 + 0.3 * sh:.2f})")
        common = (f"position:absolute;white-space:pre;font-family:{fam};font-weight:{wt};font-size:{rs}px;line-height:{asc + desc}px;"
                  f"height:{asc + desc}px;letter-spacing:{_num(p.get('spacing')):.2f}px;")
        if stroke:
            common += f"-webkit-text-stroke:{2 * stroke}px {sc_};paint-order:stroke fill;"
        if ts:
            common += f"text-shadow:{','.join(ts)};"
        spans = []
        for i, (w, wx, wy, ww) in enumerate(words):
            col = base
            extra = ""
            if i in hl_idx:
                col = hcol if hl.get("t") is None else base
                if not stroke and hl.get("t") is None and _lum(hcol) > 0.25:      # cụm nhấn: đổ màu dọc sáng → đậm (không đổ ngang)
                    mo = lambda k: f"{rs * .32 + k * (asc + desc):.0f}px"      # mốc màu theo thân chữ, không theo hộp đã nới
                    extra = (f"background:linear-gradient(180deg,{_shade(hcol, 0.35)} {mo(.1)},{hcol} {mo(.55)},{_shade(hcol, -0.12)} {mo(1)});"
                             f"-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;"
                             f"box-sizing:content-box;padding:{rs * .32:.0f}px 0;margin-top:-{rs * .32:.0f}px;"      # hộp tô màu trùm hết dấu
                             f"filter:drop-shadow(0 4px 14px rgba(0,0,0,.35));text-shadow:none;")
                if hl.get("font"):
                    hf_, hw_ = _family(hl["font"])
                    extra += f"font-family:{hf_};font-weight:{hw_};"
            spans.append(f'<span class="w" data-i="{i}" style="{common}left:{wx - ax:.1f}px;top:{wy - ay:.1f}px;color:{col};{extra}">'
                         f'{_e(w)}</span>')
        if single:
            spans = [f'<span id="{pid}t" style="{common}left:{-ax:.1f}px;top:{-ay:.1f}px;width:{bw:.1f}px;text-align:{p.get("align", "center")};'
                     f'color:{base}">{_e(txt)}</span>']
        mk = p.get("marker")
        if mk and not single:                                # dải nhấn chạy dưới / sau cụm chữ, trái → phải
            mkeys = [w.lower() for w in mk.get("match", "").split()]
            ws = [w[0].lower().strip(".,!?:;“”\"") for w in words]
            hit = [i for i in range(len(ws) - len(mkeys) + 1) if ws[i:i + len(mkeys)] == mkeys]
            if hit:
                i0 = hit[0]; i1 = i0 + len(mkeys) - 1
                x0 = words[i0][1]; x1 = words[i1][1] + words[i1][3]
                under = mk.get("mode", "under") == "under"
                yb = words[i0][2] + rs * (0.98 if under else 0.62)
                hh = rs * (0.16 if under else 0.78)
                mc = mk.get("color", th["accent"])
                spans.insert(0, f'<div id="{pid}k" style="position:absolute;left:{x0 - rs * 0.1 - ax:.1f}px;top:{yb - ay - hh / 2:.1f}px;'
                                f'width:{x1 - x0 + rs * 0.2:.1f}px;height:{hh:.1f}px;border-radius:{hh / 3:.1f}px;transform-origin:0 50%;'
                                f'background:linear-gradient(180deg,{_shade(mc, 0.2)},{mc});opacity:{_num(mk.get("opacity"), 0.9)}"></div>')
                self.js.append(f"tl.fromTo('#{pid}k',{{scaleX:0}},{{scaleX:1,duration:{_num(mk.get('dur'), 0.45):.3f},ease:'power3.out',immediateRender:false}},"
                               f"{self.t(_num(mk.get('t')))});")
        # chữ vào theo lời (từng từ) / phụ đề tô chữ đang đọc / cụm nhấn đổi màu đúng lúc
        times = list(p.get("word_times") or [])
        if times and not single:
            while len(times) < len(words):
                times.append((times[-1] if times else 0) + 0.12)
            style = p.get("word_style", "up")
            wd = _num(p.get("word_dur"), 0.26)
            fr = {"mask": "{y:%s,clipPath:'inset(-35%% 0 100%% 0)'}" % (rs * 0.9), "fade": "{opacity:0,y:%s}" % (rs * 0.12),
                  "scale": "{opacity:0,scale:.82}"}.get(style, "{opacity:0,y:%s,filter:'blur(8px)'}" % (rs * 0.4))
            to = {"mask": "{y:0,clipPath:'inset(-35% 0 -35% 0)'", "fade": "{opacity:1,y:0", "scale": "{opacity:1,scale:1"}.get(
                style, "{opacity:1,y:0,filter:'blur(0px)'")
            self.js.append(f"tl.set('#{pid} .w',{{opacity:0}},0);")
            for i, tt in enumerate(times[:len(words)]):
                self.js.append(f"tl.fromTo('#{pid} .w[data-i=\"{i}\"]',{fr},{to},duration:{wd:.3f},ease:'expo.out',immediateRender:false}},{self.t(tt)});")
        act = p.get("active_times")
        if act and not single:
            ac = p.get("active_color", th["accent"])
            for i, tt in enumerate(act[:len(words)]):
                nxt = act[i + 1] if i + 1 < len(act) else None
                sel = f"#{pid} .w[data-i=\"{i}\"]"
                self.js.append(f"tl.set('{sel}',{{color:'{ac}'}},{self.t(tt)});")
                self.js.append(f"tl.fromTo('{sel}',{{scale:1.08}},{{scale:1,duration:.22,ease:'power2.out',immediateRender:false}},{self.t(tt)});")
                if nxt is not None:
                    back = hcol if i in hl_idx and hl.get("t") is None else base
                    self.js.append(f"tl.set('{sel}',{{color:'{back}'}},{self.t(nxt)});")
        if hl.get("t") is not None and hl_idx and not single:
            for i in sorted(hl_idx):
                sel = f"#{pid} .w[data-i=\"{i}\"]"
                tt = self.t(_num(hl["t"]))
                self.js.append(f"tl.to('{sel}',{{color:'{hcol}',duration:{_num(hl.get('dur'), 0.35):.3f},ease:'power2.inOut'}},{tt});")
                if hl.get("punch"):
                    self.js.append(f"tl.fromTo('{sel}',{{scale:1}},{{scale:1.12,duration:.17,yoyo:true,repeat:1,ease:'sine.inOut',immediateRender:false}},{tt});")
        return "".join(spans), 0.0, 0.0

    # ----- chuyển động -----
    def anim(self, oid, o, base, pid):
        sel = f"#{pid}"
        v0, v1 = o["_vis"]
        # lớp vào hình đúng giây 0 của clip: lệnh ẩn / hiện / hiệu ứng vào trùng một thời điểm → GSAP giữ trạng thái ẩn, lớp mất hẳn
        # (dòng "Nguồn: <báo>" từng không bao giờ hiện) → dời 1/100 giây
        at0 = 0.01 if self.t(v0) <= 0 and any(e["action"] == "reveal" and self.t(e["start_s"]) <= 0 for e in self.tl.events.get(oid, [])) else 0.0
        if o.get("parent") not in self.ids or self.tl.events.get(oid):
            self.js.append(f"tl.set('{sel}',{{autoAlpha:0}},0);tl.set('{sel}',{{autoAlpha:{_num(base.get('opacity'), 1)}}},{max(self.t(v0), at0)});")
            if v1 < self.t1 - 1e-3:
                self.js.append(f"tl.set('{sel}',{{autoAlpha:0}},{self.t(v1)});")
        bx, by = _num(base.get("x")), _num(base.get("y"))
        bsc, brot = _num(base.get("scale"), 1), _num(base.get("rot"))
        for e in self.tl.events.get(oid, []):
            a = self.t(e["start_s"])
            d = max(self.t(e.get("end_s", e["start_s"] + 0.4)) - a, 0.01)
            act = e["action"]
            if act == "reveal":
                a = max(a, at0)
            st = e.get("style")
            if st in ("pop", "scale") and str(self.tl.theme.get("look", "")).startswith("toi_gian"):
                st = "blur"                                           # tối giản: nhoè → nét, không nảy bật
            if act == "reveal":
                if o["type"] == "line" and st in (None, "draw"):
                    continue                                          # đường: tự vẽ (progress)
                self.js.append(_enter(sel, st or "up", d, a, _num(e.get("dist"), 60), bsc, _num(base.get("opacity"), 1),
                                      o["type"] == "text" and p_has_words(o)))
            elif act == "hide":
                self.js.append(_leave(sel, st or "fade", d, a, _num(e.get("dist"), 60), bsc))
            elif act == "pulse":
                self.js.append(f"tl.to('{sel}',{{scale:{bsc * 1.08:.4f},duration:{d / 2:.3f},yoyo:true,repeat:1,ease:'sine.inOut'}},{a});")
            elif act == "animate":
                to = e.get("to") or {}
                kv = []
                if "x" in to:
                    kv.append(f"x:{_num(to['x']) - bx:.1f}")
                if "y" in to:
                    kv.append(f"y:{_num(to['y']) - by:.1f}")
                if "scale" in to:
                    kv.append(f"scale:{_num(to['scale']):.4f}")
                if "rot" in to:
                    kv.append(f"rotation:{_num(to['rot']):.2f}")
                if "opacity" in to:
                    kv.append(f"opacity:{_num(to['opacity']):.3f}")
                if kv:
                    self.js.append(f"tl.to('{sel}',{{{','.join(kv)},duration:{d:.3f},ease:'{EASE.get(e.get('ease'), 'power2.inOut')}'}},{a});")
                for k in ("color", "fill"):
                    if k in to:
                        tgt = f"{sel} .w" if k == "color" else f"{sel} > .sk"
                        prop = "color" if k == "color" else "background"
                        self.js.append(f"tl.set('{tgt}',{{{prop}:'{to[k]}'}},{a + d / 2:.3f});")
        idle = o.get("idle", self.tl.theme.get("idle", False))
        rev = [e for e in self.tl.events.get(oid, []) if e["action"] == "reveal"]
        if idle and rev and o["type"] in ("icon", "rect", "circle", "counter") and not o.get("parent"):
            amp = float(idle) if not isinstance(idle, bool) else 1.0
            t_in = self.t(rev[0].get("end_s", rev[0]["start_s"] + 0.4))
            dur = max(self.t(v1) - t_in, 0.1)
            ph = (sum(map(ord, oid)) % 97) / 97.0
            self.js.append(f"tl.to('{sel} > *',{{y:{-5 * amp:.1f},duration:1.7,yoyo:true,repeat:{max(int(dur / 1.7), 1)},ease:'sine.inOut',"
                           f"delay:{ph * 0.6:.2f}}},{t_in});")


def p_has_words(o) -> bool:
    return bool(o.get("word_times"))


def _enter(sel, st, d, a, dist, bsc, op, words) -> str:
    """vào cảnh — hiện đại: nhoè → nét, expo / back, mặt nạ; giữ đúng hướng / kiểu đã chọn trong timeline."""
    fo = f"opacity:0" if not words else "opacity:1"        # chữ hiện từng từ: khối hiện sẵn, từng chữ tự vào
    m = {
        "up": (f"{{{fo},y:{dist:.0f},filter:'blur(10px)'}}", f"{{opacity:{op},y:0,filter:'blur(0px)',duration:{d:.3f},ease:'expo.out'}}"),
        "down": (f"{{{fo},y:{-dist:.0f},filter:'blur(10px)'}}", f"{{opacity:{op},y:0,filter:'blur(0px)',duration:{d:.3f},ease:'expo.out'}}"),
        "left": (f"{{{fo},x:{2 * dist:.0f},filter:'blur(10px)'}}", f"{{opacity:{op},x:0,filter:'blur(0px)',duration:{d:.3f},ease:'expo.out'}}"),
        "right": (f"{{{fo},x:{-2 * dist:.0f},filter:'blur(10px)'}}", f"{{opacity:{op},x:0,filter:'blur(0px)',duration:{d:.3f},ease:'expo.out'}}"),
        "pop": (f"{{{fo},scale:{bsc * 0.4:.3f},filter:'blur(6px)'}}", f"{{opacity:{op},scale:{bsc:.4f},filter:'blur(0px)',duration:{max(d, 0.32):.3f},ease:'back.out(1.8)'}}"),
        "scale": (f"{{{fo},scale:{bsc * 0.6:.3f}}}", f"{{opacity:{op},scale:{bsc:.4f},duration:{d:.3f},ease:'expo.out'}}"),
        "blur": (f"{{{fo},scale:{bsc * 1.06:.3f},filter:'blur(24px)'}}", f"{{opacity:{op},scale:{bsc:.4f},filter:'blur(0px)',duration:{d:.3f},ease:'power3.out'}}"),
        "fade": (f"{{{fo}}}", f"{{opacity:{op},duration:{d:.3f},ease:'power2.out'}}"),
        "mask_left": ("{clipPath:'inset(-20% 100% -20% -20%)'}", f"{{clipPath:'inset(-20% -20% -20% -20%)',duration:{d:.3f},ease:'expo.inOut'}}"),
        "mask_up": ("{clipPath:'inset(100% -20% -20% -20%)'}", f"{{clipPath:'inset(-20% -20% -20% -20%)',duration:{d:.3f},ease:'expo.out'}}"),
        "draw": (f"{{{fo}}}", f"{{opacity:{op},duration:{d:.3f}}}"),
    }
    fr, to = m.get(st, m["up"])
    tgt = f"{sel} > *" if st.startswith("mask") else sel      # mặt nạ cắt theo khung phần tử (trục 0×0 sẽ cắt mất hết)
    return f"tl.fromTo('{tgt}',{fr},{to[:-1]},immediateRender:false}},{a});"


def _leave(sel, st, d, a, dist, bsc) -> str:
    m = {"up": f"y:{dist:.0f},filter:'blur(8px)'", "down": f"y:{-dist:.0f},filter:'blur(8px)'",
         "left": f"x:{2 * dist:.0f},filter:'blur(8px)'", "right": f"x:{-2 * dist:.0f},filter:'blur(8px)'",
         "pop": f"scale:{bsc * 0.6:.3f},filter:'blur(4px)'", "scale": f"scale:{bsc * 0.85:.3f}", "blur": "filter:'blur(18px)'"}
    return f"tl.to('{sel}',{{opacity:0,{m.get(st, chr(102) + 'ilter:' + chr(39) + 'blur(6px)' + chr(39))},duration:{d:.3f},ease:'power2.in'}},{a});"


def _family(role: str) -> tuple[str, int]:
    from . import draw as D
    from .. import fonts as FT
    from ..hyper.compose import ROLE
    fam, wt = ROLE.get(role) or {"sub": ("Montserrat", 700)}.get(role, ("Montserrat", 800))
    css = f"'{fam}'"
    if role in D.DISPLAY_ROLES and FT.display() and FT.current() not in FT.SCRIPT:
        css = f"'CCut Display',{css}"
    extra = "".join(f",'{x}'" for x in FT.css()[0]) if FT.current() in FT.SCRIPT else ""
    return css + extra + ",sans-serif", wt


def _png_uri(spr: np.ndarray) -> str:
    """sprite premultiplied RGBA float (bộ vẽ cũ) → data URI PNG."""
    from PIL import Image
    a = np.clip(spr[..., 3:4], 0, 1)
    rgb = np.where(a > 1e-4, spr[..., :3] / np.maximum(a, 1e-4), 0)
    im = np.concatenate([np.clip(rgb, 0, 1), a], -1)
    buf = io.BytesIO()
    Image.fromarray((im * 255).astype(np.uint8), "RGBA").save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


CSS = ("/* bk " + VERSION + " */.pv{position:absolute;width:0;height:0;will-change:transform,opacity,filter}"
       ".pv>.w,.pv span{font-synthesis:none;-webkit-font-smoothing:antialiased}")

JS_FMT = ("function fmt(v,d,g){const s=Math.abs(v).toFixed(d);let [i,f]=s.split('.');"
          "if(g)i=i.replace(/\\B(?=(\\d{3})+(?!\\d))/g,'.');return (v<0?'-':'')+i+(f?','+f:'');}")


def bake(tl) -> int:
    """thay các lớp màn hình nướng được bằng object "hf". Nhóm nằm TRÊN CÙNG (không có lớp nào khác vẽ đè lên trong lúc hiện)
    gộp chung MỘT clip cho cả video (một lần mở Chrome); nhóm bị lớp khác đè (vd chữ dưới ảnh) → clip riêng đúng thứ tự lớp."""
    if getattr(tl, "_baked", False):
        return 0
    tl._baked = True
    pos = {oid: i for i, oid in enumerate(tl.order)}
    built = []
    for ids in groups(tl):
        v0 = max(min(tl.objs[i]["_vis"][0] for i in ids), 0.0)
        v1 = min(max(tl.objs[i]["_vis"][1] for i in ids), tl.duration)
        if v1 - v0 < 1 / tl.fps:
            continue
        sc = _Scene(tl, ids, v0, v1, tag=TAG)            # tên tạm — đặt lại theo thứ tự TRONG clip ở layer()
        body = sc.build()
        built.append(dict(ids=ids, v0=v0, v1=v1, hi=max(pos[i] for i in ids), lo=min(pos[i] for i in ids),
                          html=f'<div class="bkroot" style="position:absolute;inset:0">{body}</div>', js=JS_FMT + "".join(sc.js)))
    members = {i for g in built for i in g["ids"]}
    above = [(pos[oid], o) for oid, o in tl.objs.items() if o.get("space") == "screen" and oid not in members]
    top_until = []                                   # nhóm trên cùng: không lớp lạ / nhóm riêng nào vẽ đè trong lúc hiện
    for g in sorted(built, key=lambda g: -g["hi"]):
        blk = [o for i, o in above if i > g["hi"] and o["_vis"][0] < g["v1"] and g["v0"] < o["_vis"][1]]
        blk += [h for h in top_until if h["v0"] < g["v1"] and g["v0"] < h["v1"]]
        g["top"] = not blk
        if not g["top"]:
            top_until.append(g)

    def layer(g, start, k=0, dur=None):
        # tên phần tử chỉ theo thứ tự trong CHÍNH clip này (không theo số thứ tự cảnh / object của cả video): tách, thêm, bớt cảnh
        # khác → clip không đổi giữ nguyên mã băm, dùng lại bản đã dựng (trước đây đổi số là dựng lại cả thanh tin 60 s)
        g = dict(g, html=g["html"].replace(f"b{TAG}_", f"b{k}_"), js=g["js"].replace(f"b{TAG}_", f"b{k}_"))
        return {"id": f"bk{k}", "type": "html", "start": round(start, 3), "duration": round(dur or g["v1"] - g["v0"], 3), "x": 0, "y": 0,
                "anchor": "top-left", "w": tl.W, "h": tl.H, "html": g["html"], "css": CSS,
                "js": "const _P=tl;{const tl=gsap.timeline();" + g["js"] + "_P.add(tl,S);}", "z": 1}

    def still_from(g):
        """phần sau đứng yên (vd dòng "Nguồn: …" suốt 60 s) → độ dài cần chụp, sau đó giữ khung cuối; None = chụp đủ."""
        cut = round(_settle(tl, g["ids"], g["v0"], g["v1"]) - g["v0"], 3)
        return cut if g["v1"] - g["v0"] - cut > 1.5 else None

    n = 0
    chunks, cur = [], []                             # nhóm trên cùng gộp theo đoạn ≤ CHUNK giây: ảnh tĩnh chỉ dựng đoạn cần, xuất thì song song
    for g in sorted((g for g in built if g["top"]), key=lambda g: g["v0"]):
        if cur and max(x["v1"] for x in cur + [g]) - cur[0]["v0"] > CHUNK:
            chunks.append(cur); cur = []
        cur.append(g)
    if cur:
        chunks.append(cur)
    for k, tops in enumerate(chunks):
        M0, M1 = min(g["v0"] for g in tops), max(g["v1"] for g in tops)
        gid = f"_bk_top{k}"
        cut = still_from(tops[0]) if len(tops) == 1 else None
        tl.objs[gid] = {"id": gid, "type": "hf", "kind": "baked", "space": "screen", "_layer": 1e9 + k, "_nocheck": True,
                        "spec": {"layers": [layer(g, g["v0"] - M0, j, cut) for j, g in enumerate(tops)]},
                        "_vis": (M0, M1), "_clip_s": cut, "_scene": "", "_s0": M0, "_s1": M1}
        tl.order.append(gid)
        n += 1
    for g in built:
        for i in g["ids"]:
            tl.objs[i]["_baked"] = True
        if g["top"]:
            continue
        first = g["ids"][0]
        cut = still_from(g)
        gid = f"_bk{n}_{hashlib.md5(first.encode()).hexdigest()[:4]}"
        tl.objs[gid] = {"id": gid, "type": "hf", "kind": "baked", "space": "screen", "_layer": tl.objs[first]["_layer"], "_nocheck": True,
                        "spec": {"layers": [layer(g, 0, dur=cut)]}, "_vis": (g["v0"], g["v1"]), "_clip_s": cut,
                        "_scene": tl.objs[first]["_scene"], "_s0": g["v0"], "_s1": g["v1"]}
        tl.order.insert(tl.order.index(first), gid)
        n += 1
    return n
