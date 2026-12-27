"""Style Cartoon (skill explainer-video): video giải thích / hoạt hình vẽ thuần bằng code (Canvas + Three.js) theo giọng đọc của app.
Bộ dựng: assets/explainer (bản gọn của github.com/doorlessai/explainer-video, MIT) + assets/explainer/ccut (font tiếng Việt, phụ đề /
tiêu đề kiểu C-Cut, trình chạy). Chạy bằng Node + chrome-headless-shell của HyperFrames (đi kèm app).

Dự án: <pdir>/ev/index.html (Claude viết, import /core/runtime/stage.js + /ccut/ccut.js), <pdir>/ev/ccut.json (app ghi: lời + mốc từng chữ),
<pdir>/voice.wav (giọng app).

  python -m thagent.explainer style  <dự-án>              mẫu người dùng đã chọn (tên, mô tả, bảng màu) + khung hình cần xuất
  python -m thagent.explainer init   <dự-án> [--force]    chép bản demo của mẫu đã chọn → <dự-án>/ev/index.html (+ ev/STYLE.md)
  python -m thagent.explainer check  <dự-án> [t1,t2,…]   soát mỗi khung hình: lỗi JS, chữ tràn / chồng, khung trống / đứng hình,
                                                          ĐÚNG MẪU (so bảng màu với demo) + ảnh tĩnh → <dự-án>/ev_stills_<khung>.jpg
  python -m thagent.explainer render <dự-án>              dựng → <dự-án>/explainer_9x16.mp4 / explainer_16x9.mp4
"""
from __future__ import annotations

import functools
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from .paths import ROOT

ENGINE = ROOT / "assets" / "explainer"
HINT = ("Style Cartoon dựng bằng Node + Chrome của bộ HyperFrames (đi kèm app) nhưng bộ này chưa cài xong — "
        "mở Cài đặt → HyperFrames → Cài đặt (hoặc chờ app tự cài xong) rồi thử lại.")


def engine() -> dict:
    from .hyper import runtime as RT
    node, chrome = RT.node_exe(), (RT.browser_wrapper() or RT.managed_chrome())
    if not (node and chrome and (ENGINE / "ccut" / "run.mjs").exists() and (ENGINE / "node_modules" / "playwright-core").exists()):
        raise RuntimeError(HINT)
    return {"node": node, "chrome": chrome}


def has_engine() -> bool:
    try:
        engine(); return True
    except Exception:
        return False


def ffmpeg() -> str:
    for p in (shutil.which("ffmpeg"), "/Applications/C-Cut.app/Contents/Frameworks/bin/ffmpeg"):
        if p and Path(p).exists():
            return p
    from .paths import RES                                    # bản cài: ffmpeg đi kèm app
    for p in (RES / "bin" / "ffmpeg", RES / "bin" / "ffmpeg.exe"):
        if p.exists():
            return str(p)
    raise RuntimeError("không thấy ffmpeg")


def _env() -> dict:
    e, ff = engine(), ffmpeg()
    env = dict(os.environ, CHROME_PATH=e["chrome"], FFMPEG=ff)
    env["PATH"] = os.pathsep.join([str(Path(ff).parent), str(Path(e["node"]).parent), env.get("PATH", "")])
    return env


def _voice_dur(pdir: Path) -> float:
    sj = pdir / "script.json"
    if sj.exists():
        d = json.loads(sj.read_text(encoding="utf-8")).get("duration_s")
        if d:
            return float(d)
    r = subprocess.run([ffmpeg(), "-i", str(pdir / "voice.wav")], capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    return int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]) if m else 0.0


_CAT: dict | None = None


def catalog() -> dict:
    """thư viện mẫu (assets/explainer/ccut/catalog.json — packaging/ev_catalog.py tạo từ trang gốc)"""
    global _CAT
    if _CAT is None:
        _CAT = json.loads((ENGINE / "ccut" / "catalog.json").read_text(encoding="utf-8"))
    return _CAT


def catalog_ids() -> set[str]:
    return {s["id"] for s in catalog()["styles"]}


def style_info(sid: str) -> dict | None:
    return next((s for s in catalog()["styles"] if s["id"] == sid), None)


ASPECT = {"9x16": "9:16", "16x9": "16:9"}


