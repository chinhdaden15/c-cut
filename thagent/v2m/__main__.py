"""Lệnh Voice to Motion.

  python -m thagent.v2m musicsearch "<thể loại>"            nhạc nền Mixkit (tech, upbeat, corporate…) → mã
  python -m thagent.v2m music <dự-án> mixkit:<mã>          tải nhạc → assets_web/m_<mã>.mp3, dùng K.music(...)
  python -m thagent.v2m brollsearch <dự-án> "<từ khoá EN>"   tìm b-roll Mixkit (miễn phí) → ảnh ghép có mã clip
  python -m thagent.v2m broll  <dự-án> <url|mixkit:mã> v_ten.mp4 [nguồn]  tải video b-roll (Mixkit, Pexels, Pinterest, link .mp4)
  python -m thagent.v2m geocode "<địa điểm>"                  toạ độ thật (Photon / OSM)
  python -m thagent.v2m osrm <dự-án> <lon,lat> <lon,lat> <tên>  tuyến đường thật + km + phút (OSRM) → assets_web/route_<tên>.geojson
  python -m thagent.v2m area <dự-án> "<tên vùng>"|"lon,lat;…" <tên>   ranh giới vùng/khu dự án thật (OSM) → s.area(...)
  python -m thagent.v2m streetmap <dự-án> <lon0,lat0,lon1,lat1> [dark|light] [tên]   nền bản đồ ĐƯỜNG PHỐ thật → K.street_map(...)
  python -m thagent.v2m mapclip <dự-án> "<điểm đi>" "<điểm đến>" [giây] [9x16|16x9] [dark|light] [tên]
                                                                 clip bản đồ dựng sẵn → assets_web/v_map_<tên>.mp4 (TH / Review chèn như b-roll)
  python -m thagent.v2m icons  <từ khóa…>                    tra tên icon trong kho của app (tiếng Anh/Việt)
  python -m thagent.v2m init   <voice|video> <thư-mục-dự-án>   kiểm tra file, chép voice, chép lời → transcript.json
  python -m thagent.v2m clean  <dự-án> [--no-denoise]           cắt vấp/lắp bắp/từ đệm/khoảng lặng (như Talking Head) → voice_clean.wav
  python -m thagent.v2m restore <dự-án>                          bỏ cắt, dùng voice gốc
  python -m thagent.v2m speed  <dự-án> 1.1                       tốc độ xuất 0.8–1.5 (giọng giữ cao độ)
  python -m thagent.v2m words  <dự-án> [t0 t1]                   transcript kèm giây
  python -m thagent.v2m check  <dự-án>                            kiểm tra timeline.json trước khi dựng
  python -m thagent.v2m stills <dự-án> t1 t2 …                    ảnh tĩnh tại các giây → stills.jpg (không dựng video)
  python -m thagent.v2m render <dự-án> [9x16|16x9|both]           mặc định: cả dọc lẫn ngang (song song) nếu có đủ timeline_9x16/16x9
                                                                   → versions/vNNN/video_<fmt>.mp4 + <id>_<fmt>.mp4
  python -m thagent.v2m revise <dự-án> '<json>'                   sửa nhanh rồi dựng phiên bản mới:
        {"op":"text_scale","t0":15,"t1":20,"k":1.15}   chữ hiện trong khoảng giây ×k
        {"op":"sfx_gain","t0":0,"t1":999,"db":-4}       tăng/giảm SFX trong khoảng
"""
from __future__ import annotations

import json
import re
import os
import math
import shutil
import subprocess
import sys
import time
from pathlib import Path

import cv2
import numpy as np

from . import audio as A, draw as D, qa as Q, render as R

AUDIO_EXT = {".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg"}
SAFE = {"x0": 80, "x1": 1000, "y0": 160, "y1": 1560}   # vùng ưu tiên cho nội dung quan trọng (dọc 1080×1920)


def _dur(path) -> float:
    return float(A.probe(str(path))["format"]["duration"])


def init(src, pdir, progress=print):
    src, pdir = Path(src).expanduser(), Path(pdir).expanduser()
    info = A.probe(str(src))
    auds = [s for s in info.get("streams", []) if s["codec_type"] == "audio"]
    if not auds:
        raise SystemExit(f"LỖI: {src.name} không có tiếng")
    pdir.mkdir(parents=True, exist_ok=True)
    if src.suffix.lower() in AUDIO_EXT:
        voice = pdir / f"voice{src.suffix.lower()}"
        shutil.copy2(src, voice)                       # giữ nguyên bản gốc
    else:                                              # video: chỉ lấy tiếng, không nén lại
        voice = pdir / "voice.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vn", "-c:a", "pcm_s16le", str(voice)], check=True)
    dur = _dur(voice)
    wav16 = pdir / "work_asr.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(voice), "-ac", "1", "-ar", "16000", str(wav16)], check=True)
    from ..transcribe import transcribe
    words, sents = transcribe(str(wav16), progress=progress)
    from ..transcribe import LAST
    from .. import fonts as FT
    FT.set_language(pdir, LAST["language"])
    wav16.unlink(missing_ok=True)
    tr = {"voice": voice.name, "duration_s": round(dur, 3), "channels": auds[0].get("channels"),
          "codec": auds[0].get("codec_name"), "sample_rate": auds[0].get("sample_rate"),
          "words": [{"i": i, "text": w.text, "start": w.source_start, "end": w.source_end, "conf": w.confidence}
                    for i, w in enumerate(words)],
          "sentences": [{"text": s.text, "start": s.source_start, "end": s.source_end} for s in sents]}
    (pdir / "transcript.json").write_text(json.dumps(tr, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"project": str(pdir), "voice": voice.name, "duration_s": round(dur, 3), "words": len(words),
                      "codec": tr["codec"], "channels": tr["channels"]}, ensure_ascii=False))


