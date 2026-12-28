"""Phụ đề TOÀN BỘ lời nói cho Talking Head — hiện TRỌN CỤM theo ý (2026-12-28: bỏ kiểu dồn từng từ — nhìn vụn, giật), app tự thêm.

- Mỗi lần hiện một cụm đủ nghĩa 3–6 từ, cả cụm vào cùng lúc (mờ → rõ rất nhanh), đứng yên tới khi sang cụm mới; không bao giờ
  trơ lại một chữ lẻ ("a", "the", "là").
- Vị trí: ngay DƯỚI CẰM, giữa khung (dải cổ) — gần mặt, dễ xem. Trong các đoạn MG: KHÔNG phụ đề.
- Cụm 2–4 từ MỘT dòng (tiếng Việt tách từ ghép đúng), ngắt ở dấu câu / chỗ ngừng; trong cụm chữ hiện dồn theo lời. Chữ nhấn hiện → phụ đề nằm ngay TRÊN làm dòng dẫn
  (bỏ từ trùng chữ nhấn); callout đang hiện → tạm ẩn; cảnh MG → chạy ở dải dưới khung.
- Chữ TRẮNG ĐẬM + quầng sáng trắng mờ; tối đa 2 dòng.
- Tắt: plan.captions = False.
"""
from __future__ import annotations

import re
from functools import lru_cache

import cv2
import numpy as np

SIZE = {"v": 62, "h": 52}          # theo mẫu đã duyệt: chữ ~60 px khung dọc, từ khoá trên miếng nền
def _seg_counts(sylls: list[str]) -> list[int] | None:
    """tách từ tiếng Việt (pyvi, MIT): số âm tiết của từng từ — None nếu không có thư viện."""
    try:
        from pyvi import ViTokenizer
    except Exception:
        return None
    clean = [re.sub(r"[^\w%$€£₫]", "", s, flags=re.UNICODE) or "x" for s in sylls]
    toks = ViTokenizer.tokenize(" ".join(clean)).split()
    counts = [t.count("_") + 1 for t in toks]
    return counts if sum(counts) == len(sylls) else None


GHEP = {"khách thuê", "cho thuê", "phân khu", "chủ nhà", "căn nhà", "ngôi nhà", "thị trường", "quan trọng", "hoàn thiện",
        "doanh nghiệp", "văn phòng", "cửa hàng", "kinh doanh", "thương hiệu", "thương mại", "đầu tư", "hợp đồng", "khách hàng",
        "cà phê", "công ty", "đào tạo", "trung tâm", "không gian", "nhu cầu", "lợi thế", "tương lai", "dòng người", "mua bán",
        "trục đường", "nhận diện", "showroom", "bất động sản", "căn hộ", "nhà phố", "dự án", "giá trị", "lợi nhuận",
        "chưa chắc", "khác nhau", "cũng như", "thực tế", "phù hợp", "hình dung", "đa phần"}


def _join_common(groups: list[list]) -> list[list]:
    """pyvi bỏ sót từ ghép hay gặp ("khách thuê", "phân khu") → ghép lại, phụ đề không cắt đôi."""
    k = lambda g: " ".join(re.sub(r"[^\w]", "", x[2].lower()) for x in g)
    out = []
    for g in groups:
        if out and out[-1][-1][2][-1:] not in ".,!?;:…" and f"{k(out[-1][-1:])} {k(g[:1])}" in GHEP:
            out[-1] = out[-1] + g
        else:
            out.append(g)
    return out


def _group_vi(tl, fps) -> list[list]:
    return _join_common(_group_vi0(tl, fps))


