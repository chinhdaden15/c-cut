"""Bộ khung dựng sẵn cho Voice to Motion — một builder, tự xuất bố cục dọc 9:16 và ngang 16:9.

Claude chỉ cần: chia cảnh theo lời → gọi các khối có sẵn (tiêu đề, câu dẫn, icon, thẻ, số liệu, so sánh, danh sách,
trích dẫn, ảnh, biểu đồ, bản đồ + callout/tuyến) với mốc từ transcript. Vị trí, cỡ chữ, căn lề, hiệu ứng vào/ra,
camera bản đồ được kit tính theo từng tỷ lệ (Frame) — KHÔNG hard-code toạ độ.

    from thagent.v2m.kit import build
    def content(K):
        s = K.scene(0, K.find("tuy nhiên"), "mở đầu")
        s.title("GIÁ VÀNG\\nTĂNG TRỞ LẠI", K.find("giá vàng"), hl="TĂNG TRỞ LẠI")
        s.icons([("dollar", "Đồng đô la", K.find("đô la")), ("bank", "Lãi suất", K.find("lãi suất"))])
        ...
    build(__file__, content)          # → timeline_9x16.json + timeline_16x9.json

Mốc thời gian: K.find("cụm từ", after=giây) = giây bắt đầu nói cụm đó (bỏ dấu câu, không phân biệt hoa thường).
"""
from __future__ import annotations

import json
import os
import re
import sys
import unicodedata
from pathlib import Path

from .layout import Frame
from .render import geo_xy

# ---------------- bộ màu (theme) ----------------
THEMES = {
    # tin tức, tài chính, công nghệ, bản đồ — nền tối
    "dark": {"bg": "#0E1420", "bg2": "#141B2B", "glow": "#1E2A44", "text": "#FFFFFF", "muted": "#8E97A8", "accent": "#F2C14E",
             "alt": "#F0504A", "good": "#2FBF71", "panel": "#1A2232", "ink_on_accent": "#3A2805", "deco": ["dots", "dashes"],
             "deco_color": "#4A5470", "land": "#1B2534", "border": "#33445C"},
    # sức khỏe, giáo dục, đời sống, làm đẹp — nền sáng ấm
    "warm": {"bg": "#F5EFE4", "bg2": "#EADFCB", "glow": "#FFF8EC", "text": "#23302B", "muted": "#7C7A70", "accent": "#B5462E",
             "alt": "#2F6B57", "good": "#2F6B57", "panel": "#FFFFFF", "ink_on_accent": "#FFFFFF", "deco": ["dots", "dashes"],
             "deco_color": "#A99C84", "land": "#E3D8C4", "border": "#B9AA8E"},
    # bất động sản, hạ tầng, giao thông — xanh đêm + vàng/cyan
    "map": {"bg": "#0A1626", "bg2": "#0B1A2D", "glow": "#10233A", "text": "#FFFFFF", "muted": "#9FB0C6", "accent": "#F5C443",
            "alt": "#33D1E0", "good": "#3CC57E", "panel": "#12233A", "ink_on_accent": "#2A1E02", "deco": [],
            "deco_color": "#2A3F5A", "land": "#182A3E", "border": "#46607F"},
}

# màu tô quốc gia: đậm vừa, khác hẳn nhau (kể cả nước liền kề), đủ tương phản với tên trắng có viền tối.
# Gán theo thứ tự xuất hiện → cùng nội dung thì dọc và ngang cùng màu. Ghi đè: K.colors["VNM"] = "#…"
COUNTRY_COLORS = ["#C98A1B", "#2B8A9E", "#B4543A", "#4F6FC4", "#3D8F5F", "#8A55B0", "#A8743A", "#2F7D86"]

_I3D = {"lightbulb-on": "light bulb", "lightbulb": "light bulb", "document": "page facing up", "microphone": "microphone", "video-camera": "video camera",
        "laptop": "laptop", "smartphone": "mobile phone", "download": "inbox tray", "scissors": "scissors",
        "check": "check mark", "film": "clapper board", "money": "money", "clock": "clock", "rocket": "rocket", "star": "star", "heart": "heart"}


def FT_visible_label(text) -> bool:
    """nhãn ảnh có hiện trên video không (nhãn “Hình ảnh minh hoạ / thực tế” đang ẩn; nhãn riêng như “Ảnh chụp trang …” hiện)."""
    try:
        from .render import FT_visible
        return bool(FT_visible(text))
    except Exception:
        return True


def cv2_read_size(p) -> tuple[int, int]:
    import cv2
    im = cv2.imread(str(p), cv2.IMREAD_UNCHANGED)
    return im.shape[:2]


def to3d(name: str) -> str:
    """icon phẳng → icon 3D cùng nghĩa trong kho chung (nếu có); không có thì giữ icon phẳng."""
    if name.startswith("3d:"):
        return name
    if any(k in name for k in ("money", "cash", "dollar", "bill", "coins", "wallet")):
        return "3d:f-dollar-banknote"                         # tiền = xấp tiền (gu người dùng), không túi / ví / tờ phẳng
    try:
        from .. import icons3d as I
        q = _I3D.get(name, name.replace("-", " "))
        hit = I.find(q, 1)
        ok = hit and all(w in (hit[0]["id"] + " " + hit[0]["title"].lower()) for w in q.split())   # chỉ nhận khi khớp đủ nghĩa
        return f"3d:{hit[0]['id']}" if ok else name
    except Exception:
        return name

SIZES = {"xl": (140, 112), "l": (112, 92), "m": (84, 64), "s": (58, 48)}     # (dọc, ngang) cỡ tiêu đề


def fit_size(text: str, role: str, size: float, max_w: float, floor: float = 0.45) -> int:
    """thu cỡ chữ tới khi dòng dài nhất (theo \n) vừa max_w; không nhỏ hơn floor × cỡ gốc."""
    from . import draw as D
    s = float(size)
    while s > size * floor:
        if max(D.font(role, int(s)).getlength(l) for l in text.split("\n")) <= max_w:
            break
        s -= 2
    return int(s)