def words(pdir, t0=0, t1=1e9):
    tr = json.loads((Path(pdir) / "transcript.json").read_text(encoding="utf-8"))
    print(" ".join(f"{w['text']}@{w['start']:.2f}" for w in tr["words"] if float(t0) <= w["start"] <= float(t1)))


FMT = {"value": None}     # định dạng đang xử lý (render/check/stills theo --fmt)


def _tl_path(pdir: Path, fmt: str | None = None) -> Path:
    fmt = fmt or FMT["value"]
    if fmt:
        q = pdir / f"timeline_{fmt}.json"
        if q.exists():
            return q
        base = pdir / "timeline.json"
        if base.exists():
            d = json.loads(base.read_text(encoding="utf-8"))
            cv = d.get("canvas", {})
            from .layout import fmt_of
            if fmt_of(int(cv.get("width", 1080)), int(cv.get("height", 1920))) == fmt:
                return base
        raise SystemExit(f"LỖI: chưa có timeline_{fmt}.json — bố cục {fmt} phải được thiết kế riêng, không suy ra từ bản kia")
    return pdir / "timeline.json"


def _timeline(pdir: Path) -> R.Timeline:
    return R.load(_tl_path(pdir))


def _logo_rules(pdir: Path, tl) -> list[tuple[str, str]]:
    """nhắc tên app / ứng dụng / thương hiệu (C-Cut, TikTok, YouTube, Zalo… + chủ thể kind brand / product trong entities.json)
    → cảnh lúc đó phải có LOGO chính thức (assets_web/logo_*.png, brand_*) hoặc ảnh chụp giao diện thật (web_*, webshot)."""
    from .. import brandkit as BK
    tf = pdir / "transcript.json"
    if not tf.exists():
        return []
    words = json.loads(tf.read_text(encoding="utf-8")).get("words") or []
    names = {BK._norm_name(k): k for k in list(BK.KNOWN) + ["C-Cut"]}
    try:
        for e in json.loads((pdir / "entities.json").read_text(encoding="utf-8")):
            if e.get("kind") in ("brand", "product", "app") and not e.get("not_entity"):
                for n in [e.get("name", ""), *(e.get("aka") or [])]:
                    if n:
                        names[BK._norm_name(n)] = e["name"]
    except Exception:
        pass
    vis = [o for o in tl.objs.values() if o.get("_vis") and o["type"] in ("image", "video", "hf")]
    def has_logo(t):
        for o in vis:
            a, b = o["_vis"]
            s = str(o.get("src", "")) + " " + json.dumps(o.get("params") or {}, ensure_ascii=False)[:2000]
            if a - 0.6 <= t <= b + 0.3 and re.search(r"logo_|brand_|/web_|webshot|tu_lieu/", s):
                return True
        return False
    out, seen = [], set()
    toks = [(BK._norm_name(w.get("text", "")), float(w.get("start", 0))) for w in words]
    for i, (w, t) in enumerate(toks):
        for span in (w, w + (toks[i + 1][0] if i + 1 < len(toks) else "")):       # “C-Cut”, “Cap Cut”, “You Tube”
            nm = names.get(span)
            if nm and nm not in seen and not has_logo(t):
                seen.add(nm)
                out.append(("error", f"{t:.1f}s nói “{nm}” mà hình không có LOGO chính thức — python -m thagent.tools logo {pdir} \"{nm}\" "
                                     "→ s.logo(\"assets_web/logo_….png\", t, \"{nm}\") (hoặc ảnh chụp giao diện thật); không dùng icon chung"))
    return out


