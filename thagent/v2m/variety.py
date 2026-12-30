"""Đa dạng GIỮA các video (Voice to Motion / Text to Video): nhớ mẫu hình đã dùng ở các video gần nhất để video mới không
lặp lại bộ quen (viên chữ vàng, kinetic, money, compare…).

- record(pdir, timeline): ghi mẫu video này dùng (mẫu MG, khối HyperFrames, kiểu chữ nhấn) vào ~/.ccut/motion_hist.json.
- kw_styles(pdir): bộ 3 kiểu chữ nhấn RIÊNG của video (khác 2 video trước), cố định theo dự án (variety.json).
- recent_text(pdir): dòng nhắc cho Claude lúc lập kế hoạch — mẫu đã dùng gần đây, cần tránh.
- check(tl): lỗi / cảnh báo QA — chữ nhấn quá nhiều, trùng bộ mẫu với video trước, thiếu cảnh tự thiết kế.
"""
from __future__ import annotations

import json
import random
import time
from collections import Counter
from pathlib import Path

import os
HIST = Path(os.environ.get("CCUT_MOTION_HIST") or Path.home() / ".ccut" / "motion_hist.json")
KW_STYLES = ["marker", "underline", "circle", "tag", "bracket", "outline"]   # + "pill" (viên vàng cũ) tối đa 2 lần / video
PILL_MAX = 2
FRESH = {"custom"}                              # cảnh tự thiết kế theo nội dung (mẫu kho HyperFrames dựng lại)


def _hist() -> list[dict]:
    try:
        return json.loads(HIST.read_text(encoding="utf-8"))
    except Exception:
        return []


def recent(pdir, n: int = 5) -> list[dict]:
    me = str(Path(pdir).resolve())
    return [h for h in _hist() if h.get("pid") != me and not _thu(h.get("pid"))][-n:]


def _thu(pid) -> bool:
    """dự án chạy thử trong thư mục tạm của máy — không phải video của người dùng, không tính là "video gần đây"."""
    if os.environ.get("CCUT_MOTION_HIST"):          # bài kiểm tự động dùng sổ riêng
        return False
    return str(pid or "").startswith(("/private/tmp/", "/tmp/", "/private/var/folders/", "/var/folders/"))


def usage(d: dict) -> dict:
    """mẫu dùng trong một timeline (dict json)."""
    kinds, blocks, kws = [], [], []
    for sc in d.get("scenes", []):
        for o in sc.get("objects", []):
            if o.get("type") == "hf" and o.get("kind") and o.get("kind") != "baked":
                kinds.append(o["kind"])
                if o.get("block"):
                    blocks.append(o["block"])
            if o.get("_kw"):
                kws.append(o.get("kstyle") or "pill")
    return {"kinds": kinds, "blocks": blocks, "kw": kws}


