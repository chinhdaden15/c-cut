"""Style Cartoon (Hoạt hình 3D · Three.js): plan.json → (tự tải tài nguyên CC0, vẽ nhân vật, đo nhịp giọng) → ảnh tĩnh / khung hình
(WebGL trong Chrome headless — Node + Chrome của bộ HyperFrames đi kèm app, không cần cài thêm) → video 9:16 có giọng đọc
+ phụ đề 1–3 chữ (+ nhạc nền nếu có assets_web/m_iso.mp3). Bộ dựng: assets/b3d/ (scene.js, render.mjs, vendor/three).

  python -m thagent.b3d.build check  <dự-án>              soát plan.json (lỗi phải sửa + gợi ý)
  python -m thagent.b3d.build stills <dự-án> [t1,t2,…]    ảnh tĩnh (mặc định: giữa mỗi shot) → <dự-án>/b3d_stills.jpg
  python -m thagent.b3d.build render <dự-án>              dựng mọi khung rồi ghép → <dự-án>/b3d_9x16.mp4
"""
from __future__ import annotations

import concurrent.futures as cf
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from . import assets as AS
from .kinds import ANGLES, MOVES, POSES, SET_KINDS, SIZES, SKIES

from ..paths import ROOT                                        # bản cài: thư mục dữ liệu app (assets đã chép ra đây)

ENGINE = ROOT / "assets" / "b3d"
FONT_DIR = ROOT / "assets" / "fonts"
FONT = "Be Vietnam Pro"
ENGINE_HINT = ("Style Cartoon dựng 3D bằng Node + Chrome của bộ HyperFrames (đi kèm app) nhưng bộ này chưa cài xong — "
               "mở Cài đặt → HyperFrames → Cài đặt (hoặc chờ app tự cài xong) rồi thử lại.")


def engine() -> dict:
    """node, chrome-headless-shell, puppeteer-core (bộ HyperFrames) + mã dựng assets/b3d"""
    from ..hyper import runtime as RT
    node, chrome = RT.node_exe(), RT.managed_chrome()
    pp = RT.TOOL_DIR / "node_modules" / "puppeteer-core"
    if not (node and chrome and pp.exists() and (ENGINE / "render.mjs").exists()):
        raise RuntimeError(ENGINE_HINT)
    return {"node": node, "chrome": chrome, "puppeteer": str(pp)}


def has_engine() -> bool:
    try:
        engine(); return True
    except Exception:
        return False


def ffmpeg() -> str:
    for p in (shutil.which("ffmpeg"), "/Applications/C-Cut.app/Contents/Frameworks/bin/ffmpeg"):
        if p and Path(p).exists():
            return p
    from ..paths import RES                                   # bản cài: ffmpeg đi kèm app
    for p in (RES / "bin" / "ffmpeg", RES / "bin" / "ffmpeg.exe"):
        if p.exists():
            return str(p)
    raise RuntimeError("không thấy ffmpeg")


# ---------------- chuẩn bị: mặc định, nhịp giọng, nhân vật, tài nguyên ----------------
def _plan(pdir: Path) -> dict:
    return json.loads((pdir / "plan.json").read_text(encoding="utf-8"))


def _duration(pdir: Path) -> float:
    sj = pdir / "script.json"
    if sj.exists():
        return float(json.loads(sj.read_text(encoding="utf-8"))["duration_s"])
    import soundfile as sf
    return float(sf.info(str(pdir / "voice.wav")).duration)


def _amp(pdir: Path, fps: int, dur: float) -> list[float]:
    """biên độ giọng từng khung (0–1) → nhép miệng khi nhân vật 'talk'"""
    import numpy as np
    import soundfile as sf
    w, sr = sf.read(str(pdir / "voice.wav"))
    if w.ndim > 1:
        w = w.mean(1)
    hop = sr // fps; n = int(round(dur * fps))
    a = [float(np.sqrt(np.mean(w[i * hop:(i + 1) * hop] ** 2))) if i * hop < len(w) else 0.0 for i in range(n)]
    mx = float(np.percentile([x for x in a if x > 0] or [1], 95)) or 1.0
    return [round(min(1.0, x / mx), 3) for x in a]


NATURE_DEF = (("trees", ["island_tree_01", "jacaranda_tree"]), ("shrubs", ["shrub_01", "shrub_02", "shrub_04"]),
              ("rocks", ["boulder_01"]), ("flowers", ["flower_gazania"]))