def _group_vi0(tl, fps) -> list[list]:
    counts = _seg_counts([t for _, _, t in tl])
    groups, i = [], 0
    if counts is None:                                 # không tách được → từng âm tiết
        return [[x] for x in tl]
    for n in counts:
        g = tl[i:i + n]
        i += n
        cur = [g[0]]                                   # trong một từ mà ngừng lâu / có dấu câu → tách
        for x in g[1:]:
            if x[0] - cur[-1][1] > fps * 0.25 or cur[-1][2][-1:] in ".,!?;:…":
                groups.append(cur); cur = []
            cur.append(x)
        groups.append(cur)
    return groups


CH_MAX = {"v": 20, "h": 32}       # cụm phụ đề: 3–6 từ, MỘT dòng
CH_WRAP = {"v": 25, "h": 46}      # dài hơn chừng này mới xuống dòng thứ hai
CH_WORDS = 6
HOLD = 0.4                          # nói xong cụm giữ thêm tối đa 0.4s (không trễ hơn lời)
MIN_S = 0.6                         # cụm hiện ít nhất 0.6s nếu phía sau còn trống


def _clean(t: str) -> str:
    t = re.sub(r"(\d) ([.,]?\d)", r"\1\2", t)                    # "5 ,500" → "5,500"
    t = re.sub(r"(\d) ([.,\-–]\d)", r"\1\2", t)
    t = re.sub(r" -(\w)", r"-\1", t)                                # "hard -working" → "hard-working"
    return re.sub(r"[.,;:!?…*]+$", "", t)


def _pack(words, fps, mx) -> list[list]:
    """gom TỪ (tiếng Việt: từ ghép đã tách bằng pyvi, không cắt đôi “hoàn thiện”) thành cụm 2–4 từ một dòng;
    ngắt ở dấu câu / chỗ ngừng — ranh giới cụm ý, không cắt giữa từ."""
    txt = lambda c: " ".join(x[2] for w in c for x in w)
    out, cur = [], []
    for w in words:
        if cur:
            prev = cur[-1][-1]
            brk = prev[2][-1:] in ".,!?;:…" or w[0][0] - prev[1] > fps * 0.35
            name = prev[2][:1].isupper() and w[0][2][:1].isupper()   # tên riêng (chữ hoa liền nhau) không tách
            if not name and w[0][2][:1].isupper() and cur and len(txt(cur + [w])) > mx - 6:
                brk = True                                  # sắp vào tên riêng mà dòng đã dài → tên sang cụm mới
            if brk or (not name and (len(cur) >= CH_WORDS or len(txt(cur + [w])) > mx)):
                out.append(cur); cur = []
        cur.append(w)
    if cur:
        out.append(cur)
    for k in range(len(out) - 1, 0, -1):            # cụm 1 từ ngắn lẻ loi → ghép vào cụm trước nếu vừa dòng
        if len(out[k]) == 1 and len(txt(out[k])) <= 5 and len(txt(out[k - 1] + out[k])) <= mx + 4 \
                and out[k][0][0][0] - out[k - 1][-1][-1][1] <= fps * 0.35:
            out[k - 1] += out[k]
            del out[k]
    return out


WHOLE = True         # True: mỗi cụm hiện nguyên một lượt (không dồn từng từ)
NOI = {"và", "nhưng", "thì", "mà", "vì", "nên", "để", "hay", "hoặc", "khi", "nếu", "cũng"}           # từ nối mở đầu ý mới
TREO = {"cho", "cái", "của", "là", "những", "các", "với", "và", "có", "được", "ở", "rất", "thì", "mà", "đã", "sẽ",
        "một", "từ", "đến", "tới", "khá", "nhiều", "để", "như", "này", "nè", "thật", "hơn"} - {"này", "nè", "hơn"}   # không để cụm kết bằng từ treo


