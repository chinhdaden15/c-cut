"""Skill ISOMETRIC: iso_plan.json (Claude viết) + giọng đọc (app) → job HyperFrames → mp4 dọc 9:16.

Khuôn trang (học từ mẫu người dùng gửi): nền giấy kem kẻ ô, khung viền mảnh; trên cùng tên kênh + thẻ mục (tab) đang nói;
dòng dẫn nhỏ giãn chữ; tiêu đề 2 dòng chữ đặc hẹp (dòng 1 nâu đậm, dòng 2 màu nhấn) kèm ô số "01"; giữa là hình minh hoạ
isometric VẼ NÉT DẦN rồi tô màu, chi tiết hiện đúng lúc giọng nhắc; nhãn chỉ (callout) có đường dẫn; thẻ viên thuốc (chip);
"HÌNH MINH HỌA"; phụ đề chữ đậm, từ đã đọc đậm - từ đang đọc vàng - từ sắp đọc nhạt.
"""
from __future__ import annotations

import html
import json
import re
import unicodedata
from pathlib import Path

from . import geom as G

W, H, FPS = 1080, 1920, 30
BG, INK, MUTED, FAINT = "#F2EADC", "#2B211A", "#8A7765", "#CDBFAE"
ACC = {"accent": "#C8552F", "gold": "#A97C45", "dark": "#2B211A"}
ART_BOX = (110, 560, 860, 640)          # x, y, w, h vùng minh hoạ
SUB_Y = 1385

from ..paths import ROOT
FONTS = [{"family": "Montserrat", "file": str(ROOT / "assets/fonts/Montserrat-VF.ttf"), "weight": "100 900"},
         {"family": "Oswald", "file": str(ROOT / "assets/fonts/Oswald-Bold.ttf"), "weight": "700"}]


class PlanError(ValueError):
    pass


def _e(s) -> str:
    return html.escape(str(s), quote=True)


def _norm(w: str) -> str:
    w = unicodedata.normalize("NFC", w.lower())
    return re.sub(r"[^\w]+", "", w)


# ---------------- thời gian: câu → từ ----------------
def load_voice(pdir: Path):
    tr = json.loads((pdir / "transcript.json").read_text(encoding="utf-8"))
    words, sents = tr["words"], tr["sentences"]
    out, k = [], 0
    for s in sents:
        n = len(s["text"].split())
        out.append({"text": s["text"], "start": float(s["start"]), "end": float(s["end"]), "words": words[k:k + n]})
        k += n
    return out, float(tr.get("duration_s") or sents[-1]["end"] + 1.5)


def _at(v, words: list[dict], s0: float, default: float) -> float:
    """"at" → giây tính từ đầu cảnh: số, hoặc từ / cụm từ trong lời đọc của cảnh (lấy lần xuất hiện đầu)."""
    if v is None:
        return default
    if isinstance(v, (int, float)):
        return max(0.0, float(v))
    want = [_norm(x) for x in str(v).split() if _norm(x)]
    keys = [_norm(w["text"]) for w in words]
    for i in range(len(keys) - len(want) + 1):
        if keys[i:i + len(want)] == want:
            return max(0.0, float(words[i]["start"]) - s0 - 0.1)
    raise PlanError(f"không thấy “{v}” trong lời đọc của cảnh")


# ---------------- lớp nền cố định ----------------
def _chrome(plan: dict) -> str:
    b = plan.get("brand") or {}
    name, site = b.get("name", ""), b.get("site", "")
    return (f'<div style="position:absolute;inset:0;background:{BG};'
            'background-image:linear-gradient(rgba(150,118,84,.13) 1.5px,transparent 1.5px),linear-gradient(90deg,rgba(150,118,84,.13) 1.5px,transparent 1.5px);'
            'background-size:96px 96px;background-position:-6px -6px"></div>'
            '<div style="position:absolute;left:42px;right:42px;top:150px;bottom:150px;border:2px solid rgba(110,86,62,.35)"></div>'
            '<div style="position:absolute;left:54px;right:54px;top:162px;bottom:162px;border:1px solid rgba(110,86,62,.18)"></div>'
            + (f'<div style="position:absolute;left:80px;top:188px;font:700 25px Montserrat;letter-spacing:.16em;color:#6B5640">{_e(name.upper())}</div>' if name else "")
            + (f'<div style="position:absolute;right:80px;top:178px;font:600 25px Montserrat;color:{INK};background:#FBF7EF;border:1.5px solid rgba(110,86,62,.3);'
               f'border-radius:10px;padding:8px 18px">{_e(site)}</div>' if site else ""))


def _tabs(plan: dict, idx) -> str:
    tabs = plan.get("tabs") or []
    if not tabs or idx is None:
        return ""
    cells = "".join(f'<div style="padding-top:8px;border-top:3px solid {"#8C6A46" if i == idx else "rgba(110,86,62,.22)"};'
                    f'color:{INK if i == idx else "#A89784"};font:{"800" if i == idx else "600"} 19px Montserrat;letter-spacing:.06em">{_e(t.upper())}</div>'
                    for i, t in enumerate(tabs))
    return f'<div style="position:absolute;left:80px;top:232px;display:flex;gap:16px">{cells}</div>'


# ---------------- một cảnh ----------------
def _title(sc: dict, again: bool) -> tuple[str, str]:
    kick, tt = sc.get("kicker", ""), sc.get("title") or ["", ""]
    l1, l2 = (tt + [""])[:2] if isinstance(tt, list) else (str(tt), "")
    c2 = ACC.get(sc.get("title_color", "accent"), sc.get("title_color", ACC["accent"]))
    num = sc.get("num")
    badge = (f'<span style="display:inline-block;background:#A97C45;color:#FFF;padding:0 14px;margin-right:16px;border-radius:6px;'
             f'line-height:1.05">{_e(num)}</span>') if num else ""
    size = 92 if max(len(l1) + (3 if num else 0), len(l2)) <= 17 else 80 if max(len(l1), len(l2)) <= 21 else 68
    h = (f'<div class="kick" style="position:absolute;left:0;right:0;top:288px;text-align:center;font:700 26px Montserrat;'
         f'letter-spacing:.2em;color:#A97C45">{_e(kick.upper())}</div>'
         f'<div class="t1" style="position:absolute;left:60px;right:60px;top:338px;text-align:center;font:700 {size}px Oswald;line-height:1.08;'
         f'color:{INK};white-space:nowrap">{badge}{_e(l1.upper())}</div>'
         f'<div class="t2" style="position:absolute;left:60px;right:60px;top:{338 + size * 1.1:.0f}px;text-align:center;font:700 {size}px Oswald;'
         f'line-height:1.08;color:{c2};white-space:nowrap">{_e(l2.upper())}</div>')
    js = "" if again else ("tl.from(r.querySelector('.kick'),{opacity:0,y:-14,duration:.35},S);"
                           "tl.from(r.querySelector('.t1'),{opacity:0,y:26,duration:.45,ease:'power3.out'},S+.08);"
                           "tl.from(r.querySelector('.t2'),{opacity:0,y:26,duration:.45,ease:'power3.out'},S+.2);")
    return h, js