def validate(pdir: Path) -> list[tuple[str, str]]:
    """lỗi chặn dựng (error) + cảnh báo (warn)."""
    from .. import fonts as _FT
    _FT.use_project(pdir)
    out = []
    try:
        tl = _timeline(pdir)
    except Exception as e:
        return [("error", f"timeline.json không hợp lệ: {e}")]
    d = tl.d
    from .. import contentstyle as CS
    out += CS.check(pdir)
    vf = pdir / d.get("audio", {}).get("path", "")
    if not vf.is_file():
        out.append(("error", f"không có file voice {vf.name}"))
    else:
        vd = _dur(vf)
        if abs(vd - tl.duration) > 0.6:
            out.append(("warn", f"audio.duration_s {tl.duration:.2f}s khác độ dài voice thật {vd:.2f}s"))
    prev = 0.0
    for sc in tl.scenes:
        if sc["end_s"] <= sc["start_s"]:
            out.append(("error", f"{sc['id']}: end_s ≤ start_s"))
        if sc["start_s"] > prev + 0.05:
            out.append(("error", f"hở khoảng {prev:.2f}→{sc['start_s']:.2f}s không có cảnh"))
        prev = max(prev, sc["end_s"])
        if sc["end_s"] > tl.duration + 0.05:
            out.append(("error", f"{sc['id']}: vượt thời lượng voice"))
        for e in sc.get("audio_events", []):
            role = e.get("role") or (e.get("sfx", "")[5:] if str(e.get("sfx", "")).startswith("role:") else None)
            if role:
                from .sfxkit import roles
                if role not in roles():
                    out.append(("error", f"{sc['id']}: vai trò SFX “{role}” không có trong kho (có: {', '.join(roles())})"))
                continue
            try:
                A.sfx_path(e["sfx"])
            except FileNotFoundError as ex:
                out.append(("error", f"{sc['id']}: {ex}"))
    if prev < tl.duration - 0.05:
        out.append(("error", f"cảnh cuối dừng ở {prev:.2f}s, voice dài {tl.duration:.2f}s"))
    # Text to Video: phụ đề do Claude chia (captions.json) — đúng chữ, đúng thứ tự, ≤ 2 dòng × 30 ký tự, không cụm 1 từ
    try:
        tr0 = json.loads((pdir / "transcript.json").read_text(encoding="utf-8"))
    except Exception:
        tr0 = {}
    if tr0.get("source") == "t2v":
        # hình thật (video / ảnh minh hoạ phủ khung hoặc khung lớn) ≥ 40% thời lượng — tránh cả video chỉ nền màu + icon
        iv = sorted((float(o["_vis"][0]), float(o["_vis"][1])) for o in tl.objs.values()
                    if o["type"] in ("video", "image", "basemap") and o.get("_vis") and "assets_web/" in str(o.get("src", "")))
        cov, cur = 0.0, None
        for a, b in iv:
            if cur and a <= cur[1]:
                cur = (cur[0], max(cur[1], b))
            else:
                cov += (cur[1] - cur[0]) if cur else 0
                cur = (a, b)
        cov += (cur[1] - cur[0]) if cur else 0
        if cov < 0.4 * tl.duration:
            out.append(("error", f"video/ảnh minh hoạ thật chỉ {cov:.0f}s / {tl.duration:.0f}s (< 40%) — thêm b-roll đúng ý từng câu "
                                 "(s.photo_bg video phủ khung + chữ/thẻ đè lên), kể cả video giới thiệu app/dịch vụ: người dùng, màn hình, thiết bị…"))
        out += _logo_rules(pdir, tl)
        from .kit import Kit
        _K = Kit(pdir, "9x16")
        cap = _K.claude_captions()
        if cap is None:
            out.append(("error", f"captions.json sai: {getattr(_K, 'cap_err', '') or 'không khớp transcript'} — mỗi cụm là chữ ĐÚNG và ĐỦ theo "
                                 "thứ tự của transcript.json (≤ 2 dòng × 28 ký tự, xuống dòng bằng \\n)"))
        else:
            for a, b, t in cap:
                ls = t.split("\n")
                if len(ls) > 2 or any(len(x) > 30 and len(x.split()) > 1 for x in ls):   # 1 từ quá dài (mã, tên) đứng riêng 1 dòng vẫn được
                    out.append(("error", f"phụ đề “{t[:40]}…” quá dài (≤ 2 dòng × 28 ký tự) — chia lại cụm"))
                elif len(t.split()) <= 1 and b - a < 1.0:
                    out.append(("warn", f"cụm phụ đề “{t}” chỉ 1 từ — gộp vào cụm bên cạnh"))
    # nói tên dự án/địa danh/thương hiệu trong cảnh có ảnh → ảnh THẬT của đúng chủ thể (real=True) — thagent/entities.py
    try:
        from .. import entities as E
        tr = json.loads((pdir / "transcript.json").read_text(encoding="utf-8"))
        ws = [(w["text"], float(w["start"])) for w in tr.get("words", [])]
        scs = [{"id": sc["id"], "t0": sc["start_s"], "t1": sc["end_s"],
                "images": [{"file": Path(str(o["src"])).name, "label": o.get("label", ""), "real": o.get("label") == "Hình ảnh thực tế"}
                           for o in tl.objs.values() if o["type"] in ("image", "video") and o.get("_scene") == sc["id"] and "assets_web/" in str(o.get("src", ""))]
                          + [{"file": Path(f).name, "label": "", "real": True} for o in tl.objs.values()           # m_portrait: chân dung thật
                             if o["type"] == "hf" and o.get("_scene") == sc["id"] for f in o.get("_photos") or [] if "assets_web" in str(f)],
                "text": " · ".join(str(o.get("text", "")) for o in tl.objs.values() if o["type"] in ("text", "cum") and o.get("_scene") == sc["id"]
                                 and o.get("role") != "caption")}       # phụ đề = lời nói (đã kiểm qua mốc từ), không phải chữ trên hình
               for sc in tl.scenes]
        out += E.check(pdir, ws, scs, lambda im: im["real"])
    except FileNotFoundError:
        pass
    for o in tl.objs.values():
        if o["type"] == "image":
            if not Path(tl.path(o["src"])).is_file():
                out.append(("error", f"{o['id']}: không có ảnh {o['src']}"))
            if not o.get("source") and not o.get("label_only_concept"):
                out.append(("warn", f"{o['id']}: ảnh chưa ghi nguồn"))
        if o["type"] == "icon" and not D.icon_exists(o["name"]):
            from .icons import suggest
            sg = suggest(o["name"])
            out.append(("error", f"{o['id']}: icon “{o['name']}” không có trong kho"
                        + (f" — dùng: {', '.join(sg)}" if sg else "") + " (tra: python -m thagent.v2m icons <từ khóa>)"))
        if o["type"] in ("line",):
            for ref in ([o.get("from"), o.get("to")] + list(o.get("points") or [])):
                if isinstance(ref, str) and ref not in tl.objs:
                    out.append(("error", f"{o['id']}: nối tới object không có {ref}"))
        if o.get("parent") and o["parent"] not in tl.objs:
            out.append(("error", f"{o['id']}: parent {o['parent']} không có"))
        if o["type"] == "video" and not Path(tl.path(o["src"])).is_file():
            out.append(("error", f"{o['id']}: không có clip {o['src']}"))
        if o["type"] not in ("text", "cum", "rect", "circle", "image", "video", "icon", "line", "list", "counter", "progress", "bars", "quote", "map", "region", "geo", "geoline", "routelabel", "callout", "figure", "pulse", "flow", "stack", "halo", "hf", "basemap"):
            out.append(("error", f"{o['id']}: loại {o['type']} chưa hỗ trợ"))
        if o["type"] == "hf":                     # lớp HyperFrames (công cụ dựng chung) — spec hợp lệ + công cụ sẵn sàng
            from ..capabilities import status
            from ..hyper import spec as HS
            st = status("hyperframes")
            if not st.get("ok"):
                out.append(("error", f"{o['id']}: HyperFrames chưa sẵn sàng ({'; '.join(st.get('problems', []))}) — object hf bị chặn"))
            else:
                for lv, m in HS.validate(HS.normalize(R.hf_spec(tl, o))):
                    out.append((lv, f"{o['id']} (HyperFrames): {m}"))
    return out