def _pack_y(words, fps, mx) -> list[list]:
    """gom theo Ý (như “xin chào các bạn” / “mình tự giới thiệu” / “mình tên là…”): cụm ≤ 5 từ, ngắt ở dấu câu, chỗ ngừng,
    trước từ nối / chữ hoa đầu câu; cụm không kết bằng từ treo (cho, cái, của, là…) — đẩy từ treo sang cụm sau."""
    low = lambda w: re.sub(r"[^\w]", "", w[0][2].lower())
    txt = lambda c: " ".join(x[2] for w in c for x in w)
    out, cur = [], []
    for w in words:
        if cur:
            prev = cur[-1][-1]
            name = prev[2][:1].isupper() and w[0][2][:1].isupper() and low(cur[-1]) not in NOI
            brk = prev[2][-1:] in ".,!?;:…" or w[0][0] - prev[1] > fps * 0.35
            brk = brk or (not name and ((len(cur) >= 2 and low(w) in NOI) or w[0][2][:1].isupper()))
            full = not name and (len(cur) >= (3 if any(len(x) > 1 for x in words) else 5) or len(txt(cur + [w])) > mx + 2)
            if brk or full:
                k = len(cur)
                while full and not brk and k > 1 and low(cur[k - 1]) in TREO:
                    k -= 1                                    # cụm đầy mà kết bằng từ treo → từ treo sang cụm sau
                out.append(cur[:k]); cur = cur[k:]
        cur.append(w)
    if cur:
        out.append(cur)
    for k in range(len(out) - 1, 0, -1):            # cụm vụn (1 từ / mở đầu bằng từ treo “là, được…”) → ghép vào cụm trước nếu vừa
        lone = len(out[k]) == 1 or low(out[k][0]) in {"là", "được", "của", "cho", "khá", "mới"}
        if lone and len(out[k - 1]) + len(out[k]) <= 4 and len(txt(out[k - 1] + out[k])) <= mx + 4 \
                and out[k][0][0][0] - out[k - 1][-1][-1][1] <= fps * 0.6 and not out[k][0][0][2][:1].isupper():
            out[k - 1] += out[k]
            del out[k]
    return out


def load_phrases(pdir) -> list[str] | None:
    """{pdir}/phude.json = Claude chia cụm theo Ý (mỗi cụm đủ nghĩa, 2–4 từ, đúng chữ + thứ tự transcript) → dùng thay chia tự động."""
    import json
    from pathlib import Path
    f = Path(pdir) / "phude.json"
    try:
        v = json.loads(f.read_text())
        return [str(x) for x in v] if isinstance(v, list) and v else None
    except (OSError, ValueError):
        return None


def _marks(phrases) -> list[list[bool]]:
    """cờ từ khoá của từng tiếng (bỏ tiếng chỉ có dấu câu): "*hướng sông*" / "*Palm" → True."""
    out = []
    for ph in phrases:
        on, row = False, []
        for w in ph.split():
            st = w.startswith("*")
            if not re.sub(r"[^\w]", "", w):
                continue
            row.append(on or st)
            on = (on or st) and not re.sub(r"[.,;:!?…]+$", "", w).endswith("*") if (on or st) else False
            if st and re.sub(r"[.,;:!?…]+$", "", w).endswith("*") and len(re.sub(r"[^\w]", "", w)) > 0:
                on = False
        out.append(row)
    return out


