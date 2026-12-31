"""Render composition → chuỗi JPEG (tránh lỗi compositor video của Remotion trên macOS < 15) → ghép tiếng bằng ffmpeg của app.

    python .claude/skills/motion-maps/scripts/render.py <pdir>/rmap DuAn <voice_sfx.wav> <out.mp4> [--concurrency=4]
    python .claude/skills/motion-maps/scripts/render.py <pdir>/rmap MapClip - <out.mp4>      # "-" = không tiếng (clip chèn vào video khác)
    … DuAn <wav> <out.mp4> --keep [--sua=5-10,20-22]   # giữ chuỗi khung; --sua: chỉ dựng lại các đoạn (giây) này
    python .claude/skills/motion-maps/scripts/render.py <pdir>/rmap DuAn --still <frame> <out.jpg> [--scale=0.5]
    python .claude/skills/motion-maps/scripts/render.py <pdir>/rmap DuAn --soat        # đo khối đè / dính nhau, chữ vắt mép khối (phải ĐẠT trước khi dựng)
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


FPS = 30


def ranges_of(spec: str, total: int) -> list[list[int]]:
    """"5-10,20-22.5" (giây) → [[khung đầu, khung cuối]] đã gộp, nới 1 khung mỗi bên."""
    out: list[list[int]] = []
    for part in filter(None, spec.split(",")):
        t0, t1 = (float(x) for x in part.split("-"))
        f0, f1 = max(0, int(t0 * FPS) - 1), min(total - 1, int(t1 * FPS + 0.999))
        if f1 >= f0:
            out.append([f0, f1])
    out.sort()
    merged: list[list[int]] = []
    for r in out:
        if merged and r[0] <= merged[-1][1] + 1:
            merged[-1][1] = max(merged[-1][1], r[1])
        else:
            merged.append(r)
    return merged


def khac_anh(a: Path, b: Path) -> float:
    """tỷ lệ điểm ảnh khác rõ giữa hai khung (0..1)"""
    from PIL import Image, ImageChops
    with Image.open(a) as x, Image.open(b) as y:
        if x.size != y.size:
            return 1.0
        r, g, bl = ImageChops.difference(x.convert("RGB"), y.convert("RGB")).split()
        h = ImageChops.lighter(ImageChops.lighter(r, g), bl).histogram()
    return sum(h[33:]) / sum(h)


def partial(kit: Path, comp: str, seq: Path, spec: str, gl: str | None) -> bool:
    """Chỉ dựng lại đoạn sửa vào chuỗi khung của lần xuất trước. False = không an toàn / không làm được → dựng lại cả video.
    An toàn: cùng độ dài + khung hình, và mỗi giây ngoài đoạn khai sửa lấy một khung dựng thử phải giống khung cũ."""
    try:
        meta = json.loads((seq / "meta.json").read_text(encoding="utf-8"))
        old = {int(f.stem.split("-")[-1]): f for f in seq.glob("element-*.jpeg")}
        total = meta["frames"]
        rs = ranges_of(spec, total)
        if meta.get("comp") != comp or len(old) != total or not rs or sum(b - a + 1 for a, b in rs) > total * 0.7:
            return False
    except (OSError, ValueError, KeyError):
        return False
    tmp = kit / f"_partial_{comp}"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    try:
        n = node()
        e = dict(os.environ, PATH=str(Path(n).parent) + os.pathsep + os.environ.get("PATH", ""), REMOTION_DISABLE_TELEMETRY="1")
        for g in ([gl, "swangle"] if gl else [None]):
            (tmp / "job.json").write_text(json.dumps({"kit": str(kit), "comp": comp, "ranges": rs, "out": str(tmp), "every": FPS, "frames": total,
                                                      "concurrency": max(1, min(4, os.cpu_count() or 1)), "quality": 94, "gl": g}), encoding="utf-8")
            if subprocess.run([n, str(HERE.parent / "partial.mjs"), str(tmp / "job.json")], cwd=kit, env=e).returncode == 0:
                break
        else:
            return False
        info = json.loads((tmp / "info.json").read_text(encoding="utf-8"))
        if info["frames"] != total or [info["width"], info["height"]] != meta.get("size"):
            print("Độ dài / khung hình đã đổi → dựng lại cả video", flush=True)
            return False
        probes = [(int(f.stem), f) for f in (tmp / "soat").glob("*.jpg")]
        for i, f in probes:
            if not any(a <= i <= b for a, b in rs) and (k := khac_anh(f, old[i])) > 0.001:        # quá 0,1% điểm ảnh khác rõ → khung đã đổi
                print(f"Khung {i} ({i / FPS:.1f}s) nằm ngoài đoạn khai sửa mà đã đổi ({k:.2%} điểm ảnh) → dựng lại cả video", flush=True)
                return False
        new = {i: tmp / "sua" / f"{i}.jpg" for a, b in rs for i in range(a, b + 1)}
        if not probes or not all(f.exists() for f in new.values()):
            return False
        for i, f in new.items():
            f.replace(old[i])
        print(f"Chỉ dựng lại {len(new)}/{total} khung ({', '.join(f'{a / FPS:.1f}–{(b + 1) / FPS:.1f}s' for a, b in rs)})", flush=True)
        return True
    except Exception as ex:                                 # lỗi gì cũng còn đường dựng lại cả video
        print(f"Dựng từng đoạn không được ({ex}) → dựng lại cả video", flush=True)
        return False
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def soat(kit: Path, comp: str, gl: str | None) -> None:
    """đo khối đè / dính nhau, chữ vắt qua mép khối: nửa giây một khung, cả composition → in từng lỗi kèm giây. Mã thoát 1 = còn lỗi."""
    tmp = kit / f"_soat_{comp}"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    n = node()
    e = dict(os.environ, PATH=str(Path(n).parent) + os.pathsep + os.environ.get("PATH", ""), REMOTION_DISABLE_TELEMETRY="1")
    try:
        for g in ([gl, "swangle"] if gl else [None]):
            (tmp / "job.json").write_text(json.dumps({"kit": str(kit), "comp": comp, "out": str(tmp), "soat": True, "every": FPS // 2,
                                                      "concurrency": max(1, min(4, os.cpu_count() or 1)), "quality": 40, "gl": g}), encoding="utf-8")
            if subprocess.run([n, str(HERE.parent / "partial.mjs"), str(tmp / "job.json")], cwd=kit, env=e).returncode == 0:
                break
        else:
            sys.exit("không soát được khối (bộ dựng lỗi, xem trên)")
        do = json.loads((tmp / "khoi.json").read_text(encoding="utf-8"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    gop: dict[tuple, list[int]] = {}
    for f, ls in do:
        for loai, a, b, px in ls:
            gop.setdefault((loai, a, b), []).append(f)
    # chữ trượt lên trong khung che lúc hiện ra bị xén thoáng qua một mốc là bình thường: mất dấu chỉ tính khi hai mốc LIỀN nhau
    gop = {k: v for k, v in gop.items() if k[0] != "mất dấu" or any(x + FPS // 2 in v for x in v)}
    # một khung lẻ = đang chuyển cảnh (khối cũ đi, khối mới vào) → chỉ nhắc
    loi = [(k, v) for k, v in gop.items() if len(v) >= 2]
    for (loai, a, b), v in sorted(gop.items(), key=lambda x: x[1][0]):
        luc = f"lúc {min(v) / FPS:.1f}–{max(v) / FPS:.1f} giây"
        if loai == "mất":
            print(f"{'LỖI ' if len(v) >= 2 else 'NHẮC'} callout “{a}” KHÔNG HIỆN {luc}: điểm nằm ngoài vùng nhìn thấy — lùi / dời máy quay (cam d lớn hơn, x y về phía điểm đó)")
        elif loai == "mất dấu":
            print(f"{'LỖI ' if len(v) >= 2 else 'NHẮC'} chữ “{a}” bị xén mất dấu ở chữ “{b}” {luc}: hộp tô màu / khung cắt thấp hơn dấu — paddingTop 0.4em, paddingBottom 0.34em (bù marginTop / marginBottom âm), hoặc dùng gradText")
        else:
            print(f"{'LỖI ' if len(v) >= 2 else 'NHẮC'} khối {loai}: “{a}” với “{b}” {luc}")
    print(f"soát khối: {len(do)} khung, " + (f"{len(loi)} lỗi phải sửa" if loi else "ĐẠT"))
    sys.exit(1 if loi else 0)


def main():
    a = sys.argv[1:]
    kit = Path(a[0]).resolve()
    if a[1:2] == ["--typecheck"]:
        r = subprocess.run([node(), str(kit / "node_modules" / "typescript" / "bin" / "tsc"), "--noEmit", "-p", str(kit)], cwd=kit)
        print("typecheck ok" if r.returncode == 0 else "typecheck LỖI (xem trên)")
        sys.exit(r.returncode)
    comp = a[1]
    soat_ = "--soat" in a
    keep = "--keep" in a                                    # giữ chuỗi khung để lần sau chỉ dựng lại đoạn sửa
    fix = next((x[6:] for x in a if x.startswith("--sua=")), "")
    opts = [x for x in a if x.startswith("--") and x not in ("--still", "--keep", "--soat") and not x.startswith("--sua=")]
    a = [x for x in a if not x.startswith("--") or x == "--still"]
    co3d = comp.startswith("Khu3D") or comp == "DuAn" and "Khu3D" in (kit / "src" / "DuAn.tsx").read_text(encoding="utf-8")      # DuAn có ghép đoạn 3D (SKILL.md §7b)
    gl = ["--gl=angle"] if co3d and not any(x.startswith("--gl") for x in opts) else []   # 3D (three.js): không có cờ này Chrome vẽ bằng CPU, chậm ~10 lần
    if a[2:3] == ["--still"]:
        remotion(kit, "still", comp, str(Path(a[4]).resolve()), f"--frame={a[3]}", "--log=error", *gl, *(opts or ["--scale=0.5"]))
        return
    if soat_:
        soat(kit, comp, "angle" if gl else None)
    wav, out = (None if a[2] == "-" else Path(a[2]).resolve()), Path(a[3]).resolve()
    seq = kit / f"_seq_{comp}"
    reused = bool(fix) and not opts and partial(kit, comp, seq, fix, "angle" if gl else None)
    if not reused:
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
    if keep and not opts:
        from PIL import Image
        with Image.open(fr[0]) as im:
            size = list(im.size)
        (seq / "meta.json").write_text(json.dumps({"comp": comp, "frames": len(fr), "size": size}), encoding="utf-8")
    else:
        shutil.rmtree(seq, ignore_errors=True)
    print(json.dumps({"out": str(out), "partial": reused}))


if __name__ == "__main__":
    main()