def safe_area(tl: R.Timeline) -> list[str]:
    """chữ ra ngoài vùng an toàn tại lúc đọc (giữa thời gian hiện, camera đứng)."""
    warns = []
    Rr = R.Renderer(tl)
    for oid, o in tl.objs.items():
        if o["type"] not in ("text", "counter", "cum"):
            continue
        v0, v1 = o["_vis"]
        t = min((v0 + v1) / 2, tl.duration - 0.01)
        p = Rr.world(oid, t)
        if o["type"] == "cum":                       # đo bằng chính hàm vẽ
            x0, y0, x1, y1 = Rr.hop_cum(p)
            if x0 < tl.safe[0] - 2 or x1 > tl.safe[2] + 2 or y0 < tl.safe[1] - 2 or y1 > tl.safe[3] + 2:
                warns.append(f"{oid} “{str(p.get('main') or p.get('dich'))[:24]}” @ {t:.1f}s ra ngoài vùng an toàn ({int(x0)},{int(y0)})–({int(x1)},{int(y1)})")
            continue
        cam = R.camera_at(tl, t)
        sx, sy = (p.get("x", tl.W / 2), p.get("y", tl.H / 2)) if p.get("space") == "screen" else R.world_to_screen(tl, cam, p.get("x", tl.W / 2), p.get("y", tl.H / 2))
        sc = p["scale"] * (1 if (p.get("space") == "screen" or p.get("fixed")) else cam[2])
        txt = p.get("text") or (p.get("prefix", "") + R._fmt_num(float(p.get("value", 0)), int(p.get("decimals", 0)), p.get("group", True)) + p.get("suffix", ""))
        _, bw, bh = D.text_layout(txt.upper() if p.get("upper") else txt, p.get("font", "display"),
                                  int(p.get("size", 64)), float(p.get("max_w", 0)), "center", float(p.get("line_h", 1.15)), 0.0)
        anc = p.get("anchor", "center")
        x0 = sx - (0 if "left" in anc else bw * sc if "right" in anc else bw * sc / 2)
        y0 = sy - (0 if anc.startswith("top") else bh * sc / 2)
        x1, y1 = x0 + bw * sc, y0 + bh * sc
        if x0 < tl.safe[0] - 2 or x1 > tl.safe[2] + 2 or y0 < tl.safe[1] - 2 or y1 > tl.safe[3] + 2:
            warns.append(f"{oid} “{txt[:24]}” @ {t:.1f}s ra ngoài vùng an toàn ({int(x0)},{int(y0)})–({int(x1)},{int(y1)})")
        if bh * sc < 26 and p.get("font") not in ("medium", "body"):
            warns.append(f"{oid} chữ quá nhỏ trên điện thoại ({bh * sc:.0f}px)")
    return warns