def prepare(pdir: Path, style: str | None = None, formats: list | None = None) -> Path:
    """ghi <pdir>/ev/ccut.json (lời + mốc từng chữ + câu + mẫu đã chọn + khung hình) cho cảnh đọc. Trả thư mục ev.
    style / formats None → giữ giá trị đã ghi trước đó."""
    pdir = Path(pdir).resolve(); ev = pdir / "ev"; ev.mkdir(parents=True, exist_ok=True)
    old = {}
    if (ev / "ccut.json").exists():
        try:
            old = json.loads((ev / "ccut.json").read_text(encoding="utf-8"))
        except Exception:
            old = {}
    words, sents = [], []
    tj = pdir / "transcript.json"
    if tj.exists():
        d = json.loads(tj.read_text(encoding="utf-8"))
        words = [{"text": w.get("text") or w.get("word", ""), "start": round(float(w["start"]), 3), "end": round(float(w["end"]), 3)}
                 for w in (d.get("words") if isinstance(d, dict) else d) or [] if "start" in w]
    sj = pdir / "script.json"
    if sj.exists():
        sents = [{"i": s.get("i", i), "text": s["text"], "start": s.get("start"), "end": s.get("end")}
                 for i, s in enumerate(json.loads(sj.read_text(encoding="utf-8")).get("sentences", []))]
    fm = [f for f in (formats or old.get("formats") or ["9x16"]) if f in ASPECT] or ["9x16"]
    (ev / "ccut.json").write_text(json.dumps({"dur": round(_voice_dur(pdir), 3) if (pdir / "voice.wav").exists() else 0,
                                              "style": style or old.get("style"), "formats": fm,
                                              "words": words, "sentences": sents}, ensure_ascii=False), encoding="utf-8")
    return ev


def _settings(pdir: Path) -> dict:
    f = Path(pdir) / "ev" / "ccut.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def init(pdir: Path, force: bool = False) -> Path:
    """chép bản demo của ĐÚNG mẫu đã chọn → <pdir>/ev/index.html làm điểm xuất phát (giữ nguyên hệ hình: màu, nét, vật liệu,
    nhân vật, máy quay, chuyển cảnh — chỉ thay nội dung theo lời). + ev/STYLE.md của mẫu để đọc."""
    pdir = Path(pdir).resolve(); ev = prepare(pdir)
    sid = _settings(pdir).get("style")
    if not sid or not style_info(sid):
        raise ValueError("dự án chưa có mẫu Cartoon (ev/ccut.json style) — app ghi khi người dùng chọn mẫu")
    src = ENGINE / "styles" / sid
    dst = ev / "index.html"
    if dst.exists() and not force:
        raise ValueError(f"{dst} đã có — thêm --force để chép lại bản demo (mất phần đã viết)")
    shutil.copy2(src / "demo" / "index.html", dst)
    if (src / "STYLE.md").exists():
        shutil.copy2(src / "STYLE.md", ev / "STYLE.md")
    return dst