def _dim_vua(f: Path, tu: float = 0.0) -> float:
    """độ tối (âm = làm sáng) để ảnh nền sáng vừa mắt: ảnh tối / cũ được nâng lên, ảnh chói hạ nhẹ. Chữ đọc rõ nhờ quầng dịu sau chữ, không phải nhờ phủ tối cả ảnh."""
    import cv2
    import numpy as np
    try:
        if _is_video(str(f)):
            c, ds = cv2.VideoCapture(str(f)), []
            for x in (.3, .8, 1.8, 2.8):                             # cảnh quay đổi sáng tối theo thời gian: xét vài khung
                c.set(cv2.CAP_PROP_POS_MSEC, (tu + x) * 1000); ok, im = c.read()
                if ok:
                    ds.append(cv2.resize(im, (64, 64), interpolation=cv2.INTER_AREA))
            c.release()
            if not ds:
                return .1
            im = np.vstack(ds)
        else:
            im = cv2.imread(str(f))
        g = cv2.cvtColor(im if _is_video(str(f)) else cv2.resize(im, (64, 64), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
        m, sang = float(g.mean()) / 255, max(float(np.percentile(q, 96)) for q in np.array_split(g, max(1, len(g) // 64))) / 255
    except Exception:
        return .1
    return round(1 - min(1.3, max(1.0, .95 / max(sang, .05)), max(.78, .43 / max(m, .05))), 2)      # ảnh tối mà có mảng sáng gắt: nâng vừa đủ, không cháy trắng


def _go_nen(html: str) -> str:
    """cảnh Claude tự viết hay tự phủ một lớp nền tối kín khung ở thẻ ngoài cùng → ảnh thật phía sau xám bệt / mất nền của kho kiểu. Gỡ lớp đó (nền sáng thì giữ: chữ trong cảnh đang viết cho nền sáng)."""
    m = re.match(r"\s*<[a-z]+[^>]*?style=([\"'])(.*?)\1", html, re.S)
    if not m or not re.search(r"inset\s*:\s*0|width\s*:\s*100%[^\"']*height\s*:\s*100%", m[2]):
        return html
    b = re.search(r"(?:^|;)\s*background(?:-color)?\s*:\s*([^;]+)", m[2])
    if not b or "url(" in b[1]:
        return html
    mau = [tuple(int(x[i:i + 2], 16) for i in (0, 2, 4)) for x in re.findall(r"#([0-9a-fA-F]{6})", b[1])]
    mau += [tuple(int(c * 2, 16) for c in x) for x in re.findall(r"#([0-9a-fA-F]{3})(?![0-9a-fA-F])", b[1])]
    mau += [tuple(float(v) for v in re.split(r"[ ,/]+", x.strip())[:3]) for x in re.findall(r"rgba?\(([^)]+)\)", b[1])]
    if not mau or max(.2126 * r + .7152 * g + .0722 * b_ for r, g, b_ in mau) > 70:
        return html
    a = m.start(2)
    return html[:a + b.start()] + html[a + b.end():]


def _go_nen_css(html: str, css: str) -> str:
    """như _go_nen, khi lớp phủ tối nằm trong <style> của thẻ ngoài cùng (.wrap.sc{background:linear-gradient(rgba(12,17,32,.86)…)})."""
    if not css:
        return css
    # lớp phủ riêng kín khung (.shade{position:absolute;inset:0;background:linear-gradient(rgba(12,17,32,.86)…)}): cũng gỡ, chỉ khi là màu trong mờ
    def phu_rieng(x):
        r = x[2]
        if not re.search(r"position\s*:\s*absolute", r) or not re.search(r"inset\s*:\s*0", r) or re.search(r"rgb\(|#[0-9a-fA-F]{3}", r) or "rgba(" not in r:
            return x[0]
        moi = _go_nen("<i style='" + r.replace("'", '"') + "'>")
        return x[1] + "{" + moi[len("<i style='"):-2] + "}"
    css = re.sub(r"([^{}]+)\{([^{}]*)\}", phu_rieng, css)
    m = re.match(r"\s*<[a-z]+[^>]*?class=([\"']?)([^\"'>]+)\1", html)
    if not m:
        return css
    lop = m[2].split()
    luat = [(x, k) for x in re.finditer(r"([^{}]+)\{([^{}]*)\}", css) for k in [re.fullmatch(r"\s*((?:\.[\w-]+)+)\s*", x[1])] if k and set(k[1].strip(".").split(".")) <= set(lop)]
    phu = " ".join(x[2] for x, _ in luat) + ";" + (re.search(r"style=([\"'])(.*?)\1", html[:html.find(">") + 1], re.S) or ["", "", ""])[2]
    if not re.search(r"inset\s*:\s*0|width\s*:\s*100%", phu):
        return css
    for x, _ in reversed(luat):
        gia = "<i style='inset:0;" + x[2].replace("'", '"') + "'>"
        moi = _go_nen(gia)
        if moi != gia:
            css = css[:x.start(2)] + moi[len("<i style='inset:0;"):-2] + css[x.end(2):]
    return css


def _chi_chu(p: dict) -> bool:
    """cảnh tự viết chỉ có mấy dòng chữ (không hình, không khối) — việc của m_words / m_title / m_number, vốn có cụm chữ sát và kiểu của kho."""
    s = str(p.get("html") or "") + str(p.get("css") or "")
    return bool(s.strip()) and not re.search(r"<(svg|img|video|canvas)|border(?!-box)|background(?!-clip)(?!\s*:\s*(none|transparent))|box-shadow|clip-path", s)


_MAT: dict = {}


def _mat_goc(f: Path, tu: float, dai: float):
    """khuôn mặt trong ảnh / vài mốc của video: (rộng, cao, [[[x, y, rộng, cao] 0..1 theo ảnh gốc, to trước]…] mỗi mốc một danh sách)."""
    khoa = (str(f), round(tu, 1), round(dai, 1))
    if khoa in _MAT:
        return _MAT[khoa]
    w = h = 0
    ra = []
    try:
        import cv2
        import mediapipe as mp
        from .. import imgio
        anh = []
        if _is_video(str(f)):
            c = cv2.VideoCapture(str(f))
            for i in range(5):
                c.set(cv2.CAP_PROP_POS_MSEC, (tu + dai * (i + .5) / 5) * 1000)
                ok, im = c.read()
                if ok:
                    anh.append(im)
            c.release()
        else:
            anh = [imgio.imread(f)]
        with mp.solutions.face_detection.FaceDetection(model_selection=1, min_detection_confidence=0.5) as fd:
            for im in anh:
                h, w = im.shape[:2]
                def tim(x):
                    return [[b.xmin, b.ymin, b.width, b.height] for b in (d.location_data.relative_bounding_box for d in fd.process(cv2.cvtColor(x, cv2.COLOR_BGR2RGB)).detections or [])]
                bs = tim(im)
                if not bs:                                  # người nằm: mặt xoay ngang; phòng tối: mặt chìm → xoay ảnh, kéo sáng rồi dò lại (bỏ khung quá nhỏ: hay nhận nhầm đồ vật)
                    g = cv2.createCLAHE(3.0, (8, 8)).apply(cv2.normalize(im.max(2), None, 0, 255, cv2.NORM_MINMAX))
                    for x_ in (cv2.cvtColor(g, cv2.COLOR_GRAY2BGR), im):
                        bs = bs or (tim(x_) if x_ is not im else [])
                        bs = bs or [[y, 1 - x - a, b, a] for x, y, a, b in tim(cv2.rotate(x_, cv2.ROTATE_90_CLOCKWISE))]
                        bs = bs or [[1 - y - b, x, b, a] for x, y, a, b in tim(cv2.rotate(x_, cv2.ROTATE_90_COUNTERCLOCKWISE))]
                        bs = [b for b in bs if b[2] * b[3] > .012]
                ra.append(sorted(bs, key=lambda b: -b[2] * b[3]))
    except Exception:
        pass
    _MAT[khoa] = (w, h, ra)
    return _MAT[khoa]


def _tam_mat(f: Path, tu: float, dai: float, W: int, H: int, ben=None, z: float = 1.0) -> list[float] | None:
    """tâm cắt ảnh nền [x, y] 0..1 theo ảnh gốc: ảnh ngang đưa vào khung dọc (hoặc ngược lại) mà cắt giữa làm mất mặt người → dời khung cắt VỪA ĐỦ để thấy trọn mặt
    (mặt nằm lệch một bên, bên kia còn chỗ cho chữ). ben = 0..1: chỗ khuôn mặt của ảnh trước trong cùng cảnh → giữ mặt cùng một bên.
    z = độ phóng lớn nhất của ảnh (phóng chậm): mặt vẫn phải lọt khung lúc đó. None = cắt giữa đã thấy trọn mặt, hoặc ảnh không có người."""
    w, h, ds = _mat_goc(f, tu, dai)
    ds = [b for b in ds if b]
    if not w or len(ds) * 2 < len(_mat_goc(f, tu, dai)[2]) or not ds:
        return None
    k = max(W / w, H / h) * z
    thay = [min(1, W / (w * k)), min(1, H / (h * k))]                       # phần ảnh còn thấy theo mỗi chiều
    tam = [.5, .5]
    for c in (0, 1):
        if thay[c] > .97:
            continue
        doan = []
        for bs in ds:
            to = [b for b in bs if b[2] * b[3] > .35 * bs[0][2] * bs[0][3]]              # những mặt cỡ ngang nhau
            a, z = min(b[c] for b in to), max(b[c] + b[c + 2] for b in to)
            if z - a > thay[c] * .9:                                        # không đủ chỗ cho tất cả → theo mặt to nhất
                a, z = bs[0][c], bs[0][c] + bs[0][c + 2]
            le = (z - a) * (.12 if c == 0 else .35)
            doan.append((a - le, z + le))
        a, z = (sorted(d[i] for d in doan)[len(doan) // 2] for i in (0, 1))
        thap, cao = z - thay[c] / 2, a + thay[c] / 2                        # tâm cắt trong khoảng này thì thấy trọn mặt
        if thap > cao:
            thap = cao = (a + z) / 2
        muon = (a + z) / 2 - (ben - .5) * thay[c] if ben is not None and c == 0 else .5
        tam[c] = round(min(max(min(max(muon, thap), cao), thay[c] / 2), 1 - thay[c] / 2), 3)
    return None if tam == [.5, .5] else tam


def _phong(o: dict) -> tuple[float, float, float]:
    """độ phóng của ảnh nền phóng chậm: đầu, cuối, giữa (video không phóng)."""
    a, b = (o["kb"]["z"][0], o["kb"]["z"][-1]) if o.get("type") == "image" and o.get("kb") else (1.0, 1.0)
    return a, b, (a + b) / 2


def _mat_nen(f: Path, tu: float, dai: float, W: int, H: int, tam=None, z: float = 1.0) -> list[list[float]]:
    """các khuôn mặt trong ảnh / video nền, toạ độ 0..1 theo khung hình (nền phủ kín khung, cắt quanh `tam`) — để tiêu đề không đè lên mặt."""
    w, h, ds = _mat_goc(f, tu, dai)
    if not w:
        return []
    k = max(W / w, H / h) * z
    lui = [min(max(c * n * k - N / 2, 0), n * k - N) for c, n, N in zip(tam or (.5, .5), (w, h), (W, H))]
    ra = []
    for b in (b for bs in ds for b in bs):
        x, y = (b[0] * w * k - lui[0]) / W, (b[1] * h * k - lui[1]) / H
        bw, bh = b[2] * w * k / W, b[3] * h * k / H
        if bw * W > .025 * W and -.1 < x < 1 and -.1 < y < 1:
            ra.append([round(v, 3) for v in (x - .12 * bw, y - .4 * bh, x + 1.12 * bw, y + 1.12 * bh)])      # gồm cả trán, tóc
    return ra


def _dim_ban_do(f: Path) -> float:
    """bản đồ tông tối in ra xỉn: nâng sáng (âm = sáng hơn); bản đồ sáng / ảnh vệ tinh sáng sẵn thì giữ."""
    import cv2
    im = cv2.imread(str(f))
    if im is None:
        return 0.0
    m = float(cv2.resize(im, (64, 64), interpolation=cv2.INTER_AREA).max(2).mean()) / 255
    return round(1 - min(1.6, max(1.0, .42 / max(m, .05))), 2)


def _is_video(src: str) -> bool:
    return str(src).lower().endswith((".mp4", ".mov", ".m4v", ".webm", ".mkv"))


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFC", s.lower())
    return re.sub(r"[^\w\s]", "", s).strip()


def _dark_bg(bg) -> bool:
    """nền cảnh tối (cảnh logo / nền giữ nguyên) → phụ đề phải chữ sáng."""
    if not bg:
        return False
    if bg.get("style") in ("charcoal", "spot", "gradient", "dots") and bg.get("keep"):
        return True
    c = str(bg.get("color2") or bg.get("color") or "")
    if c.startswith("#") and len(c) == 7:
        r, g, b = (int(c[i:i + 2], 16) for i in (1, 3, 5))
        return 0.2126 * r + 0.7152 * g + 0.0722 * b < 110
    return bg.get("style") == "charcoal"



def _lum(c) -> float:
    try:
        c = str(c).lstrip("#")
        r, g, b = (int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
    except Exception:
        return 0.5


def _vis(col, bg, ink="#1B2F5B"):
    """màu icon/viền phải NỔI trên nền ô: trắng trên ô trắng (vd phong cách nền sáng) → đổi sang màu mực."""
    return ink if abs(_lum(col) - _lum(bg)) < 0.25 else col

class Kit:
    def __init__(self, pdir, fmt: str, theme="dark", project_id: str | None = None):
        from .. import fonts as FT
        FT.use_project(pdir)
        self.pdir = Path(pdir)
        self.F = Frame(fmt)
        self.fmt, self.V = fmt, self.F.portrait
        self.W, self.H = self.F.W, self.F.H
        tr = json.loads((self.pdir / "transcript.json").read_text(encoding="utf-8"))
        self.tr, self.words, self.T = tr, tr["words"], float(tr["duration_s"])
        if theme in ("warm", "map") and not os.environ.get("CCUT_NO_LOOK"):     # tông cũ warm / map bỏ qua cả kho kiểu (chữ, nền, ảnh về mặc định cũ) → dự án mới luôn dùng kho; dự án đã xuất bằng bản cũ giữ nguyên
            from .. import kho_kieu as KK
            if KK.du_an_moi(self.pdir):
                theme = "dark"
        self.th = dict(THEMES[theme]) if isinstance(theme, str) else {**THEMES["dark"], **theme}
        self.look = None
        if theme == "dark" and not os.environ.get("CCUT_NO_LOOK"):   # bộ nhìn riêng mỗi video (xoay vòng, khác video gần nhất)
            from . import looks as LK
            self.look = LK.choose(self.pdir)
            self.kk, self._kk_i = None, 0                 # bộ kiểu của video (thagent/kho_kieu.py): chỉ look tối giản mặc định — kênh có phong cách riêng thì giữ
            if self.look in LK.MINIMAL:
                from .. import kho_kieu as KK
                self.kk = KK.chon(self.pdir, skill="voice-to-motion")
            try:                                          # màu nhấn riêng của video (look.json "accent") — chữ gradient + glow đổi tông theo nội dung
                lj = json.loads((self.pdir / "look.json").read_text(encoding="utf-8"))
                acc = lj.get("accent")
            except Exception:
                lj, acc = {}, None
            if self.kk and not (acc and lj.get("mau_nguoi_dung")):
                acc = KK.MAU[self.kk["mau"]]["acc"]
            if acc:
                L0 = LK.LOOKS[self.look]
                LK.LOOKS[self.look] = {**L0, "accent": acc,
                                       **({"caption": {**L0["caption"], "active_color": acc}} if L0.get("caption") else {})}
            self.th = LK.apply_theme(self.th, self.look)
            from . import variety as VA
            VA.kw_styles(self.pdir)                            # variety.json: dự án dựng bằng kit mới → áp luật chống nhàm giữa video
            ff = LK.font_file(self.look)                         # font chữ nhấn riêng của phong cách kênh
            if ff and not os.environ.get("CCUT_FONT"):
                os.environ["CCUT_FONT"] = str(ff)
        self.pid = project_id or self.pdir.name
        self.scenes: list[Scene] = []
        self.base: list[dict] = []          # lớp nền xuyên suốt (bản đồ, nguồn…)
        self._n = 0
        self._nw = [_norm(w["text"]) for w in self.words]
        self.colors: dict[str, str] = {}
        self._map_until = None
        self._drift = 1
        self.captions = True                # phụ đề chạy theo lời ở vùng dưới (tắt từng cảnh: s.captions = False)

    def color(self, iso: str) -> str:
        """màu nhất quán của một quốc gia trong cả video (và cả hai tỷ lệ)."""
        if iso not in self.colors:
            used = set(self.colors.values())
            self.colors[iso] = next((c for c in COUNTRY_COLORS if c not in used), COUNTRY_COLORS[len(self.colors) % len(COUNTRY_COLORS)])
        return self.colors[iso]

    def map_until(self, t: float):
        """nền bản đồ mờ ra lúc t — các cảnh sau là đồ họa riêng (nội dung không còn gắn vị trí)."""
        self._map_until = float(t)

    # ---------- thời gian từ transcript ----------
    def find(self, phrase: str, after: float | None = None, end: bool = False) -> float:
        """giây bắt đầu (end=True: giây kết thúc) của cụm từ, tìm từ mốc `after` (mặc định: đầu cảnh đang viết). Không thấy → báo lỗi rõ."""
        if after is None:
            after = self.scenes[-1].t0 if self.scenes else 0.0
        ps = [_norm(x) for x in phrase.split() if _norm(x)]
        for i in range(len(self.words) - len(ps) + 1):
            if self.words[i]["start"] + 1e-3 < after:
                continue
            if self._nw[i:i + len(ps)] == ps:
                return round(self.words[i + len(ps) - 1]["end"] if end else self.words[i]["start"], 3)
        raise ValueError(f"không thấy “{phrase}” sau {after:.2f}s — xem lại bằng: python -m thagent.v2m words <dự-án>")

    def wt(self, t0: float, t1: float) -> list[float]:
        """mốc từng từ trong [t0, t1) — dùng cho câu dẫn chạy theo lời."""
        return [w["start"] for w in self.words if t0 - 1e-3 <= w["start"] < t1]

    STOP = set("và là của có thì mà với cho các những một này đó được đã đang sẽ cũng như để từ ra vào lại rất nhưng nếu khi vì thế "
               "bạn mình tôi anh chị em ta chúng họ nó ở trong trên dưới không hay hoặc rồi nữa còn đây đấy kia nào gì ai sao".split())

    def beats(self, t0: float = 0.0, t1: float | None = None, every: float = 2.5) -> list[tuple[float, str]]:
        """gợi ý mốc nhịp: từ khóa (bỏ hư từ) cách nhau ≈ `every` giây trong [t0, t1). Dùng để đặt khối/đổi trạng thái theo lời."""
        t1 = self.T if t1 is None else t1
        out, last = [], -1e9
        for i, w in enumerate(self.words):
            if not (t0 <= w["start"] < t1) or self._nw[i] in self.STOP or len(self._nw[i]) < 3:
                continue
            if w["start"] - last >= every:
                nxt = self.words[i + 1]["text"] if i + 1 < len(self.words) else ""
                out.append((round(w["start"], 2), f'{w["text"]} {nxt}'.strip()))
                last = w["start"]
        return out

    def phrases(self, t0: float, t1: float, max_words: int | None = None) -> list[tuple[float, float, list[dict]]]:
        """chia lời trong [t0, t1) thành cụm đọc (ngắt ở dấu câu, chỗ ngừng > 0,35s, hoặc đủ số từ)."""
        mw = max_words or (7 if self.V else 9)
        ws = [w for w in self.words if t0 - 1e-3 <= w["start"] < t1]
        out, cur = [], []
        for i, w in enumerate(ws):
            if cur and w["text"][:1].isupper() and not w["text"].isupper() and len(cur) >= 2:   # chữ hoa đầu câu (ASR thiếu dấu chấm)
                out.append((cur[0]["start"], cur[-1]["end"], cur)); cur = []
            cur.append(w)
            gap = (ws[i + 1]["start"] - w["end"]) if i + 1 < len(ws) else 9
            if re.search(r"[.,!?;:…]$", w["text"]) or gap > 0.35 or len(cur) >= mw:
                out.append((cur[0]["start"], cur[-1]["end"], cur)); cur = []
        if cur:
            out.append((cur[0]["start"], cur[-1]["end"], cur))
        return out

    def text_between(self, t0: float, t1: float) -> str:
        return " ".join(w["text"] for w in self.words if t0 - 1e-3 <= w["start"] < t1)

    def uid(self, p="o") -> str:
        self._n += 1
        return f"{p}{self._n}"

    # ---------- bố cục ----------
    def centered(self, canh=None) -> bool:
        """khung ngang: cảnh đang dựng phủ kín khung (b-roll / ảnh nền / hoạt hình toàn khung) hoặc s.layout = "center"
        → chữ + khối căn giữa cả khung (không chia cột trái chữ / phải hình)."""
        s = canh or getattr(self, "cur", None)
        if self.V or s is None:
            return False
        lay = s.layout or self.th.get("layout_16x9", "auto")
        if lay == "center":
            return True
        if lay == "split":
            return False
        if any(o.get("role") == "backdrop" or (o.get("type") == "hf" and o.get("full")) for o in s.objs):
            return True
        side = getattr(self, "side_media", None)         # cảnh không có ảnh / video / bản đồ đặt cạnh chữ → căn giữa cả khung
        i = self.scenes.index(s)                          # (chia cột trái chữ / phải hình chỉ khi có hình; chỉ chữ + thẻ thì lệch)
        st = getattr(self, "side_text", None)            # cảnh KHÔNG có chữ (tiêu đề / mô tả) bên trái → hình / trang báo căn GIỮA khung,
        if st is not None and i < len(st) and not st[i]:  # không nằm lệch cột phải để trống nửa trái
            return True
        return side is not None and i < len(side) and not side[i]

    def zone(self, name):
        from .layout import CENTER_16x9
        if name in CENTER_16x9 and self.centered():
            return CENTER_16x9[name]
        return self.F.zone(name)

    def at_zone(self, name, rx=0.5, ry=0.5):
        x0, y0, x1, y1 = self.zone(name)
        return x0 + (x1 - x0) * rx, y0 + (y1 - y0) * ry

    def text_anchor(self, region="text"):
        """dọc: căn giữa trong dải trên; ngang: cột chữ trái, căn trái (cảnh phủ kín khung: căn giữa cả khung)."""
        x0, y0, x1, y1 = self.zone(region)
        if self.V or region == "title" or self.centered():
            return (x0 + x1) / 2, "center", "center", x1 - x0
        return x0, "left", "left", x1 - x0

    def grid(self, n: int, region="main", cols: int | None = None, pad=0.12):
        """vị trí n ô đều nhau trong vùng: ≤3 → một hàng, 4 → 2×2, 5–6 → 3×2 (dọc: 2×3)."""
        x0, y0, x1, y1 = self.zone(region)
        if cols is None:
            cols = n if n <= 3 else (2 if n == 4 or (self.V and n > 4) else 3)
        rows = -(-n // cols)
        w, h = (x1 - x0) * (1 - pad), (y1 - y0) * (1 - pad)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        out = []
        for i in range(n):
            r, c = divmod(i, cols)
            nc = min(cols, n - r * cols)
            out.append((cx + (c - (nc - 1) / 2) * w / cols, cy + (r - (rows - 1) / 2) * min(h / rows, 330)))
        return out, w / cols

    # ---------- cảnh ----------
    def scene(self, t0: float, t1: float, purpose: str = "", transition: str | dict | None = "auto", bg: dict | None = None):
        """transition: "zoom" (mặc định — phóng nhanh qua điểm cắt), "whip" (lia dọc tăng tốc có nhoè — mặc định look tối giản),
        "glitch" (cảnh công nghệ), "fade", "bars", "wipe", None."""
        if transition == "auto":
            transition = self.th.get("transition", "zoom")
            if str(self.look or "").startswith("toi_gian"):     # tối giản: lia dọc tăng tốc có nhoè, xen phóng nhanh
                transition = "whip" if len(self.scenes) % 3 != 2 else "zoom"
        if self.look:                                      # màu nền theo look của video, đổi biến thể theo đoạn
            from . import looks as LK
            goc = bg or {}
            bg = LK.scene_bg(self.look, bg, len(self.scenes))
            if getattr(self, "kk", None) and str((bg or {}).get("style", "")).startswith("studio") and not goc.get("keep"):   # nền theo bộ kiểu (cảnh thường: hai nền tối xoay vòng)
                from .. import kho_kieu as KK
                m = KK.MAU[self.kk["mau"]]
                bg = {"style": "kho", "color": m["acc"], "color2": m["toi"], "nen": self.kk["nen"][(len(self.scenes) // 2) % 2], "mau": self.kk["mau"]}
        s = Scene(self, float(t0), float(t1), purpose, transition, bg)
        self.scenes.append(s)
        self.cur = s
        return s

    def chapters(self, cuts: list[float]):
        """cắt [0, T] thành cảnh liền nhau theo mốc → list Scene (mốc thường lấy bằng K.find)."""
        b = [0.0] + sorted(cuts) + [self.T]
        return [self.scene(b[i], b[i + 1]) for i in range(len(b) - 1)]

    # ---------- lớp nền bản đồ ----------
    def world_map(self, source=True):
        self.base.append({"id": "map", "type": "map", "fill": self.th["land"], "stroke": self.th["border"], "stroke_w": 1.2,
                          "persist": True, "layer": -10})
        if source:
            self.source("Bản đồ: Natural Earth (public domain)")

    def street_map(self, src: str, dim: float = 0.0, source=True):
        """nền bản đồ ĐƯỜNG PHỐ thật (python -m thagent.v2m streetmap …) đặt đúng toạ độ — ghim / tuyến OSRM / callout / camera
        s.look(box) nằm khớp lên trên. Khung camera nên nằm trong khung ảnh (không lộ mép)."""
        meta = json.loads((self.pdir / Path(src).with_suffix(".json")).read_text(encoding="utf-8"))
        lon0, lat0, lon1, lat1 = meta["bbox"]
        x0, y0 = geo_xy(lon0, lat1)
        x1, y1 = geo_xy(lon1, lat0)
        self.base.append({"id": self.uid("sm"), "type": "basemap", "src": src, "x": (x0 + x1) / 2, "y": (y0 + y1) / 2,
                          "w": x1 - x0, "h": y1 - y0, "dim": dim or (_dim_ban_do(self.pdir / src) if getattr(self, "kk", None) else 0), "persist": True, "layer": -12})
        if source:
            self.source(meta.get("credit", "Bản đồ © OpenStreetMap contributors"))

    def provinces(self, files: list[str], labels: dict | None = None, source=True):
        """ranh giới tỉnh (assets/geo/vn34/*.geojson). labels {tên trong geojson: (chữ hiển thị, lon, lat)} → tên nằm TRONG tỉnh."""
        files = [f if "/" in f else f"assets/geo/vn34/{f}.geojson" for f in files]
        self.base.append({"id": "prov", "type": "geo", "src": files, "fill": self.th["land"], "stroke": self.th["border"],
                          "stroke_w": 1.6, "persist": True, "layer": -10})
        for name, (lab, lon, lat) in (labels or {}).items():
            f = next((x for x in files if _norm(name).replace(" ", "_") in x.replace("-", "_")), files[0])
            x, y = geo_xy(lon, lat)
            self.base.append({"id": self.uid("pl"), "type": "text", "text": lab.upper(), "font": "semi", "size": 22, "color": "#B8C6D8",
                              "x": x, "y": y, "inside": {"src": f, "name": name}, "min_size": 20, "lod": [55, 160], "persist": True,
                              "layer": 5, "shadow": 0.6})
        if source:
            self.source("Ranh giới: thanglequoc/vietnamese-provinces-database · © OpenStreetMap contributors")

    def source(self, text: str):
        if any(o["id"] == "src" for o in self.base):
            return
        self.base.append({"id": "src", "type": "text", "text": text, "font": "medium", "size": 20, "color": self.th["muted"],
                          "space": "screen", "x": self.W / 2, "y": self.F.center("source")[1], "persist": True, "shadow": 0,
                          "max_w": self.F.width("source")})

    # ---------- xuất ----------
    def timeline(self) -> dict:
        sc = sorted(self.scenes, key=lambda s: s.t0)
        self._ink_on_media(sc)
        self._captions(sc)
        self._camera_explain(sc)
        self._camera_chain(sc)
        out = []
        for i, s in enumerate(sc):
            nxt = sc[i + 1] if i + 1 < len(sc) else None
            if nxt is not None and (nxt.transition or {}).get("type") in ("zoom", "glitch"):
                s.exit = False                 # chuyển cảnh zoom/glitch: giữ nội dung tới đúng điểm cắt (không mờ trước → khỏi khung trống)
            d = s.dump()
            if i == 0:
                d["objects"] = self.base + d["objects"]
                d["events"] = list(getattr(self, "base_evs", [])) + d["events"]     # lớp nền hiện muộn (thanh tin tức…)
                d.pop("transition_in", None)
            out.append(d)
        if out:
            out[-1]["end_s"] = max(out[-1]["end_s"], self.T)
        if self._map_until is not None:
            for o in self.base:
                if o["type"] in ("map", "geo") or o["id"] == "src":
                    o.pop("persist", None)
                    o["until_s"] = round(self._map_until, 3)
        th = {k: v for k, v in self.th.items() if k not in ("panel", "ink_on_accent", "good", "land", "border")}
        th.setdefault("idle", True)      # khối sống sau khi hiện (trôi/giãn nhẹ)
        return {"project_id": self.pid, "version": 1, "status": "planned",
                "audio": {"path": self.tr["voice"], "duration_s": self.T, "preserve_timing": True},
                "canvas": self.F.canvas(30), "theme": th, "scenes": out, "assets": [], "limitations": [],
                **({"music": self.bgm} if getattr(self, "bgm", None) else {})}

    def music(self, path: str, gain_db: float = -21, duck: bool = True):
        """nhạc nền (assets_web/m_*.mp3, tải bằng `v2m music`): lặp đủ dài, tự hạ dưới giọng nói (duck)."""
        self.bgm = {"path": path, "gain_db": gain_db, "duck": duck}

    def _ink_on_media(self, scenes):
        """CHỮ KHÔNG ĐƯỢC CHÌM VÀO NỀN: cảnh có ảnh / video phủ khung (nền tối đi) → mọi chữ có màu tối (mực nền sáng, màu Claude đặt tay, màu nhấn
        tối của cụm hl…) đổi sang trắng có bóng, cụm nhấn tối đổi sang màu nhấn sáng. Áp dụng cho MỌI phong cách (trước chỉ nền sáng, chữ đúng màu mực)."""
        from . import looks as LK
        acc = (LK.LOOKS.get(self.look or "", {}) or {}).get("accent") or self.th.get("accent") or "#FFD54A"
        lit = acc if _lum(acc) >= 0.5 else "#FFD54A"
        for s in scenes:
            if not any(o.get("type") in ("video", "image") and o.get("role") == "backdrop" for o in s.objs):
                continue
            for o in s.objs:
                ty = o.get("type")
                if ty in ("text", "counter") and o.get("role") not in ("caption", "source") and not o.get("parent"):   # chữ trên thẻ giữ màu mực
                    if _lum(o.get("color") or self.th.get("text") or "#FFFFFF") < 0.5:
                        o["color"], o["shadow"] = "#FFFFFF", max(float(o.get("shadow") or 0), 0.6)
                    hl = o.get("highlight")
                    if isinstance(hl, dict) and hl.get("color") and _lum(hl["color"]) < 0.5:
                        hl["color"] = lit
                for k in ("label_color", "value_color"):
                    if o.get(k) and _lum(o[k]) < 0.5:
                        o[k] = "#FFFFFF"
                if ty in ("bars", "meter"):            # cột / thanh đo trên video tối: màu nhấn sáng, chữ trắng (không còn cột đen chìm)
                    o.setdefault("color", lit)
                    o["label_color"], o["value_color"], o["label_shadow"] = "#FFFFFF", "#FFFFFF", 0.6

    def _captions(self, scenes):
        """phụ đề chạy theo lời (từng từ hiện đúng lúc nói) ở vùng dưới — cảnh đã có câu dẫn (s.lead) thì bỏ qua.
        Text to Video (giọng đọc từ kịch bản): hiện CẢ CỤM câu cùng lúc, ngắt dòng gọn (_cap_chunks) — không nhảy từng chữ."""
        if not self.captions:
            return
        if self.tr.get("source") == "t2v" or self.th.get("captions_style", "block") == "block":
            return self._captions_block(scenes)
        x0, y0, x1, y1 = self.F.zone("caption")
        x, align, anchor = (x0 + x1) / 2, "center", "center"
        for s in scenes:
            if s.captions is False or any(o.get("word_times") and o.get("role") != "caption" for o in s.objs):
                continue
            ph = self.phrases(s.t0, s.t1)
            for j, (a, b, ws) in enumerate(ph):
                nxt = ph[j + 1][0] if j + 1 < len(ph) else s.t1
                end = max(min(b + 0.35, nxt - 0.2, s.t1 - 0.15), a + 0.3)   # mờ hẳn trước khi cụm sau hiện → không chồng
                cid = s.add({"type": "text", "role": "caption", "text": " ".join(w["text"] for w in ws), "font": "semi",
                             "size": 50 if self.V else 42, "color": self.th["text"], "space": "screen", "x": x, "y": (y0 + y1) / 2,
                             "max_w": x1 - x0, "align": align, "anchor": anchor, "shadow": 0.35, "line_h": 1.22,
                             "word_times": [round(w["start"], 3) for w in ws], "layer": 20}, a - 0.04, "fade", 0.12)
                s.hide(cid, end, "fade", 0.12)

    CONNECT = {"và", "nhưng", "rồi", "để", "vì", "mà", "khi", "nếu", "thì", "hay", "hoặc", "nên", "còn", "với", "cho", "từ", "tới",
               "chỉ", "vẫn", "đã", "sẽ", "đang", "hãy", "đừng", "bởi", "do", "dù", "trong", "ngay", "chẳng", "không"}

    def _cap_chunks(self, line_c: int, lines: int = 2) -> list[tuple[float, float, str]]:
        """cụm phụ đề theo CÂU kịch bản: ≤ lines dòng × line_c ký tự; cắt ở dấu phẩy / trước từ nối, không để cụm/dòng 1–2 từ lẻ."""
        maxc = line_c * lines
        sents, cur = [], []
        for w in self.words:
            cur.append(w)
            if re.search(r"[.!?…]$", w["text"]):
                sents.append(cur); cur = []
        if cur:
            sents.append(cur)
        L = lambda ws: len(" ".join(w["text"] for w in ws))

        def cut(ws):
            if L(ws) <= maxc or len(ws) < 6:
                return [ws]
            best, bi = 1e9, len(ws) // 2
            for i in range(3, len(ws) - 2):                     # mỗi phía ≥ 3 từ
                score = abs(L(ws[:i]) - L(ws) / 2)
                if ws[i - 1]["text"].endswith((",", ";", ":")):
                    score -= maxc * 0.6
                elif _norm(ws[i]["text"]) in self.CONNECT:
                    score -= maxc * 0.3
                if score < best:
                    best, bi = score, i
            return cut(ws[:bi]) + cut(ws[bi:])

        def wrap(ws):
            t = " ".join(w["text"] for w in ws)
            if len(t) <= line_c or len(ws) < 5:
                return t
            best, bi = 1e9, len(ws) // 2
            for i in range(2, len(ws) - 1):                     # dòng dưới ≥ 2 từ, hai dòng gần bằng nhau
                a = L(ws[:i])
                score = abs(a - L(ws[i:])) + (0 if a <= line_c and L(ws[i:]) <= line_c else 200)
                if ws[i - 1]["text"].endswith((",", ";", ":")):
                    score -= 12
                elif _norm(ws[i]["text"]) in self.CONNECT:
                    score -= 6
                if score < best:
                    best, bi = score, i
            return " ".join(w["text"] for w in ws[:bi]) + "\n" + " ".join(w["text"] for w in ws[bi:])

        out = []
        for st in sents:
            for ws in cut(st):
                out.append((ws[0]["start"], ws[-1]["end"], wrap(ws)))
        return out

    def claude_captions(self) -> list[tuple[float, float, str]] | None:
        """captions.json (Claude chia): ["cụm 1 dòng", "dòng trên\\ndòng dưới", …] theo đúng thứ tự lời → gắn mốc từ.
        Sai chữ / thiếu / thừa so với lời → None (dùng cách chia tự động)."""
        self.cap_err = ""
        f = self.pdir / "captions.json"
        if not f.exists():
            self.cap_err = "chưa có captions.json"
            return None
        try:
            items = json.loads(f.read_text(encoding="utf-8"))
        except Exception as e:
            self.cap_err = f"captions.json không đọc được JSON ({e})"
            return None
        out, k = [], 0
        for j, it in enumerate(items):
            n = len(str(it).split())
            ws = self.words[k:k + n]
            got = [_norm(x) for x in str(it).split()]
            want = [_norm(w["text"]) for w in ws]
            if n == 0 or len(ws) < n or want != got:
                i = next((i for i, (a, b) in enumerate(zip(want, got)) if a != b), min(len(want), len(got)))
                exp = " ".join(w["text"] for w in self.words[k:k + n + 2]) or "(hết lời)"
                self.cap_err = (f"cụm {j + 1} “{str(it)[:50]}”: từ thứ {i + 1} là “{str(it).split()[i] if i < len(got) else '(thiếu)'}” "
                                f"nhưng transcript là “{self.words[k + i]['text'] if k + i < len(self.words) else '(hết lời)'}” — "
                                f"lời đúng từ đây: “{exp[:80]}”")
                return None
            out.append((ws[0]["start"], ws[-1]["end"], str(it)))
            k += n
        if k != len(self.words):
            self.cap_err = (f"captions.json mới phủ {k}/{len(self.words)} từ — thiếu đoạn cuối từ “"
                            + " ".join(w["text"] for w in self.words[k:k + 8]) + "…”")
            return None
        return out

    def _mend_chunk_edges(self, ch, VT):
        """ranh giới giữa 2 cụm phụ đề rơi vào giữa từ ghép / cụm số → kéo từ đầu cụm sau về cụm trước."""
        sizes = [len(t.split()) for _, _, t in ch]
        if sum(sizes) != len(self.words):
            return ch
        texts = [w["text"] for w in self.words]
        no = VT._protected_pairs(texts, ())
        cut = 0
        for j in range(len(sizes) - 1):
            cut += sizes[j]
            if (cut - 1) in no and sizes[j + 1] > 1:
                sizes[j] += 1; sizes[j + 1] -= 1; cut += 1
        out, k = [], 0
        for n in sizes:
            ws = self.words[k:k + n]; k += n
            out.append((float(ws[0]["start"]), float(ws[-1]["end"]), " ".join(w["text"] for w in ws)))
        return out

    MAX_CAP_LINES = 2

    def _fit_caps(self, ch, role: str, size: int, max_w: float):
        """cụm phụ đề → dòng đo bằng font thật (không đoán theo số ký tự). Dòng nào rộng hơn khung → ngắt lại; cụm > 2 dòng
        → tách thành nhiều cụm theo mốc từng từ (người xem không phải đọc 3–5 dòng một lúc)."""
        from . import draw as D
        f = D.font(role, int(size))
        W = lambda ws: f.getlength(" ".join(w["text"] for w in ws))
        from . import vtext as VT
        ch = self._mend_chunk_edges(ch, VT)                    # cụm không được cắt ngang từ ghép (“máy | tính”)
        out, k = [], 0
        for a, b, text in ch:
            n = len(text.split())
            ws = self.words[k:k + n]
            k += n
            if len(ws) != n or not ws:
                out.append((a, b, text)); continue
            lines = text.split("\n")
            if len(lines) == 1 and f.getlength(lines[0]) <= max_w:
                out.append((a, b, text)); continue
            fits2 = len(lines) == 2 and all(f.getlength(l) <= max_w for l in lines)
            from . import vtext as VT
            no = VT._protected_pairs([w["text"] for w in ws], ())
            self._pen = {}
            for i in range(1, len(ws)):                       # giá phải trả khi ngắt TRƯỚC ws[i]
                p = 0.0
                if (i - 1) in no:
                    p += 2.0
                if VT._norm(ws[i - 1]["text"]) in VT.BIND_NEXT and not ws[i - 1]["text"].endswith(self.PUNCT):
                    p += 0.6
                if VT._norm(ws[i]["text"]) in ("nhất", "hơn", "lắm", "nữa", "thôi", "đấy", "nhé"):
                    p += 1.0                                  # từ bám vào từ trước: đẹp nhất · nhanh hơn
                if ws[i - 1]["text"].endswith(self.PUNCT):
                    p -= 0.35
                elif VT._norm(ws[i]["text"]) in VT.BREAK_BEFORE:
                    p -= 0.15
                self._pen[id(ws[i])] = p
            if fits2:                                         # 2 dòng vừa khung → vẫn CĂN ĐỀU 2 dòng (không trên dài dưới ngắn)
                bal = self._two_lines(ws, W, max_w, force2=True)
                if bal:
                    out.append((a, b, "\n".join(" ".join(w["text"] for w in r) for r in bal))); continue
            for grp in self._split_cap(ws, W, max_w):
                out.append((float(grp[0][0]["start"]), float(grp[-1][-1]["end"]), "\n".join(" ".join(w["text"] for w in r) for r in grp)))
        return out

    PUNCT = (",", ";", ":", ".", "?", "!", "…")
    _pen: dict = {}

    def _two_lines(self, ws, W, max_w, force2=False):
        """cụm → 1 dòng nếu vừa, không thì 2 dòng gần bằng nhau (ưu tiên ngắt sau dấu câu / trước từ nối); None nếu không vừa 2 dòng.
        Lệch bề rộng hai dòng là lỗi chính (căn đều), dấu câu / từ ghép chỉ để chọn giữa các cách gần đều nhau."""
        if W(ws) <= max_w and not force2:
            return [ws]
        if len(ws) < 2:
            return [ws]
        best, bi = 1e18, None
        for i in range(1, len(ws)):
            l, r = W(ws[:i]), W(ws[i:])
            if l > max_w or r > max_w:
                continue
            pen = self._pen.get(id(ws[i]), 0.0)
            sc = abs(l - r) + max_w * (pen if pen >= 1.0 else pen * 0.35)    # từ ghép / số: cấm; dấu câu: chỉ nghiêng nhẹ
            if len(ws) >= 4 and (i == 1 or i == len(ws) - 1):
                sc += max_w                                   # tránh dòng chỉ 1 từ
            if sc < best:
                best, bi = sc, i
        if bi is None or self._pen.get(id(ws[bi]), 0.0) >= 1.0:
            return None                                       # chỉ vừa khi ngắt giữa từ ghép / cụm số → chia thêm cụm
        return [ws[:bi], ws[bi:]]

    def _split_cap(self, ws, W, max_w):
        """chia ws thành ít cụm nhất, mỗi cụm ≤ 2 dòng; các cụm dài gần bằng nhau, ranh giới ưu tiên dấu câu, không cụm 1 từ."""
        n = len(ws)
        for m in range(1, n + 1):
            tot = W(ws)
            cuts, i0 = [], 0
            for g in range(1, m):
                tgt = tot * g / m
                best, bi = 1e18, None
                for i in range(i0 + 2, n - 1):                 # mỗi cụm ≥ 2 từ
                    sc = abs(W(ws[:i]) - tgt) + max_w * 1.3 * self._pen.get(id(ws[i]), 0.0)
                    if sc < best:
                        best, bi = sc, i
                if bi is None:
                    break
                cuts.append(bi); i0 = bi
            parts = [ws[x:y] for x, y in zip([0] + cuts, cuts + [n])]
            if len(parts) != m:
                continue
            rows = [self._two_lines(p, W, max_w) for p in parts]
            if all(rows):
                return rows
        return [[[w]] for w in ws]

    def _captions_block(self, scenes):
        """phụ đề kiểu mạng xã hội: cụm ngắn hiện cả cụm, chữ đậm to có viền, TỪ ĐANG ĐỌC đổi màu nhấn (karaoke)."""
        x0, y0, x1, y1 = self.F.zone("caption")
        x = (x0 + x1) / 2
        size = int(self.th.get("caption_size", 62 if self.V else 50))
        line_c = max(14, int((x1 - x0) / (size * 0.62)))
        ch = self.claude_captions() or self._cap_chunks(line_c, lines=1)   # cụm ngắn ~4–6 từ, quá 1 dòng thì gập 2 dòng
        ch = self._fit_caps(ch, "black", size, x1 - x0)                   # đo chữ thật: mỗi cụm ≤ 2 dòng vừa khung, dài quá → tách cụm
        toks = [(_norm(w["text"]), float(w["start"])) for w in self.words]
        k = 0
        for j, (a, b, text) in enumerate(ch):
            # mốc từng từ trong cụm: dò tuần tự theo transcript (cụm đúng chữ + thứ tự lời)
            act = []
            for w in text.split():
                nw = _norm(w)
                hit = next((i for i in range(k, min(k + 6, len(toks))) if toks[i][0] == nw), None)
                if hit is not None:
                    k = hit + 1; act.append(round(toks[hit][1], 3))
                else:
                    act.append(act[-1] if act else round(a, 3))
            nxt = ch[j + 1][0] if j + 1 < len(ch) else self.T
            end = max(min(b + 0.45, nxt - 0.12), a + 0.4)          # tắt hẳn trước khi cụm sau vào → không chồng chữ
            for s in scenes:                                     # cụm vắt qua chỗ chuyển cảnh → hiện tiếp ở cảnh sau (cùng chữ)
                if s.captions is False or end <= s.t0 or a >= s.t1:
                    continue
                t_in, t_out = max(a, s.t0), min(end, s.t1)
                cap = {"type": "text", "role": "caption", "text": text, "font": "black", "size": size,
                       "color": "#FFFFFF", "space": "screen", "x": x, "y": (y0 + y1) / 2, "max_w": x1 - x0,
                       "align": "center", "anchor": "center", "shadow": 0.6, "stroke": max(4, size // 12),
                       "stroke_color": "#0A0D14", "line_h": 1.26, "layer": 20, "active_times": act,
                       "active_color": self.th.get("caption_active", self.th.get("accent", "#FFD23F"))}
                cap.update(self.th.get("caption_fx") or {})          # kiểu phụ đề riêng của phong cách kênh
                if self.th.get("caption_fx_media") and (any(o.get("role") == "backdrop" or "_dim_" in str(o.get("src", "")) for o in s.objs) or _dark_bg(s.bg)):
                    cap.update(self.th["caption_fx_media"])          # cảnh có ảnh/video phía sau: chữ trắng viền tối
                if any(o.get("type") == "hf" and str(o.get("kind", "")).startswith("m_") and
                       (((o.get("spec") or {}).get("layers") or [{}])[0].get("html", "").find('class="mz paper') >= 0) for o in s.objs):
                    sac = self.th.get("accent", "#FF3B30")
                    if getattr(self, "kk", None):
                        from .. import kho_nen as KN
                        sac = KN.dam(self.kk["mau"])                  # màu nhạt trên nền sáng → từ khoá phụ đề biến mất
                    cap.update(color="#111111", stroke=0, shadow=0, active_color=sac)   # cảnh giấy trắng ngà: phụ đề mực đen
                cid = s.add(cap,
                            t_in - (0.04 if t_in == a else 0), "pop" if t_in == a else "fade", 0.14 if t_in == a else 0.01)
                if t_out < s.t1 - 0.05:
                    s.hide(cid, t_out, "fade", 0.08)

    def _camera_explain(self, scenes):
        """nhịp Explain: cảnh bản đồ mà camera đứng yên > 2,2s → đẩy vào rất nhẹ (+6%) và xoay nhẹ ±2° quanh chủ thể
        cho tới cuối cảnh (chữ/nhãn vẫn thẳng). Không rung, không xoay vòng; mỗi cảnh đổi chiều xoay."""
        if not any(o["type"] in ("map", "geo") for o in self.base):
            return
        last = None
        for s in scenes:
            if self._map_until is not None and s.t0 >= self._map_until - 0.3:
                break
            s.cams.sort(key=lambda k: k["t"])
            if s.cams:
                last = s.cams[-1]
            if last is None or not s.auto_explain:
                continue
            t_free = max(float(last["t"]), s.t0)
            t_end = s.t1 - 0.05
            if t_end - t_free < 2.2:
                continue
            self._drift = -self._drift
            k = {"t": round(t_end, 3), "x": last["x"], "y": last["y"], "zoom": round(last["zoom"] * 1.06, 4),
                 "rot": 2.0 * self._drift, "dur": round(t_end - t_free - 0.05, 3), "ease": "inout"}
            s.cams.append(k)
            last = k

    def _camera_chain(self, scenes):
        """nối tiếp mượt: key sau không được khởi hành trước khi key trước tới nơi (chồng nhau → camera khựng giữa đường).
        Rút ngắn dur (≥0,6s) rồi mới lùi mốc tới."""
        prev = None
        for s in scenes:
            for k in sorted(s.cams, key=lambda k: k["t"]):
                if prev is not None:
                    start = k["t"] - k.get("dur", 0.6)
                    if start < prev["t"]:
                        k["dur"] = round(max(0.6, k["t"] - prev["t"]), 3)
                        k["t"] = round(max(k["t"], prev["t"] + k["dur"]), 3)
                prev = k

    def kw_style(self) -> str:
        """kiểu chữ nhấn kế tiếp: xoay bộ 3 kiểu riêng của video (variety.kw_styles); viên vàng cũ chỉ còn 2 lần đầu nếu bộ trống."""
        from . import variety as VA
        if not hasattr(self, "_kws"):
            self._kws = VA.kw_styles(self.pdir) if self.look else ["pill"]
            from . import looks as LK
            main = (LK.LOOKS.get(self.look) or {}).get("kw_main")
            if main:                                     # look tối giản: gạch chân đỏ là chính, xen kiểu riêng của video
                alt = [k for k in self._kws if k != main] or [main]
                self._kws = [x for k in alt for x in (main, k)]
            if getattr(self, "kk", None):                     # kho kiểu mới: không gạch chân, không khoanh tròn / chữ rỗng — nhãn đặc đứng sát tiêu đề
                self._kws = [k for k in self._kws if k in ("marker", "bracket", "pill")] or []
                self._kws = list(dict.fromkeys(self._kws + ["marker", "bracket"]))
            self._kwi = 0
        st = self._kws[self._kwi % len(self._kws)]
        self._kwi += 1
        return st

    def save(self) -> Path:
        f = self.pdir / f"timeline_{self.fmt}.json"
        d = self.timeline()
        f.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        if self.fmt == "9x16" or not (self.pdir / "timeline_9x16.json").exists():
            from . import variety as VA
            VA.record(self.pdir, d)                                   # nhớ mẫu đã dùng: video sau tránh lặp
        return f


class Scene:
    """một cảnh: các khối tự đặt theo tỷ lệ khung; mỗi khối nhận mốc `t` (giây) lúc xuất hiện."""

    def __init__(self, K: Kit, t0, t1, purpose, transition, bg):
        self.K, self.t0, self.t1, self.purpose = K, t0, t1, purpose
        self.objs, self.evs, self.cams, self.sfx = [], [], [], []
        self.transition = ({"type": transition, "dur": 0.42 if transition == "zoom" else 0.26 if transition == "glitch" else 0.36 if transition == "whip" else 0.4}
                           if isinstance(transition, str) else transition)
        self.bg = bg
        self.exit = True                      # mờ ra nhẹ trước khi hết cảnh (đối tượng không persist)
        self.auto_explain = True              # camera trôi nhẹ khi cảnh bản đồ đứng yên lâu
        self.captions = True                  # phụ đề chạy theo lời trong cảnh này
        self.layout = None                    # khung ngang: "center" | "split" | None (= tự: phủ kín khung → căn giữa)

    # ---------- nền tảng ----------
    def add(self, o: dict, t: float | None = None, style="up", d=0.4) -> str:
        o.setdefault("id", self.K.uid())
        self.objs.append(o)
        if t is not None:
            self.reveal(o["id"], t, style, d)
        return o["id"]

    def reveal(self, oid, t, style="up", d=0.4):
        self.evs.append({"object_id": oid, "action": "reveal", "start_s": round(t, 3), "end_s": round(t + d, 3), "style": style})

    def hide(self, oid, t, style="fade", d=0.35):
        self.evs.append({"object_id": oid, "action": "hide", "start_s": round(t, 3), "end_s": round(t + d, 3), "style": style})

    def animate(self, oid, t, d, to: dict, ease="inout"):
        self.evs.append({"object_id": oid, "action": "animate", "start_s": round(t, 3), "end_s": round(t + d, 3), "to": to, "ease": ease})

    def draw(self, oid, t, d=0.6):
        self.evs.append({"object_id": oid, "action": "draw", "start_s": round(t, 3), "end_s": round(t + d, 3), "ease": "inout"})

    def pulse(self, oid, t, d=0.5):
        self.evs.append({"object_id": oid, "action": "pulse", "start_s": round(t, 3), "end_s": round(t + d, 3)})

    def sound(self, t, role, gain_db=None):
        e = {"t": round(t, 2), "role": role}
        if gain_db is not None:
            e["gain_db"] = gain_db
        self.sfx.append(e)

    # ---------- chữ ----------
    def _chung(self) -> bool:
        """chữ theo bộ chữ chung của app (thagent/cum_chu.py): video mới, giao diện mặc định — kênh có phong cách riêng / video bản cũ giữ chữ cũ."""
        from .. import fonts as FT
        return bool(getattr(self.K, "kk", None)) and FT.current() not in FT.SCRIPT

    def title(self, text, t, size="l", hl=None, color=None, ry=0.45, region="text", font="black", hl_color=None, style="up", **k) -> str:
        """tiêu đề/điểm nhấn lớn. dọc: dải trên, căn giữa; ngang: cột trái, căn trái. hl = cụm tô màu nhấn."""
        K = self.K
        x, align, anchor, mw = K.text_anchor(region)
        y = K.at_zone(region, 0.5, ry)[1]
        sz = SIZES[size][0 if K.V else 1] if isinstance(size, str) else size
        sz = fit_size(text, font, sz, mw * 0.96)     # dòng tự ngắt (\n) phải vừa cột, không để renderer bẻ giữa cụm
        o = {"type": "text", "text": text, "font": font, "size": sz, "color": color or K.th["text"], "space": "screen", "x": x, "y": y,
             "max_w": mw, "align": align, "anchor": anchor, "line_h": 1.22, "shadow": 0.25, **k}
        if self._chung() and font in ("black", "display") and not color and not k and sz >= 60 and len(text) <= 34 and align in ("center", "left"):
            return self.add({"type": "cum", "main": text, "text": text, "mau": K.th["accent"], "size": int((SIZES[size][0 if K.V else 1] if isinstance(size, str) else size) * 1.12), "max_w": mw * 0.96, "space": "screen", "x": x, "y": y,
                             "anchor": "left" if align == "left" else "center"}, t - 0.08, "up" if style in ("pop", "scale") else style, 0.4)
        if hl:
            o["highlight"] = {"match": hl, "color": hl_color or K.th["accent"]}
        return self.add(o, t - 0.08, style, 0.4)

    def lead(self, t0, t1=None, text=None, ry=0.8, size=None, region="text", hl=None, **k) -> str:
        """câu dẫn chạy theo lời (word_times thật). Không truyền text → lấy đúng lời trong [t0, t1)."""
        K = self.K
        t1 = t1 or self.t1
        text = text or K.text_between(t0, t1)
        x, align, anchor, mw = K.text_anchor(region)
        o = {"type": "text", "text": text, "font": "semi", "size": size or (48 if K.V else 46), "color": K.th["muted"], "space": "screen",
             "x": x, "y": K.at_zone(region, 0.5, ry)[1], "max_w": mw, "align": align, "anchor": anchor, "shadow": 0,
             "word_times": K.wt(t0, t1)[:len(text.split())], **k}
        if hl:
            o["highlight"] = {"match": hl, "color": K.th["accent"]}
        return self.add(o, t0 - 0.05, "fade", 0.2)

    def tag(self, text, t, ry=0.12, color=None, region="text") -> str:
        """nhãn nhỏ dạng viên thuốc (ngày, chuyên mục, “TUY NHIÊN”)."""
        K = self.K
        x0, y0, x1, y1 = K.zone(region)
        sz = 40
        w = len(text) * sz * 0.62 + sz * 1.4
        x = (x0 + x1) / 2 if K.V else x0 + w / 2
        y = y0 + (y1 - y0) * ry
        fill = color or K.th["accent"]
        rid = self.add({"type": "rect", "w": w, "h": sz * 1.9, "r": sz * 0.95, "fill": fill, "space": "screen",
                        "x": x, "y": y, **({"_tag": 1} if getattr(K, "kk", None) else {})}, t, "pop", 0.35)
        ink = K.th["ink_on_accent"]
        if abs(_lum(fill) - _lum(ink)) < 0.35:              # nhãn nền sáng mà chữ cũng sáng (vd look tối giản alt = trắng) → chữ tối
            ink = "#111111" if _lum(fill) > 0.5 else "#FFFFFF"
        self.add({"type": "text", "text": text, "font": "black", "size": sz, "color": ink, "parent": rid, "x": 0, "y": 0,
                  "shadow": 0})
        return rid

    # ---------- minh họa ----------
    def icons(self, items, region="main", size=None, ring=True, connect=False, color=None) -> list[str]:
        """items [(icon, nhãn, t)] — nút icon có nhãn, tự xếp hàng/lưới. connect=True: nét đứt nối các nút."""
        K = self.K
        pos, cw = K.grid(len(items), region)
        sz = size or ((210 if K.V else 150) if len(items) <= 2 else (170 if K.V else 120) if len(items) <= 3 else (135 if K.V else 95))
        sz = min(sz, cw * 0.5) if cw else sz      # ô kính hiển thị ≈ 1,5 × cỡ icon (cả quầng ≈ 2,5×): chiếm ≤ ~75% bề ngang ô lưới → không chạm / chồng nhau
        col = _vis(color or K.th["accent"], K.th["panel"], K.th["text"] if _lum(K.th["text"]) < 0.5 else "#1B2F5B")
        ids = []
        for (name, label, t), (x, y) in zip(items, pos):
            name = to3d(name)
            g3 = {"tile": "glass", "bg": None} if name.startswith("3d:") else {}
            ids.append(self.add({"type": "icon", "name": name, "size": sz, "color": col, "bg": K.th["panel"], "bg_r": sz * 1.15,
                                 **g3, "ring": col if ring else None, "ring_w": 5, "x": x, "y": y - 40, "label": label,
                                 "label_size": 48 if K.V else 36, "label_color": "#FFFFFF", "label_stroke": 7, "space": "screen", "shadow": 0.25}, t, "pop", 0.35))
        if connect:
            for a, b in zip(ids, ids[1:]):
                lid = self.add({"type": "line", "from": a, "to": b, "width": 5, "color": K.th["muted"], "dash": 16, "gap": 10,
                                "trim_start": sz * 1.3, "trim_end": sz * 1.3, "layer": -1, "space": "screen", "progress": 0})
                tb = next(t for (_, _, t), i in zip(items, ids) if i == b)
                self.draw(lid, tb - 0.35, 0.4)
        return ids

    def mg(self, kind: str, t0: float, t1: float | None = None, **p) -> str:
        """cảnh Motion Graphics có bố cục + chuyển động (mẫu dùng chung với Talking Head — thagent/mg2.py, HyperFrames):
        chart, money, notif, question, photos, doc, iconrow, chips, compare, checklist, custom. Tham số như plan.mg2 của Talking Head
        (at = [giây voice…] để từng mục hiện đúng lúc nói; region = "center" | "main" — mặc định: cảnh có tiêu đề → vùng minh hoạ,
        không có tiêu đề → giữa khung);
        mặc định bg="none" (nền của cảnh V2M phía sau). Icon "3d:<id>" (kho chung). Ảnh: đường dẫn trong dự án."""
        from .. import mg2 as M
        K = self.K
        t1 = self.t1 if t1 is None else t1
        if kind == "mapdraw" and self._local_map(t0, t1, p):
            return "localmap"
        if K.th.get("mg_tone") and p.get("tone") in (None, "gold"):   # tông MG theo look của video
            p["tone"] = K.th["mg_tone"]
        for im in p.get("images") or []:
            if not Path(im["src"]).is_absolute():
                im["src"] = str(K.pdir / im["src"])
        chi_chu = False
        if kind == "custom" and getattr(K, "kk", None) and isinstance(p.get("html"), str):
            p["html"] = _go_nen(p["html"])
            p["css"] = _go_nen_css(p["html"], str(p.get("css") or ""))
            p.setdefault("fade_out", False)              # giữ hình tới điểm cắt / hết phim, không mờ về nền trống
            chi_chu = _chi_chu(p)
        if p.get("at"):                                  # mốc tuyệt đối (giây voice) → tính từ đầu cảnh
            p["at"] = [round(float(a) - t0, 3) for a in p["at"]]
        for pp in p.get("people") or []:                 # m_portrait: ảnh chân dung trong dự án
            if isinstance(pp, dict) and isinstance(pp.get("image"), str) and Path(pp["image"]).suffix and not Path(pp["image"]).is_absolute():
                pp["image"] = str(K.pdir / pp["image"])
        for key in ("pins", "lines", "labels", "people"):  # mẫu toàn khung (thagent/fx.py, m_object, m_portrait): mốc từng ghim / cụm chữ / nhãn / người
            p[key] = [dict(x, at=round(float(x["at"]) - t0, 3)) if isinstance(x, dict) and "at" in x else x for x in p.get(key) or []] or p.get(key)
        if p.get("hit_at") is not None and t1 is not None:   # hit_at = giây TỪ ĐẦU CẢNH; lỡ đưa giây voice (≥ độ dài cảnh) → đổi, kẻo số đếm chưa tới đích đã sang cảnh
            h = float(p["hit_at"])
            if h > t1 - t0 and t0 <= h <= t1 + .5:
                p["hit_at"] = round(h - t0, 3)
        if p.get("routes"):
            p["routes"] = [list(r[:2]) + ([round(float(r[2]) - t0, 3)] if len(r) > 2 else []) for r in p["routes"]]
        for key in ("image", "logo", "center"):
            v = p.get(key)
            if isinstance(v, str) and not v.startswith("3d:") and Path(v).suffix and not Path(v).is_absolute():
                p[key] = str(K.pdir / v)
        for key in ("input", "engine", "output"):
            for kk in ("image", "logo", "icon"):
                v = (p.get(key) or {}).get(kk)
                if isinstance(v, str) and not v.startswith("3d:") and Path(v).suffix and not Path(v).is_absolute():
                    p[key][kk] = str(K.pdir / v)
        from .. import fx as FX
        if kind in FX.FULL:
            p["region"] = None                           # toàn khung, tự vẽ nền
            if kind.startswith("m_") and not (p.get("bgv") or p.get("theme") or p.get("over")):
                from .. import minimal as MZ               # nền tối giản: bộ 3 kiểu riêng của video, xoay theo cảnh (không lặp liền)
                from . import variety as VR
                if not getattr(K, "_mz_set", None):
                    K._mz_set, K._mz_i = VR.bg_set(K.pdir), 0
                p["bgv"] = MZ.bg_at(K._mz_set, K._mz_i)
                K._mz_i += 1
            if K.look:                                   # nền của cảnh toàn khung theo look của video
                from . import looks as LK
                L = LK.LOOKS[K.look]
                p.setdefault("_base", L["bgs"][0][2] or "#121212")
                p.setdefault("_glow", L["bgs"][0][1] if L["bgs"][0][0] != "charcoal" else L["accent"])
        has_text = any(o.get("type") in ("text", "cum") and o.get("role") != "caption" and o.get("space") == "screen" for o in self.objs)
        region = p.pop("region", "main" if has_text else "center")   # cảnh không có tiêu đề → MG căn GIỮA khung (không lệch một bên)
        sc = dict(id=K.uid("mg"), kind=kind, start=0, end=0, bg=p.pop("bg", "none"), **p)
        if K.look:                                       # phong cách kênh: CSS đè khung thẻ / font / màu chữ của MG
            from . import looks as LK
            sc["_skin"] = LK.skin_css(K.look)
            L = LK.LOOKS[K.look]
            if L.get("pack"):                            # bộ chuyển động riêng của kênh (thagent/packs.py)
                sc["_pack"] = L["pack"]
                sc["_pal"] = {"ink": L.get("ink_text", "#1B2F5B"), "acc": L["accent"], "acc2": L["alt"], "paper": L["bgs"][0][1], **(L.get("pal") or {})}
                sc["_onmedia"] = any(o.get("role") == "backdrop" for o in self.objs)
            if LK.LOOKS[K.look].get("light"):
                sc["light"] = True
            if K.kk and sc.get("_onmedia"):
                sc["_mat"] = [m for o in self.objs if o.get("role") == "backdrop" and o.get("src")
                              for m in _mat_nen(K.pdir / o["src"], float(o.get("in", 0) or 0), (t1 - t0) * float(o.get("rate", 1) or 1), K.W, K.H, o.get("tam"), _phong(o)[2])]
                sc["_day"] = round(K.zone("caption")[1] / K.H - .02, 3)
                sc["quang"] = True                       # nền dịu đúng chỗ sau chữ (render._quang) thay cho dải tối phủ cả phần trên khung
        if sc["bg"] == "none" and region:
            if region == "center":
                cap_top = K.zone("caption")[1]        # chừa dải phụ đề phía dưới
                sc["box"] = [K.W * 0.08, K.H * 0.08, K.W * 0.92, cap_top - K.H * 0.03]
            else:
                sc["box"] = list(K.zone(region))       # căn + co cả cụm vào vùng minh hoạ của khung (không đè tiêu đề / phụ đề)
        D = round(t1 - t0, 3)
        if getattr(K, "kk", None) and kind not in ("brand", "custom", "clip"):
            from .. import kho_kieu as KK
            sc = KK.gan(sc, K.kk, K._kk_i)
            K._kk_i += 1
        giu = getattr(K, "kk", None) and t1 >= self.t1 - .05          # hết cảnh thì cắt / chuyển cảnh thẳng: giữ hình trọn tới đó, không tự mờ về nền trống
        if giu and t1 >= K.T - .05:
            sc["fade_out"] = False
        lop = M.layer(sc, K.W, K.H, D)
        if giu:
            lop.setdefault("exit", {"type": "none"})
        ics = [str(it.get("icon")) for it in (p.get("items") or []) if isinstance(it, dict) and it.get("icon")]
        ics += [str(x) for x in (p.get("icons") or []) if isinstance(x, str)]
        oid = self.add({"type": "hf", "kind": kind, **({"_chi_chu": 1} if chi_chu else {}), "full": kind in FX.FULL, "space": "screen", "layer": -20,   # trên nền b-roll (-40), dưới chữ
                        "_icons": ics,
                        "_photos": [str(pp["image"]) for pp in p.get("people") or [] if isinstance(pp, dict) and pp.get("image")],   # ảnh THẬT người được nhắc tên (kiểm entities)
                        "spec": {"layers": [lop]},
                        "beats": M.beats(sc, D)}, t0, style="fade", d=0.01)
        self.hide(oid, t1, "fade", 0.01)
        from .sfxkit import manifest as _man
        modern = "swoosh" in _man()
        role = ({"mgtrans_01": "swoosh", "card_01": "blip", "u_money": "money", "tick_01": "data", "soft_00": "swoosh", "hit_03": "swoosh"}
                if modern else {"mgtrans_01": "transition", "card_01": "pop", "u_money": "money", "tick_01": "data", "soft_00": "paper"})
        last, tk = -9.0, 0
        for t, asset, g in M.sfx(sc, D):
            if asset.startswith("tick_") and g <= -23:      # tick số chạy: V2M lấy 1/2 (đỡ dày — đã có nhạc nền)
                tk += 1
                if tk % 2 == 0:
                    continue                # SFX theo chuyển động của mẫu (vai trò trong kho sfx_v2m), thưa ≥ 0,45s
            r = asset[5:] if asset.startswith("role:") else "tick" if asset.startswith("tick_") else \
                "swoosh" if asset == "u_swish" else role.get(asset, "success" if asset.startswith("check") else
                                                                     ("blip" if modern else "pop") if asset.startswith("pop") else ("blip" if modern else "click"))
            if t - last < 0.45 and r in ("blip", "pop", "click"):
                continue
            if t <= 0.05 and modern and r == "swoosh":     # điểm cắt cảnh đã có swoosh chuyển cảnh tự động
                continue
            last = t
            self.sound(t0 + t, r, -22 if asset.startswith("tick_") else None)   # tick số chạy: nhỏ, dồn dập
        return oid

    def cards(self, items, region="main", w=None, h=None) -> list[str]:
        """items [(icon, chữ, t)] — thẻ nền sáng/tối có icon trên, chữ dưới."""
        K = self.K
        pos, cw = K.grid(len(items), region)
        w = w or min(cw * 0.92, 360)
        h = h or w * 1.15
        ids = []
        for (name, text, t), (x, y) in zip(items, pos):
            rid = self.add({"type": "rect", "w": w, "h": h, "r": 30, "fill": K.th["panel"], "shadow": 0.25, "space": "screen", "x": x, "y": y},
                           t, "pop", 0.35)
            self.add({"type": "icon", "name": name, "size": w * 0.36, "color": K.th["accent"], "parent": rid, "x": 0, "y": -h * 0.14})
            self.add({"type": "text", "text": text, "font": "bold", "size": 40 if K.V else 36, "color": K.th["text"], "max_w": w * 0.86, "line_h": 1.1,
                      "parent": rid, "x": 0, "y": h * 0.27, "shadow": 0})
            ids.append(rid)
        return ids

    def stat(self, value, t, label=None, prefix="", suffix="", decimals=0, color=None, region="main", ry=0.42, count_d=0.9) -> str:
        """số liệu lớn chạy số + nhãn dưới. Chỉ dùng số có trong lời/nguồn."""
        K = self.K
        x, y = K.at_zone(region, 0.5, ry)
        year = not decimals and float(value).is_integer() and 1900 <= value <= 2100      # năm: 2014, không “2.014”
        if self._chung():
            from ..cum_chu import don_vi
            dinh, dv = don_vi(suffix)
            cid = self.add({"type": "cum", "text": str(label or ""), "value": value if year else 0, "dich": value, "prefix": prefix, "suffix": dinh, "don_vi": dv, "decimals": decimals, "group": not year,
                            "phu": str(label or ""), "mau": color or K.th["accent"], "size": 300 if K.V else 220, "max_w": K.F.width(region) * 0.94,
                            "space": "screen", "x": x, "y": y}, t, "up", 0.35)
            if not year:
                self.evs.append({"object_id": cid, "action": "count", "start_s": round(t, 3), "end_s": round(t + (count_d or .1), 3), "to": {"value": value}, "ease": "out"})
            return cid
        cid = self.add({"type": "counter", "value": value if year else 0, "prefix": prefix, "suffix": suffix, "decimals": decimals,
                        "font": "black", "group": not year,
                        "size": 300 if K.V else 220, "color": color or K.th["accent"], "space": "screen", "x": x, "y": y}, t, "pop", 0.35)
        if year:                                   # năm không chạy số từ 0 (vô nghĩa) — hiện thẳng
            count_d = 0
        if count_d:
            self.evs.append({"object_id": cid, "action": "count", "start_s": round(t, 3), "end_s": round(t + count_d, 3),
                             "to": {"value": value}, "ease": "out"})
        if label:
            from . import draw as D
            lsz, mw = (60 if K.V else 48), K.F.width(region) * 0.9
            n = max(1, -(-int(D.font("black", lsz).getlength(label)) // int(mw)))    # nhãn dài xuống dòng → dời xuống, không chạm số
            self.add({"type": "text", "text": label, "font": "black", "size": lsz, "color": K.th["text"], "space": "screen", "x": x,
                      "y": y + (228 if K.V else 172) + (n - 1) * lsz * 0.6, "max_w": mw, "shadow": 0}, t + 0.25, "up", 0.35)
        return cid

    def compare(self, a, b, t_a, t_b, vs="VS", region="main") -> list[str]:
        """so sánh hai vế: a/b = (icon, nhãn) hoặc (icon, nhãn, màu)."""
        K = self.K
        (x1, y), (x2, _) = K.grid(2, region)[0]
        if K.V:                                   # dọc: hai vế tách hẳn hai bên (ô icon + nhãn không chạm nhau)
            x1, x2 = K.W * 0.27, K.W * 0.73
        ids = []
        for (it, t, x, c0) in ((a, t_a, x1, K.th["good"]), (b, t_b, x2, K.th["alt"])):
            col = _vis(it[2] if len(it) > 2 else c0, K.th["panel"], K.th["text"] if _lum(K.th["text"]) < 0.5 else "#1B2F5B")
            sz = min(130 if K.V else 105, abs(x2 - x1) * 0.26)      # ô kính ≈ 1,5×, cả quầng ≈ 2,5× cỡ icon: hai ô cách nhau ≥ ~40% khoảng giữa — không to, không chồng nhau
            nm = to3d(it[0])
            g3 = {"tile": "glass", "bg": None} if nm.startswith("3d:") else {}
            ids.append(self.add({"type": "icon", "name": nm, "size": sz, "color": col, "bg": K.th["panel"], "bg_r": sz, **g3, "ring": col,
                                 "ring_w": 5, "x": x, "y": y - 40, "label": it[1], "label_size": 46 if K.V else 38, "label_color": "#FFFFFF", "label_stroke": 7,
                                 "space": "screen"}, t, "pop", 0.35))
        self.add({"type": "text", "text": vs, "font": "black", "size": 64 if K.V else 52, "color": K.th["text"], "space": "screen", "x": (x1 + x2) / 2,
                  "y": y - 30, "shadow": 0}, min(t_a + 0.4, t_b - 0.1), "fade", 0.3)
        return ids

    def bullets(self, items, region="main", pill=True, size=None) -> str:
        """danh sách từng mục theo lời: items [(chữ, t)]."""
        K = self.K
        n = len(items)
        sz = size or (52 if K.V else 46)
        gap = sz * (2.3 if pill else 1.7)
        x0, y0, x1, y1 = K.zone(region)
        x = (x0 + x1) / 2 if pill else x0 + 40
        y = (y0 + y1) / 2 - gap * (n - 1) / 2
        o = {"type": "list", "style": "pill" if pill else "dot", "size": sz, "gap": gap, "x": x, "y": y, "space": "screen",
             "items": [{"text": s, "t": round(t, 3)} for s, t in items]}
        if pill:
            o.update(pill_fill=K.th["alt"], pill_text="#FFFFFF")
        return self.add(o, items[0][1] - 0.1, "fade", 0.1)

    def quote(self, text, t, source=None, highlight=None, region="main") -> str:
        K = self.K
        x, y = K.F.center(region) if not K.centered() else ((K.zone(region)[0] + K.zone(region)[2]) / 2, (K.zone(region)[1] + K.zone(region)[3]) / 2)
        return self.add({"type": "quote", "text": text, "source": source, "highlight": highlight, "highlight_t": t + 0.6,
                         "w": min(K.F.width(region) * 0.92, 900), "size": 40, "x": x, "y": y, "space": "screen"}, t, "up", 0.45)

    def image(self, src, t, label=None, source=None, region="main", w=None, h=None) -> str:
        """ảnh thật (bắt buộc ghi nguồn) hoặc ảnh minh họa có nhãn."""
        K = self.K
        x, y = K.at_zone(region, 0.5, 0.5)
        w = w or min(K.F.width(region) * 0.8, (K.zone(region)[2] - K.zone(region)[0]) * 0.8)
        h = h or w * (0.62 if not K.V else 0.75)
        return self.add({"type": "image", "src": src, "w": w, "h": h, "r": 24, "label": label, "source": source, "x": x, "y": y - 30,
                         "space": "screen"}, t, "scale", 0.45)

    def bars(self, data, t, unit="", region="main", d=1.2) -> str:
        """biểu đồ cột: data [(nhãn, giá trị)] — chỉ số liệu có nguồn."""
        K = self.K
        x, y = K.F.center(region) if not K.centered() else ((K.zone(region)[0] + K.zone(region)[2]) / 2, (K.zone(region)[1] + K.zone(region)[3]) / 2)
        bid = self.add({"type": "bars", "data": [{"label": l, "value": v} for l, v in data], "unit": unit, "w": K.F.width(region) * 0.8,
                        "h": K.F.height(region) * 0.5, "x": x, "y": y, "progress": 0, "space": "screen"}, t, "fade", 0.3)
        self.animate(bid, t, d, {"progress": 1}, "out")
        return bid

    def meter(self, value, t, label=None, region="main", ry=0.6, color=None) -> str:
        """thanh mức độ 0–1 (không hiện %) — mức cao/thấp, tiến độ."""
        K = self.K
        x, y = K.at_zone(region, 0.5, ry)
        pid = self.add({"type": "progress", "w": K.F.width(region) * 0.75, "h": 34, "value": value, "color": color or K.th["alt"],
                        "track": K.th["panel"], "show_value": False, "x": x, "y": y, "progress": 0, "space": "screen"}, t, "fade", 0.3)
        self.animate(pid, t, 0.9, {"progress": 1}, "out")
        if label:
            self.add({"type": "text", "text": label, "font": "bold", "size": 38, "color": K.th["text"], "space": "screen", "x": x, "y": y - 70,
                      "shadow": 0}, t, "up", 0.3)
        return pid

    def arrow(self, a, b, t, d=0.5, color=None, dash=None) -> str:
        """mũi tên nối hai đối tượng (id) hoặc hai điểm [x,y] trên màn hình."""
        o = {"type": "line", "from": a, "to": b, "width": 6, "color": color or self.K.th["muted"], "arrow": True, "progress": 0,
             "trim_start": 110 if isinstance(a, str) else 0, "trim_end": 120 if isinstance(b, str) else 0, "space": "screen", "layer": -1}
        if dash:
            o.update(dash=dash, gap=10)
        lid = self.add(o)
        self.draw(lid, t, d)
        return lid

    # ---------- ảnh (tải bằng: .venv/bin/python -m thagent.tools img <dự-án> <url> i_ten.jpg [nguồn]) ----------
    def _img_meta(self, src, label, source, real):
        """ảnh minh họa → nhãn “Hình ảnh minh họa”; ảnh đúng chủ thể (real=True) → nhãn = tên chủ thể. Nguồn lấy từ illus_sources.json."""
        import json as _j
        src = src if "/" in src else f"assets_web/{src}"
        if source is None:
            sj = self.K.pdir / "assets_web" / "illus_sources.json"
            try:
                source = _j.loads(sj.read_text(encoding="utf-8")).get(Path(src).name)
            except Exception:
                source = None
        if source and "://" in str(source):
            source = re.sub(r"^https?://(www\.)?", "", str(source)).split("/")[0]   # chỉ tên miền cho gọn
        # trên video chỉ ghi loại ảnh; nguồn KHÔNG hiện (người dùng tự ghi khi đăng bài) — vẫn lưu ở assets_web/illus_sources.json
        from .. import fonts as FT
        return src, FT.label(real), None

    def photo(self, src, t, label=None, source=None, real=False, region="main", w=None, h=None, kb=True, style="scale",
              ry=0.5, **k) -> str:
        """ảnh lớn bo góc, zoom/trượt chậm (Ken Burns) suốt lúc hiện, nhãn + nguồn dưới ảnh. style: scale | mask_left (quét mở) | up."""
        K = self.K
        src, label, source = self._img_meta(src, label, source, real)
        x, y = K.at_zone(region, 0.5, ry)
        w = w or K.F.width(region) * (0.86 if K.V else 0.84)
        to = getattr(K, "kk", None) and not K.V and h is None and region == "main" and ry == 0.5 and not K.centered()
        if to and w == K.F.width(region) * .84:                  # ngang, ảnh đứng cạnh cột chữ: ảnh to đầy nửa phải, không để trống nửa dưới
            w, h, y = K.F.width(region) * .96, 720, y + 40
        h = h or w * (0.72 if K.V else 0.6)
        o = {"type": "image", "src": src, "w": w, "h": h, "r": 26, "label": label, "source": source, "x": x, "y": y - 40,
             "space": "screen", "shadow": 0.35, **k}
        if _is_video(src):            # b-roll: khung video bo góc như ảnh, không phủ kín khung
            o.update(type="video", **{"in": k.get("in", 0.0), "rate": k.get("rate", 1.0)})
            kb = False
        if kb:
            o["kb"] = kb if isinstance(kb, dict) else {"z": [1.03, 1.14], "pan": [-0.3, 0.1, 0.3, -0.1]}
        return self.add(o, t, style, 0.5 if style == "scale" else 0.7)

    def logo(self, src, t, label=None, region="main", ry=0.42, size=None, x=None, dim=True, until=None, y=None) -> str:
        """BIỂU TƯỢNG / icon app chính thức (python -m thagent.tools logo …) xuất hiện kiểu reveal: nền video tối dần (vignette),
        biểu tượng giữ nguyên màu trong Ô KÍNH TRẮNG bo góc (biểu tượng trắng → ô kính tối; icon app kín ô → giữ ô của nó),
        quầng sáng nhẹ gradient màu hãng, bật lên, nhịp nhẹ. size: chiều cao ô; until: giây tắt (mặc định hết cảnh)."""
        from .. import brandkit as BK
        K = self.K
        cx, cy = K.at_zone(region, 0.5, ry)
        cx = x if x is not None else cx
        cy = y if y is not None else cy
        sz = size or (360 if K.V else 280)
        g = BK.logo_plate(K.pdir / src)                              # ô kính trắng + logo giữ màu + quầng nhẹ màu hãng
        gw, gh, mx, my = BK.plate_box(g)
        pw, ph = gw - 2 * mx, gh - 2 * my                            # cỡ ô (không tính lề quầng / bóng)
        s = min(sz * 0.9 / ph, min(K.W * (0.8 if K.V else 0.5), sz * 3.2) / pw)
        if ph * s < sz * 0.42:                                       # logo rất dài hẹp: chữ logo đủ cao để đọc
            s = min(sz * 0.42 / ph, K.W * (0.88 if K.V else 0.6) / pw)
        if dim and not any(o.get("_logodim") for o in self.objs):
            v = BK.vignette(K.pdir, K.W, K.H)
            self.add({"type": "image", "src": str(v.relative_to(K.pdir)), "w": K.W, "h": K.H, "r": 0, "shadow": 0, "fit": "fill",
                      "space": "screen", "x": K.W / 2, "y": K.H / 2, "layer": -30, "_logodim": True}, t - 0.15, "fade", 0.35)   # ngay trên video nền, dưới chữ
        lid = self.add({"type": "image", "src": str(g.relative_to(K.pdir)), "w": gw * s, "h": gh * s, "r": 0,
                        "shadow": 0, "fit": "contain", "space": "screen", "x": cx, "y": cy, "layer": 14, "logo": True},
                       t, "pop", 0.45)
        self.pulse(lid, t + 0.55)
        if label:
            self.add({"type": "text", "text": label, "font": "black", "size": 60 if K.V else 48, "color": "#FFFFFF", "space": "screen",
                      "x": cx, "y": cy + ph * s / 2 + 70, "shadow": 0.6, "layer": 14, "spacing": 1.5}, t + 0.2, "up", 0.35)
        if until is not None:
            self.hide(lid, until, "fade", 0.25)
        return lid

    def photos(self, items, region="main", real=False) -> list[str]:
        """2–3 ảnh lần lượt theo lời: items [(src, nhãn, t)] — ảnh mới trượt lên chồng, ảnh trước lùi nhẹ/nghiêng."""
        K = self.K
        x, y = K.F.center(region) if not K.centered() else ((K.zone(region)[0] + K.zone(region)[2]) / 2, (K.zone(region)[1] + K.zone(region)[3]) / 2)
        w = K.F.width(region) * (0.8 if K.V else 0.7)
        h = w * (0.66 if K.V else 0.58)
        ids = []
        for i, (src, label, t) in enumerate(items):
            s_, lab, srcn = self._img_meta(src, label, None, real)
            rot = (-4, 3, -2)[i % 3]
            o = {"type": "image", "src": s_, "w": w, "h": h, "r": 22, "label": lab, "source": srcn, "space": "screen",
                 "x": x + (i - (len(items) - 1) / 2) * 26, "y": y - 40 + i * 14, "rot": rot, "shadow": 0.45,
                 "kb": {"z": [1.02, 1.1], "pan": [0.2 * (-1) ** i, 0, -0.2 * (-1) ** i, 0]}, "layer": i}
            if _is_video(s_):
                o.update(type="video", **{"in": 0.0, "rate": 1.0}); o.pop("kb")
            oid = self.add(o, t, "up", 0.5)
            for prev in ids:
                self.animate(prev, t, 0.45, {"scale": 0.92, "opacity": 0.55})
            ids.append(oid)
        return ids

    def before_after(self, src_a, src_b, t_a, t_b, labels=("TRƯỚC", "SAU"), region="main") -> list[str]:
        """trước / sau: ảnh sau quét mở đè lên ảnh trước đúng lúc nói; nhãn góc + dòng nguồn đổi theo ảnh đang thấy."""
        K = self.K
        x, y = K.F.center(region) if not K.centered() else ((K.zone(region)[0] + K.zone(region)[2]) / 2, (K.zone(region)[1] + K.zone(region)[3]) / 2)
        w = K.F.width(region) * 0.86
        h = w * (0.72 if K.V else 0.6)
        ids = []
        for i, (src, t, lab, style) in enumerate(((src_a, t_a, labels[0], "scale"), (src_b, t_b, labels[1], "mask_left"))):
            s_, cap, srcn = self._img_meta(src, None, None, False)
            oid = self.add({"type": "image", "src": s_, "w": w, "h": h, "r": 26, "space": "screen", "x": x, "y": y - 30,
                            "shadow": 0.35, "kb": {"z": [1.02, 1.08]}, "layer": i}, t, style, 0.6 if style == "scale" else 0.9)
            t_lab = t + (0.0 if i == 0 else 0.85)          # nhãn ảnh sau hiện khi ảnh đã phủ kín
            tg = self.add({"type": "rect", "w": len(lab) * 26 + 60, "h": 64, "r": 32, "fill": K.th["accent"], "space": "screen",
                           "x": x - w / 2 + len(lab) * 13 + 60, "y": y - 30 - h / 2 + 52, "layer": 5 + i}, t_lab, "pop", 0.3)
            self.add({"type": "text", "text": lab, "font": "black", "size": 34, "color": K.th["ink_on_accent"], "parent": tg, "x": 0, "y": 0,
                      "shadow": 0})
            ct = self.add({"type": "text", "text": cap, "font": "semi", "size": 26,
                           "color": K.th["muted"], "space": "screen", "x": x, "y": y - 30 + h / 2 + 52, "line_h": 1.25, "shadow": 0,
                           "role": "source"}, t_lab, "fade", 0.25)
            if i == 0:
                self.hide(tg, t_b + 0.55, "fade", 0.2)
                self.hide(ct, t_b + 0.55, "fade", 0.2)
            ids.append(oid)
        self.hide(ids[0], t_b + 0.95, "fade", 0.1)     # ảnh sau đã phủ kín → bỏ ảnh trước
        return ids

    def photo_bg(self, src, t=None, dim=0.55, source=None, real=False, **k) -> str:
        """ảnh / video (.mp4) làm nền cả khung (tối đi để chữ lớn đè lên đọc rõ) — câu mở đầu, câu kết, chuyển chương;
        Text to Video: video minh hoạ phủ kín khung (dim 0.3–0.4, in=giây bắt đầu trong clip). real=True: ảnh thật đúng chủ thể đang nói."""
        K = self.K
        s_, _, srcn = self._img_meta(src, None, source, False)
        o = {"type": "image", "src": s_, "w": K.W, "h": K.H, "r": 0, "space": "screen", "x": K.W / 2, "y": K.H / 2,
             "dim": dim, "shadow": 0, "layer": -40, "role": "backdrop", "kb": {"z": [1.04, 1.16], "pan": [0, 0.2, 0, -0.2]}}
        if real:
            from .. import fonts as FT
            o["label"] = FT.label(True)
        if _is_video(s_):             # b-roll phủ kín khung (Text to Video): video nền tối nhẹ, chữ / thẻ số đè lên
            o.update(type="video", **{"in": k.get("in", 0.0), "rate": k.get("rate", 1.0)})
            o["kb"] = {"z": [1.0, 1.06], "pan": [0, 0, 0, 0]}
        t_ = self.t0 if t is None else t
        prev = getattr(self, "_bg_prev", None)
        if getattr(K, "kk", None):     # video mới: ảnh sáng rõ, app chỉ làm dịu quầng quanh chữ; phủ dư mép vài px; đầu cảnh ảnh có sẵn (không lộ nền trống lúc chuyển cảnh)
            o.update(dim=min(dim, .8) if dim >= .8 else _dim_vua(K.pdir / s_ if not Path(s_).is_absolute() else Path(s_), float(k.get("in", 0) or 0)), quang=1, w=K.W + 16, h=K.H + 16)
            tam = _tam_mat(K.pdir / s_, float(k.get("in", 0) or 0), (self.t1 - t_) * float(k.get("rate", 1) or 1), K.W, K.H, getattr(self, "_mat_ben", None), max(_phong(o)[:2]))
            m_ = _mat_nen(K.pdir / s_, float(k.get("in", 0) or 0), (self.t1 - t_) * float(k.get("rate", 1) or 1), K.W, K.H, tam, _phong(o)[2])
            if m_ and getattr(self, "_mat_ben", None) is None:
                self._mat_ben = min(1, max(0, sorted((a[0] + a[2]) / 2 for a in m_)[len(m_) // 2]))
            if tam:
                o["tam"] = tam
                if o["type"] == "image":                  # ảnh tĩnh: dời bằng độ lệch của chuyển động chậm (−1..1 theo phần dư)
                    iw, ih = _mat_goc(K.pdir / s_, float(k.get("in", 0) or 0), (self.t1 - t_) * float(k.get("rate", 1) or 1))[:2]
                    pan = list(o["kb"]["pan"])
                    for i, z in enumerate(_phong(o)[:2]):
                        for c, n, N in ((0, iw, K.W), (1, ih, K.H)):
                            if tam[c] != .5:
                                pan[2 * i + c] = round(max(-1, min(1, (tam[c] - .5) * 2 / max(1 - N / (n * max(K.W / iw, K.H / ih) * z), .02))), 3)
                    o["kb"]["pan"] = pan
        oid = self.add(o, t_, "fade", 0.01 if getattr(K, "kk", None) and not prev and t_ <= self.t0 + .06 else 0.6)
        from .. import fonts as FT
        if prev:                       # đổi nền trong cùng cảnh: nền cũ tắt sau khi nền mới hiện hẳn, nhãn giữ nguyên (không chồng 2 nhãn)
            self.hide(prev[0], t_ + 0.6, "fade", 0.01)
            lab = prev[1]
        else:
            lab = None
        if not prev and FT.SHOW_LABEL:
            lab = self.add({"type": "text", "text": FT.label(), "font": "medium", "size": 22, "color": "#FFFFFF",
                            "space": "screen", "x": K.W / 2, "y": K.F.center("source")[1], "shadow": 0.6, "role": "source", "layer": 30},
                           t_, "fade", 0.4)
        self._bg_prev = (oid, lab)
        return oid

    def photo_pin(self, photo_id, rx, ry, text, t, color=None) -> str:
        """chấm chú thích một chi tiết trong ảnh (rx, ry: 0..1 theo khung ảnh) + nhãn nhỏ."""
        K = self.K
        o = next(x for x in self.objs if x["id"] == photo_id)
        px, py = (rx - 0.5) * o["w"], (ry - 0.5) * o["h"]
        col = color or K.th["accent"]
        dot = self.add({"type": "circle", "r": 14, "fill": col, "stroke": "#FFFFFF", "stroke_w": 4, "parent": photo_id, "x": px, "y": py},
                       t, "pop", 0.3)
        tag_w = len(text) * 20 + 50
        tg = self.add({"type": "rect", "w": tag_w, "h": 58, "r": 29, "fill": "#111111", "opacity": 0.85, "parent": photo_id,
                       "x": px + (tag_w / 2 + 26) * (1 if rx < 0.6 else -1), "y": py}, t + 0.15, "fade", 0.3)
        self.add({"type": "text", "text": text, "font": "bold", "size": 30, "color": "#FFFFFF", "parent": tg, "x": 0, "y": 0, "shadow": 0})
        return dot

    # ---------- khối có nhịp / đổi trạng thái ----------
    def spotlight(self, ids, times, d=0.35):
        """làm nổi mục đang nói: tới times[i] thì ids[i] to lên + rõ, các mục khác lùi lại (nhỏ, mờ)."""
        for i, (oid, t) in enumerate(zip(ids, times)):
            for j, other in enumerate(ids):
                if j == i:
                    self.animate(other, t, d, {"scale": 1.12, "opacity": 1.0}, "out")
                elif j < len(times) and times[j] <= t + 1e-3 or j < i:
                    self.animate(other, t, d, {"scale": 0.9, "opacity": 0.45}, "out")

    def keyword(self, text, t, region="main", ry=0.5, color=None, size=None) -> str:
        """từ khóa bật lên đúng lúc nói (viên lớn giữa vùng hình) — dùng khi ý chưa có icon/hình phù hợp."""
        K = self.K
        x, y = K.at_zone(region, 0.5, ry)
        sz = size or (84 if K.V else 60)
        from . import draw as D
        pw = lambda z: D.font("black", int(z)).getlength(text) + z * 1.4       # noqa: E731 — bề rộng viên đo bằng font thật
        while sz > 30 and pw(sz) > K.W * 0.9:                        # cả viên nằm gọn trong khung
            sz -= 2
        w = pw(sz)
        y2 = self._kw_free_y(x, y, w, sz * 2.0, t)                   # không đè lên ảnh / bản đồ / video khung bo góc
        if y2 is None:                                               # khe trống hẹp → thu viên chữ cho vừa
            sz = min(sz, 52 if K.V else 40)
            w = pw(sz)
            y2 = self._kw_free_y(x, y, w, sz * 2.0, t)
        if y2 is None and not K.V:                                    # ngang: ảnh chiếm cột phải → viên chữ sang cột chữ bên trái
            zx0, _, zx1, _ = K.zone("text")
            x = (zx0 + zx1) / 2
            y2 = self._kw_free_y(x, y, w, sz * 2.0, t)
        y = y2 if y2 is not None else y
        ks = K.kw_style()                                            # kiểu chữ nhấn đổi theo video (viên vàng tối đa 2 lần)
        light = ks in ("circle", "tag", "bracket") or (ks == "underline" and K.th.get("look", "").startswith("toi_gian"))   # tối giản: chữ trắng, gạch đỏ
        rid = self.add({"type": "rect", "w": w, "h": sz * 2.0, "r": sz, "fill": (color or K.th["accent"]) if ks == "pill" else None,
                        "space": "screen", "x": x, "y": y, "shadow": 0.3, "_kw": True, "kstyle": ks},
                       t - 0.05, "pop" if ks in ("pill", "tag", "bracket") else "up", 0.35)
        col = K.th["ink_on_accent"] if ks in ("pill", "marker") else "#FFFFFF" if light else (color or K.th["accent"])
        if getattr(K, "kk", None) and ks in ("pill", "marker"):       # chữ trên nền màu nhấn phải tương phản rõ, không bóng
            col = "#111111" if _lum(color or K.th["accent"]) > .55 else "#FFFFFF"
        self.add({"type": "text", "text": text, "font": "black", "size": sz, "color": col, "parent": rid, "x": 0, "y": 0,
                  "shadow": 0 if ks == "pill" or (getattr(K, "kk", None) and ks == "marker") else 0.35})
        return rid

    def _kw_free_y(self, x, y, w, h, t):
        """viên chữ nhấn rơi vào ảnh minh hoạ (ảnh / bản đồ / video bo góc, không phải nền phủ khung) đang hiện → dời lên dải
        tiêu đề phía trên ảnh, hoặc xuống dưới ảnh; nhiều viên thì xếp chồng không đè nhau."""
        K = self.K
        boxes = []
        for o in self.objs:
            if o.get("type") not in ("image", "video") or o.get("role") == "backdrop" or o.get("space") != "screen":
                continue
            ow, oh = float(o.get("w", 0)), float(o.get("h", 0))
            if o.get("_logodim") or (ow >= K.W * 0.98 and oh >= K.H * 0.98):     # lớp phủ toàn khung (làm tối) — không phải ảnh
                continue
            lab = 70 if (o.get("label") and FT_visible_label(o["label"])) else 0      # dòng nhãn dưới ảnh cũng không được che
            boxes.append((float(o["x"]) - ow / 2, float(o["y"]) - oh / 2, float(o["x"]) + ow / 2, float(o["y"]) + oh / 2 + lab))
        for o in self.objs:                                         # số lớn (s.stat) cũng là khối phải né
            if o.get("type") == "counter" and o.get("space") == "screen":
                sz = float(o.get("size", 200))
                ln = len(f"{o.get('prefix', '')}{o.get('value', 0)}{o.get('suffix', '')}") + 1
                boxes.append((float(o["x"]) - ln * sz * 0.3, float(o["y"]) - sz * 0.45, float(o["x"]) + ln * sz * 0.3, float(o["y"]) + sz * 0.45))
        for o in self.objs:                                         # tiêu đề / chữ lớn trên màn hình cũng phải né
            if o.get("type") == "cum" and o.get("space") == "screen" and not o.get("parent"):      # cụm chữ (tiêu đề / số lớn của video mới)
                sz, ds = float(o.get("size", 100)), str(o.get("main") or o.get("text") or " ").split("\n")
                ow = min(float(o.get("max_w") or K.W), max(len(q) for q in ds) * sz * .6)
                oh = sz * (1.15 * len(ds) + .5 * sum(1 for q in ("lead", "sub", "don_vi") if o.get(q)))
                boxes.append((float(o["x"]) - ow / 2, float(o["y"]) - oh / 2, float(o["x"]) + ow / 2, float(o["y"]) + oh / 2)); continue
            if o.get("type") == "text" and o.get("space") == "screen" and not o.get("parent") and o.get("role") not in ("caption", "source"):
                sz = float(o.get("size", 60))
                n = str(o.get("text", "")).count("\n") + 1
                ln = max(len(s) for s in str(o.get("text", " ")).split("\n"))
                ow = min(float(o.get("max_w") or K.W), ln * sz * 0.62)
                boxes.append((float(o["x"]) - ow / 2, float(o["y"]) - n * sz * 0.6, float(o["x"]) + ow / 2, float(o["y"]) + n * sz * 0.6))
        nb = getattr(K, "news_bar_from", None)                     # thanh tin tức (khuôn tin tức) giữ suốt video → vùng cấm
        fixed = [(56, 150, 620, 206) if K.V else (84, 28, 760, 78)] if nb is not None and t >= nb - 0.4 else []
        kw = [o for o in self.objs if o.get("type") == "rect" and o.get("_kw")]
        def hit(yy):
            r = (x - w / 2, yy - h / 2, x + w / 2, yy + h / 2)
            if any(r[0] < b[2] and r[2] > b[0] and r[1] < b[3] and r[3] > b[1] for b in boxes + fixed):
                return True
            return any(abs(float(o["y"]) - yy) < (float(o["h"]) + h) / 2 + 12 and abs(float(o["x"]) - x) < (float(o["w"]) + w) / 2
                       for o in kw)
        if not hit(y):
            return y
        top = min((b[1] for b in boxes), default=y)
        bot = max((b[3] for b in boxes), default=y)
        y0 = K.zone("title")[1] + h / 2
        cand = [top - h / 2 - 24 - i * (h + 16) for i in range(4)] + [bot + h / 2 + 24 + i * (h + 16) for i in range(3)]
        for b in boxes:                                              # khe hở sát trên / dưới từng khối (giữa tiêu đề và ảnh…)
            cand += [b[1] - h / 2 - 18, b[3] + h / 2 + 18]
        cand = sorted(set(round(c, 1) for c in cand), key=lambda c: abs(c - y))
        cap = K.zone("caption")[1] - h / 2 - 10
        for yy in cand:
            if y0 <= yy <= cap and not hit(yy):
                return yy
        if kw:                                                       # hết chỗ → thay chỗ viên trước (viên cũ tắt), không đè ảnh
            old = kw[-1]
            self.hide(old["id"], t - 0.08, "fade", 0.12)
            for ch in self.objs:
                if ch.get("parent") == old["id"]:
                    self.hide(ch["id"], t - 0.08, "fade", 0.12)
            old["_kw"] = False
            return float(old["y"])
        return None

    def checklist(self, items, region="main", tick_after=0.5) -> list[str]:
        """danh sách đánh dấu: items [(chữ, t)] — dòng hiện theo lời, dấu tích bật xanh sau `tick_after` giây; dòng cũ mờ bớt."""
        K = self.K
        x0, y0, x1, y1 = K.zone(region)
        n = len(items)
        sz = 64 if K.V else 48
        gap = min((y1 - y0) * 0.86 / max(n, 1), sz * 3.0)
        w = (x1 - x0) * 0.9
        cx = (x0 + x1) / 2
        ys = [(y0 + y1) / 2 + (i - (n - 1) / 2) * gap for i in range(n)]
        ids = []
        for (text, t), y in zip(items, ys):
            rid = self.add({"type": "rect", "w": w, "h": sz * 2.2, "r": 24, "fill": K.th["panel"], "shadow": 0.22, "space": "screen",
                            "x": cx, "y": y}, t - 0.05, "left", 0.4)
            box = self.add({"type": "circle", "r": sz * 0.55, "fill": None, "stroke": K.th["muted"], "stroke_w": 4, "parent": rid,
                            "x": -w / 2 + sz * 1.1, "y": 0})
            tick = self.add({"type": "icon", "name": "check-circle", "size": sz * 1.2, "color": K.th["good"], "parent": rid,
                             "x": -w / 2 + sz * 1.1, "y": 0})
            self.reveal(tick, t + tick_after, "pop", 0.3)
            self.add({"type": "text", "text": text, "font": "bold", "size": fit_size(text, "bold", sz, w - sz * 3, 0.6), "color": K.th["text"], "parent": rid, "x": -w / 2 + sz * 2.2,
                      "y": 0, "anchor": "left", "align": "left", "max_w": w - sz * 3, "shadow": 0})
            ids.append(rid)
        for i, (_, t) in enumerate(items[1:], 1):
            self.animate(ids[i - 1], t, 0.35, {"opacity": 0.6, "scale": 0.97})
        return ids

    def steps(self, items, region="main") -> list[str]:
        """các bước nối tiếp: items [(icon, nhãn, t)] — nút số + đường nối vẽ dần tới bước kế (dọc: xếp dọc, ngang: hàng ngang)."""
        K = self.K
        x0, y0, x1, y1 = K.zone(region)
        n = len(items)
        if K.V:
            pts = [((x0 + x1) / 2, y0 + (y1 - y0) * (i + 0.5) / n) for i in range(n)]
        else:
            pts = [(x0 + (x1 - x0) * (i + 0.5) / n, (y0 + y1) / 2) for i in range(n)]
        sz = (130 if n <= 3 else 112) if K.V else (84 if n <= 3 else 70)
        ids = []
        for i, ((name, label, t), (x, y)) in enumerate(zip(items, pts)):
            name = to3d(name)
            g3 = {"tile": "glass", "bg": None} if name.startswith("3d:") else {}
            oid = self.add({"type": "icon", "name": name, "size": sz, "color": K.th["accent"], "bg": K.th["panel"], "bg_r": sz * 1.15, **g3,
                            "ring": K.th["accent"], "ring_w": 5, "x": x - (sz * 2.6 if K.V else 0), "y": y - (0 if K.V else 30),
                            "space": "screen", "shadow": 0.25}, t, "pop", 0.35)
            lab = {"type": "text", "text": label, "font": "bold", "size": 58 if K.V else 36, "color": K.th["text"], "space": "screen",
                   "shadow": 0, "max_w": (x1 - x0) * (0.62 if K.V else 0.9 / n)}
            lab.update({"x": x - sz * 1.0, "y": y, "anchor": "left", "align": "left"} if K.V else {"x": x, "y": y + sz * 1.6})
            self.add(lab, t + 0.15, "up", 0.35)
            if ids:
                lid = self.add({"type": "line", "from": ids[-1], "to": oid, "width": 6, "color": K.th["muted"], "trim_start": sz * 1.3,
                                "trim_end": sz * 1.3, "space": "screen", "layer": -1, "progress": 0})
                self.draw(lid, t - 0.4, 0.4)
            ids.append(oid)
        return ids

    def street(self, home, around, t0, region="main") -> list[str]:
        """sơ đồ con phố (BĐS): con đường vẽ dần, căn nhà ở giữa, các điểm xung quanh bật lên theo lời.
        home = (icon, nhãn); around = [(icon, nhãn, t), …] (≤ 6)."""
        K = self.K
        x0, y0, x1, y1 = K.zone(region)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        rw = (x1 - x0) * 0.96
        road = self.add({"type": "rect", "w": rw, "h": 70, "r": 12, "fill": K.th["muted"], "opacity": 0.35, "space": "screen",
                         "x": cx, "y": cy, "layer": -2}, t0, "left", 0.6)
        dash = self.add({"type": "line", "points": [[cx - rw / 2 + 20, cy], [cx + rw / 2 - 20, cy]], "width": 5, "color": "#FFFFFF",
                         "dash": 26, "gap": 20, "space": "screen", "layer": -1, "progress": 0})
        self.draw(dash, t0 + 0.1, 0.7)
        hid = self.add({"type": "icon", "name": home[0], "size": 110, "color": K.th["ink_on_accent"], "bg": K.th["accent"], "bg_r": 120,
                        "x": cx, "y": cy - 235, "label": home[1], "label_size": 40, "label_color": "#FFFFFF", "label_stroke": 7, "space": "screen",
                        "shadow": 0.3}, t0 + 0.3, "pop", 0.4)
        low = around[:3]                             # ≤3 điểm: hàng dưới đường; điểm 4–6: hai bên căn nhà, phía trên đường
        slots = [(cx + (k - (len(low) - 1) / 2) * rw / 3.2, cy + 215) for k in range(len(low))]
        side = [(cx - rw * 0.34, cy - 200), (cx + rw * 0.34, cy - 200), (cx - rw * 0.2, cy - 380)]
        slots += side[:max(0, len(around) - 3)]
        ids = [hid]
        for (name, label, t), (x, y) in zip(around, slots):
            ids.append(self.add({"type": "icon", "name": name, "size": 70, "color": K.th["accent"], "bg": K.th["panel"], "bg_r": 82,
                                 "ring": K.th["accent"], "ring_w": 4, "x": x, "y": y, "label": label, "label_size": 34,
                                 "label_color": "#FFFFFF", "label_stroke": 7, "space": "screen", "shadow": 0.25}, t, "pop", 0.35))
        return ids

    # ---------- bản đồ ----------
    def region(self, iso, t, color=None, opacity=0.9, d=None, dim=0.0, **k) -> str:
        """tô quốc gia (ISO3) theo ranh giới thật: viền vẽ dần → màu lan trong lãnh thổ → giữ. Mỗi nước một màu (K.color).
        Nhiều nước truyền list → mỗi nước một region riêng, màu riêng. dim=0.4: giảm nhấn mọi vùng ngoài lãnh thổ này.
        VNM tự kèm QĐ. Hoàng Sa, Trường Sa (ẩn khi thu nhỏ)."""
        isos = [iso] if isinstance(iso, str) else list(iso)
        if len(isos) > 1 and color is None:
            return [self.region(i, t + 0.25 * n, None, opacity, d, dim if n == 0 else 0, **k) for n, i in enumerate(isos)][0]
        d = d or max(0.7, min(1.3, (self.t1 - t) * 0.3))
        rid = self.add({"type": "region", "iso": isos, "fill": color or self.K.color(isos[0]), "fill_op": opacity, "layer": 1,
                        "progress": 0, "glow": 0.35, "dim": dim, **k}, t, "fade", 0.15)
        self.draw(rid, t, d)
        return rid

    def area(self, src, t, label=None, color=None, opacity=0.5, d=None, dim=0.62, sub=None, focus=True, **k) -> str:
        """khoanh VÙNG thật (assets_web/area_<tên>.geojson từ lệnh area) cho NỔI BẬT: camera đẩy vào vùng (focus) → viền dày phát sáng vẽ dần
        quanh ranh giới → màu tươi lan kín bên trong (vẫn thấy đường) → mọi thứ ngoài vùng tối hẳn đi → tên vùng chữ lớn giữa vùng.
        Giữ camera ở vùng suốt lúc đang nói về nó (đừng lùi ra xa làm vùng thành một chấm)."""
        K = self.K
        p = Path(src) if Path(src).is_absolute() else (K.pdir / src)
        gj = json.loads(p.read_text(encoding="utf-8"))
        d = d or max(0.8, min(1.4, (self.t1 - t) * 0.3))
        color = color or K.color("AREA:" + p.stem)      # mỗi vùng MỘT MÀU RIÊNG, giữ nguyên màu đó suốt video (như tô quốc gia)
        g = gj["features"][0]["geometry"]
        ring = g["coordinates"][0] if g["type"] == "Polygon" else max(g["coordinates"], key=lambda x: len(x[0]))[0]
        xs, ys = [x[0] for x in ring], [x[1] for x in ring]
        if focus:                                         # vùng chiếm phần lớn khung (khung ôm vùng + lề 12%)
            px_, py_ = (max(xs) - min(xs)) * 0.12 + 0.002, (max(ys) - min(ys)) * 0.12 + 0.002
            self.look([min(xs) - px_, min(ys) - py_, max(xs) + px_, max(ys) + py_], max(self.t0 + 0.05, t - 0.6), 0.9)
        rid = self.add({"type": "region", "iso": "AREA", "geo": str(p.resolve()), "fill": color, "fill_op": opacity,
                        "stroke": color, "stroke_w": 9, "glow": 0.9, "dim": dim, "islands": False, "copies": (0,),
                        "layer": 1, "progress": 0, **k}, t, "fade", 0.15)
        self.draw(rid, t, d)
        if label:
            c = (sum(xs) / len(xs), sum(ys) / len(ys))
            self.place(c, label.upper(), t + d * 0.6, size=66 if K.V else 58, color="#FFFFFF", lod=None)
            if sub:
                self.place((c[0], c[1] - (max(ys) - min(ys)) * 0.11), sub, t + d * 0.75, size=28, color="#FFFFFF", lod=None)
        return rid

    def backdrop(self, t=None, opacity=0.94, d=0.4) -> str:
        """phủ nền riêng lên bản đồ → cảnh đồ họa riêng khi ý đang nói không gắn vị trí (bản đồ chỉ còn thấp thoáng)."""
        K = self.K
        return self.add({"type": "rect", "w": K.W + 40, "h": K.H + 40, "r": 0, "fill": K.th["bg"], "opacity": opacity, "space": "screen",
                         "x": K.W / 2, "y": K.H / 2, "layer": -50}, self.t0 if t is None else t, "fade", d)

    def focus(self, oid, t, dim=0.45, d=0.5):
        """dồn chú ý vào region `oid` (giảm nhấn phần còn lại) từ lúc t."""
        self.animate(oid, t, d, {"dim": dim})

    def _local_map(self, t0, t1, p) -> bool:
        """mapdraw mà mọi ghim nằm trong một khu vực (≤2,5°, vd TP.HCM ↔ Bình Dương) → KHÔNG vẽ bản đồ cả nước với chấm ghim:
        đổi sang bản đồ đường phố thật quanh các ghim, camera khu vực → điểm đầu, callout tên, tuyến OSRM nếu có routes."""
        from . import streetmap as SM
        from . import looks as LK
        K = self.K
        pins = []
        for i, x in enumerate(p.get("pins") or []):
            x = x if isinstance(x, dict) else {"name": str(x)}
            ll = x.get("lonlat")
            if not ll and x.get("name"):
                try:
                    r = SM.geocode(f'{x["name"]}, Việt Nam')
                    ll = r[0]["lonlat"] if r else None
                except Exception:
                    ll = None
            if not ll:
                return False
            pins.append({"name": x.get("name") or "", "lonlat": [float(ll[0]), float(ll[1])], "at": float(x["at"]) if "at" in x else t0 + 0.4 + 0.6 * i})
        if not pins:
            return False
        xs, ys = [q["lonlat"][0] for q in pins], [q["lonlat"][1] for q in pins]
        if max(xs) - min(xs) > 2.5 or max(ys) - min(ys) > 2.5:
            return False
        import re, unicodedata
        areas = {}                       # ghim có tên (TP.HCM, Đồng Nai, Hóc Môn…) → ranh giới THẬT của cả vùng đó để khoanh
        for q in pins:
            if not q["name"] or q["name"] in areas:
                continue
            slug = re.sub(r"[^a-z0-9]+", "", unicodedata.normalize("NFKD", q["name"].lower().replace("đ", "d")).encode("ascii", "ignore").decode())
            try:
                areas[q["name"]] = SM.area(K.pdir, f'{q["name"]}, Việt Nam', slug or "vung")
            except BaseException:
                pass
        bx = [min(xs), min(ys), max(xs), max(ys)]
        for r in areas.values():
            bx = [min(bx[0], r["box"][0]), min(bx[1], r["box"][1]), max(bx[2], r["box"][2]), max(bx[3], r["box"][3])]
        cx, cy = (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2
        hw, hh = max(0.05, (bx[2] - bx[0]) * 0.6), max(0.07, (bx[3] - bx[1]) * 0.6)
        mw, mh = max(hw * 1.6, hh * 0.95), hh * 1.6       # nền rộng hơn khung camera mọi phía (không lộ mép trắng ở khung dọc)
        mbox = [round(cx - mw, 5), round(cy - mh, 5), round(cx + mw, 5), round(cy + mh, 5)]
        name = f"md{int(t0 * 10)}"
        try:
            SM.streetmap(K.pdir, mbox, "light" if LK.LOOKS[K.look].get("light") else "dark", name)
        except BaseException:
            return False
        self.street_map(f"assets_web/map_{name}.png", dim=0.1)
        self.look([cx - hw * 1.4, cy - hh * 1.4, cx + hw * 1.4, cy + hh * 1.4], t0, 0.1)
        if not areas:
            self.look([cx - hw, cy - hh, cx + hw, cy + hh], t0 + 0.3, 1.4)
        first = True
        for q in pins:
            r = areas.get(q["name"])
            if r:                        # nói tới đâu → camera vào vùng đó, khoanh cả vùng, ngoài vùng tối đi, nhãn tên giữa vùng
                self.look(r["box"], max(t0 + 0.2, q["at"] - 0.5), 1.0)
                self.area(r["file"], q["at"], label=q["name"])
                first = False
            else:
                self.halo(q["lonlat"], q["at"])
                if q["name"]:
                    self.callout(q["lonlat"], q["name"], q["at"] + 0.1)
                else:
                    self.pin(q["lonlat"], q["at"])
        for r in p.get("routes") or []:        # đường đi CHỈ giữa hai ĐIỂM (đi từ A tới B / cách bao xa) — giữa hai vùng khoanh thì không
            if pins[int(r[0])]["name"] in areas or pins[int(r[1])]["name"] in areas:
                continue
            a, b = pins[int(r[0])]["lonlat"], pins[int(r[1])]["lonlat"]
            t = float(r[2]) if len(r) > 2 else pins[int(r[1])]["at"]
            try:
                SM.osrm(K.pdir, a, b, f"{name}_{r[0]}{r[1]}")
                self.route(f"assets_web/route_{name}_{r[0]}{r[1]}.geojson", f"{name}_{r[0]}{r[1]}", t, d=1.2)
            except Exception:
                pass
        return True

    def halo(self, lonlat, t, r=70, color=None, **k) -> str:
        """vòng gợn dẫn mắt tới một điểm — chỉ là tín hiệu chú ý, KHÔNG phải ranh giới."""
        x, y = geo_xy(*lonlat)
        return self.add({"type": "halo", "x": x, "y": y, "r": r, "color": color or "#FFFFFF", "t0": t, "layer": 7, **k}, t, "fade", 0.3)

    def place(self, lonlat, text, t, size=44, color=None, inside=None, **k) -> str:
        """tên quốc gia/lãnh thổ/đảo: CHỮ TRƠN (không callout), cố định cỡ, khoá vị trí. inside={"iso":..} hoặc {"src","name"} → nằm trong lãnh thổ."""
        x, y = geo_xy(*lonlat)
        o = {"type": "text", "text": text, "font": "black", "size": size, "color": color or "#FFFFFF", "x": x, "y": y, "fixed": True,
             "shadow": 0.6, "stroke": 3, "stroke_color": "#0B0F17", "lod": [0.8, None], "layer": 8, **k}
        if inside:
            o["inside"] = inside
        return self.add(o, t, "fade", 0.4)

    def pin(self, lonlat, t, color=None, r=11, **k) -> str:
        x, y = geo_xy(*lonlat)
        return self.add({"type": "circle", "r": r, "fill": color or self.K.th["accent"], "stroke": "#FFFFFF", "stroke_w": 3, "x": x, "y": y,
                         "layer": 6, **k}, t, "pop", 0.3)

    def callout(self, lonlat, text, t, sub=None, style="tag", color=None, dirs=None, **k) -> str:
        """callout CHỈ cho vật nhỏ: đường, dự án, cây cầu, nút giao, công trình. Dấu neo + thân mảnh + nhãn ở xa, tự né tuyến."""
        x, y = geo_xy(*lonlat)
        o = {"type": "callout", "x": x, "y": y, "text": text, "style": style, "size": (40 if self.K.V else 34) if style == "tag" else 30,
             "color": color or self.K.th["accent"], "stem": 140 if style == "tag" else 80, "marker": "dot", "layer": 9, **k}
        if sub:
            o["sub"] = sub
        if dirs:
            o["dirs"] = dirs
        return self.add(o, t, "fade", 0.6)

    def street_map(self, src: str, dim: float = 0.0) -> str:
        """nền bản đồ ĐƯỜNG PHỐ thật CHỈ trong cảnh này (python -m thagent.v2m streetmap …): ghim / tuyến / callout / s.look(box)
        nằm khớp toạ độ. Khung camera nằm trong khung ảnh."""
        K = self.K
        meta = json.loads((K.pdir / Path(src).with_suffix(".json")).read_text(encoding="utf-8"))
        lon0, lat0, lon1, lat1 = meta["bbox"]
        x0, y0 = geo_xy(lon0, lat1)
        x1, y1 = geo_xy(lon1, lat0)
        self._o_map = (x0, y0, x1, y1)
        self.add({"type": "text", "text": meta.get("credit", "Bản đồ © OpenStreetMap contributors"), "font": "medium", "size": 20,
                  "color": "#9FB0C6", "space": "screen", "x": K.W / 2, "y": K.F.center("source")[1], "shadow": 0.5, "layer": 30,
                  "role": "source", "max_w": K.F.width("source")}, self.t0, "fade", 0.4)
        return self.add({"type": "basemap", "src": src, "x": (x0 + x1) / 2, "y": (y0 + y1) / 2, "w": x1 - x0, "h": y1 - y0,
                         "dim": dim or (_dim_ban_do(self.K.pdir / src) if getattr(self.K, "kk", None) else 0), "layer": -12},
                        self.t0, "fade", 0.01 if getattr(self.K, "kk", None) else 0.4)      # video mới: bản đồ sáng rõ, có sẵn ngay từ đầu cảnh

    def route(self, src, feature, t, d=1.2, color=None, width=6, dash=None, head=8, **k) -> str:
        """vẽ tuyến GeoJSON (đường, sông, tuyến bay) chạy dần theo lời. src trong dự án (assets_web/route_*.geojson từ lệnh osrm)
        → đường dẫn tuyệt đối; feature = tên tuyến (hoặc số thứ tự)."""
        if not Path(src).is_absolute() and (self.K.pdir / src).exists():
            src = str((self.K.pdir / src).resolve())
        o = {"type": "geoline", "src": src, "feature": feature, "color": color or self.K.th["accent"], "width": width, "head": head,
             "progress": 0, "layer": 2, **k}
        if dash:
            o["dash"] = dash
        rid = self.add(o)
        self.draw(rid, t, d)
        return rid

    def route_label(self, src, feature, text, t, at=0.5, color=None, **k) -> str:
        """tên tuyến = callout neo trên chính tuyến (không trôi sang tuyến khác)."""
        return self.add({"type": "routelabel", "src": src, "feature": feature, "at": at, "text": text, "style": "tag", "size": 30,
                         "color": color or self.K.th["accent"], "stem": 150, "max_w": 360, "layer": 9, **k}, t, "fade", 0.7)

    def look(self, box, t, dur=1.0, region=None, rot=0.0, **k):
        """camera bản đồ: khung (lon0, lat0, lon1, lat1) nằm trọn trong vùng của tỷ lệ này.
        region mặc định: dọc → "map" (chừa tiêu đề trên), ngang → "map" (phải) nếu cảnh có chữ, ngược lại "full"."""
        if region is None:
            region = "map" if (self.K.V or self._has_text()) else "full"
        key = self.K.F.fit_geo(*box, region=region, t=round(t, 3), dur=dur, **k)
        key["rot"] = rot
        self._trong_map(key)
        self.cams.append(key)

    def _trong_map(self, key):
        """video mới: camera không lùi / lệch ra ngoài ảnh bản đồ (lộ mảng trống hai bên ở khổ ngang)."""
        m = getattr(self, "_o_map", None)
        if not m or not getattr(self.K, "kk", None):
            return
        x0, y0, x1, y1 = m
        W, H = self.K.W, self.K.H
        z = key["zoom"] = round(max(key["zoom"], min(max(W / (x1 - x0), H / (y1 - y0)) * 1.02, key["zoom"] * 1.6)), 4)
        for k, a, b, r in (("x", x0, x1, W), ("y", y0, y1, H)):
            n = r / z / 2
            key[k] = round(min(max(key[k], a + n), b - n) if b - a > 2 * n else (a + b) / 2, 4)

    def story(self, establish, focus, t_est, t_focus, resolve=None, t_resolve=None, region=None, est_dur=1.6):
        """camera có diễn tiến: Establish (khu vực) → Focus (chủ thể) → Explain (kit tự trôi nhẹ) → Resolve (lùi ra/sang chủ thể sau)."""
        self.look(establish, t_est, est_dur, region)
        self.look(focus, t_focus, max(1.0, min(1.6, t_focus - t_est - 0.1)), region)
        if resolve is not None:
            self.look(resolve, t_resolve or self.t1 - 0.1, 1.0, region)

    def look_at(self, lonlat, zoom, t, dur=1.0, ease="inout"):
        x, y = geo_xy(*lonlat)
        self.cams.append({"t": round(t, 3), "x": round(x, 1), "y": round(y, 1), "zoom": zoom, "dur": dur, "ease": ease})

    def _has_text(self):
        return any(o.get("space") == "screen" and o["type"] in ("text", "cum") for o in self.objs)

    def _xep_tren_anh(self, cot=None):
        """cảnh có ảnh / video nền: nhãn từ khoá đứng SÁT dưới tiêu đề thành một cụm, rồi cả cụm dời tới chỗ gần nhất không đè lên mặt người trong ảnh."""
        K = self.K
        nen = [o for o in self.objs if o.get("role") == "backdrop" and o.get("src")]
        if not getattr(K, "kk", None) or not (nen or cot):
            return
        from . import render as R
        do = R.Renderer.__new__(R.Renderer)
        hien = {e["object_id"]: e["start_s"] for e in reversed(self.evs) if e["action"] in ("reveal", "count")}
        tat = {e["object_id"]: e["start_s"] for e in self.evs if e["action"] == "hide"}
        dong = {e["object_id"] for e in self.evs if e["action"] == "animate"}
        goc = [o for o in cot or self.objs if o.get("space") == "screen" and not o.get("parent") and o["id"] not in dong]
        cum = sorted((o for o in goc if o.get("type") == "cum"), key=lambda o: hien.get(o["id"], self.t0))
        nhan = sorted((o for o in goc if o.get("type") == "rect" and (o.get("_kw") is not None or o.get("_tag"))), key=lambda o: hien.get(o["id"], self.t0))
        nhom = [[c] for c in cum]
        for n in nhan:
            t = hien.get(n["id"], self.t0)
            g = [q for q in nhom if q[0].get("type") == "cum" and hien.get(q[0]["id"], self.t0) <= t + .05 and tat.get(q[0]["id"], 1e9) > t + .3]
            (g[-1] if g else nhom.append([n]) or [None]).append(n)
        mat = [m for o in nen for m in _mat_nen(K.pdir / o["src"], float(o.get("in", 0) or 0), (self.t1 - self.t0) * float(o.get("rate", 1) or 1), K.W, K.H, o.get("tam"), _phong(o)[2])]
        day = K.zone("caption")[1] - .015 * K.H
        ho = 26 if K.V else 20
        hop = lambda o: do.hop_cum(o) if o["type"] == "cum" else (o["x"] - o["w"] / 2, o["y"] - o["h"] / 2, o["x"] + o["w"] / 2, o["y"] + o["h"] / 2)

        def gom(g):
            b = hop(g[0])
            y, truoc = b[3] + ho, None
            for n in g[1:]:
                if truoc is not None and tat.get(truoc["id"], 1e9) > hien.get(n["id"], self.t0) + .1:
                    y += truoc["h"] + 14                                    # nhãn trước còn hiện → xếp tiếp bên dưới; đã tắt thì thay đúng chỗ
                n["x"] = b[0] + n["w"] / 2 if g[0].get("anchor") == "left" else (b[0] + b[2]) / 2
                n["y"], truoc = y + n["h"] / 2 - (.18 * n["h"] if n.get("kstyle") == "marker" else 0), n      # vệt marker thấp hơn khung khai báo

        for g in nhom:
            gom(g)
            if cot:                                                         # cột chữ cạnh ảnh: chỉ gom, _can_cot_chu canh giữa sau
                continue
            for lan in range(4):
                hs = [hop(o) for o in g]
                a, c, d, e = min(h[0] for h in hs), min(h[1] for h in hs), max(h[2] for h in hs), max(h[3] for h in hs)
                de = lambda x, y: sum(max(0, min(d + x, m[2] * K.W) - max(a + x, m[0] * K.W)) * max(0, min(e + y, m[3] * K.H) - max(c + y, m[1] * K.H)) for m in mat)
                if e <= day and not de(0, 0):
                    break
                tot = (1e18, 0, 0)
                x0, y0 = min(0, .06 * K.W - a), min(0, .07 * K.H - c)
                x1, y1 = max(0, .94 * K.W - d), max(y0, day - e)
                for i in range(25):
                    for j in range(25):
                        x = 0 if j == 24 else x0 + (x1 - x0) * j / 23
                        y = min(0, day - e) if i == 24 else y0 + (y1 - y0) * i / 23
                        tot = min(tot, (de(x, y) * 50 + abs(x) + abs(y), x, y))
                if de(tot[1], tot[2]) and lan < 3:                          # không chỗ nào đủ rộng → thu cả cụm lại rồi tìm tiếp
                    ids = {o["id"] for o in g}
                    for o in self.objs:
                        if o["id"] in ids or o.get("parent") in ids:
                            for q in ("size", "w", "h", "r"):
                                if isinstance(o.get(q), (int, float)):
                                    o[q] = round(o[q] * .86, 1) if o["type"] == "rect" else int(o[q] * .86)
                    gom(g)
                    continue
                for o in g:
                    o["x"], o["y"] = round(o["x"] + tot[1], 1), round(o["y"] + tot[2], 1)
                break

    def _can_cot_chu(self):
        """ngang, chữ bên trái + hình bên phải: cột chữ ngắn thì canh giữa theo chiều cao của hình; chỉ có một tiêu đề thì cho to thêm."""
        K = self.K
        if K.V or not getattr(K, "kk", None) or K.centered(self):
            return
        cot = [o for o in self.objs if o.get("space") == "screen" and not o.get("parent") and o.get("role") not in ("caption", "source", "backdrop")
               and (o.get("type") in ("text", "cum") or o.get("_tag") or o.get("_kw")) and isinstance(o.get("x"), (int, float)) and o["x"] < 820 and isinstance(o.get("y"), (int, float))]
        khac = [o for o in self.objs if o not in cot and not o.get("parent") and o.get("space") == "screen" and o.get("role") not in ("caption", "source", "backdrop")
                and isinstance(o.get("x"), (int, float)) and o["x"] < 820]
        hinh = [o for o in self.objs if o.get("type") in ("image", "video") and not o.get("parent") and o.get("x", 0) > 900 and o.get("h", 0) >= 400]
        ids = {o["id"] for o in cot}
        if not cot or khac or not hinh or any(e["object_id"] in ids and e["action"] not in ("reveal", "hide", "pulse", "count") for e in self.evs):
            return
        if len([o for o in cot if o["type"] != "rect"]) == 1 and any(o["type"] == "cum" for o in cot):
            o = next(o for o in cot if o["type"] == "cum")
            o["size"] = round(o["size"] * 1.4)
            self._xep_tren_anh(cot)                                 # nhãn đứng sát dưới tiêu đề
        cao = lambda o: float(o.get("size") or 60) * .7 if o["type"] != "rect" else o["h"] / 2
        a, b = min(o["y"] - cao(o) for o in cot), max(o["y"] + cao(o) for o in cot)
        dy = hinh[0]["y"] - (a + b) / 2
        if b - a < 520 and dy > 0:
            for o in cot:
                o["y"] = round(o["y"] + dy, 1)

    # ---------- xuất ----------
    def dump(self) -> dict:
        self._can_cot_chu()
        self._xep_tren_anh()
        evs = list(self.evs)
        if self.exit and not (getattr(self.K, "kk", None) and self.t1 >= self.K.T - .05):      # cảnh cuối giữ hình tới hết phim, không tắt về nền trống
            hidden = {e["object_id"] for e in evs if e["action"] == "hide"}
            parents = {o["id"] for o in self.objs if o.get("parent")}
            for o in self.objs:
                if o.get("persist") or o.get("until_s") is not None or o["id"] in hidden or o.get("parent"):
                    continue
                if self.t1 - self.t0 > 1.2:
                    evs.append({"object_id": o["id"], "action": "hide", "start_s": round(self.t1 - 0.3, 3), "end_s": round(self.t1 - 0.02, 3),
                                "style": "fade"})
        d = {"id": f"S{self.K.scenes.index(self) + 1:02d}", "start_s": round(self.t0, 3), "end_s": round(self.t1, 3),
             "voice_span": self.K.text_between(self.t0, self.t1)[:120], "purpose": self.purpose, "objects": self.objs, "events": evs,
             "camera": self.cams, "audio_events": self.sfx}
        if self.transition and self.transition.get("type"):
            d["transition_in"] = self.transition
        if self.bg:
            d["bg"] = self.bg
        return d


# khuôn video tin tức (thagent/v2m/news.py): K.news(), K.news_bar(t), s.news_open(), s.news_page(i, t), s.news_end(t)
from . import news as _news  # noqa: E402
Kit.news, Kit.news_bar = _news.news, _news.news_bar
Scene.news_open, Scene.news_page, Scene.news_end = _news.news_open, _news.news_page, _news.news_end


def build(builder_file, content, fmts=None, theme="dark", project_id=None):
    """chạy `content(K)` cho từng tỷ lệ → timeline_<fmt>.json cạnh builder. Dòng lệnh: python build_timeline.py [9x16|16x9]."""
    pdir = Path(builder_file).resolve().parent
    want = [a for a in sys.argv[1:] if a in ("9x16", "16x9")] or list(fmts or ("9x16", "16x9"))
    want.sort(key=lambda f: f != "9x16")                  # dọc trước: biết cảnh nào có hình đặt cạnh chữ cho bố cục ngang
    side = stext = None
    for f in want:
        K = Kit(pdir, f, theme, project_id)
        if f == "16x9":
            if side is None:                              # chỉ dựng ngang: chạy nháp một lượt để biết cảnh nào có hình
                D = Kit(pdir, f, theme, project_id)
                content(D)
                side, stext = _side_media(D), _side_text(D)
            K.side_media, K.side_text = side, stext
        content(K)
        if f == "9x16":
            side, stext = _side_media(K), _side_text(K)
        print("ok", K.save())


SIDE_MEDIA = {"image", "video", "basemap", "map", "geo", "region", "bars"}


def _side_text(K) -> list[bool]:
    """mỗi cảnh: có chữ trên hình (tiêu đề / mô tả / số) chiếm cột trái khi dựng ngang — phụ đề, nguồn ảnh không tính."""
    return [any(o.get("type") in ("text", "cum") and o.get("space") == "screen" and o.get("role") not in ("caption", "source", "news_source")
                and not o.get("parent") for o in s.objs) for s in K.scenes]


def _side_media(K) -> list[bool]:
    """mỗi cảnh: có ảnh / video / bản đồ / biểu đồ (không phải nền phủ khung) để đặt cạnh cột chữ khi dựng ngang."""
    return [any(o.get("type") in SIDE_MEDIA and o.get("role") != "backdrop" for o in s.objs) for s in K.scenes]