def _tien_do(pdir: Path, text: str):
    """tiến độ thật của lệnh kiểm (app hiện ở thẻ Tiến trình thay vì "đang chạy lệnh") → work/kiem_tra.json."""
    try:
        f = Path(pdir) / "work" / "kiem_tra.json"
        f.parent.mkdir(exist_ok=True)
        tmp = f.with_name(f"kiem_tra.{os.getpid()}.tmp")
        tmp.write_text(json.dumps({"pid": os.getpid(), "t": time.time(), "text": text}, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, f)
    except OSError:
        pass


def _soat(pdir: Path, deep: bool = True, progress=print) -> list[tuple[str, str]]:
    """soát từ NHANH đến CHẬM: mọi lỗi tìm được không cần dựng clip (vài giây – 1 phút) báo hết trong MỘT lần; còn lỗi thì dừng ở đó,
    hết lỗi mới mở trình duyệt soát lớp hoạt hình."""
    err = lambda xs: any(s == "error" for s, _ in xs)
    _tien_do(pdir, "Đang soát lỗi kế hoạch")
    issues = validate(pdir)
    try:
        tl = _timeline(pdir)
        issues += Q.static(tl)
        if deep:
            def scan_prog(m):
                a, _, b = str(m).split()[-1].partition("/")
                if a.isdigit() and b.isdigit():
                    _tien_do(pdir, f"Đang soát bố cục từng khung {round(100 * int(a) / max(int(b), 1))}%")
                progress(m)
            issues += Q.frames(tl, Q.scan(tl, 0.2, scan_prog))
            if not err(issues):
                issues += Q.determinism(tl)
    except Exception:
        if not err(issues):          # timeline hỏng thì lỗi của validate đã nói rõ; còn lại là lỗi thật của app
            raise
        return issues
    if deep and not err(issues):
        issues += R.check_hf(tl, lambda m: _tien_do(pdir, f"Đang soát cảnh hoạt hình {m.split()[-1]}"))
        from .. import soat_khoi as SK                   # khối đè / dính nhau (đo mọi lớp HyperFrames trong một trình duyệt)
        if not SK.du_an_cu(pdir):
            ds = []
            for oid, o in tl.objs.items():
                if o["type"] == "hf":
                    sp = R.hf_spec(tl, o)
                    s0 = float(o["_vis"][0])                  # lớp này là thứ DUY NHẤT trên hình lúc đầu cảnh → 0,7 giây đầu không được trống
                    mot = not any(q is not o and q.get("role") not in ("caption", "source") and q["_vis"][0] <= s0 + SK.DAU < q["_vis"][1] for q in tl.objs.values())
                    ds.append((f"cảnh hoạt hình {oid}", sp, SK.moc(float(sp["duration"]), dau=mot)))
            issues += SK.kiem(ds, tl.base / "soat_khoi_tam")
    return issues


def sheet(tl: R.Timeline, times: list[float], out: Path, cols=6, progress=print):
    tiles = []
    from .hfbake import bake
    bake(tl)                                       # dựng trước SONG SONG chỉ những clip HyperFrames có mặt ở các mốc cần chụp
    need = [oid for oid, o in tl.objs.items() if o["type"] == "hf" and any(o["_vis"][0] <= t <= o["_vis"][1] for t in times)]
    if need:
        R.prerender_hf(tl, progress, ids=need)
    for t in times:
        im = R.still(tl, min(max(t, 0), tl.duration - 1 / tl.fps))
        tw, th_ = (270, 480) if tl.H >= tl.W else (480, 270)
        im = cv2.resize(im, (tw, th_), interpolation=cv2.INTER_AREA)
        im = cv2.cvtColor(im, cv2.COLOR_RGB2BGR)
        cv2.putText(im, f"{t:.2f}s", (8, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        tiles.append(im)
    R.close_stills(tl)
    while len(tiles) % cols:
        tiles.append(np.zeros_like(tiles[0]))
    rows = [np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)]
    cv2.imwrite(str(out), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 88])
    return out


def verify(pdir, fmt="9x16", *ts):
    """verify <dự-án> [9x16|16x9] [giây…] — MỘT lệnh thay cho build → check --deep → stills (ít lượt gọi = ít tốn giới hạn Claude):
    chạy build_timeline.py, kiểm check --deep; còn LỖI thì in lỗi rồi dừng (chưa chụp); hết lỗi thì chụp ảnh tĩnh
    (không truyền giây → ~12 mốc đều nhau trong video) và in đường dẫn ảnh để Read."""
    import subprocess
    pdir = Path(pdir)
    r = subprocess.run([sys.executable, str(pdir / "build_timeline.py"), fmt], cwd=str(pdir), capture_output=True, text=True,
                       env={**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[2])})
    print((r.stdout + r.stderr).strip()[-1500:])
    if r.returncode:
        print("builder lỗi — sửa build_timeline.py rồi chạy lại verify")
        return
    FMT["value"] = fmt
    issues = _soat(pdir, progress=lambda *a: None)
    for sv, m in issues:
        print(f"[{sv}] {m}")
    ne = sum(s == "error" for s, _ in issues)
    print(f"{ne} lỗi, {sum(s == 'warn' for s, _ in issues)} cảnh báo")
    if ne:
        return
    tl = _timeline(pdir)
    dur = max((sc["end_s"] for sc in tl.scenes), default=0)
    pts = [float(t) for t in ts] or [round(dur * (i + 0.5) / 12, 1) for i in range(12)]
    import contextlib, io
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):   # bỏ dòng tiến độ (đỡ tốn chữ trả về cho Claude)
        out = sheet(tl, pts, pdir / f"stills_{fmt}.jpg", progress=_clip_prog(pdir))
    print(out)


def _clip_prog(pdir: Path):
    """dòng "hf clips k/n p%" của prerender_hf → tiến độ có thời gian còn lại ước tính."""
    t0, last = time.time(), [0.0]

    def f(m):
        mm = re.match(r"hf clips (\d+)/(\d+) (\d+)%", str(m))
        if not mm or time.time() - last[0] < 1:
            return
        last[0] = time.time()
        k, n, p = map(int, mm.groups())
        el = time.time() - t0
        left = f" · còn khoảng {max(1, round(el * (100 - p) / p / 60))} phút" if p >= 10 and el > 20 else ""
        _tien_do(pdir, f"Đang dựng cảnh để xem ảnh tĩnh {k}/{n} ({p}%){left}")
    return f


def stills(pdir, *ts):
    from .. import fonts as _FT
    _FT.use_project(pdir)
    pdir = Path(pdir)
    FMT["value"] = next((f for f in ts if f in ("9x16", "16x9")), None)
    ts = [t for t in ts if t not in ("9x16", "16x9")]
    tl = _timeline(pdir)
    if not ts:
        ts = []
        for sc in tl.scenes:
            ts += [sc["start_s"] + 0.35, (sc["start_s"] + sc["end_s"]) / 2, sc["end_s"] - 0.05]
    print(sheet(tl, [float(t) for t in ts], pdir / f"stills{'_' + FMT['value'] if FMT['value'] else ''}.jpg"))


def _next_version(pdir: Path) -> Path:
    vs = sorted(int(p.name[1:]) for p in (pdir / "versions").glob("v[0-9][0-9][0-9]") if p.is_dir())
    v = (vs[-1] + 1) if vs else 1
    d = pdir / "versions" / f"v{v:03d}"
    d.mkdir(parents=True)
    return d


def _skill(pdir) -> str:
    """dự án Text to Video (giọng do app đọc từ kịch bản) tính bản quyền skill text-to-video, còn lại voice-to-motion."""
    return "text-to-video" if (Path(pdir) / "script.json").exists() else "voice-to-motion"


