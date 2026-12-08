"""Style Motion Maps (skill .claude/skills/motion-maps): cài nền bộ dựng + xuất video.

Bộ dựng = kit Remotion ghim phiên bản + Chrome của Remotion + bản đồ nền vệ tinh, cài vào <ROOT>/tools/motion_maps bằng
scripts/setup.py (app tự chạy nền lúc mở; hàng chờ gặp việc Motion Maps mà chưa cài xong thì chờ / cài ngay).
Claude chỉ dựng dự án <pdir>/rmap (composition + dữ liệu + ảnh tĩnh); app xuất bằng scripts/render.py."""
from __future__ import annotations

import json
import os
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
           log=print, progress=None, cancel=None, frames: tuple[int, int] | None = None) -> Path:
    """<pdir>/rmap → <pdir>/out.mp4 (chuỗi JPEG → H.264 + tiếng). progress(u) theo số khung đã dựng."""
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
    extra = [f"--frames={frames[0]}-{frames[1]}", f"--concurrency={CONC}"] if frames else []     # thử nhanh một đoạn
    p = subprocess.Popen([py(), "-u", str(RENDER), str(kit), comp, str(wav), str(out), *extra], env=_env(), cwd=ROOT,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", **_kw())
    tail: list[str] = []

    def read():
        for line in p.stdout:
            if line.strip():
                tail.append(line.rstrip()); del tail[:-60]
    t = threading.Thread(target=read, daemon=True); t.start()
    last = -1
    while p.poll() is None:
        if cancel and cancel():
            p.kill(); raise RuntimeError("cancelled")
        n = len(list(seq.glob("element-*.jpeg"))) if seq.exists() else 0
        if progress and n != last:
            last = n; progress(min(0.97, n / total))
        time.sleep(2)
    t.join(timeout=5)
    if p.returncode or not out.exists():
        raise RuntimeError("Motion Maps: xuất video lỗi:\n" + "\n".join(tail[-25:]))
    if progress:
        progress(1.0)
    log(f"Motion Maps: xong {out.name}")
    return out
