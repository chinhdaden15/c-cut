"""Trộn hiệu ứng âm thanh vào giọng đọc (KHÔNG nhạc nền).
Dùng: python mix_sfx.py <voice.wav> <sfx.json> <out.wav> [thư_mục_sfx]
sfx.json = [[giây, "tên_file_không_đuôi", âm_lượng], …]  — tên trong tools/motion_maps/kit/public/sfx_soft: whoosh_0/1 (chuyển cảnh),
air_0/1/2 (thẻ hiện, xoay vòng), tap_0..3 (khối MG bật), glass_0/1 (số / vòng xong), end_0 (cảnh kết). Âm lượng 0.16–0.3."""
import json, subprocess, sys
from pathlib import Path
voice, ev, out = sys.argv[1], json.load(open(sys.argv[2])), sys.argv[3]
X = Path(sys.argv[4]) if len(sys.argv) > 4 else Path(__file__).resolve().parents[4] / "tools/motion_maps/kit/public/sfx_soft"
ev = sorted((max(0.0, float(t)), f, float(v)) for t, f, v in ev)
ins = ["-i", voice]; flt = []
for i, (t, f, v) in enumerate(ev):
    ins += ["-i", str(X / f"{f}.wav")]
    ms = int(t * 1000)
    flt.append(f"[{i+1}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={v},adelay={ms}|{ms}[s{i}]")
flt.append("[0:a]aformat=sample_rates=48000:channel_layouts=stereo[v]")
flt.append("[v]" + "".join(f"[s{i}]" for i in range(len(ev))) + f"amix=inputs={len(ev)+1}:duration=first:normalize=0[out]")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *ins, "-filter_complex", ";".join(flt), "-map", "[out]", out], check=True)
print(len(ev), "sfx →", out)
