"""Vẽ minh hoạ ISOMETRIC bằng SVG từ các khối hình học (skill isometric).

Hệ toạ độ "ô lưới": x chạy xuống-phải, y chạy xuống-trái, z lên trên. Phép chiếu isometric chuẩn 30°:
    X = (x - y)·cos30,  Y = (x + y)·sin30 - z
Mỗi phần tử (dict) → một nhóm <g> gồm các mặt (path có viền + màu). Thứ tự vẽ = thứ tự trong danh sách (vẽ vật ở SAU trước).
Mặt khối tự đổ bóng 3 sắc: mặt trên sáng nhất, mặt trước-trái vừa, mặt trước-phải tối nhất.

Phần tử (mọi phần tử có thể kèm "at" = lúc hiện: số giây tính từ đầu cảnh, hoặc một từ/cụm từ trong lời đọc; "id" để callout bám):
  room   {w, d, h, t?, floor?, wall?, tiles?: cỡ ô (vd 0.5) | floor_tiles?, walls?: "both"|"left"|"right"}
  box    {x, y, z?, w, d, h, fill?, doors?: n, drawers?: n, open?: true, inset?: {pad, depth, fill}, legs?: true, lines?: false}
  slab   như box (mỏng) — sàn, trần, mặt đá, tấm vật liệu
  wall_rect {wall: "left"|"right", a0, a1, z0, z1, fill?, color?, style?: "frame"|"window"|"door"|"glass"|"fill"}
             (a = toạ độ dọc theo tường: tường trái chạy theo y, tường phải chạy theo x)
  cyl    {x, y, z?, r, h, fill?}      (ống, đồng xu, thùng)  ·  coins {x, y, n, r?}  chồng xu
  poly   {pts: [[x,y,z]…], fill?}    mặt tự do  ·  line {pts: […], color?, dash?: true, w?}   ống / đường / tia
  arrow  {from: [x,y,z], to: [x,y,z], color?}   ·   drops {x, y, z, n?}  giọt nước   ·   glow {x, y, z?, r}  vệt sáng đèn
  mark   {x, y, z, kind: "x"|"warn"|"check"|"dot", color?}   dấu tròn báo lỗi / đúng
  rain   {x0, x1, y, z, n?}  mưa xiên  ·  stain {x, y, z, r, color?}  vết ố / thấm trên mặt phẳng ngang
"""
from __future__ import annotations

import math

C30, S30 = math.cos(math.pi / 6), 0.5
INK = "#2E241D"

PALETTE = {
    "paper": "#F4EEE2", "white": "#FBF8F2", "wood": "#C9A47A", "wood_light": "#DCC3A0", "wood_dark": "#8C6A46",
    "stone": "#D3CCC0", "concrete": "#BFB8AD", "marble": "#E8E3DA", "tile": "#F7F4EE", "water": "#A9CBDD", "glass": "#D9E7EC",
    "dark": "#3A2F27", "accent": "#C8552F", "gold": "#A97C45", "metal": "#BDBDB8", "green": "#9DB08A", "sand": "#E6D6B8",
    "floor": "#EDE3CF", "wall": "#F6F0E4", "shadow": "#D9CDB7", "sky": "#CFE0E8", "red": "#C8452F", "blue": "#6F9CB8",
}


def col(c: str | None, default: str = "paper") -> str:
    c = c or default
    return PALETTE.get(c, c)