def _needs(plan: dict) -> dict:
    tex, mdl, hdr = set(), set(), set()
    for s in plan.get("sets", []):
        k = SET_KINDS.get(s.get("kind"), {})
        for key, v in k.get("tex", {}).items():
            tex.add(s.get(key) or v)
        if s.get("kind") == "nature":
            for key, dflt in NATURE_DEF:
                mdl |= set(s.get(key, dflt))
        else:
            mdl |= set(k.get("models", []))
        hdr.add(SKIES.get(s.get("time", k.get("time", "day")), SKIES["day"]).get("hdri"))
    for p in plan.get("props", []):
        if p.get("model"):
            mdl.add(p["model"])
        if p.get("tex"):
            tex.add(p["tex"])
    for sh in plan.get("shots", []):
        if sh.get("sky"):
            hdr.add(SKIES.get(sh["sky"], SKIES["day"]).get("hdri"))
    hdr.add(SKIES["indoor"]["hdri"])
    return {"tex": sorted(t for t in tex if t), "model": sorted(mdl), "hdri": sorted(h for h in hdr if h)}


def fetch_assets(plan: dict, log=print) -> list[str]:
    """tải (một lần, dùng lại mãi) mọi vân / mô hình / bầu trời plan cần — song song; trả danh sách lỗi"""
    nd = _needs(plan); jobs = []
    for t in nd["tex"]:
        if not (AS.ROOT / "tex" / t / "diff.jpg").exists():
            jobs.append(("tex", t))
    for m in nd["model"]:
        d = AS.ROOT / "model" / m
        if not (d.is_dir() and any(f.suffix == ".gltf" for f in d.iterdir())):
            jobs.append(("model", m))
    for h in nd["hdri"]:
        if not (AS.ROOT / "hdri" / f"{h}.hdr").exists():
            jobs.append(("hdri", h))
    if not jobs:
        return []
    log(f"Tải {len(jobs)} tài nguyên 3D (Poly Haven, CC0)…")
    errs = []

    def one(j):
        try:
            {"tex": AS.tex, "model": AS.model, "hdri": AS.hdri}[j[0]](j[1])
        except Exception as e:                                # mã sai / mạng lỗi → báo, cảnh vẫn dựng (thiếu thì màu trơn)
            errs.append(f"{j[0]} {j[1]}: {type(e).__name__} {str(e)[:80]}")
    with cf.ThreadPoolExecutor(6) as ex:
        list(ex.map(one, jobs))
    for e in errs:
        log(f"Không tải được {e}")
    return errs


def _have(parts: Path) -> dict:
    """tài nguyên đang có trên máy (bộ dựng chỉ nạp cái có — thiếu thì thay màu trơn, không dừng cả phim)"""
    root = Path(AS.ROOT); tex, maps, model = [], {}, {}
    for d in sorted((root / "tex").glob("*")) if (root / "tex").exists() else []:
        if (d / "diff.jpg").exists():
            tex.append(d.name); maps[d.name] = [m for m in ("diff", "rough", "nor") if (d / f"{m}.jpg").exists()]
    for d in sorted((root / "model").glob("*")) if (root / "model").exists() else []:
        g = sorted(d.glob("*.gltf"))
        if g:
            model[d.name] = str(g[0])
    hdri = sorted(p.stem for p in (root / "hdri").glob("*.hdr")) if (root / "hdri").exists() else []
    return {"tex": tex, "texmaps": maps, "model": model, "hdri": hdri, "parts": sorted(p.stem for p in parts.glob("*.png"))}


def prepare(pdir: Path, log=print) -> Path:
    """plan.json → plan.full.json (đủ mặc định + nhịp giọng) + vẽ nhân vật nếu đổi + tải tài nguyên"""
    pdir = Path(pdir).resolve(); plan = _plan(pdir)
    plan.setdefault("fps", 24)
    plan["dur"] = float(plan.get("dur") or _duration(pdir))
    plan["out_dir"] = str(pdir / "render"); plan["parts_dir"] = str(pdir / "parts"); plan["assets"] = str(AS.ROOT)
    if not plan.get("amp") and (pdir / "voice.wav").exists():
        plan["amp"] = _amp(pdir, plan["fps"], plan["dur"])
    key = hashlib.md5(json.dumps([plan.get("outfits", {}), plan.get("signs", [])], sort_keys=True).encode()).hexdigest()
    pj = pdir / "parts" / "parts.json"
    if not pj.exists() or json.loads(pj.read_text(encoding="utf-8")).get("key") != key:
        from .chars import build_parts
        man = build_parts(pdir / "parts", plan.get("outfits", {}), plan.get("signs", []))
        man["key"] = key; pj.write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
    fetch_assets(plan, log)
    plan["_kinds"] = {"SET_KINDS": SET_KINDS, "SKIES": SKIES, "SIZES": SIZES, "ANGLES": ANGLES}
    plan["_have"] = _have(pdir / "parts")
    full = pdir / "plan.full.json"
    full.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
    return full


