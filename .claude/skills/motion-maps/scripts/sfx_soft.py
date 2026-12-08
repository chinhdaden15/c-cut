"""Bộ hiệu ứng âm thanh mềm, hiện đại (tự tổng hợp — không bản quyền): gió lướt khi thẻ hiện, gõ gỗ/marimba trầm thay "pop",
chuông kính nhỏ khi số xong, whoosh dài chuyển cảnh, nhịp trầm êm cảnh kết. Nhiều biến thể để không lặp."""
import numpy as np, soundfile as sf
from pathlib import Path
SR = 48000
OUT = Path(__file__).resolve().parents[1] / "map_kit/public/sfx_soft"
rng = np.random.default_rng(7)
def env(n, a, d):
    t = np.arange(n) / SR; e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) / d); return e
def lp(x, fc):                      # lọc thông thấp 1 cực (2 lần)
    k = np.exp(-2 * np.pi * fc / SR); y = np.zeros_like(x); p = 0.0
    for _ in range(2):
        for i in range(len(x)): p = (1 - k) * x[i] + k * p; y[i] = p
        x = y.copy()
    return y
def sweep_noise(dur, f0, f1, a, peak=0.55):
    n = int(dur * SR); x = rng.standard_normal(n); out = np.zeros(n); seg = 480
    for i in range(0, n, seg):      # lọc thông dải quét tần số theo từng đoạn ngắn
        f = f0 * (f1 / f0) ** (i / n); c = x[i:i + seg]
        hi = lp(c, f * 1.6); lo = lp(c, f * 0.6); out[i:i + seg] = hi - lo
    t = np.linspace(0, 1, n); shape = np.sin(np.pi * np.clip(t / a, 0, 1) / 2) * np.clip((1 - t) / (1 - a), 0, 1) ** 1.6
    y = out * shape; return y / (np.abs(y).max() + 1e-9) * peak
def mallet(f, dur=0.5, bright=0.25, peak=0.5):
    n = int(dur * SR); t = np.arange(n) / SR
    y = np.sin(2 * np.pi * f * t) * env(n, 0.004, 0.16) + bright * np.sin(2 * np.pi * f * 3.98 * t) * env(n, 0.002, 0.04) + 0.3 * np.sin(2 * np.pi * f * 2 * t) * env(n, 0.003, 0.08)
    y = lp(y, 5000); return y / np.abs(y).max() * peak
def glass(f, dur=1.2, peak=0.32):
    n = int(dur * SR); t = np.arange(n) / SR
    y = sum(g * np.sin(2 * np.pi * f * r * t) * env(n, 0.003, d) for r, g, d in [(1, 1, 0.5), (2.76, 0.4, 0.25), (5.4, 0.15, 0.1)])
    return y / np.abs(y).max() * peak
def st(y, w=0.0004):               # stereo rộng nhẹ
    d = int(w * SR); return np.stack([y, np.concatenate([np.zeros(d), y[:-d]])], 1)
OUT.mkdir(exist_ok=True)
for i, (f0, f1, d) in enumerate([(500, 2600, 0.42), (650, 3200, 0.38), (420, 2200, 0.46)]):
    sf.write(OUT / f"air_{i}.wav", st(sweep_noise(d, f0, f1, 0.55, 0.42)), SR)          # thẻ hiện
for i, f in enumerate([392.0, 440.0, 523.25, 587.33]):                                   # G4 A4 C5 D5 (ngũ cung)
    sf.write(OUT / f"tap_{i}.wav", st(mallet(f)), SR)                                     # khối MG bật
for i, f in enumerate([1318.5, 1567.98]):
    sf.write(OUT / f"glass_{i}.wav", st(glass(f)), SR)                                    # số / vòng xong
for i, (f0, f1) in enumerate([(220, 3800), (300, 4400)]):
    sf.write(OUT / f"whoosh_{i}.wav", st(sweep_noise(0.85, f0, f1, 0.7, 0.5)), SR)      # chuyển cảnh
n = int(1.6 * SR); t = np.arange(n) / SR
pad = sum(np.sin(2 * np.pi * f * t) for f in [196, 293.66, 392, 493.88]) * env(n, 0.25, 0.7)
sf.write(OUT / "end_0.wav", st(lp(pad, 3000) / np.abs(pad).max() * 0.35), SR)           # cảnh kết
print(sorted(p.name for p in OUT.iterdir()))
