"""Trộn SFX mềm (public/sfx_soft, tự tổng hợp) theo mốc lời → public/pr2/voice_sfx.wav. KHÔNG nhạc.
Ít tiếng hơn, xoay vòng biến thể để không lặp; thẻ trùng lúc chuyển cảnh thì bỏ tiếng thẻ."""
import json, subprocess
K = "/Users/chinhcute/CN.Company/Production/Test/motion_demo/map_kit"
C = json.load(open(f"{K}/src/pr2_t.json"))["cue"]
X = f"{K}/public/sfx_soft/"
ev = []
TR = [C["keppel"] - 0.2, C["pr"] - 0.15, C["thap"] - 0.1, C["hatang"] - 0.15, C["xq"] - 0.2, C["theodoi"] - 0.2]
for i, t in enumerate(TR): ev.append((t - 0.35, f"whoosh_{i % 2}", 0.3))
cards = [C["rong"], C["khuc"], C["caotoc"], C["giaidoan"] + 2.0, C["pr19"], C["nutgiao"], C["ham"], C["nhanh"], C["ga"], C["badat"] + 0.4, C["badat"] + 3.6,
         C["tt"] + 0.4, C["the"], C["gc"], C["hd"], C["ng"]]
k = 0
for t in cards:
    if any(abs(t - x) < 0.6 for x in TR): continue
    ev.append((t - 0.12, f"air_{k % 3}", 0.24)); k += 1
ev += [(C["thoai"] - 1.9, "tap_0", 0.3), (C["thoai"] + 1.4, "glass_0", 0.22), (C["gia"] + 1.7, "glass_1", 0.22),
       (C["huongviet"] - 1.6, "tap_1", 0.28), (C["huongviet"] - 0.1, "tap_3", 0.3),
       (C["thap"] + 0.2, "tap_2", 0.28), (C["kc"] + 0.2, "tap_3", 0.3), (C["canho"] + 0.6, "tap_0", 0.26), (C["canho"] + 1.5, "tap_1", 0.28),
       (C["tuvan"] + 1.2, "tap_1", 0.26), (C["darkhorse"], "tap_2", 0.26), (C["lj"], "tap_3", 0.26),
       (C["pr19"] - 0.2, "glass_0", 0.16), (C["ket"], "end_0", 0.4)]
ev = sorted((max(0, t), f, v) for t, f, v in ev)
ins = ["-i", f"{K}/public/pr2/voice.wav"]; flt = []
for i, (t, f, v) in enumerate(ev):
    ins += ["-i", X + f + ".wav"]; ms = int(t * 1000)
    flt.append(f"[{i+1}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={v},adelay={ms}|{ms}[s{i}]")
flt.append("[0:a]aformat=sample_rates=48000:channel_layouts=stereo[v]")
flt.append("[v]" + "".join(f"[s{i}]" for i in range(len(ev))) + f"amix=inputs={len(ev)+1}:duration=first:normalize=0[out]")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *ins, "-filter_complex", ";".join(flt), "-map", "[out]", f"{K}/public/pr2/voice_sfx.wav"], check=True)
print(len(ev), "sfx")
