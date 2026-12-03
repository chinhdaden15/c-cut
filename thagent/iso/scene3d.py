"""Cảnh isometric trên CANVAS (assets/iso/stage.js + lemo_engine.js): kế hoạch cảnh → dữ liệu SC cho trình vẽ.

Python lo phần "đạo diễn": thời điểm từng chi tiết theo lời đọc, điểm neo (id), khung camera cơ sở (vừa khung),
các khoá camera, ghim nhãn, làm xám, lưới biểu tượng, khung tròn phóng to, kiểu vào / ra cảnh.
Toạ độ thế giới: x xuống-phải, y xuống-trái, z lên trên; phép chiếu X = (x−y)·cos30, Y = (x+y)/2 − z.
"""
from __future__ import annotations

import math

C30 = math.cos(math.pi / 6)
CV_Y, CV_W, CV_H = 460, 1080, 800          # canvas trong trang 1080×1920
SOLIDS = {"box", "slab", "cyl", "cone", "roof", "sphere", "prism", "person", "text3", "coins"}
KINDS = SOLIDS | {"room", "wall_rect", "poly", "line", "arrow", "drops", "rain", "glow", "mark", "stain", "icons", "ring"}
ENTERS = {"rise", "push", "pan", "cut"}


class PlanErr(ValueError):
    pass


def _f(e, k, d=0.0):
    return float(e.get(k, d) if e.get(k) is not None else d)