def _by_phrases(tl, phrases) -> list[list] | None:
    """khớp cụm Claude viết vào từ có mốc thời gian theo CHUỖI CHỮ (bỏ dấu câu / khoảng trắng), không theo số mảnh:
    bản nhận dạng hay tách "$10,000" → "$10" + ",000", "10%" → "10" + "%" — nhiều mảnh gộp thành MỘT chữ của cụm
    (mốc đầu mảnh đầu → cuối mảnh cuối, chữ hiển thị đúng như phude.json). Lệch lẻ vài chữ (chữ bị cắt khỏi bản dựng,
    "edit"/"edits") thì dò lại vị trí và đi tiếp — không bỏ cả file; lệch nhiều (>10% số chữ) → None (chia tự động)."""
    k = lambda t: re.sub(r"[^\w]", "", t.lower())
    toks = [x for x in tl if k(x[2])]
    def eat(i, key):                                  # mảnh từ i ghép lại đúng key → vị trí sau đó, không → None
        j, got = i, ""
        while j < len(toks) and len(got) < len(key):
            got += k(toks[j][2]); j += 1
        return j if got == key else None
    out, i, miss, nw = [], 0, 0, 0
    for ph in phrases:
        row = []
        for w in ph.split():
            key = k(w)
            if not key:
                continue
            nw += 1
            j = eat(i, key)
            if j is None:                             # lời có chữ thừa (phude bỏ sót) → dò tới 3 mảnh sau
                for s0 in range(i + 1, min(i + 4, len(toks))):
                    j = eat(s0, key)
                    if j is not None:
                        miss += s0 - i; i = s0
                        break
            if j is None and i < len(toks):           # gần giống ("edit" / "edits") → nhận mảnh hiện tại
                t0 = k(toks[i][2])
                if min(len(t0), len(key)) >= 3 and (t0.startswith(key) or key.startswith(t0)):
                    j = i + 1; miss += 1
            if j is None:                             # chữ không có trong bản dựng (đã cắt) → bỏ chữ đó
                miss += 1
                continue
            row.append([(toks[i][0], toks[j - 1][1], w.replace("*", ""))] if j - i > 1 else [toks[i]])
            i = j
        if row:
            out.append(row)
    miss += len(toks) - i
    return out if out and miss <= max(3, nw // 10) else None


class Chu(str):
    """chữ đã nói tới lúc này của một cụm; full = trọn cụm (chừa chỗ sẵn → thêm từ mà dòng KHÔNG xê dịch), a0 / b1 = cụm vào / ra."""
    full: str = ""
    a0: int = 0
    b1: int = 0

    @classmethod
    def of(cls, t: str, full: str, a0: int, b1: int) -> "Chu":
        c = cls(t); c.full, c.a0, c.b1 = full, a0, b1
        return c


NGAN_S = 1.0                         # cụm ngắn hơn chừng này (nói nhanh) → nhập với cụm sau, không thay chữ liên tục


def _nhap_ngan(cks, marks, fps, mx):
    """người nói nhanh → cụm 2 từ chỉ hiện 0.3–0.5s, chữ nháy liên tục: nhập vào cụm sau nếu còn vừa MỘT dòng,
    không vượt dấu câu / chỗ ngừng."""
    txt = lambda c: " ".join(x[2] for w in c for x in w)
    ck, mk = [list(c) for c in cks], [list(m) for m in marks] if marks else None
    i = 0
    while i + 1 < len(ck):
        a, b = ck[i], ck[i + 1]
        ngan = min(b[0][0][0] - a[0][0][0], b[-1][-1][1] - b[0][0][0]) < fps * NGAN_S
        lien = a[-1][-1][2][-1:] not in ".,!?;:…" and b[0][0][0] - a[-1][-1][1] <= fps * 0.35
        if ngan and lien and len(a) + len(b) <= 6 and len(txt(a + b).replace("*", "")) <= mx + 6:
            ck[i] = a + b; del ck[i + 1]
            if mk and i + 1 < len(mk):
                mk[i] += mk[i + 1]; del mk[i + 1]
        else:
            i += 1
    return ck, mk


def chunks(plan, words, phrases: list[str] | None = None) -> list[tuple[int, int, str]]:
    """[(frame vào, frame ra, chữ)] — cụm 2–4 từ MỘT dòng; trong cụm chữ hiện dồn theo lời (như mẫu Joseph), hết cụm thay cụm mới."""
    from . import timeline as T, fonts as FT
    T.build_mapping(plan)
    tl = []
    for w in words or []:
        a = T.src_to_tl(plan, w.source_start)
        if a is None:
            continue
        b = T.src_to_tl(plan, w.source_end)
        tl.append((a, b if b is not None else a + 8, w.text.strip()))
    tl.sort()
    fps = plan.fps
    ws = _group_vi(tl, fps) if FT.current() == "vi" else [[x] for x in tl]
    cks = _by_phrases(tl, phrases) if phrases else None
    marks = _marks(phrases) if cks is not None else None   # từ khoá *…* trong phude.json → miếng nền đỏ
    whole = WHOLE                                    # theo mẫu đã duyệt (talking head Remotion 2026-12): chữ hiện dồn từng từ, kể cả cụm Claude chia
    if cks is None:
        cks = (_pack_y if WHOLE else _pack)(ws, fps, CH_MAX["v" if plan.height > plan.width else "h"])
    cks, marks = _nhap_ngan(cks, marks, fps, CH_MAX["v" if plan.height > plan.width else "h"])
    out = []
    for i, c in enumerate(cks):
        sy = [x for w in c for x in w]
        mk = marks[i] if marks and i < len(marks) and len(marks[i]) == len(sy) else [False] * len(sy)
        sy = [(x[0], x[1], ("*" + x[2]) if m else x[2]) for x, m in zip(sy, mk)]
        nxt = cks[i + 1][0][0][0] if i + 1 < len(cks) else plan.duration_frames
        end = min(nxt, max(sy[-1][1] + int(fps * HOLD), sy[0][0] + int(fps * MIN_S)))
        if whole:                                    # cả cụm hiện một lượt
            full, b1 = _clean(" ".join(y[2] for y in sy)), max(end, sy[0][0] + 1)
            out.append((sy[0][0], b1, Chu.of(full, full, sy[0][0], b1)))
            continue
        full = _clean(" ".join(y[2] for y in sy))
        for j, x in enumerate(sy):
            b = sy[j + 1][0] if j + 1 < len(sy) else end
            out.append((x[0], max(b, x[0] + 1), Chu.of(_clean(" ".join(y[2] for y in sy[:j + 1])), full, sy[0][0], end)))
    return out


def _wrap(text: str, mx: int) -> list[str]:
    if len(text) <= mx:
        return [text]
    ws = text.split()
    best = min(range(1, len(ws)), key=lambda k: abs(len(" ".join(ws[:k])) - len(" ".join(ws[k:]))), default=1)
    return [" ".join(ws[:best]), " ".join(ws[best:])]


POP = 5                              # chữ mới hiện mờ → rõ trong 5 frame, ĐÚNG cỡ và ĐÚNG chỗ ngay từ đầu (không phóng to rồi co lại: nhìn giật)
ACC = (1.0, 0.231, 0.188)            # đỏ nhấn #FF3B30 (màu nhấn duy nhất của phong cách tối giản)


def sprite(text: str, V: bool, age: int = 99, full: str | None = None) -> np.ndarray:
    """full = trọn cụm: dàn chữ theo trọn cụm, chỉ vẽ các chữ đã nói → chữ đứng yên từ đầu tới cuối cụm."""
    full = full or getattr(text, "full", "") or str(text)
    return _sprite(full, V, min(int(age), POP), min(len(str(text).split()), len(full.split())))


@lru_cache(maxsize=1024)
def _sprite(text: str, V: bool, step: int, n: int) -> np.ndarray:
    """phụ đề kiểu Motion Maps (người dùng chốt 2026-12-10): chữ TRẮNG đậm Be Vietnam, viền tối rất mảnh + bóng mềm;
    từ khoá (*) tô GRADIENT VÀNG dọc (cùng bộ màu chữ nhấn), không miếng nền; chữ vừa nói bật vào. Tối đa 2 dòng, căn giữa."""
    from . import neon as N, fonts as FT
    size = SIZE["v" if V else "h"]
    words, kw = [], []
    inkw = False
    for w in text.split():                                              # *từ khoá nhiều chữ* → tô cả cụm
        st = w.startswith("*")
        inkw = inkw or st
        words.append(w.strip("*")); kw.append(inkw)
        if w.rstrip(",.!?;:").endswith("*") or (st and w.count("*") >= 2):
            inkw = False
    rows_txt = _wrap(" ".join(words), CH_WRAP["v" if V else "h"])
    n0, acc = 0, 0
    while len(rows_txt) > 1 and n0 < len(words) and acc + 1 <= len(rows_txt[0].split()):
        acc += 1; n0 += 1
    rows = [list(range(0, n0)), list(range(n0, len(words)))] if len(rows_txt) > 1 else [list(range(len(words)))]
    def _tx(m):                                                         # cắt lề trái / phải thừa của từng chữ (khoảng cách đều)
        c = np.where(m.max(0) > 0.02)[0]
        return m[:, c[0]:c[-1] + 1] if len(c) else m
    masks = [_tx(N._mask(FT.shape_line(w), "caption", size, -0.01 * size)) for w in words]
    asc, desc = size * 0.95, size * 0.42                                # khung dòng cố định → các dòng / cụm không nhảy cao thấp
    gap, lh = int(size * 0.27), int(asc + desc + size * 0.06)
    widths = [m.shape[1] for m in masks]
    row_w = [sum(widths[i] for i in r) + gap * (len(r) - 1) for r in rows]
    Wd, pad = max(row_w) + 2 * 60, 60
    Hd = lh * len(rows) + 2 * pad
    fill = np.zeros((Hd, Wd), np.float32)          # nét chữ
    kfill = np.zeros((Hd, Wd), np.float32)         # phần nét thuộc từ khoá
    gcol = np.zeros((Hd, Wd, 3), np.float32)       # màu gradient theo từng dòng
    last = n - 1                                                        # chữ vừa nói; chữ sau nó giữ chỗ, chưa vẽ
    k_new = step / POP
    pd = int(size * 0.7)                                                # lề trên trong mặt nạ (_mask)
    for ri, r in enumerate(rows):
        x = pad + (max(row_w) - row_w[ri]) // 2
        base_y = pad + ri * lh
        y = int(base_y + (lh - masks[0].shape[0]) / 2)
        gcol[base_y:base_y + lh] = N.grad_fill(lh, Wd, N.ACCENT["v"], y + pd + size * 0.2 - base_y, y + pd + size * 1.0 - base_y)   # từ khoá gradient màu nhấn
        for i in r:
            m = masks[i]
            mh = m.shape[0]
            yi = int(base_y + (lh - mh) / 2)
            w = widths[i]
            if i > last:
                x += w + gap
                continue
            mm = m * min(1.0, 0.25 + k_new) if (i == last or WHOLE) and step < POP else m
            xx, yy = int(x), int(yi)
            ya, yb, xa, xb = max(0, yy), min(Hd, yy + mm.shape[0]), max(0, xx), min(Wd, xx + mm.shape[1])
            piece = mm[ya - yy:yb - yy, xa - xx:xb - xx]
            fill[ya:yb, xa:xb] = np.maximum(fill[ya:yb, xa:xb], piece)
            if kw[i]:
                kfill[ya:yb, xa:xb] = np.maximum(kfill[ya:yb, xa:xb], piece)
            x += w + gap
    sh = np.roll(cv2.GaussianBlur(fill, (0, 0), size * 0.16), int(size * 0.07), 0) * 0.7     # bóng mềm đổ xuống
    edge = N.rim(fill, max(1.4, size / 40)) * 0.85                                           # viền tối mảnh
    out = np.zeros((Hd, Wd, 4), np.float32)
    kr = np.clip(kfill / np.maximum(fill, 1e-4), 0, 1)                # tỉ lệ nét thuộc từ khoá (đúng cả lúc chữ đang hiện mờ)
    col = np.ones((Hd, Wd, 3), np.float32) * (1 - kr[..., None]) + gcol * kr[..., None]
    out[..., :3] = col * fill[..., None]                                # nền bóng / viền là đen
    out[..., 3] = np.clip(np.maximum.reduce([fill, edge, sh]), 0, 1)
    out[..., :3] = np.where(out[..., 3:4] > 0, out[..., :3] / np.maximum(out[..., 3:4], 1e-6), 0)
    return out


def neck_y(anchors_tl, a: int, b: int, H: int) -> float:
    fr = [x for x in anchors_tl[max(a, 0):min(b, len(anchors_tl))] if x.get("face_bottom")] or \
         [x for x in anchors_tl if x.get("face_bottom")][::30]
    if not fr:
        return H * 0.55
    fb = float(np.median([x["face_bottom"] for x in fr])) * H
    fh = float(np.median([x["face_h"] for x in fr])) * H
    return fb + max(14.0, fh * 0.06)                # sát cằm như mẫu (cằm ~0.49H → chữ ~0.51H)


def chest_y(anchors_tl, a: int, b: int, H: int, zm=(1.0, 0.5, 0.4)) -> float:
    """ngực trên (vùng chữ nhấn) — dưới cằm ~0.3 mặt, theo khung đang zoom."""
    fr = [x for x in anchors_tl[max(a, 0):min(b, len(anchors_tl))] if x.get("face_bottom")] or \
         [x for x in anchors_tl if x.get("face_bottom")][::30]
    if not fr:
        return H * 0.6
    fb = float(np.median([x["face_bottom"] for x in fr])) * H
    fh = float(np.median([x["face_h"] for x in fr])) * H
    z, _, zcy = zm
    return z * (fb + fh * 0.3) + (1 - z) * zcy * H


_SHOTS = {}


def shot(anchors_tl, f: int) -> tuple[int, int]:
    """[a, b) góc máy chứa frame f — clip nhiều góc (cận / rộng): mặt nhảy vị trí đột ngột → góc mới.
    Phụ đề + chữ nhấn neo cố định TRONG một góc, sang góc khác thì neo theo người ở góc đó."""
    n = len(anchors_tl or [])
    if not n:
        return 0, 0
    key = (id(anchors_tl), n)
    if key not in _SHOTS:
        fb = np.array([x.get("face_bottom") if x.get("face_bottom") is not None else np.nan for x in anchors_tl], float)
        ok = ~np.isnan(fb)
        if ok.any():
            fb = np.interp(np.arange(n), np.arange(n)[ok], fb[ok])
        cuts, i = [0], 6
        while i < n - 6:
            if abs(fb[i + 6] - fb[i - 6]) > 0.07 and i - cuts[-1] > 20:
                cuts.append(i); i += 20
            else:
                i += 1
        _SHOTS.clear(); _SHOTS[key] = cuts + [n]
    cs = _SHOTS[key]
    for a, b in zip(cs, cs[1:]):
        if a <= f < b:
            return a, b
    return cs[-2], cs[-1]


def current(caps, f: int, anchors_tl, H: int, W: int, zm=(1.0, 0.5, 0.4), skip: set | None = None, zat=None, neo: int | None = None):
    """(sprite, x, y) cụm đang nói ở giữa ngực, hoặc None. skip = từ của chữ nhấn đang hiện (không lặp lại ở phụ đề)."""
    for a, b, t in caps or []:
        if a <= f < b:
            t0, full = t, getattr(t, "full", "") or str(t)
            if skip:
                giu = lambda x: [w for w in x.split() if re.sub(r"[^\w]", "", w.lower()) not in skip]
                ws, fw = giu(t), giu(full)
                if not WHOLE and ws and ws[-1].strip("*.,") != t.split()[-1].strip("*.,"):
                    a = f - POP                                  # chữ mới là chữ nhấn (bị bỏ) → không hiện lại chữ cũ
                if not ws or (len(fw) < len(full.split()) and len(fw) <= 1):   # cụm gần hết là chữ nhấn → còn 1 từ lẻ thì khỏi hiện
                    return None
                t, full = " ".join(ws), " ".join(fw)
            spr = sprite(t, H > W, f - a, full)
            fy = f
            if zat and getattr(t0, "full", ""):              # chốt chỗ đứng MỘT lần cho cả cụm (lúc zoom đã vào xong): máy zoom / đổi góc giữa cụm thì dòng chữ vẫn yên
                fy = neo if neo is not None else min(t0.a0 + 8, max(t0.a0, t0.b1 - 1))
                zm = zat(fy)
            return spr, (W - spr.shape[1]) // 2, int(chest_y(anchors_tl or [], *shot(anchors_tl, fy), H, zm) - 34)   # neo MỘT vị trí trong mỗi góc máy (không nhảy theo cụm)
    return None


def band_y(H: int, W: int, h: int) -> int:
    """dải phụ đề cố định khi ngực đang có chữ / thẻ: dọc ~72% chiều cao, ngang sát đáy vùng an toàn."""
    from .callouts import SAFE_V, SAFE_H
    return int(H * 0.72 - h / 2) if H > W else int(H - SAFE_H["bottom"] * 0.6 - h + 34)


def started_in(caps, f: int, spans) -> bool:
    """cụm đang nói đã bắt đầu trong cảnh MG (hiện ở dải dưới) → hết MG thì TẮT luôn, không nhảy lên ngực (người dùng chốt 2026-10-29)."""
    for a, b, _ in caps or []:
        if a <= f < b:
            return any(x <= a < y <= f for x, y in spans)
    return False


def draw_at(buf: np.ndarray, cur, low: bool = False, band: bool = False) -> None:
    """vẽ cụm: giữa ngực; cảnh MG che kín → dải dưới khung an toàn; band = khung pip / clip bản đồ → dải cố định ~72% chiều cao
    (như mẫu đã duyệt: phụ đề ngay dưới hàng thẻ, trên vùng giao diện TikTok)."""
    if not cur:
        return
    from .callouts import over, SAFE_V, SAFE_H
    spr, x, y = cur
    H, W = buf.shape[:2]
    if band and H > W:
        y = int(H * 0.72 - spr.shape[0] / 2)
    elif low:
        y = int(H - (SAFE_V if H > W else SAFE_H)["bottom"] * 0.6 - spr.shape[0] + 34)  # dưới thẻ MG, vẫn trên thanh UI
    over(buf, spr, x, y)


def draw(buf: np.ndarray, caps, f: int, anchors_tl=None, busy: bool = False, low: bool = False,
         above: float | None = None, skip: set | None = None):
    """vẽ câu đang nói (dồn từng từ) ngay dưới cằm. busy = callout đang hiện → không vẽ;
    low = cảnh MG đang chạy → chạy ở dải dưới khung an toàn;
    above = mép trên chữ nhấn đang hiện → phụ đề nằm NGAY TRÊN làm dòng dẫn (như mẫu), bỏ các từ chữ nhấn đã hiện (skip)."""
    if not caps or busy or above == -1:
        return
    from .callouts import over
    H, W = buf.shape[:2]
    for a, b, t in caps:
        if a <= f < b:
            if skip:
                ws = [w for w in t.split() if re.sub(r"[^\w]", "", w.lower()) not in skip]
                t = " ".join(ws)
                if not t:
                    return
            spr = sprite(t, H > W, f - a)
            if low:
                from .callouts import SAFE_V, SAFE_H
                y = H - (SAFE_V if H > W else SAFE_H)["bottom"] - spr.shape[0] + 24
            elif above is not None:
                y = above - spr.shape[0] + 34 + 24 + 4               # sát mép trên chữ nhấn thành một khối
            else:
                y = neck_y(anchors_tl or [], a, b, H)
            over(buf, spr, (W - spr.shape[1]) // 2, int(y - 24))
            return
