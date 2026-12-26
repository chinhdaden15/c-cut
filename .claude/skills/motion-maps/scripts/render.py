"""Render composition → chuỗi JPEG (tránh lỗi compositor video của Remotion trên macOS < 15) → ghép tiếng bằng ffmpeg của app.

    python .claude/skills/motion-maps/scripts/render.py <pdir>/rmap DuAn <voice_sfx.wav> <out.mp4> [--concurrency=4]
    python .claude/skills/motion-maps/scripts/render.py <pdir>/rmap MapClip - <out.mp4>      # "-" = không tiếng (clip chèn vào video khác)
    python .claude/skills/motion-maps/scripts/render.py <pdir>/rmap DuAn --still <frame> <out.jpg> [--scale=0.5]
    python .claude/skills/motion-maps/scripts/render.py <pdir>/rmap --typecheck      # kiểm kiểu TypeScript (tsc --noEmit)
Chạy nền khi render cả video (~10 phút / 80 giây)."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = Path(os.environ.get("CCUT_HOME") or HERE.parents[4]).resolve()
sys.path.insert(0, str(ROOT))
READY = ROOT / "tools" / "motion_maps" / "ready.json"


def node() -> str:
    if not READY.exists():
        subprocess.run([sys.executable, str(HERE.parent / "setup.py")], check=True)
    return json.loads(READY.read_text())["node"]


def ffmpeg() -> str:
    try:
        from thagent.hyper.runtime import ffmpeg_exe
        f = ffmpeg_exe()
        if f:
            return f
    except Exception:
        pass
    return shutil.which("ffmpeg") or sys.exit("không tìm thấy ffmpeg")


def remotion(kit: Path, *args, clean: Path | None = None):
    n = node()
    cli = kit / "node_modules" / "@remotion" / "cli" / "remotion-cli.js"
    e = dict(os.environ, PATH=str(Path(n).parent) + os.pathsep + os.environ.get("PATH", ""), REMOTION_DISABLE_TELEMETRY="1")
    r = subprocess.run([n, str(cli), *args], cwd=kit, env=e)
    if r.returncode and "--gl=angle" in args:     # 3D: máy không có GPU / trình điều khiển đồ hoạ lỗi → vẽ lại bằng CPU (chậm hơn nhưng vẫn ra)
        print("Remotion --gl=angle không dựng được → dựng lại bằng CPU (--gl=swangle, chậm hơn)", flush=True)
        if clean:
            shutil.rmtree(clean, ignore_errors=True)
        r = subprocess.run([n, str(cli), *("--gl=swangle" if x == "--gl=angle" else x for x in args)], cwd=kit, env=e)
    if r.returncode:
        sys.exit(r.returncode)


def main():
    a = sys.argv[1:]
    kit = Path(a[0]).resolve()
    if a[1:2] == ["--typecheck"]:
        r = subprocess.run([node(), str(kit / "node_modules" / "typescript" / "bin" / "tsc"), "--noEmit", "-p", str(kit)], cwd=kit)
        print("typecheck ok" if r.returncode == 0 else "typecheck LỖI (xem trên)")
        sys.exit(r.returncode)
    comp = a[1]
    opts = [x for x in a if x.startswith("--") and x != "--still"]
    a = [x for x in a if not x.startswith("--") or x == "--still"]
    gl = ["--gl=angle"] if comp.startswith("Khu3D") and not any(x.startswith("--gl") for x in opts) else []   # 3D (three.js): không có cờ này Chrome vẽ bằng CPU, chậm ~10 lần
    if a[2] == "--still":
        remotion(kit, "still", comp, str(Path(a[4]).resolve()), f"--frame={a[3]}", "--log=error", *gl, *(opts or ["--scale=0.5"]))
        return
    wav, out = (None if a[2] == "-" else Path(a[2]).resolve()), Path(a[3]).resolve()
    seq = kit / f"_seq_{comp}"
    shutil.rmtree(seq, ignore_errors=True)
    remotion(kit, "render", comp, str(seq), "--sequence", "--image-format=jpeg", "--jpeg-quality=94", "--log=error", "--timeout=180000", *gl,
             *(opts or [f"--concurrency={max(1, min(4, os.cpu_count() or 1))}"]), clean=seq)   # không vượt số nhân máy
    fr = sorted(seq.glob("element-*.jpeg"))                 # Remotion đặt số khung đủ chữ số theo độ dài composition (00, 0000…)
    if not fr:
        sys.exit("không có khung nào được dựng")
    num = fr[0].stem.split("-")[-1]
    vin = [ffmpeg(), "-y", "-loglevel", "error", "-framerate", "30", "-start_number", str(int(num)),
           "-i", str(seq / f"element-%0{len(num)}d.jpeg")]
    if wav is None:
        subprocess.run(vin + ["-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", str(out)], check=True)
    else:
        subprocess.run(vin + ["-i", str(wav), "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                              "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-shortest", str(out)], check=True)
    shutil.rmtree(seq, ignore_errors=True)
    print(json.dumps({"out": str(out)}))


if __name__ == "__main__":
    main()