def _art(elements: list, box, words, s0, t_first: float, base_w=2.6):
    """→ (svg html, anchors px trong trang, js thời điểm nhóm)."""
    a = G.build(elements)
    x, y, w, h = box
    tf = a.fit(w, h)
    groups = a.svg_groups(tf, base_w)
    parts, auto = [], t_first
    for g, inner in groups:
        if g["at"] is None:
            t = auto; auto += 0.16
        else:
            t = _at(g["at"], words, s0, auto)
        d = float(g.get("dur") or 0.7)
        parts.append(f'<g class="grp" data-t="{t:.3f}" data-d="{d:.2f}">{inner}</g>')
    svg = (f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" style="position:absolute;left:{x}px;top:{y}px;overflow:visible" '
           f'stroke-linejoin="round" stroke-linecap="round">{"".join(parts)}</svg>')
    anchors = {k: (lambda p: (p[0] + x, p[1] + y))(a.to_px(v, tf)) for k, v in a.anchors.items()}
    return svg, anchors


ART_JS = """
r.querySelectorAll('g.grp').forEach(function(g){
  var t=S+parseFloat(g.dataset.t), d=parseFloat(g.dataset.d);
  g.querySelectorAll('path:not(.pop)').forEach(function(p){
    var fo=parseFloat(p.getAttribute('fill-opacity')||1);
    if(p.dataset.nodraw){gsap.set(p,{opacity:0});tl.to(p,{opacity:1,duration:.3},t);return;}
    var L=p.getTotalLength()+1;
    gsap.set(p,{strokeDasharray:L,strokeDashoffset:L,fillOpacity:0});
    tl.to(p,{strokeDashoffset:0,duration:d,ease:'power1.inOut'},t);
    if(p.getAttribute('fill')!=='none')tl.to(p,{fillOpacity:fo,duration:.4,ease:'none'},t+d*.55);
  });
  g.querySelectorAll('.pop').forEach(function(p){
    gsap.set(p,{opacity:0,scale:.3,transformOrigin:'50% 50%'});
    tl.to(p,{opacity:1,scale:1,duration:.35,ease:'back.out(2)'},t+d*.4);
  });
});
"""


def _chips(sc, words, s0) -> tuple[str, str]:
    out, js = [], []
    tone = {"dark": ("#3A2E25", "#FFF", "none"), "accent": ("#C8552F", "#FFF", "none"), "gold": ("#A97C45", "#FFF", "none"),
            "outline": ("#FBF7EF", INK, f"2px solid {INK}")}
    right = [c for c in sc.get("chips") or [] if c.get("pos", "right") == "right"]
    under = [c for c in sc.get("chips") or [] if c.get("pos") == "under"]
    for i, c in enumerate(right):
        bg, fg, bd = tone.get(c.get("tone", "dark"), tone["dark"])
        out.append(f'<div class="chip" data-t="{_at(c.get("at"), words, s0, 0.9 + i * 0.4):.3f}" style="position:absolute;right:96px;top:{600 + i * 62}px;'
                   f'background:{bg};color:{fg};border:{bd};font:800 22px Montserrat;letter-spacing:.04em;padding:9px 20px;border-radius:30px;'
                   f'white-space:nowrap">{_e(c["text"].upper())}</div>')
    if under:
        cells = []
        for i, c in enumerate(under):
            bg, fg, bd = tone.get(c.get("tone", "dark"), tone["dark"])
            cells.append(f'<div class="chip" data-t="{_at(c.get("at"), words, s0, 1.2 + i * 0.4):.3f}" style="background:{bg};color:{fg};border:{bd};'
                         f'font:800 22px Montserrat;letter-spacing:.04em;padding:10px 24px;border-radius:30px;white-space:nowrap">{_e(c["text"].upper())}</div>')
        out.append(f'<div style="position:absolute;left:0;right:0;top:1222px;display:flex;justify-content:center;gap:16px">{"".join(cells)}</div>')
    js.append("r.querySelectorAll('.chip').forEach(function(c){gsap.set(c,{opacity:0,scale:.6});"
              "tl.to(c,{opacity:1,scale:1,duration:.35,ease:'back.out(2.2)'},S+parseFloat(c.dataset.t));});")
    return "".join(out), "".join(js)


def _callouts(sc, anchors, words, s0) -> tuple[str, str]:
    cs = sc.get("callouts") or []
    if not cs:
        return "", ""
    svg, txt = [], []
    for i, c in enumerate(cs):
        if c.get("to") not in anchors:
            raise PlanError(f"callout “{c.get('text')}”: không có phần tử id “{c.get('to')}”")
        tx, ty = anchors[c["to"]]
        side = c.get("side") or ("right" if tx > W / 2 else "left")
        ly = ty + float(c.get("dy", -70))
        lx = W - 90 if side == "right" else 90
        t = _at(c.get("at"), words, s0, 1.4 + i * 0.5)
        ex = lx - 230 if side == "right" else lx + 230
        svg.append(f'<path class="co" data-t="{t:.3f}" d="M{tx:.0f},{ty:.0f} L{ex:.0f},{ly:.0f} L{lx:.0f},{ly:.0f}" fill="none" stroke="{INK}" stroke-width="2"/>'
                   f'<circle class="cod" data-t="{t:.3f}" cx="{tx:.0f}" cy="{ty:.0f}" r="7" fill="{ACC["accent"]}" stroke="{INK}" stroke-width="1.5"/>')
        al = "right" if side == "right" else "left"
        pos = f"right:{W - lx:.0f}px" if side == "right" else f"left:{lx:.0f}px"
        txt.append(f'<div class="cot" data-t="{t + 0.35:.3f}" style="position:absolute;{pos};top:{ly - 44:.0f}px;text-align:{al};'
                   f'font:800 24px Montserrat;letter-spacing:.04em;color:{INK};white-space:nowrap;background:rgba(242,234,220,.92);padding:3px 6px">{_e(c["text"].upper())}</div>')
    h = f'<svg width="{W}" height="{H}" style="position:absolute;left:0;top:0;overflow:visible">{"".join(svg)}</svg>{"".join(txt)}'
    js = ("r.querySelectorAll('.co').forEach(function(p){var L=p.getTotalLength()+1;gsap.set(p,{strokeDasharray:L,strokeDashoffset:L});"
          "tl.to(p,{strokeDashoffset:0,duration:.45,ease:'power2.out'},S+parseFloat(p.dataset.t));});"
          "r.querySelectorAll('.cod').forEach(function(p){gsap.set(p,{opacity:0});tl.to(p,{opacity:1,duration:.15},S+parseFloat(p.dataset.t));});"
          "r.querySelectorAll('.cot').forEach(function(p){gsap.set(p,{opacity:0,y:8});tl.to(p,{opacity:1,y:0,duration:.3},S+parseFloat(p.dataset.t));});")
    return h, js


