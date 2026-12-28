"""Trộn SFX mềm (public/sfx_soft, tự tổng hợp) theo mốc lời → public/pr2/voice_sfx.wav. KHÔNG nhạc.
Chuyển cảnh và thẻ hiện im lặng; chỉ vài tiếng nhỏ ở điểm nhấn thật."""
import json, subprocess
K = "/Users/chinhcute/CN.Company/Production/Test/motion_demo/map_kit"
C = json.load(open(f"{K}/src/pr2_t.json"))["cue"]
X = f"{K}/public/sfx_soft/"
ev = []
# (2026-12-28) chuyển cảnh + thẻ hiện: IM LẶNG. Chỉ vài điểm nhấn thật, cách nhau ≥ 3 s, âm lượng 0.10–0.2
ev += [(C["thoai"] + 1.4, "glass_0", 0.16), (C["gia"] + 1.7, "glass_1", 0.16), (C["huongviet"] - 0.1, "tap_3", 0.18),
       (C["canho"] + 1.5, "tap_1", 0.18), (C["darkhorse"], "tap_2", 0.16), (C["ket"], "end_0", 0.2)]
ev = sorted((max(0, t), f, v) for t, f, v in ev)
ins = ["-i", f"{K}/public/pr2/voice.wav"]; flt = []
for i, (t, f, v) in enumerate(ev):
    ins += ["-i", X + f + ".wav"]; ms = int(t * 1000)
    flt.append(f"[{i+1}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={v},adelay={ms}|{ms}[s{i}]")
flt.append("[0:a]aformat=sample_rates=48000:channel_layouts=stereo[v]")
flt.append("[v]" + "".join(f"[s{i}]" for i in range(len(ev))) + f"amix=inputs={len(ev)+1}:duration=first:normalize=0[out]")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *ins, "-filter_complex", ";".join(flt), "-map", "[out]", f"{K}/public/pr2/voice_sfx.wav"], check=True)
print(len(ev), "sfx")