# ---------------- soát kế hoạch ----------------
def check(pdir: Path) -> dict:
    """lỗi (phải sửa trước khi dựng) + gợi ý (nên sửa)"""
    from .chars import BROWS, EYES, HAIRS, HATS, ICONS, MOUTHS, TORSOS
    pdir = Path(pdir).resolve(); err, warn = [], []
    try:
        plan = _plan(pdir)
    except Exception as e:
        return {"ok": False, "errors": [f"plan.json không đọc được: {e}"], "warnings": []}
    dur = float(plan.get("dur") or _duration(pdir))
    outfits = plan.get("outfits", {}); signs = {s.get("id") for s in plan.get("signs", [])}
    for k, o in outfits.items():
        if o.get("kind", "shirt") not in TORSOS:
            err.append(f"outfits.{k}.kind “{o.get('kind')}” — chọn: {', '.join(TORSOS)}")
        if o.get("hat", "none") not in HATS:
            err.append(f"outfits.{k}.hat “{o.get('hat')}” — chọn: {', '.join(HATS)}")
        if o.get("hair", "none") not in HAIRS:
            err.append(f"outfits.{k}.hair “{o.get('hair')}” — chọn: {', '.join(HAIRS)}")
    ids = set()
    for s in plan.get("sets", []):
        if s.get("kind") not in SET_KINDS:
            err.append(f"set {s.get('id')}: kind “{s.get('kind')}” — chọn: {', '.join(k for k in SET_KINDS if k != 'outdoor')}")
        if len(s.get("at", [])) != 3:
            err.append(f"set {s.get('id')}: thiếu at [x,y,z]")
        if s.get("id") in ids:
            err.append(f"set id trùng: {s.get('id')}")
        ids.add(s.get("id"))
    if not plan.get("sets"):
        err.append("chưa có bối cảnh (sets)")
    actors = {}
    for a in plan.get("actors", []):
        actors[a["id"]] = a
        if a.get("outfit") not in outfits:
            err.append(f"actor {a['id']}: outfit “{a.get('outfit')}” chưa khai trong outfits")
        if not a.get("keys") or "at" not in sorted(a["keys"], key=lambda k: k["t"])[0]:
            err.append(f"actor {a['id']}: khoá đầu tiên phải có at [x,y,z]")
        for k in a.get("keys", []):
            if not 0 <= k.get("t", -1) <= dur + .01:
                err.append(f"actor {a['id']}: khoá t={k.get('t')} ngoài 0–{dur:.2f}s")
            for f, allowed in (("eyes", EYES), ("brows", BROWS), ("mouth", MOUTHS), ("pose", POSES)):
                if f in k and k[f] not in allowed:
                    err.append(f"actor {a['id']} t={k['t']}: {f} “{k[f]}” — chọn: {', '.join(allowed)}")
    for p in plan.get("props", []):
        if p.get("icon") and p["icon"] not in ICONS:
            err.append(f"prop icon “{p['icon']}” — chọn: {', '.join(ICONS)}")
        if p.get("sign") and p["sign"] not in signs:
            err.append(f"prop sign “{p['sign']}” chưa khai trong signs")
        if p.get("attach") and p["attach"].get("actor") not in actors:
            err.append(f"prop gắn vào actor “{p['attach'].get('actor')}” không có")
        if not p.get("attach") and not p.get("at"):
            err.append(f"prop {p.get('model') or p.get('icon') or p.get('sign') or p.get('box')}: thiếu at hoặc attach")
    for e in plan.get("emotes", []):
        if e.get("actor") not in actors:
            err.append(f"emote: actor “{e.get('actor')}” không có")
        if e.get("icon") not in ICONS:
            err.append(f"emote icon “{e.get('icon')}” — chọn: {', '.join(ICONS)}")
    shots = sorted(plan.get("shots", []), key=lambda s: s.get("t0", 0))
    if not shots:
        err.append("chưa có shot")
    else:
        if shots[0]["t0"] > .05:
            err.append(f"shot đầu phải bắt đầu ở 0 (đang {shots[0]['t0']})")
        if shots[-1]["t1"] < dur - .1:
            err.append(f"shot cuối phải kết thúc ở {dur:.2f}s (đang {shots[-1]['t1']})")
        for a, b in zip(shots, shots[1:]):
            if abs(a["t1"] - b["t0"]) > .05:
                err.append(f"shot hở / chồng: {a['t1']} → {b['t0']}")
        sizes, moves = set(), set()
        for s in shots:
            fr = s.get("frame")
            if fr:
                if fr.get("size", "medium") not in SIZES:
                    err.append(f"shot {s['t0']}: size “{fr.get('size')}” — chọn: {', '.join(SIZES)}")
                if fr.get("angle", "front") not in ANGLES:
                    err.append(f"shot {s['t0']}: angle “{fr.get('angle')}” — chọn: {', '.join(ANGLES)}")
                if fr.get("move", "static") not in MOVES:
                    err.append(f"shot {s['t0']}: move “{fr.get('move')}” — chọn: {', '.join(MOVES)}")
                for x in (fr.get("actors") or ([fr["actor"]] if fr.get("actor") else [])):
                    if x not in actors:
                        err.append(f"shot {s['t0']}: actor “{x}” không có")
                if not (fr.get("actor") or fr.get("actors") or fr.get("at")):
                    err.append(f"shot {s['t0']}: frame cần actor / actors / at")
                sizes.add(fr.get("size", "medium")); moves.add(fr.get("move", "static"))
            elif not (s.get("cam") and s.get("look")):
                err.append(f"shot {s['t0']}: cần frame hoặc cam + look")
            if s.get("sky") and s["sky"] not in SKIES:
                err.append(f"shot {s['t0']}: sky “{s['sky']}” — chọn: {', '.join(SKIES)}")
            if s["t1"] - s["t0"] > 7:
                warn.append(f"shot {s['t0']}–{s['t1']} dài {s['t1'] - s['t0']:.1f}s: style này cắt theo câu (2–5s) — tách thành 2 shot khác cỡ")
        if len(shots) > 3 and len(sizes) < 3:
            warn.append(f"chỉ dùng {len(sizes)} cỡ cảnh ({', '.join(sizes)}) — xen close / medium / full / wide cho có nhịp")
        if len(shots) > 3 and len(moves) < 3:
            warn.append(f"chỉ dùng {len(moves)} kiểu máy ({', '.join(moves)}) — xen push / orbit / truck / crane")
        tj = pdir / "transcript.json"
        if tj.exists():                                     # cắt shot nên rơi vào đầu một chữ (đầu câu / sau dấu phẩy là đẹp nhất)
            ws = [w["start"] for w in json.loads(tj.read_text(encoding="utf-8"))["words"]]
            for s in shots[1:]:
                if ws and min(abs(s["t0"] - x) for x in ws) > .3:
                    warn.append(f"cắt shot ở {s['t0']}s rơi giữa chữ — dời về đầu chữ gần nhất")
    try:                                                     # mã mô hình / vân phải có trên Poly Haven
        nd = _needs(plan)
        missing_m = [m for m in nd["model"] if not (AS.ROOT / "model" / m).is_dir()]
        missing_t = [t for t in nd["tex"] if not (AS.ROOT / "tex" / t).is_dir()]
        if missing_m or missing_t:
            idx = {t: set(json.loads(AS._get(f"{AS.API}/assets?t={t}"))) for t in ("models", "textures")}
            for m in missing_m:
                if m not in idx["models"]:
                    err.append(f"mô hình “{m}” không có trên Poly Haven — tìm mã đúng: .venv/bin/python -m thagent.b3d.assets search <từ tiếng Anh>")
            for t in missing_t:
                if t not in idx["textures"]:
                    err.append(f"vân “{t}” không có trên Poly Haven")
    except Exception as e:
        warn.append(f"chưa soát được mã Poly Haven (mạng?): {type(e).__name__}")
    return {"ok": not err, "errors": err, "warnings": warn, "duration": dur}