def render(pdir, *fmts, progress=print):
    """render <dự-án> [9x16|16x9|both] — mặc định: định dạng của timeline.json (dọc nếu không ghi).
    Mỗi định dạng dùng timeline bố cục riêng (timeline_<fmt>.json), dựng và kiểm tra RIÊNG."""
    from .. import fonts as _FT
    _FT.use_project(pdir)
    pdir = Path(pdir)
    from ..license import require
    require(_skill(pdir), pdir, progress)          # skill bán: đã mua hoặc còn lượt thử (1 lượt = 1 dự án)
    want = [f for f in fmts if not str(f).startswith("-")]
    have = [f for f in ("9x16", "16x9") if (pdir / f"timeline_{f}.json").exists()]
    if not want:   # mặc định: dự án có bố cục cả hai tỷ lệ → xuất cả hai; dự án cũ chỉ có timeline.json → như trước
        want = ["both"] if len(have) == 2 else []
    if "both" in want:
        want = ["9x16", "16x9"]
    if not want:
        return [_render_one(pdir, None, progress)]
    vdir = _next_version(pdir)
    if len(want) == 2 and "--serial" not in fmts:
        # dựng song song: bản ngang ở tiến trình con, bản dọc ở tiến trình này → tổng thời gian ≈ một bản
        import subprocess as sp
        os.environ["CCUT_RENDER_SHARE"] = "2"      # hai định dạng chia nhau số lõi khi mỗi bản lại dựng song song nhiều đoạn
        try:
            child = sp.Popen([*R.pyexe(), "-m", "thagent.v2m", "_render_one", str(pdir), want[1], str(vdir)],
                             stdout=open(vdir / f"render_{want[1]}.log", "w"), stderr=sp.STDOUT)
            try:
                res = [_render_one(pdir, want[0], progress, vdir)]
            except BaseException:
                child.kill()
                raise
        finally:
            os.environ.pop("CCUT_RENDER_SHARE", None)
        if child.wait() != 0:
            tail = (vdir / f"render_{want[1]}.log").read_text(encoding="utf-8", errors="replace")[-700:]
            raise SystemExit(f"bản {want[1]} dựng lỗi:\n{tail}")
        qf = vdir / f"qa_{want[1]}.json"
        res.append((vdir / f"video_{want[1]}.mp4", json.loads(qf.read_text(encoding="utf-8"))))
        print(json.dumps({"video": str(vdir / f"video_{want[1]}.mp4"), "format": want[1], "qa": res[1][1]}, ensure_ascii=False, indent=1))
        return res
    return [_render_one(pdir, f, progress, vdir) for f in want]


def _render_one_cli(pdir, fmt, vdir):
    from .. import fonts as _FT
    _FT.use_project(pdir)
    _render_one(Path(pdir), fmt, print, Path(vdir))


def _render_part_cli(tl_json, base, jobs):
    from ..license import require
    require(_skill(base), base, print)
    R.render_part_cli(tl_json, base, jobs)


def _render_one(pdir, fmt, progress=print, vdir=None):
    from ..license import require
    require(_skill(pdir), pdir, progress)          # cũng chặn khi gọi thẳng lệnh con _render_one
    FMT["value"] = fmt
    issues = validate(pdir)
    errs = [m for s, m in issues if s == "error"]
    if errs:
        raise SystemExit(f"LỖI timeline {fmt or ''} — chưa dựng:\n- " + "\n- ".join(errs))
    tl = _timeline(pdir)
    st = Q.static(tl)
    if any(lv == "error" for lv, _ in st):
        raise SystemExit(f"LỖI QA tĩnh {fmt or ''} — sửa timeline trước khi dựng:\n- " + "\n- ".join(m for lv, m in st if lv == "error"))
    issues += st
    vdir = vdir or _next_version(pdir)
    sfx = f"_{fmt}" if fmt else ""
    t0 = time.time()
    shutil.copy2(_tl_path(pdir), vdir / f"timeline{sfx}.json")
    silent = vdir / f"video_noaudio{sfx}.mp4"
    from ..hyper.job import HyperError
    try:
        stat = R.render_video(tl, silent, progress, store_dir=pdir / "work" / "doan" / (fmt or tl.fmt))
    except HyperError as e:      # lớp hoạt hình lỗi (chữ tràn khung…) → lỗi timeline cho Claude sửa, không phải app hỏng
        raise SystemExit(f"LỖI lớp hoạt hình (HyperFrames) {fmt or ''}: {str(e)[:400]}\n— sửa chữ / kích thước của lớp đó cho "
                         "nằm gọn trong khung, chạy check --deep cho hết lỗi rồi ghi lại plan_ready.json.")
    voice = str(pdir / tl.d["audio"]["path"])
    rep = A.mix(tl, voice, vdir / f"mix{sfx}.m4a", tl.d.get("music"))
    final = vdir / f"video{sfx}.mp4"
    A.mux(silent, vdir / f"mix{sfx}.m4a", final, tl.duration)
    sp = float(tl.d.get("speed") or (json.loads((pdir / "speed.json").read_text())["speed"] if (pdir / "speed.json").exists() else 1.0))
    if abs(sp - 1) > 0.005:   # tăng/giảm tốc như Talking Head: hình + tiếng cùng lúc, giọng giữ cao độ
        from ..render import change_speed
        change_speed(str(final), sp, tl.fps)
    silent.unlink(missing_ok=True)
    (vdir / f"mix{sfx}.m4a").unlink(missing_ok=True)
    qa = check_output(tl, final, voice, stat, rep, sp)
    qa["format"] = tl.fmt
    qa["speed"] = sp
    qa["warnings"] += [m for s, m in issues if s == "warn"]
    fr = Q.frames(tl, stat["samples"]) + Q.determinism(tl)
    qa["errors"] += [m for lv, m in fr if lv == "error"]
    qa["warnings"] += [m for lv, m in fr if lv == "warn"]
    qa["ok"] = not qa["errors"]
    qa["status"] = "đạt kiểm tra tự động" if qa["ok"] else "CHƯA ĐẠT — còn lỗi chặn bàn giao"
    qa["render_s"] = round(time.time() - t0, 1)
    times = []
    for sc in tl.scenes:
        times += [sc["start_s"] + 0.35, sc["end_s"] - 0.05]
    sheet(tl, times, vdir / f"sheet{sfx}.jpg")
    (vdir / f"qa{sfx}.json").write_text(json.dumps(qa, ensure_ascii=False, indent=1), encoding="utf-8")
    if fmt:   # bản bàn giao có hậu tố định dạng
        shutil.copy2(final, pdir / f"{tl.d.get('project_id', pdir.name)}_{fmt}.mp4")
    print(json.dumps({"video": str(final), "format": tl.fmt, "qa": qa}, ensure_ascii=False, indent=1))
    return final, qa