def record(pdir, d: dict) -> None:
    me = str(Path(pdir).resolve())
    u = usage(d)
    if not (u["kinds"] or u["kw"]) or _thu(me):
        return
    try:
        u["bg"] = json.loads((Path(pdir) / "variety.json").read_text(encoding="utf-8")).get("bg", [])
    except Exception:
        pass
    h = [x for x in _hist() if x.get("pid") != me] + [{"pid": me, "t": round(time.time()), **u}]
    try:
        HIST.parent.mkdir(parents=True, exist_ok=True)
        HIST.write_text(json.dumps(h[-30:], ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass


def kw_styles(pdir) -> list[str]:
    """3 kiểu chữ nhấn của video này — tránh kiểu 2 video trước dùng nhiều; giữ nguyên khi dựng lại."""
    f = Path(pdir) / "variety.json"
    try:
        v = json.loads(f.read_text(encoding="utf-8"))
        if v.get("kw"):
            return v["kw"]
    except Exception:
        v = {}
    used = Counter(k for h in recent(pdir, 2) for k in h.get("kw", []))
    rnd = random.Random(str(Path(pdir).resolve()))
    pool = sorted(KW_STYLES, key=lambda k: (used.get(k, 0), rnd.random()))
    pick = pool[:3]
    v["kw"] = pick
    try:
        f.write_text(json.dumps(v, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass
    return pick


def bg_set(pdir) -> list[str]:
    """bộ 3 nền tối giản của video này (thagent/minimal.py) — khác bộ 2 video trước; cố định theo dự án (variety.json)."""
    from .. import minimal as MZ
    f = Path(pdir) / "variety.json"
    try:
        v = json.loads(f.read_text(encoding="utf-8"))
    except Exception:
        v = {}
    if v.get("bg"):
        return v["bg"]
    avoid = [b for h in recent(pdir, 2) for b in h.get("bg", [])]
    v["bg"] = MZ.bg_set(str(Path(pdir).resolve()), avoid)
    try:
        f.write_text(json.dumps(v, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass
    return v["bg"]


def recent_text(pdir) -> str:
    """nhắc Claude lúc lập kế hoạch: mẫu MG / khối đã dùng ở các video gần nhất (tránh dùng lại làm xương sống)."""
    rs = recent(pdir, 5)
    if not rs:
        return ""
    c = Counter(k for h in rs for k in set(h.get("kinds", [])))
    b = Counter(k for h in rs for k in set(h.get("blocks", [])))
    s = "MẪU ĐÃ DÙNG Ở 5 VIDEO GẦN NHẤT (tránh làm xương sống lần này): " + ", ".join(f"{k}×{n}" for k, n in c.most_common())
    if b:
        s += " · khối HyperFrames: " + ", ".join(b)
    return s


def prompt_block(pdir) -> str:
    """lời dặn lập kế hoạch Voice to Motion / Text to Video: ý tưởng hình riêng + mẫu cần tránh."""
    r = recent_text(pdir)
    return f"""
Ý TƯỞNG HÌNH RIÊNG CHO VIDEO NÀY (bắt buộc — app chặn xuất nếu thiếu): kế hoạch dựng không phải ráp lại bộ mẫu mặc định.
Trước khi viết build_timeline.py, ghi {pdir}/y_tuong.md (5–8 dòng):
  - motif hình rút từ CHÍNH kịch bản (vd BĐS: nét bản vẽ / mặt bằng / sổ hồng; tài chính: băng số chạy, nến, két sắt; công nghệ: cửa sổ app,
    con trỏ; sức khoẻ: nhịp tim, giọt nước…) — một sợi chỉ hình xuyên video, không phải mỗi cảnh một kiểu rời;
  - ≥ 3 cảnh TỰ THIẾT KẾ theo motif: s.mg("custom", t0, t1, html=…, css=…, js=… GSAP, at=[mốc lời]) hoặc
    mẫu từ kho HyperFrames dựng lại (python -m thagent.hyper blocks <từ khoá> → blocks --src <tên>: đọc mã, viết lại cho khung dọc,
    chữ tiếng Việt, màu look — không dùng thẳng) — mỗi video bộ mẫu khác;
  - mẫu có sẵn (money / compare / checklist / kinetic / headline…) chỉ là phụ, KHÔNG làm xương sống; chữ nhấn s.keyword ≤ 1/4 số cảnh
    (kit tự đổi kiểu chữ nhấn mỗi video — không còn viên vàng mọi cảnh).
{r}
"""


def check(tl) -> list[tuple[str, str]]:
    out = []
    base0 = getattr(tl, "base", None)
    if base0 is not None and not (Path(base0) / "y_tuong.md").exists():
        out.append(("error", "thiếu y_tuong.md — ghi ý tưởng hình riêng của video (motif theo kịch bản, ≥ 3 cảnh tự thiết kế) trước khi dựng"))
    objs = list(tl.objs.values())
    n_sc = max(len(tl.scenes), 1)
    kws = [o for o in objs if o.get("_kw")]
    cap = max(3, n_sc // 4)
    if len(kws) > cap:
        out.append(("error", f"chữ nhấn s.keyword dùng {len(kws)} lần (tối đa {cap} cho {n_sc} cảnh) — video nào cũng một kiểu viên chữ là nhàm; "
                             "thay bằng hình đúng lời: số lớn, icon 3D, ảnh thật, s.mg, custom tự thiết kế (mẫu kho HyperFrames)"))
    pills = sum(1 for o in kws if (o.get("kstyle") or "pill") == "pill")
    if pills > PILL_MAX:
        out.append(("error", f"viên chữ vàng (pill) {pills} lần — tối đa {PILL_MAX}; để kit tự đổi kiểu chữ nhấn"))
    kinds = [o.get("kind") for o in objs if o["type"] == "hf" and o.get("kind") not in (None, "baked") and not o.get("_chi_chu")]
    for o in objs:
        if o.get("_chi_chu"):
            out.append(("error", f"{o.get('_scene')}: cảnh s.mg(\"custom\") chỉ có chữ — chữ rời, thưa và khác kiểu cả phim. Đổi sang s.mg(\"m_words\") (cụm chữ theo lời), "
                                 "s.mg(\"m_title\") hoặc s.mg(\"m_number\"); custom chỉ dành cho cảnh có HÌNH vẽ / vật ẩn dụ"))
    if tl.duration > 40:
        fresh = sum(1 for k in kinds if k in FRESH)
        if fresh < 3:
            out.append(("error", f"chỉ {fresh} cảnh tự thiết kế (s.mg(\"custom\")) — cần ≥ 3: mỗi video phải có hình MỚI theo "
                                 "ý tưởng riêng của kịch bản, không ráp toàn mẫu có sẵn"))
    base = getattr(tl, "base", None)
    if base is not None and kinds:
        from .. import kho_kieu as KK
        bo = FRESH | ({"m_words", "m_title", "m_number"} if KK.du_an_moi(base) else set())      # cảnh chữ của video mới: kiểu dáng đã đổi theo kho, dùng lại không phải lặp mẫu
        mine = set(k for k in kinds if k not in bo)
        for h in recent(base, 3):
            th = set(k for k in h.get("kinds", []) if k not in bo)
            if len(mine) >= 3 and th and len(mine & th) / len(mine) >= 0.75:
                out.append(("error", f"bộ mẫu MG ({', '.join(sorted(mine))}) trùng ≥ 75% với một video gần đây ({', '.join(sorted(mine & th))}) — "
                                     "đổi xương sống hình: mẫu khác, cảnh custom theo motif riêng"))
                break
    return out