# ---------------- chạy bộ dựng (Three.js trong Chrome headless) ----------------
def _angle_file() -> Path:
    from ..hyper import runtime as RT
    return Path(RT.TOOL_DIR) / "b3d_angle.txt"


def _angle() -> str:
    """cách dựng WebGL đã chốt cho máy này: "gpu" (Metal / D3D11) hoặc "swiftshader" (phần mềm); "" = chưa thử"""
    try:
        return _angle_file().read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def _set_angle(v: str):
    try:
        _angle_file().parent.mkdir(parents=True, exist_ok=True); _angle_file().write_text(v, encoding="utf-8")
    except OSError:
        pass


def _black(p: Path) -> bool:
    from PIL import Image, ImageStat
    try:
        return max(ImageStat.Stat(Image.open(p).convert("L")).extrema[0]) < 8
    except Exception:
        return True


def _run_engine(pdir: Path, *args, log=print, progress=None, nf: int = 0):
    e = engine()
    from ..hyper import runtime as RT
    env = dict(RT.env(), CCUT_CHROME=e["chrome"], CCUT_PUPPETEER=e["puppeteer"])
    if _angle() == "swiftshader":
        env["CCUT_ANGLE"] = "swiftshader"
    cmd = [e["node"], str(ENGINE / "render.mjs"), str(pdir / "plan.full.json"), *args]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", env=env,
                         **({"creationflags": 0x08000000} if os.name == "nt" else {}))
    tail, last = [], -1
    for ln in p.stdout:
        tail = (tail + [ln])[-40:]
        if ln.startswith(("STILL", "DONE", "BUDGET", "WARN", "SIGNFIT", "INFO")) or "Error:" in ln:
            log(ln.rstrip())
        m = re.match(r"Fra:(\d+)", ln)
        if m and int(m.group(1)) != last:
            last = int(m.group(1))
            if progress and nf:
                progress(last / nf)
    if p.wait():
        raise RuntimeError("Bộ dựng 3D lỗi:\n" + "".join(tail))


