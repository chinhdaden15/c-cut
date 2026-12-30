"""Talking Head — LUÔN GIỮ MẶT NGƯỜI NÓI (người dùng chốt 2026-12-28).

Luật:
- Đang nói (nhìn máy, liếc đi, làm gì đó, cầm vật…) → mặt người nói phải còn trong khung: toàn khung hoặc trong một Ô chữ nhật
  (dọc / vuông / ngang), đồ hoạ nằm ở phần còn lại.
- CHỈ lúc người nói cầm điện thoại / giấy / kịch bản ra ĐỌC mới phủ đồ hoạ toàn khung (chỉ lấy tiếng).
- Không nhìn máy KHÔNG đồng nghĩa với đọc kịch bản: máy chỉ đưa ra các khúc đáng ngờ, Claude nhìn ảnh rồi mới kết luận.

Cách chạy:
- python -m thagent.giu_mat <dự án>  → work/khong_nhin_may.jpg (mỗi khúc không nhìn máy 5 ảnh lớn) + work/khong_nhin_may.json;
  Claude xem ảnh, ghi work/gaze_override.json [{"t0", "t1", "kind": "read" | "talk" | "demo" | "action", "vi_sao": "…"}].
- doi_khung(plan, pdir): cảnh đồ hoạ phủ khung nằm ngoài khúc ĐỌC → app tự thu người nói vào ô, đồ hoạ vào vùng bên cạnh
  (mg2 "khung" = vùng đặt đồ hoạ, plan.layouts pip "tu_dong"). Chạy lại bao nhiêu lần kết quả vẫn vậy.
- check(): khúc đáng ngờ chưa kết luận, cảnh vẫn che mặt sai chỗ → lỗi chặn xuất.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

DOC = ("read", "away")                    # "away" = tên cũ của "read"
KINDS = {"read", "away", "talk", "demo", "action"}
MIN_RUN = 0.8                             # khúc không nhìn máy ngắn hơn chừng này (liếc, chớp mắt) → bỏ qua
GAP = 0.8                                 # hai khúc cách nhau dưới chừng này → một khúc
NGHI = 1.2                                # khúc CÚI ≥ chừng này lúc đang nói → bắt buộc Claude kết luận


# ------------------------------------------------------------------ dò khúc
def _gaze(pdir) -> list[dict]:
    f = Path(pdir) / "work" / "gaze.json"
    try:
        return json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
    except ValueError:
        return []


def ghi_de(pdir) -> list[dict]:
    f = Path(pdir) / "work" / "gaze_override.json"
    try:
        v = json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
        return [x for x in v if isinstance(x, dict) and "t0" in x and "t1" in x]
    except ValueError:
        return []


def khuc(pdir, words=None) -> list[dict]:
    """các khúc người nói KHÔNG nhìn máy (giây clip gốc): t0, t1, cui (tỉ lệ mẫu mí mắt cụp), tay (tỉ lệ mẫu thấy tay), noi (đang nói?),
    ket_luan (kind Claude đã ghi, hoặc None)."""
    g = _gaze(pdir)
    if not g:
        return []
    step = round(min((b["t"] - a["t"] for a, b in zip(g, g[1:]) if b["t"] > a["t"]), default=0.5), 3)
    runs: list[list[dict]] = []
    for x in g:
        if x.get("cam") or not x.get("face"):
            continue
        if runs and x["t"] - runs[-1][-1]["t"] <= step + GAP:
            runs[-1].append(x)
        else:
            runs.append([x])
    ov = ghi_de(pdir)
    talk = [(w["source_start"], w["source_end"]) if isinstance(w, dict) else (w.source_start, w.source_end) for w in words or []]
    out = []
    for r in runs:
        a, b = r[0]["t"], r[-1]["t"] + step
        if b - a < MIN_RUN:
            continue
        noi = sum(max(0.0, min(b, y) - max(a, x)) for x, y in talk) if talk else b - a
        k = {"t0": round(a, 2), "t1": round(b, 2), "cui": round(sum(bool(x.get("down")) for x in r) / len(r), 2),
             "tay": round(sum(bool(x.get("hands")) for x in r) / len(r), 2), "noi": round(noi, 2)}
        phu = [(min(b, o["t1"]) - max(a, o["t0"]), o.get("kind")) for o in ov if min(b, o["t1"]) - max(a, o["t0"]) > 0]
        k["ket_luan"] = max(phu)[1] if phu and sum(p for p, _ in phu) >= 0.6 * (b - a) else None
        out.append(k)
    return out


def nghi_ngo(k: dict) -> bool:
    """khúc có thể là đọc kịch bản: đang nói mà mắt cụp xuống khá lâu → phải nhìn ảnh để kết luận."""
    return k["noi"] >= 0.8 and k["t1"] - k["t0"] >= NGHI and k["cui"] >= 0.4


def doc_kich_ban(pdir) -> list[tuple[float, float]]:
    """khúc đã KẾT LUẬN là cầm điện thoại / kịch bản ra đọc (giây clip gốc)."""
    return sorted([(float(o["t0"]), float(o["t1"])) for o in ghi_de(pdir) if o.get("kind") in DOC] + _covers(pdir, ("audio_only",)))


def _covers(pdir, kinds) -> list[tuple[float, float]]:
    """dự án nhiều clip (covers.json): audio_only = chỉ lấy tiếng (cầm kịch bản đọc); broll = đang chiếu cảnh quay, không có người nói."""
    f = Path(pdir) / "covers.json"
    try:
        v = json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
    except ValueError:
        return []
    v = v.get("covers", v) if isinstance(v, dict) else v
    out = []
    for x in v if isinstance(v, list) else []:
        if isinstance(x, dict) and x.get("kind") in kinds:
            a, b = x.get("t0", x.get("start")), x.get("t1", x.get("end"))
            if a is not None and b is not None:
                out.append((float(a), float(b)))
    return out


def tren_timeline(plan, pdir, broll: bool = False) -> list[tuple[int, int]]:
    """khúc đọc kịch bản (broll=True: cả khúc đang chiếu cảnh quay) → khoảng frame trên bản dựng (đã cắt)."""
    from . import timeline as T
    T.build_mapping(plan)
    out: list[list[int]] = []
    for a, b in sorted(doc_kich_ban(pdir) + (_covers(pdir, ("broll",)) if broll else [])):
        fs = [f for f in (T.src_to_tl(plan, a + i / plan.fps) for i in range(int((b - a) * plan.fps) + 1)) if f is not None]
        for f in fs:
            if out and 0 <= f - out[-1][1] <= 2:
                out[-1][1] = f
            elif not out or f > out[-1][1] or f < out[-1][0]:
                out.append([f, f])
    return sorted((a, b + 1) for a, b in out)


def _ngoai(a: int, b: int, spans) -> int:
    """số frame của [a, b) nằm NGOÀI các khoảng."""
    return (b - a) - sum(max(0, min(b, y) - max(a, x)) for x, y in _gop(spans))


def _gop(spans):
    out: list[list[int]] = []
    for a, b in sorted(spans):
        if out and a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


# ------------------------------------------------------------------ dự án cũ giữ nguyên
def luat_moi(pdir) -> bool:
    """dự án đã xuất bằng bản app cũ (≤ 3.1.2) giữ nguyên cách dựng đã chốt; dự án mới theo luật giữ mặt."""
    if not pdir:
        return True
    f = Path(pdir) / "work" / "luat_th.json"
    if f.exists():
        try:
            return int(json.loads(f.read_text(encoding="utf-8")).get("v", 2)) >= 2
        except (ValueError, AttributeError):
            return True
    cu = any((Path(pdir) / d).exists() and any((Path(pdir) / d).rglob("*.mp4")) for d in ("renders", "exports", "output"))
    if f.parent.exists():
        f.write_text(json.dumps({"v": 1 if cu else 2}), encoding="utf-8")
    return not cu


# ------------------------------------------------------------------ đổi cảnh phủ khung → ô người nói + đồ hoạ bên cạnh
def _co_mat(plan, pdir, a: int, b: int) -> bool:
    """trong [a, b) bản dựng có thấy mặt người không (khúc quay cảnh, không người → đồ hoạ phủ được)."""
    from . import timeline as T
    g = _gaze(pdir)
    if not g:
        return True
    n = m = 0
    for x in g:
        f = T.src_to_tl(plan, x["t"])
        if f is not None and a <= f < b:
            n += 1
            m += bool(x.get("face"))
    return n == 0 or m / n >= 0.3


def _vang(plan, pdir, a: int, b: int) -> tuple[int, int] | None:
    """đoạn dài nhất trong [a, b) mà clip KHÔNG có người (vừa cắt sang cảnh khác, người chưa bước vào): ô người nói lúc đó trống. (frame đầu, cuối)."""
    from . import timeline as T
    try:
        ks = json.loads((Path(pdir) / "work" / "anchors.json").read_text(encoding="utf-8"))
        x = sorted((f, bool(k.get("face")) or float(k.get("coverage", 1)) > .06) for k in ks
                   if (t := T.src_to_tl(plan, float(k["f"]) / plan.fps)) is not None and a <= (f := int(t)) < b)
    except (OSError, ValueError, KeyError, TypeError):
        return None
    tot, dau = None, None
    for i, (f, co) in enumerate(x):
        dau = None if co else (f if dau is None else dau)
        if dau is not None and (tot is None or f - dau > tot[1] - tot[0]):
            tot = (dau, f)
    return tot


def _mat_ngoai_o(plan, pdir) -> list[tuple[int, int]]:
    """đoạn mà ô người nói có người nhưng khung cắt mất mặt: [(frame đầu, cuối)]."""
    from . import layouts as LY, render as R
    f = Path(pdir) / "work" / "anchors.json"
    if not f.exists() or not any(L.get("kind") == "pip" for L in plan.layouts or []):
        return []
    tl = R.timeline_anchors(plan, json.loads(f.read_text(encoding="utf-8")))
    LY.set_anchors(plan, tl)
    out, W, H = [], plan.width, plan.height
    for L in plan.layouts:
        if L.get("kind") != "pip" or L.get("dau"):
            continue
        dau = None
        for t in range(int(L["start"]), min(int(L["end"]), len(tl)), 3):
            m = tl[t].get("mat")
            if m:
                c = LY._o_dich(L, W, H, t)[0]
                x, y = (m[0] + m[2] / 2) * W, m[1] * H
                hut = not (c[0] <= x <= c[0] + c[2] and c[1] <= y + .1 * m[3] * H and y + m[3] * H <= c[1] + c[3])
                dau = (t if dau is None else dau) if hut else None
                if dau is not None:
                    out = [o for o in out if o[0] != dau] + [(dau, t + 3)]
    return [o for o in out if o[1] - o[0] > .4 * plan.fps]


def _dau_nguoi(plan, pdir, a: int, b: int) -> list | None:
    """(đỉnh tóc, cằm, tâm mặt x) trong [a, b) của bản dựng, tỉ lệ khung. None: chưa tách nền / tóc bị mép khung cắt → không nhô đầu ra ngoài ô được."""
    from . import timeline as T
    f = Path(pdir) / "work" / "anchors.json" if pdir else None
    if not f or not f.exists() or not (f.parent / "alpha.mp4").exists():
        return None
    try:
        ks = json.loads(f.read_text(encoding="utf-8"))
        x = [k for k in ks[::5] if k.get("face") and k.get("head_top") is not None and .04 < float(k.get("coverage", .3)) < .85
             and (t := T.src_to_tl(plan, float(k["f"]) / plan.fps)) is not None and a <= t < b]
    except (ValueError, KeyError, TypeError):
        return None
    if len(x) < 3:
        return None
    for v in ([float(k["head_top"]) for k in x], [k["face"][0] + k["face"][2] / 2 for k in x]):      # nhiều cảnh quay / người đi lại: một ô nhô đầu cố định sẽ cắt mất mặt → ô thường, canh theo mặt
        v = sorted(v)
        if v[int(len(v) * .92)] - v[int(len(v) * .08)] > .09:
            return None
    g = lambda v: sorted(v)[len(v) // 2]
    tren, cam = g([float(k["head_top"]) for k in x]), g([k["face"][1] + k["face"][3] * 1.1 for k in x])
    if sorted(float(k["head_top"]) for k in x)[len(x) // 10] < .008 or not .05 < cam - tren < .75:
        return None
    return [round(tren, 4), round(cam, 4), round(g([k["face"][0] + k["face"][2] / 2 for k in x]), 4)]


def _o_claude(plan, scs) -> list[str]:
    """ô Claude tự đặt: ô có thẻ (pip_cards) → ô dọc bên TRÁI, khối tên bên phải; cảnh khác nằm trong ô đó → cắt ô ra, app tự xếp. Idempotent."""
    from . import mg2 as M2
    log = []
    the = [s for s in scs if s.get("kind") == "pip_cards"]
    for s in scs:
        if not M2.full(s) or s.get("kind") in M2.NEN_HINH:
            continue
        a, b, moi = int(s["start"]), int(s["end"]), []
        for L in plan.layouts:
            la, lb = int(L["start"]), int(L["end"])
            if L.get("kind") != "pip" or L.get("tu_dong") or lb <= a or la >= b:
                moi.append(L); continue
            for x, y in ((la, a), (b, lb)):
                if y > x and any(int(t["start"]) < y and int(t["end"]) > x for t in the):
                    moi.append(dict(L, start=x, end=y))
            log.append(f"mg2 {s.get('id')}: ô người nói do app xếp (người và đồ hoạ cân nhau)")
        plan.layouts = moi
    for L in plan.layouts:
        if L.get("kind") != "pip" or L.get("tu_dong"):
            continue
        trong = [t for t in the if int(t["start"]) < int(L["end"]) and int(t["end"]) > int(L["start"])]
        hinh = "portrait" if plan.width > plan.height or not trong or any(t.get("side") or t.get("heading") for t in trong) else "landscape"
        if (L.get("shape"), L.get("corner")) != (hinh, "tl"):
            L["shape"], L["corner"] = hinh, "tl"
            log.append(f"ô người nói {L['start']}: ô dọc bên trái, thẻ bên phải / bên dưới")
        L["can"] = True
        for t in trong:
            t["pip"], t["corner"], t["can"] = hinh, "tl", True
    return log


def _chon_o(chuoi: list[dict], ngang: bool, dau, i: int) -> tuple[str, str]:
    """ô cho một chuỗi cảnh liền nhau (người dùng chốt 2026-12-29, xem layouts.PIP_BOX)."""
    gon = all(s.get("kind") in ("m_title", "m_number") and not s.get("image") for s in chuoi)
    if ngang:
        gon = gon and all(len(str(s.get("word") or s.get("text") or "")) <= 12 and "\n" not in str(s.get("word") or "") for s in chuoi)      # chữ dài hai dòng cần chỗ cao
        return ("noi_tren", "tr") if gon and dau and i % 3 == 1 else ("portrait", "tl")
    if i % 2 and all(s.get("kind") == "m_steps" and s.get("title") and len(s.get("items") or []) <= 4 for s in chuoi):
        return "portrait", "tl"                            # tiêu đề to bên phải ô, danh sách trải hết bề ngang bên dưới
    return ("noi_nua", "tr") if dau else ("ngang_duoi", "tr")


def _o_clip(s: dict) -> tuple[str, str] | None:
    from .motion_maps import khung_cua
    try:
        o = json.loads(khung_cua(s.get("src") or "").read_text(encoding="utf-8")).get("o")
        return (o[0], o[1]) if o else None
    except (OSError, ValueError, TypeError):
        return None


def doi_khung(plan, pdir=None, dau: tuple | None = None) -> list[str]:
    from . import layouts as LY, mg2 as M2, timeline as T
    log: list[str] = []
    plan.layouts = [L for L in plan.layouts or [] if not L.get("tu_dong")]
    scs = sorted([s for s in plan.mg2 or [] if s.get("enabled", True)], key=lambda s: int(s["start"]))
    for s in scs:
        s.pop("khung", None)
    if not luat_moi(pdir):
        return log
    T.build_mapping(plan)
    doc = tren_timeline(plan, pdir, broll=True) if pdir else []
    fps, ngang = plan.fps, plan.width > plan.height
    kieu = LY.TU_DONG["h" if ngang else "v"]
    can, j = bool(dau), 0                                  # dự án có bộ kiểu → bố cục người dùng chốt 2026-12-29
    if can:
        log += _o_claude(plan, scs)
        from .kho_kieu import THU_TU_O
        j = list(THU_TU_O.values()).index(dau) if dau in THU_TU_O.values() else 0
    if dau and not can and dau in kieu:                                # bộ kiểu của video: ô đầu tiên khác nhau giữa các video
        j = kieu.index(dau); kieu = kieu[j:] + kieu[:j]
    i, truoc, truoc_k = 0, None, {}                                     # truoc = ô tự động vừa tạo
    for n, s in enumerate(scs):
        if not M2.full(s):
            continue
        a, b = int(s["start"]), int(s["end"])
        if _ngoai(a, b, doc) <= 0.4 * fps or not _co_mat(plan, pdir, a, b):
            continue                                       # đang đọc kịch bản / không có người trong hình → phủ kín đúng
        co = next((L for L in plan.layouts if L.get("kind") == "pip" and not L.get("tu_dong")
                   and int(L["start"]) <= a + fps // 2 and int(L["end"]) >= b - fps), None)
        noi = s.get("kind") in M2.NEN_HINH                 # bản đồ / clip dựng sẵn: giữ kín khung, ô người nói nổi lên trên
        if co is not None and noi and can and _o_clip(s):    # ô tự đặt không khớp chỗ clip chừa → đưa về đúng ô của clip
            co["shape"], co["corner"] = _o_clip(s)
        if co is not None:
            s["khung"] = {"shape": co.get("shape", "portrait"), "corner": co.get("corner") or "tr", "noi": noi}
            if noi:
                co["noi"] = True
        elif truoc and a - int(truoc["end"]) <= fps and bool(truoc.get("noi")) == noi:   # cảnh liền nhau: giữ nguyên ô, không bung ra thu vào
            truoc["end"] = b
            s["khung"] = dict(truoc_k) if can else {k: truoc.get(k) for k in ("shape", "corner", "noi")}
        else:
            if truoc and a - int(truoc["end"]) <= fps:
                truoc["end"] = a
            sh, co_ = ("nho", "tr") if noi else kieu[i % len(kieu)]
            if noi and can:                                # clip bản đồ / 3D đã chừa sẵn chỗ cho một ô cụ thể (motion_maps.KHUNG_TH)
                sh, co_ = _o_clip(s) or (("portrait", "tl") if ngang else ("ngang_duoi", "tr"))
            dn = None
            if can and not noi:
                het, chuoi = b, [s]
                for t in scs[n + 1:]:                      # cảnh liền nhau dùng chung một ô → chọn ô hợp mọi cảnh
                    if int(t["start"]) - het > fps:
                        break
                    if M2.full(t):
                        het = max(het, int(t["end"])); chuoi.append(t)
                dn = _dau_nguoi(plan, pdir, a, het)
                sh, co_ = _chon_o(chuoi, ngang, dn, i + j)
            i += not noi
            truoc = {"kind": "pip", "shape": sh, "corner": co_, "start": a, "end": b, "bg": s.get("nen_khung", "beam"), "tu_dong": True}
            if noi:
                truoc["noi"] = True
            plan.layouts.append(truoc)
            s["khung"] = {"shape": sh, "corner": co_, "noi": noi}
            if can and not noi:
                s["khung"]["can"] = truoc["can"] = True
                if sh in LY.DAU_NOI:
                    truoc["dau"] = dn
                    k_ = min(plan.width, plan.height) / 1080
                    s["khung"]["lo"] = [round(v / k_, 1) for v in LY.noi_dau(sh, dn, plan.width, plan.height)[2]]
            truoc_k = s["khung"]
        log.append(f"mg2 {s.get('id')}: người nói vẫn đang nói → thu mặt vào ô {s['khung']['shape']}, đồ hoạ nằm cạnh (không che kín mặt)")
    plan.layouts.sort(key=lambda L: int(L["start"]))
    return log


# ------------------------------------------------------------------ kiểm
def che_mat(plan) -> list[tuple[int, int, str]]:
    """mọi thứ phủ kín khung (không thấy người): cảnh mg2 không có ô, chuỗi plan.mg, ảnh / b-roll phủ khung."""
    from . import mg as M, mg2 as M2
    M.chain(plan.mg)
    out = [(int(s["start"]), int(s["end"]), f"mg2 {s.get('id')} ({s.get('kind')})") for s in plan.mg2 or [] if s.get("enabled", True) and M2.full(s)]
    out += [(*M.covered_range(m), f"mg {m.get('id')}") for m in plan.mg]
    out += [(int(v.start), int(v.end), f"ảnh {v.id}") for v in plan.visuals if getattr(v, "enabled", True) and v.status == "ready" and v.zone == "fullscreen"]
    return sorted((int(a), int(b), t) for a, b, t in out)


def check(plan, words, pdir) -> list[tuple[str, str]]:
    from . import timeline as T
    if not luat_moi(pdir):
        return []
    out = []
    pid = Path(pdir).name
    for o in ghi_de(pdir):
        if o.get("kind") not in KINDS:
            out.append(("error", f"work/gaze_override.json {o['t0']}–{o['t1']}s: kind “{o.get('kind')}” không có — read | talk | demo | action"))
    T.build_mapping(plan)
    for k in khuc(pdir, words):
        if not nghi_ngo(k) or k["ket_luan"]:
            continue
        if T.src_to_tl(plan, (k["t0"] + k["t1"]) / 2) is None:      # khúc đã cắt bỏ
            continue
        out.append(("error", f"clip gốc {k['t0']:.1f}–{k['t1']:.1f}s: vừa nói vừa cụp mắt {k['t1'] - k['t0']:.1f}s mà chưa kết luận đang làm gì — chạy "
                             f"python -m thagent.giu_mat {pid}, Read ảnh work/khong_nhin_may.jpg rồi ghi work/gaze_override.json: \"read\" CHỈ khi thấy "
                             "cầm điện thoại / giấy / kịch bản đọc; còn lại \"talk\" (nói bình thường), \"action\" (đang làm gì đó), \"demo\" (cầm vật giới thiệu)"))
    doc, duoc = tren_timeline(plan, pdir), tren_timeline(plan, pdir, broll=True)
    for a, b, ten in che_mat(plan):
        n = _ngoai(a, b, duoc)
        if n > 0.4 * plan.fps and _co_mat(plan, pdir, a, b):
            out.append(("error", f"{ten} {T.tc(a)}→{T.tc(b)}: đồ hoạ / ảnh che kín mặt {n / plan.fps:.1f}s trong khi người nói KHÔNG đọc kịch bản — "
                                 "thu người vào ô (plan.layouts pip) + mg2 pip_cards / m_*; ảnh thì dùng m_object image trong cùng khung"))
    for L in plan.layouts or []:                          # ô người nói mà clip lúc đó không có người
        a, b = int(L["start"]), int(L["end"])
        v = _vang(plan, pdir, a, b) if L.get("kind") == "pip" else None
        if v and v[1] - v[0] > 0.5 * plan.fps and _ngoai(*v, duoc) > 0.5 * plan.fps:
            out.append(("error", f"ô người nói {T.tc(a)}→{T.tc(b)}: từ {T.tc(v[0])} đến {T.tc(v[1])} clip không có người trong hình, ô trống — "
                                 "dời mốc cảnh đồ hoạ sang lúc thấy người, hoặc để toàn khung khúc này"))
    for a, b in _mat_ngoai_o(plan, pdir):
        out.append(("error", f"ô người nói {T.tc(a)}→{T.tc(b)}: khung cắt mất mặt — bỏ \"src\" tự đặt của ô (app tự canh theo mặt) hoặc dời mốc ô"))
    # khúc đọc kịch bản: phải phủ kín, không để lộ cảnh cúi đọc
    kin = [(a, b) for a, b, _ in che_mat(plan)]
    for a, b in doc:
        ho = _ngoai(a, b, kin)
        if ho > 0.5 * plan.fps and _co_mat(plan, pdir, a, b):
            out.append(("error", f"{T.tc(a)}→{T.tc(b)}: người nói đang cầm kịch bản / điện thoại đọc mà còn lộ {ho / plan.fps:.1f}s — phủ đồ hoạ toàn khung "
                                 "đúng khúc này (mg2 m_* start / end trùm hết khúc đọc)"))
    return out


# ------------------------------------------------------------------ ảnh cho Claude xem
def anh(pid: str) -> str:
    import cv2
    import numpy as np
    from . import imgio, pipeline as P
    c = P.Ctx(pid)
    ks = khuc(c.dir, c.project.words)
    src = c.project.proxy or c.project.source.path
    (Path(c.dir) / "work" / "khong_nhin_may.json").write_text(json.dumps(ks, ensure_ascii=False, indent=1), encoding="utf-8")
    dst = Path(c.dir) / "work" / "khong_nhin_may.jpg"
    dst.unlink(missing_ok=True)
    if not ks:
        return "Không có khúc nào rời mắt khỏi máy quay — không cần ghi gaze_override.json, mọi cảnh giữ mặt người nói."
    ks = sorted(ks, key=lambda k: (not nghi_ngo(k), k["t0"]))[:12]
    cap = cv2.VideoCapture(str(src))
    rows = []
    for i, k in enumerate(ks):
        row = []
        for j in range(5):
            t = k["t0"] + (k["t1"] - k["t0"]) * (j + 0.5) / 5
            cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
            ok, im = cap.read()
            if not ok:
                im = np.zeros((360, 360, 3), np.uint8)
            h, w = im.shape[:2]
            row.append(cv2.resize(im, (int(w * 300 / h) if h > w else 480, 300 if h > w else int(h * 480 / w)), interpolation=cv2.INTER_AREA))
        r = np.hstack(row)
        bar = np.zeros((34, r.shape[1], 3), np.uint8)
        cv2.putText(bar, f"#{i + 1}  {k['t0']:.1f}-{k['t1']:.1f}s  cup mat {k['cui']:.0%}  thay tay {k['tay']:.0%}  dang noi {k['noi']:.1f}s"
                    + ("   <-- PHAI KET LUAN" if nghi_ngo(k) else ""), (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 230, 255), 2)
        rows += [bar, r]
    cap.release()
    W = max(r.shape[1] for r in rows)
    imgio.imwrite(str(dst), np.vstack([np.pad(r, ((0, 0), (0, W - r.shape[1]), (0, 0))) for r in rows]), [cv2.IMWRITE_JPEG_QUALITY, 84])
    n = sum(nghi_ngo(k) for k in ks)
    return (f"{len(ks)} khúc không nhìn máy ({n} khúc phải kết luận) → Read {dst}\n"
            + "\n".join(f"  #{i + 1} {k['t0']:.1f}–{k['t1']:.1f}s: cụp mắt {k['cui']:.0%}, thấy tay {k['tay']:.0%}, đang nói {k['noi']:.1f}s"
                        + (f", đã ghi “{k['ket_luan']}”" if k["ket_luan"] else "") for i, k in enumerate(ks))
            + "\nGhi work/gaze_override.json: [{\"t0\", \"t1\", \"kind\": \"read\" (THẤY cầm điện thoại / giấy / kịch bản đọc) | \"talk\" | \"action\" | \"demo\", \"vi_sao\"}]")


if __name__ == "__main__":
    print(anh(sys.argv[1]))
