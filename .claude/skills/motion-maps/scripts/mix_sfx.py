"""Trộn hiệu ứng âm thanh vào giọng đọc (KHÔNG nhạc nền).
Dùng: python mix_sfx.py <voice.wav> <sfx.json> <out.wav> [thư_mục_sfx]
sfx.json = [[giây, "tên_file_không_đuôi", âm_lượng], …]  — tên trong tools/motion_maps/kit/public/sfx_soft: tap_0..3 (điểm nhấn: mục / nhãn
quan trọng), glass_0/1 (số chạm đích), end_0 (cảnh kết). Âm lượng 0.10–0.2. CHUYỂN CẢNH và THẺ HIỆN: IM LẶNG — whoosh_* / air_* bị bỏ khi trộn
(luật chung thagent/tieng.py: hai tiếng cách nhau ≥ 3 s, ≤ 1 tiếng / 6 s)."""
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from thagent import tieng as TG
voice, ev, out = sys.argv[1], json.load(open(sys.argv[2])), sys.argv[3]
X = Path(sys.argv[4]) if len(sys.argv) > 4 else Path(__file__).resolve().parents[4] / "tools/motion_maps/kit/public/sfx_soft"
ev = sorted((max(0.0, float(t)), f, float(v)) for t, f, v in ev)
n0 = len(ev)
dai = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", voice], capture_output=True, text=True).stdout.strip() or 0)
ev = TG.loc([e for e in ev if e[1] != "end_0"], dai, lambda e: e[0], lambda e: e[1]) + [e for e in ev if e[1] == "end_0"][:1]      # tiếng cảnh kết: một lần, êm
ev = [(t, f, min(v, 0.2)) for t, f, v in ev]
ins = ["-i", voice]; flt = []
for i, (t, f, v) in enumerate(ev):
    ins += ["-i", str(X / f"{f}.wav")]
    ms = int(t * 1000)
    flt.append(f"[{i+1}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={v},adelay={ms}|{ms}[s{i}]")
flt.append("[0:a]aformat=sample_rates=48000:channel_layouts=stereo[v]")
flt.append("[v]" + "".join(f"[s{i}]" for i in range(len(ev))) + f"amix=inputs={len(ev)+1}:duration=first:normalize=0[out]")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *ins, "-filter_complex", ";".join(flt), "-map", "[out]", out], check=True)
print(len(ev), "sfx →", out, f"(bỏ {n0 - len(ev)} tiếng chuyển cảnh / quá dày)")