def _node(args: list[str], log=None, on_line=None, cancel=None, timeout=None) -> str:
    e = engine()
    p = subprocess.Popen([e["node"], str(ENGINE / "ccut" / "run.mjs"), *args], cwd=str(ENGINE), env=_env(),
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    out = []
    for line in p.stdout:
        line = line.rstrip(); out.append(line)
        if on_line:
            on_line(line)
        if cancel and cancel():
            p.kill(); raise RuntimeError("cancelled")
    p.wait(timeout=timeout)
    if p.returncode:
        raise RuntimeError("bộ dựng Cartoon lỗi:\n" + "\n".join(out[-25:]))
    return "\n".join(out)


def default_times(pdir: Path, n_max: int = 24, n_min: int = 8) -> list[float]:
    """giữa mỗi câu + rải đều để có ít nhất n_min ảnh (video ít câu vẫn soát đủ cảnh), tối đa n_max ảnh"""
    d = json.loads((Path(pdir) / "ev" / "ccut.json").read_text(encoding="utf-8"))
    dur = float(d.get("dur") or 10)
    ss = [s for s in d.get("sentences", []) if s.get("start") is not None]
    ts = {round((s["start"] + s["end"]) / 2, 2) for s in ss}
    if len(ts) < n_min:
        ts |= {round(dur * (i + .5) / n_min, 2) for i in range(n_min)}
    ts = sorted(t for t in ts if 0 <= t < dur) or [round(dur / 2, 2)]
    if len(ts) > n_max:
        ts = [ts[round(i * (len(ts) - 1) / (n_max - 1))] for i in range(n_max)]
    return ts


def _sheet(paths: list, ts: list, aspect: str, out: Path):
    from PIL import Image, ImageDraw
    tw, th = (300, 533) if aspect == "9:16" else (480, 270)
    cols = min(6 if aspect == "9:16" else 4, len(paths)) or 1; rows = (len(paths) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, max(1, rows) * th)); d = ImageDraw.Draw(sheet)
    for i, (p, t) in enumerate(zip(paths, ts)):
        x, y = (i % cols) * tw, (i // cols) * th
        sheet.paste(Image.open(p).convert("RGB").resize((tw, th)), (x, y))
        d.rectangle([x, y, x + 92, y + 26], fill=(0, 0, 0)); d.text((x + 6, y + 6), f"#{i + 1} {t:.1f}s", fill=(255, 255, 255))
    sheet.save(out, quality=86)


def style_match(paths: list, ref: list) -> float:
    """độ giống mẫu 0–1: lấy 16 màu chủ đạo từ 10 ảnh demo, mỗi ảnh dự án so phân bố màu (giao histogram, lệch > 40 = "màu lạ")
    với CẢNH DEMO GẦN NHẤT rồi lấy trung bình — dự án không cần có đủ mọi kiểu cảnh của demo. Đo thực (2026-12-17):
    dựng đúng mẫu 0,79–0,86; mẫu khác / tự vẽ theo kiểu riêng 0,22–0,55."""
    import numpy as np
    from PIL import Image

    def px(p):
        return np.asarray(Image.open(p).convert("RGB").resize((96, 96)), dtype=np.float32).reshape(-1, 3)
    rp = np.concatenate([px(p) for p in ref])
    q = Image.fromarray(rp.reshape(-1, 96, 3).astype("uint8")).quantize(16, method=Image.Quantize.MEDIANCUT)
    pal = np.asarray(q.getpalette()[:48], dtype=np.float32).reshape(16, 3)

    def hist(a):
        d = np.sqrt(((a[:, None, :] - pal[None]) ** 2).sum(-1))
        h = np.bincount(np.where(d.min(1) < 40, d.argmin(1), 16), minlength=17).astype(float)
        return h / h.sum()
    R = [hist(px(p)) for p in ref]
    return float(np.mean([max(np.minimum(hist(px(p)), r).sum() for r in R) for p in paths]))


STYLE_MIN = 0.65
COVER_MIN = 0.80        # cận cảnh: tỷ lệ màu lệch demo nhưng ≥ 80% điểm ảnh vẫn nằm trong bảng màu mẫu (đúng mẫu: p5 = 0,80, trung vị 0,92)
CODE_SURE = 0.60        # … và mã chắc chắn của mẫu đã chọn (đặc trưng ≥ 60%, giữ ≥ 60% hệ hình) — mẫu khác không qua được (0/17.292 cặp)


def palette_cover(paths: list, ref: list) -> float:
    """tỷ lệ điểm ảnh (trung bình các ảnh) có màu cách ≤ 40 một trong 16 màu chủ đạo của ảnh demo — "không có màu lạ",
    không phụ thuộc tỷ lệ từng màu (máy quay cận một vật làm tỷ lệ đổi nhưng màu vẫn của mẫu)"""
    import numpy as np
    from PIL import Image

    def px(p):
        return np.asarray(Image.open(p).convert("RGB").resize((96, 96)), dtype=np.float32).reshape(-1, 3)
    rp = np.concatenate([px(p) for p in ref])
    q = Image.fromarray(rp.reshape(-1, 96, 3).astype("uint8")).quantize(16, method=Image.Quantize.MEDIANCUT)
    pal = np.asarray(q.getpalette()[:48], dtype=np.float32).reshape(16, 3)
    return float(np.mean([(np.sqrt(((px(p)[:, None, :] - pal[None]) ** 2).sum(-1)).min(1) < 40).mean() for p in paths]))


@functools.lru_cache(1)
def _calib() -> dict:
    f = ENGINE / "ccut" / "calib.json"
    return json.loads(f.read_text(encoding="utf-8")).get("self", {}) if f.exists() else {}


def style_min(sid: str) -> float:
    """ngưỡng giống màu của mẫu: 0,65; vài mẫu đổi màu mạnh giữa các cảnh (chính demo lệch mốc chỉ đạt ~0,6) → tự − 0,07"""
    s = _calib().get(sid)
    return min(STYLE_MIN, round(s - .07, 2)) if s else STYLE_MIN


_SIG_SKIP = {"stage", "data", "ctx", "canvas", "THREE", "ExplainerStage", "lerp", "clamp", "smoothstep", "Easing", "TAU", "createRng",
             "noise2D", "spring", "withAlpha", "sin", "cos", "min", "max", "abs"}


def _signature(src: str) -> set:
    """"chữ ký" hệ hình của một cảnh: tên nhập từ /core/runtime + mọi khai báo cấp ngoài (hàm, lớp, hằng: bảng màu, vật liệu, hình khối…)"""
    names = set()
    for m in re.finditer(r"""import\s*\{([^}]*)\}\s*from\s*["']/core/runtime/[^"']+["']""", src):
        names |= {x.split(" as ")[-1].strip() for x in m.group(1).split(",") if x.strip()}
    names |= set(re.findall(r"^\s{0,2}(?:async\s+)?function\s+([A-Za-z_$][\w$]*)", src, re.M))
    names |= set(re.findall(r"^\s{0,2}class\s+([A-Za-z_$][\w$]*)", src, re.M))
    for m in re.finditer(r"^\s{0,2}(?:const|let)\s+([^=;]+?)\s*=", src, re.M):
        names |= set(re.findall(r"[A-Za-z_$][\w$]*", m.group(1)))
    return {n for n in names if len(n) >= 3 and n not in _SIG_SKIP}


def code_keep(sid: str, html: str) -> tuple[float, int]:
    """tỉ lệ "chữ ký" hệ hình của demo còn dùng trong cảnh dự án. Đo thực trên 132 mẫu (2026-12-17): dựng đúng mẫu 0,54–0,66,
    bỏ demo tự vẽ lại 0,17–0,19; mỗi demo có ≥ 10 tên. Trả (tỉ lệ, số tên)."""
    D = _signature((ENGINE / "styles" / sid / "demo" / "index.html").read_text(encoding="utf-8"))
    T = set(re.findall(r"[A-Za-z_$][\w$]*", html))
    return (len(D & T) / len(D) if D else 1.0), len(D)


CODE_MIN = 0.35


@functools.lru_cache(1)
def _distinct() -> dict:
    """tên ĐẶC TRƯNG của từng demo: khai báo trong "chữ ký" mà mã của ≤ 2 demo khác cũng có (nới dần tới khi đủ 6 tên).
    Đo thực trên 132 mẫu (2026-12-18): tên đặc trưng của mẫu A có trong mã mẫu B — trung vị 0%, 99% cặp ≤ 12,5%."""
    import collections
    ids = catalog_ids()
    src = {s: (ENGINE / "styles" / s / "demo" / "index.html").read_text(encoding="utf-8") for s in ids}
    tok = {s: set(re.findall(r"[A-Za-z_$][\w$]*", src[s])) for s in ids}
    df = collections.Counter(n for s in ids for n in tok[s])
    out = {}
    for s in ids:
        sig = _signature(src[s])
        for cut in (2, 3, 4, 6, 10):
            d = {n for n in sig if df[n] <= cut}
            if len(d) >= 6:
                break
        out[s] = d
    return out


def style_identity(sid: str, html: str) -> tuple[float, str | None, float, int]:
    """mã cảnh đang theo mẫu nào: (tỉ lệ tên đặc trưng của mẫu đã chọn còn dùng, mẫu khác khớp nhất, tỉ lệ của nó, số tên đặc trưng)"""
    D = _distinct(); T = set(re.findall(r"[A-Za-z_$][\w$]*", html))
    own = D.get(sid) or set()
    k = len(own & T) / len(own) if own else 1.0
    best, bv = None, 0.0
    for o, d in D.items():
        if o != sid and len(d) >= 6:
            v = len(d & T) / len(d)
            if v > bv:
                best, bv = o, v
    return k, best, bv, len(own)


DIST_MIN = 0.30


def _norm_text(x: str) -> str:
    return re.sub(r"\s+", " ", str(x)).strip().lower()


def _demo_texts(pdir: Path, sid: str, aspect: str) -> set:
    """chữ hiện trên hình của bản demo (để bắt chữ / nội dung demo còn sót trong video)"""
    f = Path(pdir) / "render" / f"ev_ref_{sid}_{aspect.replace(':', 'x')}" / "texts.json"
    if f.exists():
        return set(json.loads(f.read_text(encoding="utf-8")))
    _ref_stills(pdir, sid, aspect)
    return set(json.loads(f.read_text(encoding="utf-8"))) if f.exists() else set()


def _ref_stills(pdir: Path, sid: str, aspect: str) -> list:
    """ảnh mẫu của demo (10 mốc đều) — dựng một lần cho mỗi dự án / khung hình"""
    rd = Path(pdir) / "render" / f"ev_ref_{sid}_{aspect.replace(':', 'x')}"
    fs = sorted(rd.glob("still_*.jpg"))
    if len(fs) >= 10:
        return fs
    shutil.rmtree(rd, ignore_errors=True)
    fr = ",".join(f"{(i + .5) / 10:.2f}" for i in range(10))
    raw = _node(["check", str(ENGINE / "styles" / sid / "demo" / "index.html"), str(rd), "%" + fr, aspect], timeout=600)
    j = json.loads(raw.strip().splitlines()[-1])
    (rd / "texts.json").write_text(json.dumps(sorted({_norm_text(x) for x in j.get("texts") or []}), ensure_ascii=False), encoding="utf-8")
    return j["stills"]


def check(pdir: Path, times: str | list | None = None, log=print) -> dict:
    """soát cảnh cho MỖI khung hình đã chọn: lỗi JS / tải file, chữ tràn mép / chồng / sát phụ đề, thời lượng khớp giọng,
    khung trống / đứng hình, ĐÚNG MẪU đã chọn (bảng màu so với demo) + ảnh tĩnh ev_stills_<khung>.jpg"""
    import numpy as np
    from PIL import Image
    pdir = Path(pdir).resolve(); ev = prepare(pdir); html = ev / "index.html"
    cfg = _settings(pdir); sid = cfg.get("style"); fm = cfg.get("formats") or ["9x16"]
    res = {"ok": False, "errors": [], "warnings": [], "stills": [], "style": sid, "formats": fm}
    if not html.exists():
        res["errors"].append(f"chưa có {html}" + (" — chạy `init` để chép bản demo của mẫu làm điểm xuất phát" if sid else "")); return res
    ts = [float(x) for x in times.split(",")] if isinstance(times, str) and times else (list(times) if times else default_times(pdir))
    vd = cfg.get("dur") or 0
    if sid and style_info(sid):
        ck, nd = code_keep(sid, html.read_text(encoding="utf-8"))
        res["code_keep"] = round(ck, 2)
        if nd >= 6 and ck < CODE_MIN:
            res["errors"].append(f"KHÔNG DÙNG HỆ HÌNH CỦA MẪU “{sid}”: chỉ giữ {ck:.0%} hệ hình của bản demo (cần ≥ {CODE_MIN:.0%}; dựng đúng mẫu "
                                 "≈ 54–66%) — bắt đầu lại từ `init` và dùng lại các hàm vẽ nhân vật / bối cảnh / chữ của demo, chỉ thay nội dung")
        ik, other, ov, nn = style_identity(sid, html.read_text(encoding="utf-8"))
        res["style_identity"] = {"own": round(ik, 2), "closest_other": other, "other": round(ov, 2)}
        if nn >= 6 and ik < DIST_MIN:
            res["errors"].append(f"KHÔNG DÙNG HỆ HÌNH CỦA MẪU “{sid}”: chỉ còn {ik:.0%} các hàm / vật / bảng màu đặc trưng của demo (cần ≥ {DIST_MIN:.0%}) "
                                 "— dùng lại chính các hàm vẽ riêng của mẫu này (ev/index.html chép từ `init`), chỉ thay nội dung")
        if other and ov >= DIST_MIN and ov > ik + .10:
            res["errors"].append(f"ĐANG DÙNG MẪU KHÁC: mã cảnh giống mẫu “{other}” ({ov:.0%}) hơn mẫu người dùng chọn “{sid}” ({ik:.0%}) "
                                 "— bỏ phần lấy từ mẫu khác, dựng lại từ `init` của đúng mẫu đã chọn")
    for f in fm:
        asp, tag = ASPECT[f], ("" if len(fm) == 1 else f"[{ASPECT[f]}] ")
        sdir = pdir / "render" / f"ev_stills_{f}"; shutil.rmtree(sdir, ignore_errors=True)
        raw = _node(["check", str(html), str(sdir), ",".join(f"{t:.2f}" for t in ts), asp], timeout=600)
        j = json.loads(raw.strip().splitlines()[-1])
        res["errors"] += [tag + e for e in j["issues"]]
        res["warnings"] += [tag + w for w in j.get("warn") or []]          # khởi động chậm (> 20 s): nhắc tối ưu, không chặn
        if vd and j["stills"] and j["dur"] < vd - .2:
            res["errors"].append(f"cảnh dài {j['dur']:.2f}s nhưng giọng dài {vd:.2f}s — đặt duration = ccut.dur (dùng data.dur từ ccutSetup)")
        sz = (270, 480) if asp == "9:16" else (480, 270)
        arr = [np.asarray(Image.open(p).convert("L").resize(sz), dtype=np.float32) for p in j["stills"]]
        for t, a in zip(ts, arr):
            if a.std() < 4.5:
                res["errors"].append(f"{tag}[t={t}s] khung trống / một màu (độ lệch {a.std():.1f})")
        if len(arr) > 1 and max(float(np.abs(arr[i + 1] - arr[i]).mean()) for i in range(len(arr) - 1)) < 1.2:
            res["errors"].append(f"{tag}hình đứng yên suốt phim (các ảnh tĩnh gần như giống nhau)")
        if sid and style_info(sid) and j["stills"]:
            try:
                ref = _ref_stills(pdir, sid, asp)
                sm = style_match(j["stills"], ref)
                res.setdefault("style_match", {})[f] = round(sm, 2)
                closeup_ok = False
                if sm < style_min(sid):
                    si = res.get("style_identity") or {}
                    pc = palette_cover(j["stills"], ref)
                    res.setdefault("palette_cover", {})[f] = round(pc, 2)
                    closeup_ok = pc >= COVER_MIN and si.get("own", 0) >= CODE_SURE and res.get("code_keep", 0) >= CODE_SURE
                    if closeup_ok:
                        res["warnings"].append(f"{tag}tỷ lệ màu lệch demo ({sm:.2f}) nhưng {pc:.0%} điểm ảnh vẫn trong bảng màu mẫu và mã đúng mẫu "
                                               "— chấp nhận (máy quay cận vật); soát ảnh tĩnh cạnh ảnh demo")
                if sm < style_min(sid) and not closeup_ok:
                    res["errors"].append(f"{tag}KHÔNG GIỐNG MẪU “{sid}”: độ giống màu {sm:.2f} < {style_min(sid)} (đúng mẫu ≈ 0,8–0,86, mẫu khác ≈ 0,2–0,55) — "
                                         "giữ nguyên nền, bảng màu, vật liệu, nét vẽ, nhân vật của bản demo (ev/index.html chép từ `init`), "
                                         f"chỉ thay nội dung; xem ảnh demo ở render/ev_ref_{sid}_{f}/")
            except Exception as e:
                res["warnings"].append(f"không so được với mẫu: {str(e)[-200:]}")
            left = sorted({_norm_text(x) for x in j.get("texts") or []} & _demo_texts(pdir, sid, asp))
            left = [x for x in left if len(x) >= 4 and re.search(r"[a-zà-ỹ]", x)]
            if left:
                res["errors"].append(f"{tag}CÒN CHỮ / NỘI DUNG CỦA DEMO trên hình: " + ", ".join(f"“{x[:40]}”" for x in left[:6])
                                     + " — thay bằng nội dung theo kịch bản của người dùng (tiếng Việt)")
        out = pdir / (f"ev_stills_{f}.jpg")
        _sheet(j["stills"], ts, asp, out)
        res["stills"].append(str(out))
        res.update(dur=j["dur"], voice=vd, events=j.get("events") or [])
    if not res.get("events"):
        res["warnings"].append("chưa có tiếng hiệu ứng (events) — thêm whoosh / pop / stamp… đúng lúc cảnh / chữ vào")
    res["ok"] = not res["errors"]
    return res


# tên tiếng hiệu ứng trong cảnh (kiểu bộ dựng explainer) → vai trò trong kho SFX thật của người dùng (assets/sfx_v2m)
SFX_ROLE = {"whoosh": "whoosh", "swoosh": "swoosh", "swish": "swish", "pop": "blip", "blip": "blip", "click": "click",
            "tick": "tick", "data_tick": "tick", "riser": "riser", "chime": "success", "success": "success",
            "ping": "blip", "radar_ping": "blip", "shutter": "camera", "camera": "camera", "glitch": "glitch",
            "stamp": "impact", "impact": "impact", "hit": "impact", "thud": "impact", "boom": "boom",
            "transition": "transition", "flash": "flash", "paper": "paper", "write": "write", "typing": "typing",
            "money": "money", "cash": "money", "data": "data"}
SFX_GAP = 0.32          # hai tiếng gần hơn thế này → bỏ tiếng nhỏ hơn (tránh lộp độp dồn dập)


def _sfx_plan(events: list) -> list[dict]:
    """events của cảnh → [{t (đã trừ đỉnh âm), path, lin}] từ kho SFX thật; lọc thưa, xoay vòng không lặp liền kề"""
    from .v2m.sfxkit import pick
    rank = {"boom": 5, "impact": 4, "transition": 4, "whoosh": 3, "swoosh": 3, "camera": 3, "success": 3}
    evs = []
    for e in sorted(events or [], key=lambda e: float(e.get("t", 0))):
        name = str(e.get("sfx") or e.get("type") or "").lower().strip()
        role = SFX_ROLE.get(name) or SFX_ROLE.get(name.split("_")[0])
        if not role:
            continue
        t = float(e.get("t", 0))
        if evs and t - evs[-1]["t0"] < SFX_GAP:
            if rank.get(role, 1) <= rank.get(evs[-1]["role"], 1):
                continue
            evs.pop()
        evs.append({"t0": t, "role": role, "gain": float(e.get("gain", 0.72))})
    out, k = [], {}
    for e in evs:
        it = pick(e["role"], k.get(e["role"], 0))
        k[e["role"]] = k.get(e["role"], 0) + 1
        if it:
            g = 10 ** (it["gain_db"] / 20) * min(1.2, e["gain"] / 0.72)    # mức kho (đã cân với giọng) × gain cảnh đặt
            out.append({"t": max(0.0, e["t0"] - it["peak_ms"] / 1000), "path": it["path"], "lin": g})
    return out


def _mix(pdir: Path, dur: float, events: list, bgm: str | None, out: Path):
    """giọng app + tiếng hiệu ứng THẬT (kho sfx_v2m, cùng nguồn Talking Head; đỉnh âm đúng hành động, lọc thưa)
    + nhạc nền tổng hợp (nếu cảnh đặt bgm) → -14 LUFS"""
    sys.path.insert(0, str(ENGINE / "core" / "audio"))
    old = os.environ.get("PATH", "")
    os.environ["PATH"] = str(Path(ffmpeg()).parent) + os.pathsep + old            # mix_master gọi "ffmpeg" theo tên
    try:
        import mix_master as MX
        from scipy import signal as _sg
        plan = _sfx_plan(events)
        lp = _sg.butter(4, 7000 / (MX.SR / 2), btype="low")

        def load(path):                       # wav → stereo float SR của bộ trộn, cắt rít trên 7 kHz như Talking Head
            a = MX.read_wav_stereo(path)
            return _sg.lfilter(*lp, a, axis=0)
        cache = {}

        def sample_sfx(name, seed=0, pan=0.0):
            i = int(name.split(":")[1])
            p = plan[i]
            if p["path"] not in cache:
                cache[p["path"]] = load(p["path"])
            return cache[p["path"]] * p["lin"]
        MX.synth_sfx = sample_sfx
        evs = [{"t": p["t"], "sfx": f"kit:{i}", "gain": 1.0} for i, p in enumerate(plan)]
        MX.build_master_mix(duration=dur, out_wav=str(out), bgm_style=bgm or "none", bgm_gain=0.12, events=evs,
                            voice_path=str(pdir / "voice.wav") if (pdir / "voice.wav").exists() else None, voice_offset=0.0)
    finally:
        os.environ["PATH"] = old


CHUNK, PROBE = 30, 15                      # đoạn dựng lại (khung) · khoảng cách khung soát ngoài đoạn sửa (0,5 s)


def _scene_sig(ev: Path) -> str:
    """nội dung thư mục cảnh (html, ảnh, dữ liệu) — không đổi gì thì khỏi dựng lại khung nào."""
    import hashlib
    h = hashlib.sha256()
    for f in sorted(x for x in ev.rglob("*") if x.is_file()):
        h.update(f.relative_to(ev).as_posix().encode()); h.update(f.read_bytes())
    return h.hexdigest()[:20]


def _dirty(fix, n: int) -> list[tuple[int, int]] | None:
    """doan_sua [[t0, t1], …] giây → khoảng khung; None = không khai / sai dạng → dựng cả."""
    try:
        out = [(max(0, int(float(a) * 30) - 1), min(n, int(float(b) * 30) + 2)) for a, b in fix or []]
        return out if out and all(a < b for a, b in out) else None
    except (TypeError, ValueError):
        return None


def _silent(pdir: Path, f: str, dur: float, out: Path, fix, line, cancel, log):
    """hình câm của một khung hình. Có bản trước + khai đoạn sửa (doan_sua) → chỉ dựng các đoạn đó; mỗi 0,5 s ngoài đoạn sửa chụp thử một
    khung so với bản trước, lệch là dựng lại cả video. Mỗi đoạn là một file mp4, đoạn không sửa giữ nguyên file (không nén lại)."""
    import uuid
    import numpy as np
    from PIL import Image
    from . import segcache as SC
    n = max(1, round(dur * 30))
    grid = [(a, min(a + CHUNK, n)) for a in range(0, n, CHUNK)]
    store = SC.Store(pdir / "render" / "doan" / f)
    meta_f, ev = store.dir / "ban_truoc.json", pdir / "ev"
    head = {"n": n, "app": SC.code_sig(ENGINE / "ccut" / "run.mjs", ENGINE / "ccut" / "ccut.js"), "grid": CHUNK}
    sig = _scene_sig(ev)
    try:
        old = json.loads(meta_f.read_text(encoding="utf-8"))
        keys = old["keys"]
        if {k: old.get(k) for k in head} != head or len(keys) != len(grid) or not all(store.has(k, b - a) for k, (a, b) in zip(keys, grid)):
            keys = None
    except (OSError, ValueError, KeyError):
        keys = None
    dirty = [] if keys and old.get("scene") == sig else _dirty(fix, n) if keys else None
    redo = [i for i, (a, b) in enumerate(grid) if dirty is None or any(x < b and y > a for x, y in dirty)]
    if len(redo) > len(grid) * 0.7:
        redo = list(range(len(grid)))
    part = len(redo) < len(grid)
    w = Path(store.dir) / "tam_soat"
    shutil.rmtree(w, ignore_errors=True)
    w.mkdir()

    def run(idx, probes):
        new = {i: (uuid.uuid4().hex[:20], store.dir / f"tam_{i}.mp4") for i in idx}
        (w / "viec.json").write_text(json.dumps({"chunks": [[*grid[i], str(p)] for i, (_, p) in new.items()], "probes": probes, "probeDir": str(w)}),
                                     encoding="utf-8")
        _node(["render", str(ev / "index.html"), str(w / "viec.json"), "-", ASPECT[f], "30"], on_line=line, cancel=cancel)
        return new

    def keep(new, base):
        for i, (k, p) in new.items():
            store.put(k, p, {"frames": grid[i][1] - grid[i][0]})
            base[i] = k
        return base
    try:
        if part:
            probes = [x for i, (a, b) in enumerate(grid) if i not in redo for x in range(a + PROBE // 2, b, PROBE)]
            log(f"Chỉ dựng lại đoạn có thay đổi: {sum(grid[i][1] - grid[i][0] for i in redo)}/{n} khung "
                f"({SC.spans([grid[i] for i in redo], 30) or 'không có'}), còn lại giữ nguyên bản cũ")
            probes = [] if old.get("scene") == sig else probes          # cảnh y nguyên: khỏi soát
            new = run(redo, probes) if redo or probes else {}
            for x in probes:
                img = np.asarray(Image.open(w / f"{x}.jpg").convert("RGB"))
                a = x // CHUNK * CHUNK
                if not SC.same_picture(img, store.frame(keys[x // CHUNK], x - a, img.shape[1], img.shape[0])):
                    log(f"Khung {x / 30:.1f}s nằm ngoài đoạn khai sửa mà đã đổi → dựng lại cả video")
                    part = False
                    break
            else:
                keys = keep(new, list(keys))
        if not part:
            keys = keep(run(list(range(len(grid))), []), [None] * len(grid))
        store.concat(keys, out)
        meta_f.write_text(json.dumps({**head, "scene": sig, "keys": keys}), encoding="utf-8")
        store.used(keys)
    finally:
        shutil.rmtree(w, ignore_errors=True)


def render(pdir: Path, log=print, progress=None, cancel=None) -> list[Path]:
    """dựng mọi khung hình đã chọn → <pdir>/explainer_9x16.mp4 / explainer_16x9.mp4 (giọng + tiếng hiệu ứng + nhạc nền nếu có)"""
    pdir = Path(pdir).resolve()
    c = check(pdir, log=log)
    if not c["ok"]:
        raise ValueError("cảnh chưa qua kiểm tra:\n" + "\n".join(c["errors"][:20]))
    rd = pdir / "render"; rd.mkdir(exist_ok=True)
    dur = max(c["dur"], c["voice"] or 0)
    mix = rd / "ev_mix.wav"
    pr = json.loads((pdir / "plan_ready.json").read_text(encoding="utf-8")) if (pdir / "plan_ready.json").exists() else {}
    _mix(pdir, dur, c["events"], pr.get("bgm"), mix)
    outs, fm = [], c["formats"]
    for k, f in enumerate(fm):
        silent = rd / f"ev_silent_{f}.mp4"

        def line(s, k=k):
            m = re.match(r"FRAME (\d+)/(\d+)", s)
            if m and progress:
                progress((k + int(m[1]) / int(m[2])) / len(fm))
        log(f"Đang dựng {ASPECT[f]} · {round(dur * 30)} khung…")
        _silent(pdir, f, dur, silent, pr.get("doan_sua"), line, cancel, log)
        out = pdir / f"explainer_{f}.mp4"
        subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-i", str(silent), "-i", str(mix), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                        "-t", f"{dur:.3f}", "-movflags", "+faststart", str(out)], check=True)
        outs.append(out)
        log(f"xong {out}")
    return outs


def main():
    a = sys.argv[1:]
    if len(a) < 2 or a[0] not in ("check", "render", "init", "style"):
        print(__doc__); sys.exit(2)
    if a[0] == "check":
        print(json.dumps(check(Path(a[1]), a[2] if len(a) > 2 else None), ensure_ascii=False, indent=1))
    elif a[0] == "init":
        print(init(Path(a[1]), force="--force" in a))
    elif a[0] == "style":                                  # thông tin mẫu đã chọn của dự án
        cfg = _settings(Path(a[1]).resolve())
        print(json.dumps({"style": style_info(cfg.get("style") or ""), "formats": cfg.get("formats")}, ensure_ascii=False, indent=1))
    else:
        print(*render(Path(a[1])), sep="\n")


if __name__ == "__main__":
    main()
