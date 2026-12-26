"""Style Motion Maps (skill .claude/skills/motion-maps): cài nền bộ dựng + xuất video.

Bộ dựng = kit Remotion ghim phiên bản + Chrome của Remotion + bản đồ nền vệ tinh, cài vào <ROOT>/tools/motion_maps bằng
scripts/setup.py (app tự chạy nền lúc mở; hàng chờ gặp việc Motion Maps mà chưa cài xong thì chờ / cài ngay).
Claude chỉ dựng dự án <pdir>/rmap (composition + dữ liệu + ảnh tĩnh); app xuất bằng scripts/render.py."""
from __future__ import annotations

import json
import os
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
def clip(pdir, spec: dict, out, still: list[int] | None = None, log=print) -> list[str]:
    """dựng composition MapClip (kit/src/MapClip.tsx, tông tối giản) từ spec → mp4 không tiếng (hoặc ảnh tĩnh nếu still=[frame…]).
    spec = {"dur", "plates": [{file, x0, y0, x1, y1, layer}], "plate_dirs": [thư mục ảnh vệ tinh cần link vào public/plates],
            "cam": [{t, x, y, d, pitch, bearing}], "areas": [{pts, at, label, label_at}], "arrows": [{from, to, at, label, label_at}],
            "pins": [{p, at, label}], "title": {kick, big, at, until}, "credit"} — toạ độ mét cục bộ (x Đông, y Bắc) cùng gốc với plates."""
    pdir = Path(pdir).resolve()
    rmap = pdir / "rmap"
    subprocess.run([py(), str(SKILL / "scripts" / "new_project.py"), str(pdir)], check=True, env=_env(), **_kw())
    kit_src = ROOT / "tools" / "motion_maps" / "kit" / "src"
    # phần dùng chung của kit (MapClip, lib, kit/ — chữ, nhãn bám bản đồ) luôn lấy bản mới nhất; DuAn.tsx của dự án giữ nguyên
    for f in ("MapClip.tsx", "lib.tsx"):
        shutil.copy2(kit_src / f, rmap / "src" / f)
    shutil.copytree(kit_src / "kit", rmap / "src" / "kit", dirs_exist_ok=True)
    for fnt in (kit_src.parent / "public" / "fonts").glob("*.ttf"):
        dst = rmap / "public" / "fonts" / fnt.name
        if not dst.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(fnt, dst)
    if "MapClip" not in (rmap / "src" / "Root.tsx").read_text(encoding="utf-8"):
        shutil.copy2(kit_src / "Root.tsx", rmap / "src" / "Root.tsx")
    sp = {k: v for k, v in spec.items() if k != "plate_dirs"}
    (rmap / "src" / "mapclip.json").write_text(json.dumps(sp, ensure_ascii=False), encoding="utf-8")
    for d in spec.get("plate_dirs") or []:
        d = Path(d)
        dst = rmap / "public" / "plates" / d.name
        if not dst.exists():
            shutil.copytree(d, dst)
    outs = []
    if still:
        for fr in still:
            o = Path(out).with_name(f"{Path(out).stem}_{fr:04d}.jpg")
            subprocess.run([py(), str(RENDER), str(rmap), "MapClip", "--still", str(fr), str(o), "--scale=0.5"], check=True, env=_env(), **_kw())
            outs.append(str(o))
        return outs
    subprocess.run([py(), str(RENDER), str(rmap), "MapClip", "-", str(Path(out).resolve())], check=True, env=_env(), **_kw())
    return [str(Path(out).resolve())]


if __name__ == "__main__":
    # python -m thagent.motion_maps clip <pdir> <spec.json> <out.mp4> [--still=f1,f2]
    a = sys.argv[1:]
    if a[:1] == ["clip"]:
        st = next((x.split("=", 1)[1] for x in a if x.startswith("--still=")), None)
        print(json.dumps(clip(a[1], json.loads(Path(a[2]).read_text(encoding="utf-8")), a[3],
                              [int(v) for v in st.split(",")] if st else None), ensure_ascii=False))
    else:
        sys.exit("python -m thagent.motion_maps clip <pdir> <spec.json> <out.mp4> [--still=f1,f2]")