def _rgb(h):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(x * 2 for x in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def shade(c: str, k: float) -> str:
    """k > 0 sáng hơn, k < 0 tối hơn."""
    if not c.startswith("#"):
        return c
    r, g, b = _rgb(c)
    if k >= 0:
        r, g, b = (int(v + (255 - v) * k) for v in (r, g, b))
    else:
        r, g, b = (int(v * (1 + k)) for v in (r, g, b))
    return f"#{r:02X}{g:02X}{b:02X}"


def P(x, y, z=0.0):
    return ((x - y) * C30, (x + y) * S30 - z)


class Art:
    """gom các nhóm SVG; toạ độ màn hình thô → fit() đổi thành px trong khung minh hoạ."""

    def __init__(self):
        self.groups: list[dict] = []        # {"items": [(kind, pts|data, style)], "at": …, "id": …}
        self.anchors: dict[str, tuple] = {}  # id → điểm 3D (callout bám)

    # ---------- đơn vị vẽ ----------
    def _g(self, e):
        g = {"items": [], "at": e.get("at"), "id": e.get("id"), "dur": e.get("dur")}
        self.groups.append(g)
        return g

    @staticmethod
    def face(g, pts3, fill, stroke=INK, w=1.0, op=1.0, dash=False):
        g["items"].append(("poly", [P(*p) for p in pts3], {"fill": fill, "stroke": stroke, "w": w, "op": op, "dash": dash}))

    @staticmethod
    def seg(g, pts3, stroke=INK, w=1.0, dash=False, fill="none"):
        g["items"].append(("line", [P(*p) for p in pts3], {"fill": fill, "stroke": stroke, "w": w, "dash": dash}))

    # ---------- phần tử ----------
    def box(self, e, g=None):
        g = g or self._g(e)
        x, y, z = float(e.get("x", 0)), float(e.get("y", 0)), float(e.get("z", 0))
        w, d, h = float(e.get("w", 1)), float(e.get("d", 1)), float(e.get("h", 1))
        c = col(e.get("fill"), "wood")
        top, left, right = shade(c, 0.28), c, shade(c, -0.16)
        if e.get("legs"):
            lh = min(0.25, h * 0.3)
            for (lx, ly) in ((x + 0.08, y + d - 0.08), (x + w - 0.08, y + d - 0.08), (x + w - 0.08, y + 0.08)):
                self.seg(g, [(lx, ly, z), (lx, ly, z + lh)], w=1.6)
            z, h = z + lh, h - lh
        if e.get("open"):          # khối mở nắp: thấy 2 vách trong phía sau + đáy
            self.face(g, [(x, y, z), (x + w, y, z), (x + w, y, z + h), (x, y, z + h)], shade(c, -0.05))
            self.face(g, [(x, y, z), (x, y + d, z), (x, y + d, z + h), (x, y, z + h)], shade(c, -0.1))
            self.face(g, [(x, y, z), (x + w, y, z), (x + w, y + d, z), (x, y + d, z)], shade(c, 0.1))
        self.face(g, [(x, y + d, z), (x + w, y + d, z), (x + w, y + d, z + h), (x, y + d, z + h)], left)
        self.face(g, [(x + w, y, z), (x + w, y + d, z), (x + w, y + d, z + h), (x + w, y, z + h)], right)
        if not e.get("open"):
            self.face(g, [(x, y, z + h), (x + w, y, z + h), (x + w, y + d, z + h), (x, y + d, z + h)], top)
        n = int(e.get("doors") or 0)
        if n > 1:                   # cánh tủ chia dọc ở mặt trước-trái (+ tay nắm)
            for i in range(1, n):
                xx = x + w * i / n
                self.seg(g, [(xx, y + d, z + 0.04), (xx, y + d, z + h - 0.04)], w=1.2)
            for i in range(n):
                xx = x + w * (i + (0.82 if i % 2 == 0 else 0.18)) / n
                self.seg(g, [(xx, y + d, z + h * 0.45), (xx, y + d, z + h * 0.58)], w=2.2)
        m = int(e.get("drawers") or 0)
        if m > 1:
            for i in range(1, m):
                zz = z + h * i / m
                self.seg(g, [(x + 0.04, y + d, zz), (x + w - 0.04, y + d, zz)], w=1.2)
        ins = e.get("inset")
        if ins:                     # lòng chậu / bồn / hốc: miệng + vách trong + đáy
            p = float(ins.get("pad", 0.15)); dp = float(ins.get("depth", min(0.3, h * 0.6)))
            zt = z + h
            x0, x1, y0, y1 = x + p, x + w - p, y + p, y + d - p
            self.face(g, [(x0, y0, zt), (x1, y0, zt), (x1, y0, zt - dp), (x0, y0, zt - dp)], shade(c, -0.22), w=0.8)
            self.face(g, [(x0, y0, zt), (x0, y1, zt), (x0, y1, zt - dp), (x0, y0, zt - dp)], shade(c, -0.12), w=0.8)
            self.face(g, [(x0, y0, zt - dp), (x1, y0, zt - dp), (x1, y1, zt - dp), (x0, y1, zt - dp)],
                      col(ins.get("fill"), shade(c, -0.05)), w=0.8)
            self.seg(g, [(x0, y0, zt), (x1, y0, zt), (x1, y1, zt), (x0, y1, zt), (x0, y0, zt)], w=1.4)
        if e.get("id"):
            self.anchors[e["id"]] = (x + w / 2, y + d / 2, z + h)

    def slab(self, e):
        self.box({"h": 0.12, **e})

    def room(self, e):
        g = self._g(e)
        w, d, h = float(e.get("w", 4)), float(e.get("d", 4)), float(e.get("h", 2.6))
        t = float(e.get("t", 0.12))
        fl, wl = col(e.get("floor"), "floor"), col(e.get("wall"), "wall")
        walls = e.get("walls", "both")
        self.face(g, [(0, 0, 0), (w, 0, 0), (w, d, 0), (0, d, 0)], fl, w=1.4)
        ft = e.get("floor_tiles")
        if ft:
            s = float(ft)
            for i in range(1, int(w / s)):
                self.seg(g, [(i * s, 0, 0), (i * s, d, 0)], w=0.5, stroke=shade(fl, -0.25))
            for j in range(1, int(d / s)):
                self.seg(g, [(0, j * s, 0), (w, j * s, 0)], w=0.5, stroke=shade(fl, -0.25))
        if walls in ("both", "left"):      # tường trái = mặt phẳng x = 0 (chạy theo y)
            self.face(g, [(0, 0, 0), (0, d, 0), (0, d, h), (0, 0, h)], shade(wl, -0.04), w=1.4)
            self.face(g, [(-t, 0, h), (0, 0, h), (0, d, h), (-t, d, h)], shade(wl, -0.25), w=1.2)
            self.face(g, [(-t, d, 0), (0, d, 0), (0, d, h), (-t, d, h)], shade(wl, -0.3), w=1.2)
        if walls in ("both", "right"):     # tường phải = mặt phẳng y = 0 (chạy theo x)
            self.face(g, [(0, 0, 0), (w, 0, 0), (w, 0, h), (0, 0, h)], wl, w=1.4)
            self.face(g, [(0, -t, h), (w, -t, h), (w, 0, h), (0, 0, h)], shade(wl, -0.25), w=1.2)
            self.face(g, [(w, -t, 0), (w, 0, 0), (w, 0, h), (w, -t, h)], shade(wl, -0.3), w=1.2)
        tl = e.get("tiles")
        if tl:
            s = float(tl)
            st = shade(wl, -0.3)
            if walls in ("both", "left"):
                for j in range(1, int(d / s) + 1):
                    if j * s < d:
                        self.seg(g, [(0, j * s, 0), (0, j * s, h)], w=0.6, stroke=st)
                for k in range(1, int(h / s) + 1):
                    if k * s < h:
                        self.seg(g, [(0, 0, k * s), (0, d, k * s)], w=0.6, stroke=st)
            if walls in ("both", "right"):
                for i in range(1, int(w / s) + 1):
                    if i * s < w:
                        self.seg(g, [(i * s, 0, 0), (i * s, 0, h)], w=0.6, stroke=st)
                for k in range(1, int(h / s) + 1):
                    if k * s < h:
                        self.seg(g, [(0, 0, k * s), (w, 0, k * s)], w=0.6, stroke=st)

    def wall_rect(self, e):
        g = self._g(e)
        wall = e.get("wall", "right")
        a0, a1, z0, z1 = (float(e.get(k, v)) for k, v in (("a0", 0.5), ("a1", 1.5), ("z0", 0.5), ("z1", 1.8)))

        def q(a0, a1, z0, z1, eps=0.0):
            return ([(eps, a0, z0), (eps, a1, z0), (eps, a1, z1), (eps, a0, z1)] if wall == "left"
                    else [(a0, eps, z0), (a1, eps, z0), (a1, eps, z1), (a0, eps, z1)])
        style = e.get("style", "frame")
        c = col(e.get("color"), "gold")
        if style == "frame":       # phào chỉ / ô trang trí: 2 khung lồng nhau
            self.face(g, q(a0, a1, z0, z1), "none", stroke=c, w=2.4)
            k = min(a1 - a0, z1 - z0) * 0.12
            self.face(g, q(a0 + k, a1 - k, z0 + k, z1 - k), "none", stroke=c, w=1.6)
        elif style == "window":
            self.face(g, q(a0, a1, z0, z1), col(e.get("fill"), "sky"), w=1.6)
            am, zm = (a0 + a1) / 2, (z0 + z1) / 2
            self.seg(g, [q(am, am, z0, z1)[0], q(am, am, z0, z1)[3]], w=1.2)
            self.seg(g, [q(a0, a1, zm, zm)[0], q(a0, a1, zm, zm)[1]], w=1.2)
        elif style == "door":
            self.face(g, q(a0, a1, z0, z1), col(e.get("fill"), "wood"), w=1.6)
            hp = q(a1 - 0.12 * (a1 - a0), a1, (z0 + z1) / 2, (z0 + z1) / 2)
            self.seg(g, [hp[0], hp[1]], w=2.4)
        else:                      # fill / glass: mảng màu trên tường (ổ cắm, tranh, kính…)
            self.face(g, q(a0, a1, z0, z1), col(e.get("fill"), "glass" if style == "glass" else "white"), w=1.4)
        if e.get("id"):
            p = q(a0, a1, z0, z1)
            self.anchors[e["id"]] = tuple(sum(v[i] for v in p) / 4 for i in range(3))

    def cyl(self, e, g=None):
        g = g or self._g(e)
        x, y, z, r, h = (float(e.get(k, v)) for k, v in (("x", 0), ("y", 0), ("z", 0), ("r", 0.3), ("h", 0.3)))
        c = col(e.get("fill"), "gold")
        cx, cyb = P(x, y, z)
        _, cyt = P(x, y, z + h)
        rx, ry = r * math.sqrt(2) * C30, r * math.sqrt(2) * S30
        g["items"].append(("cyl", (cx, cyb, cyt, rx, ry), {"fill": shade(c, -0.08), "top": shade(c, 0.25), "stroke": INK, "w": 1.2}))
        if e.get("id"):
            self.anchors[e["id"]] = (x, y, z + h)

    def coins(self, e):
        g = self._g(e)
        n, r = int(e.get("n", 4)), float(e.get("r", 0.32))
        for i in range(n):
            self.cyl({"x": e.get("x", 0), "y": e.get("y", 0), "z": float(e.get("z", 0)) + i * 0.13, "r": r, "h": 0.11,
                      "fill": e.get("fill", "#D8B77A")}, g)
        if e.get("id"):
            self.anchors[e["id"]] = (float(e.get("x", 0)), float(e.get("y", 0)), float(e.get("z", 0)) + n * 0.13)

    def poly(self, e):
        g = self._g(e)
        self.face(g, [tuple(map(float, p)) + ((0.0,) if len(p) == 2 else ()) for p in e["pts"]], col(e.get("fill"), "paper"),
                  stroke=col(e.get("stroke"), INK), op=float(e.get("op", 1)))

    def line(self, e):
        g = self._g(e)
        self.seg(g, [tuple(map(float, p)) + ((0.0,) if len(p) == 2 else ()) for p in e["pts"]], stroke=col(e.get("color"), INK),
                 w=float(e.get("w", 1.6)), dash=bool(e.get("dash")))
        if e.get("id"):
            self.anchors[e["id"]] = tuple(map(float, e["pts"][len(e["pts"]) // 2])) + ((0.0,) if len(e["pts"][0]) == 2 else ())

    def arrow(self, e):
        g = self._g(e)
        a, b = tuple(map(float, e["from"])), tuple(map(float, e["to"]))
        c = col(e.get("color"), "accent")
        self.seg(g, [a, b], stroke=c, w=float(e.get("w", 2.2)), dash=bool(e.get("dash")))
        g["items"].append(("head", (P(*a), P(*b)), {"fill": c}))

    def drops(self, e):
        g = self._g(e)
        n = int(e.get("n", 3))
        for i in range(n):
            g["items"].append(("drop", P(float(e["x"]) + i * 0.18, float(e["y"]) - i * 0.1, float(e.get("z", 0)) - i * 0.2),
                               {"fill": col(e.get("color"), "blue")}))

    def glow(self, e):
        g = self._g(e)
        g["items"].append(("glow", P(float(e["x"]), float(e["y"]), float(e.get("z", 0))), {"r": float(e.get("r", 0.7)),
                                                                                          "fill": col(e.get("color"), "#F6D37E")}))

    def mark(self, e):
        g = self._g(e)
        k = e.get("kind", "x")
        c = col(e.get("color"), {"x": "accent", "warn": "accent", "check": "#5E8C4E", "dot": "accent"}.get(k, "accent"))
        g["items"].append(("mark", P(float(e["x"]), float(e["y"]), float(e.get("z", 0))), {"kind": k, "fill": c}))
        if e.get("id"):
            self.anchors[e["id"]] = (float(e["x"]), float(e["y"]), float(e.get("z", 0)))

    def rain(self, e):
        g = self._g(e)
        n = int(e.get("n", 9))
        x0, x1, y, z = float(e.get("x0", 0)), float(e.get("x1", 3)), float(e.get("y", 0)), float(e.get("z", 3))
        for i in range(n):
            xx = x0 + (x1 - x0) * (i + 0.5) / n
            zz = z + (i % 3) * 0.25
            self.seg(g, [(xx, y + (i % 2) * 0.4, zz + 0.5), (xx + 0.12, y + (i % 2) * 0.4, zz)], stroke="#7E95A3", w=1.1)

    def stain(self, e):
        g = self._g(e)
        x, y, z, r = float(e["x"]), float(e["y"]), float(e.get("z", 0)), float(e.get("r", 0.5))
        pts = [(x + r * math.cos(a) * (1 + 0.25 * math.sin(3 * a)), y + r * math.sin(a) * (1 + 0.2 * math.cos(2 * a)), z)
               for a in [i * math.pi / 9 for i in range(18)]]
        self.face(g, pts, col(e.get("color"), "#C9A86A"), stroke="none", op=0.75)
        if e.get("id"):
            self.anchors[e["id"]] = (x, y, z)

    def add(self, e: dict):
        k = e.get("type") or next((t for t in KINDS if t in e and t != "fill"), None)
        if k not in KINDS:
            raise ValueError(f"không biết phần tử “{k}”: {e}")
        getattr(self, k)(e)

    # ---------- xuất SVG ----------
    def bounds(self, extra=()):
        xs, ys = [], []
        for g in self.groups:
            for kind, pts, st in g["items"]:
                if kind in ("poly", "line"):
                    xs += [p[0] for p in pts]; ys += [p[1] for p in pts]
                elif kind == "cyl":
                    cx, cyb, cyt, rx, ry = pts
                    xs += [cx - rx, cx + rx]; ys += [cyt - ry, cyb + ry]
                elif kind in ("drop", "mark", "glow"):
                    xs.append(pts[0]); ys.append(pts[1])
        for p in extra:
            xs.append(p[0]); ys.append(p[1])
        return (min(xs), min(ys), max(xs), max(ys)) if xs else (0, 0, 1, 1)

    def fit(self, box_w, box_h, max_unit=170.0):
        x0, y0, x1, y1 = self.bounds()
        s = min(box_w / max(x1 - x0, 1e-6), box_h / max(y1 - y0, 1e-6), max_unit)
        ox, oy = box_w / 2 - (x0 + x1) / 2 * s, box_h / 2 - (y0 + y1) / 2 * s
        return s, ox, oy

    def to_px(self, p3, tf):
        s, ox, oy = tf
        X, Y = P(*p3)
        return X * s + ox, Y * s + oy

    def svg_groups(self, tf, base_w=2.6):
        """→ [(group, svg_inner)]: path đã đổi sang px; nét dày theo base_w (px)."""
        s, ox, oy = tf
        T = lambda p: (p[0] * s + ox, p[1] * s + oy)
        out = []
        for g in self.groups:
            parts = []
            for kind, pts, st in g["items"]:
                if kind in ("poly", "line"):
                    q = [T(p) for p in pts]
                    d = "M" + " L".join(f"{a:.1f},{b:.1f}" for a, b in q) + (" Z" if kind == "poly" else "")
                    sw = base_w * st.get("w", 1)
                    dash = f' stroke-dasharray="{sw * 3:.0f} {sw * 2.5:.0f}" data-nodraw="1"' if st.get("dash") else ""
                    fill = st.get("fill", "none")
                    op = st.get("op", 1)
                    stroke = st.get("stroke", INK)
                    parts.append(f'<path class="{"f" if fill != "none" else "l"}" d="{d}" fill="{fill}" fill-opacity="{op}" '
                                 f'stroke="{stroke}" stroke-width="{sw:.2f}"{dash}/>')
                elif kind == "cyl":
                    cx, cyb, cyt, rx, ry = pts
                    cx, cyb = T((cx, cyb)); _, cyt = T((0, cyt)); rx, ry = rx * s, ry * s
                    sw = base_w * st["w"]
                    parts.append(f'<path class="f" d="M{cx - rx:.1f},{cyt:.1f} L{cx - rx:.1f},{cyb:.1f} A{rx:.1f},{ry:.1f} 0 0 0 {cx + rx:.1f},{cyb:.1f} '
                                 f'L{cx + rx:.1f},{cyt:.1f} Z" fill="{st["fill"]}" stroke="{st["stroke"]}" stroke-width="{sw:.2f}"/>')
                    parts.append(f'<path class="f" d="M{cx - rx:.1f},{cyt:.1f} A{rx:.1f},{ry:.1f} 0 1 0 {cx + rx:.1f},{cyt:.1f} '
                                 f'A{rx:.1f},{ry:.1f} 0 1 0 {cx - rx:.1f},{cyt:.1f} Z" fill="{st["top"]}" stroke="{st["stroke"]}" stroke-width="{sw:.2f}"/>')
                elif kind == "head":
                    (a, b) = pts
                    ax, ay = T(a); bx, by = T(b)
                    ang = math.atan2(by - ay, bx - ax); L = 9 * base_w / 2.6 * 2
                    p1 = (bx - L * math.cos(ang - 0.45), by - L * math.sin(ang - 0.45))
                    p2 = (bx - L * math.cos(ang + 0.45), by - L * math.sin(ang + 0.45))
                    parts.append(f'<path class="f pop" d="M{bx:.1f},{by:.1f} L{p1[0]:.1f},{p1[1]:.1f} L{p2[0]:.1f},{p2[1]:.1f} Z" fill="{st["fill"]}" stroke="none"/>')
                elif kind == "drop":
                    x, y = T(pts); r = 7 * base_w / 2.6
                    parts.append(f'<path class="f pop" d="M{x:.1f},{y - 2.2 * r:.1f} C{x + r * 1.1:.1f},{y - r:.1f} {x + r:.1f},{y + r:.1f} {x:.1f},{y + r:.1f} '
                                 f'C{x - r:.1f},{y + r:.1f} {x - r * 1.1:.1f},{y - r:.1f} {x:.1f},{y - 2.2 * r:.1f} Z" fill="{st["fill"]}" stroke="{INK}" stroke-width="1.2"/>')
                elif kind == "glow":
                    x, y = T(pts); rx = st["r"] * s * math.sqrt(2) * C30; ry = st["r"] * s * math.sqrt(2) * S30
                    gid = f"gl{abs(hash((x, y))) % 99999}"
                    parts.append(f'<defs><radialGradient id="{gid}"><stop offset="0" stop-color="{st["fill"]}" stop-opacity=".85"/>'
                                 f'<stop offset="1" stop-color="{st["fill"]}" stop-opacity="0"/></radialGradient></defs>'
                                 f'<ellipse class="pop" cx="{x:.1f}" cy="{y:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="url(#{gid})"/>')
                elif kind == "mark":
                    x, y = T(pts); r = 15 * base_w / 2.6
                    k = st["kind"]
                    sym = {"x": f'<path d="M{x - r * .42:.1f},{y - r * .42:.1f} L{x + r * .42:.1f},{y + r * .42:.1f} M{x + r * .42:.1f},{y - r * .42:.1f} L{x - r * .42:.1f},{y + r * .42:.1f}" stroke="#fff" stroke-width="{r * .22:.1f}" stroke-linecap="round"/>',
                           "check": f'<path d="M{x - r * .45:.1f},{y:.1f} L{x - r * .1:.1f},{y + r * .38:.1f} L{x + r * .5:.1f},{y - r * .38:.1f}" fill="none" stroke="#fff" stroke-width="{r * .22:.1f}" stroke-linecap="round" stroke-linejoin="round"/>',
                           "warn": f'<path d="M{x:.1f},{y - r * .5:.1f} L{x:.1f},{y + r * .12:.1f}" stroke="#fff" stroke-width="{r * .22:.1f}" stroke-linecap="round"/><circle cx="{x:.1f}" cy="{y + r * .45:.1f}" r="{r * .12:.1f}" fill="#fff"/>',
                           "dot": ""}.get(k, "")
                    parts.append(f'<g class="pop" style="transform-origin:{x:.1f}px {y:.1f}px"><circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{st["fill"]}" stroke="{INK}" stroke-width="1.6"/>{sym}</g>')
            out.append((g, "".join(parts)))
        return out


KINDS = ("room", "box", "slab", "wall_rect", "cyl", "coins", "poly", "line", "arrow", "drops", "glow", "mark", "rain", "stain")


def build(elements: list[dict]) -> Art:
    a = Art()
    for e in elements or []:
        a.add(e)
    return a