def _list(sc, words, s0) -> tuple[str, str]:
    L = sc.get("list")
    if not L:
        return "", ""
    items = L if isinstance(L, list) else L.get("items", [])
    c = ACC.get((sc.get("list_color") or "gold"), "#A97C45")
    rows = []
    n = max(1, len(items))
    if sc.get("art") or sc.get("panels"):            # đi kèm hình: hàng gọn
        rh, step, fs, nw = 80, 104, 29, 86
        y0 = 600 + max(0, 4 - n) * 40
    else:                                            # danh sách một mình: hàng to, dàn giữa vùng nội dung (560…1250)
        rh = min(130, int(560 / n) - 34)
        step, fs, nw = rh + 34, min(42, max(29, rh // 3)), min(120, rh + 10)
        y0 = 560 + (690 - (n * step - 34)) // 2
    for i, it in enumerate(items):
        it = it if isinstance(it, dict) else {"text": it}
        t = _at(it.get("at"), words, s0, 0.6 + i * 0.5)
        rows.append(f'<div class="row" data-t="{t:.3f}" style="position:absolute;left:130px;right:130px;top:{y0 + i * step}px;height:{rh}px;display:flex;'
                    f'align-items:stretch;background:#FBF7EF;border:2px solid {INK};border-radius:8px;overflow:hidden">'
                    f'<div style="width:{nw}px;background:{c};color:#FFF;font:700 {int(fs * 1.25)}px Oswald;display:flex;align-items:center;justify-content:center">'
                    f'{i + 1:02d}</div><div style="flex:1;display:flex;align-items:center;padding:0 30px;font:700 {fs}px Montserrat;color:{INK}">'
                    f'{_e(it["text"])}</div></div>')
    js = ("r.querySelectorAll('.row').forEach(function(p){gsap.set(p,{opacity:0,x:-30});"
          "tl.to(p,{opacity:1,x:0,duration:.4,ease:'power3.out'},S+parseFloat(p.dataset.t));});")
    return "".join(rows), js


def _panels(sc, words, s0) -> tuple[str, str]:
    ps = sc.get("panels") or []
    if not ps:
        return "", ""
    n = len(ps)
    gap, pw = 26, (800 - 26 * (n - 1)) / n
    out, js = [], []
    for i, p in enumerate(ps):
        x = 140 + i * (pw + gap)
        t = _at(p.get("at"), words, s0, 0.5 + i * 0.45)
        svg, _ = _art(p.get("art") or [], (18, 66, pw - 36, 260), words, s0, t + 0.2, base_w=2.0)
        out.append(f'<div class="pan" data-t="{t:.3f}" style="position:absolute;left:{x:.0f}px;top:660px;width:{pw:.0f}px;height:350px;'
                   f'background:#FFFDF8;border:2px solid {INK};border-radius:10px">'
                   f'<div style="position:absolute;left:0;right:0;top:16px;text-align:center;font:800 21px Montserrat;color:{INK};letter-spacing:.04em">'
                   f'{_e(str(p.get("label", "")).upper())}</div>{svg}</div>')
    js.append("r.querySelectorAll('.pan').forEach(function(p){gsap.set(p,{opacity:0,y:20});"
              "tl.to(p,{opacity:1,y:0,duration:.4,ease:'power3.out'},S+parseFloat(p.dataset.t));});")
    return "".join(out), "".join(js)


# ---------------- phụ đề ----------------
SUB_W = 860          # bề rộng một dòng phụ đề (khung 888px, chừa mép)


_GHEP2 = {"đi vệ sinh", "cống thoát", "nối thẳng", "vệ sinh", "dâng tặng", "góc tường", "bồn rửa", "bồn cầu", "rửa bát", "ổ cắm", "nồi cơm", "siêu tốc", "két nước", "xả nước",
          "lối đi", "uốn cong", "khúc cong", "mùi hôi", "cửa sổ", "nhà vệ", "thành phố", "trò chuyện", "nữ hoàng", "đệ nhất", "bệ đá",
          "hình thành", "thành hình", "lịch sử", "sưởi ấm", "tự mở", "vòi rửa", "nhà bạn", "nhà mình", "trăm triệu", "chung cư", "căn hộ",
          "phòng khách", "phòng ngủ", "phòng tắm", "nhà bếp", "tủ bếp", "mặt bằng", "chống thấm", "thoát nước", "cấp nước", "bê tông",
          "quay sang", "cạnh nhau", "bên nhau", "với nhau", "áo choàng", "hoàng đế", "trung đoàn", "kỵ binh", "bộ binh", "cận vệ", "hoàng gia",
          "liên minh", "lập tức", "thoái vị", "rút lui", "lầy lội", "tấn công", "ô vuông", "thua trận", "đại tây dương", "phát súng", "đứng thành"}


_TITLE = {"ông", "bà", "vua", "hoàng", "ngài", "anh", "chị", "cô", "chú", "thầy", "tướng", "tiến", "sĩ", "giáo", "sư", "bác"}


def _vi_keep(texts: list[str]) -> tuple[str, ...]:
    """từ ghép tiếng Việt (pyvi) trong câu → cụm không được cắt đôi khi xuống dòng (“bất tiện”, “gia đình”…)."""
    from ..captions_th import _seg_counts, GHEP
    counts = _seg_counts(texts) or []
    out, k = [], 0
    for n in counts:
        if n > 1:
            out.append(" ".join(texts[k:k + n]))
        k += n
    low = [re.sub(r"[^\w]", "", t.lower()) for t in texts]
    for ph in GHEP | _GHEP2:
        k = ph.split()
        out += [" ".join(texts[i:i + len(k)]) for i in range(len(texts) - len(k) + 1) if low[i:i + len(k)] == k]
    for i in range(len(texts) - 1):                      # danh xưng + tên riêng: Nữ hoàng Elizabeth, ông John
        if low[i] in _TITLE and texts[i + 1][:1].isupper():
            out.append(f"{texts[i]} {texts[i + 1]}")
    return tuple(out)


# từ mở đầu một vế mới → ngắt dòng TRƯỚC nó là tự nhiên
_CUE = {"của", "là", "thì", "mà", "rồi", "và", "nhưng", "để", "khi", "cho", "vì", "nên", "nếu", "trong", "trên", "dưới", "từ", "đến", "tới",
        "với", "về", "ở", "tại", "sang", "hay", "hoặc", "còn", "nhé", "phải", "sẽ", "vẫn", "cũng", "lại", "đã", "đang", "chưa", "không"}


def _brk_cost(texts: list[str], lw: list[str], no: set, j: int) -> float:
    """chi phí NGHĨA khi ngắt dòng ngay sau từ thứ j-1 (trước từ j)."""
    from ..v2m import vtext as VT
    a, b, raw = lw[j - 1], lw[j], texts[j - 1]
    c = 0.0
    if (j - 1) in no:
        c += 500
    if raw.endswith((".", "?", "!", "…")):
        c -= 60
    elif raw.endswith((",", ";", ":")):
        c -= 45
    elif a in VT.BIND_NEXT and a not in VT.SOFT_BIND:
        c += 60
    elif b in _CUE or b in VT.BREAK_BEFORE:
        c -= 12
    else:
        c += 28
    if b in ("nhau", "lắm", "nữa", "rồi", "đó", "này", "kia", "ấy"):     # từ đuôi bám từ trước
        c += 80
    if a in ("cả", "các", "những", "mọi", "mỗi", "từng", "một", "hai", "ba", "bốn", "mười", "trăm", "nghìn", "mới"):   # lượng từ bám danh từ sau
        c += 80
    if texts[j][:1].isupper() and not raw.endswith((",", ";", ":", ".", "?", "!")) and len(texts[j]) <= 6:
        c += 35                                                  # “bộ binh / Anh”, “quân / Phổ”: tên nước / tên riêng ngắn bám danh từ trước
    if b == "của" and j + 1 < len(texts) and texts[j + 1][:1].isupper():  # “của Wellington”: sở hữu tên riêng bám cụm trước
        c += 45
    return c


def _sub_lines(texts: list[str], keep: tuple[str, ...], meas=None, maxw: float = SUB_W) -> list[int]:
    """→ chỉ số từ KẾT THÚC mỗi dòng. Quy hoạch động ưu tiên NGHĨA hơn độ đều:
    ngắt sau dấu câu (thưởng lớn) > trước từ nối (thưởng) > giữa hai từ nội dung (phạt); cấm cắt từ ghép / tên riêng / số + đơn vị;
    không ngắt sau “của, các, những, một…”; dòng một từ bị phạt nặng; độ đều chỉ là tiêu chí phụ."""
    from ..v2m import draw as D, vtext as VT
    meas = meas or D.font("sub", 46).getlength
    SUB_W = maxw
    sp = meas(" ")
    wl = [meas(t) for t in texts]
    n = len(texts)
    no = VT._protected_pairs(texts, keep)
    lw = [VT._norm(t) for t in texts]
    INF = float("inf")
    best, prev = [0.0] + [INF] * n, [0] * (n + 1)
    for j in range(1, n + 1):
        width = -sp
        for i in range(j - 1, -1, -1):
            width += wl[i] + sp
            if width > SUB_W and j - i > 1:
                break
            if best[i] == INF:
                continue
            c = 40.0 + ((SUB_W - width) / SUB_W) ** 2 * 12
            if j - i == 1 and n > 1:
                c += 150                                   # dòng chỉ một từ
            if j < n:
                c += _brk_cost(texts, lw, no, j)
            if best[i] + c < best[j]:
                best[j], prev[j] = best[i] + c, i
    ends, j = [], n
    while j > 0:
        ends.append(j - 1); j = prev[j]
    return ends[::-1]


def _balance(texts: list[str], lo: int, hi: int, keep, meas, maxw: float) -> int | None:
    """trang 2 dòng: chọn lại chỗ ngắt duy nhất = nghĩa + CÂN DÒNG (phạt nặng dòng trên dài hơn dòng dưới — “trên nhiều dưới ít”).
    → chỉ số từ cuối dòng 1 (tuyệt đối) hoặc None nếu không có chỗ hợp lệ."""
    from ..v2m import vtext as VT
    seg = texts[lo:hi]
    no = VT._protected_pairs(seg, keep)
    lw = [VT._norm(t) for t in seg]
    best, arg = float("inf"), None
    for j in range(1, len(seg)):
        w1, w2 = meas(" ".join(seg[:j])), meas(" ".join(seg[j:]))
        if w1 > maxw or w2 > maxw:
            continue
        c = _brk_cost(seg, lw, no, j)
        c += 150 * (j == 1 or j == len(seg) - 1)
        d = (w1 - w2) / maxw
        c += 90 * abs(d) + (110 * d if d > 0 else 0)      # lệch dòng; dòng trên dài hơn dưới bị phạt thêm
        if c < best:
            best, arg = c, lo + j - 1
    return arg


def _split_long(texts, lo, hi, keep, meas, maxw) -> list[tuple[int, int]]:
    """vế dài hơn 2 dòng → các đoạn (lo, hi) mỗi đoạn ≤ 2 dòng, cắt ở chỗ nghĩa tốt nhất, các đoạn gần đều nhau."""
    from ..v2m import vtext as VT
    if len(_sub_lines(texts[lo:hi], keep, meas, maxw)) <= 2:
        return [(lo, hi)]
    seg = texts[lo:hi]
    no, lw = VT._protected_pairs(seg, keep), [VT._norm(t) for t in seg]
    tot = meas(" ".join(seg))
    best, arg = float("inf"), None
    for j in range(2, len(seg) - 1):
        w1 = meas(" ".join(seg[:j]))
        c = _brk_cost(seg, lw, no, j) + 60 * abs(w1 / tot - .5)
        if len(_sub_lines(seg[:j], keep, meas, maxw)) > 2:
            c += 200
        if c < best:
            best, arg = c, lo + j
    if arg is None:
        return [(lo, hi)]
    return _split_long(texts, lo, arg, keep, meas, maxw) + _split_long(texts, arg, hi, keep, meas, maxw)


def _sub_chunks(sent: dict, meas=None, maxw: float = SUB_W) -> list[list[dict]]:
    """chia câu thành trang ≤ 2 dòng theo NGHĨA, theo tầng:
    1) tách VẾ ở dấu câu (, ; : . ? !) → 2) ghép các vế liền nhau thành trang vừa ≤ 2 dòng (trang quá ngắn bị phạt, nên vế
    ngắn như “Còn bây giờ,” đi cùng vế sau) → 3) ngắt dòng trong trang bằng _sub_lines. Vế dài hơn 2 dòng mới phải cắt trang giữa vế.
    Từ cuối dòng 1 của trang 2 dòng mang "br"."""
    from ..v2m import draw as D
    ws = sent["words"]
    texts = [w["text"] for w in ws]
    if not texts:
        return []
    keep = _vi_keep(texts)
    meas = meas or D.font("sub", 46).getlength
    cl, a = [], 0                                         # vế: (đầu, cuối+1)
    for k, t in enumerate(texts):
        if t.endswith((",", ";", ":", ".", "?", "!", "…")) or k == len(texts) - 1:
            cl.append((a, k + 1)); a = k + 1
    C = len(cl)
    INF = float("inf")
    best, prev, lay = [0.0] + [INF] * C, [0] * (C + 1), {}
    for j in range(1, C + 1):
        for i in range(j - 1, -1, -1):
            lo, hi = cl[i][0], cl[j - 1][1]
            ends = [lo + e for e in _sub_lines(texts[lo:hi], keep, meas, maxw)]
            if len(ends) > 2 and j - i > 1:
                break
            width = meas(" ".join(texts[lo:hi]))
            c = 10.0 + (8 if width < maxw * 0.45 and C > 1 else 0) + (len(ends) - 2) * 4 * (len(ends) > 2)
            last = texts[hi - 1]
            if j < C:
                if last.endswith((":", ";")):
                    c -= 4                                # hết một ý lớn: sang trang đẹp
                if hi - cl[j - 1][0] <= 2 and j - 1 > i:
                    c += 6                                # đang giữa một chuỗi liệt kê ngắn (“nồi cơm, ấm siêu tốc”): đừng sang trang
            if best[i] + c < best[j]:
                best[j], prev[j], lay[j] = best[i] + c, i, ends
    groups, j = [], C
    while j > 0:
        groups.append((cl[prev[j]][0], lay[j])); j = prev[j]
    pages = []
    for lo, ends in groups[::-1]:
        if len(ends) > 2:                                # vế dài > 2 dòng: tách thành nhiều trang ở chỗ ngắt có NGHĨA nhất
            for a0, b0 in _split_long(texts, lo, ends[-1] + 1, keep, meas, maxw):
                e2 = [a0 + e for e in _sub_lines(texts[a0:b0], keep, meas, maxw)]
                if len(e2) == 2:
                    k = _balance(texts, a0, b0, keep, meas, maxw)
                    e2 = [k, e2[1]] if k is not None else e2
                pw = [dict(w) for w in ws[a0:b0]]
                if len(e2) == 2:
                    pw[e2[0] - a0]["br"] = True
                pages.append(pw)
            continue
        if len(ends) == 2:                               # trang 2 dòng: cân lại chỗ ngắt cho đều, đúng nghĩa
            k = _balance(texts, lo, ends[1] + 1, keep, meas, maxw)
            if k is not None:
                ends = [k, ends[1]]
        for q in range(0, len(ends), 2):                 # vế quá dài (> 2 dòng): mỗi trang 2 dòng
            a0 = lo if q == 0 else ends[q - 1] + 1
            pw = [dict(w) for w in ws[a0:ends[min(q + 1, len(ends) - 1)] + 1]]
            if q + 1 < len(ends):
                pw[ends[q] - a0]["br"] = True
            pages.append(pw)
    return pages


def _sub_layer(words: list[dict], start: float, end: float, lid: str) -> dict:
    spans = "".join(f'<span class="sw" data-t="{float(w["start"]) - start:.3f}">{_e(w["text"])}</span>' + ("<br>" if w.get("br") else " ")
                    for w in words)
    js = ("var ss=document.querySelector(sel).querySelectorAll('.sw');ss.forEach(function(s,i){var t=S+parseFloat(s.dataset.t);"
          "var t2=i+1<ss.length?S+parseFloat(ss[i+1].dataset.t):S+D;"
          f"gsap.set(s,{{color:'{FAINT}'}});tl.set(s,{{color:'#A97C45'}},t);tl.set(s,{{color:'{INK}'}},t2);}});")
    return {"id": lid, "type": "html", "start": start, "duration": max(0.3, end - start), "x": 0, "y": 0, "anchor": "top-left", "w": W, "h": H, "z": 40,
            "html": (f'<div style="position:absolute;left:96px;right:96px;top:{SUB_Y}px;font:700 46px Montserrat;line-height:1.3;'
                     f'color:{FAINT};text-align:center;white-space:nowrap">{spans}</div>'),
            "js": js, "enter": {"type": "fade", "dur": 0.12}}


# ---------------- ráp toàn bộ ----------------
def check_plan(plan: dict, sents: list) -> list[dict]:
    scs = plan.get("scenes") or []
    if not scs:
        raise PlanError("iso_plan.json chưa có cảnh nào")
    seen = []
    for k, sc in enumerate(scs):
        s = sc.get("s")
        if not s:
            raise PlanError(f"cảnh {k + 1}: thiếu “s” (các câu của cảnh)")
        seen += list(range(int(s[0]), int(s[-1]) + 1))
        if not (sc.get("art") or sc.get("list") or sc.get("panels")):
            raise PlanError(f"cảnh {k + 1}: cần “art” (hình isometric) hoặc “list” / “panels”")
    if seen != list(range(len(sents))):
        raise PlanError(f"các cảnh phải phủ đủ, liền nhau, đúng thứ tự mọi câu 0…{len(sents) - 1} (đang có {seen})")
    return scs


SFX_POOL = {"land": (["soft_00", "soft_01", "soft_02"], .22), "pop": (["pop_02", "pop_05", "pop_08"], .3),
            "tick": (["tick_00", "tick_01", "tick_02"], .16), "check": (["check_01", "check_03"], .32),
            "hit": (["hit_01", "hit_03"], .28), "whoosh": (["mgtrans_00", "mgtrans_02", "mgtrans_03"], .32)}


def _sfx_audio(ev: list, dur: float, plan: dict) -> list[dict]:
    """tiếng động theo hành động (kho SFX của app): cách nhau ≥ 0,12 s, tối đa 90 tiếng; plan "sfx": false để tắt."""
    if plan.get("sfx") is False:
        return []
    out, last, n = [], -9.0, 0
    for t, kind in sorted(ev):
        if t < 0 or t > dur - .2 or t - last < .12 or n >= 90:
            continue
        names, vol = SFX_POOL[kind]
        f = ROOT / "assets" / "sfx" / f"{names[n % len(names)]}.wav"
        if f.exists():
            out.append({"src": str(f), "start": round(t, 3), "volume": vol * float(plan.get("sfx_volume", 1))})
            last, n = t, n + 1
    return out


# ---------------- chế độ PHIM HOẠT HÌNH: film.js (Claude viết) trên filmkit ----------------
FILM_FONTS = FONTS + [{"family": "Be Vietnam Pro", "file": str(ROOT / "assets/fonts/BeVietnamPro-Bold.ttf"), "weight": "700"},
                      {"family": "Be Vietnam Pro", "file": str(ROOT / "assets/fonts/BeVietnamPro-ExtraBold.ttf"), "weight": "800"},
                      {"family": "Baloo 2", "file": str(ROOT / "assets/fonts/Baloo2-ExtraBold.ttf"), "weight": "800"},
                      {"family": "Playfair Display", "file": str(ROOT / "assets/fonts/PlayfairDisplay-ExtraBold.ttf"), "weight": "800"}]


def _node() -> str | None:
    import shutil
    for c in (shutil.which("node"), str(Path.home() / "Library/Application Support/C-Cut/tools/node/bin/node")):
        if c and Path(c).exists():
            return c
    return None


def _cue(sents: list, dur: float) -> dict:
    return {"dur": dur, "sents": [{"s": s["start"], "e": s["end"], "text": s["text"]} for s in sents],
            "words": [{"w": w["text"], "t": float(w["start"]), "e": float(w["end"])} for s in sents for w in s["words"]]}


_EU = r"napoleon|napoléon|na-pô-lê-ông|bonaparte|pháp|france|french|châu âu|europe|european|waterloo|phổ|prussia|nước nga|quân nga|russia|anh quốc|nước anh|quân anh|britain|british|england|english|nước áo|quân áo|austria|bourbon|thực dân"
_WAR = r"chiến|trận|quân|lính|binh|giặc|đánh|xâm lược|khởi nghĩa|war|battle|army|soldier|troops|invasion|fight"
# đồ nghề gắn với MỘT thời / MỘT nước: chỉ được dùng khi kịch bản thật sự nói tới — tránh vẽ lính Napoleon cho chuyện lịch sử Việt Nam / chuyện gia đình
_ERA = [
    (r"\bP\.napoleon\(", r"napoleon|napoléon|na-pô-lê-ông|bonaparte", "P.napoleon (Napoleon)"),
    (r"\bP\.paris\(", r"paris|pa-ri|pháp|france", "P.paris (phố Paris)"),
    (r"\bP\.soldier\(", _EU, "P.soldier (lính Âu thế kỷ 18–19)"),
    (r"\bP\.flag\([^)]*['\"](?:fr|bourbon)['\"]", r"pháp|france|french|bourbon|napoleon|bonaparte|thực dân", "cờ Pháp"),
    (r"\bP\.flag\([^)]*['\"]uk['\"]", r"anh quốc|nước anh|quân anh|người anh|đế quốc anh|vương quốc anh|britain|british|england|english|\buk\b", "cờ Anh"),
    (r"\bP\.flag\([^)]*['\"]prussia['\"]", r"phổ|prussia|đức|germany", "cờ Phổ"),
    (r"\bP\.flag\([^)]*['\"]austria['\"]", r"nước áo|quân áo|đế quốc áo|áo-hung|austria", "cờ Áo"),
    (r"\bP\.flag\([^)]*['\"]russia['\"]", r"\bnga\b|russia", "cờ Nga"),
    (r"\bP\.flag\([^)]*['\"]vn['\"]", r"việt nam|viet nam|vietnam|tổ quốc|quốc kỳ", "cờ Việt Nam"),
    (r"\bP\.(?:rider|cannon)\(", _WAR, "P.rider / P.cannon (kỵ binh, đại bác)"),
]


def _check_era(src: str, text: str):
    low = text.lower()
    bad = [name for use, need, name in _ERA if re.search(use, src) and not re.search(need, low)]
    if bad:
        raise PlanError("film.js dùng đồ nghề KHÔNG khớp nội dung kịch bản: " + ", ".join(bad)
                        + ". Kịch bản không nói tới nước / thời / chiến tranh đó. Nhân vật, trang phục, cờ, nhà cửa phải đúng thời đại,"
                          " đất nước và đề tài của kịch bản — dùng P.person / P.crowd (chọn hat, dress, màu áo theo chuyện),"
                          " P.flag(x,0,s,'plain',{color,text}) hoặc tự vẽ bằng P.poly / P.cut.")


def check_film(pdir: Path, sents: list, dur: float) -> str:
    """kiểm film.js: cú pháp (node --check) + mọi K.at("…") / K.end("…") phải có trong lời đọc."""
    src = (pdir / "film.js").read_text(encoding="utf-8")
    if "FILM(" not in src:
        raise PlanError("film.js phải gọi FILM(function (K) { …; return function (t) { … }; })")
    if re.search(r"Math\.random|Date\.now|new Date|performance\.now", src):
        raise PlanError("film.js phải tất định theo t: không dùng Math.random / Date / performance (dùng K.hash(n))")
    nd = _node()
    if nd:
        import subprocess
        r = subprocess.run([nd, "--check", str(pdir / "film.js")], capture_output=True, text=True)
        if r.returncode:
            raise PlanError("film.js lỗi cú pháp:\n" + (r.stderr or r.stdout)[-900:])
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
            json.dump(_cue(sents, dur), f, ensure_ascii=False)
        r = subprocess.run([nd, str(ROOT / "assets" / "iso" / "filmcheck.js"), str(ROOT / "assets" / "iso"), str(pdir / "film.js"), f.name],
                           capture_output=True, text=True, timeout=120)
        Path(f.name).unlink(missing_ok=True)
        if r.returncode:
            raise PlanError("film.js lỗi khi chạy thử:\n" + (r.stdout + r.stderr)[-1200:])
    _check_era(src, " ".join(s["text"] for s in sents))
    words = [w for s in sents for w in s["words"]]
    for m in re.finditer(r"\bK\.(?:at|end)\(\s*(['\"])(.+?)\1", src):
        _at(m.group(2), words, 0.0, 0.0)
    return src


FILM_SUB = {"size": 46, "maxw": 880, "top": 1540}
_bfont = None


def _film_meas(t: str) -> float:
    global _bfont
    if _bfont is None:
        from PIL import ImageFont
        _bfont = ImageFont.truetype(str(ROOT / "assets/fonts/BeVietnamPro-Bold.ttf"), FILM_SUB["size"])
    return _bfont.getlength(t) + 2


def _sub_film(words: list[dict], start: float, end: float, lid: str) -> dict:
    """phụ đề phim (học cách của các phim mẫu): cả trang hiện yên trên dải giấy sáng ở vùng an toàn dưới, chữ mực đậm,
    không tô từng từ — mắt người xem dành cho hình; ý nhấn đã nằm trong thế giới (chữ in trên mặt đất)."""
    sz = FILM_SUB["size"]
    txt = "".join(_e(w["text"]) + ("<br>" if w.get("br") else " ") for w in words).strip()
    return {"id": lid, "type": "html", "start": start, "duration": max(0.3, end - start), "x": 0, "y": 0, "anchor": "top-left", "w": W, "h": H, "z": 40,
            "html": (f'<div style="position:absolute;left:0;right:0;top:{FILM_SUB["top"]}px;text-align:center">'
                     f'<span style="display:inline-block;padding:14px 30px 16px;border-radius:10px;background:rgba(250,245,236,.92);'
                     f'box-shadow:0 6px 0 rgba(30,18,10,.22);font:700 {sz}px \'Be Vietnam Pro\';line-height:1.36;color:#2B211A;white-space:nowrap">{txt}</span></div>'),
            "js": "", "enter": {"type": "fade", "dur": 0.15}}


def spec_film(pdir: Path, out: Path | None = None) -> dict:
    sents, dur = load_voice(pdir)
    src = check_film(pdir, sents, dur)
    meta = json.loads((pdir / "film.json").read_text(encoding="utf-8")) if (pdir / "film.json").exists() else {}
    cue = _cue(sents, dur)
    eng = "".join(f"<script>{(ROOT / 'assets' / 'iso' / f).read_text(encoding='utf-8')}</script>" for f in ("lemo_engine.js", "vnmap.js", "filmkit.js", "paperkit.js"))
    js = ("var draw=FILMRUN(document.querySelector(sel).querySelector('canvas'),"
          + json.dumps(cue, ensure_ascii=False, separators=(",", ":")) + ");"
          "var P={_t:0};Object.defineProperty(P,'t',{get:function(){return this._t},set:function(v){this._t=v;draw(v)}});"
          "draw(0);tl.to(P,{t:D,duration:D,ease:'none'},S);")
    film = {"id": "film", "type": "html", "start": 0, "duration": dur, "x": 0, "y": 0, "anchor": "top-left", "w": W, "h": H, "z": 1,
            "html": f'<canvas width="{W}" height="{H}" style="position:absolute;left:0;top:0;width:{W}px;height:{H}px"></canvas>'
                    + eng + f"<script>{src}</script>", "js": js}
    subs = []
    for i, s in enumerate(sents):
        pages = _sub_chunks(s, _film_meas, FILM_SUB["maxw"])
        for pi, pw in enumerate(pages):
            ps = float(pw[0]["start"]) - 0.12
            pe = float(pages[pi + 1][0]["start"]) - 0.12 if pi + 1 < len(pages) else (sents[i + 1]["start"] - 0.12 if i + 1 < len(sents) else dur)
            ps, pe = max(0.0, ps), min(dur, pe)
            subs.append(_sub_film(pw, ps, pe, f"sub{i}_{pi}"))
    for L in subs:
        L["html"] = re.sub(r"<(div|span) ", r"<\1 data-layout-allow-overflow data-layout-allow-occlusion data-layout-allow-overlap ", L["html"])
    ev = []
    for e in meta.get("sfx") or []:                 # [["cụm từ" | giây, "pop|land|tick|check|hit|whoosh"], …]
        try:
            t = float(e[0]) if isinstance(e[0], (int, float)) else _at(e[0], [w for s in sents for w in s["words"]], 0.0, 0.0) + 0.1
        except PlanError:
            raise PlanError(f"film.json sfx: không thấy “{e[0]}” trong lời đọc")
        if e[1] not in SFX_POOL:
            raise PlanError(f"film.json sfx: kiểu “{e[1]}” không có (chỉ {', '.join(SFX_POOL)})")
        ev.append((t + float(e[2] if len(e) > 2 else 0), e[1]))
    audio = [{"src": str(pdir / "voice.wav"), "start": 0, "volume": 1}] + _sfx_audio(ev, dur, meta)
    mus = pdir / "assets_web" / "m_iso.mp3"
    if mus.exists():
        audio.append({"src": str(mus), "start": 0, "volume": float(meta.get("music_volume", 0.16))})
    return {"width": W, "height": H, "fps": FPS, "duration": dur, "background": "#120E1C", "fonts": FILM_FONTS,
            "output": {"path": str(out or (pdir / "iso_9x16.mp4")), "format": "mp4"}, "audio": audio,
            "scenes": [{"id": "film", "start": 0, "duration": dur, "layers": [film]},
                       {"id": "subs", "start": 0, "duration": dur, "layers": [{**L, "z": 40} for L in subs]}]}


def spec(pdir: Path, plan: dict | None = None, out: Path | None = None) -> dict:
    pdir = Path(pdir)
    if plan is None and (pdir / "film.js").exists():
        return spec_film(pdir, out)
    plan = plan or json.loads((pdir / "iso_plan.json").read_text(encoding="utf-8"))
    sents, dur = load_voice(pdir)
    scs = check_plan(plan, sents)
    from . import scene3d as S3
    eng = "".join(f"<script>{(ROOT / 'assets' / 'iso' / f).read_text(encoding='utf-8')}</script>" for f in ("lemo_engine.js", "stage.js"))
    layers_bg = [{"id": "chrome", "type": "html", "start": 0, "duration": dur, "x": 0, "y": 0, "anchor": "top-left", "w": W, "h": H, "z": 1,
                  "html": _chrome(plan) + eng}]
    enters, pt = [], None                       # kiểu vào cảnh: rise (dựng lên) · push (zoom xuyên từ cảnh trước) · pan (lia ngang) · cut
    for k, sc in enumerate(scs):
        key = json.dumps([sc.get("kicker"), sc.get("title"), sc.get("num")], ensure_ascii=False)
        e = sc.get("trans") if sc.get("trans") in S3.ENTERS else None
        if not sc.get("art"):
            e = "rise"
        elif e is None:
            e = "rise" if k == 0 or not scs[k - 1].get("art") else ("pan" if key == pt else "push")
        enters.append(e); pt = key
    scenes, prev_title, sfx = [], None, []
    for k, sc in enumerate(scs):
        a, b = int(sc["s"][0]), int(sc["s"][-1])
        s0 = 0.0 if k == 0 else max(0.0, sents[a]["start"] - 0.25)
        s1 = dur if k == len(scs) - 1 else max(s0 + 0.5, sents[int(scs[k + 1]["s"][0])]["start"] - 0.25)
        words = [w for i in range(a, b + 1) for w in sents[i]["words"]]
        words = [{**w, "start": float(w["start"])} for w in words]
        key = json.dumps([sc.get("kicker"), sc.get("title"), sc.get("num")], ensure_ascii=False)
        again = key == prev_title
        prev_title = key
        th, tjs = _title(sc, again)
        body, js = [th, _tabs(plan, sc.get("tab"))], [tjs]
        anchors = {}
        if sc.get("art"):
            nx = enters[k + 1] if k + 1 < len(scs) and scs[k + 1].get("art") and enters[k + 1] in ("push", "pan") else "none"
            try:
                SC = S3.scene(sc, lambda v, d: _at(v, words, s0, d), 0.35 if again else 0.55, enters[k], nx, s1 - s0)
            except S3.PlanErr as e:
                raise PlanError(f"cảnh {k + 1}: {e}")
            sfx += S3.sfx_events(SC, s0)
            body.insert(0, f'<canvas class="st" width="{S3.CV_W}" height="{S3.CV_H}" style="position:absolute;left:0;top:{S3.CV_Y}px;'
                        f'width:{S3.CV_W}px;height:{S3.CV_H}px;-webkit-mask-image:linear-gradient(#0000 0,#000 50px,#000 calc(100% - 50px),#0000 100%)"></canvas>')
            js.append("var draw=ISOSTAGE(r.querySelector('canvas.st')," + json.dumps(SC, ensure_ascii=False, separators=(",", ":")) + ");"
                      "var P={_t:0};Object.defineProperty(P,'t',{get:function(){return this._t},set:function(v){this._t=v;draw(v)}});"
                      "draw(0);tl.to(P,{t:D,duration:D,ease:'none'},S);")
        for f in (_list, _panels):
            h, j = f(sc, words, s0)
            body.append(h); js.append(j)
        if sc.get("panels"):
            js.append(ART_JS)
        h, j = _chips(sc, words, s0); body.append(h); js.append(j)
        if not sc.get("art"):
            h, j = _callouts(sc, anchors, words, s0); body.append(h); js.append(j)
        if sc.get("art") or sc.get("panels"):
            body.append(f'<div style="position:absolute;left:0;right:0;top:1312px;text-align:center;font:600 19px Montserrat;letter-spacing:.14em;'
                        f'color:#A89784">{_e(plan.get("art_label", "HÌNH MINH HỌA"))}</div>')
        lay = [{"id": f"sc{k}", "type": "html", "start": 0, "duration": s1 - s0, "x": 0, "y": 0, "anchor": "top-left", "w": W, "h": H, "z": 10,
                "html": f'<div class="iso" style="position:absolute;inset:0">{"".join(body)}</div>',
                "js": "var r=document.querySelector(sel);" + "".join(js),
                "enter": {"type": "fade" if not again and enters[k] in ("rise", "cut") else "none", "dur": 0.25}}]
        for i in range(a, b + 1):
            nxt = _sub_chunks(sents[i])
            for pi, pw in enumerate(nxt):
                ps = float(pw[0]["start"]) - 0.12
                pe = float(nxt[pi + 1][0]["start"]) - 0.12 if pi + 1 < len(nxt) else (
                    sents[i + 1]["start"] - 0.12 if i + 1 < len(sents) else dur)
                L = _sub_layer(pw, ps, pe, f"sub{i}_{pi}")
                a0, e0 = max(ps, s0), min(pe, s1)       # trang trước kết thúc ĐÚNG lúc trang sau bắt đầu: không chồng chữ
                L["start"], L["duration"] = a0 - s0, max(0.3, e0 - a0)
                lay.append(L)
        scenes.append({"id": f"s{k}", "start": s0, "duration": s1 - s0, "layers": lay})
    for sc in scenes:                      # bố cục do khuôn trang cố định quyết định (chữ chồng nét vẽ / tràn khung là chủ ý) → báo checker bỏ qua
        for L in sc["layers"]:
            L["html"] = re.sub(r"<(div|span) ", r"<\1 data-layout-allow-overflow data-layout-allow-occlusion data-layout-allow-overlap ", L["html"])
    audio = [{"src": str(pdir / "voice.wav"), "start": 0, "volume": 1}] + _sfx_audio(sfx, dur, plan)
    mus = pdir / "assets_web" / "m_iso.mp3"
    if mus.exists():
        audio.append({"src": str(mus), "start": 0, "volume": float(plan.get("music_volume", 0.16))})
    return {"width": W, "height": H, "fps": FPS, "duration": dur, "background": BG, "fonts": FONTS,
            "output": {"path": str(out or (pdir / "iso_9x16.mp4")), "format": "mp4"}, "audio": audio,
            "scenes": [{"id": "bg", "start": 0, "duration": dur, "layers": layers_bg}] + scenes}