def check_output(tl, final: Path, voice: str, stat: dict, mixrep: dict, sp: float = 1.0) -> dict:
    info = A.probe(str(final))
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    fd = float(info["format"]["duration"]) * sp      # quy về thời gian voice (video đã đổi tốc độ)
    vd = _dur(voice)
    errors, warns = [], []
    if not v or v.get("codec_name") != "h264":
        errors.append("thiếu hình H.264")
    elif (int(v["width"]), int(v["height"])) != (tl.W, tl.H):
        errors.append(f"kích thước {v['width']}×{v['height']} ≠ {tl.W}×{tl.H}")
    from fractions import Fraction
    if v and abs(float(Fraction(v.get("r_frame_rate", "0/1"))) - tl.fps) > 0.01:
        errors.append(f"fps {v['r_frame_rate']} ≠ {tl.fps}")
    if not a or a.get("codec_name") != "aac":
        errors.append("thiếu tiếng AAC")
    if fd + 0.1 < vd:
        errors.append(f"video {fd:.2f}s ngắn hơn voice {vd:.2f}s — mất lời cuối")
    elif abs(fd - tl.duration) > 0.1:
        warns.append(f"thời lượng video {fd:.2f}s lệch timeline {tl.duration:.2f}s")
    if stat["max_still_s"] > 4:   # khoảng dừng có chủ đích được phép; quá 4s mới đáng ngờ
        warns.append(f"hình đứng yên tới {stat['max_still_s']}s (bắt đầu ~{stat['still_from'][:4]}s) — kiểm tra có chủ đích không")
    if mixrep["peak_db"] > -1:
        warns.append(f"đỉnh âm {mixrep['peak_db']} dBFS — đã chặn đỉnh (limiter), voice gốc có thể bị nén nhẹ ở đỉnh")
    return {"ok": not errors, "errors": errors, "warnings": warns, "duration_s": round(fd, 3), "voice_s": round(vd, 3),
            "audio": mixrep, "frames": stat["frames"], "max_still_s": stat["max_still_s"],
            "limits": ["Không nghe trực tiếp được âm thanh: chỉ đo đỉnh/độ dài, không đánh giá cảm giác mix."]}


def check(pdir, *flags):
    """kiểm tra trước khi dựng. --deep: dựng frame mẫu mỗi 0,2s (không mã hoá) để bắt chồng chữ/cắt khung trong lúc animate.
    Thêm 9x16 / 16x9 để kiểm bố cục của định dạng đó."""
    pdir = Path(pdir)
    FMT["value"] = next((f for f in flags if f in ("9x16", "16x9")), None)
    issues = _soat(pdir, deep="--deep" in flags)
    for s, m in issues:
        print(f"[{s}] {m}")
    print(f"{sum(s == 'error' for s, _ in issues)} lỗi, {sum(s == 'warn' for s, _ in issues)} cảnh báo")


def revise(pdir, spec):
    pdir = Path(pdir)
    tlj = pdir / "timeline.json"
    d = json.loads(tlj.read_text(encoding="utf-8"))
    ops = json.loads(spec)
    ops = ops if isinstance(ops, list) else [ops]
    changed = 0
    for op in ops:
        t0, t1 = float(op.get("t0", 0)), float(op.get("t1", 1e9))
        for sc in d["scenes"]:
            if op["op"] == "text_scale":
                evs = {e["object_id"]: e for e in sc.get("events", []) if e["action"] == "reveal"}
                for o in sc.get("objects", []):
                    if o["type"] in ("text", "counter", "cum", "list", "quote"):
                        ts = evs[o["id"]]["start_s"] if o["id"] in evs else sc["start_s"]
                        te = sc["end_s"]
                        if ts < t1 and te > t0:
                            o["size"] = round(float(o.get("size", 64)) * float(op["k"]), 1)
                            changed += 1
            elif op["op"] == "sfx_gain":
                for e in sc.get("audio_events", []):
                    if t0 <= float(e["t"]) <= t1:
                        e["gain_db"] = round(float(e.get("gain_db", -12)) + float(op["db"]), 1)
                        changed += 1
            else:
                raise SystemExit(f"op chưa hỗ trợ: {op['op']}")
    d["version"] = int(d.get("version", 1)) + 1
    tlj.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"đã sửa {changed} mục → dựng phiên bản mới")
    render(pdir)


def clean(pdir, *flags):
    """cắt vấp, lắp bắp, từ đệm, khoảng lặng thừa (bộ Cắt sạch của Talking Head) → voice_clean.wav + transcript dời mốc."""
    from .voiceprep import clean as _clean
    r = _clean(Path(pdir), denoise="--no-denoise" not in flags)
    print(json.dumps({k: r[k] for k in ("source_s", "clean_s", "removed_s", "denoise")}, ensure_ascii=False))