def anchor(e: dict) -> tuple:
    """điểm neo 3D của phần tử (ghim nhãn, camera, khung tròn bám vào)."""
    t = e["type"]
    if t in ("box", "slab", "roof"):
        return (_f(e, "x") + _f(e, "w", 1) / 2, _f(e, "y") + _f(e, "d", 1) / 2, _f(e, "z") + _f(e, "h", .1))
    if t in ("cyl", "cone", "person"):
        return (_f(e, "x"), _f(e, "y"), _f(e, "z") + _f(e, "h", 1.7 if t == "person" else .3))
    if t == "sphere":
        return (_f(e, "x"), _f(e, "y"), _f(e, "z") + 2 * _f(e, "r", .3))
    if t == "coins":
        return (_f(e, "x"), _f(e, "y"), _f(e, "z") + .07 * int(e.get("n", 5)))
    if t in ("line", "poly", "prism"):
        p = e["pts"][len(e["pts"]) // 2]
        return (float(p[0]), float(p[1]), float(p[2]) if len(p) > 2 else _f(e, "z") + (_f(e, "h") if t == "prism" else 0))
    if t == "arrow":
        return tuple(map(float, e["to"]))
    if t == "room":
        return (_f(e, "w", 4) / 2, _f(e, "d", 4) / 2, 0.0)
    if t == "wall_rect":
        a, z = (_f(e, "a0") + _f(e, "a1")) / 2, (_f(e, "z0") + _f(e, "z1")) / 2
        return (0.0, a, z) if e.get("wall") == "left" else (a, 0.0, z)
    return (_f(e, "x"), _f(e, "y"), _f(e, "z"))


def corners(e: dict) -> list[tuple]:
    """các điểm 3D bao phần tử — để tính khung camera vừa hình."""
    t = e["type"]
    if t == "room":
        w, d, h = _f(e, "w", 4), _f(e, "d", 4), _f(e, "h", 2.6)
        return [(0, 0, 0), (w, 0, 0), (0, d, 0), (w, d, 0), (0, 0, h), (w, 0, h), (0, d, h)]
    if t in ("box", "slab", "roof"):
        x, y, z, w, d, h = (_f(e, k, v) for k, v in (("x", 0), ("y", 0), ("z", 0), ("w", 1), ("d", 1), ("h", .1)))
        return [(x + i * w, y + j * d, z + k * h) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    if t in ("cyl", "cone", "sphere", "coins", "person"):
        x, y, z, r = _f(e, "x"), _f(e, "y"), _f(e, "z"), _f(e, "r", .3 if t != "person" else .3)
        h = {"sphere": 2 * r, "coins": .07 * int(e.get("n", 5)), "person": _f(e, "h", 1.7)}.get(t, _f(e, "h", .3))
        pts = [(x + a * r, y + b * r, z + c * h) for a in (-1, 1) for b in (-1, 1) for c in (0, 1)]
        for p in e.get("path") or []:
            pts += [(float(p[0]), float(p[1]), z + h)]
        return pts
    if t in ("line", "poly"):
        return [(float(p[0]), float(p[1]), float(p[2]) if len(p) > 2 else 0.0) for p in e["pts"]]
    if t == "prism":
        z, h = _f(e, "z"), _f(e, "h", 1)
        return [(float(p[0]), float(p[1]), z + k * h) for p in e["pts"] for k in (0, 1)]
    if t == "arrow":
        return [tuple(map(float, e["from"])), tuple(map(float, e["to"]))]
    if t == "rain":
        return [(_f(e, "x0"), _f(e, "y"), _f(e, "z", 2)), (_f(e, "x1"), _f(e, "y"), _f(e, "z", 2))]
    if t in ("icons", "ring"):
        return []
    return [anchor(e)]


def proj(p):
    x, y, z = p
    return (x - y) * C30, (x + y) * .5 - z


def fit(points: list[tuple], w=CV_W * .8, h=CV_H * .66, kmax=230.0, down=0.07) -> dict:
    """khung camera vừa toàn bộ hình: tâm thế giới (x, y, z=0) + k (px / đơn vị). Hình lệch xuống một chút (chừa chỗ ghim nhãn)."""
    if not points:
        return {"x": 0.0, "y": 0.0, "z": 0.0, "k": 120.0}
    xs, ys = zip(*(proj(p) for p in points))
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    k = min(w / max(x1 - x0, 1e-6), h / max(y1 - y0, 1e-6), kmax)
    Xc, Yc = (x0 + x1) / 2, (y0 + y1) / 2 - down * CV_H / k
    return {"x": Yc + Xc / (2 * C30), "y": Yc - Xc / (2 * C30), "z": 0.0, "k": k}


def scene(sc: dict, at, t_first: float, enter: str, exit_: str, dur: float) -> dict:
    """sc = cảnh trong iso_plan.json; at(v, default) → giây từ đầu cảnh (cụm từ trong lời / số)."""
    els_in = sc.get("art") or []
    els, ids, pts = [], {}, []
    auto = t_first
    for i, e0 in enumerate(els_in):
        e = dict(e0)
        e["type"] = e.get("type") or next((k for k in KINDS if k in e), None)
        if e["type"] not in KINDS:
            raise PlanErr(f"phần tử thứ {i + 1}: không biết loại “{e0.get('type')}” (có: {', '.join(sorted(KINDS))})")
        if e.get("at") is None:
            t0 = auto
            auto += .5 if e["type"] == "room" else .18
            if enter in ("push", "pan"):
                t0 = -1.0                           # vào cảnh bằng camera: hình có sẵn, không dựng lại từ đầu
        else:
            t0 = at(e["at"], auto)
        e["t0"] = round(t0, 3)
        e["dur"] = float(e.get("dur") or (1.2 if e["type"] in ("room", "line") else .7 if e["type"] == "arrow" else .65))
        if e.get("cut_at") is not None:
            e["cut"] = round(at(e["cut_at"], t0 + 1), 3)
        if e["type"] == "person" and e.get("path"):
            e["mt"] = round(at(e.get("move_at"), max(t0, 0) + .6), 3)
            e["md"] = float(e.get("move_dur") or 2.0)
        if e.get("id"):
            ids[e["id"]] = anchor(e)
        pts += corners(e)
        els.append(e)
    base = fit(pts)

    def target(v):
        if isinstance(v, str):
            if v == "all":
                return base["x"], base["y"], base["z"]
            if v not in ids:
                raise PlanErr(f"không có phần tử id “{v}” để camera / nhãn bám")
            return ids[v]
        return tuple(map(float, v))

    def cam_key(c, t, k_rel, dur_):
        x, y, z = target(c)
        if c == "all":
            return {"t": round(t, 3), "x": x, "y": y, "z": z, "k": base["k"] * k_rel, "dur": dur_}
        # đặt vật hơi cao hơn tâm khung (chừa chỗ ghim nhãn dưới / phụ đề)
        return {"t": round(t, 3), "x": x, "y": y, "z": z - 0.0, "k": base["k"] * k_rel, "dur": dur_}

    cams = []
    for c in sc.get("camera") or []:
        z_rel = max(.6, min(1.5, float(c.get("zoom", 1.35 if c.get("to", "all") != "all" else 1))))   # > 1,5 lần: hình tràn khung, mất bối cảnh
        cams.append(cam_key(c.get("to", "all"), at(c.get("at"), 1.0), z_rel, float(c.get("dur") or 1.2)))
    pins = []
    for i, c in enumerate(sc.get("callouts") or []):
        if c.get("to") not in ids:
            raise PlanErr(f"chú thích “{c.get('text')}”: không có phần tử id “{c.get('to')}”")
        x, y, z = ids[c["to"]]
        X, _ = proj((x - base["x"], y - base["y"], z))
        side = c.get("side") or ("right" if X < 0 else "left")
        up = c.get("up") if c.get("up") is not None else (-float(c["dy"]) if c.get("dy") is not None else 110)
        pins.append({"t0": round(at(c.get("at"), 1.4 + i * .5), 3), "x": x, "y": y, "z": z, "text": str(c.get("text", "")).upper(),
                     "dir": 1 if side == "right" else -1, "up": max(40, min(260, float(up))), "len": float(c.get("len", 46)),
                     "num": c.get("num"), "unit": c.get("unit")})
    if not cams and dur > 5.5 and pins:              # tự đẩy máy vào chi tiết đầu tiên có nhãn (rồi giữ)
        p = min(pins, key=lambda q: q["t0"])
        cams.append({"t": max(0.2, p["t0"] - .3), "x": (p["x"] + base["x"]) / 2, "y": (p["y"] + base["y"]) / 2,
                     "z": p["z"] / 2, "k": base["k"] * 1.22, "dur": 1.6})
    focus = []
    for f in sc.get("focus") or []:
        fid = f.get("ids") or [f.get("id")]
        for x in fid:
            if x not in ids:
                raise PlanErr(f"focus: không có phần tử id “{x}”")
        focus.append({"t": round(at(f.get("at"), 1.0), 3), "ids": fid})
    icons, rings = [], []
    for e in els:
        if e["type"] == "icons":
            pos = list(target(e["to"])) if e.get("to") else ([_f(e, "x"), _f(e, "y"), _f(e, "z")] if "x" in e else None)
            icons.append({"t0": max(0, e["t0"]), "n": int(e.get("n", 10)), "cols": int(e.get("cols") or min(int(e.get("n", 10)), 8)),
                          "icon": e.get("icon", "cube"), "size": float(e.get("size", 40)), "pos": pos,
                          "dx": float(e.get("dx", 0)), "dy": float(e.get("dy", -170 if pos else 0)), "dur": float(e.get("count_dur", 1.4)),
                          "label": e.get("label")})
        if e["type"] == "ring":
            x, y, z = target(e["to"]) if e.get("to") else (_f(e, "x"), _f(e, "y"), _f(e, "z"))
            rings.append({"t0": max(0, e["t0"]), "x": x, "y": y, "z": z, "r": float(e.get("r", 48)), "tag": e.get("tag")})
    els = [e for e in els if e["type"] not in ("icons", "ring")]
    insets = []
    for n in sc.get("insets") or []:
        if n.get("to") not in ids:
            raise PlanErr(f"inset: không có phần tử id “{n.get('to')}”")
        sub = []
        for e0 in n.get("art") or []:
            e = dict(e0); e["type"] = e.get("type")
            if e["type"] not in KINDS - {"icons", "ring"}:
                raise PlanErr(f"inset: loại “{e['type']}” không dùng được trong khung tròn")
            e["t0"] = -1.0; e["dur"] = .6
            sub.append(e)
        r = float(n.get("r", 150))
        ax, ay, az = ids[n["to"]]
        X, _ = proj((ax - base["x"], ay - base["y"], az))
        cx = CV_W * (.74 if X < 0 else .26)
        cam = fit([p for e in sub for p in corners(e)], w=r * 1.5, h=r * 1.4, kmax=400, down=0)
        insets.append({"t0": round(at(n.get("at"), 1.5), 3), "ax": ax, "ay": ay, "az": az, "cx": cx, "cy": float(n.get("cy", CV_H * .28)),
                       "r": r, "cam": cam, "els": sub})
    if cams:
        last = max(cams, key=lambda c: c["t"])
        ex = {"x": last["x"], "y": last["y"], "z": last["z"]}
    elif pins:
        p = max(pins, key=lambda q: q["t0"]); ex = {"x": p["x"], "y": p["y"], "z": p["z"]}
    else:
        ex = {"x": base["x"], "y": base["y"], "z": base["z"]}
    return {"W": CV_W, "H": CV_H, "dur": dur, "base": base, "els": els, "cam": cams, "pins": pins, "focus": focus,
            "icons": icons, "rings": rings, "insets": insets, "enter": enter, "exit": exit_, "exitAt": ex}


def sfx_events(SC: dict, s0: float) -> list[tuple[float, str]]:
    """tiếng động gắn với hành động (giây tuyệt đối, loại): khối chạm đất, dấu, nhãn, chuyển cảnh."""
    ev = []
    for e in SC["els"]:
        if e["t0"] < 0:
            continue
        if e["type"] in SOLIDS:
            ev.append((s0 + e["t0"] + .3, "land"))
        elif e["type"] == "mark":
            ev.append((s0 + e["t0"], "check" if e.get("kind") == "check" else "hit"))
        if e.get("cut") is not None:
            ev.append((s0 + e["cut"], "whoosh"))
    for p in SC["pins"]:
        ev.append((s0 + p["t0"] + .15, "pop"))
    for ic in SC["icons"]:
        for i in range(min(ic["n"], 12)):
            ev.append((s0 + ic["t0"] + ic["dur"] * i / max(ic["n"], 1), "tick"))
    if SC["enter"] in ("push", "pan"):
        ev.append((max(0.0, s0 - .3), "whoosh"))
    return ev