# ---------------- phụ đề ----------------
def _chunks(words: list[dict], n=3) -> list[tuple[float, float, str]]:
    """gom 1–3 từ một lần hiện; ngắt ở dấu câu"""
    out, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= n or re.search(r"[.,!?…:;]$", w["text"]):
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    res = []
    for i, c in enumerate(out):
        t0 = c[0]["start"]; t1 = out[i + 1][0]["start"] if i + 1 < len(out) else c[-1]["end"] + .4
        t1 = min(t1, c[-1]["end"] + .5)
        res.append((t0, t1, " ".join(re.sub(r"[.,;:]$", "", w["text"]) for w in c)))
    return res


def _ts(t: float) -> str:
    h, r = divmod(max(0, t), 3600); m, s = divmod(r, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def captions_ass(words: list[dict], out: Path, y: int = 1380):
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{FONT},128,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,11,5,5,60,60,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = [f"Dialogue: 0,{_ts(a)},{_ts(b)},Cap,,0,0,0,,{{\\pos(540,{y})\\fscx88\\fscy88\\t(0,90,\\fscx100\\fscy100)}}{txt}" for a, b, txt in _chunks(words)]
    out.write_text(head + "\n".join(ev) + "\n", encoding="utf-8")


# ---------------- lệnh ----------------
def default_times(pdir: Path) -> list[float]:
    return [round((s["t0"] + s["t1"]) / 2, 2) for s in sorted(_plan(pdir)["shots"], key=lambda s: s["t0"])]


def stills(pdir: Path, times: str | None = None, log=print) -> Path:
    from PIL import Image, ImageDraw
    pdir = Path(pdir).resolve(); prepare(pdir, log)
    ts = [float(x) for x in times.split(",")] if times else default_times(pdir)
    _run_engine(pdir, "--stills", ",".join(f"{t:.2f}" for t in ts), log=log)
    ims = [pdir / "render" / f"still_{t:06.2f}.jpg" for t in ts]
    # Một số máy (Mac ảo / GPU yếu / driver lỗi) dựng WebGL bằng GPU ra khung ĐEN mà không báo lỗi →
    # thử lại bằng bộ dựng phần mềm SwiftShader (chậm hơn nhưng đúng) và nhớ cho máy này.
    if _angle() != "swiftshader" and ims and all(_black(p) for p in ims):
        log("WARN GPU dựng ra khung đen — chuyển sang dựng phần mềm (SwiftShader) cho máy này")
        _set_angle("swiftshader")
        _run_engine(pdir, "--stills", ",".join(f"{t:.2f}" for t in ts), log=log)
    elif not _angle():
        _set_angle("gpu")
    cols = min(6, len(ims)); rows = (len(ims) + cols - 1) // cols; tw, th = 300, 533
    sheet = Image.new("RGB", (cols * tw, rows * th), (0, 0, 0)); d = ImageDraw.Draw(sheet)
    for i, (p, t) in enumerate(zip(ims, ts)):
        x, y = (i % cols) * tw, (i // cols) * th
        sheet.paste(Image.open(p).convert("RGB").resize((tw, th)), (x, y))
        cy0, cy1 = y + int(th * .68), y + int(th * .76)          # vùng phụ đề: bảng chữ / mặt nhân vật không được nằm ở đây
        for xx in range(x + 2, x + tw - 2, 10):
            d.line([xx, cy0, xx + 5, cy0], fill=(255, 60, 60)); d.line([xx, cy1, xx + 5, cy1], fill=(255, 60, 60))
        d.rectangle([x, y, x + 92, y + 26], fill=(0, 0, 0)); d.text((x + 6, y + 6), f"#{i + 1} {t:.1f}s", fill=(255, 255, 255))
    out = pdir / "b3d_stills.jpg"; sheet.save(out, quality=88)
    return out


def render(pdir: Path, log=print, progress=None) -> Path:
    pdir = Path(pdir).resolve()
    c = check(pdir)
    if not c["ok"]:
        raise ValueError("plan.json còn lỗi:\n- " + "\n- ".join(c["errors"]))
    full = prepare(pdir, log); plan = json.loads(full.read_text(encoding="utf-8"))
    rd = Path(plan["out_dir"]); rd.mkdir(parents=True, exist_ok=True)
    for f in [*rd.glob("f_*.jpg"), rd / "video.h264"]:
        f.unlink(missing_ok=True)
    if not _angle():                                   # máy chưa thử GPU → dựng 1 ảnh tĩnh để chốt cách dựng (tránh cả video đen)
        stills(pdir, times=f"{min(plan['dur'] / 2, 1.0):.2f}", log=log)
    nf = int(round(plan["dur"] * plan["fps"]))
    _run_engine(pdir, log=log, progress=(lambda u: progress(.95 * u)) if progress else None, nf=nf)
    words = json.loads((pdir / "transcript.json").read_text(encoding="utf-8"))["words"]
    ass = pdir / "b3d_captions.ass"; captions_ass(words, ass)
    out = pdir / "b3d_9x16.mp4"
    w, h = plan.get("w", 1080), plan.get("h", 1920)
    esc = lambda p: str(p).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
    vf = f"scale={w}:{h}:flags=lanczos,subtitles=filename='{esc(ass)}':fontsdir='{esc(FONT_DIR)}'"   # khung dựng nhỏ → phóng về cỡ thật, phụ đề vẽ sau cho nét
    music = pdir / "assets_web" / "m_iso.mp3"
    h264 = rd / "video.h264"                                  # bộ dựng nén sẵn H.264 (WebCodecs) — máy không hỗ trợ thì ra JPEG từng khung
    src = ["-r", str(plan["fps"]), "-i", str(h264)] if h264.exists() else ["-framerate", str(plan["fps"]), "-start_number", "0", "-i", str(rd / "f_%04d.jpg")]
    cmd = [ffmpeg(), "-y", "-loglevel", "error", *src,
           "-i", str(pdir / "voice.wav")]
    if music.exists():
        cmd += ["-i", str(music), "-filter_complex", f"[0:v]{vf}[v];[2:a]volume=0.16[m];[1:a][m]amix=inputs=2:duration=first:normalize=0[a]",
                "-map", "[v]", "-map", "[a]"]
    else:
        cmd += ["-vf", vf]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium", "-c:a", "aac", "-b:a", "192k", "-shortest", str(out)]
    subprocess.run(cmd, check=True)
    if progress:
        progress(1.0)
    log(f"xong {out}")
    return out


def main():
    a = sys.argv[1:]
    if len(a) < 2:
        print(__doc__); return
    cmd, pdir = a[0], Path(a[1]).expanduser()
    if cmd == "check":
        r = check(pdir); print(json.dumps(r, ensure_ascii=False, indent=1)); sys.exit(0 if r["ok"] else 1)
    elif cmd == "stills":
        print(stills(pdir, a[2] if len(a) > 2 else None))
    elif cmd == "render":
        print(render(pdir))
    elif cmd == "prepare":
        print(prepare(pdir))


if __name__ == "__main__":
    main()