def restore(pdir):
    """dùng lại voice + transcript gốc (không cắt)."""
    from .voiceprep import restore as _restore
    _restore(Path(pdir))
    print("đã dùng lại voice gốc")


def speed(pdir, v):
    """tốc độ cả video lúc xuất (0.8–1.5; 1 = gốc), giọng giữ cao độ; chữ/hình/âm thanh tăng cùng nhau."""
    pdir = Path(pdir)
    sp = min(1.5, max(0.8, float(v)))
    n = 0
    for f in [pdir / "timeline.json", pdir / "timeline_9x16.json", pdir / "timeline_16x9.json"]:
        if f.exists():
            d = json.loads(f.read_text(encoding="utf-8"))
            d["speed"] = sp
            f.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
            n += 1
    (pdir / "speed.json").write_text(json.dumps({"speed": sp}), encoding="utf-8")   # builder đọc lại khi viết timeline mới
    print(f"tốc độ xuất ×{sp:g} ({n} timeline) — áp lúc xuất, không cần đổi timing chữ/hình")


def icons(*q):
    """icons <từ khóa…> — tra tên icon trong kho của app (tiếng Anh hoặc tiếng Việt)."""
    from .icons import search
    r = search(*q)
    print("\n".join(r) if r else "không thấy — thử từ khóa tiếng Anh khác (vd: house, money, heart, user)")


def broll(pdir, url, name, source=""):
    """broll <dự-án> <url> v_ten.mp4 ["nguồn"] — tải video b-roll (ưu tiên Pinterest, không được thì Pexels)."""
    from .broll import fetch
    fetch(pdir, url, name, source)


def musicsearch(query="upbeat"):
    """musicsearch "<thể loại>" — danh sách nhạc nền Mixkit miễn phí (mã + tên)."""
    from .broll import music_search
    music_search(query)


def music(pdir, mid):
    """music <dự-án> mixkit:<mã> — tải nhạc nền vào assets_web/."""
    from .broll import music_fetch
    music_fetch(pdir, mid)


def brollsearch(pdir, query):
    """brollsearch <dự-án> "<từ khoá tiếng Anh>" — ảnh ghép clip Mixkit có mã."""
    from .broll import search
    search(pdir, query)


def geocode(*q):
    """geocode "<tên địa điểm>" — toạ độ thật (Photon / OSM)."""
    from . import streetmap as SM
    for r in SM.geocode(" ".join(q)):
        print(f"{r['lonlat'][0]},{r['lonlat'][1]}  {r['name']} — {r['where']} [{r['kind']}]")


def osrm(pdir, a, b, name="tuyen"):
    """osrm <dự-án> <lon,lat> <lon,lat> <tên> — tuyến đường thật + km + phút → assets_web/route_<tên>.geojson."""
    from . import streetmap as SM
    r = SM.osrm(pdir, [float(x) for x in a.split(",")], [float(x) for x in b.split(",")], name)
    print(f"{r['file']}\n~{str(r['km']).replace('.', ',')} km · ~{r['phut']} phút (ước tính, đường thông thoáng)\n"
          f"khung camera gợi ý: {r['box']}\n→ s.route(\"assets_web/route_{name}.geojson\", \"{name}\", t, d=…)")


def area(pdir, q, name="vung"):
    """area <dự-án> "<tên vùng>"|"lon,lat;lon,lat;…" <tên> — ranh giới vùng thật (OSM) hoặc tự khoanh → assets_web/area_<tên>.geojson."""
    from . import streetmap as SM
    r = SM.area(pdir, q, name)
    b = ",".join(map(str, r["map"]))
    print(f"{r['file']}\nOSM: {r['label']}\ntâm: {r['center'][0]},{r['center'][1]}\nkhung camera (s.look): {r['box']}\n"
          f"nền bản đồ: python -m thagent.v2m streetmap <dự-án> {b} dark {name}\n"
          f"→ s.street_map(\"assets_web/map_{name}.png\"); s.look(...); s.area(\"assets_web/area_{name}.geojson\", t, label=\"Tên\")")


def streetmap(pdir, bbox, style="dark", name="khuvuc"):
    """streetmap <dự-án> <lon0,lat0,lon1,lat1> [dark|light] [tên] — nền bản đồ đường phố thật (OpenFreeMap)."""
    from . import streetmap as SM
    print(SM.streetmap(pdir, [float(x) for x in bbox.split(",")], style, name), "→ K.street_map(\"assets_web/map_" + name + ".png\")")


def mapclip(pdir, a, b, dur="6", fmt="9x16", style="dark", name="tuyen"):
    """mapclip <dự-án> "<điểm đi>" "<điểm đến>" [giây] [9x16|16x9] [dark|light] [tên] — clip bản đồ đường phố dựng sẵn (mọi skill)."""
    from .mapclip import mapclip as MC
    MC(pdir, a, b, float(dur), fmt, style, name)


CMDS = {"musicsearch": musicsearch, "music": music, "brollsearch": brollsearch, "broll": broll, "icons": icons, "_render_one": _render_one_cli, "_render_part": _render_part_cli, "_scan_part": Q.scan_part_cli, "init": init, "clean": clean, "restore": restore, "speed": speed, "words": words, "check": check, "stills": stills, "verify": verify, "render": render, "revise": revise, "geocode": geocode, "osrm": osrm, "area": area, "streetmap": streetmap, "mapclip": mapclip}


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in CMDS:
        print(__doc__)
        return
    CMDS[sys.argv[1]](*sys.argv[2:])


if __name__ == "__main__":
    main()
