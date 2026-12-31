"""Style Motion Maps (skill .claude/skills/motion-maps): cài nền bộ dựng + xuất video.

Bộ dựng = kit Remotion ghim phiên bản + Chrome của Remotion + bản đồ nền vệ tinh, cài vào <ROOT>/tools/motion_maps bằng
scripts/setup.py (app tự chạy nền lúc mở; hàng chờ gặp việc Motion Maps mà chưa cài xong thì chờ / cài ngay).
Claude chỉ dựng dự án <pdir>/rmap (composition + dữ liệu + ảnh tĩnh); app xuất bằng scripts/render.py."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

from .paths import ROOT, FROZEN

IS_WIN = sys.platform == "win32"
SKILL = ROOT / ".claude" / "skills" / "motion-maps"
SETUP = SKILL / "scripts" / "setup.py"
RENDER = SKILL / "scripts" / "render.py"
READY = ROOT / "tools" / "motion_maps" / "ready.json"
LOCK = threading.Lock()          # một lần cài tại một thời điểm (nền lúc mở app + hàng chờ)
FPS = 30


def py() -> str:
    """Python chạy script của skill: bản cài = ccut-py đi kèm, bản dev = python đang chạy."""
    return str(Path(sys.executable).with_name("ccut-py.exe" if IS_WIN else "ccut-py")) if FROZEN else sys.executable


def _kw() -> dict:
    return {"creationflags": 0x08000000} if IS_WIN else {}       # Windows: không bật cửa sổ console


def _env() -> dict:
    return {**os.environ, "CCUT_HOME": str(ROOT), "PYTHONIOENCODING": "utf-8"}


def status() -> dict:
    r = subprocess.run([py(), str(SETUP), "--check"], env=_env(), cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=120, **_kw())
    try:
        return json.loads(r.stdout[r.stdout.index("{"):])
    except ValueError:
        return {"ready": None, "error": (r.stderr or r.stdout)[-500:]}


def is_ready(st: dict | None = None) -> bool:
    st = st or status()
    return bool(st.get("ready")) and bool(st.get("kit_current")) and bool(st.get("node_modules")) \
        and len(st.get("base_maps") or []) >= int(st.get("base_maps_total") or 1)


def ensure(log=print, log_file: Path | None = None) -> None:
    """chưa sẵn sàng → chạy setup.py (phần đã có thì bỏ qua). Lỗi → RuntimeError kèm đuôi nhật ký."""
    with LOCK:
        if is_ready():
            return
        log("Motion Maps: đang cài bộ dựng bản đồ + bản đồ nền (lần đầu ~700 MB, vài phút)…")
        p = subprocess.Popen([py(), "-u", str(SETUP)], env=_env(), cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, encoding="utf-8", errors="replace", **_kw())
        tail: list[str] = []
        fh = open(log_file, "a", encoding="utf-8") if log_file else None
        try:
            for line in p.stdout:
                line = line.rstrip()
                if not line:
                    continue
                tail = (tail + [line])[-40:]
                if fh:
                    fh.write(line + "\n"); fh.flush()
                log(f"Motion Maps: {line[:160]}")
            p.wait()
        finally:
            if fh:
                fh.close()
        if p.returncode or not is_ready():
            raise RuntimeError("Motion Maps: cài bộ dựng chưa xong (kiểm tra mạng rồi chạy lại):\n" + "\n".join(tail[-12:]))


def audio_duration(f: Path) -> float:
    try:                                             # WAV (giọng / giọng + SFX của skill): đọc thẳng, không cần ffprobe
        import soundfile as sf
        return float(sf.info(str(f)).duration)
    except Exception:
        pass
    import shutil
    exe = shutil.which("ffprobe") or "ffprobe"
    r = subprocess.run([exe, "-v", "error", "-show_entries", "format=duration", "-of", "json", str(f)],
                       capture_output=True, text=True, **_kw())
    try:
        return float(json.loads(r.stdout)["format"]["duration"])
    except (ValueError, KeyError) as e:
        raise RuntimeError(f"không đọc được thời lượng {f.name}: {(r.stderr or r.stdout)[-300:]}") from e


CONC = max(1, min(4, os.cpu_count() or 1))                  # Remotion từ chối concurrency > số nhân (máy 2–3 nhân)


def nen_toi(kit) -> str:
    """dự án mới (khuôn có kit/nen.tsx): cảnh bản đồ phải dùng <NenVeTinh> sáng, tươi — tự viết filter giảm màu / dải đen phủ khung thì trả lời nhắc để Claude sửa."""
    f = Path(kit) / "src" / "DuAn.tsx"
    if not f.exists() or not (Path(kit) / "src" / "kit" / "nen.tsx").exists():
        return ""
    s = f.read_text(encoding="utf-8")
    loi = []
    if re.search(r"<MapStage\b", s):
        loi.append("đang vẽ <MapStage> với filter tự viết → thay bằng <NenVeTinh cam plates textures mo={mapFx} /> (kit/nen.tsx)")
    i = max(s.find("<NenVeTinh"), s.find("<MapStage"))
    j = s.find("<svg", i)
    s = s[i:j] if 0 <= i < j else ""                          # chỉ xét các lớp nằm ngay trên bản đồ, không đụng cảnh đồ hoạ / flycam
    for g in re.findall(r"linear-gradient\(\s*(?:180|0)deg[^\"'`]*", s):
        toi = [float(m[4]) for m in re.finditer(r"rgba\((\d+),\s*(\d+),\s*(\d+),\s*(0?\.\d+|1)\s*\)\s*(?:0%|100%)", g) if max(int(m[1]), int(m[2]), int(m[3])) < 45]
        if toi and max(toi) >= .7:
            loi.append("có dải tối phủ mép trên / dưới khung → bỏ; quầng dịu sau chữ đã có trong <NenVeTinh>")
            break
    return "; ".join(loi)


def render(pdir: Path, comp: str = "DuAn", audio: str | None = None, out: Path | None = None,
           log=print, progress=None, cancel=None, frames: tuple[int, int] | None = None, fix=None) -> Path:
    """<pdir>/rmap → <pdir>/out.mp4 (chuỗi JPEG → H.264 + tiếng). progress(u) theo số khung đã dựng.
    fix = [[t0, t1], …] (giây): chỉ dựng lại các đoạn này trên chuỗi khung của lần xuất trước (render.py tự soát, không an toàn thì dựng cả)."""
    pdir = Path(pdir).resolve()                               # tiến trình con (node, ffmpeg) chạy ở thư mục khác
    kit = pdir / "rmap"
    if not (kit / "package.json").exists() and not (kit / "src").exists():
        raise ValueError(f"chưa có dự án Remotion {kit} — chạy scripts/new_project.py {pdir} rồi dựng composition")
    if not comp.replace("_", "").isalnum():
        raise ValueError(f"tên composition không hợp lệ: {comp!r}")
    toi = "" if frames or not comp.startswith("DuAn") else nen_toi(kit)
    if toi:
        raise ValueError(f"bản đồ bị phủ tối, rmap/src/DuAn.tsx: {toi}")
    wav = pdir / (audio or ("voice_sfx.wav" if (pdir / "voice_sfx.wav").exists() else "voice.wav"))
    if not wav.exists():
        raise ValueError(f"không có file tiếng {wav.name}")
    out = out or pdir / "out.mp4"
    total = max(1, int(audio_duration(wav) * FPS)) if not frames else frames[1] - frames[0] + 1
    seq = kit / f"_seq_{comp}"
    out.unlink(missing_ok=True)
    extra = [f"--frames={frames[0]}-{frames[1]}", f"--concurrency={CONC}"] if frames else ["--keep"]     # frames = thử nhanh một đoạn
    spec = fix_spec(fix)
    if spec and not frames:
        extra.append(f"--sua={spec}")
    start = time.time()
    p = subprocess.Popen([py(), "-u", str(RENDER), str(kit), comp, str(wav), str(out), *extra], env=_env(), cwd=ROOT,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", **_kw())
    tail: list[str] = []

    def read():
        for line in p.stdout:
            if line.strip():
                tail.append(line.rstrip()); del tail[:-60]
                if line.startswith(("Chỉ dựng lại", "Khung ", "Độ dài", "Dựng từng đoạn")):
                    log(f"Motion Maps: {line.strip()[:200]}")
    t = threading.Thread(target=read, daemon=True); t.start()
    last = -1
    while p.poll() is None:
        if cancel and cancel():
            p.kill(); raise RuntimeError("cancelled")
        try:                                                 # chuỗi khung lần trước còn đó → chỉ đếm khung dựng ở lần này
            n = sum(f.stat().st_mtime >= start for f in seq.glob("element-*.jpeg")) if seq.exists() else 0
        except OSError:
            n = last
        if progress and n != last:
            last = n; progress(min(0.97, n / total))
        time.sleep(2)
    t.join(timeout=5)
    if p.returncode or not out.exists():
        raise RuntimeError("Motion Maps: xuất video lỗi:\n" + "\n".join(tail[-25:]))
    if progress:
        progress(1.0)
    prune_frames(pdir.parent, pdir)
    log(f"Motion Maps: xong {out.name}")
    return out


def fix_spec(fix) -> str:
    """doan_sua trong plan_ready.json ([[t0, t1], …] giây) → "t0-t1,…"; sai dạng → "" (dựng cả video)."""
    try:
        out = []
        for t0, t1 in fix or []:
            t0, t1 = float(t0), float(t1)
            if not 0 <= t0 < t1:
                return ""
            out.append(f"{t0:.3f}-{t1:.3f}")
        return ",".join(out)
    except (TypeError, ValueError):
        return ""


KEEP_FRAMES = 3                                               # số dự án gần nhất còn giữ chuỗi khung (mỗi dự án vài trăm MB)


def prune_frames(projects: Path, current: Path) -> None:
    olds = sorted((d for d in projects.glob("*/rmap/_seq_*") if current not in d.parents), key=lambda d: d.stat().st_mtime, reverse=True)
    for d in olds[KEEP_FRAMES - 1:]:
        shutil.rmtree(d, ignore_errors=True)


# ---------------- clip bản đồ vệ tinh NGẮN chèn vào video khác (Talking Head: plan.mg2 kind "clip") ----------------
def tuyen(pdir, goc, q: dict) -> dict:
    """q = {"tu": [lat, lon], "den": [lat, lon], "at", "until"?, "dan": "Tới sân bay"} → đường đi thật theo OSRM, toạ độ mét quanh gốc `goc` [lat, lon] của ảnh vệ tinh."""
    import hashlib
    import math
    from .v2m.streetmap import osrm
    if not (isinstance(goc, (list, tuple)) and len(goc) == 2):
        raise ValueError('spec có "tuyen" thì phải có "goc": [lat, lon] = gốc toạ độ của ảnh vệ tinh (plates)')
    a, b = [float(v) for v in q["tu"]], [float(v) for v in q["den"]]
    ten = "mm_" + hashlib.sha1(json.dumps([a, b]).encode()).hexdigest()[:8]
    f, ghi = Path(pdir) / "assets_web" / f"route_{ten}.geojson", None
    if not f.exists():
        osrm(pdir, [a[1], a[0]], [b[1], b[0]], ten)
    ghi = json.loads(f.read_text(encoding="utf-8"))["features"][0]
    R, k = 6378137.0, math.cos(math.radians(goc[0]))
    mx = lambda la, lo: (R * math.radians(lo), R * math.log(math.tan(math.pi / 4 + math.radians(la) / 2)))
    x0, y0 = mx(*goc)
    pts = [[round((x - x0) * k, 1), round((y - y0) * k, 1)] for x, y in (mx(la, lo) for lo, la in ghi["geometry"]["coordinates"])]
    km, phut = ghi["properties"]["km"], ghi["properties"]["phut"]
    d = {"tuyen": True, "pts": pts, "at": q["at"], "label": q.get("label") or f"≈ {max(1, phut)} phút · {str(km).replace('.', ',')} km", "dan": q.get("dan") or "", "label_at": q.get("label_at", q["at"] + 1.2)}
    if q.get("until"):
        d["until"] = q["until"]
    return d


def clip(pdir, spec: dict, out, still: list[int] | None = None, log=print) -> list[str]:
    """dựng composition MapClip (kit/src/MapClip.tsx, tông tối giản) từ spec → mp4 không tiếng (hoặc ảnh tĩnh nếu still=[frame…]).
    spec = {"dur", "plates": [{file, x0, y0, x1, y1, layer}], "plate_dirs": [thư mục ảnh vệ tinh cần link vào public/plates],
            "cam": [{t, x, y, d, pitch, bearing}], "areas": [{pts, at, label, label_at}], "arrows": [{from, to, at, label, label_at}],
            "pins": [{p, at, label, dan?, icon?, anh? (ảnh thật)}], "links": [{from, to, at, label "≈ 12 phút · 5 km"}], "goc": [lat, lon], "tuyen": [{tu: [lat, lon], den: [lat, lon], at, dan}] (đường đi thật), "title": {kick, big, at, until}, "credit"} — toạ độ mét cục bộ (x Đông, y Bắc) cùng gốc với plates."""
    pdir, rmap, kh = _kit_clip(pdir, spec.get("toan_khung"))
    sp = {k: v for k, v in spec.items() if k not in ("plate_dirs", "toan_khung")}
    sp["pins"] = [dict(q) for q in sp.get("pins") or []]
    for q in sp["pins"]:                                                 # ảnh thật của điểm (đường dẫn trên máy) → chép vào public/
        a = Path(q["anh"]) if q.get("anh") else None
        if a and (a.is_absolute() or not (rmap / "public" / a).exists()):
            a = a if a.is_absolute() else pdir / a
            if not a.is_file():
                raise FileNotFoundError(f'không thấy ảnh của điểm "{q.get("label", "")}": {q["anh"]}')
            q["anh"] = f"clip/{a.name}"
            (rmap / "public" / "clip").mkdir(parents=True, exist_ok=True)
            shutil.copy2(a, rmap / "public" / "clip" / a.name)
    for q in spec.get("tuyen") or []:                                    # đường đi THẬT giữa hai điểm (OSRM) → vẽ theo đường, ghi phút + km
        sp.setdefault("lines", [])
        sp["lines"] = [*sp["lines"], tuyen(pdir, spec.get("goc"), q)]
    sp.pop("tuyen", None)
    (rmap / "src" / "mapclip.json").write_text(json.dumps(sp, ensure_ascii=False), encoding="utf-8")
    for d in spec.get("plate_dirs") or []:
        d = Path(d)
        dst = rmap / "public" / "plates" / d.name
        if not dst.exists():
            shutil.copytree(d, dst)
    return _dung_clip(rmap, "MapClip", out, still, kh)


# Clip chèn vào Talking Head: nội dung nằm gọn trong vùng trống cạnh ô người nói, nền bản đồ / 3D vẫn phủ kín khung (kit/src/kit/khung.tsx).
# s, ox, oy: khung ảo 1080×1920 thu lại và đặt ở đâu; chu: có vẽ tiêu đề trong clip không; tren / duoi: dải callout (trên khung ảo); nhan: chỗ dòng "minh hoạ"; o: ô người nói đi kèm
KHUNG_TH = {"v": {"W": 1080, "H": 1920, "s": .82, "ox": 122, "oy": -354, "chu": False, "tren": 560, "duoi": 1286, "nhan": [540, 706], "o": ["ngang_duoi", "tr"]},
            "h": {"W": 1920, "H": 1080, "s": .74, "ox": 900, "oy": -92, "chu": True, "tren": 490, "duoi": 1290, "nhan": [1277, 872], "o": ["portrait", "tl"]}}


def khung_th(pdir) -> dict | None:
    """khung đặt của clip trong dự án Talking Head (khổ lấy từ kế hoạch); dự án khác / dự án đã xuất bằng bản cũ → None (clip dọc phủ khung như trước)."""
    from .soat_khoi import du_an_cu
    try:
        d = json.loads((Path(pdir) / "project.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    pl = d.get("plan") or {}
    if not (pl.get("width") and pl.get("height")) or not (Path(pdir) / "work" / "alpha.mp4").exists() or du_an_cu(pdir):
        return None
    return KHUNG_TH["h" if pl["width"] > pl["height"] else "v"]


def _kit_clip(pdir, toan_khung=False) -> tuple[Path, Path, dict | None]:
    pdir = Path(pdir).resolve()
    rmap = pdir / "rmap"
    subprocess.run([py(), str(SKILL / "scripts" / "new_project.py"), str(pdir)], check=True, env=_env(), **_kw())
    kit_src = ROOT / "assets" / "motion_maps" / "kit" / "src"             # lấy thẳng khuôn đi kèm bộ cài: bản trong tools/ chỉ mới lại khi app mở xong bước cài nền
    if not kit_src.is_dir():
        kit_src = ROOT / "tools" / "motion_maps" / "kit" / "src"
    # phần dùng chung của kit (MapClip, Khu3D, lib, kit/, site3d/) luôn lấy bản mới nhất; DuAn.tsx + dữ liệu của dự án giữ nguyên
    for f in ("MapClip.tsx", "Khu3D.tsx", "lib.tsx", "index.ts"):                 # index.ts: chờ phông xong mới nạp khuôn
        shutil.copy2(kit_src / f, rmap / "src" / f)
    for f in ("kit", "site3d"):
        shutil.copytree(kit_src / f, rmap / "src" / f, dirs_exist_ok=True)
    for fnt in (kit_src.parent / "public" / "fonts").glob("*.ttf"):
        dst = rmap / "public" / "fonts" / fnt.name
        if not dst.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(fnt, dst)
    from .kho_kieu import ghi_mau_map
    ghi_mau_map(pdir, rmap / "src" / "mau.json")
    if "./kit/khung" not in (rmap / "src" / "Root.tsx").read_text(encoding="utf-8"):
        shutil.copy2(kit_src / "Root.tsx", rmap / "src" / "Root.tsx")
    kh = None if toan_khung else khung_th(pdir)
    (rmap / "src" / "khung.json").write_text(json.dumps(kh or {}, ensure_ascii=False), encoding="utf-8")
    return pdir, rmap, kh


def _dung_clip(rmap: Path, comp: str, out, still, kh: dict | None) -> list[str]:
    out = Path(out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    outs = []
    if still:
        for fr in still:
            o = out.with_name(f"{out.stem}_{fr:04d}.jpg")
            subprocess.run([py(), str(RENDER), str(rmap), comp, "--still", str(fr), str(o), "--scale=0.5"], check=True, env=_env(), **_kw())
            outs.append(str(o))
        return outs
    r = subprocess.run([py(), str(RENDER), str(rmap), comp, "--soat"], env=_env(), capture_output=True, text=True, encoding="utf-8", errors="replace", **_kw())
    if r.returncode == 1 and "LỖI" in r.stdout:                          # khối đè / dính nhau → sửa trước, khỏi dựng phí
        raise ValueError("clip bản đồ còn lỗi bố cục, sửa mốc / vị trí rồi dựng lại:\n" + "\n".join(x for x in r.stdout.splitlines() if x.startswith("LỖI")))
    subprocess.run([py(), str(RENDER), str(rmap), comp, "-", str(out)], check=True, env=_env(), **_kw())
    f = khung_cua(out)
    if kh:
        f.write_text(json.dumps(kh, ensure_ascii=False), encoding="utf-8")
    else:
        f.unlink(missing_ok=True)
    return [str(out)]


def khung_cua(src) -> Path:
    """tệp ghi khung đặt đi kèm clip (giu_mat đọc để thu người vào đúng ô mà clip đã chừa chỗ)."""
    return Path(src).with_suffix(".khung.json")


def clip3d(pdir, out, still: list[int] | None = None) -> list[str]:
    """clip 3D (Khu3D) chèn vào Talking Head / video khác: dữ liệu dự án + src/video3d.json làm theo skill motion-maps (references/3d), xong `m3d.py chot`.
    CHỈ khi có mặt bằng tầng thật (thagent.mat_bang ket_luan … co)."""
    from . import mat_bang
    k = mat_bang.doc(pdir)
    if (k or {}).get("kieu") != "co":
        raise ValueError(f"chưa có mặt bằng tầng thật nên không dựng 3D: tìm bằng `python -m thagent.mat_bang tim {Path(pdir).name} \"<tên dự án>\"` rồi ghi "
                         "`mat_bang ket_luan … co <ảnh> \"<nguồn>\"`; tìm đủ mà không có → dùng clip bản đồ 2D (`motion_maps clip`)")
    pdir, rmap, kh = _kit_clip(pdir)
    v = json.loads((rmap / "src" / "video3d.json").read_text(encoding="utf-8"))
    if not (rmap / "public" / "khu3d" / str(v.get("du_an")) / "plan.json").exists():
        raise ValueError(f"thiếu dữ liệu 3D public/khu3d/{v.get('du_an')} — làm theo references/3d/du-lieu.md §3 rồi `m3d.py chot video.json --clip`")
    return _dung_clip(rmap, "Khu3D", out, still, kh)


if __name__ == "__main__":
    # python -m thagent.motion_maps clip <pdir> <spec.json> <out.mp4> [--still=f1,f2] · clip3d <pdir> <out.mp4> [--still=…]
    a = sys.argv[1:]
    if a[:1] == ["clip"]:
        st = next((x.split("=", 1)[1] for x in a if x.startswith("--still=")), None)
        print(json.dumps(clip(a[1], json.loads(Path(a[2]).read_text(encoding="utf-8")), a[3],
                              [int(v) for v in st.split(",")] if st else None), ensure_ascii=False))
    elif a[:1] == ["clip3d"]:
        st = next((x.split("=", 1)[1] for x in a if x.startswith("--still=")), None)
        print(json.dumps(clip3d(a[1], a[2], [int(v) for v in st.split(",")] if st else None), ensure_ascii=False))
    else:
        sys.exit("python -m thagent.motion_maps clip <pdir> <spec.json> <out.mp4> [--still=f1,f2] | clip3d <pdir> <out.mp4> [--still=f1,f2]")
